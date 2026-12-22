# Nova hronologija Ključa: slike

Odluka vlasnika od 22. 12. 2026: početna stranica i uvodni video ostaju kakvi jesu. Ispod njih dolazi hronologija kroz koju se ide skrolom, s timelineom koji stalno stoji lijevo. Činjenice i izvori prelaze na posebnu stranicu. Slike se prave u ChatGPT-u.

Svrha: ko prođe hronologiju, za par minuta zna šta se desilo u Ključu, kojim redom i zašto je to važno. Slika pokazuje sam događaj u Ključu i nije ukras.

Isprobavaju se tri dizajna:

1. **Prizori (A):** svaki događaj je velika slika onoga što se desilo. 13 slika.
2. **Isto mjesto kroz vrijeme (B):** isti pogled na Ključ, a skrolom se mijenja ono što na njemu stoji. 7 slika.
3. **Tragovi (C):** predmeti i zapisi koje izvori spominju. 5 slika, uz drvorez koji već imamo.

## Kako napraviti sljedeću sliku

A06 (kralj, 1463) je napravljena 22. 12. 2026. i određuje stil svih ostalih.

1. U ChatGPT-u otvori novi razgovor, ili projekat, da datoteke ostanu na okupu.
2. Priloži [`ZA-CHATGPT.md`](ZA-CHATGPT.md), svoju sliku A06 i referentne slike koje su u uputama navedene uz tu oznaku.
3. Napiši, na primjer:

   ```
   Pročitaj ZA-CHATGPT.md i drži ga se. Priložena slika A06 je uzorak stila. Napravi A01.
   ```

4. Ako nešto ne valja, traži ispravku iste slike, a ne novu.
5. Preuzmi je u najvećoj veličini i nazovi po oznaci, npr. `A05.png`.

Red: slike A po hronologiji. A01 do A13 su gotove (ChatGPT, 22. 12. 2026) i sve su na probnoj stranici. Slijedi B (počinje od B05), pa C. „Danas“ čeka pravu fotografiju. Kao uzorak stila bolje je priložiti A03 nego A06, jer A06 ima papirni rub koji ChatGPT ponavlja.

## Kako pogledati hronologiju

Prvi dizajn radi kao probna stranica u `mockupi/` i ne dira `public/`:

```
node mockupi/server.mjs
```

Zatim otvoriti http://localhost:3300/prijedlog-1.html. Tekst, koraci skrola, kadrovi i opisi ljudi i predmeta su u `mockupi/dogadjaji.js`. `at` je kadar na računaru, `small` na telefonu. Grb Kotromanića ima samo jedan opis, na „oko 1389.“ (odluka vlasnika).

Ljudi i predmeti s opisom stalno blago svijetle, a jače pod mišem (odluka vlasnika od 22. 12. 2026, umjesto krugova na slici). Obrisi su u `mockupi/oblici.js`, u tačkama slike i istim redom kao `people`; nova slika s opisima mora ih dobiti. Sjaj crta `mockupi/sjaj.js`, a stalnu jačinu određuje `opacity` za `.glow` u `prizori.css`.

Zlatni ljiljan na timelineu je `mockupi/slike/ljiljan.webp`, render iz `mockupi/ljiljan.py` (Blender 5.3) po našem crtežu grba.

Prije objave na stranicu s činjenicama treba dodati, s izvorima: nalaz rimske opeke i crijepa (H. Redžić, *Srednjovjekovni gradovi u Bosni i Hercegovini*, zasad čitan samo preko novinskog članka), pobunu Vlatka Vukoslavića 1354. (Zavod USK) kome je kraljica Katarina na kraju namijenila mač (Zavod USK), imena šest Karlovčana i da pišu hrvatskom vicebanu u Turopolje, pet topova iz 1833, dizdara na čelu posade i 12 časnika iz 1878. (Kreševljaković 1953, str. 27), sastav posade: tobdžije, azebi i farisi (Zavod USK) i doček subaše Bahade 30. augusta 1530. (knjiga iz 1531).

## Folderi

- `ZA-CHATGPT.md`: stil, raspored i tekst za svih 25 slika, s oznakom šta je poznato, a šta zamišljeno
- `reference/`: kadrovi iz našeg 3D modela tvrđave, 1920 × 1080. `grb-kotromanica.png` je naš crtež grba. Za kadrove vrijedi sve iz [`REKONSTRUKCIJA-1530.md`](../REKONSTRUKCIJA-1530.md): oblik grada je pretpostavka
- `../../mockupi/slike/`: gotove slike, nazvane po oznaci. A06 je odsječen papirni rub

## Pravila

- Na stranici uz svaku sliku piše da je prizor zamišljen, i šta je u njoj poznato.
- „Danas“ je prava fotografija, s autorom i licencom.
- Fotografije makete iz Vojnog muzeja se ne prilažu u ChatGPT i ne stavljaju ovdje.
- Uz svaku sliku koja uđe na stranicu zabilježiti alat i datum izrade.
- Izvori za događaje su u dijelu „Ključ kroz vrijeme“ u `public/index.html` i u [`RESEARCH.md`](../RESEARCH.md).
