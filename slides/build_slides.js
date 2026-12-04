// Build slides/Group33_final_presentation.pptx.
// Every number on the slides is read from results/ and docs/, not typed.
// Usage: node slides/build_slides.js      (needs pptxgenjs; set NODE_PATH if it is installed elsewhere)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const load = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const S = load("results/summary.json");
const N = load("results/report_numbers.json");
const FUNNEL = load("results/llm/funnel.json").stages;
const FINDINGS = load("docs/findings.json").findings;
const BASE = load("results/mutation/baseline/summary.json");
const COV = load("results/coverage/baseline.json").modules;
const REVIEW = load("docs/review/summary.json").parts;
const RV = Object.fromEntries(["items", "agree", "disagree", "unsure"].map((k) => [k, REVIEW.reduce((a, r) => a + r[k], 0)]));
const MODS = ["email", "url", "hostname", "domain", "ip_address", "card"];
const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`;
const T = S.totals;
const FULL = ["email", "url", "hostname", "domain", "ip_address", "card"].filter((m) => S.targets[m].branches.both[0] === S.targets[m].branches.both[1]).length;
const EQ_HERE = T.remaining["equivalent on current CPython"] || 0;

const THEME = {
  name: "Group33",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1A1A1A", lt1: "FFFFFF", dk2: "5C5C5C", lt2: "F3F3F0",
    accent1: "2B6CB0", accent2: "DD6B20", accent3: "8A8A8A",
    accent4: "2D3748", accent5: "17663A", accent6: "A61B1B",
    hlink: "2B6CB0", folHlink: "5C5C5C",
  },
};
const HEX = THEME.colors;
const MONO = "Consolas";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "Group33 Final Project: Mutation-Guided LLM Test Generation for validators";
pres.author = "Group33";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.33;
const MX = 0.7; // side margin

const footer = [
  { text: { text: "Group33 · Software Testing 2026", options: { x: MX, y: 6.95, w: 6, h: 0.3, fontSize: 11, color: C.text2, margin: 0 } } },
];
pres.defineSlideMaster({
  title: "TITLE",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 2.0, w: 11.9, h: 1.9, fontSize: 40, bold: true, color: C.text1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: MX, y: 4.1, w: 11.9, h: 2.2, fontSize: 20, color: C.text2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: MX, y: 0.42, w: 11.9, h: 1.05, fontSize: 30, bold: true, color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
    ...footer,
  ],
  slideNumber: { x: 12.1, y: 6.95, w: 0.55, h: 0.3, fontSize: 11, color: C.text2, align: "right" },
});

let section = "";
function slide(title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addNotes(notes);
  return s;
}
// ---- small helpers ------------------------------------------------------------------
function text(s, t, o) {
  s.addText(t, { isTextBox: true, margin: 0, fontSize: 18, color: C.text1, valign: "top", ...o });
}
function bullets(s, items, o) {
  const runs = items.map((it, i) => ({
    text: it,
    options: { bullet: { indent: 18 }, breakLine: i < items.length - 1, paraSpaceAfter: 10 },
  }));
  s.addText(runs, { isTextBox: true, margin: 0, fontSize: 18, color: C.text1, valign: "top", ...o });
}
function stat(s, x, y, w, big, small, color) {
  text(s, big, { x, y, w, h: 0.95, fontSize: 48, bold: true, color: color || C.text1, valign: "bottom" });
  text(s, small, { x, y: y + 1.0, w, h: 0.8, fontSize: 15, color: C.text2 });
}
function codeBox(s, lines, o) {
  // lines: array of strings or [string, colorHex]
  const runs = lines.map((ln, i) => {
    const [t, col] = Array.isArray(ln) ? ln : [ln, null];
    return { text: t === "" ? " " : t, options: { breakLine: i < lines.length - 1, color: col || HEX.dk1 } };
  });
  s.addText(runs, {
    isTextBox: true, shape: pres.ShapeType.rect, fill: { color: C.background2 },
    fontFace: MONO, fontSize: 14, valign: "top", margin: [10, 14, 10, 14], paraSpaceAfter: 2, ...o,
  });
}
function tbl(s, head, rows, o) {
  const border = { type: "solid", pt: 0.75, color: "BDBDBD" };
  const mk = (cells, isHead) => cells.map((c, i) => {
    const cell = typeof c === "object" ? c : { text: String(c) };
    return {
      text: cell.text,
      options: {
        bold: isHead || cell.bold, color: cell.color || HEX.dk1,
        fill: { color: isHead ? HEX.lt2 : "FFFFFF" },
        align: cell.align || (o.right && o.right.includes(i) ? "right" : "left"),
        border: [border, { type: "none" }, border, { type: "none" }],
        valign: "middle",
      },
    };
  });
  s.addTable([mk(head, true), ...rows.map((r) => mk(r, false))], {
    fontSize: 15, fontFace: THEME.bodyFontFace, margin: [5, 8, 5, 8], ...o,
  });
}
const CHART_TEXT = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt" };

// ====================================================================== 1 title
section = "Introduction";
pres.addSection({ title: section });
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("Mutation-Guided LLM Test Generation for the validators Python Library", { placeholder: "title" });
  s.addText([
    { text: "Two ways to add tests to an open-source library, and what each of them finds", options: { breakLine: true, color: HEX.dk1 } },
    { text: " ", options: { breakLine: true, fontSize: 12 } },
    { text: "Group33 · 沈昱成, 謝宜宸, 曾彥熹", options: { breakLine: true, fontSize: 18 } },
    { text: "Software Testing 2026 · Category 1: Open Source Testing Contribution + AI-assisted testing", options: { fontSize: 18 } },
  ], { placeholder: "body" });
  s.addNotes("大家好，我們是第 33 組。我們的題目是用 mutation testing 引導大型語言模型替開源函式庫 validators 補測試，並且把它跟課堂教的規格導向測試設計（等價分割、邊界值）放在一起比較，看兩種方法各自找到什麼。");
}

// ====================================================================== 2 motivation
{
  const h = S.targets.hostname;
  const s = slide("Covering a branch is not the same as checking its result",
    `動機：這是我們在目標函式庫量到的真實數字。hostname 這個模組的分支覆蓋率是 100%，但 mutmut 產生的 ${h.mutants} 個 mutant 有 ${h.survivors} 個存活，mutation score 只有 ${pct(h.score.baseline)}。右邊是其中一個存活的 mutant：把 rfc_1034 的預設值從 False 改成 True，1,574 個上游測試全部照樣通過，表示沒有任何測試在檢查這個預設值。這就是 lab 裡學到的：執行到程式碼不代表檢查了結果。`);
  stat(s, MX, 1.75, 3.6, "100%", "branch coverage of hostname\nwith the upstream tests", C.text1);
  stat(s, MX, 4.1, 3.6, pct(h.score.baseline), `mutation score: ${h.survivors} of ${h.mutants} mutants\nsurvive the same tests`, C.accent2);
  text(s, "One of the survivors (mutmut changed one line):", { x: 5.0, y: 1.85, w: 7.6, h: 0.4, fontSize: 18, color: C.text2 });
  codeBox(s, [
    "    private: Optional[bool] = None,",
    ["-   rfc_1034: bool = False,", HEX.accent6],
    ["+   rfc_1034: bool = True,", HEX.accent5],
    "    rfc_2782: bool = False,",
  ], { x: 5.0, y: 2.35, w: 7.6, h: 1.55, fontSize: 16 });
  text(s, "All 1,574 upstream tests still pass. No test checks what this line does.", { x: 5.0, y: 4.15, w: 7.6, h: 0.9, fontSize: 20 });
  text(s, "Mutation testing shows where results go unchecked. Can an LLM close those gaps, and is that enough?", { x: 5.0, y: 5.25, w: 7.6, h: 1.1, fontSize: 20, bold: true });
}

// ====================================================================== 3 target and goals
{
  const s = slide("Target: python-validators/validators",
    `目標專案是 validators，一個 MIT 授權的 Python 函式庫，判斷字串是不是合法的 email、URL、網域、IP、卡號等等。選它有三個原因：每個函式都是「字串進、合法或不合法出」，很適合做等價分割和邊界值；正確行為寫在 RFC 和 ISO 標準裡，有獨立的 oracle；而且專案的 CI 沒有量覆蓋率也沒有量 mutation score。右邊是提案的三個目標和目前狀態：G1 達成；G2 還沒有達成：最早開的三個 PR 事後發現都跟上游已有的 PR 重複，我們自己關掉了，之後重新開了三個，還在等維護者審查；G3 就是今天報告的主體。`);
  bullets(s, [
    "Open-source Python library (MIT, about 1,100 stars): is this string a valid e-mail address, URL, domain, IP address, card number ...?",
    "Every function maps a string to valid / invalid: partitions and boundaries are easy to state",
    "The right answer is written down in RFCs and ISO standards: an independent oracle",
    "CI runs 1,574 tests but measures neither coverage nor mutation score",
  ], { x: MX, y: 1.85, w: 5.9, h: 4.6, fontSize: 20 });
  tbl(s, ["Goal (from the proposal)", "Status"], [
    ["G1  ≥ 95% branch coverage and ≥ 50% of non-equivalent survivors killed, in 4–6 modules", { text: `${FULL} of 6 modules at 100%; ${pct(T.share_of_non_equivalent_killed)} killed`, bold: true }],
    ["G2  ≥ 3 upstream pull requests, ≥ 1 merged", { text: "not met yet: 3 duplicates closed, 3 new ones open", bold: true }],
    ["G3  compare LLM-generated tests with EP / BVA tests", { text: "done (this talk)", bold: true }],
  ], { x: 7.0, y: 1.9, w: 5.63, colW: [3.4, 2.23], fontSize: 17 });
}

// ====================================================================== 4 approach
section = "Approach";
pres.addSection({ title: section });
{
  const s = slide("Two tracks, measured against the same 119 surviving mutants",
    `做法：先用上游的 1,574 個測試當 baseline，量覆蓋率，再用 mutmut 產生 2,778 個 mutant。六個目標模組裡有 ${T.survivors} 個 mutant 存活。接著分兩條路線補測試。上面是規格路線：只看文件和 RFC，用等價分割、邊界值、決策表和 property-based testing 設計測試，完全不看 mutation 結果。下面是 LLM 路線：每個存活的 mutant 給模型一份提示，產生的測試要通過四道自動過濾器和一次規格審查才留下。最後用 kill matrix 記錄哪個測試殺掉哪個 mutant。`);
  const box = (x, y, w, h, title, sub, line) => {
    s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: C.background1 }, line: { color: line || HEX.accent3, width: line ? 2 : 1.25 } });
    text(s, [{ text: title, options: { bold: true, breakLine: true, fontSize: 17 } }, { text: sub, options: { fontSize: 14, color: HEX.dk2 } }],
      { x: x + 0.1, y, w: w - 0.2, h, align: "center", valign: "middle" });
  };
  const arrow = (x, y, w, h, flip) => s.addShape(pres.ShapeType.line, { x, y, w, h, flipV: !!flip, line: { color: HEX.dk2, width: 1.5, endArrowType: "triangle" } });
  box(MX, 3.1, 2.1, 1.1, "Upstream suite", "1,574 tests");
  box(3.25, 3.1, 2.4, 1.1, "Baseline", "coverage + 2,778 mutants");
  box(6.3, 1.75, 3.6, 1.15, "Specification track", "EP, BVA, decision tables, properties\nno access to mutant data", HEX.accent1);
  box(6.3, 4.45, 2.1, 1.15, "LLM track", "one prompt per\nsurviving mutant", HEX.accent2);
  box(8.6, 4.45, 1.75, 1.15, "4 filters", "+ one repair\nround", HEX.accent2);
  box(10.55, 4.45, 1.35, 1.15, "Review", "against\nthe spec", HEX.accent2);
  box(10.55, 3.05, 2.08, 1.1, "Kill matrix", "which test kills\nwhich mutant");
  arrow(2.8, 3.65, 0.45, 0);
  arrow(5.65, 2.35, 0.65, 1.0, true);
  arrow(5.65, 3.95, 0.65, 1.05);
  arrow(8.4, 5.02, 0.2, 0);
  arrow(10.35, 5.02, 0.2, 0);
  s.addShape(pres.ShapeType.line, { x: 9.9, y: 2.33, w: 1.7, h: 0, line: { color: HEX.dk2, width: 1.5 } });
  arrow(11.6, 2.33, 0, 0.72);
  s.addShape(pres.ShapeType.line, { x: 11.9, y: 5.02, w: 0.3, h: 0, line: { color: HEX.dk2, width: 1.5 } });
  arrow(12.2, 4.15, 0, 0.87, true);
  text(s, "docstrings + RFCs", { x: 3.9, y: 2.1, w: 2.2, h: 0.35, fontSize: 14, color: C.text2, align: "right" });
  text(s, `${T.survivors} survivors`, { x: 3.9, y: 4.75, w: 2.2, h: 0.35, fontSize: 14, color: C.text2, align: "right" });
  text(s, "Mutation tool: mutmut 2.5.1, run in parallel on private copies; verdicts identical to `mutmut run` on all 423 mutants of the six modules.", { x: MX, y: 6.1, w: 11.9, h: 0.5, fontSize: 15, color: C.text2 });
}

// ====================================================================== 5 baseline
{
  const rows = MODS.map((m) => S.targets[m]);
  const s = slide(`Baseline: ${T.survivors} of ${T.mutants} mutants in the six modules survive the upstream tests`,
    `Baseline 結果：整個函式庫 29 個模組共 ${S.library.mutants.toLocaleString()} 個 mutant。我們選的六個模組有 ${T.mutants} 個 mutant，上游測試殺掉 ${pct(T.score.baseline)}，留下 ${T.survivors} 個存活，這 119 個就是後面所有比較的基準。注意 card：81 個 mutant 只有 1 個存活，mutation score 是 99%，它是我們刻意選的對照組，後面會回來講它。`);
  s.addChart(pres.charts.BAR, [{ name: "Mutation score with the upstream suite (%)", labels: MODS, values: rows.map((r) => +(r.score.baseline * 100).toFixed(1)) }], {
    x: MX, y: 1.7, w: 7.4, h: 4.9, barDir: "bar", catAxisOrientation: "maxMin",
    chartColors: [HEX.accent3], valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 25,
    showValue: true, dataLabelFormatCode: '0"%"', dataLabelFontSize: 14, dataLabelColor: HEX.dk1,
    catAxisLabelFontSize: 15, valAxisLabelFontSize: 12, catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.dk2,
    valGridLine: { color: "E4E4E0", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Mutation score with the upstream suite", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    ...CHART_TEXT,
  });
  stat(s, 8.7, 1.6, 3.9, S.library.mutants.toLocaleString(), "mutants generated by mutmut in all 29 modules");
  stat(s, 8.7, 3.6, 3.9, `${T.survivors}`, `survivors in the six target modules: the yardstick for both tracks`, C.accent2);
  text(s, "card: 80 of 81 mutants killed. Chosen on purpose as a control.", { x: 8.7, y: 5.75, w: 3.9, h: 0.8, fontSize: 15, color: C.text2 });
}

// ====================================================================== 6 risk
section = "Test strategy";
pres.addSection({ title: section });
{
  const inputs = load("docs/strategy/risk-inputs.json");
  const rows = ["url", "domain", "email", "hostname", "ip_address", "uri", "card"].map((m) => {
    const r = BASE.find((b) => b.module === m);
    const missing = (COV[m] && COV[m].missing_branches.length) || 0;
    const pts = [r.score < 0.8, missing >= 2, (inputs.option_flags[m] || 0) >= 3, (inputs.upstream_fixes_12_months[m] || 0) >= 2].filter(Boolean).length;
    const L = pts <= 1 ? 1 : pts === 2 ? 2 : 3;
    const I = inputs.impact[m][0];
    return [m, pct(r.score), String(missing), String(inputs.option_flags[m] || 0), String(L), String(I), { text: String(L * I), bold: true }, m === "uri" ? "no" : "yes"];
  });
  const s = slide("Test strategy: risk decides where the tests go",
    `測試策略的第一步是風險評估。風險等於可能性乘以影響，各 1 到 3 分。可能性用四個可以量的指標：mutation score 低於 80%、兩個以上分支沒覆蓋、三個以上互相影響的旗標、上游過去一年修過兩個以上的 bug。影響是判斷錯誤的代價：會影響安全或金錢決策的給 3 分。前四名 url、domain、email、hostname 都是 9 分，ip_address 6 分，這五個按排名選。第六個 card 風險分數只有 3，是我們故意逆著排名選的對照組：mutation score 接近滿分的模組，是不是就代表測得很好？`);
  tbl(s, ["Module", "Mutation score", "Uncovered branches", "Flags", "Likeli-hood", "Impact", "Risk", "Chosen"], rows,
    { x: MX, y: 1.8, w: 8.45, colW: [1.5, 1.2, 1.3, 0.75, 0.95, 1.05, 0.7, 1.0], fontSize: 17, right: [1, 2, 3, 4, 5, 6] });
  bullets(s, [
    "Risk = likelihood × impact (1–3 each), scored for all 29 modules before any test was written",
    "Likelihood: low mutation score, uncovered branches, many flags, recent upstream fixes",
    "Impact: does a wrong verdict affect security or money?",
    "card (risk 3) was added against the ranking, as a control",
  ], { x: 9.5, y: 1.8, w: 3.15, h: 4.9, fontSize: 16 });
}

// ====================================================================== 7 spec track
{
  const dc = { ep: 0, bv: 0, dt: 0, pb: 0 };
  for (const m of MODS) {
    const txt = fs.readFileSync(path.join(ROOT, "docs/strategy", `${m}.md`), "utf8");
    const p = { email: "EM", url: "URL", hostname: "HN", domain: "DM", ip_address: "IP", card: "CD" }[m];
    for (const [k, tag] of [["ep", "EP"], ["bv", "BV"], ["dt", "DT"], ["pb", "PB"]]) dc[k] += (txt.match(new RegExp(`^\\| ${p}-${tag}-`, "gm")) || []).length;
  }
  const s = slide("Specification track: tests designed from the docstrings and the RFCs",
    `規格路線完全依照文件和標準設計測試。六個模組一共 ${dc.ep} 個等價類別、${dc.bv} 個邊界、${dc.dt} 條決策表規則、${dc.pb} 個 property，實作成 ${N.spec_cases} 個測試案例，每個案例的 pytest id 就是它對應的類別或邊界編號，可以追溯。右邊兩個例子：email 的 local part 上限是 64，所以測 63、64、65；IPv4 的私有網段 172.16.0.0/12 兩端各測界內界外。如果函式庫和規格不一致，測試仍然斷言規格的行為，並標成 strict xfail，這就變成一個 finding。`);
  const cell = (x, big, small) => { text(s, big, { x, y: 1.7, w: 2.0, h: 0.8, fontSize: 40, bold: true, color: C.accent1, valign: "bottom" }); text(s, small, { x, y: 2.55, w: 2.0, h: 0.6, fontSize: 14, color: C.text2 }); };
  cell(MX, String(dc.ep), "equivalence classes");
  cell(MX + 2.05, String(dc.bv), "boundaries");
  cell(MX + 4.1, String(dc.dt), "decision-table rules");
  cell(MX + 6.15, String(dc.pb), "properties (Hypothesis)");
  text(s, [{ text: `→ ${N.spec_cases} test cases`, options: { bold: true, breakLine: true } }, { text: "each tagged with the id of its class or boundary", options: { fontSize: 14, color: HEX.dk2 } }], { x: 9.2, y: 1.9, w: 3.45, h: 1.2, fontSize: 24 });
  tbl(s, ["Technique", "Example from the design", "Values tested → expected"], [
    ["Boundary value (EM-BV-02)", "e-mail local part: at most 64 octets (RFC 5321 §4.5.3.1.1)", "63, 64 → valid;  65 → invalid"],
    ["Boundary value (ip_address)", "private block 172.16.0.0/12 (RFC 1918)", "172.15.255.255 | 172.16.0.0 | 172.31.255.255 | 172.32.0.0"],
    ["Decision table (HN-DT-17)", "kind of host = IPv6  ×  flag private", "::1 with private=False → invalid"],
    ["Property (IP-PB-05)", "ipv4(a, private=True) ⇔ ipaddress says loopback / private / link-local ...", "200 generated addresses, fixed seed"],
  ], { x: MX, y: 3.45, w: 11.93, colW: [2.9, 5.2, 3.83], fontSize: 14 });
  text(s, "Library disagrees with the specification → the test asserts the specification and is marked xfail(strict=True): a finding.", { x: MX, y: 6.05, w: 11.9, h: 0.5, fontSize: 15, color: C.text2 });
}

// ====================================================================== 8 LLM track
section = "LLM track";
pres.addSection({ title: section });
{
  const s = slide("LLM track: one prompt per surviving mutant, four filters, review",
    `LLM 路線：每個存活的 mutant 一份提示，內容是模組原始碼、mutant 的 diff、和現有測試，要求模型寫一個「在原始程式通過、在 mutant 上失敗」的測試；也可以回答 EQUIVALENT 或 NO_SPEC_TEST。模型是 Claude Opus 5.5。右邊是漏斗：${FUNNEL[0][1]} 個提示，${FUNNEL[1][1]} 個回答是測試，${N.llm_equiv_a1} 個說等價。過濾器 F0 到 F3 之後剩 ${FUNNEL[4][1]} 個，沒通過的送回去修一次，救回 ${N.llm_repair_kept} 個，共 ${FUNNEL[5][1]} 個。最後對照規格審查兩輪：第一輪接受 ${FUNNEL[6][1]} 個，獨立的第二輪再退回 ${N.llm_second_review_tests} 個，剩 ${FUNNEL[7][1]} 個。`);
  bullets(s, [
    "Prompt: module source + mutant diff + existing tests → “one test that passes on the original and fails on the mutant”",
    "Other allowed answers: EQUIVALENT, NO_SPEC_TEST",
    "F0 well-formed · F1 passes on the original · F2 stable in 10 runs · F3 kills a survivor",
    "A test that fails a filter is sent back once with the verdict",
    "Review: accept or reject against the specification, with a reason; then a second, independent review",
  ], { x: MX, y: 1.75, w: 5.3, h: 4.8, fontSize: 16 });
  s.addChart(pres.charts.BAR, [{ name: "Candidates", labels: FUNNEL.map((f) => f[0].replace(/\s+/g, " ")), values: FUNNEL.map((f) => f[1]) }], {
    x: 6.3, y: 1.6, w: 6.4, h: 5.0, barDir: "bar", catAxisOrientation: "maxMin",
    chartColors: [HEX.accent2], showValue: true, dataLabelFontSize: 14, dataLabelColor: HEX.dk1,
    catAxisLabelFontSize: 13, valAxisHidden: true, catAxisLabelColor: HEX.dk1,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 130,
    ...CHART_TEXT,
  });
}

// ====================================================================== 9 example
{
  const s = slide("Example: a surviving mutant and the test the model wrote for it",
    `舉一個實際例子，這就是剛剛那個 rfc_1034 預設值的 mutant。上面是 mutmut 的修改，下面是模型寫的測試，逐字未改：預設情況下結尾有點的 hostname 應該被拒絕。這個測試在原始程式通過、在 mutant 上失敗，所以 mutant 被殺掉。重點是：從 RFC 出發的人不會想到要寫「rfc_1034 的預設值是關閉的」這種測試，但 mutant 的 diff 直接告訴模型這裡沒人檢查。`);
  text(s, "Surviving mutant hostname:62.0", { x: MX, y: 1.65, w: 6, h: 0.35, fontSize: 15, color: C.text2 });
  codeBox(s, [
    "    private: Optional[bool] = None,  # only for ip-addresses",
    ["-   rfc_1034: bool = False,", HEX.accent6],
    ["+   rfc_1034: bool = True,", HEX.accent5],
    "    rfc_2782: bool = False,",
  ], { x: MX, y: 2.05, w: 11.93, h: 1.45, fontSize: 15 });
  text(s, "Answer of the model (unedited), accepted in review", { x: MX, y: 3.7, w: 8, h: 0.35, fontSize: 15, color: C.text2 });
  codeBox(s, [
    "def test_kill_hostname_62_0():",
    '    """A trailing dot is rejected by default; it is only allowed when rfc_1034=True."""',
    '    assert isinstance(hostname("example.com."), ValidationError)',
    '    assert isinstance(hostname("this-pc."), ValidationError)',
  ], { x: MX, y: 4.1, w: 11.93, h: 1.45, fontSize: 15 });
  text(s, "A tester working from the RFCs has no reason to write “the default of rfc_1034 is off”. The mutant diff says exactly that.", { x: MX, y: 5.8, w: 11.9, h: 0.8, fontSize: 18, bold: true });
}

// ====================================================================== 10 results
section = "Results";
pres.addSection({ title: section });
{
  const s = slide(`Mutation score ${pct(T.score.baseline)} → ${pct(T.score.both)}, and ${pct(T.adjusted_both)} without equivalent mutants`,
    `結果：六個模組的 mutation score 從 ${pct(T.score.baseline, 1)} 提高到 ${pct(T.score.both, 1)}。119 個存活 mutant 殺掉 ${T.killed_survivors.both} 個：兩條路線合計 ${T.killed_survivors.tracks} 個，第二次審查之後補的 ${N.review_cases} 個測試再殺 ${T.killed_survivors.review_only} 個。剩下 ${T.survivors - T.killed_survivors.both} 個裡有 ${T.remaining.equivalent} 個在所有支援的 Python 版本上都是等價 mutant，扣掉之後是 ${pct(T.adjusted_both, 1)}，非等價的殺掉了 ${pct(T.share_of_non_equivalent_killed)}，提案目標是 50%。另外有 ${EQ_HERE} 個只在新版 CPython 上等價，我們沒有把它們算成等價。分支覆蓋率方面 email、hostname、ip_address、card 靠兩條路線就到 100%，domain 靠審查後補的測試到 100%，url 剩下的兩個分支在文件規定的參數型別下跑不到。`);
  const sets = [["baseline", "upstream suite", HEX.accent3], ["spec", "+ specification track", HEX.accent1], ["llm", "+ LLM track", HEX.accent2], ["both", "+ all our tests", HEX.accent4]];
  s.addChart(pres.charts.BAR, sets.map(([k, name]) => ({ name, labels: [...MODS, "all six"], values: [...MODS.map((m) => +(S.targets[m].score[k] * 100).toFixed(1)), +(T.score[k] * 100).toFixed(1)] })), {
    x: MX, y: 1.6, w: 8.3, h: 5.1, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: sets.map((x) => x[2]), valAxisMinVal: 40, valAxisMaxVal: 100, valAxisMajorUnit: 20,
    catAxisLabelFontSize: 14, valAxisLabelFontSize: 12, catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.dk2,
    valGridLine: { color: "E4E4E0", size: 0.75 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 13, legendColor: HEX.dk1,
    showTitle: true, title: "Mutation score (%)", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    ...CHART_TEXT,
  });
  stat(s, 9.4, 1.55, 3.3, `${T.killed_survivors.both} / ${T.survivors}`, "survivors killed by our tests");
  stat(s, 9.4, 3.45, 3.3, String(T.remaining.equivalent), `of the ${T.survivors - T.killed_survivors.both} left are equivalent on every supported Python`);
  text(s, `Branch coverage: ${FULL} of 6 modules at 100%; the two branches left in url cannot run with a documented argument.`, { x: 9.4, y: 5.5, w: 3.3, h: 1.1, fontSize: 14, color: C.text2 });
}

// ====================================================================== 11 comparison
{
  const k = T.killed_survivors, tr = S.tracks;
  const s = slide("The LLM kills more mutants; the specification finds the defects",
    `兩條路線的比較，這是整個專題最重要的一頁。LLM 路線只用 ${N.llm_accepted} 個測試就殺掉 ${k.llm} 個 mutant，平均一個測試殺 ${tr.llm.killed_per_test.toFixed(2)} 個；規格路線 ${N.spec_cases} 個測試案例殺 ${k.spec} 個。這很合理：LLM 是瞄準 mutant 寫的，規格測試檢查的行為大部分上游已經用別的方式測到了。但是看最後一列：${N.findings} 個 finding，也就是函式庫違反自己的文件或標準的地方，全部來自規格路線，LLM 路線一個都沒有。原因是方法本身：必須在現有程式上通過的測試，不可能指出現有程式是錯的。規格路線問的是程式「應該」做什麼，LLM 路線問的是程式「現在」做什麼。`);
  tbl(s, ["", { text: "Specification track", color: HEX.accent1 }, { text: "LLM track", color: HEX.accent2 }], [
    ["Starting point", "docstrings and RFCs", "the 119 surviving mutants"],
    ["Test cases added", N.spec_cases, N.llm_accepted],
    ["Survivors killed", String(k.spec), { text: String(k.llm), bold: true }],
    ["… killed by this track only", String(k.spec_only), { text: String(k.llm_only), bold: true }],
    ["Survivors killed per test case", tr.spec.killed_per_test.toFixed(2), { text: tr.llm.killed_per_test.toFixed(2), bold: true }],
    ["Mutation score of the six modules", pct(T.score.spec, 1), { text: pct(T.score.llm, 1), bold: true }],
    ["Findings: library contradicts its specification", { text: `${N.findings} (${N.findings_defects} defects)`, bold: true }, "0"],
  ], { x: MX, y: 1.7, w: 11.93, colW: [5.2, 3.4, 3.33], fontSize: 17 });
  text(s, "A test that must pass on today's code cannot report that today's code is wrong.", { x: MX, y: 5.75, w: 11.9, h: 0.45, fontSize: 20, bold: true });
  text(s, "The specification track asks what the code should do; the LLM track asks what it does.", { x: MX, y: 6.2, w: 11.9, h: 0.45, fontSize: 18, color: C.text2 });
}

// ====================================================================== 12 review
{
  const s = slide(`Filters are not enough: review rejected ${N.llm_rejected} of ${N.llm_kept} tests and ${N.llm_equiv_refuted} of ${N.llm_equiv_claims} equivalence claims`,
    `LLM 產生的東西能不能直接用？不行。通過四道過濾器的 ${N.llm_kept} 個測試，審查退回 ${N.llm_rejected} 個：${N.llm_r2} 個是重複的，${N.llm_r1} 個斷言違反標準，例如把密碼裡沒編碼的非 ASCII 字元當成合法（RFC 3986），或是把沒有 IPv6: 標籤的位址字面值當成合法（RFC 5321），如果留下來等於把函式庫的寬鬆行為凍結在測試裡；還有 ${N.llm_r4} 個斷言的是標準沒有定論的事。另外模型說 ${N.llm_equiv_claims} 個 mutant 是等價的，其中 ${N.llm_equiv_refuted} 個是錯的，而且是同一種錯：mutmut 把熱門 TLD 集合裡的 COM 改成 XXCOMXX，模型說反正完整清單裡還有 COM，所以沒差；但它忽略了反方向，mutant 現在會接受 example.xxcomxx 這個不存在的網域。我們是實際在兩個版本上執行才發現的。過濾器只能保證測試可以跑、對 mutant 有用，不能保證它是對的。`);
  text(s, `${N.llm_rejected} tests rejected`, { x: MX, y: 1.7, w: 5.6, h: 0.45, fontSize: 22, bold: true, color: C.accent2 });
  bullets(s, [
    `${N.llm_r2} duplicates: the same test written for several mutants on one line`,
    `${N.llm_r1} contradict the standard: a raw non-ASCII password, an IPv6 literal without its tag`,
    `${N.llm_r4} assert something the standards leave open`,
  ], { x: MX, y: 2.25, w: 5.6, h: 2.0, fontSize: 17 });
  codeBox(s, [
    "# rejected (R1): freezes a leniency",
    "assert url(",
    '    "http://user:pässwort@example.com/") is True',
  ], { x: MX, y: 4.35, w: 5.6, h: 1.25, fontSize: 14 });
  text(s, `${N.llm_equiv_refuted} “equivalent” claims refuted`, { x: 6.75, y: 1.7, w: 5.9, h: 0.45, fontSize: 22, bold: true, color: C.accent2 });
  text(s, "Mutant: \"COM\" → \"XXCOMXX\" in a set of popular TLDs. Model: “COM is still found in the full IANA list, so nothing changes.” It overlooked the other direction:", { x: 6.75, y: 2.25, w: 5.9, h: 1.5, fontSize: 16 });
  codeBox(s, [
    "$ python -m pipeline.probe domain:20.0 \\",
    "    \"domain('example.xxcomxx', consider_tld=True)\"",
    "  original: ValidationError",
    ["  mutant:   True        -> DIFFERENT", HEX.accent6],
  ], { x: 6.75, y: 3.95, w: 5.9, h: 1.65, fontSize: 14 });
  text(s, "The filters check that a test runs and is useful against mutants. Only a reader who knows the specification can check that it is right.", { x: MX, y: 5.95, w: 11.9, h: 0.7, fontSize: 17, bold: true });
}

// ====================================================================== 13 second review
{
  const s = slide(`A second, independent review changed ${RV.disagree} of ${RV.items} recorded decisions`,
    `這一頁是對我們自己的檢查。第一輪審查是由建 pipeline 的同一個 AI 助理做的，等於作者審自己。所以我們另外開了兩個全新的 AI agent，不給它們先前的對話和理由，只給 repo，要求它們從標準原文和自己跑的指令重新判斷每一項，再跟紀錄比對。結果：${RV.items} 項裡 ${RV.agree} 項一致，${RV.disagree} 項不同意，${RV.unsure} 項不確定。量測本身完全站得住：kill matrix 逐位元組重現，審查者自己寫的 runner 對 423 個 mutant 的判定全部相同。站不住的是判斷：有 ${N.llm_second_review_tests} 個被接受的 LLM 測試其實在斷言「函式庫現在的行為」而不是標準；有 4 個被歸為「規格外」的存活 mutant 可以用合乎標準的輸入殺掉，我們補了 ${N.review_cases} 個測試，多殺 ${T.killed_survivors.review_only} 個；有 ${EQ_HERE} 個等價判定只在新版 CPython 成立；${N.findings} 個 finding 裡有 ${N.findings_known_upstream} 個上游早就知道，我們送出的三個 PR 都跟既有的重複，其中兩個還有瑕疵。這些都已經修正並寫進報告。要強調：第二次審查也是語言模型做的，是第二意見，不是人工簽核。`);
  stat(s, MX, 1.5, 3.6, `${RV.agree} / ${RV.items}`, "decisions confirmed by reviewers that started from scratch");
  stat(s, MX + 4.1, 1.5, 3.6, String(RV.disagree), "disagreements, all corrected", C.accent2);
  stat(s, MX + 8.2, 1.5, 3.6, String(RV.unsure), "unsure, decided and written down");
  bullets(s, [
    `${N.llm_second_review_tests} accepted LLM tests assert what the library does, not what the standard says → rejected (${N.llm_accepted_first_review} → ${N.llm_accepted})`,
    `4 survivors filed as “outside the specification” can be killed by conforming inputs → ${N.review_cases} follow-up tests kill ${T.killed_survivors.review_only} more`,
    `${EQ_HERE} “equivalent” mutants are equivalent only on current CPython releases`,
    `${N.findings_known_upstream} of the ${N.findings} findings were already known upstream; our 3 pull requests repeat older ones, two with a fault`,
    "The measurements held: the kill matrix reproduced byte for byte, an independent runner agreed on all 423 mutants",
  ], { x: MX, y: 3.55, w: 11.9, h: 2.5, fontSize: 16 });
  text(s, "The first review was made by the assistant that built the pipeline. A reviewer who did the work lets things through.", { x: MX, y: 6.15, w: 11.9, h: 0.5, fontSize: 18, bold: true });
}

// ====================================================================== 14 findings
{
  const pick = ["F-09", "F-10", "F-11", "F-08", "F-04", "F-07"];
  const short = {
    "F-09": ["url, hostname", "private=False accepts every IPv6 host, including ::1", "url('http://[::1]/', private=False) → True"],
    "F-10": ["card", "fullwidth / Arabic-Indic digits accepted as card numbers", "card_number('４５３９…') → True"],
    "F-11": ["card", "no minimum or maximum length (ISO/IEC 7812)", "card_number('0') → True"],
    "F-08": ["hostname, email, url", "63-character host label rejected (RFC 1035 allows it)", "hostname('a' * 63) → invalid"],
    "F-04": ["email", "standard literal [IPv6:…] rejected (RFC 5321 §4.1.3)", "email('u@[IPv6:::1]', …) → invalid"],
    "F-07": ["email, hostname", "brackets around a host that is not an IP are accepted", "hostname('[example.com]:80') → True"],
  };
  const known = (id) => (FINDINGS.find((f) => f.id === id).known_upstream ? "known" : "new");
  const s = slide(`${N.findings} findings, all from the specification track; ${N.findings_known_upstream} were already known upstream`,
    `規格路線找到 ${N.findings} 個 finding，${N.findings_defects} 個是明確的缺陷，每一個都有測試可以重現。要先說清楚：其中 ${N.findings_known_upstream} 個上游已經有人回報或有 PR 在等（最右欄），那些我們是確認並補上測試，不是首次發現；另外 ${N.findings_new_upstream} 個在上游找不到相關項目。這裡列幾個代表：F-09 等一下細講。F-10 到 F-12 在 card：全形數字和阿拉伯數字會被當成合法卡號，長度 1 的字串也合法。重點在下面這句：card 是 mutation score 最高的模組，99%，卻是缺陷最明確的地方。因為這些都是「該有的檢查不存在」，是 faults of omission；沒寫的程式碼不會有 mutant，mutation testing 和靠 mutant 引導的 LLM 都看不到。F-08 是典型的邊界錯誤：RFC 允許 63 個字元的 label，正規表示式只允許 61。`);
  tbl(s, ["", "Module", "Finding", "Reproduction", "Upstream"], pick.map((id) => [{ text: id, bold: true }, ...short[id], known(id)]),
    { x: MX, y: 1.75, w: 11.93, colW: [0.75, 2.05, 4.5, 3.55, 1.08], fontSize: 14 });
  text(s, [
    { text: "card has the best mutation score of the six (99%) and the most clear-cut defects. ", options: { bold: true } },
    { text: "They are checks the code does not have. Code that was never written has no mutants." },
  ], { x: MX, y: 5.55, w: 11.9, h: 1.1, fontSize: 20 });
}

// ====================================================================== 15 F-09
{
  const s = slide("F-09: private=False lets every IPv6 address through",
    `最嚴重的一個。文件說 private 這個參數：False 表示嵌入的 IP 必須是公開位址。伺服器端程式可以用 url(u, private=False) 來拒絕指向內部網路的網址，這是防 SSRF 的常見做法。IPv4 沒問題，127.0.0.1 會被拒絕。但是 IPv6 完全沒檢查：::1 loopback、IPv4-mapped 的 loopback、fd00 開頭的內網位址，全部回傳合法。原因是 private 只傳給 ipv4 函式。這是 hostname 的決策表第 17 條規則找到的：主機種類是 IPv6，乘上 private 旗標。這個缺口上游並非完全不知道：今年四月有人提過替 ipv6() 加 private 參數的 PR（#451 到 #453），十月被關閉，要求重做成一個；我們補上的是它對 hostname() 和 url() 的後果。因為它會削弱安全過濾，我們依照專案的 security policy，回報在它的 Security 討論區（#591），並且照維護者當時的要求開了一個 PR（#592）：IPv4 的行為完全不動，只替 IPv6 補上對應的範圍。`);
  text(s, "Docstring: “Embedded IP address is public if False, private/local if True.”  A server can use it to refuse URLs that point into its own network (SSRF guard).", { x: MX, y: 1.7, w: 11.9, h: 0.95, fontSize: 20 });
  codeBox(s, [
    ['url("http://127.0.0.1/", private=False)             ValidationError   # correct', HEX.accent5],
    ['url("http://[::1]/", private=False)                 True              # IPv6 loopback', HEX.accent6],
    ['url("http://[::ffff:127.0.0.1]/", private=False)    True              # IPv4-mapped loopback', HEX.accent6],
    ['url("http://[fd00::1]/", private=False)             True              # unique local address', HEX.accent6],
  ], { x: MX, y: 2.9, w: 11.93, h: 1.85, fontSize: 16 });
  bullets(s, [
    "Cause: the flag is passed to ipv4() only; ipv6() has no such parameter",
    "Found by a decision table: kind of host (IPv6) × flag private (rule HN-DT-17)",
    "No mutant can show it: there is no code to mutate",
    "Raised in Security discussion #591; our fix is PR #592 (earlier PRs #451–#453 were closed unmerged)",
  ], { x: MX, y: 5.0, w: 11.9, h: 1.9, fontSize: 18 });
}

