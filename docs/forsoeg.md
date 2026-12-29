# Forsøg, der ikke gik som ventet

Nyeste nederst. Hvert forsøg har dato, hvad der blev prøvet, hvad der skete, og hvad vi lærte.

Prøverne her er kørt på seed under 1000, mens regnedelen blev bygget. De programmer, der prøvede flere udgaver på én gang, er ikke gemt, så tallene er til at lære af og ikke til at citere. De endelige tal står i `docs/resultater/regnedelen.md`.

## 2026-12-25: Skovbunden havde for mange lyse sten

**Prøvet:** 80 sten, 40 stammer og 100 bregner pr. hektar, med alle lysheder lige tit.

**Skete:** Selv på en åben mark blev kun 3 af 10 fundet. En lys sten skilte sig mere ud end en rød eller gul jakke, og for at undgå falske alarmer måtte grænsen være så høj, at personerne røg med.

**Ændret:** Først halvt så mange sten, færre stammer og bregner, og de fleste mossede og mørke. Det gav 31 af 100. Så blev de lyseste sten og stammer lidt mørkere og varmere i farven og den røde og den gule jakke lidt klarere. Det gav 65 af 100: alle med rød, gul, blå, hvid og grå jakke og næsten ingen med sort, brun og grøn.

**Lært:** Resultatet afhænger af, hvad der ellers ligger i skoven. Vi stillede kun på det uden træer, hvor de tre metoder er næsten ens, så valget ikke hjalp én af dem. Fase 5 får det samme problem.

## 2026-12-25: C fandt færrest

**Prøvet:** Den simple RX, der sammenligner med hele billedet, på 57 skove ved 300 og ved 600 træer pr. hektar.

**Skete:** Ved én falsk alarm pr. hektar:

| Træer | A | B | C |
|---|---|---|---|
| 300 | 66 % | 54 % | 42 % |
| 600 | 40 % | 28 % | 24 % |

Vi havde ventet det modsatte. Et lille regnestykke i `docs/research/05-se-gennem-traeerne.md` pegede på C. Men dér var A gennemsnittet af de enkelte billeder. Her får A lov at vælge det bedste af alle billederne, og det er også det, en drone kan.

**Hvorfor:** Ved 300 træer viste det bedste billede i gennemsnit 88 % af personen. Så er ét godt billede nok, og C blander det med alle de dårlige.

**Prøvet for at hjælpe C:**

- *Sammenligne med de nærmeste 3 meter i stedet for hele billedet.* Hjalp C i tre af fire skovtyper og skadede ikke A og B. Beholdt for alle tre (beslutning 22).
- *Median af farverne i stedet for gennemsnit.* Værre: 40 % mod 42 % ved 300 træer og 15 % mod 22 % ved 600. Når personen er skjult i mere end halvdelen af billederne, forsvinder den helt.
- *Tyndere kroner (600 træer, 15 % blade i hvert lag) og mange flere træer (1.000 træer, 25 % blade).* 40 skove af hver. A var stadig mindst lige så god som C.
- *Et billede for hver meter i stedet for hver anden.* Ingen forskel over 2 procentpoint for nogen af metoderne.

**Lært:** A skal måles på alle billeder fra turen, ellers bliver sammenligningen skæv. Og spørgsmålet er blevet skarpere: Hvad skal der til, før C vinder? Et bud er, at trækronerne selv skal være fulde af ting, der ligner et fund. Det er prøvet i `docs/resultater/regnedelen.md`. Det var nok til, at A tabte til både B og C, men ikke til, at C slog B.

## 2026-12-25: To processer var langsommere end én

**Prøvet:** At regne flere skove på én gang.

**Skete:** To processer brugte omkring 11 sekunder pr. skov, hvor én brugte 8. NumPy startede en tråd for hver kerne i hver proces, og de stod i vejen for hinanden.

**Ændret:** Én tråd pr. proces (`OPENBLAS_NUM_THREADS` øverst i `vision/compare.py`).

## 2026-12-25: Billederne lagt på plads efter hinanden

**Spørgsmålet:** C tåler dårligt, at dronen tager fejl af, hvor den er. Hjælper det, hvis billederne først bliver skubbet på plads efter hinanden?

**Prøvet:** `vision/lining_up.py` skubber hvert billede mod nord, syd, øst og vest, til det passer bedst med gennemsnittet af de andre. Det gentages op til fire gange. Alle tre metoder får de samme rettede steder. **Kun øveskove:** seed 0-99 ved 300 træer og 0-49 ved 600. Grænserne er sat på de samme skove, som der tælles på, så tallene er lidt for pæne. De kan sammenlignes med hinanden, men ikke med de endelige tal i `docs/resultater/regnedelen.md`.

| Træer pr. hektar | Fejl | A | B | C | C efter at være lagt på plads |
|---|---|---|---|---|---|
| 300 (100 skove) | ingen | 62 % | 58 % | 54 % | 54 % |
| 300 | position 0,5 m | 62 % | 58 % | 35 % | 51 % |
| 300 | hældning 1 grad | 55 % | 56 % | 34 % | 51 % |
| 600 (50 skove) | ingen | 50 % | 34 % | 28 % | 26 % |
| 600 | position 0,5 m | 50 % | 34 % | 12 % | 14 % |
| 600 | hældning 1 grad | 44 % | 32 % | 22 % | 16 % |

