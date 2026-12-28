# Rigtige billeder

A, B og C på 20 sæt fotos fra en rigtig skov. Tallene står i `docs/resultater/rigtige-billeder.md`.

| Funktion | Gør |
|---|---|
| [`real_pictures.py`](../../vision/real_pictures.py) `fit` | finder, hvordan et billede skal flyttes for at passe på det samlede |
| [`real_pictures.py`](../../vision/real_pictures.py) `score_maps` | A, B og C, med en flytning for hvert billede i stedet for en position |
| [`real_pictures.py`](../../vision/real_pictures.py) `lamp_moves` | kontrollen: lampen skal lande samme sted i alle ti |
| [`real_pictures.py`](../../vision/real_pictures.py) `pixels_per_metre` | målestokken |
| [`real_pictures.py`](../../vision/real_pictures.py) `judge` `found_at` | fund og falske alarmer mod listen over personer |

![Ét billede og ti billeder af den samme rigtige skov](../billeder/rigtig-skov.png)

*Sæt 8, gjort lidt lysere. Fotoene fra Zenodo skal ligge i `~/drone-data/aos/sets/data`. Ringene er to personer i blåt, og det hvide er en lampe. Den nederste er med i for få billeder og tæller ikke i målingen. Foto: Nathan, Kurmi, Schedl og Bimber, [zenodo.org/records/5680949](https://zenodo.org/records/5680949), [CC BY](https://creativecommons.org/licenses/by/4.0/). Billedet til højre har vi lavet af deres ti. `python3 vision/real_pictures.py --show SET8 docs/billeder/rigtig-skov.png`*

## Hvorfor

Alt andet i projektet er simuleret. Vores træer har pæne farver og to slags blade. Hvis en metode kun vinder i vores egen skov, har vi målt vores egen fantasi. Derfor prøver vi på billeder, andre har taget over en rigtig skov.

## Kameraerne har ingen adresse

Vores regnestykke fra pixel til jord skal vide, hvor kameraet var. Det står der ikke noget om. Men forfatterne har lagt et billede ved, hvor de selv har lagt de ti sammen. Så vi kan flytte vores billeder rundt, til de passer.

Hvordan finder man den rigtige flytning blandt en million mulige? Læg billedet oven på det samlede og gang pixlerne sammen to og to. Passer mønstrene, bliver summen stor. Et lille eksempel med fem pixel:

```
   samlet:   0  0  9  1  0
   billede:  9  1  0  0  0      ingen flytning:  0·9 + 0·1 + 9·0 + 1·0 = 0
                9  1  0  0  0   flyt 1:          0·9 + 9·1 + 1·0       = 9
                   9  1  0  0   flyt 2:          9·9 + 1·1             = 82   <- her
```

Det hedder **korrelation**. En Fourier-transformation regner alle flytninger ud på én gang. Bagefter retter OpenCV de sidste små drejninger. For kamera 0 i sæt 1 blev svaret 249 pixel til venstre og 382 op.

Kan man stole på det? Der ligger en lampe på jorden, og den flytter sig ikke. Lagde vi billederne rigtigt, skal den lande samme sted i alle ti. Den lander 0,12 m fra midten i det midterste tilfælde.

Målestokken får vi med i købet. Kameraerne sidder 1 m fra hinanden. Flytter jorden sig 60 pixel fra det ene billede til det næste, er der 60 pixel på en meter.

## Hvad der skete

Uden falske alarmer finder A 17, B 22 og C 20 af 35 personer. B er bedst, også når man tillader flere falske alarmer.

Lyset betyder meget. Ti af sættene er mørke, og ti er lyse. I de mørke er der en gul trækrone, som får et højt tal i A. For at slippe for den må A's grænse sættes højt, og så overser A folk i de lyse. Får hver slags lys sin egen grænse, er A og B næsten lige gode. **En del af B's fordel er altså, at den samme grænse virker begge steder.** Trækronen er kun mærkelig fra nogle vinkler, og i et gennemsnit tæller det mindre. A med to grænser ville kræve, at dronen kendte lyset, og det kan skifte midt i en tur.

C's fejl er mest en træstamme. Den ligger på jorden og er skarp i alle billeder. At lægge sammen fjerner det, der er tilfældigt. Det fjerner ikke det, der er anderledes hver gang.

I den tegnede skov var rækkefølgen en anden: dér var A bedst, så længe kronerne var pæne og grønne, og først med blege blade faldt den bag B. Den rigtige skov ligner altså den med blege blade.

## To fejl i facit

Først fandt A kun 8 personer uden falske alarmer, og C fandt 24. Det lignede en stor sejr til C. Men A's falske alarmer viste sig at være rigtige mennesker, som ikke stod på listen. Listen var lavet ved at kigge i det *samlede* billede, altså med C's briller på. Folk, der kun kan ses i et eller to af billederne, manglede, og dem er det A, der finder.

Vi rettede listen og troede, det var i orden. Så læste en anden det igennem og fandt den samme fejl den anden vej: C's stærkeste falske alarm var også et menneske, som var sorteret fra, fordi det var med i for få billeder. **En falsk alarm er kun falsk, når nogen har kigget på den.**
