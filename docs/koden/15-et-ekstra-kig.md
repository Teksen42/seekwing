# Er det et menneske? Kig en gang til

Dronen vender tilbage til hvert fund, før det bliver meldt (`scripts/run ... --look-again`). Tallene står i `docs/resultater/ekstra-kig.md` og `docs/resultater/traenet-model.md`.

| Funktion | Gør |
|---|---|
| [`things.py`](../../vision/things.py) `rucksack` `tarpaulin` `heap` | ting, der ikke er mennesker |
| [`unfamiliar.py`](../../vision/unfamiliar.py) `main` | lægger dem i skoven i stedet for personen og ser, om modellen melder dem |
| [`finder.py`](../../vision/finder.py) `ask_for_a_second_look` | skriver fundene i `again.txt`, når søgningen er slut |
| [`route.cpp`](../../flight/route.cpp) `around` | ruten rundt om hvert fund i den rækkefølge, `ask_for_a_second_look` giver dem: det mest sikre først. Rundt om hvert fund bliver fløjet to gange, først højt og så lavt |
| [`second_look.py`](../../vision/second_look.py) `SecondLook` | samler scoren ved hvert fund og svarer ja eller nej |
| [`measure.py`](../../vision/measure.py) `before_and_after` | fundene før og efter det ekstra kig |

## Det, modellen har lært

En model lærer det, der skiller billeder med et menneske fra billeder uden. I de skove, modellen er trænet i, var personen det eneste glatte og farvede på jorden ud over buske, sten og stammer. Så kan det være nok at lære "noget glat i en tøjfarve på størrelse med et menneske". Det ville give lige så gode tal, så længe der ikke ligger andet af den slags i skoven.

Det opdager man kun ved at lægge noget andet derud og se, om den råber op. Det kaldes en negativ prøve. Den spørger ikke "finder du personen?", men "holder du mund, når der ingen er?"

Vi lagde en rygsæk, en presenning og en bunke af de samme former dér, hvor personen plejer at ligge, i 100 skove. Så tit meldte modellen et menneske (metode A):

| Det, der lå der | Modellen, vi trænede først | Modellen før vores træning |
|---|---|---|
| et menneske | 98 % | 60 % |
| en bunke af de samme former | 97 % | 41 % |
| en rygsæk | 91 % | 9 % |
| en presenning | 68 % | 0 % |

Vores træning gjorde den meget bedre til at finde, men den holdt næsten op med at kende forskel. De 30 af 30 fra kapitel 14 betyder altså "den finder det, der ikke hører til i skoven". Det er nyttigt i en eftersøgning, men det er noget andet end at kende et menneske.

## Et glimt er ikke nok

I søgningen er det bedste billede af et sted det, der tæller (metode A). Det er godt for en person, der kun kan ses i et enkelt hul mellem bladene. Men det giver også en busk bag en gren mange chancer for i ét billede at ligne en arm og en krop.

Derfor vender dronen tilbage til hvert fund og spørger på en anden måde. Den flyver rundt om stedet i en firkant på 12 × 12 m, 25 m oppe, og får cirka 80 billeder fra alle sider. Nu er det gennemsnittet, der tæller. En tilfældighed ser kun rigtig ud fra én vinkel. Et menneske ser rigtigt ud fra flere.

Et eksempel fra skov 2039, den tur der var tættest på at gå galt:

![Seks fund, øverst fra søgningen og nederst fra det ekstra kig](../billeder/ekstra-kig.jpg)

| Fund | Søgningen, bedste billede | Gennemsnit fra 25 m | Svar |
|---|---|---|---|
| 1, busk mellem to grantoppe | 0,73 | 0,01 | nej |
| 2, grene og en grantop | 0,69 | 0,02 | nej |
| 3, busk ved en grantop | 0,69 | 0,02 | nej |
| 4, foden af et træ | 0,82 | 0,02 | nej |
| 5, gren foran en busk | 0,87 | 0,05 | nej |
| 6, personen | 0,74 | 0,31 | ja |

I søgningen var modellen mere sikker på en gren end på personen. Ingen grænse kunne have skilt dem ad. Det kan gennemsnittet, for personen er der stadig, når man ser fra en anden side, og det er grenen ikke.

Personen fik kun 0,31, for fra flere sider dækker et træ: fjerdedel for fjerdedel af runden var tallene 0,03, 0,25, 0,72 og 0,20. Grænsen må derfor ikke være den samme som i søgningen (0,65). På turene her var den 0,2. Den er valgt i 100 øveskove, hvor personerne fik mindst 0,45 og skovens egne ting højst 0,11, og den ligger tættest på de falske, for et overset menneske koster mere end en falsk alarm.

## Resultatet

