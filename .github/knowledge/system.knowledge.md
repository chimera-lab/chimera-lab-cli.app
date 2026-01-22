---
name: system
description: System architecture and technical infrastructure
---

# System Knowledge

## 🔭 Overview

CLI tool architecture including package structure, command groups, Walker pattern, and type system.

## 📐 Structure

Package: src/cmrlab/ with commands/, types/, validators/, services/. Entry point: cli.py with 8 command groups.

## 🛠 Technologies

- Python 3.8+
- Typer (CLI framework)
- Rich (output formatting)
- Pydantic v2 (validation)
- GitPython/pygit2 (git ops)

## ⌨️ Usage

Configuration via .chimera-lab/ files and environment variables. Walker for repository discovery.

## 📚 References

- ARCHITECTURE.md - technical design
- DEVELOPMENT.md - setup and workflow
- CLI_GUIDELINES.md - coding standards

## 📓 Notes

This knowledge base provides quick reference for AI agents. For comprehensive details, see documentation files referenced above.
