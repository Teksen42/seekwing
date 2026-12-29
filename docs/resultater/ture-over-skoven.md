# Hele ture over skoven

Dronen letter, søger 200 × 200 m skov med 300 træer pr. hektar igennem, melder det, den finder, og lander. Alt er simuleret. Den kender kun kameraets billeder og sin egen position. Øverst står den færdige drone: den trænede model leder, og hvert fund får et ekstra kig fra 25 m. Under den står turene med den første detektor, RX, som modellen afløste.

En person er fundet, når et fund ligger højst 3 m væk. Går personen, er det 3 m fra, hvor de var, da billedet blev taget.

## Den færdige drone

Målt 2026-12-29 med modellen `trained-varied`, grænsen 0,61 i søgningen og 0,28 i det ekstra kig. Modellen er ikke trænet på nogen af skovene, og ingen grænse er sat efter dem.

| Ture | Antal | Landet | Fundet (95 % usikkerhed) | Fejl, median | Fejl, største | Falske alarmer pr. tur | Tid til fund, median |
|---|---|---|---|---|---|---|---|
| personen ligger ned (seed 2510-2539) | 30 | 30 | 30 af 30 (89-100 %) | 0,09 m | 0,16 m | 0,00 | 592 s |
| rygsækken ligger lige ved siden af personen (seed 2540-2549) | 10 | 10 | 10 af 10 (72-100 %) | 0,04 m | 0,26 m | 0,00 | 600 s |
| personen står op (seed 2561-2570) | 10 | 10 | 10 af 10 (72-100 %) | 0,15 m | 0,29 m | 0,20 | 593 s |
| personen går (seed 2551-2560) | 10 | 10 | 9 af 10 (60-98 %) | 0,29 m | 0,54 m | 0,10 | 607 s |
| vind, 8 m/s med pust (seed 2000-2009) | 10 | 10 | 10 af 10 (72-100 %) | 0,06 m | 0,19 m | 0,00 | 599 s |
| svagt lys, en fjerdedel (de samme ti skove) | 10 | 10 | 10 af 10 (72-100 %) | 0,08 m | 0,30 m | 0,00 | 593 s |
| tre personer (de samme ti skove) | 10 | 10 | 30 af 30 (89-100 %) | 0,07 m | 0,14 m | 0,00 | 631 s |

Tyve ture er fløjet, lige før reglen for gående blev ændret (`DECISIONS.md` nr. 120), i ti andre skove:

| Ture | Antal | Landet | Fundet (95 % usikkerhed) | Fejl, median | Fejl, største | Falske alarmer pr. tur | Tid til fund, median |
|---|---|---|---|---|---|---|---|
| personen står op (seed 2501-2509 og 2550) | 10 | 10 | 10 af 10 (72-100 %) | 0,11 m | 0,17 m | 0,10 | 590 s |
| personen går (de samme ti skove) | 10 | 10 | 9 af 10 (60-98 %) | 0,21 m | 0,71 m | 0,10 | 601 s |

`python3 vision/evaluate.py --read docs/resultater/ture/{ting-ny,ved-siden,staaende-ny,gaaende-ny,vind-model,svagt-lys-model,tre-personer-model,staaende,gaaende}.jsonl`, rækkerne "efter det ekstra kig". Hvilke skove der skulle flyves, og hvad der skulle tælle, var skrevet ned før (`DECISIONS.md` nr. 116, 117 og 119-121). Alle 110 ture er fløjet, før dronen begyndte at måle træerne ved hvert fund (nr. 129), så den så fundene igen fra 25 m hver gang.

I skov 2501-2570 ligger der også en rygsæk, to til fire affaldssække, en klapstol og et telt. De skove var helt nye. Skov 2000-2009 er fløjet før med den første detektor (længere nede), så dér kan man se, hvad der er blevet bedre.

### 30 skove, hvor nogen har glemt noget

