# Podgrađe, crkva, narod i kralj: šta znamo i kako graditi

25. 12. 2026. Istraživanje za novi prizor. Namijenjeno za `docs/` u repozitoriju.

Oznake: **D** dokumentovano (zapis, nalaz ili slika iz tog vremena), **Z** zaključeno (iz bliskih primjera), **P** pretpostavka (naš izbor, treba nešto nacrtati). Boje u heksu su sve **P**, osim gdje piše drugačije.

## 1. Okvir priče

Odluke vlasnika od 25. 12. 2026:

- 1530. je priča. Tvrđava, podgrađe i narod prikazuju srednjovjekovnu Bosnu, kao da Osmanlije nisu dirale ništa osim Tabora.
- **Tabor** (zapadni dio tvrđave s tri kule) je osmanski.
- **Logor** uz Sanu ostaje logor poslanstva Ferdinanda I iz Kuripešićeve knjige. Nije osmanski.
- U glavnoj kuli visi portret kralja Stjepana Tomaševića. Posjetilac može ući, a kralj izlazi iz portreta kao hologram.
- U prizoru nema natpisa koji to objašnjavaju. Razliku pokazuju građa, odjeća i oznake. Objašnjenje stoji u historijskim detaljima (poglavlje 9).

**Šta je u tome priča, a ne podatak:** da su podgrađe i narod do 1530. ostali kao prije 1463. i da je kraljev portret ikad visio u Ključu. Za portret u kuli nema nijednog izvora.

## 2. Šta sada ne odgovara

| Sada u modelu | Zašto ne | Šta uraditi |
|---|---|---|
| kosturne kuće s bijelim poljima, kosnicima i ukrasnim kapcima | izgledaju kao njemački Fachwerk; za Bosnu 15. st. nisam našao izvor | ukloniti; drvo slagati vodoravno u brvna |
| zidani dimnjak na svakoj kući | izvor za bosanske kuće navodi otvoreno ognjište; na drvorezu kuće u podgrađu nemaju dimnjak | ukloniti; dim izlazi kroz krov |
| tri sprata (`houses[0]`) | spratne kuće su bile rijetke | najviše prizemlje i sprat |
| kuće do 13 × 8 m | nađene gradske kuće su često vrlo male, većina s jednom prostorijom | smanjiti, tabela u 3.3 |
| veliki prozori s kapcima | staklo je bilo rijetko, otvori su zatvarani providnom kožom | mali otvori, 0,3 do 0,5 m |
| nizovi bačvi uz svaku kuću | bez osnova | najviše dvije u cijelom podgrađu |
| uski uspravni nadgrobnici uz crkvu | izgledaju kao novije groblje | niski stećci (4.3) |

## 3. Kuće

### 3.1 Šta izvori kažu

- **D** Podgrađe je postojalo: povelja kralja Tomaša od 22. 8. 1446. potvrđuje Ključ i Podključ, i naziva ih varoši. [1] (Podključ kod Gacka je drugo mjesto, s vlastitim dokumentima iz 1434. do 1466. [2])
- **D** Na drvorezu je zbijena grupa od šest do sedam kuća na padini i odvojena zgrada s tornjem desno. Krovovi su na dvije i na četiri vode, prozori mali, često u paru. [3] Drvorezac iz Augsburga je kuće mogao crtati po navici, pa spratnost i kamen nisu dokaz.
- **Z** Nalazi s Borča i Bobovca: kuće dijelom ukopane u padinu, živa stijena često služi kao zid, osnova većinom kvadratna, jedna prostorija, najčešće drvo, kamen mnogo rjeđe. Sprat je rijedak. Pod nije posebno rađen. [4]
- **Z** Sultići kod Konjica, 15. st: kuća zanatlije, jedna kvadratna prostorija, kamen vezan glinom, grubo popločano ognjište. [4]
- **Z** Stećci kod Olova: izdužena kuća, dvovodni krov od drvene šindre. [4]
- **Z** Za način slaganja drveta uzete su kasnije sačuvane građevine iz Bosanske krajine: brvna debela 17 cm na kamenoj podlozi, ćoškovi na preklop; druga ima zid 1,63 m, sljeme na oko 4,90 m, širinu 4 m, strehu 65 cm i hrastovu šindru u 2 do 3 sloja. [5] One su iz 18. i 19. st, pa pokazuju zanat, a ne godinu.

