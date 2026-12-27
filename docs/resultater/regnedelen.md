# Regnedelen: hvad finder flest i den tegnede skov?

Kørt 2026-12-25. Skoven er vores egen enkle tegning (`vision/simple_forest.py`). Den er ikke Gazebo, ikke Webots og ikke et foto. Hvad den udelader, står nederst.

## Kort svar

- **På en åben mark er de tre metoder lige gode.**
- **C (billederne lagt sammen først) var ikke målbart bedre end B (fundene lagt sammen) i noget af det, vi prøvede.** Ved 200–600 træer pr. hektar fandt C 3–10 procentpoint færre end B.
- **A (hvert billede for sig) svinger mest.** I en skov med pæne, grønne kroner fandt A mindst lige så mange som B. Fik kronerne 0,5–5 % blege blade, faldt A fra 48 % til 10–22 %, mens B blev på 36–44 %.
- **C tåler mindst, at dronen tager fejl.** Er hældningen 1 grad forkert fra billede til billede, finder C 19 %, mens A finder 46 % og B 42 %.
- **Tøjet betyder mere end metoden.** Ingen af dem finder ret mange med sort, brun eller grøn jakke.

B er altså det sikreste valg indtil videre. Den var højst 13 procentpoint efter den bedste, hvor A var op til 32 efter, da kronerne fik blege blade. Og den tåler fejl på op til 1 m og 1 grad. Det er ikke, hvad vi ventede. Et lille regnestykke i `docs/research/05-se-gennem-traeerne.md` pegede på C.

## Når skoven bliver tættere

![Andel fundne ved 0 til 600 træer pr. hektar](../billeder/taethed.png)

| Træer pr. hektar | Skjult jord | A | B | C | Falske alarmer pr. hektar (A / B / C) |
|---|---|---|---|---|---|
| 0 | 0 % | 69 % (59–77) | 68 % (58–76) | 68 % (58–76) | 0,8 / 0,9 / 1,9 |
| 100 | 19 % | 65 % (55–74) | 59 % (49–68) | 55 % (45–64) | 1,5 / 0,9 / 1,1 |
| 200 | 34 % | 58 % (48–67) | 50 % (40–60) | 43 % (34–53) | 2,0 / 1,4 / 1,5 |
| 300 | 48 % | 48 % (38–58) | 39 % (30–49) | 35 % (26–45) | 1,9 / 1,1 / 1,4 |
| 400 | 58 % | 44 % (35–54) | 31 % (23–41) | 28 % (20–37) | 1,6 / 1,1 / 1,4 |
| 600 | 73 % | 40 % (31–50) | 31 % (23–41) | 21 % (14–30) | 1,4 / 1,4 / 1,4 |

100 skove pr. række (seed 1000–1099). Tallene i parentes er 95 %-intervaller. De er kørt én gang. Grænsen for hver metode er sat på seed 0–199, så den dér gav højst én falsk alarm pr. hektar. Intervallerne tager ikke højde for, at grænsen også er usikker. I de nye skove blev det 0,8–2,0, fordi 100 skove kun er 7,4 hektar, altså 6–15 falske alarmer i alt.

De tre metoder har søgt i de samme skove, så forskellen kan måles skov for skov. I procentpoint:

| Træer pr. hektar | B minus A | C minus A | C minus B |
|---|---|---|---|
| 0 | −1 (−4 til +2) | −1 (−4 til +2) | 0 |
| 100 | −6 (−11 til −2) | −10 (−17 til −3) | −4 (−10 til +2) |
| 200 | −8 (−14 til −2) | −15 (−23 til −7) | −7 (−13 til −2) |
| 300 | −9 (−16 til −3) | −13 (−20 til −6) | −4 (−8 til −1) |
| 400 | −13 (−20 til −6) | −16 (−24 til −8) | −3 (−8 til +1) |
| 600 | −9 (−17 til −2) | −19 (−28 til −10) | −10 (−16 til −5) |

`python3 vision/table.py docs/resultater/justering.jsonl docs/resultater/maaling.jsonl`

**Kontrol af rækkefølgen, lavet bagefter.** A gav flere falske alarmer end B i de nye skove, så noget af forspringet er købt. Hvis grænserne i stedet sættes på de endelige skove selv, så alle tre giver præcis lige mange, bliver forskellene:

