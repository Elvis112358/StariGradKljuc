/**
 * Događaji za hronologiju. Svaki podatak odavde mora stajati i u cinjenice.html, s izvorom; `fact` je broj tog događaja tamo.
 *
 * Svaki korak skrola (`beats`) ima svoj tekst i mjesto na slici: `at` je [x, y, uvećanje], u dijelovima slike, a `small` isto to za telefon kad treba drugačije.
 * Broj koraka zavisi od priče: sporedan događaj ima jedan, da se brzo prođe.
 * `people` je ono što svijetli i ima bilješku. Tu ide samo zapis ili nalaz koji priča već ne kaže, nikad „ne znamo“; obrisi su u hronologija-obrisi.js, istim redom.
 * Prava fotografija u `image` ima i `credit`, s autorom i licencom; ostalo su zamišljeni prizori.
 */
export const EVENTS = [
  { year: 'Antika', title: 'Prvo utvrđenje', fact: 1,
    image: { src: 'hronologija/A01.webp', width: 1672, height: 941, alt: 'Dva stražara uz vatru na rubu stijene gledaju prema Sani u magli. Iza njih je malo utvrđenje s drvenom ogradom, zgradom pokrivenom crijepom i osmatračnicom.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.72, 0.6, 1.1], text: 'Na stijeni iznad Sane već u rimsko doba stoji utvrđenje. Od njega su nađeni samo dijelovi opeke i crijepa.' },
    ],
    people: [
      { name: 'Krov od crijepa', text: 'Dijelovi rimske opeke i crijepa nađeni su u srednjem dijelu grada i kod kule Ljubice. Husref Redžić po njima zaključuje da je tu bilo manje rimsko utvrđenje.' },
    ] },
  { year: '1325.', title: 'Ime na povelji', fact: 2,
    image: { src: 'hronologija/A02.webp', width: 1672, height: 941, alt: 'Knez Vukoslav Hrvatinić sjedi za stolom dok pisar piše povelju. Pred njima stoje kmetica Marica i njen odrasli sin, kojeg majka drži za ruku.' },
    beats: [
      { at: [0.8, 0.52, 1.7], small: [0.82, 0.5, 1], text: 'Knez Vukoslav Hrvatinić 25. maja izdaje povelju „u svom gradu Ključu“. To je prvi siguran pomen Ključa.' },
      { at: [0.515, 0.45, 1.3], small: [0.46, 0.5, 1], text: 'Poveljom daje slobodu sinu kmetice Marice.' },
    ],
    people: [
      { name: 'Knez Vukoslav', text: 'Sin Hrvatina Stjepanića i gospodar Ključa. Za slobodu su ga zamolili otac, Đuro, i njegova braća, a dao ju je pred svjedocima.' },
      { name: 'Povelja', text: 'Na latinskom piše „in castro nostro Cluc“, u našem gradu Ključu. Ponegdje se kao prvi pomen navodi 1322, ali ta povelja je vjerovatno iz 1326.' },
    ] },
  { year: '1363.', title: 'Grad za grad', fact: 3,
    image: { src: 'hronologija/A03.webp', width: 1672, height: 941, alt: 'Vlatko pred kapijom Ključa pruža veliki željezni ključ kraljevom čovjeku u plavom ogrtaču. Iza Vlatka čekaju konji i natkrivena kola, a uz zid stoje vojnici s kopljima.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.68, 0.6, 1.2], text: 'Vlatko, sin kneza Vukoslava, ustupa Ključ ugarskom kralju. U zamjenu dobija slavonski grad Bršljanovac.' },
    ],
    people: [
      { name: 'Vlatko', text: 'Najstariji Vukoslavov sin, nazivao se ključkim knezom. Godine 1354. pobunio se protiv mladog bana Tvrtka, pa se s njim pomirio.' },
    ] },
  { year: 'oko 1389.', tiny: '~1389.', title: 'Opet u Bosni', fact: 4,
    image: { src: 'hronologija/A04.webp', width: 1672, height: 941, alt: 'Hrvoje Vukčić Hrvatinić na konju prilazi otvorenoj kapiji Ključa. Prate ga vojnici, a pred kapijom čekaju stražari i mještani.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.74, 0.6, 1.15], text: 'Ugarska je u teškim prilikama, a Hrvoje Vukčić Hrvatinić to vjerovatno koristi.' },
      { at: [0.6, 0.45, 1.3], small: [0.55, 0.42, 1.2], text: 'Ključ se vraća pod bosansku vlast.' },
    ],
    people: [
      { name: 'Grb Kotromanića', text: 'Kosu gredu i šest ljiljana uzeo je Tvrtko I, vjerovatno nakon krunidbe 1377, a grb ostaje u upotrebi do 1463. Boje su iz kasnijih grbovnika i nisu sigurne.' },
    ] },
  { year: '1446.', title: 'Varoš pod zidinama', fact: 5,
    image: { src: 'hronologija/A05.webp', width: 1672, height: 941, alt: 'Pijaca na putu kroz varoš: trgovac važe robu ženi s korpom, pored njih rade kovač i grnčar. Kuće stoje na strmoj padini, a iznad je tvrđava na litici.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.68, 0.62, 1.32], text: 'Ispod tvrđave je Podključ, varoš trgovaca i zanatlija. Spominje je povelja kralja Stjepana Tomaša od 22. augusta.' },
    ],
    people: [
      { name: 'Kuće na padini', text: 'Tu su nacrtane i na drvorezu objavljenom 1531. Odluka o nacionalnom spomeniku lokalitet „Podgrađe“ smješta ispod južnih bedema, pa mjesto nije sasvim sigurno.' },
    ] },
  { year: '1463.', title: 'Posljednji kralj', fact: 6,
    image: { src: 'hronologija/A06.webp', width: 1644, height: 912, alt: 'Kralj Stjepan Tomašević s tri pratioca stoji pred otvorenom kapijom Ključa. Mahmud-⁠paša mu pruža ruku, a iza njega su osmanski vojnici i logor.' },
    beats: [
      { at: [0.5, 0.5, 1], text: 'Pred osmanskom vojskom kralj Stjepan Tomašević povlači se u Ključ i zatvara u tvrđavu.' },
      { at: [0.675, 0.45, 1.32], small: [0.7, 0.45, 1.1], text: 'Kralj tvrđavu predaje velikom veziru Mahmud-⁠paši, uz obećanje da će slobodno otići.' },
      { at: [0.57, 0.4, 1.75], dusk: 1, text: 'Obećanje nije ispunjeno. Odveden je pred sultana u Jajce i pogubljen. Bio je posljednji bosanski kralj.' },
    ],
    people: [
      { name: 'Kralj Stjepan Tomašević', text: 'Da je opkoljen upravo u Ključu pamtilo se dugo. Zapisao je to i Benedikt Kuripešić, kad je 1530. s poslanstvom prošao ovuda.' },
    ] },
  { year: '1463.', title: 'Mač za sina', fact: 7,
    image: { src: 'hronologija/A07.webp', width: 1672, height: 941, alt: 'Dječak i djevojčica jašu na istom konju niz put od Ključa, a osmanski vojnik vodi konja. Djevojčica se okreće prema tvrđavi. Ispred i iza njih su dva konjanika.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.66, 0.5, 1], text: 'U Ključu su zarobljena i kraljeva polubraća, Sigismund i Katarina. Pošteđeni su jer su sasvim mali.' },
      { at: [0.7, 0.43, 1.7], small: [0.69, 0.42, 1.35], text: 'Njihova majka, kraljica Katarina, ostavlja u Dubrovniku mač ukrašen srebrom, da se preda sinu ako se oslobodi.' },
      { at: [0.655, 0.41, 2.3], small: [0.655, 0.41, 1.8], text: 'Sin je primio islam i kao Isak postao sandžakbeg u Maloj Aziji.' },
    ],
    people: [
      { name: 'Sigismund', text: 'Mač koji ga je čekao pripadao je kralju Tomašu. Majka je pred smrt, u Rimu, odredila da ga dobije njen bratić Balša ako se sin ne vrati u kršćanstvo.' },
    ] },
  { year: 'poslije 1463.', tiny: '15. st.', title: 'Između kralja i sultana', fact: 8,
    image: { src: 'hronologija/A08.webp', width: 1672, height: 941, alt: 'Ugarski vojnici i volovi vuku bronzani top uz kameniti put prema Ključu. Zapovjednik u oklopu pokazuje prema tvrđavi.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.6, 0.5, 1], text: 'Ugarski kralj Matija Korvin osvaja Ključ i uklapa ga u Jajačku banovinu. Osmanska vlast se vraća, vjerovatno krajem 15. stoljeća.' },
    ] },
  { year: '1530.', title: 'Noć uz Sanu', fact: 9, enter: true,
    image: { src: 'hronologija/A09.webp', width: 1672, height: 941, alt: 'Logor uz Sanu u sumrak: jedan čovjek crta tvrđavu na papiru, a drugi, pored prugastog šatora, pokazuje prema njoj. Iza njih su vatra, konji i Ključ na stijeni preko rijeke.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.55, 0.5, 1], text: 'Poslanstvo cara Ferdinanda, na putu za Carigrad, noći na polju kraj Sane.' },
      { at: [0.62, 0.5, 1.45], small: [0.6, 0.55, 1.2], text: 'Iduće godine izlazi drvorez Ključa, koji se pripisuje tumaču poslanstva Benediktu Kuripešiću. Od njega polazi prizor u koji možeš zakoračiti.' },
    ],
    people: [
      { name: 'Šator i čovjek koji pokazuje', text: 'Oboje su i na drvorezu: šator lijevo, a pored njega čovjek s kapom koji rukom pokazuje prema gradu.' },
      { name: 'Tvrđava', text: 'Poslanstvu je 30. augusta u susret izašao ključki subaša Bahada s devet pratilaca i poveo ga prema tvrđavi.' },
    ] },
  { year: 'oko 1670.', tiny: '~1670.', title: 'Pismo zatočenika', fact: 10,
    image: { src: 'hronologija/A10.webp', width: 1672, height: 941, alt: 'Šest zatočenika sjedi i stoji oko stola uz uljanu lampu. Jedan piše pismo, a na otvorenim vratima stoji Šabanaga i smiješi se.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.57, 0.55, 1], text: 'Šest zatočenih Karlovčana piše iz Ključa da su živi i zdravi.' },
      { at: [0.8, 0.45, 1.35], small: [0.86, 0.42, 1.25], text: 'Mole da se pošalje sablja za Šabanagu, koji im je pomogao u nevolji.' },
    ],
    people: [
      { name: 'Šest Karlovčana', text: 'Znamo im imena: Grgo Matić, Ivica Capan, Mate Krivačić, Ivica Vuković, Mate Pivelić i Nikola Keser.' },
      { name: 'Pismo', text: 'Upućeno je hrvatskom vicebanu u Turopolje. Sablja koju traže zove se „zagrepkinja“.' },
    ] },
  { year: '18. stoljeće', tiny: '18. st.', title: 'Dvjesto ljudi, sedam topova', fact: 12,
    image: { src: 'hronologija/A11.webp', width: 1672, height: 941, alt: 'Vojnici s turbanima guraju veliki bronzani top prema otvoru u bedemu. Jedan nosi topovsku kuglu, a drugi s rukom iznad očiju gleda niz dolinu.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.6, 0.6, 1.12], text: 'Pred rat 1737. u tvrđavi je dvjesto ljudi, s tri veća i četiri manja topa.' },
    ],
    people: [
      { name: 'Posada', text: 'Činili su je topnici (tobdžije), pješaci (azebi) i konjanici (farisi). Početkom stoljeća bilo ih je 140.' },
    ] },
  { year: '1838.', title: 'Kapija ostaje prazna', fact: 13,
    image: { src: 'hronologija/A12.webp', width: 1672, height: 940, alt: 'Posljednji vojnici s natovarenim magarcima odlaze niz put od Ključa. Starac sa štapom je zastao i okrenuo glavu, a kapija iza njega je otvorena i prazna.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.645, 0.6, 1.25], text: 'Osmanska posada napušta tvrđavu. Pet godina ranije u njoj je bilo samo pet topova.' },
    ] },
  { year: '1878.', title: 'Posljednji boj', fact: 14,
    image: { src: 'hronologija/A13.webp', width: 1672, height: 941, alt: 'Branitelji se zaklanjaju iza stijena ispod napuštene tvrđave. Žena s maramom, okrenuta leđima, nišani puškom prema vojsci u dolini.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.8, 0.5, 1], text: 'U borbi 8. septembra austrougarska vojska kod Ključa ima 313 mrtvih i ranjenih, a među njima 12 časnika.' },
      { at: [0.68, 0.56, 1.5], small: [0.67, 0.55, 1.15], text: 'Među braniteljima se junaštvom istakla i jedna muslimanka. Ime joj nije zabilježeno.' },
    ] },
  { year: 'Danas', title: 'Šta je ostalo', fact: 15,
    image: { src: 'hronologija/danas.webp', width: 1672, height: 1114, alt: 'Fotografija iz 2024: stijena s ostacima zidova, niže bedem i obnovljena kula sa šiljatim krovom, a iza njih strmo šumovito brdo.',
      credit: 'Fotografija: <a href="https://commons.wikimedia.org/wiki/File:Klju%C4%8D_%E2%80%93_tvr%C4%91ava_(2024)_01.jpg">Julian Nyča</a>, 2024, <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.bs">CC BY-SA 4.0</a>, smanjena i zatamnjena.' },
    beats: [
      { at: [0.5, 0.45, 1], small: [0.5, 0.45, 1], text: 'Na stijeni i danas stoje četiri kule, bedemi i Ljubica. Kule su obnovljene, a stari grad je nacionalni spomenik Bosne i Hercegovine.' },
    ] },
];
