+++
title = "{{ replace .File.ContentBaseName "-" " " | title }}"
date = {{ dateFormat "2006-01-02" .Date }}
draft = true
# slug = ""  # overrides only the last URL segment; directory slugs are set in _index.<lang>.md
# summary = ""
# Any value may be plain or a language table: { en = "...", cs = "...", es = "..." }.
# The default language (en) is required; blank non-default entries fall back.
# Hugo discards a table in top-level title/summary/description: use [params] for those.
+++
