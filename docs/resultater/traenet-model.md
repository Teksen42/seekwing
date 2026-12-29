# A, B og C med en trænet model

Målt 2026-12-27. Den samme sammenligning som i `skoven-i-simulatoren.md`, men i stedet for RX er det en model, der er trænet i at finde mennesker (RF-DETR Nano), som kigger. Skovene, billederne og reglerne er de samme.

## Kort svar

- **En model, der har set simulerede skove, finder næsten alle i nye simulerede skove: 96-98 % ved 300 og 400 træer pr. hektar.** RX fandt 43 og 39 %. Også grøn, brun og sort jakke bliver fundet.
- **C er stadig sidst.** Med de to bedste modeller er A og B lige gode, og C er 21-22 procentpoint efter. At lægge billederne oven på hinanden først hjælper altså heller ikke en model.
- **Det gode tal gælder kun simulatoren.** Den model, der kun har set rigtige fotos af folk, finder 12-16 % i de simulerede skove. Den, der kun har set simulerede, er på rigtige fotos ikke bedre end den, vi begyndte med, når der kun må være få falske alarmer. En model lærer den verden, den har set.
- **En figur, den aldrig har set, finder den lige så tit (98 %).** Men på en ny skovbund med anderledes sol giver den omkring fem gange så mange falske alarmer.
- **Begge slags billeder er bedst begge steder:** 96-98 % i de simulerede skove og 93 % af personerne på rigtige fotos med én falsk alarm for hver ti billeder.

## Modellerne

| Navn | Trænet på | Billeder | Stoppet efter |
|---|---|---|---|
| `ordinary` | almindelige fotos (COCO), som den kommer | | |
| `trained-real` | også SARD: skuespillere set fra en drone, i alt undtagen stenbruddet | 1.859 | 9 runder, bedst efter 5 |
| `trained-simulated` | også simulerede skove, seed 300-599 med 0 til 600 træer pr. hektar | 2.349 | 9 runder, bedst efter 5 |
| `trained-both` | også begge dele | 4.208 | 9 runder, bedst efter 5 |
| `trained-things` | også begge dele og 300 nye skove med ting i stedet for en person, seed 600-899 | 5.693 | 9 runder, bedst efter 5 |
| `trained-upright` | også det hele og personer, der står, sidder eller går, i skov 300-599 | 7.207 | 7 runder, bedst efter 3 |
| `trained-varied` | også det hele og mennesker og tasker, hvor ikke to er ens, set fra 40 og 25 m | 12.460 | 8 runder, bedst efter 4 |

Hver træning tog 12-30 minutter på et RTX 3070, og den sidste 58. `trained-varied` sidder i dronen nu. Efter hver runde bliver modellen prøvet på billeder, den ikke har set, og den bedste bliver gemt. Træningen stopper, når fire runder i træk ikke er bedre.

## I de simulerede skove

| Kigger med | Træer pr. hektar | A | B | C | Falske alarmer pr. hektar (A / B / C) |
|---|---|---|---|---|---|
| RX | 300 | 43 % (34-53) | 35 % (26-45) | 29 % (21-39) | 1,6 / 1,1 / 1,2 |
| RX | 400 | 39 % (30-49) | 33 % (25-43) | 23 % (16-32) | 1,5 / 1,4 / 1,5 |
| `ordinary` | 300 | 60 % (50-69) | 45 % (36-55) | 26 % (18-35) | 1,5 / 1,2 / 0,7 |
| `ordinary` | 400 | 51 % (41-61) | 33 % (25-43) | 16 % (10-24) | 1,6 / 1,2 / 0,9 |
| `trained-real` | 300 | 12 % (7-20) | 12 % (7-20) | 19 % (13-28) | 0,7 / 1,2 / 1,4 |
| `trained-real` | 400 | 16 % (10-24) | 9 % (5-16) | 10 % (6-17) | 0,4 / 1,2 / 0,3 |
| `trained-simulated` | 300 | 98 % (93-99) | 98 % (93-99) | 81 % (72-87) | 1,9 / 2,4 / 0,9 |
| `trained-simulated` | 400 | 97 % (92-99) | 96 % (90-98) | 69 % (59-77) | 1,2 / 2,6 / 0,9 |
| `trained-both` | 300 | 98 % (93-99) | 98 % (93-99) | 82 % (73-88) | 1,1 / 1,8 / 1,2 |
| `trained-both` | 400 | 96 % (90-98) | 96 % (90-98) | 70 % (60-78) | 0,9 / 1,8 / 1,1 |

