/**
 * cd command
 *
 * Fuzzy navigation to repositories within the organization.
 */

import { Command } from "commander";
import type { RepoModel } from "@chimera-lab/core";
import { getPathResolver, OrgService } from "@chimera-lab/services";
import { output } from "../utils/console.js";

/**
 * Simple fuzzy search - matches if query words appear in name
 */
function fuzzyMatch(query: string, name: string): number {
  const queryLower = query.toLowerCase();
  const nameLower = name.toLowerCase();

  // Exact match
  if (nameLower === queryLower) return 100;

  // Starts with query
  if (nameLower.startsWith(queryLower)) return 90;

  // Contains query
  if (nameLower.includes(queryLower)) return 70;

  // All query characters appear in order
  let queryIdx = 0;
  for (const char of nameLower) {
    if (char === queryLower[queryIdx]) {
      queryIdx++;
      if (queryIdx === queryLower.length) return 50;
    }
  }

  return 0;
}

export const cdCommand = new Command("cd")
  .description("Navigate to a repository (fuzzy search)")
  .argument("<query>", "Repository name or partial match")
  .option("--list", "List matching repositories instead of navigating")
  .action(async (query: string, options: { list?: boolean }) => {
    const resolver = getPathResolver();
    const orgPath = await resolver.getOrgPath();

    if (!orgPath) {
      output.error("Could not find organization root");
      process.exit(1);
    }

    const orgService = new OrgService(resolver);
    const repos = await orgService.getAllRepos();

    if (repos.length === 0) {
      output.error("No repositories found in organization");
      process.exit(1);
    }

    // Score and sort repositories
    const scored = repos
      .map((repo: RepoModel) => ({
        repo,
        score: fuzzyMatch(query, repo.name),
      }))
      .filter((r: { repo: RepoModel; score: number }) => r.score > 0)
      .sort(
        (a: { repo: RepoModel; score: number }, b: { repo: RepoModel; score: number }) =>
          b.score - a.score
      );

    if (scored.length === 0) {
      output.error(`No repositories matching "${query}"`);
      process.exit(1);
    }

    if (options.list) {
      output.heading(`Matching repositories (${scored.length})`);
      process.stdout.write("\n");
      for (const { repo, score } of scored.slice(0, 10)) {
        process.stdout.write(`  ${repo.name} (${score}%)\n`);
      }
      return;
    }

    const best = scored[0]!;

    // Output path for shell integration
    // Usage: cd $(cmr cd <query>)
    process.stdout.write(best.repo.path + "\n");
  });
