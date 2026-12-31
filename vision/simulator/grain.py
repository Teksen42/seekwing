"""Camera noise. Every real picture has some, and more of it in poor light.

It is added here because Gazebo's own noise has almost no effect: gz-rendering 8 raises the standard deviation to the
power of 2.1, so 0.012 becomes 0.0001 (gaussian_noise_fs.glsl):
https://github.com/gazebosim/gz-rendering/tree/gz-rendering8_8.3.0/ogre2/src/media/materials/programs/GLSL
"""

import numpy as np

SPREAD = 3.0  # standard deviation, where white is 255. The methods look at pictures in half size, and there it is 1.5.
LARGER = 512  # pixels


class Grain:
    """One large sheet of noise, laid over each picture at a new offset. That is much faster than drawing new noise."""

    def __init__(self, seed: int, height: int = 960, width: int = 1280) -> None:
        self.rng = np.random.default_rng([seed, 8])
        sheet = self.rng.standard_normal((height + LARGER, width + LARGER, 3), dtype=np.float32) * SPREAD
        self.sheet = sheet.round().astype(np.int16)

    def on(self, picture: np.ndarray) -> np.ndarray:
        down, right = self.rng.integers(LARGER, size=2)
        height, width, _ = picture.shape
        return np.clip(picture + self.sheet[down : down + height, right : right + width], 0, 255).astype(np.uint8)