100 skove i hver række (seed 1000-1099), målt én gang, `python3 vision/table.py docs/resultater/model/tuning/NAVN.jsonl docs/resultater/model/final/NAVN.jsonl`.

Gennemsnittet af 300 og 400 træer, i procentpoint, med grænserne sat på ny i hver trækning:

| Kigger med | B minus A | C minus A | C minus B |
|---|---|---|---|
| RX | −7 (−14 til −1) | −15 (−23 til −7) | −8 (−13 til −3) |
| `ordinary` | −16 (−26 til −9) | −34 (−44 til −24) | −18 (−27 til −7) |
| `trained-real` | −4 (−14 til +7) | +1 (−9 til +11) | +4 (−2 til +11) |
| `trained-simulated` | −1 (−2 til 0) | −22 (−31 til −15) | −22 (−30 til −15) |
| `trained-both` | 0 (−2 til 0) | −21 (−29 til −14) | −21 (−29 til −13) |

`trained-real` finder så få, at de tre ikke kan skilles ad. Den er meget sikker på en busk: dens grænse må sættes ved 0,9, og over den er der næsten ingen personer.

Grænserne er sat på 100 øveskove (seed 0-99) og ikke 200 som for RX, for målingen tager 6 sekunder pr. skov. Med de samme 100 øveskove finder RX det samme som før: 43 og 40 % for A, 35 og 33 % for B, 29 og 23 % for C.

## Tøjet

Andel fundet med A ved 300 og 400 træer tilsammen:

| Jakke | Skove | RX | `ordinary` | `trained-both` |
|---|---|---|---|---|
| blå | 36 | 97 % | 81 % | 100 % |
| rød | 14 | 100 % | 64 % | 100 % |
| gul | 22 | 100 % | 64 % | 100 % |
| hvid | 18 | 56 % | 56 % | 100 % |
| grå | 18 | 11 % | 61 % | 100 % |
| grøn | 40 | 0 % | 55 % | 92 % |
| brun | 24 | 0 % | 33 % | 96 % |
| sort | 28 | 0 % | 29 % | 93 % |

RX leder efter en sjælden farve. Modellen ser også på formen, og så er farven ikke længere afgørende. Hvor lidt der skal til, før en form ligner et menneske for den, står under rygsækken længere nede.

## På rigtige mennesker

263 billeder fra stenbruddet i SARD med 548 personer, som ingen af modellerne er trænet på. Her er ingen skov, og der er kun ét billede ad gangen, så A, B og C kan ikke prøves. Tallet er, hvor mange personer modellen finder, når den i gennemsnit må give så mange falske alarmer pr. billede:

| Model | 0,1 | 0,5 | 1,0 |
|---|---|---|---|
| `ordinary` | 82 % | 85 % | 87 % |
| `trained-real` | 90 % | 95 % | 96 % |
| `trained-simulated` | 79 % | 87 % | 90 % |
| `trained-both` | 93 % | 97 % | 98 % |

Tallene er fra `vision/model_on_real.py`. Både rigtige og simulerede billeder hjælper, men de rigtige hjælper mest. `trained-both` er mindst lige så god som `trained-real`, så de simulerede billeder tog ikke noget fra den.

## Er det mennesker, den har lært, eller vores figur?

De 100 skove ved 300 træer er fotograferet igen på to nye måder, og grænserne er de gamle:

- **En anden figur:** fra 1,2 til 1,95 m, krummet sammen på siden, med hår og andre farver tøj (`stranger` i `vision/things.py`).
- **Et andet sted:** en anden skovbund med mere mos, og solen står 10 grader lavere og kommer fra en anden side (103 grader drejet).

