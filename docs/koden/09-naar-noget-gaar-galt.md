# Når noget går galt

Hele turen over skoven, med ét problem ad gangen.

| Funktion | Gør |
|---|---|
| [`missions.py`](../../vision/missions.py) `PROBLEMS` | de problemer, der kan vælges med `--problem` |
| [`run.py`](../../vision/run.py) `main` `fly` | sætter lyset, vinden og batteriet |
| [`run.py`](../../vision/run.py) `fly_and_vanish` | stopper vores eget program midt i turen, som om forbindelsen røg |
| [`measure.py`](../../vision/measure.py) `what_is_wrong` `was_disturbed` | om turen tæller, eller om computeren havde for travlt |
| [`evaluate.py`](../../vision/evaluate.py) `fly` `summary` | flyver ét seed, op til tre gange, hvis turen bliver forstyrret, og tæller op |
| [`again.py`](../../vision/again.py) `drift` `believed` | laver de forkerte positioner |
| [`again.py`](../../vision/again.py) `one_flight` | søger i de samme billeder igen med dem |

## Én ting ad gangen

I `08-hvad-finder-flest.md` står kameraet præcis, hvor det bliver sat. Her flyver dronen selv over 200 × 200 m skov med 300 træer pr. hektar, og vi gør én ting sværere ad gangen. Ændrer man to ting på samme tid, ved man ikke, hvilken der gjorde det.

De samme ti skove går igen i de fleste rækker. Finder dronen personen i skov 2003 uden vind og ikke med vind, er det vinden og ikke skoven, der er forskellen. Det er samme tanke som i `03-en-fair-sammenligning.md`.

## Hvad der bliver gjort ved dronen

| Problem | Sådan | Hvorfor det er svært |
|---|---|---|
| Vind | 8 m/s på tværs af banerne, med pust | dronen må hælde for at blive på linjen, og så peger kameraet skævt |
| Svagt lys | en fjerdedel af lyset | farverne ligger tættere på hinanden, men støjen er den samme |
| To og tre personer | mindst 10 m fra hinanden | den ene må ikke skjule den anden på listen |
| Lavt batteri | tomt på 10 minutter | dronen skal hjem, før søgningen er slut |
| Mistet forbindelse | vores program dør efter 250 sekunder | dronen skal selv finde på at lande |

## Hvem bestemmer, når det går galt?

