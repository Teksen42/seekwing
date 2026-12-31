# Pictures, models and licences

Which pictures and models could be used, their licences, and what the project uses. Written 2026-12-25 and updated 2026-12-27 and 2026-12-28. Licences and downloads can change, so check them again before anything is downloaded. What is in use is under "What the project uses today".

## The plan from 2026-12-25

1. **RX first.** RX is a method that looks for colours that stand out. It needs no training and no data.
2. **Real photographs from the research group in Linz.** 361 MB, taken to answer the same question that this project asks.
3. **RF-DETR Nano**, a small ready-made model that finds things in pictures, **trained further** on part of NOMAD and on the project's own pictures. Only if there was time.

NOMAD could not be downloaded, so SARD was used instead (decision 58 in [`decision-log.md`](../decision-log.md)). Both are in the table below.

## Datasets with people seen from the air

| Name | Content | Licence | Can it be downloaded? | Use here |
|---|---|---|---|---|
| AOS, colour camera [1] | 20 sets of 10 colour pictures and 1 combined picture, taken 1 m apart over forest | CC BY (README: 4.0, Zenodo: 3.0 AT) | yes, 361 MB | yes, to compare the methods |
| AOS, combined pictures [2] | colour and thermal pictures from 18 flights, with the people marked | CC BY 4.0 | yes, 5.0 GB | maybe |
| NOMAD [3] | 42,825 pictures, 100 people, 10-90 m away, 10 steps for how visible the person is | CC BY 4.0 | on Google Drive, but on 2026-12-27 every file answered that the download quota was used up. The whole set is 297 GB, and the pictures are 5472 × 3078 | no, SARD instead |
| SARD [4] | 1,981 pictures from a drone, 6,532 marked people, 1920 × 1080 | CC BY 4.0 | yes, the authors have put it on Zenodo: https://zenodo.org/records/24034563, 4.8 GB (seen 2026-12-27) | yes, to train and test the model |
| HERIDAL | about 1,650 large pictures from Croatia, seen from above | unclear. A copy at Roboflow says CC BY 4.0, but was uploaded by someone else | the official page did not answer | no |
| WiSARD [5] | 55,942 pictures, colour and thermal, 20-120 m | not stated in the paper | yes, through Google Sites | no |
| VisDrone [6] | 10,209 pictures, mostly towns | no licence file | yes | no |
| SeaDronesSee [7] | people in water | no licence file | yes | no, wrong subject |
| ForestPersons [8] | 96,482 pictures in forest | CC BY-NC-SA 4.0 | yes, after accepting the terms | **no** |

ForestPersons sounds suitable, but was taken 1.5-2 metres above the ground, under the trees. That is not what the drone here sees. The licence does not allow commercial use either.

The pictures in NOMAD are not always taken straight down. A model trained on NOMAD must therefore also see pictures from the simulator, which are.

## From simulator to reality

A model that has only seen pictures from the simulator learns the simulator. One that has only seen real photographs has never seen the flat trees of the simulator. The plan was to measure three models separately and write all three down: trained on real pictures, trained on simulated ones and trained on both, each tried on both real and simulated pictures. People used for training must not be in the test. NOMAD has a number for each person, so it can be divided up that way. SARD cannot, and was divided by place instead. The result is in [`trained-model.md`](../results/trained-model.md).

In the simulator's pictures the place of the person is marked automatically, because it is known where the person lies. 50 of them should be checked by eye.

## Models that find people

| Name | Licence | Remark |
|---|---|---|
| RF-DETR Nano (1.14.0) [9] | Apache-2.0 | chosen. Needs at least Python 3.11. The extra sizes in `rfdetr[plus]` have a different licence |
| D-FINE [10] | Apache-2.0 | second choice. The smallest has 3.8 million parameters (the numbers that a model learns) |
| RT-DETR | Apache-2.0 | second choice |
| YOLOX | Apache-2.0 | the latest release is from 2022 |
| Ultralytics YOLO [11] | AGPL-3.0 | not used. The whole project would need the same licence, or a licence would have to be bought |

A person lying down is 58 × 17 pixels in the drone's picture. RF-DETR Nano shrinks the picture to 384 × 384 and would make the person about 17 × 7 pixels. The picture therefore has to be split into smaller pieces first.

The model is trained on the project's own desktop computer, which has an RTX 3070 with 8 GB. On a computer without an NVIDIA graphics card, PyTorch (the library that trains the model) should be installed in its CPU version. Otherwise several GB are downloaded that cannot be used.

## Free graphics cards

For anyone without a graphics card of their own, two websites lend them out. **Kaggle** gives about 30 hours a week, according to several pages on the web, and asks for a telephone number. Its own page could not be read, so the number should be checked on the account [12]. **Google Colab** also has a free version. Google does not say how much time it gives, and a session lasts at most 12 hours [13].