| Kigger med | Prøve | A | B | C | Falske alarmer pr. hektar (A / B / C) |
|---|---|---|---|---|---|
| RX | kendt | 43 % | 35 % | 29 % | 1,6 / 1,1 / 1,2 |
| RX | anden figur | 58 % (48-67) | 48 % (38-58) | 39 % (30-49) | 1,5 / 1,2 / 1,5 |
| RX | andet sted | 46 % (37-56) | 41 % (32-51) | 38 % (29-48) | 5,4 / 4,7 / 3,9 |
| `ordinary` | kendt | 60 % | 45 % | 26 % | 1,5 / 1,2 / 0,7 |
| `ordinary` | anden figur | 54 % (44-63) | 46 % (37-56) | 40 % (31-50) | 1,2 / 1,2 / 1,1 |
| `ordinary` | andet sted | 54 % (44-63) | 40 % (31-50) | 29 % (21-39) | 0,3 / 0,3 / 2,8 |
| `trained-both` | kendt | 98 % | 98 % | 82 % | 1,1 / 1,8 / 1,2 |
| `trained-both` | anden figur | 98 % (93-99) | 99 % (95-100) | 85 % (77-91) | 1,1 / 1,9 / 1,1 |
| `trained-both` | andet sted | 98 % (93-99) | 98 % (93-99) | 85 % (77-91) | 5,3 / 7,6 / 2,7 |

`python3 vision/table.py docs/resultater/model/tuning/NAVN.jsonl docs/resultater/model/unfamiliar/person-NAVN.jsonl` (`place-` for det andet sted, og for RX er den første fil `docs/resultater/skov-justering.jsonl`). 100 skove i hver række, målt én gang med `vision/unfamiliar.py`.

**Den har altså ikke kun lært vores ene figur udenad.** En ny figur i en ny stilling bliver fundet lige så tit. Den er dog lidt mindre sikker: tallet faldt i 78 af de 100 skove (medianen er 0,023 lavere). De to, den overser, er de samme i alle tre prøver (seed 1065 og 1086). RX finder flere end før, fordi de nye farver tøj skiller sig mere ud, så rækkerne for RX kan ikke bruges til at sige, om figuren er lettere at se.

**Den nye figur er lavet af de samme glatte former i ensfarvet maling.** Modellen kunne altså have lært "noget glat på størrelse med et menneske". Det er prøvet i det næste afsnit, og sådan er det.

**Et nyt sted giver omkring fem gange så mange falske alarmer:** 5,3 mod 1,1 pr. hektar (39 mod 8, og usikkerheden går fra 2,6 til 15 gange). Skovbund og sol er skiftet samtidig, så vi ved ikke, hvilken af dem der gør det. Halvdelen er træstammer på jorden (19 af 39) og en tredjedel buske (13). Det samme sker for RX. En grænse, der er sat ét sted, holder ikke et andet sted. Begge figurer er stadig lavet af enkle former i den samme simulator med de samme træer.

## Kender den et menneske fra en rygsæk?

Nej, `trained-both` gør ikke. I de samme 100 skove ligger der nu slet ingen person, men en ting på det sted, hvor personen lå. Tingene er lavet i `vision/things.py` i jakkernes farver, så farven ikke røber noget:

- **Rygsæk:** en stor til vandring, 0,7 m lang, med liggeunderlag.
- **Presenning:** fra 1,2 × 0,8 til 2,2 × 1,5 m med et par folder.
- **Bunke:** præcis de former, personen er lavet af, smidt tilfældigt inden for en armslængde.

Tallene er, hvor tit tingen blev meldt som et menneske. Her er lavt altså godt:

| Kigger med | Det, der ligger der | A | B | C |
|---|---|---|---|---|
| `trained-both` | person (fra før) | 98 % | 98 % | 82 % |
| `trained-both` | bunke | 97 % (92-99) | 97 % (92-99) | 78 % (69-85) |
| `trained-both` | rygsæk | 91 % (84-95) | 95 % (89-98) | 57 % (47-66) |
| `trained-both` | presenning | 68 % (58-76) | 86 % (78-91) | 33 % (25-43) |
| `ordinary` | person (fra før) | 60 % | 45 % | 26 % |
| `ordinary` | bunke | 41 % (32-51) | 35 % (26-45) | 26 % (18-35) |
| `ordinary` | rygsæk | 9 % (5-16) | 12 % (7-20) | 8 % (4-15) |
| `ordinary` | presenning | 0 % (0-4) | 1 % (0-5) | 0 % (0-4) |
| RX | person (fra før) | 43 % | 35 % | 29 % |
| RX | bunke | 41 % (32-51) | 32 % (24-42) | 28 % (20-37) |
| RX | rygsæk | 34 % (25-44) | 26 % (18-35) | 25 % (18-34) |
| RX | presenning | 48 % (38-58) | 42 % (33-52) | 27 % (19-36) |

