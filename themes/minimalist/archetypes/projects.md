+++
title = "{{ replace .Name "-" " " | title }}"
date = {{ .Date.Format "2006-01-02" }}
draft = true
slug = "{{ .Name }}"
summary = ""
[build]
publishResources = false
+++

