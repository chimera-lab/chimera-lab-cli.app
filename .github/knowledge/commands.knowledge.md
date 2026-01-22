---
name: commands
description: Command reference and patterns
---

# Commands Knowledge

## 🔭 Overview

CLI commands organized in 8 groups: config, docs, ls, org, repo, submodules, utils, wd.

## 📐 Structure

Commands in src/cmrlab/commands/. Each command uses Typer decorators with Rich output.

## 🛠 Technologies

- Typer for command structure
- Rich for tables/progress
- Pydantic for data validation

## ⌨️ Usage

cmr <group> <command> [options]. Use --help for any command. Examples in CLI_REFERENCE.md.

## 📚 References

- CLI_REFERENCE.md - complete reference
- commands.knowledge.md - patterns
- CLI_GUIDELINES.md - implementation standards

## 📓 Notes

This knowledge base provides quick reference for AI agents. For comprehensive details, see documentation files referenced above.
