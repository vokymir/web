+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
# slug = ""  # only when the URL must differ from the folder name
summary = ""

# Values may be plain or language tables: { en = "...", cs = "...", es = "..." }.
# Top-level title/summary/description cannot be tables in Hugo; for localized
# versions put them here under [params] instead:
# [params]
# title = { en = "Hello", cs = "Ahoj" }
# summary = { en = "Summary", cs = "Shrnutí" }
+++
