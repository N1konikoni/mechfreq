# mechfreq v0.1 test plan

Every acceptance criterion maps to named pytest functions. Pure criteria (A1, A2, A3, A8)
need no numpy and run first. Shared helpers live in `tests/conftest.py`:

- `MPLBACKEND=Agg` set before any import of matplotlib.
- `one_bearing(fr_hz, **geometry_or_multiples) -> Machine`, a single-shaft machine built through `mf.machine`.
- `conveyor_raw() -> dict`, `tomllib` of `examples/conveyor.toml`, deep-copied per test so A8 can mutate it.
- `tone(fs, n, f, a, phase=0) -> ndarray`.

| Crit. | Test (file::function) | What it asserts |
|---|---|---|
| A1 | `test_bearing.py::test_a1_mathworks_frequencies` | `one_bearing(25, n=8, d=2, D=12, contact_deg=15)`, `lines(harmonics=1, sidebands=0)`. Lines labelled `brg 1xFTF`, `brg 1xBSF`, `brg 1xBPFO`, `brg 1xBPFI` have hz 10.4877, 73.0562, 83.9012, 116.0988 within 1e-3. |
| A1 | `test_bearing.py::test_a1_mathworks_fault_bands` | `band_edges(line.hz, 0.1 * 25)` for BPFO, BPFI, BSF, FTF equals [82.6512, 85.1512], [114.8488, 117.3488], [71.8062, 74.3062], [9.2377, 11.7377] within 1e-4. |
| A2 | `test_bearing.py::test_a2_cwru_multiples[6205, 6203]` | `bearing_multiples(n, d, D)` gives bpfi, bpfo, ftf and `.bdf` within 5e-4 relative of the CWRU table (5.4152, 3.5848, 0.39828, 4.7135 and 4.9469, 3.0530, 0.3817, 3.9874). |
| A2 | `test_bearing.py::test_a2_cwru_rolling_element_is_bdf_line` | In `lines()` of `one_bearing(1.0, n=9, d=0.3126, D=1.537)`, the line with `kind == Kind.BDF` has order 4.7135 (5e-4 rel), its label ends `1xBDF`, and the `1xBSF` line's order is exactly half. No label contains "BSF" for a BDF-kind line or vice versa. |
| A2 | `test_bearing.py::test_bsf_only_at_harmonic_1` | With harmonics=3, exactly one BSF-kind line per bearing (`1xBSF`); BDF lines exist for h = 1..3; no label `2xBSF` or `3xBSF`. |
| A2 | `test_bearing.py::test_bearing_machine_shortcut` | `bearing_machine(9, 0.3126, 1.537, rpm=1797)` gives the same lines as the equivalent dict through `machine()`; `bearing_machine(..., rpm=1, hz=1)` raises InputError `exactly one of rpm or hz`. |
| A2 | `test_bearing.py::test_a2_multiples_input_accepts_bdf_or_bsf` | `multiples={..., bdf=4.7135}` and `multiples={..., bsf=2.35675}` produce identical lines. |
| A3 | `test_kinematics.py::test_a3_speeds_belt_and_two_stage_gearbox` | Conveyor example: `shaft_hz` of input, inter, output equal hand values `f_m*125/250*0.985`, `*23/71`, `*20/58` within 1e-9 relative; `orders["motor"] == 1.0`. |
| A3 | `test_kinematics.py::test_a3_reference_on_output_shaft` | Same train with `reference.shaft = "output"`: every ratio `shaft_hz(a)/shaft_hz(b)` equals the motor-referenced train's within 1e-12. Proves backward propagation through belt slip. |
| A3 | `test_kinematics.py::test_a3_mesh_gcd_1` | stage1 (23/71): `1xGMF` = 23 f_in, `2xGMF -1xinput` = 46 f_in - f_in, `1xGMF +2xinter` = 23 f_in + 2 f_inter, `1xHTF` = GMF/(23*71), no `1xAPF` line (gcd 1); all within 1e-12 relative. |
| A3 | `test_kinematics.py::test_a3_mesh_gcd_2` | stage2 (20/58): same checks with HTF = GMF*2/(20*58), APF = GMF/2. |
| A3 | `test_kinematics.py::test_apf_only_when_tooth_counts_share_a_factor` | For 23/71, 20/58 and 24/36: APF present with GMF/gcd only when gcd > 1, and no two lines of one mesh share a frequency. |
| A3 | `test_kinematics.py::test_a3_belt_pass` | `vbelt hxBELT` = h * pi * 125 * f_motor / 1600 for h = 1..3. |
| A3 | `test_kinematics.py::test_line_invariants` | For the conveyor at H=3, K=2: labels unique; every hz > 0; `(sideband == 0) == (modulator is None)`; `hz == order * ref_hz`; count of lines equals the closed-form count per family. |
| A3 | `test_kinematics.py::test_at_changes_only_speed` | `m.at(rpm=1500).orders is m.orders`; every line hz scales by 1500/1480; labels identical. |
| A4 | `test_match.py::test_a4_gear_spectrum[seed 0..19]` | One mesh 20/58. Per seed: driver speed 25 Hz + U(-0.5, 0.5), fs 5 kHz, 8 s; inject 1x driver (A 1.0), 1xGMF (1.0), GMF +-1x driver (0.3), GMF +-2x driver (0.2), white noise sd 0.5. `match(spectrum(sig), lines(m))` at defaults. Oracle: a line is "injected" when its hz is within one bin of an injected tone. Assert set of present labels == set of injected labels, and each present `found_hz` is within one bin of its tone. Precondition assert: no non-injected line's search window contains an injected tone (guards the test design, not the code). |
| A4 | `test_match.py::test_window_never_narrower_than_one_bin` | A line at 3 bins with rel_tol 1e-4 still finds a tone one bin away. |
| A4 | `test_match.py::test_unobservable_lines_are_nan` | `match` returns one Match per input line in input order; lines above fmax or below df have found_hz, amplitude, snr_db = nan and present False. `band_power` likewise returns power nan for a band above fmax. |
| A5 | `test_envelope.py::test_a5_outer_race_bpfo_and_2x_present` | 6205 at 1797 rpm, fs 12 kHz, 2 s. Impacts at t_{i+1} = t_i + T(1 + 0.01 N(0,1)), T = 1/BPFO, each exciting a 3 kHz decaying sine; noise. `envelope_spectrum(sig, band=(2000, 4000))`, `match` at defaults. `1xBPFO` and `2xBPFO` present. |
| A5 | `test_envelope.py::test_a5_agrees_with_matlab_envspectrum` | Loads `tests/data/a5_outer_race.csv` and `tests/data/a5_matlab_peaks.csv`. Our envelope spectrum (df=None, same N) has its largest bin within the 1xBPFO and 2xBPFO windows at the same frequency as MATLAB's to within one bin (fs/N). |
| A6 | `test_spectrum.py::test_a6_amplitude_bin_centred[hann, flattop]` | Sine A = 2.5 at 50 Hz, fs 1 kHz, N 4000. `max(spectrum(sig).amplitude)` within 1 % of A; also with `df=1.0` (Welch). |
| A6 | `test_spectrum.py::test_a6_band_power[bin-centred, off-bin]` | Same sine and one at 50.37 Hz: `band_power(spec, [line], width_hz=2.0)` within 1 % of A^2/2. |
| A6 | `test_spectrum.py::test_band_narrower_than_minimum_raises` | `width_hz < MIN_BAND_ENBW * enbw_hz` (4 bins for Hann) raises InputError naming df; exactly the minimum works and keeps >= 99 % of a half-bin-offset sine's A^2/2. |
| A6 | `test_spectrum.py::test_white_noise_band_power_matches_variance` | Sum of psd*df over all bins is within 2 % of `var(x)` for white noise (Parseval check of the stored normalization). |
| A7 | `test_cli.py::test_a7_lines_command` | `main(["lines", "examples/conveyor.toml"])` returns 0; stdout contains `stage1 1xGMF` and `motor_de 1xBDF`. With `--csv` the file has the 8 FreqLine columns in order. |
| A7 | `test_cli.py::test_a7_annotate_writes_png_and_csv` | `main(["annotate", spec, "examples/conveyor_signal.csv", "--envelope", "--band", "2000", "4000", "--out", tmp/"c"])` returns 0; `c.png` starts with the PNG magic bytes; `c.csv` has 12 columns and one row per expected line in `lines()` order, nan rows included. |
| A7 | `test_cli.py::test_a7_default_out_never_overwrites_input` | Without `--out` the outputs are `<signal>_matches.png/.csv` and the input file is byte-identical afterwards. |
| A7 | `test_readme.py::test_console_commands` | Every `$ mechfreq ...` line in README.md, README.zh-CN.md and docs/guide.md runs via `subprocess` in a folder that holds `mechfreq-demo/` and exits 0. |
| A7 | `test_readme.py::test_python_blocks` | Every ```python block of the three documents runs with `exec` in such a folder, and prints the ```text block that follows it. |
| A7 | `test_readme.py::test_first_result_and_own_recording` | The table both READMEs show for `mechfreq demo` is in its output, and their machine file and `annotate` command work on a recording saved as `recording.mat`. |
| -- | `test_readme.py::test_readmes_have_the_same_blocks`, `test_links_have_a_target` | The Chinese README has the same commands, results and figures as the English one. Every link to a file of the repository has a target. |
| -- | `test_demo.py` | `mechfreq demo` runs every sample and keeps files that are already there. `demo/app.py` gives the CSV that `annotate` writes, and errors as one line of text. The built site is complete, both languages have every text, and the version is the same everywhere. |
| -- | `tools/check_demo.py` (not part of pytest) | The demo page in a real Chrome: numbers equal to the package for the samples and for uploaded files, error messages, three screen widths in both languages, and no request that sends anything. |
| A8 | `test_errors.py::test_a8_invalid_spec[case]` | Parametrized over (mutation of `conveyor_raw()`, expected fragment). `pytest.raises(InputError, match=fragment)`. Cases: `d >= D` -> `bearing.input_de.geometry: d \(40`; `n = 0` -> `geometry.n.*>= 1`; `rpm = 0` -> `reference.rpm.*> 0`; rpm and hz -> `exactly one of rpm or hz`; `driver_diameter = -125` -> `belt.vbelt.driver_diameter.*> 0`; `length = 1.6` -> `belt.vbelt.length.*pi`; mesh driver `inptu` -> `mesh.stage1.driver: unknown shaft 'inptu'`; bearing on `rotor` -> `bearing.motor_de.shaft: unknown shaft`; reference on `x` -> `reference.shaft: unknown shaft`; extra belt b2 motor->input (parallel to vbelt) -> `belt.b2: closes a loop`; extra belt input->output -> `mesh.stage2: closes a loop` (loops are found in declaration order, belts before meshes); mesh input->input -> `driver and driven are both`; extra shaft `spare` -> `'spare' is not connected`; bearing named `input` -> `duplicate name 'input'`; shafts list repeats `motor` -> `'motor' listed twice`; `slipp` key -> `unknown key 'slipp'`; geometry and multiples -> `exactly one of .geometry. or .multiples.`; bsf and bdf -> `exactly one of bsf or bdf`; bpfo > bpfi -> `look swapped`; `driver_teeth = 23.0` -> `integer`. |
| A8 | `test_errors.py::test_a8_misspelt_key_is_named_with_a_suggestion[case]` | A misspelt key is named with its closest allowed key, case-insensitively, in both the missing-key and the unknown-key message. |
| A8 | `test_errors.py::test_a8_duplicate_toml_table` | `load()` of a file with `[mesh.stage1]` twice raises InputError whose message starts with the file name. |
| A8 | `test_errors.py::test_a8_bad_call_arguments` | `lines(m, harmonics=0)`, `Signal([nan]*100, 1e3)`, `Signal(x, fs=0)`, `envelope_spectrum(sig, band=(0, 100))`, `band_edges(1.0, 0)` each raise InputError. |
| A8 | `test_errors.py::test_a8_cli_reports_without_traceback` | `main(["lines", bad_toml])` returns 2; stderr starts with `mechfreq: ` and contains no `Traceback`. |
| A9 | the whole suite | `python -m pytest` from the repo root with only numpy, scipy, matplotlib and pytest available. |
| A9 | `test_package.py::test_import_does_not_load_matplotlib` | Subprocess `import mechfreq` leaves `matplotlib` out of `sys.modules`. |
| A9 | `test_package.py::test_third_party_imports_are_declared` | AST scan of `mechfreq/*.py`: third-party imports are a subset of {numpy, scipy, matplotlib}; matplotlib appears only in `plotting.py`; `model.py` and `frequencies.py` import nothing outside the standard library. pyproject `dependencies` names exactly those three. |
| -- | `test_fileio.py::test_to_rows_flattens_line_first` | `to_rows(matches)[0]` keys are the 8 FreqLine fields then `found_hz, amplitude, snr_db, present`; `kind` is the string `"bpfo"`; `pandas` is not imported. |
| -- | `test_fileio.py::test_read_signal_fs_from_time_column` | A `time,accel` CSV gives fs from the time column; a one-column CSV without `fs=` raises InputError. |
| -- | `test_validate_public.py` | The rules of `tools/validate_public.py` on made-up rows and files, without the recordings. The tables in `docs/VALIDATION.md` and the counts in both READMEs and docs/guide.md equal those computed from `docs/validation_results.csv`. |

## Fixtures produced once, then committed

- `tools/make_example_signal.py` writes `examples/conveyor_signal.csv` (`time,accel`, seeded) with the
  conveyor's motor_de BPFO impacts on a 3 kHz resonance, both GMFs with sidebands and noise. A7 runs on it.
- `tools/make_a5_signal.py` writes `tests/data/a5_outer_race.csv` (seeded).
- `tools/a5_envspectrum.m` (run once in MATLAB) reads that CSV, runs `envspectrum(x, fs, 'Method', 'hilbert', 'Band', [2000 4000])`,
  takes the largest bin within +-1 % of BPFO and of 2*BPFO, and writes `tests/data/a5_matlab_peaks.csv`
  (`name,hz,fs,n`). Run once through the local MATLAB; pytest only reads the CSV, so A9 holds without MATLAB.
