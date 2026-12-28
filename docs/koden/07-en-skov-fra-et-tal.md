# En skov fra et tal

Skoven bliver skrevet som en verdensfil til simulatoren ud fra to tal: et seed og en tæthed.

| Funktion | Gør |
|---|---|
| [`forest.py`](../../vision/forest.py) `forest` | hele skoven som tekst til Gazebo, og facit med alt, hvad der ligger i den |
| [`forest.py`](../../vision/forest.py) `plant` | træernes steder, mindst 1,5 m fra hinanden |
| [`forest.py`](../../vision/forest.py) `Site` | størrelsen: `LINE` til målingen og `SEARCH` til dronens ture |
| [`things.py`](../../vision/things.py) `person` `stone` `log` `bush` | personen og tingene på jorden, bygget af enkle former |
| [`rig.py`](../../vision/rig.py) `take_pictures` | billeder fra steder, vi selv vælger, uden at flyve |
| [`visibility.py`](../../vision/visibility.py) `person_in` `shares` | hvor mange pixel af personen man kan se, og hvor stor en andel det er |

## Tilfældigt, men ens hver gang

En computer kan ikke slå plat og krone. Den regner det næste "tilfældige" tal ud fra det forrige. Starter man med det samme tal, kommer der den samme række, hver gang. Starttallet hedder **seed**.

Derfor kan vi skrive "seed 7, 300 træer pr. hektar" og mene én bestemt skov med hvert træ og hver sten på samme sted. En fejl kan findes igen, og to metoder kan prøves på nøjagtig den samme skov.

Vi bruger tre rækker, ikke én: én til personen, én til tingene på jorden og én til træerne. Med kun én række ville et ekstra træ skubbe alle tal bagefter, og så lå personen et andet sted ved 400 træer end ved 300. Nu er det kun træerne, der ændrer sig, når skoven bliver tættere.

Antallet af træer er tæthed gange areal. Skoven til målingen er 96 × 60 m, altså 0,576 hektar. Ved 300 træer pr. hektar er det `300 · 0,576 = 173` træer. Halvdelen er fyr og halvdelen eg, 12 til 20 m høje og med kroner på 2,8 til 9 m.

## Hvor meget kan man se?

Det svære er ikke at lave skoven, men at vide, hvor skjult personen er i hvert billede. Det gør vi med et trick: vi lader personen lyse i én farve, som ikke findes i skoven, og tæller pixel. Først uden træer og så med:

```
   uden træer:  886 lysende pixel
   med træer:   306 lysende pixel      306 / 886 = 35 % synlig
```

![Skov 8: ét billede, 28 billeder lagt sammen og samme sted uden træer](../billeder/skoven.png)

*Simuleret skov, seed 8, 300 træer pr. hektar: `scripts/compare --densities 300 --seeds 8-8 --show docs/billeder/skoven.png`. Tallene er fra billedet til venstre. I de 28 billeder, der har personen med, er mellem 9 og 100 % af den synlig. Skoven er valgt, fordi den viser idéen godt.*

Bagefter tager vi billederne én gang til med almindeligt tøj. Det er dem, metoderne får.

## Ét billede eller mange

![Så meget af personen kan kameraet se](../billeder/synligt.png)

Tegningen er lavet af `docs/resultater/synligt.jsonl` (`vision/visibility.py --densities 0,100,200,300,400,600 --seeds 0-29`, 30 skove ved hver tæthed).

Ved 300 træer pr. hektar ser kameraet i gennemsnit 58 % af personen. Men prikkerne ligger spredt fra 1 % til 100 %. Tætheden er altså kun halvdelen af svaret. Den anden halvdel er, om der tilfældigvis står et træ lige der.

Det bedste billede er meget bedre end gennemsnittet. I 25 af de 30 skove er der mindst ét billede, hvor 90 % eller mere af personen kan ses. Ved 600 træer er det 16 af 30.

Flytter dronen sig, flytter kronen sig hen over personen. En krone i 15 m højde glider `15 / (40 - 15) = 0,6 m` hen over jorden, hver gang dronen flyver 1 m. Set fra 40 m dækker en krone på 7 m `7 · 40 / 25 = 11 m` jord, så den er væk igen efter `11 / 0,6 = 19 m`. Personen er med i billedet i 28 m. Én krone kan altså dække personen i to tredjedele af tiden, men ikke hele tiden. Derfor hjælper det at flyve videre og se skråt ind under den.

## Uden at flyve

En rigtig tur tager to minutter eller mere. Vi skal bruge hundredvis af skove, og her er flyvningen ligegyldig. Derfor hænger vi kameraet i luften og flytter det 1 m for hvert billede. Simulatoren tegner det samme billede, som dronen ville have taget samme sted. 40 skove med 49 billeder hver tog 3 minutter (`scripts/compare --densities 300 --seeds 0-39`).

Kronerne er grene fra to færdige træmodeller, der er strakt og drejet. Jorden er flad, solen står altid samme sted, og sten og buske har hver kun én farve. Vi har ikke målt, hvor tæt det er på en rigtig skov, så procenterne gælder vores skov og ikke en bestemt rigtig.

Prisen er også, at kameraet altid er præcis der, hvor vi tror. Det gynger heller ikke i vinden. Hvad der sker, når dronen gør, bliver målt for sig (`09-naar-noget-gaar-galt.md`).
