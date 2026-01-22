---
name: git-workflow
description: Standard git workflow guidelines for chimera-lab teams
version: 1.3.0
category: processes
tags:
  - git
  - workflow
  - collaboration
references:
  - https://www.atlassian.com/git/tutorials/comparing-workflows
  - https://www.conventionalcommits.org/en/v1.0.0/
author: chimera-lab
---

# Overview

## :book: Table of Contents

- [Overview](#overview)
- [Key Concepts](#key-concepts)
- [Details](#details)
- [Examples](#examples)
- [References](#references)

This document describes the recommended git workflow for chimera-lab projects. It focuses on trunk-based development with short-lived feature branches and automated validation.

# Key Concepts

- Main branch is always releasable
- Feature branches follow naming convention `feature/<scope>`
- Pull requests require at least one reviewer
- Commits follow Conventional Commits specification

# Details

1. Create feature branch from `main` using `git switch -c feature/<scope>`
2. Implement changes with frequent commits following `type: subject` format
3. Rebase onto latest `main` before opening pull request
4. Run `cmr repo status` to ensure issues/milestones are synchronized
5. Submit pull request with summary, testing evidence, and linked issues

# Examples

```
git switch main
git pull origin main
git switch -c feature/knowledge-command
# ... work ...
git commit -m "feat: add knowledge command group"
git push origin feature/knowledge-command
```

# References

- https://www.atlassian.com/git/tutorials/comparing-workflows
- https://www.conventionalcommits.org/en/v1.0.0/