| Træer pr. hektar | B minus A | C minus A | C minus B |
|---|---|---|---|
| 0 | −2 (−5 til 0) | −3 (−7 til 0) | −1 (−3 til 0) |
| 100 | −4 (−9 til 0) | −9 (−16 til −2) | −5 (−11 til 0) |
| 200 | −9 (−16 til −2) | −16 (−25 til −8) | −7 (−13 til −2) |
| 300 | −2 (−8 til +3) | −7 (−13 til −1) | −5 (−9 til −1) |
| 400 | −4 (−11 til +3) | −8 (−16 til 0) | −4 (−9 til 0) |
| 600 | −5 (−12 til +2) | −15 (−24 til −6) | −10 (−16 til −5) |

C er stadig sidst. Forskellen mellem A og B er kun sikker ved 200, så man kan ikke sige, at A er bedre end B i de tætte skove. `python3 vision/table.py docs/resultater/maaling.jsonl docs/resultater/maaling.jsonl`

## Hvorfor taber C her?

Del skovene efter, hvor meget af personen man kan se i det *bedste* af billederne:

| Synligt i det bedste billede | Skove | A | B | C |
|---|---|---|---|---|
| 0–25 % | 27 | 19 % | 0 % | 0 % |
| 25–50 % | 37 | 54 % | 19 % | 0 % |
| 50–75 % | 42 | 40 % | 17 % | 0 % |
| 75–100 % | 394 | 54 % | 50 % | 46 % |

I 394 af 500 skove er der mindst ét billede, hvor tre fjerdedele af personen eller mere kan ses. Så er ét godt billede nok. C blander det med de billeder, hvor personen er skjult, og farven bliver svagere. I de 106 skove, hvor personen aldrig er rigtig synlig, fandt C ingen. Et stykke af en blå jakke i ét billede kan være nok til A, men forsvinder i gennemsnittet.

## Tøjet

| Jakke | Skove | A | B | C |
|---|---|---|---|---|
| blå | 75 | 99 % | 81 % | 71 % |
| hvid | 60 | 95 % | 75 % | 57 % |
| gul | 70 | 80 % | 67 % | 59 % |
| rød | 55 | 49 % | 40 % | 35 % |
| grå | 45 | 49 % | 49 % | 44 % |
| brun | 50 | 12 % | 10 % | 8 % |
| grøn | 60 | 10 % | 7 % | 10 % |
| sort | 85 | 8 % | 5 % | 6 % |

Alle skove med træer (100–600 pr. hektar). Den samme person ligger i fem skove med hver sin tæthed, så rækkerne hviler på 9–17 forskellige personer og ikke på 45–85. Rød er lavere, end man skulle tro. Det skyldes nok, at skovbunden er brun og selv har en del rødt i sig.

## Når dronen tager fejl

![Andel fundne, når positionen er forkert](../billeder/positionsfejl.png)

300 træer pr. hektar. Fejlen er ny og tilfældig i hvert billede, og tallet er standardafvigelsen. Dronens sande position er den samme som før. Det er kun det, beregningen tror, der er forkert.

| Fejl | A, 3 m | B, 3 m | C, 3 m | A, 8 m | B, 8 m | C, 8 m |
|---|---|---|---|---|---|---|
| ingen | 48 % | 39 % | 35 % | 50 % | 39 % | 39 % |
| position 0,1 m | 48 % | 38 % | 35 % | 48 % | 41 % | 37 % |
| position 0,25 m | 48 % | 40 % | 33 % | 48 % | 42 % | 36 % |
| position 0,5 m | 48 % | 43 % | 27 % | 48 % | 46 % | 31 % |
| position 1 m | 37 % | 45 % | 22 % | 45 % | 46 % | 23 % |
| position 2 m | 6 % | 6 % | 7 % | 43 % | 41 % | 17 % |
| hældning 0,5 grad | 48 % | 39 % | 26 % | 48 % | 40 % | 29 % |
| hældning 1 grad | 46 % | 42 % | 19 % | 46 % | 42 % | 20 % |
| hældning 2 grader | 12 % | 17 % | 14 % | 44 % | 43 % | 22 % |
| samme 2 m i alle billeder | 45 % | 37 % | 33 % | 45 % | 38 % | 35 % |

100 skove pr. række. Usikkerheden på hvert tal er omkring ±10 procentpoint. `python3 vision/table.py docs/resultater/fejl-justering.jsonl docs/resultater/fejl-maaling.jsonl` giver kolonnerne med 3 m. Med `--within 8` bagefter giver den kolonnerne med 8 m.

