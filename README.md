# mechfreq

[![tests](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml/badge.svg)](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25617365.svg)](https://doi.org/10.5281/zenodo.25617365)

English | [简体中文](https://github.com/N1konikoni/mechfreq/blob/main/README.zh-CN.md)

**Which part of the machine does that vibration peak belong to?** Give mechfreq the speed, belts, gears and bearings of a machine and a vibration recording. It works out the frequency of every shaft, belt, gear mesh and bearing defect, looks for each one in the spectrum or envelope spectrum, and tells you which stand out of the noise and by how much.

**[Try it in your browser](https://n1konikoni.github.io/mechfreq/)**, with nothing to install. It opens your own CSV, LabVIEW or MATLAB file too, and the file stays on your computer.

[![The browser demo: a cracked bearing, a healthy one, a conveyor drive, then a recording of one's own](https://raw.githubusercontent.com/N1konikoni/mechfreq/main/docs/img/demo.gif)](https://n1konikoni.github.io/mechfreq/)

It is for maintenance engineers who have a recording and a peak they cannot place, for students who need BPFO, BPFI and the other bearing frequencies with the spectrum to go with them, and for anyone who wants fault-band features as a table.

## Install and first result

You need Python 3.11 or newer.

```bash
python -m pip install mechfreq
```

Three recordings come with it, two of them real. This runs on all three and puts the plots, tables and input files in the folder `mechfreq-demo`:

```console
$ mechfreq demo
```

The first one is a 6205 bearing with a crack cut into its outer race. Its five strongest lines:

```text
label             line_hz    found_hz   amplitude  snr_db  also
brg 1xBPFO        89.2772     90.0000      0.2933    45.3
brg 2xBPFO       178.5544    180.0000      0.2497    43.1
brg 5xBPFO       446.3860    450.0000      0.1786    41.7
brg 2xBPFI       269.2856    270.0000      0.2116    41.7  brg 3xBPFO
brg 4xBPFO       357.1088    360.0000      0.1968    41.1
```

BPFO is the outer-race frequency, and its multiples 1 to 5 are all there. If `mechfreq` is not found after installing, type `python -m mechfreq` in its place.

## Your own recording

Describe the machine in a text file, here `machine.toml`. For one bearing this is enough:

```toml
shafts = ["shaft"]

[reference]
shaft = "shaft"
rpm = 1492.8

[bearing.brg]
shaft = "shaft"
geometry = { n = 9, d = 7.8, D = 38.5, contact_deg = 0 }    # balls, ball and pitch diameter, contact angle
```

Then name the recording. A file without a time column needs its sample rate:

```bash
mechfreq annotate machine.toml recording.mat --fs 51200 --envelope --band 1000 5000
```

This writes a plot and a table next to the recording. The [guide](https://github.com/N1konikoni/mechfreq/blob/main/docs/guide.md) covers belts and gears, every file format it reads, and how to choose the band.

## Python

```python
import mechfreq as mf

machine = mf.load("mechfreq-demo/conveyor.toml")            # motor, V-belt, two gear stages, three bearings
signal = mf.read_signal("mechfreq-demo/conveyor_signal.csv")
spectrum = mf.envelope_spectrum(signal, band=(2000, 4000))
for m in mf.match(spectrum, mf.lines(machine, sidebands=0)):
    if m.present:
        print(f"{m.line.label:16s} {m.found_hz:7.2f} Hz  {m.snr_db:.1f} dB")
```

```text
motor_de 1xBPFO    88.50 Hz  32.6 dB
motor_de 2xBPFO   177.00 Hz  28.9 dB
motor_de 3xBPFO   265.25 Hz  25.4 dB
motor_de 2xBPFI   265.25 Hz  24.7 dB
```

`mf.plot` draws the spectrum with these lines on it, and `mf.band_power` gives one feature per line for a classifier.

## How far to trust it

The frequencies agree with the MathWorks and CWRU reference values. Finding the damaged part is harder. On 205 public recordings from three test rigs, with default settings, the part with the strongest lines was the damaged one this often:

| Test rig | Damage | Right part | With wrong bearing dimensions | Healthy recordings that also show a fault line |
|---|---|---|---|---|
| HUST | cut by wire | **40 of 42** | 31 % | 11 of 15 |
| CWRU | spark-eroded pits | **72 of 105** | 34 % | 4 of 8 |
| UORED | natural, run to failure | **3 of 15** | 31 % | 14 of 20 |

- mechfreq reports lines, not the condition of the machine. The last column shows why: a line at a fault frequency is not proof of a fault.
- It needs the right bearing dimensions. With catalogue values in place of the published ones, HUST drops to 29 of 42.
- The speed must be constant, and there are no planetary gears.
- It has not been checked on machines in service.

[Validation](https://github.com/N1konikoni/mechfreq/blob/main/docs/VALIDATION.md) has the rules, every failure and the script that repeats it.

## More

- [Guide](https://github.com/N1konikoni/mechfreq/blob/main/docs/guide.md): file formats, machine files, options, conventions, limits
- [Validation](https://github.com/N1konikoni/mechfreq/blob/main/docs/VALIDATION.md) and [results per recording](https://github.com/N1konikoni/mechfreq/blob/main/docs/validation_results.csv)
- [Design notes](https://github.com/N1konikoni/mechfreq/blob/main/docs/DESIGN.md) and [changelog](https://github.com/N1konikoni/mechfreq/blob/main/CHANGELOG.md)
- [Report a wrong result or contribute](https://github.com/N1konikoni/mechfreq/blob/main/CONTRIBUTING.md)

## Citing and license

Use the "Cite this repository" button on GitHub, which reads [CITATION.cff](https://github.com/N1konikoni/mechfreq/blob/main/CITATION.cff). Its DOI, [10.5281/zenodo.25617365](https://doi.org/10.5281/zenodo.25617365), always leads to the newest version. The code is under the [MIT license](https://github.com/N1konikoni/mechfreq/blob/main/LICENSE). The two real recordings in `examples/` come from the HUST bearing dataset and are under CC BY 4.0, [credited there](https://github.com/N1konikoni/mechfreq/blob/main/examples/README.md).
