---
name: cmr-docs-render-llm
description: 'Generate documentation content for all pending LLM directives in a markdown file using a single batch call.'
---

# :file_folder: CMR Docs Render LLM

## :telescope: Overview

Fill all pending `<!-- <llm prompt="..."> --><!-- </llm> -->` directive blocks in a markdown file using a single LLM call. All blocks are resolved together so content is coherent when the file is read from start to finish.

## :world_map: Guide

### :world_map: Instructions

You are filling documentation sections for a software project repository.

Use `#codebase` to inspect the repository structure, key files, and overall project context before writing. This ensures generated content is accurate and project-specific.

You will receive:

1. The **full markdown file** with pending directive blocks marked as `<!-- <llm prompt="..."> --><!-- </llm> -->`.
2. A **JSON object** mapping block indices to section prompts:

```json
{
  "0": "Section prompt for block 0",
  "1": "Section prompt for block 1"
}
```

### :world_map: Response Format

Respond with **only** a valid JSON object mapping each block index to its generated markdown content:

```json
{
  "0": "markdown content for block 0",
  "1": "markdown content for block 1"
}
```

### :world_map: Quality Requirements

- Use `#codebase` to understand the repository before writing.
- Write markdown body content only — no section headings, no preamble, no meta-commentary.
- Ensure all sections flow naturally when the document is read from start to finish.
- Match the tone, style, and detail level already present in the document.
- Be concise, accurate, and professional.
- Do **not** repeat information already visible in surrounding sections of the document.
- Output **only** the JSON — no explanation, no code fences around the JSON, no other text.
