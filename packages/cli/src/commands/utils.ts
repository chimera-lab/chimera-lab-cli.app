/**
 * Utils command group
 *
 * Utility commands: cache, metric, graph
 */

import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getOrgService, getPathResolver } from "@chimera-lab/services";
import { discoverAll, getDocumentCounts } from "@chimera-lab/documents";
import { output, printTable, icons } from "../utils/console.js";

export const utilsCommand = new Command("utils").description(
  "Utility commands"
);

// Cache subcommand group
const cacheCommand = new Command("cache").description("Cache management");

cacheCommand
  .command("clear")
  .description("Clear all caches")
  .action(() => {
    // Clear any singleton caches
    const service = getOrgService();
    service.clearCache();
    output.success("Cache cleared");
  });

cacheCommand
  .command("status")
  .description("Show cache status")
  .action(() => {
    output.heading("Cache Status");
    console.log();
    console.log(`  ${icons.info} AST cache: in-memory (session)`);
    console.log(`  ${icons.info} Org cache: in-memory (session)`);
  });

cacheCommand
  .command("invalidate")
  .description("Invalidate specific cache entries")
  .argument("[pattern]", "Pattern to match cache keys")
  .action((pattern?: string) => {
    const service = getOrgService();
    service.clearCache();
    if (pattern) {
      output.success(`Invalidated cache entries matching: ${pattern}`);
    } else {
      output.success("Invalidated all cache entries");
    }
  });

cacheCommand
  .command("stats")
  .description("Show cache statistics")
  .action(() => {
    output.heading("Cache Statistics");
    console.log();
    console.log(`  ${icons.bullet} Cache type: in-memory`);
    console.log(`  ${icons.bullet} Session-scoped: yes`);
    console.log(`  ${icons.bullet} Size: (not tracked)`);
  });

utilsCommand.addCommand(cacheCommand);

// Metric subcommand group
const metricCommand = new Command("metric").description("Statistical metrics");

metricCommand
  .command("docs")
  .description("Show document metrics")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Calculating metrics...").start();

    try {
      const resolver = getPathResolver();
      const repoPath = await resolver.getRepoPath();

      if (!repoPath) {
        spinner.fail("Not in a git repository");
        process.exit(1);
      }

      const counts = getDocumentCounts(repoPath);

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(counts, null, 2));
        return;
      }

      output.heading("Document Metrics");
      console.log();

      const total = Object.values(counts).reduce((a, b) => a + b, 0);
      console.log(`  ${icons.bullet} Total documents: ${chalk.bold(total)}`);
      console.log();

      for (const [type, count] of Object.entries(counts)) {
        console.log(`  ${icons.bullet} ${type}: ${count}`);
      }
    } catch (error) {
      spinner.fail("Failed to calculate metrics");
      output.error(String(error));
      process.exit(1);
    }
  });

metricCommand
  .command("repo")
  .description("Show repository metrics")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const spinner = ora("Calculating metrics...").start();

    try {
      const service = getOrgService();
      const stats = await service.getStats();

      spinner.stop();

      if (options.json) {
        console.log(JSON.stringify(stats, null, 2));
        return;
      }

      output.heading("Repository Metrics");
      console.log();

      console.log(`  ${icons.bullet} Total repos: ${chalk.bold(stats.totalRepos)}`);
      console.log(`  ${icons.bullet} Templates: ${stats.templateCount}`);
      console.log();

      output.heading("By Suffix");
      for (const [suffix, count] of Object.entries(stats.bySuffix)) {
        console.log(`  ${icons.bullet} ${suffix}: ${count}`);
      }
    } catch (error) {
      spinner.fail("Failed to calculate metrics");
      output.error(String(error));
      process.exit(1);
    }
  });

// Template metrics subgroup
const metricTemplateCommand = new Command("template").description(
  "Template metrics"
);

metricTemplateCommand
  .command("count")
  .description("Count templates in organization")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const templates = repos.filter((r) => r.isTemplate);

    if (options.json) {
      console.log(JSON.stringify({ count: templates.length, templates: templates.map((t) => t.name) }, null, 2));
      return;
    }

    output.heading("Template Count");
    console.log();
    console.log(`  ${icons.bullet} Total: ${chalk.bold(templates.length)}`);
    console.log();
    for (const t of templates) {
      console.log(`  ${icons.bullet} ${t.name}`);
    }
  });

