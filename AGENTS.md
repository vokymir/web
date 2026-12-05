# AGENTS.md

Project requirements. General preferences: `AGENTS_GENERAL.md`. Source of truth for the site: `HUGO_PERSONAL_SITE_SPEC.md`.

## Request: INSTUCTIONS.md (2026-12-05)

| # | Asked | Scope | Status |
|---|---|---|---|
| 1 | No `build` in front matter; use cascade | all content types, posts | Done. Cascade lives in `themes/minimalist/hugo.toml`. Validator rejects front-matter `build` unless commented `# build-exception:` |
| 2 | No repetition of language-neutral data | content, `hugo.toml`, `data/` | Done. Identical values moved to `record.toml` or plain scalars. Validator fails on identical translated keys in record bundles |
| 3 | Remove `pride` and `difficulty` from projects | records, layouts, JS, i18n, validator, archetype, spec | Done. Validator rejects both fields |
| 4 | Archetypes match `highlights/` or `projects/` | theme archetypes | Done. One bundle archetype per type. Site `archetypes/default.md` removed (it overrode the theme's) |
| 5 | Put as much as sensible in the theme | config, cascade, params defaults, archetypes | Done. `theme.toml` holds metadata, `hugo.toml` holds config |
| 6 | Language fallback to English, marked, reported | all layouts | Done. Partials `l10n.html`, `l10n/*`. Report: `scripts/report_translations.py` -> `missing-translations.md` |

## Verification

```sh
python3 scripts/validate_source.py
python3 scripts/validate_relationships.py
./scripts/build.sh          # needs hugo >= 0.146; writes missing-translations.md
hugo config | grep -A4 cascade   # theme cascade must show up
```

Not run in the session that made these changes: no Hugo binary available. Templates are unbuilt.
