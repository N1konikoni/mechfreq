# mechfreq

Characteristic vibration frequencies of a mechanical drive train, checked against a measured spectrum.

You describe the machine once: motor speed, belt drives, gear stages and rolling bearings. mechfreq computes every shaft, belt, gear mesh and bearing defect frequency, with harmonics and sidebands. Then it looks for each of them in a vibration recording, in the plain spectrum or in the envelope spectrum, and tells you which lines stand out of the noise and by how much.

It is a small library and a command-line tool. Runtime dependencies are numpy, scipy and matplotlib. Python 3.11 or newer.

![Envelope spectrum of the example conveyor with the outer-race lines of the motor bearing marked](docs/img/conveyor_envelope.png)

## Who it is for

- A maintenance or reliability engineer with an accelerometer recording of a gearbox who wants to know which peak belongs to which part.
- A student reproducing a bearing-fault paper who needs BPFO, BPFI, FTF and the ball frequencies for a known bearing, and an envelope spectrum with those lines drawn on it.
- Anyone building fault-band features for a classifier, as a flat table with one row per expected line.

## Install

Nothing needs installing beyond numpy, scipy and matplotlib. From a clone, run the tool in place:

```console
$ python -m mechfreq lines examples/conveyor.toml --harmonics 1 --sidebands 0
```

Or install it, which also adds a `mechfreq` command:

```bash
pip install .
```

## Quick start

Frequencies of one bearing, here the drive-end bearing of the CWRU bearing test rig (SKF 6205-2RS, dimensions in inches):

```python
import mechfreq as mf

m = mf.bearing_machine(9, 0.3126, 1.537, rpm=1797)
for line in mf.lines(m, harmonics=1, sidebands=0):
    print(f"{line.label:16s} {line.hz:9.3f} Hz  {line.order:.4f} x")
```

```text
shaft 1xSHAFT       29.950 Hz  1.0000 x
bearing 1xFTF       11.929 Hz  0.3983 x
bearing 1xBPFO     107.364 Hz  3.5848 x
bearing 1xBPFI     162.186 Hz  5.4152 x
bearing 1xBSF       70.584 Hz  2.3567 x
bearing 1xBDF      141.168 Hz  4.7134 x
```

A whole drive train from a TOML file, checked against a recording. The example is a conveyor: motor, V-belt, two-stage gearbox and three bearings. Its recording is synthetic and has an outer-race defect on the motor drive-end bearing.

```python
import mechfreq as mf

m = mf.load("examples/conveyor.toml")
sig = mf.read_signal("examples/conveyor_signal.csv")      # fs from the time column
env = mf.envelope_spectrum(sig, band=(2000, 4000))        # band around the bearing resonance
hits = mf.match(env, mf.lines(m))
for h in hits:
    if h.present:
        print(f"{h.line.label:26s} {h.found_hz:8.2f} Hz  {h.snr_db:5.1f} dB")
ax = mf.plot(env, hits, fmax=400)
ax.figure.savefig("envelope.png", dpi=150)
```

```text
stage1 1xGMF -1xinput        265.25 Hz   24.7 dB
motor_de 1xBPFO               88.50 Hz   32.6 dB
motor_de 2xBPFO              177.00 Hz   28.9 dB
motor_de 3xBPFO              265.25 Hz   25.4 dB
motor_de 2xBPFI              265.25 Hz   24.7 dB
motor_de 3xBPFI -2xmotor     354.50 Hz   22.1 dB
```

The BPFO harmonics stand out, as they should. Three other lines are also reported, and the `found_hz` column shows why: they found the same peaks. `stage1 1xGMF -1xinput` (267.26 Hz) and `motor_de 2xBPFI` (267.15 Hz) both lie within 1 % of 3xBPFO at 265.25 Hz, and `motor_de 3xBPFI -2xmotor` (351.39 Hz) catches 4xBPFO. mechfreq matches each expected line on its own. When two lines of a machine are closer than the search tolerance, one peak satisfies both, and you have to decide from the rest of the pattern. Here the clean 1x, 2x, 3x BPFO series is the evidence.

Band-power features, one row per line:

