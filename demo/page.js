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
    title: "这个振动峰是哪个零件的？",
    lead: "mechfreq 先算出机器里轴、皮带、齿轮和轴承各自的特征频率，再到振动记录里逐条查找。可以点下面的示例，也可以打开自己的文件。计算全部在这个浏览器标签页里完成，文件不会离开你的电脑。",
    source: "GitHub 源代码", recordings: "振动记录",
    s1: "外圈有裂纹的轴承", s1sub: "实测，6205 轴承",
    s2: "健康轴承", s2sub: "实测，同一试验台",
    s3: "输送机传动", s3sub: "仿真，皮带加两级齿轮",
    own: "用自己的数据", ownSub: "选择或拖入 CSV、TXT、LVM、MAT 文件",
    spectrum: "频谱", envelopeSpectrum: "包络谱", found: "找到的预期谱线", missed: "没找到的预期谱线",
    log: "对数坐标", reset: "显示全部", zoom: "在图上横向拖动可以放大。",
    frequency: "频率（Hz）", amplitude: "幅值",
    read: (n, fs, s) => `${n} 个采样点，采样率 ${fs} Hz，时长 ${s} s。`,
    line: "谱线", expected: "预期（Hz）", at: "实测（Hz）", amp: "幅值", snr: "高出噪声（dB）", also: "同一个峰也符合",
    all: (n) => `全部 ${n} 条预期谱线`, state: "结果", yes: "找到", no: "没找到", blind: "超出频谱范围",
    machine: "机器", oneBearing: "单个轴承", wholeMachine: "机器文件",
    balls: "滚动体个数", contact: "接触角（°）", ballD: "滚动体直径", pitchD: "节圆直径",
    rpm: "轴转速（rpm）", rpmToml: "参考轴转速（rpm，留空则用上面文本里的）",
    recording: "记录", fs: "采样率（Hz）", column: "列名", fromTime: "自动", onlyColumn: "只有一列时不填",
    analysis: "分析", envelope: "包络谱（查轴承故障用）", lo: "频带下限（Hz）", hi: "频带上限（Hz）",
    whole: "全频段", harmonics: "谐波阶数", sidebands: "边带阶数", fmax: "绘图上限（Hz）", auto: "自动",
    run: "开始分析", loading: "正在把 Python 载入本页，约 25 MB，只需一次……", running: "计算中……",
    engineFailed: "Python 载入失败。请检查能否访问 cdn.jsdelivr.net，然后刷新页面。",
    fill: "填好轴承尺寸和转速后点“开始分析”。.mat 文件或没有时间列的文件还要填采样率。",
    bandBoth: "频带上下限要么都填，要么都不填。",
    here: { "--fs": "在本页对应“采样率”一栏。", "--column": "在本页对应“列名”一栏。" },
    strongest: (l, hz, db) => `最强的预期谱线是 ${l}，在 ${hz} Hz，高出噪声 ${db} dB。先看它的各次谐波是否也在，再判断零件：有谱线不等于有故障。`,
    nothing: "没有哪条预期谱线高出噪声。请核对转速和尺寸，或换一个频带。",
    localTitle: "在自己的电脑上做同样的分析",
    localText: "按 GitHub 上 README 的说明用 pip 安装，把机器文件和振动记录放在一起，然后输入：",
    saveToml: "保存 machine.toml", saveCsv: "保存表格（CSV）",
    limits: "mechfreq 只报告有哪些谱线，不判断机器是否健康。在三个试验台的公开记录里，它在健康轴承上也找到过故障频率谱线。具体数字见 GitHub 上的验证报告。",
    credit: "两条实测记录各截取 2 秒，来自 N. D. Thuan 和 H. S. Hong 的 HUST 轴承数据集，",
    readings: {
      "outer-race": "五个等间距的峰正好落在 BPFO 和它的 2 到 5 倍上，问题在外圈。第三个峰同时符合 2xBPFI，所以要看整组谱线，不能只看一个峰。",
      healthy: "有谱线不等于有故障。这个健康轴承也有 BPFI 谱线，只是幅值约为裂纹轴承的二十分之一。",
      conveyor: "电机轴承的 1、2、3 倍 BPFO 明显突出，说明问题在它的外圈。",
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
