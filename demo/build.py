"""Put the demo site together: python demo/build.py [FOLDER]  (default out/site)

The page needs a web server, for example: python -m http.server -d out/site
"""

from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path[:0] = [str(REPO), str(HERE)]  # this mechfreq, not an installed one

import app
from mechfreq import __version__, cli, samples

PAGE = ("index.html", "style.css", "page.js", "worker.js")


def build(site: Path) -> None:
    site.mkdir(parents=True, exist_ok=True)
    for name in PAGE:
        shutil.copyfile(HERE / name, site / name)
    shutil.copyfile(REPO / "docs/img/demo.png", site / "preview.png")

    with zipfile.ZipFile(site / "mechfreq.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(HERE / "app.py", "app.py")
        for path in sorted((REPO / "mechfreq").glob("*.py")):
            z.write(path, f"mechfreq/{path.name}")
        for path in sorted(samples.FOLDER.iterdir()):
            z.write(path, f"mechfreq/examples/{path.name}")

    ready = []
    for s in samples.SAMPLES:
        spec = (samples.FOLDER / s.spec).read_text(encoding="utf-8")
        result = app.run(spec, samples.FOLDER / s.signal, list(s.options))
        ready.append({"name": s.name, "reading": s.reading, "spec": spec, "signal": s.signal,
                      "options": s.options, "result": result})
    (site / "samples.json").write_text(
        json.dumps({"version": __version__, "defaults": cli.LINES_DEFAULTS, "samples": ready}, allow_nan=False),
        encoding="utf-8")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "out/site"
    build(target)
    print(f"built {target}")