Ikke vores program. Det er PX4. Ved 30 % batteri skifter PX4 fra ruten til **flyv hjem**: op til en fast højde, hvis den er lavere, lige linje til startstedet, ned, motorerne fra. Det samme sker, når ingen har svaret i 30 sekunder. (Vi flyver ved 3 gange virkelig tid, og PX4's start-script ganger selv sin grænse på 10 sekunder med farten.) Reglerne ligger i dronen selv, for det er netop, når forbindelsen er væk, at der er brug for dem.

En tur, der bliver afbrudt, har ikke set hele skoven. Derfor tæller vi to ting: fandt dronen personen, og landede den. Kun den anden er et krav.

## Hvad dronen tror, og hvad der er sandt

Dronen tror hele tiden noget om, hvor den er. I simulatoren er det 0,3 m forkert på det værste. Det er alt for godt: en almindelig satellitmodtager er 1-2 m forkert, og fejlen driver langsomt rundt.

Vi kan ikke gøre simulatorens modtager dårligere uden at flyve alt om. Men vi kan snyde bagefter. Billederne er gemt, så vi lader søgningen gå dem igennem igen og lægger en fejl til det, dronen troede. Billederne er de samme hver gang, så en forskel kan kun komme af positionen:

| Dronen tror | Fundet af 30 | Fejl, median | Falske alarmer pr. tur |
|---|---|---|---|
| det rigtige sted | 16 | 0,27 m | 6,3 |
| det, den troede på turen | 16 | 0,26 m | 6,5 |
| GPS-fejl på 1,7 m hver vej | 14 | 1,25 m | 7,4 |
| kompasset 5 grader forkert | 16 | 1,46 m | 7,3 |

`python3 vision/again.py --out FIL <mapperne fra de 30 ture>`

Metode A tåler det godt, for den bruger ét billede ad gangen og skal ikke have dem til at passe sammen. Personen bliver stadig set, bare meldt godt en meter ved siden af, og et par gange mere end de 3 m, der tæller som fundet. Havde dronen brugt C, var det gået anderledes: dér skal billederne ligge præcist oven på hinanden (`docs/resultater/regnedelen.md`).

## Resultatet med dronen, som den er nu

Den trænede model leder, og hvert fund får et ekstra kig. De ti skove er de samme som nedenfor, så rækkerne kan sættes op mod hinanden:

| | Ture | Fundet | Falske alarmer pr. tur | Fejl, median og største |
|---|---|---|---|---|
| vind | 10 | 10 af 10 | 0 | 0,06 og 0,19 m |
| svagt lys | 10 | 10 af 10 | 0 | 0,08 og 0,30 m |
| tre personer | 10 | 30 af 30 | 0 | 0,07 og 0,14 m |

`python3 vision/evaluate.py --read docs/resultater/ture/{vind,svagt-lys,tre-personer}-model.jsonl`, rækkerne "efter det ekstra kig"

Alle 30 ture landede i første forsøg. Søgningen pegede også på 77 steder, hvor der ikke var nogen, og det ekstra kig afviste dem alle. Den mindst sikre person fik 0,34, den mest sikre af de 77 fik 0,09, og grænsen er 0,28.

## Batteri og forbindelse under det ekstra kig

Under det ekstra kig er dronen nede i 25 m og langt fra hjørnet. Det er det værste sted at miste strøm eller forbindelse, så dér er begge dele prøvet for sig. Seks simulerede ture i skov 2001 og 2002:

| Hvad der sker | Hvornår | Ture | Lander fra hjørnet | Lavest mellem træerne | Personen er meldt |
|---|---|---|---|---|---|
| Batteriet er på 30 % | under det ekstra kig, efter 628 s | 2 | 0,05 og 0,02 m | 24,9 m | ja, i begge |
| Forbindelsen ryger | under det ekstra kig, efter 620 s | 2 | 0,04 og 0,05 m | 24,8 m | ja, i begge |
| Batteriet er på 30 % | midt i søgningen, efter 418 s | 1 | 0,03 m | 38,1 m | ja |
| Forbindelsen ryger | midt i søgningen, efter 250 s | 1 | under 0,01 m | 38,2 m | ja |

PX4 tager selv over: Den venter 5 sekunder, stiger lodret, flyver lige hjem og lander. På de seks ture steg den til mindst 30 m. Nu stiger den til søgehøjden på 40 m, så den også er over høje træer (`RTL_RETURN_ALT` i `run.py`). De fund, dronen ikke nåede at se igen, står i `finds.jsonl` uden et svar, så den, der læser dem, kan se, hvor der stadig skal kigges.

## Resultatet med den første detektor, RX

80 ture tæller, og alle landede. Tolv andre blev forstyrret, fordi computeren havde for travlt eller grafikkortet faldt ud, og er fløjet igen (`docs/resultater/ture-over-skoven.md`):

| | Ture | Fundet | Falske alarmer pr. tur |
|---|---|---|---|
| ingen problemer | 30 | 16 af 30 | 6,5 |
| vind | 10 | 5 af 10 | 7,1 |
| svagt lys | 10 | 5 af 10 | 3,7 |
| to personer | 10 | 9 af 20 | 5,6 |
| tre personer | 10 | 14 af 30 | 6,0 |
| lavt batteri | 5 | 2 af 5 | 4,4 |
| mistet forbindelse | 5 | 1 af 5 | 3,4 |

I vind hælder dronen 6,5 grader (median, mod 2,8 uden vind). Uden hældningen i regningen ville det give `40 · tan(6,5°) = 4,6 m`, mere end de 3 m, der tæller som fundet.

Vind og svagt lys kostede ingen personer: det var de samme fem, der blev fundet. Men ti ture er få. 5 af 10 passer med alt mellem 24 og 76 %, så kun et sammenbrud ville kunne ses. Om personen blev fundet, afgjorde jakken. På de 30 ture blev alle 16 med rød, gul, hvid eller blå jakke fundet, og ingen af de 14 med grøn, brun, sort eller grå. Svagt lys gav færre falske alarmer fra buske (48 blev til 9 i de samme ti skove), men flere fra sten (12 blev til 28). Kameraets støj er lige stor i mørke og kan drukne buskenes farve, men hvorfor stenene så bliver flere, ved vi ikke.
