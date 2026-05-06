/**
 * Graphviz Generation Utilities
 *
 * Centralized utilities for generating Graphviz DOT graphs with consistent
 * styling and rendering options. Supports DOT source generation and rendering
 * to PNG, SVG, and other formats via the `dot` binary.
 */
import { writeFileSync } from "node:fs";
import { execSync } from "node:child_process";
// ============================================================================
// Styling Constants
// ============================================================================
/** Node styles by repository type */
const NODE_STYLES = {
    template: {
        shape: "box",
        style: "filled,rounded",
        fillcolor: "#E3F2FD",
        color: "#1976D2",
        fontcolor: "#0D47A1",
    },
    topic: {
        shape: "box",
        style: "filled,rounded",
        fillcolor: "#E0F7FA",
        color: "#00ACC1",
        fontcolor: "#006064",
    },
    project: {
        shape: "box",
        style: "filled,rounded",
        fillcolor: "#E8F5E9",
        color: "#43A047",
        fontcolor: "#1B5E20",
    },
    app: {
        shape: "box",
        style: "filled,rounded",
        fillcolor: "#F3E5F5",
        color: "#8E24AA",
        fontcolor: "#4A148C",
    },
    package: {
        shape: "box",
        style: "filled,rounded",
        fillcolor: "#FFF3E0",
        color: "#FB8C00",
        fontcolor: "#E65100",
    },
    default: {
        shape: "box",
        style: "filled,rounded",
        fillcolor: "#F5F5F5",
        color: "#757575",
        fontcolor: "#212121",
    },
};
/** Edge styles by relationship type */
const EDGE_STYLES = {
    hierarchy: {
        color: "#757575",
        style: "solid",
        arrowhead: "normal",
    },
    template: {
        color: "#1976D2",
        style: "dashed",
        arrowhead: "open",
    },
    dependency: {
        color: "#43A047",
        style: "solid",
        arrowhead: "vee",
    },
};
/** Default graph-level attributes */
const GRAPH_ATTRS = {
    rankdir: "TB",
    fontname: "Arial",
    fontsize: "12",
    nodesep: "0.5",
    ranksep: "0.75",
    bgcolor: "transparent",
};
/** Default node attributes */
const NODE_ATTRS = {
    fontname: "Arial",
    fontsize: "11",
    height: "0.5",
    margin: "0.2,0.1",
};
/** Default edge attributes */
const EDGE_ATTRS = {
    fontname: "Arial",
    fontsize: "10",
};
// ============================================================================
// DOT Escaping Helpers
// ============================================================================
function escapeDotId(value) {
    return `"${value.replace(/\\/g, "\\\\").replace(/"/g, '\\"')}"`;
}
function attrsToString(attrs) {
    return Object.entries(attrs)
        .map(([k, v]) => `${k}=${escapeDotId(v)}`)
        .join(" ");
}
// ============================================================================
// GraphvizGenerator (static methods)
// ============================================================================
/**
 * Centralized Graphviz graph generation and rendering.
 */
