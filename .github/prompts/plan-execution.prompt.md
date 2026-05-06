---
name: plan-execution
agent: project-manager
description: Create executable task lists from GitHub issues
---

# :file_folder: Plan Execution

## :book: Table of Contents

<!-- <toc> --><!-- </toc> -->

## :world_map: Guides

### :compass: Issue Analysis

#### :compass: Fetch Issues

- Single: `gh issue view <number>`
- Milestone: `gh issue list --milestone "v0.x.0"`
- Extract: title, body, labels, milestone

#### :compass: Analyze Each

- Clear acceptance criteria?
- Technical requirements specified?
- Module/component identified?
- Dependencies documented?

#### :compass: Validate Decomposition

- Single focused objective?
- Actionable steps clear?
- No ambiguous requirements?

### :compass: Task Planning

#### :compass: Create Task List

- Use `manage_todo_list` tool
- Format: `#<issue>: <action> - @<agent>`
- Include: issue, module, goal, steps, dependencies

#### :compass: Order Tasks

- Foundation first: models, utilities
- Implementation: commands, modules
- Validation: tests, error handling
- Documentation: knowledge, docs
- Integration: workflows, releases

### :compass: Output

- Complete task list with dependencies
- Execution order
- Success criteria
