# mechfreq

[![tests](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml/badge.svg)](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml)

Characteristic vibration frequencies of a mechanical drive train, checked against a measured spectrum.

You describe the machine once: motor speed, belt drives, gear stages and rolling bearings. mechfreq computes every shaft, belt, gear mesh and bearing defect frequency, with harmonics and sidebands. Then it looks for each of them in a vibration recording, in the plain spectrum or in the envelope spectrum, and tells you which lines stand out of the noise and by how much.

It is a small library and a command-line tool. Runtime dependencies are numpy, scipy and matplotlib. Python 3.11 or newer.

![Envelope spectrum of the example conveyor with the outer-race lines of the motor bearing marked](docs/img/conveyor_envelope.png)

## Who it is for

- A maintenance or reliability engineer with an accelerometer recording of a gearbox who wants to know which peak belongs to which part.
- A student reproducing a bearing-fault paper who needs BPFO, BPFI, FTF and the ball frequencies for a known bearing, and an envelope spectrum with those lines drawn on it.
- Anyone building fault-band features for a classifier, as a flat table with one row per expected line.

## Install

You need Python 3.11 or newer. Install straight from GitHub:

```bash
pip install git+https://github.com/N1konikoni/mechfreq.git
```

That pulls in numpy, scipy and matplotlib if they are missing and adds a `mechfreq` command that works from any folder. To work on the code instead, clone the repository and run `pip install -e .` inside it.

Without installing, `python -m mechfreq` only works when the current folder is the cloned repository:

```console
$ python -m mechfreq lines examples/conveyor.toml --harmonics 1 --sidebands 0
```

## Quick start

Frequencies of one bearing, here the drive-end bearing of the CWRU bearing test rig (SKF 6205-2RS, dimensions in inches). The arguments are the number of rolling elements, the rolling-element diameter and the pitch diameter, in any one unit; `contact_deg=` sets the contact angle (default 0) and `rpm=` or `hz=` the shaft speed.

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

A whole drive train from a TOML file, checked against a recording. The example is a conveyor: motor, V-belt, two-stage gearbox and three bearings. Its recording is synthetic and has an outer-race defect on the motor drive-end bearing. If you installed with pip, fetch the two example files into a folder named `examples` first:

```bash
mkdir -p examples && curl -L -o examples/conveyor.toml https://raw.githubusercontent.com/N1konikoni/mechfreq/main/examples/conveyor.toml && curl -L -o examples/conveyor_signal.csv https://raw.githubusercontent.com/N1konikoni/mechfreq/main/examples/conveyor_signal.csv
```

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
$ mechfreq lines examples/conveyor.toml --harmonics 3 --sidebands 2 --csv out/lines.csv
$ mechfreq annotate examples/conveyor.toml examples/conveyor_signal.csv --envelope --band 2000 4000 --out out/conveyor_env
$ mechfreq annotate examples/conveyor.toml examples/conveyor_signal.csv --log --window flattop --out out/conveyor_log
$ mechfreq --version
```

`lines` prints the expected lines and can write them as CSV. `annotate` computes the spectrum (or, with `--envelope`, the envelope spectrum), matches every line, prints the lines that are present and writes `PREFIX.png` and `PREFIX.csv`. The CSV has one row per expected line, including lines that were not found. `--rpm` or `--hz` overrides the speed in the spec, so one spec serves recordings at different speeds. Run `python -m mechfreq annotate --help` for all options. Errors in the input exit with status 2 and a one-line message that names the field, for example `mesh.stage1.driver: unknown shaft 'inptu'`. When several expected lines find the same peak, `annotate` prints that peak once, under the line nearest to it, and lists the others in an `also` column. In the CSV every expected line keeps its row; `peak_rank` is 1 for the nearest line on a peak and 2, 3, … for the others, and `same_peak_as` names the nearest one. The summary line counts the expected lines, how many the spectrum can observe (above one bin and below half the sample rate), how many are present, and how many distinct peaks they sit on.

Two options help with real recordings. `--log` draws the amplitude axis on a log scale, so weak lines next to strong ones stay visible. `--window flattop` reads peak amplitudes correctly even when a line falls between two bins; the default Hann window gives finer frequency resolution.

## Your own recordings

`annotate` and `read_signal` read the files data-acquisition software usually writes, without editing them:

| File | Example | What to pass |
|---|---|---|
| CSV with a time column | `time,accel` | nothing |
| Semicolon-separated, decimal commas | `0,0001;0,2245` (European software) | nothing |
| Tab- or space-separated text | `.txt` exports | nothing |
| LabVIEW Measurement File | `.lvm` or `.txt` with the LVM header block, one segment | nothing |
| A unit row under the header | `time,accel` then `s,g` | nothing |
| Two columns, no header | time and value, as many loggers write | nothing |
| No time column | one column of samples | `--fs` (sample rate in Hz) |
| Several channels | `time,acc_x,acc_y` | `--column acc_x` |
| MATLAB `.mat` (v4 to v7, as in the CWRU data) | `X105_DE_time` | `--fs 12000 --column DE_time` (the CWRU normal files 97 to 100 need `--fs 48000`) |

`annotate` prints the sample rate it used and where it came from, so a wrong rate shows up at once. A column counts as time when its header is `time`, `t`, `zeit` or LabVIEW's `X_Value`, with or without a unit such as `Time (s)`, `time_s` or `t [ms]`, or, in a two-column file, when the first column steps evenly through non-integer values whatever its name; milliseconds and microseconds are converted to seconds. Timestamps rounded to the printed precision are fine. If you pass `--fs`, it is used instead of the time column, which then only has to agree with it within 1 % (this catches a wrong sample rate). Text files may be UTF-8, UTF-16 or Windows-1252 encoded. For any other format, read the data yourself and hand the array to mechfreq:

```python
import numpy as np
import mechfreq as mf

