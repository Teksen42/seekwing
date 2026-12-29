# Menneske eller ting

Modellen fra [12](12-en-traenet-model.md) tog en rygsæk for et menneske. Her er den trænet om til `trained-things`, og her er reglen for, om den nye må bruges. Siden er den trænet to gange til: med personer, der ikke ligger ned (se [18](18-naar-personen-gaar.md)), og med mennesker, hvor ikke to er ens (se [19](19-ikke-to-ens.md)). Tallene står i `docs/resultater/traenet-model.md` og `docs/resultater/ture-over-skoven.md`.

| Funktion | Gør |
|---|---|
| [`things.py`](../../vision/things.py) `odd_thing` | en tilfældig klump af to til seks former, kun til træning |
| [`things.py`](../../vision/things.py) `sacks` `chair` `tent` | ting, modellen aldrig bliver trænet på |
| [`model_pictures.py`](../../vision/model_pictures.py) `one_seed` | med `--who things`: øvebilleder med en ting og uden en kasse |
| [`old_or_new.py`](../../vision/old_or_new.py) `verdict` | reglen: må den nye model afløse den gamle? |
| [`forest.py`](../../vision/forest.py) `forest` | med `left`: ting i den samme skov som personen |
| [`measure.py`](../../vision/measure.py) `what_lies_there` | hvilke ting der blev meldt som et menneske, og hvor mange fund der lå ved ingenting |
| [`evaluate.py`](../../vision/evaluate.py) `left_behind` | det samme over mange ture, før og efter det ekstra kig |

## Et billede uden en kasse er også et svar

Modellen lærer af billeder med en kasse om hvert menneske. Et billede uden kasser siger "her er ingen", og alt i det bliver et eksempel på noget, der ikke er et menneske. I de første øvebilleder lå der aldrig andet end buske, sten og stammer uden en kasse. Derfor kunne den slippe af sted med at lære "noget glat i en tøjfarve".

De nye øvebilleder viser 300 andre skove, hvor der ligger en ting i stedet for personen. Der er ingen kasse. Den eneste måde at få ret på er at se efter, om det er et menneske.

Halvdelen af tingene er rygsække og presenninger. Resten er klumper, hvor form, størrelse og farve er tilfældige, så der ikke er to ens. Havde alle været rygsække, kunne modellen lære rygsækken udenad og stadig melde alt andet.

## Prøv med noget, den ikke har set

Om den har lært forskellen eller kun de ting, den fik vist, kan rygsækken ikke svare på. Det kan tre ting, der ikke er i øvebillederne:

| I 100 nye skove, metode A | Gammel model | Ny model |
|---|---|---|
| den sædvanlige person | 99 | 99 |
| en figur, den ikke er trænet på | 97 | 94 |
| rygsæk, øvet | 95 | 31 |
| affaldssække, ikke øvet | 65 | 23 |
| klapstol, ikke øvet | 95 | 26 |
| telt, ikke øvet | 85 | 18 |

De tre nederste er faldet lige så meget som rygsækken. Men det er stadig cirka en ud af fire. Blå ting er de fleste af dem: 42 af 66 mod 25 af 234 i alle andre farver. Et gæt på hvorfor står til sidst.

## Reglen kom før tallene

En model kan altid se bedre ud på én måde og dårligere på en anden. Ser man tallene først, vælger man let den regel, der giver det svar, man håbede på. Derfor stod reglen i `DECISIONS.md` nr. 79, før træningen gik i gang, og `verdict` er den samme regel som kode:

| Krav | Resultat | Svar |
|---|---|---|
| højst 3 færre af 100 af den sædvanlige person | 99 mod 99 | ja |
| højst 3 færre af 100 af den fremmede figur | 94 mod 97 | ja, lige præcis |
| affaldssække, klapstol og telt: højst halvt så mange | 67 mod 245 | ja |
| højst 3 point færre på rigtige fotos | 91 mod 93 % | ja |

Den fremmede figur bestod med det mindst mulige. Den nye model er altså måske lidt dårligere til mennesker, der ser anderledes ud, og det er prisen.

## En ny model skal have nye grænser

Hver model har sin egen måde at være sikker på. Derfor er begge grænser sat igen i øveskovene, hver gang modellen er skiftet:

| Grænse | `trained-both` | `trained-things` | `trained-upright` | `trained-varied`, i dronen nu |
|---|---|---|---|---|
| i søgningen, bedste billede | 0,6543 | 0,5229 | 0,60 | 0,61 |
| i det ekstra kig, gennemsnit | 0,2 | 0,1 | 0,16 | 0,28 |

Den i det ekstra kig var tæt på at blive glemt første gang. Personen i øveskov 76 ses kun tydeligt fra én af otte sider og får 0,19 i gennemsnit. Med den gamle grænse på 0,2 havde dronen fundet personen, kigget en gang til og svaret nej. Grænserne for de to nyeste er sat i skove, hvor der også lå ting, for i en skov uden ting ser en for lav grænse fin ud.

## Prøven i luften

Øvebilleder og faste kameraer er ikke en tur. Derfor fløj dronen over 30 nye skove med én person og fire ting i hver, først med `trained-things` og siden med `trained-varied` over 30 andre:

| Efter søgningen, og efter det ekstra kig | `trained-things` | `trained-varied`, i dronen nu |
|---|---|---|
| personer fundet, af 30 | 30, 30 | 30, 30 |
| ting taget for et menneske, af 120 | 19, 6 | 40, 0 |
| andre falske alarmer | 110, 0 | 55, 0 |

De to trin hjælper hver for sig. Søgningen må gerne pege på en rygsæk for meget, for det koster kun et ekstra kig. Det er i det ekstra kig, der bliver svaret, og dér er afstanden mellem mennesker og ting blevet større: den mindst sikre person fik 0,42 og den mest sikre ting 0,26. Med `trained-things` var det 0,20 og 0,19, og 5 af de 6 ting, der slap igennem, var blå. Den nye model har set mennesker i mange slags tøj ([19](19-ikke-to-ens.md)), og på de 30 ture afviste den alle blå ting. Helt sikker er den ikke: på de 40 andre ture fik en rygsæk mere end grænsen på 0,28 tre gange (0,35, 0,47 og 0,60).

De ting, der lå tættest på personen, lå 12 m væk. Hvad der sker, når rygsækken ligger lige ved siden af sin ejer, står i [kapitel 15](15-et-ekstra-kig.md).
