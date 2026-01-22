# GitHub Backend Migration Guide

## :book: Table of Contents

- [GitHub Backend Migration Guide](#github-backend-migration-guide)
  - [Overview](#overview)
    - [Key Changes](#key-changes)
  - [Migration Scenarios](#migration-scenarios)
    - [Scenario 1: New Users (Recommended)](#scenario-1-new-users-recommended)
    - [Scenario 2: Existing Users with API Token](#scenario-2-existing-users-with-api-token)
    - [Scenario 3: CI/CD Environments](#scenario-3-cicd-environments)
    - [Scenario 4: Hybrid Environments](#scenario-4-hybrid-environments)
  - [Backend Selection Logic](#backend-selection-logic)
    - [Backend Selection Examples](#backend-selection-examples)
  - [Troubleshooting](#troubleshooting)
    - [Issue: "gh CLI not authenticated"](#issue-gh-cli-not-authenticated)
    - [Issue: "gh CLI not found"](#issue-gh-cli-not-found)
    - [Issue: "Rate limit exceeded"](#issue-rate-limit-exceeded)
    - [Issue: "GitHubCLIError: command failed"](#issue-githubclierror-command-failed)
    - [Issue: "API token works, but gh CLI fails"](#issue-api-token-works-but-gh-cli-fails)
  - [Command Reference](#command-reference)
    - [cmr config github status](#cmr-config-github-status)
  - [Backend Implementation Details](#backend-implementation-details)
    - [GitHubCLIBackend](#githubclibackend)
    - [GitHubAPIBackend](#githubapibackend)
  - [Best Practices](#best-practices)
    - [For Individual Developers](#for-individual-developers)
    - [For Organizations](#for-organizations)
    - [For CI/CD](#for-cicd)
  - [FAQ](#faq)
    - [Q: Do I need to change my existing setup?](#q-do-i-need-to-change-my-existing-setup)
    - [Q: Should I migrate to gh CLI?](#q-should-i-migrate-to-gh-cli)
    - [Q: Can I use both methods?](#q-can-i-use-both-methods)
    - [Q: How do I force a specific backend?](#q-how-do-i-force-a-specific-backend)
    - [Q: What happens if neither is configured?](#q-what-happens-if-neither-is-configured)
    - [Q: Does gh CLI work in CI/CD?](#q-does-gh-cli-work-in-cicd)
    - [Q: Are there rate limit differences?](#q-are-there-rate-limit-differences)
    - [Q: Can I check which backend is being used?](#q-can-i-check-which-backend-is-being-used)
    - [Q: What if gh CLI is installed but not authenticated?](#q-what-if-gh-cli-is-installed-but-not-authenticated)
  - [Deprecation Timeline](#deprecation-timeline)
  - [Support](#support)

**Version**: v0.3.0+\
**Date**: 2026-01-06

## Overview

Chimera-LAB CLI now uses an abstract backend system for GitHub operations, supporting both **gh CLI** (preferred) and **REST API** (legacy) authentication methods.

### Key Changes

- :check_mark: **gh CLI Backend**: Uses `gh` CLI commands via subprocess (preferred)
- :check_mark: **API Backend**: Uses `requests` library with token (backward compatible)
- :check_mark: **Auto-Selection**: Automatically chooses best available backend
- :check_mark: **Backward Compatible**: Existing API token setups continue working
- :check_mark: **Better UX**: User-friendly error messages and authentication flows

______________________________________________________________________

## Migration Scenarios

### Scenario 1: New Users (Recommended)

**Install gh CLI and authenticate:**

```bash
# 1. Install gh CLI
# macOS:
brew install gh

# Linux (Debian/Ubuntu):
sudo apt install gh

# Linux (Other):
# See: https://github.com/cli/cli/blob/trunk/docs/install_linux.md

# Windows:
winget install --id GitHub.cli

# 2. Authenticate with GitHub
gh auth login

# Follow the interactive prompts to:
# - Choose GitHub.com or GitHub Enterprise
# - Choose authentication method (browser or token)
# - Choose default git protocol (HTTPS or SSH)
# - Complete authentication in browser

# 3. Verify setup
cmr config github status

# Expected output:
# ✔️ gh CLI found: /usr/bin/gh
# ✔️ gh CLI authenticated
# Backend Selection: CLI (auto-detected)
# ✔️ All set! Using gh CLI backend

# 4. Start using GitHub commands
cmr repo issues push
cmr repo labels pull
cmr repo milestones sync
```

**Benefits:**

- No token management
- Better security (credentials managed by gh)
- Works with 2FA and SSO
- Automatic token refresh
- User-friendly error messages

______________________________________________________________________

### Scenario 2: Existing Users with API Token

**Your setup continues to work without changes:**

```bash
# Your existing configuration (still works!)
export CHIMERA_LAB_CLI_GITHUB_API=ghp_your_token_here

# Commands work exactly as before
cmr repo issues push  # Uses API backend automatically

# Check backend status
cmr config github status
# Output:
# :warning: gh CLI not found
# ✔️ API token found: ghp_...
# Backend Selection: API (gh not available)
```

**Optional: Migrate to gh CLI** (recommended for better UX):

```bash
# 1. Install and authenticate with gh CLI
gh auth login

# 2. Verify both methods available
cmr config github status
# Output:
# ✔️ gh CLI found: /usr/bin/gh
# ✔️ gh CLI authenticated
# ✔️ API token found: ghp_...
# Backend Selection: CLI (auto-detected)
# ℹ️ API token available as fallback

# 3. (Optional) Remove API token once gh CLI working
unset CHIMERA_LAB_CLI_GITHUB_API
# or remove from ~/.bashrc, ~/.zshrc, etc.

# 4. Commands now use gh CLI automatically
cmr repo issues push  # Uses gh CLI backend
```

______________________________________________________________________

### Scenario 3: CI/CD Environments

**Use API token in automated environments:**

```bash
# GitHub Actions example
- name: Configure GitHub API
  env:
    CHIMERA_LAB_CLI_GITHUB_API: ${{ secrets.GITHUB_TOKEN }}
  run: |
    cmr repo issues push

# Force API backend (skip gh CLI detection)
- name: Configure GitHub API (forced)
  env:
    CHIMERA_LAB_GITHUB_BACKEND: api
    CHIMERA_LAB_CLI_GITHUB_API: ${{ secrets.GITHUB_TOKEN }}
  run: |
    cmr config github status  # Should show "API (forced)"
    cmr repo issues push
```

**Docker example:**

```dockerfile
FROM python:3.11

# Install chimera-lab-cli
RUN pip install chimera-lab-cli

# Force API backend (gh CLI not available in container)
ENV CHIMERA_LAB_GITHUB_BACKEND=api

# Runtime: pass token via environment
# docker run -e CHIMERA_LAB_CLI_GITHUB_API=ghp_xxx ...
```

______________________________________________________________________

### Scenario 4: Hybrid Environments

**Use gh CLI locally, API in CI:**

```bash
# Local development (.bashrc or .zshrc)
# No configuration needed - just run:
gh auth login

# CI/CD (GitHub Actions, GitLab CI, etc.)
env:
  CHIMERA_LAB_GITHUB_BACKEND: api
  CHIMERA_LAB_CLI_GITHUB_API: ${{ secrets.GITHUB_TOKEN }}
```

______________________________________________________________________

## Backend Selection Logic

The CLI automatically selects backends in this order:

1. **Environment Override** (`CHIMERA_LAB_GITHUB_BACKEND`)

   - `cli` - Force gh CLI backend
   - `api` - Force REST API backend
   - If specified backend unavailable, falls back to alternative

1. **gh CLI Detection**

   - Check if `gh` command available (`shutil.which('gh')`)
   - Check if authenticated (`gh auth status`)
   - Use GitHubCLIBackend if available

1. **API Token Fallback**

   - Check `CHIMERA_LAB_CLI_GITHUB_API` environment variable
   - Use GitHubAPIBackend if token available

1. **Error**

   - If neither configured, raise `RuntimeError` with helpful message
   - Suggests running `gh auth login` or setting API token

### Backend Selection Examples

```bash
# Example 1: gh CLI available and authenticated
$ cmr config github status
✔️ gh CLI found: /usr/bin/gh
✔️ gh CLI authenticated
Backend Selection: CLI (auto-detected)

# Example 2: gh CLI installed but not authenticated
$ cmr config github status
✔️ gh CLI found: /usr/bin/gh
:cross_mark: gh CLI not authenticated
✔️ API token found: ghp_...
Backend Selection: API (gh not authenticated)
Recommendations: Run 'gh auth login' to authenticate

# Example 3: Only API token available
$ cmr config github status
:cross_mark: gh CLI not found
✔️ API token found: ghp_...
Backend Selection: API (gh not available)

# Example 4: Force specific backend
$ export CHIMERA_LAB_GITHUB_BACKEND=api
$ cmr config github status
✔️ gh CLI found: /usr/bin/gh
✔️ gh CLI authenticated
✔️ API token found: ghp_...
Backend Override: api
Backend Selection: API (forced)

# Example 5: Nothing configured (error)
$ cmr config github status
:cross_mark: gh CLI not found
:warning: CHIMERA_LAB_CLI_GITHUB_API not set
Backend Selection: None (not configured)
Recommendations: Install gh CLI for better experience
```

______________________________________________________________________

## Troubleshooting

### Issue: "gh CLI not authenticated"

**Solution:**

```bash
# Run authentication flow
gh auth login

# Verify authentication
gh auth status

# Check chimera-lab-cli status
cmr config github status
```

### Issue: "gh CLI not found"

**Solution:**

```bash
# Install gh CLI
# macOS:
brew install gh

# Linux (Debian/Ubuntu):
sudo apt install gh

# Verify installation
which gh
gh --version

# Authenticate
gh auth login
```

### Issue: "Rate limit exceeded"

**Solution:**

```bash
# Check rate limit status (verbose mode)
cmr config github status --verbose

# Output shows:
# Rate Limit:
#   Used: 4900/5000
#   Remaining: 100
# :warning: Low rate limit remaining

# Wait for rate limit reset or use authenticated gh CLI
# (authenticated requests have 5000/hour, unauthenticated only 60/hour)
```

### Issue: "GitHubCLIError: command failed"

**Solution:**

```bash
# Check gh CLI version (v2.0.0+ required)
gh --version

# Update gh CLI if needed
# macOS:
brew upgrade gh

# Test gh CLI directly
gh issue list --repo owner/repo --json number,title

# Check permissions
gh auth status  # Shows token scopes

# Re-authenticate if needed
gh auth refresh -s repo,read:org
```

### Issue: "API token works, but gh CLI fails"

**Solution:**

```bash
# Force API backend temporarily
export CHIMERA_LAB_GITHUB_BACKEND=api

# Verify
cmr config github status
# Should show: Backend Selection: API (forced)

# Use commands
cmr repo issues push

# Debug gh CLI separately
gh auth status
gh issue list --repo owner/repo
```

______________________________________________________________________

## Command Reference

### cmr config github status

Show GitHub backend status and configuration.

```bash
# Quick status
cmr config github status

# Detailed status (includes rate limits, auth details)
cmr config github status --verbose

# Example output (verbose):
# GitHub Backend Status
#
# ✔️ gh CLI found: /usr/bin/gh
# ✔️ gh CLI authenticated
#
# Authentication details:
#   github.com
#     ✓ Logged in to github.com account username (keyring)
#     - Active account: true
#     - Git operations protocol: ssh
#     - Token: gho_************************************
#     - Token scopes: 'repo', 'read:org', 'admin:public_key'
#
# :warning: CHIMERA_LAB_CLI_GITHUB_API not set
#
# Backend Selection:
#   CLI (auto-detected)
#
# Rate Limit:
#   Used: 337/5000
#   Remaining: 4663
#
# Recommendations:
#   ✔️ All set! Using gh CLI backend
```

______________________________________________________________________

## Backend Implementation Details

### GitHubCLIBackend

**Location**: `src/cmrlab/services/backends/github_cli_backend.py`

**Uses**:

- `gh issue create/list/edit` for issues
- `gh label create/list/edit/delete` for labels
- `gh api /repos/{owner}/{repo}/milestones` for milestones (no native commands)

**Benefits**:

- No token management in code
- Automatic authentication via gh
- User-friendly error messages
- Works with SSO and 2FA

**Example usage**:

```python
from cmrlab.services.github_operations_service import get_github_backend

# Auto-selects gh CLI if available
backend = get_github_backend(repo_path)

# Create issue using gh CLI
issue = backend.create_issue(
    title="Bug: Login fails",
    body="Description of the bug",
    labels=["bug", "priority:high"],
    milestone="v1.0.0"
)
# Executes: gh issue create --repo owner/repo --title "..." --body "..." --label "bug" --label "priority:high" --milestone "v1.0.0" --json number,title,state
```

### GitHubAPIBackend

**Location**: `src/cmrlab/services/backends/github_api_backend.py`

**Uses**:

- `requests.post/get/patch` with GitHub REST API v3
- `CHIMERA_LAB_CLI_GITHUB_API` environment variable

**Benefits**:

- Backward compatible with existing setups
- Works in environments without gh CLI
- Full pagination support
- Direct API access

**Example usage**:

```python
from cmrlab.services.github_operations_service import get_github_backend
import os

# Force API backend
os.environ["CHIMERA_LAB_GITHUB_BACKEND"] = "api"
os.environ["CHIMERA_LAB_CLI_GITHUB_API"] = "ghp_your_token"

backend = get_github_backend(repo_path)

# Create issue using REST API
issue = backend.create_issue(
    title="Bug: Login fails",
    body="Description of the bug",
    labels=["bug", "priority:high"],
    milestone="v1.0.0"
)
# Executes: requests.post("https://api.github.com/repos/owner/repo/issues", ...)
```

______________________________________________________________________

## Best Practices

### For Individual Developers

:check_mark: **DO:**

- Use `gh auth login` for local development
- Run `cmr config github status` to verify setup
- Keep gh CLI updated (`brew upgrade gh`)
- Use verbose mode for debugging (`cmr config github status -v`)

:cross_mark: **DON'T:**

- Store API tokens in plain text files
- Commit `.env` files with tokens
- Use personal access tokens in CI/CD (use GitHub Actions tokens instead)

### For Organizations

:check_mark: **DO:**

- Document authentication method for team members
- Use `gh auth login` for local development
- Use `CHIMERA_LAB_CLI_GITHUB_API` in CI/CD with secrets
- Set `CHIMERA_LAB_GITHUB_BACKEND=api` in CI/CD environments
- Test both backends in development

:cross_mark: **DON'T:**

- Share API tokens between users
- Use long-lived tokens (prefer gh CLI with auto-refresh)
- Hardcode backend selection in application code (let auto-selection work)

### For CI/CD

:check_mark: **DO:**

- Force API backend: `CHIMERA_LAB_GITHUB_BACKEND=api`
- Use repository secrets: `${{ secrets.GITHUB_TOKEN }}`
- Verify backend status: `cmr config github status`
- Cache gh CLI installation if using it in CI

:cross_mark: **DON'T:**

- Install gh CLI in every CI run (prefer API backend)
- Use personal access tokens (use `${{ secrets.GITHUB_TOKEN }}`)
- Commit tokens to repository

______________________________________________________________________

## FAQ

### Q: Do I need to change my existing setup?

**A:** No. If you have `CHIMERA_LAB_CLI_GITHUB_API` configured, it continues to work without any changes.

### Q: Should I migrate to gh CLI?

**A:** We recommend it for local development due to better UX, but it's optional. Your existing API token setup will continue to work.

### Q: Can I use both methods?

**A:** Yes! Configure both and the CLI will automatically use gh CLI, with API token as fallback.

### Q: How do I force a specific backend?

**A:** Set `CHIMERA_LAB_GITHUB_BACKEND=cli` or `CHIMERA_LAB_GITHUB_BACKEND=api`

### Q: What happens if neither is configured?

**A:** Commands will fail with a helpful error message suggesting to run `gh auth login` or set `CHIMERA_LAB_CLI_GITHUB_API`.

### Q: Does gh CLI work in CI/CD?

**A:** Yes, but we recommend using API backend (`CHIMERA_LAB_GITHUB_BACKEND=api`) with `${{ secrets.GITHUB_TOKEN }}` for simplicity.

### Q: Are there rate limit differences?

**A:** Both backends use GitHub's authenticated API (5000 requests/hour). gh CLI and API token have same rate limits.

### Q: Can I check which backend is being used?

**A:** Yes! Run `cmr config github status` to see which backend will be used.

### Q: What if gh CLI is installed but not authenticated?

**A:** CLI will fall back to API token if available, or show error suggesting `gh auth login`.

______________________________________________________________________

## Deprecation Timeline

- **v0.3.0** (Current): Both backends supported, gh CLI preferred
- **v0.4.0** (Future): Deprecation warnings for API token usage
- **v1.0.0** (Future): API token support may be removed (TBD based on feedback)

**No immediate action required** - existing setups will continue working.

______________________________________________________________________

## Support

For issues or questions:

1. Check backend status: `cmr config github status --verbose`
1. Review error messages (now more user-friendly!)
1. Consult this guide
1. Open issue: https://github.com/chimera-lab/chimera-lab-cli.app/issues

______________________________________________________________________

**Last Updated**: 2026-01-06\
**Version**: v0.3.0
