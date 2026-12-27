# Simulator og miljø

Slået op 2026-12-25 og rettet 2026-12-27, da den stationære med Linux blev valgt. Intet er prøvet på den stationære endnu.

## Versioner

| Del | Version | Hvorfor den |
|---|---|---|
| PX4 | v1.18.0 (24. november 2026) | nyeste stabile udgave [1] |
| Ubuntu | 24.04 | den PX4 bygger sine udgivelser på. 26.04 er ikke støttet endnu [2] |
| Gazebo | Harmonic (gz sim 8) | den `Tools/setup/ubuntu.sh` installerer. Rettelser til maj 2029 [3] |

PX4's vejledning siger, at installationen er lavet til en ren Ubuntu og måske ikke virker på en anden udgave [2]. Har den stationære en anden Linux, giver en Distrobox-kasse netop det: en ren Ubuntu 24.04 med adgang til hjemmemappen, skærmen og grafikkortet [5]. Med NVIDIA skal kassen laves med `--nvidia`, så den bruger maskinens egen driver.

## Installation i fase 0

Tre scripts, som kan køres igen, hvis noget afbrydes:

| Script | Hvem | Hvad |
|---|---|---|
| `scripts/hent-miljoe` | af sig selv | PX4 på mærket v1.18.0 og MAVSDK-pakken [4], som bliver tjekket mod sin kontrolsum |
| `scripts/installer-miljoe` | i en terminal, fordi den bruger `sudo` | PX4's egen `ubuntu.sh --no-nuttx`, som installerer Gazebo Harmonic, og derefter MAVSDK og Gazebos Python-pakker |
| `scripts/byg-miljoe` | af sig selv | PX4 og det virtuelle Python-miljø |

`--no-nuttx` springer værktøjerne til rigtige flycomputere over. Det virtuelle miljø laves med `--system-site-packages`. Ellers kan det ikke se Gazebos pakker.

Prøvet 2026-12-27 på en ren Ubuntu 24.04 hos GitHub uden grafikkort: alle tre gik igennem på omkring 9 minutter, og `scripts/foerste-billede` gemte et billede. Uden grafikkort tegnede processoren, og simulatoren nåede 0,29 gange virkelig tid i en tom verden. PX4 fylder 2,4 GB efter bygningen.

**Plan B:** Docker-udgaven `px4io/px4-sitl-gazebo:v1.18.0`, 681 MB pakket.

## Netværk

Gazebos programmer finder hinanden med multicast. På den stationære kom det ikke igennem, nok på grund af firewallen `ufw`. `GZ_IP=127.0.0.1` hos alle programmerne løste det. Scripts og programmer her sætter det selv.

## Grafik

Gazebo skal bruge OpenGL for at tegne kameraets billede, også uden vindue, og det skal have en skærm at tegne på. Start derfor fra en terminal på selve computeren og ikke gennem ssh.

Tjek: `glxinfo -B` skal vise navnet på grafikkortet. Står der `llvmpipe`, tegner processoren.

Hvis det går galt, så prøv i denne rækkefølge:

1. **NVIDIA:** Kører maskinens egen driver? `nvidia-smi` skal svare, også i kassen. Er kassen lavet uden `--nvidia`, så slet den, og lav den igen. Hjemmemappen bliver ikke rørt.
2. **To grafikkort** (et i processoren og et rigtigt): `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia` foran kommandoen vælger NVIDIA, og `DRI_PRIME=1` vælger det andet kort på AMD.
3. Den ældre tegnemotor med `PX4_GZ_SIM_RENDER_ENGINE=ogre` [6].
4. `LIBGL_ALWAYS_SOFTWARE=1` med færre billeder i sekundet. Sammenligningen i fase 6 kan køre langsomt uden at blive forkert.

Skoven bruger de samme få træer igen og igen, så grafikkortet kun skal have hver model én gang.

## Kameraet

PX4's færdige nedadrettede kamera er 1280 × 960 med 1,74 rad (99,7 grader) og 30 billeder i sekundet [7]. Vi laver en kopi af dronen i vores egen verden med 0,873 rad (50 grader) og 4 billeder i sekundet. PX4 kan kobles på en drone, der allerede står i verdenen:

```
PX4_SYS_AUTOSTART=4014 PX4_GZ_MODEL_NAME=search_drone ./build/px4_sitl_default/bin/px4
```

Kig efter, om dronens egne ben er med i billedet. Billedet hentes i Python med `node.subscribe(Image, topic, callback)` [8]. PX4's anden vej ud, en videostrøm, er komprimeret og har ingen tid på hvert billede, så den dur ikke til måling.

## Tid

Gazebo styrer uret. PX4 sætter sit ur efter Gazebos ved hvert skridt (`GZBridge::clockCallback` i v1.18.0), så tiden på et billede og tiden i PX4's log burde være den samme. Det blev efterprøvet i fase 2: dronens egen position var 0,1 sekund for langt fremme, og det blev rettet (beslutning 36).

Simulatoren kan kun køre hurtigere end virkeligheden, så længe processoren kan følge med. Det kan ses på højden: i ti søgeture, hvor den fulgte med, var dronen højst 0,44-0,92 m fra 40 m, og i 14 ture, hvor den ikke gjorde, 0,75-3,94 m (`slowest_pace` og `height_wrong_m` i turenes `result.json`). `scripts/run` måler derfor farten i hele turen og siger til, når den falder under 80 % af den ønskede.

Den stationære er den svage del her: kører der andet tungt samtidig, bliver processoren 94-100 grader varm (`sensors`) og sætter selv farten ned. Så hjælper det ikke at give det andet lavere prioritet (`nice`), men det hjælper at flyve langsommere (`--faster 3`).

## Kilder

1. https://github.com/PX4/PX4-Autopilot/releases/tag/v1.18.0
2. https://docs.px4.io/v1.18/en/dev_setup/dev_env_linux_ubuntu
3. https://gazebosim.org/docs/latest/releases/
4. https://github.com/mavlink/MAVSDK/releases/tag/v4.7.0
5. https://distrobox.it/usage/distrobox-create/
6. https://docs.px4.io/v1.18/en/sim_gazebo_gz/
7. https://github.com/PX4/PX4-gazebo-models/blob/main/models/mono_cam/model.sdf
8. https://gazebosim.org/api/transport/13/python.html
