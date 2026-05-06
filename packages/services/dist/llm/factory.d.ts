/**
 * LLM Backend Factory
 *
 * Factory function to get the appropriate LLM backend.
 */
import type { LLMBackend } from "./backend.js";
/**
 * Supported LLM providers
 */
export type LLMProvider = "gh-copilot" | "auto";
/**
 * Get the LLM backend
 *
 * Selection order:
 * 1. Environment override: CHIMERA_LAB_LLM_PROVIDER
 * 2. Auto-detect available backends (gh-copilot first)
 *
 * @throws Error if no backend is available
 */
export declare function getLLMBackend(provider?: LLMProvider): Promise<LLMBackend>;
/**
 * Check if any LLM backend is available
 */
export declare function hasLLMBackend(): Promise<boolean>;
/**
 * Get LLM backend status
 */
export declare function getLLMBackendStatus(): Promise<{
    available: boolean;
    provider?: string;
    error?: string;
}>;
//# sourceMappingURL=factory.d.ts.map