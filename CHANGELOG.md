# Changelog

## 1.0.0 (2026-12-24)

First stable release and first release on PyPI.

- The public API, listed in `mechfreq.__all__`, the command line options and the CSV columns are stable.
- The package is installed with `python -m pip install mechfreq`.
- `CITATION.cff` contains the author's name, the release date and an extended abstract.

Results are identical to version 0.3.0.

## 0.3.0 (2026-12-24)

Trying it out:
- A [demo page](https://n1konikoni.github.io/mechfreq/) runs mechfreq in the browser, on three examples or on a file of your own, in English and Chinese. The file stays on your computer. `demo/` holds the page, `tools/check_demo.py` tests it in a real Chrome.
- `mechfreq demo` copies three recordings to a folder and runs `annotate` on each. Two of them are real: excerpts of the HUST dataset (CC BY 4.0) with a cracked outer race and with a healthy bearing.
- The examples are installed with the package, so nothing has to be downloaded separately.

Documentation:
- A shorter README, a Chinese one, and `docs/guide.md` with the details that were in the README.
- `CONTRIBUTING.md` says how to report a wrong result.

Project:
- Tests also run on Python 3.14, which the demo page uses.
- A GitHub release builds the package and puts it on PyPI (`publish.yml`); every push to main tests the demo page in Chrome and publishes it (`pages.yml`).

Validation:
- `tools/validate_public.py` runs mechfreq on 205 public recordings from the CWRU, HUST and UORED bearing rigs. `docs/VALIDATION.md` gives the rules, the results and what failed; `docs/validation_results.csv` has the numbers per recording. The recordings are not included.
- README: the results under Verification, and limits that match them.

Fixed:
- README: the example for CWRU `.mat` files gave 12 kHz for file 97. The normal files 97 to 100 are sampled at 48 kHz.

## 0.2.0 (2026-12-23)

Reading real recordings:
- `read_signal` and `mechfreq annotate` detect comma, semicolon, tab and space delimiters, accept decimal commas, skip unit rows under the header and read MATLAB v5 `.mat` files such as the CWRU bearing data.
- Time columns are recognised with units in the header (`Time (s)`, `time_s`, `t [ms]`; ms and µs are converted to seconds), and timestamps rounded to their printed precision no longer fail the uniform-sampling check.
- Text files encoded as UTF-16 or Windows-1252 are read, and a delimiter at the end of every row is ignored.
- For `.mat` files, `--column DE_time` selects the one variable ending in `DE_time`, so one command works across the CWRU files.
- An explicit `--fs` is used instead of the time column; the two must agree within 1 %.
- A headerless two-column file (time, value) is read with the time taken from the first column; headerless columns can be picked as `--column "column 2"`.
- `annotate` prints the number of samples, the sample rate and where the rate came from.
- LabVIEW Measurement Files (`.lvm`, one segment) are read, `Zeit` and `X_Value` count as time headers, and a two-column file whose first column steps evenly is read as time and value whatever the headers say.
- Choosing the time column as the signal is refused with a message naming the signal columns.
- Messages name the command-line flags (`--fs`, `--column`) as well as the Python arguments.

Output:
- Labels of nearby peaks in the plot no longer overlap, and up to 18 components get distinct colours.
- New `annotate` options: `--log` for a log amplitude axis, `--window` to choose the analysis window.
- When several expected lines find one peak, `annotate` reports the peak once under the nearest line and lists the others; the CSV gains `peak_rank` and `same_peak_as`.
- Plot titles name the window and the envelope band; labels sit on light boxes above the expected-line markers.
- `mechfreq --version`.
- The assembly phase passage frequency (APF) is listed only when the tooth counts share a factor. With coprime tooth counts it equalled the mesh frequency and duplicated that line.

Input checking:
- A misspelt key in a machine file is named in the error, with the closest valid key suggested.

Project:
- Tests run on Linux, macOS and Windows with Python 3.11 to 3.13 for every push.
- `CITATION.cff` added, so GitHub offers "Cite this repository".
- README: installing with pip from GitHub, supported file formats, choosing the envelope band, and a corrected statement on amplitude accuracy between bins.

## 0.1.0 (2026-12-22)

First release.
