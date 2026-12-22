+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
# slug = ""  # only when the URL must differ from the folder name
summary = ""

[params]
start_date = {{ dateFormat "2006-01-02" .Date }}
# end_date = 2026-12-31   # TOML date; omit while the project is ongoing
# kind = "hobby"          # pill shown in the projects list
# color = "#526b8a"       # optional hex accent
# apps = ["app-slug"]     # must exist under wasm/

# All public project facts live only here (no record.toml, no data/ files).
# Each [[params.details]] needs field and value; value supports inline Markdown
# and language tables ({ en = "...", cs = "...", es = "..." }).
# Mark the row also shown in the projects list with key = "languages"
# (optional, at most once per file); field is its display label.
# [[params.details]]
# field = "Languages"
# key = "languages"
# value = "HTML, CSS"
# [[params.details]]
# field = "Source"
# value = "[GitHub](https://github.com/...)"

# For localized title/summary, put language tables under [params] (Hugo drops
# top-level tables). Directory slugs live in content/projects/_index.<lang>.md
# (e.g. slug = "projekty" in _index.cs.md); nav uses the logical path /projects.
+++
