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
