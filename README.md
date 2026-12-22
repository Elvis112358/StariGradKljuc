# Stari Grad Ključ — Ključ 1530

Interaktivna edukativna 3D web-skica Ključa na Sani inspirisana crtežom iz putopisa Benedikta Kuripešića (1530).

**Status:** rani prototip; nije naučno vjerna rekonstrukcija.

- GitHub repozitorij: https://github.com/Elvis112358/StariGradKljuc
- Zaseban Railway prototip: https://kljuc-1530-production.up.railway.app/
- Railway servis je povezan s granom `main`. Prvi deployment iz GitHuba uspješno završen 22.12.2026.

## Pokretanje

Node 20+: `npm start`, zatim `http://localhost:3000`. Nije potrebna instalacija npm paketa. Za 3D biblioteke i historijsku sliku potreban je internet.

## Railway

Railway prati GitHub granu `main` i pokreće `npm start` (Node, port `PORT` iz Railway okruženja). Healthcheck je `/`. Izmjene na grani pokreću novi deployment. Postojeća domena ostaje ista.

## Za nastavak u Claudeu

Pročitati `CLAUDE.md` i `docs/RESEARCH.md` prije mijenjanja modela.