| | Fundene fra søgningen | Efter det ekstra kig |
|---|---|---|
| Personer fundet | 30 af 30 | 30 af 30 |
| Ting taget for et menneske, af 120 | 40 | 0 |
| heraf rygsæk, sække, klapstol, telt (30 af hver) | 18, 6, 9, 7 | 0, 0, 0, 0 |
| Andre falske alarmer (buske, grene, sten) | 55 | 0 |
| Fejl, median og største | 0,10 og 0,30 m | 0,09 og 0,16 m |
| Tid til personen er meldt, median | 234 s | 592 s |

Personen var det eneste, dronen meldte, på alle 30 ture. De varede 797 s i luften (median, 667-939), alle landede i første forsøg, og ingen blev forstyrret.

**Personen var det første sted, den fløj hen til, på alle 30 ture.** Svaret kom 63 s efter, at søgningen var slut (gennemsnit, 37-83 s). `python3 vision/order.py docs/resultater/ekstra-kig/fund.jsonl docs/resultater/ekstra-kig/fund-varieret.jsonl`

**Der er luft til begge sider.** Den mindst sikre person fik 0,42 i det ekstra kig, og den mest sikre ting 0,26. Grænsen er 0,28. Alle blå ting blev afvist, 11 af dem, som søgningen pegede på. Det var dem, der snød modellen før.

![Tre fund fra skov 2520, øverst fra søgningen og nederst fra det ekstra kig](../billeder/kig-igen.jpg)

*Skov 2520, alle tre fund. Øverst det bedste billede fra 40 m, nederst det klareste fra 25 m, alle gjort lige meget lysere. Fra 40 m er personen et par røde pletter mellem bladene. Den i midten er en rygsæk. `python3 vision/closer.py --show <turens mappe> docs/billeder/kig-igen.jpg`*

### Personen ved siden af sin rygsæk

Rygsækken lå 1,6-2,4 m fra personen. Søgningen pegede også på rygsækken i 6 af de 10 skove. Bagefter var personen det eneste, dronen meldte, på alle 10 ture, og stedet var 4 cm forkert (median).

![Fem fund fra skov 2540, øverst fra søgningen og nederst fra det ekstra kig](../billeder/rygsaek.jpg)

*Skov 2540, alle fem fund. Øverst det bedste billede fra 40 m, nederst det klareste fra 25 m, alle gjort lige meget lysere. De to første er personen og rygsækken ved siden af. `python3 vision/closer.py --show <turens mappe> docs/billeder/rygsaek.jpg`*

Den mindst sikre person fik 0,42 i det ekstra kig, og den mest sikre ting 0,22. Grænsen på 0,28 ligger altså imellem dem med luft til begge sider.

### Vind, svagt lys og tre savnede

Alle 50 personer blev fundet, og dronen meldte intet andet. Den første detektor fandt 24 af de samme 50: 5 af 10 i vind, 5 af 10 i svagt lys og 14 af 30, når der var tre.

Søgningen pegede også på 77 steder, hvor der ikke var nogen, og det ekstra kig afviste dem alle. Der er langt imellem: den mindst sikre person fik 0,34, den mest sikre af de 77 fik 0,09, og grænsen er 0,28. På alle 30 ture fløj dronen til personerne først. Alle landede i første forsøg, efter 661-900 s i luften.

### Når personen står eller går

**Den, der står,** blev fundet på alle 20 ture. Oppefra er det kun et hoved og to skuldre.

**Den, der går,** er væk, når dronen kommer tilbage. Derfor skal dronen kende dem på, at rammerne i søgningen flytter sig i gangfart (`docs/koden/18-naar-personen-gaar.md`). Søgningen fandt alle 20. 18 af dem blev også kendt som gående og meldt. Meldingen siger, hvor de sidst var, hvilken vej de gik, og hvor hurtigt. Den første melding om hver af dem kom, da dronen var tilbage ved stedet: 121-558 s, efter at de var set dér, med 320 og 384 s som medianer i de to hold af ti ture. Den samme person blev meldt flere gange, for hver 2 m er et nyt sted: 4,1 og 5,2 gange i snit. De to andre var kun i billedet et øjeblik:

- I skov 2505 havde ét billede en sikker ramme om personen, og der skal være fire på en linje. Efter den tur blev reglen ændret, så en gående også kan kendes på svagere rammer (`DECISIONS.md` nr. 120), og de ti nye skove er fløjet med den.
- I skov 2552 gik personen langs kanten af billedet. Der var fire rammer, men de lå inden for ét sekund, og der skal være mindst halvandet. Kortere må det ikke være, for så kan to ting, der ligger stille, se ud som en, der går.

I begge skove fik personen et fund i søgningen, men da dronen kom igen, var stedet tomt.

**Ingen blev taget for at gå, uden at de gjorde det,** på nogen af de 90 ture, hvor personen lå eller stod. De 80 er med reglen, som den er nu.

**De fem falske alarmer på de 110 ture var alle en rygsæk:** en hvid i skov 2504 på begge ture (0,35 og 0,47 i det ekstra kig), en brun i skov 2552 (0,60), en blå i skov 2564 (0,38) og en rød i skov 2565 (0,31). En ny model, der kender en rygsæk fra et menneske, er på vej (`DECISIONS.md` nr. 125). 351 andre blev afvist, og der var ingen fra buske, grene eller sten.

**Søgningen peger på flere tomme steder, end øveskovene lovede:** 231 på de 110 ture, altså 2,1 pr. tur mod de 0,7, grænsen blev valgt efter (`DECISIONS.md` nr. 119). Det koster flyvetid og ikke falske alarmer, for det ekstra kig afviste dem alle.

Otte ture tæller ikke med, fordi computeren var for langsom imens (skov 2501 og 2567 to gange, 2502, 2540, 2552 og 2562). De står i de rå resultater og er fløjet igen. I skov 2540, 2552, 2562 og 2567 gik det på samme måde hver gang. En tur mere over skov 2540 er stoppet undervejs for at skifte til reglen i nr. 120. Skov 2500 skulle også have været med. Den første tur dér havde grænsen 0,41 og fik 38 fund, så den blev stoppet, grænsen blev hævet til 0,61, og skov 2550 kom i stedet (nr. 119).

## Turene med modellerne før

De to rækker her er fløjet med de to modeller, `trained-varied` afløste. Skovene var også nye for dem.

| Ture | Antal | Landet | Fundet (95 % usikkerhed) | Fejl, median | Fejl, største | Falske alarmer pr. tur | Tid til fund, median |
|---|---|---|---|---|---|---|---|
| én person (seed 2030-2059) | 30 | 30 | 30 af 30 (89-100 %) | 0,09 m | 0,32 m | 0,00 | 613 s |
| én person og fire glemte ting (seed 2060-2089) | 30 | 30 | 30 af 30 (89-100 %) | 0,09 m | 0,45 m | 0,20 | 620 s |

`python3 vision/evaluate.py --read docs/resultater/ture/ekstra-kig.jsonl docs/resultater/ture/ting.jsonl`, rækkerne "efter det ekstra kig". Den første række er fløjet med modellen `trained-both` og den anden med `trained-things`. Hvad det ekstra kig gør ved hvert fund, står i `ekstra-kig.md`, og hvordan modellen er trænet, i `traenet-model.md`.

### De første 30 skove, hvor nogen havde glemt noget

Målt 2026-12-28, seed 2060-2089. I hver skov ligger der én person og fire ting: en rygsæk, tre affaldssække, en klapstol og et telt, spredt tilfældigt og i jakkernes farver. Dronen flyver med den nye model (`trained-things`, grænse 0,5229) og med det ekstra kig (grænse 0,1). Model, grænser og skove lå fast, før den første tur (`DECISIONS.md` nr. 81).