metricTemplateCommand
  .command("distribution")
  .description("Show template usage distribution")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const templates = repos.filter((r) => r.isTemplate);

    // Count repos using each template
    const distribution: Record<string, number> = {};
    for (const t of templates) {
      const templateSuffix = t.name.replace(".template", "");
      const using = repos.filter((r) => r.suffix === templateSuffix).length;
      distribution[t.name] = using;
    }

    if (options.json) {
      console.log(JSON.stringify(distribution, null, 2));
      return;
    }

    output.heading("Template Distribution");
    console.log();
    for (const [name, count] of Object.entries(distribution)) {
      console.log(`  ${icons.bullet} ${name}: ${count} repos`);
    }
  });

metricCommand.addCommand(metricTemplateCommand);

// Agent metrics subgroup
const metricAgentsCommand = new Command("agents").description("Agent metrics");

metricAgentsCommand
  .command("overview")
  .description("Show agent overview metrics")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const docs = discoverAll(repoPath);

    const overview = {
      agents: docs.agents.length,
      skills: docs.skills.length,
      prompts: docs.prompts.length,
      knowledge: docs.knowledge.length,
    };

    if (options.json) {
      console.log(JSON.stringify(overview, null, 2));
      return;
    }

    output.heading("Agent Overview");
    console.log();
    console.log(`  ${icons.bullet} Agents: ${chalk.bold(overview.agents)}`);
    console.log(`  ${icons.bullet} Skills: ${chalk.bold(overview.skills)}`);
    console.log(`  ${icons.bullet} Prompts: ${chalk.bold(overview.prompts)}`);
    console.log(`  ${icons.bullet} Knowledge: ${chalk.bold(overview.knowledge)}`);
  });

metricAgentsCommand
  .command("list")
  .description("List all agents with details")
  .option("--json", "Output as JSON")
  .action(async (options: { json?: boolean }) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();

    if (!repoPath) {
      output.error("Not in a git repository");
      process.exit(1);
    }

    const docs = discoverAll(repoPath);

    if (options.json) {
      console.log(JSON.stringify(docs.agents, null, 2));
      return;
    }

    output.heading(`Agents (${docs.agents.length})`);
    console.log();

    for (const agent of docs.agents) {
      console.log(`  🤖 ${chalk.bold(agent.name)}`);
      if (agent.description) {
        console.log(`     ${chalk.dim(agent.description)}`);
      }
    }
  });

metricCommand.addCommand(metricAgentsCommand);

utilsCommand.addCommand(metricCommand);

// Graph subcommand group (placeholder for now)
const graphCommand = new Command("graph").description("Visual graph generation");

graphCommand
  .command("repo")
  .description("Generate repository relationship graph")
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

        // Simple tree representation
        for (const repo of repos) {
          const indent = "  ".repeat(repo.level);
          const icon = repo.isTemplate ? "📦" : "📁";
          console.log(`${indent}${icon} ${repo.name}`);
        }
      } else if (options.format === "dot") {
        // DOT format for Graphviz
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

graphCommand
  .command("agents")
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

// Template graph subgroup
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
        console.log(`  "${template.name}" [shape=box,style=filled,fillcolor=lightblue];`);
        const templateSuffix = template.name.replace(".template", "");
        const using = repos.filter((r) => r.suffix === templateSuffix);
        for (const repo of using) {
          console.log(`  "${template.name}" -> "${repo.name}";`);
        }
      }
      console.log("}");
    }
  });

graphCommand.addCommand(graphTemplateCommand);

// Docs graph subgroup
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

graphCommand.addCommand(graphDocsCommand);

utilsCommand.addCommand(graphCommand);

// Schema subcommand group
const schemaCommand = new Command("schema").description(
  "JSON schema generation and validation"
);

