---
name: commit
description: Git commit and push operations with submodule sync
agent: repository-manager
---

# Commit

## 🔭 Overview

Git commit and push operations with submodule sync

**Target Agent**: repository-manager

## 📝 To-Do List

Execute git operations with proper submodule handling

## 📋 Requirements

- SSH access configured
- Git repository initialized
- Changes ready to commit

## ⚠ Warnings

- Always verify SSH key is loaded
- Check submodule status before operations
- Use conventional commit format

## 🧭 Step: Execution

1. Verify SSH access with `ssh -T git@github.com`
2. Setup SSH agent: `eval "$(ssh-agent -s)" && ssh-add ~/.ssh/*github.com`
3. Check status: `git status` and submodule status
4. Fetch and pull latest changes
5. Create logical commit groups using conventional commits
6. Stage, commit, and push changes

## 📓 Notes

Follow agent's operational instructions and knowledge base guidelines when executing this prompt.
