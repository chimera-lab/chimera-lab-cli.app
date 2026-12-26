# :file_folder: Organization

## :book: Table of Contents

- [:file_folder: Organization](#file_folder-organization)
  - [:telescope: Overview](#telescope-overview)
  - [:building_construction: Structure](#building_construction-structure)
  - [:toolbox: Tools](#toolbox-tools)
  - [:books: References](#books-references)

## :telescope: Overview

<!-- <llm prompt="Organization.Overview" applied> -->

This repository assumes a larger Chimera organization workspace where multiple repositories live under a shared root and can be discovered by naming convention, git structure, and local metadata. The CLI is designed to operate not only inside the current repository, but across that broader tree so documentation, templates, projects, topics, and GitHub resources can be managed consistently.

In practice, organization awareness is what allows `cmr` to move beyond single-repository automation. It can locate the org root, enumerate repositories, infer repository roles from suffixes, and expose higher-level views such as project membership, topic hierarchies, and org-wide statistics.

<!-- </llm> -->

## :building_construction: Structure

<!-- <llm prompt="Organization.Structure" applied> -->

Organization discovery is centered on a root directory that contains multiple repositories, typically identified by well-known suffixes such as `.topic`, `.project`, `.app`, `.package`, `.template`, `.overview`, and `.diy`. The CLI first resolves the org root from `CHIMERA_LAB_CLI_ORG_PATH` when provided, then falls back to walking upward from the current directory until it finds a directory that looks like an organization boundary.

For the topic classification cascade (`cmr pattern classify|validate|preview`), the ancestor org config is resolved per target as follows: `CHIMERA_LAB_CLI_ORG_PATH` is used only when it is an existing directory that is the target or one of its ancestors; an invalid or outside override emits an `invalid_org_path` error. When no org root is detected, the target's Git root anchors the cascade instead. Config lookup (`PathResolver.getOrgPath`) applies the same valid-override rule but has no issue channel, so an invalid override is ignored there and normal org detection continues.

Within that root, repositories are treated as structured members of a hierarchy rather than a flat list. Topic repositories can contain nested repositories, project repositories can group member repositories under a shared path, and repository metadata under `.chimera-lab/` provides additional context used for display, validation, and generation.

This structure gives the organization a predictable shape: repository type is encoded in naming, hierarchy is encoded in paths, and configuration is encoded in shared settings and metadata files.

<!-- </llm> -->

## :toolbox: Tools

<!-- <llm prompt="Organization.Tools" applied> -->

The main org-oriented tools are grouped around discovery and navigation.

- `cmr org` provides organization-wide views such as repository listing, tree output, topic-focused discovery, and aggregate statistics.
- `cmr project` works with repositories of type `.project`, including listing projects, showing their metadata, and surfacing member repositories.
- `cmr topic` focuses on `.topic` repositories and can render child-topic trees or flat topic indexes.
- `cmr wd` exposes shell-friendly path and navigation helpers for the current repository, the organization root, or a named repository.

Together, these commands make the organization model operational: they let you inspect the workspace as a hierarchy, filter it by repository type, and move between repositories without needing to reconstruct the layout manually.

<!-- </llm> -->

## :books: References

- [:page_facing_up: STRUCTURE.md](STRUCTURE.md)
- [:page_facing_up: ../README.md](../README.md)
- [:page_facing_up: knowledge/cmr.knowledge.md](knowledge/cmr.knowledge.md)
