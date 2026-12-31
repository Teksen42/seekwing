# Problems and ideas along the way

This is a log of the problems that came up while the simulated search drone was built, and of the ideas that were tried, with what came of each. Of the 38 entries, 32 are solved, 5 are ideas that were left out, and 1 is still open.

The table says where each one stands, checked against the code on 2026-12-31. **Solved** means that the problem is gone, and the last column says what removed it. **Left out** means that the idea was tried and did no better than what is used instead. **Open** means that it can still happen, and the end of its section says what it would take. "Log" is a row in the [decision log](decision-log.md).

| Date | What happened | State | What solved it, or is used instead |
|---|---|---|---|
| 2026-12-29 | [A person beside their rucksack could get lost](#2026-12-29-a-person-beside-their-rucksack-could-get-lost) | open | The five errors behind it are corrected. One case is left, when the two lie 1.5-2 m apart, and then the drone still reports the bag and that its owner may be near ([log 134](decision-log.md)). |
| 2026-12-25 | [Bright stones stood out more than the jackets](#2026-12-25-the-forest-floor-had-too-many-bright-stones) | solved | Fewer and duller stones and logs ([`simple_forest.py`](../vision/simulator/simple_forest.py)). The trained detector finds the dark jackets too ([results](results/trained-model.md)). |
| 2026-12-25 | [Method C found the fewest people](#2026-12-25-c-found-fewest) | left out | The drone uses A, which looks in each picture alone ([log 62](decision-log.md)). |
| 2026-12-25 | [Two processes were slower than one](#2026-12-25-two-processes-were-slower-than-one) | solved | One thread per process ([`compare.py`](../vision/experiments/compare.py)). |
| 2026-12-25 | [Moving the pictures into place helped C at 300 trees per hectare, but not at 600](#2026-12-25-the-pictures-moved-into-place-to-fit-each-other) | left out | The drone uses A, which does not need the pictures to fit each other ([log 62](decision-log.md)). |
| 2026-12-27 | [The box with Ubuntu would not start](#2026-12-27-the-box-with-ubuntu-2404-would-not-start) | solved | [`make-box`](../scripts/make-box) gives a real limit on programs, and [`install-tools`](../scripts/install-tools) lets go of the NVIDIA files. |
| 2026-12-27 | [Gazebo was running, but nobody could find it](#2026-12-27-gazebo-was-running-but-nobody-could-find-it) | solved | Its messages stay inside the computer (`GZ_IP` in [`run.py`](../vision/flights/run.py) and [`rig.py`](../vision/simulator/rig.py)). |
| 2026-12-27 | [The program saw the flight as over before take-off](#2026-12-27-the-first-flight-ended-before-the-drone-took-off) | solved | It waits until the drone is in the air ([`main.cpp`](../flight/main.cpp)). |
| 2026-12-27 | [Four errors on the first flights: no drone, a refused start, gaps in the log, and a position 0.4 m ahead](#2026-12-27-four-errors-on-the-way-to-five-identical-flights) | solved | [`run.py`](../vision/flights/run.py) sets up PX4's folder, its log and the GPS delay, and [`main.cpp`](../flight/main.cpp) asks again if PX4 refuses. |
| 2026-12-27 | [A bad flight could pass the check](#2026-12-27-the-check-found-that-a-bad-flight-could-pass) | solved | All rules are in `what_is_wrong` in [`measure.py`](../vision/flights/measure.py), with tests. |
| 2026-12-27 | [The compass was up to 9.6 degrees wrong](#2026-12-27-the-drone-did-not-know-where-north-was) | solved | PX4's own model of the compass is used ([log 40](decision-log.md)). |
| 2026-12-27 | [The finder crashed on the first picture](#2026-12-27-the-finder-crashed-on-the-first-picture) | solved | `Poses` in [`finder.py`](../vision/drone/finder.py) can work with a single line, and a test covers it. |
| 2026-12-27 | [The finder used ten times the computing power it needed](#2026-12-27-the-finder-used-ten-times-as-much-computing-power-as-needed) | solved | One thread per process ([`finder.py`](../vision/drone/finder.py)), and lower priority than the simulator ([`run.py`](../vision/flights/run.py)). |
| 2026-12-27 | [The list of right answers lacked people that only one method had seen](#2026-12-27-the-right-answers-were-made-by-looking-the-way-one-of-the-methods-looks) | solved | Every picture was searched and the list corrected ([results](results/real-photographs.md)). |
| 2026-12-27 | [The camera had no noise](#2026-12-27-the-camera-had-no-noise-at-all) | solved | The project adds it ([`grain.py`](../vision/simulator/grain.py)). |
| 2026-12-27 | [Many forests in one program filled the memory](#2026-12-27-many-forests-in-the-same-program-filled-the-memory) | solved | Each seed gets its own process (`for_each_seed` in [`visibility.py`](../vision/simulator/visibility.py)). |
| 2026-12-27 | [Four errors in how the first 20 flights were measured](#2026-12-27-the-first-20-flights-over-the-field-had-to-be-flown-again) | solved | All four were corrected and the 20 were flown again ([log 51-53](decision-log.md)). |
| 2026-12-27 | [A forest of 1,728 trees would not start](#2026-12-27-the-large-forest-would-not-start) | solved | All trees share one link ([`forest.py`](../vision/simulator/forest.py)), and [`run.py`](../vision/flights/run.py) waits for the world. |
| 2026-12-27 | [A grey dot made the box around a person far too large](#2026-12-27-a-grey-dot-became-a-person-of-712-pixels) | solved | A pixel must be pink to count (`glowing` in [`visibility.py`](../vision/simulator/visibility.py)). |
| 2026-12-27 | [The computer ran out of memory](#2026-12-27-the-computer-ran-out-of-memory) | solved | The box has a limit on its memory, set by [`make-box`](../scripts/make-box), and [`with-lock`](../scripts/with-lock) lets one heavy job run at a time. |
| 2026-12-27 | [The computer crashed when two projects shared the graphics card](#2026-12-27-the-computer-crashed-when-two-projects-shared-the-graphics-card) | solved | [`with-lock`](../scripts/with-lock) lets one job at a time use the card. Not seen since. What in the computer gave in is not known. |
| 2026-12-27 | [Nine disturbed flights were not written down](#2026-12-27-nine-disturbed-flights-were-not-written-down-anywhere) | solved | [`evaluate.py`](../vision/flights/evaluate.py) writes every attempt, and only a sign from the computer makes a flight count as disturbed ([log 69](decision-log.md)). |
| 2026-12-27 | [The disk became full during a flight](#2026-12-27-the-disk-became-full-in-the-middle-of-a-flight) | solved | [`run.py`](../vision/flights/run.py) does not start with less than 20 GB free. |
| 2026-12-27 | [The picture saved as proof of a find showed only leaves](#2026-12-27-the-proof-of-a-find-showed-leaves) | solved | A find points to the picture where it was clearest (`clearest` in [`ground_map.py`](../vision/drone/ground_map.py)). |
| 2026-12-27 | [The second look judged a find from one side](#2026-12-27-the-second-look-saw-the-find-from-only-one-side) | solved | A find is judged after the whole way around it ([log 77 and 89](decision-log.md)). |
| 2026-12-28 | [A find was judged from the way around its neighbour](#2026-12-28-a-find-got-its-answer-on-the-way-around-its-neighbour) | solved | The drone must have been at all four corners around the find itself ([log 89](decision-log.md)). |
| 2026-12-28 | [Two still things were taken for one person who walks](#2026-12-28-two-things-that-lay-still-became-one-person-who-walked) | solved | `moved_on` and `two_that_stay` in [`walkers.py`](../vision/drone/walkers.py) tell them apart, with tests. The one later case is [the rucksack below](#2026-12-31-a-rucksack-that-walked). |
| 2026-12-28 | [A check against branches threw out a real person](#2026-12-28-a-check-against-branches-threw-out-a-real-person) | solved | The check is gone, and four pictures are enough ([log 97](decision-log.md)). |
| 2026-12-28 | [A better model failed its test because of a limit](#2026-12-28-a-better-model-failed-because-the-limit-was-set-in-the-wrong-place) | solved | Limits are set in forests with things in them. The model then passed at the third attempt ([log 111](decision-log.md)). |
| 2026-12-28 | [Fifty forests were too few to set a limit](#2026-12-28-fifty-forests-were-too-few-to-set-a-limit) | solved | The limits were set on 150 forests and passed in 100 new ones ([log 110 and 111](decision-log.md)). |
| 2026-12-29 | [A walking person was recognised but not reported](#2026-12-29-a-walking-person-that-the-drone-recognised-was-never-reported) | solved | Everyone recognised as walking gets a find (`those_who_walked` in [`finder.py`](../vision/drone/finder.py), [log 116](decision-log.md)). |
| 2026-12-29 | [38 finds on one flight](#2026-12-29-38-finds-on-one-flight) | solved | The limit in the search was raised, by a rule that counts the empty places on a flight ([`limits.py`](../vision/experiments/limits.py), [log 119](decision-log.md)). |
| 2026-12-30 | [Looking again from 40 m, in a wider square, gave more false reports](#2026-12-30-a-wider-square-over-tall-trees) | left out | The drone goes down to 6-8 m above the trees ([log 143 and 147](decision-log.md)). |
| 2026-12-30 | [How much a find moves did not tell people from things](#2026-12-30-does-the-find-stay-in-the-same-place) | left out | What looks like a bag counts against a person ([log 142](decision-log.md)). |
| 2026-12-31 | [The drone passed 1.8 m over a tall tree](#2026-12-31-the-same-6-m-of-air-over-every-tree) | solved | It keeps 8 m above tall trees ([log 147](decision-log.md)). |
| 2026-12-31 | [A rucksack was reported as a person who walks](#2026-12-31-a-rucksack-that-walked) | solved | What is clearly a bag is reported as a bag ([log 148](decision-log.md)). |
| 2026-12-31 | [The drone searched while the finder hung](#2026-12-31-a-search-with-nobody-looking) | solved | The drone stays on the ground until the finder is ready ([log 149 and 155](decision-log.md)). Why the finder hung is not known. |
| 2026-12-31 | [Training on pictures of chairs did not help with the folding chair](#2026-12-31-pictures-of-chairs-for-the-detector) | left out | The detector from before, which takes 4 of 300 folding chairs for a person ([log 161](decision-log.md)). |

The sections below are in the order that things happened, with the newest at the bottom. Each has a date, what was tried, what happened and what I learned. The numbers are from that day.

Some words are used all the way down. **A**, **B** and **C** are the three methods that the project compares: A looks in each picture alone, B adds up what is found in each picture at the same spot on the ground, and C lays the pictures on top of each other and looks once. A **seed** is the number that a forest is made from. The **limit** is how sure a method must be before something counts as a find. Seeds under 1000 were kept for practice.

The first tests here were run on practice forests, while the measurement in the drawn forest was being built. The programs that tried several versions at once are not saved, so the numbers are there to learn from and not to quote. The final numbers are in `docs/results/drawn-forests.md`.

## 2026-12-25: The forest floor had too many bright stones

**Tried:** 80 stones, 40 logs and 100 ferns per hectare, with all levels of brightness equally often.

**Happened:** Even in an open field, only 3 of 10 were found. A bright stone stood out more than a red or yellow jacket, and to avoid false alarms the limit had to be so high that the people were lost too.

**Changed:** First there were half as many stones, fewer logs and ferns, and most of them mossy and dark. That gave 31 of 100. Then the brightest stones and logs were made a little darker and warmer in colour, and the red and the yellow jacket a little clearer. That gave 65 of 100: everyone with a red, yellow, blue, white and grey jacket, and almost nobody with a black, brown and green one.

**Learned:** The result depends on what else is lying in the forest. I only adjusted the version without trees, where the three methods are almost the same, so the choice did not help one of them. The forest in the simulator will have the same problem.

**Solved:** The stones and logs in the simulator got the same dull colours (`vision/simulator/things.py`). With the first detector, bushes and stones were still behind the false alarms there. The drone now uses a trained detector, which also finds people in black, brown and green jackets (`docs/results/trained-model.md`).

## 2026-12-25: C found fewest

**Tried:** The three methods on 57 forests at 300 and at 600 trees per hectare. They looked with a simple RX, a method that finds colours that stand out from the whole picture.

**Happened:** At one false alarm per hectare:

| Trees | A | B | C |
|---|---|---|---|
| 300 | 66 % | 54 % | 42 % |
| 600 | 40 % | 28 % | 24 % |

I had expected the opposite. A small calculation in `docs/research/05-seeing-through-the-trees.md` pointed to C. But there, A was the average of the single pictures. Here A is allowed to choose the best of all the pictures, and that is also what a drone can do.

**Why:** At 300 trees the best picture showed 88 % of the person on average. Then one good picture is enough, and C mixes it with all the bad ones.

**Tried in order to help C:**

- *Compare with the nearest 3 metres instead of the whole picture.* It helped C in three of four kinds of forest and did not harm A and B. Kept for all three (`docs/decision-log.md` number 22).
- *The median of the colours instead of the average.* Worse: 40 % against 42 % at 300 trees and 15 % against 22 % at 600. When the person is hidden in more than half of the pictures, they disappear completely.
- *Thinner crowns (600 trees, 15 % leaves in each layer) and many more trees (1,000 trees, 25 % leaves).* 40 forests of each. A was still at least as good as C.
- *A picture for every metre instead of every second metre.* No difference above 2 percentage points for any of the methods.

**Learned:** A must be measured on all pictures from the flight, otherwise the comparison is not fair. And the question has become sharper: what does it take for C to win? One guess was that the crowns of the trees must themselves be full of things that look like a find. That was tested in `docs/results/drawn-forests.md`. It was enough to make A lose to both B and C, but not enough to make C beat B.

**Used instead:** Method A, in the simulator's forest too (`docs/decision-log.md` number 62). With the trained detector it also finds more than C (`docs/results/trained-model.md`).

## 2026-12-25: Two processes were slower than one

**Tried:** Calculating several forests at the same time, with one process (one running copy of the program) for each.

**Happened:** Two processes took about 11 seconds per forest, where one took 8. NumPy, the library that does the calculations, started one thread for each core of the processor in each process, and the threads got in each other's way.

**Changed:** One thread per process (`OPENBLAS_NUM_THREADS` at the top of `vision/experiments/compare.py`).

## 2026-12-25: The pictures moved into place to fit each other

**The question:** C copes badly when the drone is wrong about where it is. Does it help if the pictures are first moved into place so that they fit each other?

**Tried:** `vision/experiments/lining_up.py` moves each picture north, south, east and west until it fits the average of the others best. This is repeated up to four times. All three methods get the same corrected positions.

This was done on practice forests only: seeds 0 to 99 at 300 trees and 0 to 49 at 600. The limits are set on the same forests that are counted on, so the numbers are slightly too good. They can be compared with each other, but not with the final numbers in `docs/results/drawn-forests.md`.

| Trees per hectare | Error | A | B | C | C after the pictures are moved into place |
|---|---|---|---|---|---|
| 300 (100 forests) | none | 62 % | 58 % | 54 % | 54 % |
| 300 | position 0.5 m | 62 % | 58 % | 35 % | 51 % |
| 300 | tilt 1 degree | 55 % | 56 % | 34 % | 51 % |
| 600 (50 forests) | none | 50 % | 34 % | 28 % | 26 % |
| 600 | position 0.5 m | 50 % | 34 % | 12 % | 14 % |
| 600 | tilt 1 degree | 44 % | 32 % | 22 % | 16 % |

`python3 -m vision.experiments.table docs/results/lined-up.jsonl docs/results/lined-up.jsonl` gives the table with uncertainty.

**Happened:** At 300 trees C came almost back to what it can do without errors. The gain is 16 percentage points with a wrong position (95 % limits 8 to 24) and 17 with a wrong tilt (9 to 26), measured on the same forests. B did not change measurably. C still did not get above B.

At 600 trees it did not help. With a wrong tilt A and C found fewer than before, but for C that is within the uncertainty.

**Why:** I measured on 12 forests how far the pictures were from each other when the position was 0.5 m wrong (the program is not saved):

| Trees per hectare | Before | After, median of the forests |
|---|---|---|
| 300 | 0.70 m | 0.05 m |
| 600 | 0.70 m | 1.22 m |
| 600, green pixels skipped | 0.70 m | 0.38 m |

At 600 trees three quarters of the ground is covered, so it is the leaves that are laid on top of each other and not the ground. The leaves hang higher up and fit in a different place. Skipping the green pixels is better than nothing, but 8 of the 12 forests were still above 0.3 m.

**Learned:** In a forest where half of the ground can be seen, the pictures themselves can correct the error of the drone. In a dense forest they cannot do it in this way, and that is where C was meant to show its value. Then either the drone must know its position and tilt well, or only the ground must be used to move the pictures into place. In the drawn forest the ground is flat and the leaves stand still, so it must be tried again in the simulator before anybody trusts it.

**Used instead:** Method A, which looks in each picture alone, so the pictures do not have to fit each other. Moving them into place has not been tried in the simulator.

## 2026-12-27: The box with Ubuntu 24.04 would not start

**Tried:** `scripts/make-box`, which makes a Distrobox box (a small Ubuntu system inside the computer) with `--nvidia`, on a computer where Docker was already installed.

**Happened:** The box stopped at once with `Cannot fork`: it was not allowed to start a single program.

**Why:** Distrobox 1.7.0 writes `--pids-limit=-1`, which means no limit on the number of programs. Podman, the program that runs the box, passes this on as 0, and `runc` 1.5.3, which comes with Docker, reads 0 as "at most zero". Tested with four values: -1 and 0 fail, 4096 and the default work.

**Changed:** `scripts/make-box` gives a real number, 32768.

**Then came the next one:** `cmake` could not be installed in the box, and after that `libdirectfb` could not either. `--nvidia` lends the box all the files of the computer with "nvidia" in their name, also `NVIDIA-CUDA.cmake` and `libdirectfb_nvidia.so`, which the packages want to write themselves. `scripts/install-tools` now removes the loan of those files before it installs.

**Learned:** The same box worked on a computer at GitHub. That one had no NVIDIA card, and I did not write down which `runc` it had. A test on another computer does not catch what is special about this one.

## 2026-12-27: Gazebo was running, but nobody could find it

**Tried:** `scripts/first-picture` in the box. The simulator Gazebo started, but the flight software PX4 wrote "Waiting for Gazebo world" until it gave up, and `gz topic -l` showed nothing.

**Why:** Gazebo's programs find each other by calling out to everyone on the network (multicast), and that did not get through. The computer has the firewall `ufw` turned on, and that is probably the cause. It has not been tested, because then the firewall would have to be turned off.

**Changed:** `GZ_IP=127.0.0.1` for all of Gazebo's programs, so that the messages stay inside the computer. It did not help to set it only for the program that asked.

## 2026-12-27: The first flight ended before the drone took off

**Tried:** `scripts/run --mission square --seed 1`.

**Happened:** `fly`, the program that controls the flight, reported that the motors had stopped a moment after they had started.

**Why:** PX4 sends the state of the motors once a second. Just after the start, the last message still said "off", and `fly` read it as "landed".

**Changed:** `fly` first waits until the drone is in the air, and then until the motors are off.

**Learned:** A state that is sent to you is always a little old. Wait for something that cannot have been true before.

## 2026-12-27: Four errors on the way to five identical flights

**No drone in the world (04:41 and 04:42).** PX4 was given its own `etc` folder, so that it could read the project's list of what the log must save. The folder lacked the start program `rcS`, and so PX4 started without setting anything going. Now the folder points to PX4's own files, and only the list belongs to the project.

**"Denied" (04:47).** PX4 now and then refused to change to the mission just after the start. `fly` now chooses the mission before the motors start, and tries again for up to 10 seconds.

**Gaps in the log (04:38, seed 4).** The log lacked 2.0 seconds, and that was the landing. The flight failed even though the drone had landed. A flight of 29 MB lost 3.8 seconds. PX4 now writes only ten kinds of lines, and a flight with gaps does not count.

**The drone was 0.4 m ahead of itself** (`docs/decision-log.md` number 36). This was found by moving the drone's own position back and forth in time until it fitted the true one best.

**Learned:** All four first looked like errors in the flying, and none of them was. Look in the log before you change anything on the drone.

## 2026-12-27: The check found that a bad flight could pass

**Tried:** A review of the first flights (the square and the field with markers) with the raw log files.

**Happened:** Among other things, it found that a drone that lands at the third corner would pass. The last corner is also the starting place, and the drone had been there. A flight with a marker 2.19 m wrong also passed, although the limit is 2 m, because nothing checked it.

**Changed:** The rules are now in one place, `what_is_wrong` in `vision/flights/measure.py`, with tests for each way to fail. The corners must be reached in order, the drone must land in the right place and keep its height, and the markers are included.

**Learned:** Write the test for a bad flight before you trust that a flight is good.

## 2026-12-27: The drone did not know where north was

**Tried:** The practice field with the markers again (`scripts/run --world markers --seed 1`), after the position was corrected.

**Happened:** With the true position, the markers were placed within 9 cm. With the drone's own, the error was up to 2.7 m, which is worse than before.

**Why:** The direction of the compass was up to 9.6 degrees wrong. The error grew slowly to one side when the drone flew north, and to the other side when it flew south. PX4 also wrote in the log that it had corrected the vertical axis of the compass by 0.41 gauss, which is almost the whole magnetic field of the earth.

The reason is that Gazebo gives the magnetic field in a mirrored coordinate system. When the drone is level, the difference between magnetic north and true north is calculated with the wrong sign. When it tilts, the vertical field is subtracted instead of added.

**Changed:** PX4's own model of the compass is used instead (`docs/decision-log.md` number 40). The error fell to at most 0.6 degrees and 0.31 m.

**Learned:** It almost went wrong in the opposite way. The error before was mostly under the limit, and then I would have believed that A, B and C were being tested with an ordinary drone. When an error has a pattern, it is not noise.

## 2026-12-27: The finder crashed on the first picture

**Tried:** `scripts/evaluate --world field --seeds 0-19`. Flight number two gave no result.

**Happened:** The finder, the program that searches the pictures during the flight, stopped with "cannot convert float NaN to integer" before the drone was up.

**Why:** The position of a picture is calculated between two lines in the log. The first picture came when only one line had been written. Then that line was used as both ends, and the distance between them is zero. It happened in one flight out of eight, because it depends on which program gets there first.

**Changed:** If there is only one line, it is used as it is. The test was written first and failed.

**Learned:** Two programs that run at the same time can meet in an order that nobody has seen before. It takes many runs to discover that.

## 2026-12-27: The finder used ten times as much computing power as needed

**Tried:** Two flights at a time. The simulator fell behind, and the flights had to be flown again.

**Why:** NumPy starts one thread for each core of the processor. The pictures are too small for the threads to be of any help, so they mostly waited for each other. The finder used 34 minutes of processor time on a flight of 2.6 minutes. With one thread for each process it uses 3.4 minutes and finds exactly the same.

That was not enough. With two flights the finder still competed with the simulator for the cores. The finder is allowed to fall a little behind, but the simulator is not, because then the clock in the drone is wrong. The finder now runs with lower priority (`nice -n 10`).

**Learned:** Measure the processor time and not only how long it takes. Otherwise waste looks like hard work.

## 2026-12-27: The right answers were made by looking the way one of the methods looks

**Tried:** A, B and C on 20 sets of real photographs (`vision/experiments/real_pictures.py`), where I have marked the people myself.

**Happened:** Without false alarms A found 8 people and C 24. It looked like a big win for C.

**Why:** The list of people was made by looking at the combined picture. Five people were clear only in single pictures and were missing from the list. A found them, and that was counted as false alarms.

**Changed:** The strongest false alarms were checked by eye, and every single picture was searched for people. Then A found 20, B 25 and C 23. A review afterwards found the same kind of error for C: its strongest false alarm was a person who had been left out. With that corrected, and with a scale that was measured, it is 17, 22 and 20.

**Learned:** Look at what the method gets wrong before you believe the number. And do not make the right answers with one of the methods that is to be tested.

## 2026-12-27: The camera had no noise at all

**Tried:** A test that was meant to show that the same seed gives the same pictures, and that another seed gives different noise (the small random specks in a picture from a real camera).

**Happened:** With another seed the pictures were almost the same: a difference of 0.005 out of 255. There was no noise, neither with the camera that is moved without a drone nor in the 20 flights over the field, although the world asked for 0.012 (3 out of 255).

**Why:** Gazebo's drawing program raises the noise to the power of 2.1 before it is added (`gaussian_noise_fs.glsl`, gz-rendering 8.3.0). 0.012 becomes 0.0001. This is written in a comment in the code, but not in the manual.

**Changed:** The project now adds the noise itself (`vision/simulator/grain.py`), both in flights and with the moved camera. Measured between two pictures of the same thing, the average difference is 3.4, which is what 3 out of 255 should give. Everything that had been measured without noise was measured again.

**Learned:** A setting is not a measurement. I had written the noise in the file and never checked it in the picture.

## 2026-12-27: Many forests in the same program filled the memory

**Tried:** 90 forests one after another in each of two processes.

**Happened:** After 30 forests each process used 3 GB. Gazebo does not let go of all the memory from a world that has been closed.

**Changed:** Each seed gets its own process. 18 of 18 lines were exactly the same as before. Then a new error appeared: when the computer is busy, Gazebo only begins to send pictures after a few steps, and so the program waited in vain for the first one. Now `rig.py` waits until a picture comes, and counts from there.

## 2026-12-27: The first 20 flights over the field had to be flown again

**Tried:** Seeds 0 to 19 with `scripts/evaluate`. 19 of 20 were found, the median error was 0.47 m, and there were 12 false alarms.

**Happened:** A review calculated the numbers again. They were right, but it found four errors behind them:

- The position towards the east was 0.29 % too short (`docs/decision-log.md` number 51).
- Two flights had received their measurements too late (number 52).
- The finder decided on a find too early (number 53).
- The flights had been flown in two groups at different speeds, without this being written anywhere.

The same day it turned out that the camera had no noise.

**Changed:** Everything was corrected, and the 20 flights were flown again at the same speed and with the same rules. `scripts/evaluate` now writes the speed, the settings and the number of attempts for each flight, and it can no longer mistake an old flight for a new one. So seeds 0 to 19 have been measured twice. Only errors in the measurement were corrected because of what I saw the first time, and the limit is chosen on other fields.

**Learned:** A good number is not the same as a correct measurement.

## 2026-12-27: The large forest would not start

**Tried:** A search flight over 240 × 240 m of forest with 300 trees per hectare, which is 1,728 trees. The small forest for the camera that is moved had worked for hours.

**Happened:** Two things. PX4 made its own world with the same name and opened a window, and the drone did not exist in the project's world. When `run.py` waited for the project's world, time in the simulator stood still: after a minute not a single step had been calculated.

**Why:** Each tree was a separate physical part (a link) in the same model, and Gazebo's physics gets slower and slower the more links a model has. I timed the start:

| Trees | A link for each tree | All trees on one link |
|---|---|---|
| 200 | 5.9 s | |
| 800 | 59 s | 6.0 s |
| 1,728 | | 10.4 s |

PX4 looks for a world only for a moment when it starts. If it finds none, it starts its own.

**Learned:** The trees stand still and are not hit by anything, so they do not need to be physical things, only something to look at. Now they are one link, `run.py` waits until the world answers, and PX4 is told never to open a window. A flight over the forest uses 3.6 GB, and the box has 6 GB, so only one can be flown at a time.

## 2026-12-27: A grey dot became a person of 712 pixels

**Tried:** Making training pictures for a model. The right answers are made by drawing the same forest again with the person glowing in pink, and measuring where it glows.

**Happened:** The training stopped with `ValueError: low >= high`. One of the boxes around the person was 712 pixels high, which is almost the whole picture.

**Why:** The rule for "glows" looked only at the difference from the picture without the glow. The camera has noise, and one grey pixel far away had by chance become brighter. The box was stretched all the way to it.

**Changed:** A pixel now counts only if it is also pink: red and blue must both be more than 32 above green (`glowing` in `vision/simulator/visibility.py`, the test was written first). The pictures were made again. The largest box is now 63 pixels, and 50 boxes have been checked by eye.

**Learned:** The right answers must be checked in the same way as the result. The error was also there when I measured how much of the person can be seen, but there one pixel out of 800 makes no difference.

## 2026-12-27: The computer ran out of memory

**Tried:** Training a model, three simulators and a review of old flights at the same time.

**Happened:** At 11:23 all 16 GB were used, and the system closed the training. It had just stopped by itself, and the best model was saved, so nothing was lost.

**Changed:** Each large job now gets a limit on its memory, so that only the job itself can be closed. Training no longer runs at the same time as flights, because it also lowered the speed of the simulator from 3.6 to 2.2-2.8 times real time.

**Solved:** It happened twice more, on 31 December. Two programs that went through the same recorded flight used about 4.5 GB each, and later three measurements with 2.4 GB each filled what the desktop had left. The limit had been set by hand to 9 GB, and that was more than what was free. Three things keep it from happening again: `scripts/make-box` gives the box half of the memory in the computer, `scripts/run` waits for the lock in `scripts/with-lock` like the other heavy jobs do, and a job that runs under that lock is the first one the system closes if the memory still runs out, so the desktop stays up.

## 2026-12-27: The computer crashed when two projects shared the graphics card

**Tried:** Flying over the forest while something else on the same computer trained a language model. There was room in the memory of the card (7.1 of 8 GB), and the simulator kept its speed.

**Happened:** After 50 minutes the graphics card disappeared: `Xid 79, GPU has fallen off the bus` in the log of the system at 14:12:46. The simulator's own log ends with a crash inside NVIDIA's program. Shortly after, the computer had to be started again.

The flight over forest 2002 in wind was cut off. It has been flown again, and the line is still in the raw results, marked as disturbed. The sentence about the graphics card in that line was added by hand afterwards. The next flight, over forest 2003, was in the air when the computer crashed. Its folder was half written and has been deleted.

**Why:** The card was at 84 degrees and almost full power, and the processor was at its limit of 100 degrees. The error comes from heat, the power supply or the plug to the card. Which of them is not known. Separately, the two jobs have run for hours without errors.

**Changed:** Only one heavy job runs at a time.

**Solved:** Every script that uses the graphics card for long takes the lock in `scripts/with-lock` first, and the commands for training say so too. Up to 31 December the log of the system had no more errors of this kind. Which part of the computer gave in is not known. To find out, the two jobs would have to run together again until it crashed.

## 2026-12-27: Nine disturbed flights were not written down anywhere

**Tried:** `scripts/evaluate` flies a disturbed flight again, up to three times, and writes only the last one in the result.

**Happened:** A review counted the folders and found nine flights over forests 2000 to 2029 that were not written down anywhere. I have gone through them:

| Flight | Speed, slowest | Asked for | Landed |
|---|---|---|---|
| forest 2021, twice | 2.7 and 3.1 | 4 | yes |
| forest 2022 | 2.3 | 4 | yes |
| forest 2024, twice | 2.8 and 2.7 | 4 | yes |
| low battery, forest 2000, first time | 2.2 | 3 | no, the connection was lost |
| low battery, forest 2000, second time | stood still | 3 | no, the connection was lost |
| wind, forest 2002, twice | 1.6 and 1.8 | 3 | yes |

The speed is in times real time. Below 80 % of the speed that was asked for, the flight counts as disturbed, and that is true of eight of them. The ninth lasted less than a second in the air. The times of the files show that the last picture came at 13:30:20.8, and that the program gave up the connection at 13:30:25.6. Meanwhile the simulator's own clock moved 0.08 seconds, so it stood still. The rule could not see this, because it measured only the speed between two pictures, and no more pictures came. The same thing happened in the flight where the graphics card dropped out.

None of the nine changes who was found. But it must be possible to see a flight that did not land. All nine are now in `docs/results/flights/`, and `vision/flights/evaluate.py` says how many are disturbed.

The reader also found that the rule was too lenient. A flight without a result was flown again, even if it was the project's own program that had crashed. The same was true of every lost connection.

**Changed:** Now the rule requires a sign from the computer itself: that the simulator fell behind or stood still, that it stopped by itself, or that there are gaps in the log. A flight without a result counts as a failure and is not flown again (`was_disturbed` in `vision/flights/measure.py`, the tests were written first).

**Learned:** A program that tries again by itself must write it down every time it does so.

## 2026-12-27: The disk became full in the middle of a flight

**Tried:** Flying the 30 forests again with the trained model. A flight saves about 2500 pictures and takes up 1.5-1.9 GB.

**Happened:** After 20 flights, at 19:58:52, there was no more space on the computer. The flight over forest 2020 lost its pictures from that moment (`No space left on device` in `recorder.txt`), and shortly after, `flight.jsonl` stops in the middle of a line.

The drone probably finished the flight and landed, because `run.py` only waits for the search program once the landing has been reported. But the line about the landing could not be written, the search program waited for it, and after 300 seconds `run.py` gave up. `"landed": false` in the result here only means that there is no result.

**Why:** Nobody looked at the space. 157 folders with flights took up about 200 GB.

**Changed:** `scripts/run` refuses to start a flight when there is less than 20 GB free. 102,181 pictures from 72 old flights have been deleted (60 GB):

- test flights and disturbed flights,
- four of the flights over the open field (seeds 1, 5, 6 and 18),
- the flights with wind, dim light, low battery and lost connection, except forest 2006 in wind and in dim light, which the video uses.

From the 72 flights there is still the picture in which each find was seen, and all positions, finds, logs, right answers and results. Eight of the disturbed flights, over forests 2000, 2021, 2022 and 2024, had already lost all their pictures before this (the table above has only those that were not written down). The pictures from the 30 flights without problems, the 30 with the model and the flights with two and three people are all there.

**How the flight counts:** `was_disturbed` does not look at the disk, so the flight stood as "no result", and that counts as a failure. I have marked it as disturbed by hand, because the log shows that the cause was the computer (`recorder.txt` and `px4.txt` report 0 free space). I did not know whether the person would have been found: the pictures stop after 284 seconds, and on the new flight the person was found after 310 (`docs/decision-log.md` number 72). Forest 2020 has been flown again, and both lines are in `docs/results/flights/forest-model.jsonl`.

**Learned:** The space must be checked before a long job starts, in the same way as the graphics card and the memory.

## 2026-12-27: The proof of a find showed leaves

**Tried:** Cutting each found person out of the picture that is named in `finds.jsonl`, to check whether the 30 finds with the model are right.

**Happened:** In forests 2004 and 2019 there were only leaves in the picture, although the position was right to within 31 and 16 cm. The person could be seen well in other pictures from the same flight.

**Why:** The program wrote down the picture where the spot first counted as a possibility. That takes ten pictures of the spot, so it is often a later picture than the one where the person was seen. Whoever checks the find in the ground station would therefore get a wrong picture to look at.

**Changed:** For each spot, the map now remembers which picture gave the highest number, and that is the one the find points to (`clearest` in `vision/drone/ground_map.py`, the test was written first). The position and the number for a find are the same as before.

For the 30 people that the model found, the right picture has been found afterwards, among those from before the report, and corrected in the flights' own files. The old files lie next to them as `finds-foer.jsonl`. The false alarms and the older flights still point to the old picture.

**Learned:** It is not enough that the number is right. Whoever has to use it must also be able to see why.

## 2026-12-27: The second look saw the find from only one side

**Tried:** After the search the drone flies in a square around each find, and the find is decided when it is out of the picture. The test flight over practice forest 3 looked perfect: five false alarms rejected, the person kept.

**Happened:** A review calculated the flight again and saw that all six answers came at the second corner of the square, after 32-36 of about 80 pictures.

**Why:** The drone brakes and tilts in each corner, and then for a moment the camera points beside the find. That was taken to mean that the drone had flown away. The test always flew straight and at the same speed, so it could not see this.

**Changed:** A find is now decided only when the drone is more than 12 m away (`docs/decision-log.md` number 77). The test now tilts in the corners, and it fails with the old rule. This was corrected before the 30 flights with the second look were flown. Calculated again afterwards, the old rule would have rejected 2 of the 30 people (`python3 -m vision.experiments.sides --limit 0.2 --read docs/results/second-look/sides.jsonl`).

**Learned:** A right answer does not prove that it was calculated in the right way. I could have seen for myself that the number of pictures was less than half of what was expected.

## 2026-12-28: A find got its answer on the way around its neighbour

**Tried:** The second look with the most certain find first, over practice forests 11 and 12 and again over forest 2064.

**Happened:** In forest 11 three answers came within half a second. One of the three finds lies 10.8 m from the person, and the drone had not yet flown around it. It had got 53 pictures on the way around the person, all from the same side.

**Why:** The rule was at least 30 pictures and more than 12 m away. I had assumed that 30 pictures can only come from a whole round, but a round around the neighbour gives that many too. The error is older than the new order. On the 60 flights with the nearest find first it happened once, in forest 2085 with 30 pictures, because there the neighbour was almost always the next one.

**Changed:** A find is now decided only when the drone has also been at all four corners of the square around it (`docs/decision-log.md` number 89). The test flies around a neighbour 7 m away and fails with the old rule.

Afterwards forests 11 and 2085 were flown again, and all nine finds got 76-89 pictures. But the search did not find the same spots, and none of the nine lay close to each other. So the case itself has been tried only in the test, and by judging the pictures from the first flight again (128 pictures instead of 53, and the same answer).

**Learned:** When I changed the order, I looked only at what it does to the time. A rule that works can depend on something else that nobody has written down. Here it was that the neighbour came next.

## 2026-12-28: Two things that lay still became one person who walked

**Tried:** The first version of `walkers.py` looked for at least six of the model's boxes on a straight line at walking speed. 38 old flights gave no false ones, so it looked right.

**Happened:** A review put two still things next to each other, with the patterns of boxes that the drone has really seen. When they lay 3 m from each other, they were taken for someone who walks in 93 of 100 attempts.

**Why:** With half a metre to each side, a line at walking speed covers the first thing in several pictures in a row and then the second. There does not need to be anything in between. The old flights could not show this, because `forest.py` places people and things at least 10 m from each other, and 35 of the 38 flights never have more than one box in a picture.

**Changed:** A box does not count if something was also seen at the same place at a time when the walking person cannot have been there. And two fixed places must not be able to explain the rest. Then it happened 0 times in 480 attempts. Of the same patterns, moved at 1.3 m per second, just as many were recognised as before (119 of 128).

**Learned:** "No false ones on 38 flights" is only worth something if the flights contain what could fool the rule. First ask what it takes to fool the rule, and then try that.

**Solved:** Both rules are in `vision/drone/walkers.py` (`moved_on` and `two_that_stay`), with tests. It happened once more on a flight, with a rucksack and weaker boxes, and that is [the entry about the rucksack that walked](#2026-12-31-a-rucksack-that-walked). Beside something that is not a bag the same mix-up is still possible, but it has not been seen on a flight.

## 2026-12-28: A check against branches threw out a real person

**Tried:** Two whole practice flights with someone who walks, forests 101 and 104.

**Happened:** In forest 101 the person was recognised as walking and was kept. In forest 104 the search found the person four times on two tracks, and the second look threw out all four.

**Why:** On one track there were boxes in 4 pictures, and the rule required 6. On the other the person walked straight towards the drone at 1.33 m/s, and that can also be a branch 10 m up. The rule rejected those on purpose.

**Changed:** I counted how often a branch really fools the rule: 0 times on 38 flights, also with 4 pictures. The check has been removed, and 4 pictures are enough. In 30 practice forests with someone who walks, all 23 with at least four pictures are now recognised, where it was 19 before. The two practice flights have been judged again from their own boxes. All eight finds of the person are kept, and none of the seven others are.

**Learned:** A check against something that could happen also has a price. It must be measured like everything else.

## 2026-12-28: A better model failed because the limit was set in the wrong place

**Tried:** `trained-upright` is trained on 1,514 more pictures with people who stand, sit and walk. The limit was set as always: at most one false alarm per hectare in 100 practice forests. Then both models looked at 100 new forests.

**Happened:** The new one found more people, but it also took rucksacks, tarpaulins, sacks, folding chairs and tents for people 189 times out of 500, against 92. The rule allowed 15 more and said no (`docs/decision-log.md` number 104).

**Why:** The practice forests have no things that somebody left behind. There the new model gives almost no false alarms, so the limit had to go all the way down to 0.47 before there was one per hectare. At 0.63 it is better at both things in the same forests. So the error was mostly in the limit.

The rule also measured only the search, and the drone does not report until after the second look. When I measured both steps, it turned out that the old model would reject 5 of 39 standing and 6 of 43 sitting people that it had found itself.

**Changed:** A new rule counts what is left after both steps, and the limit in the second look is set in forests with things in them (`vision/experiments/both_looks.py`, `docs/decision-log.md` number 105). The forests that have been seen are now practice forests, and the final test is on 100 others.

**Learned:** The practice forests must contain what can fool the model, also when it is only a limit that is being set. And measure what the drone says in the end, not only the first step.

**Solved:** The first limits set in this way were still too low (the next entry). At the third attempt the model passed, and it replaced the old one (`docs/decision-log.md` number 111).

## 2026-12-28: Fifty forests were too few to set a limit

**Tried:** The same model with a new rule and a limit of 0.14 in the second look. In 50 practice forests with each thing both models reported 17 things, so they looked equal.

**Happened:** In the 100 new forests the new one reported 38 things and the old one 18. It also found more standing people (94 against 71 of 100) and sitting people (96 against 74), but the rule said no (`docs/decision-log.md` number 109).

**Why:** 17 things of 250 is a small number to set a limit by. On all 150 forests the limit must be 0.16 before the two report equally many. Two hundredths does not sound like much, but many rucksacks lie right there: of 150, 38 are reported at 0.14 and 27 at 0.16.

**Changed:** The limits have been set again on all 150 forests, 0.60 in the search and 0.16 in the second look, and were then tried in 100 others (`docs/decision-log.md` number 110). Number 105 had promised that there was only one more attempt, so it is written next to the result that this is the third.

**Learned:** Before a limit is set, calculate how much it could have moved by chance. If there are few of what is being counted, more forests are needed.

**Solved:** With these limits the model met all four requirements in the 100 new forests (`docs/decision-log.md` number 111).

## 2026-12-29: A walking person that the drone recognised was never reported

**Tried:** 10 whole flights with someone who walks, forests 2090 to 2099.

**Happened:** The search found 9, but only 7 were left after the second look.

**Why:** In forest 2090 the person walks in a circle and after 72 seconds came back to a place where the drone had a find. There is only one find for each place, so the new sighting gave no find, even though 13 pictures in a row showed someone who walked. The old find was from only 5 pictures and was rejected. In forest 2098 the person was seen in 7 pictures between two trees, but only for 1.7 seconds, and the rule required 2.

**Changed:** A walking person who is recognised always gets a find, and 1.5 seconds is enough (`docs/decision-log.md` number 116).

**Learned:** When two parts of a program each know something different, ask what happens when one says yes and the other has nothing to say yes to.

## 2026-12-29: A person beside their rucksack could get lost

**Tried:** A review of the code for walking people and for finds before the 90 flights with the new model.

**Happened:** In five places a real sighting could be lost:

- Finds closer than 3 m to each other became one, so a person beside a rucksack did not get their own.
- Two people who walked at the same time became one.
- A thing that lay where somebody had walked past could become the answer for the person, who had walked on.
- A find could get its answer while the drone flew past on the way to another.
- If the flight was interrupted, the walking people who had been recognised were never written down.

**Why:** `forest.py` places things at least 10 m from the person, so no flight had shown it.

**Changed:** Finds must now be 2 m from each other to be two, and the rest is corrected in `vision/drone/walkers.py` and `vision/drone/second_look.py` with a test for each. On 32 old flights all 137 finds still get an answer, and two of the answers now come later. There is now also a forest where the rucksack lies right beside the person (`--beside`, `docs/decision-log.md` number 117).

**Learned:** The same as with the two still things on 28 December: the forests show only the errors that they are made to be able to show.

**Open:** One case is left. If the person lies 1.5-2 m from the rucksack, and the search is more sure that the rucksack is a person, the person can be too close to get a find of their own and too far away to count in the second look at the rucksack (`docs/decision-log.md` number 134). The drone then still reports a bag and that its owner may be near, so whoever goes there ends up two metres from the person. This has not been seen on a flight. To close it would take a new value for one of the two distances (`APART` in `vision/drone/finder.py` or `NEAR` in `vision/drone/second_look.py`), and then new limits and a new test for everything else.

## 2026-12-29: 38 finds on one flight

**Tried:** The first flight with `trained-varied` (a newer model) and the limit 0.41 in the search, forest 2500.

**Happened:** The search found the person and 37 other places. The drone has to go back to each of them, and the flight was on its way to taking 40 minutes instead of 13. It was stopped.

**Why:** The rule for the limit looked at people and things and counted "295 finds in other places in 800 practice forests". That did not sound like much. But a practice forest is 740 m², and a flight covers more than 40,000 m². Converted, that is 20 places per flight.

**Changed:** `vision/experiments/limits.py` converts the number to a whole flight, and the limit is the lowest one that gives at most one place with nothing there per flight. It became 0.61, and the five requirements for the model are still met (`docs/decision-log.md` number 119).

**Learned:** A number from a small practice forest only says something when it has been converted to a whole flight.

**Solved:** The drone flies with a limit that this rule has set. Whole flights still have more empty places than the practice forests promise: 88 on 30 flights, so about 3 on each and not 1 (`python3 -m vision.flights.evaluate --read docs/results/flights/lying-final.jsonl`, "other false alarms").

## 2026-12-30: a wider square over tall trees

**Tried:** Over trees that need more than 29 m, the drone stayed at 40 m for the second look instead of going down to 6 m above them, and flew 9.6 m to each side of the find instead of 6 m. That is the same angle in under the crowns as from 25 m, and it never comes near a treetop.

**Happened:** In the practice forests it gave 145 of 150 people and 2 false reports, as good as from 25 m. In 100 new forests with each kind of person and thing it gave 578 of 600 people, against 580 from 25 m, but 13 false reports against 7: chairs, rubbish sacks, tarpaulins and tents. The rule that was written first allowed 12.

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/rule-search docs/results/model/both-steps/rule-again:40 trained-bags:0.58:0.26:0.61:0.85 trained-bags:0.58:0.18:0.61:0.86:0.2`

**Why:** From 40 m a thing covers 0.4 times as many pixels as from 25 m. The limit has to be lower there for people to be reported, and then more things pass it too.

**Changed:** The drone goes down over tall trees as before. The finds behind the practice numbers are in `docs/results/model/both-steps/clue-practice-wide`, and the version of the program that flew the wider square is commit 5fb9e25.

**Learned:** A limit that is set in the practice forests looks best there. Only the new forests showed the price.

## 2026-12-30: does the find stay in the same place?

**Tried:** A third sign of a person in the second look, beside the confidence in a person and in a bag: how far the box moves on the ground from picture to picture.

**Happened:** With fixed cameras in the forests seen before it looked very good: 828 of 842 people with 1 false report, against 10 without it. On the flights the difference was almost gone. The box moved 18 cm for people who were partly hidden, and 15 cm for things.

**Why:** This was not measured on its own. The likely cause is that the fixed cameras know exactly where they are, while on a flight the error in the drone's own position moves every box.

**Changed:** Nothing, and the sign is not used. The drone now saves the numbers from each picture of the second look (`each` in `answers.jsonl`), so that the next idea can be tried on flights that have already been flown.

**Learned:** Something that is measured with fixed cameras must be tried on the pictures from a flight before it is built in.

**Used instead:** The confidence in a person, minus a fifth of the confidence in a bag (`AGAINST` in `vision/drone/second_look.py`, `docs/decision-log.md` number 142).

## 2026-12-31: The same 6 m of air over every tree

**Tried:** In the second look the drone stayed 6 m above the tallest tree it had measured, however tall it was.

**Happened:** On 130 flights over trees of up to 20 m it was never closer than 5.0 m to a top. On 20 flights over trees of up to 30 m the smallest gap was 1.8 m. There, a tree of 30.0 m had been measured to 25.9 m.

**Changed:** 8 m of air when the tallest tree is measured to more than 22 m (`docs/decision-log.md` number 147).

**Learned:** Look at the smallest gap on every flight, and not only at whether the flight passed. The first ten flights over tall trees all passed, and their smallest gap of 2.6 m already showed that the measurement was too low.

**Solved:** On 10 new flights over trees of up to 30 m the smallest gap was 4.2 m (`docs/results/flights-over-the-forest.md`).

## 2026-12-31: A rucksack that walked

**Tried:** A find where somebody had walked past during the search was reported as a person, also when nobody was there in the second look.

**Happened:** In forest 2934 the person lay 2.3 m from their rucksack. Weak boxes jumped between the two, and the program saw somebody walking. In the second look the rucksack got 0.94 as a bag and 0.06 as a person, and was still reported as a person.

**Changed:** What is clearly a bag in the second look is reported as a bag (`docs/decision-log.md` number 148).

**Learned:** When two rules answer the same question, the order matters. The rule for walkers was tested before the drone knew bags, and nobody had tried the two together.

## 2026-12-31: A search with nobody looking

**Tried:** Gazebo, the camera recorder and the finder were started at the same time, and the drone took off when Gazebo was ready.

**Happened:** On flight 2967 the finder hung while it started. The drone flew the whole route, landed and had seen nothing. The program waited five minutes for the finder and then stopped without a result.

**Looked for the cause:** The finder and the simulator were started in the same second 100 times, as at the start of a flight. The model was loaded every time, in 2.4 s in the middle case and 12.9 s at most, while other programs used the disk. The system log says nothing about the graphics card or the memory at the time of the flight. So the cause is not known, and it is rare.

**Changed:** The drone waits on the ground until the finder is ready (`docs/decision-log.md` number 149). A finder that has not started after 100 seconds writes in `finder.txt` where each of its threads is, and stops. If it happens again, the cause can be read there.

**Learned:** A part that is needed must say that it is ready. That it had been ready in time on every earlier flight was luck and not a check.

## 2026-12-31: Pictures of chairs for the detector

**Tried:** Under leaves, a folding chair can look like somebody in a jacket. The detector had never been trained on a chair, so it was trained again with 300 more forests that had chairs, stools and tables in them, different every time.

**Happened:** In the search it stopped at half as many of the 300 folding chairs, 42 against 82. But after the second look it had reported 7 of them as a person, against 4. It also named fewer rucksacks as bags, 82 of 100 against 86, and found 90.3 % of the people in photographs from a quarry, against 91.6 %. That is three of the six requirements that were written down before the training was finished (`docs/decision-log.md` number 158).

**Instead:** The detector from before stays in the drone. In the same new forests it reported 577 of 600 people, and none of the 400 rucksacks, tarpaulins, heaps of sacks and tents as a person.

**Learned:** On the flights where the chair was taken for a person, leaves hid everything but a piece of cloth. More pictures of chairs cannot show what the leaves cover.
