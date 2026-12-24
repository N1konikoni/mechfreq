// Runs mechfreq in Python inside the browser. The recording is written to this worker's memory and goes nowhere else.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

async function start() {
  const python = await loadPyodide();
  await python.loadPackage("scipy");
  const zip = await fetch("mechfreq.zip");
  if (!zip.ok) throw new Error(`mechfreq.zip: HTTP ${zip.status}`);
  python.unpackArchive(await zip.arrayBuffer(), "zip");
  python.FS.mkdirTree("/recordings");
  return { python, run: python.pyimport("app").run_json, samples: python.pyimport("mechfreq.samples").FOLDER.toString() };
}

const engine = start();
engine.then(() => postMessage({ ready: true }), (e) => postMessage({ failed: String(e) }));

onmessage = async ({ data: { id, spec, name, bytes, options } }) => {
  try {
    const { python, run, samples } = await engine;
    let path = `${samples}/${name}`;
    if (bytes) {
      path = `/recordings/${name.replaceAll("/", "_")}`;
      python.FS.writeFile(path, new Uint8Array(bytes));
    }
    postMessage({ id, result: JSON.parse(run(spec, path, JSON.stringify(options))) });
    if (bytes) python.FS.unlink(path);
  } catch (e) {
    postMessage({ id, result: { error: String(e.message ?? e).trim().split("\n").at(-1) } });
  }
};