`python3 vision/table.py docs/resultater/lagt-paa-plads.jsonl docs/resultater/lagt-paa-plads.jsonl` giver tabellen med usikkerhed.

**Skete:** Ved 300 træer kom C næsten tilbage til det, den kan uden fejl. Gevinsten er 16 procentpoint ved forkert position (95 % interval 8 til 24) og 17 ved forkert hældning (9 til 26), målt på de samme skove. B flyttede sig ikke målbart. C kom stadig ikke over B.

Ved 600 træer hjalp det ikke. Ved forkert hældning fandt A og C færre end før, men for C er det inden for usikkerheden.

**Hvorfor:** Vi målte på 12 skove, hvor langt billederne lå fra hinanden, når positionen var 0,5 m forkert (medianen af skovene, programmet er ikke gemt). Ved 300 træer faldt det fra 0,70 til 0,05 m. Ved 600 træer steg det fra 0,70 til 1,22 m. Dér er tre fjerdedele af jorden dækket, så det er bladene, der bliver lagt oven på hinanden, og ikke jorden. Bladene hænger højere oppe og passer et andet sted. Blev de grønne pixel sprunget over, faldt det til 0,38 m ved 600 træer. Det er bedre end ingenting, men 8 af de 12 skove lå stadig over 0,3 m.

**Lært:** I en skov, hvor man kan se halvdelen af jorden, kan billederne selv rette dronens fejl. I en tæt skov kan de ikke på denne måde, og det er dér, C skulle vise sit værd. Så skal dronen enten kende sin position og hældning godt, eller også skal kun jorden bruges til at lægge på plads. I vores tegning er jorden flad, og bladene står stille. Det skal prøves igen i simulatoren, før nogen stoler på det.

## 2026-12-27: Kassen med Ubuntu 24.04 ville ikke starte

**Prøvet:** `scripts/lav-kasse`, som laver en Distrobox-kasse med `--nvidia` på en computer, hvor Docker allerede var installeret.

**Skete:** Kassen stoppede med det samme med `Cannot fork`: den måtte ikke starte ét eneste program.

**Hvorfor:** Distrobox 1.7.0 skriver `--pids-limit=-1`, altså ingen grænse for antal programmer. Podman giver det videre som 0, og `runc` 1.5.3, som følger med Docker, læser 0 som "højst nul". Prøvet med fire værdier: -1 og 0 fejler, 4096 og standarden virker.

**Ændret:** `scripts/lav-kasse` giver et rigtigt tal, 32768.

**Så kom den næste:** `cmake` kunne ikke installeres i kassen, og bagefter heller ikke `libdirectfb`. `--nvidia` låner alle computerens filer med "nvidia" i navnet, også `NVIDIA-CUDA.cmake` og `libdirectfb_nvidia.so`, som pakkerne selv vil skrive. `scripts/installer-miljoe` fjerner nu lånet af de filer, før den installerer.

**Lært:** Den samme kasse virkede på en computer hos GitHub. Der var intet NVIDIA-kort, og hvilken `runc` den havde, skrev vi ikke op. En prøve på en anden computer fanger ikke det, der er særligt ved den her.

## 2026-12-27: Gazebo kørte, men ingen kunne finde den

**Prøvet:** `scripts/foerste-billede` i kassen. Gazebo startede, men PX4 skrev "Waiting for Gazebo world" til den gav op, og `gz topic -l` viste ingenting.

**Hvorfor:** Gazebos programmer finder hinanden ved at råbe på netværket (multicast), og det kom ikke igennem. Computeren har firewallen `ufw` slået til, og den er nok årsagen. Det er ikke prøvet, for så skulle den slås fra.

**Ændret:** `GZ_IP=127.0.0.1` for alle Gazebos programmer, så snakken bliver inde på computeren. Det skal sættes hos alle: kun hos den, der spurgte, hjalp det ikke.

## 2026-12-27: Den første tur sluttede, før dronen lettede

**Prøvet:** `scripts/run --mission square --seed 1`.

**Skete:** `fly` meldte, at motorerne var stoppet, et øjeblik efter at de var startet.

**Hvorfor:** PX4 sender motorernes tilstand en gang i sekundet. Lige efter start stod der stadig "slukket" i den sidste besked, og `fly` læste det som "landet".

**Ændret:** `fly` venter først på, at dronen er i luften, og derefter på, at motorerne er slukket.

**Lært:** En tilstand, man får tilsendt, er altid lidt gammel. Vent på noget, der ikke kan have været sandt før.

## 2026-12-27: Fire fejl på vejen til fem ens ture

**Ingen drone i verdenen (kl. 04:41 og 04:42).** PX4 fik sin egen `etc`-mappe, så den kunne læse vores liste over, hvad loggen skal gemme. Mappen manglede startprogrammet `rcS`, og så startede PX4 uden at sætte noget i gang. Nu peger mappen på PX4's egne filer, og kun listen er vores.

