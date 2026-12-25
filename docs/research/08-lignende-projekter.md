# Hvad findes i forvejen?

Slået op 2026-12-25.

Droner, der finder folk i en simulator, er der mange af. De fleste sætter PX4, ROS, Gazebo og YOLO sammen og viser en firkant om en person på en åben plads [1, 2]. Det alene er ikke værd at bygge igen.

## Det nærmeste: LastSeen

LastSeen [3] er fra et hackathon i efteråret 2026 og er grundigt lavet. Det spørger, hvor dronen skal flyve hen. Sprogmodeller læser vidners forklaringer og laver et kort over, hvor personen nok er. På 200 prøver blev 51 % fundet inden for to timer mod 44,5 % med en voksende firkant.

Forskellen til vores:

| | LastSeen | Dette projekt |
|---|---|---|
| Spørgsmål | hvor skal man lede? | kan man se personen, når man er der? |
| Skoven | et fast tal, man har antaget: 0,4 af chancen på åben mark | det, der bliver målt |
| Kamera i simulatoren | nej, fund trækkes fra svar på rigtige billeder | ja, hvert billede bliver tegnet |
| Sprogmodeller | ja | nej |
| Styring | ruter lagt ud til PX4 | eget program i C++ |

De to passer sammen. Deres antagelse om skoven er præcis det tal, vi måler. Vi bruger ikke deres kode eller tekst.

## Forskningen bag

Gruppen i Linz har fundet på metoden og prøvet den i rigtig skov. Vi kommer ikke til at gøre det bedre. De har dog ikke lagt en samlet, åben sammenligning ud, som man kan køre selv på en bærbar, med farvekamera og de tre metoder ved samme antal falske alarmer. Vi har i hvert fald ikke fundet den.

## Hvad der kan gøre det værd at se på

- Et klart spørgsmål, hvor svaret ikke er givet.
- Hele kæden, fra motorerne starter til tallet i tabellen.
- Målinger, man kan køre igen, med usikkerhed og en regel, der var skrevet ned først.
- En ærlig del om det, der ikke virkede.

## Hvad der ikke er særligt

Autopiloten, simulatoren og træerne er andres. Søgemønstret står i enhver lærebog. RX er fra 1990. Det skal ikke fremstilles som noget andet.

## Kilder

1. https://github.com/monemati/PX4-ROS2-Gazebo-YOLOv8
2. https://arxiv.org/abs/2304.05107
3. https://github.com/h-a-forster/lastseen
