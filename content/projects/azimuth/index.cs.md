+++
title = "Azimut"
date = 2026-12-05
slug = "azimut"
summary = "Jednoduchý tvořič azimutové hry."
[params]
start_date = 2024-06-03
kind = "hra"
languages = ["odin", "wasm"]
apps = ["azimuth"]

[[params.details]]
field = "Jazyky"
value = "Odin, WebAssembly"
[[params.details]]
field = "Použití AI"
value = "S pomocí AI"
[[params.details]]
field = "Aplikace"
value = "azimuth"
[[params.details]]
field = "Zdroj"
value = "[github.com/vokymir/azimuth](https://github.com/vokymir/azimuth/)"
+++

Jednoduchá aplikace na tvoření azimutové hry (napsaná v Odinu). Pravidla hry
jsou popsaná v aplikaci níže. Původně byla napsaná na koleni v noci před hrou,
abychom si zjednodušili práci na
[rojálovské](https://prestice.royalrangers.cz) klukovské výpravě.

Časem jsem k pythonu přidal flask a hostoval zdarma na pythonanywhere. To mě
přestalo bavit, když jsem (kvůli free verzi) se musel každý měsíc přihlásit. No
a tak když mě napadlo udělat si [webík](/cs/projects/osobni-web/), přepsal jsem
apku do odina s wasm a hostuju jí tady. Algoritmy jsem psal sám, ale s integrací
do wasm (v odinovi jsem psal poprvé) jsem si nechal poradit od plechové hlavy
(jo a taky s github workflows, ty mě fakt neberou).
