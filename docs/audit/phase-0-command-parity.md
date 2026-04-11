# Command Parity Audit (Python main vs TypeScript)

## Scope
- Baseline: Python implementation on branch main.
- Current: TypeScript implementation on branch typescript.
- Goal: map command topology parity before deeper refactor tasks.

## Top-Level Commands

| Command | Python main | TypeScript | Parity | Notes |
|---|---|---|---|---|
| org | yes | yes | match | Maintained |
| repo | yes | yes | match | Maintained |
| docs | yes | yes | match | Maintained |
| config | yes | yes | match | Maintained |
| submodules | yes | yes | match | Maintained |
| utils | yes | yes | match | Maintained |
| wd | yes | yes | match | Maintained |
| ls | yes | yes | match | Maintained |
| cd | present in commands module but not registered in CLI root | yes | changed | TS exposes cd explicitly |

## Command Module Inventory

Python-only utility modules identified in main:
- cache
- graph
- metric

TypeScript status:
- Implemented as subgroups under utils (not top-level modules).

TypeScript-only command modules identified:
- issues
- labels
- milestones

Mapping note:
- In Python, issue/label/milestone operations were nested/implemented under repo workflows.
- In TypeScript, they are explicit command modules and are attached under repo.

## Repo Group Parity

| Area | Python main | TypeScript | Parity | Notes |
|---|---|---|---|---|
| repo info | yes | yes | match | Maintained |
| template lifecycle | yes | yes | partial | TS has detect/list/validate/reset/update; semantics differ in details |
| issues lifecycle | yes | yes | changed | Split into dedicated module under repo in TS |
| milestones lifecycle | yes | yes | changed | Split into dedicated module under repo in TS |
| labels lifecycle | yes | yes | changed | Split into dedicated module under repo in TS |

## Docs Group Parity

| Area | Python main | TypeScript | Parity | Notes |
|---|---|---|---|---|
| docs list/check/fix | yes | yes | match | Core behavior preserved |
| docs agents/knowledge/prompts/skills | yes | yes | match | Preserved as subgroups |
| docs headers | yes | yes | match | Present in both |

## Findings for Plan
1. Command family parity is high at top level; migration did not remove core groups.
2. The main structural change is decomposition: issues/labels/milestones are clearer modules in TS.
3. cd exposure differs (TS registers it directly); this needs explicit mention in migration notes.
4. Utility topology changed from separate Python modules to TS subgroups; behavior parity must be verified in output audit.

## Next Step
Proceed to output-format parity (json/table/tree/graphml/help/error semantics) for high-risk commands: org, docs, repo, ls, utils.
