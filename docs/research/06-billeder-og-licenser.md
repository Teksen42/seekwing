# Billeder, modeller og licenser

Slået op 2026-12-25. Tjek igen, før noget hentes.

## Anbefaling

1. **RX først** (fase 4–6). Ingen træning, ingen data at hente.
2. **Rigtige billeder fra Linz** (fase 9, del 1). 361 MB, og de er taget til præcis vores spørgsmål.
3. **RF-DETR Nano, trænet videre på en del af NOMAD og vores egne billeder** (fase 9, del 2). Kun hvis tiden er der.

**Hvis træningen falder ud:** Brug RF-DETR Nano, som den kommer, eller bliv ved RX. Fase 6 afhænger ikke af det.

## Datasæt med folk set fra luften

| Navn | Indhold | Licens | Kan det hentes? | Brug her |
|---|---|---|---|---|
| AOS, farvekamera [1] | 20 sæt med 10 farvebilleder og 1 samlet, taget 1 m fra hinanden over skov | CC BY (README: 4.0, Zenodo: 3.0 AT) | ja, 361 MB | ja, fase 9 |
| AOS, samlede billeder [2] | farve og varme fra 18 flyvninger, med mærkede personer | CC BY 4.0 | ja, 5,0 GB | måske |
| NOMAD [3] | 42.825 billeder, 100 personer, 10–90 m afstand, 10 trin for hvor synlig personen er | CC BY 4.0 | på Google Drev, men 2026-12-27 svarede alle filer, at kvoten var brugt op. Hele sættet er 297 GB, og billederne er 5472 × 3078 | nej, SARD i stedet |
| SARD [4] | 1.981 billeder fra drone, 6.532 mærkede personer, 1920 × 1080 | CC BY 4.0 | ja, forfatterne har lagt det på Zenodo: https://zenodo.org/records/24034563, 4,8 GB (set 2026-12-27) | ja, fase 9, del 2 |
| HERIDAL | omkring 1.650 store billeder fra Kroatien, set oppefra | uklar. En kopi hos Roboflow siger CC BY 4.0, men er lagt op af en anden | den officielle side svarede ikke | nej |
| WiSARD [5] | 55.942 billeder, farve og varme, 20–120 m | ikke oplyst i artiklen | ja, via Google Sites | nej |
| VisDrone [6] | 10.209 billeder, mest byer | ingen licensfil | ja | nej |
| SeaDronesSee [7] | folk i vand | ingen licensfil | ja | nej, forkert emne |
| ForestPersons [8] | 96.482 billeder i skov | CC BY-NC-SA 4.0 | ja, man skal acceptere vilkår | **nej** |

ForestPersons lyder rigtig, men er taget 1,5–2 meter over jorden, under træerne. Det er ikke det, vores drone ser. Licensen tillader heller ikke kommerciel brug.

NOMAD er ikke altid set lige ned. Vinklen skifter. En model trænet på NOMAD skal derfor også se billeder fra simulatoren, som er set lige ned.

## Fra simulator til virkelighed

En model, der kun har set simulatorbilleder, lærer simulatoren at kende. En, der kun har set rigtige, har aldrig set vores flade træer. Vi måler tre ting hver for sig og skriver alle tre: trænet på rigtige, trænet på simulerede og trænet på begge. Hver af dem prøves på både rigtige og simulerede billeder. Personer, der er brugt til træning, må ikke være med i prøven. NOMAD har et nummer for hver person, så det kan deles op.

Simulatorens billeder mærkes automatisk, fordi vi ved, hvor personen ligger. Tjek 50 af dem med øjnene.

## Modeller, der finder personer

| Navn | Licens | Bemærkning |
|---|---|---|
| RF-DETR Nano (1.14.0) [9] | Apache-2.0 | valgt. Kræver mindst Python 3.11. De ekstra størrelser i `rfdetr[plus]` har en anden licens |
| D-FINE [10] | Apache-2.0 | reserve, den mindste er på 3,8 mio. parametre |
| RT-DETR | Apache-2.0 | reserve |
| YOLOX | Apache-2.0 | seneste udgave er fra 2022 |
| Ultralytics YOLO [11] | AGPL-3.0 | bruges ikke. Hele projektet skulle have samme licens, eller man skulle købe en |

En liggende person er 58 × 17 pixel i vores billede. RF-DETR Nano skalerer billedet ned til 384 × 384 og ville gøre personen til omkring 17 × 7 pixel. Derfor skal billedet deles i mindre felter først.

Den stationære har et RTX 3070 med 8 GB, så modellen trænes dér. På en computer uden NVIDIA-kort skal PyTorch installeres i CPU-udgaven, ellers hentes flere GB, som ikke kan bruges.

## Gratis grafikkort

