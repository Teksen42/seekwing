# Plan

Hver fase ender med noget, man kan se og måle. En fase er færdig, når kommandoen giver det forventede resultat. Kommandoerne i fase 0–10 findes ikke endnu. De bygges i den fase, hvor de står første gang. Faserne er skrevet til Linux-vejen, hvor kommandoerne køres i Ubuntu fra `~/drone`. Hvad der er anderledes uden Linux, står i afsnittet efter regnedelen.

Regnedelen er bygget. Den er ens på begge veje. Fase 0–4 er grunden: en drone, der finder én person på en åben mark. Fase 5–7 er kernen: skoven og sammenligningen. Fase 8–10 gør det til noget, man kan vise frem. Stopper projektet efter fase 4, er der stadig en hel ting, der virker.

**Fælles ord**

- **Fundet** betyder, at dronen melder en position højst 3 meter fra personen.
- **Falsk alarm** er en meldt position længere væk end det.
- **Seed** er et tal, der bestemmer hele verdenen. Samme tal giver samme skov og samme person.
- Seed 0–999 bruges til at bygge og justere. Seed 1000 og op bruges kun til de endelige tal.

---

## Regnedelen, uden simulator

**Mål:** Alt, der er ren beregning, er bygget og prøvet, før der er en drone.

**Det bygges:** Fra pixel til sted på jorden og tilbage, også når dronen hælder. Søgebaner og dækning. RX, de tre metoder A, B og C og pointgivningen. En enkel tegning af en skov fra et seed, som er vores egen og ikke Gazebo, så metoderne kan prøves nu.

**Færdig når:** Kommandoerne køres i Windows fra projektmappen.

- `py -3 -m unittest discover vision` består, også med eksemplerne fra `docs/research/03-` og `04-`.
- `docs/resultater/regnedelen.md` svarer på, hvad der finder flest i den tegnede skov, med usikkerhed, og hvad der sker, når dronen tager fejl af sin position eller hældning. Hvert tal har sin kommando.

**Hvad det ikke er:** Et svar for Gazebo eller for en rigtig skov. Fase 6 måler det forfra med simulatorens billeder.

## Hvis vejen er uden Linux

Det bliver valgt i beslutning 18. Bliver det Webots, ændrer disse faser sig. De andre er de samme.

| Fase | I stedet |
|---|---|
| 0 | Fire prøver på én aften, trin for trin i `docs/webots-foerste-aften.md`: Mavic-eksemplet flyver. Et billede fra 40 m, lige ned, 1280 × 960, ligger på disken. 100 træer af slagsen `Oak` og `Pine` på 60 × 60 m kan tegnes på under et sekund pr. billede. Kronerne dækker jorden ovenfra og har huller. Går én af dem galt og ikke kan rettes, er svaret Linux. |
| 1 | En C++-controller i Webots flyver firkanten. Begynd med at bygge Webots' eget eksempel, `mavic2pro.c`, fra kommandolinjen. Det holder højde og hældning, men ikke fart og sted, så de to led skal lægges til. Kravet er det samme. Prøv derefter ArduPilots færdige Windows-udgave i højst én aften. Virker den, sender C++-programmet ruten til den gennem MAVLink. |
| 2 | Kameraet sidder fast under kroppen og ser lige ned, så dronens hældning er med i billedet. Forventet hældning ved 4 m/s er 16°, og den skal regnes fra. Kameraets motor kan kun rette hældning fremad og tilbage og bruges først, hvis det bliver nødvendigt. |
| 5 | Programmet skriver en Webots-verden. Brug ikke `Forest`, for de træer er næsten usynlige ovenfra. `Oak` og `Pine` er for små og skal gøres større. Blade kaster ingen skygge i Webots, og det skal stå ved resultaterne. Personen bygges af simple former på grund af licensen. |
| 7 | Vinden er en kraft, vi selv lægger på dronen. Lavt batteri og mistet forbindelse skal vores eget program klare, medmindre ArduPilot er med. |

Regnestykker og kilder står i `docs/research/10-uden-linux.md`.

---

## Fase 0: Miljøet virker