`python3 vision/table.py docs/resultater/model/tuning/NAVN.jsonl docs/resultater/model/unfamiliar/rucksack-NAVN.jsonl` (`heap-` og `tarpaulin-` for de andre, og for RX er den første fil `docs/resultater/skov-justering.jsonl`). 100 skove i hver række, målt én gang med `vision/unfamiliar.py --changes heap rucksack tarpaulin` og de gamle grænser (`DECISIONS.md` nr. 74). Målingen blev startet, stoppet efter et minut for at køre fra en frossen kopi af koden og startet forfra; de første tal blev ikke brugt. De falske alarmer andre steder i skoven er omtrent som før, og med `trained-both` og A er de præcis de samme.

**Modellen har mest lært "noget glat og farvet, der ikke hører til i skoven".** Den melder en rygsæk næsten lige så tit som et menneske, men en presenning sjældnere (de grønne gik den næsten altid forbi: 17 af 20). Så de 98 % og de 30 af 30 siger, at den finder det fremmede i skoven. De siger ikke, at den kan se, om det er et menneske.

**Det er vores træning, der har gjort det.** Modellen, som den kommer (`ordinary`), har kun set almindelige fotos, og den tager fejl af 9 % af rygsækkene og ingen af presenningerne. Den finder også kun 60 % af personerne. Den sandsynlige grund er, at vores simulerede øvebilleder aldrig havde andet glat og farvet end personen, buskene, stenene og stammerne. Så var der intet, der lærte modellen forskellen. Hvilken del af træningen der gjorde det, er ikke målt: kun `ordinary` og `trained-both` er prøvet på tingene. Det næste afsnit prøver at træne med sådan nogle ting i skoven.

**Forbehold.** Bunken er den svageste prøve: en krop, et hoved, arme og ben tæt på hinanden ligner et menneske, der er krummet sammen, så at melde den er ikke helt forkert. Rygsækken og presenningen er også lavet af glatte former uden stof og mønster, og hvordan det går med rigtige, er ikke prøvet. For en eftersøgning er en efterladt rygsæk et godt spor, men den skal ikke meldes som et menneske.

## Kan den lære forskellen?

Målt 2026-12-28. Ja, for det meste, men ikke når tingen er blå. `trained-things` er trænet på de samme billeder som `trained-both` og på 1.485 billeder mere fra 300 nye skove. Dér ligger der ingen person, men en rygsæk, en presenning eller en tilfældig klump af to til seks former i jakkernes farver (`odd_thing` i `vision/things.py`). Billederne har ingen kasse, så modellen får at vide, at der ikke er nogen.

Begge modeller er prøvet på de samme 100 nye skove (seed 1100-1199, 300 træer pr. hektar). Reglen for, hvornår den nye måtte afløse den gamle, blev skrevet før træningen (`DECISIONS.md` nr. 79). Affaldssække, klapstol og telt er former, ingen af modellerne er trænet på. Tallene er, hvor tit det, der ligger der, blev meldt som et menneske:

| Det, der ligger der | `trained-both` | `trained-things` | Forskel |
|---|---|---|---|
| den sædvanlige person | 99 % | 99 % | 0 |
| den fremmede figur | 97 % | 94 % | −3 (−8 til +1) |
| rygsæk, øvet | 95 % | 31 % | −64 (−73 til −55) |
| presenning, øvet | 77 % | 21 % | −56 (−66 til −46) |
| affaldssække, ikke øvet | 65 % | 23 % | −42 (−53 til −32) |
| klapstol, ikke øvet | 95 % | 26 % | −69 (−78 til −60) |
| telt, ikke øvet | 85 % | 18 % | −67 (−76 til −57) |
| bunke af personens former | 98 % | 93 % | −5 (−10 til −1) |

`python3 vision/old_or_new.py docs/resultater/model/tuning/trained-both.jsonl docs/resultater/model/tuning/trained-things.jsonl docs/resultater/model/old-or-new`. Metode A, 100 skove i hver række, målt én gang med `vision/unfamiliar.py`. Andre falske alarmer: 0,9-1,1 pr. hektar før og 0,5-0,8 efter.

**De tre ting, den ikke har øvet sig på, bliver meldt 67 gange af 300 mod 245 før.** Den har altså ikke kun lært rygsækken og presenningen udenad. Prøven er dog den samme skov, den samme sol og de samme farver som i træningen, og de tilfældige klumper er lavet af de samme slags former. Telt og klapstol ligner klumperne mindst og siger derfor mest. Det er også de samme 100 skove tre gange og ikke 300 forskellige.

