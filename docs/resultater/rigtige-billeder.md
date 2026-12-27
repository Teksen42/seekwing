# A, B og C på rigtige billeder

Målt 2026-12-27 med `python3 vision/real_pictures.py --out ~/drone-data/real.jsonl` (i kassen `drone`, 20 sekunder).

20 sæt med ti billeder fra en rigtig skov. Hvert sæt er taget på samme tid af ti kameraer på en 9 m lang stang under en drone. Billederne er lavet af Nathan, Kurmi, Schedl og Bimber og ligger på https://zenodo.org/records/5680949 (CC BY 4.0). Artiklen er https://arxiv.org/abs/2111.06959.

## Resultatet

35 personer er med i mindst fire billeder. Tallene er, hvor mange af dem metoden finder, når grænsen er den samme i alle 20 sæt.

| Falske alarmer i alt | A | B | C |
|---|---|---|---|
| højst 0 | 20 | 25 | 23 |
| højst 1 | 21 | 26 | 24 |
| højst 2 | 21 | 26 | 24 |
| højst 5 | 23 | 26 | 24 |
| højst 10 | 25 | 28 | 25 |
| højst 20 | 27 | 29 | 28 |

B er bedst eller lige så god på hver linje. Forskellen mellem B og C er to-tre personer, og så få tal kan ikke afgøre, hvem af dem der er bedst. Begge finder flere end A, når der må være få falske alarmer.

## Sådan er det gjort

- Der følger ingen positioner med billederne. Hvert billede er derfor flyttet, til det passer med forfatternes eget samlede billede. Vores samling af de ti billeder ligner deres: sammenhængen i de fine detaljer er 0,86 til 0,97, hvor 1 er ens.
- RX, vinduet på en halv meter og omgivelserne på 3 m er de samme som i `vision/finding.py`. Intet er stillet på til disse billeder.
- Et fund er rigtigt inden for 1 m af personen.

## Hvad det ikke viser

- **Personerne er markeret af os i hånden** (`docs/resultater/rigtige-personer.json`). Første gang ledte vi i det samlede billede og overså fem, der kun var tydelige i enkelte billeder. Det gav A 8 i stedet for 20 ved nul falske alarmer. Nu er der også ledt efter blå pletter i hvert enkelt billede. En person, der er skjult i alle ti billeder, kender vi ikke.
- **Kun én slags tøj.** Alle har noget blåt på, og blåt er let at skelne fra en skov.
- **De 20 sæt er ikke 20 skove.** Det er den samme skov og de samme to mennesker, der går rundt. Derfor står der ingen usikkerhed på tallene: den ville se mindre ud, end den er.
- **Målestokken er et skøn.** Artiklen skriver ikke flyvehøjden. Vi regner med 50 pixel pr. meter ud fra bredden på en persons skuldre.
- En lampe, som forfatterne har lagt på jorden for at kunne sigte, er taget ud. Den er det stærkeste i næsten alle billeder.

Forfatterne måler noget andet: hvor stor en del af de udpegede pixel der er rigtige. De får 42 % for enkelte billeder og 97 % for det samlede (tabel 1). De prøver ikke B.