**Mål:** PX4 og Gazebo kører, og der ligger et billede fra dronens kamera på disken.

**Det laves:** PX4 v1.18.0 hentes til `~/PX4-Autopilot` og bygges. `Tools/setup/ubuntu.sh --no-nuttx` installerer Gazebo Harmonic. Den bruger `sudo`. MAVSDK 4.7.0 installeres fra deres færdige pakke, også med `sudo`. Der laves et virtuelt Python-miljø, som kan se Gazebos egne pakker.

**Færdig når:**

- `bash scripts/tjek-miljoe` skriver ingen linjer med `MANGLER`, og grafikken er ikke `llvmpipe`.
- Et billede fra PX4's færdige drone `gz_x500_mono_cam_down` er gemt, og det er set efter.
- `PROGRESS.md` siger, hvor hurtigt simulatoren kører i forhold til virkelig tid, med kameraet tændt, i en tom verden og i PX4's lille skov `forest`.

**Risiko:** Grafikkortet bruges ikke fra Linux. **Plan B:** variablen `GALLIUM_DRIVER=d3d12`, så en nyere Mesa, så tegning på processoren med færre billeder i sekundet. Kan PX4 ikke bygges, findes en færdig Docker-udgave (681 MB). Se `docs/research/01-simulator-og-miljoe.md`.

## Fase 1: Dronen flyver en firkant

**Mål:** Dronen letter, flyver en firkant og lander uden hjælp, og en log beviser det.

**Det bygges:** Et lille C++-program med MAVSDK, der sender fire punkter til dronen og venter på, at den er landet. Et script, der starter simulator, drone og program, og som lukker alt igen bagefter. Et Python-script, der læser PX4's log og tegner ruten.

**Færdig når:** `scripts/run --mission square --seed 1` laver en mappe med en log, en tegning af ruten og en `result.json`, hvor der står, at dronen er landet, og hvor langt den højst var fra firkantens linjer (forventet under 2 m, og målt efter dronens sande position). Det skal lykkes fem gange i træk.

**Risiko:** Dronen nægter at starte motorerne, fordi den savner GPS eller forbindelse. **Plan B:** Vent på, at MAVSDK melder den klar, og læs årsagen i PX4's udskrift. Slå ikke sikkerhedstjek fra uden at skrive hvorfor.

*Fase 0 og 1 hører sammen og er lavet til at kunne nås samme dag.*

## Fase 2: Fra billede til sted på jorden

**Mål:** Man kan pege på en prik i et billede og få at vide, hvor på jorden den er.

**Det bygges:** Vores egen kopi af dronen med et smallere kamera (50 grader i stedet for 99,7). En optager, der gemmer billeder med tid. Dronens position og hældning hentes fra PX4's log, som både har den sande og den, dronen selv tror, og regnes om til det, `vision/geometry.py` bruger. En mark med fire farvede mærker på kendte steder.

**Færdig når:** `scripts/run --world markers --seed 1` viser fejlen i meter for hvert mærke. Forventet: under 0,3 m med den sande position og under 2 m med dronens egen.

**Risiko:** Akserne er byttet om, så alt ligger spejlvendt. **Plan B:** De fire mærker har hver sin farve og ligger skævt, så fejlen kan ses med det samme.

## Fase 3: Dronen leder systematisk

**Mål:** Dronen flyver frem og tilbage over en mark på 200 × 200 m, så hver plet er set.

**Det bygges:** Banerne i C++, med `vision/tracks.py` som facit. Et kort over, hvad kameraet har dækket på turen.

**Færdig når:** `scripts/run --world field --mission search --seed 1` viser 100 % dækning af marken. I 40 m højde med 28 m mellem banerne er der 8 baner og 1.796 m at flyve. Ved 4 m/s er det 449 sekunder plus tid til at bremse og vende. Den målte tid må højst være 25 % over.

**Risiko:** Striber uden dækning ved kanterne, når dronen krænger. **Plan B:** Tættere baner.

## Fase 4: Dronen finder én person på marken

**Mål:** Den første hele tur: let, søg, find, meld stedet, land.

