# mechfreq design notes (v0.1)

What the package does is in README.md, the requirements and acceptance criteria are in SPEC.md, and the test-by-test mapping is in TEST_PLAN.md. This file records how the code is laid out and why.

## Layout

```
mechfreq/
  model.py        dict -> Machine; bearing_multiples; bearing_machine. The only validator of machine input. stdlib only.
  frequencies.py  Machine -> tuple[FreqLine]; band_edges. stdlib only.
  dsp.py          Signal -> Spectrum -> Match / BandPower. numpy, scipy. Knows FreqLine, not Machine.
  fileio.py       load (TOML), read_signal (delimited text or MATLAB v5 .mat), to_rows, write_csv.
  plotting.py     plot(). Imports matplotlib inside the function and never uses pyplot.
  samples.py      The recordings of `mechfreq demo` and their options; copies them to a folder.
  cli.py          `lines`, `annotate` and `demo` subcommands. The demo page (demo/app.py) calls its parser and analysis.
```

All records are frozen, slotted dataclasses.

- `Machine(reference, ref_hz, shafts, connections, bearings, orders)`. `connections` holds `Mesh` and `Belt` records. `orders[shaft]` is that shaft's speed over the reference speed, filled once by walking the tree. The speed itself is one float, so `m.at(rpm=...)` reuses everything else for a recording at another speed.
- `Bearing(name, shaft, multiples)`. Geometry becomes `BearingMultiples(ftf, bpfo, bpfi, bsf)` when the spec is read, so later code sees one representation. `bdf` is a property, `2 * bsf`.
- `FreqLine(label, component, kind, harmonic, sideband, modulator, hz, order)`. `label` is derived from the other fields and cannot disagree with them. `modulator` is the shaft whose speed spaces a sideband, `None` exactly when `sideband == 0`; without it, GMF − 1×f(input) and GMF − 1×f(inter) would be the same record.
- `Spectrum(hz, psd, enbw_hz)`. The one-sided PSD is the only stored normalisation. `amplitude = sqrt(2·psd·enbw_hz)` puts a sine of amplitude A at A, and `sum(psd)·df` over a band gives A²/2.
- `Match(line, found_hz, amplitude, snr_db, present)` and `BandPower(line, lo_hz, hi_hz, power)`. `to_rows` puts the line's eight fields first, so every table is flat.

## Decisions

1. **One way in for machine input.** `machine(dict)` validates; `load(path)` is `tomllib` plus `machine`. Every error starts with the dotted path of the field, and unknown keys are errors, so `slipp = 0.01` fails instead of vanishing. Components are keyed tables (`[mesh.stage1]`), which makes a duplicate name inside one category a TOML error; duplicates across categories are checked once. A hand-built `Machine(...)` is not validated; the documented ways in are `load`, `machine` and `bearing_machine`.
2. **Tree check, then speeds.** Union-find over the connections in declaration order (belts, then meshes) names the connection that closes a loop. A breadth-first walk from the reference shaft then fills `orders` and names any shaft it never reached. Belt slip makes direction matter, so each connection has a `driver` and a `driven` shaft, and walking an edge backwards divides by its ratio.
3. **Ball spin and ball defect are different kinds.** `BSF` is the ball spin frequency (MathWorks `bearingFaultBands` Fb) and appears once, at harmonic 1. `BDF` = 2·BSF is the ball defect line (the CWRU "rolling element" column) and carries the harmonics. A line labelled "2xBSF" would sit on "1xBDF" and invite exactly the confusion the two kinds exist to prevent, so it is never produced. This is a deliberate departure from SPEC.md, which listed BSF harmonics. Vendor input takes exactly one of `bsf` or `bdf`.
4. **One record per expected line.** `match` and `band_power` return one result per input line, in input order, so results zip with `lines()`. A line the spectrum cannot observe (below one bin, or its window past the top bin) gets nan and `present=False`. nan in `found_hz` means "could not look"; a number with `present=False` means "looked and did not find".
5. **Matching.** The search window is ±max(rel_tol·f, one bin). The chosen bin is the largest local maximum in the window. If the window holds no local maximum, it lies on the skirt of a stronger neighbour: the nearest bin is reported, but the line is not present. The floor is the median amplitude of 50 bins on each side, outside the window. The default threshold is 18 dB.
6. **Why 18 dB and 50 bins.** In a single periodogram, noise amplitudes are Rayleigh, and one bin beats the true noise median by T dB with probability 2^(−10^(T/10)): about 1e-3 at 10 dB and 3e-10 at 15 dB. The floor is a sample median, though. With 25 bins a side it fell as low as 0.53 of the true median, and 8 of 2,000 simulated gear spectra reported a noise line as present at 15 dB. With 50 bins and 18 dB, the same 2,000 spectra gave no false line; the largest noise line reached 14.8 dB and the weakest real line 28.4 dB. Over 200 simulated outer-race records, the 1x and 2x BPFO lines stayed above 20 dB.
7. **Minimum band width.** `band_power` refuses bands narrower than (8/3)·ENBW, which is 4 bins for a Hann window. Measured for Hann, a sine half a bin off-centre keeps 96.1 % of its power in a 2-bin band, 99.1 % in 3 bins and 99.9 % in 4. Refusing is better than silently widening the band, because the user then sees the bin width.
8. **Plotting.** A bare `matplotlib.figure.Figure` works without a display and keeps no global state. Lines that find the same bin share one marker and one label, closest line first. Labels of nearby peaks are spread sideways with leader lines, using the figure size at the time `plot()` runs.
9. **Reading recordings.** `read_signal` detects the delimiter (comma, semicolon, tab, whitespace), accepts decimal commas when the delimiter is not a comma, skips unit rows directly under the header and reads MATLAB v5 `.mat` files. Rounded timestamps are accepted up to half their printed precision. An explicit sample rate overrides the time column, which is then only checked for gross disagreement.
10. **Dependencies are checked by a test.** An import scan keeps `model` and `frequencies` on the standard library and matplotlib inside `plotting`.
11. **Flat layout, not `src/`.** `python -m mechfreq` and `python -m pytest` work from a clone without installing.

## Tradeoffs accepted

- Coincident lines of different components within the search tolerance are all listed. APF is the one exception: it is listed only when the tooth counts share a factor, because otherwise it equals GMF exactly. The generator has no special cases, and one peak can satisfy several lines. The guide explains how to read that.
- Frequencies are bin centres, without peak interpolation. Acceptance is graded to one bin.
- One `harmonics` and one `sidebands` setting covers every family.
- 18 dB is conservative for Welch-averaged spectra, where a lower threshold would be safe. Zero false lines at default settings was preferred.

## Alternatives considered

- Validating constructors on every component. The checks that matter (unknown shafts, loops, duplicates) are global, so validation would split in two and lose the dotted paths.
- Storing per-shaft Hz instead of orders. Every new recording speed would re-run validation.
- A nested line tree (mesh, carriers, sidebands). CSV, pandas, plotting and band power all want flat rows.
- Amplitude and PSD arrays stored side by side in `Spectrum`. Two normalisations to keep in sync.
- Dropping unobservable lines from `match` results. It breaks zipping results with `lines()`.

## Open questions

- Should the presence threshold scale with the number of Welch averages?
