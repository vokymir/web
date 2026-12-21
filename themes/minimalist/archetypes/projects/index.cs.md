+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
summary = ""

[params]
start_date = {{ dateFormat "2006-01-02" .Date }}
# end_date = YYYY-MM-DD   # while still ongoing, omit
kind = ""
languages = []
# color = "#526b8a"
# ai = "none"             # none | assisted | heavy
# apps = ["app-slug"]     # musí existovat ve wasm/
# [[params.links]]
# name = "Zdrojový kód"
# url = "https://..."
+++
