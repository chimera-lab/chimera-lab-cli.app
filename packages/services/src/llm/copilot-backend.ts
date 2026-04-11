/**
 * GitHub Copilot CLI Backend
 *
 * Uses `gh copilot` commands for LLM operations.
 * gh copilot is now built-in to gh CLI (not an extension).
 */

import { execSync, spawnSync } from "node:child_process";
import type {
  LLMBackend,
  LLMCompletionOptions,
  LLMCompletionResult,
} from "./backend.js";

/**
 * Check if gh copilot is available (built-in or installed)
 */
function isGhCopilotAvailable(): boolean {
  try {
    // gh copilot --help returns 0 if available
    const result = spawnSync("gh", ["copilot", "--help"], {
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
 * Check if gh is authenticated
 */
function isGhAuthenticated(): boolean {
  try {
    const result = spawnSync("gh", ["auth", "status"], {
      encoding: "utf-8",
      timeout: 5000,
    });
    return result.status === 0;
  } catch {
    return false;
  }
}

/**
 * Run gh copilot with a prompt
 */
function runCopilotPrompt(prompt: string): LLMCompletionResult {
  try {
    // Use gh copilot -p "prompt" syntax (new built-in CLI)
    const result = spawnSync("gh", ["copilot", "-p", prompt], {
      encoding: "utf-8",
      timeout: 120000, // 120s timeout for LLM
      stdio: ["pipe", "pipe", "pipe"],
    });

    if (result.status !== 0) {
      return {
        success: false,
        error: result.stderr || "gh copilot failed",
      };
    }

    // Parse output - remove stats lines at the end
    let content = result.stdout.trim();

    // Remove trailing stats (Changes, Requests, Tokens lines)
    const lines = content.split("\n");
    const cleanLines: string[] = [];
    for (const line of lines) {
      if (
        line.startsWith("Changes") ||
        line.startsWith("Requests") ||
        line.startsWith("Tokens")
      ) {
        break;
      }
      cleanLines.push(line);
    }
    content = cleanLines.join("\n").trim();

    return {
      success: true,
      content,
    };
  } catch (error) {
    return {
      success: false,
      error: `Failed to run gh copilot: ${error instanceof Error ? error.message : String(error)}`,
    };
  }
}

/**
 * GitHub Copilot CLI Backend
 */
export class GhCopilotBackend implements LLMBackend {
  readonly name = "gh-copilot";

  private _availabilityError: string = "";

  async isAvailable(): Promise<boolean> {
    // Check gh is installed
    try {
      execSync("which gh", { encoding: "utf-8" });
    } catch {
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

  getAvailabilityError(): string {
    return this._availabilityError;
  }

  async complete(options: LLMCompletionOptions): Promise<LLMCompletionResult> {
    // Build full prompt with context
    let fullPrompt = options.prompt;
    if (options.context) {
      fullPrompt = `Context:\n${options.context}\n\nRequest:\n${options.prompt}`;
    }

    return runCopilotPrompt(fullPrompt);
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
