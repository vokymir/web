# AGENTS.md

Project requirements. General preferences: `AGENTS_GENERAL.md`. Source of truth for the site: `HUGO_PERSONAL_SITE_SPEC.md`.

## Language tables: any value, any file

Any value may be plain (same in every language) or a table keyed by language, on one line and with `=` (not `:`):

```toml
kind = { en = "math/programming", cs = "hoho", es = "mates" }
```

- The default language (`en`) is required. Languages the site does not use yet (`es`) are ignored. A blank entry (`cs = ""`) means "not translated yet".
- A missing language falls back to the default; the text is dotted-underlined with a tooltip and listed in `missing-translations.md`.
- Works in `record.toml`, `hugo.toml` `[params]`, `data/*.toml`, `content/profile.toml`, nested values (`links[].name`, list elements) and front matter.
- Front matter: Hugo **discards** a table in top-level `title`, `summary`, `description` (and cannot localize `slug`, `date`, `draft`, ...). Put the table under `[params]` or in `record.toml`. `validate_source.py` fails on the discarded case.
- Long text: an inline table cannot span lines in TOML 1.0. Use a `[kind]` table header with `en = """..."""`.
- In templates: `partial "l10n.html" (dict "page" . "key" "kind")`, or `"value" $v "source" "file" "key" "k"`, or `"param" "author.email"`. Use `"focusable" false` inside links. Raw value without markup: `(partial "l10n/resolve.html" ...).value`. Sort pages by a localized title with `partial "l10n/sort.html"`, never by `.Title`.
- A key lives in `record.toml` or in front matter of a bundle, not both (validated).

## Tables

`partials/table.html` renders every table (scroll wrapper, caption, column and row headers). Markdown tables use it through `_markup/render-table.html`. Project fields: `records/project-fields.html` (the list), `records/project-field.html` (one cell), i18n `field_<key>`. Used on the project page (field/value) and the projects list (one row per project).

## Width

One width for header, content and footer: `--max` in `main.css`, applied only through `.wrap`. Do not add a width to a section. Header and footer rules sit on `.wrap` so they match the column.

## Request: INSTUCTIONS.md (2026-12-05), re-verified 2026-12-06 with Hugo 0.156, 0.165, 0.170

| # | Asked | Status |
|---|---|---|
| 1 | No `build` in front matter; use cascade | Done, after a fix. The earlier claim was false: Hugo does **not** merge a theme's `cascade` (`hugo config` showed none, `record.toml` and highlight pages were published). The cascade is in the site `hugo.toml`; the validators fail if it is missing or stops applying |
| 2 | No repetition of language-neutral data | Done. Validator fails on identical translated keys, on a key in both `record.toml` and front matter, and on an identical `slug` |
| 3 | Remove `pride`, `difficulty` | Done |
| 4 | Archetypes match highlights/projects | Done, checked with `hugo new content`. Archetypes show the table pattern |
| 5 | As much as sensible in the theme | Done, except `cascade` (impossible, see 1). Theme `min_version` is 0.156.0 (`hugo.Sites`; the old 0.146 was wrong) |
| 6 | Fallback to English, marked, reported | Done, generalized to any field. Report also lists tables lacking a language and front matter keys missing in a translation |

## Verification

```sh
python3 scripts/test_l10n.py     # fixtures: tables, fallback, error hints
python3 scripts/validate_source.py
./scripts/build.sh               # needs hugo >= 0.156
```

## Known gaps

- History: only the chronological list with filters exists. The desktop vertical time axis with occupation bars (spec section 8) is not built; `.timeline-*` CSS is unused.
- `i18n/*.toml` (UI strings) stay in Hugo's per-language files.