Najvažnija posljedica: **krov je viši od zida.** Iz mjera u [5] izlazi nagib od oko 51 do 58°.

### 3.2 Tipovi

**A. Kuća na padini** (glavni tip, **Z**)
- Donji dio: ostava ili štala, lomljeni krečnjak u glini, zid 0,5 do 0,6 m, visok 1,8 do 2,0 m samo s donje strane. Straga ulazi u padinu; gdje može, zadnji zid je stijena.
- Gore: jedna prostorija od brvana, zid 1,9 do 2,1 m. Brvna 15 do 18 cm, visoka 20 do 28 cm, krajevi na ćošku vire 12 do 20 cm. Fuge popunjene mahovinom i glinom.
- Ulaz u sprat s gornje strane padine, bez stepeništa.

**B. Brvnara s jednom prostorijom** (najsiromašnija, **Z**): na redu kamena visokom 0,3 do 0,5 m, pod nabijena zemlja, vrata uz jedan kraj duže strane.

**C. Kamena kuća zanatlije** (**Z**, po Sultićima): kvadratna, kamen u glini bez maltera, vidljive smeđe fuge; uz nju otvorena nadstrešnica na dva stuba za kovačku vatru i nakovanj.

**D. Kuća trgovca ili kneza** (**P**, samo jedna): kameno prizemlje, sprat od brvana, krov na četiri vode, par prozorčića na strani prema dolini, kako ih crta drvorez.

**E. Pomoćne zgrade** (**P**): pletena staja, žitnica na četiri kamena, nadstrešnica za sijeno, kokošinjac.

**Zajedničko**
- Krov: 50 do 58°, streha 0,5 do 0,7 m. Cijepana hrastova ili jelova daščica 50 do 70 × 10 do 14 cm, vidljivo 18 do 22 cm, donja ivica neravna. Sljeme: izdubljeno deblo ili par dasaka.
- Pokrov (**P**): za Ključ nema izvora koji kaže šta je bilo na krovovima. Šindra ima oslonac u stećcima kod Olova [4] i u kasnijim građevinama [5]. U Lepenici su za kuće prije 1878. opisane drvene daščice, a ražena slama samo na malom toru [16]; to je drugi kraj i mnogo kasnije vrijeme. U modelu je od 25. 12. 2026. slama debela 25 do 30 cm na šest manjih zgrada, a šindra na većim kućama, kovačnici, žitnici i crkvi. Zamjena je jedan podatak po kući (`pokrov` u `layout_1530.json`).
- Dim: tanak, sivoplav, izlazi kroz pukotine šindre uz sljeme i kroz otvor na zabatu, a ne iz jedne tačke. Čađ oko otvora.
- Vrata: 0,8 do 0,9 × 1,6 do 1,7 m, tri debele daske, visok prag, drvena ili jednostavna gvozdena šarka.
- Prozori: 0,3 do 0,5 m, unutra koža ili daščani zaklon. Bez stakla i bez ukrasa.
- Boje: staro brvno `#8a8378` do `#6b6255`, novo ili pod strehom `#8c6a45`, šindra `#77736b` s mahovinom `#5f6a45`, glina `#9a7b58`, krečnjak kao na tvrđavi.
- Unutra, ako se vidi kroz vrata: ognjište od pločastog kamena na podu, nizak tronožni sto, sanduk za sjedenje, drveno i zemljano posuđe. [4]

### 3.3 Prijedlog po postojećim mjestima (`layout_1530.json`)

Mjesta ostaju ista. Glavnu grupu iz drvoreza čine kuće 0 do 6, ostalo su manje i pomoćne zgrade. Sve mjere su **P** u rasponu iz 3.1.

