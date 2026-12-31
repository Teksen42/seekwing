"""How much of the field the camera has seen."""

import numpy as np


def field_places(length: int, width: int) -> tuple[np.ndarray, np.ndarray]:
    """The middle of every square metre of a field that extends north and east from (0, 0)."""
    return np.meshgrid(np.arange(length) + 0.5, np.arange(width) + 0.5, indexing="ij")


def seen_share(pictures: np.ndarray) -> float:
    """The share of the places that are in at least one picture."""
    return float((np.asarray(pictures) > 0).mean())
