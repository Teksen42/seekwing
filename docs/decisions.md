# Decisions

These are the choices that shape the project. Every choice, with its date, is in [the log](decision-log.md), and the numbers in brackets are its rows. All flights are simulated.

## The system

**PX4 flies the drone in the simulator Gazebo, without ROS 2.** PX4 itself tests this combination, and in a simulated forest the right answer is known. Sending a route and reading the drone's status takes few lines with the library MAVSDK. ROS 2 would add its own build and message systems. (log 1, 2, 4, 26)

**Flight is written in C++, and pictures, worlds and measurements in Python.** The flight program has to react in time. The picture work is mostly trying things out, and Python can read Gazebo's camera. (log 5)

**The search route is uploaded before take-off.** PX4 flies on even if my program crashes, and it has its own rules for a lost signal. (log 6)

**The parts exchange data through files, in one folder per flight.** A flight can be measured again without flying, and there is no database or message queue. (log 7)

## The search

**The drone looks at every find twice.** After the search it flies a square of 12 × 12 m around each find, and the detector judges the pictures from all sides together. From one side only, 2 of 30 people would have been lost in an early test. (log 75, 77, 89)

**It goes to the most likely find first.** Calculated on 30 flights that were not used to choose the rule, the person is then the first stop on 28, against 7 with the nearest find first. It costs about 55 seconds. (log 86)

**The trees decide how low it goes.** The drone measures the treetops around the find with its camera at 40 m. Then it goes down to 6 m above the tallest, or 8 m if that is over 22 m, but never below 25 m. The 8 m came after a flight passed 1.8 m over a treetop. On the 10 flights that tested it, the smallest gap was 4.2 m. (log 129, 147)

**It searches once more if nobody is found.** The new tracks lie midway between the first ones, so a person who walked past unseen, or lay under a branch, gets another chance. It was to stay only if it found at least one person on the last flights and gave no more false alarms than that. It found two and gave none. (log 159, 163)

**Someone who walks is reported even if the place is empty when the drone returns.** They have moved on by then. At least four detections over at least 1.5 seconds must lie on a line at walking pace. A place that is clearly a bag is reported as one. (log 97, 116, 148)

## The detector

**The detector is RF-DETR Nano, because of its licence.** It is Apache-2.0. Ultralytics YOLO is AGPL-3.0, which would bind the whole public project. (log 11)

**It is trained on simulated forests and on real drone photographs.** The photographs are from the SARD collection, and those from a quarry are kept for testing. After I added simulated people where no two are alike, a human figure that was not in the training pictures was reported in 98 of 100 new forests, against 82 before. (log 58, 113, 118, 119)

**A bag is an answer of its own.** Almost every false alarm had been a rucksack, and a rucksack is a clue that its owner may be near. In 100 new forests the new detector reported 88 rucksacks as a bag and took 4 for a person, against 9 before. (log 125, 138)

## The measurements

**The seed decides what a forest may be used for.** A seed is the number that a forest is made from. Seeds below 1000 are for practice, and the final flights use forests that no detector has seen. An opened test forest becomes a practice forest. (log 22, 104, 140)

**The limits are set in practice forests.** A find only counts if the detector is surer than a limit. In the search, it is the lowest one that, in the practice forests, sends the drone back to at most one empty place per flight on average. On whole flights it has been about three, and the second look rejects them. An earlier, lower limit gave 38 finds on one flight, about 40 minutes of flying. (log 119, 125, 142)

**A change stays only if it passes a test that was written down first.** One new detector found more people who stand, sit or walk, but took things for people 189 times out of 500, against 92. At most 15 more were allowed, so I kept the old one. The new one passed on its third attempt, with new limits in new forests. A wider square over tall trees failed: 13 false reports against 7. (log 95, 104, 111, 143)

**The rule for comparing A, B and C was written before the test.** A looks in each picture alone, B adds up the finds at each spot, and C combines the pictures first. The rule was written for the simple colour detector, and there A won with 41 % of the people found, against 34 % and 26 %. With the trained detector A and B both find 97 % and C 76 % ([results](results/trained-model.md)). A then gives fewer false alarms than B, so the drone still uses A. (log 9, 55, 62)

**A flight that the computer disturbed is flown again, whether or not the person was found.** The signs are a simulator that stops or falls more than 20 % behind, gaps in the log, late position data, or PX4 refusing take-off. A failure in my own programs counts: on one flight the detector never started, and the person counts as not found. (log 52, 69, 149)
