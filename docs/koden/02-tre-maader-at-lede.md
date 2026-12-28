# Tre måder at lede på

Koden her gør en tur billeder til et kort over, hvor meget hvert sted på jorden skiller sig ud. Det kan gøres på tre måder. Skoven i eksemplet er vores egen tegning (`vision/simple_forest.py`) og ikke en simulator eller et foto.

| Funktion | Gør |
|---|---|
| [`finding.py`](../../vision/finding.py) `rx` | hvor sjælden hver farve er i billedet |
| [`finding.py`](../../vision/finding.py) `oddness` | det samme, men i forhold til de nærmeste 3 meter |
| [`finding.py`](../../vision/finding.py) `look` | `oddness` for hvert billede. Det er første led i A og B |
| [`finding.py`](../../vision/finding.py) `Grid` `search` | gitteret på jorden, og de tre kort A, B og C |
| [`finding.py`](../../vision/finding.py) `peaks` | de højeste steder på et kort, med afstand imellem |
| [`lining_up.py`](../../vision/lining_up.py) `line_up` | skubber billederne på plads efter hinanden før C |

![Ét billede, 14 billeder lagt sammen og samme sted uden træer](../billeder/ideen.png)

*Tegnet skov, seed 31, 300 træer pr. hektar: `python3 vision/figures.py idea --seed 31 --density 300 docs/billeder/ideen.png`. Skoven er valgt, fordi den viser idéen godt.*

## Hvad skiller sig ud? (RX)

Vi leder ikke efter en person. Vi leder efter farver, der ikke ligner omgivelserne. Det kræver ingen træning.

For hver pixel gør vi to ting:

1. Træk gennemsnitsfarven af de nærmeste 3 meter fra. Så er der kun forskellen tilbage.
2. Mål, hvor usædvanlig den forskel er. En forskel på 10 er ingenting, hvis farverne plejer at svinge med 20, og meget, hvis de plejer at svinge med 2.

Et eksempel med én farve: Fem pixel har værdierne 0, 0, 0, 0 og 10. Gennemsnittet er 2, og den gennemsnitlige kvadrerede afstand (variansen) er 16. Den sidste pixel får `(10 − 2)² / 16 = 4`. De andre får `(0 − 2)² / 16 = 0,25`.

Med tre farver gør man det samme, men tager også hensyn til, at farverne følges ad. I skoven bliver rød, grøn og blå lysere samtidig, når solen rammer. En pixel, hvor kun blå stiger, bryder mønsteret og får et højt tal. En lysere plet jord gør det ikke, selv om den er lige så langt fra gennemsnittet.

Til sidst tager vi gennemsnittet af tallene over en halv meter, fordi en person er større end en pixel.

## A, B og C

Vi har et gitter på jorden. For hvert felt slår vi op i alle billeder, hvilken pixel der ser det.

- **A:** Det højeste tal, feltet har fået i noget billede.
- **B:** Gennemsnittet af de tal, feltet har fået i alle billeder.
- **C:** Gennemsnittet af *farverne* først. RX kører så én gang på det samlede billede.

Forskellen er altså kun, hvornår man lægger sammen.

## Rigtige tal fra skoven på billedet

Tallet er det højeste inden for en meter af personen, i syv af de 14 billeder:

| Dronen er (m nord) | Personen synlig | Tal ved personen | Højeste tal andre steder |
|---|---|---|---|
| −18 | 100 % | 499 | 37 |
| −10 | 100 % | 576 | 42 |
| −8 | 51 % | 265 | 42 |
| −4 | 33 % | 486 | 40 |
| −2 | 6 % | 32 | 50 |
| 2 | 15 % | 49 | 26 |
| 4 | 0 % | 10 | 18 |

Ved −4 er kun en tredjedel synlig, men det er den blå jakke, så tallet er højt. Ved −2 er der noget andet i billedet, der får et højere tal end personen.

Bagefter ser det sådan ud:

| Metode | Ved personen | Det næste sted på listen |
|---|---|---|
| A | 576 | 50 |
| B | 246 | 35 |
| C | 570 | 119 |

Tallene kan ikke sammenlignes på tværs af metoderne. Se i stedet, hvor langt personen ligger over det næste sted: 12 gange i A, 7 gange i B og 5 gange i C. Her finder alle tre ham, men C har mindst at give af.

## Hvorfor forsvinder træerne i C?

En gren 10 m oppe glider hen over jorden, når dronen flytter sig. Flytter dronen sig 28 m, glider grenen `28 · 10 / (40 − 10) = 9,3 m`. Så den blander sig med noget nyt i hvert billede og bliver til en grøn tåge. Personen ligger stille. En busk på 1 m glider kun 0,7 m, mindre end sin egen bredde, så den bliver stående.

Prisen er, at personen også bliver blandet. Er han skjult i halvdelen af billederne, er halvdelen af farven blade. I vores tegnede skove kostede det mere, end det gav: C var ikke målbart bedre end B i noget af det, vi prøvede (`docs/resultater/regnedelen.md`).

Tager dronen fejl af, hvor den var, lander personen et nyt sted i hvert billede, og C bliver sløret. `vision/lining_up.py` prøver at rette det ved at skubbe billederne, til de passer sammen. Det virker, når man kan se nok af jorden. I en tæt skov er det bladene, der bliver lagt på plads, og så bliver det værre (`docs/forsoeg.md`).
