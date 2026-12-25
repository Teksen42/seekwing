# Ravn (working name)

A simulated drone that searches a forest for a missing person with an ordinary colour camera,
reports the position and lands again.

**Status: nothing is built yet.** This repository holds the plan, the decisions and the research
behind them. `PROGRESS.md` says what works at any time.

The question the project is meant to answer: when trees hide parts of the ground, is it better to
look for the person in each picture, to add up weak finds from many pictures, or to combine the
pictures into one before looking? The three will be compared on the same simulated flights, at rising
tree density.

Everything runs in simulation (PX4 and Gazebo on Ubuntu 24.04). No real drone is involved, and
results from the simulator say little about a real forest until they are checked on real pictures.

- `PLAN.md`: the phases (Danish)
- `DECISIONS.md`: what was chosen and why (Danish)
- `docs/research/`: sources, formulas and licences (Danish)
