+++
title = "osobní web"
date = 2026-12-22
slug = "osobni-web"
summary = "tento web v SSG hugo"
[params]
start_date = 2026-01-01
end_date = 2026-12-22
kind = "volnočas"

[[params.details]]
field = "Jazyky"
key = "languages"
value = "hugo, html, css, js, toml, python"
[[params.details]]
field = "Zdroj"
value = "[github.com/jakubvokoun/personal_website](https://github.com/jakubvokoun/personal_website)"
+++

Už dlooouho jsem chtěl někam psát. Blogy, nebo prostě jen tak. No, ale ono to
není tak lehké, chtěl jsem, aby si to mohli číst ostatní a nechtěl jsem, aby to
bylo hostované někde, kde na to nemůžu. No prostě, jsem i před sebe stavěl
překážky.

Pak mě jednou napadlo, že by mi to mohla vyrobit hlava gumová a já bych mohl
psát. Zkusil jsem to, ale musel jsem chudákovi hlavě dost pomoct a pak si to
defacto předělat po svém, páč jsem prostě nebyl spokojený. Chtěl jsem, aby to
bylo responzivní, ale aby se web jinak tvářil, jakože je z devadesátek.

No a pak jsem si řekl, že by byla sranda mít vícejazyčný web, abych mohl nějaký
blog třeba napsat česky, jiný anglicky a tak. No to byl nápad, ale to pomohl
udělat hlaváč plechový, tak dobrý. A ta španělština do toho je fakt už spíš
sranda.

Je to celý udělaný v hugíkovi, zdroják je na githubu (push do `master` větve
spustí workflow a build se pošle do `pages`, kam zase kouká DNSko z vedosu kde
jsem si koupil doménu). Je to celý celkem jednoduchý a za těch ~ 150,- Kč/rok mi
to přijde jako srandička.

Fakt se těším na to psaní, gumová hlava tvrdí, že mi tu bude fungovat tex
(katex) a taky code bloky, vida já to hned zkusím:

$$
    x = 12
$$

```odin
package main

main :: proc() {
    x := 12
}
```

No, nebylo to bezbolestný - ten katex se musel nějak zapnout, syntax
highlighting pro odina nejdřív fungoval, pak ne, tak kdo ví (uznávám, odin není
zrovna _mainstream_ jazyk).

Nadšený jsem taky z goat counteru - fakt analytika bez cookies. Když jsem
zkoumal možnosti, tak mě ohromilo, co všechno jsou schopni lidé chtít. Chápu, že
chceš vědět odkud lidi chodí na web, který tlačítka se hodně mačkají a tak
podobně. Ale někdo chce i vidět přímo _relaci_ nějakýho (anonymního) člověka,
přímo pozorovat, jak se snaží někam na webu dostat - a podle toho pak web
upravit. No, na to jsem se vykašlal, to ani goat counter neumí. Ale pro to co
potřebuju (= nějaký statistiky ano, ale spíš informativní) je to super, navíc
myslí na GDPR a tak podobně.

Ve webovém světě se moc nevyznám (teda, docela umím html,css,js a wordpress :)
dřív jsem nad tím trávil dost času, ale pak jsem si řekl, že je zbytečný mít
server na skoro všechno co dělám, a ve světě bez wp se teda nevyznám), tak 
tenhle projekt je pro mě velice informativní (ale ne vždy úplně radostný).
