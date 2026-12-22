# Rekonstrukcija 1530: porijeklo i pouzdanost

Prikaz „1530.“ je ilustrativna rekonstrukcija. Polazi od jednog drvoreza (Kuripešić, *Itinerarium*, Augsburg 1531), današnjih tlocrta iz OpenStreetMapa, satelitskog reljefa i fotografija današnjeg stanja. Arheološki tlocrt, geodetska izmjera i konzervatorski elaborat nisu korišteni jer nisu nađeni. **Nijedna visina zgrade nije izmjerena.**

Oznake: `confirmed` (potvrđeno), `inferred` (zaključeno), `speculative` (pretpostavka). Uz svaki pogled na stranici stoji najslabija oznaka onoga što se u kadru vidi.

## Tvrđava

| Element | Položaj i tlocrt | Oblik | Visina u modelu (pretpostavka) |
|---|---|---|---|
| Glavna kula | OSM Kula 4, `confirmed` | Drvorez: najviša, četvrtasta, strm krov, red prozorčića pod krovom | 24,1 m do krova + 12,5 m krov |
| Zapadna kula | OSM Kula 1, `confirmed` | Tijelo i drvena galerija po današnjoj obnovljenoj kuli; ugnuti krov i krst s drvoreza | 12,5 m + galerija 2,6 m + krov 11 m |
| Mala kula | OSM Kula 2, `confirmed` | `speculative` | 7,6 m + krov 6,2 m |
| Srednja kula | OSM Kula 3, `confirmed` | Drvorez: nizak ugnuti krov i dva vitka stuba | 8,5 m + krov 6,5 m |
| Istočna kula na litici | `inferred`, **nije na OSM-u kao kula** | Drvorez: lijevo, vrh širi od tijela | 11,5 m + sprat 3,4 m + krov 11 m |
| Isturena kapija | `inferred`: drvorez ispod glavne kule, kamena kapija s lučnim prolazom na današnjim fotografijama | Drvorez: krunište, luk | 8,6 m |
| Bedemi | OSM `way/786532920`, `confirmed` (pojednostavljen, odstupanje do 4 m) | Krunište s drvoreza | 5,2 m |
| Palas, spremišta, bunar | `speculative` | Zgrada između kula na drvorezu | palas 9,6 m + krov 6 m |
| Zid ka podgrađu | `speculative` | Drvorez, desno | 4,2 m |
| Ljubica | OSM `way/1281928852`, `confirmed` | Drvorez: niska utvrda bez krova na brdu desno; da je to Ljubica je `inferred` | 9,5 m |

Drvorez kule crta otprilike dva i po puta više u odnosu na širinu nego što su u modelu. Nisu preuzete te proporcije.

## Greben i litica

Copernicus GLO-30 ima tačke na oko 30 m i ne vidi uzak stjenoviti greben. U sloju 1530 teren je zato **mijenjan**, prema fotografijama i pretpostavci da dvorište blago pada ka istoku:

| Mjesto (E, N) | Reljef GLO-30 | Model 1530 | Razlika |
|---|---|---|---|
| Zapadna kula (5, 1) | −1,6 m | −1,0 m | +0,6 m |
| Između kula (40, −36) | −11,8 m | −6,9 m | +5 m |
| (105, −60) | −22,6 m | −14,1 m | +9 m |
| Glavna kula (131, −61) | −26,9 m | −15,9 m | +11 m |
| (160, −70) | −38,4 m | −19,0 m | +19 m |
| Istočni kraj (188, −77) | −65,8 m | −22,9 m | **+43 m** |

Visine su u odnosu na h0 = 424,0 m. Najveće podizanje je oko 54 m na ivici litice (199, −77), a najveće spuštanje oko 29 m podno nje (256, −68). Izvan kvadrata 900 × 900 m reljef nije diran. Današnji prikaz („Danas“) koristi nepromijenjeni reljef, pa se greben u dva prikaza razlikuje.

**Ovo je najveća neizvjesnost modela.** Jedna geodetska kota na istočnom kraju bi je riješila.

## Podgrađe

Na drvorezu su zbijene kuće i crkva s tornjem s prednje strane, prema crtaču. Odluka KONS-a lokalitet „Podgrađe“ stavlja ispod južnih bedema. Model slijedi drvorez. Broj (12), raspored, građa i izgled kuća, crkva, put, ograde i bašte su `speculative`.

## Logor i vidikovac

Tačka logora (470 E, 296 N) je `inferred`:

- tekst kaže da je poslanstvo prešlo Sanu i ulogorilo se na polju;
- od ispitanih tačaka na istočnoj obali odatle se litica, kule i Ljubica nižu istim redom kao na drvorezu;
- vrijedi samo ako drvorez nije zrcalan, što nije provjereno.

Tačno mjesto logora nije poznato. Šator, čovjek koji pokazuje i drugi u šatoru su s drvoreza. Vatra, konji, kola, odjeća i boje su `speculative`. Preklapanje „Prizor / Drvorez“ je približno: drvorez stiska prostor i nema tačku u kojoj se sve poklapa.

## Raslinje, voda, svjetlo

Šuma, raskrčena padina, boja vode i doba dana su `speculative`. Tok Sane je današnji (`confirmed` za danas, za 1530. `inferred`).

## Reference i licence

- Drvorez: sken Narodne in univerzitetne knjižnice, dLib.si, javno vlasništvo.
- Fotografije današnjeg stanja: Julian Nyča, Wikimedia Commons, 2024, CC BY-SA 4.0. Samo su pregledane, nisu u modelu ni u teksturama.
- Teksture su proceduralne, izrađene u `tools/build_1530_terrain.py`. Model je izrađen u `tools/build_1530_model.py`, bez tuđih 3D modela.

## Ponovna izgradnja

```
bash tools/build_1530.sh
```

Traži Python s `numpy` i `Pillow`, Blender 5.3 (`BLENDER=putanja`) i Node (`npx`). Raspored je u `tools/layout_1530.json`. Kod promjene visina kula mijenja se `tools/build_1530_model.py`.

## Šta bi najviše popravilo model

1. Broj i položaj kula: OSM ima četiri uz bedeme i Ljubicu; provjeriti na terenu.
2. Kota istočnog kraja tvrđave i visina sačuvanih kula.
3. Konzervatorski tlocrt ili vlastite fotografije s mjerom.
4. Kritičko izdanje putopisa, zbog zrcaljenja i izgleda predloška.
