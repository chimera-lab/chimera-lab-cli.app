# Compatibility Inventory (Remaining)

## Goal
Catalog remaining compatibility surfaces after initial removals, with explicit action class.

## Already Removed in This Cycle
- org config fallback field defaultTemplate was removed from resolver behavior.
- org config parsing in resolver was changed to strict object validation.
- auto-migration from version 0 to version 1 was removed for settings.json and meta.json.

## Remaining Compatibility Surfaces

| Surface | Location | Classification | Action |
|---|---|---|---|
| OrgConfig still exposes defaultTemplate in shared schema | packages/core/src/types/repository.ts | transitional | remove-now |
| Frontmatter uses passthrough for unknown keys | packages/core/src/types/markdown.ts | intentional-flexibility | keep |
| Dual GitHub backend (cli/api + env override) | packages/services/src/github/factory.ts | architecture | keep |
| API token env fallback CHIMERA_LAB_CLI_GITHUB_API | packages/services/src/github/factory.ts, packages/services/src/fragment-resolver.ts, packages/cli/src/commands/config.ts | policy decision | remove-later |
| Docs/diagrams mention legacy terminology in isolated spots | docs/diagrams/validators-fixers.puml | docs debt | remove-now |

## Rationale
1. defaultTemplate in shared core schema conflicts with strict resolver policy and keeps a silent legacy contract alive.
2. Frontmatter passthrough is not legacy by itself; it is a deliberate metadata extension point.
3. GitHub backend dual mode is a product capability, not a migration shim.
4. Token fallback removal is breaking for users without gh and should be scheduled, not silently removed.

## Proposed Order
1. remove-now: eliminate defaultTemplate from core OrgConfigSchema.
2. remove-now: clean residual legacy wording in diagrams.
3. remove-later: decide token fallback policy and schedule a versioned breaking change.

## Exit Criteria for This Task
- Every remaining compatibility point classified as keep/remove-now/remove-later.
- At least one concrete remove-now action identified for next task execution.
