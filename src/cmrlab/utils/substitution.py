"""Utility helpers for variable substitution operations.

Provides shared helpers for:
- Substituting variables in raw text strings
- Capturing detailed change information for previews
- Validating documents without mutating content

The helpers wrap the Variable models so command modules do not need to
reimplement parsing, resolution, and bookkeeping logic.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from cmrlab.types.variables import (
    SubstitutionChange,
    SubstitutionPreview,
    SubstitutionResult,
    ValidationResult,
    Variable,
    VariableContext,
)


def substitute_text(text: str, context: VariableContext) -> SubstitutionResult:
    """Apply variable substitution to a string.

    Args:
        text: Source text containing variables.
        context: Resolution context built from org/repo configs.

    Returns:
        SubstitutionResult populated with resolution statistics.
    """

    result, _ = _perform_substitution(text, context, capture_changes=False)
    return result


def substitute_text_with_changes(
    text: str, context: VariableContext
) -> Tuple[SubstitutionResult, List[SubstitutionChange]]:
    """Apply substitution and capture detailed change records."""

    return _perform_substitution(text, context, capture_changes=True)


def preview_substitution(
    file_path: Path, text: str, context: VariableContext
) -> SubstitutionPreview:
    """Build a substitution preview for a file without writing changes."""

    result, changes = substitute_text_with_changes(text, context)
    return SubstitutionPreview(
        file_path=file_path,
        total_changes=len(changes),
        changes=changes,
        unresolved_variables=result.unresolved_variables,
    )


def validate_text(
    text: str,
    context: VariableContext,
    *,
    file_path: Optional[Path] = None,
) -> ValidationResult:
    """Validate variables in text without mutating content."""

    result = substitute_text(text, context)
    return ValidationResult(
        valid=not result.has_unresolved() and not result.has_errors(),
        file_path=file_path,
        total_variables=result.variables_found,
        valid_variables=result.variables_resolved,
        invalid_variables=result.variables_unresolved,
        undefined_variables=result.unresolved_variables,
        invalid_syntax=result.errors.copy(),
        warnings=[],
    )


def _perform_substitution(
    text: str,
    context: VariableContext,
    *,
    capture_changes: bool,
) -> Tuple[SubstitutionResult, List[SubstitutionChange]]:
    """Shared implementation for substitution helpers."""

    pattern = context.get_regex_pattern()
    matches = list(pattern.finditer(text))

    result = SubstitutionResult(
        success=True,
        original_text=text,
        substituted_text=text,
        variables_found=len(matches),
    )

    working_text = text
    change_records: List[Tuple[int, Variable, str, str]] = []

    for match in reversed(matches):
        var_text = match.group(0)

        try:
            variable = Variable.parse(match)
        except ValueError as exc:
            result.errors.append(f"Invalid variable syntax: {var_text} ({exc})")
            result.variables_unresolved += 1
            continue

        resolved_value = context.resolve(variable)
        if resolved_value is None:
            result.unresolved_variables.append(variable)
            result.variables_unresolved += 1
            continue

        working_text = (
            working_text[: match.start()] + resolved_value + working_text[match.end() :]
        )

        result.resolved_variables.append(variable)
        result.variables_resolved += 1

        if capture_changes:
            change_records.append((match.start(), variable, var_text, resolved_value))

    result.substituted_text = working_text
    result.success = not result.has_errors() and not result.has_unresolved()

    if not capture_changes:
        return result, []

    changes: List[SubstitutionChange] = []
    for start, variable, before, resolved_value in reversed(change_records):
        line_number = _line_number_from_index(text, start)
        changes.append(
            SubstitutionChange(
                line_number=line_number,
                variable=variable,
                before=before,
                after=resolved_value,
                resolved_value=resolved_value,
            )
        )

    return result, changes


def _line_number_from_index(text: str, index: int) -> int:
    """Convert a 0-based character index into a 1-based line number."""

    return text.count("\n", 0, index) + 1


__all__ = [
    "preview_substitution",
    "substitute_text",
    "substitute_text_with_changes",
    "validate_text",
]
