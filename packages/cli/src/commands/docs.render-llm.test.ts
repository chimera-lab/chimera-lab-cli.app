import { beforeEach, describe, expect, it, vi } from "vitest";

const completeMock = vi.fn();
const getLLMBackendMock = vi.fn();
const buildContextMock = vi.fn();

vi.mock("@chimera-lab/services", async () => {
  const actual = await vi.importActual<typeof import("@chimera-lab/services")>(
    "@chimera-lab/services"
  );

  class MockContextBuilder {
    constructor(_cwd: string) { }

    buildContext(directive: { prompt: string }) {
      return buildContextMock(directive);
    }
  }

  return {
    ...actual,
    ContextBuilder: MockContextBuilder,
    getLLMBackend: getLLMBackendMock,
  };
});

describe("renderLLMDirectives", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    buildContextMock.mockImplementation((directive: { prompt: string }) => ({
      references: [],
      context: [],
      combinedContext: `ctx:${directive.prompt}`,
    }));
    getLLMBackendMock.mockResolvedValue({
      name: "mock-backend",
      complete: completeMock,
    });
  });

  it("processes pending directives and marks them as applied", async () => {
    completeMock.mockResolvedValue({ success: true, content: "Generated content" });
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      "before\n<!-- llm<write summary> -->\nafter\n",
      process.cwd()
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain("<!-- llm<write summary;applied> -->");
    expect(result.content).toContain("Generated content");
    expect(result.content).not.toContain("<!-- llm<write summary> -->");
    expect(completeMock).toHaveBeenCalledTimes(1);
  });

  it("skips already applied directives when overwrite is disabled", async () => {
    completeMock.mockResolvedValue({ success: true, content: "New content" });
    const { renderLLMDirectives } = await import("./docs.js");

    const input = "<!-- llm<existing;applied> -->\n\nOld content\n";
    const result = await renderLLMDirectives(input, process.cwd());

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toBe(input);
    expect(completeMock).not.toHaveBeenCalled();
  });

  it("reprocesses already applied directives when overwrite is enabled", async () => {
    completeMock.mockResolvedValue({ success: true, content: "Regenerated content" });
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      "<!-- llm<existing;applied> -->\n",
      process.cwd(),
      { overwriteApplied: true }
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain("<!-- llm<existing;applied> -->");
    expect(result.content).toContain("Regenerated content");
    expect(completeMock).toHaveBeenCalledTimes(1);
  });

  it("marks unresolved when backend is unavailable", async () => {
    getLLMBackendMock.mockRejectedValue(new Error("backend down"));
    const onUnresolved = vi.fn();
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      "<!-- llm<write summary> -->\n",
      process.cwd(),
      { onUnresolved }
    );

    expect(result.hasUnresolved).toBe(true);
    expect(result.content).toContain("<!-- llm<write summary> -->");
    expect(onUnresolved).toHaveBeenCalledWith("LLM backend unavailable", "backend down");
  });
});
