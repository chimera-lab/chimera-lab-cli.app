/**
 * LLM Backend Factory
 *
 * Factory function to get the appropriate LLM backend.
 */
import { createGhCopilotBackend } from "./copilot-backend.js";
function isLLMProvider(value) {
    return value === "gh-copilot" || value === "auto";
}
/**
 * Get the LLM backend
 *
 * Selection order:
 * 1. Environment override: CHIMERA_LAB_LLM_PROVIDER
 * 2. Auto-detect available backends (gh-copilot first)
 *
 * @throws Error if no backend is available
 */
export async function getLLMBackend(provider = "auto") {
    // Check environment override
    const envProvider = process.env.CHIMERA_LAB_LLM_PROVIDER;
    if (envProvider && isLLMProvider(envProvider)) {
        provider = envProvider;
    }
    // Try gh-copilot
    if (provider === "auto" || provider === "gh-copilot") {
        const copilot = createGhCopilotBackend();
        if (await copilot.isAvailable()) {
            return copilot;
        }
        if (provider === "gh-copilot") {
            throw new Error(`gh-copilot not available: ${copilot.getAvailabilityError()}`);
        }
    }
    // No backend available
    throw new Error("No LLM backend available. Ensure gh CLI is installed and authenticated: gh auth login");
}
/**
 * Check if any LLM backend is available
 */
export async function hasLLMBackend() {
    try {
        await getLLMBackend();
        return true;
    }
    catch {
        return false;
    }
}
/**
 * Get LLM backend status
 */
export async function getLLMBackendStatus() {
    try {
        const backend = await getLLMBackend();
        return {
            available: true,
            provider: backend.name,
        };
    }
    catch (error) {
        return {
            available: false,
            error: error instanceof Error ? error.message : String(error),
        };
    }
}
//# sourceMappingURL=factory.js.map