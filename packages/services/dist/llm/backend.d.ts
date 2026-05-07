/**
 * LLM Backend Interface
 *
 * Abstract interface for LLM operations.
 */
/**
 * LLM completion options
 */
export interface LLMCompletionOptions {
    /** The prompt to send */
    prompt: string;
    /** Additional context to include */
    context?: string;
    /** Maximum tokens in response */
    maxTokens?: number;
    /** Temperature (0-1) */
    temperature?: number;
    /** Abort signal to cancel the request */
    signal?: AbortSignal;
    /**
     * Named session for multi-turn conversations.
     * - resume: false → start a new session with --name <name>
     * - resume: true  → continue an existing session with --resume <name>
     */
    session?: {
        name: string;
        resume: boolean;
    };
}
/**
 * LLM completion result
 */
export interface LLMCompletionResult {
    /** Whether the completion was successful */
    success: boolean;
    /** The generated content */
    content?: string;
    /** Error message if failed */
    error?: string;
    /** Token usage info */
    usage?: {
        promptTokens?: number;
        completionTokens?: number;
        totalTokens?: number;
    };
}
/**
 * LLM Backend Interface
 */
export interface LLMBackend {
    /** Backend name (e.g., "gh-copilot", "openai") */
    readonly name: string;
    /** Check if backend is available and configured */
    isAvailable(): Promise<boolean>;
    /** Get availability error message */
    getAvailabilityError(): string;
    /**
     * Generate a completion
     */
    complete(options: LLMCompletionOptions): Promise<LLMCompletionResult>;
    /**
     * Explain code or concept
     */
    explain(code: string): Promise<LLMCompletionResult>;
    /**
     * Suggest code based on prompt
     */
    suggest(prompt: string): Promise<LLMCompletionResult>;
}
//# sourceMappingURL=backend.d.ts.map