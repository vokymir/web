+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
summary = ""

[params]
start_date = {{ dateFormat "2006-01-02" .Date }}
# end_date = RRRR-MM-DD   # while still ongoing, omit
kind = ""
languages = []
# color = "#526b8a"
# apps = ["app-slug"]     # musí existovat ve wasm/

# Do „Údajů o projektu“ se dostane jen to, co sem napíšete. Libovolný pár
# field/value; co neuvedete, to se nezobrazí. V value funguje Markdown.
# [[params.details]]
# field = "Jazyky"
# value = "HTML, CSS"
# [[params.details]]
# field = "Zdroj"
# value = "[GitHub](https://github.com/...)"
+++