**Det bygges:** Metoden, der finder farver, som skiller sig ud fra omgivelserne (RX, `vision/finding.py`), sat til at køre, mens dronen flyver, og skrive fund med position. Marken får græs og nogle ting, der kan snyde, for eksempel sten og en bænk. Personen har forskelligt tøj fra seed til seed.

**Færdig når:** `scripts/evaluate --world field --seeds 0-19` viser mindst 18 ud af 20 fundet, medianfejl under 2 m og højst én falsk alarm pr. tur. Der ligger en video af én tur med seed-nummer.

**Risiko:** Metoden finder skygger og sten. **Plan B:** Krav til størrelsen, som er kendt, når højden er kendt. Hjælper det ikke, så prøv en færdig personfinder (se fase 9).

**Set i regnedelen:** RX finder næsten ingen med sort, brun eller grøn jakke, heller ikke på en åben mark. Er tøjet tilfældigt, kan 18 ud af 20 ikke nås. Når fase 4 begynder, skal kravet derfor enten gælde de farver, der skiller sig ud, eller metoden skiftes. Skriv valget i `DECISIONS.md`.

*Her er den første version, man kan vise frem.*

---

## Fase 5: En skov fra et tal

**Mål:** Et seed og en tæthed giver altid den samme skov, og vi ved, hvor meget af personen man kan se.

**Det bygges:** Et Python-program, der skriver en Gazebo-verden med fyr og eg i forskellig størrelse, skovbund, sten og en person. Træerne bruger de samme få modeller igen og igen, ellers bliver det for tungt. En måling af, hvor stor en del af personen der er synlig i hvert billede. Et kamera, der kan flyttes langs en linje uden at flyve. Så tager en skov kort tid i stedet for en hel flyvning.

**Færdig når:** To kørsler af `scripts/make-forest --density 300 --seed 7` giver nøjagtig samme fil. En tegning viser, hvor meget af personen der er synlig ved 0, 100, 200, 300, 400 og 600 træer pr. hektar, mindst 30 skove for hver. Der er set på billeder fra hver tæthed.

**Risiko:** For langsomt med mange træer. **Plan B:** Mindre skov (60 × 60 m er nok til kernen) og færre slags træer.

## Fase 6: Kernen: ét billede, mange stemmer eller ét samlet billede

**Mål:** Et ærligt svar på, hvad der finder personen bedst, når skoven bliver tættere.

**De tre metoder** får de samme billeder, taget for hver meter langs en linje på 48 m i 40 m højde. Personen ligger i midterfeltet på 20 × 37 m, hvor hvert sted er med i omkring 28 billeder:

- **A:** Led i hvert billede for sig.
- **B:** Led i hvert billede, og læg point sammen for hvert sted på jorden.
- **C:** Læg billederne oven på hinanden på jorden, og led så én gang.

Alle tre er bygget i regnedelen og bruger den samme RX-metode. De bliver sammenlignet ved det samme antal falske alarmer, højst én pr. hektar. Grænsen for hver metode findes på seed under 1000.

**Først en lille prøve:** 40 skove med 300 træer pr. hektar. Kig på de samlede billeder. Ligner de noget, og er personen tydeligere i C end i A?

**Så den rigtige måling:** `scripts/compare --densities 0,100,200,300,400,600 --seeds 1000-1099`. Den laver en kurve for hver metode med usikkerhed, og forskellen mellem metoderne på de samme skove.

**Færdig når:** Kurverne og tabellen findes, og en ny kørsel giver de samme tal. Resultatet er godkendt, uanset hvem der vinder.

**Beslutningen, skrevet på forhånd:** Dronen bruger den metode, der finder flest ved 300 og 400 træer pr. hektar. Er forskellen til B mindre end usikkerheden, vælges B, fordi den er nemmest at forklare og tåler bedst, at positionen er lidt forkert.

**Risiko:** C hjælper ikke. **Plan B:** Så er B eller A svaret, og projektet handler om, hvorfor det samlede billede ikke hjalp. Et forskningshold har selv fundet, at B kan slå C, så det er et muligt udfald. Se `docs/research/05-se-gennem-traeerne.md`.

