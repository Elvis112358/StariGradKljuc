# Stari Grad Ključ — Ključ 1530

Interaktivna edukativna 3D web-skica Ključa na Sani inspirisana crtežom iz putopisa Benedikta Kuripešića (1530).

**Status:** rani prototip. Reljef i tok Sane su stvarni i georeferencirani; visine kula i zidova, krovovi i kuće su spekulativni.

- GitHub repozitorij: https://github.com/Elvis112358/StariGradKljuc
- Zaseban Railway prototip: https://kljuc-1530-production.up.railway.app/
- Railway servis je povezan s granom `main`. Prvi deployment iz GitHuba uspješno završen 22.12.2026.

## Pokretanje

Node 20+: `npm start`, zatim `http://localhost:3000`. Testovi: `npm test`. Nije potrebna instalacija npm paketa. Za 3D biblioteku (esm.sh) potreban je internet.

## Struktura

- `public/` — sve što server objavljuje: `index.html`, `app.js` (scena i kontrole), `layers.js` (teren i slojevi), `geo.js` (koordinate i visine), `data/` (generisani podaci)
- `tools/build_geodata.py` — ponovo gradi `public/data/` iz otvorenih izvora
- `docs/GEODATA.md` — izvori, licence, koordinatni sistem i ograničenja

## Railway

Railway prati GitHub granu `main` i pokreće `npm start` (Node, port `PORT` iz Railway okruženja). Healthcheck je `/`. Izmjene na grani pokreću novi deployment. Postojeća domena ostaje ista.

## Za nastavak u Claudeu

Pročitati `CLAUDE.md` i `docs/RESEARCH.md` prije mijenjanja modela.