**Sådan skal det læses.** Reglen er, at et fund skal ligge højst 3 m fra personen. Ved 2 m fejl falder alle tre til næsten ingenting. Men de kan stadig *se* personen. De melder ham bare flere steder, og meldingerne længere væk end 3 m tæller som falske alarmer. Tæller vi alt inden for 8 m som rigtigt, er A og B næsten, som de var. C er omtrent halveret. Dér er det billedet selv, der er blevet sløret. (8 m blev valgt på øveskovene, før de endelige blev set. Se beslutning 25.)

Fejler alle billeder på samme måde, sker der næsten ingenting. Så passer de stadig sammen indbyrdes, og stedet er bare forskudt.

To ting at tage med til simulatoren: Hældningen er vigtigere, end den lyder, for 1 grad er 0,7 m på jorden. Og skal C bruges, må billederne nok først flyttes på plads efter hinanden. Det er prøvet på øveskovene bagefter: Det hjalp ved 300 træer, men ikke ved 600 (`docs/forsoeg.md`).

**En hældning, dronen kender, gør ingen forskel.** Med næsen 10 grader nede hele vejen og en beregning, der ved det, blev 50 %, 46 % og 40 % fundet (A, B, C) mod 48 %, 39 % og 35 % i vandret. Der var også lidt flere falske alarmer, omkring 2,5 pr. hektar for alle tre, så det er ikke bedre, bare lige så godt. Det er altså ikke hældningen, der koster, men at tage fejl af den. `python3 vision/table.py docs/resultater/naesen-ned-justering.jsonl docs/resultater/naesen-ned-maaling.jsonl`

## Når kronerne selv ligner et fund

I den tegnede skov er kronerne kun grønne og gule. Der er intet i dem, A kan tage fejl af. I en rigtig skov kan solen spejle sig i bladene, og døde grene kan være næsten hvide. Derfor prøvede vi at gøre nogle få af bladene næsten hvide:

| Blege blade | A | B | C | B minus A | C minus B | Falske alarmer pr. hektar (A / B / C) |
|---|---|---|---|---|---|---|
| ingen | 48 % | 39 % | 35 % | −9 (−16 til −3) | −4 (−8 til −1) | 1,9 / 1,1 / 1,4 |
| 0,5 % | 10 % | 42 % | 36 % | +32 (+23 til +42) | −6 (−11 til −2) | 0,9 / 1,6 / 2,0 |
| 2 % | 19 % | 44 % | 37 % | +25 (+16 til +35) | −7 (−13 til −1) | 1,6 / 1,2 / 1,9 |
| 5 % | 22 % | 36 % | 38 % | +14 (+6 til +22) | +2 (−6 til +10) | 1,9 / 0,3 / 2,0 |

A falder til under det halve, for en bleg klump i ét billede er nok til en falsk alarm, og grænsen må op. B og C mærker næsten ingenting, for klumpen ligger et nyt sted på jorden i hvert billede og forsvinder i gennemsnittet. 0,5 % er værre for A end 5 %. Det er nok, fordi RX giver et højere tal, jo sjældnere en farve er.

Ved 5 % er C et par point over B, men B gav kun 2 falske alarmer og C 15. Sættes grænserne, så de giver lige mange, er det B 40 % og C 33 %.

100 skove med 300 træer pr. hektar i hver række (seed 1000–1099). Grænserne er fra seed 0–99, undtagen den første række, som er fra tabellen øverst. `python3 vision/table.py docs/resultater/blege-blade-justering.jsonl docs/resultater/blege-blade-maaling.jsonl` giver rækken med 2 %. De to andre hedder `blege-blade-halv-` og `blege-blade-fem-`. De blev lagt til, efter at vi havde set resultatet med 2 %, for at se, om det kun gjaldt det ene tal.

## Kontrol: en skov uden en person

100 skove med 300 træer pr. hektar og ingen person (seed 200–299) gav 10, 15 og 15 falske alarmer for A, B og C. Med en person i skoven var det 14, 8 og 10. Niveauet er altså det samme, og der er ikke tegn på, at noget andet end personen selv, for eksempel en skygge, røber stedet. `python3 vision/table.py docs/resultater/justering.jsonl docs/resultater/uden-person.jsonl` viser det pr. hektar: 1,4 / 2,0 / 2,0.