schemaCommand
  .command("generate")
  .description("Generate JSON schemas from Zod models")
  .option("-o, --output <dir>", "Output directory", "schemas")
  .option("--clean", "Remove existing *.schema.json files in output directory before generating")
  .option("--stdout", "Print to stdout instead of files")
  .action(async (options: { output: string; clean?: boolean; stdout?: boolean }) => {
    const { zodToJsonSchema } = await import("zod-to-json-schema");
    const {
      RepoSettingsSchema,
      RepoMetadataSchema,
      RepoModelSchema,
      OrgConfigSchema,
      TemplateManifestSchema,
    } = await import("@chimera-lab/core");
    const { writeFileSync, mkdirSync, existsSync, readdirSync, unlinkSync } = await import("fs");
    const { join } = await import("path");

    const sortJsonKeys = (value: unknown): unknown => {
      if (Array.isArray(value)) {
        return value.map((item) => sortJsonKeys(item));
      }

      if (value && typeof value === "object") {
        const entries = Object.entries(value).sort(([a], [b]) =>
          a.localeCompare(b)
        );
        return Object.fromEntries(entries.map(([k, v]) => [k, sortJsonKeys(v)]));
      }

      return value;
    };

    const schemas = [
      { name: "repo-settings", schema: RepoSettingsSchema, title: "Repository Settings" },
      { name: "repo-metadata", schema: RepoMetadataSchema, title: "Repository Metadata" },
      { name: "repo-model", schema: RepoModelSchema, title: "Repository Model" },
      { name: "org-config", schema: OrgConfigSchema, title: "Organization Config" },
      { name: "template-manifest", schema: TemplateManifestSchema, title: "Template Manifest" },
    ];

    if (options.stdout) {
      const output: Record<string, unknown> = {};
      for (const { name, schema, title } of schemas) {
        const generated = zodToJsonSchema(schema, { name: title });
        output[name] = sortJsonKeys({
          ...generated,
          $id: `${name}.schema.json`,
        });
      }
      console.log(JSON.stringify(output, null, 2));
      return;
    }

    // Create output directory
    if (!existsSync(options.output)) {
      mkdirSync(options.output, { recursive: true });
    }

    if (options.clean) {
      const files = readdirSync(options.output).filter((fileName) =>
        fileName.endsWith(".schema.json")
      );
      for (const fileName of files) {
        unlinkSync(join(options.output, fileName));
      }
    }

    for (const { name, schema, title } of schemas) {
      const generated = zodToJsonSchema(schema, { name: title });
      const jsonSchema = sortJsonKeys({
        ...generated,
        $id: `${name}.schema.json`,
      });
      const filePath = join(options.output, `${name}.schema.json`);
      writeFileSync(filePath, JSON.stringify(jsonSchema, null, 2) + "\n");
      output.success(`Generated ${filePath}`);
    }
  });

schemaCommand
  .command("validate")
  .description("Validate a JSON file against a schema")
  .argument("<file>", "JSON file to validate")
  .option("-s, --schema <type>", "Schema type (settings, metadata, org, template)")
  .action(async (file: string, options: { schema?: string }) => {
    const { existsSync, readFileSync } = await import("fs");
    const {
      RepoSettingsSchema,
      RepoMetadataSchema,
      OrgConfigSchema,
      TemplateManifestSchema,
    } = await import("@chimera-lab/core");

    if (!existsSync(file)) {
      output.error(`File not found: ${file}`);
      process.exit(1);
    }

    // Auto-detect schema type if not specified
    let schemaType = options.schema;
    if (!schemaType) {
      if (file.includes("settings")) schemaType = "settings";
      else if (file.includes("meta")) schemaType = "metadata";
      else if (file.includes("org")) schemaType = "org";
      else if (file.includes("manifest")) schemaType = "template";
    }

    const schemaMap = {
      settings: RepoSettingsSchema,
      metadata: RepoMetadataSchema,
      org: OrgConfigSchema,
      template: TemplateManifestSchema,
    } as const;

    const isSchemaType = (value: string): value is keyof typeof schemaMap => value in schemaMap;

    const selectedSchema =
      schemaType && isSchemaType(schemaType)
        ? schemaMap[schemaType]
        : undefined;
    if (!selectedSchema) {
      output.error("Could not determine schema type. Use --schema option.");
      process.exit(1);
    }

    try {
      const content = readFileSync(file, "utf-8");
      const data = JSON.parse(content);
      const result = selectedSchema.safeParse(data);

      if (result.success) {
        output.success(`${file} is valid (${schemaType})`);
      } else {
        output.error(`${file} validation failed:`);
        for (const issue of result.error.issues) {
          const path = issue.path.join(".");
          console.log(`  ${icons.cross} [${path}] ${issue.message}`);
        }
        process.exit(1);
      }
    } catch (e) {
      output.error(`Failed to parse ${file}: ${e}`);
      process.exit(1);
    }
  });

schemaCommand
  .command("list")
  .description("List available schema types")
  .option("--json", "Output as JSON")
  .action((options: { json?: boolean }) => {
    const schemas = [
      { name: "settings", description: "Repository settings (.chimera-lab/settings.json)" },
      { name: "metadata", description: "Repository metadata (.chimera-lab/meta.json)" },
      { name: "org", description: "Organization settings (.chimera-lab/settings.json)" },
      { name: "template", description: "Template manifest (manifest.json)" },
    ];

    if (options.json) {
      console.log(JSON.stringify(schemas, null, 2));
      return;
    }

    output.heading("Available Schemas");
    console.log();
    for (const s of schemas) {
      console.log(`  ${icons.bullet} ${chalk.bold(s.name)}: ${chalk.dim(s.description)}`);
    }
  });

utilsCommand.addCommand(schemaCommand);
