+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
# slug = ""  # jen když se má URL lišit od názvu složky
summary = ""

[params]
start_date = {{ dateFormat "2006-01-02" .Date }}
# end_date = 2026-12-31   # datum ve formátu RRRR-MM-DD; u probíhajícího vynechat
# kind = "volnočas"       # štítek v seznamu projektů
# color = "#526b8a"       # volitelný hex akcent
# apps = ["app-slug"]     # musí existovat ve wasm/

# Veřejné údaje o projektu žijí jen tady (žádné record.toml ani data/ soubory).
# Každý [[params.details]] potřebuje field a value; value podporuje inline Markdown
# i tabulku podle jazyka ({ en = "...", cs = "...", es = "..." }).
# Řádek, který se má zobrazit i v seznamu projektů, označte key = "languages"
# (volitelné, nejvýše jednou v souboru); field je jen popisek.
# [[params.details]]
# field = "Jazyky"
# key = "languages"
# value = "HTML, CSS"
# [[params.details]]
# field = "Zdroj"
# value = "[GitHub](https://github.com/...)"

# Lokalizovaný title/summary pište jako tabulku pod [params] (Hugo top-level
# tabulky zahodí). Slug složky patří do content/projects/_index.<lang>.md
# (např. slug = "projekty" v _index.cs.md); navigace používá logickou cestu /projects.
+++
