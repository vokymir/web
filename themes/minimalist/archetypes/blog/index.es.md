+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
# slug = ""  # solo cuando la URL deba diferir del nombre de la carpeta
summary = ""

# Los valores pueden ser simples o una tabla por idioma: { en = "...", cs = "...", es = "..." }.
# Hugo descarta una tabla en title/summary/description de primer nivel; para
# versiones localizadas usa [params]:
# [params]
# title = { en = "Hello", es = "Hola" }
# summary = { en = "Summary", es = "Resumen" }
+++
