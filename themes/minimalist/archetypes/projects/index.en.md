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
# apps = ["app-slug"]     # must exist under wasm/

# Only these entries appear in "Project details". Any field/value pair is fine;
# leave an entry out and no row is shown. Markdown works in value.
# [[params.details]]
# field = "Languages"
# value = "HTML, CSS"
# [[params.details]]
# field = "Source"
# value = "[GitHub](https://github.com/...)"
+++
