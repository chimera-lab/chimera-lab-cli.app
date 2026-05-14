/**
 * Tests for ConfigService legacy vars normalisation.
 *
 * When a config.json contains vars in the legacy Record<string,string> format,
 * loadConfig() must convert it to the canonical VarDefinition[] format before
 * returning, so callers never see the old shape.
 */

import { describe, expect, it, vi, beforeEach } from "vitest";

vi.mock("node:fs", () => ({
  existsSync: vi.fn(() => true),
  statSync: vi.fn(() => ({ mtimeMs: Date.now() })),
  mkdirSync: vi.fn(),
}));

vi.mock("./json-io.js", () => ({
  readValidatedJsonFile: vi.fn(),
  writeJsonFile: vi.fn(() => ({ success: true })),
}));

import type { RepoConfig } from "@chimera-lab/core";
import { ConfigService } from "./config-service.js";
import { readValidatedJsonFile } from "./json-io.js";
import type { JsonReadResult } from "./json-io.js";

const mockReadFile = vi.mocked(readValidatedJsonFile);

describe("ConfigService vars normalisation", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // Clear static cache between tests
    (ConfigService as unknown as { settingsCache: Map<string, unknown> }).settingsCache = new Map();
  });

  it("normalises legacy vars Record format to VarDefinition[]", () => {
    mockReadFile.mockReturnValue({
      data: null,
      raw: { vars: { "some-key": "some-value" } },
      error: {
        code: "validation-failed",
        path: "/fake/repo/.chimera-lab/config.json",
        message: "Schema validation failed",
        issues: [],
      },
    } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    const result = service.loadConfig();

    expect(result?.vars).toEqual([{ key: "some-key", value: "some-value" }]);
  });

  it("normalises multiple legacy vars entries preserving all keys", () => {
    mockReadFile.mockReturnValue({
      data: null,
      raw: {
        vars: {
          "org.author.name": "Alice",
          "org.contacts.email.security": "security@example.com",
        },
      },
      error: {
        code: "validation-failed",
        path: "/fake/repo/.chimera-lab/config.json",
        message: "Schema validation failed",
        issues: [],
      },
    } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    const result = service.loadConfig();

    expect(result?.vars).toHaveLength(2);
    expect(result?.vars).toContainEqual({ key: "org.author.name", value: "Alice" });
    expect(result?.vars).toContainEqual({
      key: "org.contacts.email.security",
      value: "security@example.com",
    });
  });

  it("passes through already-valid VarDefinition[] without modification", () => {
    mockReadFile.mockReturnValue({
      data: { vars: [{ key: "org.author.name", value: "Bob" }] },
      raw: { vars: [{ key: "org.author.name", value: "Bob" }] },
    } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    const result = service.loadConfig();

    expect(result?.vars).toEqual([{ key: "org.author.name", value: "Bob" }]);
  });
});
