export function isRecord(value) {
    return typeof value === "object" && value !== null && !Array.isArray(value);
}
export function getFrontmatterString(frontmatter, key) {
    const value = frontmatter?.[key];
    return typeof value === "string" ? value : undefined;
}
//# sourceMappingURL=type-guards.js.map