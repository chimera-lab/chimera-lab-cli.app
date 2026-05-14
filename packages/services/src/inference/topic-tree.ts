import type { RepoModel } from "@chimera-lab/core";

export interface TopicTreeNode {
  name: string;
  path: string;
  level: number;
  children: TopicTreeNode[];
  /** Non-topic repos directly inside this topic (e.g. .app, .project) */
  leafRepos: RepoModel[];
}

/**
 * Build a topic tree from all repos.
 * A topic node's children are repos whose path starts with the topic's path + "/".
 */
export function buildTopicTree(allRepos: RepoModel[]): TopicTreeNode[] {
  const topics = allRepos
    .filter((r) => r.suffix === ".topic")
    .sort((a, b) => a.level - b.level || a.name.localeCompare(b.name));
  const nonTopics = allRepos.filter((r) => r.suffix !== ".topic" && !r.isTemplate);

  const nodeMap = new Map<string, TopicTreeNode>();

  for (const topic of topics) {
    nodeMap.set(topic.path, {
      name: topic.name.replace(/\.topic$/, ""),
      path: topic.path,
      level: topic.level,
      children: [],
      leafRepos: nonTopics.filter((r) => {
        const parent = r.path.split("/").slice(0, -1).join("/");
        return parent === topic.path;
      }),
    });
  }

  // Wire up parent-child relationships
  const roots: TopicTreeNode[] = [];
  for (const topic of topics) {
    const node = nodeMap.get(topic.path)!;
    const parentPath = topic.path.split("/").slice(0, -1).join("/");
    const parent = nodeMap.get(parentPath);
    if (parent) {
      parent.children.push(node);
    } else {
      roots.push(node);
    }
  }

  return roots;
}

/**
 * Render a topic tree as markdown lines.
 */
export function renderTopicTree(nodes: TopicTreeNode[], prefix = ""): string[] {
  const lines: string[] = [];
  for (let i = 0; i < nodes.length; i++) {
    const node = nodes[i]!;
    const last = i === nodes.length - 1;
    const connector = prefix === "" ? "" : last ? "└── " : "├── ";
    const childPrefix = prefix === "" ? "" : last ? "    " : "│   ";
    lines.push(`${prefix}${connector}**${node.name}**`);
    // Leaf repos
    for (const leaf of node.leafRepos) {
      const leafSuffix = leaf.suffix ? ` *(${leaf.suffix.replace(".", "")})*` : "";
      lines.push(
        `${prefix}${childPrefix}  - ${leaf.name.replace(leaf.suffix ?? "", "")}${leafSuffix}`
      );
    }
    // Child topics
    if (node.children.length > 0) {
      lines.push(...renderTopicTree(node.children, prefix + childPrefix));
    }
  }
  return lines;
}
