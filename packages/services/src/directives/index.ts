// Ensure handlers are registered on defaultRegistry by importing them
import "./handlers/project.js";
import "./handlers/org.js";

export { defaultRegistry, DirectiveRegistry } from "./registry.js";
export type { RegisteredDirective, DirectiveHandler } from "./registry.js";