| Br. | Mjesto | Tip | Osnova (m) | Napomena |
|---|---|---|---|---|
| 0 | 98, 104 | D | 9 × 7 | najviša, kao na drvorezu |
| 1 | 117, 118 | A | 8 × 5,5 | četverovodni krov |
| 2 | 140, 110 | A | 7 × 5 | dvovodni |
| 3 | 122, 142 | A | 7 × 5,5 | zabat prema dolini |
| 4 | 142, 134 | C | 5,5 × 5 | kovač, nadstrešnica; zidano ognjište sa žarom, kožni mijeh i nakovanj na panju (**P**) |
| 5 | 104, 134 | A | 6,5 × 5,5 | četverovodni, slama |
| 6 | 160, 128 | B | 6 × 4,5 | slama |
| 7 | 150, 156 | A | 7 × 5 | četverovodni, slama; tkalja pred vratima |
| 8 | 126, 164 | B | 5,5 × 4,5 | slama |
| 9 | 172, 150 | E | 4 × 3 | staja od pletera, slama |
| 10 | 178, 176 | B | 6 × 4,5 | slama, tor za ovce |
| 11 | 152, 180 | E | 3 × 2,5 | žitnica na kamenu |

Između kuća: uske utabane staze i blato, a ne široka čistina. Pletene ograde visoke 1,0 do 1,2 m ostaju (nacrtane su na drvorezu): kolci na svakih 40 cm i pruće upleteno između njih. Pred kućama su mala dvorišta od ugažene zemlje s loncima, klupom, koritom i panjem za cijepanje drva (**P**, `dvorista` i `dvoriste` u `layout_1530.json`). Male bašte: kupus, luk, bob. Bez graha, kukuruza, krompira, paradajza, paprike i duhana, jer su došli iz Amerike.

**Mjesto podgrađa ostaje nesigurno.** Ostaje na padini prema crtaču, po drvorezu i ranijoj odluci vlasnika; odluka o nacionalnom spomeniku ga stavlja ispod južnih bedema.

## 4. Je li crkva postojala?

**Kratko: vjerovatno da, ali nije dokazano.**

- Za: na desnom rubu drvoreza je odvojena zgrada s četvrtastim tornjem i šiljatim krovom, a tako se tada crta crkva. [3]
- Za: Kuripešić piše da su stari Bosanci katolici, da im je sultan ostavio svećenike i crkve, ali da ih ne smiju popravljati ni graditi. Dan prije Ključa prolazi pored „puste crkvice“. [6]
- Za: jedan popis crkava do 1463. u području Ključa ima tri: Sv. Janja (Zagrađe), Sv. Križ (Vrpolje), Sv. Marija (Zemunik). [7] Nisam našao gdje su ta mjesta u odnosu na tvrđavu, pa se nijedno ime ne smije dati našoj crkvi.
- Protiv sigurnosti: na toj zgradi **nema krsta** (krst na drvorezu stoji na kuli u tvrđavi), tekst je ne spominje, a arheološki nalaz nisam našao. Zavod USK i muzej ne pominju crkvu u podgrađu.

**Preporuka: ostaje, ali skromnija i starija.** U okviru priče je u upotrebi i održavana, malo oronula.

### 4.1 Mjere i građa

- **Z** Bosanske crkve tog doba: većinom jedan brod, polukružna apsida (rjeđe ravna), oko 8 do 15 m duge i 6 do 10 m široke; u šumskim krajevima kamen u temelju i drveni zidovi. [7]
- Postojećih 14 × 7,6 m staje u taj raspon. Preporuka: brod 11 × 6,5 m, zid 3,8 do 4,2 m (sada 6,4), krov 50 do 55°, šindra. Apsida polukružna, okrenuta istoku. **P**
- Toranj po drvorezu: četvrtast, malo viši od sljemena, dva mala otvora pri vrhu, niska ugnuta piramida sa šiljkom. Predlažem 3,6 × 3,6 m, zid 9 m (sada 13,5), krov 3 m (sada 7,5), **bez krsta na tornju**. **Z/P**
- Zidovi: lomljeni krečnjak, stari krečni malter koji je mjestimično otpao, `#cfc6b2`. Ugaoni kamen grubo tesan.

### 4.2 Otvori
Sadašnji prozori 0,75 × 2,3 m su preveliki. Dva uska prozora po dužoj strani, 0,25 × 0,9 m, polukružni vrh. Vrata na zapadu 1,0 × 2,0 m, jednostavan luk. **Na crkvi nema nijednog krsta**, ni na tornju ni na sljemenu ni nad vratima (odluka vlasnika od 25. 12. 2026, u skladu s drvorezom). Prepoznaje se po tornju, apsidi i stećcima.

