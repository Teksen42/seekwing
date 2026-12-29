# Hvor høje er træerne?

Dronen flyver ned for at se hvert fund igen. Den skal være over trætoppene, også i en skov, ingen har målt. Derfor flyver den først rundt om hvert fund i søgehøjden og måler træerne under sig, og bagefter samme vej tilbage lavere nede.

| Funktion | Gør |
|---|---|
| [`treetops.py`](../../vision/treetops.py) `follow` | finder små hjørner i et billede og de samme hjørner i et billede fra 1 m længere fremme |
| [`treetops.py`](../../vision/treetops.py) `height_of` | regner ud, hvor højt oppe de to sigtelinjer mødes |
| [`treetops.py`](../../vision/treetops.py) `Treetops` | husker højderne på et kort og siger, hvor højt det højeste træ er |
| [`second_look.py`](../../vision/second_look.py) `how_low` | vælger højden til det ekstra kig, og [`finder.py`](../../vision/finder.py) skriver en linje i `heights.txt` for hvert fund |
| [`route.cpp`](../../flight/route.cpp) `back_lower_down` | samme vej tilbage: lodret ned, rundt om fundet og lodret op igen |
| [`main.cpp`](../../flight/main.cpp) `AfterTheSearch` | sender dronen videre fra fund til fund og hjem, hvis noget mangler |
| [`measure.py`](../../vision/measure.py) `measure_second_look` | holder dronens rigtige bane op mod hvert træ, den var over, når turen er slut |

## Tanken

Se ud ad vinduet i et tog: træerne tæt på farer forbi, og kirken langt væk står næsten stille. Fra en drone er trætoppene det, der er tæt på.

Regnet efter fra 40 m: Kameraet har en brændvidde på 686 pixels i halv størrelse. Flyver dronen 1 m frem, flytter jorden sig 686 × 1 / 40 = 17 pixels i billedet. En trætop i 20 m er kun 20 m væk og flytter sig 686 × 1 / 20 = 34 pixels. Ud fra flytningen kan man altså regne højden ud.

Dronen hælder og drejer lidt fra billede til billede, så koden regner ikke med pixels. Den tegner linjen fra hvert billede gennem hjørnet og ned mod jorden og finder den højde, hvor de to linjer er tættest på hinanden. Er de mere end 25 cm fra hinanden dér, var det ikke det samme blad, og punktet bliver smidt væk.

![Et billede fra skov 2010 med et punkt for hvert hjørne](../billeder/traetoppe.jpg)

*Skov 2010, simuleret. Punkterne er regnet ud af to billeder. Mørk er jorden, blå er 5 m, grøn er 10 m, og rød er 18 m. Man kan se granerne stige mod spidsen.*

## Hvorfor to runder

Søgningen ser hele skovbunden, men ikke alle trætoppe. Banerne ligger 28 m fra hinanden, og kameraet ser ud i en kegle: Fra 40 m er jorden i billedet 18,7 m til hver side, men en top i 30 m kun 4,7 m til hver side og 3,5 m frem og tilbage. Et højt træ midt mellem to baner når aldrig med toppen ind i billedet.

    40 m      drone
              /|\
    30 m     / | \         4,7 m til hver side
            /  |  \    A
           /   |   \   |   A står 14 m fra banen: kun de nederste 10 m er i billedet
     0 m  /____|____\__|   18,7 m til hver side

Lige under dronen er alt med. Derfor gør den sådan her ved hvert fund:

1. Den flyver derhen i 40 m, hvor der ikke er noget i vejen, og rundt om fundet. Nu har den set hver trætop på vejen lige ovenfra.
2. Den venter 4 sekunder over hjørnet, går lodret ned til den nye højde og flyver samme vej tilbage. Det er dér, modellen ser på fundet igen.
3. Den stiger lodret op til 40 m og flyver videre til det næste.

Den er altså aldrig lavt over et sted, den ikke lige har set ovenfra.

## Fra punkter til ét tal

Nogle få punkter er altid forkerte. Derfor er kortet delt i felter på 4 × 4 m, og et felt er så højt, som mindst fire af dets punkter siger. Det højeste felt inden for 12 m fra fundet er det højeste træ.

Dronen ser fundene igen fra 6 m over det træ, den målte som det højeste, men aldrig under 25 m, for det er dér, grænsen mellem ja og nej er sat. Er den i tvivl, bliver den i søgehøjden på 40 m, hvor der ikke var noget i vejen. Det er den, når et træ bliver målt til mere end 30 m, for så tæt på kameraet flytter en top sig for meget til at blive fulgt. Det er den også, når den har været over et felt uden at kunne måle noget i det.

| Det højeste træ ved fundet | Den ser igen fra |
|---|---|
| 12 m | 25 m |
| 19 m | 25 m |
| 27,3 m | 33,3 m |
| over 30 m | 40 m |
| den ved det ikke | 40 m |

Højden er målt fra det sted, dronen lettede. Det er den samme højde, den selv flyver efter, så et træ på en bakke tæller bakken med.

## Hvor godt rammer den?

Træerne på ti gamle ture og på prøveturen med træer op til 30 m er målt igen fra billederne. 1.930 træer på over 16 m stod højst 3 m fra dronens vej:

| | Målt for lavt |
|---|---|
| halvdelen af træerne | under 0,8 m |
| 19 ud af 20 | under 1,9 m |
| 99 ud af 100 | under 2,8 m |
| det værste | 3,4 m |

De højeste træer bliver målt mest for lavt: 49 af træerne er 27-30 m høje, alle i øveskov 5, og de blev i midten målt 2,1 m for lavt. Derfor er der 6 m luft. På to prøveture med de færdige regler var dronen 3,2 m over det nærmeste træ i skoven med træer på op til 30 m og 5,6 m i den sædvanlige.

Det højeste træ i hver af de ti skove er 20,0 m, og det blev målt til mellem 19,7 og 21,3 m.

`~/drone-build/venv/bin/python vision/treetops.py <tur-mapperne>`, 11 ture (skov 2010-2019 og øveskov 5) med op til 2.247 billeder hver.

## Tre fejl, før det virkede

Den første udgave målte træerne under søgningen og fløj kun én gang rundt om fundene. På ti gamle ture så det rigtigt ud, for i hver skov stod der også et højt træ tæt på en bane. En uafhængig læser regnede efter, hvad kameraet kan se, og fandt hullet mellem banerne.

Den første prøvetur med træer på op til 30 m viste den anden: Dronen var kun 2,6 m over det højeste. Der var 2 m mellem de to billeder, og en top i 30 m flytter sig så 137 pixels. Mange blev tabt, og de høje træer blev målt 5 m for lave. Med 1 m mellem billederne flytter den sig det halve.

Den tredje fandt en ny læser ved at tegne spidse kroner og lade koden måle dem: Når toppen er mere end 34 m oppe, bliver den målt flere meter for lavt igen. Derfor bliver dronen nu i 40 m, når træerne er så høje (`TOO_TALL`).

## Når noget går galt

PX4 flyver selv hjem, hvis batteriet er lavt eller forbindelsen ryger. Den stiger først til en fast højde, og den er 30 m for en drone af denne slags. Et træ kan være højere, så `run.py` sætter den til søgehøjden, 40 m (`RTL_RETURN_ALT`).

Kommer højden ikke, eller er den under 25 eller over 40 m (`height_for` i `route.cpp`), flyver dronen hjem uden at gå ned. Hænger den stille i luften i 15 sekunder uden en rute, flyver den også hjem.