**"Denied" (kl. 04:47).** PX4 sagde af og til nej til at skifte til mission lige efter start. `fly` vælger nu missionen, før motorerne starter, og prøver igen i op til 10 sekunder.

**Huller i loggen (kl. 04:38, seed 4).** Loggen manglede 2,0 sekunder, og det var landingen. Turen dumpede, selv om dronen var landet. En tur på 29 MB mistede 3,8 sekunder. PX4 skriver nu kun ti slags linjer, og en tur med huller tæller ikke.

**Dronen var 0,4 m foran sig selv.** Se beslutning 36. Det blev fundet ved at skyde dronens egen position frem og tilbage i tid, til den passede bedst med den sande.

**Lært:** Alle fire så først ud som fejl i flyvningen, og ingen af dem var det. Kig i loggen, før du retter på dronen.

## 2026-12-27: Kontrollen fandt, at en dårlig tur kunne bestå

**Prøvet:** En uafhængig gennemlæsning af fase 0-2 med de rå logfiler.

**Skete:** Den fandt blandt andet, at en drone, der lander ved det tredje hjørne, ville bestå. Det sidste hjørne er nemlig startstedet, og dér havde den været. En tur med en markør 2,19 m forkert bestod også, selv om grænsen er 2 m, fordi ingen spurgte.

**Ændret:** Reglerne ligger nu ét sted, `what_is_wrong` i `vision/measure.py`, med prøver for hver måde at dumpe på. Hjørnerne skal nås i rækkefølge, dronen skal lande det rigtige sted og holde højden, og markørerne er med.

**Lært:** Skriv prøven på en dårlig tur, før du stoler på, at en tur er god.

## 2026-12-27: Dronen vidste ikke, hvor nord var

**Prøvet:** Øvemarkerne igen (`scripts/run --world markers --seed 1`), efter at positionen var rettet.

**Skete:** Med den sande position ramte vi inden for 9 cm. Med dronens egen var fejlen op til 2,7 m, altså værre end før.

**Hvorfor:** Kompasretningen var op til 9,6 grader forkert. Fejlen voksede langsomt til den ene side, når dronen fløj mod nord, og til den anden side mod syd. PX4 skrev også i loggen, at den havde rettet kompassets lodrette akse med 0,41 gauss, og det er næsten hele jordens magnetfelt. Gazebo giver nemlig magnetfeltet i et spejlvendt koordinatsystem. Står dronen lige, bliver misvisningen regnet med forkert fortegn. Hælder den, bliver det lodrette felt trukket fra i stedet for lagt til.

**Ændret:** PX4's egen kompasmodel bruges i stedet (beslutning 40). Fejlen faldt til højst 0,6 grader og 0,31 m.

**Lært:** Det var næsten gået galt den anden vej: tallet før var under grænsen for det meste, og så havde vi troet, at A, B og C blev prøvet med en almindelig drone. Når en fejl har et mønster, er den ikke støj.

## 2026-12-27: Finderen gik ned på det første billede

**Prøvet:** `scripts/evaluate --world field --seeds 0-19`. Tur nummer to gav intet resultat.

**Skete:** Finderen stoppede med "cannot convert float NaN to integer", før dronen var oppe.

**Hvorfor:** Stedet for et billede regnes mellem to linjer i loggen. Det første billede kom, da der kun var skrevet én linje. Så blev linjen brugt som begge ender, og afstanden mellem dem er nul. Det skete i én tur ud af otte, fordi det afhænger af, hvem der når først.

**Ændret:** Er der kun én linje, bruges den, som den er. Prøven blev skrevet først og fejlede.

**Lært:** To programmer, der kører samtidig, kan mødes i en rækkefølge, man ikke har set før. Det opdager man først ved at køre mange gange.

## 2026-12-27: Finderen brugte ti gange så meget regnekraft som nødvendigt

**Prøvet:** To ture ad gangen. Simulatoren kom bagud, og turene måtte flyves om.

**Hvorfor:** NumPy starter en tråd for hver kerne. Billederne er for små til, at de når at hjælpe, så trådene ventede mest på hinanden. Finderen brugte 34 minutters processortid på en tur på 2,6 minutter. Med én tråd til hver proces bruger den 3,4 minutter og finder nøjagtig det samme.

Det var ikke nok. Med to ture kæmpede finderen stadig med simulatoren om kernerne. Finderen må gerne komme lidt bagefter, men det må simulatoren ikke, for så passer uret i dronen ikke. Finderen kører nu med lavere prioritet (`nice -n 10`).

**Lært:** Mål processortiden og ikke kun, hvor lang tid det tager. Ellers ser spild ud som travlhed.

## 2026-12-27: Facit var lavet med den ene metodes briller på

**Prøvet:** A, B og C på 20 sæt rigtige billeder (`vision/real_pictures.py`), hvor vi selv har markeret personerne.

**Skete:** Uden falske alarmer fandt A 8 personer og C 24. Det lignede en stor sejr til C.

**Hvorfor:** Listen over personer var lavet ved at kigge i det samlede billede. Fem personer var kun tydelige i enkelte billeder og manglede. A fandt dem, og det blev talt som falske alarmer.