**Blå ting snyder den stadig.** Af de fem ting i blåt meldte den 69 af 110, og af de samme ting i alle andre farver 50 af 390:

| Farve | De tre ikke øvede ting | Rygsæk og presenning |
|---|---|---|
| blå | 42 af 66 | 27 af 44 |
| alle andre | 25 af 234 | 25 af 156 |

Det så vi først bagefter, og hvorfor det er sådan, er ikke undersøgt. Før træningen meldte modellen 110 af de 110 blå. En person i blå jakke bliver fundet i 22 af 22 skove.

**Det koster måske lidt.** Den fremmede figur ligger præcis på reglens grænse, og usikkerheden går helt ned til 8 færre af 100. Alle tre, den mister, har beige jakke (9 af 13 mod 12). Havde øveskovene givet den næste mulige grænse, 0,54 og ikke 0,52, var det blevet fire færre, og så havde reglen sagt nej. På de rigtige fotos fra stenbruddet finder den 91 % af personerne mod 93 % ved én falsk alarm for hver ti billeder (95 mod 97 % ved én for hver to), målt med `vision/model_on_real.py`. Det er også inden for reglen, og grænsen er sat på de samme fotos og ikke på dronens 0,52. Begge tal peger samme vej: den er måske lidt dårligere til mennesker, der ser anderledes ud end i øvebillederne.

**Bunken melder den stadig.** Den er lavet af personens egne former, så dér er der heller ikke meget at kende forskel på.

**Metoden betyder mere end før.** B lægger svage tegn sammen, og med den nye model giver en ting mange svage tegn: B melder tingene 37-56 gange af 100, hvor A melder dem 18-31. C melder dem kun 0-8 gange, men finder også færre mennesker (87 % og 69 % af den fremmede figur). Tallene kommer fra `python3 vision/table.py docs/resultater/model/tuning/trained-things.jsonl docs/resultater/model/old-or-new/NAVN-trained-things.jsonl`.

## Når personen står, sidder eller går

Målt 2026-12-28. `trained-upright` er trænet på det samme som `trained-things` og på 1.514 billeder mere, hvor personen er på benene eller sidder. Den afløste `trained-things` i dronen og er siden selv afløst (se næste afsnit). Begge er prøvet i 100 nye skove (seed 2300-2399, 300 træer pr. hektar), og tallene er det, dronen melder til sidst: fundet i søgningen fra 40 m og stadig godkendt efter det ekstra kig fra 25 m.

| I skoven | `trained-things` | `trained-upright` | Forskel |
|---|---|---|---|
| en, der står | 69 % | 94 % | +25 (+17 til +34) |
| en, der sidder | 80 % | 97 % | +17 (+10 til +25) |
| en, der går (kun søgningen) | 93 % | 97 % | +4 (+1 til +8) |
| den sædvanlige person, der ligger | 99 % | 100 % | +1 (0 til +3) |
| tre figurer, andre har lavet | 95 % | 97 % | +2 (0 til +5) |
| den fremmede figur, der ligger | 80 % | 73 % | −7 (−15 til +1) |
| rygsæk | 9 % | 13 % | +4 (−2 til +10) |
| presenning | 0 % | 0 % | 0 |
| affaldssække | 2 % | 1 % | −1 (−3 til 0) |
| klapstol | 3 % | 2 % | −1 (−5 til +3) |
| telt | 1 % | 0 % | −1 (−3 til 0) |

`python3 vision/both_looks.py docs/resultater/model/begge-trin/tredje-soegning docs/resultater/model/begge-trin/tredje-igen trained-things:0.5229:0.1 trained-upright:0.6:0.16`. 100 skove i hver række. De to tal efter hver model er grænsen i søgningen og i det ekstra kig.

**Ved tingene er lavt godt.** De fem ting blev meldt 16 gange af 500 mod 15 før. De mange flere mennesker er altså ikke købt med flere falske alarmer.

**Den fremmede figur er prisen.** Søgningen finder den 97 gange af 100 med begge modeller, men det ekstra kig godkender den sjældnere: 73 gange mod 80. I skov 2200-2299 var det 76 mod 85. Figuren har andre mål, en anden stilling og andet tøj end øvebillederne, og det sværeste tøj er olivengrønt og beige (19 af 36 i de to farver her mod 54 af 64 i de andre). Derfor fik den næste model flere forskellige mennesker at øve sig på.

