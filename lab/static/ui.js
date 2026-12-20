"use strict";
const $ = (id) => document.getElementById(id),
  main = $("work"),
  dialog = $("dialog");
const icons = {
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  play: "M6 4l14 8-14 8z",
  check: "M5 12l5 5L20 6",
  shield: "M12 2l9 4v6q0 6-9 10-9-4-9-10V6z M8 12l3 3 5-6",
  docs: "M5 2h9l5 5v15H5z M14 2v6h5 M9 12h6 M9 16h6",
  policy: "M5 4h14v16H5z M9 4v16 M5 10h14 M5 15h14",
  study: "M4 20V9 M11 20V3 M18 20V13 M2 21h20",
  evidence: "M3 6q0-2 2-2h5l2 3h8q1 0 1 1v10q0 2-2 2H5q-2 0-2-2z M4 10h16",
  github:
    "M9 22v-4c-4 1-5-2-5-2m11 6v-4c0-1-.2-1.5-1-2 4-.5 7-2 7-6 0-1.6-.6-3-1.5-3.7.3-1.3.2-2.4-.2-3.3-2 0-3.2.8-4 1.4a13 13 0 0 0-6.6 0C7.5 3.5 6 3 4.7 3a6 6 0 0 0-.2 3.3A5 5 0 0 0 3 10c0 4 3 5.5 7 6-.8.5-1 1-1 2",
  up: "M5 19 19 5M6 5h13v13",
  right: "M4 12h16M14 6l6 6-6 6",
  close: "M5 5l14 14M19 5 5 19",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 7v5l4 2",
  run: "M10 2h4m-6 0h8m-6 0v7l-6 9q-2 4 2 4h12q4 0 2-4l-6-9V2 M8 14h8",
  moon: "M21 14a9 9 0 0 1-11-11 9 9 0 1 0 11 11Z",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2",
  pulse: "M2 12h5l3-9 4 18 3-9h5",
  layers: "m12 2 10 5-10 5L2 7z M2 12l10 5 10-5 M2 17l10 5 10-5",
  code: "m8 6-6 6 6 6M16 6l6 6-6 6M14 3l-4 18",
  sync: "M3 10a9 9 0 0 1 16-4l2 3M21 3v6h-6M21 14a9 9 0 0 1-16 4l-2-3m0 6v-6h6",
};
function icon(n, size = 18) {
  return (
    '<svg width="' +
    size +
    '" height="' +
    size +
    '" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
    icons[n] +
    '"/></svg>'
  );
}
const esc = (v) =>
  String(v).replace(
    /[&<>"']/g,
    (s) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        s
      ],
  );
const fmt = (v) => Number(v).toLocaleString("en-GB"),
  pct = (a, b) => ((a * 100) / b).toFixed(1) + "%";
const pill = (txt, t = "") => '<span class="pill ' + t + '">' + txt + "</span>",
  sym = (ic, n = 0) =>
    '<span class="symbol t' + n + '">' + icon(ic) + "</span>";
const table = (headers, rows) =>
  '<div class="data"><table><thead><tr>' +
  headers.map((v) => "<th>" + v + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map((r) => "<tr>" + r.map((v) => "<td>" + v + "</td>").join("") + "</tr>")
    .join("") +
  "</tbody></table></div>";
const heading = (title, desc, action = "") =>
  '<div class="split heading"><div><h1>' +
  title +
  "</h1><p>" +
  desc +
  "</p></div>" +
  action +
  "</div>";
const link = (href, text) =>
  '<a class="link" href="#' + href + '">' + text + icon("right", 15) + "</a>";
const json = (v) => "<pre>" + esc(JSON.stringify(v, null, 2)) + "</pre>";
const el = (selector, fn) => document.querySelectorAll(selector).forEach(fn);
const labels = {
  overview: "Overview",
  run: "Case runner",
  docs: "Documents",
  policy: "Policy rules",
  study: "Study results",
  evidence: "Evidence",
};
let S,
  P,
  H,
  budget = "native",
  toastTimer,
  refreshTimer,
  route,
  requestId = 0;
let activeCase = 10,
  custom = null,
  currentResult = null,
  inspection = "State change",
  account,
  docs = [],
  selected;
function toast(s) {
  $("toast").textContent = s;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("toast").textContent = ""), 4200);
}
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  localStorage.setItem("lab-theme", t);
  $("theme").innerHTML = icon(t === "dark" ? "sun" : "moon");
}
setTheme(localStorage.getItem("lab-theme") || "light");
$("theme").onclick = () =>
  setTheme(
    document.documentElement.dataset.theme === "dark" ? "light" : "dark",
  );
