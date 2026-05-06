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
export declare function buildTopicTree(allRepos: RepoModel[]): TopicTreeNode[];
/**
 * Render a topic tree as markdown lines.
 */
export declare function renderTopicTree(nodes: TopicTreeNode[], prefix?: string): string[];
//# sourceMappingURL=topic-tree.d.ts.map