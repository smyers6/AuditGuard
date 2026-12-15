const planOf = (x = v) => ({
  values: {},
  scale: 1,
  method: "Indirect",
  profile: "General",
  ...x.plan,
});
let part = "Income",
  draft,
  priorDraft,
  redoDraft,
  folded = new Set();
const sections = ["Income", "Balance", "Cash flows"];
const showNum = (n) =>
  n == null
    ? "—"
    : Number(n).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 8,
      });
const profileData = (p, d) =>
  meta.profiles[p][d === "Detailed" ? "Detailed" : "Standard"];
function setupPlan() {
  const p = planOf();
  pop(
    "Statement settings",
    `<p>Enter signed base amounts excluding all journals and opening balances already in this engagement. Expenses and dividends are positive. Subtract contra assets and cash outflows using negative amounts.</p>${select("Industry", "profile", Object.keys(meta.profiles), p.profile)}${select("Accounts", "detail", ["Simplified", "Standard", "Detailed"], p.detail || "Standard")}${select("Operating cash flow", "flowStyle", ["Indirect", "Direct"], p.method)}${select("USD per displayed unit", "scale", ["1", "1000", "1000000"], String(p.scale))}<p>Adding a profile retains earlier accounts. Posted journals always use dollars. A change of method requires empty cash-flow inputs.</p>${btn(
      "Apply settings",
      () =>
        change(
          (n) => {
            const profile = val("profile"),
              detail = val("detail"),
              scale = +val("scale"),
              method = val("flowStyle");
            if (
              (scale !== +p.scale || method !== p.method) &&
              Object.keys(p.values).length
            )
              throw Error(
                "Use a blank engagement to change units or cash method after entering amounts.",
              );
            n.plan = { ...p, profile, detail, method, scale };
            n.doc.additional_accounts = {
              ...profileData(profile, detail),
              ...n.doc.additional_accounts,
            };
          },
          "Template",
          "Builder",
        ),
      "primary",
    )}`,
  );
}
function addAccount() {
  pop(
    "Add account",
    field("Account name", "custom") +
      select("Classification", "classification", [
        ...new Set(Object.values(r.chart_of_accounts)),
      ]) +
      btn(
        "Add to chart",
        () =>
          change(
            async (n) => {
              const k = val("custom");
              if (
                !/^[A-Za-z][\w &()./-]{0,60}$/.test(k) ||
                accounts().includes(k)
              )
                throw Error(
                  "Use a unique account name beginning with a letter.",
                );
              n.doc.additional_accounts ??= {};
              n.doc.additional_accounts[k] = val("classification");
              await call("studio", { doc: n.doc, plan: planOf(n) });
            },
            "Account",
            "Builder",
          ),
        "primary",
      ),
  );
}
async function exportStudio(blank) {
  const plan = planOf();
  if (!blank) plan.values = draft;
  download(
    blank ? "Template.xlsx" : "Statements.xlsx",
    decode64(await call("studioExcel", { doc: doc(), plan, blank })),
  );
}
function builder() {
  folded.clear();
  draft = { ...planOf().values };
  priorDraft = [];
  redoDraft = [];
  return `<div class="tools">${btn("Settings", setupPlan)}${btn("+ Account", addAccount)}${btn("Enter journal", () => manual(true))}${btn("Compare versions", comparePlan)}${btn("New period", newPeriod)}${btn("Excel", () => exportStudio(false))}${btn("Blank template", () => exportStudio(true))}${btn("Print / PDF", () => window.print())}${btn("Full screen", () => document.body.classList.toggle("expanded"))}</div>
 <div class="tools">${map(sections, (s) =>
   btn(
     s,
     () => {
       part = s;
       paintStudio();
     },
     s === part ? "primary sectionBtn" : "sectionBtn",
   ),
 )}${btn("Undo", () => travel(priorDraft, redoDraft))}${btn("Redo", () => travel(redoDraft, priorDraft))}${btn("Save version", saveDraft, "primary")}</div>
 <p id="planStatus"></p><div id="planGrid">Preparing accounts…</div><div id="planFoot"></div><div id="ratios"></div>`;
}
let modelSerial = 0,
  editTimer;
