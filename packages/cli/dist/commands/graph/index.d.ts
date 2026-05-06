/**
 * Graph command group
 *
 * Assembles all graph subcommands:
 *   graph agents relation [agent]  — PlantUML agents relation diagram
 *   graph agents structure         — List actual .agent.md files
 *   graph template relation        — Template usage relationships
 *   graph repo hierarchy           — Repository hierarchy (with --filter)
 *   graph docs structure           — Documentation files grouped by directory
 */
import { Command } from "commander";
import { agentsRelationCommand } from "./agents-relation.js";
export { agentsRelationCommand };
export declare const graphCommand: Command;
//# sourceMappingURL=index.d.ts.map