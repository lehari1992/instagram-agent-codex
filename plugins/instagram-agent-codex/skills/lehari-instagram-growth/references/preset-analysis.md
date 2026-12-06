# LeHari · 56 motion preseta

Ovo je mapa svih 56 efekata iz referentnog kataloga. Svaki red opisuje šta gledalac treba da primijeti, kako LeHari to postiže i kada efekat razjašnjava priču. Imena u kodu služe za pronalaženje poznatog efekta. Kompozicije, animacija i grafika su napravljene za LeHari. Referenca je vezana za izdanje repozitorijuma `0d0b3aa`. [Javni katalog](https://github.com/Vibha-Ramprakash/claude-video-effects/tree/0d0b3aae07cfcd2c87802cbb73f98bac673ef0ff) · [Licenca izvora](https://github.com/Vibha-Ramprakash/claude-video-effects/blob/main/LICENSE)

## Kako izabrati efekat

Efekat treba da radi jedan posao u datom momentu. Za pitanje na početku pomaže naslov ili blagi punch-in. Za dokaz je korisniji stvarni kadar, upoređivanje ili broj uz podatke. Za redosljed koraka bolje služe čeklista, odbrojavanje i proceduralna animacija. Konfete, munjeviti pokreti i jaki rezovi imaju smisla kad priča stvarno stigne do kulminacije. Kod razgovora dužine dva minuta dovoljno je da efekti obilježe ključna mjesta, a ostalo mogu nositi glas, kadar i titlovi.

Geometrija lica govori gdje je glava i pomaže kadriranju. Maska osobe govori koji pikseli pripadaju osobi i omogućava da grafika zaista ide iza nje. LeHari ima oboje u lokalnoj obradi. Ako maska izostane, grafika se sklanja iz zone osobe kad god je moguće. Široki kadar sa više osoba, mutan pokret, nestanak lica i zaklon rukom mogu tražiti ručnu provjeru. Grafike mogu biti preko cijelog kadra, u gornjoj, donjoj, lijevoj ili desnoj polovini, ili u sopstvenom pravougaoniku.

## 01–14 · Fokus, dokaz i reakcija

| # | Preset | Šta radi i zašto | Kada koristiti i šta provjeriti |
| --- | --- | --- | --- |
| 1 | `noise` | Niz kartica se nagomilava u dubini i pokazuje prezasićenost ili obim. | 2–3 s uz konkretan niz primjera. Daj stvarne naslovnice ako priča tvrdi njihov broj ili porijeklo. |
| 2 | `lineup` | Kartice se razmiču u niz koji oku daje jasan smjer čitanja. | 2–4 s uz nekoliko opcija. Dvije do četiri čitljive stavke rade bolje od sitnog zida teksta. |
| 3 | `locked-on` | Praćenje lica pomjera kadar i drži grafičko označavanje oko subjekta. | 1–3 s kad treba privući pogled na osobu. Provjeri prelaz ako lice izađe iz kadra. |
| 4 | `orbit` | Pločice kruže različitom veličinom i dubinom. Maska propušta dio putanje iza osobe. | 2–4 s za portfolio ili nekoliko komada dokaza. Priloži svoje prikaze ako njih želiš pokazati. |
| 5 | `lean-in` | Kratak udar u kadar, pa kontrolisano opuštanje. | 0,5–1,3 s na konkretnoj riječi. Čuvaj rezervu oko glave da crop ostane ugodan. |
| 6 | `backdrop-word` | Velika riječ ulazi u ravninu pozadine, a osoba ostaje ispred uz masku. | 1–3 riječi za glavnu tezu. Jak kontrast treba da ostane i iza kose i na svijetlom zidu. |
| 7 | `spotlight` | Zatamnjuje okolinu i ostavlja meki fokus oko glave. | 1,5–3 s pri važnoj ili intimnoj rečenici. Za kadar sa više lica provjeri koje je praćeno. |
| 8 | `the-bill` | Uska kartica izlazi kao odštampana potvrda i otkriva stavke u ritmu čitanja. | 3–5 s za pravila, djelove ponude ili narudžbu. Daj kratke stavke i potvrđene iznose. |
| 9 | `moody` | Gradacija mijenja atmosferu kroz sjene, kontrast i temperaturu boje. | Na promjeni tona. Provjeri kožu, crne detalje i čitljivost titlova. |
| 10 | `swipe` | Pokretni rub razdvaja dva stanja u istom kadru. | 2–4 s uz prije i poslije. Priloži stvarni drugi kadar za poređenje, po mogućnosti u istom kadriranju. |
| 11 | `todo` | Lista pored subjekta dodaje potvrde po redosljedu. | Za nekoliko koraka iz izgovora. Tajmiraj potvrde da ne odaju rješenje prije nego što ga kažeš. |
| 12 | `comment-box` | Tekst se upisuje u originalnu karticu za odgovor, pa dobija završni signal. | 2–4 s za konkretno pitanje ili CTA. Koristi odobren tekst i ukloni korisničko ime ako je privatno. |
| 13 | `tap` | Dugme prelazi iz početnog u aktivno stanje uz vizuelni klik. | 1–2 s za jednu radnju. Za stvarnu konverziju jasno reci šta gledalac treba da uradi. |
| 14 | `pause-point` | Zaustavlja sliku iz početka intervala i vodi oko strelicom ka detalju. | 0,6–1,5 s kad je detalj teško uhvatiti u pokretu. Originalni zvuk ide kroz vizuelni zastoj. |

## 15–28 · Prelazi i kadriranje priče

| # | Preset | Šta radi i zašto | Kada koristiti i šta provjeriti |
| --- | --- | --- | --- |
| 15 | `uninstall` | Razlomljeni signal i grafika napretka najavljuju uklanjanje ili prekid stare navike. | Kratak rez na riječ „ugasi“, „obriši“ ili „prestani“. Izbjegni više takvih bljeskova zaredom. |
| 16 | `reel-frame` | Izvorni kadar se smanjuje u ručno dizajniranu karticu, dok okvir postaje dio priče. | Za citiranje prethodnog klipa ili prebacivanje konteksta. Provjeri da kartica ostane dovoljno velika na telefonu. |
| 17 | `shortcut-rain` | Oznake prečica padaju u slojevima; uz masku ostaju djelimično iza osobe. | Za priču o alatima ili prečicama. Unešene oznake treba da odgovaraju onome što demonstriraš. |
| 18 | `reject-stamp` | Pečat dolazi brzo i smiruje se poslije udara. | Izolovan „ne“ ili razbijanje mita. Označi ideju, a ne osobu. |
| 19 | `countdown-flip` | Pločica mijenja broj u vidljivoj sekvenci i priprema gledaoce za rezultat. | Prije otkrivanja ili poređenja. Svaki broj priprema otkrivanje, zato pokaži rezultat odmah poslije. |
| 20 | `rabbit-hole` | Opadajući okviri i promjena perspektive daju osjećaj uvlačenja u temu. | Kratko pri ulasku u složen detalj. Izbjegni efekat na svakom prelazu ako se gubi prostorni osjećaj. |
| 21 | `cover-star` | Tipografija i grafički rub pretvaraju kadar u uredničku naslovnicu. | Za serijal, portret ili naslov teme. Koristi vlastiti naziv i fotografiju koja ostavlja prostor za naslov. |
| 22 | `scribble` | Linija se postepeno crta i usmjerava pažnju na dio kadra. | Za tehnički detalj ili aktivan primjer. Smjesti crtež pored teksta koji već objašnjava taj detalj. |
| 23 | `glass-widgets` | Prozirne kartice ulaze oko govornika i dodaju male komade konteksta. | Za proces koji je lakše shvatiti kroz dvije ili tri informacije. Zadrži rubove čitljive na svijetloj pozadini. |
| 24 | `red-collage` | Jednobojni kadar, kontrastna riječ iza osobe i kratki tekstovi stvaraju naglašeni rez. | Za kontratezu ili glavnu izjavu. Izaberi riječ koja ima smisla i bez dodatnih oznaka. |
| 25 | `split-headline` | Uvodna kartica otvara jedan dio ekrana dok se govornik rekadrira u drugi. | Kada treba istovremeno pročitati naslov i zadržati kontakt s licem. Primijeni na cijeli kadar za predvidljiv split. |
| 26 | `pastel-word` | Mekša paleta i velika riječ daju blagi uvod; generička kartica pokazuje promjenu stanja. | Za mirniji ton ili najavu profila. Provjeri kontrast kad je izvorni kadar već blijed. |
| 27 | `check-pills` | Primjeri i kratke grafičke potvrde izlažu ideje u odvojenim slojevima. | Kad treba potvrditi više kratkih tačaka. Upotreba dodatnih kadrova ima smisla kad predstavljaju te tačke. |
| 28 | `timeline` | Trake i klizni pokazivač vizuelno objašnjavaju redosljed montaže. | Za prikaz procesa rada. Ako prikazuješ stvarne faze, koristi njihove nazive i realan poredak. |

## 29–42 · Dokazi, raspored i stil

| # | Preset | Šta radi i zašto | Kada koristiti i šta provjeriti |
| --- | --- | --- | --- |
| 29 | `headline-box` | Pomiče kadar bliže govorniku i dodaje kratak, čist naslov. | Prva rečenica ili reset pažnje na polovini videa. Dovoljno je nekoliko riječi. |
| 30 | `profile-wall` | Mreža vizuelnih kartica se popunjava i po potrebi pokazuje unešenu metriku. | Za pregled rada ili objava. Za rezultate unesi stvarne podatke i svoje naslovnice. |
| 31 | `tier-list` | Redovi rangiranja ulaze zajedno, pa se izabrana stavka ugura na mjesto. | Za poređenje uz vidljiv kriterijum. Jedan odabir po sekvenci ostaje čitljiv. |
| 32 | `broll-split` | Govornik ostaje vidljiv dok primjer ide u odvojen panel sa kratkom oznakom. | Za proizvod, račun, ekran ili kadar iz fabrike. Priloži primjer sa odgovarajućim početnim offsetom. |
| 33 | `phone-fan` | Više portretnih kartica otvara se kao lepeza uz rotaciju i dubinu. | Za pregled nekoliko videa ili radova. Nema potrebe za mnogo kartica ako je cilj čitati njihov tekst. |
| 34 | `dot-reveal` | Kadar polazi od sažetih uzoraka u tačkama prije punog prikaza slike. | Prije otkrivanja proizvoda ili transformacije. Promjena mora završiti dovoljno rano da se vidi pun kadar. |
| 35 | `headline-wall` | Naslovi postaju vizuelni dokaz u pozadini, ključna informacija ide naprijed. | Za nekoliko izvora ili poređenja. Citiraj stvarne naslove i unesi broj samo kad postoji potvrda. |
| 36 | `checklist` | Čista lista koraka ostaje ispod područja lica i završava se potvrđenim stavkama. | Za uputstvo koje gledalac može sačuvati. Koristi kraće glagole i mali broj tačaka. |
| 37 | `liquid-glass-graph` | Kartica otkriva seriju, a broj se mijenja ka unesenoj vrijednosti. | Za rast, rezultat ili poređenje. Serija može i da pada, pa grafik treba da prati podatke. |
| 38 | `carousel-spin` | Pločice mijenjaju veličinu i položaj kroz orbitiranje u prividnoj dubini. | Za seriju kadrova koju gledalac prepoznaje vizuelno. Ako treba pročitati detalje, zadrži fokus na aktivnoj kartici. |
| 39 | `match-cut` | Mijenja referentne vizuale na istoj osi dok naslov ili pozicija ostaje stabilna. | Na izgovorenu riječ ili uporediv oblik. Poravnaj osnovne kadrove prije montaže. |
| 40 | `apple-toggles` | Nezavisno dizajnirani prekidači redom pokazuju uključena i isključena stanja. | Za odluke, provjere i konfiguraciju. Oznake treba da imaju jasno značenje i u statičnom kadru. |
| 41 | `led-sign` | Osvijetljena slova se pale u prostoru koji simulira natpis. | Za riječ kojoj želiš dati akcenat ili za naziv serijala. Na svijetloj pozadini smanji sjaj ili izaberi tamniji kadar. |
| 42 | `slow-push` | Postepeno povećava pažnju na govornika uz meke rubove kadra. | Za emotivni ili važan zaključak. Pusti da traje dvije do četiri sekunde i provjeri prirodan izgled lica. |

## 43–56 · Kontrola ritma, teksta i podataka

| # | Preset | Šta radi i zašto | Kada koristiti i šta provjeriti |
| --- | --- | --- | --- |
| 43 | `over-the-shoulder-zoom` | Približava kadar jednoj strani, pokaže grafiku, pa prebaci naglasak na drugu. | Za dvije povezane tačke. Grafikon traži stvarnu seriju, a lica i rubovi moraju ostati čisti u oba kadra. |
| 44 | `messages` | Kratke poruke ulaze jedna po jedna u prepoznatljivom, originalnom rasporedu razgovora. | Za prikaz razmjene ili pitanja kupaca. Koristi odobrene isječke i anonimne oznake gdje treba. |
| 45 | `place-in-grid` | Živi kadar se umanji u sredinu mreže, dok se okolne kartice pojavljuju uz ritam. | Za pregled serijala ili portfolija. Brojeve prikaži samo kad pripadaju stvarnim stavkama. |
| 46 | `tape-label` | Traka ulazi, lagano se smiri i ističe kratku izjavu u kadru. | Za jednu rečenicu koja nosi priču. Provjeri da ne pokrije lice ili već postavljene titlove. |
| 47 | `select-resize` | Okvir selekcije i ručica vizuelno uvećavaju vrijednost ili riječ. | Kad želiš da publika zapamti jednu stvar. Broj treba da bude provjeren i vidljiv prije povećanja. |
| 48 | `wave-trim` | Prikazuje amplitudu stvarnog zvuka i vizuelno sklapa tiše djelove. | Za demonstraciju editovanja glasa. Za stvarno uklanjanje pauza prvo poslušaj snimak i upotrijebi timeline. |
| 49 | `huge-strike` | Velika serifna riječ dobija dijagonalni potez i prelazi u vizuelno označenu ideju za odbacivanje. | Za jedan konkretan mit ili lošu naviku, između dvije govorne cjeline. |
| 50 | `crayon-write` | Potez simulira rukom pisanu oznaku; crta i podvlačenje se otkrivaju u pokretu. | Za bilješku, ironični komentar ili kratku ličnu lekciju. Duga riječ može postati sitna. |
| 51 | `fan-build` | Poklopci se izbacuju redom i sastavljaju slojevitu lepezu. | Za otkrivanje dijelova rada ili proizvoda. Koristi stvarne vizuale ako najavljuješ konkretne radove. |
| 52 | `fire-word` | Riječ dobija udar pri ulasku i lokalni topli bljesak. | Za kratku kulminaciju. Koristi rijetko da intenzitet ima efekta. |
| 53 | `knockout-text` | Oblik slova odsijeca površinu bloka i otvara dio originalnog kadra kroz tekst. | Za dvije povezane riječi ili preokret. Jasan kontrast pozadine je važniji od dužine teksta. |
| 54 | `logo-pop` | Odobrene oznake iskaču u karticama i lagano se okreću oko subjekta. | Za partnere, kredite ili alatke. Ime na kartici radi i kad nemaš pravo na grafički logo. |
| 55 | `confetti-slam` | Kratak udar riječi pokreće efemerno rasipanje čestica. | Na rezultat ili kraj serije. Potvrda rezultata treba da bude jasna i bez konfeta. |
| 56 | `speed-ramp` | Kombinuje ubrzani pokret kadra i višestepeno ubrzavanje reprodukcije, uz sačuvanu visinu glasa. | Za kratku fizičku radnju ili prelaz. Čuvaj važne izgovorene riječi i ponovo poravnaj titlove poslije promjene tempa. |

Tačne komande, tipove ulaza i primjere vidi u [vodiču za render](presets-56.md). Pojedini efekti traže duže od dvije sekunde da se prirodno čitaju. Kratki video pregled služi za navigaciju kroz svih 56 izgleda.