**De figurer, der står, sidder og går, er de samme former som i træningen.** De tre fra andre er en kvinde og en mand, der står, og en øvedukke, der sidder, med ansigt, hår og tøj, og dem har modellen aldrig øvet sig på. De siger derfor mest om, hvorvidt den kender et menneske på benene.

**Det var tredje forsøg.** Reglen var skrevet ned før hver måling, og den sagde nej de to første gange:

| Skove | Grænser for den nye | Stående og siddende meldt | Ting meldt, af 500 | Svar |
|---|---|---|---|---|
| 2100-2199, kun søgningen | 0,4661 | 10 point oftere, gående talt med | 189 mod 92 | nej, `DECISIONS.md` nr. 104 |
| 2200-2299, begge trin | 0,4661 og 0,14 | 190 mod 145 af 200 | 38 mod 18 | nej, nr. 109 |
| 2300-2399, begge trin | 0,60 og 0,16 | 191 mod 149 af 200 | 16 mod 15 | ja, nr. 111 |

Modellen er den samme i alle tre. Det er grænserne, der er flyttet: den første var sat i skove uden ting, den næste på 50 skove med ting og den sidste på 150. De 100 skove i hver prøve var nye, da reglen blev skrevet.

## Når ikke to mennesker er ens

Målt 2026-12-29. `trained-varied` er modellen i dronen. Den er trænet på det samme som `trained-upright` og på 5.253 billeder mere: mennesker, hvor højde, stilling og tøj er nyt hver gang, tasker, hvor det samme gælder, og de kendte figurer set fra det ekstra kigs højde (`docs/koden/19-ikke-to-ens.md`). Begge er prøvet i 100 nye skove (seed 2400-2499, 300 træer pr. hektar). Tallene er det, dronen melder til sidst: fundet fra 40 m og stadig godkendt fra 25 m.

| I skoven | `trained-upright` | `trained-varied` | Forskel |
|---|---|---|---|
| den sædvanlige person, der ligger | 99 % | 99 % | 0 |
| en, der står | 96 % | 95 % | −1 (−5 til +2) |
| en, der sidder | 98 % | 99 % | +1 (0 til +3) |
| en, der går (kun søgningen) | 100 % | 98 % | −2 (−5 til 0) |
| den fremmede figur, der ligger | 82 % | **98 %** | +16 (+8 til +24) |
| en kvinde og en mand, andre har lavet, lagt ned | 100 % | 100 % | 0 |
| tre figurer, andre har lavet, stående og siddende | 99 % | 99 % | 0 |
| rygsæk | 16 % | 8 % | −8 (−14 til −2) |
| presenning | 0 % | 0 % | 0 |
| affaldssække | 2 % | 0 % | −2 (−5 til 0) |
| klapstol | 2 % | 1 % | −1 (−5 til +2) |
| telt | 0 % | 0 % | 0 |

`python3 vision/both_looks.py docs/resultater/model/begge-trin/fjerde-soegning docs/resultater/model/begge-trin/fjerde-igen trained-upright:0.6:0.16 trained-varied:0.61:0.28`. 100 skove i hver række, og reglen stod i `DECISIONS.md` nr. 113, før træningen gik i gang. Ved tingene er lavt godt.

**Den finder flere og tager mindre fejl.** Af seks slags mennesker, der ikke går, bliver 590 af 600 meldt mod 574. Af de fem slags ting bliver 9 af 500 taget for et menneske mod 20.

**Grænsen i søgningen er sat efter flyvetiden.** Dommen blev først fældet med 0,41, og også dér var alle krav opfyldt: 596 af 600 personer og de samme 9 ting. Men så skal dronen i gennemsnit tilbage til 20 steder pr. tur, hvor der ikke er noget, og på den første tur var der 38 fund. Med 0,61 er det 0,7 pr. tur i øveskovene, og det koster 6 af de 600. Grænsen er flyttet efter øveskovene og den ene tur, og ikke efter tallene her (`DECISIONS.md` nr. 119).

**På rigtige fotos er den lige så god som før.** I stenbruddet finder den 91,1 % af de 548 personer ved én falsk alarm for hver ti billeder mod 91,6 % for `trained-upright`, og 97,3 mod 96,4 % ved én for hvert billede (`vision/model_on_real.py`).

**Den fremmede er en lettere prøve end før.** Den er ikke med i træningen, men nogle af øvemenneskene ligner den mere, end de otte ens gjorde. De figurer, andre har lavet, er den rene prøve: med ansigt, hår og foldet tøj, og ingen model har øvet sig på dem. Dem finder begge.

