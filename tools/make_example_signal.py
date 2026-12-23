"""Write examples/conveyor_signal.csv, the recording the README and the CLI tests run on.

Synthetic accelerometer signal of the conveyor in examples/conveyor.toml, columns `time,accel`:

- motor shaft 1x (unbalance);
- stage1 and stage2 gear mesh tones, each with +-1x sidebands of both shafts of the mesh;
- an outer-race defect on bearing motor_de: impacts at BPFO with 1 % period jitter, each
  ringing a 3 kHz resonance (damping ratio 5 %);
- white noise.

Frequencies come from the formulas below and the numbers in the TOML file. mechfreq is not
imported, so the file is an independent check of mechfreq's kinematics. Seeded: re-running
gives the same bytes.

    python tools/make_example_signal.py
"""

from __future__ import annotations

import math
import tomllib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
SPEC = REPO / "examples" / "conveyor.toml"
OUT = REPO / "examples" / "conveyor_signal.csv"

SEED = 20261222
FS = 10_000.0
DURATION_S = 4.0
RESONANCE_HZ = 3000.0
DAMPING = 0.05
IMPACT_AMPLITUDE = 1.0
JITTER = 0.01
NOISE_SD = 0.2


def shaft_speeds(spec: dict) -> dict[str, float]:
    """Shaft speeds in Hz for the conveyor's motor -> belt -> stage1 -> stage2 chain."""
    belt = spec["belt"]["vbelt"]
    s1, s2 = spec["mesh"]["stage1"], spec["mesh"]["stage2"]
    motor = spec["reference"]["rpm"] / 60.0
    inp = motor * belt["driver_diameter"] / belt["driven_diameter"] * (1.0 - belt["slip"])
    inter = inp * s1["driver_teeth"] / s1["driven_teeth"]
    output = inter * s2["driver_teeth"] / s2["driven_teeth"]
    return {"motor": motor, "input": inp, "inter": inter, "output": output}


def main() -> None:
    with open(SPEC, "rb") as fh:
        spec = tomllib.load(fh)
    hz = shaft_speeds(spec)
    rng = np.random.default_rng(SEED)
    t = np.arange(round(FS * DURATION_S)) / FS

    x = 0.5 * np.sin(2 * np.pi * hz["motor"] * t)
    gmfs = {}
    for name, carrier, sideband in (("stage1", 0.4, 0.1), ("stage2", 0.3, 0.08)):
        mesh = spec["mesh"][name]
        gmf = gmfs[name] = mesh["driver_teeth"] * hz[mesh["driver"]]
        x += carrier * np.sin(2 * np.pi * gmf * t + rng.uniform(0, 2 * np.pi))
        for shaft in (mesh["driver"], mesh["driven"]):
            for f in (gmf - hz[shaft], gmf + hz[shaft]):
                x += sideband * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi))

    bearing = spec["bearing"]["motor_de"]
    bpfo = bearing["multiples"]["bpfo"] * hz[bearing["shaft"]]
    period = 1.0 / bpfo
    decay = DAMPING * 2 * np.pi * RESONANCE_HZ
    ring_n = math.ceil(5.0 / decay * FS)
    ring_t = np.arange(ring_n) / FS
    t_hit = rng.uniform(0, period)
    while t_hit < t[-1]:
        i = math.ceil(t_hit * FS)
        tau = ring_t[: len(t) - i] + (i / FS - t_hit)
        x[i:i + ring_n] += IMPACT_AMPLITUDE * np.exp(-decay * tau) * np.sin(2 * np.pi * RESONANCE_HZ * tau)
        t_hit += period * (1.0 + JITTER * rng.standard_normal())

    x += NOISE_SD * rng.standard_normal(t.size)
    np.savetxt(OUT, np.column_stack([t, x]), fmt=("%.4f", "%.6g"), delimiter=",",
               header="time,accel", comments="")
    print(f"wrote {OUT.relative_to(REPO)}: {t.size} samples at {FS:g} Hz, BPFO {bpfo:.4f} Hz, "
          + ", ".join(f"GMF {k} {v:.4f} Hz" for k, v in gmfs.items()))


if __name__ == "__main__":
    main()