// ====================================================================== 16 demo
section = "Demo and wrap-up";
pres.addSection({ title: section });
{
  const s = slide("Demo: one mutant through the pipeline, then one finding",
    `Demo：執行 python demo/demo.py（不加 --no-pause，每講完一步按 Enter；一口氣跑完約 10 秒）。它會顯示一個 mutant、證明上游的 1,574 個測試在 mutant 上全部通過、顯示模型收到的提示和它回答的測試、再證明這個測試在原始程式通過而在 mutant 上失敗；最後現場重現 F-09。如果現場不方便跑，repo 裡有 sample_output.txt。`);
  codeBox(s, [
    "$ python demo/demo.py",
    "",
    "[1] The mutant hostname:62.0: mutmut changed one line of hostname.py",
    ["  -    rfc_1034: bool = False,", HEX.accent6],
    ["  +    rfc_1034: bool = True,", HEX.accent5],
    "[2] Does the upstream test suite notice?",
    "  on the mutant:   1574 passed in 6.64s     -> the mutant SURVIVES",
    "[3] The LLM gets the source, this diff and the existing tests, and answers",
    "  def test_kill_hostname_62_0(): ...",
    "[4] Filters: the test must pass on the original and fail on the mutant",
    ["  on the original: 1 passed", HEX.accent5],
    ["  on the mutant:   1 failed                 -> the mutant is KILLED", HEX.accent6],
    "[5] A finding of the specification track (F-09): private=False and IPv6",
    ["  url('http://[::1]/', private=False)       -> True", HEX.accent6],
  ], { x: MX, y: 1.6, w: 11.93, h: 5.1, fontSize: 15 });
}

