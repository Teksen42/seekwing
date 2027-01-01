"""Everything in Python. Run a file from the folder of the project: python3 -m vision.flights.run"""

import os
from pathlib import Path

# NumPy starts one thread per core in every process, and they slow down the simulator and each other. This must be set
# before NumPy is loaded, and Python runs this file before any other in the package.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

PROJECT = Path(__file__).parents[1]