| | Fundene fra søgningen | Efter det ekstra kig |
|---|---|---|
| Personer fundet | 30 af 30 (89-100 %) | 30 af 30 (89-100 %) |
| Ting taget for et menneske, af 120 | 19 | 6 |
| heraf rygsæk, sække, klapstol, telt (30 af hver) | 8, 6, 4, 1 | 1, 3, 2, 0 |
| heraf blå, af 12 | 8 | 5 |
| heraf alle andre farver, af 108 | 11 | 1 |
| Andre falske alarmer (buske, grene, sten) | 110 | 0 |
| Fejl, median og største | 0,18 og 0,80 m | 0,09 og 0,45 m |
| Tid til personen er meldt, median | 309 s | 620 s |

`python3 vision/evaluate.py --read docs/resultater/ture/ting.jsonl`. Hvad der lå ved hvert fund, står i `docs/resultater/ekstra-kig/fund-ting.jsonl` (`thing`). Hvor mange der lå af hver farve, er talt i turenes `truth.json`.

Alle 30 ture landede i første forsøg, og ingen blev forstyrret. De varede 802 s i luften (median, 678-897). På 25 af dem var personen det eneste, dronen meldte til sidst.

**Blå snyder den stadig.** 5 af de 6 ting, dronen holdt fast i, var blå, og den sidste var en brun rygsæk. Det er det samme som i prøven uden drone (`traenet-model.md`). På billederne er de seks kun små blå pletter mellem blade, også rygsækken, for den havde et blåt liggeunderlag. En mulig grund er figurens tøj: hver fjerde har mørkeblå bukser på, og ingen busk, sten eller træ er blå (`TROUSERS` i `vision/simple_forest.py`). Personen i skov 2089 ses også kun som en blå plet, for bukserne stikker ud under et træ. Det er et gæt efter at have set på billederne, og det er ikke prøvet.

**Det var tæt på.** De 6 kunne lige så godt have været 3 eller 8. Tre af dem fik 0,12, og to ting, der blev afvist, fik 0,09 og 0,10. I øveskov 11 blev den samme rygsæk beholdt på den ene tur (0,105) og afvist på den næste (0,06). Den mindst sikre person fik 0,20 i det ekstra kig (skov 2089, hvid jakke), og den mest sikre ting fik 0,19. En grænse på 0,2 ville have skilt dem helt ad på netop disse ture, men det ved vi først nu. Grænsen er sat i øveskovene, hvor en person kun fik 0,19, og er ikke ændret bagefter.

**Et enkelt fund fik svar for tidligt.** Fund 5 i skov 2085 blev afgjort på 30 billeder fra én side, mens dronen fløj rundt om naboen (`docs/forsoeg.md`). Det var ikke en person. Bedømt igen med alle billederne er svaret det samme, 0,01.

**Tingene lå mindst 12 m fra personen.** Turene med rygsækken lige ved siden af står øverst.

## Den første detektor, RX, og modellen uden det ekstra kig

Målt 2026-12-27. Metoden er A, og RX giver tallene med grænsen 65,5 fra øveskovene i fase 6 (`DECISIONS.md` nr. 62). I rækken med den trænede model er RX skiftet ud med den, og grænsen er 0,6543, også fra øveskove. Intet er stillet på til disse ture.

| Ture | Antal | Landet | Fundet (95 % usikkerhed) | Fejl, median | Fejl, største | Falske alarmer pr. tur | Tid til fund, median |
|---|---|---|---|---|---|---|---|
| ingen problemer (30 skove) | 30 | 30 | 16 af 30 (36-70 %) | 0,26 m | 0,54 m | 6,53 | 147 s |
| de samme 30 skove, den trænede model | 30 | 30 | 30 af 30 (89-100 %) | 0,15 m | 0,63 m | 3,97 | 236 s |
| vind | 10 | 10 | 5 af 10 (24-76 %) | 0,44 m | 0,54 m | 7,10 | 239 s |
| svagt lys | 10 | 10 | 5 af 10 (24-76 %) | 0,23 m | 0,34 m | 3,70 | 315 s |
| to personer | 10 | 10 | 9 af 20 (26-66 %) | 0,26 m | 0,36 m | 5,60 | 262 s |
| tre personer | 10 | 10 | 14 af 30 (30-64 %) | 0,28 m | 0,37 m | 6,00 | 288 s |
| lavt batteri | 5 | 5 | 2 af 5 (12-77 %) | 0,32 m | 0,37 m | 4,40 | 220 s |
| mistet forbindelse | 5 | 5 | 1 af 5 (4-62 %) | 0,25 m | 0,25 m | 3,40 | 124 s |

