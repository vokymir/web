+++
title = "azimut"
date = 2026-12-05
slug = "azimut"
summary = "jednoduchý tvořič out-door azimutové hry"
[params]
start_date = 2024-06-03
end_date = 2026-12-05
kind = "příprava hry"
apps = ["azimuth"]

[[params.details]]
field = "jazyky"
key = "languages"
value = "odin, wasm"
[[params.details]]
field = "plechová hlava"
value = "pomohla s wasm"
[[params.details]]
field = "zdroj"
value = "[github.com/vokymir/azimuth](https://github.com/vokymir/azimuth/)"
+++

Jednoduchá aplikace na tvoření azimutové hry (napsaná v Odinu). Pravidla hry
jsou popsaná v aplikaci níže. Původně byla napsaná na koleni v noci před hrou,
abychom si zjednodušili práci na
[rojálovské](https://prestice.royalrangers.cz) klukovské výpravě.

Časem jsem k pythonu přidal flask a hostoval zdarma na pythonanywhere. To mě
přestalo bavit, když jsem (kvůli free verzi) se musel každý měsíc přihlásit. No
a tak když mě napadlo udělat si [webík](/cs/projekty/osobni-web/), přepsal jsem
apku do odina s wasm a hostuju jí tady. Algoritmy jsem psal sám, ale s integrací
do wasm (v odinovi jsem psal wasm poprvé) jsem si nechal poradit od plechové 
hlavy (jo a taky s github workflows, ty mě fakt neberou).
