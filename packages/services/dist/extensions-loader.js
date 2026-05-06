/**
 * Extensions Loader
 *
 * Loads .chimera-lab/extensions.js from the current working directory,
 * if present. The file receives the `registry` singleton via side-effect imports
 * or direct import — it simply needs to call registry methods to register customisations.
 *
 * Supported formats: ESM (.mjs) or CommonJS (.cjs / .js)
 *
 * Fails silently if no extensions file is found.
 * Throws with a clear message if the file exists but fails to load.
 */
/**
 * @example .chimera-lab/extensions.js
 * ```js
 * import { registry } from "@chimera-lab/registry";
 *
 * // Override the policy of a built-in type
 * registry.overrideTypePolicy(".template", {
 *   disabledRules: ["header-emoji"],
 * });
 *
 * // Register a completely new repo type
 * registry.defineRepoType({
 *   suffix: ".component",
 *   description: "UI component library",
 *   policy: { skipRenderPhases: ["llm"] },
 * });
 *
 * // Register a custom validation rule
 * import { MyCustomRule } from "./src/rules/my-custom-rule.js";
 * registry.registerRule(MyCustomRule);
 * ```
 */
import { pathToFileURL } from "node:url";
import { existsSync } from "node:fs";
import path from "node:path";
const EXTENSIONS_FILENAME = "extensions.js";
const EXTENSIONS_DIR = ".chimera-lab";
export async function loadExtensions(repoRoot) {
    const extensionsPath = path.join(repoRoot, EXTENSIONS_DIR, EXTENSIONS_FILENAME);
    if (!existsSync(extensionsPath)) {
        return; // nothing to load
    }
    try {
        // Use dynamic import with file URL for cross-platform compatibility
        await import(pathToFileURL(extensionsPath).href);
    }
    catch (error) {
        const msg = error instanceof Error ? error.message : String(error);
        // Surface missing @chimera-lab/registry peer with an actionable hint
        if (error instanceof Error &&
            (error.message.includes("@chimera-lab/registry") ||
                error.code === "ERR_MODULE_NOT_FOUND")) {
            throw new Error(`Failed to load extensions from ${extensionsPath}: ${msg}\n` +
                `Install @chimera-lab/registry as a dependency of your project:\n` +
                `  pnpm add @chimera-lab/registry\n` +
                `  npm install @chimera-lab/registry`);
        }
        throw new Error(`Failed to load extensions from ${extensionsPath}: ${msg}\n` +
            `Ensure .chimera-lab/extensions.js is valid ESM or CommonJS.`);
    }
}
//# sourceMappingURL=extensions-loader.js.map