# En trænet model

En model, der er trænet til at finde mennesker, i stedet for RX. Tallene står i `docs/resultater/traenet-model.md`.

| Funktion | Gør |
|---|---|
| [`model_pictures.py`](../../vision/model_pictures.py) `one_seed` `box_around` | øvebilleder fra simulatoren med en kasse om personen |
| [`sard.py`](../../vision/sard.py) `tiles_from` `boxes_in` | de rigtige fotos, skåret på samme måde |
| [`train_model.py`](../../vision/train_model.py) `train` | træner RF-DETR Nano videre på billederne |
| [`compare_model.py`](../../vision/compare_model.py) `Detector` | kører modellen på et billede i felter og giver kasser med en score |
| [`compare_model.py`](../../vision/compare_model.py) `confidence_map` | kasserne som et kort, så A, B og C kan bruge dem som før |
| [`unfamiliar.py`](../../vision/unfamiliar.py) `main` | de samme skove med en anden figur, skovbund eller sol |
| [`model_on_real.py`](../../vision/model_on_real.py) `main` | modellen på fotos fra et sted, den ikke er trænet på |

## RX og modellen

RX spørger: *er denne farve sjælden her?* Den ved intet om mennesker. En grøn jakke i en skov er ikke sjælden, og derfor bliver den overset, selv når den ligger helt frit.

En trænet model spørger: *ligner det her noget, jeg har fået at vide er et menneske?* Den har set mange tusind billeder med en kasse om hvert menneske og har skruet på sine 30 millioner tal, til dens egne kasser passede med facit. Hvilke mønstre den bruger, kan man ikke læse ud af tallene. Det er prisen.

## Finjustering

RF-DETR Nano er allerede trænet på almindelige fotos: folk på gaden, set fra siden. Vi begynder ikke forfra, men træner den videre på vores billeder. Det hedder **finjustering**. De første lag, der ser kanter og former, passer næsten uændret. Derfor er et par tusind billeder og 12-23 minutter på grafikkortet nok.

Tre modeller, så vi kan se, hvad der hjælper:

| Model | Har set | Billeder |
|---|---|---|
| som den kommer | almindelige fotos | |
| rigtige | + SARD, skuespillere set fra en drone | 1.859 |
| simulerede | + vores egne skove, seed 300-599 | 2.349 |
| begge | + dem alle | 4.208 |

De simulerede får vi facit til gratis. Den samme skov bliver fotograferet to gange, og anden gang lyser personen lilla. De lilla pixler er personen, også mellem bladene, og kassen er den mindste, der når rundt om dem.

## Én pixel kan ødelægge en kasse

Første gang gik det ned på skov 509. Kassen om personen var 204 × 712 pixel, og et menneske er højst 64. Langt nede i hjørnet lå én grå pixel med støj: rød 132, grøn 126, blå 129. Reglen for lilla var rød og blå over 128 og grøn under, så den talte med, og så blev kassen strakt helt derned.

Den fejl gjorde ikke noget, da vi talte pixler. Én ud af 783 er ingenting. Men en kasse bestemmes af den *yderste* pixel, og så er én nok. Nu skal rød og blå ligge mere end 32 over grøn. Støjen er 3, så det når en grå pixel aldrig. Bagefter var den største kasse 63 pixel, og vi kiggede på 50 af dem.

## Del efter sted, ikke tilfældigt

SARD er klippet ud af film. Billede 500 og 501 er næsten ens. Lægger man det ene i træningen og det andet i prøven, har modellen set svaret. Derfor er alle billeder fra ét sted, et stenbrud, lagt til side og aldrig brugt til træning. Så prøver vi, om den har lært *mennesker* og ikke *det stenbrud*.

Det samme gælder skovene. Seed 300-599 er til træning, 0-99 til grænsen og 1000-1099 til tallene.

## Resultatet

Personer fundet med metode A i 100 nye simulerede skove, hver ved 300 og 400 træer, og på 548 personer i stenbruddet med én falsk alarm for hver ti billeder:

| Kigger med | Simuleret skov | Rigtige fotos |
|---|---|---|
| RX | 41 % | ikke prøvet |
| som den kommer | 56 % | 82 % |
| rigtige | 14 % | 90 % |
| simulerede | 98 % | 79 % |
| begge | 97 % | 93 % |

Den, der kun har set rigtige fotos, er dårlig i simulatoren. Den, der kun har set simulatoren, er ikke blevet bedre på rigtige fotos. **En model lærer den verden, den har set**, og 98 % i vores skov er derfor ikke 98 % i en skov. Vores skov har to slags træer, og hver person er den samme figur af ti enkle former, kun med andet tøj og andre arme og ben. Modellen har set figuren 1.500 gange før.

Har den så bare lært figuren udenad? Det prøvede vi på to måder i 100 af skovene:

| Prøve | Fundet med A | Falske alarmer pr. hektar |
|---|---|---|
| som i træningen | 98 % | 1,1 |
| en anden figur, krummet sammen, 1,2 til 1,95 m | 98 % | 1,1 |
| en anden skovbund og lavere sol | 98 % | 5,3 |

Nej, en fremmed figur finder den lige så tit. Men den er lavet af de samme glatte former, så måske har modellen bare lært "noget glat på størrelse med et menneske". Det ved vi ikke. På et nyt sted tager den omkring fem gange så tit fejl, mest af træstammer. En grænse er kun god dér, hvor den er sat.

Og hvad med C? Den er stadig sidst, 21 procentpoint efter A. Modellen er god til at se et menneske i ét skarpt billede. Det sammenlagte billede er sløret af blade, og dér ligner ingen et menneske.
