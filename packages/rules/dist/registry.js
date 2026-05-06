/**
 * Rule Registry
 *
 * Plugin-friendly registry for document validation rules.
 * Call `register()` to add custom rules before running the CLI.
 *
 * @example
 * import { register } from "@chimera-lab/rules";
 * import { MyCustomRule } from "./my-custom-rule.js";
 * register(MyCustomRule);
 */
/**
 * Internal registry: rule name → rule constructor
 */
const _registry = new Map();
/**
 * Register a rule class.
 *
 * If a rule with the same name is already registered it will be replaced,
 * allowing plugins to override built-in rules when needed.
 *
 * @example
 * import { register } from "@chimera-lab/rules";
 * import type { DocumentRuleClass } from "@chimera-lab/rules";
 * register(MyRule);
 */
export function register(RuleClass) {
    const instance = new RuleClass();
    _registry.set(instance.name, RuleClass);
}
/**
 * Return a snapshot of the registry map (name → constructor).
 * Intended for internal use by the factory.
 */
export function getRegisteredRuleClasses() {
    return _registry;
}
//# sourceMappingURL=registry.js.map