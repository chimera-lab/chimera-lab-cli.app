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

describe("ConfigService llm and display", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // Clear static caches between tests
    (ConfigService as unknown as { settingsCache: Map<string, unknown> }).settingsCache = new Map();
  });

  it("returns header prompt from settings", () => {
    mockReadFile.mockReturnValue({
      data: {
        llm: {
          headerPrompts: {
            Overview: "Write a concise overview paragraph.",
            Technologies: "List key technologies.",
          },
        },
      },
      raw: {},
    } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    expect(service.getHeaderPrompt("Overview")).toBe("Write a concise overview paragraph.");
    expect(service.getHeaderPrompt("Technologies")).toBe("List key technologies.");
    expect(service.getHeaderPrompt("Unknown")).toBeUndefined();
  });

  it("returns undefined header prompt when no llm settings", () => {
    mockReadFile.mockReturnValue({
      data: { version: 1 },
      raw: {},
    } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    expect(service.getHeaderPrompt("Overview")).toBeUndefined();
  });

  it("returns display colors from settings", () => {
    mockReadFile.mockReturnValue({
      data: {
        display: {
          colors: { h1: "bold.yellow", code: "green" },
        },
      },
      raw: {},
    } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    expect(service.loadConfig()?.display?.colors).toEqual({ h1: "bold.yellow", code: "green" });
  });

  it("returns empty colors when no display settings", () => {
    mockReadFile.mockReturnValue({
      data: { version: 1 },
      raw: {},
    } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    expect(service.loadConfig()?.display?.colors).toBeUndefined();
  });

  it("minimizes settings including llm and display", () => {
    mockReadFile.mockReturnValue({ data: null, raw: {} } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    const minimized = service.minimizeConfig({
      llm: { headerPrompts: { Overview: "test" } },
      display: { colors: { h1: "bold.cyan" } },
    });

    expect(minimized.llm).toEqual({ headerPrompts: { Overview: "test" } });
    expect(minimized.display).toEqual({ colors: { h1: "bold.cyan" } });
  });

  it("minimizes settings omitting empty llm and display", () => {
    mockReadFile.mockReturnValue({ data: null, raw: {} } as JsonReadResult<RepoConfig>);

    const service = new ConfigService("/fake/repo");
    const minimized = service.minimizeConfig({
      llm: { headerPrompts: {} },
      display: { colors: {} },
    });

    expect(minimized.llm).toBeUndefined();
    expect(minimized.display).toBeUndefined();
  });
});
