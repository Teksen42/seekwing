# Et ekstra kig, før et fund bliver meldt

Målt 2026-12-27 og 28. Alt er simuleret. Tallene er fra modellen `trained-both`, undtagen i afsnittet om rækkefølgen. Dronen bruger nu `trained-varied` med grænsen 0,28 (`traenet-model.md`), og turene med de nyere modeller står i `ture-over-skoven.md`. Når søgningen er forbi, flyver dronen tilbage til hvert fund, går fra 40 ned i 25 m og ser på det igen fra alle sider. Først derefter bliver det meldt som et menneske eller afvist.

![De seks fund fra turen over skov 2039, først fra søgningen og så fra det ekstra kig](../billeder/ekstra-kig.jpg)

*Turen over skov 2039, den der var tættest på at gå galt. Øverst: det bedste billede fra søgningen, 40 m oppe, og hvor sikker modellen var i det. Nederst: det klareste billede fra 25 m, og hvor sikker modellen var i gennemsnit hele vejen rundt. Personen er yderst til højre og næsten skjult fra 40 m. `python3 vision/closer.py --show ~/drone-data/runs/2026-12-27_234030-forest-search-2039 docs/billeder/ekstra-kig.jpg`*

## Resultatet

30 nye skove, seed 2030-2059, 300 træer pr. hektar, én tur i hver med den trænede model. De to rækker er fra de samme ture: fundene, da ruten var fløjet, og dem, der var tilbage efter det ekstra kig.

| | Fundene fra søgningen | Efter det ekstra kig |
|---|---|---|
| Fundet | 30 af 30 (89-100 %) | 30 af 30 (89-100 %) |
| Falske alarmer, i alt | 100 | 0 |
| Falske alarmer pr. tur | 3,33 | 0 |
| Fejl, median | 0,12 m | 0,09 m |
| Fejl, største | 0,35 m | 0,32 m |
| Tid til personen er meldt, median | 316 s | 613 s |

`python3 vision/evaluate.py --read docs/resultater/ture/ekstra-kig.jsonl`

Alle 30 ture landede, ingen blev forstyrret eller fløjet om, og alle 130 fund blev set igen. Turene varede 764 s i luften (median, 665-899). De 30 ture fra før uden ekstra kig, over andre skove, varede 612 s. Det koster altså omkring 2½ minut, og cirka et halvt minut mere for hvert fund. Den laveste højde var 24,8 m.

**Hvor tæt var det?** Den mindst sikre person fik 0,31 i gennemsnit (skov 2039, en hvid jakke i skygge med blade over fra flere sider), og den næste 0,41. Det højeste af de 100 andre fund fik 0,11. Grænsen er 0,2. I øveskovene var den laveste person 0,45, så afstanden til grænsen var mindre på de rigtige ture, end vi havde ventet. Vi har set på billederne af de otte mest usikre personer og de otte stærkeste af de andre: de otte var personer, og de andre var orange buske bag blade og grene.

**Hele runden var nødvendig.** Den første regel, vi havde, afgjorde et fund efter lidt mere end én side af firkanten (`DECISIONS.md` nr. 77). Regnet om fra de gemte billeder ville den have afvist 2 af de 30 personer: skov 2031 (0,09 fra den ene side, 0,41 hele vejen rundt) og skov 2039 (0,02 mod 0,31). Den samme omregning gav det samme svar som i luften for alle 130 fund.

`python3 vision/sides.py --limit 0.2 --read docs/resultater/ekstra-kig/sider.jsonl`

**Hvad 0 betyder.** Med 100 falske alarmer og 30 personer kan det rigtige tal i skove som disse være op til 4 % falske alarmer, der slipper igennem, og op til 11 % personer, der bliver afvist (95 % usikkerhed).

De 11 % gælder personer som disse. Søgningen var mere end 0,85 sikker på alle undtagen én, og det var netop den i skov 2039. Turene siger altså lidt om personer, der næsten ikke kan ses. De 4 % regner med, at alarmerne ikke hænger sammen, men de kommer fra 30 ture, og mange af dem er den samme slags orange busk.

**Søgningens egen række er ikke helt det samme som en tur uden ekstra kig.** En tur uden kigger videre på vejen hjem og får cirka 0,3 falske alarmer mere af det (9 af 119 på de 30 gamle ture).

## Hvordan reglen er valgt

I 100 øveskove (seed 0-99) er de steder, modellen pegede på, fotograferet igen fra ni steder rundt om, 25 m oppe. Der var 97 personer over søgningens grænse, og de fik alle mindst 0,45 i gennemsnit. De 7 falske alarmer over grænsen fik højst 0,07. Tre svagere fund lå også ved en person, men under søgningens grænse, så de ville ikke være blevet meldt. Ét af dem fik 0,48. De to andre lå 2,7 m fra personen og fik 0,02 og 0,01, og dér har modellen nok set noget andet. Et fund, der er lagt så forkert på jorden, ville altså blive afvist. På de 30 ture var den største fejl 0,35 m. Tager man også de svagere fund med på den anden side, er der 65 steder uden en person, og de fik højst 0,11. Grænsen blev derfor sat til 0,2, før de 30 ture blev fløjet.

`python3 vision/closer.py --threshold 0.6543 --read docs/resultater/ekstra-kig/oeveskove.jsonl`

Kun 7 falske alarmer er lidt at bygge på. At alle 7 blev afvist, passer også med, at op til 35 % af dem ville slippe igennem.

