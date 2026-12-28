# Modellen med i luften

Den trænede model som dronens øjne (`scripts/run ... --detector trained`). Tallene står i `docs/resultater/ture-over-skoven.md`.

| Funktion | Gør |
|---|---|
| [`finder.py`](../../vision/finder.py) `trained_eyes` | modellen i stedet for RX |
| [`finder.py`](../../vision/finder.py) `MODEL` `TRAINED` | hvilken model det er, og dens grænse |
| [`finder.py`](../../vision/finder.py) `marks` | rammerne i `seen.jsonl`, som jordstationen tegner |
| [`compare_model.py`](../../vision/compare_model.py) `with_middles` | gør midten af hver kasse en anelse højere end resten |
| [`model_on_flights.py`](../../vision/model_on_flights.py) `finds_in` | modellen på billeder fra ture, der er fløjet |

## Det samme program, andre øjne

Dronens søgeprogram har tre led: kig på billedet, læg det, du så, på jorden, og meld stedet, når det er ude af billedet. Kun det første led er skiftet ud. RX giver hver pixel et tal for, hvor sjælden farven er. Modellen tegner kasser om det, der ligner et menneske, og giver hver kasse et tal mellem 0 og 1. Kassen bliver lagt ned som et felt af det tal, og resten af programmet mærker ikke forskel.

En kasse er flad: alle pixler i den har det samme tal. Så ville det højeste sted være et tilfældigt hjørne, en halv meter fra personen. Derfor får midten af kassen 0,001 oveni.

## Kan den følge med?

En model regner længere end RX, så det skal måles. Dronen tager 4 billeder i sekundet, og simulatoren kører 3 gange hurtigere end virkeligheden: 12 billeder i sekundet. Hvert billede er 1280 × 960, og modellen ser på det i 6 felter på 640 × 640, der ligger ind over hinanden. Det er 72 felter i sekundet.

På grafikkortet når den mindst 21 billeder i sekundet, når den er alene (målt ved at køre `vision/finder.py` igen på to færdige ture). Hvert fund får derfor `late_s`: hvor mange sekunder efter billedet var fundet klar? På de 30 ture var det 0,1 sekund i midten og højst 0,2, målt på 149 fund. Den følger altså med, også mens simulatoren tegner på det samme kort.

Det er på et stort grafikkort på jorden. En lille computer på en rigtig drone er langsommere, men den skal også kun nå 4 billeder i sekundet. Det er ikke prøvet. Turene er fløjet igen med modellen af samme grund: gemte billeder kan ikke vise, om den følger med, og om dronen stadig lander.

## Grænsen er ikke rettet efter turene

Modellen siger aldrig ja eller nej, kun hvor sikker den er. På turene her var grænsen 0,6543. Den kommer fra 100 øveskove og er den laveste, der gav højst én falsk alarm pr. hektar dér. Havde vi valgt den ud fra de 30 ture, ville resultatet have været for pænt, for så var grænsen passet til netop de skove.

## Resultatet

| | RX | Modellen |
|---|---|---|
| Fundet på 30 ture | 16 | 30 |
| heraf mørk, brun, grå eller grøn jakke | 0 af 14 | 14 af 14 |
| Falske alarmer pr. tur | 6,5 | 4,0 |
| Fejl, median | 0,26 m | 0,15 m |

Alle 30 landede. RX kan ikke se en grøn jakke, for grøn er skovens egen farve. Modellen leder efter formen, og så er farven ikke afgørende. (En senere prøve viste, at det ikke behøver at være et menneskes form. Det handler kapitel 15 om, og i kapitel 16 får dronen en ny model med sin egen grænse.) Over halvdelen af dens falske alarmer er stadig buske, men sten er næsten væk. Til gengæld tager den fejl af spidse trætoppe og bare grene, der ligner arme og ben.

30 af 30 er ikke 100 %. Med så få ture kan det rigtige tal i skove som disse være helt nede på 89 %.
