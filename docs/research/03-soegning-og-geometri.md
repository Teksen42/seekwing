# Søgning og geometri

Slået op og regnet 2026-12-25. Tallene er til vores kamera: 1280 × 960 pixel, 50 graders synsvinkel på den brede led. Eksemplerne kan bruges direkte som prøver i koden.

## Hvor meget ser kameraet?

I højden *h* er billedets bredde på jorden `2 · h · tan(25°)`.

| Højde | Bredde × længde på jorden | En pixel er | Liggende person (1,7 m) |
|---|---|---|---|
| 30 m | 28,0 × 21,0 m | 2,2 cm | 78 pixel |
| 40 m | 37,3 × 28,0 m | 2,9 cm | 58 pixel |
| 50 m | 46,6 × 35,0 m | 3,6 cm | 47 pixel |

Vi flyver i 40 m. De højeste træer er 20 m, så der er god luft til dem, og en person er stor nok i billedet. Den brede led vender på tværs af flyveretningen.

## Søgemønstre

Redningstjenester bruger tre [1, 2]:

- **Parallelle baner:** frem og tilbage som en plæneklipper. Bruges, når personen kan være hvor som helst i området.
- **Voksende firkant:** ud fra det sted, personen sidst blev set. Benene er S, S, 2S, 2S, 3S, 3S, hvor S er afstanden mellem banerne.
- **Sektorsøgning:** som skiver af en lagkage gennem ét punkt. Bruges, når stedet er kendt ret præcist.

Vi bygger parallelle baner. Den voksende firkant er en ekstra opgave.

## Regneeksempel: 200 × 200 m

- Afstand mellem banerne: 28 m. Billedet er 37,3 m bredt, så to baner overlapper 25 %.
- Antal baner: 200 / 28 = 7,1, altså 8. De ligger midt i feltet, så den første er 2 m inde og den sidste 2 m fra den anden kant. (Rettet 2026-12-25: Her stod, at den første lå en halv baneafstand inde. Så ville den sidste ligge 10 m uden for feltet.)
- Længde: 8 · 200 + 7 · 28 = 1.796 m.
- Tid ved 4 m/s: 449 sekunder, plus tid til at bremse og vende.

## Hvor god er en søgning?

Søgeteori samler det i to tal [1]. **Sweep width** *W* er, hvor bred en stribe man i praksis finder ting i. Den måles og er ikke det samme som billedets bredde. **Dækning** er `C = W · L / A`, hvor *L* er længden og *A* arealet. Flyver man tilfældigt rundt, er chancen for at finde personen `1 − e^(−C)`. Ordentlige baner ligger over det.

Eksempel: Finder vi 90 % af personerne i hele billedets bredde, er W = 0,9 · 37,3 = 33,6 m, C = 33,6 · 1600 / 40.000 = 1,34, og den nedre grænse er 74 %.

I skoven falder *W*, fordi træerne skjuler. Fase 6 måler hvor meget. Så kan man regne ud, hvor tæt banerne skal ligge, hvis man vil have samme chance i en tættere skov.

## Fra pixel til sted på jorden

Tænk på en pixel som en retning. Kameraet er et punkt, og hver pixel er en stråle ud fra det. Vi finder, hvor strålen rammer jorden.

**1. Pixel til retning.** Brændvidden i pixel er `f = 640 / tan(25°) = 1372,5`. Pixel (u, v) giver

```
x = (u − 640) / f        til højre i billedet
y = (v − 480) / f        nedad i billedet
```

**2. Kamera til drone.** Kameraet kigger lige ned, og toppen af billedet vender mod dronens næse. Retningen set fra dronen er (frem, højre, ned) = (−y, x, 1).

**3. Drone til verden.** Drej med dronens hældning og kompasretning. Den ligger i loggen som en kvaternion. Resultatet er (nord, øst, ned).

**4. Ram jorden.** Gang med højden og del med ned-tallet.

Eksempler i 40 m højde:

| Pixel | Dronen | Sted i forhold til dronen |
|---|---|---|
| (640, 480) | vandret, næse mod nord | 0 m, 0 m |
| (900, 300) | vandret, næse mod nord | 5,25 m nord, 7,58 m øst |
| (900, 300) | vandret, næse mod øst | 7,58 m syd, 5,25 m øst |
| (640, 480) | næsen 5 grader ned, mod nord | 3,50 m syd |

Den sidste er den, man glemmer. En drone, der flyver frem, dykker med næsen, og så kigger kameraet bagud.

**Akserne:** Gazebo bruger øst-nord-op. PX4 bruger nord-øst-ned. Skift ét sted i koden og ingen andre.

## Hvor kommer fejlen fra?

I 40 m højde, ved billedets kant 18,7 m fra midten:

| Fejl | Bliver til |
|---|---|
| 1 grad forkert hældning | 0,70 m frem eller tilbage, 0,86 m til siden |
| 2 grader forkert kompas | 0,65 m |
| 1 m forkert højde | 0,47 m |
| billede og position 0,1 s forskudt ved 4 m/s | 0,40 m |
| jorden 5 m højere end antaget | 2,3 m |
| forkert GPS | det samme, som GPS'en er forkert |

Jorden er flad i planen. Terræn er en ekstra opgave, og tabellen viser hvorfor det er en opgave for sig.

## Kilder

1. The Theory of Search, U.S. Coast Guard, 1996: https://navcen.uscg.gov/sites/default/files/pdf/Theory_of_Search.pdf (dækning og formlen står i kapitel 5)
2. https://en.wikipedia.org/wiki/Water_surface_searches (mønstrene). Den internationale håndbog, IAMSAR bind II, er ikke gratis og er ikke læst.
