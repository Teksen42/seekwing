# Dronen flyver

En tur bliver startet med `scripts/run`, som kalder `run.py`.

| Funktion | Gør |
|---|---|
| [`run.py`](../../vision/run.py) `main` `fly` | laver mappen til turen, starter simulatoren, PX4 og piloten og stopper dem igen |
| [`run.py`](../../vision/run.py) `running` | starter et program i sin egen gruppe, så alt, det selv har startet, også stopper |
| [`missions.py`](../../vision/missions.py) `MISSIONS` `PROBLEMS` | ruterne, og det, der kan gå galt på en tur |
| [`main.cpp`](../../flight/main.cpp) | piloten: sender ruten til PX4 og skriver i `flight.jsonl`, hvor dronen tror, den er |
| [`route.cpp`](../../flight/route.cpp) `square` `to_global` | firkanten, og fra meter til bredde- og længdegrader |
| [`measure.py`](../../vision/measure.py) `measure_flight` `what_is_wrong` | hvor godt ruten blev fulgt, og om turen tæller |
| [`route.py`](../../vision/route.py) `distance_to_route` `visits` | afstanden til ruten, og hvornår hvert hjørne blev nået |

## Fire programmer, der får dronen til at flyve

```
  Gazebo              PX4                 fly                 run.py
  verdenen     <-->   autopiloten  <-->   vores pilot         starter og stopper
  tyngde, luft        holder balancen     "flyv den her       de tre andre og
  kamera, GPS         flyver til punkter   rute, og land"      måler bagefter
```

**Gazebo** regner ud, hvad der sker i den virkelige verden: propellerne løfter, tyngden trækker, og kameraet tager et billede. **PX4** er den samme software, som sidder i rigtige droner. Den ved ikke, at den er i en simulator. Den får bare tal fra en GPS og et gyroskop og svarer med, hvor hurtigt hver propel skal dreje, 250 gange i sekundet eller mere. **fly** er vores eget program i C++. Det siger ikke noget om propeller, kun hvor dronen skal hen.

## Ruten bliver lagt op på forhånd

`fly` sender hele ruten til PX4, før dronen letter: let til 10 m, fire hjørner, land. Det hedder en **mission**, og derefter kigger programmet kun på. Går `fly` ned midt i turen, falder dronen ikke ned, for ruten ligger i dronen. Men PX4 lægger mærke til, at ingen svarer. Efter 15 sekunder (10 uden svar og 5, hvor den venter) opgiver den ruten, flyver hjem og lander. Det hedder en **failsafe**, og PX4's opsætning for den simulerede drone slår den til (`NAV_DLL_ACT = 2`). Kører simulatoren hurtigere end virkeligheden, venter PX4 tilsvarende længere: ved fem gange er det 50 sekunder uden svar.

Sådan så turen med seed 1 ud (tiden er simulatorens, i sekunder):

| Tid | Hvad skete der |
|---|---|
| 6,6 | ruten er modtaget, og motorerne starter |
| 8,6 | i luften |
| 18,9 | 10 m oppe, på vej mod det første hjørne |
| 32,7 / 45,8 / 58,6 | hjørne 1, 2 og 3 |
| 85,8 | landet, og motorerne stopper af sig selv |

## Fra meter til bredde og længde

Vi tænker i meter: "40 m nord". PX4 vil have bredde- og længdegrader. En grad mod nord er omkring 111.179 m, hvor simulatoren står. En grad mod øst er kun 75.489 m, fordi længdegraderne samler sig mod polen. Så 40 m nord er `40 / 111.179 = 0,000360` grader, og 40 m øst er `40 / 75.489 = 0,000530` grader.

Jorden er lidt fladtrykt. Regner man, som om den var en kugle, får man 75.268 m pr. grad mod øst. Det lyder ens, men over 200 m bliver det til 0,6 m forkert. En person er 1,7 m lang, så det er værd at gøre rigtigt.

## Hvordan ved vi, at den fløj rigtigt?

Dronen tror noget om, hvor den er. Simulatoren ved det. Vi måler efter simulatoren, for en drone, der tager fejl af sit sted, tror stadig, at den er på linjen. For hvert øjeblik finder vi afstanden til den nærmeste af de fire linjer. Den største var **0,85 m**. Den kom omkring 5 m efter det tredje hjørne og på indersiden af firkanten: dronen begynder at dreje, lige før den er fremme, og skærer hjørnet af. Udenfor firkanten var den højst 0,15 m.

Det tal alene er ikke nok. En drone, der kun går lige op og ned, er hele tiden 0 m fra det sted, linjerne begynder. Derfor kræver vi også, at den har været tæt på hvert hjørne (her højst 0,39 m).

Turen køres med `bash scripts/run --mission square --seed 1`. Med `--window` kan du se på.
