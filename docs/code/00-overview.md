# How the code fits together

Five programs run side by side during a flight: the simulator Gazebo, the flight software PX4, the pilot program `fly`, `recorder.py` and `finder.py`. PX4 talks to Gazebo and to `fly`, and `recorder.py` receives the pictures from Gazebo. Everything else passes through files in a folder made for that one flight. The measurements afterwards read the same folder.

## The folders

| Folder | What is in it |
|---|---|
| `flight/` | the pilot program `fly`: plans the route, flies it and brings the drone home |
| `vision/drone/` | what runs while the drone is in the air: `recorder.py`, `finder.py` and what they use. On a real drone this part would come along, with a real camera in the place of `recorder.py`. The numbers of the camera and the size of the field are in `vision/simulator/worlds.py`, because the simulated camera is made from them |
| `vision/simulator/` | makes the forests, the people and the things in them |
| `vision/flights/` | starts a flight, measures what came of it and shows it |
| `vision/training/` | makes the training pictures and trains the detector |
| `vision/experiments/` | measurements that decided how the drone works. The drone needs none of them |
| `vision/film/` | the film and the figures in the documents |
| `vision/tests/` | the tests |
| `ground/` | the ground station in the browser |

A Python file is started from the folder of the project: `python3 -m vision.flights.run`.

## A flight, from start to result

`scripts/run` starts `vision/flights/run.py`, which makes the folder, starts the other programs and stops them again.

```
  run.py  --makes-->  config.json   world.sdf   truth.json (the right answers)
     |
     | starts
     v
  Gazebo  <-->  PX4  <-->  fly (C++)  -->  flight.jsonl  --+
     |                       ^                             |
     | camera                | again.txt, heights.txt,     |
     |                       | answered.txt, again-2.txt,  |
     |                       | only with --look-again      v
     |                       +------------------------  finder.py  -->  finds.jsonl
     v                                                     ^            seen.jsonl
  recorder.py  -->  frames/  frames.jsonl  ----------------+            answers.jsonl

  when the drone has landed:
  measure.py  <--  all the files, PX4's log (flight.ulg) and truth.json  -->  result.json
```

| File | Written by | Content |
|---|---|---|
| `config.json` | `run.py` | what was flown: the seed (the number that the world is made from), the density of the trees, the route, the problem |
| `world.sdf` | `run.py` | the world for Gazebo |
| `truth.json` | `run.py` | the right answers: where people and things lie. The search program never opens it |
| `flight.jsonl` | `fly` | where the drone itself believes it is, and what happens on the flight. `run.py` adds a line if something goes wrong |
| `frames.jsonl`, `frames/` | `recorder.py` | the pictures and the time of each |
| `seen.jsonl` | `finder.py` | what looked like a person, picture by picture |
| `finds.jsonl` | `finder.py` | the places that the drone reports |
| `again.txt`, `heights.txt` | `finder.py` | the places to look at again, and how high to fly above each of them once the trees there have been measured |
| `answers.jsonl` | `finder.py` | yes or no to each find after the second look |
| `answered.txt` | `finder.py` | two numbers: how many finds have been answered, and how many of them are people. If all are answered and none is a person, the drone searches once more, between the first tracks (`22-search-once-more.md`) |
| `again-2.txt` | `finder.py` | the places to look at again after that second search |
| `flight.ulg` | PX4 | PX4's own log, which also has the true position |
| `result.json` | `measure.py` | the numbers for the flight, and whether it counts |

The ground station (`ground/` and `vision/flights/serve.py`) reads the same files, both during the flight and afterwards.

## From picture to find

1. **Picture to score.** Each pixel gets a number, either from `finder.look_for_people` (RX, a method that looks for unusual colours) or from `finder.trained_eyes` (the trained model).
2. **Pixel to ground.** `ground_map.GroundMap` places the numbers on a map, using `geometry.py` and the position of the drone.
3. **Place to find.** `finder.Search` reports the places above the limit once they have left the picture.
4. **The second look**, if it is switched on. `treetops.Treetops` measures the trees around the find. The drone goes down, and `second_look.SecondLook` answers yes or no.

## The same everywhere in the code

- **Places** are metres north and east of the starting place, (0, 0), always in that order.
- **Time** is the simulator's seconds, not those of an ordinary clock.
- **Pictures** are 1280 × 960. RX and the map of the ground use half that size, and the model looks at the full picture.
- **A seed** decides the whole world. Seeds 0-999 are for building and practising, 1000 and up for the final numbers.
- **The right answers** are compared with the finds only after the landing. The numbers in `result.json` come from `measure.judge_finds`.

## Where to find what

| Subject | Read |
|---|---|
| from pixel to place, and the search tracks | [01](01-from-pixel-to-ground.md) |
| the methods A, B and C | [02](02-three-ways-to-search.md) |
| limits, false alarms and uncertainty | [03](03-a-fair-comparison.md) |
| how a flight is started and flown | [04](04-the-drone-flies.md) |
| how precisely a place is worked out | [05](05-measured-from-the-air.md) |
| the search program in the drone | [06](06-the-drone-searches.md) |
| how the forest is made | [07](07-a-forest-from-a-number.md) |
| the main measurement in the simulator | [08](08-what-finds-most.md) |
| wind, darkness, battery and lost connection | [09](09-when-something-goes-wrong.md) |
| the ground station | [10](10-the-ground-station.md) |
| the measurement on real photographs | [11](11-real-photographs.md) |
| the trained model | [12](12-a-trained-model.md) and [14](14-the-model-in-the-air.md) |
| how to make the numbers and the video again | [13](13-the-same-numbers-again.md) |
| the second look at each find | [15](15-a-second-look.md) |
| how the model learned to tell a person from a thing | [16](16-person-or-thing.md) |
| the picture without leaves | [17](17-seeing-through-the-leaves.md) |
| people who stand, sit or walk | [18](18-when-the-person-walks.md) |
| training on people who are all different | [19](19-no-two-alike.md) |
| how the drone stays clear of the treetops | [20](20-the-height-of-the-trees.md) |
| how the drone tells a bag from a person, and the model in the drone now | [21](21-a-rucksack-is-a-clue.md) |
| what the drone does when it has found nobody | [22](22-search-once-more.md) |

## The tests

The test for a file has the same name with `test_` in front: `vision/drone/geometry.py` has `vision/tests/test_geometry.py`. Every function outside the tests has types, and mypy checks them (`mypy.ini`). The tests run in the Distrobox box, a small Ubuntu system inside the computer (see `START_HERE.md`). Where a document says `python3 -m vision...`, it means `~/drone-build/venv/bin/python` in the box, which has the packages that are needed, and the command is run from `~/drone`.

| Part | Command |
|---|---|
| Python | `cd ~/drone && ~/drone-build/venv/bin/python -m unittest discover -s vision/tests -t .` (`test_rig.py` starts the simulator and uses the graphics card) |
| C++ | `ctest --test-dir ~/drone-build/flight` |
| The ground station | `PATH=~/drone-build/node/bin:$PATH npm test` in `ground/` |

GitHub runs all of them except `test_rig.py` at every push ([`tests.yml`](../../.github/workflows/tests.yml)).
