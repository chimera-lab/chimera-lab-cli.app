/**
 * PlantUML Generation Utilities
 *
 * Centralized utilities for generating PlantUML diagrams with consistent
 * styling and formatting. Supports component diagrams for document relationships.
 */
import { writeFileSync } from "node:fs";
// ============================================================================
// PlantUMLGenerator Class
// ============================================================================
/**
 * Centralized PlantUML diagram generation.
 */
export class PlantUMLGenerator {
    /** All components keyed by component ID */
    componentMap = new Map();
    /** All relationships keyed by deduplicated string key */
    relationshipMap = new Map();
    /** All registered component IDs */
    componentIds = new Set();
    /** Map of component_id -> type */
    componentTypes = new Map();
    /** Map of component_id -> display name */
    componentNames = new Map();
    /**
     * Add a component to the diagram.
     *
     * @param id - Unique identifier
     * @param name - Display name
     * @param type - Component type (agent, prompt, skill, knowledge, doc)
     */
    addComponent(id, name, type) {
        this.componentMap.set(id, { id, name, type });
        this.componentIds.add(id);
        this.componentTypes.set(id, type);
        this.componentNames.set(id, name);
    }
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
    addRelationship(srcId, dstId, label = "") {
        if (!this.componentIds.has(srcId) || !this.componentIds.has(dstId)) {
            return;
        }
        const resolvedLabel = label ||
            `${this.componentNames.get(srcId) ?? srcId} ${this.componentNames.get(dstId) ?? dstId}`;
        const key = `${srcId}|${dstId}|${resolvedLabel}`;
        this.relationshipMap.set(key, { srcId, dstId, label: resolvedLabel });
    }
    /**
     * Generate PlantUML source code.
     *
     * @param title - Diagram title
     * @param showLabels - Whether to show labels on arrows
     * @returns PlantUML source code as string
     */
    generate(title = "Document Relationships", showLabels = true) {
        const lines = ["@startuml", `title ${title}`, ""];
        if (!showLabels) {
            lines.push("skinparam linetype ortho", "");
        }
        lines.push("' Primary and Secondary Color Scheme with High Contrast", "!define AGENT_COLOR #BBDEFB", "!define PROMPT_COLOR #E1BEE7", "!define SKILL_COLOR #FFE0B2", "!define KNOWLEDGE_COLOR #C8E6C9", "!define DOC_COLOR #FFCDD2", "", "!define AGENT_ARROW #1976D2", "!define PROMPT_ARROW #7B1FA2", "!define SKILL_ARROW #F57C00", "!define KNOWLEDGE_ARROW #388E3C", "!define DOC_ARROW #D32F2F", "", "skinparam component {", "  BorderColor #424242", "  FontName Arial", "  FontSize 11", "}", "", "skinparam package {", "  BackgroundColor<<agents>> #BBDEFB", "  BackgroundColor<<prompts>> #E1BEE7", "  BackgroundColor<<skills>> #FFE0B2", "  BackgroundColor<<knowledge>> #C8E6C9", "  BackgroundColor<<docs>> #FFCDD2", "  BorderColor #616161", "  FontStyle bold", "}", "");
        // Group components by type (sorted by ID for deterministic output)
        const agents = [];
        const prompts = [];
        const skills = [];
        const knowledge = [];
        const docs = [];
        const sorted = [...this.componentMap.values()].sort((a, b) => a.id.localeCompare(b.id));
        for (const entry of sorted) {
            switch (entry.type) {
                case "agent":
                    agents.push(entry);
                    break;
                case "prompt":
                    prompts.push(entry);
                    break;
                case "skill":
                    skills.push(entry);
                    break;
                case "knowledge":
                    knowledge.push(entry);
                    break;
                case "doc":
                    docs.push(entry);
                    break;
            }
        }
        const addPackage = (label, stereotype, color, entries) => {
            if (entries.length === 0)
                return;
            lines.push(`package "${label}" <<${stereotype}>> {`);
            for (const e of entries) {
                lines.push(`  component "${e.name}" as ${e.id} ${color}`);
            }
            lines.push("}", "");
        };
        addPackage("Agents", "agents", "AGENT_COLOR", agents);
        addPackage("Prompts", "prompts", "PROMPT_COLOR", prompts);
        addPackage("Skills", "skills", "SKILL_COLOR", skills);
        addPackage("Knowledge", "knowledge", "KNOWLEDGE_COLOR", knowledge);
        addPackage("Documentation", "docs", "DOC_COLOR", docs);
        // Add relationships with colored arrows based on origin type
        if (this.relationshipMap.size > 0) {
            lines.push("' Relationships");
            const typeToArrow = {
                agent: "AGENT_ARROW",
                prompt: "PROMPT_ARROW",
                skill: "SKILL_ARROW",
                knowledge: "KNOWLEDGE_ARROW",
                doc: "DOC_ARROW",
            };
            const sortedRels = [...this.relationshipMap.values()].sort((a, b) => `${a.srcId}|${a.dstId}`.localeCompare(`${b.srcId}|${b.dstId}`));
            for (const rel of sortedRels) {
                const srcType = this.componentTypes.get(rel.srcId) ?? "agent";
                const arrowColor = typeToArrow[srcType] ?? "AGENT_ARROW";
                if (showLabels && rel.label) {
                    lines.push(`${rel.srcId} -[${arrowColor}]-> ${rel.dstId} : ${rel.label}`);
                }
                else {
                    lines.push(`${rel.srcId} -[${arrowColor}]-> ${rel.dstId}`);
                }
            }
            lines.push("");
        }
        lines.push("@enduml");
        return lines.join("\n");
    }
    /**
     * Render PlantUML to file or stdout.
     *
     * @param outputPath - Output file path (omit for stdout)
     * @param showLabels - Whether to show labels on arrows
     */
    render(outputPath, showLabels = true) {
        const source = this.generate(undefined, showLabels);
        if (outputPath) {
            writeFileSync(outputPath, source, "utf8");
        }
        else {
            process.stdout.write(source + "\n");
        }
    }
}
//# sourceMappingURL=plantuml-generator.js.map