I alt 110 ture, og alle landede. Skov for skov, fundet af personer i skoven med RX (med modellen er det 1/1 i alle 30):

| Seed | Første jakke | ingen | vind | svagt lys | to personer | tre personer | lavt batteri | mistet forbindelse |
|---|---|---|---|---|---|---|---|---|
| 2000 | gul | 1/1 | 1/1 | 1/1 | 2/2 | 2/3 | 1/1 | 0/1 |
| 2001 | hvid | 1/1 | 1/1 | 1/1 | 2/2 | 2/3 | 1/1 | 1/1 |
| 2002 | grøn | 0/1 | 0/1 | 0/1 | 0/2 | 1/3 | 0/1 | 0/1 |
| 2003 | sort | 0/1 | 0/1 | 0/1 | 0/2 | 1/3 | 0/1 | 0/1 |
| 2004 | brun | 0/1 | 0/1 | 0/1 | 1/2 | 1/3 | 0/1 | 0/1 |
| 2005 | grøn | 0/1 | 0/1 | 0/1 | 0/2 | 1/3 |  |  |
| 2006 | rød | 1/1 | 1/1 | 1/1 | 1/2 | 2/3 |  |  |
| 2007 | blå | 1/1 | 1/1 | 1/1 | 2/2 | 2/3 |  |  |
| 2008 | hvid | 1/1 | 1/1 | 1/1 | 1/2 | 2/3 |  |  |
| 2009 | brun | 0/1 | 0/1 | 0/1 | 0/2 | 0/3 |  |  |

En række er en slags ture. Skov 2000-2009 går igen i alle rækker, så to rækker kan sammenlignes skov for skov, og de fem med lavt batteri og mistet forbindelse er skov 2000-2004.

`python3 vision/evaluate.py --read docs/resultater/ture/*.jsonl` (den skriver også rækken `aaben-mark`, turene over den åbne mark fra fase 4)

**Tolv ture med RX tæller ikke med.** Der er fløjet 92 ture for at få de 80, og en 93. blev halvfærdig, da computeren gik ned. De tolv står i filerne, mærket som forstyrrede. Ni af dem gjorde ikke, før en uafhængig læser spurgte. I ti af dem kom simulatoren mere end 20 % bagud, i én stod den helt stille i 4,8 sekunder, og i én, skov 2002 i vind, faldt grafikkortet ud midt i turen (`docs/forsoeg.md`). Tre af dem landede ikke: den i vind og to med lavt batteri, hvor programmet mistede forbindelsen, da simulatoren gik i stå. Alle tolv er fløjet igen, og hver gang en forstyrret tur nåede at melde noget, var det den samme person, der blev fundet eller overset, som på den nye tur.

De første 28 af de 30 ture uden problemer er fløjet med 4 gange virkelig tid, resten med 3 (`DECISIONS.md` nr. 63).

### Passer det med målingen uden drone?

Ja. Med det flyttede kamera fandt A 43 % ved 300 træer (34-53 %, 100 skove) med 1,6 falske alarmer pr. hektar. På de 30 hele ture er det 16 af 30, altså 53 % (36-70 %), også med 1,6 falske alarmer pr. hektar (196 på 30 ture). De to usikkerheder dækker hinanden. En tur dækker 4 hektar, og derfor er der så mange alarmer pr. tur.

### Ét problem ad gangen