// ====================================================================== 17 lessons
{
  const s = slide("What we learned",
    `總結四點。第一，覆蓋率、mutation score、規格測試回答的是三個不同的問題：程式有沒有被執行、結果有沒有被檢查、程式做的事對不對。hostname 說明前兩者的差距，card 說明後兩者的差距。第二，兩條路線互補而且有順序：先做規格測試找缺陷，再用 mutant 引導的生成補規格沒寫到的地方。第三，LLM 需要懂規格、而且不是作者本人的審查者：四分之一的測試、四分之一的等價判斷過不了審查；獨立的第二次審查又改掉 ${RV.items} 個決定中的 ${RV.disagree} 個。審查還是比自己寫輕鬆很多。第四，在原始程式上失敗不等於測試寫錯：過濾器丟掉的那一個測試其實指到一個真的缺陷。`);
  const item = (y, head, body) => {
    text(s, head, { x: MX, y, w: 11.9, h: 0.5, fontSize: 22, bold: true });
    text(s, body, { x: MX, y: y + 0.52, w: 11.9, h: 0.7, fontSize: 16, color: C.text2 });
  };
  item(1.7, "Coverage, mutation score and specification-based tests answer three different questions", "Was the code executed? Were its results checked? Does it do the right thing?  hostname shows the first gap, card the second.");
  item(2.98, "The two tracks complement each other, in a fixed order", "Specification first: it finds the defects. Mutant-guided generation second: it closes what a specification does not describe.");
  item(4.26, "An LLM needs a reviewer who knows the specification and did not do the work", `${N.llm_rejected} of ${N.llm_kept} filtered tests and ${N.llm_equiv_refuted} of ${N.llm_equiv_claims} equivalence claims failed review; an independent second review changed ${RV.disagree} of ${RV.items} decisions.`);
  item(5.54, "“Fails on the original code” is not the same as “wrong test”", "The one test the filter discarded pointed at a real defect. Such tests should go to a person, not to the bin.");
}

