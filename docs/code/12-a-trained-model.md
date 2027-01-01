# Training the detector

RX looks for colours that stand out. The drone uses a detector instead: a neural network that has been trained to find people. This page is about how the first ones were trained. [The trained detector](../results/trained-model.md) has the numbers, also for those that came later.

| Function | What it does |
|---|---|
| [`model_pictures.py`](../../vision/training/model_pictures.py) `one_seed` `box_around` | training pictures from the simulator with a box around the person |
| [`sard.py`](../../vision/training/sard.py) `tiles_from` `boxes_in` | the real photographs, cut up in the same way |
| [`train_model.py`](../../vision/training/train_model.py) `train` | trains the detector RF-DETR Nano further on the pictures |
| [`detector.py`](../../vision/drone/detector.py) `Detector` | runs the detector on a picture in tiles and gives boxes with a score |
| [`detector.py`](../../vision/drone/detector.py) `confidence_map` | the boxes as a map, so that methods A, B and C can use them as before |
| [`unfamiliar.py`](../../vision/experiments/unfamiliar.py) `main` | the same forests with another figure, forest floor or sun |
| [`model_on_real.py`](../../vision/experiments/model_on_real.py) `main` | the detector on photographs from a place that it is not trained on |

## RX and the detector

RX measures how rare a colour is in the picture. It knows nothing about people. A green jacket in a forest is not rare, so it is missed even when it lies completely in the open.

The detector looks for what it has been told is a person. It has seen many thousand pictures with a box around each person, and its 30 million numbers have been adjusted until its own boxes matched the right answers. The drawback is that those numbers do not show which patterns it uses.

## Fine-tuning

RF-DETR Nano is already trained on ordinary photographs: people in the street, seen from the side. The training goes on from there with the pictures of this project, which is called **fine-tuning**. The first layers of the detector, which see edges and shapes, fit almost unchanged, so a few thousand pictures and 12-23 minutes on the graphics card are enough.

To show what helps, the detector was trained in three ways. They are compared with the pretrained detector in the first row:

| Detector | Has seen | Pictures |
|---|---|---|
| pretrained | ordinary photographs | |
| real | + SARD, photographs of actors seen from a drone | 1,859 |
| simulated | + the project's own forests, seed 300-599 | 2,349 |
| both | + all of them | 4,208 |

For the simulated pictures the right answers are free. The same forest is photographed twice, and the second time the person glows in magenta. The magenta pixels are the person, also between the leaves, and the box is the smallest one that reaches around them.

## One grey pixel made a box too large

The first time, the program stopped at forest 509. The box around the person was 204 × 712 pixels, and a person is at most 64. Far down in the corner lay one grey pixel with noise in it: red 132, green 126, blue 129. The rule for magenta was red and blue above 128 and green below, so the pixel was counted, and the box was stretched all the way down there.

One wrong pixel did no harm when the program only counted them. But a box is decided by the *outermost* pixel, and then one is enough. Now red and blue have to be more than 32 above green. The noise is 3, so a grey pixel never gets that far. Afterwards the largest box was 63 pixels, and I looked at 50 of them.

## Divide by place, not at random

SARD is cut out of films, and picture 500 and picture 501 are almost the same. If one of them goes into the training and the other into the test, the detector has seen the answer. To avoid that, all the pictures from one place, a quarry, were put aside and never used for training.

The same goes for the forests. Seeds 300-599 are for training, 0-99 for the limit and 1000-1099 for the numbers.

## What came of it

In 100 new simulated forests the detector that was trained on both kinds of pictures found 97 % of the people with method A, against 41 % with RX. Training on only one kind helped only with that kind. [The trained detector](../results/trained-model.md) has the whole comparison, and the tests with another figure, another forest floor and things that are not people.
