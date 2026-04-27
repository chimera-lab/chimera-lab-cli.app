import { defaultRegistry } from "../registry.js";
import { inferTechStack } from "../../inference/tech-stack-inferrer.js";
import { mdTable } from "../utils.js";
import { getPathResolver } from "../../path-resolver.js";

// app.tech-stack — detect tech stack from marker files
defaultRegistry.register({
  group: "app",
  subcommand: "tech-stack",
  allowedTypes: [".app", ".package", ".scaffold"],
  description: "Technology stack inferred from project files",
  handler: async (_params) => {
    const resolver = getPathResolver();
    const repoPath = await resolver.getRepoPath();
    if (!repoPath) return { success: false, error: "Not in a git repository" };

    const stack = inferTechStack(repoPath);
    if (stack.length === 0) return { success: true, content: "_No recognizable tech stack detected._" };

    const headers = ["Technology", "Category", "Version"];
    const rows = stack.map((e) => [e.name, e.category, e.version ?? "-"]);
    return { success: true, content: mdTable(headers, rows) };
  },
});
