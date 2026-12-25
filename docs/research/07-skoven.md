# En skov fra et tal

Slået op 2026-12-25.

## Hvad der findes

PX4 har en lille skov, `forest.sdf`, med 25 egetræer, 5 fyrretræer og lidt græs på omkring 40 × 40 m [1]. Den er god til at prøve, om computeren kan følge med. Den er altid ens, så den kan ikke bruges til at måle.

## Sådan laves vores

Et Python-program tager et seed og en tæthed og skriver en verden som en `.sdf`-fil. Alt tilfældigt kommer fra det ene seed.

1. **Antal træer:** tæthed gange areal. 300 træer pr. hektar på 60 × 60 m er 108.
2. **Placering:** tilfældigt, men med mindst 1,5 m mellem stammerne. Der må ikke stå en stamme oven i personen.
3. **Størrelse:** Fuel-træerne er små, omkring 5–6,5 m. De skaleres til 12–20 m.
4. **Bund:** græs- og jordtekstur med pletter, sten, grene og en stub. En ensfarvet flade gør opgaven falsk nem.
5. **Lys:** solens retning og styrke er også fra seedet. Skygger skal være slået til.
6. **Person:** hvilken, hvor, hvordan de ligger, og tøjets farve.

Forskerne i Linz brugte 300, 400 og 500 træer pr. hektar i deres simulerede skov [2]. Vi går fra 0 til 600, så kurven kan ses fra start til slut.

## Faldgruber

- Træerne på Fuel har kollision på hvert blad. Det er tungt og unødvendigt. Lav egne udgaver uden, eller med en cylinder om stammen.
- Brug de samme to eller tre træfiler til hele skoven. Mange forskellige filer på én gang kan få grafikken i WSL til at gå i stå, se `01-simulator-og-miljoe.md`.
- Skyggen fra træerne kan forsvinde langt fra kameraet. Se efter i billederne.
- Skriv den målte synlige andel i `truth.json` for hver skov. 300 træer pr. hektar siger ikke i sig selv, hvor meget man kan se. Kronernes størrelse betyder lige så meget.

## Sådan måles, hvad der er synligt

Tegn den samme skov to gange fra samme sted: én gang som den er, og én gang med personen i en farve, der ikke findes andre steder, og uden skygger. Tæl personens pixel med og uden træer. Gazebo har også et kamera, der giver hver ting sin egen farve (segmentation camera). Virker det i WSL, er det nemmere.

## Kilder

1. https://github.com/PX4/PX4-gazebo-models/blob/main/worlds/forest.sdf
2. https://arxiv.org/abs/2304.13590
