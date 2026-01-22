#!/usr/bin/env python3
"""Test slugify behavior with emoji shortcodes."""

import re

def slugify_current(text: str) -> str:
    """Current implementation in LinkValidator."""
    # Convert emoji shortcodes to text tokens (e.g., :book: -> book)
    slug = re.sub(r":([a-z0-9_+-]+):", r"\1", text)
    slug = re.sub(r"[^a-zA-Z0-9_\s-]", "", slug).strip().lower()
    return re.sub(r"[\s]+", "-", slug)

def slugify_expected(text: str) -> str:
    """Expected implementation - what GitHub does."""
    # Remove emoji shortcodes entirely (GitHub ignores them)
    slug = re.sub(r":[a-z0-9_+-]+:", "", text)
    slug = re.sub(r"[^a-zA-Z0-9_\s-]", "", slug).strip().lower()
    return re.sub(r"[\s]+", "-", slug)

# Test cases
headers = [
    "## :telescope: Overview",
    "## :clipboard: Requirements",
    "## :books: References",
    "## :toolbox: Tools",
    "## :toolbox: `cmr` CLI",
    "## :toolbox: Issue Management",
    "## :toolbox: `gh` CLI",
]

print("Header                                   | Current Slug              | Expected Slug            | TOC Link")
print("-" * 120)
for h in headers:
    current = slugify_current(h)
    expected = slugify_expected(h)
    # TOC links from the file
    toc_links = {
        "## :telescope: Overview": "telescope-overview",
        "## :clipboard: Requirements": "clipboard-requirements",
        "## :books: References": "books-references",
        "## :toolbox: Tools": "toolbox-tools",
        "## :toolbox: `cmr` CLI": "toolbox-cmr-cli",
        "## :toolbox: Issue Management": "toolbox-issue-management",
        "## :toolbox: `gh` CLI": "toolbox-gh-cli",
    }
    toc = toc_links.get(h, "N/A")
    match = "✅" if current == toc else "❌"
    print(f"{h:40} | {current:25} | {expected:25} | {toc:30} {match}")
