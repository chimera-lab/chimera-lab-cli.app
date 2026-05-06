/**
 * Graphviz Generation Utilities
 *
 * Centralized utilities for generating Graphviz DOT graphs with consistent
 * styling and rendering options. Supports DOT source generation and rendering
 * to PNG, SVG, and other formats via the `dot` binary.
 */
export interface DotNode {
    nodeId: string;
    label: string;
    attrs: Record<string, string>;
}
export interface DotEdge {
    src: string;
    dst: string;
    attrs: Record<string, string>;
}
export interface DotGraph {
    name: string;
    comment?: string;
    graphAttrs: Record<string, string>;
    nodeAttrs: Record<string, string>;
    edgeAttrs: Record<string, string>;
    nodes: DotNode[];
    edges: DotEdge[];
}
export type RenderFormat = "dot" | "png" | "svg";
/**
 * Centralized Graphviz graph generation and rendering.
 */
export declare class GraphvizGenerator {
    /**
     * Check if the `dot` binary is available in PATH.
     */
    static checkAvailable(): boolean;
    /**
     * Create a new directed graph with default attributes.
     *
     * @param name - Graph name
     * @param comment - Optional comment (written as DOT comment)
     * @param graphAttrs - Graph-level attribute overrides
     * @param nodeAttrs - Default node attribute overrides
     * @param edgeAttrs - Default edge attribute overrides
     * @returns Mutable DotGraph object
     */
    static createDigraph(name: string, comment?: string, graphAttrs?: Record<string, string>, nodeAttrs?: Record<string, string>, edgeAttrs?: Record<string, string>): DotGraph;
    /**
     * Add a styled node to the graph.
     *
     * @param graph - Target DotGraph
     * @param nodeId - Unique node identifier
     * @param label - Node label (defaults to nodeId)
     * @param styleType - Style type key from NODE_STYLES
     * @param shape - Optional shape override
     */
    static addNode(graph: DotGraph, nodeId: string, label: string, styleType: string, shape?: string): void;
    /**
     * Add a styled edge to the graph.
     *
     * @param graph - Target DotGraph
     * @param src - Source node ID
     * @param dst - Destination node ID
     * @param label - Optional edge label
     * @param styleType - Style type key from EDGE_STYLES
     */
    static addEdge(graph: DotGraph, src: string, dst: string, label?: string, styleType?: string): void;
    /**
     * Export graph to DOT source string.
     *
     * @param graph - DotGraph to serialize
     * @returns DOT source code as string
     */
    static toDot(graph: DotGraph): string;
    /**
     * Render the graph to DOT, PNG, or SVG.
     *
     * - `"dot"`: writes/prints the DOT source string
     * - `"png"` / `"svg"`: shells out to `dot` binary
     *
     * @param graph - DotGraph to render
     * @param format - Output format
     * @param outputPath - Output file path (omit to print to stdout)
     */
    static render(graph: DotGraph, format: RenderFormat, outputPath?: string): void;
    /**
     * Determine style type based on repository template name.
     *
     * @param templateName - Repository template name or suffix
     * @returns Style type key (template, topic, project, app, package, default)
     */
    static getRepoStyleType(templateName: string): string;
}
//# sourceMappingURL=graphviz-generator.d.ts.map