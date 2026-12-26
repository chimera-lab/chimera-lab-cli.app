import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

const completeMock = vi.fn();
const getLLMBackendMock = vi.fn();
const buildCodebaseContextMock = vi.fn();

vi.mock("@chimera-lab/services", async () => {
  const actual =
    await vi.importActual<typeof import("@chimera-lab/services")>("@chimera-lab/services");

  class MockContextBuilder {
    constructor(_cwd: string) {}

    buildCodebaseContext(): unknown {
      return buildCodebaseContextMock();
    }
  }

  return {
    ...actual,
    ContextBuilder: MockContextBuilder,
    getLLMBackend: getLLMBackendMock,
  };
});

describe("renderLLMDirectives", () => {
  // The first import of ./docs.js pulls in the real services package, which can
  // exceed the default 5s hook/test timeout under parallel load. Preload it once
  // here (with a generous timeout) so individual tests only measure rendering.
  beforeAll(async () => {
    await import("./docs.js");
  }, 30_000);

  beforeEach(() => {
    // Reset call history and queued responses so no state leaks between tests.
    vi.clearAllMocks();
    completeMock.mockReset();
    getLLMBackendMock.mockReset();
    buildCodebaseContextMock.mockReturnValue("codebase-context");
    getLLMBackendMock.mockResolvedValue({
      name: "mock-backend",
      complete: completeMock,
    });
  });

  it("sends a single batch call and marks all pending directives as applied", async () => {
    completeMock.mockResolvedValue({ success: true, content: '{"0":"Generated content"}' });
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      'before\n<!-- <llm prompt="write summary"> --><!-- </llm> -->\nafter\n',
      process.cwd()
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain('<!-- <llm prompt="write summary" applied>');
    expect(result.content).toContain("Generated content");
    expect(result.content).not.toContain('<!-- <llm prompt="write summary"> --><!-- </llm> -->');
    // Batch: exactly one LLM call regardless of directive count
    expect(completeMock).toHaveBeenCalledTimes(1);
  });

  it("sends one call for multiple pending directives", async () => {
    completeMock.mockResolvedValue({
      success: true,
      content: '{"0":"Content for overview","1":"Content for install"}',
    });
    const { renderLLMDirectives } = await import("./docs.js");

    const input = [
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->',
      '<!-- <llm prompt="Installation"> --><!-- </llm> -->',
    ].join("\n");

    const result = await renderLLMDirectives(input, process.cwd());

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain("Content for overview");
    expect(result.content).toContain("Content for install");
    // Still only one batch call
    expect(completeMock).toHaveBeenCalledTimes(1);
  });

  it("skips already applied directives when overwrite is disabled", async () => {
    completeMock.mockResolvedValue({ success: true, content: '{"0":"New content"}' });
    const { renderLLMDirectives } = await import("./docs.js");

    const input = '<!-- <llm prompt="existing" applied> -->\n\nOld content\n\n<!-- </llm> -->\n';
    const result = await renderLLMDirectives(input, process.cwd());

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toBe(input);
    expect(completeMock).not.toHaveBeenCalled();
  });

  it("reprocesses already applied directives when overwrite is enabled", async () => {
    completeMock.mockResolvedValue({ success: true, content: '{"0":"Regenerated content"}' });
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="existing" applied> --><!-- </llm> -->\n',
      process.cwd(),
      { overwriteApplied: true }
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain('<!-- <llm prompt="existing" applied>');
    expect(result.content).toContain("Regenerated content");
    expect(completeMock).toHaveBeenCalledTimes(1);
  });

  it("removes old content block when overwriting an applied directive", async () => {
    completeMock.mockResolvedValue({ success: true, content: '{"0":"Fresh content"}' });
    const { renderLLMDirectives } = await import("./docs.js");

    const input = [
      "# Heading",
      "",
      '<!-- <llm prompt="Overview" applied> -->',
      "",
      "Old stale content from previous render.",
      "Agent log: ● Writer Draft...",
      "",
      "<!-- </llm> -->",
      "",
      "## Next Section",
    ].join("\n");

    const result = await renderLLMDirectives(input, process.cwd(), { overwriteApplied: true });

    expect(result.content).toContain("Fresh content");
    expect(result.content).not.toContain("Old stale content");
    expect(result.content).not.toContain("Agent log");
    expect(result.content).toContain("## Next Section");
  });

  it("handles LLM response wrapped in code fences", async () => {
    completeMock.mockResolvedValue({
      success: true,
      content: '```json\n{"0":"Fenced content"}\n```',
    });
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->\n',
      process.cwd()
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain("Fenced content");
  });

  it("marks unresolved when backend is unavailable", async () => {
    getLLMBackendMock.mockRejectedValue(new Error("backend down"));
    const onUnresolved = vi.fn();
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="write summary"> --><!-- </llm> -->\n',
      process.cwd(),
      { onUnresolved }
    );

    expect(result.hasUnresolved).toBe(true);
    expect(result.content).toContain('<!-- <llm prompt="write summary"> -->');
    expect(onUnresolved).toHaveBeenCalledWith("LLM backend unavailable", "backend down");
  });

  it("uses precomputedResults when provided instead of calling backend", async () => {
    const onStart = vi.fn();
    const onComplete = vi.fn();
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="write summary"> --><!-- </llm> -->\n',
      process.cwd(),
      {
        precomputedResults: { "0": "Pre-computed content" },
        onStart,
        onComplete,
      }
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain("Pre-computed content");
    // Neither getLLMBackend nor the mock complete() should have been called
    expect(getLLMBackendMock).not.toHaveBeenCalled();
    expect(completeMock).not.toHaveBeenCalled();
    expect(onStart).toHaveBeenCalledWith(["write summary"]);
    expect(onComplete).toHaveBeenCalledWith(["write summary"]);
  });

  it("reports unresolved when precomputedResults is null (global batch failed)", async () => {
    const onUnresolved = vi.fn();
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->\n',
      process.cwd(),
      { precomputedResults: null, onUnresolved }
    );

    expect(result.hasUnresolved).toBe(true);
    expect(getLLMBackendMock).not.toHaveBeenCalled();
    expect(completeMock).not.toHaveBeenCalled();
    expect(onUnresolved).toHaveBeenCalledWith("LLM batch generation failed");
  });

  it("reports unresolved per block when precomputedResults is empty (missing blocks)", async () => {
    const onUnresolved = vi.fn();
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->\n',
      process.cwd(),
      { precomputedResults: {}, onUnresolved }
    );

    expect(result.hasUnresolved).toBe(true);
    expect(completeMock).not.toHaveBeenCalled();
    expect(onUnresolved).toHaveBeenCalledWith(
      expect.stringContaining("Unresolved LLM directive"),
      expect.stringContaining("Block 0 missing")
    );
  });

  it("uses the backend passed via options instead of calling getLLMBackend", async () => {
    const directBackendComplete = vi
      .fn()
      .mockResolvedValue({ success: true, content: '{"0":"Direct backend content"}' });
    const directBackend = { name: "direct-mock", complete: directBackendComplete };
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="write summary"> --><!-- </llm> -->\n',
      process.cwd(),
      { backend: directBackend as never }
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain("Direct backend content");
    // The pre-provided backend was used — getLLMBackend must not have been called
    expect(getLLMBackendMock).not.toHaveBeenCalled();
    expect(directBackendComplete).toHaveBeenCalledTimes(1);
  });

  it("handles LLM response with literal newlines inside JSON string values", async () => {
    // Model emits literal newlines inside the JSON string (invalid JSON) instead of \\n escapes
    const rawWithLiteralNewlines = '{"0":"First paragraph.\n\nSecond paragraph."}';
    completeMock.mockResolvedValue({ success: true, content: rawWithLiteralNewlines });
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->\n',
      process.cwd()
    );

    expect(result.hasUnresolved).toBe(false);
    expect(result.content).toContain("First paragraph.");
    expect(result.content).toContain("Second paragraph.");
  });

  it("marks unresolved when LLM response is not valid JSON", async () => {
    completeMock.mockResolvedValue({ success: true, content: "Not JSON at all" });
    const onUnresolved = vi.fn();
    const { renderLLMDirectives } = await import("./docs.js");

    const result = await renderLLMDirectives(
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->\n',
      process.cwd(),
      { onUnresolved }
    );

    expect(result.hasUnresolved).toBe(true);
    expect(onUnresolved).toHaveBeenCalledWith("LLM response is not valid JSON", expect.any(String));
  });

  it("calls onStart with all prompt names and onComplete with resolved names", async () => {
    completeMock.mockResolvedValue({
      success: true,
      content: '{"0":"A","1":"B"}',
    });
    const onStart = vi.fn();
    const onComplete = vi.fn();
    const { renderLLMDirectives } = await import("./docs.js");

    const input = [
      '<!-- <llm prompt="Alpha"> --><!-- </llm> -->',
      '<!-- <llm prompt="Beta"> --><!-- </llm> -->',
    ].join("\n");

    await renderLLMDirectives(input, process.cwd(), { onStart, onComplete });

    expect(onStart).toHaveBeenCalledWith(["Alpha", "Beta"]);
    expect(onComplete).toHaveBeenCalledWith(["Alpha", "Beta"]);
  });
});
