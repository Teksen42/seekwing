# What already exists?

Other projects and research that are close to this one, and how this one differs. Written 2026-12-25, before the drone was built.

There are many drones that find people in a simulator. Most of them combine PX4 (flight software), ROS (a set of tools for robot programs), Gazebo (a simulator) and YOLO (a model that finds things in pictures), and show a box around a person in an open area [1, 2]. There was no reason to build that again.

## The closest: LastSeen

LastSeen [3] is from a hackathon in autumn 2026. It asks where the drone should fly. Language models read the statements of witnesses and make a map of where the person probably is. In 200 trials, 51 % were found within two hours, against 44.5 % with an expanding square (a search pattern that starts where the person was last seen).

The difference from this project:

| | LastSeen | This project |
|---|---|---|
| Question | where should the drone search? | can the person be seen from above that place? |
| The forest | a fixed number that was assumed: 0.4 of the chance in an open field | what is measured |
| Camera in the simulator | no, finds are drawn at random from results on real photographs | yes, every picture is drawn by the simulator |
| Language models | yes | no |
| Flight control | routes laid out for PX4 | its own program in C++ |

The two complement each other. What LastSeen assumes about the forest is what this project measures. Its code and text are not used here.

## The research behind it

A research group in Linz invented the method of laying the pictures on top of each other, and tried it in real forest ([`05-seeing-through-the-trees.md`](05-seeing-through-the-trees.md)). This project does not try to do it better. What I did not find was an open comparison that anyone can run on their own computer: a colour camera, rising density and the three methods at the same number of false alarms.

## What this project set out to add

- One question, where the answer is not given in advance.
- The whole chain, from the motors starting to the number in the table.
- Measurements that can be run again, with uncertainty and a rule that was written down first.
- A log of problems and ideas along the way ([`attempts.md`](../attempts.md)).

## What is not new

The autopilot, the simulator and the trees are other people's work. The search pattern is a standard one. RX (the method that looks for colours that stand out) is from 1990.

## Sources

1. https://github.com/monemati/PX4-ROS2-Gazebo-YOLOv8
2. https://arxiv.org/abs/2304.05107
3. https://github.com/h-a-forster/lastseen
