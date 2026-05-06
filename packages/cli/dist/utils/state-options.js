export function parseOpenClosedStateOption(value) {
    if (value === "all")
        return undefined;
    if (value === "open" || value === "closed")
        return value;
    return undefined;
}
//# sourceMappingURL=state-options.js.map