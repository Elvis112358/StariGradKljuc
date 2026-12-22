# Plan istorijsko-geografskog istraživanja

- Odrediti koordinate ruševina, geometriju grebena, tok Sane i lokalni visinski datum.
- Nabaviti konzervatorski tlocrt i fotogrametrijske podatke; istražiti građevinske faze i funkciju Ljubice.
- Potvrditi originalnu ilustraciju iz 1530. i razmotriti njenu stilizaciju.
- Svaki element modela označiti: `confirmed` (snimljen/dokazan), `inferred` (zaključen), `speculative` (ilustrativan).
- U aplikaciji prikazati bibliografiju, licencu svake korištene slike i razlikovati današnje stanje od interpretacije.

## Nalazi od 22.12.2026.

### Crtež
- Wikimedia Commons: public domain, autor Benedikt Kuripečič, 1530, 423 × 707 px. **Bolji sken je nađen:** prvo izdanje, *Itinerarium*, Heinrich Steiner, 1531, Narodna in univerzitetna knjižnica Ljubljana, [dLib.si](https://www.dlib.si/details/URN:NBN:SI:DOC-K9CDG7OZ), Public Domain Mark (prema [Europeani](https://www.europeana.eu/item/92068/URN_NBN_SI_DOC_K9CDG7OZ)). Drvorez „Klutsch“ je na 13. strani PDF-a, cijela strana 1685 × 2357 px. Izrez je u `public/klutsch-1531.jpg`.
- Putovanje je iz 1530, a otisak iz 1531. Drvorezac je mogao mijenjati ili zrcaliti predložak; nije provjereno.
- Tekst uz drvorez (12. i 14. strana PDF-a; vlastito čitanje gotice, provjeriti u kritičkom izdanju): 30. augusta 1530. poslanstvo je dovedeno preko brda prema „Glutz schloß“, zatim sišlo u dolinu i ulogorilo se „vber die Szana auff einem feld“; 31. augusta ostali su cijeli dan u istom logoru.

### Položaj
- Wikipedia: 44.53768 N, 16.78582 E. **Provjereno na drugom izvoru:** OpenStreetMap (`way/786532920` i kapija `way/1074648362`) ima kapiju oko 18 m od te tačke. Wikidata Q25554982 daje 44.53764, 16.78589 (oko 7 m). Tačka je na zapadnom kraju; tvrđava se odatle pruža oko 195 m ka istoku-jugoistoku.
- „Camera location“ na Commonsu (44.537615, 16.785821) je praktično ista tačka kao tvrđava. Ne koristiti je kao vidikovac crtača.
- Visina: Wikipedia navodi 521 m, ali OSM istu vrijednost ima za vrh **Lubica**. DEM kod kapije daje 424 m. Vjerovatno je riječ o zamjeni; potrebna je geodetska kota.
- KONS, odluka 06-6-741/03-3 (sjednica 6–12. maja 2003), [PDF](http://aplikacija.kons.gov.ba/kons/public/uploads/odluke_bos/kljucdispBH.pdf): k.č. 1/22 „Breščica“, k.o. Ključ II. Zaštita obuhvata grad, Tabore i kulu Ljubicu; lokalitet „Podgrađe“ spominje se ispod južnih bedema. Tlocrta i mjera u odluci nema.

### Vidikovac crtača (`inferred`, nije potvrđeno)
- Šator i rijeka u prvom planu crteža slažu se s tekstom o logoru preko Sane.
- Na crtežu je litica lijevo, a viša utvrda desno. Isti raspored daje pogled na model sa sjeveroistoka (Ljubica je desno). To vrijedi samo ako drvorez nije zrcalan.
- Drvorez je upoređen s modelom iz više tačaka na istočnoj obali. Redoslijed se najbolje slaže oko 470 E, 296 N; ta tačka je upotrijebljena za logor. Ostaje pregledati kritičko izdanje.

### Šta knjiga još kaže o Ključu
Vlastito čitanje gotice s cijelog skena (strane = strane skena). Provjeriti u kritičkom izdanju prije citiranja.
- Str. 12, 30. august 1530: subaša ključki „Bahada“ dolazi u susret s devet pratilaca i vodi poslanstvo preko brda prema tvrđavi; silaze u dolinu, prelaze Sanu i logoruju na polju.
- Str. 14, 31. august: cijeli dan u istom logoru, dok pored prolazi 3.000 konja Murat-vojvode.
- Str. 15: priča o opsadi bosanskog kralja u Ključu. Tekst kaže prije 74 godine, a pad Ključa je bio 1463, dakle 67 godina ranije.
- Str. 62–63: poslanstvo je **i u povratku noćilo u Ključu**, 31. januara 1531, i otišlo 1. februara. Crtač je mjesto dakle mogao vidjeti dva puta.
- Str. 7 spominje „Glutz“ na izvoru Mrežnice. To je drugi Ključ.
- Tekst ne opisuje kule, bedeme ni broj kuća; izgled tvrđave daje samo drvorez na 13. strani.
- Transkripcija izdanja iz 1531. nije nađena na internetu. Na archive.org je naveden bosanski prijevod iz 1950; nije otvoren ni korišten.

Cijela knjiga s radnim prijevodom je u `public/knjiga.html`. Prijevod je rađen uz pomoć vještačke inteligencije i nije upoređen s kritičkim izdanjem. Nesigurna tumačenja imena imaju upitnik u polju `m` u `public/knjiga-tekst.js`. Natpis „Janasta“ na str. 19 nije pouzdano pročitan i ostavljen je kako stoji.

### Historija Ključa na Sani
Korišteno u hronologiji i na stranici „Činjenice i izvori“ (`public/cinjenice.html`). Tuđi tekstovi su prepričani.

- Muzej Bosanskog kraljevstva, [Ključ na Sani](https://muzejbosanskogkraljevstva.ba/kljuc-na-sani/): 1325, 1326, 1363, oko 1389, 1446, 1463, Korvin.
- Zavod USK, [Graditeljska cjelina Stari grad Ključ](https://www.kulturnonaslijedjeusk.ba/bs/clanak/graditeljska-cjelina-stari-grad-kljuc/55), 18. 12. 2024: povelja 1325, opis ruševina, Sigismund i Katarina, posada u 18. stoljeću.
- Hamdija Kreševljaković, „Stari bosanski gradovi“, *Naše starine* I, Sarajevo 1953, str. 27, [PDF](https://fmks.gov.ba/download/zzs/1953/1-1953.pdf): 1670, 1698, 1775, 1833, 1838, 1878.
- N. Filipović, [Kraljevska gradina Ključ](http://bosanskipogledi.com/2019/03/03/kraljevska-gradina-kljuc/), 3. 3. 2019 (čitano preko web.archive.org): predanja prema V. Palavestri, datiranja Ljubice, i zapažanje da drvorez gleda s humićke i zgonske strane, dakle sa sjevera.
- Husref Redžić, *Srednjovjekovni gradovi u Bosni i Hercegovini*: rimska opeka i crijep u srednjem dijelu grada i kod Ljubice, manje rimsko utvrđenje. Čitan je samo odlomak na [Radiosarajevo.ba](https://radiosarajevo.ba/metromahala/teme/neprocjenjivo-kulturno-blago-srednjovjekovni-utvrdeni-grad-kljuc-na-sani/362897); provjeriti u knjizi.

Neslaganja: prvi pomen 1322 ili 1325; Ljubica 13. ili 15. stoljeće; visoka kula višeugaona (Zavod) ili četvrtasta (drvorez).

**Ne miješati s Ključem kod Gacka.** Pretraga često vraća njegove mjere i opise.

Nije nađeno: izmjera, tlocrt i debljine zidova; izvještaji I. Bojanovskog (*Arheološki pregled* 15, 1973, i 23, 1982) nisu dostupni na internetu, a vjerovatno bi najviše pomogli; pisani izvor o obnovi današnjih kula.

### Slojevi modela
Vrijedi za pojednostavljeni SVG prikaz. Prikaz 1530. opisuje `REKONSTRUKCIJA-1530.md`.
- `confirmed`: položaj i tlocrt današnjih ostataka prema OSM-u (preciznost ucrtavanja nije provjerena na terenu).
- `speculative`: zid 6 m, kule 12 i 17 m, krovovi 7 m, 16 kuća južno ispod bedema. Sve vrijednosti su izmišljene radi ilustracije.
- Tabor u ovom pojednostavljenom prikazu nije modeliran. U prikazu 1530. stoji prema Derokovoj rekonstrukciji (`REKONSTRUKCIJA-1530.md`).