Reglen er valgt i øveskovene og passer derfor til dem. Om den virker, kan kun nye skove vise. Dronen fløj over 30. Søgningen fandt alle 30 personer og råbte op 100 gange for meget. Det ekstra kig afviste alle 100 og beholdt alle 30. Det tog cirka 2½ minut mere i luften.

0 fejl betyder ikke, at der aldrig kommer en. Med 30 personer kan op til 11 % i virkeligheden gå tabt, uden at vi ville have set det. Og en rygsæk ville stadig blive meldt, for det er den samme model, der kigger. Derfor blev modellen trænet om. Det står i [kapitel 16](16-menneske-eller-ting.md), også hvorfor grænsen her så blev 0,1.

## Det mest sikre først

Dronen fløj før til det nærmeste fund og så til det næste. Det giver den korteste tur, men personen kunne komme til sidst. Nu bruger den søgningens tal til at vælge rækkefølgen. Tallet er for usikkert til at sige ja eller nej, men godt nok til at sige, hvor man skal begynde.

Regnet på 30 nye ture er personen det første sted på 28 i stedet for 7, og svaret kommer efter 65 s i stedet for 107. Til gengæld flyver dronen mere på kryds og tværs, og hele det ekstra kig tager 55 s mere (`python3 vision/order.py docs/resultater/ekstra-kig/fund.jsonl docs/resultater/ekstra-kig/fund-ting.jsonl`, tabellen står i `docs/resultater/ekstra-kig.md`).

De tal er fra, før dronen målte træerne ved hvert fund. På de to seneste prøveture (øveskov 5 og 7) gik der i snit 96 s fra det ene fund til det næste, mod 47 s på de 30 ture i `fund-varieret.jsonl`. Det første svar kom efter 109 s på dem begge, og det var personen.

## Fejlen, vi nær havde fløjet med

Den første udgave gav svaret, så snart fundet var ude af billedet. Det lyder rigtigt, men dronen bremser og hælder i hvert hjørne, og så peger kameraet et øjeblik ved siden af. På prøveturen kom alle seks svar derfor efter én side af firkanten. Testen opdagede det ikke, for dér fløj dronen altid lige. En uafhængig læser regnede prøveturen efter og fandt det, før de 30 ture blev fløjet. Bagefter har vi regnet efter, hvad fejlen ville have kostet: 2 af de 30 personer, også den i skov 2039. Nu kommer svaret, når dronen er mere end 12 m væk, og testen hælder i hjørnerne.

Den samme fejl kom igen på en anden måde. Ligger to fund tæt på hinanden, ser dronen det ene fra siden, mens den flyver rundt om det andet. Derfor skal den også have været ved alle fire hjørner om et fund, før det får svar (`corners_left` i `second_look.py`), og uden at have været mere end 12 m væk imens. Flyver den først forbi på den ene side og senere på den anden, tæller det ikke som en runde. Får fundet aldrig sin egen runde, bliver det stående.

## Personen og deres rygsæk

Det ekstra kig tæller kun kasser højst 1,5 m fra fundet (`NEAR`), for ellers kunne en busk blive reddet af naboen. To fund skal være mindst 2 m fra hinanden (`APART` i `finder.py`). De to tal skal passe sammen. Da `APART` var 3 m, hørte en person 2 m fra sin rygsæk ingen steder til:

| | Personens afstand til rygsækken: 2 m |
|---|---|
| eget fund? | nej, der var allerede et fund inden for 3 m |
| talt med i rygsækkens ekstra kig? | nej, længere væk end 1,5 m |
| når rygsækken blev afvist | forsvandt personen med den |

Med `APART` på 2 m får personen sit eget fund og sin egen runde. `forest` kan lægge rygsækken der med `beside`, og sådan er det prøvet i luften (`--left --beside`). På 10 ture over 10 nye skove blev personen meldt hver gang og rygsækken ikke én eneste gang:

![Fem fund fra skov 2540. De to første er personen og rygsækken](../billeder/rygsaek.jpg)

*Skov 2540. Fra 40 m peger søgningen på både personen (0,93) og rygsækken (0,68). Fra 25 m får de 0,85 og 0,15, og grænsen er 0,28.*

## Altid en vej hjem

Dronen må aldrig hænge i luften uden at vide, hvad den skal. Derfor slutter hver rute med en landing, og den nye rute bliver først sendt, når søgningen er forbi og dronen er på vej hjem. PX4 bliver ved den gamle, til den har hele den nye. Kommer der ingen ny, flyver den bare hjem.

Den går ned til 25 m, når det højeste træ ved fundet er 19 m eller lavere. Er træerne højere, bliver den højere oppe. Den måler dem selv, fra 40 m, lige før den går ned. Hvordan står i [kapitel 20](20-traeernes-hoejde.md).