**Ændret:** Vi så på de stærkeste falske alarmer med egne øjne og ledte efter personer i hvert enkelt billede. Så fandt A 20, B 25 og C 23. En uafhængig gennemgang fandt bagefter den samme slags fejl hos C: dens stærkeste falske alarm var en person, vi selv havde sorteret fra. Med den rettet og en målt målestok er det 17, 22 og 20.

**Lært:** Kig på det, metoden tager fejl af, før du tror på tallet. Og lav ikke facit med en af de metoder, der skal prøves.

## 2026-12-27: Kameraet havde slet ingen støj

**Prøvet:** En prøve, der skulle vise, at samme seed giver samme billeder, og at et andet seed giver anden støj.

**Skete:** Med et andet seed var billederne næsten ens: 0,005 af 255 i forskel. Der var ingen støj, hverken i øvekameraet eller i de 20 ture over marken, selv om verdenen bad om 0,012 (3 af 255).

**Hvorfor:** Gazebos tegneprogram opløfter støjen i 2,1, før den lægges på (`gaussian_noise_fs.glsl`, gz-rendering 8.3.0). 0,012 bliver til 0,0001. Det står i en kommentar i koden, men ikke i vejledningen.

**Ændret:** Vi lægger selv støjen på (`vision/grain.py`), både i flyvninger og med øvekameraet. Målt mellem to billeder af det samme: 3,4 i gennemsnitlig forskel, som er det, 3 af 255 skal give. Alt, der var målt uden støj, blev målt igen.

**Lært:** En indstilling er ikke en måling. Vi havde skrevet støjen i filen og aldrig set efter i billedet.

## 2026-12-27: Mange skove i samme program fyldte hukommelsen

**Prøvet:** 90 skove efter hinanden i hver af to processer.

**Skete:** Efter 30 skove brugte hver proces 3 GB. Gazebo slipper ikke al hukommelsen fra en verden, der er lukket.

**Ændret:** Hvert seed får sin egen proces. 18 af 18 linjer blev nøjagtig de samme som før. Så viste der sig en ny fejl: når computeren har travlt, begynder Gazebo først at sende billeder efter nogle skridt, og så ventede vi forgæves på det første. Nu venter `rig.py`, til der kommer et billede, og tæller derfra.

## 2026-12-27: De første 20 ture over marken måtte flyves om

**Prøvet:** Seed 0-19 med `scripts/evaluate`. 19 af 20 blev fundet, medianfejlen var 0,47 m, og der var 12 falske alarmer.

**Skete:** En uafhængig gennemgang regnede tallene efter. De passede, men den fandt fire fejl bag dem. Positionen mod øst var 0,29 % for kort (beslutning 51). To ture havde fået målingerne for sent (nr. 52). Finderen afgjorde et fund for tidligt (nr. 53). Og turene var fløjet i to hold med forskellig fart, uden at det stod nogen steder. Samme dag viste det sig, at kameraet ingen støj havde.

**Ændret:** Alt er rettet, og de 20 ture er fløjet igen med samme fart og samme regler. `scripts/evaluate` skriver nu fart, indstillinger og antal forsøg ved hver tur, og den kan ikke længere tage en gammel tur for en ny. Seed 0-19 er altså målt to gange. Kun fejl i målingen er rettet efter det, vi så første gang, og grænsen er valgt på andre marker.

**Lært:** Et godt tal er ikke det samme som en rigtig måling.

## 2026-12-27: Den store skov ville ikke starte

**Prøvet:** En søgetur over 240 × 240 m skov med 300 træer pr. hektar, altså 1.728 træer. Den lille skov til det flyttede kamera havde virket i timevis.

**Skete:** To ting. PX4 lavede sin egen verden med samme navn og åbnede et vindue, og dronen fandtes ikke i vores. Da `run.py` ventede på vores verden, gik tiden i simulatoren i stå: efter et minut var der ikke regnet ét skridt.

**Hvorfor:** Hvert træ var et fysisk led for sig i den samme model, og Gazebos fysik bliver langsommere og langsommere, jo flere led en model har. Vi tog tid på det: 200 træer tog 5,9 sekunder og 800 træer 59 sekunder. Med alle træer som udseende på ét led tog 800 træer 6,0 og alle 1.728 10,4 sekunder. PX4 leder kun efter en verden i et øjeblik, når den starter. Finder den ingen, starter den sin egen.

**Lært:** Træerne står stille og bliver ikke ramt, så de behøver ikke være fysiske ting, kun noget at se på. Nu er de ét led, `run.py` venter, til verdenen svarer, og PX4 får besked på aldrig at åbne et vindue. En tur over skoven bruger 3,6 GB, og kassen har 6 GB, så der kan kun flyves én ad gangen.

## 2026-12-27: En grå prik blev til en person på 712 pixels

**Prøvet:** Øvebilleder til en trænet model. Facit bliver lavet ved at tegne den samme skov igen med personen selvlysende i pink og måle, hvor det lyser.

**Skete:** Træningen stoppede med `ValueError: low >= high`. En af kasserne om personen var 712 pixels høj, altså næsten hele billedet.

