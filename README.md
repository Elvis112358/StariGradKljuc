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
  - `index.html`, `app.js` — prizor, pogledi s ispisom porijekla („Šta je odakle?“) i kontrole; `svijet1530.js` — prizor 1530. za računar (cijela dolina, snimljeni materijali, trava, voda, logor), `scene1530.js` — lakši prizor za telefon (ista dolina i cijeli tok Sane, manje drveća i trave) i ono što im je zajedničko.
  - `uvod.js`, `uvod/` — uvodni video (oko 15 sekundi) koji ide dok se prizor učitava i na kraju prelazi u početnu. Pušta se jednom po posjeti; `/?uvod` ga pušta uvijek. `uvod/*.webp` je njegov zadnji kadar, potamnjen osim starog grada i logorske vatre, i ostaje kao pozadina početne
  - `kamera.js`, `brzina.js` — mirna kamera i prilagođavanje oštrine i opterećenja grafici posjetioca
  - `menu.js` — meni na telefonu, zajednički za sve stranice. „Zakorači u 1530.“ otvara prizor preko cijelog ekrana (klasa `immersive`); „Nazad“ i „Izlaz“ vraćaju naslovnicu
  - `layers.js`, `geo.js` — prikaz „Danas“, SVG zamjena (`?svg`), koordinate i visine
  - `hronologija.js`, `hronologija-tekst.js`, `hronologija-obrisi.js`, `sjaj.js`, `hronologija.css`, `hronologija/` — „Kroz vrijeme“: događaji na skrol ispod prizora, s timelineom lijevo; tekst i kadrovi, obrisi za klik, sjaj i slike. Opis: `docs/hronologija/README.md`
  - `cinjenice.html` — činjenice s izvorima, predanja i licence
  - `knjiga.html`, `knjiga.js`, `knjiga-tekst.js` — knjiga iz 1531. i prijevod; `knjiga/` — skenovi
  - `data/`, `tex/` — generisani podaci i teksture, ne uređuju se ručno. Računar učitava punu verziju, a telefon `*-lako` i `tex/lako/`. Snimljena mjesta su ista na oba, a telefon ih učitava tek na klik i drži samo jedno
- `tools/build_1530.sh` — teren, proceduralne teksture i Blender model sa svjetlom za 1530, u dvije verzije; raspored je u `tools/layout_1530.json`, oblik stijene u `tools/stijena.py`
- `tools/build_1530_textures.py` — kamen, stijena i trava iz CC0 materijala s Poly Havena
- `tools/build_1530_wood.py` — šindra, daske, brvna i slama za računar, isto s Poly Havena; telefon ima računate slike. Kad se promijeni samo materijal, snimljenoj tvrđavi se ne računa ponovo svjetlo: stare `*-boja-*.npy` se preimenuju u `*-boja-stara-*.npy`, pokrene se `peci.py` sa `samo_boja=1`, pa `peci_slike.py`
- `tools/build_1530_daljina.py`, `tools/build_1530_svijet.py`, `tools/build_1530_logor.sh`, `tools/blender/` — samo za računar: dolina i tok Sane, podloge i drveće, ljudi i konji u logoru
- `public/film/` — snimljena mjesta u prizoru za računar: `mjesta.js` (gdje su i kuda gledaju), `film.js` (prelaz iz modela u snimak i nazad), `okvir.js` i `snimak.js` (vanjski snimci), `soba.js` (soba u kuli s vatrom, svijećama i kraljem), `zvuk.js`, `ulaz.js` (ikone vrata kojima se ulazi klikom), a u folderima su slike. Oživljena tvrđava: `tvrdjava.js` i `sazmi.js` (snimljena površina), `zivot.js` (zastave i ptice), `ljudi.js` i `raspored.js` (ko je gdje i kako hoda)
- `tools/podgradje.py` — kuće i crkva u podgrađu, zajedničko modelu i snimcima
- `tools/film/` — kako nastaju snimci (vidi „Snimljena mjesta“)
- `tools/artefakt.mjs` — samostalna stranica s prizorom, za pregled prije spajanja na `main`
- `tools/build_knjiga.py` — slike za knjigu iz skeniranih strana
- `tools/build_geodata.py` — ponovo gradi `public/data/` iz otvorenih izvora
- `tools/poredi.mjs`, `tools/poredi.html` — poređenje brzine i slike dvije verzije
- `tools/uvod.mjs`, `tools/uvod.html`, `tools/uvod-let.js` — snimanje uvodnog videa; putanja, tempo i svjetlo su u `uvod-let.js`
- `docs/REKONSTRUKCIJA-1530.md` — porijeklo i pouzdanost svakog dijela rekonstrukcije
- `tools/ljiljan.py` — zlatni ljiljan za timeline (Blender)
- `docs/hronologija/` — kako se mijenja hronologija i upute po kojima su slike napravljene
- `docs/RESEARCH.md` — istraživanje i nalazi iz knjige
- `docs/hronologija/` — upute, tekstovi i referentne slike za izradu slika nove hronologije u ChatGPT-u
- `docs/GEODATA.md` — izvori, licence, koordinatni sistem i ograničenja

