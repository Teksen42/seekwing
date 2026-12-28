# Fra pixel til sted på jorden

Hver gang et program skal vide, hvor på jorden noget i et billede er, bruger det funktionerne her.

| Funktion | Gør |
|---|---|
| [`geometry.py`](../../vision/geometry.py) `Camera` `Pose` | kameraets størrelse og vinkel, og hvor det er, og hvordan det hælder |
| [`geometry.py`](../../vision/geometry.py) `pixel_to_place` | fra en pixel til nord og øst i meter |
| [`geometry.py`](../../vision/geometry.py) `place_to_pixel` | den anden vej: hvilken pixel ser stedet |
| [`geometry.py`](../../vision/geometry.py) `footprint` | hvor mange meter jord der er i et billede |
| [`tracks.py`](../../vision/tracks.py) `parallel_tracks` | søgebanerne som en liste af vendepunkter |
| [`tracks.py`](../../vision/tracks.py) `pictures_of_each_place` | hvor mange billeder hvert sted er med i |
| [`route.cpp`](../../flight/route.cpp) `search` | de samme baner i C++. Testene sammenligner de to |

## Problemet

Dronen ser en person i pixel (900, 300). Hvor på jorden er det? Svaret afhænger af tre ting: hvor dronen er, hvor højt den er, og hvordan den hælder.

## En pixel er en retning

Kameraet er et punkt. Hver pixel er en stråle ud fra det punkt. Vi følger strålen ned og ser, hvor den rammer jorden.

```
        dronen, 40 m oppe
            *
           /|\
          / | \      strålen gennem pixel (900, 300)
         /  |  \
        /   |   \
   ----+----+----+----  jorden
            |    |
        lige under   her
```

Hvor skrå er strålen? Billedet er 1280 pixel bredt og ser 50 grader. Det giver et tal, der hedder **brændvidden**: `640 / tan(25°) = 1372,5` pixel. Tænk på den som afstanden fra punktet til billedet, målt i pixel.

Midten af billedet er (640, 480). Pixel (900, 300) ligger 260 til højre og 180 over midten:

```
til højre: 260 / 1372,5 = 0,189
fremad:    180 / 1372,5 = 0,131
```

For hver meter ned går strålen altså 0,189 m til højre og 0,131 m frem. Fra 40 m bliver det **7,58 m til højre og 5,25 m frem**. Peger næsen mod nord, er stedet 5,25 m nord og 7,58 m øst for dronen. Det er `test_level_nose_north` i `vision/test_geometry.py`.

## Når dronen hælder

Hælder dronen, drejer alle stråler med. Vi har tre vinkler: rul (til siden), næsen op eller ned og kompasretning. Hver vinkel er en lille tabel på 3 × 3 tal, som man ganger retningen med. Tre tabeller efter hinanden bliver til én, og den drejer strålen fra dronens "frem, højre, ned" til verdens "nord, øst, ned".

Er næsen 5 grader nede, kigger midten af billedet på et sted **3,50 m bag** dronen: `40 · tan(5°) = 3,50`. En drone, der flyver frem, har altid næsen lidt nede. Er vinklen bare 1 grad forkert, er stedet 0,70 m forkert midt i billedet. Derfor skal hvert billede have sin egen hældning med.

## Den anden vej

Kortene over jorden bliver lavet omvendt: Hvilken pixel ser dette sted på jorden? Det er de samme skridt baglæns. Prøven tager ni pixel, sender dem ned på jorden fra en skæv drone og tilbage igen og kræver, at de lander, hvor de kom fra.

## Søgebanerne

Fra 40 m er billedet 37,3 m bredt. Ligger banerne 28 m fra hinanden, overlapper to billeder med 9,3 m. En mark på 200 × 200 m kræver 8 baner og 1.796 m, altså 449 sekunder ved 4 m/s.

Hvorfor ikke lægge dem længere fra hinanden? `python3 vision/tracks.py` regner på det værste tilfælde, hvor to nabobaner hælder hver sin vej:

| Mellem banerne | Set, vandret | Set, 5 graders rul | Set, 10 graders rul |
|---|---|---|---|
| 28 m | 100 % | 100 % | 88 % |
| 34 m | 100 % | 94 % | 82 % |

Overlappet er det, der betaler for hældningen.
