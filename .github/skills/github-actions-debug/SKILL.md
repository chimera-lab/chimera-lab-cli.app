---
name: github-actions-debug
description: Debug failing GitHub Actions workflows. Use when investigating workflow failures or analyzing CI/CD issues.
license: MIT
agent: repository-manager
tags: [github-actions, ci, debugging]
---

## Debugging Process

When asked to debug failing GitHub Actions workflows:

1. **Check Workflow Status**: Use the `repository-manager` agent to analyze workflow runs
2. **Get Failure Logs**: Examine workflow logs for error patterns
3. **Parse Logs**: Use scripts/parse-workflow-logs.py to extract errors
4. **Analyze**: Look for common patterns:
   - Dependency version conflicts
   - Environment variable mismatches
   - Permission issues
5. **Fix and Test**: Update workflow file and validate

Refer to deployment.knowledge.md for CI/CD best practices.

## References

**Knowledge Base**:

- [deployment.knowledge.md](../../docs/knowledge/deployment.knowledge.md) - CI/CD and deployment best practices
- [repository.knowledge.md](../../docs/knowledge/repository.knowledge.md) - Repository management patterns