$("menu").onclick = () => document.body.classList.toggle("open");
$("app").addEventListener("click", (e) => {
  if (!e.target.closest("#menu")) document.body.classList.remove("open");
});
$("git").innerHTML = icon("github") + "GitHub repository" + icon("up", 13);
function nav() {
  return Object.entries(labels)
    .map(
      ([k, v]) =>
        (k === "overview"
          ? '<div class="navtitle">Testing</div>'
          : k === "study"
            ? '<div class="navtitle">Analysis</div>'
            : "") +
        '<a href="#' +
        k +
        '" ' +
        (route === k ? 'aria-current="page" class="active"' : "") +
        ">" +
        icon(k) +
        v +
        "</a>",
    )
    .join("");
}
function modal(title, body) {
  dialog.innerHTML =
    '<div class="split"><h2>' +
    esc(title) +
    '</h2><button class="simple" id="close" aria-label="Close">' +
    icon("close") +
    '</button></div><div class="rule"></div>' +
    body;
  $("close").onclick = () => dialog.close();
  if (!dialog.open) dialog.showModal();
}
async function api(path, method = "GET", body) {
  const r = await fetch("/api/" + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    let info = await r.json().catch(() => ({}));
    throw Error(
      r.status +
        " · " +
        (typeof info.detail === "string"
          ? info.detail
          : "Request could not be completed"),
    );
  }
  return r.status === 204 ? null : r.json();
}
window.addEventListener("unhandledrejection", (e) => {
  e.preventDefault();
  toast(e.reason.message || "Request failed");
});
function metric(n, ic, label, value, caption) {
  return (
    '<section class="card metric"><div class="row">' +
    sym(ic, n) +
    label +
    '</div><div class="number">' +
    value +
    "</div><small>" +
    caption +
    "</small></section>"
  );
}
function families() {
  const fb = S.budgets.fixed.by_model,
    gb = S.budgets[budget].by_model;
  return [...new Set(S.models.map((m) => m.family))].map((f) => {
    const rows = S.models.filter((m) => m.family === f);
    return [
      f,
      rows.filter((m) => fb[m.id]).length,
      rows.filter((m) => gb[m.id] > 0).length,
      rows.reduce((v, m) => v + gb[m.id], 0),
    ];
  });
}
function bars() {
  return (
    '<div class="legend"><span><i></i>Fixed</span><span><i class="cyan"></i>Generated · ' +
    (budget === "native" ? 96 : 36) +
    " checks</span></div>" +
    families()
      .map(
        ([f, a, b]) =>
          '<div class="barrow"><span>' +
          f +
          '</span><div><div class="meter"><i style="width:' +
          (a * 100) / 3 +
          '%"></i></div><div class="meter"><i class="cyan" style="width:' +
          (b * 100) / 3 +
          '%"></i></div></div><div class="val" aria-label="Fixed ' +
          a +
          " and generated " +
          b +
          ' of 3">' +
          a +
          " / 3<br>" +
          b +
          " / 3</div></div>",
      )
      .join("") +
    "<small>Each bar counts distinct models detected out of three.</small>"
  );
}
function foot() {
  return (
    '<footer class="foot"><span class="mono">' +
    esc(S.run_id) +
    "</span><span>FastAPI &nbsp; / &nbsp; SQLite &nbsp; / &nbsp; Hypothesis</span></footer>"
  );
}
function overview() {
  const { http: h, budgets: b } = S;
  budget = "native";
  main.innerHTML =
    '<div class="stack"><section class="hero"><div class="eyebrow">' +
    icon("pulse", 17) +
    ' Python API testing</div><h1>Authorisation Lab</h1><p>Run a document request, check the policy decision and see exactly what changed in SQLite.</p><div class="actions"><a class="btn" href="#run">' +
    icon("play", 15) +
    'Run a case</a><a class="btn glass" href="#study">Explore results' +
    icon("right", 16) +
    "</a></div></section>" +
    '<div class="four">' +
    metric(
      0,
      "pulse",
      "HTTP checks",
      fmt(h.total),
      "36 fixed + 1,920 generated",
    ) +
    metric(
      1,
      "shield",
      "Policy agreement",
      pct(h.total - h.disagreements, h.total),
      h.disagreements + " disagreements",
    ) +
    metric(
      2,
      "layers",
      "Fixed detections",
      b.fixed.distinct + " <span>/ 18</span>",
      "One pass · 36 examples",
    ) +
    metric(
      3,
      "run",
      "Generated models",
      b.native.distinct + " <span>/ 18</span>",
      "Across 20 seeds · 96 checks",
    ) +
    "</div>" +
    '<div class="mainGrid"><section class="card"><div class="split"><h2>Detection by family</h2>' +
    link("study", "Details") +
    "</div>" +
    bars() +
    '</section><section class="card"><div class="split"><h2>Reference checks</h2>' +
    link("policy", "All cases") +
    "</div>" +
    [10, 11, 14, 15, 18, 2]
      .map((i) => {
        const r = H[i];
        return (
          '<button class="activity" data-case="' +
          i +
          '"><span class="http ' +
          r.method.toLowerCase() +
          '">' +
          r.method +
          "</span><span>" +
          esc(r.name) +
          "<small>" +
          r.rule +
          " &nbsp;·&nbsp; " +
          r.actual.effect +
          "</small></span>" +
          pill(
            r.actual.status + " " + (r.match ? "Match" : "Mismatch"),
            r.match ? "good" : "warn",
          ) +
          icon("right", 15) +
          "</button>"
        );
      })
      .join("") +
    "</section></div>" +
    foot() +
    "</div>";
  bindCases();
}
function bindCases() {
  el(
    "[data-case]",
    (b) =>
      (b.onclick = () => {
        activeCase = Number(b.dataset.case);
        custom = currentResult = null;
        location.hash = "run";
        if (route === "run") caseRunner();
      }),
  );
}
const config = {
  role: [
    "Role",
    ["employee", "Employee"],
    ["manager", "Manager"],
    ["admin", "Administrator"],
  ],
  action: [
    "Action",
    ["read", "Read · GET"],
    ["edit", "Edit · PUT"],
    ["delete", "Delete · DELETE"],
  ],
  kind: ["Resource", ["report", "Report"], ["note", "Personal note"]],
  owner: ["Ownership", [false, "Another owner"], [true, "Own document"]],
  same: ["Department", [true, "Same department"], [false, "Other department"]],
  restricted: ["Classification", [false, "Standard"], [true, "Restricted"]],
  clear: ["Clearance", [true, "Cleared"], [false, "No clearance"]],
  known: ["Identity", [true, "Recognised"], [false, "Unknown"]],
  missing: [
    "Missing field",
    ["none", "None · complete record"],
    ["owner", "Owner"],
    ["department", "Department"],
    ["classification", "Classification"],
    ["kind", "Resource type"],
    ["role", "User role"],
  ],
};
function caseRunner() {
  const c = custom || P.cases[activeCase].input;
  const inputs = Object.entries(config)
    .map(
      ([k, [label, ...items]]) =>
        '<label class="' +
        (k === "missing" ? "full" : "") +
        '">' +
        label +
        '<select name="' +
        k +
        '" id="c-' +
        k +
        '">' +
        items
          .map(
            ([v, txt]) =>
              '<option value="' +
              v +
              '" ' +
              (c[k] === v ? "selected" : "") +
              ">" +
              txt +
              "</option>",
          )
          .join("") +
        "</select></label>",
    )
    .join("");
  main.innerHTML =
    heading(
      "Case runner",
      "Send an isolated request through the document API. The demo workspace stays unchanged.",
      link("policy", "View rules"),
    ) +
    '<div class="two caseLayout"><section class="card"><div class="split"><h2>Request setup</h2><button id="reset" class="link">' +
    icon("sync", 14) +
    'Reset</button></div><label>Named example<select id="preset"><option value="-1" disabled ' +
    (custom ? "selected" : "") +
    ">Custom case</option>" +
    P.cases
      .map(
        (v, i) =>
          '<option value="' +
          i +
          '" ' +
          (!custom && activeCase === i ? "selected" : "") +
          ">" +
          String(i + 1).padStart(2, "0") +
          " · " +
          esc(v.name) +
          "</option>",
      )
      .join("") +
    '</select></label><div class="rule"></div><form id="caseForm" class="formGrid">' +
    inputs +
    '<button id="send" class="primary full">' +
    icon("play", 16) +
    'Run API check</button></form></section><div id="result" aria-live="polite" class="card"></div></div>';
  $("preset").onchange = (e) => {
    activeCase = Number(e.target.value);
    custom = currentResult = null;
    caseRunner();
  };
  $("reset").onclick = () => {
    custom = currentResult = null;
    caseRunner();
  };
  const read = () =>
    Object.fromEntries(
      [...new FormData($("caseForm"))].map(([k, v]) => [
        k,
        v === "true" ? true : v === "false" ? false : v,
      ]),
    );
  $("caseForm").onchange = () => {
    custom = read();
    $("preset").value = "-1";
    currentResult = null;
    drawResult();
  };
  $("caseForm").onsubmit = async (e) => {
    e.preventDefault();
    let values = read(),
      btn = $("send");
    btn.disabled = true;
    const call = ++requestId;
    try {
      const response = await api("check", "POST", values);
      if (
        call === requestId &&
        route === "run" &&
        JSON.stringify(read()) === JSON.stringify(values)
      ) {
        currentResult = response;
        inspection = "State change";
        drawResult();
        if (innerWidth < 761)
          $("result").scrollIntoView({ behavior: "smooth" });
      }
    } finally {
      btn.disabled = false;
    }
  };
  drawResult();
}
function drawResult() {
  const r = currentResult;
  if (!r) {
    $("result").innerHTML =
      '<div class="empty">' +
      sym("code") +
      "<h2>Ready to test</h2><p>Run the case to compare the HTTP status, response content and stored record with the decision table.</p></div>";
    return;
  }
  const a = r.actual,
    e = r.expected;
  const comparison = [
    ["HTTP status", e.status, a.status],
    ["Document visible", e.visible ? "Yes" : "No", a.visible ? "Yes" : "No"],
    ["Stored effect", e.effect, a.effect],
  ];
  const before = r.before,
    after = r.after || {};
  const detail = {
    "State change": table(
      ["Field", "Before", "After"],
      ["title", "body", "version", "owner", "department"].map((k) => [
        k,
        esc(before[k] ?? "—"),
        '<span class="' +
          (before[k] !== after[k] ? "okText" : "") +
          '">' +
          esc(after[k] ?? "—") +
          "</span>",
      ]),
    ),
    Request: json({
      method: r.method,
      path: r.path,
      payload: r.payload,
      fixture: r.case,
    }),
    Response: json({ status: a.status, body: r.response }),
    SQLite: json({ before: r.before, after: r.after }),
  };
  $("result").innerHTML =
    '<div class="split"><h2>Test result</h2><span class="mono">' +
    r.ms.toFixed(2) +
    ' ms</span></div><div class="resultTop ' +
    (r.match ? "good" : "warn") +
    '">' +
    icon(r.match ? "shield" : "close") +
    "<div><h2>" +
    (r.match ? "Policy matched" : "Mismatch") +
    "</h2><p>" +
    a.status +
    " · " +
    ({
      200: "Allowed",
      401: "Identity required",
      403: "Denied",
      204: "Deleted",
    }[a.status] || "Unexpected") +
    '</p></div><b class="mono">' +
    r.rule +
    '</b></div><p style="margin:13px 0 8px">' +
    esc(r.reason) +
    '</p><p class="mono" style="margin-bottom:13px">' +
    r.method +
    " " +
    esc(r.path) +
    "</p>" +
    table(
      ["Observation", "Expected", "Actual", "Check"],
      comparison.map(([n, x, y]) => [
        n,
        x,
        y,
        x === y ? '<span class="okText">Pass</span>' : "Fail",
      ]),
    ) +
    '<div class="tabs">' +
    Object.keys(detail)
      .map(
        (t) =>
          '<button class="' +
          (inspection === t ? "chosen" : "") +
          '" data-tab="' +
          t +
          '">' +
          t +
          "</button>",
      )
      .join("") +
    "</div>" +
    detail[inspection] +
    '<div class="rule"></div><button id="exportCase" class="link">' +
    icon("download", 15) +
    "Save this check as JSON</button>";
  el(
    "[data-tab]",
    (b) =>
      (b.onclick = () => {
        inspection = b.dataset.tab;
        drawResult();
      }),
  );
  $("exportCase").onclick = () => {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(r, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "check-" + r.rule + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
}
function policy() {
  const h = S.http;
  main.innerHTML =
    heading(
      "Policy rules",
      "Rules run in order. The first matching row determines the expected decision.",
      link("run", "Run a case"),
    ) +
    '<div class="stack"><section class="card"><div class="split"><h2>Decision table</h2>' +
    pill("9 ordered rules") +
    "</div>" +
    table(
      ["Rule", "Condition and outcome", "Decision", "Fixed", "Generated"],
      P.rules.map((r) => [
        r.id,
        esc(r.text),
        pill(r.decision, r.decision === "allow" ? "good" : "warn"),
        h.fixed.rules[r.id] || 0,
        h.generated.rules[r.id] || 0,
      ]),
    ) +
    '<p class="small">The last two columns count HTTP checks resolved by each rule in this run.</p></section>' +
    '<section class="card"><div class="split resp"><h2>Named examples</h2><label>Filter <select id="filter"><option value="">All rules</option>' +
    P.rules.map((r) => "<option>" + r.id + "</option>").join("") +
    '</select></label></div><div id="caseList"></div></section></div>';
  function fill() {
    $("caseList").innerHTML = table(
      ["Case", "Example", "Rule", "HTTP", "State", ""],
      H.filter((r) => !$("filter").value || r.rule === $("filter").value).map(
        (r) => [
          r.index,
          esc(r.name),
          r.rule,
          r.actual.status,
          r.actual.effect,
          '<button data-case="' + (r.index - 1) + '">Load</button>',
        ],
      ),
    );
    bindCases();
  }
  $("filter").onchange = fill;
  fill();
}
function study() {
  const x = S.budgets[budget],
    f = S.budgets.fixed,
    n = budget === "native" ? 96 : 36;
  const counts = x.by_seed,
    overlap = S.models.filter(
      (m) => x.by_model[m.id] && f.by_model[m.id],
    ).length;
  main.innerHTML =
    heading(
      "Study results",
      "Compare one fixed pass with 20 generated sequences across the same 18 offline models.",
      '<div class="seg">' +
        [
          ["native", "Native · 96"],
          ["equal", "Equal · 36"],
        ]
          .map(
            ([k, l]) =>
              '<button data-budget="' +
              k +
              '" class="' +
              (budget === k ? "chosen" : "") +
              '" aria-pressed="' +
              (budget === k) +
              '">' +
              l +
              "</button>",
          )
          .join("") +
        "</div>",
    ) +
    '<div class="stack"><div class="four">' +
    metric(
      0,
      "layers",
      "Fixed models",
      f.distinct + " <span>/ 18</span>",
      "36 named examples",
    ) +
    metric(
      1,
      "run",
      "Generated models",
      x.distinct + " <span>/ 18</span>",
      "Distinct across 20 seeds",
    ) +
    metric(
      2,
      "pulse",
      "Trials with a hit",
      x.hits + " <span>/ 360</span>",
      pct(x.hits, 360) + " of model–seed pairs",
    ) +
    metric(
      3,
      "clock",
      "Median first hit",
      x.median_first,
      "Checks · successful trials",
    ) +
    "</div>" +
    '<div class="two" style="align-items:stretch"><section class="card"><div class="split"><h2>Detection by family</h2>' +
    pill("Models") +
    "</div>" +
    bars() +
    '</section><section class="card"><div class="split"><h2>Models per seed</h2>' +
    pill("Median " + x.median, "good") +
    '</div><p class="small">Number detected out of 18 · up to ' +
    n +
    ' checks</p><div class="seedChart">' +
    counts
      .map(
        (v, i) =>
          '<div class="seedColumn" title="Seed ' +
          (i + 1) +
          " · " +
          v +
          ' models">' +
          v +
          '<i style="height:' +
          (v * 100) / 18 +
          '%"></i></div>',
      )
      .join("") +
    '</div><div class="ticks">' +
    counts.map((v, i) => "<span>" + (i + 1) + "</span>").join("") +
    '</div><div class="rule"></div><div class="split"><small>Generated discovery checks</small><strong>' +
    fmt(x.checks) +
    "</strong></div></section></div>" +
    '<div class="callout"><b>Combined reach &nbsp; ' +
    (x.distinct + f.distinct - overlap) +
    " of 18</b> &nbsp;·&nbsp; " +
    overlap +
    " shared &nbsp;·&nbsp; " +
    (f.distinct - overlap) +
    " fixed only &nbsp;·&nbsp; " +
    (x.distinct - overlap) +
    " generated only. The first 36 checks are a prefix of each 96-check sequence.</div>" +
    '<section class="card" id="models"><div class="split resp"><h2>Offline model results</h2>' +
    link("evidence", "Download evidence") +
    "</div>" +
    table(
      [
        "ID",
        "Family",
        "Modelled observation",
        "Fixed",
        "Seeds with a hit",
        "Changed cases",
      ],
      S.models.map((m) => [
        m.id,
        m.family,
        esc(m.label),
        pill(
          f.by_model[m.id] ? "Hit" : "Miss",
          f.by_model[m.id] ? "good" : "warn",
        ),
        "<b>" + x.by_model[m.id] + " / 20</b>",
        m.changed + " / 3,456",
      ]),
    ) +
    "</section>" +
    '<section class="card"><div class="split"><h2>Trial frequency by family</h2>' +
    pill("20 seeds × 3 models") +
    "</div>" +
    table(
      ["Family", "Successful trials", "Rate"],
      families().map(([name, a, b, v]) => [name, v + " / 60", pct(v, 60)]),
    ) +
    "</section>" +
    foot() +
    "</div>";
  el(
    "[data-budget]",
    (b) =>
      (b.onclick = () => {
        budget = b.dataset.budget;
        study();
      }),
  );
}
const exportNames = {
  "report.html": "Offline report for both allowances",
  "summary.json": "Environment, protocol hashes and totals",
  "http.jsonl": "HTTP responses and SQLite snapshots",
  "runs.csv": "Fixed trials and both generated budgets",
  "checks.csv": "Ordered offline observations",
  "validation.csv": "Control outcomes and model signatures",
  "manifest.json": "File fingerprints for verification",
};
async function evidence() {
  const pollId = ++requestId;
  main.innerHTML =
    heading(
      "Evidence",
      "Download the current study or repeat the complete experiment locally.",
      '<button class="primary" id="repeat">' +
        icon("sync") +
        "Run full study</button>",
    ) +
    '<div class="stack"><div class="two"><section class="card"><h2>Study files</h2><p class="mono">' +
    esc(S.run_id) +
    "</p>" +
    Object.entries(exportNames)
      .map(
        ([k, desc], i) =>
          '<a class="file" href="/api/evidence/' +
          k +
          '" download>' +
          sym(i === 0 ? "study" : i === 1 || i === 6 ? "code" : "docs", i % 4) +
          "<div><strong>" +
          k +
          "</strong><p>" +
          desc +
          " · " +
          fmt(Math.ceil(S.files[k] / 1024)) +
          ' KB</p></div><span class="simple">' +
          icon("download") +
          "</span></a>",
      )
      .join("") +
    "</section>" +
    '<div class="stack"><section class="card"><div class="split"><h2>Run status</h2><span id="runState"></span></div><div id="runInfo"></div><div class="rule"></div><small>A fresh run creates a separate evidence directory. The bundled study and demonstration documents are preserved.</small></section>' +
    '<section class="card"><h2>Recorded environment</h2><div class="rule"></div>' +
    table(
      ["Component", "Version or value"],
      Object.entries(S.environment).map(([k, v]) => [esc(k), esc(v)]),
    ) +
    "</section></div></div>" +
    foot() +
    "</div>";
  async function poll(fresh = false) {
    const st = await api("study/status");
    if (route !== "evidence" || pollId !== requestId) return;
    const running = st.state === "running";
    $("repeat").disabled = running;
    $("runState").innerHTML = pill(
      st.state,
      st.state === "error" ? "warn" : "good",
    );
    $("runInfo").innerHTML = st.events.length
      ? "<pre>" + esc(st.events.join("\n")) + "</pre>"
      : "<p>" +
        fmt(S.http.total) +
        " HTTP checks · " +
        S.http.disagreements +
        " disagreements</p><p>18 validated offline models · 20 seeds</p>";
    if (st.state === "error")
      $("runInfo").innerHTML += "<p>" + esc(st.message) + "</p>";
    if (running) refreshTimer = setTimeout(() => poll(true), 600);
    else if (fresh && st.state === "done") {
      [S, H] = await Promise.all([api("study"), api("observations")]);
      toast("New evidence verified");
      if (route === "evidence") evidence();
    }
  }
  $("repeat").onclick = async () => {
    $("repeat").disabled = true;
    try {
      await api("study/run", "POST");
      await poll(true);
    } catch (e) {
      $("repeat").disabled = false;
      toast(e.message);
    }
  };
  await poll();
}
async function documents() {
  const data = await api("accounts");
  account = data.users.find((u) => u.id === data.current);
  docs = account ? await api("documents") : [];
  if (route !== "docs") return;
  selected = docs.find((d) => d.id === selected?.id) || docs[0];
  main.innerHTML =
    heading(
      "Documents",
      "Six fictional accounts share a separate, versioned SQLite workspace.",
      account ? '<button id="logout">Sign out</button>' : "",
    ) +
    '<div class="stack"><section class="card"><div class="split resp"><div><h2>Demonstration account</h2><p>' +
    (account
      ? esc(account.role) +
        " · " +
        esc(account.department) +
        " · " +
        (account.clearance ? "Cleared" : "No clearance")
      : "Choose an identity to view its permitted documents.") +
    '</p></div><label><span class="small">Active identity</span><select id="account"><option disabled ' +
    (!account ? "selected" : "") +
    ">Select account</option>" +
    data.users
      .map(
        (u) =>
          '<option value="' +
          u.id +
          '" ' +
          (account?.id === u.id ? "selected" : "") +
          ">" +
          esc(u.name + " · " + u.role + " · " + u.department) +
          "</option>",
      )
      .join("") +
    "</select></label></div></section>" +
    (account
      ? '<div class="two caseLayout"><section class="card"><div class="split"><h2>Visible documents</h2>' +
        pill(docs.length + " records") +
        '</div><div id="docList"></div></section><section id="editor" class="card"></section></div>'
      : '<div class="callout">For a quick comparison, select Mia Chen, then Leo Grant. Both work in Design. Only Mia can open the restricted report.</div>') +
    (account?.id === "sam"
      ? '<div><button id="restore">Restore 10 demo documents</button></div>'
      : "") +
    "</div>";
  $("account").onchange = async (e) => {
    await api("session/" + e.target.value, "POST");
    selected = null;
    await documents();
  };
  if (!account) return;
  $("logout").onclick = async () => {
    await api("session", "DELETE");
    selected = null;
    documents();
  };
  if ($("restore"))
    $("restore").onclick = () =>
      confirmAction(
        "Reset the workspace?",
        "All shared demonstration edits will be lost. Study evidence is unaffected.",
        async () => {
          await api("demo/reset", "POST");
          selected = null;
          await documents();
        },
      );
  drawEditor();
}
function confirmAction(title, copy, yes) {
  modal(
    title,
    "<p>" +
      esc(copy) +
      '</p><div class="rule"></div><div class="actions"><button id="confirm" class="primary">Confirm</button><button id="cancel">Cancel</button></div>',
  );
  $("cancel").onclick = () => dialog.close();
  $("confirm").onclick = async () => {
    dialog.close();
    try {
      await yes();
    } catch (err) {
      toast(err.message);
    }
  };
}
function drawEditor() {
  const d = selected;
  $("docList").innerHTML = docs
    .map(
      (item) =>
        '<button class="doc ' +
        (item.id === d?.id ? "selected" : "") +
        '" data-doc="' +
        item.id +
        '">' +
        esc(item.title) +
        "<small>" +
        esc(item.kind) +
        " · " +
        (item.restricted ? "Restricted" : "Standard") +
        " · v" +
        item.version +
        "</small></button>",
    )
    .join("");
  if (!d) {
    $("editor").textContent = "No visible documents for this account.";
    return;
  }
  el(
    "[data-doc]",
    (b) =>
      (b.onclick = async () => {
        selected = await api("documents/" + b.dataset.doc);
        drawEditor();
      }),
  );
  $("editor").innerHTML =
    '<div class="split"><h2>Document ' +
    d.id +
    "</h2>" +
    pill("Version " + d.version) +
    '</div><p class="small">' +
    esc(d.department) +
    " · Owner " +
    esc(d.owner) +
    " · " +
    (d.restricted ? "Restricted" : "Standard") +
    '</p><div class="rule"></div><form id="edit" class="stack"><label>Title<input required id="title" maxlength="100" value="' +
    esc(d.title) +
    '"></label><label>Content<textarea required id="body" maxlength="3000">' +
    esc(d.body) +
    '</textarea></label><div class="actions"><button class="primary" type="submit">Save revision</button><button type="button" id="reload">Reload</button><button class="danger" type="button" id="delete">Delete</button></div><small>Each save and deletion is checked on the server.</small></form>';
  $("edit").onsubmit = async (e) => {
    e.preventDefault();
    try {
      selected = await api("documents/" + d.id, "PUT", {
        title: $("title").value,
        body: $("body").value,
        version: d.version,
      });
      toast("Saved version " + selected.version);
      await documents();
    } catch (err) {
      toast(err.message);
    }
  };
  $("reload").onclick = documents;
  $("delete").onclick = () =>
    confirmAction(
      "Delete this document?",
      d.title + " will be removed from the shared demo.",
      async () => {
        await api("documents/" + d.id + "?version=" + d.version, "DELETE");
        toast("Document deleted");
        selected = null;
        await documents();
      },
    );
}
function navigate() {
  route = location.hash.slice(1);
  if (!Object.hasOwn(labels, route)) route = "overview";
  ++requestId;
  clearTimeout(refreshTimer);
  document.body.classList.remove("open");
  $("nav").innerHTML = nav();
  $("where").textContent = labels[route];
  window.scrollTo(0, 0);
  document.title = labels[route] + " · Authorisation Lab";
  main.innerHTML = "<p>Loading…</p>";
  ({ overview, run: caseRunner, docs: documents, study, policy, evidence })[
    route
  ]();
}
async function health() {
  try {
    await api("health");
    $("online").className = "pill good";
    $("online").innerHTML = '<i class="dot"></i>API online';
  } catch {
    $("online").className = "pill warn";
    $("online").textContent = "API offline";
  }
}
async function start() {
  try {
    [S, P, H] = await Promise.all([
      api("study"),
      api("protocol"),
      api("observations"),
    ]);
    navigate();
    window.addEventListener("hashchange", navigate);
  } catch (e) {
    main.innerHTML =
      '<section class="card"><h2>Workspace unavailable</h2><p>' +
      esc(e.message) +
      "</p><p>Start the local Python service and reload this page.</p></section>";
  }
}
health();
setInterval(health, 15000);
start();
$("rail").addEventListener("click", (event) => {
  if (event.target.closest("a")) document.body.classList.remove("open");
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") document.body.classList.remove("open");
});
