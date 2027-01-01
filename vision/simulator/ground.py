"""Pictures of the ground, generated from a seed, so no licence applies.

One picture covers GROUND_TILE x GROUND_TILE metres and is repeated side by side.
"""

import numpy as np

GROUND_TILE = 40.0  # metres
PIXELS = 2048  # 2 cm each. A pixel of the drone's camera is 2.9 cm from 40 m.

# The darkest and the lightest colour of each kind, and the colour of what is scattered over it.
KINDS = {
    "grass": ((52, 70, 30), (112, 128, 64), (142, 132, 84)),
    "forest floor": ((44, 36, 24), (104, 86, 58), (128, 104, 66)),
}


def smooth_noise(rng: np.random.Generator, pixels: int, size: float) -> np.ndarray:
    """Random patches about this many pixels wide, with mean 0 and standard deviation 1.

    White noise is blurred with a Gaussian. The blur is done on the frequencies, so it wraps around the edges, and the
    picture can be repeated without a visible seam.
    """
    frequency = np.fft.fftfreq(pixels)
    along, across = np.meshgrid(frequency, np.fft.rfftfreq(pixels), indexing="ij")
    blur = np.exp(-2 * (np.pi * size / 2) ** 2 * (along**2 + across**2))
    noise = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(pixels, pixels))) * blur, s=(pixels, pixels))
    noise -= noise.mean()
    return noise / noise.std()


def make_ground(kind: str, seed: int, pixels: int = PIXELS) -> np.ndarray:
    rng = np.random.default_rng([seed, sorted(KINDS).index(kind)])
    dark, light, spread = (np.array(colour, float) for colour in KINDS[kind])
    # Large patches of a metre or more down to single tufts and leaves.
    shade = sum(
        weight * smooth_noise(rng, pixels, size) for weight, size in ((0.45, 90), (0.35, 25), (0.45, 6), (0.55, 2))
    )
    share = 1 / (1 + np.exp(-1.3 * shade))
    picture = dark + share[..., None] * (light - dark)
    # Withered straw on the grass, or leaves on the forest floor: thin and scattered.
    scattered = np.clip(smooth_noise(rng, pixels, 3) - 1.6, 0, 1)[..., None]
    picture += scattered * (spread - picture)
    return np.clip(picture, 0, 255).astype(np.uint8)
