"""Compares methods A, B and C with a trained detector instead of RX, in the same forests as compare_simulator.py.

    ~/drone-build/venv-model/bin/python -m vision.experiments.compare_model \\
        --models ordinary ~/drone-data/model/trained-real/checkpoint_best_total.pth \\
        --like docs/results/forest-final.jsonl --densities 300,400 --out ~/drone-data/model/final

"ordinary" is the pretrained model without any training here. A trained model has the name of its folder.
--like is the output of compare_simulator.py. Every line with these densities is repeated with the same pictures and the
same rules, and only the finds are new. --out gets one file for each model, and table.py turns the lines into results.
"""

import argparse
import json
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Before NumPy, because compare.py sets the number of threads.
from vision.experiments.compare import CAMERA, FIELD, strongest

import numpy as np

from vision.experiments.compare_simulator import in_half_size, what_is_there
from vision.drone.detector import KINDS, SMALL, Detector, maps_of
from vision.drone.finding import PERSON_WIDTH, average_nearby, search
from vision.simulator.forest import forest
from vision.drone.geometry import Place, Pose
from vision.simulator.visibility import along_the_line, for_each_seed, pictures_of


def name_of(model: str) -> str:
    """The name of the folder that the model is in, or "ordinary"."""
    return Path(model).parent.name or model


def photograph(job: tuple[int, int]) -> list[np.ndarray]:
    seed, density = job
    return list(pictures_of(forest(seed, density)[0], along_the_line(seed, 1.0), seed))


def one_ahead[Job, Result](work: Callable[[Job], Result], jobs: Iterable[Job]) -> Iterator[Result]:
    """The result of work for each job, in order. The next one is prepared while the caller uses this one."""
    with ThreadPoolExecutor(1) as ahead:
        coming = None
        for job in [*jobs, None]:
            ready, coming = coming, ahead.submit(work, job) if job is not None else None
            if ready:
                yield ready.result()


def finds_of(
    detector: Detector,
    pictures: list[np.ndarray],
    poses: list[Pose],
    person: Place,
    looks: list[np.ndarray] | None = None,
) -> dict[str, list[tuple[float, float, float, float]]]:
    """The same as compare.try_methods, but with the detector instead of RX. looks is its maps of the pictures, if they
    have been made already. Under "bag" are the finds of method A when it looks for bags, if there are any."""
    small, bags = [in_half_size(picture) for picture in pictures], []
    if looks is None:
        found = detector.found(pictures)
        looks, bags = (maps_of(kind, pictures, found) for kind in KINDS)
    scores, combined = search(CAMERA, small, looks, poses, FIELD)
    enlarged = np.clip(combined, 0, 255).astype(np.uint8).repeat(SMALL, axis=0).repeat(SMALL, axis=1)
    scores["C"] = average_nearby(detector.look([enlarged])[0], round(PERSON_WIDTH / FIELD.cell))
    if any(odd.any() for odd in bags):
        scores["bag"] = search(CAMERA, small, bags, poses, FIELD)[0]["A"]
    return {method: strongest(score, person, digits=4) for method, score in scores.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--like", type=Path, required=True)
    parser.add_argument("--densities", required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    densities = list(map(int, arguments.densities.split(",")))
    lines = [line for line in map(json.loads, arguments.like.read_text().splitlines()) if line["density"] in densities]
    detectors = {name_of(model): Detector(model) for model in arguments.models}
    arguments.out.mkdir(parents=True)
    forests = [(line["seed"], line["density"]) for line in lines]
    for line, pictures in zip(lines, one_ahead(lambda job: next(for_each_seed(photograph, [job], 1)), forests)):
        seed, density = line["seed"], line["density"]
        truth = forest(seed, density)[1]
        person = truth["persons"][0]
        for name, detector in detectors.items():
            finds = finds_of(detector, pictures, along_the_line(seed, 1.0), (person["north"], person["east"]))
            finds = {
                method: [(*find, what_is_there(truth["things"], *find[2:])) for find in some]
                for method, some in finds.items()
            }
            with open(arguments.out / f"{name}.jsonl", "a") as out:
                out.write(json.dumps(line | {"finds": finds}) + "\n")


if __name__ == "__main__":
    main()