**Vind.** 8 m/s på tværs af banerne, med pust. Den samme person bliver fundet i de samme fem skove, men fejlen stiger fra 0,23 til 0,44 m (medianen af de fem fund). Dronen hælder 6,5 grader for at blive på linjen (median, højst 24,8, mod 2,8 og 20,1 uden vind), og fra 40 m bliver én grad for lidt eller for meget til 0,7 m på jorden. Hvor præcist hældningen er målt i pustene, har vi ikke undersøgt.

**Svagt lys.** Igen de samme fem. De falske alarmer falder fra 6,0 til 3,7 pr. tur, men det er to ting på én gang: i de samme ti skove går buskene fra 48 til 9 og stenene fra 12 til 28. For buskene kan kameraets støj være grunden. RX sammenligner farverne i et billede med hinanden, så et billede, der bare er mørkere, giver næsten det samme svar. Men støjen er lige stor i svagt lys, og så fylder den mere. Gør man 24 billeder af falske buske mørkere, falder deres tal fra 67 til 64, og med støjen lagt til igen til 41, altså under grænsen på 65,5. Men den samme regning giver også et fald for sten (66 til 54, målt på 12), og de blev flere. Støjen er altså højst en del af forklaringen (`python3 vision/light.py dim`; en fjerdedel af lyset gør i gennemsnit en pixel 0,41 gange så lys, målt på turene over skov 2006). De mørke jakker bliver ikke lettere at finde.

**To og tre personer.** Den første person er den samme som i de andre rækker, og den anden og tredje kommer oveni. At der er flere, forstyrrer ikke: den første bliver fundet i de samme fem skove i alle tre rækker, og hvor to eller tre har klare jakker og kan ses, får hver sit fund. Tallene følger tøjet, 9 af 20 og 14 af 30.

Her så vi de to eneste oversete med en klar jakke: den tredje person i skov 2000 og 2001, begge i hvidt. Vi har set på billederne af dem. De ligger i skyggen under træerne, og så er en hvid jakke grå: de lyseste dele måler 127 og 114 ud af 255 mod 189 for to hvide jakker, der blev fundet i sollys (`python3 vision/light.py jackets`). Jakken i skov 2000 er næsten helt synlig og bliver alligevel ikke fundet. Den i skov 2001 er også halvt dækket af blade. De når højst 48 og 43, og grænsen er 65,5.

**Lavt batteri.** Batteriet er tomt efter 10 minutter, og ved 30 % flyver dronen selv hjem. Den nåede 13 af 17 steder på ruten og landede på alle fem ture, der tæller. Den fandt de samme to af fem som på en hel tur, for de lå i den del, den nåede.

**Mistet forbindelse.** Vores program holder op med at svare efter 250 sekunder. 30 sekunder senere flyver dronen hjem. Den nåede 9 af 17 steder, landede alle fem gange og fandt én af fem. Den gule i skov 2000 lå længere fremme på ruten.

### De samme 30 skove med den trænede model

Modellen er RF-DETR Nano, trænet på rigtige fotos og på 300 andre simulerede skove (`traenet-model.md`). Ruten, reglerne for et fund og skovene er de samme som i rækken uden problemer.

| | RX | Den trænede model |
|---|---|---|
| Fundet | 16 af 30 | 30 af 30 |
| heraf rød, gul, hvid eller blå jakke | 16 af 16 | 16 af 16 |
| heraf grøn, brun, sort eller grå jakke | 0 af 14 | 14 af 14 |
| Falske alarmer pr. tur | 6,53 | 3,97 |
| Fejl, median | 0,26 m | 0,15 m |

**Det er ikke en ny prøve af modellen.** Vi havde allerede prøvet den på billederne fra RX-turene over netop disse 30 skove: 30 af 30, 0,14 m og 3,83 falske alarmer pr. tur (`docs/resultater/model/flights.jsonl`). Intet blev ændret efter det, men vi vidste, hvad vi kunne vente. Turene viser noget andet: at den kan følge med i luften, mens simulatoren bruger det samme grafikkort, og at hele turen fra start til landing virker med den.

