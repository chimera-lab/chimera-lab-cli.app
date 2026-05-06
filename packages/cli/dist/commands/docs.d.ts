/**
 * Docs command group
 *
 * Commands: list, check, render, fix, headers, templates, i18n, llm
 */
import { Command } from "commander";
import { type LLMBackend } from "@chimera-lab/services";
export declare const docsCommand: Command;
export declare function resolveRenderVariables(repoRoot: string): Promise<Record<string, string>>;
export interface RenderLLMOptions {
    /**
     * Pre-created backend. Used only in the direct (per-file) call path —
     * the global batch path acquires its own backend instance.
     */
    backend?: LLMBackend;
    /**
     * Pre-computed block results from the global batch call.
     * - `undefined`: use the direct backend call path (testing / programmatic use)
     * - `null`: global batch was attempted but failed → report unresolved, no backend call
     * - `Record`: batch succeeded → use these results directly, skip backend call
     */
    precomputedResults?: Record<string, string> | null;
    overwriteApplied?: boolean;
    headerPrompts?: Record<string, string>;
    onStart?: (prompts: string[]) => void;
    onComplete?: (prompts: string[]) => void;
    onUnresolved?: (message: string, error?: string) => void;
}
export interface RenderLLMResult {
    content: string;
    hasUnresolved: boolean;
}
export declare function renderLLMDirectives(input: string, cwd: string, options?: RenderLLMOptions): Promise<RenderLLMResult>;
//# sourceMappingURL=docs.d.ts.map