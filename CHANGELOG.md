# Changelog

## [v0.4.0] - 2026-01-18

### Added

**Typed Header Validation System**:
- New typed header registry with 31 predefined headers (28 fixed + 3 variable)
- TypedHeaderValidator for enforcing consistent H2 header structure
- CLI commands: `cmr config headers show`, `cmr docs headers validate`, `cmr docs headers list-typed`
- Configuration cascade support via `.chimera-lab/settings.json`
- Emoji variation selector handling (⌨️ U+2328+FE0F, ⚠️ U+26A0+FE0F)

**Document Migration**:
- Migrated 6 agent documents to typed header structure
- Migrated 11 prompt documents to typed header structure  
- Migrated 5 knowledge documents to typed header structure
- All 22 documents validated with 0 errors

**Testing**:
- 21 unit tests for TypedHeaderValidator (100% pass rate)
- 18 integration tests for header validation workflows (100% pass rate)
- Tests cover emoji variation selectors, variable headers, config cascade, edge cases

### Fixed

- Emoji pattern now includes Miscellaneous Technical range (U+2300-U+23FF) for keyboard emoji ⌨
- Emoji stripping correctly handles variation selectors (U+FE00-U+FE0F)
- Emoji detection regex updated to handle variation selectors in validation

### Changed

- Extended EMOJI_PATTERN in typed_headers.py to include U+2300-U+23FF and U+FE00-U+FE0F
- Updated TypedHeaderValidator emoji detection to handle variation selectors
- Document structure standardized across agents, prompts, and knowledge base

### Documentation

- Updated ARCHITECTURE.md with Typed Header Validation System section
- Added detailed description of 31 typed headers and configuration options
- Documented CLI commands and design rationale

### Technical Details

**Typed Headers**:
- Fixed: Overview (🔭), Requirements (📋), Tools (🧰), Usage (⌨️), Warnings (⚠️), Notes (📓), References (📚), etc.
- Variable: Chapter (📖), Guide (🗺), Step (🧭) - allow custom text after colon
- Full list: `cmr docs headers list-typed`

**Configuration**:
```json
{
  "validation": {
    "typed_headers": {
      "enabled": true,
      "require_emoji_prefix": true,
      "enforce_typed_headers": true,
      "allow_custom_headers": [],
      "ignored_files": ["CHANGELOG.md", "LICENSE.md"]
    }
  }
}
```

## {{version}}
