# CLAUDE.md — kompletan kontekst za nastavak razvoja

## Projekt i cilj
Korisnik želi zaseban javni GitHub/Railway projekt **Stari Grad Ključ**. Tema: srednjovjekovna tvrđava Ključ na Sani i podgrađe prikazani na crtežu pripisanom Benediktu Kuripešiću iz 1530. godine. Treba kombinovati historijski crtež sa stvarnim današnjim reljefom, tokom rijeke Sane i položajem ruševina i pružiti posjetiocima interaktivno iskustvo iz više uglova, mogućnost poređenja „1530. / danas“, opis izvora i razine pouzdanosti rekonstrukcije. Jezik javnog UI-ja bosanski.

## Postojeće stanje
- GitHub repozitorij `Elvis112358/StariGradKljuc`, javni, osnovna grana `main`. Pristup za pisanje odobren je 22.12.2026. i početni kod je objavljen.
- Railway projekt `kljuc-1530` napravljen u prethodnoj sesiji; demo adresa: `https://kljuc-1530-production.up.railway.app/`. Prvobitna Railway funkcija je 22.12.2026. zamijenjena GitHub izvorom `Elvis112358/StariGradKljuc@main` na istom servisu. Prvi deployment je `SUCCESS`. Start komanda je `npm start`, healthcheck `/`. Domena je ostala ista. Spajanja PR-ova 1 i 2 nisu sama pokrenula objavu, pa je 22.12.2026. verzija objavljena ručno i repozitorij je ponovo povezan.
- Sve što se objavljuje je u `public/`; `server.js` služi samo taj folder. Struktura je u `README.md`.
- Frontend koristi Three.js preko `esm.sh` i SVG fallback (`?svg` ga prisilno uključuje). Glavni prikaz je prizor 1530. s deset pogleda (uz svaki stoji „Šta je odakle?“, u `VIEWS` u `app.js`), jutarnjim i večernjim svjetlom i preklapanjem drvoreza u pogledu „Logor“; „Danas“ prikazuje samo reljef i OSM tlocrte.
- Model 1530. je proceduralan: `tools/layout_1530.json` → `tools/build_1530.sh` (Python, Blender 5.3, glTF Transform). GLB i teren se ne uređuju ručno. Prave se dva paketa: puni za računar i `-lako` za telefon (bira ih `small` u `app.js`); nakon izmjene uvijek izgraditi oba, `npm test` provjerava da se slažu. Porijeklo i pouzdanost svakog dijela: `docs/REKONSTRUKCIJA-1530.md`; dopuniti ga uz svaku promjenu modela.
- Izgled tvrđave 1530. određuje maketa iz Vojnog muzeja u Beogradu (nacrt A. Deroko, izrada P. Bibić): odluka vlasnika od 22.12.2026. je da maketa ima prednost, a s drvoreza se uzima ono čega na njoj nema (podgrađe, crkva, Ljubica, logor). Maketa je rekonstrukcija iz 20. stoljeća, pa njeni oblici nose oznaku „pretpostavka“; Tabor je prikazan uz napomenu da za 1530. nije potvrđen. Fotografije makete se ne objavljuju i ne stavljaju u repozitorij, navodi se samo izvor. Današnje kule su obnovljene po kasnijem, osmanskom stanju: iz njih se uzima samo mjesto i tlocrt. Šta dolazi iz drugih izvora mora biti navedeno uz pogled i u dokumentaciji.
- Ključ na Sani i Ključ kod Gacka su dva grada. Mjere i opisi kule 8 × 8 m i sl. pripadaju Gacku i ne koriste se.
- Greben je u prikazu 1530. podignut prema procjeni s fotografija, na istočnom kraju oko 50 m iznad satelitskog reljefa, bez izmjere. To je najveća otvorena neizvjesnost.
- Dio „Ključ kroz vrijeme“ u `index.html` ima izvor uz svaki podatak; predanja su odvojena.
- Knjiga (`public/knjiga.html`): 64 strane izdanja iz 1531, tekst u `public/knjiga-tekst.js`. Prijevod je radni, urađen uz AI, nije upoređen s kritičkim izdanjem. Ne uklanjati tu napomenu dok ga neko ne provjeri.
- Veličina WebGL platna se ne smije mijenjati tokom pokreta (rušilo je telefon): `part()` u `app.js` crta manji dio istog platna i rasteže ga. Teksture se u `scene1530.js` dijele preko `shared()`. Gubitak WebGL konteksta se oporavlja sam ili nudi „Učitaj ponovo“.
- Svjetlo se računa u Blenderu i upisuje u boje vrhova (R otvorenost prema nebu, G i B odbijeno sunce ujutro i u zalazak, A ton) i u `svjetlo-*.bin`. `SUNS` u `tools/build_1530_model.py` i `LIGHT` u `scene1530.js` moraju imati iste uglove.
- Brzina (`brzina.js`): stranica mjeri stvarni rad grafike po slici. U pokretu prema tome bira oštrinu, a u mirovanju voda, dim i ptice uzimaju najviše pola grafike (manje kad posjetilac radi u drugom prozoru, skoro ništa dok uvod prekriva prizor). Gdje preglednik ne daje mjerač (iPhone), koristi se razmak između slika.
- Šta štedi bez promjene slike, u `scene1530.js`: `divide()` i `scatter()` dijele mreže i drveće po prostoru da se ne crta ono iza kamere; nebo se crta zadnje; `prepared()` jednom izračuna tabelu šuma i zamućeno nebo, a poslije gubitka WebGL konteksta to ponovi `light()`; daleko drveće ima manje kartica (`crowns`). `thin()` u `geo.js` crta ravno tlo krupnije, a stijenu punom mrežom. Tvrđava, Tabor i stijena se ne pojednostavljuju.
- Svaka izmjena radi brzine provjerava se alatom `npm run poredi` (README) prije spajanja: rad grafike, sličice u sekundi i razlika u slici za svih deset pogleda. Izmjereno 22.12.2026, Intel UHD, Chrome, 1920 × 962 tačaka, prema verziji `c92a63d`: 62 → 40 ms po slici, 27 → 51 sličica u sekundi, razlika u slici 0,3 %. Prije mjerenja zatvoriti druge kartice s prizorom: jedna otvorena uzme svu grafiku. Bez mjerljive koristi ostalo je: grananje u bojenju tla, dalja brda bez reljefa i posebna mreža stijene za daljinu.
- Kamera (`kamera.js`) ostaje tačno gdje je korisnik pusti, i kad se ode na „Danas“ pa vrati. `<body>` ima `data-era` samo radi stila: klikovi se vežu na `button[data-…]`, nikad na `[data-…]`, inače svako puštanje miša vrati početni kadar.
- Na telefonu „Zakorači u 1530.“ otvara prizor preko cijelog ekrana (`immersive`), a prozori se mogu skloniti. Dok je drvorez vidljiv kamera miruje, a na uspravnom telefonu kadar se širi da stane cijeli; ne mijenjati odnos crteža i modela samo za telefon.
- Teren je georeferenciran (Copernicus GLO-30 i OpenStreetMap), u lokalnom sistemu u metrima s ishodištem na tvrđavi: `docs/GEODATA.md`. `public/data/` se ne uređuje ručno nego skriptom `tools/build_geodata.py`.
- U `layers.js` sloj `mapped` su današnji tlocrti iz OSM-a. Sloj `speculative`, koji se sada crta samo u SVG zamjeni (visine zidova i kula, krovovi, kuće), **nema potvrdu u izvorima**; ne predstavljati ga kao stvaran izgled 1530.

