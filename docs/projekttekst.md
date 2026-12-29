# Find den, der er blevet væk

En drone, der selv leder efter en savnet person i en skov. Den letter, flyver frem og tilbage over træerne, kigger på hvert billede fra et almindeligt farvekamera, flyver ned og kigger igen på det, den fandt, melder stedet og lander. Alt er bygget og målt i en simulator.

## Det kan den

På 30 ture over 30 nye skove fandt den personen hver gang, meldte intet andet og landede hver gang. Stedet var i midten 9 cm forkert. I hver skov lå der også en rygsæk, affaldssække, en klapstol og et telt, og den lod alle 120 ting være, også på ti andre ture, hvor rygsækken lå lige ved siden af sin ejer.

- **Den ser det, man næsten ikke kan se.** Jeg har trænet en model til at kende mennesker set lige ovenfra. Den finder også personer med grøn, brun og sort jakke, som går i ét med skovbunden.
- **Den er sikker, før den melder.** Den flyver tilbage til hvert fund, går fra 40 til 25 meters højde og flyver hele vejen rundt om det. Det fjernede alle 95 falske alarmer på de 30 ture, og ingen af personerne.
- **Den finder også en, der står eller går.** Oppefra er en, der står, kun et hoved og to skuldre: 20 af 20 blev fundet. En, der går, er væk, når dronen kommer tilbage. Derfor kender den dem på, hvordan de flyttede sig fra billede til billede, og melder, hvor de sidst var, og hvilken vej de gik: 18 af 20.
- **Den klarer vind og svagt lys.** Ti ture i vind på 8 m/s, ti med en fjerdedel af lyset og ti med tre savnede: Den fandt alle 50 personer og meldte intet andet.
- **Den kan se gennem bladene.** På vej rundt flytter bladene sig fra billede til billede, men en, der ligger stille, gør ikke. Programmet lægger billederne sammen og viser den farve, de fleste er enige om. Så kommer personen frem under træet.

## Spørgsmålet bag

Træerne dækker for jorden, men dronen bevæger sig, og to meter længere fremme ser den ned gennem et andet hul. Hvordan får man mest ud af billederne? Tre måder blev målt på de samme skove og med lige mange falske alarmer:

- **A** leder i hvert billede for sig.
- **B** leder i hvert billede og lægger tallene sammen for hvert sted på jorden.
- **C** lægger billederne oven på hinanden, så træerne bliver til tåge, og leder så én gang.

A og B finder 97 % og C 76 % i 100 simulerede skove ved 300 og ved 400 træer pr. hektar, målt med en tidligere detektor. Når en person næsten er skjult, er der måske kun få billeder, hvor et stykke af jakken kan ses. A har nok i ét af dem. C blander det med alle billederne af blade. Reglen for svaret var skrevet ned, før tallene fandtes. På fotos fra en rigtig skov, som andre har taget, fandt B flest og A færrest, men 35 personer er for få til at afgøre rækkefølgen (prøvet med en tidligere detektor).

## Tre ting fra arbejdet

- **En model lærer det, den får vist.** Den første tog en rygsæk for et menneske, fordi alt glat og farvet i øvebillederne var en person. Med 300 skove, hvor der kun lå en ting, lærte den det meste af forskellen. Mere kom med billeder af mennesker og tasker, hvor ikke to er ens. På 80 ture med den nyeste model lå der 320 ting, og 5 af dem blev taget for et menneske, alle fem en rygsæk.
- **Et facit skal prøves, ligesom koden.** En uafhængig gennemlæsning fandt, at den første kontrol af turene ville have godkendt en landing ved det forkerte hjørne. Nu er der en prøve for hver måde at dumpe på.
- **Et kompas kan tage fejl.** Dronen tog fejl af nord med op til 9,6 grader, og stederne på jorden blev op til 2,7 m forkerte. Med en anden kompasmodel blev det 0,3 m.

## Sådan er det bygget

Et program i C++ planlægger ruten og styrer PX4, den samme styresoftware som sidder i rigtige droner. Gazebo tegner verden og kameraets billeder. Et program i Python regner fra pixel til sted på jorden og leder, mens dronen flyver. Det får kun billederne og den position, dronen selv tror på. Et andet program kender facit og giver point bagefter. En side i React viser turen på et kort, mens den bliver fløjet.

Alt kan køres igen fra et tal, et seed: den samme skov, den samme person og de samme træer.
