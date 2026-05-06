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
    /** Pre-created backend to reuse (shared across files for the same execution). When omitted a new backend is resolved on every call. */
    backend?: LLMBackend;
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