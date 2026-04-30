import { describe, expect, it } from "vitest";
import { PlantUMLGenerator } from "./plantuml-generator.js";

describe("PlantUMLGenerator", () => {
  describe("addComponent", () => {
    it("stores component id, type, and name", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");

      expect(gen.componentIds.has("a1")).toBe(true);
      expect(gen.componentTypes.get("a1")).toBe("agent");
      expect(gen.componentNames.get("a1")).toBe("AgentOne");
    });

    it("stores multiple components independently", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addComponent("p1", "PromptOne", "prompt");

      expect(gen.componentIds.size).toBe(2);
      expect(gen.componentNames.get("p1")).toBe("PromptOne");
    });
  });

  describe("addRelationship", () => {
    it("does not add relationship when src is not registered", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addRelationship("unknown", "a1", "uses");

      const output = gen.generate();
      expect(output).not.toContain("unknown");
    });

    it("does not add relationship when dst is not registered", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addRelationship("a1", "unknown", "uses");

      const output = gen.generate();
      expect(output).not.toContain("unknown");
    });

    it("adds relationship when both components are registered", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addComponent("p1", "PromptOne", "prompt");
      gen.addRelationship("a1", "p1", "uses");

      const output = gen.generate();
      expect(output).toContain("a1");
      expect(output).toContain("p1");
    });

    it("defaults label to '{srcName} {dstName}' when no label is provided", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addComponent("p1", "PromptOne", "prompt");
      gen.addRelationship("a1", "p1");

      const output = gen.generate();
      expect(output).toContain("AgentOne PromptOne");
    });

    it("uses provided label when given", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addComponent("p1", "PromptOne", "prompt");
      gen.addRelationship("a1", "p1", "activates");

      const output = gen.generate();
      expect(output).toContain("activates");
    });
  });

  describe("generate()", () => {
    it("includes @startuml and @enduml", () => {
      const gen = new PlantUMLGenerator();
      const output = gen.generate();

      expect(output).toContain("@startuml");
      expect(output).toContain("@enduml");
    });

    it("includes skinparam linetype ortho when showLabels=false", () => {
      const gen = new PlantUMLGenerator();
      const output = gen.generate("Title", false);

      expect(output).toContain("skinparam linetype ortho");
    });

    it("does not include skinparam linetype ortho when showLabels=true", () => {
      const gen = new PlantUMLGenerator();
      const output = gen.generate("Title", true);

      expect(output).not.toContain("skinparam linetype ortho");
    });

    it("outputs registered components in diagram body", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addComponent("s1", "SkillOne", "skill");
      const output = gen.generate();

      expect(output).toContain('"AgentOne"');
      expect(output).toContain('"SkillOne"');
    });

    it("outputs relationships between registered components", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addComponent("s1", "SkillOne", "skill");
      gen.addRelationship("a1", "s1", "uses");
      const output = gen.generate();

      expect(output).toContain("a1");
      expect(output).toContain("s1");
      expect(output).toContain("uses");
    });

    it("omits relationship arrows when showLabels=false", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      gen.addComponent("s1", "SkillOne", "skill");
      gen.addRelationship("a1", "s1", "uses");
      const output = gen.generate("Title", false);

      // Arrow should be present but without the label text
      expect(output).toContain("a1 -[");
      expect(output).toContain("]-> s1");
      expect(output).not.toContain(": uses");
    });

    it("only includes relationships whose both src and dst are registered", () => {
      const gen = new PlantUMLGenerator();
      gen.addComponent("a1", "AgentOne", "agent");
      // Attempt to add a relationship where dst 'x1' is not registered
      gen.addRelationship("a1", "x1", "uses");
      const output = gen.generate();

      expect(output).not.toContain("x1");
      expect(output).not.toContain("uses");
    });
  });
});