### 4.3 Groblje
Pet do osam niskih stećaka (**P**: nema podatka za baš ovo mjesto): ploče 1,8 × 0,9 × 0,25 m, sanduci 1,7 × 0,8 × 0,6 m, jedan sljemenjak. Bez teksta. Najviše jedan sa jednostavnom rozetom ili polumjesecom.

## 5. Ljudi u podgrađu i tvrđavi

**Pouzdanost.** Najviše se zna o vlasteli i građanima, jer su njihove stvari popisivane u Dubrovniku. O odjeći kmetova nisam našao opis iz tog vremena, pa su oni najvećim dijelom **Z/P**.

**D** iz dubrovačkih knjiga (prema [8]): gonela (gornja haljina, često s krznom), fustan (kraća haljina), šuba (veliki ogrtač), sklavina i gunj (ogrtač i pokrivač), pojas za muškarce i žene, nož o pojasu, ponekad kesa za novac, kape, ženski rubac (facol), srebrna dugmad, prstenje i naušnice. Početkom 15. st. spominju se crveni ogrtači krojeni „na bosanski način“. Grubo domaće sukno, raša, bilo je bijelo ili crno. Krzno: jagnje, zec, lisica.

**D** sa stećaka Radimlje (pretežno kraj 15. i 16. st, Hercegovina, [9]): muškarci u dugoj košulji i gaćama, kape sa šiljkom nagnutim unazad, mač, koplje, luk, buzdovan, pravougaoni štit; žene u dugoj haljini stegnutoj u struku.