## Hvad tallene ikke siger

- **Skoven er tegnet.** Den har ingen stammer og grene, ingen buske, bakker eller dis, og bladene står stille. Kameraet har ingen linsefejl og ingen bevægelsessløring. Skyggerne er enklere end i virkeligheden.
- **Hvor mange der bliver fundet, afhænger af skovbunden.** Vi har selv valgt antallet af sten og jakkernes farver. Rækkefølgen mellem metoderne er mere værd end procenterne.
- **Rækkefølgen kan være en anden i en rigtig skov.** Artikler med varmekamera finder, at det samlede billede er langt bedre end enkeltbilleder. Det passer med prøven med blege blade, hvor A også taber. En af artiklerne finder også, at B slår C. Se `docs/research/05-se-gennem-traeerne.md`.
- **C kan måske gøres bedre,** for eksempel ved kun at bruge de billeder, hvor stedet ikke er dækket af blade. Det er ikke prøvet. At flytte billederne på plads efter hinanden er kun prøvet på øveskove. Det fjerner det meste af tabet ved forkert position ved 300 træer, men løfter ikke C over B (`docs/forsoeg.md`).
- Billederne er 640 × 480, det halve af planen.

## Kør det igen

Grænserne og tallene kommer fra filerne i denne mappe, og tabellerne laves på et sekund. Filerne selv tager omkring to en halv time at lave forfra med tre processer (PowerShell, fra projektmappen):

```
python3 vision/compare.py --densities 0,100,200,300,400,600 --seeds 0-199 --out docs/resultater/justering.jsonl
python3 vision/compare.py --densities 0,100,200,300,400,600 --seeds 1000-1099 --out docs/resultater/maaling.jsonl
python3 vision/compare.py --densities 300 --seeds 0-199 --errors all --out docs/resultater/fejl-justering.jsonl
python3 vision/compare.py --densities 300 --seeds 1000-1099 --errors all --out docs/resultater/fejl-maaling.jsonl
python3 vision/compare.py --densities 300 --seeds 200-299 --no-person --out docs/resultater/uden-person.jsonl
python3 vision/compare.py --densities 300 --seeds 0-99 --nose-down 10 --out docs/resultater/naesen-ned-justering.jsonl
python3 vision/compare.py --densities 300 --seeds 1000-1099 --nose-down 10 --out docs/resultater/naesen-ned-maaling.jsonl
python3 vision/compare.py --densities 300 --seeds 0-99 --pale-share 0.02 --out docs/resultater/blege-blade-justering.jsonl
python3 vision/compare.py --densities 300 --seeds 1000-1099 --pale-share 0.02 --out docs/resultater/blege-blade-maaling.jsonl
python3 vision/compare.py --densities 300 --seeds 0-99 --pale-share 0.005 --out docs/resultater/blege-blade-halv-justering.jsonl
python3 vision/compare.py --densities 300 --seeds 1000-1099 --pale-share 0.005 --out docs/resultater/blege-blade-halv-maaling.jsonl
python3 vision/compare.py --densities 300 --seeds 0-99 --pale-share 0.05 --out docs/resultater/blege-blade-fem-justering.jsonl
python3 vision/compare.py --densities 300 --seeds 1000-1099 --pale-share 0.05 --out docs/resultater/blege-blade-fem-maaling.jsonl
python3 vision/figures.py density docs/resultater/justering.jsonl docs/resultater/maaling.jsonl docs/billeder/taethed.png
python3 vision/figures.py errors docs/resultater/fejl-justering.jsonl docs/resultater/fejl-maaling.jsonl docs/billeder/positionsfejl.png
```

Forsøget med at lægge billederne på plads er to kørsler, der er sat sammen til `lagt-paa-plads.jsonl`. De tog omkring 10 og 6 minutter:

```
python3 vision/compare.py --densities 300 --seeds 0-99 --errors "none,position 0.5 m,tilt 1 deg" --line-up --out a.jsonl
python3 vision/compare.py --densities 600 --seeds 0-49 --errors "none,position 0.5 m,tilt 1 deg" --line-up --out b.jsonl
```

De andre er lavet i bidder på 50 skove og sat sammen bagefter. Hver linje i filerne er en skov og en slags fejl med de fem stærkeste steder for hver metode og afstanden til personen.
