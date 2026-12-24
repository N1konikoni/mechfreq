"""Cut the two real recordings in examples/ from the HUST bearing dataset (CC BY 4.0).

    python tools/make_hust_excerpts.py HUST_DIR

Takes the first 2 s of O500.mat (outer-race crack) and N500.mat (healthy), stored as 32-bit floats.
docs/VALIDATION.md says where to get the dataset, examples/README.md credits its authors.
"""

import sys
from pathlib import Path

import numpy as np
from scipy.io import loadmat, savemat

FS = 51_200
SECONDS = 2
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

source = Path(sys.argv[1])
for name, target in (("O500.mat", "hust_outer_race.mat"), ("N500.mat", "hust_healthy.mat")):
    recording = loadmat(next(source.rglob(name)))
    excerpt = recording["data"].ravel()[: SECONDS * FS].astype(np.float32)
    savemat(EXAMPLES / target, {"acceleration": excerpt}, do_compression=True)
    print(f"{target}: {excerpt.size} samples, shaft at {float(recording['fs'].item()) * 60:.1f} rpm")
