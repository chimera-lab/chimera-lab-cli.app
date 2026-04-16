/**
 * CMR Directive Resolver
 *
 * Resolves <!-- cmr:<command> --> directives by calling service methods
 * and producing markdown output.
 */

import type { CmrDirective } from "@chimera-lab/core";
import { SUFFIX_DESCRIPTIONS } from "@chimera-lab/core";
import { getOrgService } from "./org-service.js";
import { GitClient } from "./git-client.js";
import { PathResolver } from "./path-resolver.js";
import { SettingsService } from "./settings-service.js";

export interface CmrResolveResult {
  success: boolean;
  content?: string;
  error?: string;
}

/**
 * Render a GFM pipe table
 */
function mdTable(headers: string[], rows: string[][]): string {
  const headerRow = `| ${headers.join(" | ")} |`;
  const separatorRow = `| ${headers.map(() => "---").join(" | ")} |`;
  const dataRows = rows.map((row) => `| ${row.join(" | ")} |`);
  return [headerRow, separatorRow, ...dataRows].join("\n");
}

/**
 * Render key-value markdown stats
 */
function mdStats(stats: Record<string, string | number>): string {
  return Object.entries(stats)
    .map(([key, value]) => `- **${key}**: ${value}`)
    .join("\n");
}

/**
 * CMR Directive Resolver
 */
