/**
 * Graph: Agents Relation Command
 *
 * Generates a PlantUML diagram showing relationships between agents,
 * prompts, skills, knowledge, and docs.
 *
 * Usage: cmr utils graph agents relation [agent] [options]
 */

import { Command } from "commander";
import ora from "ora";
import { writeFileSync, mkdirSync } from "node:fs";
import { join, basename, dirname } from "node:path";
import { globSync } from "glob";
import { getPathResolver } from "@chimera-lab/services";
import {
  discoverAgents,
  discoverPrompts,
  discoverSkills,
  discoverKnowledge,
  parseReferences,
} from "@chimera-lab/documents";
import { PlantUMLGenerator } from "@chimera-lab/core";
import { output } from "../../utils/console.js";

// ============================================================================
// Helpers
// ============================================================================

/** Convert a name to a valid PlantUML identifier. */
function sanitizeId(name: string): string {
  return name.replace(/[-. ]/g, "_");
}

// Matches shortcode tokens like :emoji_name:
const SHORTCODE_REGEX = /:[a-z0-9_+\-]+:/gi;
// Matches Unicode emoji characters (broad range)
const UNICODE_EMOJI_REGEX =
  /[\u{1F000}-\u{1FFFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE00}-\u{FEFF}\u{1F300}-\u{1F9FF}]+/gu;
// Matches markdown links: [text](href)
const MD_LINK_REGEX = /\[(?:[^\]]*)\]\(([^)]+)\)/g;

