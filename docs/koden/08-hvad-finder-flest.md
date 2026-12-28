# Hvad finder flest i skoven?

Hovedmålingen: A, B og C i de samme skove i simulatoren. Metoderne står i `02-tre-maader-at-lede.md` og reglerne i `03-en-fair-sammenligning.md`.

| Funktion | Gør |
|---|---|
| [`compare_simulator.py`](../../vision/compare_simulator.py) `one_seed` | ét seed ved alle tætheder: tager billederne og giver de stærkeste fund for A, B og C |
| [`compare_simulator.py`](../../vision/compare_simulator.py) `what_is_there` | hvad der ligger ved et fund, så de falske alarmer kan forklares |
| [`rig.py`](../../vision/rig.py) `take_pictures` | billederne langs linjen |
| [`table.py`](../../vision/table.py) `main_comparison` | hovedtallet: gennemsnittet af 300 og 400 træer |
| [`scoring.py`](../../vision/scoring.py) `difference_with_new_thresholds` | usikkerheden, når også grænsen er usikker |
| [`compare`](../../scripts/compare) | kører målingen og skriver fundene. `table.py` laver tabellen bagefter |

## Fra tegning til simulator

I `03-en-fair-sammenligning.md` er skoven vores egen tegning. Her laver Gazebo billederne: træer med stamme og grene, skygger og et kamera med støj. Dronen flyver ikke. Vi flytter kameraet fra sted til sted langs en linje på 48 m og tager et billede for hver meter. Det tager få sekunder i stedet for minutter, og vi ved præcis, hvor kameraet var. Så måler vi metoderne og ikke dronen.

## Ét hovedtal, valgt på forhånd

Vi måler ved seks tætheder og sammenligner tre par af metoder. Det er 18 sammenligninger. Et 95 %-interval tager fejl 1 ud af 20 gange. Med 18 af dem er der derfor god chance for, at mindst ét viser en forskel, der ikke er der:

```
chancen for, at alle 18 er rigtige, hvis de er uafhængige: 0,95^18 = 40 %
```

Leder man længe nok i en tabel, finder man altid noget. Derfor skrev vi ét spørgsmål ned, før tallene fandtes: *Hvem finder flest i gennemsnit ved 300 og 400 træer pr. hektar?* Resten af tabellen er til at forstå svaret med.

## Grænsen er også usikker

Grænsen er sat på 200 øveskove, så den giver én falsk alarm pr. hektar. Med 200 andre skove var den blevet lidt anderledes, og så havde metoden fundet lidt flere eller lidt færre. Den usikkerhed skal med.

Her er A ved 300 træer med grænsen sat på to forskellige sæt skove, talt i de samme 100 nye skove:

| Grænsen er sat på | A's grænse | Fundet | Falske alarmer pr. hektar |
|---|---|---|---|
| de 200 øveskove | 65,5 | 43 % | 1,6 |
| de 100 nye skove selv | 77,9 | 40 % | 0,9 |

(Den anden linje er kun et eksempel. At sætte grænsen på de skove, man måler på, er at kende svaret på forhånd. `python3 vision/table.py docs/resultater/skov-maaling.jsonl docs/resultater/skov-maaling.jsonl`)

Derfor trækker computeren nu to gange i hver af de 2.000 omgange: først 200 øveskove, som giver en ny grænse, og så 100 skove, som bliver talt med den grænse.

## Svaret

| Gennemsnit ved 300 og 400 træer | A | B | C |
|---|---|---|---|
| Fundet | 41 % | 34 % | 26 % |
| Forskel til B i procentpoint | +7 (+1 til +14) | | −8 (−13 til −3) |

100 skove ved hver tæthed (seed 1000-1099), grænser fra 200 (seed 0-199). `python3 vision/table.py docs/resultater/skov-justering.jsonl docs/resultater/skov-maaling.jsonl`

Reglen fra før vi målte siger: tag den, der finder flest, men er forskellen til B ikke sikker, så tag B. Nul er ikke med i intervallet, så **dronen bruger A**. Forspringet er usikkert, og det skal siges højt: på øveskovene var A og B lige gode, og regner man på alle 300 skove, er forskellen 2 point og kan være tilfældig. I de nye skove gav A også flere falske alarmer end B (1,6 mod 1,1 pr. hektar), og med lige mange er forspringet 5 point (−1 til +14). Vi følger alligevel reglen. Laver man om på den, når man har set svaret, er den ikke noget værd. At C er sidst, holder hver gang.

## Hvorfor A?

Del skovene efter, hvor meget man i gennemsnit ser af personen:

| Personen er synlig | Skove | A | B | C |
|---|---|---|---|---|
| 0-25 % | 117 | 33 % | 9 % | 0 % |
| 25-50 % | 118 | 40 % | 31 % | 13 % |
| 50-75 % | 78 | 49 % | 45 % | 41 % |
| 75-100 % | 187 | 47 % | 51 % | 49 % |

(100 personer ved 100 til 600 træer pr. hektar.)

I skov 1015 ligger en person med blå jakke. I gennemsnit er 8 % synlig og i det bedste billede 24 %. A finder personen på det ene billede, hvor et stykke af jakken lyser op mellem bladene. B deler det tal ud på 28 billeder, hvor der næsten intet er. C blander først farven med blade, og så er der ikke noget blåt tilbage.

Er personen fremme hele tiden, er de tre lige gode. Så kan det endda hjælpe at lægge sammen, for støj og tilfældigheder går ud mod hinanden. Skov 1026, 1029 og 1082 blev ved 300 træer fundet af B og ikke af A, og dér er personen helt synlig. (Tabellen her er lavet bagefter for at forstå svaret og var ikke en del af reglen. Men den tegnede skov i `docs/resultater/regnedelen.md` viser det samme mønster.)

Ingen af dem finder sort, brun eller grøn jakke i mere end 5 % af skovene. Og de falske alarmer er alle sammen vores egne buske og sten, ikke trækroner.