export class CmrDirectiveResolver {
  /**
   * Resolve a single CMR directive to markdown content
   */
  async resolve(directive: CmrDirective): Promise<CmrResolveResult> {
    const { group, subcommand, params } = directive.parsed;

    try {
      switch (`${group}.${subcommand}`) {
        case "project.list":
          return await this.resolveProjectList();

        case "project.tree":
          return await this.resolveProjectTree();

        case "org.list":
          return await this.resolveOrgList(params);

        case "org.topic":
          return await this.resolveOrgTopic();

        case "org.stats":
          return await this.resolveOrgStats();

        case "org.types":
          return await this.resolveOrgTypes();

        case "org.inheritance":
          return await this.resolveOrgInheritance();

        case "org.submodules":
          return await this.resolveOrgSubmodules();

        default:
          return {
            success: false,
            error: `Unknown cmr command: ${group}.${subcommand}`,
          };
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  private async resolveProjectList(): Promise<CmrResolveResult> {
    const service = getOrgService();
    const repos = await service.getReposByFilter({ suffix: ".project" });

    if (repos.length === 0) {
      return { success: true, content: "_No projects found._" };
    }

    const headers = ["Name", "Description", "Tags"];
    const rows = repos.map((repo) => {
      const meta = new SettingsService(repo.path).loadMetadata();
      return [
        repo.name.replace(/\.project$/, ""),
        meta?.description ?? "",
        meta?.tags?.join(", ") ?? "",
      ];
    });

    return { success: true, content: mdTable(headers, rows) };
  }

  private async resolveProjectTree(): Promise<CmrResolveResult> {
    const service = getOrgService();
    const allRepos = await service.getAllRepos();
    const projectRepos = allRepos.filter((r) => r.suffix === ".project");

    if (projectRepos.length === 0) {
      return { success: true, content: "_No projects found._" };
    }

    const lines: string[] = [];
    for (const project of projectRepos) {
      const name = project.name.replace(/\.project$/, "");
      const members = allRepos.filter(
        (r) => r.path !== project.path && r.path.startsWith(project.path + "/")
      );
      lines.push(`- **${name}** (${members.length} repos)`);
      for (const member of members) {
        const suffix = member.suffix ? ` (${member.suffix})` : "";
        lines.push(`  - ${member.name}${suffix}`);
      }
    }

    return { success: true, content: lines.join("\n") };
  }

  private async resolveOrgList(
    params: Record<string, string>
  ): Promise<CmrResolveResult> {
    const service = getOrgService();
    let repos = await service.getAllRepos();

    if (params.suffix) {
      const suffix = params.suffix.startsWith(".") ? params.suffix : `.${params.suffix}`;
      repos = repos.filter((r) => r.suffix === suffix);
    }
    if (params.pattern) {
      const regex = new RegExp(params.pattern);
      repos = repos.filter((r) => regex.test(r.name));
    }

    // Filter out templates by default
    repos = repos.filter((r) => !r.isTemplate);

    if (repos.length === 0) {
      return { success: true, content: "_No repositories found._" };
    }

    const headers = ["Name", "Suffix", "Level", "Path"];
    const rows = repos.map((repo) => [
      repo.name,
      repo.suffix ?? "-",
      String(repo.level),
      repo.path.replace(process.cwd() + "/", ""),
    ]);

    return { success: true, content: mdTable(headers, rows) };
  }

  private async resolveOrgTopic(): Promise<CmrResolveResult> {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const topicRepos = repos.filter((r) => r.suffix === ".topic");

    if (topicRepos.length === 0) {
      return { success: true, content: "_No topic repositories found._" };
    }

    const headers = ["Name", "Level", "Path"];
    const rows = topicRepos.map((repo) => [
      repo.name.replace(".topic", ""),
      String(repo.level),
      repo.path.replace(process.cwd() + "/", ""),
    ]);

    return { success: true, content: mdTable(headers, rows) };
  }

  private async resolveOrgStats(): Promise<CmrResolveResult> {
    const service = getOrgService();
    const stats = await service.getStats();

    const entries: Record<string, string | number> = {
      "Total repositories": stats.totalRepos,
      "Templates": stats.templateCount,
    };
    for (const [suffix, count] of Object.entries(stats.bySuffix)) {
      entries[suffix] = count;
    }
    for (const [level, count] of Object.entries(stats.byLevel)) {
      entries[`Level ${level}`] = count;
    }

    return { success: true, content: mdStats(entries) };
  }

  private async resolveOrgTypes(): Promise<CmrResolveResult> {
    const headers = ["Suffix", "Purpose"];
    const rows = Object.entries(SUFFIX_DESCRIPTIONS).map(([suffix, purpose]) => [
      `\`${suffix}\``,
      purpose,
    ]);

    return { success: true, content: mdTable(headers, rows) };
  }

  private async resolveOrgInheritance(): Promise<CmrResolveResult> {
    const service = getOrgService();
    const repos = await service.getAllRepos();
    const templates = repos.filter((r) => r.isTemplate);

    if (templates.length === 0) {
      return { success: true, content: "_No templates found._" };
    }

    // Build parent→children map from meta.json
    const parentMap = new Map<string, string | null>();
    for (const tmpl of templates) {
      const meta = new SettingsService(tmpl.path).loadMetadata();
      const parent = meta?.repo?.template ?? (meta as Record<string, unknown>)?.template as string | undefined;
      parentMap.set(tmpl.name, parent ?? null);
    }

    // Find root templates (no parent or parent not in list)
    const templateNames = new Set(parentMap.keys());
    const roots = [...templateNames].filter((name) => {
      const parent = parentMap.get(name);
      return !parent || !templateNames.has(parent);
    });

    // Build tree lines
    const lines: string[] = ["```text"];

    const renderChildren = (parentName: string, prefix: string, isLast: boolean) => {
      const children = [...templateNames]
        .filter((name) => parentMap.get(name) === parentName)
        .sort();

      for (let i = 0; i < children.length; i++) {
        const child = children[i]!;
        const last = i === children.length - 1;
        const connector = last ? "└── " : "├── ";
        const childLabel = child.replace(".template", "");
        lines.push(`${prefix}${connector}${childLabel}.template`);
        const nextPrefix = prefix + (last ? "    " : "│   ");
        renderChildren(child, nextPrefix, last);
      }
    };

    for (const root of roots.sort()) {
      const rootLabel = root.replace(".template", "");
      lines.push(`${rootLabel}.template (base)`);
      renderChildren(root, "", true);
    }

    lines.push("```");

    return { success: true, content: lines.join("\n") };
  }

  private async resolveOrgSubmodules(): Promise<CmrResolveResult> {
    const cwd = process.cwd();
    const git = new GitClient(cwd);
    const submodules = await git.listSubmodules();

    if (submodules.length === 0) {
      return { success: true, content: "_No submodules found._" };
    }

    const resolver = new PathResolver();
    const headers = ["Name", "Type", "Path"];
    const rows = submodules.map((sub) => {
      const suffix = resolver.getSuffix(sub.name);
      const displayName = suffix
        ? sub.name.replace(suffix, "")
        : sub.name;
      const typeName = suffix ? suffix.replace(".", "") : "-";
      return [displayName, typeName, `${sub.path}/`];
    });

    return { success: true, content: mdTable(headers, rows) };
  }
}
