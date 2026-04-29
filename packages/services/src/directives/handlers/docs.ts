import { ALL_TYPED_HEADERS } from "@chimera-lab/core";
import { defaultRegistry } from "../registry.js";
import { mdTable } from "../utils.js";

// docs.headers.list-typed — expose typed-header registry as a CMR data source
defaultRegistry.register({
  group: "docs",
  subcommand: "headers.list-typed",
  description:
    "List typed (canonical) markdown headers with emoji, category, description and examples",
  handler: async (params) => {
    const headers = Object.values(ALL_TYPED_HEADERS).sort((a, b) =>
      a.name.localeCompare(b.name)
    );

    if (params.output === "json") {
      const items = headers.map((h) => ({
        name: h.name,
        emoji: `\`${h.emoji}\``,
        category: h.category ?? "",
        description: h.description ?? "",
        examples: (h.examples ?? []).join(", "),
        variable: h.variable ? "yes" : "",
      }));
      return { success: true, content: JSON.stringify({ items }) };
    }

    const rows = headers.map((h) => [
      `\`${h.emoji}\``,
      h.name + (h.variable ? " (variable)" : ""),
      h.category ?? "",
      h.description ?? "",
      (h.examples ?? []).join(", "),
    ]);
    return {
      success: true,
      content: mdTable(
        ["Emoji", "Name", "Category", "Description", "Examples"],
        rows
      ),
    };
  },
});
