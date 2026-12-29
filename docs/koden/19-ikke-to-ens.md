# Mennesker, hvor ikke to er ens

Den savnede ligner sjældent dem, modellen har øvet sig på. Derfor er `trained-varied` trænet på mennesker og tasker, som et program finder på: ny højde, ny stilling og nyt tøj hver gang. Tallene står i `docs/resultater/traenet-model.md`.

| Funktion | Gør |
|---|---|
| [`things.py`](../../vision/things.py) `anybody` | et nyt menneske for hvert seed |
| [`things.py`](../../vision/things.py) `any_bag` | en ny rygsæk eller sportstaske for hvert seed |
| [`model_pictures.py`](../../vision/model_pictures.py) `around_somebody` | steder i firkanten omkring et fund, 25 m oppe, hvor øvebillederne bliver taget |
| [`unfamiliar.py`](../../vision/unfamiliar.py) `laid` | en kvinde og en mand, som andre har tegnet, lagt ned. Kun til prøven |
| [`limits.py`](../../vision/limits.py) `best` `higher` | de to grænser for en ny model, fundet i skove, der er set før |
| [`both_looks.py`](../../vision/both_looks.py) `verdict_varied` | reglen: må den nye model afløse den gamle? |

![Tolv øvemennesker set fra 25 m](../billeder/oevemennesker.jpg)

*Udsnit af øvebilleder fra 12 skove mellem seed 300 og 567, lavet med `python3 vision/model_pictures.py --who anybody --altitudes 40 25`.*

## Det, der er ens, bliver lært udenad

Før havde alle øvemennesker samme højde og én af de samme otte jakker, og modellen så dem kun fra 40 m. Så kan den slippe af sted med at lære netop den figur. I 100 nye skove fandt søgningen den fremmede figur 97 gange, men det ekstra kig fra 25 m afviste 24 af dem igen. Af de fremmede med oliven og beige tøj blev 19 af 36 meldt, og af resten 54 af 64.

`anybody` trækker derfor lod om næsten alt:

| | Kan være |
|---|---|
| højde | 1,1-1,95 m |
| stilling | ligger (55 %), står (20 %), sidder (15 %), på hug (10 %) |
| den, der ligger | på ryggen, siden eller maven, og alt derimellem |
| knæ, hofter, skuldre, albuer | bøjet tilfældigt, men kun så langt som led kan |
| jakke, bukser, sko | hver sin farve, fra sort til hvid og fra grå til stærk |
| taske på ryggen | hver femte |

Det eneste, der går igen, er det, der gør det til et menneske: et hoved, en krop og fire lemmer med de rigtige længder, sat rigtigt sammen. Det er det, modellen skal lære.

## Tasker af samme slags

Lærer modellen, at alt med en stærk farve kan være et menneske, melder den også hver rygsæk. Derfor er der næsten lige så mange billeder af tasker, og de har ingen kasse (se [16](16-menneske-eller-ting.md)). `any_bag` bruger den samme `cloth` til farverne som `anybody`. Farven kan altså ikke skille dem ad, og kun formen er tilbage.

## Samme højde som det ekstra kig

Fra 25 m er et menneske 40 / 25 = 1,6 gange så langt i billedet som fra 40 m, og det fylder 1,6² = 2,56 gange så mange pixels. Halvdelen af arbejdet i luften sker deroppefra, så `around_somebody` tager øvebilleder fra fire af de otte steder, dronen flyver forbi. En person, der er næsten skjult, bliver ikke brugt. Den grænse er også ganget med 2,56, så den betyder det samme i begge højder.

## Fra to grænser til én dom

`limits.py` prøver alle par af grænser i skove, der er set før, og tager det par, der melder flest personer uden at melde flere ting end den gamle model. Så må grænsen i søgningen gå op, så længe det koster højst én person, for hvert fund koster 40-50 sekunder i luften:

| Grænser | Personer af 250 | Ting af 550 | Fund andre steder |
|---|---|---|---|
| gammel model, 0,60 og 0,16 | 234 | 32 | 8 |
| ny model, 0,30 og 0,28 | 249 | 24 | 828 |
| ny model, 0,41 og 0,28 | 248 | 21 | 295 |

`python3 vision/limits.py trained-upright:0.6:0.16 trained-varied docs/resultater/model/begge-trin/{nye,tredje,varieret-oeve}`

Grænserne er valgt, fordi de ser gode ud i netop de skove. Derfor tæller tallene her ikke som et resultat. Dommen er fældet i 100 andre skove, som ingen havde åbnet, og reglen for den stod i `DECISIONS.md` nr. 113, før træningen gik i gang:

| Krav | Gammel | Ny | Svar |
|---|---|---|---|
| den fremmede figur bliver meldt oftere, og ikke ved et tilfælde | 82 | 99 af 100 | ja |
| fem andre slags mennesker: højst 8 færre | 492 | 497 af 500 | ja |
| fem slags ting: højst 10 flere | 20 | 9 af 500 | ja |
| en, der går: højst 3 færre i søgningen | 100 | 100 af 100 | ja |
| rigtige fotos: højst 3 procentpoint færre | 91,6 | 91,1 % | ja |

`python3 vision/both_looks.py docs/resultater/model/begge-trin/fjerde-soegning docs/resultater/model/begge-trin/fjerde-igen trained-upright:0.6:0.16 trained-varied:0.41:0.28`
