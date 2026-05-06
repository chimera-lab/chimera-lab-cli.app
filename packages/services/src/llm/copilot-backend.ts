/**
 * GitHub Copilot CLI Backend
 *
 * Uses `copilot` CLI for LLM operations with multi-turn session support.
 * Sessions are started with --name and resumed with --resume, enabling
 * multiple files to share the same conversation context.
 */

import { spawnSync, spawn } from "node:child_process";
import type { ChildProcess } from "node:child_process";
import type {
  LLMBackend,
  LLMCompletionOptions,
  LLMCompletionResult,
} from "./backend.js";

/** All active gh copilot child processes — killed on SIGINT/abort. */
const activeProcesses = new Set<ChildProcess>();

/** Kill every running gh copilot subprocess immediately. */
export function killAllActiveProcesses(): void {
  for (const proc of activeProcesses) {
    try { proc.kill("SIGTERM"); } catch { /* already dead */ }
  }
  activeProcesses.clear();
}

/**
 * Check if the copilot CLI binary is available.
 */
function isCopilotAvailable(): boolean {
  try {
    const result = spawnSync("copilot", ["--version"], {
      encoding: "utf-8",
      timeout: 5000,
      stdio: ["pipe", "pipe", "pipe"],
    });
    return result.status === 0;
  } catch {
    return false;
  }
}

/**
 * Strip agent interaction logs from gh copilot output and remove duplicate draft iterations.
 *
 * gh copilot -p runs in agentic mode: the raw stdout includes tool-call markers
 * (● Writer, │ Read, └ Todo), meta-commentary, and multiple draft iterations of the
 * same content. This function removes all of that and returns only the final text.
 */
function cleanCopilotOutput(raw: string): string {
  const lines = raw.split("\n");
  const filtered: string[] = [];
  let inCodeBlock = false;

  for (const line of lines) {
    // Track fenced code blocks — never filter content inside them
    if (/^```/.test(line)) {
      inCodeBlock = !inCodeBlock;
      filtered.push(line);
      continue;
    }
    if (inCodeBlock) {
      filtered.push(line);
      continue;
    }

    // Agent action markers: ● Writer ..., ● skill(...), ● Read ..., ● Search ...
    if (/^●\s/.test(line)) continue;
    // Tree indentation lines produced by tool-call output (│ ├ └ with leading spaces)
    if (/^\s+[│├└]/.test(line)) continue;
    // Meta-commentary lines the agent adds before/after generating content
    if (/^I(?:'m| am| found| checked| pulled|'ve)\s/i.test(line.trimStart())) continue;
    if (/^No actionable task/i.test(line)) continue;

    filtered.push(line);
  }

  // Collapse runs of blank lines to a single blank line
  const text = filtered.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  if (!text) return raw; // fallback: nothing survived — return original

  // Deduplicate paragraphs: when the model iterates over multiple drafts the
  // same paragraph block may appear several times. Keep only the last occurrence.
  const parts = text.split(/\n\n+/);
  const lastIndexOf = new Map<string, number>();
  parts.forEach((p, i) => {
    const key = p.trim();
    if (key) lastIndexOf.set(key, i);
  });
  const deduped = parts.filter((p, i) => {
    const key = p.trim();
    return key !== "" && (lastIndexOf.get(key) ?? -1) === i;
  });

  return deduped.join("\n\n");
}

/**
 * Run copilot with a prompt (async — does not block the event loop).
 * Supports multi-turn sessions via --name (start) / --resume (continue).
 * Registers the child process in `activeProcesses` so it can be killed on abort.
 */
function runCopilotPrompt(
  prompt: string,
  opts?: {
    session?: { name: string; resume: boolean };
    signal?: AbortSignal;
  }
): Promise<LLMCompletionResult> {
  return new Promise((resolve) => {
    if (opts?.signal?.aborted) {
      resolve({ success: false, error: "Aborted" });
      return;
    }

    let stdout = "";
    let stderr = "";
    let settled = false;

    const settle = (result: LLMCompletionResult) => {
      if (!settled) {
        settled = true;
        resolve(result);
      }
    };

    // Build argument list:
    //   --name <name>   → start a new named session
    //   --resume <name> → continue an existing session
    //   --allow-all-tools → allow file-reading tools without confirmation
    //   --no-ask-user   → agent never pauses to ask questions
    //   -s              → silent: suppress stats footer in output
    //   -p <prompt>     → non-interactive prompt
    const args: string[] = [];
    if (opts?.session) {
      if (opts.session.resume) {
        args.push("--resume", opts.session.name);
      } else {
        args.push("--name", opts.session.name);
      }
    }
    args.push("--allow-all-tools", "--no-ask-user", "-s", "-p", prompt);

    const proc = spawn("copilot", args, {
      stdio: ["pipe", "pipe", "pipe"],
    });
    activeProcesses.add(proc);

    const timer = setTimeout(() => {
      proc.kill("SIGTERM");
      settle({ success: false, error: "copilot timed out (120s)" });
    }, 120000);

    proc.stdout.on("data", (chunk: Buffer) => { stdout += chunk.toString(); });
    proc.stderr.on("data", (chunk: Buffer) => { stderr += chunk.toString(); });

    proc.on("close", (code) => {
      clearTimeout(timer);
      activeProcesses.delete(proc);
      if (code !== 0) {
        settle({ success: false, error: stderr.trim() || "copilot failed" });
        return;
      }
      const cleaned = cleanCopilotOutput(stdout.trim());
      settle({ success: true, content: cleaned });
    });

    proc.on("error", (err) => {
      clearTimeout(timer);
      activeProcesses.delete(proc);
      settle({ success: false, error: `Failed to run copilot: ${err.message}` });
    });

    opts?.signal?.addEventListener("abort", () => {
      clearTimeout(timer);
      proc.kill("SIGTERM");
      activeProcesses.delete(proc);
      settle({ success: false, error: "Aborted" });
    }, { once: true });
  });
}

/**
 * GitHub Copilot CLI Backend
 */
export class GhCopilotBackend implements LLMBackend {
  readonly name = "gh-copilot";

  private _availabilityError: string = "";

  async isAvailable(): Promise<boolean> {
    if (!isCopilotAvailable()) {
      this._availabilityError = "copilot CLI not installed. Install from https://github.com/github/copilot-cli or run: npm install -g @github-copilot/cli";
      return false;
    }
    return true;
  }

  getAvailabilityError(): string {
    return this._availabilityError;
  }

  async complete(options: LLMCompletionOptions): Promise<LLMCompletionResult> {
    let fullPrompt = options.prompt;
    if (options.context) {
      fullPrompt = `Context:\n${options.context}\n\nRequest:\n${options.prompt}`;
    }
    return runCopilotPrompt(fullPrompt, {
      session: options.session,
      signal: options.signal,
    });
  }

  async explain(code: string): Promise<LLMCompletionResult> {
    return runCopilotPrompt(`Explain this code:\n\n${code}`);
  }

  async suggest(prompt: string): Promise<LLMCompletionResult> {
    return runCopilotPrompt(prompt);
  }
}

/**
 * Create GitHub Copilot backend
 */
export function createGhCopilotBackend(): GhCopilotBackend {
  return new GhCopilotBackend();
}
