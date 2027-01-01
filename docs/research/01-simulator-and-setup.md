# Simulator and setup

What was looked up about the simulator, the installation, the graphics and the camera before anything was built. Written 2026-12-25, and updated 2026-12-27 when the project moved to a desktop computer with Linux. How to install it today is in [`START_HERE.md`](../../START_HERE.md).

## Versions

| Part | Version | Why this one |
|---|---|---|
| PX4 (the flight software) | v1.18.0 (24 November 2026) | newest stable release [1] |
| Ubuntu | 24.04 | the one that PX4 builds its releases on. 26.04 is not supported yet [2] |
| Gazebo (the simulator) | Harmonic (gz sim 8) | the one that `Tools/setup/ubuntu.sh` in PX4 installs. Fixes until May 2029 [3] |

PX4's guide says that the installation is made for a clean Ubuntu and may not work on another version [2]. On a computer with a different Linux, a Distrobox box (a small Ubuntu system inside the computer) gives exactly that: a clean Ubuntu 24.04 with access to the home folder, the screen and the graphics card [5]. With an NVIDIA graphics card, the box must be made with `--nvidia`, so that it uses the computer's own driver.

## Installation

Three scripts, which can be run again if something is interrupted:

| Script | What it installs |
|---|---|
| `scripts/download-tools` | PX4 at the tag v1.18.0, MAVSDK (a library for talking to the drone) [4], Node for the ground station, and the models of trees and people. Everything but PX4 is checked against its checksum |
| `scripts/install-tools` | PX4's own `ubuntu.sh --no-nuttx`, which installs Gazebo Harmonic, and then MAVSDK and Gazebo's Python packages. Uses `sudo` and asks for the password |
| `scripts/build-tools` | PX4 and the virtual environment (a separate set of Python packages for this project) |

`--no-nuttx` skips the tools for real flight computers. The virtual environment is made with `--system-site-packages`. Otherwise it cannot see Gazebo's packages.

Tried 2026-12-27 on a clean Ubuntu 24.04 at GitHub without a graphics card: all three finished in about 9 minutes, and `scripts/first-picture` saved a picture. The processor did the drawing, and the simulator reached 0.29 times real time in an empty world. PX4 takes up 2.4 GB after the build.

**Plan B** was the Docker version `px4io/px4-sitl-gazebo:v1.18.0`, 681 MB compressed. Docker runs a program in a ready-made package of its own.

## Network

Gazebo's programs find each other with multicast (one message sent to many programs at once over the network). On the desktop computer it did not get through, probably because of the firewall `ufw`. Setting `GZ_IP=127.0.0.1` for all the programs solved it. The scripts and programs here set it themselves.

## Graphics

Gazebo draws the camera's picture with OpenGL, also when it runs without a window, and it needs a screen to draw on. It must therefore be started from a terminal on the computer itself, and not over ssh.

`glxinfo -B` should show the name of the graphics card. If it says `llvmpipe`, the processor is doing the drawing.

If it goes wrong, try these in this order:

1. **NVIDIA:** is the computer's own driver running? `nvidia-smi` should answer, also in the box. If the box was made without `--nvidia`, delete it and make it again. The home folder is not touched.
2. **Two graphics cards** (one in the processor and a separate one): `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia` in front of the command selects NVIDIA, and `DRI_PRIME=1` selects the second card on AMD.
3. The older drawing engine, with `PX4_GZ_SIM_RENDER_ENGINE=ogre` [6].
4. `LIBGL_ALWAYS_SOFTWARE=1` with fewer pictures per second. The comparison of the methods can run slowly without becoming wrong.

The forest uses the same few tree models again and again, so the graphics card only needs to load each of them once.

## The camera

PX4's ready-made camera that points downwards is 1280 × 960 with an angle of view of 1.74 rad (99.7 degrees) and 30 pictures per second [7]. The project has its own copy of the drone, in its own world, with 0.873 rad (50 degrees) and 4 pictures per second. PX4 can be connected to a drone that already stands in the world:

```
PX4_SYS_AUTOSTART=4014 PX4_GZ_MODEL_NAME=search_drone ./build/px4_sitl_default/bin/px4
```

With a new camera, check that the drone's own legs are not in the picture. In Python the picture is fetched with `node.subscribe(Image, topic, callback)` [8]. PX4 can also send a video stream, but it is compressed and has no time on each picture, so it cannot be used for measuring.

## Time

Gazebo controls the clock. At every step PX4 sets its clock by Gazebo's (`GZBridge::clockCallback` in v1.18.0), so the time on a picture and the time in PX4's log should be the same. This was checked later: the drone's own position was 0.1 seconds too far ahead, and this was corrected (decision 36 in [`decision-log.md`](../decision-log.md)).

The simulator can only run faster than real time as long as the processor can keep up. When it cannot, the height suffers: on ten search flights where it kept up, the furthest that the drone got from 40 m was 0.44-0.92 m, and on 14 flights where it did not, 0.75-3.94 m (`slowest_pace` and `height_wrong_m` in the `result.json` of the flights). `scripts/run` therefore measures the speed through the whole flight and says so when it falls below 80 % of the wanted speed.

The processor is the weak part of the desktop computer: if something else heavy is running at the same time, it reaches 94-100 degrees Celsius (`sensors`) and slows itself down. Giving the other program lower priority (`nice`) does not help then, but flying more slowly does (`--faster 3`).

## Sources

1. https://github.com/PX4/PX4-Autopilot/releases/tag/v1.18.0
2. https://docs.px4.io/v1.18/en/dev_setup/dev_env_linux_ubuntu
3. https://gazebosim.org/docs/latest/releases/
4. https://github.com/mavlink/MAVSDK/releases/tag/v4.7.0
5. https://distrobox.it/usage/distrobox-create/
6. https://docs.px4.io/v1.18/en/sim_gazebo_gz/
7. https://github.com/PX4/PX4-gazebo-models/blob/main/models/mono_cam/model.sdf
8. https://gazebosim.org/api/transport/13/python.html
