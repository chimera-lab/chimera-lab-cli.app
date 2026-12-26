#!/usr/bin/env node
/**
 * @chimera-lab/cli
 *
 * CLI for managing chimera-lab organizations and documentation.
 */

import { readFileSync } from "node:fs";
import { Command } from "commander";
import { loadExtensions } from "@chimera-lab/services";
import { docsCommand } from "./commands/docs.js";
import { orgCommand } from "./commands/org.js";
import { configCommand } from "./commands/config.js";
import { metaCommand } from "./commands/meta.js";
import { repoCommand } from "./commands/repo.js";
import { issuesCommand } from "./commands/issues.js";
import { labelsCommand } from "./commands/labels.js";
import { milestonesCommand } from "./commands/milestones.js";
import { submoduleCommand } from "./commands/submodule.js";
import { agentsCommand } from "./commands/agents.js";
import { knowledgeCommand } from "./commands/knowledge.js";
import { promptsCommand } from "./commands/prompts.js";
import { skillsCommand } from "./commands/skills.js";
import { rulesCommand } from "./commands/rules.js";
import { utilsCommand } from "./commands/utils.js";
import { wdCommand } from "./commands/wd.js";
import { lsCommand } from "./commands/ls.js";
import { cdCommand } from "./commands/cd.js";
import { projectCommand } from "./commands/project.js";
import { templateCommand } from "./commands/template.js";
import { topicCommand } from "./commands/topic.js";
import { patternCommand } from "./commands/pattern.js";
import { appCommand } from "./commands/app.js";

// "../package.json" is this package's manifest from both src/ and dist/
const { version } = JSON.parse(
  readFileSync(new URL("../package.json", import.meta.url), "utf8")
) as { version: string };

const program = new Command().enablePositionalOptions();

program
  .name("cmr")
  .description("CLI for managing chimera-lab organizations and documentation")
  .version(version);

// Tier 1: Organization & Repository
program.addCommand(orgCommand);
program.addCommand(repoCommand);
program.addCommand(projectCommand);
program.addCommand(templateCommand);
program.addCommand(submoduleCommand);
program.addCommand(topicCommand);
program.addCommand(patternCommand);
program.addCommand(appCommand);

// Add issues/labels/milestones under repo
repoCommand.addCommand(issuesCommand);
repoCommand.addCommand(labelsCommand);
repoCommand.addCommand(milestonesCommand);

// Tier 2: Documentation
program.addCommand(docsCommand);

// Add document subcommands under docs
docsCommand.addCommand(agentsCommand);
docsCommand.addCommand(knowledgeCommand);
docsCommand.addCommand(promptsCommand);
docsCommand.addCommand(skillsCommand);
docsCommand.addCommand(rulesCommand);

// Tier 3: Configuration & Utilities
program.addCommand(configCommand);
program.addCommand(metaCommand);
program.addCommand(utilsCommand);

// Top-level commands
program.addCommand(wdCommand);
program.addCommand(lsCommand);
program.addCommand(cdCommand);

import { registry } from "@chimera-lab/registry";

// Parse and execute
(async (): Promise<void> => {
  try {
    await loadExtensions(process.cwd());
  } catch (error) {
    const msg = error instanceof Error ? error.message : String(error);
    process.stderr.write(`[cmr] ${msg}\n`);
    process.exit(1);
  }
  for (const cmd of registry.getPendingCommands()) {
    program.addCommand(cmd as Command);
  }
  program.parse();
})();
