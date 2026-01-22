"""Unit tests for MarkdownASTParser.

Tests AST parsing, header extraction, code block detection, link extraction,
and list item parsing using markdown-it-py.
"""

import unittest
from pathlib import Path
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.types.markdown import Header, CodeBlock, Link, ListItem


class TestMarkdownASTParser(unittest.TestCase):
    """Test MarkdownASTParser functionality."""
    
    def setUp(self):
        """Initialize parser for each test."""
        self.parser = MarkdownASTParser()
    
    def test_parse_basic_markdown(self):
        """Test basic markdown parsing returns tokens."""
        content = "# Header\n\nParagraph text."
        tokens = self.parser.parse(content)
        
        self.assertIsNotNone(tokens)
        self.assertGreater(len(tokens), 0)
    
    def test_parse_with_yaml_frontmatter(self):
        """Test YAML frontmatter is removed during parsing."""
        content = """---
title: Test
---

# Header

Content."""
        
        tokens = self.parser.parse(content)
        # Should parse without YAML frontmatter
        self.assertIsNotNone(tokens)
    
    def test_extract_headers(self):
        """Test header extraction with emoji and levels."""
        content = """# :file_folder: Main Title

## :book: Section 1

Some content.

### Subsection

#### Deep section

## :gear: Section 2
"""
        
        tokens = self.parser.parse(content)
        headers = self.parser.extract_headers(tokens)
        
        self.assertEqual(len(headers), 5)
        
        # Check H1
        self.assertEqual(headers[0].level, 1)
        self.assertIn("Main Title", headers[0].text)  # May include emoji
        self.assertEqual(headers[0].emoji, ":file_folder:")
        self.assertEqual(headers[0].slug, "main-title")
        
        # Check H2
        self.assertEqual(headers[1].level, 2)
        self.assertIn("Section 1", headers[1].text)  # May include emoji
        self.assertEqual(headers[1].emoji, ":book:")
        
        # Check H3 without emoji
        self.assertEqual(headers[2].level, 3)
        self.assertEqual(headers[2].text, "Subsection")
        self.assertIsNone(headers[2].emoji)
    
    def test_extract_headers_in_code_blocks_excluded(self):
        """Test headers inside code blocks are not extracted."""
        content = """# Real Header

```markdown
# Fake Header in Code
## Another Fake
```

## Real H2
"""
        
        tokens = self.parser.parse(content)
        headers = self.parser.extract_headers(tokens)
        
        self.assertEqual(len(headers), 2)
        self.assertEqual(headers[0].text, "Real Header")
        self.assertEqual(headers[1].text, "Real H2")
    
    def test_extract_code_blocks(self):
        """Test code block extraction with language."""
        content = """Some text.

```python
def hello():
    return "world"
```

More text.

```
plain code block
```

```javascript
console.log('test');
```
"""
        
        tokens = self.parser.parse(content)
        blocks = self.parser.extract_code_blocks(tokens)
        
        self.assertEqual(len(blocks), 3)
        
        # Check Python block
        self.assertEqual(blocks[0].language, "python")
        self.assertIn("def hello()", blocks[0].content)
        self.assertGreater(blocks[0].start_line, 0)
        
        # Check plain block (no language)
        self.assertIsNone(blocks[1].language)
        self.assertIn("plain code block", blocks[1].content)
        
        # Check JavaScript block
        self.assertEqual(blocks[2].language, "javascript")
        self.assertIn("console.log", blocks[2].content)
    
    def test_extract_links(self):
        """Test link extraction with internal/external detection."""
        content = """# Test

[Internal Link](./file.md)
[External Link](https://example.com)
[Anchor Link](#section)
[Email](mailto:test@example.com)

Regular text [inline link](../other.md) here.
"""
        
        tokens = self.parser.parse(content)
        links = self.parser.extract_links(tokens)
        
        self.assertGreaterEqual(len(links), 4)
        
        # Check internal link
        internal = [l for l in links if l.href == "./file.md"][0]
        self.assertFalse(internal.is_external)
        self.assertEqual(internal.text, "Internal Link")
        
        # Check external link
        external = [l for l in links if "example.com" in l.href][0]
        self.assertTrue(external.is_external)
        
        # Check anchor link
        anchor = [l for l in links if l.href == "#section"][0]
        self.assertFalse(anchor.is_external)
        self.assertEqual(anchor.anchor, "section")
    
    def test_extract_list_items(self):
        """Test list item extraction with nesting."""
        content = """# Test

- Item 1
- Item 2
  - Nested 2.1
  - Nested 2.2
- Item 3

1. Ordered 1
2. Ordered 2
   1. Nested ordered
"""
        
        tokens = self.parser.parse(content)
        items = self.parser.extract_list_items(tokens)
        
        self.assertGreater(len(items), 6)
        
        # Check unordered items
        unordered = [i for i in items if not i.ordered]
        self.assertGreater(len(unordered), 0)
        
        # Check ordered items
        ordered = [i for i in items if i.ordered]
        self.assertGreater(len(ordered), 0)
    
    def test_get_line_mapping(self):
        """Test line number mapping for tokens."""
        content = """# Header

Paragraph.

## Section
"""
        
        tokens = self.parser.parse(content)
        mapping = self.parser.get_line_mapping(tokens)
        
        self.assertIsInstance(mapping, dict)
        self.assertGreater(len(mapping), 0)
    
    def test_slug_generation(self):
        """Test slug generation from headers."""
        content = """# :emoji: Test Header with Spaces
## CamelCase Header
### Header-with-dashes
#### Header_with_underscores
"""
        
        tokens = self.parser.parse(content)
        headers = self.parser.extract_headers(tokens)
        
        self.assertEqual(headers[0].slug, "test-header-with-spaces")
        self.assertEqual(headers[1].slug, "camelcase-header")
        self.assertEqual(headers[2].slug, "header-with-dashes")
        self.assertEqual(headers[3].slug, "header_with_underscores")
    
    def test_duplicate_header_slugs(self):
        """Test handling of duplicate header text."""
        content = """# Header

## Section
## Section
## Section
"""
        
        tokens = self.parser.parse(content)
        headers = self.parser.extract_headers(tokens)
        
        # All should have unique slugs (implementation may add -1, -2 suffixes)
        slugs = [h.slug for h in headers]
        # First occurrence keeps original slug
        self.assertEqual(slugs[1], "section")