export class GraphvizGenerator {
    /**
     * Check if the `dot` binary is available in PATH.
     */
    static checkAvailable() {
        try {
            execSync("which dot", { stdio: "ignore" });
            return true;
        }
        catch {
            return false;
        }
    }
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
    static createDigraph(name, comment, graphAttrs, nodeAttrs, edgeAttrs) {
        return {
            name,
            comment,
            graphAttrs: { ...GRAPH_ATTRS, ...graphAttrs },
            nodeAttrs: { ...NODE_ATTRS, ...nodeAttrs },
            edgeAttrs: { ...EDGE_ATTRS, ...edgeAttrs },
            nodes: [],
            edges: [],
        };
    }
    /**
     * Add a styled node to the graph.
     *
     * @param graph - Target DotGraph
     * @param nodeId - Unique node identifier
     * @param label - Node label (defaults to nodeId)
     * @param styleType - Style type key from NODE_STYLES
     * @param shape - Optional shape override
     */
    static addNode(graph, nodeId, label, styleType, shape) {
        const base = NODE_STYLES[styleType] ?? NODE_STYLES["default"] ?? {};
        const attrs = { ...base };
        if (shape !== undefined) {
            attrs["shape"] = shape;
        }
        attrs["label"] = label || nodeId;
        graph.nodes.push({ nodeId, label: label || nodeId, attrs });
    }
    /**
     * Add a styled edge to the graph.
     *
     * @param graph - Target DotGraph
     * @param src - Source node ID
     * @param dst - Destination node ID
     * @param label - Optional edge label
     * @param styleType - Style type key from EDGE_STYLES
     */
    static addEdge(graph, src, dst, label, styleType = "hierarchy") {
        const base = EDGE_STYLES[styleType] ?? EDGE_STYLES["hierarchy"] ?? {};
        const attrs = { ...base };
        if (label !== undefined) {
            attrs["label"] = label;
        }
        graph.edges.push({ src, dst, attrs });
    }
    /**
     * Export graph to DOT source string.
     *
     * @param graph - DotGraph to serialize
     * @returns DOT source code as string
     */
    static toDot(graph) {
        const lines = [];
        if (graph.comment) {
            lines.push(`// ${graph.comment}`);
        }
        lines.push(`digraph ${escapeDotId(graph.name)} {`);
        // Graph attributes
        if (Object.keys(graph.graphAttrs).length > 0) {
            lines.push(`  graph [${attrsToString(graph.graphAttrs)}]`);
        }
        // Default node attributes
        if (Object.keys(graph.nodeAttrs).length > 0) {
            lines.push(`  node [${attrsToString(graph.nodeAttrs)}]`);
        }
        // Default edge attributes
        if (Object.keys(graph.edgeAttrs).length > 0) {
            lines.push(`  edge [${attrsToString(graph.edgeAttrs)}]`);
        }
        if (graph.nodes.length > 0 || graph.edges.length > 0) {
            lines.push("");
        }
        // Nodes
        for (const node of graph.nodes) {
            const attrStr = attrsToString(node.attrs);
            lines.push(`  ${escapeDotId(node.nodeId)} [${attrStr}]`);
        }
        if (graph.nodes.length > 0 && graph.edges.length > 0) {
            lines.push("");
        }
        // Edges
        for (const edge of graph.edges) {
            const attrStr = attrsToString(edge.attrs);
            const attrPart = attrStr ? ` [${attrStr}]` : "";
            lines.push(`  ${escapeDotId(edge.src)} -> ${escapeDotId(edge.dst)}${attrPart}`);
        }
        lines.push("}");
        return lines.join("\n");
    }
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
    static render(graph, format, outputPath) {
        const dotSource = GraphvizGenerator.toDot(graph);
        if (format === "dot") {
            if (outputPath) {
                writeFileSync(outputPath, dotSource, "utf8");
            }
            else {
                process.stdout.write(dotSource + "\n");
            }
            return;
        }
        // PNG or SVG — requires `dot` binary
        if (outputPath) {
            const escaped = outputPath.replace(/'/g, "'\\''");
            execSync(`dot -T${format} -o '${escaped}'`, { input: dotSource });
        }
        else {
            const result = execSync(`dot -T${format}`, { input: dotSource });
            process.stdout.write(result);
        }
    }
    /**
     * Determine style type based on repository template name.
     *
     * @param templateName - Repository template name or suffix
     * @returns Style type key (template, topic, project, app, package, default)
     */
    static getRepoStyleType(templateName) {
        if (!templateName)
            return "default";
        const lower = templateName.toLowerCase();
        if (lower.includes("template"))
            return "template";
        if (lower.includes("topic"))
            return "topic";
        if (lower.includes("project"))
            return "project";
        if (lower.includes("app"))
            return "app";
        if (lower.includes("package"))
            return "package";
        return "default";
    }
}
//# sourceMappingURL=graphviz-generator.js.map