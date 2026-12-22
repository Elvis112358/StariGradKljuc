// Radni prijevod izdanja iz 1531, čitan neposredno sa skena NUK/dLib.si, stranu po stranu.
// t: tekst strane, pasusi u redovima, prazan red je razmak iz originala, red s ^ nema uvlake.
// s: potpis arka, k: false kad original nema kustodu, slika: isječak drvoreza s prevedenim natpisima,
// m: kako su imena odštampana 1531. i kako su ovdje protumačena; "?" znači nesigurno.
export const PAGES = {
1: { naslov: true, slika: '01', opis: 'Naslovni drvorez: dva poslanika kleče pred sultanom Sulejmanom i predaju mu pismo, iza njih stoje tri dvoranina', k: false },
2: { naslovak: 'Predgovor', inicijal: 'I', t: `
^ako je svima pred očima i svako zna kako je okrutni silnik i zakleti neprijatelj kršćanske vjere za vrlo kratko vrijeme mnoga kršćanska kraljevstva, zemlje i ljude strašnom i žalosnom tiranijom stavio pod svoju vlast, i kako i dalje, neprestano, teži da osvoji čitavo kršćanstvo, a naročito njemačku naciju (kako se jasno vidi po onome što se zbilo proteklih godina, po osvajanju plemenitog ostrva i grada Rodosa, potom grčkog Biograda i cijele ugarske zemlje, a nedavno i po opsadi grada Beča), te bi se moglo smatrati nepotrebnim da se ta strašna okrutnost ljutog silnika još jednom stavlja pred oči: ipak, budući da se često, zbog ljudske slabosti, a možda još više Božijim dopuštenjem i kaznom, događa da za vlastitu nesreću i sadašnju opasnost malo marimo i da Božiji gnjev ne opazimo prije nego što nam kazna stoji pred vratima, zato je, da bi se svako čuvao i da bi neizrecivu tiraniju Turaka bolje promotrio i k srcu primio, ovaj putopis izašao u štampi. U njemu je sadržano mnogo korisnih stvari koje vrijedi znati, a koje svakog pobožnog kršćanina treba da potaknu na srdačno sažaljenje i milosrđe prema bijednim`,
 m: 'Griechisch Weissenburg = Beograd · Wyen = Beč' },
3: { s: 'A ij', k: false, t: `
^zarobljenicima, svojoj subraći po kršćanskoj vjeri, i na vlastitu opomenu, i još više da ga pokrenu da za očuvanje i utješni spas prave kršćanske vjere, za zaštitu svojih žena i djece, tijela i života, časti i imetka, voljno i željno pruži izdašnu pomoć, koliko god može, protiv takvog strašnog nauma Turaka. Zato neka svaki čitalac svemogućeg, milosrdnog, vječnog Boga u svoj poniznosti usrdno moli da nam podari mir i slogu i istinsku, pravu spoznaju svoje božanske riječi, i da nam pošalje svoju milost, kako bismo složnog duha i s jednim naumom mogli pružiti utješan otpor ovom neprijatelju kršćanske vjere.
^A M E N.` },
4: { inicijal: 'N', veliki: true, t: `
^akon što su me plemeniti i strogi gospoda Josip od Lamberga na Snežniku, vitez itd., i gospodin Nikola Jurišić, kapetan u Svetom Vidu na Rijeci i u Kisegu, također vitez i nasljedni komornik u Hrvatskoj, savjetnici kraljevskog veličanstva Ugarske i Češke itd., a u to vrijeme govornici, izaslanici i poslanici njegovog veličanstva turskom caru Sulejmanu, dvanaestom, u Bizantu ili Carigradu, moja milostiva, naklonjena i draga gospoda i zapovjednici, u Ljubljani primili kao latinskog tumača, no u službi njegovog veličanstva, da putujem s njihovim milostima, odlučio sam (jer vrijeme ne treba uzalud gubiti) da sva dnevna i noćna konačišta, brda, vode, rijeke, doline, krajeve i prilike zemalja kroz koje smo prošli, zajedno s vještinama, navikama i običajima ljudi koji u njima žive, veoma marljivo opišem, onako kako sam vidio.
Premda su oba spomenuta gospodina od visokog kraljevskog veličanstva itd. bila otpremljena na put u Augsburgu i stigla u Ljubljanu, ipak su Husrev-begu paši u kraljevstvo Bosnu poslali vlastitog glasnika po obavijest na koji dio granice treba da se upute, a on se otprilike za 23 dana vratio`,
 m: 'Sant Veit am Pflaum = Sveti Vid na Rijeci, Rijeka · Gyntz = Kiseg (Kőszeg) · Leybach = Ljubljana · außreffweg Wascha = Husrev-beg, bosanski sandžakbeg · Bossen = Bosna' },
5: { s: 'A iij', t: `
^u Ljubljanu s dobrim odgovorom od paše.
Nato je u godini od rođenja Krista Isusa, našeg Spasitelja, 1530, u nedjelju 27. augusta, plemeniti i strogi gospodin Josip od Lamberga na Snežniku, vitez itd., zajedno sa svojim dolje imenovanim slugama i gospodom, naime gospodinom Christoffom von Prag, gospodarom na Windhagu, Stephanom iz Schomenitza, Lucasom iz Reysacha, Hansom Wagenom, Erhartom iz Nürnberga, Paulom iz Lippingena, Jurjem Hrvatom, Grgurom Schlabetzom iz Cerknice, Urbanom Tressom iz Cerknice, Blažom Schneebergerom, kovačem iz Kostela, Jakobom Neboissom, kuharom, i Landstrostom, Andreasom Müllnkopffom, brijačem iz Ljubljane, i Utzlom Bublom iz Gornjeg Grada, sretno krenuo iz Ljubljane, u Šmarje i Grosuplje, pa u gradić Višnju Goru, gdje se doručkovalo. Potom kroz samostan Stičnu u Trebnje i Mirnu Peč, u Kaptol kod kanonika, gdje smo prenoćili.
U ponedjeljak 22. augusta od Novog Mesta preko mosta na Krki, jahali smo pokraj tvrđave Mehovo, zatim došli u gradić Metliku i tu ostali.
U utorak 23. augusta ostali smo cijeli dan u Metlici.
U ponedjeljak 22. augusta i plemeniti i strogi gospodin Nikola Jurišić, vitez, nasljedni komornik u Hrvatskoj i kapetan u Svetom`,
 m: 'Nedjelja „xxvij. Augusti“ je štamparska greška: ponedjeljak je bio 22, dakle nedjelja 21. august · Blatenweilberg = Višnja Gora ? · Sittich = Stična · Tresen = Trebnje · Honigstain = Mirna Peč · Newstatten = Novo Mesto · Gürck = Krka · Meichar = Mehovo · Mettling = Metlika · Obernburg = Gornji Grad · Landstrost: ime ili služba ?' },
6: { t: `
^Vidu na Rijeci i u Kisegu, zajedno sa svojom gospodom i ovdje imenovanim slugama, naime Andreasom od Puchheima, gospodarom na Raabsu i Krumbachu, Casparom Waldernstainom, upraviteljem u Grobniku, Andreasom Sintzenpaunerom, Beatom iz Andelawa, Jakobom iz Grunstaina, Thomanom Burckhauserom iz Beča, Laurentzom Werschelleom iz Perchstettena, iz Newsela, Hansom Steubom iz Augsburga, Jörgom Pettersom iz Sankt Veita u Koruškoj, Jörgom Bayrnom iz Mühldorfa, Bartolom Wertzkonitzom, Hrvatom, Niklasom iz Würzburga, slugom gospodina od Puchheima, Simonom Bardaschitzom iz Pachera, slugom Schnitzenpaumerovim, i posebno za druge koji su sluge obojice gospode, Franciscom Karotzom iz Armenala i Gabrielom Hemsickeom iz Rugesa, obojicom goniča magaraca, Lucasom Meßnitzom iz Backera, slugom spomenutog Caspara Waldersteina, i sa mnom, Benediktom Curipeschitzom iz Gornjeg Grada, kao latinskim tumačem, sretno krenuo iz Ljubljane u Šmarje, Grosuplje i Lušče. Zatim smo preko Krčkog brda došli do rijeke Krke, koja tu izvire iz dvije velike jame, pa odjahali u tvrđavu i trgovište Žužemberk i tu prenoćili.
U utorak 23. augusta od Žužemberka uz rijeku Krku do u pustoš, tu preko vode i nadesno, gdje smo vidjeli malu tvrđavu Rožek, i`,
 m: 'Curipeschitz = Kuripešić, pisac ove knjižice · Grobnick = Grobnik · Lusche = Lušče ? · Gurck = Krka · Seüsenberg = Žužemberk · Roßeck = Rožek' },
7: { t: `
^do Toplica, zatim preko gora na Metličko polje i u gradić Metliku, gdje smo ostali.
U srijedu 24. augusta, na dan svetog Bartola, kako su grof Ivan Karlović Krbavski, ban Dalmacije i Hrvatske, gospodin Hans Katzianer, kapetan u Kranjskoj, i mnoga druga kranjska i hrvatska gospoda i kapetani bili u Metlici, a toga dana držana je i smotra husara, ostala su i moja spomenuta gospoda u Metlici.
U četvrtak 25. augusta od Metlike smo jahali preko Kupe i došli do tvrđave Ribnik, potom do tvrđave Novigrad, preko rijeke Dobre, pa do rijeke Mrežnice, prevezli se preko nje i tu ostali.
U spomenutoj rijeci Mrežnici, koja je vrlo duboka, ima posvuda mnogo malih tvrđavica i kaštela, zidanih i drvenih, i to: najprije Ključ, gdje rijeka Mrežnica izvire, Szuetzay, Janaschitz, Diakonitz, Thereditz, Thaaritz, Steffkonitz i Despotonitz, gdje smo se dali prevesti.
U petak 26. augusta krenuli smo od Mrežnice, odnosno Despotonitza, jahali do tvrđave Blagaj, tu skrenuli nalijevo do bojišta na kojem se 24. oktobra 1528. između`,
 m: 'Carbonitz zů Corbaw = Karlović Krbavski · Culp = Kupa · Ribnigk = Ribnik · Nouigradus = Novigrad na Dobri · Merßnitza = Mrežnica · Glutz na Mrežnici nije Ključ na Sani · Bellay = Blagaj' },
8: { k: false, t: `
^Turaka i kršćana zbila bitka, zatim preko nekih brežuljaka i preko rijeke Korane do tvrđave Budački, pa opet do tvrđave Klokoč, gdje je gospodu vrlo časno primio grof Karlović, i tu smo ostali.
U subotu 27. augusta spustili smo se niz brdo od tvrđave Klokoč do tvrđave Gornja Kladuša, zatim preko rijeke Kladuše, pa do tvrđave Donja Kladuša, preko potoka Gline i do tvrđave Novigrad, gdje smo ostali.
U nedjelju 28. augusta spustili smo se od Novigrada niz brdo, zatim preko gora, pokraj tvrđave Nemtzig ili Jezerski, koju smo ostavili s lijeve strane, i došli u tvrđavu i trgovište Krupu. Tu smo našli pet Turaka koji su još sinoć došli po nas iz Kamengrada i čekali nas, i koji su s gospodom vrlo prijateljski večerali.`,
 m: 'Corana = Korana · Budatzky = Budački · Klokonitza = Klokoč · Cladusche = Kladuša · Clina = Glina · Jeseriani = Jezerski ? · Cruppa = Krupa · Camergrad = Kamengrad' },
9: { zaglavlje: 'Turska', slika: '09', opis: 'Drvorez Krupe: tvrđava s kulama i kapijom na uzvisini, ispod nje naselje uz rijeku', natpisi: [['Krupa', 51.5, 9.3], ['Izvor', 87.9, 33.3, 27], ['Hrvatska', 74.6, 48.2, 4, 3.9]], bok: 'Ovdje se sastaju Klapp i Krupp.', s: 'B', t: `
U ponedjeljak 29. augusta od Krupe preko brda do puste crkvice s desne strane, kraj koje je u kršćansko doba bilo i selo zvano Gorenje polje, to jest Gornje Polje, pa smo dugo jahali po gorama i`,
 m: 'natpis uz rub: „Alda rinnen die Klapp vnd Krupp zůsamen“; Krupp je vjerovatno Krušnica ili sama Krupa ? · Grüpa = Krupa · Vrsprung = izvor · Crabaten = Hrvatska, Hrvati · Goremippolle = Gorenje polje („Ober feld“)' },
10: { k: false, t: `
^s lijeve strane vidjeli stare zidine, gdje je bila tvrđava zvana Japra, pa sišli u dolinu do potoka zvanog Japra i prejahali ga. Tu nam je, dobru njemačku milju puta, u susret došlo oko 50 dobro opremljenih konjanika iz Kamengrada i lijepo primilo gospodu, naime Malkošić, koji je subaša u rečenoj tvrđavi nad otprilike više od 200 konja, i o čijim se čestitim djelima mnogo pjeva u Hrvatskoj i Bosni. On je gospodi pružio ruku i s njima vrlo prijateljski razgovarao.
A kad smo se približili tvrđavi Kamengrad i već je vidjeli, pucali su prema nama, a jedan debeli Turčin po imenu Merusija izašao nam je u susret, također časno primio gospodu i odveo nas u naše konačište. Pri večeri smo svi, zajedno s Turcima, kojih je mnogo jelo s nama, bili vrlo veseli.`,
 m: 'Malkosthitz = Malkošić, možda Malkoč-beg ? · Subbascha = subaša, zapovjednik mjesta · „hat man gegen vns geschossen“: počasna paljba' },
11: { slika: '11', opis: 'Drvorez Kamengrada: tvrđava na stijeni, konjanik s kopljem i štitom i čovjek s turbanom u prvom planu', natpisi: [['Kamengrad', 14.6, 34.7]], s: 'B ij', m: 'Camergrad = Kamengrad' },
12: { k: false, t: `
U utorak 30. augusta od Kamengrada smo dugo išli lijepom ravnicom, zatim u dolinu do vode zvane Mren, preko mosta, pa opet do druge vode zvane Sanica, na malu uzvisinu, gdje su dvije puste, razrušene tvrđave, Klanenatz i Liscouatz. A s lijeve strane, onkraj rijeke Sane, vrlo je visoko, dugo i kamenito brdo zvano Klemenatz, i pod brdom, na strani prema izlasku sunca, dvije su puste tvrđave zvane Szekollour i Gurseu, kod kojih žive mnogi martolozi i čobani. Potom smo išli niz gore u dolinu do rijeke Sane. Tu je Bahada, subaša ključki, sam deseti, gospodi izašao u susret otprilike pola milje puta, vrlo ih lijepo primio i prema tvrđavi Ključ poveo preko brda. Zatim smo sišli u dolinu, prešli Sanu i ulogorili se na jednom polju.`,
 m: 'Szanitza = Sanica · Szana = Sana · Glutz = Ključ na Sani · „selb zehendt“ = s devet pratilaca · ostala imena nisu sigurno utvrđena' },
13: { slika: '13', opis: 'Drvorez Ključa: tvrđava s kulama na stijeni, kuće na padini, rijeka, šator i dvije figure', natpisi: [['Ključ', 56.6, 10.4, 0, 6]], s: 'B iij', m: 'Klutsch = Ključ na Sani · ovo je drvorez prema kojem je izrađena 3D rekonstrukcija' },
14: { t: `
U srijedu 31. augusta ostali smo cijeli dan u sinoćnjem logoru i mjestu, jer je pokraj nas cijeli dan prolazilo tri hiljade konja Murat-vojvode, koji su išli na kršćane. Oko dva sata poslije podne gospoda su Murat-vojvodi izjahala u susret pola milje puta, a on im je također došao u susret s otprilike tri stotine dobro opremljenih i lijepo ukrašenih konja, vrlo lijepo i časno primio gospodu, koja su s njim dobro vrijeme nasamo razgovarala, a potom se svako vratio u svoj logor.
U četvrtak prvog septembra Murat-vojvoda je u ranu zoru sa svojom zastavom i vojskom prošao pokraj nas. Potom smo i mi krenuli i došli u selo s lijeve strane zvano Zablaće, koje je donedavno imalo oko 80 kuća, a sada ih nije ostalo više od sedam ili osam.
U petak drugog septembra od Zablaća smo uz rijeku Sanu dolinom išli otprilike dobru milju puta i došli do brda zvanog Prisrer, gdje je nekada također bila tvrđava zvana Prisrer, jer smo zidine vrlo dobro vidjeli. Ispod nje teče rijeka Sana, a malo iznad razrušene tvrđave ima svoj izvor. Potom smo prešli preko brda, sišli u dolinu, skrenuli nalijevo u selo zvano Golosch i tu ostali.
U subotu 3. septembra od Goloscha`,
 m: 'Szabllacke = Zablaće ? · Murat Vainoda = Murat-vojvoda · Prisrer, Golosch: ime kao u originalu' },
15: { k: false, t: `
^preko visokog brda došli smo do Careva bunara, koji se tako zove zato što je prije otprilike 74 godine turski car, kada je zadobio Bosnu, sa svojim narodom došao do tog bunara, i ne dalje. Ali je svoje paše s vojnom silom poslao na tvrđavu Ključ, i kralja koji je držao bosansko kraljevstvo, a koji se dao opsjesti upravo u tvrđavi Ključ, savladao, i zauzeo Ključ i Kamengrad. Potom smo došli u selo Gerzovo i tu ostali.
U nedjelju 4. septembra spustili smo se od Gerzova niz brijeg do tvrđave Sokol, koju bismo mi mogli zvati Falkenstein. Ležala je s lijeve strane i ima oko šest ili sedam okruglih kula u zidu, a sa sve tri strane dubok, velik, od prirode nastao jarak. Potom smo došli do rijeke Plive, prejahali je, pa opet preko druge vode, koja je tekla prema nama, malo nalijevo u selo na brdu zvano Szokion Vllahu, i tu ostali.`,
 m: '„Des Keysers prunn“ = Carev bunar · Glutz = Ključ na Sani · pad Bosne bio je 1463, dakle 67 godina ranije, a ne 74 · Gersono = Gerzovo · Szokoll = Sokol · Pluia = Pliva' },
16: { slika: '16', opis: 'Drvorez Sokola: tvrđava s mnogo okruglih kula na stijeni', natpisi: [['Sokol', 48.9, 6.1, -8, 6]], t: `
U ponedjeljak 5. septembra od Vllahua smo prešli vrlo visoko brdo Szenim, pa opet u duboku dolinu do potočića Janja, i na brežuljak u selo Babin Do, gdje smo ostali.
U utorak 6. septembra od Babinog Dola preko visokog brda, također zvanog Szonim,`,
 m: 'Jana = Janj · Babindol = Babin Do' },
17: { s: 'C', t: `
^a gore na visini brda vrlo je lijepa širina i ravnica. Potom opet u vrlo duboku dolinu do rijeke Vrbasa, koja je tekla prema nama, i preko nje.
Došli smo do dvije puste, razrušene tvrđave, Gornjeg i Donjeg Novog, zatim opet preko spomenute vode i skrenuli nadesno, u tvrđavu i gradić Prusac, gdje smo ostali srijedu, četvrtak i petak.
U subotu 10. septembra od Prusca opet preko rijeke Vrbasa, nalijevo, preko visokog i dugog brda zvanog Radovan, išli smo oko pet sati. Tu je na visini brda, s lijeve strane pred nama, mala tvrđavica zvana Kastel. Nju su Turci sagradili zato da silom otimaju i sprečavaju opskrbu i hranu koja je išla u tvrđavu Jajce (dok su je još držali kršćani). Potom smo sišli u dolinu, gdje je s obje strane ispiralište zlata, i dolinom dugo jahali, preko potoka zvanog Lašva, i skrenuli nadesno u selo Kruščicu, gdje smo ostali.
Te večeri su i Turci odmah za nama doveli u isto selo Kruščicu dvadesetak siromašnih ljudi, bijednih kršćana, dječicu, dječake i djevojčice, koje su zarobili u sadašnjem pohodu prije otprilike šest ili sedam dana, a noću, prije nas, odveli ih Husrev-begu paši u Vrhbosnu, jer su pripali`,
 m: 'Verbassa = Vrbas · Prussen = Prusac · Radaño = Radovan ? · Jatze = Jajce · Laschua = Lašva · Khrudschitza = Kruščica · Verbohssen = Vrhbosna, Sarajevo' },
18: { t: `
^njegovom dijelu. Ah, tog bijednog babilonskog ropstva!
U nedjelju 11. septembra od Kruščice preko nekoliko brežuljaka, zatim u dolinu, gdje je opet s obje strane mnogo ispirališta zlata, i preko potoka Željeznice do kiselog izvora, pa preko rijeke Lepenice i na polje, zatim smo skrenuli nalijevo u selo Rakovicu i tu ostali.
^U ponedjeljak 12. septembra ostali smo cijeli dan u Rakovici.
U utorak 13. septembra od Rakovice do sela Blažuja, koje je prije nekoliko godina bilo veoma velik grad, a sada ima jedva deset ili dvanaest kuća, došli smo do rijeke Bosne i prejahali je. Tu je Murat-vojvoda s otprilike 130 dobro i lijepo ukrašenih konja izašao gospodi u susret, lijepo ih i časno primio i dopratio u malo selo zvano Kovači, gdje smo prenoćili.
Nakon otprilike sat i po gospoda su se, zajedno sa svim slugama, uputila Husrev-begu paši u kraljevstvu Bosni, a pred njima je jahalo nekoliko naočitih Turaka. On je bio u drugom selu, Glavogodini, malo iznad našeg seoceta. A kad smo se približili logoru u kojem je boravio, gospoda su sjahala s konja i prošla kroz dva duga reda Turaka, koji su bili najraskošnije ukrašeni i dotjerani u lijepe zlatne, baršunaste i svilene haljine, s turbanima i zlatnim sarkolama.`,
 m: 'Schelesnitza = Željeznica ? · Lippenitza = Lepenica · Khakhonitza, Kakanitza = Rakovica ? · Blaschoua = Blažuj · Wassua = Bosna · Khonatza = Kovači ? · Glauogedin = Glavogodina ? · sarkhole = üsküf, visoka kapa' },
19: { slika: '19', opis: 'Drvorez prijema kod paše: dva poslanika klanjaju se pred kolibom od zelenog lišća, uz njih solak s lukom i janjičar', natpisi: [['ci', 13.3, 17.3], ['janjičar', 29.7, 13.2]], s: 'C ij', t: `
A kad su gospoda prošla kroz prvi red i došla do vrata ili kolibe, koja je bila načinjena od lijepog zelenog lišća, s malim potočićem uvedenim u nju, dva su se najviša pašina komornika vrlo časno poklonila pred gospodom, hvatajući se otvorenom dlanom za vlastita prsa, a i gospoda su se njima tako poklonila. Potom su ušli pod kolibu, gdje je paša (koji je krupan, debeo čovjek) sjedio u svojoj raskoši, a na zemlji, po travi, bio je vrlo`,
 m: 'solaki = solaci, sultanovi strijelci · treći natpis, „Jauasta“ ili „Janasta“, nije pouzdano pročitan i ostavljen je kao na drvorezu' },
20: { t: `
^lijep ćilim. Gospoda su stupila pred njega, on ih je lijepo i časno primio, sa svom uljudnošću, i ponudio da sjednu. Razgovarali su s njim oko dva sata i opet se vratili u konačište.
U srijedu 14. septembra od Kovača preko širokog Vrhbosanskog polja i kroz grad Vrhbosnu, potom smo dosta dugo išli preko visokih gora, skrenuli s puta nadesno u dolinu, u selo Mokro, i tu ostali.
Jutros, kad smo ulazili u grad Vrhbosnu, pred nama su s lijeve strane tjerali petnaestak ili šesnaestak djece, dječaka i djevojčica, kao što se kod nas goni stoka, jer ih danas na pijaci nisu mogli sve prodati. Bog se smilovao!
Slijedi mali opis kakvo smo otprilike, prolazeći, zatekli kraljevstvo Bosnu. I premda bih sada trebao opisati cijelu Bosnu, to ne mogu i ne umijem učiniti, jer drugi dio, Gornju Bosnu, nisam vidio, nego ću zabilježiti Donju Bosnu, koja počinje na rijeci Uni i pruža se do grada Vrhbosne, kroz koji smo danas prošli.
Prvo, zemlja Donja Bosna vrlo je brdovita i posvuda ima velikih šuma, a na malo mjesta, naročito uz granice, obrađena je, i to iz razloga`,
 m: 'Kouatza = Kovači ? · Verchbossen = Vrhbosna, Sarajevo · Wuna = Una' },
21: { s: 'C iij', t: `
^što su je iz Hrvatske i drugih mjesta često pljačkali. A naročito dok je Jajce još bilo u kršćanskim rukama, nisu smjeli zemlju Donju Bosnu valjano obrađivati. Otkako je Turčin osvojio Jajce, ponovo su obradili velik dio Donje Bosne, koji je tako dugo ležao pust.
Nadalje, u spomenutom kraljevstvu Bosni našli smo tri nacije i vjere.
Prvi su stari Bosanci, oni su rimske kršćanske vjere. Njih je Turčin pri osvajanju kraljevstva Bosne prihvatio u njihovoj vjeri i ostavio u njoj.
Drugi su Srbi, njih zovu Vlasima, a mi ih zovemo Cićima ili martolozima. Oni dolaze iz mjesta Smedereva i grčkog Biograda i imaju vjeru svetog Pavla. I njih smatramo dobrim kršćanima, jer ne nalazimo nikakve razlike prema rimskoj vjeri.
Treća nacija su pravi Turci. Oni, a naročito oni koji su ratnici i službenici, s velikom tiranijom vladaju nad objema spomenutim nacijama, kršćanima i podanicima. Ipak ih je Turčin dosad, samo da bi obrađivali zemlju, ostavljao u njihovoj vjeri, osim onih koji su iz mladosti ili lakomislenosti prešli na tu vjeru. Dopustio im je i da imaju svoje svećenike, crkve i druge uredbe.
Oni na svojim obrađenim zemljištima također nisu davali nikakav drugi danak osim godišnje jednog ugarskog zlatnika,`,
 m: 'Yeytza = Jajce · Surffen = Srbi · zygen = Cići · Marcholosen = martolozi · Schmedraw = Smederevo · „Nation“ ovdje znači zajednicu po vjeri i porijeklu, ne naciju u današnjem smislu' },
22: { t: `
^to jest 50 aspri, koliko je bila dužna dati jedna kuća.
Ali sada, ove godine, otkako je osvojio najveći dio Hrvatske i velik dio Ugarske stavio pod sebe, počeo je oba spomenuta staleža još jače pritiskati i opterećivati novim nametima, kako slijedi.
^Prvo, počinje, kako je običaj u Turskoj, da iz ovog mjesta ili kraja svakih nekoliko godina uzima troje, četvero ili petero dječaka, odnosno muške djece, i to izabire najljepše i najvještije, tako da ponekom ocu i majci bude oteto jedino dijete, ako je lijepo i uredno, a onome ko ima četvero ili petero djece koja nisu lijepa i sposobna, ostanu mu.
Drugo, godišnje od svih osoba, mladih i starih, uzima poseban danak, po 30 ili 40 aspri od osobe.
Treće, od svakog grla stoke nekoliko aspri, od svake njive, bašče, livade, od gumna na kojem vrše žito, isto tako od svakih kućnih vrata također nekoliko aspri, tako da su potom vrlo teško oporezovani. Isto tako Turčin im ne dopušta da crkve dalje popravljaju ni grade, i misli da će ih time uskoro prevesti na svoju vjeru.
Zato su spomenuti kršćani obaju staleža`,
 m: 'Asper = aspra, srebrni novčić (akča) · dječaci: danak u krvi, devširma' },
23: { t: `
^vrlo nezadovoljni, i može se misliti da bi se odande lako dali pokrenuti u kršćanska mjesta. To se može naslutiti i po tome što su, kad god bismo došli u stan ljudi obaju staleža, iako su s nama imali velik teret, jer su pod silnim pritiskom Turaka morali ne samo isprazniti svoje kuće nego i dati sve potrebno, pri čemu su često pred nama teško tukli ne samo stare nego i mlade, pa i žene, zato od nas javno nisu smjeli ništa uzeti, osim onoga što smo im potajno platili, ipak skrovitim znacima davali na znanje da bi radije bili kod nas nego tamo.

Ah, koliko smo ih puta vidjeli kako stoje pred nama sklopljenih ruku, uzdišu i gledaju u nebo, a s nama nisu smjeli govoriti.

A gdje bi neki od njih potajno došao do riječi s nama, govorili su: „Ah, s kakvom smo velikom željom od vas, naših sukršćana, čekali pomoć i izbavljenje! I mi bismo rado, na vaše tužno tlo, otišli od ovog tiranina. Ali sada je naše utjehe nestalo, jer vidimo da se i vi morate predati turskom caru i da idete tražiti mir.“ Na to smo im uljudnim načinom i s pristojnom utjehom, ali s` },
24: { t: `
^velikim sažaljenjem odgovorili.
Dao bi Bog da su to vidjeli svi oni koji sebi silu Turčina ne primaju k srcu! Bez svake sumnje sažalili bi se nad tim ljudima, koje mi smatramo pravim kršćanima i koji su i u neizrecivo teškoj nevolji i tvrdom pritisku ostali postojani u kršćanskoj vjeri.
Spomenuti kršćani i sami priznaju da je njihov odlazak u pohod protiv kršćana smrtni grijeh, a ipak oni koji su za to određeni moraju iz nužde s Turcima ići na kršćane. No mnogi od njih ne žele imati udjela u tom plijenu. I kažu da malo njih koji idu na kršćane umre pravom smrću.
Ima i mnogo onih koji iz lakoumnosti i iz zlobe, kao što i kod nas ima mnogo zlih ljudi, rado idu protiv nas i sasvim prelaze na tursku vjeru i dolaze: „Tako ćemo pomoći da i vas istjeramo.“
Spomenuti kršćani obaju staleža odijevaju se gotovo jednako kao Turci, samo što kršćani nose svoju kosu, a Turci su ošišani do kože. Po tome se međusobno raspoznaju.
U četvrtak 15. septembra od Mokrog na visoko i kamenito brdo zvano Medenik, vrlo dugo smo jahali ispod vrha i visinu brda ostavili s lijeve strane, a potom opet skrenuli s puta nalijevo`,
 m: 'Medemgkh, Medenigk = Medenik, danas dio Romanije ?' },
25: { s: 'D', t: `
^u selo Gračanicu i tu ostali.
U petak 16. septembra od Gračanice dosta smo dugo išli niz brdo Medenik, dok nismo došli do nekih velikih kamenih grobova. Potom u Čelebi-Pazar ili Rogaticu, u turski gradić, i tu ostali.
Nadalje, na brežuljku pokraj kojeg smo danas prošli pet je vrlo velikih kamenih grobova, tako da smo se ne samo mi nego i Turci čudili kako je pet tako velikih kamenova, četverouglasto tesanih, doneseno na ovaj brežuljak. Tu leže vojvoda Pavlović, zvani Radosav, koji je bio knez te zemlje, to jest Gornje Bosne, zajedno sa svojom ženom, jednim sinom, jednim bratom i jednim od svojih vjernih slugu.
Na velikom nadgrobnom kamenu uklesan je natpis na srpskom jeziku i pismu, ovog dolje navedenog značenja:
„Ja, vojvoda Pavlović, zvani Radosav, gospodar i knez ove zemlje, ležim ovdje u ovom grobu sahranjen, kojeg turski car ni nevoljom ni darovima, ni borbom ni tvrdom silom, za cijelog života nikada nije mogao prisiliti ni istjerati iz njegove zemlje, a još manje sam pomišljao da otpadnem od vjere. Bog mi je i protiv Turaka dao mnoge pobjede.
Što sam ga u borbi uvijek nadvladao, zato Bogu izričem hvalu i zahvalnost i ostavljam svoju zemlju još u kršćanskoj vjeri.“`,
 m: 'Grachonitza = Gračanica · Czelempasar = Čelebi-Pazar · Kogatiza = Rogatica · Hertzog Paulouitz von Radasel = vojvoda Radosav Pavlović; veliki kameni grobovi su stećci · natpis je Kuripešićevo prepričavanje, ne prijepis' },
26: { k: false, t: `
Nadalje, kod spomenutog velikog groba, na donjem kraju, stoji nadgrobni kamen drugačijeg oblika, ali ne velik. U njemu leži vjerni sluga rečenog vojvode, koji je bio vrijedan vitez, i o čijim viteškim djelima Bosanci i Hrvati još pjevaju mnoge pjesme. Na njemu je uklesan krst i natpis na srpskom jeziku i pismu, ovog značenja:
„Vojvodo Pavloviću, gospodaru moj, kojeg sam volio u svome životu,
Vjernom službom čuvao sam ti glavu zdušno.
Sada mrtav liježem do tvojih nogu, i time želim i u zemlji biti tvoj vjerni sluga.
Toga si ti, glasoviti viteški kneže, i vrijedan.
Jer je tvoja sablja zbog kršćanske vjere ranila mnogog Turčina.“
U subotu 17. septembra od Rogatice ili Čelebi-Pazara preko vrlo visokog i dugog kamenitog brda zvanog Semeć, potom u dvije vrlo duboke doline, do rijeke Drine, prevezli smo se preko nje i odmah ostali u lijepom zidanom karavansaraju izvan trgovišta koje se zove Višegrad. Jer iznad trgovišta je visoka tvrđava na kamenoj litici, zvana Višegrad.`,
 m: 'Semetz = Semeć · Trena = Drina · Khoruassaria = karavansaraj · Vischegrad = Višegrad' },
27: { slika: '27', opis: 'Drvorez Višegrada: tvrđava na uskoj visokoj stijeni, ispod nje trgovište, rijeka Drina i most', natpisi: [['Tvrđava Višegrad', 50.7, 3.5], ['Drina', 80.9, 70.1, 8]], s: 'D ij', m: 'Vischgrad schloß = tvrđava Višegrad · Trena = Drina · most na slici stariji je od današnjeg mosta Mehmed-paše Sokolovića (1577)' },
28: { t: `
U nedjelju 18. septembra od Višegrada dolinom uz vodu zvanu Rzav do malog samostana, gdje nam je u susret izašlo osam srpskih kaluđera, a jedan je išao u svojoj svećeničkoj odeždi. Gospodu i nas vrlo su lijepo i časno primili i Boga Svemogućeg molili za dobar put i sretan povratak. Potom do tvrđave Dobrun, koja s lijeve strane leži uz kamenu liticu, pa preko visokog brda došli u dolinu do rijeke zvane Uvac, koja je tekla s nama, prejahali je i s desne strane na visini vidjeli stare zidine, gdje je u kršćansko doba bila lijepa tvrđava zvana Priboj, i došli u trgovište, također zvano Priboj, i tu ostali.
Nadalje, dosta velika voda zvana Lim, koja je prema nama tekla iz Makedonije, i Uvac, sastaju se ispod spomenute razrušene tvrđave i teku u Drinu.
U ponedjeljak 19. septembra od Priboja pokraj malog samostana, u kojem također žive kršćanski srpski kaluđeri, dosta smo dugo jahali pod brdom zvanim Banjska gora, to jest Topličko brdo, tako zvanim jer ispod spomenutog samostana izvire topla voda. Tu se Turci veoma boje drumskih razbojnika, tako da su danas iz sela poveli oko 40 ljudi kao pratnju. Došli smo u`,
 m: 'Risona = Rzav · Dobrun · Vbeuatz = Uvac · Pribon = Priboj · Wanskagora = Banjska gora („Toplitzer perg“); samostan bi mogao biti Banja kod Priboja ?' },
29: { s: 'D iij', t: `
^selo Kratovo, koje je donedavno imalo oko 80 kuća, a sada ima jedva pet ili šest. Zatim opet preko vrlo visokog kamenitog brda zvanog Kamenac u trgovište Skender-pašina, i tu ostali.
U utorak 20. septembra od Skender-pašine spustili smo se niz brdo u dolinu, opet na lijepu visinu, dosta dugo jahali i došli do rijeke Uvca, preko nje i na visoke gore. Odatle smo prema moru vidjeli Dubrovnik, Romaniju, Carigrad i Smederevo, a pod sobom prema Bosni oko 50 milja daleko. Došli smo u selo Jastronich i tu ostali.
U srijedu 21. septembra od Jastronicha uz brdo u duboku dolinu, brdo se zove Eresa, išli smo uz vodu po imenu Ljudska i došli u Novi Pazar, to jest Newmarckt, i tu ostali.
U četvrtak 22. septembra ostali smo cijeli dan u gradu Novom Pazaru.
U petak 23. septembra od Novog Pazara preko vrlo visokog brda zvanog Rogozna, sišli u dolinu, gdje je ispiralište zlata i srebrena ruda. Potom do vrlo velikog i lijepog razrušenog samostana s lijeve strane, koji je turski car nedavno dao razoriti (zato što su zarobljeni kršćani, kad bi se oslobodili, dolazili u samostan, tu imali utočište i boravili). Kroz njega smo prošli i vrlo ga dobro`,
 m: 'Crotono = Kratovo · Kamenatz = Kamenac ? · Schkender Paschina: danas možda kod Nove Varoši ? · Ragus = Dubrovnik · Lutzka = Ljudska ? · Ragesno = Rogozna · samostan: možda Banjska ?' },
30: { k: false, t: `
^razgledali. Potom smo došli do tvrđave Zvečan, koja leži zaštićena od juriša, i preko vode zvane Ibar ostali u trgovištu Mitrovici.
Nadalje, te dvije tvrđave, naime prva, Jeleč, koju smo danas vidjeli s planine Rogozne, dok smo jahali od Novog Pazara, s desne strane na vrlo kamenitom brdu, otprilike milju puta od nas, i druga, Zvečan, uz rijeku Ibar, također na kamenitom brdu, ispod koje smo danas jahali i ostavili je s lijeve strane, bile su granične tvrđave. U njima su se, u vrijeme dok je Bosna još bila u kršćanstvu, čestito, hrabro i snažno branili od Turaka. Ali sada je tome kraj.`,
 m: 'Suetzay = Zvečan · Zbar = Ibar · Metronitza = Mitrovica · Jeletz = Jeleč' },
31: { slika: '31', opis: 'Drvorez Zvečana: tvrđava na kupastom brdu s dugim zidom niz padinu, a u prvom planu se susreću turski i carski konjanici', natpisi: [['Tvrđava Zvečan', 26.5, 9.2]], m: 'Suetzay Schloß = tvrđava Zvečan' },
32: { t: `
Naprijed sam djelomično opisao kakve su prilike zemlje Donje Bosne i ljudi koji u njoj žive. Zato se pristoji i o Gornjoj Bosni, koja otprilike počinje od grada Vrhbosne i završava kod današnjeg konačišta zvanog Zvečan ili Mitrovica, također dati obavještenje, kako slijedi.

Prvo, Gornja Bosna nije tako surova i brdovita kao Donja Bosna, nego je okružena dugim, visokim planinama golih brda. Malo je novih polja, osim onoga što je kod grada i polja Gornje Bosne. Stanovnici zemlje su od dvije nacije, a to su Turci i Srbi, o kojima je naprijed rečeno. Oni imaju svoje svećenike i crkve po kršćanskom redu. I tri samostana, koja sam upravo spomenuo u dnevnom opisu, osnovao je grčki car zvani car Stefan. Ipak najviše Turaka koji su ratnici i od turskog cara imaju plaću za službu, koju zovu timar, u spomenutoj zemlji, i to od Prusca do grada Vrhbosne, gdje Husrev-beg paša ili kapetan u kraljevstvu Bosni ima svoje boravište, sjedi na svojim dvorovima. Oni nad Srbima vladaju s velikom tiranijom, kako je naprijed rečeno.`,
 m: 'Tymmar = timar, zemlja data za vojnu službu · „Kaiser Stephan“: srpski car Stefan Dušan ?' },
33: { s: 'E', t: `
Kraljevstvo Bosna prema svojoj veličini nije dobro naseljeno. Za to sam ispitivanjem saznao tri uzroka.
Prvo, mnogo se godina umire od kuge.
Drugo, Srbi, Cići i martolozi, zbog poreza, danaka i tereta gospodstva, veoma bježe odavde.
Treće i najviše, turski car mlad i sposoban narod, kako je naprijed spomenuto, uzima iz zemlje, jer svi njegovi janjičari i najbolji službenici i činovnici, pa i kapetani, jesu Bosanci. Oni su i kod Turaka na glasu kao najbolji, najčestitiji i najvjerniji narod, vole ih i hvale više nego prave Turke i vjeruju im mnogo više nego pravim Turcima.
Oni se zaista i po vještini i ljepoti svoje pojave među Turcima izdaleka prepoznaju, jer su mnogo ljepše dotjerani nego Turci.

Zemlja na mnogim mjestima ima ispirališta zlata i srebrene rude. Očito je da je Bosna u kršćansko doba bila veoma lijepa, dobro obrađena zemlja, i da je na mnogim mjestima bilo vinograda. Sada ima vinograda samo oko Višegrada i Novog Pazara. Ipak možda je s obje strane, prema moru i u drugom kraju prema Savi, gdje je velika širina zemlje, kuda`,
 m: 'Saw = Sava · Mör = more' },
34: { t: `
^nismo došli, obrađena. Jer uz put je najgore obrađena, zato što im Turci, putujući tamo i ovamo, uzimaju sve što imaju i ništa za to ne daju. I zalogaj koji nose u ustima trgaju im i otimaju iz usta, kao grabežljivi, razdirući vukovi, psi i lavovi. Zato siromašni ljudi svoje kuće i polja imaju i obrađuju samo u gorama i po planinama.
Nadalje, u cijelom kraljevstvu Bosni svako mora biti spreman za rat, naime svako ima osam, deset ili dvanaest konja u štali, i čim ga pozovu, mora poći, pod prijetnjom gubitka života, imanja i dobra. A oni koji su službenici i od cara imaju službe, plaću ili timar, pa se pokažu neposlušni ili i najmanje budu neposlušni, makar naveli i razlog, njima car uzima službu, plaću ili timar, a to je nekoliko sela koja su im podložna, i daje ih prvome koji se pokazao poslušnim ili koji se pročuo nekim dobrim djelom.

Sada turski car hoće da oni koji su u Bosni imali službe, plaću ili timar idu u Ugarsku i tamo prime timar, a oni koji žele tu ostati da daju danak ili porez kao drugi seljaci. Jer on Bosnu,` },
35: { s: 'E ij', t: `
^otkako misli da ima Ugarsku i Hrvatsku, više ne želi držati kao granicu. Zato službenici koji imaju timar i službe sada u velikom broju idu na dvor caru, da to spriječe.
U Gornjoj Bosni našli smo mnogo crkava, srpskih svećenika, pa i samostana u kojima su srpski i grčki kaluđeri, krstova na grobovima i drugih kršćanskih znakova. Po tome se može naslutiti, kako su nam i oni istinito pokazivali, da su se oni i njihovi kraljevi i gospoda nekada zbog kršćanske vjere viteški branili u velikim bitkama, čija smo bojišta neka i vidjeli, i da ih Turčin nije mogao drugačije osvojiti nego tako što ih je morao ostaviti u njihovoj vjeri.

Ima u toj zemlji još mnogo krajeva kojima i sami Turci odaju slavu da ih dosad nikakvom silom nisu osvojili, osim što su se, kad im je ostavio njihovu vjeru, predali u službu.

Ah, Bože, tog jadnog, bijednog babilonskog ropstva i vječnog služenja! Neka ih Bog milosrdni svojom milošću uskoro izbavi. Među njima ni Turci ne stanuju, jer ih se boje, budući da su ih mnoge potajno pobili.` },
36: { t: `
Ti isti Srbi, koje smo našli u kršćanskom životu, pokazivali su nam mnogo ljubavi, i kad bi neki starac došao, govorio bi mladima: „Gledajte, takvih je gospode u doba naših očeva bilo i u ovoj zemlji.
Ah, Bože, uvijek smo se nadali da ćete nas opet izbaviti, a sada i sami idete da se predate turskom caru. Vidimo da turski car hoće postati gospodar cijelog svijeta. Ipak vas molimo da budete postojani u kršćanskoj vjeri, kao što činimo i mi, koji smo u svakoj nevolji postojani u vjeri.“ Dali su nam mnogo bolju utjehu nego što su i sami mislili.

Ah, neka se sada Bog smiluje što nas prisiljeni, ugnjeteni, napušteni, siromašni kršćani treba da tješe u našoj vjeri! Dao bi Bog da je njihov glas odjeknuo u Rimskom Carstvu, koje treba da bude glava svih kršćana, pa bi se poneko (ko želi biti dobar kršćanin, a djelima to ne pokazuje) morao postidjeti.
U subotu 24. septembra od trgovišta Mitrovice preko Kosova polja do lijepog zidanog mosta i preko njega u veliko trgovište Vučitrn, zatim poljem do zidanog groba jednog turskog cara, koji je upravo tu bio proboden. Skrenuli smo nalijevo u grad Prištinu i tu ostali.`,
 m: 'Ambschfeld, Amselfeld = Kosovo polje · Vutzteruo = Vučitrn · Pristina = Priština' },
37: { s: 'E iij', t: `
Na spomenutom Kosovu polju stoji ozidan grob, kao četverouglasta kula, visok jedan dobar sprat, s okruglim olovnim krovom, lijepo ukrašen. U njemu je sahranjeno tijelo Murata, osmog turskog cara, koji je počeo vladati godine 1422. i vladao je 29 godina. Jer njega je na tom mjestu, u njegovom vojnom šatoru, kada je s vojskom bio krenuo protiv despota, koji je bio knez ili markgrof Srba, jedan stari srpski viteški čovjek po imenu Miloš Kobilović probo bodežom. Ta je povijest opisana u nastavku.

Kada je tada turski car Murat s vojnom silom krenuo protiv spomenutog kneza ili markgrofa na Kosovo polje, i rečeni despot je sa svojom vojskom skupio i krenuo prema caru, s namjerom da se s njim potuče. Kod njega je bio i spomenuti Miloš Kobilović. I premda je taj Kobilović bio veoma glasovit i poznat vitez, koji je na granici svakodnevno činio i izvodio mnoga viteška djela, o kojima se još i sada u Hrvatskoj i u onim krajevima pjevaju mnoge pjesme, ipak je kod svoga gospodara despota s mnogo sumnjičenja bio optužen kao da s`,
 m: 'Murat = na Kosovu je 1389. poginuo Murat I.; Kuripešić ga je zamijenio Muratom II. (1421–1451) · Khabilouitz = Miloš Kobilović, u kasnijoj predaji Obilić · Dispot = despot, tj. knez Lazar' },
38: { t: `
^neprijateljima ima dogovor i tajne veze. U tome mu je, bez sumnje, kako njegova djela dokazuju, učinjena nepravda, iz zavisti, kako se i danas često događa, jer mu se nije dopuštala čast što je tako dugo, sve do starosti, prošao kroz tolike opasnosti. A kako mu je knez zato bio veoma nemilostiv, pa prema njemu nije postupao kao prije, ni po njegovim zaslugama mu ukazivao milost, stari vitez je to dugo trpio.

U to vrijeme knez je u vojnom logoru na večeru zajedno za sto posadio mnoge mlade plemiće i službenike i počastio ih, a starog viteza Kobilovića ostavio da stoji pred stolom. Po tome je stari vitez sasvim jasno razumio nemilost i nepovjerenje koje je njegov gospodar bez njegove krivice gajio prema njemu. Zato se ražalostio, ta ga je nepravda zaboljela, i s velikim je bolom razmišljao kako da časno dokaže svoju nevinost i da se osveti svojim zavidnicima.

I kad je obrok završio, počeo je teškog srca govoriti svome gospodaru, markgrofu, i rekao: „Gospodaru, zar ne znaš kako sam često i mnogo puta u tvojoj službi viteški izlagao život protiv neprijatelja i svoje viteštvo pred drugima dokazao, a ti mene, svoga starog slugu, nakon svega toga ostavljaš da stojim pred stolom,` },
39: { t: `
^a mladima (koji to još nikada nisu vidjeli) iskazuješ ono što sam ja zaslužio, i to na moju veću sramotu. Zato, gospodaru, Bog te čuvao! Sada odlazim i hoću da ti dokažem svoju vjernu službu, da spoznaš da sam časti bio mnogo dostojniji nego oni koje si posadio za svoj sto. Jer učinit ću ono što oni nisu ni pomišljali da učine, i tvom ću ratu dati kraj, premda zbog toga moram ostaviti život.“ S tim je Miloš Kobilović odjahao u logor turskog cara. Kad su to čuli markgrof i njegovi ljudi, pomislili su da je prešao neprijatelju i zato su ga grdili.

A kad su turski car i njegovi ljudi saznali za Kobilovićev dolazak, obradovali su se i mislili da im je došao za dobro, kako je i sam davao da se primijeti. Lijepo su ga primili, jer su ga zbog njegovih čestitih djela dobro poznavali, i prijavili ga caru, a on ga je pustio preda se.
^Tada je zatražio da s carem nasamo razgovara o dobrim stvarima. Car mu je to dopustio i mislio da će mu otkriti nešto što bi mu koristilo da pobijedi markgrofa.
I kad su bili sami, i car mu je pružio nogu na poljubac (kako je tada bio običaj turskih careva), stari vitez je na to rekao: „Kako nedolično ti kršćanin ljubi nogu! Zato ćeš sada primiti svoju nagradu.“` },
40: { t: `
I kad se sagnuo da poljubi nogu, izvukao je bodež iz rukava i odozdo ubo cara u srce, tako da je ovaj s krikom izgubio život. Na to je nastala trka, a vitez je pobjegao do svoga konja i popeo se na njega, ali je tu, još na konju, ubijen.
Uto je glas stigao u vojsku markgrofa Srbije, kako je Kobilović probo cara, ali je zbog toga i sam ubijen. Tek je tada gospodar spoznao svoga vjernog slugu.
A Turci su, izgubivši svoju glavu, udarili u bijeg. Time su markgrof i njegova vojska, zemlja i ljudi toga puta bili oslobođeni od Turaka.

Ah, Kobiloviću! Nije li svako mislio da ćeš se osvetiti svome nemilostivom gospodaru i svojim zavidnicima na njihovu štetu i predati ih u ruke neprijatelja? A ti si se osvetio kršćanski i zlo nagradio dobrim, dao i svoj život za svoje zavidnike, a uz to domovinu iz neprijateljske zemlje oslobodio. Zato si s pravom u spomenu dvojice Rimljana, naime Gaja Mucija Scevole, koji je spalio vlastitu ruku zato što svoj naum u sličnom slučaju nije izvršio, i Marka Kurcija, koji je radi oslobođenja domovine skočio u ponor da umre.`,
 m: 'M. Curcij = Marko Kurcije, junak rimske legende' },
41: { s: 'F', t: `
Od tog vremena nijedan turski car više ne daje da mu se ljubi noga, nego ruka, a dvojica paša onome (kojeg car prima i kome ruku daje na poljubac) drže obje ruke, da niko više ne može učiniti kao što je učinio Kobilović. Sve je to, o Kobiloviću, u tvoj viteški spomen.
U nedjelju 25. septembra od grada Prištine ravnicom Kosova polja, kroz nekoliko sela i na brdo zvano Farma, vidjeli smo Novo Brdo, sišli u dolinu do sela Livoča i tu ostali.
U ponedjeljak 26. septembra od Livoča ravnicom i preko brda Presa, u selo Roboto. Potom na lijepo, dobro obrađeno polje zvano Topolničko polje, pa preko brda Bresa i u selo Katun, gdje smo ostali.
U utorak 27. septembra od Katuna prema Vranju, a to je tvrđava i grad s lijeve strane, preko rijeke Morave došli smo pod velike gore s desne strane, u selo Surdulicu, i tu ostali.
U srijedu 28. septembra od Surdulice odmah preko veoma lijepog, visokog, dugog i velikog brda zvanog Čemernik išli smo oko šest sati i sišli u dolinu, u selo koje s lijeve strane`,
 m: 'Nouowerdu = Novo Brdo · Liuotz = Livoč · Topollnitza = Topolnica · Khatum = Katun · Vraine = Vranje · Morana = Morava · Surdulitza = Surdulica · Czinernick = Čemernik' },
42: { t: `
^puta leži, zvano Strezimirovci, i tu ostali.
U četvrtak 29. septembra, na dan svetog Mihovila, ostali smo cijeli dan u Strezimirovcima.
Nadalje, na početku Kosova polja počinje jedan dio srpske zemlje, koja se pruža ovamo od Dunava.
Ta je zemlja na početku vrlo ravna i jednaka, jer Kosovo polje, dugo oko dvanaest ili četrnaest milja, prema Makedoniji i moru sasvim je ravno. Dobro je naseljena i lijepim velikim selima i obrađena poljima, i gotovo u svakom selu je crkva i u njoj pop, koji po odredbama svetog Pavla obavlja obrede u njihovo određeno vrijeme. Zato on, zajedno sa svojom ženom i djecom, cijelog života od čitave općine ima izdržavanje.
Zemlja Servija, koju mi Nijemci zovemo Surffen, ima vlastiti jezik, koji zovu srpskim, a i to je slavenski jezik. Narod ove zemlje vrlo je bogobojazan i čuva se, gdje god mu je moguće, od zla i grijeha.
Premda zemlja ima i nekoliko velikih brda, ipak u njoj dovoljno rađa mnogo vina i svakojakog žita, i ima vrlo mnogo srebrene rude, tako da turski car od srebra koje ima iz srpske zemlje kuje gotovo sav svoj novac.
U petak 30. septembra od Stre-`,
 m: 'Strasschimirouatz = Strezimirovci · Thonaw = Dunav · „Windisch“ = slavenski; tako su austrijski Nijemci zvali jezik Slovenaca i drugih Slavena' },
43: { s: 'F ij', t: `
^zimirovaca lijepim, dobro obrađenim poljem zvanim Znepolje, preko malog brda, skrenuli smo nalijevo i došli na Grahovo polje, u gradić zvani Breznik. Tu je također mnogo srebrene rude. I tu smo ostali.
U subotu prvog oktobra od Breznika niz Grahovo polje dok nismo došli u dolinu Klisuru. Potom na lijepo dugo Sofijsko polje, kojim smo prošli i kroz grad Sofiju, na gornjem kraju, a najveći dio grada ostavili s lijeve strane. U gradu se također mnogo umiralo. I u selo Slatinu, gdje smo ostali.
U nedjelju drugog oktobra od Slatine Sofijskim poljem jahali smo kroz nekoliko sela, došli u šumicu, zatim u selo Vakarel i tu ostali.
U ponedjeljak trećeg oktobra od Vakarela niz brežuljak došli smo u ravnicu, do turskog gradića Ihtimana, koji smo ostavili s desne strane odmah uz put, i kamenitim putem do sela Klisure. Tu su dva velika zidana kamena vrata. Kroz jedna smo prošli i došli u selo Vetren, gdje smo ostali.

Nadalje, od brda Čemernika do današnjeg konačišta sve je zemlja Bugarska. To je lijepa, ravna, dobro obrađena zemlja, i u njoj je mnogo više ljudi i`,
 m: 'Suepolle = Znepolje · Grachouopolle = Grahovo · Preßnick = Breznik · Clissura = Klisura · Wackanell = Vakarel · Itunian = Ihtiman · kamena vrata: Trajanova kapija ?' },
44: { t: `
^stoke nego u drugima, iz razloga što ne leže na granici i malo se boje neprijatelja.
U njoj ima u izobilju i svakojakih ljudskih potreba. Imaju i vjeru svetog Pavla, kao Srbi, imaju svoje popove i crkve, boje se Boga i najviše se čuvaju od zla, sramote, poroka i grijeha. I nama su ukazali veliku čast s ukrasnim poklonom i lijepo nas držali u svojim kućama. Imaju i slavenski jezik, koji nam je bio nerazumljiviji nego srpski.
Nadalje, da je zemlja Bugarska u kršćansko doba bila u velikoj slobodi, bogatstvu i svakom izobilju, može se naslutiti po tome što žene, muškarci i djeca sve haljine i košulje vezu svilom, nose i o vratu i ušima obješene srebrene, mesingane i olovne prstenčiće, a nose i pletenice koje dosežu do zemlje, i na njima mnogo ukrasa.
U utorak četvrtog oktobra od Vetrena preko brežuljka došli smo u ravnicu, na Rižino polje, do turskog grada Tatar-Pazardžika. Kroz njega smo jahali na jednom kraju, a najveći dio grada ostavili s desne strane.
^Potom niz Plovdivsko polje skrenuli smo s puta nadesno, u selo Govedarovo, i tu ostali.`,
 m: 'Reyffeld = Rižino polje ? · Tatartzigk = Tatar-Pazardžik · Pleydtner feld = Plovdivsko polje' },
45: { s: 'F iij', t: `
U srijedu petog oktobra od Govedarova niz Plovdivsko polje do grada Plovdiva, kroz koji smo jahali preko dugog drvenog mosta, i opet na polje, išli do u noć i došli u trgovište Komus, gdje smo ostali.
Nadalje, pred gradom Plovdivom, prije nego što smo ujahali, Ibrahim-paša ima veoma lijepu zidanu četverouglastu konjušnicu, u kojoj može stajati osam stotina konja.
U četvrtak šestog oktobra od Komusa preko polja, potom preko drugog polja zvanog Koluizeritza, skrenuli smo malo s puta nalijevo, u selo Sironitza, i tu ostali.
U petak sedmog oktobra od Sironitze preko polja do velikog sela Semische, zatim na dugo polje, gdje turski car ima svoje lovište, išli smo oko četiri milje i došli u selo Virni, ali se turski zove Jutbuget, i tu ostali.
U subotu osmog oktobra od Virnija niz gore u dolinu do seoceta Harmanlija i kroz dugu hrastovu šumu do lijepog, dugog, novog zidanog mosta, koji je dao sagraditi Mustafa-beg, moćni paša, i tu ostali.
Nadalje, tih pet upravo spomenutih dana, naime od utorka do današnjeg dana, išli smo kroz`,
 m: 'Plaudni = Plovdiv · Imbriam Wascha = veliki vezir Ibrahim-paša · Komus = Konuš ? · Harmauli = Harmanli · most Mustafa-paše u današnjem Svilengradu, dovršen 1529 · ostala imena kao u originalu' },
46: { t: `
^Romaniju. U njoj su uz put sve kršćani, Srbi i Bugari, koji imaju i drže jednu vjeru. Posvuda su nas vrlo lijepo držali i primali. Prilike ove zemlje Romanije iste su kao u zemlji Bugarskoj, samo što u Romaniji ima više crkava i što s nama nisu znali govoriti slavenski.
U nedjelju devetog oktobra od dugog kamenog mosta, preko kojeg smo i prejahali, preko rijeke Marice, poljem smo jahali oko četiri milje puta i došli u velik, zidom opasan grad zvan Adrianopol, Jedrene, unutra preko vrlo dugog mosta, do karavansaraja, i tu ostali.
U ponedjeljak desetog oktobra ostali smo cijeli dan u Jedrenu.
U utorak jedanaestog oktobra od Jedrena lijepim širokim poljem jahali smo oko četiri milje puta i došli u selo Hafsu, gdje smo prenoćili kod jednog turskog seljaka.
U srijedu dvanaestog oktobra od Hafse opet dugo poljem do trgovišta Babaeski, kroz koje smo projahali, zatim opet poljem išli do u noć, do gradića ili trgovišta Burgaz, i tu ostali.
U četvrtak trinaestog oktobra od Burgaza opet preko polja, prejahali smo dva lijepa zidana mosta, ali smo između ta`,
 m: 'Romania = Rumelija, istočna Trakija · Maritza = Marica · Adrianopel = Jedrene (Edirne) · Haffsa = Havsa · Babaysky = Babaeski · Bergaß = Lüleburgaz' },
47: { k: false, t: `
^dva mosta s lijeve strane došli u trgovište blizu puta, zvano Karıştıran, i potom vrlo dugo jahali do lijepog, dobro izgrađenog trgovišta zvanog Çorlu, i tu ostali.
U petak četrnaestog oktobra od Çorlua opet poljem do turskog sela, potom smo preko brežuljka došli do mora i kraj njega ujahali u trgovište zvano Silivri, i tu ostali.
U subotu petnaestog oktobra od Silivrija išli smo poljem i došli do mora, uz njega dosta dugo jahali, i do trgovišta, prvog Çekmecea. Tu smo prejahali most koji je sagrađen preko rukavca mora, i tu ostali.
U nedjelju šesnaestog oktobra od Çekmecea preko brežuljka i opet u dolinu, do trgovišta zvanog drugi Çekmece, i opet prejahali preko drugog mora.
U ponedjeljak sedamnaestog oktobra od drugog Çekmecea preko malog brežuljka opet u dolinu, pa na malu visinu. Tu nam je u susret došlo oko stotinu dvorjana turskog cara. Oni su nas zatim dopratili u grad Carigrad, i po gradu smo jahali dobar sat dok nismo stigli do našeg konačišta. Tu smo, u Božije ime, neko vrijeme ostali.`,
 m: 'Karistan = Büyükkarıştıran · Czorli = Çorlu · Silibri = Silivri · Czekhmetze = Büyükçekmece i Küçükçekmece' },
48: { slika: '48', opis: 'Drvorez karavansaraja u Carigradu: velika zidana zgrada s dimnjakom, munara, čovjek s turbanom i dječak sa šiljatom kapom', natpisi: [['Karavansaraj', 11.6, 19.2, 0, 3.3]], k: false, m: 'Keruasoria = karavansaraj, konačište poslanstva u Carigradu' },
49: { s: 'G', t: `
I kad smo tog dana došli u svoje konačište u Carigradu, koje zovu karavansaraj, kuću su odmah za nama zatvorili i nijednog čovjeka nisu puštali k nama, osim dvojice uglednih Turaka: jednog starog, krupnog, debelog, zvanog Buchaßdan Hajrudin, i drugog, vrlo dobrog, mladog, uljudnog i časnog, zvanog Ruchen. Oni su nas veoma marljivo i s velikom brigom, po strogoj carevoj naredbi, čuvali, a uz njih i nekoliko slugu, koji su nam sve potrebno i što god smo pristojno zaželjeli, po carevoj odredbi, vrijedno donosili, tako da nam nije nedostajalo ništa osim naše njemačke slobode.
Od kamenog mosta dovde, do Carigrada, i još dalje, grčka je zemlja. Još uvijek ima vrlo mnogo Grka u svim gradovima, trgovištima i selima, i još uvijek vrlo marljivo drže kršćansku vjeru, svoje praznike, crkve, svećenike, odredbe i uredbe. Nose i turske poveze, ali samo plave, i imaju i kosu, da bi ih se razlikovalo od pravih Turaka.
Zaista trpe veliku prisilu i nevolju od Turaka zbog kršćanske vjere, jer su im podvrgnuti velikim, teškim i tvrdim služenjem, svakodnevnim dancima i nepodnošljivim porezima, tako da su to svemogućem, milosrdnom Bogu, kako sam čuo`,
 m: 'Curuassaria = karavansaraj · Heyradin = Hajrudin · Ruchen: ime kao u originalu' },
50: { t: `
^i vidio, često i mnogo uzdišući i gledajući u nebo, jadali i tužno govorili:
„To što toliko moramo trpjeti sve je naša vlastita krivica, što smo došli pod bijesnog i tiranskog psa, Turčina.“ Pitao sam kako i zašto. Na to su mi odgovorili:
„U vrijeme kad je Turčin držao i pod sebe stavio samo okolna kraljevstva, mjesta, zemlje, krajeve i gradove koji leže oko Grčke, mi smo to očito vidjeli i govorili da će tako biti i s našom zemljom, i to javili našoj gospodi i vlastima. Oni su rekli da od toga još ništa neće biti, prije će Turčin osvojiti cijeli svijet nego što će prostranu Grčku staviti pod sebe. I tako smo stvar držali za neznatnu, sve dok nije ne samo prostranu Grčku, i sada dva dijela svijeta, naime Aziju i Afriku, nego i gotovo pola Evrope stavio pod svoju nezasitnu pohlepu i ždrijelo. Zato, o vi plemeniti i pobožni ljudi, ne stavljajte to pod uši i nemojte govoriti: prije nego što Turčin do nas dođe, mora još mnogo osvojiti! Jer to smo i mi govorili, a on nam je, nažalost, došao sasvim blizu. I neka vaša vlast i vi sami među sobom držite dobru slogu, i molite Boga svemogućeg`,
 m: 'U štampi stoji „drey tail der welt, nemlich Asiam vnd Affricam“ (tri dijela), a navedena su dva' },
51: { s: 'G ij', t: `
^da ukine svoj gnjev i da jaram i teret pod kojim smo svojom milošću i milosrđem umanji i olakša. Jer jadno, bijedno kršćanstvo je od vremena kada je krvavi pas, Turčin, počeo vladati pa sve do sada držano u velikoj pogrdi, teškoći i sramoti. Jer kod njih je mnogo časnije i ljepše nekoga nazvati ubicom, lopovom, izdajnikom ili krvnikom kršćana nego kršćaninom.“
U utorak 25. oktobra, otprilike oko dvanaest sati, Ibrahim-paša je, na marljivu i ustrajnu molbu i želju gospode, poslao po gospodu nekoliko uglednih i odličnih Turaka. Oni su se zatim lijepo dotjerali i odjahali k njemu, a ostala je družina sva išla pješice.
A kad smo došli u njegov dvor, s obje strane dvora stajali su mnogi ugledni Turci, odjeveni u zlatne, baršunaste i svilene haljine i od najboljeg sukna svakojakih boja. Pred gospodom su se po svom običaju poklonili glavom, hvatajući se otvorenom desnom rukom za prsa. A i gospoda su njima iskazala dolično poštovanje po našem običaju.
Nakon toga popeli smo se uz stepenice i došli u lijepu palatu. Tu je Ibrahim-paša u svojoj raskoši i sjaju, također`,
 m: 'Imbrian Wascha = Ibrahim-paša Pargali, veliki vezir' },
52: { t: `
^odjeven u neke zlatne haljine, a posvuda po zidu, klupama i podu zastrto je zlatnom svilom i drugim prostirkama, sjedio kao kralj. A ugledni Turci, oni koji od njega imaju službe, i čauši svi su zajedno povikali na turskom: „Bog vam dao dobrodošlicu, plemenita i premoćna gospodo!“
Uto su dvojica Turaka donijela pred pašu svaki po jednu lijepu stolicu, i gospodi je ponuđeno da pred njim sjednu. On ih je tada primio s najvećim počastima i vrlo prijateljski ih oslovio, i tako su zajedno razgovarali oko tri sata. A pošto su s njim vrlo dugo razgovarali, naredio je da im se donese piće. A kad je piće stiglo i sluge im ga pružile, opet su Turci povikali kao i prije: „Bog dao da ti piće bude na dugotrajno zdravlje!“ I svako je iz lijepe zemljane zdjelice popio vrlo slatku, dobru kuhanu vodu.
A kad su se gospoda opraštala od paše, opet su Turci gospodi uzviknuli za sretan rastanak i zdravlje i molili Boga. Potom smo se vratili u naš karavansaraj ili konačište.
U nedjelju 30. oktobra gospoda su opet, na isti način i u istoj mjeri kao i prije, odjahala Ibrahim-paši, a mi svi išli pješice. Kod njega su bila oko četiri sata, a`,
 m: 'Czaulls = čauši, dvorski glasnici · „süß gůts gekochts wasser“ = šerbet' },
53: { s: 'G iij', t: `
^potom smo se u dobrom miru opet vratili kući.
U ponedjeljak 7. novembra, negdje oko 11 sati, turski je car po gospodu poslao mnogo uglednih Turaka i turske gospode. Oni su se zatim u svoje zlatne haljine raskošno i lijepo obukli i odjahali caru, a mi smo išli pješice.
I kad smo došli do crkve Svete Sofije, koja leži s lijeve strane, odmah smo ušli u carevo prostrano dvorište. Tu su sluge turske gospode držale konje na kojima oni jašu na dvor, a bio ih je velik broj. Usred spomenutog dvorišta stajala su dva slona, na kojima su sjedila dvojica koja su njima upravljala.
Kad smo pak došli do drugih vrata, gospoda su morala sjahati s konja i pješice proći preko drugog lijepog dvorišta. U njemu su sve uokolo, na četiri strane dvorišta, stajali dvorjani turskog cara, oko tri hiljade ljudi, kako smo ja i svi mi procijenili, na svakoj strani drugačije odjeveni.
Prvo, oni u bijelim povezima, koje zovu tulbeni, velik broj.
Zatim oni u bijelim šiljatim kapama, koje zovu solaci, a uvijek jašu i idu najbliže caru, također veliko mnoštvo.
Potom oni u zlatnim sarkolama, i njih vrlo mnogo.`,
 m: 'Sant Sophia = Aja Sofija · „weytter hoff“ = prvo dvorište carskog saraja (Topkapi) · Sallaki = solaci' },
54: { k: false, t: `
Naposljetku janjičari s bijelim sarkolama, koje zovu ak-bork, i njih mnogo.
Ali svi ti Turci, svaki u svom redu, a posebno kapetani i ugledni, kojih je mnogo u zlatnim, baršunastim i svilenim haljinama, svi su stajali naprijed. Prema njima su se gospoda poklonila i iskazala im poštovanje, a oni su im uzvratili na isti način.
Također su usred dvorišta stajali deset lavova i dva leoparda, vezani lancima, i strašno urlali. Pokraj njih su gospoda prošla u lijepu odaju do četvorice najviših paša, naime Ibrahima, Kasima, Ajasa i Behadum, i kod njih ostala otprilike jedan sat.`,
 m: 'ackburgk = ak börk, bijela janjičarska kapa · Cassum, Aiatz = Kasim-paša i Ajas-paša · Behadum: ime kao u originalu' },
55: { slika: '55', opis: 'Drvorez prijema kod sultana Sulejmana: dva poslanika kleče i predaju pismo, iza njih stoje tri dvoranina', t: `

Potom su četvorica paša povela gospodu preko dvorišta pred cara Sulejmana, i gospodin Josip prvi, a potom gospodin Nikola poljubili su mu ruku i kod njega bili dobro vrijeme. A ostala je družina ostala vani na jednim vratima.` },
56: { t: `
Potom su se gospoda rastala od cara i opet otišla u konačište, a velik broj i mnoštvo Turaka gospodu je dopratilo i išlo s nama.
U srijedu 9. novembra turski je car gospodi u naše konačište poslao vrlo lijep, raskošan počasni dar.
U nedjelju 13. novembra gospoda su opet odjahala Ibrahim-paši i kod njega ostala oko tri sata, a zatim se vratila u konačište.
U ponedjeljak 14. novembra gospoda su u svojim zlatnim haljinama i odorama, a i mi u onima koje nam je car darovao, otprilike oko osam sati, po starom turskom običaju odjahala pred cara i ušla na isti način kao prije osam dana, samo što je kod slonova stajala lijepa, visoka četveronožna životinja zvana suruoja.
I gospoda su ušla pred četvoricu paša, u prijašnju odaju, a mi smo ostali sprijeda, na drugom mjestu, pod krovom, i sjeli s lijeve strane.
Tu je nakon kratkog vremena u odaju gospode uneseno oko 72 jela, ali je otprilike samo 20 postavljeno pred gospodu.
A nama je stavljeno 35 jela, uvijek po sedam pred dvojicu ili trojicu nas. Tu smo jeli veselo, ali pristojno, ali nam je samo jednom pruženo dobro, ukusno, slatko kuhano piće.`,
 m: 'Suruoya = zürafa, žirafa' },
57: { s: 'H', t: `
Nadalje, četvorica paša, Ibrahim, Kasim, Ajas, Behadun, i oba gospodina jeli su za srebrenim stolom.
Za nižim stolom dva najviša svećenika. Za trećim carev najviši kancelar.
Za četvrtim tri careva komorska savjetnika.
Poslije jela su četvorica paša opet povela gospodu pred cara, u njegovu prvu odaju, gdje su mu opet poljubili ruku i kod njega ostali otprilike pola sata. A potom su opet izašli, sjeli na konje, i svakojaki Turci u bijelim povezima i zlatnim sarkolama, oko hiljadu i još više Turaka, na konjima i pješice, vrlo su nas časno dopratili do našeg konačišta.
Nadalje, tog je dana na dvoru bilo mnogo više Turaka, naime, kako smo procijenili i držali, oko četiri hiljade svakojakih Turaka.
XVI. Decembris finitum in nocte Constantinopoli in carcere meo Augusto.
U četvrtak 22. decembra s velikom smo radošću krenuli iz Carigrada, do drugog Çekmecea, i tu ostali.
U petak 23. decembra od drugog Çekmecea vrlo rano, dobar sat prije dana, preko mosta do prvog Çekmecea. Potom smo kraj mora došli u Silivri i noćili u turskom mesdžidu.
U subotu 24. decembra od Si-`,
 m: 'Latinska rečenica: „16. decembra završeno noću u Carigradu, u mojoj carskoj tamnici“ · „Margetten“ je prevedeno kao more ? · Metzit = mesdžid' },
58: { t: `
^livrija preko pustopoljine došli smo do velikog karavansaraja i sela Harapli, potom noću stigli u Çorlu.

U nedjelju 25. decembra, na sveti dan Božića, ostali smo u Çorluu.
U ponedjeljak 26. decembra vrlo rano od Çorlua preko karavansaraja Karıştıran i u Burgaz, i tu ostali.
U utorak 27. decembra od Burgaza na trgovište Babaeski, potom dosta kasno u karavansaraj u Hafsi, i tu ostali.
U srijedu 28. decembra od Hafse išli smo do Jedrena i tu prenoćili.
U četvrtak 29. decembra, negdje oko podne, od Jedrena do kamenog mosta.
U petak 30. decembra od dugog mosta kroz hrastovu šumu u Harmanli, zatim uz brežuljak u Virni, i tu ostali.
U subotu, posljednjeg decembra, od Virnija preko dugog carskog polja do sela Semische i do Sironitze.

U nedjelju 1. januara od Sironitze vrlo rano preko duge pustopoljine došli smo u Marckt i s našeg prijašnjeg puta nalijevo`,
 m: 'Laffsa = Havsa · Drinopoli = Jedrene · „gen Marckt“: ime trgovišta je u štampi ispalo ? · ovdje počinje 1531. godina' },
59: { s: 'H ij', t: `
^skrenuli, došli u selo Kassumweno i tu ostali kod grčkog naroda.
U ponedjeljak 2. januara od Kassumwena pokraj Plovdiva, koji leži s desne strane, došli smo u selo Patrissu i tu ostali.
U utorak 3. januara od Patrisse išli smo uz rijeku Maricu, prošli nekoliko sela, došli u Belovo i tu ostali.
U srijedu 4. januara od Belova kroz dvije klisure, i potom došli u hrastovu šumu, do toplica zvanih Kostenička banja, i tu ostali.
U četvrtak 5. januara od toplica vrlo rano, preko dugog brda po snijegu, u trgovište Samokov, i tu ostali.
U petak 6. januara ostali smo u Samokovu.

U subotu 7. januara od Samokova do sela zvanog Slatmwerden, gdje su mnoge kršćane na gvozdenim lancima vodili prema nama. Potom u Červen Breg, i tu ostali.
U nedjelju 8. januara od Červenog Brega lošim smo putem preko brda došli do lijepog kamenog mosta, u selo zvano Oßlkosstanitza, i tu ostali.
U ponedjeljak 9. januara od Oßlkossta-`,
 m: 'Belloua = Belovo · Castanitza wana = Kostenec, banja · Samakouo = Samokov · Czeruouobregu = Červen Breg ? · ostala imena kao u originalu' },
60: { t: `
^nitze kroz toplice zvane Kostenička banja preko brda u dolinu, vrlo lošim putem, došli smo do vode koja je tekla s nama, zvane Kriva reka, i u selo Konopnicu, gdje smo ostali tu noć.
U utorak 10. januara od Konopnice došli smo na lijepo polje, do sela uz brežuljak zvanog Stracin, i tu ostali.
U srijedu 11. januara od Stracina prošli smo nekoliko sela, vrlo dugo jahali, došli u Frostheuo, gdje je nekada bila lijepa tvrđava, i tu ostali.
U četvrtak 12. januara od Frostheua preko velikog brda Crna gora, to jest Schwartzperg, došli smo na Moravsko polje, u selo Livoč. Potom u Gornji Ponesch, i tu prenoćili.
U petak 13. januara od Gornjeg Ponescha kroz gore došli smo do grada Prištine i na Kosovo polje, u selo Babin Most, i tu ostali.
U subotu 14. januara od Babinog Mosta preko Kosova polja do trgovišta Vučitrna došli smo u selo Ruderi i tu ostali.
U nedjelju 15. januara od Ruderija vrlo rano preko potoka Ibra, potom do razrušenog samostana, vrlo dugo išli između gora u dolini, preko Rogozne, i noću došli u Novi Pazar, i tu ostali kod naše stare srpske domaćice.`,
 m: 'Constamitza Wanna = Kostenička banja ? · Krina Veka = Kriva reka · Konopnitza = Konopnica · Stratzin = Stracin · Jeruagara = Crna gora · Marana feld = Moravsko polje · Liuatz = Livoč · Babnioß = Babin Most · Ponescha: ime kao u originalu' },
61: { s: 'H iij', t: `
U ponedjeljak 16. januara ostali smo u Novom Pazaru.
U utorak 17. januara od Novog Pazara između brda, a potom na visoko brdo Bresa, u selo Bruntzu, i tu ostali.
U srijedu 18. januara od Bruntze po velikom snijegu do mosta preko potoka Uvca i noću u Skender-pašinu, i tu ostali.
U četvrtak 19. januara od Skender-pašine rano preko brda do sela Kratova, opet preko Banjskog brda, i došli u Priboj, i tu ostali.
U petak 20. januara od Priboja vrlo rano preko vode Uvca, preko dugog i visokog brda zvanog Bijelo, došli smo do tvrđave i samostana Dobruna, u koji smo gotovo svi ušli. Kaluđeri su nas lijepo primili i dali nam da pijemo. Potom smo lošim putem išli u Višegrad i tu ostali.
U subotu 21. januara od Višegrada odmah preko rijeke Drine i preko visokog brda Semeća išli smo cijeli dan, došli u Rogaticu i tu ostali.
U nedjelju 22. januara od Rogatice prema grobu vojvode Pavlovića došli smo u Gračanicu i tu ostali.
U ponedjeljak 23. januara od Gračanice niz brdo Medenik, vrlo lošim, kamenitim`,
 m: 'Vbonatz = Uvac · Crotouo = Kratovo · Wanna perg = Banjsko brdo · Pibroj = Priboj · Bello = Bijelo brdo ? · Dobrin = Dobrun · Ragatiza = Rogatica' },
62: { t: `
^i blatnjavim putem, došli smo u Vrhbosnu, u grad, i tu ostali.
U utorak 24. januara ostali smo u Vrhbosni.
U srijedu 25. januara od Vrhbosne preko polja i rijeke Bosne do sela Rakovice, i tu ostali.
U četvrtak 26. januara od Rakovice do kiselog izvora, niz Lepeničko polje, došli smo u selo na brdu s desne strane, Lusch, i tu ostali.
U petak 27. januara od Luscha prešli smo nekoliko brežuljaka, došli na Lašvansko polje, u selo Grabavo, i tu ostali.
U subotu 28. januara od Grabava smo odmah preko brda Radovana išli vrlo visoko, i do Kastela opet u dolinu, i u selo koje opet leži u gorama s desne strane, Blatzgoy, i tu ostali.
U nedjelju 29. januara od Blatzgoya između gora preko rijeke Vrbasa, odmah na visoko brdo Serun, došli smo u Babin Do i tu ostali.
U ponedjeljak 30. januara od Babinog Dola opet preko visokog brda došli smo preko vode Janja, potom prejahali rijeku Plivu, do tvrđave Sokola, koja leži s desne strane, u selo Severonich, i tu ostali.
U utorak 31. januara od Severonicha preko brda Prisrer, i uz rijeku Sanu`,
 m: 'Rachanitza, Kakanitza = Rakovica ? · Lepnitzapolle = Lepeničko polje · Luschanopolle = Lašvansko polje · Radosceuo = Radovan ? · Brisreu = isto što i Prisrer · Szana = Sana' },
63: { k: false, t: `
^dosta dugo jahali do Ključa, i tu ostali.
U srijedu 1. februara od Ključa preko dvije rijeke Sanice došli smo u Kamengrad i tu ostali.
U četvrtak 2. februara od Kamengrada kroz ovu pustoš došli smo, u Božije ime, u Krupu, i tu ostali.
U petak 3. februara od Krupe preko gora došli smo u Novigrad i tu ostali.
U subotu 4. februara od Novigrada na dvije Kladuše i do tvrđave Klokoč, i tu ostali.
U nedjelju 5. februara od Klokoča do tvrđave Budački, preko rijeke Korane, opet do tvrđave Blagaj, i dali se prevesti preko rijeke Mrežnice, došli u selo Duga Resa i tu ostali.
U ponedjeljak 6. februara vrlo rano, još prije dana, u Novigrad, preko Dobre, i niz gore u Ribnik, potom preko rijeke Kupe u Metliku, i tu ostali.
U utorak 7. februara ostali smo u Metlici.
U srijedu 8. februara od Metlike do tvrđave Semič, gdje su nas Semičani vrlo časno držali. Potom na toplice i kroz pustoš došli u Žužemberk i tu ostali.
U četvrtak 9. februara od Žužemberka opet preko Krke u Šmarje, potom s radošću u Ljubljanu. Bogu hvala.`,
 m: 'Clutz = Ključ na Sani: poslanstvo je ovdje noćilo i u povratku, 31. januara 1531 · „Clutz wasser“ kod Metlike = Kupa · Budauku = Budački · Caraua = Korana · Dalgeres = Duga Resa · Semenitz = Semič' },
64: { prazna: true, k: false },
};
