# Sådan hænger koden sammen

På en tur kører fem programmer samtidig: Gazebo, PX4, piloten `fly`, `recorder.py` og `finder.py`. PX4 er forbundet med Gazebo og `fly`, og `recorder.py` får billederne fra Gazebo. Alt andet går gennem filer i en mappe, som er turens egen. Andre programmer regner på mappen bagefter.

## En tur, fra start til resultat

`scripts/run` starter `vision/run.py`, som laver mappen, starter resten og stopper det igen.

```
  run.py  --laver-->  config.json   world.sdf   truth.json (facit)
     |
     | starter
     v
  Gazebo  <-->  PX4  <-->  fly (C++)  -->  flight.jsonl  --+
     |                       ^                             |
     | kamera                | again.txt, heights.txt,     |
     |                       | kun med --look-again        v
     |                       +------------------------  finder.py  -->  finds.jsonl
     v                                                     ^            seen.jsonl
  recorder.py  -->  frames/  frames.jsonl  ----------------+            answers.jsonl

  når dronen er landet:
  measure.py  <--  alle filerne, PX4's log (flight.ulg) og truth.json  -->  result.json
```

| Fil | Skrevet af | Indhold |
|---|---|---|
| `config.json` | `run.py` | hvad der blev fløjet: seed, tæthed, rute, problem |
| `world.sdf` | `run.py` | verdenen til Gazebo |
| `truth.json` | `run.py` | facit: hvor personer og ting ligger. Søgeprogrammet åbner den aldrig |
| `flight.jsonl` | `fly` | hvor dronen selv tror, den er, og hvad der sker på turen. `run.py` tilføjer en linje, hvis noget går galt |
| `frames.jsonl`, `frames/` | `recorder.py` | billederne og deres tid |
| `seen.jsonl` | `finder.py` | det, der lignede et menneske, billede for billede |
| `finds.jsonl` | `finder.py` | de steder, dronen melder |
| `again.txt`, `heights.txt` | `finder.py` | de steder, dronen skal se igen, og hvor højt over hvert af dem, når den har målt træerne |
| `answers.jsonl` | `finder.py` | ja eller nej til hvert fund efter det ekstra kig |
| `flight.ulg` | PX4 | PX4's egen log, også med den sande position |
| `result.json` | `measure.py` | tallene for turen, og om den tæller |

Jordstationen (`ground/` og `vision/serve.py`) læser de samme filer, både mens dronen flyver og bagefter.

## Fra billede til fund

1. **Billede til score.** `finder.look_for_people` (RX, som leder efter farver, der skiller sig ud) eller `finder.trained_eyes` (modellen) giver hver pixel et tal.
2. **Pixel til jord.** `ground_map.GroundMap` lægger tallene på et kort ved hjælp af `geometry.py` og dronens position.
3. **Sted til fund.** `finder.Search` melder de steder, der er over grænsen, når de er ude af billedet.
4. **Det ekstra kig**, hvis det er slået til. `treetops.Treetops` måler træerne ved fundet, og `second_look.SecondLook` svarer ja eller nej, når dronen har været nede.

## Det samme overalt i koden

- **Steder** er meter mod nord og øst fra verdenens midte, altid i den rækkefølge. Startstedet er (0, 0).
- **Tid** er simulatorens sekunder og ikke urets.
- **Billeder** er 1280 × 960. RX og kortet over jorden bruger halv størrelse, modellen ser på det fulde billede.
- **Et seed** bestemmer hele verdenen. 0-999 er til at bygge og øve, 1000 og op til de endelige tal.
- **Facit** møder først fundene, når dronen er landet. Tallene i `result.json` kommer fra `measure.judge_finds`.

## Hvor står hvad

| Emne | Læs |
|---|---|
| fra pixel til sted, og søgebanerne | [01](01-fra-pixel-til-jord.md) |
| metoderne A, B og C | [02](02-tre-maader-at-lede.md) |
| grænser, falske alarmer og usikkerhed | [03](03-en-fair-sammenligning.md) |
| hvordan en tur bliver startet og fløjet | [04](04-dronen-flyver.md) |
| hvor præcist et sted bliver regnet ud | [05](05-maalt-fra-luften.md) |
| søgeprogrammet i dronen | [06](06-dronen-leder.md) |
| hvordan skoven bliver lavet | [07](07-en-skov-fra-et-tal.md) |
| hovedmålingen i simulatoren | [08](08-hvad-finder-flest.md) |
| vind, mørke, batteri og mistet forbindelse | [09](09-naar-noget-gaar-galt.md) |
| jordstationen | [10](10-jordstationen.md) |
| målingen på rigtige fotos | [11](11-rigtige-billeder.md) |
| den trænede model | [12](12-en-traenet-model.md) og [14](14-modellen-i-luften.md) |
| hvordan tal og video bliver lavet igen | [13](13-de-samme-tal-igen.md) |
| det ekstra kig på hvert fund | [15](15-et-ekstra-kig.md) |
| hvordan modellen lærte forskel på et menneske og en ting | [16](16-menneske-eller-ting.md) |
| billedet uden blade | [17](17-se-gennem-bladene.md) |
| hvor højt oppe dronen skal være for ikke at ramme træerne | [20](20-traeernes-hoejde.md) |
| personer, der står, sidder eller går | [18](18-naar-personen-gaar.md) |
| øvemennesker, hvor ikke to er ens, og modellen i dronen nu | [19](19-ikke-to-ens.md) |

## Testene

Testen til en fil hedder det samme med `test_` foran: `vision/geometry.py` har `vision/test_geometry.py`. De køres i Distrobox-kassen (`START_HER.md`). Hvor et dokument skriver `python3 vision/...`, er det `~/drone-build/venv/bin/python` i kassen, som har de pakker, der skal bruges.

| Del | Kommando |
|---|---|
| Python | `cd ~/drone/vision && ~/drone-build/venv/bin/python -m unittest` (`test_rig.py` starter simulatoren og bruger grafikkortet) |
| C++ | `ctest --test-dir ~/drone-build/flight` |
| Jordstationen | `PATH=~/drone-build/node/bin:$PATH npm test` i `ground/` |