**Set i regnedelen:** I den tegnede skov var C ikke målbart bedre end B, og A tabte stort, så snart 0,5 % af bladene var blege. Kig efter, om simulatorens kroner har noget i sig, der skiller sig ud, for det afgør, om A eller B er bedst. Se `docs/resultater/regnedelen.md`.

## Fase 7: Hele turen i skoven

**Mål:** Den valgte metode virker, når dronen faktisk flyver, og vi ved, hvornår den ikke gør.

**Det bygges:** Søgeturen fra fase 3 og 4 over skoven med metoden fra fase 6. Så én ting ad gangen: dronens egen position i stedet for den sande, vind, svagt lys, to og tre personer, lavt batteri og mistet forbindelse.

**Færdig når:** `scripts/evaluate --world forest --density 300 --seeds 2000-2029` viser hvor mange der blev fundet, tid til fund, falske alarmer og fejl i meter, og der er en tabel med én række for hvert problem. Ved lavt batteri og ved mistet forbindelse lander dronen i alle ture.

**Risiko:** Dronens egen position er for upræcis til at lægge billeder sammen. **Plan B:** Flyt billederne på plads efter hinanden, eller brug B. Skriv, hvor stor fejlen må være. I regnedelen virkede det første ved 300 træer, men ikke ved 600 (`docs/forsoeg.md`).

---

## Fase 8: Jordstationen

**Mål:** En skærm, hvor man ser kortet, ruten, kameraet og fundene, mens dronen flyver.

**Det bygges:** En side i React på dansk, der læser mappen fra en tur. Et lille Python-program viser mappen på `localhost`, og siden spørger efter nye linjer én gang i sekundet. Den kan vise en tur live og afspille en gammel. Et klik på et fund viser billedet og det samlede billede ved siden af hinanden. Designet er enkelt, med skrifttypen Geist.

**Færdig når:** En optaget tur kan afspilles fra start til landing, og de fund, siden viser, er de samme som i `finds.jsonl`. Siden kan bruges med tastatur.

**Risiko:** Den vokser. **Plan B:** Kun afspilning, ikke live.

## Fase 9: Rigtige billeder og en trænet model

**Mål:** Se, om svaret fra fase 6 også holder uden for simulatoren.

1. **Rigtige billeder (anbefales).** 20 sæt med 10 farvebilleder hver, taget over rigtig skov af forskerne bag metoden (361 MB, CC BY). Kør A, B og C på dem, og skriv, hvad der sker. 20 sæt er få, så det er et eksempel og ikke et bevis.
2. **Trænet model (ekstra).** Træn RF-DETR Nano videre på en del af NOMAD, som er dronebilleder af folk, der delvis er skjult, og på vores egne billeder. Det sker på Kaggles gratis grafikkort. Mål på begge slags billeder hver for sig, og på personer, modellen ikke har set.

**Færdig når:** Del 1 har en tabel og billeder. Del 2, hvis den laves, har den samme sammenligning som fase 6 med den nye model.

**Risiko:** Kaggle eller NOMAD er ikke til at få fat i. **Plan B:** Brug RF-DETR, som den er, uden træning, eller bliv ved RX. Kernen er allerede på plads.

## Fase 10: Tallene, videoen og teksten

**Mål:** En fremmed forstår på to minutter, hvad der er lavet, og hvad der ikke er.

**Det laves:** Alle endelige tal køres forfra med én kommando. En video på højst 90 sekunder fra rigtige ture. `README.md` skrives om til det, der virker. En kort tekst til en projektside med et afsnit om, hvad der ikke virkede.

**Færdig når:** `scripts/reproduce` giver de samme tal, som står i `README.md`.

---

## Ekstra, kun hvis der er lyst

- Dronen flyver tilbage over et usikkert fund og kigger igen.
- Søgning i en voksende firkant ud fra det sted, personen sidst blev set.
- Bakket terræn.
- Varmekamera. Gazebo har et, og forskningen viser, at varme hjælper meget. Men så er spørgsmålet et andet, for projektet handler om et almindeligt kamera.