x = np.sin(2 * np.pi * 50 * np.arange(10_000) / 10_000)    # your samples, from any reader
spec = mf.spectrum(mf.Signal(x, fs=10_000))
```

**Choosing the envelope band.** Bearing impacts ring a structural resonance, usually somewhere between 1 and 10 kHz. Run `annotate --log --fmax 10000` without `--envelope` first (the plot normally stops just above the highest expected line, so raise `--fmax` up to half the sample rate) and look for a broad hump at high frequency; set `--band` around it (the example uses 2000 to 4000 Hz). Without `--band`, the envelope is taken over the whole recording bandwidth, which works for strong faults but is less sensitive.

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

The full example is [examples/conveyor.toml](examples/conveyor.toml). Shafts, belts and meshes must form a tree; mechfreq names the connection that closes a loop and the shaft that is not connected. Names must be unique across all components because they become line labels. Unknown keys are errors, so a typo such as `slipp` does not pass silently: the message names the key you wrote and suggests the closest valid one.

## Conventions

- **Bearings.** The inner race turns with the shaft and the outer race is stationary. With r = (d/D)·cos(contact angle), the multiples of shaft speed are FTF = (1 − r)/2, BPFO = n(1 − r)/2, BPFI = n(1 + r)/2, BSF = (D/2d)(1 − r²). These are the formulas of the MathWorks `bearingFaultBands` documentation.
- **BSF and BDF.** BSF is the ball spin frequency. A defect on a ball strikes both races once per spin, so the ball defect line is BDF = 2·BSF. The CWRU "rolling element" column is BDF. Vendor tables differ, so the multiples input takes exactly one of `bsf` or `bdf`, and the labels keep them apart: BSF appears once, at harmonic 1, and every harmonic of the ball defect is a BDF line.
- **Gears.** GMF = teeth × shaft speed. Sidebands are h·GMF ± k·f for both shafts of the mesh. Hunting tooth frequency HTF = GMF·gcd(z1, z2)/(z1·z2), assembly phase passage frequency APF = GMF/gcd(z1, z2). APF is listed only when the tooth counts share a factor; with coprime tooth counts it would equal GMF.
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
| Spectrum scaling | sine of amplitude A | peak amplitude A within 1 % at a bin centre; band power A²/2 within 1 % anywhere. Between bins the Hann window reads up to 15 % low, so use `--window flattop` when the peak amplitude itself matters |
| False lines | noisy gear spectra with known tones: 2,000 seeds during development, 20 in the test suite | no false present line, no missed tone |
| Real recordings | 205 recordings of the CWRU, HUST and UORED bearing rigs, default settings; the part named is the one with the highest mean level over three harmonics | faulty part named in 72 of 105 (CWRU), 40 of 42 (HUST; 29 of 42 with catalogue instead of published dimensions) and 3 of 15 (UORED) recordings. A fault line also reported on 4 of 8, 11 of 15 and 14 of 20 recordings of healthy bearings. Details and failures in [docs/VALIDATION.md](docs/VALIDATION.md) |

All but the last run as tests:

```bash
python -m pytest
```

The MATLAB comparison reads `tests/data/a5_matlab_peaks.csv`, which `tools/a5_envspectrum.m` produced once. The tests do not need MATLAB. The last row needs the recordings, which are not included; [docs/VALIDATION.md](docs/VALIDATION.md) says how to get them and repeat the run.

## Limits

- Constant speed. There is no order tracking for run-ups or variable-speed drives.
- No planetary gear sets, and bearings with a rotating outer race are not modelled.
- Each expected line is searched within ±1 % of its frequency. At high frequencies that window is wide: at 800 Hz it spans 16 Hz, so a high bearing harmonic that is not in the list can land in a gear sideband's window and be reported under the gear's label. Check `found_hz` and the whole pattern before concluding.
- The same window is narrow when the bearing dimensions are not exact. On the HUST rig, catalogue ball diameters instead of the published ones put BPFO of the 6204 1.3 % off, and its outer-race faults were missed. Use the maker's dimensions; `--rel-tol` widens the window.
- Band power is the power inside each band. A strong neighbouring line leaks into nearby bands (for example the 1x shaft line into a slow BPFO band), so compare bands with care when lines lie close together.
- No severity assessment. mechfreq says which lines are there, not whether the machine is healthy. On all three rigs it also found lines at fault frequencies on healthy bearings. The 18 dB threshold was set on simulated noise and is lenient on real envelope spectra: with wrong bearing dimensions it still reported a line on a quarter to a half of the healthy recordings.
- The example recordings are synthetic. The method has been checked against published formulas, MATLAB and recordings from three laboratory rigs at constant speed, not yet against field data from machines in service. On two of the rigs the faulty part mostly had the strongest lines, though not for ball faults on CWRU. On the third, the only one with natural damage, it did no better than with wrong bearing dimensions ([docs/VALIDATION.md](docs/VALIDATION.md)).
- The CWRU, HUST and UORED recordings are not included. [docs/VALIDATION.md](docs/VALIDATION.md) says where to get them. The terms of use of the CWRU data were not stated on the pages checked; the other two are CC BY 4.0.

## Layout

- `mechfreq/model.py` reads and validates a machine description. Standard library only.
- `mechfreq/frequencies.py` turns a machine into expected lines. Standard library only.
- `mechfreq/dsp.py` computes spectra, envelope spectra, matches and band power.
- `mechfreq/fileio.py`, `plotting.py` and `cli.py` handle files, the plot and the command line.
- `tools/` holds the scripts that generate the example and test recordings and the one that runs the validation on real recordings.
- `docs/` holds the specification, design notes, test plan and validation results.

## References

- MathWorks, `bearingFaultBands` documentation, Predictive Maintenance Toolbox.
- Case Western Reserve University Bearing Data Center, bearing specifications and defect frequencies.

## Citing

If mechfreq helps your work, please cite it. The repository has a `CITATION.cff` file, so GitHub's "Cite this repository" button gives the reference in APA and BibTeX.

## License

MIT. See [LICENSE](LICENSE).

## 中文说明

mechfreq 是一个机械传动特征频率工具。先描述一台机器，包括电机转速、皮带传动、齿轮级和滚动轴承。工具会算出所有特征频率：各轴转频、皮带频率、齿轮啮合频率及边带、猎齿频率、轴承的 FTF、BPFO、BPFI、BSF 和 BDF。然后在振动信号的频谱或包络谱里逐条查找这些频率，标出哪些谱线高出噪声、高出多少。

几点约定：

- 轴承按内圈随轴转、外圈固定计算。
- BSF 是滚动体自转频率，BDF = 2·BSF 是滚动体缺陷频率。CWRU 表里的 "rolling element" 指的是 BDF。
- 判定"存在"的默认阈值是 18 dB，这个数是用 2000 组仿真频谱实测定下来的。
- 机器里两条谱线靠得太近，比在 1 % 容差之内还近时，同一个峰会同时匹配两条线，需要结合整组谐波来判断。

安装：`pip install git+https://github.com/N1konikoni/mechfreq.git`，装好后在任何文件夹都能用 `mechfreq` 命令。常见的数据文件可以直接读：逗号、分号（含逗号小数点）、Tab 或空格分隔的文本，带单位行的表头，以及 CWRU 数据集的 `.mat` 文件。没有时间列时加 `--fs`，有多个通道时用 `--column` 指定。

上面的"Verification"表列出了验证结果：和 MathWorks 文档算例、CWRU 公布值、手算的齿轮箱，以及 MATLAB `envspectrum` 的对照都一致。另外用三个实验室试验台的 205 条公开振动记录验证过：故障部位说对的有 CWRU 72/105、HUST 40/42、UORED 3/15；正常轴承的记录里也常报出故障频率谱线，所以有谱线不等于有故障。还没有用现场设备的数据验证。细节和失败的情况见 [docs/VALIDATION.md](docs/VALIDATION.md)。
