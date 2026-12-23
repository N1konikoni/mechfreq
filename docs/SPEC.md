# mechfreq v0.1 specification

Status: written 2026-12-22, before any code. This file is the contract for design and implementation.

## Goal

A small open-source Python package that turns a description of a mechanical drive train into its characteristic vibration frequencies, and marks those frequencies on a measured spectrum or envelope spectrum. It is meant for condition-monitoring work in manufacturing: a maintenance engineer or student describes the motor, belts, gear stages and bearings once, then checks a vibration recording against the expected fault frequencies.

## Users and the job they do

- A reliability engineer has a 1-channel accelerometer recording of a gearbox and wants to know which peaks belong to which component.
- A student reproducing a bearing-fault paper wants BPFO/BPFI/FTF/BSF for a known bearing and an envelope spectrum with those lines drawn on it.
- A data scientist building fault-band features for a classifier wants band energies at each characteristic frequency as a table.

## In scope for v0.1

1. Drive-train model
   - One reference speed (rpm or Hz) on one named shaft.
   - Shafts connected by gear meshes (tooth counts) and belt drives (pulley pitch diameters, belt length, optional slip fraction).
   - Speed propagation through the train. The train is a tree rooted at the reference shaft; cycles, duplicate names and references to unknown shafts are errors.
   - Rolling bearings mounted on a shaft, given either by geometry (number of rolling elements n, rolling element diameter d, pitch diameter D, contact angle in degrees) or by vendor multiples of shaft speed (ftf, bpfo, bpfi, bsf). Inner race rotates with the shaft, outer race stationary. That assumption is stated in the docs.
2. Characteristic frequencies
   - Shaft rotation frequency for every shaft, harmonics 1..H.
   - Gear mesh frequency (GMF) per mesh, harmonics 1..H; sidebands GMF·h ± k·f_shaft for both shafts of the mesh, k = 1..K; hunting tooth frequency HTF = GMF·gcd(z1, z2)/(z1·z2); assembly phase passage frequency APF = GMF/gcd(z1, z2), listed only when gcd(z1, z2) > 1 (at gcd 1 it equals GMF).
   - Bearings: FTF, BPFO, BPFI, BSF with harmonics 1..H, BPFI sidebands ± k·f_shaft, and the ball defect line 2·BSF. Convention: BSF = (D/(2d))·f_r·(1 − (d/D·cos β)²) (ball spin, as in the MathWorks `bearingFaultBands` documentation). The CWRU Bearing Data Center "rolling element" multiple equals 2·BSF. Both must be labelled so a user cannot confuse them.
   - Belt pass frequency f_belt = π·D_pulley·f_pulley / L_belt and its harmonics.
   - Every line carries: label, component name, kind, harmonic index, sideband index, frequency in Hz, order relative to the reference shaft.
3. Spectrum tools
   - Single-sided amplitude spectrum with a window and amplitude correction, so a sine of amplitude A shows a peak of about A.
   - Envelope spectrum: optional band-pass, Hilbert envelope, spectrum of the envelope.
   - Matching: for each expected line, search a tolerance window (relative % of the line frequency, and never narrower than ±1 bin) for the largest peak. Report found frequency, amplitude, and a local SNR (peak over the median of a neighbourhood). A line is "present" when SNR ≥ a threshold.
   - Band metrics: power in [f − w/2, f + w/2] for each line, from a power spectrum, so a sine of amplitude A gives about A²/2.
4. Output
   - Tables as plain Python data that convert to pandas or CSV without pandas being required.
   - An annotated matplotlib plot.
   - CLI: list frequencies from a TOML spec; annotate a CSV signal and write a PNG and a CSV of matches.

## Out of scope for v0.1

Planetary gear sets, order tracking under variable speed, rotating outer races, ISO 20816 severity zones, machine-learning classifiers, GUIs, real-time acquisition, file formats other than CSV for signals.

## Dependencies

Python ≥ 3.11 (tomllib), numpy, scipy, matplotlib. matplotlib only for plotting. pytest for tests. No other runtime dependency. Nothing may be installed on the development machine.

## Acceptance criteria

A1. MathWorks `bearingFaultBands` documentation example (FR = 25 Hz, NB = 8, DB = 2, DP = 12, β = 15°): FTF 10.4877, BSF 73.0562, BPFO 83.9012, BPFI 116.0988 Hz to 1e-3 Hz. Bands with width 10 % of FR reproduce the page's FB rows [82.6512, 85.1512], [114.8488, 117.3488], [71.8062, 74.3062], [9.2377, 11.7377] to 1e-4.
A2. CWRU Bearing Data Center published multiples, relative error ≤ 5e-4. 6205-2RS (n = 9, d = 0.3126 in, D = 1.537 in, β = 0): inner 5.4152, outer 3.5848, cage 0.39828, rolling element (2·BSF) 4.7135. 6203-2RS (n = 8, d = 0.2656 in, D = 1.122 in): inner 4.9469, outer 3.0530, cage 0.3817, rolling element 3.9874. The ball counts are not printed on the CWRU page; they are the only integers consistent with the published multiples.
A3. Gear and belt kinematics against hand calculation: a two-stage gearbox plus a belt drive, speeds exact to 1e-9 relative; GMF, sidebands and HTF exact for a pair with gcd > 1 and a pair with gcd = 1; APF exact for the gcd > 1 pair and absent for the gcd = 1 pair.
A4. Synthetic spectrum: shaft, GMF and two sideband pairs injected with noise. Over 20 seeds every injected line is reported present within one bin, and no non-injected line is reported present.
A5. Synthetic outer-race fault: impulse train at BPFO (1 % period jitter) exciting a 3 kHz resonance, plus noise. The envelope spectrum reports BPFO and 2·BPFO present. The same signal through MATLAB `envspectrum` (Signal Processing Toolbox, available locally) gives the same peak frequencies within one bin.
A6. Band power: a pure sine of amplitude A gives band power within 1 % of A²/2; amplitude spectrum peak within 1 % of A for a bin-centred sine.
A7. The CLI runs end to end on the shipped example spec and example signal and the commands in README run as written.
A8. Invalid input fails with a clear message: d ≥ D, n < 1, non-positive speed or diameter, unknown shaft names, a cycle in the train, duplicate names.
A9. `python -m pytest` passes with only the listed dependencies.

## Reference sources

- MathWorks, bearingFaultBands documentation (R2026b), formulas and example output.
- Case Western Reserve University Bearing Data Center, bearing information page, defect frequency table.
- Gear hunting tooth and assembly phase definitions as given by Crystal Instruments and Sensemore technical notes.
