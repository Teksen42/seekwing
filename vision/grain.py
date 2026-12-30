"""The noise of a camera. Every real picture has some, and more than you see in poor light.

Gazebo has noise of its own, but in version 8 of its drawing program it is raised to the power of 2.1
before it is used, and then 0.012 becomes 0.0001, which is nothing:
https://github.com/gazebosim/gz-rendering/blob/gz-rendering8_8.3.0/ogre2/src/media/materials/programs/GLSL/gaussian_noise_fs.glsl
"""

import numpy as np

SPREAD = 3.0  # standard deviation, where white is 255. The methods look at pictures in half size, and there it is 1.5.
LARGER = 512  # pixels


class Grain:
    """One large sheet of noise that is laid over each picture in a new place. It is much faster than new noise."""

    def __init__(self, seed, height=960, width=1280):
        self.rng = np.random.default_rng([seed, 8])
        sheet = self.rng.standard_normal((height + LARGER, width + LARGER, 3), dtype=np.float32) * SPREAD
        self.sheet = sheet.round().astype(np.int16)

    def on(self, picture):
        down, right = self.rng.integers(LARGER, size=2)
        height, width, _ = picture.shape
        return np.clip(picture + self.sheet[down : down + height, right : right + width], 0, 255).astype(np.uint8)
