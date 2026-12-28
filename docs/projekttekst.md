# Find den, der er blevet væk

En drone flyver frem og tilbage over en skov, kigger ned med et almindeligt farvekamera, finder en person på jorden, melder stedet og lander. Det hele foregår i en simulator. Ingen rigtig drone har fløjet.

## Spørgsmålet

Træerne dækker for jorden, men dronen bevæger sig, og to meter længere fremme ser den ned gennem et andet hul. Kan man få mere ud af billederne ved at bruge dem sammen? Tre måder blev målt på de samme skove og med det samme antal falske alarmer:

- **A** leder i hvert billede for sig.
- **B** leder i hvert billede og lægger tallene sammen for hvert sted på jorden.
- **C** lægger billederne oven på hinanden, så træerne bliver til tåge, og leder så én gang.

## Svaret

A fandt 41 %, B 34 % og C 26 % i gennemsnit ved 300 og 400 træer pr. hektar (100 simulerede skove ved hver tæthed). Vi havde ventet, at C vandt. Det gjorde det ikke, og grunden er til at forstå: når en person næsten er skjult, er der måske ét billede, hvor et stykke af jakken kan ses. A har nok i det ene billede. C blander det med tyve billeder af blade, og så er farven væk.

Forspringet fra A til B er lille og usikkert. Tæller man øveskovene med, er det 2 procentpoint og kan være tilfældigt. På 20 sæt fotos fra en rigtig skov var B bedst og A dårligst. Så det ærlige svar er: C var ikke det værd her, og mellem A og B afhænger det af skoven.

Tøjet betyder mere end metoden. Blå, rød og gul bliver næsten altid fundet. Sort, brun og grøn bliver næsten aldrig fundet.

## Hvad der ikke virkede

- **At lægge billederne sammen først.** Det var projektets idé, og det kom sidst både i den skov, vi selv tegnede, og i simulatorens.
- **Grøn, brun og sort jakke.** Metoden leder efter farver, der skiller sig ud. Det gør de ikke. En model, der er trænet i at finde mennesker, klarede dem: 93 % af dem med grøn, brun eller sort jakke i simulerede skove mod 0 % før. Bygget ind i dronen fandt den alle 30 på 30 hele ture, hvor farverne gav 16. Men den er trænet på den samme simulator, så det siger intet om en rigtig skov. C var også sidst med den.
- **At kende et menneske fra en rygsæk.** Vi lagde en rygsæk i skoven i stedet for en person, og den trænede model meldte et menneske i 91 af 100 skove. Før vores træning var det 9. Den havde lært at finde det, der ikke hører til i skoven, og det er noget andet. Så trænede vi den igen med billeder af skove, hvor der lå en ting og ingen person. Nu tager den cirka hver fjerde ting for et menneske, og oftest de blå.
- **Alt, der ligner.** På marken råbte dronen op om bænke, i skoven om buske og sten. På marken hjalp det at kræve, at en plet er lang som et menneske og har mere end én farve. I skoven kan man ikke kræve det, for dér ser man sjældent hele personen. Dér hjalp det at kigge igen: dronen flyver tilbage til hvert fund og rundt om det, 25 m oppe. På 30 nye skove afviste den alle 100 falske alarmer og beholdt alle 30 personer. På 30 andre skove, hvor der også lå rygsække, sække, klapstole og telte, slap 6 af 120 ting igennem, og alle 30 personer blev fundet.
- **Den første kontrol af turene.** En drone, der landede ved det forkerte hjørne, ville have bestået. Det fandt en uafhængig gennemlæsning, og nu er der en prøve for hver måde at dumpe på.
- **Kompasset.** Dronen tog fejl af nord med op til 9,6 grader, fordi simulatoren giver jordens magnetfelt spejlvendt. Stederne på jorden blev op til 2,7 m forkerte. Med en anden kompasmodel blev det 0,3 m.

## Hvordan det er bygget

Et program i C++ planlægger ruten og styrer PX4, den samme styresoftware som sidder i rigtige droner. Gazebo tegner verden og kameraets billeder. Et program i Python regner fra pixel til sted på jorden og leder, mens dronen flyver. Det får kun billederne og den position, dronen selv tror på. Et andet program kender facit og giver point bagefter. En side i React viser turen på et kort.

Alt kan køres igen fra et tal, et seed: den samme skov, den samme person og de samme træer.
