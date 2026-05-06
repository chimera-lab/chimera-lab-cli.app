export class DirectiveRegistry {
    handlers = new Map();
    register(entry) {
        const key = `${entry.group}.${entry.subcommand}`;
        this.handlers.set(key, entry);
    }
    resolve(directive) {
        const { group, subcommand } = directive.parsed;
        return this.handlers.get(`${group}.${subcommand}`);
    }
    list() {
        return Array.from(this.handlers.values());
    }
}
export const defaultRegistry = new DirectiveRegistry();
//# sourceMappingURL=registry.js.map