## Poređenje dvije verzije

`npm run poredi`, zatim `http://localhost:3100`. „Prije“ je verzija objavljena 22.12.2026. (`c92a63d`), a „sada“ su datoteke u `public/`. Za drugu raniju verziju: `npm run poredi -- <commit ili grana>`.

- **Klizač** prikazuje obje verzije u istom kadru, a **Prije** i **Sada** po jednu, sa sličicama u sekundi dok se kamera kreće.
- **Izmjeri razliku** prolazi svih deset pogleda (oko dvije minute) i daje tabelu: rad grafike po slici, sličice u sekundi, oštrina u pokretu, opterećenje u mirovanju i razlika u slici, posebno za tvrđavu i okolinu.

Alat radi samo lokalno i ne objavljuje se.

## Snimanje uvodnog videa

Potreban je [ffmpeg](https://ffmpeg.org). `npm run uvod`, zatim `http://localhost:3200`: klizač pokazuje kadar u odabranoj sekundi, a dugmad snimaju verziju za računar (1600 × 800) i za telefon (720 × 1320) u `public/uvod/`, zajedno s pozadinom početne. Jedno snimanje traje 5 do 10 minuta. „Samo pozadina početne“ za pola minute napravi samo te dvije slike; koliko je šta tamno ili svijetlo određuje `dusk()` u `uvod-let.js`. Video ponovo snimiti poslije svake izmjene modela, terena, svjetla ili pogleda „Logor“; ako alat javi drugo mjesto drvoreza, upisati ga u `ART` u `public/uvod.js`. Samo jače ili slabije pakovanje, bez novog snimanja: `npm run uvod -- kodiraj`.

## Snimljena mjesta

Traži Blender 5.3 i Python s `numpy`, `opencv-python`, `Pillow` i `OpenEXR`. `FILM_RAD` je radni folder izvan repozitorija, s materijalima s Poly Havena (`ph/tex`, `ph/hdri`) i modelima ljudi i logora iz `tools/blender/`.

0. `blender -b -P tools/film/flora.py -- izlaz=FILM_RAD/film/flora.blend` jednom napravi raslinje: visoku i nisku travu, klasje, slamke, oblutke i osam stabala (lipa, hrast, bukva, vrba) s pravim listovima. Gajevi, stabla po livadama i vrbe uz vodu su u `public/data/stabla1530.json`, zajednički za snimljena mjesta i 3D model; `film.py` s `stabla=1` ga ponovo rasporedi. Poslije toga treba ponovo izračunati snimke na kojima se ta stabla vide.
1. `blender -b -P tools/film/film.py -- izlaz=mjesto.exr pogled=ime pano=1 w=6144 h=3072 spp=20 narod=…` računa puni krug oko posjetioca. Mjesta su u `VIEWS` u toj skripti. Na procesoru sa osam niti traje 30 do 70 minuta. Svjetlo: `sunce=azimut,visina boja= jacina= svod= nebo=`. Napolju obavezno i `prozirno=1`: bez toga je nebo upečeno u sliku, pa oblaci ne putuju, a rub planina bude iz kocki. Ljudi se prave na tlu koje je važilo tog dana: kad se promijeni teren, prije računanja provjeriti stoje li na zemlji. Za probu prije punog kruga: `oko=E,N,visina smjer=azimut,nagib,vidno_polje w=960 h=560`.
2. `blender -b -P tools/film/nebo.py -- nebo.hdr nebo.exr SUNCE SMJER 4096` daje samo nebo. `SMJER` je azimut početnog pogleda tog mjesta, a `SUNCE` azimut sunca (128, u logoru 156).
3. `python tools/film/pano.py mjesto.exr nebo.exr public/film/mjesto [ekspozicija] [izmaglica]` pravi slike za stranicu. `SVOD` mora biti isti kao `svod=` iz prvog koraka, `MAGLA` je gustoća magle u dolini, a `MAGLA_OKO` visina oka iznad vode.
4. Mjesto upisati u `public/film/mjesta.js`, pogled u `VIEWS` u `app.js` (`kod` je pogled s dugmetom iz kojeg se vide vrata), vrata u `ulazi` u `app.js`, a porijeklo u `docs/REKONSTRUKCIJA-1530.md`. `npm test` provjerava da je sve tu.

Trava ne smije zakloniti Sanu, puteve i ljude: `seen()` u `film.py` joj ograničava visinu na pravcu između kamere i onoga što se mora vidjeti, a `village()` je drži nisko u naselju i oko crkve i gazi je u dvorištima. Kad se kamera pomjeri, prvo jedna proba u malom, pa tek onda pun krug.

Klik na vrata vodi kameru modela tačno na mjesto i u smjer početnog kadra snimka (`frame()` u `film.js`: `eye`, `az` i `start` iz `mjesta.js`), pa se model pretopi u snimak bez skoka. Poslije novog snimka provjeriti da se model i snimak poklapaju; ako su ljudi na snimku viši ili niži nego u modelu, treba ispraviti visinu oka u `mjesta.js`.

Čovjek koji u logoru grije ruke kreće se u krug od 8 sekundi (`loop: 'grije'` u `mjesta.js`). `tools/blender/grije.py` pravi lik i kosti, `film.py` s `gluma=…/grije mjesto=E,N prema=E,N slike=0:96:1 kadar=x0,y0,x1,y1` crta samo dio slike oko njega, prvo bez njega pa sliku po sliku, a `slojevi_glume.py` od toga pravi `grije.webp` i dio panorame s njegovom sjenom, koji zatim uzima `pano.py`.

Soba u kuli ide drugačije: `soba.py` računa posebno dan, vatru i svijeće, `slojevi.py` ih pretvara u slojeve koje stranica miješa uživo, a `lik.py`, `lik_slika.py` i `tempera.py` prave kralja i portret.

### Snimljena površina tvrđave

Zidovi, krovovi i stijena tvrđave mogu se obilaziti sa svih strana, a izgledaju kao snimci: Cycles izračuna svjetlo i kamen u svakoj tački površine i upiše ih u sliku omotanu oko mreže (`public/film/tvrdjava/`). Vrijedi za jutro; u zalazak se vidi model sa živim svjetlom.

1. `blender -b -P tools/film/film.py -- pogled=kapija bez=trava,suma model=kljuc.blend peci=bilje` raspoređuje žbunje po stijeni (samo kad se mijenja stijena).
2. Isto s `peci=grad strana=4096 gustoca=40 spp=24` računa zidove i krovove (oko 25 minuta), a `peci=stijene` stijenu. Dijelovi su u `DIJELOVI` u `peci.py`. Još jednom s `maska=1` (dvije minute) daje raspored kamena, potreban za oštrinu izbliza.
3. `python tools/film/peci_slike.py FILM_RAD/pec public/film/tvrdjava grad grad-dopuna tabor ljubica podgradje` pravi slike i mrežu za stranicu. Tu se skida i zrno i određuje boja kamena i sjene (`KRECNJAK`, `SJENA`, `DUBOKO`), pa za drugu nijansu ne treba ponovo računati svjetlo.

Stijena ispod zidova ostaje živi materijal. Proba sa snimljenim svjetlom oko osmougaone kule odbačena je 25.12.2026. (odluka vlasnika): razlika se jedva vidi, a krug od 29 m dodaje 1,1 MB. Kod probe je u historiji grane, commit `8458516`.

Poslije svake izmjene tvrđave ili stijene u modelu površinu treba ponovo izračunati, inače se jutro i zalazak razlikuju.

### Ljudi na oživljenoj tvrđavi

1. `blender -b -P tools/blender/hod.py -- PH/model MPFB/sys SLIKE konj.blend RADNI/hod straza1,zena` oblači lik i računa hod, stajanje ili rad (oko minutu i po po liku). Bez popisa pravi svih 18 tipova. Lica, boje odjeće i pokreti su u `hod.py`, a krojevi u `narod.py`.
2. `python -I tools/film/ljudi_zapis.py RADNI/hod public/film/ljudi` pakuje likove za stranicu. Svaki tip ima dvije mreže: laku, koja se dijeli među svima istog tipa, i `-blizu.bin` s tkanjem, kožom i kosom, koja se učita tek kad mu posjetilac priđe.
3. Ko je gdje i kojim putem hoda upisuje se u `CAST` u `public/film/raspored.js`. `npm test` provjerava da niko ne skače i da se datoteke slažu s popisom.

### Hod kroz grad i unutrašnjost

„Istraži grad“ (`public/film/istrazi.js`) daje posjetiocu crtača iz poslanstva. Podloga za hod se pravi u pregledniku iz mreža koje se i crtaju (`svijet-hoda.js`), pravila su u `prohod.js` (`BODY`: koliko je širok, visok i preko čega korača), kamera u `iza.js`, a ponašanje ljudi u `susret.js`. Sve troje se provjerava u `npm test` bez grafike.

Kapija i tri kule imaju unutrašnjost (`public/film/unutra.js`), koja postoji samo dok se hoda:

1. `blender -b --factory-startup -P tools/unutra_1530.py -- FILM_RAD/film/unutra.blend` pravi sobe prema otvorima iz `build_1530_model.py` i `public/film/unutra/otvori.json`: okvire koje stranica izreže iz zidova i tla, mjesta vatri i portreta.
2. `film.py` kao za snimljenu površinu, uz `soba=film/unutra.blend peci=unutra strana=4096 gustoca=72 spp=64`, a zatim još jednom sa `samo_boja=1 raspored=1`. Na procesoru sa osam niti traje oko 35 minuta. Ako su neke daske crne ili nose sliku druge daske, dvije plohe leže jedna preko druge u slici: `apart()` u `peci.py` ih za sobe razdvaja, a `samo_mreza=1` daje samo raspored, za provjeru bez računanja svjetla.
3. `python tools/film/peci_slike.py FILM_RAD/pec public/film/unutra unutra`. `indoors()` diže svjetlo u sobi kako bi ga vidjelo oko koje se priviklo.

Poslije izmjene kula ili kapije u modelu ponoviti sva tri koraka.

## Railway

Railway prati GitHub granu `main` i pokreće `npm start` (Node, port `PORT` iz Railway okruženja). Healthcheck je `/`. Izmjene na grani trebaju same pokrenuti novi deployment; provjera je opisana u `CLAUDE.md`. Postojeća domena ostaje ista.

## Za nastavak u Claudeu

Pročitati `CLAUDE.md` i `docs/RESEARCH.md` prije mijenjanja modela.
