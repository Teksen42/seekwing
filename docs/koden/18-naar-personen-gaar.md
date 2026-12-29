# Når personen står, sidder eller går

I de første målinger lå den savnede altid ned. Modellen i dronen er trænet på dem, der står, sidder og går, og melder 95 af 100 stående og 99 af 100 siddende i nye skove (`docs/resultater/traenet-model.md`). Set oppefra er en, der står, meget mindre: et hoved og to skuldre, cirka 30 × 50 cm i stedet for 1,7 m. En, der går, er til gengæld væk, når dronen kommer igen for at se efter.

| Funktion | Gør |
|---|---|
| [`things.py`](../../vision/things.py) `standing` `sitting` `walking` | den samme figur med det samme tøj, men oprejst |
| [`things.py`](../../vision/things.py) `walk_around` | sætter personen i gang i simulatoren: 1,3 m/s i en cirkel med en radius på 15 m |
| [`things.py`](../../vision/things.py) `walking_at` | hvor personen er efter så mange sekunder |
| [`walkers.py`](../../vision/walkers.py) `walker_among` | finder en, der går, blandt modellens kasser fra de sidste otte sekunder |
| [`walkers.py`](../../vision/walkers.py) `moved_on` `two_that_stay` | kan kasserne forklares med ting, der ligger stille? |
| [`finder.py`](../../vision/finder.py) `those_who_walked` | et fund til hver gående, der ikke har et |
| [`second_look.py`](../../vision/second_look.py) `SecondLook` | spørger `who_passed`, før et fund bliver afvist |
| [`try_walkers.py`](../../vision/try_walkers.py) `judge` | hvor tit en, der går, bliver kendt, og hvor tit andre bliver taget for en |
| [`try_walkers.py`](../../vision/try_walkers.py) `again` | modellens kasser, også de svage, på billederne fra ture, hvor ingen går |
| [`measure.py`](../../vision/measure.py) `judge_finds` | sammenligner et fund med, hvor personen var, da billedet blev taget |

## Kasserne på jorden

Dronen ser et sted i cirka syv sekunder, mens den flyver over det, og tager fire billeder i sekundet. I hvert billede tegner modellen kasser. Midten af en kasse bliver regnet om til et sted på jorden, præcis som et fund (kapitel [01](01-fra-pixel-til-jord.md)). Ligger personen stille, havner alle kasserne samme sted. Går personen, ligger de på en linje:

| Tid | Kassen på jorden, nord og øst |
|---|---|
| 0 s | 3,0 og -2,0 |
| 1 s | 3,0 og -0,7 |
| 2 s | 3,0 og 0,6 |
| 4 s | 3,0 og 3,2 |

1,3 m for hvert sekund, og altid samme vej. Det er en, der går mod øst. Når en er kendt, leder programmet igen i de kasser, der er tilbage, så to kan gå på samme tid. Der skal mindst fire kasser til, over mindst halvandet sekund, og farten skal være mellem 0,6 og 2,2 m/s.

Kasserne må gerne være svage. Et sted bliver kun et fund, når modellen er mindst 0,61 sikker, men til en, der går, er 0,4 nok (`WEAKER` i `finder.py`). Fire svage kasser på en linje siger nemlig mere end én. I 30 øveskove med en, der går, bliver 28 kendt på den måde mod 25 med 0,61, og i 30 med en, der står, bliver ingen taget for gående.

## To ting, der ligger stille

Der er en fælde: en rygsæk og dens ejer. Ligger de 3 m fra hinanden, kan man trække en linje fra den ene til den anden, som passer med gangfart: de første billeder viser rygsækken, de sidste viser ejeren. Den første udgave af programmet gjorde præcis det.

To spørgsmål skiller dem ad:

- **Var der også nogen, da de ikke var kommet endnu?** En, der går, er kun på et sted i et øjeblik. Rygsækken er der i alle billederne. `moved_on` fjerner de kasser, hvor der også er set noget på samme sted, mens den gående skulle være mere end 1 m væk.
- **Er der noget midt på vejen?** `two_that_stay` deler kasserne i de første og de sidste. Passer de på to faste steder med mindre end 25 cm i gennemsnit, er det to ting og ikke én, der går.

## En gren kan også gå

Dronen regner med, at alt i billedet ligger på jorden. En gren 10 m oppe gør ikke det. Set fra 40 m bliver den sat der, hvor linjen fra kameraet gennem grenen rammer jorden, og det er længere væk. Flyver dronen 4 m frem, flytter det sted sig den anden vej:

`4 · 10 / (40 - 10) = 1,33 m` hvert sekund.

Det er præcis gangfart. En ting 10 m oppe, der hele vejen lignede et menneske, ville altså blive meldt som en, der går lige imod dronen, og det ekstra kig kan ikke tage det tilbage. Programmet kunne afvise alle kasser, en gren kan forklare, men så forsvandt også dem, der virkelig gik den vej.

I stedet er det prøvet. På alle søgebillederne fra 10 ture, hvor ingen gik, tegnede modellen 706 kasser på mindst 0,4 et andet sted end på personen. Ingen af dem dannede sådan en linje (skov 2010-2019, `python3 vision/try_walkers.py read docs/resultater/model/gaaende/*varied.jsonl --threshold 0.4`, som også giver tallene fra øveskovene). Heller ikke på 57 ældre ture med de to modeller før og deres egne grænser, 0,52 og 0,60 (`DECISIONS.md` nr. 117).

## Da dronen kom igen

Et fund bliver normalt afvist, hvis modellen ikke er sikker nok fra 25 m (kapitel [15](15-et-ekstra-kig.md)). Var nogen, der gik, højst 2 m fra stedet, da fundets billede blev taget (`went_past`), bliver det i stedet stående som et menneske, og `answers.jsonl` får vejen med: hvor hurtigt, hvilken retning, og hvor de sidst blev set. Jordstationen skriver det ved fundet.

Der er kun ét fund for hvert sted. Går nogen forbi et sted, hvor der er fundet noget før, giver det ikke et nyt fund, og så ville de blive glemt. Derfor giver `those_who_walked` i `finder.py` hver gående, der ikke har noget fund, et fund fra det sidste billede af dem.

Dronen flyver ikke efter dem. Efter fem minutter i skridttempo kan de være 400 m væk i hvilken som helst retning.

## Prøven i luften

På 20 ture gik personen rundt i en cirkel, og på 20 stod de stille op. Alle 40 blev set i søgningen. De 20 stående og 18 af de 20 gående blev også meldt, og på de 90 ture, hvor ingen gik, blev ingen taget for det (`docs/resultater/ture-over-skoven.md`).

De to sidste viser, hvor reglen har sin grænse. I skov 2552 gik personen langs kanten af billedet, og de fire kasser kom inden for ét sekund. Så langt kan én, der går, kun nå 1,3 m, og det er for lidt til at skille dem fra to ting, der ligger stille.

## Hvad den ikke kan

En, der kun er set i ét til tre billeder eller i mindre end halvandet sekund, bliver ikke kendt, og så afviser det ekstra kig fundet. Den samme person bliver også meldt flere gange, for efter hver 2 m er det et nyt sted. Tallene tæller det som én fundet person og ingen falske alarmer.
