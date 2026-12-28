# Målt fra luften

Prøven af hele kæden fra billede til sted på jorden, med noget, vi kender svaret på.

| Funktion | Gør |
|---|---|
| [`worlds.py`](../../vision/worlds.py) `markers` | marken med de fire plader |
| [`recorder.py`](../../vision/recorder.py) `main` | gemmer hvert billede med simulatorens tid |
| [`flight_log.py`](../../vision/flight_log.py) `true_poses` `own_poses` | hvor dronen var, og hvor den selv troede, den var |
| [`poses.py`](../../vision/poses.py) `camera_pose` `attitude_at` | kameraets sted og hældning på et tidspunkt mellem to målinger |
| [`markers.py`](../../vision/markers.py) `find_markers` | midten af hver plade i pixel |
| [`measure.py`](../../vision/measure.py) `measure_markers` | afstanden fra det udregnede sted til det rigtige |

## Prøven

`01-fra-pixel-til-jord.md` regner fra en pixel til et sted på jorden. Passer regnestykket også, når billedet kommer fra en drone, der flyver? Det kan kun afgøres med noget, vi kender svaret på. Derfor lægger simulatoren fire farvede plader på 1 × 1 m ud på marken, og vi ved på centimeteren, hvor de ligger. Dronen flyver over dem i 40 m højde. Et lille program finder pladen i hvert billede, og så regner vi stedet ud og ser, hvor meget det er forkert.

## Billedet og stedet skal have samme ur

Dronen flyver 4 m/s. Er billedet taget et tiendedel sekund, før dronen skrev sin position ned, er stedet 0,4 m forkert. Derfor har hvert billede simulatorens tid på, og positionen bliver regnet ud *mellem* to linjer i loggen:

```
   log:      12,40 s             12,50 s
             nord 20,0 m         nord 20,4 m
                 |-------x-----------|
   billede:           12,43 s
   nord = 20,0 + 0,4 · (0,03 / 0,10) = 20,12 m
```

Det hedder **interpolation**: at trække en lige linje mellem to målinger og læse af på den.

## Regnet ud to gange

Vi regner stedet ud to gange. Først med dronens **sande** position, som kun simulatoren kender. Så med den, dronen **selv tror**. Den første prøver vores regnestykke. Den anden prøver, hvor godt det går i virkeligheden, hvor ingen kender den sande position.

| Tur med seed 1 | Median | Største fejl | Må højst være |
|---|---|---|---|
| sand position | 0,6-0,8 cm | 6 cm | 30 cm |
| dronens egen | 6-9 cm | 31 cm | 200 cm |

277 målinger af fire plader. `bash scripts/run --world markers --seed 1`

Medianen er det midterste tal, når man stiller fejlene op efter størrelse. Vi bruger den i stedet for gennemsnittet, fordi én skæv måling ikke flytter den.

## Fejlen, der ikke var vores

Første gang var dronens eget svar op til 2,7 m forkert. Vi delte fejlen op i sted, højde, hældning og retning, og så var det let at se: stedet passede, men dronen tog op til 9,6 grader fejl af, hvor nord var.

Hvorfor koster det så meget? Midten af billedet flytter sig ikke, når kompasset er forkert. Men 16 m ude mod kanten drejer punktet med rundt: `16 · tan(9,6°) = 2,7 m`. En lille vinkel bliver til meter, når afstanden er stor.

Årsagen var, at simulatorens kompas er spejlvendt i den udgave, vi bruger. PX4 har sin egen kompasmodel, og med den er fejlen højst 0,6 grader. Det står i `docs/forsoeg.md`.

Det gør os også for gode: en rigtig drones kompas bliver forstyrret af motorerne. `09-naar-noget-gaar-galt.md` lægger en fejl til og ser, hvad der sker.