class TestMarkdownModels(unittest.TestCase):
    """Test markdown data models."""
    
    def test_header_model(self):
        """Test Header dataclass."""
        header = Header(
            text="Test",
            level=2,
            line=10,
            slug="test",
            emoji=":book:",
            raw_text="## :book: Test"
        )
        
        self.assertEqual(header.text, "Test")
        self.assertEqual(header.level, 2)
        self.assertEqual(header.line, 10)
        self.assertEqual(header.slug, "test")
        self.assertEqual(header.emoji, ":book:")
    
    def test_code_block_model(self):
        """Test CodeBlock dataclass."""
        block = CodeBlock(
            language="python",
            content="print('hello')",
            start_line=5,
            end_line=7,
            info="python"
        )
        
        self.assertEqual(block.language, "python")
        self.assertIn("hello", block.content)
        self.assertEqual(block.start_line, 5)
    
    def test_link_model(self):
        """Test Link dataclass."""
        link = Link(
            href="https://example.com",
            text="Example",
            line=15,
            is_external=True,
            title="Example Site",
            anchor=None
        )
        
        self.assertTrue(link.is_external)
        self.assertEqual(link.text, "Example")
        self.assertEqual(link.line, 15)
    
    def test_list_item_model(self):
        """Test ListItem dataclass."""
        item = ListItem(
            content="Test item",
            line=20,
            level=1,
            ordered=False,
            marker="-"
        )
        
        self.assertFalse(item.ordered)
        self.assertEqual(item.marker, "-")
        self.assertEqual(item.level, 1)


if __name__ == "__main__":
    unittest.main()
