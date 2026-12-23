"""Write tests/data/a5_outer_race.csv, the A5 synthetic outer-race fault (seeded, so reruns are identical).

6205 bearing (n = 9, d = 0.3126 in, D = 1.537 in, contact 0 deg) on a shaft at 1797 rpm, sampled at
12 kHz for 2 s. Impacts arrive at t_{i+1} = t_i + T (1 + 0.01 N(0, 1)), T = 1 / BPFO, and each one rings a
3 kHz resonance (damping ratio 0.05). A 1x shaft sine and white noise are added. Columns: time,accel.

    python tools/make_a5_signal.py
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "tests" / "data" / "a5_outer_race.csv"

FS = 12_000.0
SECONDS = 2.0
RPM = 1797.0
N_BALLS, D_BALL, D_PITCH = 9, 0.3126, 1.537
RESONANCE_HZ = 3000.0
DAMPING_RATIO = 0.05
JITTER = 0.01
IMPACT_AMPLITUDE = 1.0
SHAFT_AMPLITUDE = 0.3
NOISE_SD = 0.3
SEED = 20261222


def bpfo_hz() -> float:
    return N_BALLS / 2 * (RPM / 60) * (1 - D_BALL / D_PITCH)


def outer_race_signal(seed: int = SEED) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n = round(FS * SECONDS)
    t = np.arange(n) / FS
    x = np.zeros(n)
    period = 1 / bpfo_hz()
    decay = DAMPING_RATIO * 2 * math.pi * RESONANCE_HZ
    ring = math.ceil(10 / decay * FS)
    ti = rng.uniform(0, period)
    while ti < t[-1]:
        k0 = math.ceil(ti * FS)
        tau = t[k0:k0 + ring] - ti
        x[k0:k0 + ring] += IMPACT_AMPLITUDE * np.exp(-decay * tau) * np.sin(2 * math.pi * RESONANCE_HZ * tau)
        ti += period * (1 + JITTER * rng.normal())
    x += SHAFT_AMPLITUDE * np.sin(2 * math.pi * RPM / 60 * t)
    x += NOISE_SD * rng.normal(size=n)
    return t, x


def main() -> None:
    t, x = outer_race_signal()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(OUT, np.column_stack([t, x]), fmt=("%.10f", "%.6e"), delimiter=",",
               header="time,accel", comments="")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {t.size} samples, BPFO {bpfo_hz():.4f} Hz)")


if __name__ == "__main__":
    main()
