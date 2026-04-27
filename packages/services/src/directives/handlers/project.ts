import { getOrgService } from "../../org-service.js";
import { SettingsService } from "../../settings-service.js";
import { mdTable } from "../utils.js";
import { defaultRegistry } from "../registry.js";

defaultRegistry.register({
  group: "project",
  subcommand: "list",
  allowedTypes: [".org", ".project"],
  description: "List all project repositories in a table",
  handler: async (_params) => {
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
  },
});

defaultRegistry.register({
  group: "project",
  subcommand: "tree",
  allowedTypes: [".org", ".project"],
  description: "Show project structure as a tree",
  handler: async (_params) => {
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
  },
});
