const TEXT = {
  en: {
    title: "Which part does that vibration peak belong to?",
    lead: "mechfreq works out the frequencies at which the shafts, belts, gears and bearings of a machine vibrate, then looks for each one in a recording. Pick an example or open your own file. Everything runs in this browser tab, and your recording stays on your computer.",
    source: "Source on GitHub", recordings: "Recordings",
    s1: "Cracked bearing", s1sub: "Real, outer race of a 6205",
    s2: "Healthy bearing", s2sub: "Real, same test rig",
    s3: "Conveyor drive", s3sub: "Synthetic, belt and two gear stages",
    own: "Your own recording", ownSub: "Choose or drop a CSV, TXT, LVM or MAT file",
    spectrum: "Spectrum", envelopeSpectrum: "Envelope spectrum", found: "Expected line, found", missed: "Expected line, not found",
    log: "Log scale", reset: "Show all", zoom: "Drag across the plot to zoom in.",
    frequency: "Frequency, Hz", amplitude: "Amplitude",
    read: (n, fs, s) => `${n} samples at ${fs} Hz, ${s} s.`,
    line: "Line", expected: "Expected, Hz", at: "Found, Hz", amp: "Amplitude", snr: "Above noise, dB", also: "Also fits",
    all: (n) => `All ${n} expected lines`, state: "Result", yes: "found", no: "not found", blind: "outside the spectrum",
    machine: "Machine", oneBearing: "One bearing", wholeMachine: "Machine file",
    balls: "Number of balls", contact: "Contact angle, °", ballD: "Ball diameter", pitchD: "Pitch diameter",
    rpm: "Shaft speed, rpm", rpmToml: "Speed of the reference shaft, rpm (empty: as in the text above)",
    recording: "Recording", fs: "Sample rate, Hz", column: "Column", fromTime: "automatic", onlyColumn: "the only one",
    analysis: "Analysis", envelope: "Envelope spectrum (for bearing faults)", lo: "Band from, Hz", hi: "Band to, Hz",
    whole: "whole range", harmonics: "Harmonics", sidebands: "Sidebands", fmax: "Plot up to, Hz", auto: "automatic",
    run: "Analyse", loading: "Loading Python into this tab, about 25 MB. This happens once…", running: "Calculating…",
    engineFailed: "Python could not be loaded. Check the connection to cdn.jsdelivr.net, then reload the page. ",
    fill: "Enter the bearing and its speed, then press Analyse. For a .mat file or one without a time column, enter the sample rate too.",
    bandBoth: "Enter both ends of the band, or neither.",
    here: { "--fs": "On this page: the field Sample rate.", "--column": "On this page: the field Column." },
    strongest: (l, hz, db) => `The strongest expected line is ${l}, at ${hz} Hz and ${db} dB above the noise. Look for its harmonics before you blame a part: a line is not yet a fault.`,
    nothing: "None of the expected lines stands out of the noise. Check the speed and the dimensions, or try another band.",
    localTitle: "Do the same on your computer",
    localText: "Install with pip as the README on GitHub shows, save the machine file next to your recording and type:",
    saveToml: "Save machine.toml", saveCsv: "Save the table (CSV)",
    limits: "mechfreq reports lines, not the condition of the machine. On public recordings of three test rigs it also found fault lines on healthy bearings. The validation report on GitHub has the numbers.",
    credit: "The two real recordings are 2-second excerpts from the HUST bearing dataset by N. D. Thuan and H. S. Hong,",
  },
  zh: {
    title: "振动特征频率匹配",
    lead: "根据转速、皮带、齿轮和轴承参数计算特征频率，并在振动信号的频谱或包络谱中查找对应谱峰。可点击示例查看，或打开自己的数据文件。数据在浏览器本地处理，不上传。",
    source: "GitHub 仓库", recordings: "数据",
    s1: "外圈故障轴承", s1sub: "实测，6205，外圈裂纹",
    s2: "正常轴承", s2sub: "实测，同一试验台",
    s3: "输送机传动系统", s3sub: "仿真，皮带 + 两级齿轮",
    own: "自己的数据", ownSub: "选择或拖入 CSV、TXT、LVM、MAT 文件",
    spectrum: "频谱", envelopeSpectrum: "包络谱", found: "已匹配", missed: "未匹配",
    log: "对数坐标", reset: "恢复全图", zoom: "横向拖动可放大。",
    frequency: "频率 / Hz", amplitude: "幅值",
    read: (n, fs, s) => `${n} 点，采样率 ${fs} Hz，时长 ${s} s。`,
    line: "谱线", expected: "理论值 / Hz", at: "实测值 / Hz", amp: "幅值", snr: "信噪比 / dB", also: "同时匹配",
    all: (n) => `全部 ${n} 条特征频率`, state: "结果", yes: "匹配", no: "未匹配", blind: "超出频谱范围",
    machine: "机器参数", oneBearing: "单个轴承", wholeMachine: "参数文件",
    balls: "滚动体数", contact: "接触角 / °", ballD: "滚动体直径", pitchD: "节圆直径",
    rpm: "转速 / rpm", rpmToml: "参考轴转速 / rpm（留空则使用文件中的值）",
    recording: "数据文件", fs: "采样率 / Hz", column: "列名", fromTime: "自动", onlyColumn: "单列可不填",
    analysis: "分析设置", envelope: "包络谱（用于轴承故障）", lo: "频带下限 / Hz", hi: "频带上限 / Hz",
    whole: "全频段", harmonics: "谐波阶数", sidebands: "边带阶数", fmax: "显示上限 / Hz", auto: "自动",
    run: "开始分析", loading: "正在加载 Python 运行环境（约 25 MB，仅首次需要）…", running: "正在计算…",
    engineFailed: "Python 运行环境加载失败。请检查能否访问 cdn.jsdelivr.net，然后刷新页面。",
    fill: "请填写轴承参数和转速，然后点击“开始分析”。.mat 文件和没有时间列的文件还需填写采样率。",
    bandBoth: "频带上限和下限需同时填写，或都留空。",
    here: { "--fs": "对应本页的“采样率”。", "--column": "对应本页的“列名”。" },
    strongest: (l, hz, db) => `信噪比最高的是 ${l}，频率 ${hz} Hz，信噪比 ${db} dB。单条谱线不足以判定故障，请确认谐波是否同时出现。`,
    nothing: "未匹配到特征频率。请检查转速和轴承尺寸，或更换频带。",
    localTitle: "在本地运行",
    localText: "按 GitHub 仓库的说明安装 mechfreq，将参数文件与数据文件放在同一目录，然后运行：",
    saveToml: "下载 machine.toml", saveCsv: "下载结果（CSV）",
    limits: "mechfreq 只做谱线匹配，不做故障诊断。在三个公开数据集上的测试中，正常轴承也会出现故障特征频率，详见 GitHub 仓库中的验证报告。",
    credit: "两组实测数据取自 HUST 轴承数据集（N. D. Thuan、H. S. Hong），各截取 2 秒：",
    readings: {
      "outer-race": "BPFO 的 1～5 倍频处均有明显谱峰，为外圈故障特征。其中 3 倍频与 BPFI 的 2 倍频重合，需结合整组谐波判断。",
      healthy: "正常轴承也匹配到 BPFI 谱线，但幅值约为故障轴承的 1/20。匹配到故障频率不代表存在故障。",
      conveyor: "电机轴承 BPFO 的 1～3 倍频明显，为外圈故障特征。",
    },
  },
};