**Hvorfor:** Reglen for "lyser" så kun efter forskellen til billedet uden lys. Kameraet har støj, og én grå pixel langt væk var tilfældigt blevet lysere. Kassen blev strakt helt derhen.

**Ændret:** En pixel tæller kun med, hvis den også er pink: rød og blå skal begge ligge mere end 32 over grøn (`glowing` i `vision/visibility.py`, testen blev skrevet først). Billederne blev lavet om. Den største kasse er nu 63 pixels, og 50 kasser er set efter med øjnene.

**Lært:** Facit skal ses efter på samme måde som resultatet. Fejlen var der også, da vi målte, hvor meget af personen man kan se, men dér gør én pixel ud af 800 ingen forskel.

## 2026-12-27: Computeren løb tør for hukommelse

**Prøvet:** Træning af en model, tre simulatorer og en gennemgang af gamle ture på samme tid.

**Skete:** Klokken 11.23 var alle 16 GB brugt, og systemet lukkede træningen. Den var lige stoppet af sig selv, og den bedste model var gemt, så intet gik tabt.

**Ændret:** Hvert stort job får nu et loft over sin hukommelse, så det kun er jobbet selv, der kan blive lukket. Træning kører ikke længere samtidig med flyvninger: den trak også simulatorens fart ned fra 3,6 til 2,2-2,8 gange virkelig tid.

## 2026-12-27: Computeren gik ned, da to projekter delte grafikkortet

**Prøvet:** At flyve over skoven, mens computeren også lavede noget andet tungt. Der var plads i hukommelsen på kortet (7,1 af 8 GB), og simulatoren holdt farten.

**Skete:** Efter 50 minutter forsvandt grafikkortet: `Xid 79, GPU has fallen off the bus` i systemets log kl. 14.12.46. Kort efter måtte computeren startes igen. Turen over skov 2002 i vind stoppede midt i det hele. Den er fløjet igen, og linjen står stadig i de rå resultater, mærket som forstyrret. Sætningen om grafikkortet i den linje er skrevet til i hånden bagefter. Simulatorens egen log slutter med, at den går ned inde i NVIDIAs program. Mappen fra den næste tur, skov 2003, som computeren gik ned midt i, var halvt skrevet og er slettet.

**Hvorfor:** Kortet var på 84 grader og næsten fuld effekt, og processoren var på sin grænse på 100 grader. Fejlen kommer af varme, strømforsyning eller stikket til kortet. Hvilken af dem, ved vi ikke. Hver for sig har de to job kørt i timevis uden fejl.

**Ændret:** Kun ét tungt job ad gangen. Udkast til tekster lå i en mappe, der bliver tømt ved genstart. De ligger nu i `~/drone-data`.

## 2026-12-27: Ni forstyrrede ture stod ingen steder

**Prøvet:** `scripts/evaluate` flyver en forstyrret tur om, op til tre gange, og skriver kun den sidste i resultatet.

**Skete:** En uafhængig læser talte mapperne og fandt ni ture over skov 2000-2029, som ikke stod nogen steder. Vi har set dem igennem:

| Tur | Fart, langsomst | Bad om | Landede |
|---|---|---|---|
| skov 2021, to gange | 2,7 og 3,1 | 4 | ja |
| skov 2022 | 2,3 | 4 | ja |
| skov 2024, to gange | 2,8 og 2,7 | 4 | ja |
| lavt batteri, skov 2000, første gang | 2,2 | 3 | nej, forbindelsen forsvandt |
| lavt batteri, skov 2000, anden gang | stod stille | 3 | nej, forbindelsen forsvandt |
| vind, skov 2002, to gange | 1,6 og 1,8 | 3 | ja |

Farten er i gange virkelig tid. Under 80 % af det, vi bad om, tæller turen som forstyrret, og det gælder otte af dem. Den niende varede under et sekund i luften. Filernes tider viser, at det sidste billede kom kl. 13.30.20,8, og at programmet opgav forbindelsen kl. 13.30.25,6. Imens gik simulatorens eget ur 0,08 sekund. Den stod altså stille. Reglen kunne ikke se det, for den målte kun farten mellem to billeder, og der kom ingen flere. Det samme skete i turen, hvor grafikkortet faldt ud.

Ingen af de ni ændrer, hvem der blev fundet. Men en tur, der ikke landede, skal kunne ses. Alle ni er nu lagt ind i `docs/resultater/ture/`, og tabellen skriver, hvor mange der er forstyrret.

Læseren fandt også, at reglen var for mild. En tur uden resultat blev fløjet om, også hvis det var vores eget program, der gik ned. Det samme gjaldt enhver mistet forbindelse.

**Ændret:** Nu kræver reglen et tegn fra computeren selv: at simulatoren kom bagud eller stod stille, at den stoppede af sig selv, eller at der er huller i loggen. En tur uden resultat tæller som en fejl og bliver ikke fløjet om (`was_disturbed` i `vision/measure.py`, testene blev skrevet først).

**Lært:** Et program, der selv prøver igen, skal skrive ned, hver gang det gør det.

