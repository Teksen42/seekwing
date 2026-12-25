# Beslutninger

Ny beslutning: ny række nederst. En gammel rettes ikke. Skriv i stedet en ny, der afløser den.

| # | Dato | Beslutning | Begrundelse |
|---|---|---|---|
| 1 | 2026-12-25 | Alt er simuleret. | Ingen drone at købe, ingen tilladelser, og vi kender det rigtige svar i hver eneste skov. |
| 2 | 2026-12-25 | PX4 v1.18.0 og Gazebo Harmonic på Ubuntu 24.04 i WSL2. | Det er den kombination, PX4 selv bygger og tester. Ubuntu 26.04 er ikke støttet endnu. Harmonic får rettelser til 2029. |
| 3 | 2026-12-25 | PX4 bygges fra kildekoden på et fast versionsmærke. | Der ligger ingen færdig Gazebo-pakke ved udgivelsen 1.18.0. Docker-udgaven findes, men er endnu et lag at forklare. Den er plan B. |
| 4 | 2026-12-25 | MAVSDK i C++ og ikke ROS 2. | Vi skal sende en rute og læse status. Det er få linjer med MAVSDK. ROS 2 giver sit eget byggesystem, beskedsystem og en bro til Gazebo, og intet i planen kræver det. Prisen er, at projektet ikke viser ROS 2, som mange robotfirmaer bruger. |
| 5 | 2026-12-25 | C++ til flyvning og søgning, Python til billeder, verdener og målinger. | Styringen er et program, der skal reagere til tiden, og her giver C++ mening. Billeddelen handler om at prøve sig frem, og Gazebos kamera kan læses direkte fra Python. |
| 6 | 2026-12-25 | Dronen flyver en rute, som er lagt op på forhånd (Mission), ikke styret punkt for punkt (Offboard). | Søgningen er kendt, før dronen letter. PX4 flyver videre, selv om vores program går ned, og et mistet signal er en situation, PX4 selv har regler for. |
| 7 | 2026-12-25 | Programmerne taler sammen gennem filer i én mappe pr. tur. | En tur kan afspilles, undersøges og måles igen uden at flyve. Ingen server, database eller kø. |
| 8 | 2026-12-25 | Eget kamera med 50 graders synsvinkel, 1280 × 960, ét billede for hver meter. | PX4's eget kamera har 99,7 grader. I 40 m højde er en liggende person så kun 23 pixel lang og ses skråt ind under træerne i kanten. Med 50 grader er det 58 pixel. |
| 9 | 2026-12-25 | Kernen er sammenligningen af A, B og C, og ikke at metode C skal vinde. | Forskningen peger i begge retninger (se `docs/research/05-se-gennem-traeerne.md`). Et projekt, der kun lykkes, hvis C vinder, er skrøbeligt. |
| 10 | 2026-12-25 | Den første metode er RX, som finder farver, der skiller sig ud. | Den er få linjer, skal ikke trænes, kan forklares på en tavle og bruges i forskningen på området. En trænet model kommer først i fase 9, så kernen ikke afhænger af et lånt grafikkort. |
| 11 | 2026-12-25 | Trænet model: RF-DETR Nano. Ultralytics YOLO bruges ikke. | RF-DETR Nano er Apache-2.0. YOLO fra Ultralytics er AGPL-3.0 og ville binde hele projektet, hvis det blev offentligt. |
| 12 | 2026-12-25 | Datasættet er NOMAD og ikke ForestPersons. | NOMAD er optaget fra drone på 10–90 m afstand, siger hvor meget af personen der er synlig, og er CC BY 4.0. ForestPersons er fotograferet 1,5–2 m over jorden, altså ikke oppefra, og må ikke bruges kommercielt. |
| 13 | 2026-12-25 | Billederne til fase 6 tages med et kamera, der flyttes uden at flyve. | En hel tur tager omkring otte minutter i simulatoren. Der skal bruges 600 skove. Fase 7 kontrollerer bagefter, at en rigtig flyvning giver det samme. |
| 14 | 2026-12-25 | Metoden fra Linz skrives fra bunden ud fra artiklerne. | Deres kode har en licens, der kun tillader ikke-kommerciel brug. Regnestykket er kort, og vi skal kunne forklare det. |
| 15 | 2026-12-25 | Kildekoden ligger i OneDrive. PX4, byggefiler, billeder og data ligger i Linux-mappen. | At bygge gennem `/mnt/c` er langsomt, og OneDrive skal ikke synkronisere byggefiler og billeder. |
| 16 | 2026-12-25 | Ingen LICENSE-fil. | Projektet er privat, og uden licens har andre ingen ret til at bruge det. Skal det være offentligt, vælges licensen dér, efter et tjek af alt det, andre har lavet. |
| 17 | 2026-12-25 | Navnet står kun i `README.md` og `START_HER.md`. | Det er et arbejdsnavn og kan blive skiftet. |
| 18 | 2026-12-25 | **Åben: med eller uden Linux?** Vejene er PX4 og Gazebo i WSL2 (beslutning 2 og 3) eller Webots direkte på Windows. Anbefaling: Webots, prøvet af på én aften, før der bygges mere. | Det centrale spørgsmål er ens på begge veje. Webots er ét installationsprogram, og dronen kan ses i et vindue. Prisen er PX4, Gazebo og Linux. Se `docs/research/10-uden-linux.md`. Når valget er taget, skrives svaret i en ny række. |
| 19 | 2026-12-25 | Alt, der er ren beregning, bygges før simulatoren og prøves på vores egen enkle tegning af en skov. | Det er det samme på begge veje. Metoderne kan prøves nu, og fejl i regnestykket bliver ikke forvekslet med fejl i simulatoren. Tegningen er ikke Gazebo, og dens tal erstatter ikke fase 6. |
| 20 | 2026-12-25 | Regnedelen bruger kun NumPy og Pillow, og prøverne bruger `unittest`. | Det var, hvad der lå på computeren. OpenCV og pytest har ikke manglet. pytest kan køre de samme prøver. |
| 21 | 2026-12-25 | Tegningens billeder er 640 × 480 og tages for hver anden meter. Planen siger 1280 × 960 og hver meter. | Fart. På 57 skove ved både 300 og 600 træer var forskellen mellem hver og hver anden meter højst 2 procentpoint for alle tre metoder (se `docs/forsoeg.md`). Halv opløsning er ikke prøvet mod hel. |
| 22 | 2026-12-25 | RX sammenligner en farve med gennemsnittet af de nærmeste 3 m og ikke med hele billedet. | Prøvet på skove under seed 1000. Den fandt lige så mange eller flere for A og B, og hjalp C i tre af fire skovtyper. Alle tre metoder bruger den samme. |
| 23 | 2026-12-25 | B lægger point sammen som et gennemsnit. | At tælle billeder over en grænse blev også prøvet med fire grænser. Den bedste fandt færre ved 300 træer og det samme ved 600. |
| 24 | 2026-12-25 | Hver metode får en grænse for hver tæthed og hver slags fejl. | Reglen i `docs/research/04-maaling.md` siger højst én falsk alarm pr. hektar, men ikke om det gælder hver tæthed. Med én fælles grænse ville metoderne have forskelligt antal falske alarmer ved den samme tæthed. |
