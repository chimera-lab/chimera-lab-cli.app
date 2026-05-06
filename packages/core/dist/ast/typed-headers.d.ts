/**
 * Typed Headers Registry
 *
 * Registry and helpers for canonical typed markdown headers.
 *
 * Ported from Python main branch semantics:
 * - canonical fixed/variable header registry
 * - case-insensitive lookup
 * - emoji/shortcode-insensitive lookup
 * - alias support for known variants
 */
import { z } from "zod";
/**
 * Typed header definition
 */
export declare const TypedHeaderSchema: z.ZodObject<{
    /** Header name (without emoji) */
    name: z.ZodString;
    /** Required emoji shortcode */
    emoji: z.ZodString;
    /** Description of header purpose */
    description: z.ZodOptional<z.ZodString>;
    /** Semantic category grouping (Structure, Navigation, Discovery, …) */
    category: z.ZodOptional<z.ZodString>;
    /** Concrete usage examples (header titles seen in real docs) */
    examples: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
    /** Whether this is a variable header (allows suffix) */
    variable: z.ZodOptional<z.ZodBoolean>;
    /** Optional accepted aliases for lookup */
    aliases: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    emoji: string;
    name: string;
    description?: string | undefined;
    category?: string | undefined;
    examples?: string[] | undefined;
    variable?: boolean | undefined;
    aliases?: string[] | undefined;
}, {
    emoji: string;
    name: string;
    description?: string | undefined;
    category?: string | undefined;
    examples?: string[] | undefined;
    variable?: boolean | undefined;
    aliases?: string[] | undefined;
}>;
export type TypedHeader = z.infer<typeof TypedHeaderSchema>;
/**
 * Fixed typed headers.
 *
 * Matches the Python main registry.
 */
export declare const TYPED_HEADERS: Record<string, TypedHeader>;
/**
 * Variable header patterns.
 * These headers allow a suffix after the colon.
 */
export declare const VARIABLE_HEADERS: Record<string, TypedHeader>;
/**
 * All typed headers combined
 */
export declare const ALL_TYPED_HEADERS: Record<string, TypedHeader>;
/**
 * Check if a header name is a typed header
 */
export declare function isTypedHeader(name: string): boolean;
/**
 * Get typed header definition
 */
export declare function getTypedHeader(name: string): TypedHeader | undefined;
/**
 * Match a variable header pattern
 * @returns The base header if matches, undefined otherwise
 */
export declare function matchVariableHeader(headerText: string): TypedHeader | undefined;
/**
 * Get expected emoji for a header name
 */
export declare function getExpectedEmoji(name: string): string | undefined;
/**
 * Validate header has correct emoji
 */
export declare function validateHeaderEmoji(headerText: string, emoji: string | undefined): {
    valid: boolean;
    expected?: string;
};
/**
 * List all typed header names
 */
export declare function listTypedHeaders(): string[];
/**
 * List all variable header prefixes
 */
export declare function listVariableHeaders(): string[];
//# sourceMappingURL=typed-headers.d.ts.map