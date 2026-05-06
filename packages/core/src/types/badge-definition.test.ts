import { describe, expect, it } from "vitest";
import { BadgeDefinitionSchema } from "./config.js";

describe("BadgeDefinitionSchema", () => {
  it("accepts a minimal valid badge (name + provider + message)", () => {
    const result = BadgeDefinitionSchema.safeParse({
      name: "version",
      provider: "shields.io",
      message: "1.0.0",
    });
    expect(result.success).toBe(true);
  });

  it("accepts a full badge definition with all optional fields", () => {
    const result = BadgeDefinitionSchema.safeParse({
      name: "version",
      provider: "shields.io",
      label: "release",
      message: "1.0.0",
      color: "blue",
      style: "flat-square",
      link: "https://example.com",
      alt: "release 1.0.0",
    });
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.name).toBe("version");
      expect(result.data.style).toBe("flat-square");
      expect(result.data.link).toBe("https://example.com");
    }
  });

  it("rejects badge missing name", () => {
    const result = BadgeDefinitionSchema.safeParse({
      provider: "shields.io",
      message: "1.0.0",
    });
    expect(result.success).toBe(false);
  });

  it("accepts badge without message (message is optional)", () => {
    const result = BadgeDefinitionSchema.safeParse({
      name: "version",
      provider: "shields.io",
    });
    expect(result.success).toBe(true);
  });

  it("rejects badge missing provider", () => {
    const result = BadgeDefinitionSchema.safeParse({
      name: "version",
      message: "1.0.0",
    });
    expect(result.success).toBe(false);
  });

  it("rejects badge with invalid provider", () => {
    const result = BadgeDefinitionSchema.safeParse({
      name: "version",
      provider: "badginator",
      message: "1.0.0",
    });
    expect(result.success).toBe(false);
  });

  it("rejects badge with invalid style", () => {
    const result = BadgeDefinitionSchema.safeParse({
      name: "version",
      provider: "shields.io",
      message: "1.0.0",
      style: "rounded",
    });
    expect(result.success).toBe(false);
  });

  it("rejects badge with invalid link URL", () => {
    const result = BadgeDefinitionSchema.safeParse({
      name: "version",
      provider: "shields.io",
      message: "1.0.0",
      link: "not-a-url",
    });
    expect(result.success).toBe(false);
  });
});
