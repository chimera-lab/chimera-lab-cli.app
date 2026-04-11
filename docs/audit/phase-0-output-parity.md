# Output Parity Audit (Python main vs TypeScript)

## Scope
- Focus on output contracts: table/json/tree/graphml/help and error semantics.
- Priority commands: org, docs, ls, repo, utils.

## org

| Capability | Python main | TypeScript | Parity | Risk |
|---|---|---|---|---|
| list table | yes | yes | match | low |
| list json | yes (--output json) | yes (--output json or --json) | match+ | low |
| list tree | yes | yes | match | low |
| list graphml | yes | yes | match | low |
| filter input | --filter (suffix or glob) | --suffix and --pattern (regex) | changed | medium |
| topic json/table | yes | yes | match | low |

Notes:
- TS split filter semantics into two options; behavior equivalence for glob/regex should be validated with fixtures.

## docs

| Capability | Python main | TypeScript | Parity | Risk |
|---|---|---|---|---|
| docs list table/json | yes | yes | partial | medium |
| docs list category filtering | yes | no direct equivalent | changed | medium |
| docs check output summary | yes | yes | match | low |
| docs check json output | yes | yes | match | low |
| docs fix dry-run | yes | yes | match | low |

Notes:
- Python docs list supported richer category-level projection and repository/org filters.
- TS docs list is currently pattern-driven; migration docs must call this out.

## ls

| Capability | Python main | TypeScript | Parity | Risk |
|---|---|---|---|---|
| rich categorized view | yes | simplified categorized view | partial | medium |
| json output | not primary contract | yes | changed | low |
| include/exclude toggles | many toggles (--include-docs, --include-folders, etc.) | minimal (--all, --json) | changed | medium |

Notes:
- TS output contract is simpler but not feature-equivalent.
- If parity is required, options should be reintroduced or documented as intentional simplification.

## repo

| Capability | Python main | TypeScript | Parity | Risk |
|---|---|---|---|---|
| info human output | yes | yes | match | low |
| info json | yes | yes | match | low |
| template validate/reset/update/list | yes | yes | partial | medium |
| issues/milestones/labels output | yes | yes | partial | high |

Notes:
- TS reorganized issue/milestone/label commands into explicit modules under repo.
- Output schemas of those modules must be validated command-by-command in the next parity pass.

## utils

| Capability | Python main | TypeScript | Parity | Risk |
|---|---|---|---|---|
| cache operations | yes | yes | match | low |
| metric operations | yes | yes | partial | medium |
| graph operations | yes | unclear/partial exposure | changed | medium |

Notes:
- Python had separate cache/metric/graph command modules under utils.
- TS keeps utility subgroup model but feature depth may differ.

## Error and Exit Semantics

| Area | Python main | TypeScript | Parity |
|---|---|---|---|
| no repo context | raises typer.Exit(1) with message | process.exit(1) with message | match |
| validation failures | non-zero exit | non-zero exit | match |
| machine-readable errors | inconsistent | inconsistent | changed |

## Findings for Plan
1. Highest parity exists in org output formats.
2. Biggest output-contract gaps are in docs list and ls option surfaces.
3. repo nested domains (issues/milestones/labels) need dedicated schema diff before refactor extraction starts.
4. Standardized machine-readable error shape is still missing in both eras; should be part of the error policy task.

## Next Step
Proceed to compatibility inventory with explicit keep/remove-now/remove-later classification.
