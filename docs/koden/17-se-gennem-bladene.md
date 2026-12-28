# Se gennem bladene

Når dronen har fløjet rundt om et fund, laver programmet ét billede af stedet uden bladene over det. Det er til den, der skal se efter, om det er et menneske.

| Funktion | Gør |
|---|---|
| [`see_through.py`](../../vision/see_through.py) `of_a_find` | finder billederne fra det ekstra kig, der viser stedet |
| [`see_through.py`](../../vision/see_through.py) `laid_out` | lægger hvert billede på jorden, 4 × 4 m med nord opad |
| [`see_through.py`](../../vision/see_through.py) `votes` | for hvert punkt i hvert billede: hvor mange af de andre viser det samme dér |
| [`see_through.py`](../../vision/see_through.py) `blend` | den farve, flest er enige om |
| [`serve.py`](../../vision/serve.py) `picture_of_find` | giver billedet til jordstationen, når man klikker på et fund |

## Jorden bliver liggende, bladene flytter sig

Dronen er 25 m oppe og flyver rundt om stedet i en firkant på 12 × 12 m. En gren 10 m oppe dækker et nyt sted på jorden, hver gang dronen har flyttet sig. Flytter den sig 3 m, flytter grenen sig `3 · 10 / (25 - 10) = 2 m` hen over jorden. Et menneske, der ligger stille, bliver, hvor det er.

Lægger man billederne oven på hinanden, så jorden passer, står jorden altså stille, mens bladene løber hen over den:

![Tre af de 65 billeder, gennemsnittet af dem alle, og det, de fleste er enige om](../billeder/uden-blade.jpg)

*Simuleret skov, seed 2063. Alle fem er gjort lige meget lysere. `python3 vision/see_through.py <turens mappe> --beside docs/billeder/uden-blade.jpg`*

Metode C tager gennemsnittet. Så bliver bladene til en grøn tåge, som stadig ligger der. Her stemmer billederne i stedet. Ét punkt på jakken ser sådan ud på den tur (rød, grøn og blå fra 0 til 255):

| Hvem | Farve |
|---|---|
| 32 billeder ser jakken | cirka 7, 8, 6, hver gang |
| 33 billeder ser blade | 21, 23, 4 og 40, 44, 11 og 31, 35, 9 ... |
| gennemsnittet af alle 65 | 22, 24, 7: grønt |
| det, de fleste er enige om | 7, 8, 6: jakken |

Jakken vinder, selv om knap halvdelen så den, for de 32 er enige, og de 33 er uenige med hinanden. Et blad kan tilfældigvis ligne et andet. Derfor skal to billeder være enige om et helt lille felt, 9 × 9 punkter i halv størrelse, og ikke kun om ét punkt.

På den tur var mere end halvdelen af kroppen skjult i 50 af de 65 billeder. Talt sådan: et punkt på kroppen er skjult, når farven er mere end 12 fra den i billedet uden blade.

## Hvornår det ikke virker

Dækker det samme træ stedet fra alle sider, er der ingen jord at blive enige om, og billedet viser grene. Et menneske, der går, må forsvinde sammen med bladene, for det er heller ikke det samme sted to gange. Vi har kun prøvet det på billederne fra det ekstra kig og ikke på dem fra søgningen.

Dronen afgør stadig selv ud fra de enkelte billeder (kapitel [15](15-et-ekstra-kig.md)). Billedet her kommer bagefter og ændrer ikke på noget, der er målt.