## 3D models from Gazebo Fuel

| Model | Licence | Size | Remark |
|---|---|---|---|
| Oak tree | CC0 | 0.6 MB | wide crown |
| Pine Tree | CC0 | 0.9 MB | narrow |
| Rescue Randy | CC BY 4.0 | 11 MB | training dummy with a reflective vest. Must be credited |
| Rescue Randy Sitting | CC0 | 3 MB | |
| Casual female, Standing person | CC0 | 26-27 MB | standing upright, so they must be laid down |
| Male visitor | CC0 | 0.7 MB | small and quick to draw |

The address of a model in Gazebo Fuel, Gazebo's online collection of models, is `https://fuel.gazebosim.org/1.0/OpenRobotics/models/<name>`. The reflective vest on Rescue Randy makes him too easy to find. A fair test needs at least three people with different clothes, and brown and green versions.

PX4's own models are BSD-3 [14].

## What the project uses today

Checked 2026-12-27 in the files, in the installed packages (`importlib.metadata` and `package.json`) and on the authors' own pages. The last column says whether the thing itself is in this repository.

| What | Where it is used | Licence | In the repository? |
|---|---|---|---|
| Oak and pine tree from Gazebo Fuel | the forest, and so all pictures and videos of it | CC0 (seen 2026-12-25) | only as pictures from the simulator |
| The x500 drone from PX4-gazebo-models | all flights, and seen from outside in the video | BSD-3 | only as pictures from the simulator |
| The sky (`skybox.dds`) | the scenes seen from outside in the video | Apache-2.0, comes with gz-rendering 8.3.0 (`/usr/share/doc/libgz-rendering8-ogre2-dev/copyright`) | only as pictures from the simulator |
| People, bushes, stones, trunks, benches and the ground | all worlds | the project's own, made in `vision/simulator/things.py` and `vision/simulator/ground.py` | yes |
| 20 sets of pictures from Linz | the comparison on real photographs | CC BY. Requires credit | one cut-out in `docs/pictures/real-forest.png` |
| SARD | training and testing the model | CC BY 4.0. Requires credit | no |
| RF-DETR Nano with weights (what the model has learned) from COCO, a large set of ordinary photographs | the trained model | Apache-2.0 | no |
| `trained-bags`, the detector that the drone uses, trained here from RF-DETR Nano with SARD and simulated pictures | all searches with `--detector trained` | Apache-2.0, like the weights it started from. Requires credit to RF-DETR and SARD | no, a download under Releases |
| PX4, MAVSDK, pyulog, NumPy | | BSD-3 | no |
| Gazebo, OpenCV, PyTorch, TypeScript | | Apache-2.0 (PyTorch has more than one) | no |
| Pillow, React, Vite, Vitest | | MIT or MIT-CMU | no |
| The Geist font | the ground station | OFL-1.1 | no, it is downloaded with npm |
| The voice in the video | ElevenLabs, model `eleven_v4`, the voice "Justin", made 2026-12-28 on a paid subscription | may be used commercially when made on a paid subscription (https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform). Whether ElevenLabs has to be named depends on the terms, so `README.md` names it | yes, `docs/pictures/voice` |

Casual female, Standing person and Rescue Randy Sitting from Fuel (all CC0) are only used to try the models on figures that they were not trained on (`vision/experiments/unfamiliar.py`). Rescue Randy is not used. The project's own people are made of simple shapes.

## What must hold for a public repository

- The project's own code, documents and pictures have the MIT licence ([`LICENSE`](../../LICENSE)). It does not cover what others made.
- `README.md` credits the group in Linz and SARD.
- Other people's pictures are only included when the licence allows it.
- No code is copied from JKU-ICG/AOS, the code of the group in Linz.
- Weights trained on ForestPersons or with Ultralytics are not in the repository, nor in its history.
- SARD shows real people, so its pictures are not shown. The video and `README.md` use only the project's own pictures.

## Sources

1. https://zenodo.org/records/5680949
2. https://zenodo.org/records/6382373
3. https://github.com/ArtRuss/NOMAD and https://arxiv.org/abs/2309.09518
4. https://ieee-dataport.org/documents/search-and-rescue-image-dataset-person-detection-sard
5. https://arxiv.org/abs/2309.04453
6. https://github.com/VisDrone/VisDrone-Dataset
7. https://github.com/Ben93kie/SeaDronesSee
8. https://huggingface.co/datasets/etri/ForestPersons and https://arxiv.org/abs/2603.02541
9. https://github.com/roboflow/rf-detr
10. https://github.com/Peterande/D-FINE
11. https://github.com/ultralytics/ultralytics
12. https://www.kaggle.com/docs/notebooks
13. https://research.google.com/colaboratory/faq.html
14. https://github.com/PX4/PX4-gazebo-models