**Sokolarstvo, D.** Lov sa sokolom prikazan je na stećcima, a minijatura u Hrvojevom misalu (početak 15. st, pisan za Hrvoja Vukčića Hrvatinića, gospodara Donjih Kraja) pokazuje vlastelina na konju sa sokolom na ruci. Bosanski kraljevi su sokole slali kao poklon. (M. Hodžić, „Zabava i razonoda u srednjovjekovnoj Bosni“, Pro tempore 13, 2018, https://hrcak.srce.hr/file/321351, prema E. Kurtoviću i V. Ćurčiću.) Zato vlastelin na ulazu u tvrđavu drži sokola. Da je iko u Ključu imao sokola, nema zapisa (**P**).

**Kmet** je u srednjovjekovnoj Bosni zavisni seljak na vlastelinskoj zemlji, koji daje rad i namirnice, održava dvorove, tvrđave i puteve. [10] Zato ga treba prikazati **na poslu za grad**, a ne samo u polju.

Visine u prizoru: muškarci 1,62 do 1,72 m, žene 1,52 do 1,60 m (**P**). Lica različite dobi, koža potamnjela od sunca, bez jednakih lica i bez savršenih zuba i frizura.

| Br. | Ko | Odjeća i oprema | Boje | Radnja, mjesto | Oznaka |
|---|---|---|---|---|---|
| 1 | Kmet, oko 40 | platnena košulja do iznad koljena, široke gaće, sukneni gunj bez rukava, tkani pojas, nož; obojci i kožni opanci; mala filcana kapa | lan `#cfc3a8`, sukno `#7b7062`, pojas tamnocrven | vodi konja natovarenog drvima prema kapiji | Z/P |
| 2 | Kmet, oko 20 | isto, bez gunja, zavrnuti rukavi | lan, prljave ivice | popravlja zid i put, nosi kamen | Z/P |
| 3 | Kmetica, oko 30 | duga platnena košulja, preko nje sukneni haljetak bez rukava, pregača, pojas, bijeli rubac preko kose | lan, sukno `#5d5348` | nosi vodu u drvenoj posudi | Z/P |
| 4 | Starica | isto, tamniji rubac, vunena sklavina preko ramena | neobojena vuna `#a39884` | prede na preslicu pred kućom 7 | Z/P |
| 5 | Dvoje djece, 6 i 9 | samo košulja, bosa | lan | čuvaju guske ili koze | P |
| 6 | Kovač | košulja, kožna pregača, zavrnuti rukavi, kapa | koža `#5a3f2a` | radi kod kuće 4 | zanat Z, izgled P |
| 7 | Trgovac iz varoši | gonela do koljena, uzak kaput, kožni pojas s kesom i nožem, niske kožne cipele, kapa | tamnoplavo `#2f3e57` ili zeleno `#4a5638` | uz tovar soli ili sukna | odjeća D, osoba P |
| 8 | Žena iz varoši | duga haljina s pojasom, bijeli facol, sitne srebrne naušnice, prsten | zagasitocrveno `#7d2f28` | razgovara s br. 7 | odjeća D, osoba P |
| 9 | Čobanin (vlah) | šiljasta kapa nagnuta unazad, duga košulja, sklavina, štap, torba | neobojena vuna, tamnosmeđe | ovce iznad podgrađa | Z |
| 10 | Franjevac | habit od grubog sukna, uže s čvorovima, sandale, tonzura | sivosmeđe `#6f675c` | pred crkvom | red D, osoba P |
| 11 | Vlastelin, oko 45 | gonela od finog sukna obrubljena krznom, crveni ogrtač zakopčan na ramenu, srebrna dugmad, metalom okovan pojas, mač, uske nogavice, kožne cipele, kapa | crveno `#8e2a22`, krzno lisice, srebro | dolazi na konju ili stoji na ulazu u tvrđavu | odjeća D, osoba P |
| 12 | Vlastelinka | duga haljina od uvozne tkanine, pojas s pločicama, tanki veo i vijenac ili ukras na kapi, prstenje | tamnozeleno ili modro, veo bijel | dvorište tvrđave | nakit i pojas D, cjelina P |
| 13 | Pratilac vlastelina | kraća gonela, mač, pravougaoni štit ili koplje, jednostavna gvozdena kapa | smeđe, zagasitocrveno | drži konja | oružje D/Z |
| 14 | Dva stražara | debela prošivena haljina, koplje, luk ili samostrel, gvozdena kapa | platno `#b3a688` | kapija i bedem | Z/P |

Svi iz ove tabele su u prizoru za računar, zajedno s posadom Tabora ukupno 18 tipova (`tools/blender/hod.py`). Isti tip se ponavlja na više mjesta, a ko šta radi i kuda ide piše u `CAST` u `public/film/raspored.js`.

Povelja iz 1446. imenuje gospodare Ključa: braću Pavla, Marka i Jurja, sinove vojvode Ivaniša Dragišića iz roda Hrvatinića. [1] Vlastelin br. 11 je zamišljen kao čovjek tog roda, ali **nije portret**.

Ne koristiti: fes, dimije, čakšire, vezene prsluke, šarene ćilimske pregače, dukate na čelu i šajkače. To je kasnija narodna nošnja. Nema ni rogova na šljemovima, ploča preko cijelog tijela na stražarima ni ljiljana na odjeći seljaka.

## 6. Osmanski Tabor

- **D** Osnova je srednjovjekovna, a današnji oblik osmanski (Zavod USK). Kada je pregrađen ne znamo, pa nije potvrđeno da je 1530. tako izgledao.
- **D** Zapovjednik ključki 1530. zvao se u tekstu „Bahada“, subaša, i dočekao je poslanstvo s devet pratilaca. [6]
- **D** Uzor za odjeću je u istoj knjizi, na drvorezu Kamengrada: čovjek s velikim turbanom i brkovima, dug kaftan s nizom kopči naprijed, preko njega otvoren ogrtač s ovratnikom i kratkim rukavom, pojas, zakrivljena sablja, niske cipele; konjanik s kopljem i okruglim štitom. (`public/knjiga/d11.webp`)

| Ko | Opis | Boje (P) |
|---|---|---|
| Subaša | po čovjeku s drvoreza Kamengrada, bijeli turban | kaftan `#7a2430`, ogrtač `#2e4a45` |
| Tri do četiri vojnika posade | kraći kaftan zataknut za pojas, šalvare, čizme ili niske cipele, manji turban; sablja, luk u toku, koplje, okrugli štit | plavo, oker, zagasitocrveno |
| Konjanik | koplje i okrugli štit s drvoreza, konj s dugom grivom | |

**Kako posjetilac vidi razliku bez natpisa:** u Taboru turbani, kaftani, sablje, okrugli štitovi, crvena zastava bez znakova i polumjesec na vrhu srednje kule. U tvrđavi i podgrađu brvna, šindra, rupci, sukno, ravni mačevi, crkva. Na drvorezu Kamengrada je iznad glavne kule znak nalik na polumjesec, pa je polumjesec **Z**, a zastava **P**. Bez minareta: džamija hadži Osmana je poznata tek iz 1775.

## 7. Glavna kula iznutra

Glavna kula je osmougaona (OSM Kula 3, `octagon()`, 9,6 m). Vanjski izgled se ne mijenja. **Za unutrašnjost kule u Ključu nema nijednog izvora.** Uzor je glavna kula u Srebreniku: prizemlje i dva sprata podijeljena drvenom konstrukcijom, drvene stepenice, zidovi oko 1,6 m pri vrhu i do 2,85 m u dnu. [11]

- Zid 1,6 m, pa je unutrašnjost oko 6,4 m od strane do strane. **P**
- Visine u sistemu modela: ulaz na postojećim vratima (strana 7, prag 2,0). Prizemna prostorija 2,0 do 4,5: ostava, sanduci, vreće. Strme drvene stepenice uz zid. **Soba s portretom: pod 4,8, strop 7,7.** Postojeći prozor na strani 5 (6,2 do 7,55) tada je 1,4 m iznad poda, a puškarnice na stranama 1 i 6 su 1,2 m iznad poda, pa se spolja ništa ne pomjera. Prozor na strani 2 (od 8,2) pripada spratu iznad, u koji se ne ulazi.
- Zidovi: lomljeni kamen, tanak neravan krečni malter `#d8cfbb`, čađav pri vrhu. Bez fresaka i bez drvene lamperije.
- Pod: hrastove daske 25 do 30 cm na gredama 22 × 26 cm, razmak 60 do 70 cm. Strop su grede i daske sprata iznad.
- Prozor: duboka kosa niša u zidu, kamene klupe s obje strane.
- Namještaj, malo komada: okovan sanduk, nizak tronožni sto s niskim sjedalom [4], svijećnjak s dvije voštane svijeće, kamin u zidu (**P**), jedna vunena prostirka.
- Svjetlo: hladan snop kroz prozor i topla svijeća kraj portreta. Ostalo u polumraku.
- Portret visi na strani 2, preko puta prozora ukoso, da ga dan osvijetli sa strane. Ispod je sanduk s dvije svijeće.

## 8. Kralj Stjepan Tomašević

Rođen oko 1438, okrunjen 17. 11. 1461. u crkvi Sv. Marije u Jajcu krunom poslanom iz Rima, zarobljen u Ključu i pogubljen kod Jajca krajem maja 1463, s oko 25 godina. [12]

### 8.1 Koje slike postoje

| Slika | Šta pokazuje | Koliko vrijedi |
|---|---|---|
| Lovro Dobričević, „Krist i donator“, 1460. do 1462, tempera na drvu, 51,8 × 27,8 cm, Strossmayerova galerija, SG-25 [13] | kralj kleči, sklopljene ruke, bez krune; duga valovita riđosmeđa kosa niz leđa, kratka brada i brkovi, ravan nos; dug crveni ogrtač od brokata sa zlatnim lisnatim uzorkom | jedini poznati naslikani lik bosanskog kralja iz tog vremena. Dugo se vodio kao Tomašević (tako piše i na Wikipediji), ali **novija istraživanja u njemu vide njegovog oca Tomaša** |
| Veliki kraljevski pečat [14] | kralj na gotičkom prijestolju, kruna, duga haljina s pojasom, ogrtač zakopčan pod vratom, žezlo s ljiljanom u desnoj, kugla s krstom u lijevoj; na poleđini oklopljen konjanik | opis je Dabišinog pečata. Katalog kaže da Tomašević nije mijenjao način pečaćenja, pa vrijedi kao znak vlasti, ne kao lik |
| Kruna | luk prozora s Bobovca ima isklesanu krunu iznad slova R; ukras su ljiljani [15] | oblik i materijal prave krune nisu poznati |
| Kostur iz „Kraljevog groba“ u Jajcu | iskopao Truhelka 1888. | nije sigurno da je kraljev, ne koristiti za lik ni visinu |

**Zaključak: siguran portret Stjepana Tomaševića ne postoji.** Naš lik je zamišljen: odjeća i porodična sličnost po Dobričevićevoj slici, a lice mlađe.

### 8.2 Portret u kuli
- Nova slika, a ne kopija Dobričevića: poprsje u tri četvrtine, tempera na dasci, tamna pozadina s tankim zlatnim rubom, oko 52 × 35 cm s jednostavnim drvenim okvirom. Sitne pukotine boje, potamnio lak, malo oguljen donji ugao.
- Slika je u javnom vlasništvu prema Commonsu, ali se na stranicu ne stavlja kao Tomaševićev portret.

### 8.3 Lik kralja (hologram)
- Oko 25 godina, 1,75 m (**P**), vitak. Riđosmeđa valovita kosa preko ramena `#6e4326`, kratka brada i brkovi, svijetla koža. Umoran i miran, bez poze pobjednika.
- Donja haljina duga, tamna, s pojasom od pozlaćenih pločica. Preko nje crveni brokatni ogrtač do poda `#9c2318`, zlatni lisnati uzorak `#c79a3e`, zakopčan pod vratom.
- Kruna: tanak zlatan obruč s ljiljanovim listovima, bez velikih dragulja (**P**). U desnoj ruci žezlo s ljiljanom. Kugla je izostavljena, da ruka ostane slobodna za pokret.
- Grb s kosom gredom i šest ljiljana samo jednom, na kopči ili pojasu, kako je u projektu već dogovoreno za 1377. do 1463.
- Pojava: svijeća zatreperi, boja na slici se pomjeri, lik izađe iz okvira proziran i u boji slike (crvena i zlatna, ne plava kao u filmovima), stane na pod pred prozor, pogleda kroz njega prema dolini, pa se vrati u sliku. Sjenu ne baca. 8 do 12 sekundi, bez izmišljenog govora.

## 9. Šta ide u historijske detalje (`cinjenice.html`)

Prijedlog teksta:

1. „Kuće u podgrađu su zamišljene po nalazima s Borča, Bobovca i iz Sultića: male, dijelom ukopane u padinu, najviše od drveta. Kako su izgledale baš u Ključu, ne zna se.“
2. „Zgrada s tornjem na drvorezu je vjerovatno crkva. Na njoj nema krsta, tekst je ne spominje, a nalaz na terenu nije poznat.“
3. „Narod i vlastela su prikazani kao u Bosni prije 1463. Kuripešić je 1530. zatekao tri zajednice: katolike koje zove starim Bosancima, Srbe ili Vlahe, i Turke. Stranica te godine spaja u jednu priču.“
4. „Siguran portret Stjepana Tomaševića nije poznat. Lik i portret u kuli su zamišljeni. Odjeća je po slici Lovre Dobričevića iz oko 1460, na kojoj je, prema novijim istraživanjima, njegov otac Tomaš.“
5. „Da je kraljev portret visio u Ključu i ostao do 1530, izmišljeno je za ovu priču.“
6. „Unutrašnjost kule je zamišljena, po uzoru na glavnu kulu u Srebreniku.“
7. „Osnova Tabora je srednjovjekovna, a današnji oblik osmanski. Ne zna se kada je pregrađen.“

Tekst pored pogleda (`VIEWS` u `app.js`, „Šta je odakle?“) uskladiti s ovim.

## 10. Red gradnje

1. Kuće (3.2 i 3.3), jer najviše mijenjaju utisak. 2. Crkva i groblje. 3. Ljudi 1, 3, 6, 9, 11, 14, pa ostali. 4. Posada Tabora. 5. Soba u kuli, portret, kralj. Uz svaki korak dopuniti `docs/REKONSTRUKCIJA-1530.md`.

Za kasniji telefonski paket najviše šest ljudi u kadru; tada `house()` vraća tačku dima na sljemenu, a ne na dimnjaku.

## 11. Šta nisam mogao provjeriti

- Tekst povelje iz 1446. nisam čitao, samo muzejski prikaz. Izdao ju je S. Rudić, *Građa o prošlosti Bosne* 12, 2019, str. 81, 85–87.
- Izvještaji I. Bojanovskog o Ključu (1973, 1982) nisu na internetu. Oni bi najviše rekli o podgrađu i mogućoj crkvi.
- Rad o ženskoj nošnji i nakitu u srednjovjekovnoj Bosni (ResearchGate 382320766) nije se dao otvoriti.
- [4], [8] i [10] su pregledni članci na internetu bez punih fusnota. Prije objave je dobro potvrditi ih u knjizi D. Kovačević-Kojić, *Gradska naselja srednjovjekovne bosanske države* (1978).
- Nisam našao kada su Osmanlije trajno držale Ključ poslije 1463.

## Izvori

1. Muzej Bosanskog kraljevstva: [Ključ na Sani](https://muzejbosanskogkraljevstva.ba/kljuc-na-sani/), [Pavle Dragišić](https://muzejbosanskogkraljevstva.ba/en/pavle-dragisic-2/).
2. K. Regan, „Tvrdi grad (castrum) Ključ“, *Studia lexicographica* 19/36, 2025, [hrcak](https://hrcak.srce.hr/332224). O Ključu kod Gacka.
3. Drvorez „Klutsch“, *Itinerarium*, Augsburg 1531, `public/klutsch-1531.jpg`. Vlastito gledanje skena.
4. [Gradske i seoske kuće u srednjovjekovnoj Bosni](https://infobugojno.ba/index.php/14-kultura-skola/7217-gradske-i-seoske-kuce-u-srednjovjekovnoj-bosni), bez navedenog autora.
5. P. Momirović, „Dve drvene crkve u Bosanskoj krajini“, *Naše starine* I, 1953, [PDF](https://fmks.gov.ba/download/zzs/1953/9-1953.pdf).
6. Kuripešić, *Itinerarium*, 1531, strane skena 9, 12, 21 i 22, radni prijevod u `public/knjiga-tekst.js`.
7. A. Zirdum, [Srednjovjekovne crkve u BiH do 1463. godine](https://ivanlovrenovic.com/clanci/bosna-argentina/andrija-zirdum-srednjovjekovne-crkve-u-bih-do-1463-godine).
8. [Odijevanje naših predaka](https://dijak.online/odijevanje-nasih-predaka/), Dijak, 2019.
9. O. Đulić, [Stećci na Radimlji](https://www.most.ba/111/068.aspx), *Most* 200; datiranje i [Wikipedia](https://en.wikipedia.org/wiki/Ste%C4%87ak_necropolis_Radimlja).
10. [Društvena podjela stanovništva Bosne u XIII vijeku](http://historija.info/drustvena-podjela-stanovnistva-bosne-u-xiii-vijeku/).
11. [Gradina, stari grad Srebrenik, tehnički opis](https://srebrenik.net/gradina-stari-grad-srebrenik-tehnicki-opis/).
12. [Stephen Tomašević of Bosnia](https://en.wikipedia.org/wiki/Stephen_Toma%C5%A1evi%C4%87_of_Bosnia), Wikipedia.
13. „Simbolički aspekti nasljeđa bosanske kraljice Katarine u 16. stoljeću“, [hrcak](https://hrcak.srce.hr/file/485294); [Muzej Bosanskog kraljevstva](https://muzejbosanskogkraljevstva.ba/en/krist-i-donator-2/); slika na [Commonsu](https://commons.wikimedia.org/wiki/File:Donator_i_Krist.jpg).
14. [Srednjovjekovne povelje i pečati bosanskih vladara i vlastele](https://www.muzejtesanj.org/images/pov-i-pec---katalog-za-stampu.pdf), katalog, Muzej Tešanj.
15. [Gdje je nestala bosanska kraljevska kruna](https://stav.ba/vijest/gdje-je-nestala-bosanska-kraljevska-kruna/41244), Stav, 19. 6. 2026.
16. N. Hadžidedić, „Seoska arhitektura“, u: *Lepenica*, 1963, str. 367 i 382, [PDF](https://bastina.anubih.ba/bitstreams/238fe8e7-05e1-418b-883a-5424c6b731aa/download).
