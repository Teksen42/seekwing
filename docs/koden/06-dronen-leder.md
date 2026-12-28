# Dronen leder

`finder.py` er dronens søgeprogram. Det kører, mens dronen flyver, og skriver hvert fund ned.

| Funktion | Gør |
|---|---|
| [`finder.py`](../../vision/finder.py) `main` | læser nye linjer fra dronen og kameraet og skriver `finds.jsonl` og `seen.jsonl` |
| [`finder.py`](../../vision/finder.py) `look_for_people` | RX på ét billede |
| [`finder.py`](../../vision/finder.py) `Search` | kandidater og fund. `decide` afgør dem, når stedet er ude af billedet |
| [`spots.py`](../../vision/spots.py) `person_like` | fjerner pletter, der ikke har et menneskes længde og farver |
| [`ground_map.py`](../../vision/ground_map.py) `GroundMap` | kortet over marken med sum og antal for hvert felt |
| [`coverage.py`](../../vision/coverage.py) `seen_share` | hvor stor en del af marken kameraet har set |
| [`evaluate.py`](../../vision/evaluate.py) `main` | flyver mange seed og tæller. Med `--read` laver den tabellen af ture, der er fløjet |

## Frem og tilbage, så alt er set

I 40 m højde er et billede 37 m bredt. Banerne ligger 28 m fra hinanden, så to nabobilleder overlapper med 9 m. Overlappet er en reserve: hælder dronen 5 grader til siden, flytter billedet sig `40 · tan(5°) = 3,5 m`.

```
   |<-- 28 m -->|
   bane 1       bane 2       bane 3
   |  billede 37 m |
        |  billede 37 m |            marken er 200 x 200 m = 8 baner = 1.796 m
                                     ved 4 m/s: 449 sekunder
```

Marken er delt i felter på 1 × 1 m. For hvert felt tæller vi, hvor mange billeder det er med i, med dronens *sande* position. I turen med seed 1 var alle 40.000 felter set, det dårligste i 13 billeder, og søgningen tog 500 sekunder (`scripts/run --world field --mission search --seed 1`). De ekstra sekunder går med at bremse og vende 15 gange.

## Lede, mens den flyver

`finder.py` kører ved siden af flyvningen. For hvert nyt billede:

1. RX giver hver pixel et tal for, hvor meget den skiller sig ud (`02-tre-maader-at-lede.md`).
2. På marken bliver pletter, der ikke kan være et helt menneske, sat til 0. I skoven kan man sjældent se et helt menneske, så dér bliver det sprunget over.
3. Tallene bliver lagt på et kort over marken, der hvor pixlen rammer jorden. Felterne er 10 × 10 cm, og hvert felt husker summen, det højeste tal og antallet af billeder. Marken bruger gennemsnittet (metode B) og skoven det højeste (metode A).
4. Et felt, der har været med i mindst 10 billeder og ligger over grænsen, er en **kandidat**. Når dronen er fløjet forbi, og feltet er ude af billedet, bliver det afgjort: ligger det stadig over grænsen, er det et **fund**. Det bliver skrevet ned med nord og øst. Finderen venter, fordi en busk kan ligne et menneske fra én side og ikke fra en anden, og de sidste billeder skal tælle med.

Metode og grænse står i `SETTINGS` og `TRAINED` i `finder.py`:

| Søger over | Med | Metode | Grænse |
|---|---|---|---|
| mark | RX | B | 35 |
| skov | RX | A | 65,5 |
| begge | den trænede model | A | 0,6543 |

Programmet får kun det, en rigtig drone har: billederne og den position, dronen selv tror på. Facit ligger i en fil, som finderen aldrig åbner. Den bliver først læst bagefter af `measure.py`.

## Hvorfor RX ikke var nok

RX finder alt, der er anderledes. På en mark er det også sten, træstammer, buske og bænke. Men vi kender højden, og derfor kender vi størrelsen på det, vi ser: én pixel er `40 m / 686 = 5,8 cm`. Sådan er tingene bygget (`vision/things.py`):

| Ting | Længde | Farver |
|---|---|---|
| sten | 0,3-1,2 m | én |
| træstamme | 2-5 m | én |
| busk | fem totter, tilsammen 1-2,4 m | én, i flere nuancer |
| bænk | 1,7 m | én, men med dyb skygge under |
| menneske, der ligger ned | 1,7 m | jakke, bukser og hud |

I billedet bliver alting 10-30 cm længere, fordi skyggen og de halve pixler i kanten kommer med: et menneske måler 1,8-2,05 m. Reglen er derfor: 1,45 til 2,25 m lang og mere end én farve. Længden fjerner sten og stammer. Farverne fjerner de fleste buske og bænke, men ikke alle. Prisen er, at reglen kun passer til en, der ligger ned: en siddende person er omkring 1 m lang set oppefra og bliver nok sorteret fra. Det er ikke prøvet.

Reglen er valgt på mark 120-128, og grænsen på mark 100-139. Tallene nedenfor er fra mark 0-19, som finderen ikke er indstillet efter.

## Resultatet

| Mark 0-19 | Fundet | Fejl, median | Fejl, største | Falske alarmer pr. tur | Tid til fund, median |
|---|---|---|---|---|---|
| 20 simulerede ture | 19 (76-99 %) | 0,30 m | 0,46 m | 0,25 | 266 s |

`bash scripts/evaluate --world field --seeds 0-19 --at-once 1 --faster 4 --out FIL`. Tallene for hver tur ligger i `docs/resultater/ture/aaben-mark.jsonl`. Alle 20 ture landede, og hele marken var set i dem alle. Mark 18 er på film i `docs/billeder/mark-18.mp4`.

**Den ene, der ikke blev fundet,** lå på mark 6 med grøn jakke og sorte bukser. Et menneske ser personen med det samme på billedet, men RX kender ikke mennesker, kun farver, der skiller sig ud. Grøn på græs gør ikke. På øvemarkerne var det også brun, grøn og sort jakke, der først blev overset, når vi satte grænsen op.

**De fem falske alarmer** er alle sammen bænke. De har den rigtige længde, og skyggen under sædet ligner et par mørke bukser.

**To marker blev fløjet mere end én gang.** Computeren lavede også noget andet, og så kommer simulatoren bagud, eller dronen får ikke lov at lette. Det siger intet om dronen, så turen bliver fløjet om. Reglen for det ser kun på tempo og log, aldrig på hvad der blev fundet. Mark 2 blev fløjet tre gange og mark 3 to.

**Det er nemmere end virkeligheden.** Marken er flad, og personen ligger stille mindst 5 m fra kanten og 3 m fra andre ting. Simulatorens GPS er kun få centimeter forkert, og dronen tog højst 0,4 m fejl af, hvor den var. En rigtig GPS kan tage flere meter fejl. Det bliver prøvet i `09-naar-noget-gaar-galt.md`.