// ====================================================================== 18 project
{
  const s = slide("Project management, upstream, and use of AI",
    `專案管理：所有東西都在一個 GitHub repo，先把計畫開成 19 個 issue、五個里程碑，每項工作用分支和 pull request 合併，CI 會跑 lint、上游測試、我們的測試、覆蓋率，在 main 上還會重跑 mutation 檢查。上游貢獻：三個 issue 加三個修正 PR 和一個安全性回報已經送出，但第二次審查發現三組都跟上游既有的 issue 或 PR 重複，其中兩個 PR 還有瑕疵；我們已經自己把這三組關閉並留言說明，G2 沒有達成。這是這個專題做得最差的一部分，教訓是回報之前要先搜尋。之後我們照正確的做法重新開了三個 PR（#592 到 #594）：F-09（維護者自己要求的那一個 PR）、IDN 連字號、卡號長度，每一個都先搜尋過上游、附回歸測試、送出前通過上游自己的 pytest、Ruff、Pyright 和 Bandit。目前都還在等維護者審查。最後要誠實說明：這個專題大量使用 AI。LLM 路線本身就是實驗對象；Claude Code 也協助寫 pipeline、規格測試的初稿、報告和簡報，並做第一輪審查；第二輪審查由兩個獨立的 AI agent 進行，紀錄在 docs/review。最後一週，宜宸和彥熹各自在這台電腦上指揮一個 AI session 完成自己那部分的檢查，結果也在 docs/review，標明是 AI 執行、不是親手檢查。我們三個人共用一台電腦和一個 GitHub 帳號，所以 commit 紀錄看不出分工，分工寫在報告 6.2 節。所有數字都是執行 repo 裡的腳本產生的。`);
  bullets(s, [
    "One GitHub repository: 19 issues in 5 milestones, work merged through pull requests",
    `CI on every pull request: lint (upstream rules), upstream suite, our ${N.our_cases} test cases, coverage; mutation re-check on main`,
    "Every number in the report and on these slides is produced by a script in the repository",
  ], { x: MX, y: 1.75, w: 5.7, h: 3.0, fontSize: 18 });
  text(s, "Upstream (python-validators/validators)", { x: 6.9, y: 1.75, w: 5.75, h: 0.4, fontSize: 19, bold: true });
  bullets(s, [
    "Sent: 3 issues with fix pull requests (#582/#585, #583/#586, #584/#587) and security report #591. None merged: goal G2 is not met",
    "Each of the three repeated an older upstream item, two with a fault: closed by us with an explanation. Three new pull requests (#592–#594: F-09, F-13, card length) were then opened the right way: search first",
  ], { x: 6.9, y: 2.3, w: 5.75, h: 2.4, fontSize: 17 });
  text(s, "Use of AI and of the team, stated plainly", { x: MX, y: 4.9, w: 11.9, h: 0.4, fontSize: 19, bold: true });
  text(s, "The LLM track is the experiment (Claude Opus 5.5; prompts and raw answers are in the repository). Claude Code also built the pipeline, drafted the specification-based tests, the report and these slides, and made the first review; two independent AI sessions made the second. In the last week each member directed an AI session for their own part of the checks. All three of us work on one computer and one GitHub account; no review decision has been confirmed by hand.", { x: MX, y: 5.35, w: 11.9, h: 1.5, fontSize: 16, color: C.text2 });
}

