/**
 * Hash utilities
 */
import { createHash } from "node:crypto";
/**
 * Compute SHA256 hash of content
 */
export function sha256(content) {
    return createHash("sha256").update(content).digest("hex");
}
/**
 * Compute MD5 hash of content (faster, for non-security uses)
 */
export function md5(content) {
    return createHash("md5").update(content).digest("hex");
}
/**
 * Create a short hash (first 8 characters)
 */
export function shortHash(content) {
    return sha256(content).slice(0, 8);
}
//# sourceMappingURL=hash.js.map