## 2026-12-27: Disken løb fuld midt i en tur

**Prøvet:** At flyve de 30 skove igen med den trænede model. En tur gemmer omkring 2500 billeder og fylder 1,5-1,9 GB.

**Skete:** Efter 20 ture, kl. 19.58.52, var der ikke mere plads på computeren. Turen over skov 2020 mistede sine billeder fra det øjeblik (`No space left on device` i `recorder.txt`), og lidt efter stopper `flight.jsonl` midt i en linje. Dronen fløj sandsynligvis færdig og landede, for `run.py` venter først på søgeprogrammet, når landingen er meldt. Men linjen om landingen kunne ikke skrives, søgeprogrammet ventede på den, og efter 300 sekunder gav `run.py` op. `"landed": false` i resultatet betyder her kun, at der ikke er noget resultat.

**Hvorfor:** Ingen så på pladsen. 157 mapper med ture fyldte omkring 200 GB.

**Ændret:** `scripts/run` nægter at starte en tur, når der er under 20 GB fri. 102.181 billeder fra 72 gamle ture er slettet (60 GB). Det er prøveture, fire af turene over den åbne mark (seed 1, 5, 6 og 18), forstyrrede ture og turene med vind, svagt lys, lavt batteri og mistet forbindelse, undtagen skov 2006 i vind og i svagt lys, som videoen bruger. Otte forstyrrede ture over skov 2000, 2021, 2022 og 2024 havde mistet alle deres billeder allerede før det. Fra de 72 ture er der stadig det billede, hvert fund blev set i, og alle positioner, fund, logge, facit og resultater. Billederne fra de 30 ture uden problemer, de 30 med modellen og turene med to og tre personer er der alle sammen.

**Hvordan turen tæller:** `was_disturbed` ser ikke på disken, så turen stod som "ingen resultat", og det tæller som en fejl. Vi har mærket den som forstyrret i hånden, for loggen viser, at årsagen var computeren (`recorder.txt` og `px4.txt` melder 0 fri plads). Vi vidste ikke, om personen ville være fundet: billederne stopper efter 284 sekunder, og på den nye tur blev personen fundet efter 310 (`DECISIONS.md` nr. 72). Skov 2020 er fløjet igen, og begge linjer står i `docs/resultater/ture/skov-model.jsonl`.

**Lært:** Pladsen skal ses efter, før et langt job starter, på samme måde som kortet og hukommelsen.

## 2026-12-27: Beviset for et fund viste blade

**Prøvet:** At klippe hver fundet person ud af det billede, som står i `finds.jsonl`, for at se efter, om de 30 fund med modellen er rigtige.

**Skete:** I skov 2004 og 2019 var der kun blade på billedet, selv om stedet passede på 31 og 16 cm. Personen kunne ses fint på andre billeder fra den samme tur.

**Hvorfor:** Programmet skrev det billede ned, hvor stedet første gang talte som en mulighed. Det kræver ti billeder af stedet, så det er tit et senere billede end det, hvor personen blev set. I jordstationen ville den, der skal tjekke fundet, altså få et forkert billede at se på.

**Ændret:** Kortet husker nu for hvert sted, hvilket billede der gav det højeste tal, og det er det, fundet peger på (`clearest` i `vision/ground_map.py`, testen blev skrevet først). Sted og tal for et fund er de samme som før. For de 30 personer, modellen fandt, er billedet fundet igen bagefter blandt dem fra før meldingen og rettet i turenes egne filer. De gamle filer ligger ved siden af som `finds-foer.jsonl`. De falske alarmer og de ældre ture peger stadig på det gamle billede.

**Lært:** At tallet er rigtigt, er ikke nok. Den, der skal bruge det, skal også kunne se hvorfor.

## 2026-12-27: Det ekstra kig så kun fundet fra én side

**Prøvet:** Efter søgningen flyver dronen i en firkant om hvert fund, og fundet bliver afgjort, når det er ude af billedet. Prøveturen over øveskov 3 så perfekt ud: fem falske alarmer afvist, personen beholdt.

**Skete:** En uafhængig læser regnede turen efter og så, at alle seks svar kom ved firkantens andet hjørne, efter 32-36 af cirka 80 billeder.

**Hvorfor:** Dronen bremser og hælder i hvert hjørne, og så peger kameraet et øjeblik ved siden af fundet. Det blev taget for, at dronen var fløjet væk. Testen fløj altid lige og med samme fart, så den kunne ikke se det.

**Ændret:** Et fund bliver først afgjort, når dronen er mere end 12 m væk (`DECISIONS.md` nr. 77). Testen hælder nu i hjørnerne, og den fejler på den gamle regel. Det blev rettet, før de 30 ture blev fløjet. Regnet om bagefter ville den gamle regel have afvist 2 af de 30 personer (`python3 vision/sides.py --limit 0.2 --read docs/resultater/ekstra-kig/sider.jsonl`).

**Lært:** Et rigtigt svar beviser ikke, at det er regnet rigtigt ud. At tallet for billeder var under det halve af det ventede, kunne vi selv have set.

## 2026-12-28: Et fund fik svar på vej rundt om naboen

