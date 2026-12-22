/**
 * Događaji za hronologiju. Svaki podatak odavde mora stajati i u cinjenice.html, s izvorom; `fact` je broj tog događaja tamo.
 *
 * Svaki korak skrola (`beats`) ima jednu rečenicu i mjesto na slici: `at` je [x, y, uvećanje], u dijelovima slike, a `small` isto to za telefon kad treba drugačije.
 * `people` su ljudi i predmeti na koje se može kliknuti; obrisi su im u hronologija-obrisi.js, istim redom.
 * Prava fotografija u `image` ima i `credit`, s autorom i licencom; ostalo su zamišljeni prizori.
 */
export const EVENTS = [
  { year: 'Antika', title: 'Prvo utvrđenje', fact: 1,
    image: { src: 'hronologija/A01.webp', width: 1672, height: 941, alt: 'Dva stražara uz vatru na rubu stijene gledaju prema Sani u magli. Iza njih je malo utvrđenje s drvenom ogradom, zgradom pokrivenom crijepom i osmatračnicom.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.66, 0.5, 1], text: 'Na stijeni iznad Sane već u rimsko doba stoji utvrđenje.' },
      { at: [0.755, 0.33, 1.35], small: [0.83, 0.4, 1.15], text: 'Od njega su nađeni samo dijelovi opeke i crijepa. Kako je izgledalo, ne znamo.' },
    ],
    people: [
      { name: 'Krov od crijepa', at: [0.8, 0.3, 1.9], text: 'Dijelovi rimske opeke i crijepa nađeni su u srednjem dijelu grada i kod kule Ljubice. Husref Redžić po njima zaključuje da je tu bilo manje rimsko utvrđenje.' },
      { name: 'Stražari', at: [0.68, 0.52, 1.6], text: 'Ko je ovdje stražario i u kojem tačno stoljeću, izvori koje imamo ne kažu. Ljudi, ograda i osmatračnica su zamišljeni.' },
    ] },
  { year: '1325.', title: 'Ime na povelji', fact: 2,
    image: { src: 'hronologija/A02.webp', width: 1672, height: 941, alt: 'Knez Vukoslav Hrvatinić sjedi za stolom dok pisar piše povelju. Pred njima stoje kmetica Marica i njen odrasli sin, kojeg majka drži za ruku.' },
    beats: [
      { at: [0.8, 0.52, 1.7], small: [0.82, 0.5, 1], text: 'Knez Vukoslav Hrvatinić 25. maja izdaje povelju „u svom gradu Ključu“.' },
      { at: [0.515, 0.45, 1.3], small: [0.46, 0.5, 1], text: 'Njome daje slobodu sinu kmetice Marice.' },
      { at: [0.79, 0.68, 1.9], small: [0.8, 0.62, 1.2], text: 'To je prvi siguran pomen Ključa.' },
    ],
    people: [
      { name: 'Marica i sin', at: [0.48, 0.42, 1.4], text: 'Za slobodu je kneza molio otac, Đuro. Ime sina u izvorima koje imamo ne stoji. Da su majka i sin bili tu kad se povelja pisala, zamišljeno je.' },
      { name: 'Knez Vukoslav', at: [0.8, 0.45, 1.75], text: 'Sin Hrvatina Stjepanića i gospodar Ključa. Slobodu je dao pred svjedocima. Kako je izgledao, ne znamo.' },
      { name: 'Povelja', at: [0.79, 0.72, 2.2], text: 'Na latinskom piše „in castro nostro Cluc“, u našem gradu Ključu. Ponegdje se kao prvi pomen navodi 1322, ali ta povelja je vjerovatno iz 1326.' },
    ] },
  { year: '1363.', title: 'Grad za grad', fact: 3,
    image: { src: 'hronologija/A03.webp', width: 1672, height: 941, alt: 'Vlatko pred kapijom Ključa pruža veliki željezni ključ kraljevom čovjeku u plavom ogrtaču. Iza Vlatka čekaju konji i natkrivena kola, a uz zid stoje vojnici s kopljima.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.64, 0.5, 1], text: 'Ključ sada drži Vlatko, sin kneza Vukoslava.' },
      { at: [0.62, 0.62, 1.45], small: [0.77, 0.58, 1.1], text: 'Ustupa ga ugarskom kralju, a u zamjenu dobija slavonski grad Bršljanovac.' },
    ],
    people: [
      { name: 'Vlatko', at: [0.73, 0.58, 1.75], text: 'Najstariji Vukoslavov sin, nazivao se ključkim knezom. Godine 1354. pobunio se protiv mladog bana Tvrtka, pa se s njim pomirio. Zašto je 1363. pristao na zamjenu, izvori koje imamo ne kažu.' },
      { name: 'Kraljev čovjek', at: [0.58, 0.58, 1.75], text: 'Ugarski kralj je tada Ludovik I. Ko je u njegovo ime preuzeo Ključ ne znamo, pa je ovaj čovjek zamišljen.' },
      { name: 'Ključ u ruci', at: [0.645, 0.6, 2.3], text: 'Zamjena je zabilježena, ali ne i kako je izgledala. Predaja ključa na kapiji je zamišljena.' },
    ] },
  { year: 'oko 1389.', tiny: '~1389.', title: 'Opet u Bosni', fact: 4,
    image: { src: 'hronologija/A04.webp', width: 1672, height: 941, alt: 'Hrvoje Vukčić Hrvatinić na konju prilazi otvorenoj kapiji Ključa. Prate ga vojnici, a pred kapijom čekaju stražari i mještani.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.585, 0.5, 1], text: 'Ugarska je u teškim prilikama.' },
      { at: [0.67, 0.55, 1.4], small: [0.7, 0.55, 1.2], text: 'Hrvoje Vukčić Hrvatinić to vjerovatno koristi i vraća Ključ pod bosansku vlast.' },
    ],
    people: [
      { name: 'Hrvoje Vukčić Hrvatinić', at: [0.76, 0.52, 1.75], text: 'Velikaš iz roda Hrvatinića, koji je Ključ držao i 1325. Da ga je upravo on vratio, izvor navodi samo kao vjerovatno.' },
      { name: 'Je li bilo borbe', at: [0.57, 0.55, 1.75], text: 'Izvori koje imamo to ne kažu, pa na slici borbe nema. Stražari i mještani pred kapijom su zamišljeni.' },
      { name: 'Grb Kotromanića', at: [0.5, 0.44, 1.9], text: 'Kosu gredu i šest ljiljana uzeo je Tvrtko I, vjerovatno nakon krunidbe 1377, a grb ostaje u upotrebi do 1463. Boje su iz kasnijih grbovnika i nisu sigurne, a zastave u Ključu su zamišljene.' },
    ] },
  { year: '1446.', title: 'Varoš pod zidinama', fact: 5,
    image: { src: 'hronologija/A05.webp', width: 1672, height: 941, alt: 'Pijaca na putu kroz varoš: trgovac važe robu ženi s korpom, pored njih rade kovač i grnčar. Kuće stoje na strmoj padini, a iznad je tvrđava na litici.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.62, 0.5, 1], text: 'Ispod tvrđave je naselje Podključ.' },
      { at: [0.64, 0.7, 1.5], small: [0.76, 0.66, 1.3], text: 'To je varoš: ovdje žive i rade trgovci i zanatlije.' },
      { at: [0.56, 0.4, 1.5], small: [0.505, 0.38, 1.25], text: 'Spominje je povelja kralja Stjepana Tomaša od 22. augusta.' },
    ],
    people: [
      { name: 'Trgovac', at: [0.66, 0.7, 1.75], text: 'Povelja Podključ naziva varošju, a varoš je naselje trgovaca i zanatlija. Šta se ovdje prodavalo, izvori koje imamo ne kažu.' },
      { name: 'Kovač i grnčar', at: [0.87, 0.68, 1.75], text: 'Koji su se zanati radili u Podključu, izvori koje imamo ne kažu. Kovač i grnčar su zamišljeni.' },
      { name: 'Gdje je bila varoš', at: [0.76, 0.44, 1.6], text: 'Na drvorezu objavljenom 1531. kuće stoje na padini ispred tvrđave, kao i ovdje. Odluka o nacionalnom spomeniku lokalitet „Podgrađe“ smješta ispod južnih bedema, pa mjesto nije sasvim sigurno.' },
      { name: 'Tvrđava', at: [0.5, 0.36, 1.9], text: 'Prvi siguran pomen Ključa je iz 1325, pa je grad tada stariji od stotinu godina. Kule i bedemi su nacrtani prema rekonstrukciji, a ne prema slici iz tog vremena.' },
    ] },
  { year: '1463.', title: 'Posljednji kralj', fact: 6,
    image: { src: 'hronologija/A06.webp', width: 1644, height: 912, alt: 'Kralj Stjepan Tomašević s tri pratioca stoji pred otvorenom kapijom Ključa. Mahmud-⁠paša mu pruža ruku, a iza njega su osmanski vojnici i logor.' },
    beats: [
      { at: [0.5, 0.5, 1], text: 'Pred osmanskom vojskom kralj Stjepan Tomašević povlači se u Ključ i zatvara u tvrđavu.' },
      { at: [0.675, 0.45, 1.32], small: [0.7, 0.45, 1.1], text: 'Predaje je velikom veziru Mahmud-⁠paši, uz obećanje da će slobodno otići.' },
      { at: [0.57, 0.4, 1.75], dusk: 1, text: 'Obećanje nije ispunjeno. Odveden je pred sultana u Jajce i pogubljen. Bio je posljednji bosanski kralj.' },
    ],
    people: [
      { name: 'Kralj Stjepan Tomašević', at: [0.57, 0.42, 1.7], text: 'Posljednji bosanski kralj. Ljudi su pamtili gdje je opkoljen: i Kuripešić 1530. bilježi da se to dogodilo upravo u Ključu.' },
      { name: 'Mahmud-⁠paša', at: [0.775, 0.42, 1.7], text: 'Veliki vezir kojem je kralj predao Ključ. Uslov je bio da kralj slobodno ode, ali dogovor nije ispoštovan.' },
      { name: 'Ko je još bio u Ključu', at: [0.43, 0.42, 1.55], text: 'U tvrđavi su zarobljena i kraljeva maloljetna polubraća, Sigismund i Katarina. O njima govori sljedeći događaj.' },
      { name: 'Osmanska vojska', at: [0.93, 0.6, 1.9], text: 'Koliko je vojnika stajalo pod Ključem, izvori koje imamo ne kažu. Logor na slici je zamišljen.' },
    ] },
  { year: '1463.', title: 'Mač za sina', fact: 7,
    image: { src: 'hronologija/A07.webp', width: 1672, height: 941, alt: 'Dječak i djevojčica jašu na istom konju niz put od Ključa, a osmanski vojnik vodi konja. Djevojčica se okreće prema tvrđavi. Ispred i iza njih su dva konjanika.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.66, 0.5, 1], text: 'U Ključu su zarobljena i kraljeva maloljetna polubraća, Sigismund i Katarina.' },
      { at: [0.7, 0.43, 1.7], small: [0.69, 0.42, 1.35], text: 'Njihova majka, kraljica Katarina, ostavlja u Dubrovniku mač ukrašen srebrom, da se preda sinu ako se oslobodi.' },
      { at: [0.655, 0.41, 2.3], small: [0.655, 0.41, 1.8], text: 'Sin je primio islam i kao Isak postao sandžakbeg u Maloj Aziji.' },
    ],
    people: [
      { name: 'Sigismund', at: [0.655, 0.42, 2], text: 'Mač koji ga je čekao pripadao je kralju Tomašu. Majka je pred smrt, u Rimu, odredila da ga dobije njen bratić Balša ako se sin ne vrati u kršćanstvo.' },
      { name: 'Katarina', at: [0.72, 0.42, 2], text: 'Nosila je isto ime kao majka. Djeca su pošteđena jer su bila sasvim mala. Šta je s njom bilo poslije, izvori koje imamo ne kažu.' },
      { name: 'Pratnja', at: [0.53, 0.6, 1.6], text: 'Kako su djeca odvedena iz Ključa, izvori koje imamo ne kažu. Put, konji i pratnja su zamišljeni.' },
    ] },
  { year: 'poslije 1463.', tiny: '15. st.', title: 'Između kralja i sultana', fact: 8,
    image: { src: 'hronologija/A08.webp', width: 1672, height: 941, alt: 'Ugarski vojnici i volovi vuku bronzani top uz kameniti put prema Ključu. Zapovjednik u oklopu pokazuje prema tvrđavi.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.5, 0.5, 1], text: 'Ugarski kralj Matija Korvin osvaja Ključ i uklapa ga u Jajačku banovinu.' },
      { at: [0.8, 0.2, 1.7], small: [0.8, 0.22, 1.3], text: 'Osmanska vlast se vraća, vjerovatno krajem 15. stoljeća.' },
    ],
    people: [
      { name: 'Zapovjednik', at: [0.53, 0.45, 1.7], text: 'Ključ je osvojio kralj Matija Korvin. Da li je i sam bio pod tvrđavom, izvori koje imamo ne kažu, pa je ovaj zapovjednik zamišljen.' },
      { name: 'Top', at: [0.46, 0.68, 1.6], text: 'Kako je grad osvojen i da li su topovi dovučeni ovim putem, izvori koje imamo ne kažu.' },
      { name: 'Tabor', at: [0.8, 0.2, 2.1], text: 'Vanjski dio grada. Osnova mu je srednjovjekovna, a današnji oblik iz osmanskog doba. Kako je tada izgledao, nije potvrđeno.' },
    ] },
  { year: '1530.', title: 'Noć uz Sanu', fact: 9, enter: true,
    image: { src: 'hronologija/A09.webp', width: 1672, height: 941, alt: 'Logor uz Sanu u sumrak: jedan čovjek crta tvrđavu na papiru, a drugi, pored prugastog šatora, pokazuje prema njoj. Iza njih su vatra, konji i Ključ na stijeni preko rijeke.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.55, 0.5, 1], text: 'Poslanstvo cara Ferdinanda, na putu za Carigrad, noći na polju kraj Sane.' },
      { at: [0.66, 0.24, 1.9], small: [0.66, 0.2, 1.5], text: 'Benedikt Kuripešić bilježi da se kralj dao opsjesti upravo ovdje.' },
      { at: [0.62, 0.58, 1.7], small: [0.6, 0.62, 1.2], text: 'Iduće godine izlazi drvorez Ključa. Od njega polazi prizor u koji možeš zakoračiti.' },
    ],
    people: [
      { name: 'Čovjek koji crta', at: [0.62, 0.66, 1.9], text: 'Drvorez Ključa se pripisuje Benediktu Kuripešiću, latinskom tumaču poslanstva. Ko je crtao i da li je crtao baš ovdje, nije zapisano.' },
      { name: 'Šator i čovjek koji pokazuje', at: [0.45, 0.5, 1.4], text: 'Oboje su i na drvorezu: šator lijevo, a pored njega čovjek s kapom koji rukom pokazuje prema gradu.' },
      { name: 'Tvrđava', at: [0.64, 0.18, 2.3], text: 'Poslanstvu je 30. augusta u susret izašao ključki subaša Bahada s devet pratilaca i poveo ga prema tvrđavi.' },
    ] },
  { year: 'oko 1670.', tiny: '~1670.', title: 'Pismo zatočenika', fact: 10,
    image: { src: 'hronologija/A10.webp', width: 1672, height: 941, alt: 'Šest zatočenika sjedi i stoji oko stola uz uljanu lampu. Jedan piše pismo, a na otvorenim vratima stoji Šabanaga i smiješi se.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.57, 0.55, 1], text: 'Šest zatočenih Karlovčana piše iz Ključa da su živi i zdravi.' },
      { at: [0.86, 0.42, 1.6], small: [0.86, 0.42, 1.25], text: 'Mole da se pošalje sablja za Šabanagu, koji im je pomogao u nevolji.' },
    ],
    people: [
      { name: 'Šest Karlovčana', at: [0.6, 0.52, 1.5], text: 'Znamo im imena: Grgo Matić, Ivica Capan, Mate Krivačić, Ivica Vuković, Mate Pivelić i Nikola Keser. Kako su dospjeli u Ključ, izvori koje imamo ne kažu.' },
      { name: 'Pismo', at: [0.59, 0.67, 2.3], text: 'Upućeno je hrvatskom vicebanu u Turopolje. Sablja koju traže zove se „zagrepkinja“.' },
      { name: 'Šabanaga', at: [0.9, 0.42, 1.8], text: 'Izvor ga zove „neki Šabanaga“ i ne kaže ko je bio ni kako im je pomogao. Lik je zamišljen.' },
    ] },
  { year: '18. stoljeće', tiny: '18. st.', title: 'Dvjesto ljudi, sedam topova', fact: 12,
    image: { src: 'hronologija/A11.webp', width: 1672, height: 941, alt: 'Vojnici s turbanima guraju veliki bronzani top prema otvoru u bedemu. Jedan nosi topovsku kuglu, a drugi s rukom iznad očiju gleda niz dolinu.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.58, 0.5, 1], text: 'Početkom stoljeća posada u tvrđavi broji 140 ljudi.' },
      { at: [0.78, 0.55, 1.5], small: [0.82, 0.55, 1.15], text: 'Pred rat 1737. ima ih dvjesto, s tri veća i četiri manja topa.' },
    ],
    people: [
      { name: 'Posada', at: [0.55, 0.6, 1.5], text: 'Činili su je topnici (tobdžije), pješaci (azebi) i konjanici (farisi).' },
      { name: 'Veliki top', at: [0.78, 0.62, 1.7], text: 'Gdje su topovi stajali i kako su izgledali, izvori koje imamo ne kažu. Raspored na slici je zamišljen.' },
      { name: 'Osmatrač', at: [0.76, 0.42, 2], text: 'Rat Austrije i Osmanskog carstva trajao je od 1737. do 1739. Da li je Ključ tada napadnut, izvori koje imamo ne kažu.' },
    ] },
  { year: '1838.', title: 'Kapija ostaje prazna', fact: 13,
    image: { src: 'hronologija/A12.webp', width: 1672, height: 940, alt: 'Posljednji vojnici s natovarenim magarcima odlaze niz put od Ključa. Starac sa štapom je zastao i okrenuo glavu, a kapija iza njega je otvorena i prazna.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.63, 0.5, 1], text: 'Osmanska posada napušta tvrđavu.' },
    ],
    people: [
      { name: 'Starac', at: [0.63, 0.62, 1.7], text: 'Posadom je zapovijedao dizdar. Ko je posljednji izašao iz tvrđave, izvori koje imamo ne kažu, pa je ovaj starac zamišljen.' },
      { name: 'Prazna kapija', at: [0.56, 0.52, 2.2], text: 'Odlazi posada, a ne i osmanska vlast. Ona u Bosni traje još četrdeset godina, do austrougarske okupacije 1878.' },
      { name: 'Odlazak', at: [0.82, 0.64, 1.8], text: 'Pet godina ranije u Ključu je bilo samo pet topova. Šta je posada odnijela, a šta ostavila, izvori koje imamo ne kažu.' },
    ] },
  { year: '1878.', title: 'Posljednji boj', fact: 14,
    image: { src: 'hronologija/A13.webp', width: 1672, height: 941, alt: 'Branitelji se zaklanjaju iza stijena ispod napuštene tvrđave. Žena s maramom, okrenuta leđima, nišani puškom prema vojsci u dolini.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.8, 0.5, 1], text: 'U borbi 8. septembra austrougarska vojska kod Ključa ima 313 mrtvih i ranjenih.' },
      { at: [0.68, 0.56, 1.5], small: [0.67, 0.55, 1.15], text: 'Među braniteljima se junaštvom istakla i jedna muslimanka. Ime joj nije zabilježeno.' },
    ],
    people: [
      { name: 'Žena s puškom', at: [0.68, 0.58, 1.6], text: 'Zabilježeno je samo da se istakla junaštvom. Lice joj se na slici ne vidi jer ne znamo ko je bila.' },
      { name: 'Branitelji', at: [0.5, 0.6, 1.5], text: 'Koliko ih je bilo i koliko ih je stradalo, izvori koje imamo ne kažu.' },
      { name: 'Austrougarska vojska', at: [0.92, 0.55, 2.2], text: 'Među mrtvima i ranjenima bilo je 12 časnika.' },
      { name: 'Tvrđava', at: [0.58, 0.17, 2], text: 'Posada ju je napustila četrdeset godina ranije. Kako je tada izgledala i koliko je bila oštećena, izvori koje imamo ne kažu.' },
    ] },
  { year: 'Danas', title: 'Šta je ostalo', fact: 15,
    image: { src: 'hronologija/danas.webp', width: 1672, height: 1114, alt: 'Fotografija iz 2024: stijena s ostacima zidova, niže bedem i obnovljena kula sa šiljatim krovom, a iza njih strmo šumovito brdo.',
      credit: 'Fotografija: <a href="https://commons.wikimedia.org/wiki/File:Klju%C4%8D_%E2%80%93_tvr%C4%91ava_(2024)_01.jpg">Julian Nyča</a>, 2024, <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.bs">CC BY-SA 4.0</a>, smanjena i zatamnjena.' },
    beats: [
      { at: [0.5, 0.45, 1], small: [0.5, 0.45, 1], text: 'Na stijeni i danas stoje četiri kule, bedemi i Ljubica.' },
      { at: [0.56, 0.48, 1.4], small: [0.55, 0.48, 1.2], text: 'Kule su obnovljene, a stari grad je nacionalni spomenik Bosne i Hercegovine.' },
    ] },
];
