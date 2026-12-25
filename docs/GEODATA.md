# Geopodaci i koordinatni sistem

Podaci su preuzeti 22.12.2026. Ponovna izgradnja: `pip install -r tools/requirements.txt`, zatim `python tools/build_geodata.py`.

## Izvori

| Podatak | Izvor | Rezolucija | Licenca |
|---|---|---|---|
| Reljef | [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/), ploča N44 E016 | 1″ (oko 31 × 22 m na ovoj širini) | Besplatna licenca GLO-30, uz obaveznu atribuciju ispod |
| Sana, bedemi, kule, kapija, litice | OpenStreetMap API 0.6 | ručno ucrtano, tačnost nije navedena | ODbL 1.0 |

Atribucija reljefa: *produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.*

Atribucija karte: © OpenStreetMap contributors. `public/data/osm.json` je izvod iz OSM baze i ostaje pod ODbL-om. Korito Sane u `terrain.bin` izvedeno je pomoću OSM ose.

OSM objekti: Sana `way/40425015` i `relation/1271019`; bedemi `way/786532920`; kapija `way/1074648362`; kule `way/1074648360`, `1074648361`, `1074648363`, `1074648364`; Ljubica `way/1281928852`.

Razmotren je i [GEDTM30 v1.1](https://zenodo.org/records/15689805) (30 m, CC BY 4.0), model golog tla. Odbačen je jer na liticama kod tvrđave ima vidljive dijagonalne artefakte, a autori ga označavaju samo za testiranje.

## Transformacija

Ishodište: **44.53768° N, 16.78582° E** (WGS84), uz kapiju na zapadnom kraju tvrđave. Visina ishodišta u modelu je **h0 = 424,0 m** (EGM2008).

1. WGS84 → lokalno istok/sjever (E, N) u metrima:
   `+proj=tmerc +lat_0=44.53768 +lon_0=16.78582 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m`
   Unutar 3 km izobličenje razmjere je zanemarivo (reda 10⁻⁷).
2. Lokalno → Three.js: `x = E`, `y = h − h0`, `z = −N`. Jedna jedinica je jedan metar, bez vertikalnog preuveličavanja. Sjever je `−z`.

`toLocal()` u `public/geo.js` računa korak 1 u pregledniku, uz odstupanje manje od 0,5 m unutar područja (testirano prema PROJ-u). Ishodište u UTM 33N (EPSG:32633): E 641877,6, N 4933145,6.

## Mreža visina

`terrain.bin`: 301 × 301 čvor, korak 20 m, kvadrat 6 × 6 km, int16 little-endian u decimetrima, redovi od sjevera ka jugu. Kubno preuzorkovano; korak od 20 m **ne znači** da je stvarna rezolucija bolja od oko 30 m.

**Ispravka korita.** U tjesnacu ispod tvrđave DEM razmazuje liticu preko uske rijeke, pa je Sana mjestimično bila oko 50 m previsoka. Skripta teren uz OSM osu spušta na nivo koji nizvodno ne raste: 562 čvora za više od 1 m, najviše 57,1 m.

## Gusti teren za prikaz 1530

`terrain1530.bin`: 301 × 301 čvor, korak 3 m, kvadrat 900 × 900 m oko tvrđave, int16 u 2 cm. Pravi ga `tools/build_1530_terrain.py` iz `terrain.bin`. Korak od 3 m **nije** mjerena rezolucija: greben, litica, zaravni, put i obala su dodani i mjestimično se razlikuju od satelitskog reljefa više od 50 m. Tabela razlika je u `REKONSTRUKCIJA-1530.md`. Ne koristiti za mjerenje. Prikaz „Danas“ koristi samo `terrain.bin`.

## Dolina i planine za prikaz 1530. na računaru

Pravi ih `tools/build_1530_daljina.py` iz istih izvora (Copernicus GLO-30, OpenStreetMap). `dolina1530.bin`: 601 × 601 čvor, korak 10 m, ±3 km. `planine1530.bin`: 401 × 401, korak 120 m, ±24 km. U `daljina1530.json` je osa Sane s visinom vode i poluširinom na svakoj tački; širina je iz OSM poligona vode. `pokrov1530.png` je zamišljen raspored šume, livada i šljunka, a `svjetlo1530.png` sjena brda za jutro i zalazak. Kvadrat 900 × 900 m oko tvrđave ostaje iz `terrain1530.bin`.

## Ograničenja

- Ovo je model površine (DSM), ne golog tla: u šumi visine uključuju krošnje.
- Litice su ublažene, a najviše tačke grebena snižene. Teren nije dovoljan za mjerenje ni za položaj pojedinačnog zida.
- Prikazan je današnji reljef, ne onaj iz 1530.
- Van pokrivenosti OSM poligona Sana se crta kao traka od 22 m (pretpostavljena širina).
