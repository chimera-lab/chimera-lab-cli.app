#!/usr/bin/env node
/**
 * @chimera-lab/cli
 *
 * CLI for managing chimera-lab organizations and documentation.
 */

import { Command } from "commander";
import { docsCommand } from "./commands/docs.js";
import { orgCommand } from "./commands/org.js";
import { configCommand } from "./commands/config.js";
import { repoCommand } from "./commands/repo.js";

const program = new Command();

program
  .name("cmr")
  .description("CLI for managing chimera-lab organizations and documentation")
  .version("0.5.0");

// Register command groups
program.addCommand(docsCommand);
program.addCommand(orgCommand);
program.addCommand(configCommand);
program.addCommand(repoCommand);

// Parse and execute
program.parse();