function dirtyPlan() {
  return (
    screen === "Builder" &&
    $("#planGrid") &&
    JSON.stringify(draft) !== JSON.stringify(planOf().values)
  );
}
async function saveDraft() {
  await call("studio", { doc: doc(), plan: { ...planOf(), values: draft } });
  await change(
    (n) => (n.plan = { ...planOf(), values: { ...draft } }),
    "Statements",
    "Builder",
    true,
  );
}
function travel(from, to) {
  if (!from.length) return;
  to.push(draft);
  draft = from.pop();
  return paintStudio();
}
function editValues(items) {
  priorDraft.push(draft);
  redoDraft = [];
  draft = { ...draft };
  for (const [name, val] of items) {
    if (!val.trim()) delete draft[name];
    else draft[name] = val.trim();
  }
  $("#planStatus").textContent =
    "Unsaved inputs · Save a version before leaving.";
  clearTimeout(editTimer);
  editTimer = setTimeout(() => paintStudio(true), 90);
}
function renderRow(x, i) {
  const isTotal = x.terms !== null,
    k = x.name;
  return `<tr class="${isTotal ? "totalRow" : ""}"><th scope="row">${isTotal ? `<button class="rowControl" data-fold="${i}" aria-expanded="${!folded.has(k)}">${folded.has(k) ? "+ " : "− "}${esc(k)}</button>` : `<button class="rowControl" data-rename="${i}" title="Rename or reorder ${esc(k)}">${esc(planOf().alias?.[k] || k)}</button>`}</th><td>${isTotal ? "Calculated" : `<input data-index="${i}" aria-label="${esc(k)}" value="${esc(draft[k] ?? "")}" inputmode="decimal" placeholder="—">`}</td><td class="bookMovement">${isTotal ? "" : showNum(x.offset)}</td><td><button data-value="${i}" class="figure">${showNum(x.value)}</button></td></tr>`;
}
async function paintStudio(refresh = false) {
  const mount = $("#planGrid");
  if (!mount) return;
  const id = ++modelSerial,
    p = { ...planOf(), values: draft };
  try {
    const m = await call("studio", { doc: doc(), plan: p });
    if (id !== modelSerial || mount !== $("#planGrid")) return;
    const rows = m.rows.filter(
      (x) =>
        x.section === part &&
        (p.detail !== "Simplified" ||
          x.terms ||
          draft[x.name] != null ||
          +x.offset ||
          [
            "Revenue",
            "COGS",
            "Operating expense",
            "Interest expense",
            "Income tax expense",
            "Cash",
            "Receivables",
            "Inventory",
            "Equipment",
            "Accumulated depreciation",
            "Payables",
            "Long-term debt",
            "Common stock",
            "Opening retained earnings",
            "Dividends",
            "Noncash adjustments",
            "Other operating adjustments",
            "Other operating cash",
            "Beginning cash",
            "Capital spending",
            "Debt proceeds",
            "Cash dividends",
          ].includes(x.name)),
    );
    const hidden = new Set();
    for (const row of rows) {
      if (!row.terms) continue;
      if (folded.has(row.name)) for (const key of row.terms) hidden.add(key);
    }
    for (const [group, order] of Object.entries(p.order || {})) {
      let set = rows.filter((x) => x.group === group);
      const rank = (x) =>
        order.includes(x.name) ? order.indexOf(x.name) : Infinity;
      set.sort((a, b) => rank(a) - rank(b));
      rows.forEach((x, i) => {
        if (x.group === group) rows[i] = set.shift();
      });
    }
    const status = $("#planStatus");
    status.textContent = [
      dirtyPlan() ? "Unsaved changes" : "Saved inputs",
      p.profile,
      doc().period_end,
      "USD × " + p.scale,
      p.method,
      "Blank inputs omitted · totals may be partial",
      m.unknown.length ? "Classify cash for " + m.unknown.join(", ") : "",
    ]
      .filter(Boolean)
      .join(" · ");
    document
      .querySelectorAll(".sectionBtn")
      .forEach((b) => b.classList.toggle("primary", b.textContent === part));
    if (
      !refresh ||
      !mount.querySelector("table") ||
      mount.querySelectorAll("tbody tr").length !== rows.length
    ) {
      mount.innerHTML = `<table><thead><tr><th>Account</th><th>Base input</th><th>Ledger</th><th>Combined</th></tr></thead><tbody>${map(rows, renderRow)}</tbody></table>`;
      mount.oninput = (e) => {
        if (e.target.matches("input"))
          editValues([[rows[e.target.dataset.index].name, e.target.value]]);
      };
      mount.onpaste = (e) => {
        if (!e.target.matches("input")) return;
        const values = e.clipboardData.getData("text").trimEnd().split(/\r?\n/);
        if (values.length < 2) return;
        e.preventDefault();
        const dest = rows
          .slice(+e.target.dataset.index)
          .filter((x) => !x.terms && !hidden.has(x.name));
        if (
          values.length > dest.length ||
          values.some((x) => x.includes("\t"))
        ) {
          tell(
            "Paste one column of values that fits the remaining input rows.",
          );
          return;
        }
        editValues(values.map((val, i) => [dest[i].name, val]));
        paintStudio();
      };
      mount.onkeydown = (e) => {
        if (!e.target.matches("input")) return;
        const fields = [...mount.querySelectorAll("input")].filter(
          (el) => !el.closest("tr").hidden,
        );
        if (["ArrowDown", "ArrowUp", "Enter"].includes(e.key)) {
          e.preventDefault();
          fields[
            fields.indexOf(e.target) + (e.key === "ArrowUp" ? -1 : 1)
          ]?.focus();
        }
      };
    } else
      mount
        .querySelectorAll("[data-value]")
        .forEach(
          (el) => (el.textContent = showNum(rows[el.dataset.value].value)),
        );
    mount
      .querySelectorAll("tbody tr")
      .forEach(
        (tr, i) => (tr.hidden = !rows[i].terms && hidden.has(rows[i].name)),
      );
    mount.onclick = (e) => {
      if (e.target.dataset.fold != null) {
        const k = rows[e.target.dataset.fold].name;
        if (folded.has(k)) folded.delete(k);
        else folded.add(k);
        paintStudio();
        return;
      }
      if (e.target.dataset.rename != null) {
        if (dirtyPlan()) return tell("Save your version first.");
        rowOptions(rows[e.target.dataset.rename], rows);
        return;
      }
      if (!e.target.matches("[data-value]")) return;
      const x = rows[e.target.dataset.value],
        keys = new Set();
      function expand(k) {
        const row = m.rows.find((y) => y.name === k);
        if (row?.terms) row.terms.forEach((t) => expand(t.replace(/^-/, "")));
        else keys.add(k);
      }
      expand(x.name);
      const hits = doc()
        .transactions.map((t, i) => [t, i])
        .filter(([t]) =>
          t.recorded.some(
            (l) =>
              keys.has(l.account) ||
              (keys.has("Opening retained earnings") &&
                l.account === "Retained earnings") ||
              (part === "Cash flows" && l.account === "Cash"),
          ),
        );
      pop(
        x.name,
        `<p>Combined · ${showNum(x.value)} × ${p.scale} USD</p>${table(
          "Input|#Base|#Ledger",
          m.rows
            .filter(
              (y) => keys.has(y.name) && (draft[y.name] != null || +y.offset),
            )
            .map((y) => [
              esc(y.name),
              showNum(draft[y.name]),
              showNum(y.offset),
            ]),
        )}${map(
          [...keys].filter((k) => p.origins?.[k]),
          (k) =>
            `<p>${esc(p.source)} · ${esc(p.origins[k].ref)} · ${esc(p.origins[k].label)} · original input ${esc(p.origins[k].value)}</p>`,
        )}<h3>Related journals</h3>${map(hits, ([t, i]) => btn(t.id + " · " + t.source, () => inspect(i), "link")) || "No related postings."}`,
      );
    };
    $("#ratios").innerHTML = table(
      "Metric|#Value",
      Object.entries(m.ratios).map(([k, val]) => [esc(k), showNum(val)]),
    );
    $("#planFoot").innerHTML = ["Balance difference", "Cash difference"]
      .map(
        (k) =>
          `<strong class="${+m.values[k] ? "warn" : ""}">${k} · ${showNum(m.values[k])}</strong>`,
      )
      .join(" ");
  } catch (e) {
    if (id === modelSerial) {
      $("#planStatus").textContent = e.message;
      mount
        .querySelectorAll("[data-value]")
        .forEach((el) => (el.textContent = "—"));
      $("#ratios").innerHTML = "";
      $("#planFoot").textContent = "Fix the input to recalculate.";
    }
  }
}
function journalPreview() {
  modal.classList.add("wide");
  const node = $("#previewJournal");
  const box = $("#rows");
  let serial = 0;
  async function update() {
    const id = ++serial;
    const recorded = readLines(),
      flow = val("cashKind");
    try {
      const simul = {
        id: "preview-" + Date.now(),
        kind: "manual",
        date: val("date"),
        source: "draft",
        recorded,
        flow,
      };
      const impact = await call("studioImpact", {
        doc: doc(),
        entry: simul,
        plan: planOf(),
      });
      const a = { values: impact.before },
        b = {
          unknown: impact.unknown,
          rows: Object.entries(impact.after).map(([name, value]) => ({
            name,
            value,
          })),
        };
      if (id !== serial || !node.isConnected) return;
      const list = [
        "Cash",
        "Equipment",
        "Total assets",
        "Total liabilities",
        "Retained earnings",
        "Total equity",
        "Net income",
        "Operating cash",
        "Investing cash",
        "Financing cash",
        "Ending cash",
      ];
      node.innerHTML = `<h3>Financial impact · USD × ${planOf().scale}</h3><p>Unfilled amounts count as zero for this preview. No posting until confirmed.</p>${b.unknown.length ? '<p class="warn">Choose a cash classification for mixed entries.</p>' : ""}${table(
        "Account|#Before|#Adjustment|#After",
        b.rows
          .filter((x) => list.includes(x.name) || +impact.changes[x.name] !== 0)
          .map((x) => [
            esc(x.name),
            showNum(a.values[x.name] ?? 0),
            '<strong class="move">' +
              showNum(impact.changes[x.name]) +
              "</strong>",
            showNum(x.value ?? 0),
          ]),
      )}${
        impact.ratios.length
          ? table(
              "Ratio|#Before|#Change|#After",
              impact.ratios.map(([k, ...vals]) => [
                esc(k),
                ...vals.map(showNum),
              ]),
            )
          : ""
      }`;
    } catch (e) {
      if (id === serial) node.textContent = e.message;
    }
  }
  let tm;
  function schedule() {
    clearTimeout(tm);
    serial++;
    node.textContent = "Checking lines…";
    tm = setTimeout(update, 130);
  }
  box.addEventListener("input", schedule);
  $("#cashKind").onchange = schedule;
  $("#date").oninput = schedule;
  new MutationObserver(schedule).observe(box, { childList: true });
  schedule();
  $("#presets").onchange = () => {
    const pair = meta.kinds[val("presets")];
    if (pair)
      box.innerHTML = line({ account: pair[0] }) + line({ account: pair[1] });
  };
}
window.addEventListener("beforeunload", (e) => {
  if (dirtyPlan()) {
    e.preventDefault();
    e.returnValue = "";
  }
});
async function comparePlan() {
  const b = book.versions;
  pop(
    "Compare statements",
    `<label>Baseline<select id="comparison">${map(b, (x, i) => `<option value="${i}">${esc(x.name)} · ${esc(x.doc.period_end)}</option>`)}</select></label><div id="differences"></div>`,
  );
  modal.classList.add("wide");
  const draw = async () => {
    const x = b[+val("comparison")],
      p = planOf(),
      bp = planOf(x);
    const result = await call("studioCompare", {
      doc: doc(),
      plan: p,
      old: x.doc,
      prior: bp,
    });
    $("#differences").innerHTML =
      `<p>${esc(x.name)} → ${esc(v.name)} · USD. Blanks remain unknown.</p>` +
      table(
        "Measure|#Baseline|#Selected|#Change",
        result.map((row) => [esc(row[0]), ...row.slice(1).map(showNum)]),
      );
  };
  $("#comparison").onchange = () => safe(draw);
  await draw();
}
function rowOptions(x, rows) {
  const k = x.name,
    p = planOf(),
    keys = rows.filter((y) => y.group === x.group).map((y) => y.name);
  pop(
    "Customize row",
    field("Display name", "alias", p.alias?.[k] || k) +
      select("Place before", "beforeRow", ["", ...keys], k) +
      `<p>Only the display name and order change. Journal references retain the account name ${esc(k)}.</p>` +
      btn(
        "Save layout",
        () =>
          change(
            (n) => {
              const alias = val("alias");
              if (!alias || alias.length > 65)
                throw Error("Choose a display name of up to 65 characters.");
              const before = val("beforeRow"),
                order = keys.filter((t) => t !== k);
              if (before === k) order.splice(keys.indexOf(k), 0, k);
              else
                order.splice(
                  before ? order.indexOf(before) : order.length,
                  0,
                  k,
                );
              n.plan = {
                ...p,
                alias: { ...p.alias, [k]: alias },
                order: { ...p.order, [x.group]: order },
              };
            },
            "Layout",
            "Builder",
            true,
          ),
        "primary",
      ),
  );
}
function newPeriod() {
  const p = planOf();
  pop(
    "New reporting period",
    `<p>Start a blank period with the same account layout. The current version remains available for comparison. Enter opening balances separately.</p>${select("Frequency", "freq", ["Annual", "Quarterly", "Monthly"])}${field("Period begins", "first", doc().period_start, "date")}` +
      btn(
        "Create period",
        () =>
          change(
            (n) => {
              const date = new Date(val("first") + "T00:00:00Z"),
                months = { Annual: 12, Quarterly: 3, Monthly: 1 }[val("freq")];
              if (!val("first") || date.getUTCDate() !== 1)
                throw Error("Choose the first day of a month.");
              date.setUTCMonth(date.getUTCMonth() + months);
              date.setUTCDate(0);
              n.doc.period_start = val("first");
              n.doc.period_end = date.toISOString().slice(0, 10);
              n.doc.opening_balances = {};
              n.doc.transactions = [];
              n.ap = [];
              n.files = [];
              n.notes = {};
              n.history = [];
              n.reports = [];
              n.plan = { ...p, values: {}, origins: {}, source: "" };
            },
            val("freq") + " " + val("first"),
            "Builder",
            true,
          ),
        "primary",
      ),
  );
}
