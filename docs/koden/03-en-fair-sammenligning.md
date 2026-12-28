# En fair sammenligning

Sådan bliver fund til de procenter, der står i `docs/resultater/`. Reglerne står i `docs/research/04-maaling.md` og blev skrevet, før der var resultater.

| Funktion | Gør |
|---|---|
| [`compare.py`](../../vision/compare.py) `one_forest` | flyver over én tegnet skov og skriver de stærkeste fund for A, B og C |
| [`scoring.py`](../../vision/scoring.py) `count` | fundet eller ej, og antal falske alarmer, ved en grænse |
| [`scoring.py`](../../vision/scoring.py) `threshold_for` | den laveste grænse, der holder sig under de tilladte falske alarmer |
| [`scoring.py`](../../vision/scoring.py) `wilson` | usikkerheden på en andel |
| [`scoring.py`](../../vision/scoring.py) `difference` | forskellen mellem to metoder på de samme skove, med usikkerhed |
| [`table.py`](../../vision/table.py) `main` | læser øveskove og nye skove og skriver tabellen |

## Hvorfor man ikke bare kan tælle fund

En metode, der peger på hele skoven, finder alle. Den er også ubrugelig. Derfor sammenligner vi kun metoder, der råber lige meget forgæves.

Hver metode giver hvert sted et tal. Vi melder de steder, der ligger over en **grænse**. Et sted højst 3 m fra personen er et fund. Resten er falske alarmer.

Et lille eksempel med fire skove. Hvert sted har sit tal og afstanden til personen:

| Skov | Bedste sted | Næste sted |
|---|---|---|
| 1 | 55 (0,4 m, rigtigt) | 40 (9 m, forkert) |
| 2 | 35 (0,8 m, rigtigt) | 31 (12 m, forkert) |
| 3 | 25 (0,5 m, rigtigt) | 18 (7 m, forkert) |
| 4 | 22 (8 m, forkert) | 12 (0,3 m, rigtigt) |

Må vi have én falsk alarm i alt, sætter vi grænsen lige på den næsthøjeste forkerte, 31, og melder alt derover. Så får vi 55, 35 og den ene falske på 40. To af fire personer er fundet. Må vi slet ikke have nogen, bliver grænsen 40, og kun den første bliver fundet.

Vores regel er højst én falsk alarm pr. hektar. Hver metode får sin egen grænse, fordi deres tal ikke betyder det samme.

## Øve og måle er to ting

Finder man grænsen på de samme skove, som man måler på, snyder man sig selv, for den passer lidt for godt. Derfor bruger vi seed 0–199 til at finde grænsen og seed 1000–1099 til at måle. De sidste er kørt én gang, til allersidst. Bliver en metode ændret bagefter, skal den måles på nye seed.

## Hvor sikkert er tallet?

Finder vi 8 af 10, er det 80 %. Finder vi 80 af 100, er det også 80 %. Men det ene er meget mere usikkert:

| Fundet | 95 %-interval (Wilson) |
|---|---|
| 8 af 10 | 49–94 % |
| 80 af 100 | 71–87 % |

En skov er én måling. De 14 billeder af den samme person er ikke 14 målinger, for de ligner hinanden.

## To metoder på de samme skove

I de 100 tegnede skove med 300 træer pr. hektar fandt A 48 og C 35. Intervallerne er 38–58 % og 26–45 %. De overlapper, så det kunne ligne et tilfælde.

Men de har søgt i de samme skove. Så kan vi se på skovene én for én:

| | C fandt | C fandt ikke |
|---|---|---|
| **A fandt** | 34 | 14 |
| **A fandt ikke** | 1 | 51 |

De 85 skove, hvor de er enige, siger intet om, hvem der er bedst. I de 15 andre vandt A de 14. Computeren trækker nu 100 skove tilfældigt, hvor den samme gerne må komme med flere gange, og regner forskellen ud. Det gør den 10.000 gange. 95 % af svarene ligger mellem 6 og 20 procentpoint i A's favør. Nul er ikke med, så forskellen er der nok. Det hedder **bootstrap**.

## En fælde

I de samme skove fandt B 39, altså 9 færre end A. Men grænserne var sat på øveskovene, og i de nye skove gav A 14 falske alarmer og B kun 8. A råbte altså lidt højere. Sætter man grænserne, så de giver lige mange også her, finder A 41 og B 39. Forskellen på 9 blev til 2, og den kan være et tilfælde.

C bliver ved med at være sidst, også efter den kontrol. Derfor siger vi, at C ikke slår B, og ikke, at A er bedst. Det var også godt: Da vi gjorde 2 % af bladene blege, faldt A fra 48 til 19, og B fandt 44. Alle tallene står i `docs/resultater/regnedelen.md`.