- **25 m**, fordi de højeste træer i vores skov er 20 m, og dronen ikke kan se dem. Fra 32 og 40 m skiller tallene dårligere: den laveste person fik 0,28 og 0,19 (de første 49 skove).
- **Hele runden**: et fund bliver afgjort, når dronen er mere end 12 m væk, og kun hvis det er set i mindst 30 billeder. Siden de 60 ture skal dronen også have været ved alle fire hjørner (`DECISIONS.md` nr. 89).
- **Et fund, der ikke får sin runde, bliver stående.** Kun et klart nej tager det væk, og det bliver ikke slettet: jordstationen viser det blegt.

## Hvilket fund først?

På turene ovenfor fløj dronen altid til det nærmeste fund. Nu flyver den først til det, søgningen var mest sikker på, og så til det næste (`DECISIONS.md` nr. 86). Den kigger stadig på dem alle.

En tur kan kun prøve én rækkefølge, så begge er regnet ud fra, hvor fundene lå. Tiden for ét fund mere er målt på de gamle ture: 21,1 s og 0,267 s for hver meter hen til det. Valget er truffet på de 30 gamle ture, og de 30 nye (seed 2060-2089, med ting i skoven) er prøven:

| | Nærmeste først | Mest sikre først |
|---|---|---|
| Gamle ture: personen er det første sted | 8 af 30 | 29 af 30 |
| Gamle ture: tid til svaret ved personen, gennemsnit og længste | 100 og 244 s | 59 og 106 s |
| Gamle ture: hele det ekstra kig, gennemsnit og længste | 221 og 345 s | 260 og 438 s |
| Nye ture: personen er det første sted | 7 af 30 | 28 af 30 |
| Nye ture: tid til svaret ved personen, gennemsnit og længste | 107 og 229 s | 65 og 211 s |
| Nye ture: hele det ekstra kig, gennemsnit og længste | 244 og 345 s | 299 og 464 s |

`python3 vision/order.py docs/resultater/ekstra-kig/fund.jsonl docs/resultater/ekstra-kig/fund-ting.jsonl`. På alle 60 ture fløj dronen den rækkefølge, programmet regner ud for "nærmeste først", og svaret ved personen kom i virkeligheden 4 s senere end regnet, i gennemsnit.

Personen bliver altså set på cirka 40 s før, og turen bliver cirka 40-55 s længere. Det er det værd, når nogen venter på hjælp. På de to nye ture, hvor personen ikke var det første sted, kommer svaret senere end før: efter 211 s i stedet for 43 i skov 2072, hvor personen er nummer 4 af 6, og efter 81 i stedet for 59 i skov 2088. Derfor kigger dronen på alle fund og stopper ikke ved det første ja.

**På de 30 nyeste ture med den færdige drone** (seed 2510-2539) var personen det første sted hver gang, og svaret kom efter 63 s i gennemsnit og højst 83. Med det nærmeste først var det blevet 99 s i gennemsnit og højst 246 (regnet). `python3 vision/order.py docs/resultater/ekstra-kig/fund.jsonl docs/resultater/ekstra-kig/fund-varieret.jsonl`

**Før det var det fløjet fem gange**: øveskov 11 og 12 og skov 2064, og efter en rettelse (`DECISIONS.md` nr. 89) skov 11 og 2085. Alle fem landede, og personen blev set på først hver gang. Svaret kom efter 36-71 s. Det viser, at det virker i luften, men ikke hvor meget det giver. Man kan heller ikke sammenligne med den gamle tur over den samme skov, for søgningen finder ikke de samme steder hver gang: skov 2064 gav 6 fund den ene gang og 2 den anden.

`python3 vision/evaluate.py --read docs/resultater/ekstra-kig/mest-sikre-foerst.jsonl`

## Hvad det ikke kan

**Med denne model kender det ikke et menneske fra en rygsæk.** Det er den samme model, der kigger. I øveskovene holdt den fast i 9 af 9 bunker, 9 af 9 rygsække og 6 af 7 presenninger, også fra 25 m (`python3 vision/closer.py --threshold 0.6543 --read docs/resultater/ekstra-kig/oeveskove-rucksack.jsonl`, i 10 skove, med `-heap` og `-tarpaulin` for de andre; programmet kalder tingen "person"). Det ekstra kig fjerner skovens egne ting, buske, grene og trætoppe, der ligner i et enkelt billede (`traenet-model.md`). Med `trained-things` slap 6 af 120 ting igennem på 30 ture, de fleste af dem blå, og med `trained-varied`, som er i dronen nu, ingen af 120 (`ture-over-skoven.md`).

**Det er den samme model begge gange.** Tager den fejl af noget fra alle sider, tager den også fejl i det ekstra kig. Skovene er nye, men figuren, tøjet, træerne og solen er de samme, som den er trænet på, og der var præcis én person i hver.

**Et nej betyder ikke, at der er tomt.** I nogle af de afviste fund dækker bladene næsten hele stedet fra 25 m. En person, der ligger helt skjult dér, ville også få et nej.

**To fund tæt på hinanden forstyrrer hinandens gennemsnit.** Billeder af et sted, der er taget på vej rundt om naboen, tæller med, og de er alle fra den samme side. Vi har set op til cirka 65 af dem oven i de 80. En person, der lå lige over grænsen, kunne komme under den på den måde. Det er ikke set på turene.

**Dronen måler nu selv træernes højde.** På turene på denne side var den altid 25 m oppe, for de højeste træer i skoven er 20 m. Nu måler den træerne ved hvert fund, før den går ned ([kapitel 20](../koden/20-traeernes-hoejde.md)).

**To nødløsninger er ikke prøvet i luften:** at dronen lader være, hvis den allerede er på vej ned, og at den bliver sendt hjem, hvis den nye rute ikke går i gang. Et batteri, der løber tør, og en forbindelse, der ryger under det ekstra kig, er prøvet på fire ture, og dronen kom hjem på dem alle ([her](../koden/09-naar-noget-gaar-galt.md)).
