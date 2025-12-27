"""Reusable YAML frontmatter parsing helpers.

Provides a consistent way to extract, validate, and update the YAML metadata
blocks used across agents, prompts, and knowledge documents. Frontmatter blocks
must start at the top of the file, delimited by `---` lines.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import yaml


class FrontmatterError(ValueError):
    """Base exception for frontmatter parsing issues."""


class FrontmatterMissingError(FrontmatterError):
    """Raised when a frontmatter block is required but not found."""


class FrontmatterFormatError(FrontmatterError):
    """Raised when the block delimiters or YAML content are invalid."""


class FrontmatterValidationError(FrontmatterError):
    """Raised when required fields are missing from parsed metadata."""


@dataclass
class FrontmatterParseResult:
    """Successful frontmatter parse output."""

    metadata: Dict[str, Any]
    body: str
    raw_frontmatter: str
    start_line: int
    end_line: int

    def render(self) -> str:
        """Rebuild the full document from the stored metadata/body."""

        return FrontmatterParser.build(self.metadata, self.body)


class FrontmatterParser:
    """Utility for parsing, validating, and updating YAML frontmatter."""

    DELIMITER = "---"

    @classmethod
    def extract(
        cls,
        content: str,
        *,
        strict: bool = False,
        required_fields: Optional[Iterable[str]] = None,
    ) -> Optional[FrontmatterParseResult]:
        """Extract frontmatter metadata and body from markdown content.

        Args:
            content: Raw markdown text (including optional frontmatter)
            strict: When True, missing frontmatter raises an error
            required_fields: Fields that must exist in the metadata mapping

        Returns:
            FrontmatterParseResult when frontmatter is present, or None if no
            frontmatter block exists and strict mode is disabled.
        """

        if not content.strip():
            if strict:
                raise FrontmatterMissingError("Document is empty; no frontmatter block found")
            return None

        normalized = cls._strip_bom(content)
        if not normalized.startswith(cls.DELIMITER):
            if strict:
                raise FrontmatterMissingError("Frontmatter block must start with '---'")
            return None

        lines = normalized.split("\n")
        closing_idx = cls._find_closing_delimiter(lines)
        if closing_idx is None:
            raise FrontmatterFormatError("Closing frontmatter delimiter '---' not found")

        frontmatter_lines = lines[1:closing_idx]
        raw_frontmatter = "\n".join(frontmatter_lines)
        body = "\n".join(lines[closing_idx + 1 :])

        metadata = cls._load_yaml(raw_frontmatter)

        if required_fields:
            missing = [field for field in required_fields if field not in metadata]
            if missing:
                raise FrontmatterValidationError(
                    f"Missing required frontmatter fields: {', '.join(missing)}"
                )

        return FrontmatterParseResult(
            metadata=metadata,
            body=body,
            raw_frontmatter=raw_frontmatter,
            start_line=1,
            end_line=closing_idx + 1,
        )

    @classmethod
    def from_file(
        cls,
        file_path: Path,
        *,
        strict: bool = False,
        required_fields: Optional[Iterable[str]] = None,
    ) -> Optional[FrontmatterParseResult]:
        """Load a markdown file and extract its frontmatter block."""

        content = file_path.read_text()
        return cls.extract(
            content,
            strict=strict,
            required_fields=required_fields,
        )

    @classmethod
    def update_content(
        cls,
        content: str,
        metadata: Dict[str, Any],
        *,
        body: Optional[str] = None,
    ) -> str:
        """Replace or insert the frontmatter metadata for provided content."""

        result = cls.extract(content)
        body_text = body if body is not None else (result.body if result else content)
        return cls.build(metadata, body_text)

    @classmethod
    def build(cls, metadata: Dict[str, Any], body: str) -> str:
        """Create a markdown document string from metadata and body."""

        yaml_block = cls._dump_yaml(metadata)
        normalized_body = body or ""
        if normalized_body and not normalized_body.startswith("\n"):
            separator = "\n\n"
        else:
            separator = "\n"
        return f"{cls.DELIMITER}\n{yaml_block}\n{cls.DELIMITER}{separator}{normalized_body}".rstrip()

    @staticmethod
    def _strip_bom(content: str) -> str:
        """Remove UTF-8 BOM if present."""

        return content.lstrip("\ufeff")

    @classmethod
    def _find_closing_delimiter(cls, lines: list[str]) -> Optional[int]:
        """Locate the closing delimiter index within the split lines."""

        for idx, line in enumerate(lines[1:], start=1):
            if line.strip() == cls.DELIMITER:
                return idx
        return None

    @staticmethod
    def _load_yaml(raw_frontmatter: str) -> Dict[str, Any]:
        """Parse YAML metadata and ensure it is a mapping."""

        try:
            data = yaml.safe_load(raw_frontmatter) or {}
        except yaml.YAMLError as exc:  # pragma: no cover - PyYAML detail
            raise FrontmatterFormatError(f"Invalid YAML frontmatter: {exc}") from exc

        if not isinstance(data, dict):
            raise FrontmatterFormatError("Frontmatter block must define a mapping/object")

        return data

    @staticmethod
    def _dump_yaml(metadata: Dict[str, Any]) -> str:
        """Serialize metadata to YAML without sorting keys."""

        return yaml.safe_dump(
            metadata,
            sort_keys=False,
            default_flow_style=False,
        ).strip()
