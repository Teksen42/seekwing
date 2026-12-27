# Hvad finder flest i simulatorens skov?

Målt 2026-12-27. Billederne er fra Gazebo og ikke fra vores egen tegning. Kameraet bliver flyttet langs en linje i 40 m højde, ét billede for hver meter. Ingen drone flyver. Reglerne står i `docs/research/04-maaling.md`, og hvad der tæller som svaret, blev skrevet ned på forhånd i `DECISIONS.md` nr. 55.

## Kort svar

- **A (hvert billede for sig) finder flest: 41 % i gennemsnit ved 300 og 400 træer pr. hektar. B finder 34 % og C 26 %.** Forskellen fra A til B er 7 procentpoint (1 til 14). Dronen bruger derfor A.
- **Forspringet til B er usikkert.** På de 200 øveskove er forskellen 1 point, og over alle 300 skove er den 2 (−2 til +7). Med præcis lige mange falske alarmer i de nye skove er den 5 (−1 til +14). Reglen gælder de nye skove alene, og den siger A. (Det er `table.py` med øveskovene begge steder, med alle 300 begge steder og med de nye begge steder.)
- **C er sidst** ved alle seks tætheder, både i øveskovene og i de nye ved 300 og 400.
- **A vinder på dem, der næsten er skjult.** Er mindre end en fjerdedel synlig i gennemsnit, finder A 33 %, B 9 % og C ingen. Er personen fremme, er de tre lige gode.
- **Tøjet betyder mere end metoden.** Blå, rød og gul jakke bliver fundet i næsten alle skove med A. Sort, brun og grøn bliver næsten aldrig fundet af nogen.

## Når skoven bliver tættere

![Andel fundne ved 0 til 600 træer pr. hektar](../billeder/skov-taethed.png)

| Træer pr. hektar | Skjult for kameraet | A | B | C | Falske alarmer pr. hektar (A / B / C) |
|---|---|---|---|---|---|
| 0 | 0 % | 57 % (47-66) | 57 % (47-66) | 50 % (40-60) | 1,9 / 1,9 / 1,2 |
| 100 | 21 % | 51 % (41-61) | 44 % (35-54) | 38 % (29-48) | 1,2 / 1,4 / 0,9 |
| 200 | 33 % | 43 % (34-53) | 39 % (30-49) | 34 % (25-44) | 0,9 / 1,1 / 1,6 |
| 300 | 45 % | 43 % (34-53) | 35 % (26-45) | 29 % (21-39) | 1,6 / 1,1 / 1,2 |
| 400 | 54 % | 39 % (30-49) | 33 % (25-43) | 23 % (16-32) | 1,5 / 1,4 / 1,5 |
| 600 | 67 % | 35 % (26-45) | 25 % (18-34) | 15 % (9-23) | 2,0 / 1,9 / 1,1 |

100 skove i hver række (seed 1000-1099), målt én gang. I parentes står 95 %-intervallet. Grænserne er sat på 200 andre skove (seed 0-199) ved den samme tæthed, så de dér gav højst én falsk alarm pr. hektar. I de nye skove blev det 0,9 til 2,0, for 100 skove er kun 7,4 hektar.

At kun 57 % bliver fundet helt uden træer, skyldes tøjet, se nedenfor.

## Forskellen i de samme skove

I procentpoint, med 95 %-interval. Grænserne ligger fast her, så intervallerne er lidt for smalle.

| Træer pr. hektar | B minus A | C minus A | C minus B |
|---|---|---|---|
| 0 | 0 (−4 til +4) | −7 (−12 til −2) | −7 (−12 til −2) |
| 100 | −7 (−13 til −2) | −13 (−20 til −7) | −6 (−11 til −2) |
| 200 | −4 (−10 til +2) | −9 (−16 til −2) | −5 (−9 til −1) |
| 300 | −8 (−15 til −1) | −14 (−22 til −6) | −6 (−11 til −2) |
| 400 | −6 (−12 til 0) | −16 (−24 til −8) | −10 (−16 til −5) |
| 600 | −10 (−16 til −5) | −20 (−28 til −13) | −10 (−16 til −5) |

Hovedspørgsmålet, gennemsnittet af 300 og 400, er regnet med nye grænser i hver trækning: B minus A er −7 (−14 til −1), C minus A er −15 (−23 til −7), og C minus B er −8 (−13 til −3).

## Hvad de falske alarmer er

De falske alarmer er buske og sten, som vi selv har lagt i skoven. I tæt skov er det mest buske, og uden træer er det mest hvide sten. Talt for hver metode ved hver tæthed er der 188, og ikke én af dem ligger et sted, hvor der ingenting er.

Kronerne gav ingen. Det var det, der ifølge regnedelen kunne vælte A: få blege blade i kronerne fik A til at falde fra 48 til 10-22 %. Gazebos to træmodeller har ikke noget, der skiller sig ud på den måde. **Svaret gælder altså en skov, hvor kronerne er ensartede.** I en rigtig skov kan solen spejle sig i bladene, og på rigtige billeder fandt B flest (`docs/resultater/rigtige-billeder.md`).

Buskene er vores egne og glatte kugler i én farve. Uden de fund, der ligger på en busk, bliver rækkefølgen den samme, og A's forspring til B vokser til 9 procentpoint (3 til 15). Så er alle de falske alarmer sten.

## Hvornår er A bedst?

Del alle skove med træer efter, hvor meget billederne i gennemsnit viser af personen:

| Personen er synlig | Skove | A | B | C |
|---|---|---|---|---|
| 0-25 % | 117 | 33 % | 9 % | 0 % |
| 25-50 % | 118 | 40 % | 31 % | 13 % |
| 50-75 % | 78 | 49 % | 45 % | 41 % |
| 75-100 % | 187 | 47 % | 51 % | 49 % |

Er personen skjult det meste af tiden, er der måske ét billede, hvor et stykke af jakken kan ses. Det er nok til A. B deler det tal ud på alle billederne, og C blander farven med blade, før der bliver ledt. Den samme person er med i fem tætheder, så det er 100 personer og ikke 500.

## Tøjet

| Jakke | Personer | Skove | A | B | C |
|---|---|---|---|---|---|
| rød | 7 | 35 | 100 % | 97 % | 63 % |
| gul | 11 | 55 | 98 % | 69 % | 60 % |
| blå | 18 | 90 | 92 % | 76 % | 60 % |
| hvid | 9 | 45 | 62 % | 47 % | 40 % |
| grå | 9 | 45 | 16 % | 13 % | 11 % |
| grøn | 20 | 100 | 2 % | 5 % | 3 % |
| brun | 12 | 60 | 2 % | 2 % | 2 % |
| sort | 14 | 70 | 1 % | 4 % | 4 % |

RX spørger, om en farve er sjælden i billedet. Grøn, brun og sort er de almindeligste farver i en skov, også når personen ligger helt frit.

## Den uafhængige gennemgang

Tallene er regnet efter ud fra rådata med anden kode, og de blev de samme. Det viste også det, der står ovenfor om forspringet, og dette:

- Delte man de samme 300 skove tilfældigt i 200 til øvelse og 100 til måling 300 gange, valgte reglen B 277 gange, A 23 gange og C aldrig. De nye skove var tættere om personen end øveskovene (45 % skjult mod 36 % ved 300 træer), og det er dér, A er bedst. Det ligner et tilfælde, for koden er den samme.
- 12 personer blev fundet af A og ikke af B, og 3 omvendt. Uden den stærkeste af dem er nul lige netop med i intervallet.
- 300 og 400 træer er ikke to beviser. Det er de samme personer og de samme træer, bare med flere til.
- Uden falske alarmer på nogen af vores egne ting forsvinder A's forspring helt. Rækkefølgen handler altså om RX over for glatte ting i én farve.

## Det samme mønster som i vores egen tegning

Regnedelens tegnede skov og Gazebos skov er lavet på hver sin måde og har ikke personer til fælles. Alligevel kommer metoderne i samme rækkefølge:

| Gennemsnit ved 300 og 400 træer | A | B | C | B minus A |
|---|---|---|---|---|
| Vores tegning | 46 % | 35 % | 32 % | −11 (−18 til −3) |
| Gazebo | 41 % | 34 % | 26 % | −7 (−14 til −1) |

Også dér skrumper forspringet, når alle får præcis lige mange falske alarmer (−3, fra −13 til +3). `python3 vision/table.py docs/resultater/justering.jsonl docs/resultater/maaling.jsonl` og den samme med `maaling.jsonl` to gange.

## Kontrol: ingen person

100 skove uden nogen person (seed 400-499), med de samme grænser. Hvis noget i skoven røbede personen, for eksempel at der altid er lidt fri plads omkring ham, ville der være færre alarmer her.

| Træer | Falske alarmer pr. hektar A / B / C, med en person | Uden |
|---|---|---|
| 300 | 1,6 / 1,1 / 1,2 | 1,4 / 2,0 / 1,5 |
| 400 | 1,5 / 1,4 / 1,5 | 1,2 / 1,5 / 1,1 |

Det er det samme niveau. En enkelt skov mere eller mindre flytter tallet 0,14. `python3 vision/table.py docs/resultater/skov-justering.jsonl docs/resultater/skov-uden-person.jsonl`

## Hvad tallene ikke siger

- Skoven er simuleret: flad jord, én sol, to træmodeller, sten og buske i én farve og en dukke, der ligger stille.
- Kun fem forskellige billeder af skovbunden går igen i alle skove, så skovene er ikke helt uafhængige.
- Kameraet er præcis dér, hvor vi tror. Hvad der sker, når dronen tager fejl, er målt på rigtige ture i fase 7.
- En grænse på højst én falsk alarm pr. hektar er vores valg.

## Kør det igen

```
scripts/compare --densities 0,100,200,300,400,600 --seeds 0-199 --out docs/resultater/skov-justering.jsonl
scripts/compare --densities 0,100,200,300,400,600 --seeds 1000-1099 --out docs/resultater/skov-maaling.jsonl
scripts/compare --densities 300,400 --seeds 400-499 --no-person --out docs/resultater/skov-uden-person.jsonl
python3 vision/table.py docs/resultater/skov-justering.jsonl docs/resultater/skov-maaling.jsonl
python3 vision/table.py docs/resultater/skov-justering.jsonl docs/resultater/skov-maaling.jsonl --leave-out bush
python3 vision/figures.py density docs/resultater/skov-justering.jsonl docs/resultater/skov-maaling.jsonl docs/billeder/skov-taethed.png
```

De er kørt i bidder og sat sammen bagefter. Hver linje i filerne er en skov ved én tæthed med de fem stærkeste steder for hver metode: tallet, afstanden til personen, nord, øst og hvad der ligger dér.
