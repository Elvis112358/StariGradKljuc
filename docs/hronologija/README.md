# Hronologija Ključa

Ispod početne se skrolom prolazi kroz događaje, a timeline stalno stoji lijevo. Svrha: ko je prođe, za par minuta zna šta se desilo u Ključu, kojim redom i zašto je to važno. Slika pokazuje sam događaj i nije ukras.

Odluke vlasnika od 22. 12. 2026: početna i uvodni video ostaju kakvi jesu, činjenice i izvori su na posebnoj stranici, a od tri dizajna ostaje samo prvi, „Prizori“. „Isto mjesto kroz vrijeme“ i „Tragovi“ su upoređeni kao skice i odbijeni.

## Gdje je šta

- `public/hronologija-tekst.js`: događaji, koraci (`beats`) s tekstom i kadrom, i bilješke o onome što svijetli (`people`). `at` je kadar na računaru, `small` na telefonu.
- `public/hronologija-obrisi.js`: obrisi onoga što svijetli, u tačkama slike i istim redom kao `people`.
- `public/sjaj.js`: sjaj oko onoga što ima bilješku. Stalnu jačinu određuje `opacity` za `.glow` u `public/hronologija.css`.
- `public/hronologija/`: slike `A01.webp` do `A13.webp`, fotografija `danas.webp` i `ljiljan.webp`, render iz `tools/ljiljan.py` (Blender 5.3) po našem crtežu grba.
- `ZA-CHATGPT.md`: upute po kojima su slike napravljene, s oznakom šta je poznato, a šta zamišljeno.
- `reference/`: kadrovi iz našeg 3D modela koji se prilažu uz upute, 1920 × 1080. Oblik grada je pretpostavka ([`REKONSTRUKCIJA-1530.md`](../REKONSTRUKCIJA-1530.md)). `grb-kotromanica.png` je naš crtež grba.

## Nova ili ispravljena slika

1. U ChatGPT-u priložiti `ZA-CHATGPT.md`, sliku A03 kao uzorak stila i referentne slike navedene uz oznaku. A06 je prvobitni uzorak, ali ima papirni rub koji ChatGPT ponavlja.
2. Ako nešto ne valja, tražiti ispravku iste slike, a ne novu.
3. Sačuvati je kao WebP do 500 KB u `public/hronologija/`, a u `hronologija-tekst.js` upisati veličinu, opis (`alt`) i kadrove.
4. Precrtati obrise onoga što svijetli u `hronologija-obrisi.js`.
5. `npm test` provjerava veličine, broj obrisa i da li su podaci iz opisa među činjenicama.

## Pravila

- Svaki podatak u tekstu i opisima mora stajati u `public/cinjenice.html`, s izvorom.
- Svijetli samo ono o čemu postoji zapis ili nalaz koji priča već ne kaže (odluka vlasnika od 23. 12. 2026). Bilješka „ne znamo“ ne postoji, a šta je na slikama zamišljeno piše u `cinjenice.html#slike`; `npm test` to provjerava. Slika smije biti i bez ičega što svijetli.
- Broj koraka zavisi od priče: sporedan događaj ima jedan, najvažniji tri.
- Bilješka se mišu otvori čim zastane iznad i zatvori kad ode, bez klika. Na dodir se zatvori sama: 1,5 s za svaki red od 36 slova, dakle 4,5 do 7,5 s. Vlasnik je 23. 12. 2026. predložio 1,5 s po rečenici, ali rečenice imaju i preko dvadeset riječi. Zatvara je i skrol i svaki sljedeći dodir. Vrsta dodira se čita iz `pointerdown`, nikad iz `click`: Safari na iPhoneu uz `click` i za prst javi „mouse“ (WebKit 282988). Bilješka je cedulja boje papira, da se razlikuje od priče (odluka vlasnika istog dana). Kamera se pri tome ne miče, jer bi predmet pobjegao ispod miša.
- Ni na jednom mjestu skrola ne smije biti prazno (odluka vlasnika od 23. 12. 2026). Skrol samo bira događaj, a smjena ide sama za pola sekunde: nova slika se pretopi preko stare, koja ispod nje ostaje dok je ne pokrije. Smjena vezana za skrol, kroz mrak, je odbijena, jer stranica može stati na pola. S početne prva slika sviće ispod mračnog ruba (`.veil`, `.seam`).
- S timelinea se ide pravo na izabrani događaj, bez listanja onih između.
- `public/hronologija/mali/` su kopije slika od 360 tačaka (sve oko 100 KB) koje se vide dok velika ne stigne. Nova slika traži i novu malu: `ffmpeg -i A05.webp -vf scale=360:-2 -c:v libwebp -quality 55 mali/A05.webp`.
- Na uskom ekranu slika stoji između trake s menijem i teksta, a koraci priče se smjenjuju na istom mjestu, da slici ostane više ekrana. Kadar (`small`) treba pokazati aktere, a ne nebo i zidove (odluka vlasnika od 23. 12. 2026).
- Sjaj se crta tek kad skrol stane (`rest()`), jer crtanje na telefonu zakoči skrolanje.
- Na slici nema napomene ispod teksta (odluka vlasnika od 23. 12. 2026). Na izvore vodi ikona „i“, uvijek na istom mjestu. Da su prizori zamišljeni i izrađeni uz AI (ChatGPT, 22. 12. 2026) piše u `cinjenice.html#slike` i to ne uklanjati.
- „Danas“ je prava fotografija, `danas.webp`: [Ključ – tvrđava (2024) 01](https://commons.wikimedia.org/wiki/File:Klju%C4%8D_%E2%80%93_tvr%C4%91ava_(2024)_01.jpg), Julian Nyča, 2. 4. 2024, CC BY-SA 4.0, smanjena na 1672 × 1114. Autor i licenca stoje uz nju (`credit`).
- Grb Kotromanića ima samo jedan opis, na „oko 1389.“ (odluka vlasnika).
- Što ima bilješku stalno blago svijetli, a jače pod mišem (odluka vlasnika, umjesto krugova na slici).
- Fotografije makete iz Vojnog muzeja se ne prilažu u ChatGPT i ne stavljaju ovdje.
