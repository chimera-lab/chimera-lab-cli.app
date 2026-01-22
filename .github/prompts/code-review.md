---
name: code-review
version: 2.1.0
description: Prompt template for conducting code reviews (enhanced)
tags:
  - code-review
  - quality
  - best-practices
dependencies:
  - git-diff
  - code-standards
author: chimera-lab
---

# Code Review Prompt

## :book: Table of Contents

- [Code Review Prompt](#code-review-prompt)
  - [Code Changes](#code-changes)
  - [Review Criteria](#review-criteria)
  - [Context](#context)
  - [Output Format](#output-format)
    - [Summary](#summary)
    - [Issues Found](#issues-found)
    - [Suggestions](#suggestions)
    - [Approval Status](#approval-status)

Conduct a thorough code review for the provided code changes.

## Code Changes

```{language}
{code_diff}
```

## Review Criteria

Review the code against the following criteria:

1. **Correctness**: Does the code work as intended?
2. **Style**: Does it follow {project_name} coding standards?
3. **Performance**: Are there any performance concerns?
4. **Security**: Are there any security vulnerabilities?
5. **Maintainability**: Is the code easy to understand and maintain?

## Context

- Project: {project_name}
- Language: {language}
- Branch: {branch_name}
- Author: {author_name}

## Output Format

Provide review comments in the following format:

### Summary
Brief overview of the changes

### Issues Found
List any issues discovered (High/Medium/Low priority)

### Suggestions
Recommendations for improvement

### Approval Status
- [ ] Approved
- [ ] Approved with minor changes
- [ ] Needs revision
