+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
# slug = ""  # jen když se má URL lišit od názvu složky
summary = ""

# Hodnoty mohou být prosté, nebo tabulka podle jazyka: { en = "...", cs = "...", es = "..." }.
# Hugo zahodí tabulku v top-level title/summary/description; lokalizované verze
# proto pište pod [params]:
# [params]
# title = { en = "Hello", cs = "Ahoj" }
# summary = { en = "Summary", cs = "Shrnutí" }
+++
