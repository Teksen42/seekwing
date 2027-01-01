# A trained model

RX looks for colours that stand out. This page is about a model that has been trained to find people instead. The numbers are in `docs/results/trained-model.md`.

| Function | What it does |
|---|---|
| [`model_pictures.py`](../../vision/training/model_pictures.py) `one_seed` `box_around` | training pictures from the simulator with a box around the person |
| [`sard.py`](../../vision/training/sard.py) `tiles_from` `boxes_in` | the real photographs, cut up in the same way |
| [`train_model.py`](../../vision/training/train_model.py) `train` | trains the model RF-DETR Nano further on the pictures |
| [`detector.py`](../../vision/drone/detector.py) `Detector` | runs the model on a picture in tiles and gives boxes with a score |
| [`detector.py`](../../vision/drone/detector.py) `confidence_map` | the boxes as a map, so that methods A, B and C can use them as before |
| [`unfamiliar.py`](../../vision/experiments/unfamiliar.py) `main` | the same forests with another figure, forest floor or sun |
| [`model_on_real.py`](../../vision/experiments/model_on_real.py) `main` | the model on photographs from a place that it is not trained on |

## RX and the model

RX asks: *is this colour rare here?* It knows nothing about people. A green jacket in a forest is not rare, so it is missed even when it lies completely in the open.

A trained model asks: *does this look like something I have been told is a person?* It has seen many thousand pictures with a box around each person, and its 30 million numbers have been adjusted until its own boxes matched the right answers. The drawback is that those numbers do not show which patterns it uses.

## Fine-tuning

RF-DETR Nano is already trained on ordinary photographs: people in the street, seen from the side. The training goes on from there with the pictures of this project, which is called **fine-tuning**. The first layers of the model, which see edges and shapes, fit almost unchanged, so a few thousand pictures and 12-23 minutes on the graphics card are enough.

To show what helps, the model was trained in three ways. They are compared with the model as it was before that, in the first row:

| Model | Has seen | Pictures |
|---|---|---|
| as it comes | ordinary photographs | |
| real | + SARD, photographs of actors seen from a drone | 1,859 |
| simulated | + the project's own forests, seed 300-599 | 2,349 |
| both | + all of them | 4,208 |

For the simulated pictures the right answers are free. The same forest is photographed twice, and the second time the person glows in magenta. The magenta pixels are the person, also between the leaves, and the box is the smallest one that reaches around them.

## One pixel can ruin a box

The first time, the program stopped at forest 509. The box around the person was 204 × 712 pixels, and a person is at most 64. Far down in the corner lay one grey pixel with noise in it: red 132, green 126, blue 129. The rule for magenta was red and blue above 128 and green below, so the pixel was counted, and the box was stretched all the way down there.

That mistake did no harm when the program only counted pixels, because one out of 783 is nothing. But a box is decided by the *outermost* pixel, and then one is enough. Now red and blue have to be more than 32 above green. The noise is 3, so a grey pixel never gets that far. Afterwards the largest box was 63 pixels, and I looked at 50 of them.

## Divide by place, not at random

SARD is cut out of films, and picture 500 and picture 501 are almost the same. If one of them goes into the training and the other into the test, the model has seen the answer. To avoid that, all the pictures from one place, a quarry, were put aside and never used for training. The test then shows whether the model has learned *people* and not *that quarry*.

The same goes for the forests. Seeds 300-599 are for training, 0-99 for the limit and 1000-1099 for the numbers.

## The result

People found with method A in 100 new simulated forests, each at 300 and 400 trees per hectare, and among 548 people in the quarry with one false alarm for every ten pictures:

| Looks with | Simulated forest | Real photographs |
|---|---|---|
| RX | 41 % | not tried |
| as it comes | 56 % | 82 % |
| real | 14 % | 90 % |
| simulated | 98 % | 79 % |
| both | 97 % | 93 % |

The one that has only seen real photographs is poor in the simulator. The one that has only seen the simulator has not become better on real photographs. **A model learns the world it has seen**, and so 98 % in the simulated forest is not 98 % in a real one. The simulated forest has two kinds of trees, and each person is the same figure made of ten simple shapes, only with other clothes and with the arms and legs in other positions. The model has seen that figure 1,500 times before.

Has it then only learned the figure by heart? That was tried in two ways in 100 of the forests:

| Test | Found with A | False alarms per hectare |
|---|---|---|
| as in the training | 98 % | 1.1 |
| another figure, curled up, 1.2 to 1.95 m | 98 % | 1.1 |
| another forest floor and a lower sun | 98 % | 5.3 |

No, it finds an unfamiliar figure just as often. But that figure is made of the same smooth shapes, so the model may only have learned "something smooth of about the size of a person". This test cannot tell. In a new place it is wrong about five times as often, mostly about tree trunks. A limit is only good in the place where it was set.

C is still last, 21 percentage points behind A. The model is good at seeing a person in one sharp picture. The combined picture is blurred by leaves, and there nobody looks like a person.
