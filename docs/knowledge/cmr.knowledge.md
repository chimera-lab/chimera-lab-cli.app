---
name: cmr
description: CMR CLI tool knowledge and usage patterns
---

# :file_folder: CMR CLI Knowledge

## :book: Table of Contents

- [:file_folder: CMR CLI Knowledge](./#file_folder-cmr-cli-knowledge)
  - [:compass: Step: Use CMR directives](./#compass-step-use-cmr-directives)
  - [:compass: Step: GitHub resources](./#compass-step-github-resources)
  - [:hammer_and_wrench: Common Problems](./#hammer_and_wrench-common-problems)
  - [:books: References](./#books-references)

## :compass: Step: Use CMR directives

CMR directives embed CLI command output directly in markdown documents. During rendering (5th pass), each directive is replaced with the live output from the corresponding `cmr` command.

**Syntax:** `<!-- <cmr cmd="group.subcommand[key=value,...]"> --><!-- </cmr> -->`

**Available commands:**

| Command | Output |
|---------|--------|
| `project.list` | Table of all projects with description and tags |
| `project.tree` | Nested project hierarchy with member repos |
| `org.list` | Table of all repositories |
| `org.list[suffix=app]` | Filtered table by suffix |
| `org.topic` | Table of topic repositories |
| `org.stats` | Organization statistics |

**Parameters** are optional and enclosed in brackets, comma-separated:

```markdown
<!-- <cmr cmd="org.list[suffix=app,pattern=cli]" applied> -->

| Name | Suffix | Level | Path |
| --- | --- | --- | --- |
| chimera-lab-cli.app | .app | 1 | /home/lab/Desktop/chimera-lab.org/original.topic/chimera-lab-cli.app |

<!-- </cmr> -->
```

**Render workflow:**

```bash
# Preview with CMR directives resolved
cmr docs render README.md

# Write resolved output to file
cmr docs render README.md -o README.md

# Skip CMR resolution
cmr docs render README.md --no-cmr

# View rendered file in terminal
cmr docs show README.md
```

## :compass: Step: GitHub resources

```bash
# Issues: local planning and GitHub reconciliation
cmr repo issues list --local
cmr repo issues plan -t "Define API contract" -m "3 - Building"
cmr repo issues check
cmr repo issues push

# Milestones: settings definitions -> GitHub
cmr repo milestones list --local
cmr repo milestones check
cmr repo milestones apply

# Labels: settings definitions -> GitHub
cmr repo labels list --local
cmr repo labels check
cmr repo labels apply
```

## :hammer_and_wrench: Common Problems

- If GitHub operations fail, run `cmr config github status` and authenticate with `gh auth login`.
- Ensure you are inside a repository with `.chimera-lab/` metadata for repo-scoped commands.
- Use `--help` on any command to inspect arguments and flags.

## :books: References

- [:page_facing_up: ../../README.md](../../README.md)
- [:page_facing_up: ../STRUCTURE.md](../STRUCTURE.md)
- [:page_facing_up: ../ORGANIZATION.md](../ORGANIZATION.md)
