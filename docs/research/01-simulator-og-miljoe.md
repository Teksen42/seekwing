# Simulator og miljø

Alt er slået op 2026-12-25. Intet er prøvet på computeren ud over at læse, hvad der er installeret.

## Versioner

| Del | Version | Hvorfor den |
|---|---|---|
| PX4 | v1.18.0 (24. november 2026) | nyeste stabile udgave [1] |
| Ubuntu | 24.04 | den PX4 bygger sine udgivelser på. 26.04 er ikke støttet endnu [2] |
| Gazebo | Harmonic (gz sim 8) | den `Tools/setup/ubuntu.sh` installerer. Rettelser til maj 2029 [3] |
| WSL | 2.5.10 er installeret, 3.0.5 er nyest | `wsl --update` før installationen |

Der er ingen Linux-distribution på computeren. `wsl --install` uden navn kan vælge en nyere Ubuntu, så navnet `Ubuntu-24.04` skal med.

## Installation i fase 0

PX4's egen vejledning til WSL2 siger, at koden skal ligge i Linux-mappen og ikke under `/mnt/c`, fordi det ellers er meget langsomt og giver fejl med rettigheder [2].

```
git clone --branch v1.18.0 --recursive https://github.com/PX4/PX4-Autopilot.git ~/PX4-Autopilot
```

Derefter to linjer, som bruger `sudo`:

```
bash ~/PX4-Autopilot/Tools/setup/ubuntu.sh --no-nuttx
sudo apt install -y mesa-utils python3-venv python3-gz-transport13 python3-gz-msgs10 ~/libmavsdk-dev_4.7.0_ubuntu24.04_amd64.deb
```

`--no-nuttx` springer værktøjerne til rigtige flycomputere over. MAVSDK-pakken (74 MB) hentes først fra udgivelsessiden [4]. Pakkenavnene til Gazebos Python-del skal efterprøves med `apt search python3-gz`, når Gazebos pakkekilde er på plads. Efter scriptet skal Ubuntu genstartes med `wsl --shutdown`, som lukker alt, der kører i WSL.

Byg og start uden vindue:

```
cd ~/PX4-Autopilot
HEADLESS=1 make px4_sitl gz_x500_mono_cam_down
```

Lav genvejen til projektet, så ingen kommando skal kende stien med mellemrum i. Stien fås med `wslpath` fra Windows-stien til projektmappen:

```
ln -s "$(wslpath 'C:\Users\...\projektmappen')" ~/drone
```

Lav det virtuelle Python-miljø med `python3 -m venv --system-site-packages ~/drone-build/venv`. Ellers kan det ikke se Gazebos pakker.

**Plan B:** Docker-udgaven `px4io/px4-sitl-gazebo:v1.18.0`, 681 MB pakket.

## Grafik i WSL2

Gazebo skal bruge OpenGL for at tegne kameraets billede, også uden vindue. I WSL2 går det gennem et lag, der hedder d3d12.

- Mesa fra version 24.3 vælger processoren (`llvmpipe`), medmindre man sætter `GALLIUM_DRIVER=d3d12` [5]. I samme tråd viser en bruger med Radeon 680M og samme Windows-udgave, at grafikkortet virker, når variablen er sat (24. december 2026).
- Gazebo på Ubuntu 24.04 i WSL2 med AMD-grafik er meldt virkende med Mesa 24.2.8 [6]. Vi fandt ingen, der har prøvet netop 860M.
- En fejl får d3d12 til at gå i stå, når omkring 180 forskellige modeller indlæses på én gang [7]. Derfor bruger skoven de samme få træer igen og igen.
- Gazebos vindue er ustabilt i WSL [8]. Vi kører uden og kigger på billederne i stedet.

Tjek: `glxinfo -B` skal vise `D3D12 (AMD Radeon...)`.

Hvis det går galt, så prøv i denne rækkefølge: variablen, `wsl --update`, den ældre tegnemotor med `PX4_GZ_SIM_RENDER_ENGINE=ogre`, Mesa fra kisak-kilden, som PX4's vejledning nævner, og til sidst `LIBGL_ALWAYS_SOFTWARE=1` med færre billeder i sekundet. Sammenligningen i fase 6 kan køre langsomt uden at blive forkert.

## Hukommelse og disk

WSL får som standard halvdelen af hukommelsen, altså omkring 16 GB, og alle tråde [9]. Det er nok at starte med. Den virtuelle disk vokser og giver ikke selv pladsen tilbage, når man sletter.

## Kameraet

PX4's færdige nedadrettede kamera er 1280 × 960 med 1,74 rad (99,7 grader) og 30 billeder i sekundet [10]. Vi laver en kopi af dronen i vores egen verden med 0,873 rad (50 grader) og 4 billeder i sekundet. PX4 kan kobles på en drone, der allerede står i verdenen:

```
PX4_SYS_AUTOSTART=4014 PX4_GZ_MODEL_NAME=search_drone ./build/px4_sitl_default/bin/px4
```

Kig efter, om dronens egne ben er med i billedet. Billedet hentes i Python med `node.subscribe(Image, topic, callback)` [11]. PX4's anden vej ud, en videostrøm, er komprimeret og har ingen tid på hvert billede, så den dur ikke til måling.

## Tid

Gazebo styrer uret. PX4 sætter sit ur efter Gazebos ved hvert skridt (`GZBridge::clockCallback` i v1.18.0), så tiden på et billede og tiden i PX4's log burde være den samme. Det skal efterprøves i fase 2: flyv hen over et mærke med fart på, og se, om fejlen vokser med farten.

## Kilder

1. https://github.com/PX4/PX4-Autopilot/releases/tag/v1.18.0
2. https://docs.px4.io/v1.18/en/dev_setup/dev_env_windows_wsl og https://docs.px4.io/v1.18/en/dev_setup/dev_env_linux_ubuntu
3. https://gazebosim.org/docs/latest/releases/
4. https://github.com/mavlink/MAVSDK/releases/tag/v4.7.0
5. https://github.com/microsoft/wslg/issues/1332
6. https://github.com/gazebosim/gz-sim/issues/2670
7. https://github.com/gazebosim/gz-sim/issues/4419
8. https://github.com/gazebosim/gz-sim/issues/3335
9. https://learn.microsoft.com/en-us/windows/wsl/wsl-config
10. https://github.com/PX4/PX4-gazebo-models/blob/main/models/mono_cam/model.sdf
11. https://gazebosim.org/api/transport/13/python.html
