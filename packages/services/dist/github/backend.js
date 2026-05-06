/**
 * GitHub Backend Interface
 *
 * Abstract interface for GitHub operations.
 */
/**
 * GitHub backend error
 */
export class GitHubBackendError extends Error {
    backend;
    statusCode;
    constructor(message, backend, statusCode) {
        super(message);
        this.backend = backend;
        this.statusCode = statusCode;
        this.name = "GitHubBackendError";
    }
}
//# sourceMappingURL=backend.js.map