```python
import mechfreq as mf

m = mf.load("examples/conveyor.toml")
spec = mf.spectrum(mf.read_signal("examples/conveyor_signal.csv"), df=0.5)   # Welch averaging
feats = mf.band_power(spec, mf.lines(m, harmonics=1, sidebands=0), width_hz=0.1 * m.ref_hz)
mf.write_csv("features.csv", feats)          # or pandas.DataFrame(mf.to_rows(feats))
```

## Command line

```console
$ python -m mechfreq lines examples/conveyor.toml --harmonics 3 --sidebands 2 --csv out/lines.csv
$ python -m mechfreq annotate examples/conveyor.toml examples/conveyor_signal.csv --envelope --band 2000 4000 --out out/conveyor_env
```

`lines` prints the expected lines and can write them as CSV. `annotate` computes the spectrum (or, with `--envelope`, the envelope spectrum), matches every line, prints the lines that are present and writes `PREFIX.png` and `PREFIX.csv`. The CSV has one row per expected line, including lines that were not found. `--rpm` or `--hz` overrides the speed in the spec, so one spec serves recordings at different speeds. Run `python -m mechfreq annotate --help` for all options. Errors in the input exit with status 2 and a one-line message that names the field, for example `mesh.stage1.driver: unknown shaft 'inptu'`.

## Describing a machine

```toml
shafts = ["motor", "input", "inter", "output"]

[reference]
shaft = "motor"
rpm = 1480                  # or hz = 24.6667

[belt.vbelt]
driver = "motor"
driver_diameter = 125.0     # pulley pitch diameters and belt length in one unit
driven = "input"
driven_diameter = 250.0
length = 1600.0
slip = 0.015                # optional; the driven pulley runs 1.5 % slow

[mesh.stage1]
driver = "input"
driver_teeth = 23
driven = "inter"
driven_teeth = 71

[bearing.motor_de]          # by vendor multiples of shaft speed
shaft = "motor"
multiples = { ftf = 0.39828, bpfo = 3.5848, bpfi = 5.4152, bdf = 4.7135 }

[bearing.input_de]          # or by geometry
shaft = "input"
geometry = { n = 9, d = 7.94, D = 39.04, contact_deg = 0 }
```

The full example is [examples/conveyor.toml](examples/conveyor.toml). Shafts, belts and meshes must form a tree; mechfreq names the connection that closes a loop and the shaft that is not connected. Names must be unique across all components because they become line labels. Unknown keys are errors, so a typo such as `slipp` does not pass silently.

## Conventions

- **Bearings.** The inner race turns with the shaft and the outer race is stationary. With r = (d/D)·cos(contact angle), the multiples of shaft speed are FTF = (1 − r)/2, BPFO = n(1 − r)/2, BPFI = n(1 + r)/2, BSF = (D/2d)(1 − r²). These are the formulas of the MathWorks `bearingFaultBands` documentation.
- **BSF and BDF.** BSF is the ball spin frequency. A defect on a ball strikes both races once per spin, so the ball defect line is BDF = 2·BSF. The CWRU "rolling element" column is BDF. Vendor tables differ, so the multiples input takes exactly one of `bsf` or `bdf`, and the labels keep them apart: BSF appears once, at harmonic 1, and every harmonic of the ball defect is a BDF line.
- **Gears.** GMF = teeth × shaft speed. Sidebands are h·GMF ± k·f for both shafts of the mesh. Hunting tooth frequency HTF = GMF·gcd(z1, z2)/(z1·z2), assembly phase passage frequency APF = GMF/gcd(z1, z2). With coprime tooth counts APF equals GMF; both lines are listed.
- **Belts.** Belt pass frequency = π·D·f/L at the driver pulley. Slip slows the driven pulley only.
- **Labels.** `<component> <h>x<KIND>`, plus ` <±k>x<shaft>` for a sideband, for example `stage1 2xGMF -1xinput`. `order` is the line frequency divided by the reference shaft speed.

## How matching works

For each expected line mechfreq searches ±max(1 % of the line frequency, one bin). It takes the largest local maximum in that window and compares it with the median amplitude of 50 bins on each side, outside the window. A line is present when the ratio is at least 18 dB and the window holds a real peak, not just the skirt of a stronger neighbour. The window, threshold and floor width are arguments of `match`.

