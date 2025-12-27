---
name: security-basics
description: Security hardening checklist for repositories
version: 2.0.0
category: security
tags:
  - security
  - checklist
  - devsecops
references:
  - https://cheatsheetseries.owasp.org/
  - https://github.com/ossf/scorecard/
author: chimera-lab
---

# Overview

A concise checklist for ensuring repositories meet the minimal security posture required by chimera-lab.

# Key Concepts

- Principle of least privilege for credentials
- Automated dependency scanning
- Mandatory code review for main branch merges

# Details

1. Enable branch protection rules on `main`
2. Require status checks for tests and linting
3. Configure Dependabot or Renovate for automatic dependency updates
4. Store secrets using organization-approved vault solutions

# Examples

- Enable GitHub branch protection with required reviews and checks
- Configure `pip-audit` in CI workflows

# References

- https://cheatsheetseries.owasp.org/
- https://github.com/ossf/scorecard/
