# A, B og C på rigtige billeder

Målt 2026-12-27 med `python3 vision/real_pictures.py --out docs/resultater/rigtige-billeder.jsonl` (i kassen `drone`, omkring 30 sekunder). Tallene er rettet samme dag efter en uafhængig gennemgang, se nederst.

20 sæt med ti billeder fra en rigtig skov. Hvert sæt er taget på samme tid af ti kameraer på en 9 m lang stang under en drone. Billederne er lavet af Nathan, Kurmi, Schedl og Bimber og ligger på https://zenodo.org/records/5680949. Zenodos side siger CC BY 3.0 AT, og pakkens egen README siger CC BY 4.0. Begge kræver, at man nævner dem. Artiklen er https://arxiv.org/abs/2111.06959.

## Resultatet

35 personer er med i mindst fire billeder. Tallene er, hvor mange af dem metoden finder, når grænsen er den samme i alle 20 sæt.

| Falske alarmer i alt | A | B | C |
|---|---|---|---|
| højst 0 | 17 | 22 | 20 |
| højst 1 | 18 | 22 | 20 |
| højst 2 | 18 | 23 | 20 |
| højst 5 | 19 | 23 | 22 |
| højst 10 | 19 | 26 | 22 |
| højst 20 | 19 | 28 | 26 |

B er bedst på hver linje. Men hvorfor A er bagud, ser man først, når sættene bliver delt efter lys. De ti mørke og de ti lyse sæt er tydeligt forskellige (gennemsnitligt lys 40-47 og 113-133 af 255):

| Falske alarmer i alt | Mørke sæt, 17 personer: A / B / C | Lyse sæt, 18 personer: A / B / C |
|---|---|---|
| højst 0 | 8 / 8 / 8 | 13 / 17 / 12 |
| højst 1 | 9 / 8 / 8 | 15 / 17 / 13 |
| højst 5 | 9 / 8 / 8 | 17 / 17 / 14 |

Med hver sin grænse for mørkt og lyst er A og B næsten lige gode. En del af B's forspring er altså, at **B's grænse holder, når lyset skifter, og det gør A's ikke**. For en drone er det vigtigt, for den kender ikke lyset på forhånd. Men det er noget andet end, at B ser flere mennesker.

Forskellen mellem B og C er en til fire personer. Så få kan ikke afgøre, hvem af dem der er bedst.

## Sådan er det gjort

- **Hvor kameraerne var.** Det følger ikke med. Hvert billede er derfor flyttet, til det passer med forfatternes eget samlede billede. Lampen, som ligger stille på jorden, kan bruges som prøve: den lander 0,12 m fra midten i det midterste tilfælde og højst 0,41 m i 90 % af 172 billeder.
- **Målestokken.** Kameraerne sidder 1 m fra hinanden, så når jorden flytter sig 60 pixel fra det ene til det næste, er der 60 pixel pr. meter. Det giver 52 til 77 i de 20 sæt.
- RX, vinduet på en halv meter og omgivelserne på 3 m er de samme som i `vision/finding.py`. Intet er stillet på til disse billeder. Et fund er rigtigt inden for 1 m af personen.
- To personer er med i færre end fire billeder. De tæller hverken som fundet eller som falsk alarm.

## Hvad det ikke viser

- **Personerne er markeret af os i hånden** (`docs/resultater/rigtige-personer.json`). En person, der er skjult i alle ti billeder, kender vi ikke.
- **Kun én slags tøj.** Alle har noget blåt på, og blåt er let at skelne fra en skov.
- **Det er ikke 20 skove og 35 mennesker.** Det er den samme skov og de samme to, der går rundt. De falske alarmer går også igen: A's er mest den samme gule trækrone, og C's er mest den samme træstamme og den samme krone. Derfor står der ingen usikkerhed på tallene, for den ville se mindre ud, end den er.
- **B og C får hjælp, en drone ikke har.** Billederne er lagt på plads efter et færdigt samlet billede. En drone skal klare sig med sin egen position.
- **Ingen vind og ingen bevægelse.** De ti billeder er taget i samme øjeblik.
- **Rækkefølgen mellem A og C afhænger af målestokken.** Regner man med 40 pixel pr. meter i alle sæt, finder A 25, B 26 og C 26 ved nul falske alarmer. B var først eller delte førstepladsen i alle otte indstillinger, som gennemgangen prøvede (40, 50, 60 og målt pr. sæt, og mindst 2, 4 eller 6 billeder af et sted).

Forfatterne måler noget andet: hvor stor en del af de udpegede pixel der er rigtige. De får 42 % for enkelte billeder og 97 % for det samlede (tabel 1). De prøver ikke B.

## Rettet efter gennemgangen

Den første udgave skønnede 50 pixel pr. meter ud fra bredden på en persons skuldre og fik A 20, B 25 og C 23 ved nul falske alarmer. C's stærkeste "falske alarm" var en rigtig person, som var med i for få billeder til at tælle.