**30 af 30 betyder ikke, at den kender et menneske.** Lægger man en rygsæk dér, hvor personen lå, melder den også et menneske i 91 af 100 skove (`traenet-model.md`). I disse 30 skove var der ingen rygsække. Modellen er trænet om siden, og turene med ting i skoven står øverst.

**Den følger med.** Simulatoren kører 3 gange virkelig tid, så der kommer 12 billeder i sekundet. Et fund var klar 0,1 sekund efter det billede, der afgjorde det (median af 149 fund, højst 0,2). Vi har kun skrevet det ned for fundene og ikke for hvert billede.

**Fejlen er mindre.** Det passer med, at modellen peger på midten af det, den ser af kroppen, mens RX peger på jakken. Det er ikke undersøgt nærmere. Den største fejl på 0,63 m er skov 2027, hvor personen lå lige ved kanten af billedet, og kun overkroppen kom med. Dronen så hele personen to gange senere på ruten, men et fund bliver låst, når stedet er ude af billedet første gang, og bliver ikke rettet.

**Over halvdelen af de falske alarmer er stadig buske:** 63 af 119, mod 154 af 196 med RX. Sten er næsten væk, 4 mod 41, og 7 er væltede stammer mod 1. Nyt er de sidste 45. De ligger, hvor der ikke står noget på jorden, og på billederne er de fleste spidse trætoppe og bare stammer og grene, der stikker ud som arme og ben.

**Én tur tæller ikke med.** Disken løb fuld midt i skov 2020 (`docs/forsoeg.md`). Turen er mærket i hånden, for reglen ser ikke på disken, og skoven er fløjet igen (`DECISIONS.md` nr. 72). Følger man reglen, som den er skrevet, tæller den afbrudte tur som en fejl, og så er det 29 af 30. Alle andre kom igennem i første forsøg. Reglen blev gjort strengere mellem tur 20 og 21; målt med den nye er ingen af de 30 forstyrret.

**Det gælder kun den her slags skov.** Modellen er trænet med den samme figur og de samme træer. På en figur, den aldrig har set, fandt den 98 af 100, men den figur er lavet af de samme glatte former, og på en anden skovbund med lavere sol gav den omkring fem gange så mange falske alarmer. Hvor godt den klarer en rigtig skov, er ikke målt.

`python3 vision/evaluate.py --read docs/resultater/ture/skov.jsonl docs/resultater/ture/skov-model.jsonl`

### Hvis dronen tager mere fejl af sin position

Simulatorens satellitmodtager er kun 2 cm forkert. Derfor er de 30 ture søgt igennem igen med de samme billeder og en dårligere tro på, hvor dronen var:

| Dronen tror | Fundet | Fejl, median | Falske alarmer pr. tur |
|---|---|---|---|
| det rigtige sted | 16 af 30 | 0,27 m | 6,30 |
| det, den troede på turen | 16 af 30 | 0,26 m | 6,53 |
| GPS-fejl, 1,7 m hver vej, driver langsomt | 14 af 30 | 1,25 m | 7,43 |
| kompasset 5 grader forkert | 16 af 30 | 1,46 m | 7,33 |
| begge dele | 14 af 30 | 1,31 m | 8,23 |

`python3 vision/again.py --out FIL <mapperne fra de 30 ture>`, og linjerne ligger i `docs/resultater/skov-daarligere-position.jsonl`. Række to giver præcis det samme som turene selv, og det er kontrollen af, at søgningen bagefter er den samme som i luften.

Med GPS-fejl bliver de samme 16 personer set, men tre af dem bliver meldt mere end 3 m forkert og tæller som overset. Det passer med regningen: er fejlen 1,7 m hver vej, er den over 3 m i 21 % af tilfældene. Den fjortende er held: i skov 2025 blev en falsk alarm flyttet hen til personen. De ægte er altså 13, og de tre andre blev meldt 3,6, 3,7 og 4,1 m forkert. De 1,7 m er fra databladet for en almindelig modtager. Hvor hurtigt fejlen driver, er vores eget gæt.

