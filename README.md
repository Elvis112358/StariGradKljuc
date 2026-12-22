# Stari Grad Ključ — Ključ 1530

Interaktivni 3D prizor Ključa na Sani iz augusta 1530, prema maketi iz Vojnog muzeja u Beogradu (nacrt A. Deroko, izrada P. Bibić) i drvorezu iz putopisa Benedikta Kuripešića, i cijela knjiga iz 1531. s bosanskim prijevodom.

**Status:** prototip. Dolina, tok Sane i tlocrti ostataka su georeferencirani. Greben je u prikazu 1530. dorađen prema fotografijama, a visine, kuće i logor su pretpostavka. Izgled tvrđave slijedi maketu, a podgrađe, Ljubica i logor drvorez: `docs/REKONSTRUKCIJA-1530.md`. Prijevod knjige je radni.

- GitHub repozitorij: https://github.com/Elvis112358/StariGradKljuc
- Zaseban Railway prototip: https://kljuc-1530-production.up.railway.app/
- Railway servis je povezan s granom `main`. Railway aplikaciji je 22.12.2026. dat pristup ovom repozitoriju na GitHubu; bez toga se objava ne pokreće sama.

## Pokretanje

Node 20+: `npm start`, zatim `http://localhost:3000`. Testovi: `npm test`. Nije potrebna instalacija npm paketa. Za 3D biblioteku (esm.sh) potreban je internet.

## Struktura

- `public/` — sve što server objavljuje:
  - `index.html`, `app.js` — prizor, pogledi s ispisom porijekla („Šta je odakle?“), historija Ključa i kontrole; `scene1530.js` — teren, šuma, voda, nebo i svjetlo 1530.
  - `kamera.js`, `brzina.js` — mirna kamera i prilagođavanje oštrine i opterećenja grafici posjetioca
  - `menu.js` — meni na telefonu, zajednički za prizor i knjigu. Na telefonu „Zakorači u 1530.“ otvara prizor preko cijelog ekrana (klasa `immersive`); „Nazad“ i „Izlaz“ vraćaju naslovnicu
  - `layers.js`, `geo.js` — prikaz „Danas“, SVG zamjena (`?svg`), koordinate i visine
  - `knjiga.html`, `knjiga.js`, `knjiga-tekst.js` — knjiga iz 1531. i prijevod; `knjiga/` — skenovi
  - `data/`, `tex/` — generisani podaci i teksture, ne uređuju se ručno. Računar učitava punu verziju, a telefon `*-lako` i `tex/lako/`
- `tools/build_1530.sh` — teren, proceduralne teksture i Blender model sa svjetlom za 1530, u dvije verzije; raspored je u `tools/layout_1530.json`, oblik stijene u `tools/stijena.py`
- `tools/build_1530_textures.py` — kamen, stijena i trava iz CC0 materijala s Poly Havena
- `tools/build_knjiga.py` — slike za knjigu iz skeniranih strana
- `tools/build_geodata.py` — ponovo gradi `public/data/` iz otvorenih izvora
- `tools/poredi.mjs`, `tools/poredi.html` — poređenje brzine i slike dvije verzije
- `docs/REKONSTRUKCIJA-1530.md` — porijeklo i pouzdanost svakog dijela rekonstrukcije
- `docs/RESEARCH.md` — istraživanje i nalazi iz knjige
- `docs/GEODATA.md` — izvori, licence, koordinatni sistem i ograničenja

## Poređenje dvije verzije

`npm run poredi`, zatim `http://localhost:3100`. „Prije“ je verzija objavljena 22.12.2026. (`c92a63d`), a „sada“ su datoteke u `public/`. Za drugu raniju verziju: `npm run poredi -- <commit ili grana>`.

- **Klizač** prikazuje obje verzije u istom kadru, a **Prije** i **Sada** po jednu, sa sličicama u sekundi dok se kamera kreće.
- **Izmjeri razliku** prolazi svih deset pogleda (oko dvije minute) i daje tabelu: rad grafike po slici, sličice u sekundi, oštrina u pokretu, opterećenje u mirovanju i razlika u slici, posebno za tvrđavu i okolinu.

Alat radi samo lokalno i ne objavljuje se.

## Railway

Railway prati GitHub granu `main` i pokreće `npm start` (Node, port `PORT` iz Railway okruženja). Healthcheck je `/`. Izmjene na grani trebaju same pokrenuti novi deployment; provjera je opisana u `CLAUDE.md`. Postojeća domena ostaje ista.

## Za nastavak u Claudeu

Pročitati `CLAUDE.md` i `docs/RESEARCH.md` prije mijenjanja modela.