**Kaggle** giver efter flere sider på nettet omkring 30 timer om ugen og kræver et telefonnummer. Deres egen side kunne ikke læses, så se tallet på kontoen [12]. **Google Colab** har også en gratis udgave. De oplyser ikke, hvor meget man får, og en session varer højst 12 timer [13]. Kaggle er førstevalget.

## 3D-modeller fra Gazebo Fuel

| Model | Licens | Størrelse | Bemærkning |
|---|---|---|---|
| Oak tree | CC0 | 0,6 MB | bred krone |
| Pine Tree | CC0 | 0,9 MB | smal |
| Rescue Randy | CC BY 4.0 | 11 MB | øvelsesdukke med refleksvest. Skal krediteres |
| Rescue Randy Sitting | CC0 | 3 MB | |
| Casual female, Standing person | CC0 | 26–27 MB | står op, skal lægges ned |
| Male visitor | CC0 | 0,7 MB | lille og hurtig at tegne |

Adressen er `https://fuel.gazebosim.org/1.0/OpenRobotics/models/<navn>`. Refleksvesten på Rescue Randy gør ham for nem at finde. Brug mindst tre personer med forskelligt tøj, og lav brune og grønne udgaver.

PX4's egne modeller er BSD-3 [14].

## Det, projektet bruger i dag

Set igennem 2026-12-27 i filerne, i de installerede pakker (`importlib.metadata` og `package.json`) og hos forfatterne.

| Hvad | Hvor | Licens | Ligger det i projektet? |
|---|---|---|---|
| Egetræ og fyrretræ fra Gazebo Fuel | skoven, og dermed alle billeder og videoer af den | CC0 (set 2026-12-25) | kun som billeder fra simulatoren |
| Dronen x500 fra PX4-gazebo-models | alle ture, og set udefra i videoen | BSD-3 | kun som billeder fra simulatoren |
| Himlen (`skybox.dds`) | scenerne udefra i videoen | Apache-2.0, følger med gz-rendering 8.3.0 (`/usr/share/doc/libgz-rendering8-ogre2-dev/copyright`) | kun som billeder fra simulatoren |
| Personer, buske, sten, stammer, bænke og jorden | alle verdener | vores egne, lavet i `vision/things.py` og `vision/ground.py` | ja |
| 20 sæt billeder fra Linz | fase 9, del 1 | CC BY. Kræver kredit | ét udsnit i `docs/billeder/rigtig-skov.png` |
| SARD | fase 9, del 2 | CC BY 4.0. Kræver kredit | nej |
| RF-DETR Nano med vægte fra COCO | fase 9, del 2 | Apache-2.0 | nej |
| PX4, MAVSDK, pyulog, NumPy | | BSD-3 | nej |
| Gazebo, OpenCV, PyTorch, TypeScript | | Apache-2.0 (PyTorch har flere) | nej |
| Pillow, React, Vite, Vitest | | MIT eller MIT-CMU | nej |
| Skrifttypen Geist | jordstationen | OFL-1.1 | nej, den hentes med npm |
| Stemmen i videoen | ElevenLabs, model `eleven_v4`, stemmen "Justin", lavet 2026-12-28 på et betalt abonnement | må bruges kommercielt, når den er lavet på et betalt abonnement (https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform). Om der skal stå, hvem der har lavet den, afhænger af vilkårene, så det står i `README.md` | ja, `docs/billeder/stemme` |

Casual female, Standing person og Rescue Randy Sitting fra Fuel (alle CC0) bruges kun til at prøve modellerne på nogen, de ikke er trænet på (`vision/unfamiliar.py`). Rescue Randy bruges ikke. Vores egne personer er lavet af enkle former.

## Før projektet kan blive offentligt

- Sæt kredit til Linz og SARD i `README.md`.
- Læg ikke andres billeder i projektet uden at tjekke, at licensen tillader det.
- Tjek, at ingen kode er kopieret fra JKU-ICG/AOS.
- Vægte trænet på ForestPersons eller med Ultralytics må ikke være i historikken.
- SARD viser rigtige mennesker. Brug kun egne billeder i video og README.

## Kilder

1. https://zenodo.org/records/5680949
2. https://zenodo.org/records/6382373
3. https://github.com/ArtRuss/NOMAD og https://arxiv.org/abs/2309.09518
4. https://ieee-dataport.org/documents/search-and-rescue-image-dataset-person-detection-sard
5. https://arxiv.org/abs/2309.04453
6. https://github.com/VisDrone/VisDrone-Dataset
7. https://github.com/Ben93kie/SeaDronesSee
8. https://huggingface.co/datasets/etri/ForestPersons og https://arxiv.org/abs/2603.02541
9. https://github.com/roboflow/rf-detr
10. https://github.com/Peterande/D-FINE
11. https://github.com/ultralytics/ultralytics
12. https://www.kaggle.com/docs/notebooks
13. https://research.google.com/colaboratory/faq.html
14. https://github.com/PX4/PX4-gazebo-models