**Prøvet:** Det ekstra kig med det mest sikre fund først, på øveskov 11 og 12 og igen på skov 2064.

**Skete:** I skov 11 kom tre svar inden for et halvt sekund. Ét af de tre fund ligger 10,8 m fra personen, og dronen havde ikke fløjet runden om det endnu. Det havde fået 53 billeder på vejen rundt om personen, alle fra den samme side.

**Hvorfor:** Reglen var mindst 30 billeder og mere end 12 m væk. Vi havde regnet med, at 30 billeder kun kan komme af en hel runde, men en runde om naboen giver også så mange. Fejlen er ældre end den nye rækkefølge: på de 60 ture med det nærmeste først er den sket én gang, i skov 2085 med 30 billeder. Dér var naboen bare næsten altid den næste.

**Ændret:** Et fund bliver først afgjort, når dronen også har været ved alle fire hjørner af firkanten om det (`DECISIONS.md` nr. 89). Testen flyver rundt om en nabo 7 m væk og fejler på den gamle regel. Bagefter er skov 11 og 2085 fløjet igen, og alle ni fund fik 76-89 billeder. Men søgningen fandt ikke de samme steder, og ingen af de ni lå tæt på hinanden. Selve tilfældet er altså kun prøvet i testen og ved at bedømme billederne fra den første tur igen (128 billeder i stedet for 53, og det samme svar).

**Lært:** Da vi lavede rækkefølgen om, så vi kun på, hvad den gør ved tiden. En regel, der virker, kan støtte sig til noget andet, ingen har skrevet ned. Her var det, at naboen kom som den næste.

## 2026-12-28: To stille ting blev til én, der gik

**Prøvet:** Den første udgave af `walkers.py` ledte efter mindst seks af modellens kasser på en ret linje i skridttempo. 38 gamle ture gav ingen falske, så det så rigtigt ud.

**Skete:** En uafhængig læser satte to stille ting ved siden af hinanden med de mønstre af kasser, dronen virkelig har set. Lå de 3 m fra hinanden, blev de til en, der går, i 93 af 100 forsøg.

**Hvorfor:** Med en halv meter til hver side dækker en linje i skridttempo den første ting i flere billeder i træk og så den anden. Der behøver ikke at være noget midt imellem. De gamle ture kunne ikke vise det, for `forest.py` lægger personer og ting mindst 10 m fra hinanden, og 35 af de 38 ture har aldrig mere end én kasse i et billede.

**Ændret:** Kasser, hvor der også er set noget på et tidspunkt, hvor den gående ikke kan være der, tæller ikke, og to faste steder må ikke kunne forklare resten. Så skete det 0 gange i 480 forsøg, og af de samme mønstre, flyttet 1,3 m i sekundet, blev lige så mange kendt som før (119 af 128).

**Lært:** "Ingen falske på 38 ture" er kun noget værd, hvis turene indeholder det, der kunne snyde. Spørg først, hvad der skal til for at narre reglen, og prøv så det.

## 2026-12-28: En kontrol mod grene smed en rigtig person ud

**Prøvet:** To hele øveture med en, der går, skov 101 og 104.

**Skete:** I skov 101 blev personen kendt som gående og blev stående. I skov 104 fandt søgningen personen fire gange på to baner, og det ekstra kig smed alle fire ud.

**Hvorfor:** På den ene bane var der kasser i 4 billeder, og reglen krævede 6. På den anden gik personen lige imod dronen i 1,33 m/s, og det kan også være en gren 10 m oppe. Dem afviste reglen med vilje.

**Ændret:** Vi talte, hvor tit en gren faktisk narrer den: 0 gange på 38 ture, også med 4 billeder. Kontrollen er fjernet, og 4 billeder er nok. I 30 øveskove med en, der går, bliver nu alle 23 med mindst fire billeder kendt, hvor det før var 19. De to øveture er dømt igen fra deres egne kasser, og alle otte fund af personen bliver stående, og ingen af de syv andre gør.

**Lært:** En kontrol mod noget, der kunne ske, har også en pris. Den skal måles ligesom alt andet.

## 2026-12-28: En bedre model dumpede, fordi grænsen var sat det forkerte sted

**Prøvet:** `trained-upright` er trænet på 1.514 billeder mere med folk, der står, sidder og går. Grænsen blev sat som altid: højst én falsk alarm pr. hektar i 100 øveskove. Derefter så begge modeller på 100 nye skove.

**Skete:** Den nye fandt flere mennesker, men tog også rygsække, sække, klapstole og telte for mennesker 189 gange af 500 mod 92. Reglen tillod 15 mere og sagde nej (`DECISIONS.md` nr. 104).

**Hvorfor:** Øveskovene har ingen ting, nogen har glemt. Dér giver den nye model næsten ingen falske alarmer, så grænsen måtte gå helt ned til 0,47, før der var én pr. hektar. Ved 0,63 er den i de samme skove bedre til begge dele. Fejlen lå altså mest i grænsen. Reglen målte også kun søgningen, og dronen melder først efter det ekstra kig. Da vi målte begge trin, viste det sig, at den gamle model ville afvise 5 af 39 stående og 6 af 43 siddende, som den selv havde fundet.

