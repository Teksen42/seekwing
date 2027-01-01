# Get started

This is how to get the drone flying on your own computer, and how to look at a flight afterwards.

## What you need

- Ubuntu 24.04, which the flight software PX4 needs. On another Ubuntu, or on Debian, the script `make-box` makes a box with the program Distrobox: a small Ubuntu 24.04 inside the computer, next to your own system.
- An NVIDIA graphics card. The project is built and measured on an RTX 3070 with 8 GB.
- 16 GB of memory and 40 GB of free space on the disk (`df -h ~` shows how much is free).

## Install

Type the commands in a terminal, in this order.

1. Download the project. Put it in `~/drone` (the folder `drone` in your home folder), because all commands in the documents use that folder.

   ```
   sudo apt update && sudo apt install -y git curl
   git clone https://github.com/Teksen42/seekwing.git ~/drone
   ```

2. Download PX4, MAVSDK (the library that sends commands to the drone) and the models of trees and people. It takes about 10 minutes.

   ```
   bash ~/drone/scripts/download-tools
   ```

3. Install the simulator Gazebo and the rest. The script asks for the password of the computer. `grep PRETTY_NAME /etc/os-release` shows which version of Linux you have. Run the one line that fits it.

   - Ubuntu 24.04: `bash ~/drone/scripts/install-tools`
   - Another Ubuntu, or Debian: `bash ~/drone/scripts/make-box`. The box is called `drone`. It uses the same files and the same graphics card as the rest of the computer, and it can be deleted again without leaving a trace in the rest.

4. Build PX4.

   ```
   bash ~/drone/scripts/build-tools
   ```

`bash ~/drone/scripts/check-setup` shows whether something is missing.

**If you made the box**, put `distrobox enter drone --` in front of every command from step 4 on. It runs the rest of the line inside the box: `distrobox enter drone -- bash ~/drone/scripts/build-tools`.

## Watch the drone fly

```
bash ~/drone/scripts/run --mission square --seed 1 --window
```

A window opens. The drone takes off, flies a square of 40 × 40 m and lands, and it takes about one and a half minutes. The window closes by itself.

## Search over the forest

The drone searches with a trained model: a program that has learned from pictures what a person looks like from above. The model is a download of 122 MB, and it has its own Python environment (a folder with the Python packages it needs) of a few GB:

```
mkdir -p ~/drone-data/model/trained-bags
curl -fL -o ~/drone-data/model/trained-bags/checkpoint_best_total.pth https://github.com/Teksen42/seekwing/releases/download/v1.0/trained-bags.pth
python3 -m venv ~/drone-build/venv-model
~/drone-build/venv-model/bin/pip install -r ~/drone/vision/requirements-model.txt
```

`docs/results/trained-model.md` shows how to train the model yourself, under "Run it again". This is a search with the second look, where the drone flies back to each find and looks again from lower down:

```
bash ~/drone/scripts/run --world forest --density 300 --mission search --seed 1 --detector trained --look-again --search-twice --faster 3
```

`--faster 3` runs the simulator at three times real time, as on the flights in `docs/results/`, so it takes about ten minutes, and up to sixteen if the drone finds nobody and searches once more (`--search-twice`). At the end it prints what was measured, with `"passed": true` in the last line. If the computer was busy, it can say `"disturbed": true` and that the simulator fell behind. Then the numbers do not count. Close other programs, or try `--faster 2`.

Without `--detector trained --look-again` the drone looks for colours that stand out. That needs neither the model nor its environment.

## Look at a flight afterwards, or while it is in the air

```
bash ~/drone/scripts/ground
```

This starts the ground station. Open http://localhost:8130 in the browser. At the top you choose a flight, and at the bottom you can play it. Click on a find to see it close up. To stop the ground station, press Ctrl + C in the terminal.

## Find your way around in the code

`docs/code/00-overview.md` shows which program writes which files, and where to read about the rest.
