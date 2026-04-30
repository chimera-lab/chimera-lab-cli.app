/**
 * Graph command group
 *
 * Assembles all graph subcommands:
 *   graph agents relation [agent]  — PlantUML agents relation diagram (new)
 *   graph agents structure         — Agent/skill/prompt structure overview
 *   graph template relation        — Template usage relationships
 *   graph repo hierarchy           — Repository hierarchy
 *   graph docs structure           — Documentation structure
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getOrgService, getPathResolver } from "@chimera-lab/services";
import { discoverAll } from "@chimera-lab/documents";
import { output } from "../../utils/console.js";
import { agentsRelationCommand } from "./agents-relation.js";

export { agentsRelationCommand };

// ============================================================================
// graph agents
// ============================================================================

const graphAgentsCommand = new Command("agents").description(
  "Agent relationship graphs"
);

graphAgentsCommand.addCommand(agentsRelationCommand);

graphAgentsCommand
  .command("structure")
  .description("Generate agent relationship graph")
  .option("-f, --format <format>", "Output format (tree, dot)", "tree")
  .action(async (options: { format: string }) => {
    const spinner = ora("Generating graph...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const docs = discoverAll(repoPath);

      spinner.stop();

      if (options.format === "tree") {
        output.heading("Agent Graph");
        console.log();

        for (const agent of docs.agents) {
          console.log(`  🤖 ${agent.name}`);
        }

        console.log();
        output.heading("Skills");
        for (const skill of docs.skills) {
          console.log(`  📚 ${skill.name}`);
        }

        console.log();
        output.heading("Prompts");
        for (const prompt of docs.prompts) {
          console.log(`  📝 ${prompt.name}`);
        }
      } else if (options.format === "dot") {
        console.log("digraph agents {");
        console.log("  rankdir=TB;");
        for (const agent of docs.agents) {
          console.log(`  "${agent.name}" [shape=box];`);
        }
        console.log("}");
      }
    } catch (error) {
      spinner.fail("Failed to generate graph");
      output.error(String(error));
      process.exit(1);
    }
  });

// ============================================================================
// graph template
// ============================================================================

const graphTemplateCommand = new Command("template").description(
  "Template relationship graphs"
);

graphTemplateCommand
  .command("relation")
  .description("Show template relationships")
  .option("-f, --format <format>", "Output format (tree, dot)", "tree")
  .action(async (options: { format: string }) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const templates = repos.filter((r) => r.isTemplate);

    if (options.format === "tree") {
      output.heading("Template Relationships");
      console.log();

      for (const template of templates) {
        console.log(`📦 ${chalk.bold(template.name)}`);
        const templateSuffix = template.name.replace(".template", "");
        const using = repos.filter((r) => r.suffix === templateSuffix);
        for (const repo of using) {
          console.log(`  └── ${repo.name}`);
        }
        console.log();
      }
    } else if (options.format === "dot") {
      console.log("digraph templates {");
      console.log("  rankdir=TB;");
      for (const template of templates) {
        console.log(
          `  "${template.name}" [shape=box,style=filled,fillcolor=lightblue];`
        );
        const templateSuffix = template.name.replace(".template", "");
        const using = repos.filter((r) => r.suffix === templateSuffix);
        for (const repo of using) {
          console.log(`  "${template.name}" -> "${repo.name}";`);
        }
      }
      console.log("}");
    }
  });

// ============================================================================
// graph repo
// ============================================================================

const graphRepoCommand = new Command("repo").description(
  "Repository relationship graphs"
);

graphRepoCommand
  .command("hierarchy")
  .description("Generate repository hierarchy graph")
  .option("-f, --format <format>", "Output format (tree, dot)", "tree")
  .action(async (options: { format: string }) => {
    const spinner = ora("Generating graph...").start();

    try {
      const service = getOrgService();
      const repos = await service.getAllRepos();

      spinner.stop();

      if (options.format === "tree") {
        output.heading("Repository Graph");
        console.log();

        for (const repo of repos) {
          const indent = "  ".repeat(repo.level);
          const icon = repo.isTemplate ? "📦" : "📁";
          console.log(`${indent}${icon} ${repo.name}`);
        }
      } else if (options.format === "dot") {
        console.log("digraph repos {");
        console.log("  rankdir=LR;");
        for (const repo of repos) {
          console.log(`  "${repo.name}";`);
        }
        console.log("}");
      }
    } catch (error) {
      spinner.fail("Failed to generate graph");
      output.error(String(error));
      process.exit(1);
    }
  });

// ============================================================================
// graph docs
// ============================================================================

const graphDocsCommand = new Command("docs").description(
  "Documentation structure graphs"
);

graphDocsCommand
  .command("structure")
  .description("Show documentation structure")
  .option("-f, --format <format>", "Output format (tree, dot)", "tree")
  .action(async (options: { format: string }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const docs = discoverAll(repoPath);

    if (options.format === "tree") {
      output.heading("Documentation Structure");
      console.log();

      console.log(`📚 Documentation`);
      console.log(`  ├── 📄 Agents (${docs.agents.length})`);
      console.log(`  ├── 🛠️ Skills (${docs.skills.length})`);
      console.log(`  ├── 📝 Prompts (${docs.prompts.length})`);
      console.log(`  └── 📖 Knowledge (${docs.knowledge.length})`);
    } else if (options.format === "dot") {
      console.log("digraph docs {");
      console.log("  rankdir=TB;");
      console.log("  Documentation [shape=folder];");
      console.log(`  Agents [label="Agents (${docs.agents.length})"];`);
      console.log(`  Skills [label="Skills (${docs.skills.length})"];`);
      console.log(`  Prompts [label="Prompts (${docs.prompts.length})"];`);
      console.log(`  Knowledge [label="Knowledge (${docs.knowledge.length})"];`);
      console.log("  Documentation -> Agents;");
      console.log("  Documentation -> Skills;");
      console.log("  Documentation -> Prompts;");
      console.log("  Documentation -> Knowledge;");
      console.log("}");
    }
  });

// ============================================================================
// Assemble graph command
// ============================================================================

export const graphCommand = new Command("graph").description(
  "Visual graph generation"
);

graphCommand.addCommand(graphAgentsCommand);
graphCommand.addCommand(graphTemplateCommand);
graphCommand.addCommand(graphRepoCommand);
graphCommand.addCommand(graphDocsCommand);
