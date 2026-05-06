---
name: close-task
agent: repository-manager
description: Close a task and commit with optional issue reference
---

# :file_folder: Close Task

## :book: Table of Contents

<!-- <toc> --><!-- </toc> -->

## :world_map: Guides

### :compass: Task Closure

#### :compass: Verify Task Completion

- Check git status: `git status`
- Review all changes are ready
- Identify issue number if applicable

#### :compass: Commit Changes

- Stage all: `git add .`
- Conventional format: `{type}: {description}`
- Add issue reference: `Closes #{number}`
- Types: feat, fix, docs, style, refactor, test, chore

#### :compass: Push and Verify

- Push: `git push`
- Verify closure: `gh issue view {number}`
- Update todo: `manage_todo_list` tool

### :compass: Output

- Commit hash and message
- Push confirmation
- Issue status (if applicable)
