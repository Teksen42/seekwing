# De samme tal igen

Sådan bliver tallene lavet igen, og sådan bliver videoen lavet af ture, der er fløjet.

| Funktion | Gør |
|---|---|
| [`reproduce`](../../scripts/reproduce) | tabellerne i `README.md` fra de rå resultater. `--all` laver også skove og ture forfra, men ikke træningen, de rigtige fotos og øvelserne til det ekstra kig |
| [`outside.py`](../../vision/outside.py) `Flown` | en flyvning og de måder, man kan se på den udefra |
| [`outside.py`](../../vision/outside.py) `seen_from_outside` | ét billede for hvert sted, dronen og kameraet er |
| [`film.py`](../../vision/film.py) `Film` | film af én tur: kameraet, kortet og fundene |
| [`story.py`](../../vision/story.py) `main` | scenerne i `docs/billeder/film.mp4` |
| [`story.py`](../../vision/story.py) `without_lines` `one_at_a_time` | hvornår hver replik bliver sagt |

## Hvad det vil sige at kunne gøre det om

Et tal i `README.md` er kun noget værd, hvis en anden kan få det samme. Der er to trin, og de er ikke lige gode:

| Kommando | Gør | Giver |
|---|---|---|
| `scripts/reproduce` | tæller de rå resultater igen | præcis de samme tal, på sekunder |
| `scripts/reproduce --all` | laver skovene, flyver og måler forfra | næsten de samme tal, efter mange timer |

Den første viser kun, at der er talt rigtigt op. En fejl i selve målingen kommer med igen.

Hvorfor kun næsten? Når kameraet bliver sat på plads, står simulatoren stille, mens billedet bliver taget. Dér giver det samme seed det samme billede, pixel for pixel (det er prøvet i `vision/test_rig.py`). Når dronen flyver, kører PX4, simulatoren og vores program ved siden af hinanden og venter ikke altid på hinanden. Billederne bliver taget nogle centimeter andre steder.

To af skovene blev fløjet fire gange, fordi computeren havde for travlt de tre første. Skov 2024 gav hver gang 8 falske alarmer, og personen blev fundet efter 111,8-112,4 sekunder, 0,35-0,48 m forkert. Skov 2021 gav 4 eller 5 falske alarmer og ingen person (`docs/resultater/ture/skov.jsonl`).

Med farver (RX) er det altså lille, hvad der flytter sig fra gang til gang. Med den trænede model flytter de falske alarmer sig mere, for mange af dem ligger lige omkring grænsen: skov 2064 gav 6 fund den ene gang og 2 den anden, og skov 2085 gav 6 og 4. Personen blev fundet hver gang. Den store usikkerhed er, hvilke 30 skove man tilfældigvis fik: 16 af 30 passer med alt mellem 36 og 70 %.

## En video af en tur, der er slut

Dronens eget kamera ser kun ned. Alligevel ser man dronen udefra i videoen. Det er ikke en ny tur. `flight.jsonl` siger, hvor dronen selv troede, den var, og hvordan den hældte, 30 gange i sekundet. Skoven kan laves igen fra sit seed. Så vi sætter en drone uden motorer ind i den samme skov, flytter den langs ruten og tager billeder med et andet kamera. Turen er målt for længst, så videoen kan ikke ændre noget.

Kameraet skal hele tiden pege på dronen. Når den letter, står kameraet 1,5 m oppe og 3,5 m fra startstedet. Er dronen 40 m oppe, er vinklen `atan(38,6 / 3,5) = 85°`, altså næsten lige op. Kameraet, der følger efter, bruger gennemsnittet af dronens sidste og næste par sekunder. Ellers ville det ryste med, hver gang dronen retter sig op.

Stemmen ligger som 16 små filer i `docs/billeder/stemme`, og `WORDS` i `story.py` har ordene i dem. De samme ord står på skærmen, præcis mens de bliver sagt. En scene er en række billeder, og mellem billederne kan der stå et tal. Tallet 4 betyder "her begynder replik 4". Er replik 3 ikke færdig, bliver billedet stående, til den er (`told`). Den første falske alarm kommer for eksempel 2,5 s inde i søgningen, men replik 3 varer 3,9 s, så filmen venter der. Tallene i ordene er indtalt og kan ikke rette sig selv. Derfor stopper `said` filmen, hvis de ikke længere passer med det, der er talt op.
