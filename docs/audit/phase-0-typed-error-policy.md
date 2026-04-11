# Typed Error Policy (Phase 0)

## Objective
Define a consistent error model for services and command layer before extraction/refactor work.

## Current Problems
- Widespread generic throw new Error(...) with weak context.
- process.exit(1) duplicated across commands.
- Inconsistent machine-readable error output across commands.

## Policy

### Service Layer
- Services must throw typed errors, not generic Error, for expected operational failures.
- Typed errors must include:
  - code: stable error identifier
  - message: user-facing summary
  - context: structured details (path, command, backend, file)
  - cause: original error when applicable

### Command Layer
- Commands do not create ad-hoc messages from unknown errors.
- Commands map typed errors to:
  - concise console output for humans
  - deterministic exit code
  - optional JSON error envelope when --json is set

### Error Categories
- ValidationError: invalid input, schema mismatch, missing required fields.
- ConfigError: invalid or unsupported .chimera-lab configuration.
- BackendError: remote backend unavailable/auth errors.
- FileSystemError: read/write/permission/path failures.
- NotFoundError: required repository/resource not found.

## Exit Code Proposal
- 1: generic command failure (fallback)
- 2: validation/configuration error
- 3: external backend/auth error
- 4: filesystem/path error

## Minimal JSON Error Envelope
```json
{
  "ok": false,
  "error": {
    "code": "CONFIG_UNSUPPORTED_VERSION",
    "message": "settings.json version 0 is no longer supported",
    "context": {
      "file": ".chimera-lab/settings.json",
      "requiredVersion": 1
    }
  }
}
```

## Migration Steps
1. Create shared typed-error definitions in services.
2. Replace highest-frequency generic throws in config and github services.
3. Introduce a shared command error handler helper.
4. Move command modules to use the shared handler incrementally.

## Guardrails
- Never swallow unknown errors silently.
- Preserve original cause chains for debugging.
- Keep user-facing messages actionable and short.