## Hvad tallene ikke siger

En uafhængig gennemgang regnede tallene efter og ledte efter et læk. Tallene passer, og der er intet læk, men den fandt disse forbehold:

- Hver person i øvebillederne og i de første to tabeller er den samme figur: ti enkle former i glatte farver uden folder, hår eller ansigt, 1,7 m lang og liggende. Alle 32 slags tøj har været med i træningen. Skovbunden er ét af fem billeder, og dem har modellen også set.
- De 200 skove har kun 100 personer. Det er den samme person ved 300 og ved 400 træer, og de to, der bliver overset ved 300, er også blandt de fire ved 400.
- A og B er lige gode, fordi begge næsten er i top. Om den ene er bedre, når det bliver sværere, er ikke målt. 600 træer er ikke prøvet med modellen.
- C er bagud på en måde, vi kender: ingen af modellerne er trænet på sammenlagte billeder. Billedet er også spejlvendt og har den halve opløsning, men det gør ingen forskel, når det prøves på enkelte billeder (30 af dem). En model, der var trænet på sammenlagte billeder, kunne klare sig bedre.
- RX ser billederne i halv størrelse og modellen i hel. Noget af forspringet til RX kan være det. Hvad træningen gør, ses på forskellen fra `ordinary` til de andre.
- De falske alarmer er flere end den ene pr. hektar, grænserne blev sat til: op til 2,6. Med lige mange for alle flytter andelene sig højst 1 point for de to bedste modeller.
- Stenbruddet er ét sted, filmet mange gange, og skuespillerne ligner dem fra træningen. Grænsen er valgt på de samme billeder. Det viser, at modellen virker ét sted til, ikke hvor mange den finder.
- Hver model er trænet én gang. Et andet seed ville give lidt andre tal.

## Kør det igen

Træningen bruger sit eget Python-miljø. `START_HER.md` siger, hvordan det bliver lavet.

```
python3 vision/sard.py ~/drone-data/model/hentet/sard/SARD-fixed.zip ~/drone-data/model/real
python3 vision/model_pictures.py --seeds 300-599 --out ~/drone-data/model/simulated
python3 vision/model_pictures.py --seeds 600-899 --who things --out ~/drone-data/model/things
python3 vision/model_pictures.py --seeds 300-599 --who upright --out ~/drone-data/model/upright
python3 vision/model_pictures.py --seeds 300-599 --who anybody --altitudes 40 25 --out ~/drone-data/model/anybody
python3 vision/model_pictures.py --seeds 600-899 --who bags --altitudes 40 25 --out ~/drone-data/model/bags
python3 vision/model_pictures.py --seeds 300-599 --who known --altitudes 25 --out ~/drone-data/model/known
cd ~/drone-data/model
~/drone-build/venv-model/bin/python ~/drone/vision/train_model.py trained-real real
~/drone-build/venv-model/bin/python ~/drone/vision/train_model.py trained-simulated simulated
~/drone-build/venv-model/bin/python ~/drone/vision/train_model.py trained-both real simulated
~/drone-build/venv-model/bin/python ~/drone/vision/train_model.py trained-things real simulated things
~/drone-build/venv-model/bin/python ~/drone/vision/train_model.py trained-upright simulated real things upright
~/drone-build/venv-model/bin/python ~/drone/vision/train_model.py trained-varied simulated real things upright anybody bags known
cd ~/drone
~/drone-build/venv-model/bin/python vision/compare_model.py --models ordinary ~/drone-data/model/trained-*/checkpoint_best_total.pth --like docs/resultater/skov-maaling.jsonl --densities 300,400 --out ~/drone-data/model/maalt/final
~/drone-build/venv-model/bin/python vision/model_on_real.py ~/drone-data/model/hentet/sard/SARD-fixed.zip ordinary ~/drone-data/model/trained-*/checkpoint_best_total.pth
```

Træningen af `trained-simulated` blev lukket af systemet, lige efter at den var stoppet, fordi computeren løb tør for hukommelse. Derfor er `checkpoint_best_ema.pth` brugt i stedet for `checkpoint_best_total.pth`. Det er de samme tal: den sidste er en kopi af den første.

SARD er lavet af Sasa Sambolek og Marina Ivasic-Kos, CC BY 4.0: https://zenodo.org/records/24034563