### Billederne

Hver falsk alarm på de 30 ture er klippet ud og set på, og stederne er sammenlignet med facit: 154 var buske, 41 sten og 1 en træstamme. Det er de samme gulbrune buske og grå sten som i fase 6.

### Tøjet afgør det

| Jakke | Fundet på de 30 ture | Og den anden og tredje person i skov 2000-2009 |
|---|---|---|
| rød, gul, hvid eller blå | 16 af 16 | 9 af 11 |
| grøn, brun, sort eller grå | 0 af 14 | 0 af 9 |

Forskellen er stor og ikke en smal sag om grænsen. RX giver højst 54 til en person i en mørk eller grøn jakke og mindst 126 til en i en lys, og grænsen er 65,5. (Målt på alle 30 ture inden for 1 m af personen.) "53 % fundet" siger altså mest, hvor mange der fik en jakke i en klar farve: i listen er det fire af otte.

De oversete, vi har set på, ligger tit helt frit: en grå (skov 2020) og to grønne (2002 og 2025) er lette at se for et menneske. Metoden spørger ikke, om noget ligner et menneske. Den spørger, om en farve er sjælden i billedet, og grøn er den mest almindelige farve i en skov. **Turene viser derfor, at hele kæden virker, men ikke at dronen finder folk, der er skjult.** Det måler fase 6, hvor vi ved, hvor meget af personen man kan se.

På de 30 ture er personen altid det fund, der har højest tal. Alle 16 ville også være fundet med en grænse på 120, og så var der kun 4 falske alarmer på de 30 ture. Det ved vi først bagefter, og derfor er grænsen ikke ændret. Den er sat på øveskovene til højst én falsk alarm pr. hektar. Her blev det 1,6. På de andre rækker er det ikke så klart: 5 af de 28 fund i svagt lys og med to og tre personer ligger under 120 (det laveste på 81), og tre af dem er lavere end en falsk alarm på den samme tur.

## Hvad tallene ikke siger

- Fejlen i meter er dronens eget bud på sin position plus finderens. I simulatoren er satellitmodtageren kun 2 cm forkert og bliver ikke forsinket. En almindelig modtager er 1-2 m forkert.
- Halvdelen af fejlen er vores måde at måle på: facit er midten af kroppen, og jakken ligger 0,28 m derfra. Målt til jakken er medianen 0,12 m.
- Tid til fund gælder kun dem, der blev fundet, og afhænger mest af, hvor på ruten personen ligger. Den tid, computeren bruger på at regne, er ikke med.
- Med ti ture i en række kan man kun se et sammenbrud. Mod 16 af 30 skal en række på ti ende på 0, 1 eller 10 fundne, før forskellen er sikker.
- Vinden skubber til dronen, men træerne står stille.
- Svagt lys er det samme billede med en fjerdedel af lyset. Et rigtigt kamera ville vælge længere lukketid og give uskarpe billeder.
- Turene med RX er slut, når ruten er fløjet. Ingen kigger på fundene igen.

## Kør det igen

```
scripts/evaluate --world forest --density 300 --seeds 2060-2089 --faster 3 --detector trained --look-again --left --out FIL
scripts/evaluate --world forest --density 300 --seeds 2000-2029 --faster 3 --out FIL
scripts/evaluate --world forest --density 300 --seeds 2000-2029 --faster 3 --detector trained --out FIL
scripts/evaluate --world forest --density 300 --seeds 2000-2009 --faster 3 --problem wind --out FIL
```

De andre rækker er `--problem "dim light"`, `--persons 2`, `--persons 3`, og med `--seeds 2000-2004` er det `--problem "low battery"` og `--problem "lost connection"`. En tur, der blev forstyrret, fordi computeren havde travlt, bliver fløjet om. Hvornår det gælder, står i `vision/measure.py`.
