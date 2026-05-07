/**
 * GitHub Copilot CLI Backend
 *
 * Uses `copilot` CLI for LLM operations with multi-turn session support.
 * Sessions are started with --name and resumed with --resume, enabling
 * multiple files to share the same conversation context.
 */
import { spawnSync, spawn } from "node:child_process";
/** All active gh copilot child processes — killed on SIGINT/abort. */
const activeProcesses = new Set();
/** Kill every running gh copilot subprocess immediately. */
export function killAllActiveProcesses() {
    for (const proc of activeProcesses) {
        try {
            proc.kill("SIGTERM");
        }
        catch { /* already dead */ }
    }
    activeProcesses.clear();
}
/**
 * Check if the copilot CLI binary is available.
 */
function isCopilotAvailable() {
    try {
        const result = spawnSync("copilot", ["--version"], {
            encoding: "utf-8",
            timeout: 5000,
            stdio: ["pipe", "pipe", "pipe"],
        });
        return result.status === 0;
    }
    catch {
        return false;
    }
}
/**
 * Parse JSONL output from `copilot --output-format json` and return the
 * content of the final assistant message (phase === "final_answer").
 *
 * JSONL schema relevant to us:
 *   assistant.message_start  → data.messageId, data.phase ("planning" | "final_answer" | ...)
 *   assistant.message        → data.messageId, data.content (full assembled text)
 *
 * Strategy: build a map of messageId → phase from start events,
 * then find the assistant.message whose phase is "final_answer".
 * Fallback: use the LAST assistant.message if no final_answer phase is found.
 */
function extractAssistantContent(jsonl) {
    const phases = new Map(); // messageId → phase
    const messages = [];
    for (const raw of jsonl.split("\n")) {
        const line = raw.trim();
        if (!line)
            continue;
        let obj;
        try {
            obj = JSON.parse(line);
        }
        catch {
            continue;
        }
        const type = obj["type"];
        const data = obj["data"];
        if (!type || !data)
            continue;
        if (type === "assistant.message_start") {
            const id = data["messageId"];
            const phase = data["phase"];
            if (id && phase)
                phases.set(id, phase);
        }
        else if (type === "assistant.message") {
            const id = data["messageId"];
            const content = data["content"];
            if (id && typeof content === "string") {
                messages.push({ messageId: id, content });
            }
        }
    }
    if (messages.length === 0)
        return null;
    // Prefer the final_answer phase message
    const finalAnswer = messages.find((m) => phases.get(m.messageId) === "final_answer");
    if (finalAnswer)
        return finalAnswer.content.trim();
    // Fallback: last assistant message
    return messages[messages.length - 1].content.trim();
}
/**
 * Run copilot with a prompt (async — does not block the event loop).
 * Supports multi-turn sessions via --name (start) / --resume (continue).
 * Registers the child process in `activeProcesses` so it can be killed on abort.
 */
function runCopilotPrompt(prompt, opts) {
    return new Promise((resolve) => {
        if (opts?.signal?.aborted) {
            resolve({ success: false, error: "Aborted" });
            return;
        }
        let stdout = "";
        let stderr = "";
        let settled = false;
        const settle = (result) => {
            if (!settled) {
                settled = true;
                resolve(result);
            }
        };
        // Build argument list:
        //   --output-format json → JSONL output: structured events, no text noise
        //   --name <name>        → start a new named session
        //   --resume <name>      → continue an existing session
        //   --allow-all-tools    → allow file-reading tools without confirmation
        //   --no-ask-user        → agent never pauses to ask questions
        //   -p <prompt>          → non-interactive prompt
        const args = ["--output-format", "json"];
        if (opts?.session) {
            if (opts.session.resume) {
                args.push("--resume", opts.session.name);
            }
            else {
                args.push("--name", opts.session.name);
            }
        }
        args.push("--allow-all-tools", "--no-ask-user", "-p", prompt);
        const proc = spawn("copilot", args, {
            stdio: ["pipe", "pipe", "pipe"],
        });
        activeProcesses.add(proc);
        const timer = setTimeout(() => {
            proc.kill("SIGTERM");
            settle({ success: false, error: "copilot timed out (300s)" });
        }, 300000);
        proc.stdout.on("data", (chunk) => { stdout += chunk.toString(); });
        proc.stderr.on("data", (chunk) => { stderr += chunk.toString(); });
        proc.on("close", (code) => {
            clearTimeout(timer);
            activeProcesses.delete(proc);
            if (code !== 0) {
                settle({ success: false, error: stderr.trim() || "copilot failed" });
                return;
            }
            // Parse JSONL stdout to extract the final assistant message content
            const content = extractAssistantContent(stdout);
            if (!content) {
                settle({ success: false, error: "copilot returned no assistant message" });
                return;
            }
            settle({ success: true, content });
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
export class GhCopilotBackend {
    name = "gh-copilot";
    _availabilityError = "";
    async isAvailable() {
        if (!isCopilotAvailable()) {
            this._availabilityError = "copilot CLI not installed. Install from https://github.com/github/copilot-cli or run: npm install -g @github-copilot/cli";
            return false;
        }
        return true;
    }
    getAvailabilityError() {
        return this._availabilityError;
    }
    async complete(options) {
        let fullPrompt = options.prompt;
        if (options.context) {
            fullPrompt = `Context:\n${options.context}\n\nRequest:\n${options.prompt}`;
        }
        return runCopilotPrompt(fullPrompt, {
            session: options.session,
            signal: options.signal,
        });
    }
    async explain(code) {
        return runCopilotPrompt(`Explain this code:\n\n${code}`);
    }
    async suggest(prompt) {
        return runCopilotPrompt(prompt);
    }
}
/**
 * Create GitHub Copilot backend
 */
export function createGhCopilotBackend() {
    return new GhCopilotBackend();
}
//# sourceMappingURL=copilot-backend.js.map