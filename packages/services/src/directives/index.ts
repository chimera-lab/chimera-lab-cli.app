// Ensure handlers are registered on defaultRegistry by importing them
import "./handlers/project.js";
import "./handlers/org.js";
import "./handlers/topic.js";
import "./handlers/app.js";
import "./handlers/docs.js";
import "./handlers/graph.js";
import "./handlers/submodule.js";

export { defaultRegistry, DirectiveRegistry } from "./registry.js";
export type { RegisteredDirective, DirectiveHandler } from "./registry.js";
