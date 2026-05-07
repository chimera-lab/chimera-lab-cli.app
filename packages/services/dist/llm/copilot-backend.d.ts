/**
 * GitHub Copilot CLI Backend
 *
 * Uses `copilot` CLI for LLM operations with multi-turn session support.
 * Sessions are started with --name and resumed with --resume, enabling
 * multiple files to share the same conversation context.
 */
import type { LLMBackend, LLMCompletionOptions, LLMCompletionResult } from "./backend.js";
/** Kill every running gh copilot subprocess immediately. */
export declare function killAllActiveProcesses(): void;
/**
 * GitHub Copilot CLI Backend
 */
export declare class GhCopilotBackend implements LLMBackend {
    readonly name = "gh-copilot";
    private _availabilityError;
    isAvailable(): Promise<boolean>;
    getAvailabilityError(): string;
    complete(options: LLMCompletionOptions): Promise<LLMCompletionResult>;
    explain(code: string): Promise<LLMCompletionResult>;
    suggest(prompt: string): Promise<LLMCompletionResult>;
}
/**
 * Create GitHub Copilot backend
 */
export declare function createGhCopilotBackend(): GhCopilotBackend;
//# sourceMappingURL=copilot-backend.d.ts.map