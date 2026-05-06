/**
 * GitHub Copilot CLI Backend
 *
 * Uses `gh copilot` commands for LLM operations.
 * gh copilot is now built-in to gh CLI (not an extension).
 */
import { execSync, spawn, spawnSync } from "node:child_process";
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
 * Check if gh copilot is available (built-in or installed)
 */
function isGhCopilotAvailable() {
    try {
        // gh copilot --help returns 0 if available
        const result = spawnSync("gh", ["copilot", "--help"], {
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
 * Check if gh is authenticated
 */
function isGhAuthenticated() {
    try {
        const result = spawnSync("gh", ["auth", "status"], {
            encoding: "utf-8",
            timeout: 5000,
        });
        return result.status === 0;
    }
    catch {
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
function cleanCopilotOutput(raw) {
    const lines = raw.split("\n");
    const filtered = [];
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
        if (/^●\s/.test(line))
            continue;
        // Tree indentation lines produced by tool-call output (│ ├ └ with leading spaces)
        if (/^\s+[│├└]/.test(line))
            continue;
        // Meta-commentary lines the agent adds before/after generating content
        if (/^I(?:'m| am| found| checked| pulled|'ve)\s/i.test(line.trimStart()))
            continue;
        if (/^No actionable task/i.test(line))
            continue;
        filtered.push(line);
    }
    // Collapse runs of blank lines to a single blank line
    const text = filtered.join("\n").replace(/\n{3,}/g, "\n\n").trim();
    if (!text)
        return raw; // fallback: nothing survived — return original
    // Deduplicate paragraphs: when the model iterates over multiple drafts the
    // same paragraph block may appear several times. Keep only the last occurrence.
    const parts = text.split(/\n\n+/);
    const lastIndexOf = new Map();
    parts.forEach((p, i) => {
        const key = p.trim();
        if (key)
            lastIndexOf.set(key, i);
    });
    const deduped = parts.filter((p, i) => {
        const key = p.trim();
        return key !== "" && (lastIndexOf.get(key) ?? -1) === i;
    });
    return deduped.join("\n\n");
}
/**
 * Run gh copilot with a prompt (async — does not block the event loop).
 * Registers the child process in `activeProcesses` so it can be killed on abort.
 */
function runCopilotPrompt(prompt, signal) {
    return new Promise((resolve) => {
        if (signal?.aborted) {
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
        const proc = spawn("gh", ["copilot", "-p", prompt], {
            stdio: ["pipe", "pipe", "pipe"],
        });
        activeProcesses.add(proc);
        const timer = setTimeout(() => {
            proc.kill("SIGTERM");
            settle({ success: false, error: "gh copilot timed out (120s)" });
        }, 120000);
        proc.stdout.on("data", (chunk) => { stdout += chunk.toString(); });
        proc.stderr.on("data", (chunk) => { stderr += chunk.toString(); });
        proc.on("close", (code) => {
            clearTimeout(timer);
            activeProcesses.delete(proc);
            if (code !== 0) {
                settle({ success: false, error: stderr.trim() || "gh copilot failed" });
                return;
            }
            // Remove trailing stats footer (Changes / Requests / Tokens lines)
            const lines = stdout.trim().split("\n");
            const withoutStats = [];
            for (const line of lines) {
                if (line.startsWith("Changes") || line.startsWith("Requests") || line.startsWith("Tokens"))
                    break;
                withoutStats.push(line);
            }
            const cleaned = cleanCopilotOutput(withoutStats.join("\n"));
            settle({ success: true, content: cleaned });
        });
        proc.on("error", (err) => {
            clearTimeout(timer);
            activeProcesses.delete(proc);
            settle({ success: false, error: `Failed to run gh copilot: ${err.message}` });
        });
        signal?.addEventListener("abort", () => {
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
        // Check gh is installed
        try {
            execSync("which gh", { encoding: "utf-8" });
        }
        catch {
            this._availabilityError = "gh CLI not installed. Install from https://cli.github.com/";
            return false;
        }
        // Check authentication
        if (!isGhAuthenticated()) {
            this._availabilityError = "gh not authenticated. Run: gh auth login";
            return false;
        }
        // Check gh copilot is available (built-in since gh 2.x)
        if (!isGhCopilotAvailable()) {
            this._availabilityError = "gh copilot not available. Update gh CLI: gh upgrade";
            return false;
        }
        return true;
    }
    getAvailabilityError() {
        return this._availabilityError;
    }
    async complete(options) {
        // Build full prompt with context
        let fullPrompt = options.prompt;
        if (options.context) {
            fullPrompt = `Context:\n${options.context}\n\nRequest:\n${options.prompt}`;
        }
        return runCopilotPrompt(fullPrompt, options.signal);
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