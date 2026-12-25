# Sådan måler vi

Skrevet 2026-12-25. Reglerne ligger fast, før der er resultater. Ændres de, skal det stå i `DECISIONS.md` med en grund.

## Hvad der måles

| Mål | Betyder |
|---|---|
| Andel fundet | meldt højst 3 m fra personen |
| Falske alarmer pr. hektar | meldte steder længere væk, delt med det areal, der er set |
| Fejl i meter | afstand mellem meldt og sandt sted, kun for dem, der er fundet. Median og den værste tiendedel |
| Tid til fund | fra start til den første rigtige melding. Ture uden fund tælles med som "ikke fundet" og smides ikke ud |
| Synlig andel | hvor meget af personen man kan se i det bedste billede |

Det rigtige svar kommer fra simulatoren. Personens sande sted må kun læses af det program, der giver point. Koden, der leder, må ikke kunne se det.

## Fair sammenligning

En metode kan altid finde flere ved at råbe op oftere. Derfor får hver metode sin egen grænse, sat så den højst giver én falsk alarm pr. hektar på seed 0–199. Grænsen låses, og så måles der på seed 1000 og op.

A, B og C får de samme billeder af de samme skove. Så kan man se på forskellen skov for skov, og det kræver færre skove end at sammenligne to gennemsnit.

Med A har dronen mange billeder at finde personen i. A tæller som fundet, hvis bare ét billede går over grænsen. Alle de falske alarmer fra alle billederne tæller også, efter at gentagelser på samme sted er slået sammen.

## Usikkerhed

Én skov er én måling. 28 billeder af den samme skov er ikke 28 målinger.

For en andel bruges Wilsons interval. For *k* fundne ud af *n* med p = k/n og z = 1,96:

```
midte  = (p + z²/2n) / (1 + z²/n)
halv   = z · √(p(1−p)/n + z²/4n²) / (1 + z²/n)
```

| Fundet | Andel | Interval (95 %) |
|---|---|---|
| 24 af 30 | 80 % | 63–90 % |
| 80 af 100 | 80 % | 71–87 % |

For forskellen mellem to metoder trækkes skove tilfældigt med tilbagelægning 10.000 gange (bootstrap), og forskellen regnes hver gang.

Er 100 skove nok? Hvis C finder 15, som A ikke finder, og A finder 5, som C ikke finder, er forskellen 10 procentpoint med en usikkerhed på omkring 9. 100 skove kan altså lige akkurat vise en forskel på 10 procentpoint. Mindre forskelle skal ikke omtales som forskelle.

## Hvad der sammenlignes med

A er baseline. Desuden laves én kontrol: samme metode på skove uden en person. Den skal give falske alarmer på samme niveau, ellers er der noget i billedet, der røber svaret, for eksempel en skygge, der kun er der, når personen er.

## Problemer, der skal prøves i fase 7

| Problem | Sådan |
|---|---|
| Vind | Gazebos vind, 5 og 10 m/s |
| Svagt lys | solen lavt og svagere |
| Personen delvis skjult | følger af tætheden, vises for hver synlig andel |
| Tøj, der ligner skovbunden | brun og grøn person |
| Lavt batteri, mistet forbindelse | se `02-flystyring.md` |
| Forkert position | dronens egen i stedet for den sande |

Tøjet er vigtigt. RX finder farver, der skiller sig ud, og må forventes at overse en grøn jakke. Resultatet skal vises for hver slags tøj og ikke kun som et gennemsnit.
