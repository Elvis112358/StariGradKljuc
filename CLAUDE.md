# CLAUDE.md — kompletan kontekst za nastavak razvoja

## Projekt i cilj
Korisnik želi zaseban javni GitHub/Railway projekt **Stari Grad Ključ**. Tema: srednjovjekovna tvrđava Ključ na Sani i podgrađe prikazani na crtežu pripisanom Benediktu Kuripešiću iz 1530. godine. Treba kombinovati historijski crtež sa stvarnim današnjim reljefom, tokom rijeke Sane i položajem ruševina i pružiti posjetiocima interaktivno iskustvo iz više uglova, mogućnost poređenja „1530. / danas“, opis izvora i razine pouzdanosti rekonstrukcije. Jezik javnog UI-ja bosanski.

## Postojeće stanje
- GitHub repozitorij `Elvis112358/StariGradKljuc`, javni, osnovna grana `main`. U trenutku pripreme datoteka bio je prazan; GitHub konektor vraćao je 403 na pisanje.
- Railway projekt `kljuc-1530` napravljen u prethodnoj sesiji; demo adresa: `https://kljuc-1530-production.up.railway.app/`. Ta instanca je stvorena kao Railway function i **nije** automatski sinhronizovana s ovim git repozitorijem.
- Ovaj paket sadrži `index.html`, `server.js`, `package.json`, `README.md` i ovo uputstvo.
- Frontend koristi Three.js preko `esm.sh`, WebGL renderer i SVG fallback, OrbitControls, crtež s Wikimedia Commons. Prikazi: crtež, poređenje, 3D skica; kamera od Sane, iz zraka, kod bedema.
- Trenutna geometrija (ravna rijeka, umjetni greben, stilizovane kule/kuće) **nije georeferencirana**, niti validirana s arheološkim podacima; ne predstavljati je kao stvaran izgled 1530.

## Kontekst prethodnog razgovora
Korisnik je istraživao historiju Ključa od srednjeg vijeka nadalje: povelja Vukoslava Hrvatinića, ugarski pohod iz 1363, povrat tvrđave pod bosansku vlast oko 1389. i prikaz tvrđave iz Kuripešićevog putopisa 1530. Primarni interes je da se ovaj prikaz smjesti u današnje geografsko okruženje; široj javnosti ponuditi uvjerljivu i historiografski odgovornu 3D vizualizaciju. Historija porodičnih prezimena Egrlić i Šehić bila je u razgovoru, ali je **izvan opsega** javnog projekta i ne smije se unositi bez dodatne autorizacije.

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
8. Povezati GitHub repozitorij s odgovarajućim Railway servisom tako da `main` automatski deploya; ne mijenjati druge projekte.

## Pravila za agenta
- Oslanjati se na nezavisno provjerene izvore i evidentirati URL, godinu, autora i licencu.
- Svaka pretpostavka mora biti jasno označena. Ne obećavati naučnu preciznost prije mjerenja.
- Ne dirati druge repozitorije/projekte. Držati izmjene na `StariGradKljuc`.
- Dokumentovati promjene u README/CLAUDE.md tako da i ChatGPT i Claude mogu nastaviti bez gubitka konteksta.
- GitHub 403 pristup upisu je blokada ovlaštenja, ne dokaz da repo ne postoji.
