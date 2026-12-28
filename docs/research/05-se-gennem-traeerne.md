# At se gennem træerne

Slået op 2026-12-25. Det her er projektets kerne. Artiklerne er læst, deres kode er ikke brugt.

## Idéen

Dronen tager et billede for hver meter. Alle billeder bliver lagt ned på jorden, så det samme sted på jorden ligger oven på sig selv. Så tager man gennemsnittet.

Personen ligger på jorden og rammer det samme sted hver gang. En gren 10 m oppe gør ikke. Set fra et kamera, der flytter sig 28 m, glider den 9,3 m hen over jorden. Grenen bliver til en svag sløring, og personen bliver stående. Det kaldes airborne optical sectioning, AOS, og kommer fra Johannes Kepler Universität i Linz.

Hvor langt en gren glider: `kameraets flytning · grenens højde / (flyvehøjde − grenens højde)`. Eksempel: 28 · 10 / (40 − 10) = 9,3 m.

Det giver to tommelfingerregler:

- Dronen skal flytte sig så langt, at trækronen glider mindst sin egen bredde. En 6 m bred krone 10 m oppe kræver 18 m. Et billede fra 40 m dækker 28 m i flyveretningen, så det kan lade sig gøre.
- Lave buske glider næsten ikke. Dem kan man ikke se igennem på den måde.

## Hvad forskningen siger

| Artikel | Fund |
|---|---|
| Statistisk model, 2019 [1] | Et samlet billede af 50 billeder giver det meste af gevinsten. Flere hjælper kun lidt. Gevinsten er størst, når omkring halvdelen er skjult. |
| Nature Machine Intelligence 2020 [2] | Varmekamera: 92 % (average precision) på samlede billeder mod 25 % på enkeltbilleder. |
| Science Robotics 2021 [3] | 38 af 42 personer fundet i 17 forsøg i rigtig skov. Varmekamera. 30 billeder i en lige linje er nok. |
| Farvekamera, 2021 [4] | RX på farver: 97 % præcision på samlede billeder mod 42 % på enkelte. De skriver selv, at grønligt tøj nok ikke bliver fundet. |
| Samme gruppe, 2023 [5] | **At lede i hvert billede og lægge fundene sammen var bedre end at lede i det samlede billede.** Målt på varmebilleder i simuleret skov. |

Den sidste artikel er grunden til, at projektet sammenligner tre metoder og ikke to.

## Kan det gøres med et almindeligt kamera og en almindelig computer?

Ja, med forbehold.

**For:** Regnestykket er kort, når man kan gå fra pixel til jord, og det skal bygges alligevel. Det kræver ikke træning eller et stort grafikkort. RX er få linjer. I simulatoren kender vi dronens sande position og kan se, hvor meget metoden tåler. Og der findes rigtige farvebilleder at prøve det på bagefter.

**Imod:**

- De stærkeste tal er fra varmekameraer. En varm krop skiller sig ud. En brun jakke gør ikke.
- Når kronerne er store og tætte med huller imellem, er personen enten helt synlig eller helt væk i det enkelte billede. Så er ét godt billede nok, og det samlede billede bliver kun mere grumset.
- Der er mørkt under tætte træer. Gazebo tegner det lysere, end det er.
- Træerne i Gazebo står stille. Rigtige blade bevæger sig.
- Bladene er flade kort med et billede på. Hullerne mellem dem er derfor ikke som i en rigtig krone.

Derfor er det sammenligningen, der er projektet, og ikke at C skal vinde.

## Et lille regnestykke, før der er bygget noget

Vi lavede et simpelt regnestykke for at se, om idéen overhovedet kan ses med de træer, vi har tænkt os at bruge. **Det er ikke Gazebo.** Det er en flad jord, tegnet ovenfra i Python med omridset af de to træmodeller, enkle skygger, en person i tilfældig farve og dronens position kendt præcist. 10 billeder med 2 m mellem, 40 m højde, RX. Fundet betyder her, at det stærkeste punkt i billedet lå højst 1,2 m fra personen.

| Træer pr. hektar | Skove | Skjult jord | A: et enkelt billede | B: lagt sammen | C: samlet billede |
|---|---|---|---|---|---|
| 100 | 48 | 25 % | 92 % | 96 % (46) | 98 % (47) |
| 200 | 48 | 42 % | 69 % | 73 % (35) | 88 % (42) |
| 400 | 18 | 64 % | 50 % | 56 % (10) | 67 % (12) |

Ved 200 træer var der 7 skove, hvor C fandt personen og B ikke gjorde, og ingen den anden vej. Ved 400 blev kørslen stoppet før tid, og 18 skove er for få til at sige noget.

**Rettelse samme dag:** Regnedelen er bygget siden, med faste regler og flere skove. Dér er C ikke målbart bedre end B ved nogen tæthed. Se `docs/resultater/regnedelen.md`. Tabellen her står kun, fordi den var grunden til at prøve.

Tallet for A er gennemsnittet over de enkelte billeder. En drone får 10 forsøg, så A er bedre i virkeligheden end her. B blev kun prøvet i enkle udgaver. Regnestykket siger altså, at idéen er værd at prøve, og ikke, at C vinder. Koden er ikke gemt i projektet, og tallene må ikke bruges andre steder. Fase 6 laver det forfra i Gazebo med faste regler.

## Sådan bygges det

1. Lav et gitter på jorden med 3 cm mellem punkterne.
2. For hvert punkt og hvert billede: Hvilken pixel ser det? Det er regnestykket fra `03-soegning-og-geometri.md` baglæns.
3. Hent farven. Tæl kun de billeder med, hvor punktet er inden for kanten.
4. **C:** Tag gennemsnittet af farverne, og kør RX på resultatet.
5. **B:** Kør RX på hvert billede først, og læg så de tal sammen på gitteret. Prøv mindst to måder: gennemsnit og antal billeder over en grænse.

**RX** måler, hvor langt en farve er fra gennemsnitsfarven, når man tager højde for, hvordan farverne normalt varierer. En rød jakke ligger langt fra skovbundens brune og grønne. Gruppen i Linz fandt, at en udgave, der sammenligner med de nærmeste omgivelser, og farver skrevet som HSV virkede bedst i skov [6]. Begynd med den simple.

Lad personen ligge i et andet hjørne af billedet end midten, når koden prøves. Fejl i akserne ses ikke i midten.

## Hvis det ikke virker

- **De samlede billeder er slørede på jorden:** Positionen eller tiden er forkert. Prøv med den sande position og et mærke på jorden først.
- **C er ikke bedre end A:** Så er det svaret. Vis, ved hvilken synlig andel de hver især holder op med at virke. Dronen bruger B.
- **Ingen af dem virker over 200 træer pr. hektar:** Brug en tyndere skov, og sig, hvor grænsen er.

## Rettigheder

Koden fra Linz ligger på GitHub med en licens, der tillader forskning og undervisning, men ikke kommerciel brug [7]. Vi bruger den ikke og henviser til artiklerne. Vi fandt ikke et patent ved søgning på nettet, men patentdatabasen kunne ikke læses, og det er ikke en juridisk undersøgelse. Den skal laves, før nogen tjener penge på metoden.

Deres data må bruges, når man skriver, hvor de kommer fra. Se `06-billeder-og-licenser.md`.

## Kilder

1. https://arxiv.org/abs/1906.06600
2. https://arxiv.org/abs/2009.08835
3. https://arxiv.org/abs/2105.04328
4. https://arxiv.org/abs/2111.06959
5. https://arxiv.org/abs/2304.13590
6. https://arxiv.org/abs/2211.04293
7. https://github.com/JKU-ICG/AOS
