# Contributing

## Report a wrong result

[Open an issue](https://github.com/N1konikoni/mechfreq/issues/new) with the command you ran, what it printed, your machine file and, if you may share it, the recording or a few seconds of it. Say what you expected and why. Recordings from machines in service are welcome: mechfreq has only been checked on laboratory rigs so far.

## Change the code

```bash
git clone https://github.com/N1konikoni/mechfreq.git && cd mechfreq
python -m pip install -e ".[test]"
python -m pytest
```

| Path | What is there |
|---|---|
| `mechfreq/model.py` | reads and checks a machine description, standard library only |
| `mechfreq/frequencies.py` | turns a machine into expected lines, standard library only |
| `mechfreq/dsp.py` | spectra, envelope spectra, matching, band power |
| `mechfreq/fileio.py`, `plotting.py`, `cli.py` | files, the plot, the command line |
| `mechfreq/samples.py`, `examples/` | the recordings of `mechfreq demo` |
| `demo/` | the page at [n1konikoni.github.io/mechfreq](https://n1konikoni.github.io/mechfreq/), which runs this package in the browser |
| `tools/` | scripts that write the example and test recordings and run the validation |
| `docs/` | guide, validation, specification, design notes, test plan |

To see the page on your computer, run `python demo/build.py && python -m http.server -d out/site` and open http://localhost:8000. `python tools/check_demo.py` uses it in a real Chrome and compares its numbers with the package. It needs `pip install websocket-client`.

A change to the matching rules needs a run of `tools/validate_public.py` before and after. [docs/VALIDATION.md](docs/VALIDATION.md) says how.
