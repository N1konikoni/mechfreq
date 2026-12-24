"""A7: every command and Python block in the READMEs and the guide runs as written, and every link has a target."""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys

import pytest

from conftest import EXAMPLES, REPO
from mechfreq import samples

DOCS = ("README.md", "README.zh-CN.md", "docs/guide.md")
TEXT = {name: (REPO / name).read_text(encoding="utf-8") for name in DOCS}
BLOCKS = [(name, *block) for name in DOCS for block in re.findall(r"```(\w+)\n(.*?)```", TEXT[name], flags=re.S)]
COMMANDS = [(name, line[2:]) for name, lang, body in BLOCKS if lang == "console"
            for line in body.splitlines() if line.startswith("$ mechfreq")]
PYTHON = [(name, body) for name, lang, body in BLOCKS if lang == "python"]
SHOWN_OUTPUT = {a[2]: b[2] for a, b in zip(BLOCKS, BLOCKS[1:]) if a[1] == "python" and b[1] == "text"}
GITHUB = "https://github.com/N1konikoni/mechfreq/blob/main/", "https://raw.githubusercontent.com/N1konikoni/mechfreq/main/"


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    samples.copy_to(tmp_path / "mechfreq-demo")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def run(command: str, cwd) -> str:
    argv = [sys.executable, "-m", "mechfreq", *shlex.split(command)[1:]]
    env = {**os.environ, "PYTHONPATH": str(REPO), "MPLBACKEND": "Agg"}
    done = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_documents_have_examples():
    assert {name for name, _ in COMMANDS} == {name for name, _ in PYTHON} == set(DOCS)


@pytest.mark.parametrize("name, command", COMMANDS)
def test_console_commands(name, command, workdir):
    run(command, workdir)


@pytest.mark.parametrize("name, code", PYTHON)
def test_python_blocks(name, code, workdir, capsys):
    exec(compile(code, name, "exec"), {"__name__": "__readme__"})
    if code in SHOWN_OUTPUT:
        assert capsys.readouterr().out.rstrip() == SHOWN_OUTPUT[code].rstrip()


@pytest.mark.parametrize("name", DOCS[:2])
def test_first_result_and_own_recording(name, tmp_path):
    """The table shown for `mechfreq demo`, then the machine file and command given for one's own recording."""
    shown = next(body for doc, lang, body in BLOCKS if doc == name and lang == "text")
    assert shown in run("mechfreq demo", tmp_path)

    (tmp_path / "machine.toml").write_text(next(b for doc, lang, b in BLOCKS if doc == name and lang == "toml"), encoding="utf-8")
    shutil.copyfile(EXAMPLES / "hust_outer_race.mat", tmp_path / "recording.mat")
    command = next(b for doc, lang, b in BLOCKS if doc == name and lang == "bash" and b.startswith("mechfreq annotate"))
    assert "brg 1xBPFO" in run(command, tmp_path)
    assert (tmp_path / "recording_matches.png").exists() and (tmp_path / "recording_matches.csv").exists()


def test_readmes_have_the_same_blocks():
    """The Chinese README shows the same commands and results. Only comments differ."""
    en, zh = ([(lang, re.sub(r"\s+#.*", "", body)) for doc, lang, body in BLOCKS if doc == name] for name in DOCS[:2])
    assert en == zh
    figures = [re.findall(r"\d+(?:\.\d+)?", re.sub(r" of |/", " ", "\n".join(re.findall(r"^\|.*", TEXT[n], flags=re.M))))
               for n in DOCS[:2]]
    assert figures[0] == figures[1]


@pytest.mark.parametrize("name", [*DOCS, "CONTRIBUTING.md", "docs/VALIDATION.md", "examples/README.md"])
def test_links_have_a_target(name):
    text = (REPO / name).read_text(encoding="utf-8")
    headings = {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, flags=re.M)}
    for link in re.findall(r"\]\(([^)\s]+)\)", text):
        path = next((link.removeprefix(g) for g in GITHUB if link.startswith(g)), None)
        if link.startswith("#"):
            assert link[1:] in headings, link
        elif path is not None:
            assert (REPO / path).exists(), link
        elif not re.match(r"https?://", link):
            assert name != "README.md", f"{link}: PyPI shows this file too and cannot follow a relative link"
            assert ((REPO / name).parent / link).exists(), link
