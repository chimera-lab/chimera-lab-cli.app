/**
 * PlantUML Generation Utilities
 *
 * Centralized utilities for generating PlantUML diagrams with consistent
 * styling and formatting. Supports component diagrams for document relationships.
 */
export type PlantUMLComponentType = "agent" | "prompt" | "skill" | "knowledge" | "doc";
/**
 * Centralized PlantUML diagram generation.
 */
export declare class PlantUMLGenerator {
    /** All components keyed by component ID */
    private readonly componentMap;
    /** All relationships keyed by deduplicated string key */
    private readonly relationshipMap;
    /** All registered component IDs */
    readonly componentIds: Set<string>;
    /** Map of component_id -> type */
    readonly componentTypes: Map<string, string>;
    /** Map of component_id -> display name */
    readonly componentNames: Map<string, string>;
    /**
     * Add a component to the diagram.
     *
     * @param id - Unique identifier
     * @param name - Display name
     * @param type - Component type (agent, prompt, skill, knowledge, doc)
     */
    addComponent(id: string, name: string, type: string): void;
    /**
     * Add a relationship between two components.
     *
     * Only adds the relationship if both source and destination components exist.
     * If no label provided, uses "{srcName} {dstName}" as default.
     *
     * @param srcId - Source component ID
     * @param dstId - Destination component ID
     * @param label - Relationship label
     */
    addRelationship(srcId: string, dstId: string, label?: string): void;
    /**
     * Generate PlantUML source code.
     *
     * @param title - Diagram title
     * @param showLabels - Whether to show labels on arrows
     * @returns PlantUML source code as string
     */
    generate(title?: string, showLabels?: boolean): string;
    /**
     * Render PlantUML to file or stdout.
     *
     * @param outputPath - Output file path (omit for stdout)
     * @param showLabels - Whether to show labels on arrows
     */
    render(outputPath?: string, showLabels?: boolean): void;
}
//# sourceMappingURL=plantuml-generator.d.ts.map