# :file_folder: Changelog

## :book: Table of Contents

- [:file_folder: Changelog](./#file_folder-changelog)
  - \[\[Unreleased]]\(./#unreleased)
  - [:notebook: Notes](./#notebook-notes)
    - [:notebook: v0.1.0 – Config nomenclature](./#notebook-v010-config-nomenclature)
    - [:notebook: v0.0.1 – <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->](./#notebook-v001-var-keyorgname-applied-chimera-lab-var)
    - [:notebook: v0.0.2 – AI Usage](./#notebook-v002-ai-usage)

## \[Unreleased]

## :notebook: Notes

### :notebook: v0.1.0 – Config nomenclature

Breaking refactor aligning code symbols with the regra-de-ouro: *config* is the persisted file, *settings* is the runtime-resolved state.

**Changed (breaking):**

- Renamed `SettingsService` → `ConfigService` and the matching file `settings-service.ts` → `config-service.ts` (plus all `settings-service-*.test.ts` siblings)
- Renamed type aliases: `RepoSettings` / `RepoSettingsSchema` → `RepoConfig` / `RepoConfigSchema`; `OrgSettings` / `OrgSettingsSchema` → `OrgConfig` / `OrgConfigSchema`
- Renamed `EffectiveConfig` → `EffectiveSettings` and `ResolvedConfig` → `ResolvedSettings`
- Renamed `loadSettings` / `saveSettings` / `loadSettingsWithValidation` / `minimizeSettings` → `loadConfig` / `saveConfig` / `loadConfigWithValidation` / `minimizeConfig`
- Renamed `settings-fields.ts` → `config-fields.ts` and `cli/utils/settings-prompt.ts` → `cli/utils/config-prompt.ts`
- Renamed CLI flag `cmr config repo expand --settings` → `--config` and `cmr config repo minimize --settings` → `--config`
- Renamed pre-existing `OrgConfig` (org runtime info) in `core/types/repository.ts` → `OrgInfo`; matching accessor `OrgService.getOrgConfig()` → `getOrgInfo()`. This frees the `OrgConfig` name for the cascade-config schema.

**Added:**

- `patterns: Record<string, string[] | string>` field in `ConfigSchema`. Previously dead data flagged as "Unknown keys" by `cmr config check`.
- `ConfigResolver.mergeBadges()` (by `name`) and `ConfigResolver.mergePatterns()` (per-key replacement). `EffectiveSettings` and `ConfigTrace` now expose `badges` and `patterns` alongside `vars`/`llm`/`display`.
- `cmr config check` now warns when `settings.json` coexists with `config.json` (orphan-coexistence case). The pre-existing error for `settings.json` *replacing* `config.json` is unchanged.

**Fixed:**

- `cmr config org init|edit|reset` and `cmr config repo init|edit` previously wrote to `.chimera-lab/settings.json` while `ConfigService` reads `.chimera-lab/config.json`. They now use `config.json`, eliminating orphan-file creation.
- All user-facing strings before the legacy-detection block now refer to `config.json` (the file the CLI actually reads). Strings inside `cmr config check` that *describe* legacy `settings.json` files keep the old name on purpose.
- `BadgesResolver.loadBadgeDefs()` no longer duplicates the org→repo merge logic; it delegates to `ConfigResolver`.
- `cmr repo template upgrade`: fetch and pull the latest template submodule commit before applying managed files (rolled in from previous \[Unreleased]).

### :notebook: v0.0.1 – <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->

All repositories adhere to the architectural principles and standards defined by the <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> --> organization.

These guidelines govern system architecture, structural conventions, and quality practices, serving as the baseline for all projects under this organization.

Visit [:globe_with_meridians: <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->](https://www.chimera-lab.com/)

### :notebook: v0.0.2 – AI Usage

AI may be used for non-critical tasks (documentation, wording, abstract planning) and, when appropriate, to generate initial code scaffolding.

Any AI-generated output is treated strictly as a starting point and is always carefully reviewed, modified, and validated by a human to enhance development productivity.

System design, architecture, core logic, and final implementation decisions remain fully human-driven.