const $ = (id) => document.getElementById(id);
const NUMBERS = ["n", "contact", "d", "D", "rpm", "fs", "lo", "hi", "harmonics", "sidebands", "fmax"];
const SVG = "http://www.w3.org/2000/svg";

let samples = [];
let lang = "en";
let mode = "bearing";
let shown = null; // { name: sample name or null, file, spec, options, result }: what the plot and tables show
let own = null; // { name, bytes } once the visitor has opened a file
let sample = null; // name of the chosen sample, null when `own` is chosen
let waiting = false; // a file is chosen but not analysed yet
let view = null; // [from, to] in Hz while zoomed in
let status = null; // key of TEXT, or { error }

const t = (key, ...args) => (args.length ? TEXT[lang][key](...args) : TEXT[lang][key]);
const num = (v, digits = 4) => String(Number(v.toPrecision(digits)));

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  Object.assign(node, props);
  node.append(...children);
  return node;
}
function svg(tag, attributes, text) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attributes)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}

// ---- settings <-> arguments of `mechfreq annotate`

function setMode(next) {
  mode = next;
  $("bearing").hidden = mode !== "bearing";
  $("toml").hidden = mode !== "toml";
  for (const input of $("bearing").querySelectorAll("input")) input.disabled = mode !== "bearing";
  $("rpm").required = mode === "bearing";
  $("rpm-label").textContent = t(mode === "bearing" ? "rpm" : "rpmToml");
  for (const b of document.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", b.dataset.mode === mode);
}

function spec() {
  if (mode === "toml") return $("toml").value;
  const v = Object.fromEntries(["n", "d", "D", "contact", "rpm"].map((id) => [id, Number($(id).value)])); // ".5" is no number in TOML
  return `shafts = ["shaft"]

[reference]
shaft = "shaft"
rpm = ${v.rpm}

[bearing.brg]
shaft = "shaft"
geometry = { n = ${v.n}, d = ${v.d}, D = ${v.D}, contact_deg = ${v.contact} }
`;
}

function options() {
  const out = [];
  const add = (flag, ...ids) => ids.every((id) => $(id).value !== "") && out.push(flag, ...ids.map((id) => $(id).value));
  add("--fs", "fs");
  if ($("column").value) out.push(`--column=${$("column").value}`);
  if (mode === "toml") add("--rpm", "rpm");
  if ($("envelope").checked) {
    out.push("--envelope");
    add("--band", "lo", "hi");
  }
  add("--harmonics", "harmonics");
  add("--sidebands", "sidebands");
  add("--fmax", "fmax");
  return out;
}

function fillFrom(s) {
  const after = (flag, i = 1) => (s.options.includes(flag) ? s.options[s.options.indexOf(flag) + i] : "");
  const g = s.spec.match(/geometry = \{ n = (\S+), d = (\S+), D = (\S+), contact_deg = (\S+) \}/);
  const single = s.spec.match(/^\[(belt|mesh|bearing)\./gm).length === 1 && g;
  if (single) [$("n").value, $("d").value, $("D").value, $("contact").value] = g.slice(1);
  $("toml").value = s.spec;
  $("rpm").value = after("--rpm") || (single ? s.spec.match(/^rpm = ([\d.]+)/m)[1] : "");
  $("fs").value = after("--fs");
  $("column").value = "";
  $("envelope").checked = s.options.includes("--envelope");
  $("lo").value = after("--band");
  $("hi").value = after("--band", 2);
  $("harmonics").value = after("--harmonics");
  $("sidebands").value = after("--sidebands");
  $("fmax").value = "";
  setMode(single ? "bearing" : "toml");
}

// ---- Python in a worker

let worker = null;
let engine = "off"; // off, loading, ready, failed
let request = 0;

function startEngine() {
  if (worker) return;
  engine = "loading";
  worker = new Worker("worker.js", { type: "module" });
  worker.onmessage = ({ data }) => {
    if (data.ready) engine = "ready";
    else if (data.failed) fail(data.failed);
    else if (data.id === request) finish(data.result);
    if (data.ready && status === "loading") setStatus(pending ? "running" : null);
  };
  worker.onerror = (e) => fail(e.message ?? "");
}

function fail(message) {
  engine = "failed";
  pending = null;
  $("run").disabled = false;
  setStatus({ error: t("engineFailed") + message });
}

let pending = null;

function analyse() {
  if (($("lo").value === "") !== ($("hi").value === "") && $("envelope").checked) return setStatus({ error: t("bandBoth") });
  if (engine === "failed") return location.reload();
  startEngine();
  pending = { name: null, sample, file: sample ? samples.find((s) => s.name === sample).signal : own.name, spec: spec(), options: options() };
  $("run").disabled = true;
  document.querySelector(".result").classList.add("stale");
  setStatus(engine === "ready" ? "running" : "loading");
  worker.postMessage({ id: ++request, spec: pending.spec, name: pending.file, bytes: sample ? null : own.bytes, options: pending.options });
}

function finish(result) {
  $("run").disabled = false;
  const job = pending;
  pending = null;
  if (result.error) {
    const hints = Object.entries(t("here")).filter(([flag]) => result.error.includes(flag)).map(([, hint]) => hint);
    return setStatus({ error: [result.error, ...hints].join(" ") });
  }
  setStatus(null);
  show({ ...job, result });
  const box = document.querySelector(".result");
  if (box.getBoundingClientRect().bottom < 80 || box.getBoundingClientRect().top < 0) box.scrollIntoView({ block: "start" });
}

function setStatus(next) {
  status = next;
  $("status").textContent = !next ? "" : (next.error ?? t(next));
  $("status").style.color = next?.error ? "var(--error)" : "";
}

// ---- choosing a recording

function chooseSample(name) {
  request++;
  pending = null;
  $("run").disabled = false;
  sample = name;
  const s = samples.find((x) => x.name === name);
  fillFrom(s);
  setStatus(null);
  show({ name, file: s.signal, spec: s.spec, options: s.options, result: s.result });
  marks();
}

async function chooseFile(file) {
  if (!file) return;
  const bytes = await file.arrayBuffer();
  request++;
  pending = null;
  $("run").disabled = false;
  if (sample) {
    for (const id of NUMBERS) $(id).value = "";
    $("contact").value = "0";
    $("column").value = "";
    $("envelope").checked = true;
    setMode("bearing");
  }
  sample = null;
  own = { name: file.name, bytes };
  waiting = true;
  document.querySelector(".result").classList.add("stale");
  startEngine();
  setStatus(null);
  render();
  marks();
  if ($("settings").getBoundingClientRect().top > innerHeight - 200) $("settings").scrollIntoView();
}

function marks() {
  for (const b of document.querySelectorAll("[data-sample]")) b.setAttribute("aria-pressed", b.dataset.sample === sample);
  $("drop").classList.toggle("chosen", !sample);
  $("own-sub").textContent = own ? own.name : t("ownSub");
  $("file-name").textContent = sample ? samples.find((s) => s.name === sample).signal : own.name;
}

// ---- results

function show(next) {
  shown = next;
  waiting = false;
  view = null;
  document.querySelector(".result").classList.remove("stale");
  render();
}

const peakRows = [];

function render() {
  if (!shown) return;
  const r = shown.result;
  const top = r.peaks[0];
  $("reading").textContent = waiting ? t("fill") : shown.name ? (TEXT[lang].readings?.[shown.name] ?? samples.find((s) => s.name === shown.name).reading)
    : top ? t("strongest", top.labels[0], num(top.hz), num(top.snr_db ?? Infinity, 3)) : t("nothing");
  $("k-spectrum").textContent = t(shown.options.includes("--envelope") ? "envelopeSpectrum" : "spectrum");
  $("caption").textContent = `${t("read", r.samples, num(r.fs, 6), num(r.samples / r.fs))} ${t("zoom")}`;

  const head = (...cells) => el("thead", {}, el("tr", {}, ...cells.map(([key, text]) => el("th", { textContent: t(key), className: text ? "text" : "" }))));
  peakRows.length = 0;
  const body = el("tbody");
  r.peaks.forEach((p, i) => {
    const row = el("tr", {}, el("td", { textContent: p.labels[0] }), el("td", { textContent: p.line_hz.toFixed(2) }),
      el("td", { textContent: p.hz.toFixed(2) }), el("td", { textContent: num(p.amplitude, 3) }),
      el("td", { textContent: p.snr_db === null ? "∞" : p.snr_db.toFixed(1) }),
      el("td", { textContent: p.labels.slice(1).join(", "), className: "text" }));
    row.onmouseenter = () => light(i);
    row.onmouseleave = () => light(null);
    peakRows.push(row);
    body.append(row);
  });
  $("peaks").replaceChildren(...(r.peaks.length ? [head(["line"], ["expected"], ["at"], ["amp"], ["snr"], ["also", true]), body] : []));

  $("all-title").textContent = t("all", r.lines.length);
  $("all").replaceChildren(head(["line"], ["expected"], ["at"], ["snr"], ["state", true]), el("tbody", {}, ...r.lines.map((x) =>
    el("tr", {}, el("td", { textContent: x.label }), el("td", { textContent: x.hz.toFixed(2) }),
      el("td", { textContent: x.found_hz === null ? "" : x.found_hz.toFixed(2) }), el("td", { textContent: x.snr_db === null ? "" : x.snr_db.toFixed(1) }),
      el("td", { textContent: t(x.found_hz === null ? "blind" : x.present ? "yes" : "no"), className: "text" })))));

  const quote = (w) => (/^[\w@%+=:,./-]+$/.test(w) ? w : `"${w}"`);
  $("command").textContent = ["mechfreq annotate machine.toml", quote(shown.file), ...shown.options.map(quote)].join(" ");
  draw();
}

// ---- plot

let light = () => {};

function ticks(lo, hi, count) {
  const raw = (hi - lo) / count;
  const base = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((k) => k * base).find((s) => s >= raw);
  const out = [];
  for (let k = Math.ceil(lo / step - 1e-9); k * step <= hi * (1 + 1e-9); k++) out.push(Number((k * step).toPrecision(12)));
  return out;
}

function draw() {
  const r = shown.result;
  const box = $("plot");
  const W = Math.max(280, box.clientWidth);
  const H = W < 520 ? 270 : 340;
  const m = { l: 54, r: 10, t: 46, b: 40 };
  const [x0, x1] = view ?? [0, r.fmax];
  const i0 = Math.max(0, Math.floor(x0 / r.step_hz));
  const i1 = Math.min(r.amplitude.length - 1, Math.ceil(x1 / r.step_hz));
  const part = r.amplitude.slice(i0, i1 + 1);
  const log = $("log").checked;
  const high = Math.max(...part, 1e-30);
  const positive = part.filter((a) => a > 0).sort((a, b) => a - b);
  const low = log ? (positive[Math.floor(positive.length / 100)] ?? high / 10) / 2 : 0;
  const f = log ? Math.log10 : (v) => v;
  const X = (hz) => m.l + ((hz - x0) / (x1 - x0)) * (W - m.l - m.r);
  const Y = (a) => H - m.b - ((f(Math.max(a, low)) - f(low)) / ((f(high) - f(low)) * 1.04)) * (H - m.t - m.b);
  const floor = H - m.b;
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${$("k-spectrum").textContent}. ${$("reading").textContent}` });

  const yTicks = log ? ticks(Math.ceil(f(low)), Math.floor(f(high)), 5).filter(Number.isInteger).map((e) => 10 ** e) : ticks(0, high * 1.04, 4);
  for (const v of yTicks) {
    root.append(svg("line", { class: "grid", x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }),
      svg("text", { x: m.l - 7, y: Y(v) + 4, "text-anchor": "end" }, num(v, 3)));
  }
  for (const v of ticks(x0, x1, W < 520 ? 4 : 8)) root.append(svg("text", { x: X(v), y: floor + 17, "text-anchor": "middle" }, num(v, 6)));
  root.append(svg("text", { x: W - m.r, y: H - 4, "text-anchor": "end" }, t("frequency")), svg("text", { x: 4, y: 14 }, t("amplitude")));

  const inside = (hz) => hz >= x0 && hz <= x1;
  for (const x of r.lines) if (!x.present && inside(x.hz)) root.append(svg("line", { class: "missed", x1: X(x.hz), x2: X(x.hz), y1: floor, y2: floor - 11 }));
  const peaks = r.peaks.map((p, i) => ({ ...p, i })).filter((p) => inside(p.hz));
  for (const p of peaks) root.append(svg("line", { class: "stem", x1: X(p.hz), x2: X(p.hz), y1: floor, y2: Y(p.amplitude) }));

  const perPixel = Math.max(1, Math.floor(part.length / (2 * W)));
  let path = "";
  for (let i = 0; i < part.length; i += perPixel) {
    let k = i;
    for (let j = i; j < Math.min(i + perPixel, part.length); j++) if (part[j] > part[k]) k = j;
    path += `${path ? "L" : "M"}${X((i0 + k) * r.step_hz).toFixed(1)} ${Y(part[k]).toFixed(1)}`;
  }
  const clip = svg("clipPath", { id: "inside" });
  clip.append(svg("rect", { x: m.l, y: 0, width: W - m.l - m.r, height: floor }));
  root.append(clip, svg("path", { class: "spectrum", d: path, "clip-path": "url(#inside)" }), svg("line", { class: "axis", x1: m.l, x2: W - m.r, y1: floor, y2: floor }));

  const dots = new Map();
  for (const p of peaks) {
    const dot = svg("circle", { class: "peak", cx: X(p.hz), cy: Y(p.amplitude), r: 5.5 });
    dots.set(p.i, dot);
    root.append(dot);
  }
  const taken = peaks.map((p) => ({ x: X(p.hz) - 6, y: Y(p.amplitude) - 6, w: 12, h: 12 }));
  for (const p of peaks) {
    const label = svg("text", { class: "label", "text-anchor": "middle" });
    label.append(...p.labels.slice(0, 3).map((l, k) => svg("tspan", { dy: k ? 15 : 0 }, l)));
    root.append(label);
    box.replaceChildren(root);
    const w = Math.max(...[...label.children].map((s) => s.getComputedTextLength())) + 6;
    const h = 15 * label.children.length + 1;
    const x = Math.min(Math.max(X(p.hz), m.l + w / 2), W - m.r - w / 2);
    const free = { x: x - w / 2, y: Y(p.amplitude) - 8 - h, w, h };
    const covered = taken.some((b) => free.x < b.x + b.w && b.x < free.x + w && free.y < b.y + b.h && b.y < free.y + h);
    if (free.y < 0 || covered) { label.remove(); continue; } // the table names every peak
    for (const line of label.children) line.setAttribute("x", x);
    label.setAttribute("y", free.y + 12);
    taken.push(free);
  }

  const cursor = svg("line", { class: "cursor", y1: m.t - 6, y2: floor, visibility: "hidden" });
  const brush = svg("rect", { class: "brush", y: m.t - 6, height: floor - m.t + 6, visibility: "hidden" });
  root.append(brush, cursor);
  const tip = el("div", { className: "tip", hidden: true });
  box.replaceChildren(root, tip);

  light = (i) => {
    dots.forEach((dot, k) => dot.classList.toggle("on", k === i));
    peakRows.forEach((row, k) => row.classList.toggle("on", k === i));
  };
  const pointer = (e) => {
    const rect = root.getBoundingClientRect();
    return Math.min(Math.max(((e.clientX - rect.left) * W) / rect.width, m.l), W - m.r);
  };
  const hzAt = (px) => x0 + ((px - m.l) / (W - m.l - m.r)) * (x1 - x0);
  let from = null;
  root.onpointerdown = (e) => { if (e.button === 0) { from = pointer(e); root.setPointerCapture(e.pointerId); } };
  root.onpointermove = (e) => {
    const px = pointer(e);
    const near = peaks.filter((p) => Math.abs(X(p.hz) - px) < 12).sort((a, b) => Math.abs(X(a.hz) - px) - Math.abs(X(b.hz) - px))[0];
    const i = Math.min(r.amplitude.length - 1, Math.round(hzAt(px) / r.step_hz));
    const hz = near ? near.hz : i * r.step_hz;
    cursor.setAttribute("x1", X(hz)); cursor.setAttribute("x2", X(hz)); cursor.setAttribute("visibility", "visible");
    tip.replaceChildren(el("b", { textContent: `${num(hz, 5)} Hz` }), el("span", { textContent: `${t("amplitude")} ${num(near ? near.amplitude : r.amplitude[i], 3)}` }),
      ...(near ? near.labels : []).map((l) => el("span", { textContent: l })));
    tip.hidden = false;
    const scale = root.getBoundingClientRect().width / W;
    tip.style.left = X(hz) > W / 2 ? "" : `${X(hz) * scale + 12}px`;
    tip.style.right = X(hz) > W / 2 ? `${(W - X(hz)) * scale + 12}px` : "";
    light(near ? near.i : null);
    if (from !== null) {
      brush.setAttribute("x", Math.min(from, px)); brush.setAttribute("width", Math.abs(px - from)); brush.setAttribute("visibility", "visible");
    }
  };
  root.onpointerup = (e) => {
    if (from === null) return;
    const [a, b] = [hzAt(Math.min(from, pointer(e))), hzAt(Math.max(from, pointer(e)))];
    const wide = Math.abs(pointer(e) - from) > 10 && b - a > 8 * r.step_hz;
    from = null;
    brush.setAttribute("visibility", "hidden");
    if (wide) { view = [a, b]; draw(); }
  };
  root.onpointercancel = () => { from = null; brush.setAttribute("visibility", "hidden"); };
  root.onpointerleave = () => { tip.hidden = true; cursor.setAttribute("visibility", "hidden"); light(null); };
  root.ondblclick = () => { view = null; draw(); };
  $("reset").hidden = !view;
}

// ---- language and wiring

function setLang(next) {
  lang = next;
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  for (const node of document.querySelectorAll("[data-t]")) node.textContent = t(node.dataset.t);
  for (const node of document.querySelectorAll("[data-hint]")) node.placeholder = t(node.dataset.hint);
  for (const node of document.querySelectorAll("[data-label]")) node.setAttribute("aria-label", t(node.dataset.label));
  $("lang").textContent = lang === "zh" ? "English" : "中文";
  setMode(mode);
  if (sample || own) marks();
  setStatus(status);
  render();
}

function save(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  el("a", { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function remembered() {
  const asked = new URLSearchParams(location.search).get("lang");
  if (asked in TEXT) return asked;
  try {
    const kept = localStorage.getItem("lang");
    if (kept in TEXT) return kept;
  } catch { /* storage is blocked */ }
  return navigator.language.startsWith("zh") ? "zh" : "en";
}

$("lang").onclick = () => {
  setLang(lang === "zh" ? "en" : "zh");
  try { localStorage.setItem("lang", lang); } catch { /* storage is blocked */ }
};
for (const b of document.querySelectorAll("[data-sample]")) b.onclick = () => chooseSample(b.dataset.sample);
for (const b of document.querySelectorAll("[data-mode]")) b.onclick = () => {
  if (b.dataset.mode === "toml" && mode === "bearing" && $("bearing").querySelector(":invalid") === null && $("rpm").value) $("toml").value = spec();
  setMode(b.dataset.mode);
};
$("file").onchange = (e) => { chooseFile(e.target.files[0]); e.target.value = ""; };
for (const type of ["dragover", "dragleave", "drop"]) {
  addEventListener(type, (e) => {
    e.preventDefault();
    $("drop").classList.toggle("over", type === "dragover");
    if (type === "drop") chooseFile(e.dataTransfer.files[0]);
  });
}
$("settings").onsubmit = (e) => { e.preventDefault(); analyse(); };
$("settings").addEventListener("input", startEngine, { once: true });
$("log").onchange = () => draw();
$("reset").onclick = () => { view = null; draw(); };
$("save-toml").onclick = () => save("machine.toml", shown.spec, "application/toml");
$("save-csv").onclick = () => save(`${shown.file.replace(/\.[^.]*$/, "")}_matches.csv`, shown.result.csv, "text/csv");
new ResizeObserver(() => shown && draw()).observe(document.querySelector("figure"));

lang = remembered();
const data = await (await fetch("samples.json")).json();
samples = data.samples;
$("version").textContent = data.version;
$("harmonics").placeholder = data.defaults.harmonics;
$("sidebands").placeholder = data.defaults.sidebands;
setLang(lang);
chooseSample(samples[0].name);
document.body.dataset.ready = "";