**Ændret:** En ny regel tæller det, der er tilbage efter begge trin, og grænsen i det ekstra kig er sat i skove med ting i (`vision/both_looks.py`, nr. 105). De skove, der er set, er nu øveskove, og dommen falder på 100 andre.

**Lært:** Øveskovene skal indeholde det, der kan snyde, også når det kun er en grænse, der bliver sat. Og mål det, dronen siger til sidst, ikke kun det første trin.

## 2026-12-28: Halvtreds skove var for få til at sætte en grænse

**Prøvet:** Den samme model med en ny regel og en grænse på 0,14 i det ekstra kig. I 50 øveskove med hver ting meldte begge modeller 17 ting, så de så ud til at være lige.

**Skete:** I de 100 nye skove meldte den nye 38 ting og den gamle 18. Den fandt også flere stående (94 mod 71 af 100) og siddende (96 mod 74), men reglen sagde nej (`DECISIONS.md` nr. 109).

**Hvorfor:** 17 ting af 250 er et lille tal at sætte en grænse efter. På alle 150 skove skal grænsen være 0,16, før de to melder lige mange. To hundrededele lyder af lidt, men mange rygsække ligger lige der: af 150 bliver 38 meldt ved 0,14 og 27 ved 0,16.

**Ændret:** Grænserne er sat igen på alle 150 skove, 0,60 i søgningen og 0,16 i det ekstra kig, og bliver prøvet i 100 andre (nr. 110). Nr. 105 havde lovet, at der kun var ét forsøg mere. Det står derfor ved resultatet, at det er det tredje.

**Lært:** Før en grænse bliver sat, så regn ud, hvor meget den kunne have flyttet sig ved et tilfælde. Er der få af det, man tæller, skal der flere skove til.

## 2026-12-29: En gående, som dronen kendte, blev aldrig meldt

**Prøvet:** 10 hele ture med en, der går, skov 2090-2099.

**Skete:** Søgningen fandt 9, men kun 7 var tilbage efter det ekstra kig.

**Hvorfor:** I skov 2090 går personen i en cirkel og kom efter 72 sekunder tilbage til et sted, hvor dronen havde et fund. Der er kun ét fund for hvert sted, så det nye syn gav intet fund, selv om 13 billeder i træk viste en, der gik. Det gamle fund var fra kun 5 billeder og blev afvist. I skov 2098 sås personen i 7 billeder mellem to træer, men kun i 1,7 sekund, og reglen krævede 2.

**Ændret:** En gående, der er kendt, får altid et fund, og 1,5 sekund er nok (`DECISIONS.md` nr. 116).

**Lært:** Når to dele af et program ved hver sit, så spørg, hvad der sker, når den ene siger ja og den anden ikke har noget at sige ja til.

## 2026-12-29: En person ved siden af sin rygsæk kunne blive væk

**Prøvet:** En uafhængig læser gik koden til gående og til fund igennem før de 90 ture med den nye model.

**Skete:** Fem steder kunne et rigtigt syn gå tabt. Fund tættere end 3 m på hinanden blev til ét, så en person ved siden af en rygsæk fik ikke sit eget. To, der gik samtidig, blev til én. En ting, der lå der, hvor nogen var gået forbi, kunne blive svaret for personen, der var gået videre. Et fund kunne få svar, mens dronen fløj forbi på vej til et andet. Og blev turen afbrudt, blev de gående, der var kendt, aldrig skrevet ned.

**Hvorfor:** `forest.py` lægger ting mindst 10 m fra personen, så ingen tur havde vist det.

**Ændret:** Fund skal nu være 2 m fra hinanden for at være to, og resten er rettet i `vision/walkers.py` og `vision/second_look.py` med en test for hver. 32 gamle ture med 137 fund gav de samme svar som før. Der er også kommet en skov, hvor rygsækken ligger lige ved siden af personen (`--beside`, `DECISIONS.md` nr. 117).

**Lært:** Det samme som med de to stille ting den 28. december: skovene viser kun de fejl, de er lavet til at kunne vise.

## 2026-12-29: 38 fund på én tur

**Prøvet:** Den første tur med `trained-varied` og grænsen 0,41 i søgningen, skov 2500.

**Skete:** Søgningen fandt personen og 37 andre steder. Dronen skal tilbage til hvert af dem, og turen var på vej mod 40 minutter i stedet for 13. Den blev stoppet.

**Hvorfor:** Reglen for grænsen så på personer og ting og talte "295 fund andre steder i 800 øveskove". Det lød af lidt. Men en øveskov er 740 m², og en tur er over 40.000 m². Regnet om er det 20 steder pr. tur.

**Ændret:** `vision/limits.py` regner tallet om til en hel tur, og grænsen er den laveste, der giver højst ét sted uden noget pr. tur. Den blev 0,61, og de fem krav til modellen er stadig opfyldt (`DECISIONS.md` nr. 119).

**Lært:** Et tal fra en lille øveskov siger først noget, når det er regnet om til det, dronen skal gøre på en hel tur.
