# Jordstationen

Siden er skrevet i TypeScript og React. Et lille Python-program giver den filerne fra turen.

| Funktion | Gør |
|---|---|
| [`serve.py`](../../vision/serve.py) `lines_from` | de hele linjer efter et bestemt sted i en fil |
| [`serve.py`](../../vision/serve.py) `picture_of_find` | de små billeder af et fund, også det [uden blade](17-se-gennem-bladene.md) |
| [`reader.ts`](../../ground/src/reader.ts) `Reader` | henter kun de nye linjer, hver gang den bliver spurgt |
| [`flight.ts`](../../ground/src/flight.ts) `lastBefore` `phase` `inPicture` | hvad der gjaldt på et tidspunkt, og hvor i billedet et sted er |
| [`flight.ts`](../../ground/src/flight.ts) `chance` | hvor tit et sted med sådan et tal er et menneske |
| [`App.tsx`](../../ground/src/App.tsx) `Flight` | tidslinjen, kameraets billede og listen over fund |
| [`Map.tsx`](../../ground/src/Map.tsx) `Map` | kortet |
| [`FindDialog.tsx`](../../ground/src/FindDialog.tsx) `FindDialog` | et fund tæt på |

Start den med `distrobox enter drone -- bash ~/drone/scripts/ground`, og åbn http://localhost:8130.

## Ingen forbindelse til dronen

Siden taler ikke med dronen. Den læser de samme filer, som måleprogrammet læser bagefter:

```
  dronen flyver                 serve.py                     siden i browseren
  flight.jsonl   +1 linje  -->  "alt efter byte 48.210"  <-- spørger hvert sekund
  frames.jsonl   +1 linje       svarer med de nye linjer     lægger dem til
  finds.jsonl                                                og tegner igen
```

Det har to fordele. En gammel tur og en, der flyver lige nu, er det samme for siden, for filerne ser ens ud. Og går siden i stykker, mærker dronen ingenting.

## Kun det nye

Efter en hel søgetur (seed 1 på marken, 10 minutter) fylder `flight.jsonl` 2,3 MB (`ls -l`). Hentede siden hele filen hvert sekund i ti minutter, blev det over et halvt gigabyte. I stedet husker den, hvor mange byte den har, og beder om resten. Når dronen flyver med fem gange virkelig tid, er det omkring 20 kB i sekundet.

Der er én fælde. Programmet kan læse filen midt i, at en linje bliver skrevet, og så får man `{"time": 48.2, "nor`. Derfor sender `serve.py` kun til og med det sidste linjeskift. Resten kommer næste gang. Det er prøvet i `vision/test_serve.py`.

Der var også en fælde på den anden side. Først talte siden de nye byte med, lige når de kom. Gik det galt bagefter, var linjerne talt med, men ikke gemt, og de kom aldrig igen. Nu tæller den først, når alt er gemt (`ground/src/reader.ts`).

## To slags markeringer i billedet

Den orange ramme er dronens egen. Søgeprogrammet skriver for hvert billede i `seen.jsonl`, hvor det så noget over grænsen, og hvor sikkert det var. Fra turen over skov 2013: `[0.3969, 0.1604, 0.0469, 0.0417, 0.93]` er en ramme, der begynder 40 % inde og 16 % nede, er 4,7 % bred og 4,2 % høj, og modellen gav den 0,93. Den hvide cirkel, "person", er facit. Den kommer fra `truth.json`, som dronen aldrig åbner.

Ligger rammen i cirklen, har dronen ret. Er der en ramme uden en cirkel, tager den fejl. Er der en cirkel uden en ramme, overser den personen i det billede. En ramme er ikke det samme som et fund: først når stedet er ude af billedet, bliver det meldt og får en prik på kortet.

## Fra modellens tal til en chance

Modellens tal ligger mellem 0 og 1 og ligner en procent, men det er det ikke. En hvid rygsæk i skov 2534 fik 0,78. På 30 ture lå der 35 fund mellem 0,7 og 0,8, og kun ét af dem var et menneske. Over 0,9 var det 28 af 28. Derfor regner siden tallet om (`chance` i `flight.ts`):

```
chance = 1 / (1 + e^(21,5 - 25,5 × tal))      0,78 giver 17 %      0,94 giver 92 %
```

De to tal i formlen er fundet af [`chance.py`](../../vision/chance.py) `curve` ud fra de 64 fund på de første 15 af turene. På de 15 andre ventede kurven 16 mennesker blandt 61 fund, og der var 15. (`python3 vision/chance.py --read docs/resultater/ekstra-kig/fund-varieret.jsonl --fit 2510-2524`.) Der er få mennesker i begge halvdele, så procenten er cirka, og den passer kun til skove som disse, med én person og fire ting i.

Procenten står ved fundene og ikke på den orange ramme. Rammen har kun tallet fra ét billede. Et fund har det højeste tal fra cirka 28, og med så mange forsøg får selv en sten en gang imellem et højt tal. Det samme tal er derfor mindre værd i et fund. Hver model skal have sin egen kurve (`CURVES`), og derfor er der ingen procent på ture med RX eller med de modeller, der ikke er målt sådan (`model` i `config.json`). Når dronen har kigget igen, står dens svar i stedet for procenten, for så ved den mere.

## Alt afhænger af ét tal

Siden husker ikke "dronen er her, og der er to fund". Den husker kun **tiden**. Alt andet bliver regnet ud fra den: dronens sted er den sidste linje før det tidspunkt, billedet er det sidste billede før, og fundene er dem, der var fundet. Derfor kan man trække i tidslinjen og se turen baglæns uden en eneste linje kode til det.

`lastBefore` finder den sidste linje før et tidspunkt med binær søgning, så 6.000 linjer tager 13 kig.

## To små billeder af hvert fund

Klik på et fund, og du ser stedet i ét billede, det hvor stedet er tættest på midten, ved siden af alle billeder af det lagt oven på hinanden. Det sidste er sådan, metode C ser stedet (`02-tre-maader-at-lede.md`). Træer og alt andet med højde bliver tværet ud i det sidste, for de står ikke det samme sted set fra to vinkler. Er selve jorden også sløret, tog dronen fejl af, hvor den var.

## Hvor personen er

Sæt flueben ved "Vis, hvor personen er", og der kommer en ring om personen på kortet og i kameraets billede, og hvert fund siger "Person" eller "Falsk alarm". Svaret står i `truth.json`, som `run.py` skriver, før dronen letter. Dronen læser den aldrig, og derfor er det kun til os.

At finde ringens plads i billedet er regningen fra `01-fra-pixel-til-jord.md` den anden vej: fra et sted på jorden til en pixel. I skov 2000 med svagt lys ligger personen 15,9 m øst for dronen 5:12 inde i turen. Kameraet ser 18,7 m til hver side, så ringen sidder langt ude til højre, 93 % inde i billedet. Er personen skjult af et træ, viser ringen, hvor man skulle have set noget.
