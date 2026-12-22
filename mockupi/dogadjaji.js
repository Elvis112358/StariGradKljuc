/**
 * Događaji za hronologiju. Tekst je skraćen iz dijela „Ključ kroz vrijeme“ u public/index.html; nijedan podatak nije dodat.
 * `fact` je redni broj istog događaja na stranici s činjenicama.
 *
 * `story` su rečenice, po jedna za svaki korak skrola. Kad stigne slika, umjesto njih dolaze `image` i `beats`. Svaki korak skrola ima jednu rečenicu i mjesto na slici:
 * `at` je [x, y, uvećanje], u dijelovima slike, a `small` isto to za telefon kad treba drugačije. `people` su tačke na koje se može kliknuti.
 */
export const EVENTS = [
  { year: 'Antika', title: 'Prvo utvrđenje', fact: 1, hint: 'Klikni na tačke na slici i saznaj više.',
    image: { src: 'mockupi/slike/A01.webp', width: 1672, height: 941, alt: 'Dva stražara uz vatru na rubu stijene gledaju prema Sani u magli. Iza njih je malo utvrđenje s drvenom ogradom, zgradom pokrivenom crijepom i osmatračnicom.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.66, 0.5, 1], text: 'Na stijeni iznad Sane već u rimsko doba stoji utvrđenje.' },
      { at: [0.755, 0.33, 1.35], small: [0.83, 0.4, 1.15], text: 'Od njega su nađeni samo dijelovi opeke i crijepa. Kako je izgledalo, ne znamo.' },
    ],
    people: [
      { name: 'Krov od crijepa', dot: [0.8, 0.25], at: [0.8, 0.3, 1.9], text: 'Dijelovi rimske opeke i crijepa nađeni su u srednjem dijelu grada i kod kule Ljubice. Husref Redžić po njima zaključuje da je tu bilo manje rimsko utvrđenje.' },
      { name: 'Stražari', dot: [0.735, 0.42], at: [0.68, 0.52, 1.6], text: 'Ko je ovdje stražario i u kojem tačno stoljeću, izvori koje imamo ne kažu. Ljudi, ograda i osmatračnica su zamišljeni.' },
    ] },
  { year: '1325.', title: 'Ime na povelji', fact: 2, hint: 'Klikni na tačke na slici i saznaj više.',
    image: { src: 'mockupi/slike/A02.webp', width: 1672, height: 941, alt: 'Knez Vukoslav Hrvatinić sjedi za stolom dok pisar piše povelju. Pred njima stoje kmetica Marica i njen odrasli sin, kojeg majka drži za ruku.' },
    beats: [
      { at: [0.8, 0.52, 1.7], small: [0.82, 0.5, 1], text: 'Knez Vukoslav Hrvatinić 25. maja izdaje povelju „u svom gradu Ključu“.' },
      { at: [0.515, 0.45, 1.3], small: [0.46, 0.5, 1], text: 'Njome daje slobodu sinu kmetice Marice.' },
      { at: [0.79, 0.68, 1.9], small: [0.8, 0.62, 1.2], text: 'To je prvi siguran pomen Ključa.' },
    ],
    people: [
      { name: 'Marica i sin', dot: [0.49, 0.52], at: [0.48, 0.42, 1.4], text: 'Za slobodu je kneza molio otac, Đuro. Ime sina u izvorima koje imamo ne stoji. Da su majka i sin bili tu kad se povelja pisala, zamišljeno je.' },
      { name: 'Knez Vukoslav', dot: [0.81, 0.55], at: [0.8, 0.45, 1.75], text: 'Sin Hrvatina Stjepanića i gospodar Ključa. Slobodu je dao pred svjedocima. Kako je izgledao, ne znamo.' },
      { name: 'Povelja', dot: [0.785, 0.72], at: [0.79, 0.72, 2.2], text: 'Na latinskom piše „in castro nostro Cluc“, u našem gradu Ključu. Ponegdje se kao prvi pomen navodi 1322, ali ta povelja je vjerovatno iz 1326.' },
    ] },
  { year: '1363.', title: 'Grad za grad', fact: 3, hint: 'Klikni na tačke na slici i saznaj više.',
    image: { src: 'mockupi/slike/A03.webp', width: 1672, height: 941, alt: 'Vlatko pred kapijom Ključa pruža veliki željezni ključ kraljevom čovjeku u plavom ogrtaču. Iza Vlatka čekaju konji i natkrivena kola, a uz zid stoje vojnici s kopljima.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.64, 0.5, 1], text: 'Ključ sada drži Vlatko, sin kneza Vukoslava.' },
      { at: [0.62, 0.62, 1.45], small: [0.77, 0.58, 1.1], text: 'Ustupa ga ugarskom kralju, a u zamjenu dobija slavonski grad Bršljanovac.' },
    ],
    people: [
      { name: 'Vlatko', dot: [0.728, 0.62], at: [0.73, 0.58, 1.75], text: 'Najstariji Vukoslavov sin, nazivao se ključkim knezom. Godine 1354. pobunio se protiv mladog bana Tvrtka, pa se s njim pomirio. Zašto je 1363. pristao na zamjenu, izvori koje imamo ne kažu.' },
      { name: 'Kraljev čovjek', dot: [0.578, 0.62], at: [0.58, 0.58, 1.75], text: 'Ugarski kralj je tada Ludovik I. Ko je u njegovo ime preuzeo Ključ ne znamo, pa je ovaj čovjek zamišljen.' },
      { name: 'Ključ u ruci', dot: [0.644, 0.545], at: [0.645, 0.6, 2.3], text: 'Zamjena je zabilježena, ali ne i kako je izgledala. Predaja ključa na kapiji je zamišljena.' },
    ] },
  { year: 'oko 1389.', tiny: '~1389.', title: 'Opet u Bosni', fact: 4, hint: 'Klikni na tačke na slici i saznaj više.',
    image: { src: 'mockupi/slike/A04.webp', width: 1672, height: 941, alt: 'Hrvoje Vukčić Hrvatinić na konju prilazi otvorenoj kapiji Ključa. Prate ga vojnici, a pred kapijom čekaju stražari i mještani.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.585, 0.5, 1], text: 'Ugarska je u teškim prilikama.' },
      { at: [0.67, 0.55, 1.4], small: [0.7, 0.55, 1.2], text: 'Hrvoje Vukčić Hrvatinić to vjerovatno koristi i vraća Ključ pod bosansku vlast.' },
    ],
    people: [
      { name: 'Hrvoje Vukčić Hrvatinić', dot: [0.75, 0.49], at: [0.76, 0.52, 1.75], text: 'Velikaš iz roda Hrvatinića, koji je Ključ držao i 1325. Da ga je upravo on vratio, izvor navodi samo kao vjerovatno.' },
      { name: 'Je li bilo borbe', dot: [0.56, 0.54], at: [0.57, 0.55, 1.75], text: 'Izvori koje imamo to ne kažu, pa na slici borbe nema. Stražari i mještani pred kapijom su zamišljeni.' },
      { name: 'Grb Kotromanića', dot: [0.481, 0.4], at: [0.5, 0.44, 1.9], text: 'Kosu gredu i šest ljiljana uzeo je Tvrtko I, vjerovatno nakon krunidbe 1377, a grb ostaje u upotrebi do 1463. Boje su iz kasnijih grbovnika i nisu sigurne, a zastave u Ključu su zamišljene.' },
    ] },
  { year: '1446.', title: 'Varoš pod zidinama', fact: 5, hint: 'Klikni na tačke na slici i saznaj više.',
    image: { src: 'mockupi/slike/A05.webp', width: 1672, height: 941, alt: 'Pijaca na putu kroz varoš: trgovac važe robu ženi s korpom, pored njih rade kovač i grnčar. Kuće stoje na strmoj padini, a iznad je tvrđava na litici.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.62, 0.5, 1], text: 'Ispod tvrđave je naselje Podključ.' },
      { at: [0.64, 0.7, 1.5], small: [0.76, 0.66, 1.3], text: 'To je varoš: ovdje žive i rade trgovci i zanatlije.' },
      { at: [0.56, 0.4, 1.5], small: [0.505, 0.38, 1.25], text: 'Spominje je povelja kralja Stjepana Tomaša od 22. augusta.' },
    ],
    people: [
      { name: 'Trgovac', dot: [0.712, 0.685], at: [0.66, 0.7, 1.75], text: 'Povelja Podključ naziva varošju, a varoš je naselje trgovaca i zanatlija. Šta se ovdje prodavalo, izvori koje imamo ne kažu.' },
      { name: 'Kovač i grnčar', dot: [0.815, 0.65], at: [0.87, 0.68, 1.75], text: 'Koji su se zanati radili u Podključu, izvori koje imamo ne kažu. Kovač i grnčar su zamišljeni.' },
      { name: 'Gdje je bila varoš', dot: [0.72, 0.5], at: [0.76, 0.44, 1.6], text: 'Na drvorezu objavljenom 1531. kuće stoje na padini ispred tvrđave, kao i ovdje. Odluka o nacionalnom spomeniku lokalitet „Podgrađe“ smješta ispod južnih bedema, pa mjesto nije sasvim sigurno.' },
      { name: 'Tvrđava', dot: [0.498, 0.35], at: [0.5, 0.36, 1.9], text: 'Prvi siguran pomen Ključa je iz 1325, pa je grad tada stariji od stotinu godina. Kule i bedemi su nacrtani prema rekonstrukciji, a ne prema slici iz tog vremena.' },
    ] },
  { year: '1463.', title: 'Posljednji kralj', fact: 6,
    image: { src: 'mockupi/slike/A06.webp', width: 1644, height: 912, alt: 'Kralj Stjepan Tomašević s tri pratioca stoji pred otvorenom kapijom Ključa. Mahmud-⁠paša mu pruža ruku, a iza njega su osmanski vojnici i logor.' },
    beats: [
      { at: [0.5, 0.5, 1], text: 'Pred osmanskom vojskom kralj Stjepan Tomašević povlači se u Ključ i zatvara u tvrđavu.' },
      { at: [0.675, 0.45, 1.32], small: [0.7, 0.45, 1.1], text: 'Predaje je velikom veziru Mahmud-⁠paši, uz obećanje da će slobodno otići.' },
      { at: [0.57, 0.4, 1.75], dusk: 1, text: 'Obećanje nije ispunjeno. Odveden je pred sultana u Jajce i pogubljen. Bio je posljednji bosanski kralj.' },
    ],
    people: [
      { name: 'Kralj Stjepan Tomašević', dot: [0.573, 0.47], at: [0.57, 0.42, 1.7], text: 'Posljednji bosanski kralj. Ljudi su pamtili gdje je opkoljen: i Kuripešić 1530. bilježi da se to dogodilo upravo u Ključu.' },
      { name: 'Mahmud-⁠paša', dot: [0.775, 0.49], at: [0.775, 0.42, 1.7], text: 'Veliki vezir kojem je kralj predao Ključ. Uslov je bio da kralj slobodno ode, ali dogovor nije ispoštovan.' },
      { name: 'Ko je još bio u Ključu', dot: [0.4, 0.27], at: [0.43, 0.42, 1.55], text: 'U tvrđavi su zarobljena i kraljeva maloljetna polubraća, Sigismund i Katarina. O njima govori sljedeći događaj.' },
      { name: 'Osmanska vojska', dot: [0.95, 0.63], at: [0.93, 0.6, 1.9], text: 'Koliko je vojnika stajalo pod Ključem, izvori koje imamo ne kažu. Logor na slici je zamišljen.' },
    ] },
  { year: '1463.', title: 'Mač za sina', fact: 7, hint: 'Klikni na tačke na slici i saznaj više.',
    image: { src: 'mockupi/slike/A07.webp', width: 1672, height: 941, alt: 'Dječak i djevojčica jašu na istom konju niz put od Ključa, a osmanski vojnik vodi konja. Djevojčica se okreće prema tvrđavi. Ispred i iza njih su dva konjanika.' },
    beats: [
      { at: [0.5, 0.5, 1], small: [0.66, 0.5, 1], text: 'U Ključu su zarobljena i kraljeva maloljetna polubraća, Sigismund i Katarina.' },
      { at: [0.7, 0.43, 1.7], small: [0.69, 0.42, 1.35], text: 'Njihova majka, kraljica Katarina, ostavlja u Dubrovniku mač ukrašen srebrom, da se preda sinu ako se oslobodi.' },
      { at: [0.655, 0.41, 2.3], small: [0.655, 0.41, 1.8], text: 'Sin je primio islam i kao Isak postao sandžakbeg u Maloj Aziji.' },
    ],
    people: [
      { name: 'Sigismund', dot: [0.665, 0.47], at: [0.655, 0.42, 2], text: 'Mač koji ga je čekao pripadao je kralju Tomašu. Majka je pred smrt, u Rimu, odredila da ga dobije njen bratić Balša.' },
      { name: 'Katarina', dot: [0.735, 0.47], at: [0.72, 0.42, 2], text: 'Nosila je isto ime kao majka. Djeca su pošteđena jer su bila sasvim mala. Šta je s njom bilo poslije, izvori koje imamo ne kažu.' },
      { name: 'Pratnja', dot: [0.525, 0.6], at: [0.53, 0.6, 1.6], text: 'Kako su djeca odvedena iz Ključa, izvori koje imamo ne kažu. Put, konji i pratnja su zamišljeni.' },
    ] },
  { year: 'poslije 1463.', tiny: '15. st.', title: 'Između kralja i sultana', fact: 8, story: ['Ugarski kralj Matija Korvin osvaja Ključ i uklapa ga u Jajačku banovinu.', 'Osmanska vlast se vraća, vjerovatno krajem 15. stoljeća.'] },
  { year: '1530.', title: 'Noć uz Sanu', fact: 9, enter: true, story: ['Poslanstvo cara Ferdinanda, na putu za Carigrad, noći na polju kraj Sane.', 'Benedikt Kuripešić bilježi da se kralj dao opsjesti upravo ovdje.', 'Iduće godine izlazi drvorez Ključa. Od njega polazi prizor u koji možeš zakoračiti.'] },
  { year: 'oko 1670.', tiny: '~1670.', title: 'Pismo zatočenika', fact: 10, story: ['Šest zatočenih Karlovčana piše iz Ključa da su živi i zdravi.', 'Mole da se pošalje sablja za Šabanagu, koji im je pomogao u nevolji.'] },
  { year: '18. stoljeće', tiny: '18. st.', title: 'Dvjesto ljudi, sedam topova', fact: 12, story: ['Posada u tvrđavi broji 140 ljudi.', 'Pred rat 1737. ima ih dvjesto, s tri veća i četiri manja topa.'] },
  { year: '1838.', title: 'Kapija ostaje prazna', fact: 13, story: ['Osmanska posada napušta tvrđavu.'] },
  { year: '1878.', title: 'Posljednji boj', fact: 14, story: ['U borbi 8. septembra austrougarska vojska kod Ključa ima 313 mrtvih i ranjenih.', 'Među braniteljima se junaštvom istakla i jedna muslimanka. Ime joj nije zabilježeno.'] },
  { year: 'Danas', title: 'Šta je ostalo', story: ['Na stijeni i danas stoje četiri kule, bedemi i Ljubica.'] },
];