## Kontekst prethodnog razgovora
Korisnik je istraživao historiju Ključa od srednjeg vijeka nadalje: povelja Vukoslava Hrvatinića, ugarski pohod iz 1363, povrat tvrđave pod bosansku vlast oko 1389. i prikaz tvrđave iz Kuripešićevog putopisa 1530. Primarni interes je da se ovaj prikaz smjesti u današnje geografsko okruženje; široj javnosti ponuditi uvjerljivu i historiografski odgovornu 3D vizualizaciju. Privatno porodično istraživanje je izvan opsega javnog projekta.

## Izvori za istraživanje
1. https://commons.wikimedia.org/wiki/File:Klju%C4%8D_on_the_Sana_Donji_Kraji_Bosnia_Kupreskic_16c.png — atribucija i licenca crteža moraju se potvrditi u metapodacima.
2. https://muzejbosanskogkraljevstva.ba/kljuc-na-sani/ — historijski pregled.
3. Originalno/kritičko izdanje putopisa Kuripešića (1530) — potvrda detalja i pogleda.
4. Nadležni zavodi i dokumentacija o nacionalnom spomeniku — konzervatorski elaborati, tlocrt, izmjere.
5. DEM/DTM, geodetska i ortofoto podloga uz potvrđene dozvole i koordinate.

## Prioriteti razvoja
1. Nabaviti pouzdan geografski položaj tvrđave i podgrađa, poligon bedema, DEM, visinske kote, tok Sane i putanju pristupa. Izabrati lokalni koordinatni sistem i zabilježiti transformacije.
2. Prikupiti ortofoto/satelitske reference, fotografije ruševina i arheološke nacrte. Definisati slojeve: potvrđeno, zaključeno, spekulativno.
3. Analizirati perspektivu crteža: moguće stilizacije, odnos bedema, rijeke, Ljubice, podgrađa i prividnog vidikovca. Izričito ne pretvarati umjetničku ilustraciju u geodetski tačnu fotografiju.
4. Zamijeniti simboličan brežuljak stvarnom georeferenciranom visinskom mrežom; na nju postaviti potvrđene položaje postojeće tvrđave.
5. Postepeno dodavati hipotetičku geometriju kula, zidova, krovova i naselja na osnovu izvora, s oznakama nesigurnosti i citatima.
6. UX: usporedba starog crteža, današnjeg terena i rekonstruisanog sloja; memorisane pozicije kamere, informativni paneli, mobilna optimizacija, pristupačnost.
7. Testirati desktop i mobilni WebGL, SVG fallback, učitavanje i performanse. Nove teksture ne smiju drastično usporiti aplikaciju.
8. Održavati postojeću GitHub–Railway vezu. Nakon izmjene na `main` provjeriti da Railway deployment nosi baš taj commit i da javna stranica služi nove datoteke; sam odgovor 200 nije dokaz. Ako objava izostane, provjeriti pristup Railway aplikacije ovom repozitoriju na GitHubu.

## Pravila za agenta
- Oslanjati se na nezavisno provjerene izvore i evidentirati URL, godinu, autora i licencu.
- Svaka pretpostavka mora biti jasno označena. Ne obećavati naučnu preciznost prije mjerenja.
- Ne dirati druge repozitorije/projekte. Držati izmjene na `StariGradKljuc`.
- Dokumentovati promjene u README/CLAUDE.md tako da i ChatGPT i Claude mogu nastaviti bez gubitka konteksta.
- Ako GitHub vrati 403, provjeriti pristup aplikacije upravo ovom repozitoriju.
