---
name: test-prompt
version: 1.1.0
description: A test prompt template with variables (updated)
tags:
  - test
  - example
dependencies:
  - context
author: Test Author
---

# Test Prompt

## :book: Table of Contents

- [Test Prompt](#test-prompt)
  - [Context](#context)
  - [Instructions](#instructions)
  - [Output Format](#output-format)
  - [Variables Used](#variables-used)

This is a test prompt template with template variables.

## Context

User: {user_name}
Project: {project_name}
Task: {task_description}

## Instructions

Please complete the following task for {user_name}:

{task_description}

The project is: {project_name}

## Output Format

Provide the solution in the following format:
- Description
- Implementation
- Tests

## Variables Used

- user_name: The name of the user
- project_name: The name of the project
- task_description: Detailed task description
