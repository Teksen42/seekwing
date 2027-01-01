# How the code fits together

Five programs run side by side during a flight: the simulator Gazebo, the flight software PX4, the pilot program `fly`, `recorder.py` and `finder.py`. PX4 talks to Gazebo and to `fly`, and `recorder.py` receives the pictures from Gazebo. Everything else passes through files in a folder made for that one flight. The measurements afterwards read the same folder.

## The folders

| Folder | What is in it |
|---|---|
| `flight/` | the pilot program `fly`: plans the route, flies it and brings the drone home |
| `vision/drone/` | what runs while the drone is in the air: `recorder.py`, `finder.py` and what they use. On a real drone this part would be on board, with a real camera in the place of `recorder.py`. The camera's picture size and angle and the size of the field are in `vision/simulator/worlds.py`, because the simulated camera is made from them |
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
| `config.json` | `run.py` | what was flown: the seed (the number that the world is made from), the density of the trees, the route, and the problem that was simulated, if any, such as a low battery |
| `world.sdf` | `run.py` | the world for Gazebo |
| `truth.json` | `run.py` | the right answers: where people and things lie. `finder.py` never opens it |
| `flight.jsonl` | `fly` | where the drone itself believes it is, and what happens on the flight. `run.py` adds a line if something goes wrong |
| `frames.jsonl`, `frames/` | `recorder.py` | the pictures and the time of each |
| `seen.jsonl` | `finder.py` | what looked like a person, picture by picture |
| `finds.jsonl` | `finder.py` | the places that the drone reports |
| `again.txt`, `heights.txt` | `finder.py` | the places to look at again, and how high to fly above each of them once the trees there have been measured |
| `answers.jsonl` | `finder.py` | yes or no to each find after the second look |
| `answered.txt` | `finder.py` | two numbers: how many finds have been answered, and how many of them are people. With `--search-twice`, if all are answered and none is a person, the drone [searches once more](22-search-once-more.md), between the first tracks |
| `again-2.txt` | `finder.py` | the places to look at again after that second search |
| `flight.ulg` | PX4 | PX4's own log, which also has the true position |
| `result.json` | `measure.py` | the numbers for the flight, and whether it counts |

The ground station (`ground/` and `vision/flights/serve.py`) reads the same files, both during the flight and afterwards.

## From picture to find

1. **Picture to score.** Each pixel gets a number, either from `finder.look_for_people` (RX, a calculation that looks for unusual colours) or from `finder.trained_eyes` (the detector, a neural network trained to find people).
2. **Pixel to ground.** `ground_map.GroundMap` places the numbers on a map, using `geometry.py` and the position of the drone.
3. **Place to find.** `finder.Search` reports the places above the limit once they have left the picture.
4. **The second look**, if it is switched on. `treetops.Treetops` measures the trees around the find. The drone goes down, and `second_look.SecondLook` answers yes or no.

## The same everywhere in the code

- **Places** are metres north and east of the starting place, (0, 0), always in that order.
- **Time** is the simulator's seconds, not those of an ordinary clock.
- **Pictures** are 1280 × 960. RX and the map of the ground use half that size, and the detector looks at the full picture.
- **A seed** decides the whole world. Seeds 0-999 are for building and practising, 1000 and up for the final numbers.
- **The right answers** are compared with the finds only after the landing. The numbers in `result.json` come from `measure.judge_finds`.

## Where to find what

How the drone works:

| Subject | Page |
|---|---|
| how a flight is started and flown | [The drone flies](04-the-drone-flies.md) |
| searching while it flies | [The drone searches](06-the-drone-searches.md) |
| from a pixel to a place on the ground, and the search tracks | [From pixel to place on the ground](01-from-pixel-to-ground.md) |
| how the detector is used during a flight, and its speed | [The detector in the air](14-the-model-in-the-air.md) |
| flying back to each find | [The second look](15-a-second-look.md) |
| staying clear of the treetops | [Measuring the height of the trees](20-the-height-of-the-trees.md) |
| reporting a bag as a bag | [A rucksack is a clue](21-a-rucksack-is-a-clue.md) |
| people who walk, and are gone when the drone comes back | [When the person stands, sits or walks](18-when-the-person-walks.md) |
| what the drone does when it has found nobody | [The second search](22-search-once-more.md) |
| the picture without leaves | [See through the leaves](17-seeing-through-the-leaves.md) |
| wind, dim light, low battery and lost connection | [When something goes wrong](09-when-something-goes-wrong.md) |
| the web page that shows a flight | [The ground station](10-the-ground-station.md) |

How it was trained and measured:

| Subject | Page |
|---|---|
| making a forest from a seed | [A forest from a number](07-a-forest-from-a-number.md) |
| the methods A, B and C | [Three ways to search](02-three-ways-to-search.md) |
| limits, false alarms and uncertainty | [A fair comparison](03-a-fair-comparison.md) |
| the main measurement of A, B and C | [Comparing A, B and C in the simulator](08-what-finds-most.md) |
| how precisely a place is worked out | [Measured from the air](05-measured-from-the-air.md) |
| A, B and C on photographs of a real forest | [Real photographs](11-real-photographs.md) |
| the training pictures and the training | [Training the detector](12-a-trained-model.md) |
| teaching it to tell a person from a thing | [Person or thing](16-person-or-thing.md) |
| training on people who are all different | [People where no two are alike](19-no-two-alike.md) |
| making the numbers and the film again | [The same numbers again](13-the-same-numbers-again.md) |

What came of it is in `docs/results/`: [the flights over the forest](../results/flights-over-the-forest.md), [the trained detector](../results/trained-model.md), [the second look](../results/second-look.md), and A, B and C [in the simulator](../results/forests-in-the-simulator.md), [in a drawn forest](../results/drawn-forests.md) and [on real photographs](../results/real-photographs.md).

## The tests

A test has the name of the file it tests, with `test_` in front: `vision/tests/test_geometry.py` tests `vision/drone/geometry.py`. Two belong to no single file there: `test_missing_options.py` covers several programs at once, and `test_with_lock.py` covers `scripts/with-lock`. `recorder.py`, `one_frame.py`, `drawings.py`, `figures.py` and some of the programs in `vision/experiments/` have no test of their own. Every function outside the tests has types, and mypy checks them (`mypy.ini`). The tests run in the Distrobox box, a small Ubuntu system inside the computer (see [START_HERE.md](../../START_HERE.md)). Where a document says `python3 -m vision...`, it means `~/drone-build/venv/bin/python` in the box, which has the packages that are needed, and the command is run from `~/drone`.

| Part | Command |
|---|---|
| Python | `cd ~/drone && ~/drone-build/venv/bin/python -m unittest discover -s vision/tests -t .` (`test_rig.py` starts the simulator and uses the graphics card) |
| C++ | `ctest --test-dir ~/drone-build/flight` |
| The ground station | `PATH=~/drone-build/node/bin:$PATH npm test` in `ground/` |

GitHub runs all of them except `test_rig.py` on every push to `main` and on every pull request ([`tests.yml`](../../.github/workflows/tests.yml)).
