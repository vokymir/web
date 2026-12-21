+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
summary = ""

[params]
start_date = {{ dateFormat "2006-01-02" .Date }}
# end_date = YYYY-MM-DD   # omit while the project is ongoing
kind = ""
languages = []
# color = "#526b8a"
# ai = "none"             # none | assisted | heavy
# apps = ["app-slug"]     # must exist under wasm/
# [[params.links]]
# name = "Source code"
# url = "https://..."
+++