The 18 dB default comes from measurement, not from theory alone. On a single periodogram, noise amplitudes follow a Rayleigh distribution, and one bin beats the true noise median by 15 dB with probability about 3e-10. The floor is a sample median, though, and with 25 bins a side it sometimes sat low enough that 8 of 2,000 simulated gear spectra reported a noise line as present at 15 dB. With 50 bins and 18 dB the same 2,000 spectra gave no false line, and the weakest real line stood at 28 dB.

Band power is the integral of the power spectral density over [f − w/2, f + w/2], so a sine of amplitude A gives A²/2. The band must be at least 8/3 of the window's noise bandwidth (4 bins for a Hann window). A sine half a bin off-centre keeps 96 % of its power in a 2-bin band and 99.9 % in 4.

## Verification

| Check | Reference | Result |
|---|---|---|
| Bearing frequencies | MathWorks `bearingFaultBands` example (25 Hz, 8 balls, d = 2, D = 12, 15°): FTF 10.4877, BSF 73.0562, BPFO 83.9012, BPFI 116.0988 Hz, and its fault bands | equal to within 1e-4 Hz |
| Bearing multiples | CWRU Bearing Data Center table for the 6205-2RS and 6203-2RS | largest relative difference 1.6e-4 (the table is rounded) |
| Drive-train kinematics | belt plus two-stage gearbox computed by hand in exact fractions | relative difference below 1e-9 |
| Envelope spectrum | MATLAB R2026b `envspectrum` on the same outer-race recording | 1x and 2x BPFO on the same frequency bins |
| Spectrum scaling | sine of amplitude A, on and off a bin centre | amplitude A and band power A²/2 within 1 % |
| False lines | noisy gear spectra with known tones: 2,000 seeds during development, 20 in the test suite | no false present line, no missed tone |

All of these run as tests:

```bash
python -m pytest
```

The MATLAB comparison reads `tests/data/a5_matlab_peaks.csv`, which `tools/a5_envspectrum.m` produced once. The tests do not need MATLAB.

## Limits

- Constant speed. There is no order tracking for run-ups or variable-speed drives.
- No planetary gear sets, and bearings with a rotating outer race are not modelled.
- No severity assessment. mechfreq says which lines are there, not whether the machine is healthy.
- The example recordings are synthetic. The method has been checked against published formulas and MATLAB, not yet against field data.
- The CWRU data are not included. Download them from the CWRU Bearing Data Center if you want to try real recordings; their terms of use were not stated on the pages checked.

## Layout

- `mechfreq/model.py` reads and validates a machine description. Standard library only.
- `mechfreq/frequencies.py` turns a machine into expected lines. Standard library only.
- `mechfreq/dsp.py` computes spectra, envelope spectra, matches and band power.
- `mechfreq/fileio.py`, `plotting.py` and `cli.py` handle files, the plot and the command line.
- `tools/` holds the scripts that generate the example and test recordings.
- `docs/` holds the specification, design notes and test plan.

## References

- MathWorks, `bearingFaultBands` documentation, Predictive Maintenance Toolbox.
- Case Western Reserve University Bearing Data Center, bearing specifications and defect frequencies.

## License

MIT. See [LICENSE](LICENSE).

## 中文说明

mechfreq 是一个机械传动特征频率工具。先描述一台机器，包括电机转速、皮带传动、齿轮级和滚动轴承。工具会算出所有特征频率：各轴转频、皮带频率、齿轮啮合频率及边带、猎齿频率、轴承的 FTF、BPFO、BPFI、BSF 和 BDF。然后在振动信号的频谱或包络谱里逐条查找这些频率，标出哪些谱线高出噪声、高出多少。

几点约定：

- 轴承按内圈随轴转、外圈固定计算。
- BSF 是滚动体自转频率，BDF = 2·BSF 是滚动体缺陷频率。CWRU 表里的 "rolling element" 指的是 BDF。
- 判定"存在"的默认阈值是 18 dB，这个数是用 2000 组仿真频谱实测定下来的。
- 机器里两条谱线靠得太近，比在 1 % 容差之内还近时，同一个峰会同时匹配两条线，需要结合整组谐波来判断。

上面的"Verification"表列出了验证结果：和 MathWorks 文档算例、CWRU 公布值、手算的齿轮箱，以及 MATLAB `envspectrum` 的对照都一致。目前只用合成信号和公开公式验证过，还没有用现场数据验证。
