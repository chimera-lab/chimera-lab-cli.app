# :file_folder: Changelog

## :book: Table of Contents

- [:file_folder: Changelog](#file_folder-changelog)
  - [:notebook: Notes](#notebook-notes)
    - [:notebook: Unreleased](#notebook-unreleased)
    - [:notebook: v0.1.0 – <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->](#notebook-v010--chimera-lab)
    - [:notebook: v0.0.1 – <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->](#notebook-v001--chimera-lab)
      - [:notebook: Added](#notebook-added)

## :notebook: Notes

### :notebook: Unreleased

- Added: `cmr pattern preview [path] --to <scheme>`, a read-only migration preview via the `chimera-lab` pivot (table and `--json`; custom destinations from `classification.schemes.<id>`; exits 1 on error issues)
- Changed (pre-release, no compatibility shim): `classification.mappings` is now directional and scoped per scheme: `toCanonical[<sourceSchemeId>][<nodeId>]` gives `chimera-lab` node IDs, and `fromCanonical[<destSchemeId>][<canonicalId>]` gives destination-scheme node IDs. The former flat `mappings` record is rejected as `invalid_config`
- Changed: config validation checks every configured key and value against its owning scheme. Unknown scheme blocks (typos) emit `unknown_scheme`; bad keys or values emit `unmapped_source` or `unmapped_target`. Blocks for a different selected scheme are ignored without errors
- Added: N:1 `fromCanonical` groups (several canonical IDs feeding one destination node) are reported deterministically as `lossy_pivot` warnings at config time, even when the current folder set has only one representative
- Fixed: `pattern preview` now aggregates config validation issues (invalid mappings, root and per-entry effective issues) with deduplication, and exits 1 when any is an error
- Changed: classification ancestor config uses `CHIMERA_LAB_CLI_ORG_PATH` only when it is the target or an ancestor; an invalid override emits `invalid_org_path`, and without a detected org root the target's Git root anchors the cascade
- Fixed: 12 pre-existing TypeScript errors in `resource-commands.test.ts` and `provider.test.ts` (`pnpm typecheck` passes)
- Fixed: `docs.render-llm.test.ts` flakiness. The first dynamic import of `./docs.js` could exceed the 5s test timeout under parallel load, and its late mock call leaked into the next test. The suite now preloads the module in `beforeAll` (30s) and resets mocks per test

### :notebook: v0.1.0 – <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->

- Added: Settings/Config nomenclature refactor (`ConfigService`)
- Added: `org.stats` rendered as structured tables
- Fixed: directive `render` improvements

### :notebook: v0.0.1 – <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->

#### :notebook: Added

- Initial public release of `chimera-lab-cli` (`cmr`) on npm
- Monorepo with packages: `@chimera-lab/cli`, `@chimera-lab/core`, `@chimera-lab/documents`, `@chimera-lab/registry`, `@chimera-lab/rules`, `@chimera-lab/services`
- Commands: `org`, `repo`, `docs`, `config`
- GitHub Actions release workflow publishing to npm public registry

Visit [chimera-lab](https://www.chimera-lab.com/)
