+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
# slug = ""  # solo cuando la URL deba diferir del nombre de la carpeta
summary = ""

[params]
start_date = {{ dateFormat "2006-01-02" .Date }}
# end_date = 2026-12-31   # fecha TOML; omítela mientras el proyecto siga activo
# kind = "pasatiempo"     # etiqueta en la lista de proyectos
# color = "#526b8a"       # acento hexadecimal opcional
# apps = ["app-slug"]     # debe existir bajo wasm/

# Todos los datos públicos del proyecto viven solo aquí (sin record.toml ni data/).
# Cada [[params.details]] necesita field y value; value admite Markdown en línea
# y tablas por idioma ({ en = "...", cs = "...", es = "..." }).
# Marca la fila que también aparece en la lista de proyectos con
# key = "languages" (opcional, como máximo una vez por archivo); field es la etiqueta.
# [[params.details]]
# field = "Idiomas"
# key = "languages"
# value = "HTML, CSS"
# [[params.details]]
# field = "Fuente"
# value = "[GitHub](https://github.com/...)"

# Para title/summary localizados usa tablas bajo [params] (Hugo descarta las
# tablas de primer nivel). El slug del directorio va en
# content/projects/_index.<lang>.md (p. ej. slug = "proyectos" en _index.es.md);
# la navegación usa la ruta lógica /projects.
+++