/** Normalize an H2 header text for section matching. */
function normalizeHeader(raw: string): string {
  return raw
    .replace(SHORTCODE_REGEX, "")
    .replace(UNICODE_EMOJI_REGEX, "")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

/**
 * Extract all markdown link hrefs from a named H2 section of markdown content.
 * Returns an empty array if the section is not found.
 */
function parseLinksFromSection(content: string, sectionName: string): string[] {
  const lines = content.split("\n");
  let inSection = false;
  const results: string[] = [];
  const targetNorm = sectionName.toLowerCase();

  for (const line of lines) {
    const h2Match = /^##\s+(.+)$/.exec(line);
    if (h2Match?.[1] !== undefined) {
      const headerText = normalizeHeader(h2Match[1]);
      if (headerText === targetNorm) {
        inSection = true;
        continue;
      }
      if (inSection) break;
      continue;
    }

    if (!inSection) continue;

    MD_LINK_REGEX.lastIndex = 0;
    let m: RegExpExecArray | null;
    while ((m = MD_LINK_REGEX.exec(line)) !== null) {
      const href = m[1];
      if (href !== undefined && href.trim().length > 0) {
        results.push(href.trim());
      }
    }
  }

  return results;
}

/**
 * Given a relative path from a Skills section link (e.g. `../skills/code/SKILL.md`),
 * extract the skill directory name (the segment immediately after "skills").
 */
function extractSkillNameFromPath(href: string): string | null {
  const parts = href.replace(/\\/g, "/").split("/");
  const skillsIdx = parts.findIndex((p) => p === "skills");
  if (skillsIdx === -1 || skillsIdx + 1 >= parts.length) return null;
  return parts[skillsIdx + 1] ?? null;
}

// ============================================================================
// Relationship tracking for filter support
// ============================================================================

interface TrackedRelationship {
  srcId: string;
  dstId: string;
}

/**
 * Wrapper around PlantUMLGenerator that also tracks relationships locally
 * so they can be queried for agent-based filtering.
 */
class TrackingGenerator {
  readonly puml = new PlantUMLGenerator();
  readonly relationships: TrackedRelationship[] = [];

  addComponent(id: string, name: string, type: string): void {
    this.puml.addComponent(id, name, type);
  }

  addRelationship(srcId: string, dstId: string): void {
    this.puml.addRelationship(srcId, dstId);
    // Only track if both components exist (mirrors PlantUMLGenerator logic)
    if (this.puml.componentIds.has(srcId) && this.puml.componentIds.has(dstId)) {
      this.relationships.push({ srcId, dstId });
    }
  }

  /** Compute the set of component IDs reachable from / referencing agentId. */
  relatedTo(agentId: string): Set<string> {
    const related = new Set<string>([agentId]);

    // Upstream: components that point to agentId
    for (const rel of this.relationships) {
      if (rel.dstId === agentId) {
        related.add(rel.srcId);
      }
    }

    // Downstream BFS: agent → skills → knowledge → docs
    const queue = [agentId];
    const visited = new Set<string>();
    while (queue.length > 0) {
      const current = queue.shift()!;
      if (visited.has(current)) continue;
      visited.add(current);

      for (const rel of this.relationships) {
        if (rel.srcId === current && !related.has(rel.dstId)) {
          related.add(rel.dstId);
          queue.push(rel.dstId);
        }
      }
    }

    return related;
  }

  /**
   * Build a new PlantUMLGenerator containing only components/relationships
   * that are in `keepIds`.
   */
  filtered(keepIds: Set<string>): PlantUMLGenerator {
    const filtered = new PlantUMLGenerator();
    for (const id of keepIds) {
      const name = this.puml.componentNames.get(id);
      const type = this.puml.componentTypes.get(id);
      if (name !== undefined && type !== undefined) {
        filtered.addComponent(id, name, type);
      }
    }
    for (const rel of this.relationships) {
      if (keepIds.has(rel.srcId) && keepIds.has(rel.dstId)) {
        filtered.addRelationship(rel.srcId, rel.dstId);
      }
    }
    return filtered;
  }
}

// ============================================================================
// Command
// ============================================================================

export const agentsRelationCommand = new Command("relation")
  .description("Show relationships between agents, prompts, skills, knowledge, and docs")
  .argument("[agent]", "Filter by specific agent name (optional)")
  .option(
    "-o, --output <path>",
    "Output file path (default: docs/diagrams/agents-relation[-{agent}].puml)"
  )
  .option("--arrow-labels", "Show labels on arrows (default: false)", false)
  .action(
    async (
      agentFilter: string | undefined,
      options: { output?: string; arrowLabels: boolean }
    ) => {
      const spinner = ora("Generating agents relation graph...").start();

      try {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();

        if (!repoPath) {
          spinner.fail("Not in a git repository");
          process.exit(1);
        }

        // ----------------------------------------------------------------
        // Determine output path
        // ----------------------------------------------------------------
        let outputPath: string;
        if (options.output) {
          outputPath = options.output;
        } else {
          const filename = agentFilter
            ? `agents-relation-${agentFilter}.puml`
            : "agents-relation.puml";
          outputPath = join(repoPath, "docs", "diagrams", filename);
        }
        mkdirSync(dirname(outputPath), { recursive: true });

        // ----------------------------------------------------------------
        // Initialize tracking generator
        // ----------------------------------------------------------------
        const gen = new TrackingGenerator();

        // ----------------------------------------------------------------
        // PHASE 1: Register all components
        // ----------------------------------------------------------------

        // Agents
        const agents = discoverAgents(repoPath);
        for (const agent of agents) {
          gen.addComponent(sanitizeId(agent.name), agent.name, "agent");
        }

        // Prompts
        const prompts = discoverPrompts(repoPath);
        for (const prompt of prompts) {
          gen.addComponent(sanitizeId(prompt.name), prompt.name, "prompt");
        }

        // Skills
        const skills = discoverSkills(repoPath);
        for (const skill of skills) {
          gen.addComponent(sanitizeId(skill.name), skill.name, "skill");
        }

        // Knowledge
        const knowledgeDocs = discoverKnowledge(repoPath);
        for (const knowledge of knowledgeDocs) {
          gen.addComponent(sanitizeId(knowledge.name), knowledge.name, "knowledge");
        }

        // Docs: docs/**/*.md excluding docs/knowledge/**
        const docFiles = globSync(join(repoPath, "docs/**/*.md"), {
          ignore: [join(repoPath, "docs/knowledge/**")],
        });
        for (const docFile of docFiles) {
          const stem = basename(docFile, ".md");
          gen.addComponent(sanitizeId(stem), stem, "doc");
        }

        // Root-level .md files (README.md, CONTRIBUTING.md, etc.)
        const rootDocs = globSync(join(repoPath, "*.md"));
        for (const docFile of rootDocs) {
          const stem = basename(docFile, ".md");
          gen.addComponent(sanitizeId(stem), stem, "doc");
        }

        // ----------------------------------------------------------------
        // PHASE 2: Build relationships
        // ----------------------------------------------------------------

        // Prompts → Agents (via frontmatter.agent)
        // Prompts → Skills (via frontmatter.skills)
        for (const prompt of prompts) {
          const promptId = sanitizeId(prompt.name);

          if (prompt.agent) {
            gen.addRelationship(promptId, sanitizeId(prompt.agent));
          }

          const skillsField = prompt.frontmatter["skills"];
          const skillsList: string[] = Array.isArray(skillsField)
            ? (skillsField as string[])
            : typeof skillsField === "string"
              ? [skillsField]
              : [];
          for (const skillName of skillsList) {
            gen.addRelationship(promptId, sanitizeId(skillName));
          }
        }

        // Agents → Skills (via ## Skills section links)
        // Agents → Knowledge/Docs (via ## References section links)
        for (const agent of agents) {
          const agentId = sanitizeId(agent.name);

          // Skills section
          const skillLinks = parseLinksFromSection(agent.content, "Skills");
          for (const href of skillLinks) {
            const skillName = extractSkillNameFromPath(href);
            if (skillName) {
              gen.addRelationship(agentId, sanitizeId(skillName));
            }
          }

          // References section
          const refs = parseReferences(agent.content);
          for (const ref of refs) {
            let refName = basename(ref, ".md");
            if (refName.endsWith(".knowledge")) {
              refName = refName.slice(0, -".knowledge".length);
            }
            gen.addRelationship(agentId, sanitizeId(refName));
          }
        }

        // Skills → Knowledge (via ## References section links)
        for (const skill of skills) {
          const skillId = sanitizeId(skill.name);
          const refs = parseReferences(skill.content);
          for (const ref of refs) {
            let refName = basename(ref, ".md");
            if (refName.endsWith(".knowledge")) {
              refName = refName.slice(0, -".knowledge".length);
            }
            gen.addRelationship(skillId, sanitizeId(refName));
          }
        }

        // Knowledge → Docs (via ## References section links)
        for (const knowledge of knowledgeDocs) {
          const knowledgeId = sanitizeId(knowledge.name);
          const refs = parseReferences(knowledge.content);
          for (const ref of refs) {
            let refName = basename(ref, ".md");
            if (refName.endsWith(".knowledge")) {
              refName = refName.slice(0, -".knowledge".length);
            }
            gen.addRelationship(knowledgeId, sanitizeId(refName));
          }
        }

        // ----------------------------------------------------------------
        // Filter by agent (if specified)
        // ----------------------------------------------------------------
        let finalGen = gen.puml;
        let title = "Agents Relation";

        if (agentFilter) {
          const agentId = sanitizeId(agentFilter);

          if (!gen.puml.componentIds.has(agentId)) {
            spinner.fail(`Agent '${agentFilter}' not found`);
            output.error("Available agents:");
            for (const [id, type] of gen.puml.componentTypes) {
              if (type === "agent") {
                console.error(`  - ${gen.puml.componentNames.get(id) ?? id}`);
              }
            }
            process.exit(1);
          }

          const relatedIds = gen.relatedTo(agentId);
          finalGen = gen.filtered(relatedIds);
          title = `Agent Relationships: ${agentFilter}`;
        }

        // ----------------------------------------------------------------
        // Generate PlantUML and write output
        // ----------------------------------------------------------------
        const pumlContent = finalGen.generate(title, options.arrowLabels);
        writeFileSync(outputPath, pumlContent, "utf-8");

        spinner.succeed(`Graph saved to: ${outputPath}`);
      } catch (error) {
        spinner.fail("Failed to generate agents relation graph");
        output.error(String(error));
        process.exit(1);
      }
    }
  );
