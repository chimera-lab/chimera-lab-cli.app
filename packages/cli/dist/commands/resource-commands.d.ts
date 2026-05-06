/**
 * Generic Resource Commands
 *
 * Factory that produces a full Commander.js command group (list, info, plan,
 * create, update, close, delete, check, apply, sync) from a ResourceAdapter.
 */
import { Command } from "commander";
import type { ResourceAdapter } from "./resource-adapter.js";
export declare function createResourceCommand<TLocal, TRemote>(adapter: ResourceAdapter<TLocal, TRemote>): Command;
//# sourceMappingURL=resource-commands.d.ts.map