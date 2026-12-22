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
- Sljedeći korak: usporediti drvorez s modelom iz više tačaka na desnoj obali i pregledati kritičko izdanje.

### Slojevi modela
- `confirmed`: položaj i tlocrt današnjih ostataka prema OSM-u (preciznost ucrtavanja nije provjerena na terenu).
- `speculative`: zid 6 m, kule 12 i 17 m, krovovi 7 m, 16 kuća južno ispod bedema. Sve vrijednosti su izmišljene radi ilustracije.
- Tabori još nisu modelirani: nemaju tlocrt u OSM-u.
