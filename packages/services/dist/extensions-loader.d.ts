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
export declare function loadExtensions(repoRoot: string): Promise<void>;
//# sourceMappingURL=extensions-loader.d.ts.map