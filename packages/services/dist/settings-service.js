/**
 * Settings Service
 *
 * Load and manage repository settings with Zod validation.
 */
import { existsSync, mkdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { RepoSettingsSchema, RepoMetadataSchema, recordToVars, } from "@chimera-lab/core";
import { readValidatedJsonFile, writeJsonFile, } from "./json-io.js";
/**
 * Settings directory name
 */
const SETTINGS_DIR = ".chimera-lab";
/**
 * Settings file names
 */
const SETTINGS_FILE = "config.json";
const METADATA_FILE = "meta.json";
/**
 * Settings Service
 */
export class SettingsService {
    static settingsCache = new Map();
    static metadataCache = new Map();
    repoPath;
    constructor(repoPath) {
        this.repoPath = repoPath;
    }
    /**
     * Get settings directory path
     */
    getSettingsDir() {
        return join(this.repoPath, SETTINGS_DIR);
    }
    /**
     * Check if settings directory exists
     */
    hasSettingsDir() {
        return existsSync(this.getSettingsDir());
    }
    /**
     * Ensure settings directory exists
     */
    ensureSettingsDir() {
        const dir = this.getSettingsDir();
        if (!existsSync(dir)) {
            mkdirSync(dir, { recursive: true });
        }
    }
    /**
     * Load repository settings
     */
    loadSettings() {
        const result = this.loadSettingsWithValidation();
        return result.data;
    }
    /**
     * Load repository settings with validation info
     */
    loadSettingsWithValidation() {
        const settingsPath = join(this.getSettingsDir(), SETTINGS_FILE);
        if (!existsSync(settingsPath)) {
            return { data: null, validation: { valid: true, errors: [] } };
        }
        return this.loadFromPath(settingsPath);
    }
    loadFromPath(filePath) {
        const mtimeMs = statSync(filePath).mtimeMs;
        const cached = SettingsService.settingsCache.get(filePath);
        if (cached && cached.mtimeMs === mtimeMs)
            return cached.result;
        let result = readValidatedJsonFile(filePath, RepoSettingsSchema);
        // Normalise legacy vars format (Record<string,string> → VarDefinition[])
        if (!result.data && result.raw != null && typeof result.raw === "object") {
            const rawObj = result.raw;
            if (rawObj.vars && !Array.isArray(rawObj.vars)) {
                const normalised = { ...rawObj, vars: recordToVars(rawObj.vars) };
                const validated = RepoSettingsSchema.safeParse(normalised);
                if (validated.success) {
                    result = { data: validated.data, raw: normalised };
                }
            }
        }
        const loadResult = result.data
            ? { data: result.data, validation: { valid: true, errors: [] }, raw: result.raw }
            : { data: null, validation: this.formatJsonIoError(result.error), raw: result.raw };
        SettingsService.settingsCache.set(filePath, { mtimeMs, result: loadResult });
        return loadResult;
    }
    /**
     * Format JSON I/O error to ValidationResult
     */
    formatJsonIoError(error) {
        if (!error) {
            return {
                valid: false,
                errors: [{ path: "", message: "Unknown JSON error" }],
            };
        }
        if (error.issues && error.issues.length > 0) {
            return {
                valid: false,
                errors: error.issues,
            };
        }
        return {
            valid: false,
            errors: [{ path: "", message: error.message }],
        };
    }
    /**
     * Save repository settings
     */
    saveSettings(settings) {
        this.ensureSettingsDir();
        const settingsPath = join(this.getSettingsDir(), SETTINGS_FILE);
        const result = writeJsonFile(settingsPath, settings, {
            pretty: true,
            trailingNewline: true,
            atomic: true,
        });
        if (!result.success) {
            throw new Error(result.error?.message ?? "Failed to save settings.json");
        }
        SettingsService.settingsCache.delete(settingsPath);
    }
    /**
     * Load repository metadata
     */
    loadMetadata() {
        const result = this.loadMetadataWithValidation();
        return result.data;
    }
    /**
     * Load repository metadata with validation info
     */
    loadMetadataWithValidation() {
        const metaPath = join(this.getSettingsDir(), METADATA_FILE);
        if (!existsSync(metaPath)) {
            return {
                data: null,
                validation: { valid: true, errors: [] },
            };
        }
        const mtimeMs = statSync(metaPath).mtimeMs;
        const cached = SettingsService.metadataCache.get(metaPath);
        if (cached && cached.mtimeMs === mtimeMs) {
            return cached.result;
        }
        const result = readValidatedJsonFile(metaPath, RepoMetadataSchema);
        if (result.data) {
            const loadResult = {
                data: result.data,
                validation: { valid: true, errors: [] },
                raw: result.raw,
            };
            SettingsService.metadataCache.set(metaPath, {
                mtimeMs,
                result: loadResult,
            });
            return loadResult;
        }
        const loadResult = {
            data: null,
            validation: this.formatJsonIoError(result.error),
            raw: result.raw,
        };
        SettingsService.metadataCache.set(metaPath, {
            mtimeMs,
            result: loadResult,
        });
        return loadResult;
    }
    /**
     * Save repository metadata
     */
    saveMetadata(metadata) {
        this.ensureSettingsDir();
        const metaPath = join(this.getSettingsDir(), METADATA_FILE);
        const result = writeJsonFile(metaPath, metadata, {
            pretty: true,
            trailingNewline: true,
            atomic: true,
        });
        if (!result.success) {
            throw new Error(result.error?.message ?? "Failed to save meta.json");
        }
        SettingsService.metadataCache.delete(metaPath);
    }
    /**
     * Clear settings and metadata cache entries for this repository.
     */
    clearCache() {
        SettingsService.settingsCache.delete(join(this.getSettingsDir(), SETTINGS_FILE));
        SettingsService.metadataCache.delete(join(this.getSettingsDir(), METADATA_FILE));
    }
    /**
     * Get a specific setting value
     */
    getSetting(key) {
        const settings = this.loadSettings();
        return settings?.[key];
    }
    /**
     * Update a specific setting value
     */
    updateSetting(key, value) {
        const settings = this.loadSettings() ?? {};
        settings[key] = value;
        this.saveSettings(settings);
    }
    /**
     * Get validation rules from settings
     */
    getValidationConfig() {
        return this.getSetting("validation");
    }
    /**
     * Get disabled rules
     */
    getDisabledRules() {
        const validation = this.getValidationConfig();
        return validation?.disabledRules ?? [];
    }
    /**
     * Validate both settings and metadata files
     */
    validate() {
        return {
            settings: this.loadSettingsWithValidation().validation,
            metadata: this.loadMetadataWithValidation().validation,
        };
    }
    /**
     * Expand metadata with all default values
     */
    expandMetadata() {
        const current = this.loadMetadata() ?? {};
        return RepoMetadataSchema.parse({
            version: current.version,
            description: current.description ?? "",
            tags: current.tags ?? [],
            authors: current.authors ?? [],
            createdAt: current.createdAt ?? new Date().toISOString(),
            updatedAt: current.updatedAt ?? new Date().toISOString(),
        });
    }
    /**
     * Minimize settings (remove null/empty/default values)
     */
    minimizeSettings(settings) {
        const result = {};
        if (settings.version && settings.version !== 1) {
            result.version = settings.version;
        }
        if (settings.validation) {
            const validation = {};
            if (settings.validation.disabledRules &&
                settings.validation.disabledRules.length > 0) {
                validation.disabledRules = settings.validation.disabledRules;
            }
            if (settings.validation.ruleConfig &&
                Object.keys(settings.validation.ruleConfig).length > 0) {
                validation.ruleConfig = settings.validation.ruleConfig;
            }
            if (Object.keys(validation).length > 0) {
                result.validation = validation;
            }
        }
        if (settings.vars && settings.vars.length > 0) {
            result.vars = settings.vars;
        }
        if (settings.llm) {
            const llm = {};
            if (settings.llm.headerPrompts &&
                Object.keys(settings.llm.headerPrompts).length > 0) {
                llm.headerPrompts = settings.llm.headerPrompts;
            }
            if (Object.keys(llm).length > 0) {
                result.llm = llm;
            }
        }
        if (settings.display) {
            const display = {};
            if (settings.display.colors &&
                Object.keys(settings.display.colors).length > 0) {
                display.colors = settings.display.colors;
            }
            if (Object.keys(display).length > 0) {
                result.display = display;
            }
        }
        return result;
    }
    /**
     * Minimize metadata (remove empty values)
     */
    minimizeMetadata(metadata) {
        const result = {};
        if (metadata.version && metadata.version !== 1) {
            result.version = metadata.version;
        }
        if (metadata.description) {
            result.description = metadata.description;
        }
        if (metadata.tags && metadata.tags.length > 0) {
            result.tags = metadata.tags;
        }
        if (metadata.authors && metadata.authors.length > 0) {
            result.authors = metadata.authors;
        }
        if (metadata.createdAt) {
            result.createdAt = metadata.createdAt;
        }
        if (metadata.updatedAt) {
            result.updatedAt = metadata.updatedAt;
        }
        return result;
    }
    /**
     * Get header prompt from LLM settings
     */
    getHeaderPrompt(headerName) {
        const settings = this.loadSettings();
        return settings?.llm?.headerPrompts?.[headerName];
    }
}
//# sourceMappingURL=settings-service.js.map