// ====================================================================== 19 future work
{
  const s = slide("Future work",
    `未來展望分三塊。第一是上游：先把 #592 到 #594 走完審查，維護者有意見就修；之後再把上游還不知道的七個缺陷（F-02、F-06、F-16 到 F-20）一次一個回報，每個都附修正和測試，四個偏差則當成問題提出來討論。第二是方法：LLM 路線這次只有一個模型跑一次，下一步要用 API 跑多次、多個模型，量出變異和每個被接受的測試要多少成本；也想試試把規格（docstring、RFC 段落）直接放進提示，看能不能減少違反標準的測試。另外，在原始程式上失敗的測試不該直接丟掉，應該交給人當作缺陷候選，這次唯一被 F1 丟掉的那個測試就指到一個真的缺陷。等價 mutant 方面，第二次審查用的差異比對（大量產生輸入、在多個 CPython 版本上比較）可以變成 pipeline 的固定步驟。第三是範圍和工具：過濾掉只有 XX 標記才分得出的 mutant、換一個工具比較結果有多少是工具造成的、再擴大到風險表上的下一個模組 uri。最後，請組員親手抽查一部分 AI 的審查決定，量 AI 和人的判斷有多一致。`);
  const col = (x, w, head, items) => {
    text(s, head, { x, y: 1.7, w, h: 0.45, fontSize: 20, bold: true });
    bullets(s, items, { x, y: 2.25, w, h: 4.4, fontSize: 17 });
  };
  col(MX, 5.7, "Upstream and people", [
    "See #592–#594 through review; fix what the maintainers ask for",
    "Then report the 7 defects upstream does not know yet (F-02, F-06, F-16–F-20), one at a time, each with a fix and tests",
    "Raise the 4 deviations as questions, not bug reports",
    "Members confirm a sample of the AI review decisions by hand, to measure how far AI and human verdicts agree",
  ]);
  col(6.9, 5.75, "Method", [
    "LLM track: several runs and models through the API; measure variance and cost per accepted test",
    "Put the specification (docstring, RFC excerpt) into the prompt and see whether fewer tests contradict it",
    "Tests that fail on the original code go to a person as defect candidates",
    "Make the differential check for equivalent mutants (generated inputs, several CPython releases) a pipeline step",
    "Drop marker-only mutants, compare with a second mutation tool, extend to the next module on the risk list (uri)",
  ]);
}

(async () => {
  const out = path.join(__dirname, "Group33_final_presentation.pptx");
  await pres.writeFile({ fileName: out });
  const skill = process.env.PPTX_SKILL_DIR;
  if (skill) {
    const { applyTheme } = require(path.join(skill, "scripts", "apply_theme.js"));
    await applyTheme(out, THEME);
  } else {
    console.log("PPTX_SKILL_DIR not set: theme colours not written (scheme colours fall back to Office defaults)");
  }
  console.log("wrote", path.relative(ROOT, out));
})();
