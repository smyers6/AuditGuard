function decode64(s) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s);
  let raw = atob(s),
    bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return bytes;
}
const worker = new Worker(
  URL.createObjectURL(
    new Blob([decode64("WORKER_DATA")], { type: "text/javascript" }),
  ),
);
let serial = 0,
  pending = new Map();
function call(op, data = {}) {
  return new Promise((resolve, reject) => {
    let id = ++serial;
    pending.set(id, { resolve, reject });
    worker.postMessage({ id, args: { op, ...data } });
  });
}
worker.onmessage = ({ data: { id, result, error } }) => {
  let p = pending.get(id);
  pending.delete(id);
  error ? p.reject(Error(error)) : p.resolve(result);
};
worker.onerror = (e) => (document.body.textContent = e.message);

const $ = (s) => document.querySelector(s),
  root = $("#root"),
  modal = $("#modal"),
  clone = structuredClone;
const esc = (s) =>
  String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const label = (s) =>
  esc(s)
    .replaceAll("_", " ")
    .replace(/^./, (c) => c.toUpperCase());
const fmt = (n) =>
  n == null
    ? "—"
    : Number(n).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });
const num = (n) => `<span class="num">${fmt(n)}</span>`;
const cents = (x) => {
  let [whole, fraction = ""] = String(x ?? 0).split(".");
  return BigInt(whole + fraction.padEnd(2, "0"));
};
const delta = (a, b) => Number(cents(a) - cents(b)) / 100;
const map = (a, f) => a.map(f).join("");
const opts = (a, v) =>
  map(
    a,
    (k, i) =>
      `<option value="${esc(k)}" ${k === v ? "selected" : ""}>${label(k)}</option>`,
  );
const select = (title, id, a, v) =>
  `<label>${title}<select id="${id}">${opts(a, v)}</select></label>`;
const field = (title, id, v = "", type = "text") =>
  `<label>${title}<input id="${id}" type="${type}" value="${esc(v)}"></label>`;
const val = (id) => $("#" + id).value.trim();
let handlers = [],
  busy = false,
  timer;
function act(fn) {
  handlers.push(fn);
  return handlers.length - 1;
}
function btn(t, f, c = "") {
  return `<button title="${esc(t)}" class="${c}" data-a="${act(f)}">${esc(t)}</button>`;
}
function tell(t) {
  let n = modal.open ? $("#err") : $("#notice");
  n.textContent = t;
  clearTimeout(timer);
  timer = setTimeout(() => (n.textContent = ""), 6500);
}
async function safe(fn) {
  if (busy) return;
  busy = true;
  const processing = setTimeout(() => {
    document.body.classList.add("processing");
    modal.classList.add("processing");
  }, 400);
  document.body.classList.add("busy");
  try {
    await fn();
  } catch (e) {
    console.error(e.message);
    tell(e.message);
  } finally {
    clearTimeout(processing);
    document.body.classList.remove("processing");
    modal.classList.remove("processing");
    busy = false;
    document.body.classList.remove("busy");
  }
}
document.onclick = (e) => {
  let b = e.target.closest("button[data-a]");
  if (b && dirtyPlan() && !modal.open && (!b.closest(".tools,#planGrid")||["Settings","+ Account","Enter journal","Compare versions","New period"].includes(b.textContent))) {
    tell("Save your statement version before leaving or importing.");return;
  }
  if (b) safe(handlers[b.dataset.a]);
};
function pop(title, body) {
  modal.classList.remove("wide");
  modal.innerHTML = `<div class="row"><h2>${esc(title)}</h2>${btn("Close", () => modal.close(), "link")}</div>${body}<div role="alert" id="err"></div>`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
  journalTotals();
}
function download(name, data) {
  let a = document.createElement("a");
  a.download = name;
  a.href = URL.createObjectURL(new Blob([data]));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
const json = (name, obj) =>
  download(name + ".json", JSON.stringify(obj, null, 2));
const raw = (x) => `<pre>${esc(JSON.stringify(x, null, 2))}</pre>`;
function table(head, rows) {
  const labels=head.split("|").map(h=>h.replace(/^#/,""))
  const layout=labels.length>7?"many":labels.length>4?"widegrid":labels.length>2?"mediumgrid":"compact"
  return `<div class="scroll ${layout}"><table><thead><tr>${map(head.split("|"), (h) => `<th class="${h.startsWith("#") ? "right" : ""}">${esc(h.replace(/^#/, ""))}</th>`)}</tr></thead><tbody>${map(rows, (r) => `<tr>${map(r, (v,i) => `<td data-label="${esc(labels[i])}">${v}</td>`)}</tr>`) || `<tr><td colspan="12">No records to show.</td></tr>`}</tbody></table></div>`;
}
let grids = 0;
function grid(head, items, render) {
  let id = "grid" + ++grids;
  setTimeout(() => {
    let g = $("#" + id);
    if (!g) return;
    let page = 0,
      search = g.querySelector("input"),
      out = g.lastElementChild;
    function draw() {
      let q = search.value.toLowerCase(),
        rows = items
          .map((x, i) => [x, i])
          .filter(([x]) => !q || JSON.stringify(x).toLowerCase().includes(q)),
        start = page * 50;
      out.innerHTML =
        table(
          head,
          rows.slice(start, start + 50).map(([x, i]) => render(x, i)),
        ) +
        `<div class="row"><small>${rows.length} records · Page ${page + 1}</small><div>${
          page
            ? btn("Previous", () => {
                page--;
                draw();
              })
            : ""
        }${
          start + 50 < rows.length
            ? btn("Next", () => {
                page++;
                draw();
              })
            : ""
        }</div></div>`;
    }
    search.oninput = () => {
      page = 0;
      draw();
    };
    draw();
  }, 0);
  return `<section id="${id}"><input type="search" placeholder="Search records" aria-label="Search records"><div></div></section>`;
}
let meta,
  db,
  books = [],
  book,
  v,
  r,
  base,
  screen = "Transactions",
  saved = false,
  guide = false,
  compare = 0;
const doc = () => v.doc;
function storeBooks(read = false) {
  return new Promise((resolve, reject) => {
    if (!db) return reject(Error("Storage unavailable. Export a backup."));
    let tx = db.transaction("engagements", read ? "readonly" : "readwrite"),
      s = tx.objectStore("engagements"),
      req = read ? s.get("books") : saved ? s.put(books, "books") : s.clear();
    tx.oncomplete = () => resolve(req.result);
    tx.onabort = () =>
      reject(Error("Browser storage failed. Download a backup."));
  });
}
async function save() {
  if (saved)
    try {
      await storeBooks();
    } catch (e) {
      saved = false;
      alert(e.message);
    }
}
function privacy() {
  pop(
    "Privacy & storage",
    `<p>Use fictional data only. Calculations and attachments stay in this browser. No AI requests, payments, filings or audit opinions. The backup includes local evidence. Temporary work disappears when you reload. Saved data is device-specific, unencrypted and can be cleared by your browser.</p>${btn(
      saved ? "Stop saving and erase stored copy" : "Save on this device",
      async () => {
        saved = !saved;
        try {
          await storeBooks();
        } catch (e) {
          saved = !saved;
          throw e;
        }
        render();
      },
      "primary",
    )} ${btn("Delete all engagements", async () => {
      if (confirm("Erase all local engagements and attachments?")) {
        if (db) {
          saved = false;
          await storeBooks();
        }
        books = [];
        book = null;
        render();
      }
    })}`,
  );
}
const brand = `<div class="brand"><svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true"><path fill="#104c42" d="M0 0H32V24L24 32H0Z"/><path stroke="white" stroke-width="2" fill="none" d="M7 9H25M7 15H18M7 21H13M16 21L19 24L26 15"/></svg>AuditGuard</div>`;
function header() {
  return `<header>${btn(
    "AuditGuard",
    () => {
      book = null;
      render();
    },
    "brandbutton",
  ).replace(
    ">AuditGuard<",
    ">" + brand + "<",
  )}<div class="actions">${book ? `<select id="switcher" aria-label="Company">${map(books, (b, i) => (b.archived ? "" : `<option value="${i}" ${book === b ? "selected" : ""}>${esc(b.name)}</option>`))}</select>` : btn("How it works",()=>$(".walk").scrollIntoView({behavior:reduce()?"instant":"smooth"}),"link how")}${btn("Engagements", library, "link libraryBtn")}${btn(saved ? "Saved locally" : "Temporary session", privacy, "link")}</div></header>`;
}
function library() {
  pop(
    "Engagements",
    `<div class="actions">${btn("New company", () => create(), "primary")}${btn("Samples", samples)}${btn("Restore backup", restore)}</div>` +
      map(
        books,
        (b, i) =>
          `<section><h3>${esc(b.name)} ${b.archived ? "· Archived" : ""}</h3><p>${b.versions.length} versions · ${esc(b.versions[0].doc.period_end)}</p><div class="actions">${b.archived ? "" : btn("Open", () => openBook(b))}${btn(
            "Rename",
            async () => {
              let n = prompt("Company name", b.name)?.trim();
              if (n) {
                b.name = n;
                b.versions.forEach((x) => (x.doc.company = n));
                await save();
                render();
                library();
              }
            },
          )}${btn("Duplicate", async () => {
            let c = clone(b);
            c.name += " copy";
            c.versions.forEach((x) => (x.doc.company = c.name));
            books.push(c);
            await save();
            library();
          })}${btn(b.archived ? "Restore" : "Archive", async () => {
            b.archived = !b.archived;
            if (book === b) book = null;
            await save();
            render();
            library();
          })}${btn("Backup", () => json("engagement", b))}${btn(
            "Delete",
            async () => {
              if (confirm("Delete this engagement and all versions?")) {
                books.splice(i, 1);
                if (book === b) book = null;
                await save();
                render();
                library();
              }
            },
          )}</div></section>`,
      ),
  );
}
function restore() {
  pop(
    "Restore engagement",
    pick(
      "Select backup",
      async (f) => {
        let b = JSON.parse(await f.text());
        if (f.size > 50000000) throw Error("Backup exceeds 50 MB");
        if (
          !Array.isArray(b.versions) ||
          !b.versions.length ||
          typeof b.name != "string"
        )
          throw Error("Invalid backup");
        for (let x of b.versions) {
          if (
            !Array.isArray(x.history) ||
            !x.notes ||
            typeof x.name !== "string"
          )
            throw Error("Invalid version");
          await call("review", { doc: x.doc });
          if (
            !Array.isArray(x.files) ||
            x.files.some(
              (f) => !/^[-\w. ]+\.(?:pdf|png|jpg|txt)$/i.test(f.name),
            )
          )
            throw Error("Unsupported evidence in backup");
          x.ap = [];
        }
        b.current = 0;
        b.archived = false;
        books.push(b);
        await openBook(b);
        tell("Restored records. Rerun AP checks.");
      },
      ".json",
    ) +
      "<p>Restores accounting versions and attachments. Rerun AP checks. Use your own trusted backups.</p>",
  );
}
function samples() {
  pop(
    "Fictional companies",
    map(meta.samples, (s, i) => btn(s.company, () => sample(i), "sample")),
  );
}
async function sample(i, g = false) {
  await start(clone(meta.samples[i]));
  guide = g;
  render();
}
function create(file,mode="Transactions") {
  pop(
    mode==="Builder"?"Build statements":mode==="Journal"?"Enter journal entries":"Create an engagement",
    `<p>Fictional records only · USD · US GAAP screening</p>${field("Company name", "name",file?.name.replace(/\.[^.]+$/, "") || "")}<div class="pair">${select("Chart template", "industry", Object.keys(meta.profiles))}${select("Entity", "entity", ["Corporation", "LLC"])}${field("Period start", "start", "2026-01-01", "date")}${field("Period end", "end", "2026-12-31", "date")}</div>${select("Account detail","detail",["Standard","Simplified","Detailed"])}${field("Opening cash financed by common stock", "cash", "0")}<p>For other opening accounts, use Opening balances before adding activity.</p>${btn(
      "Create company",
      async () => {
        let industry = val("industry"),
          name = val("name"),
          cash = val("cash");
        if (!name || !/^\d+(\.\d{1,2})?$/.test(cash))
          throw Error("Enter a company name and nonnegative opening cash.");
        await start({
          company: name,
          industry,
          entity: val("entity"),
          synthetic: true,
          currency: "USD",
          period_start: val("start"),
          period_end: val("end"),
          opening_balances: +cash
            ? { Cash: cash, "Common stock": "-" + cash }
            : {},
          transactions: [],
          materiality_benchmark: "100000",
          additional_accounts:profileData(industry,val("detail")),
        },{profile:industry,detail:val("detail"),values:{},scale:1,method:"Indirect"});
        if(mode==="Builder")go("Builder")
        if(mode==="Journal")manual(true)
        if (file) await parseFile(file);
      },
      "primary",
    )}`,
  );
}
async function start(d,plan) {
  await call("review", { doc: d });
  let b = {
    name: d.company,
    current: 0,
    versions: [
      { name: "Original", doc: d, plan, notes: {}, files: [], ap: [], history: [] },
    ],
  };
  books.push(b);
  await openBook(b);
}
async function openBook(b, i = b.current, where = "Transactions") {
  let next = b.versions[i],
    res = await call("review", { doc: next.doc });
  if (book !== b) {
    compare = 0;
    if (book) guide = false;
  }
  reviewFilter="All";
  book = b;
  b.current = i;
  v = next;
  r = res;
  screen = where;
  base = await call("review", { doc: b.versions[compare].doc });
  await save();
  render();
}
async function change(fn, title, where = screen, force = false) {
  let n = clone(v);
  await fn(n);
  await call("review", { doc: n.doc });
  if (
    force ||
    !book.current ||
    book.versions.some((x) => x.parent === book.current)
  ) {
    n.parent = book.current;
    n.name = title + " " + book.versions.length;
    book.current = book.versions.length;
    book.versions.push(n);
  } else book.versions[book.current] = n;
  await openBook(book, book.current, where);
}
function fork() {
  let name = prompt("Name the new working copy", "Working");
  if (name?.trim()) return change(() => {}, name.trim(), screen, true);
}
function go(name) {
  screen = name;
  render();
}
function lines(a) {
  return table(
    "Account|#Debit|#Credit",
    (a || []).map((l) => [
      esc(l.account),
      num(l.debit || 0),
      num(l.credit || 0),
    ]),
  );
}

const accounts = () => Object.keys(r.chart_of_accounts);
function accountRows(rows) {
  return `<div id="rows">${map(rows, (l) => line(l))}</div>${btn("+ Line", () => $("#rows").insertAdjacentHTML("beforeend", line({})))}`;
}
function line(l) {
  return `<div class="entry"><select aria-label="Account">${opts(accounts(), l.account)}</select><input aria-label="Debit" placeholder="Debit" value="${+l.debit ? esc(l.debit) : ""}"><input aria-label="Credit" placeholder="Credit" value="${+l.credit ? esc(l.credit) : ""}">${btn("Remove", () => {}, "remove")}</div>`;
}
document.addEventListener("click", (e) => {
  if (e.target.matches(".remove")) e.target.closest(".entry").remove();
});
function readLines() {
  return Array.from(document.querySelectorAll(".entry"), (e) => ({
    account: e.children[0].value,
    debit: e.children[1].value || "0",
    credit: e.children[2].value || "0",
  }));
}
function opening() {
  pop(
    "Opening balances",
    `<p>Replace the entire post-closing opening trial balance in a new version.</p>${accountRows(r.opening.length ? r.opening : [{ account: "Cash" }, { account: "Common stock" }])}<p>${btn(
      "Validate & save opening balances",
      async () => {
        let bal = await call("opening", { doc: doc(), rows: readLines() });
        await change(
          (n) => (n.doc.opening_balances = bal),
          "Opening",
          "Trial balance",
          true,
        );
      },
      "primary",
    )}</p>`,
  );
}
function manual(journal = false, reversal, seed) {
  pop(
    journal ? "Manual journal entry" : "Add transaction",
    `<div class="pair">${field("Posting date", "date", doc().period_end, "date")}${field("Reference", "id", "TX-" + (doc().transactions.length + 1))}${field("Evidence reference", "source", reversal ? "REV-" + reversal.id : seed?.ref || "DOC-"+(doc().transactions.length+1))}${field("Description", "desc", reversal ? "Reversal of " + reversal.id : seed?.text||"")}</div>
 ${journal?select("Entry template","presets",["",...Object.keys(meta.kinds)])+select("Cash classification","cashKind",["","Operating","Investing","Financing"]):""}
 ${journal ? accountRows(seed?.lines||reversal?.lines || [{ account: "Cash" }, { account: "Revenue" }]) : select("Transaction type", "kind", [...Object.keys(meta.kinds), ...meta.special]) + field("Amount · USD", "amount") + '<div id="condition"></div><details><summary>Additional model facts (JSON)</summary><textarea id="facts">{}</textarea></details>'}
 <p>Use a unique source for each fictional event. Manual journals require separate accounting review.</p>
 ${btn(
   "Review entry",
   async () => {
     let t = {
       id: val("id"),
       date: val("date"),
       source: val("source"),
       description: val("desc"),
       kind: journal ? "manual" : val("kind"),
     };
     if (journal) {t.recorded = readLines();t.flow=val("cashKind");}
     else
       Object.assign(t, {
         facts: val("facts"),
         amount: val("amount"),
         condition: $("#gate")?.checked,
       });
     await validate([t]);
   },
   "primary",
 )} ${btn(journal ? "Use transaction model" : "Enter journal lines", () => manual(!journal), "link")}${journal?'<div id="previewJournal" aria-live="polite"></div>':""}`,
  );
  if (journal) journalPreview();
  if (!journal) {
    let update = () => {
      let k = val("kind"),
        g = meta.gates[k];
      $("#condition").innerHTML =
        (meta.kinds[k]
          ? `<p>Debit ${esc(meta.kinds[k][0])} · Credit ${esc(meta.kinds[k][1])}</p>`
          : "<p>Supply model-specific facts below. See Methodology.</p>") +
        (g
          ? `<label><input type="checkbox" id="gate"> Confirm condition · ${label(g)}</label>`
          : "");
    };
    $("#kind").onchange = update;
    update();
  }
}
async function validate(rows) {
  let { valid, errors } = await call("prepare", { doc: doc(), rows });
  if (!valid.length)
    throw Error(errors.slice(0, 5).join(" · ") || "No valid records");
  let review = await call("review", {
    doc: { ...doc(), transactions: [...doc().transactions, ...valid] },
  });
  pop(
    "Review entry batch",
    `<p>${valid.length} balanced entries · ${errors.length} excluded</p><div class="warn">${map(errors.slice(0,20), x=>"<div>"+esc(x)+"</div>")}</div>${grid(
      "Reference|Source|Account|#Debit|#Credit|Screening",
      valid.flatMap((t, i) =>
        t.recorded.map((l) => ({
          ...l,
          id: t.id,
          source: t.source,
          status: review.findings[doc().transactions.length + i].status,
        })),
      ),
      (x) => [
        esc(x.id),
        esc(x.source),
        esc(x.account),
        num(x.debit || 0),
        num(x.credit || 0),
        esc(x.status),
      ],
    )}<p>Confirm the synthetic source evidence and model conditions for valid entries. Posting affects this simulation only.</p>${btn("Confirm educational posting", () => change((n) => n.doc.transactions.push(...valid), "Working", "Transactions"), "primary")}`,
  );
}
function pick(title, fn, accept = ".csv,.xlsx,.json,.pdf") {
  let id = "pick" + act(fn);
  setTimeout(() => {
    let e = $("#" + id);
    if (e)
      e.onchange = () => {
        if (e.files[0]) safe(() => fn(e.files[0]));
      };
  }, 0);
  return `<label class="file">${title}<input id="${id}" type="file" accept="${accept}"></label>`;
}
function drop(id, fn) {
  let el = $("#" + id);
  if (el) {
    el.ondragover = (e) => e.preventDefault();
    el.ondrop = (e) => {
      e.preventDefault();
      if (e.dataTransfer.files[0]) safe(() => fn(e.dataTransfer.files[0]));
    };
  }
}
async function bytes(f) {
  if (f.size > 4000000) throw Error("Maximum file size is 4 MB");
  return new Promise((ok, no) => {
    let reader = new FileReader();
    reader.onload = () => ok(reader.result.split(",")[1]);
    reader.onerror = no;
    reader.readAsDataURL(f);
  });
}
const columns = [
  "id",
  "date",
  "kind",
  "amount",
  "source",
  "condition",
  "currency",
  "debit",
  "credit",
  "description",
  "facts",
  "recorded",
];
function template() {
  return (
    columns.slice(0, 7).join(",") +
    "\nEX-1," +
    doc().period_end +
    ",cash_sale,250.00,DOC-1,true,USD"
  );
}
function imports() {
  pop(
    "Import accounting records",
    `<div class="drop" id="upload">Drop Excel, CSV, JSON (4 MB) or PDF (20 MB) ${pick("Choose file", parseFile)}</div><p>Saved Excel results are read locally. Formulas are never executed. Use fictional USD records. One row per event. Use account names for debit and credit, or leave both blank to generate a journal. Set condition to true only when supported.</p>${btn("Download template", () => download("transactions.csv", template()))}<h3>Bulk entry</h3><textarea id="bulk" placeholder="${esc(template())}">${columns.slice(0, 7).join(",") + "\n"}</textarea>${btn("Map pasted CSV", () => parseFile(new File([val("bulk")], "bulk.csv")), "primary")}`,
  );
  drop("upload", parseFile);
}
function inspect(i) {
  let f = r.findings[i],
    t = doc().transactions[i],
    note = v.notes[t.id];
  pop(
    t.id + " · " + label(t.kind),
    `<p>${esc(t.date)} · ${esc(t.source)} · ${esc(t.description)} ${esc(t.batch)}</p>${sourceRecord(t, v)}<b>${esc(f.status)}</b><p>${esc(f.finding)} ${esc(f.reason)}</p><h3>Recorded</h3>${lines(t.recorded)}
 ${f.expected ? "<h3>Expected</h3>" + lines(f.expected) : ""}
 ${
   f.adjustment?.length
     ? `<h3>Proposed correction · AJE-${esc(t.id)}</h3>${lines(f.adjustment)}<p>Pretax change · ${fmt(f.impact.pretax_income)}</p>${btn(
         "Apply to new version",
         async () => {
           if (
             !confirm(
               "Confirm this educational correction in a separate version?",
             )
           )
             return;
           let expected = await call("apply", { doc: doc(), index: i });
           compare = book.current;
           await change(
             (n) => {
               n.history.push({
                 id: "AJE-" + t.id,
                 source: t.source,
                 original: t.recorded,
                 lines: f.adjustment,
               });
               n.doc.transactions[i].recorded = expected;
               n.notes[t.id] = "Applied in simulation";
             },
             "Adjusted",
             "Compare",
             true,
           );
         },
         "primary",
       )} ${btn("Reject proposal", () => change((n) => (n.notes[t.id] = "Rejected · excluded from records"), "Review"))}`
     : ""
 }
 <p>ASC reference · ${esc(f.topic_pointer)} · ${esc(f.calculation)}</p><p>Assertions · ${esc(f.assertions.join(", ") || "Unassessed")}</p><p>${esc(f.procedure)}</p><details><summary>Source facts and journal risks</summary>${raw({ facts: t.facts, risk: r.journal_risks.find((x) => x.id === t.id) })}</details>
 ${field("Review note", "note", note)}${btn("Save note", () => change((n) => (n.notes[t.id] = val("note")), "Review"))} ${btn("Reverse entry", async () => manual(true, { id: t.id, lines: await call("reverse", { doc: doc(), index: i }) }))}`,
  );
}

const nav = [
  "Transactions",
  "General journal",
  "General ledger",
  "Chart of accounts",
  "Trial balance",
  "GAAP review",
  "Adjustments",
  "Controls & risk",
  "Accounts payable",
  "Statements",
  "Compare",
  "Workpapers",
  "Evidence",
  "TaxGuard",
  "Version history",
  "Builder",
  "Source checks",
];
function method() {
  pop(
    "Methodology",
    `<p>Conditional USD models generate balanced entries when the supplied facts support them. Review compares the expected and recorded lines. Topic references are screening aids. HOLD and ESCALATE need human review. Manual entries can balance without a supported model.</p><p>Debit balances are positive. Amounts use Python Decimal and half-up cent rounding. Statements include recorded tax only. Cash flow depends on supported movements. TaxGuard requires independent evidence.</p>${grid("Model|Debit / credit|Condition|Topic", [...Object.keys(meta.kinds), ...meta.special], (k) => [esc(k), esc(meta.kinds[k]?.join(" / ") || "Additional facts required"), label(meta.gates[k] || "See model"), esc(meta.topics[k])])}<p><a target="_blank" rel="noopener" href="https://github.com/smyers6/AuditGuard/blob/website/accounting-workspace/financial/engine.py">Model inputs & calculations ↗</a></p>`,
  );
}
function ledger() {
  let entries = r.ledger
      .slice()
      .sort(
        (a, b) =>
          a.account.localeCompare(b.account) || a.date.localeCompare(b.date),
      ),
    running = new Map(
      r.opening.map((x) => [x.account, cents(x.signed_balance)]),
    );
  return grid(
    "Account|Date|Reference|#Debit|#Credit|#Running USD",
    entries.map((l) => {
      let n = (running.get(l.account) || 0n) + cents(l.debit) - cents(l.credit);
      running.set(l.account, n);
      return { ...l, balance: Number(n) / 100 };
    }),
    (l) => [
      esc(l.account),
      esc(l.date),
      ref(l.id),
      num(l.debit),
      num(l.credit),
      num(l.balance),
    ],
  );
}
const ref = (id) =>
  btn(
    id,
    () => inspect(doc().transactions.findIndex((t) => t.id === id)),
    "link",
  );
function tb(a) {
  return table("Account|Class|#Debit|#Credit", [
    ...a.unadjusted_tb.map((l) => [
      esc(l.account),
      label(l.classification),
      num(l.debit),
      num(l.credit),
    ]),
    ["<b>Total</b>", "", num(a.totals.debit), num(a.totals.credit)],
  ]);
}
const income = [
    "revenue",
    "cogs",
    "gross_profit",
    "operating_expenses",
    "operating_income",
    "other_income_net",
    "pretax_income",
    "recorded_tax_expense",
    "income_after_recorded_tax_only",
  ],
  balance = [
    "cash",
    "current_assets",
    "noncurrent_assets",
    "assets",
    "current_liabilities",
    "noncurrent_liabilities",
    "liabilities",
    "equity_including_recorded_income",
    "accounting_equation_difference",
  ];
function statements(a, b, proposal = false) {
  let part = (ks) =>
    table(
      b ? "Measure|#Baseline|#Selected|#Change" : "Measure|#USD",
      ks.map((k) => [
        label(k),
        ...(b
          ? [
              figure(k, b[k], proposal ? v : book.versions[compare]),
              figure(k, a[k], v, proposal),
              btn(
                fmt(delta(a[k], b[k])),
                () =>
                  pop(
                    label(k) + " · Change",
                    btn("Trace baseline", () =>
                      trace(k, proposal ? v : book.versions[compare]),
                    ) + btn("Trace selected", () => trace(k, v, proposal)),
                  ),
                "figure",
              ),
            ]
          : [figure(k, a[k], v)]),
      ]),
    );
  return (
    "<h3>Income statement</h3>" +
    part(income) +
    "<h3>Balance sheet</h3>" +
    part(balance)
  );
}
function compareView() {
  let left = Object.fromEntries(
      base.unadjusted_tb.map((x) => [x.account, x.signed_balance]),
    ),
    right = Object.fromEntries(
      r.unadjusted_tb.map((x) => [x.account, x.signed_balance]),
    );
  return `<label>Baseline<select id="baseline">${map(book.versions, (x, i) => `<option value="${i}" ${compare === i ? "selected" : ""}>${esc(x.name)}</option>`)}</select></label><p>Selected · ${esc(v.name)}. Signed balances are debit positive.</p>${table(
    "Trial balance|#Baseline|#Selected|#Change",
    Array.from(new Set([...Object.keys(left), ...Object.keys(right)]), (k) => [
      esc(k),
      num(left[k] || 0),
      num(right[k] || 0),
      num(delta(right[k] || 0, left[k] || 0)),
    ]),
  )}${statements(r.before, base.before)}`;
}
function tax() {
  let blocked =
    r.period.join() !== "2025-01-01,2025-12-31" ||
    r.unresolved_count ||
    r.adjustments.length ||
    r.adjusted_tb.some(
      (x) =>
        +x.signed_balance &&
        ["distribution", "cogs"].includes(x.classification),
    );
  if (blocked)
    return `<p>The TaxGuard adapter requires calendar 2025, resolved findings and confirmation of all adjustments. Distributions and COGS need separate review. Use the subscription case, inspect each proposal and apply eligible changes in sequence.</p>${btn("Open 2025 subscription case", () => sample(10), "primary")}`;
  let accounts = r.adjusted_tb.filter(
    (x) =>
      +x.signed_balance &&
      ["expense", "other_expense", "tax", "revenue", "other_income"].includes(
        x.classification,
      ),
  );
  return `<p>Confirm separate tax treatment for every account. This adapter targets the fictional 2025 domestic C corporation exercise. Unsupported categories may be escalated in TaxGuard.</p>${map(accounts, (x, i) => `<h3>${esc(x.account)} · ${fmt(x.signed_balance)}</h3>${field("Tax category", "cat" + i)}${field("Independent evidence", "proof" + i)}`)}${field("Documented estimated payments", "paid", "0")}<p>${btn(
    "Export TaxGuard files",
    async () => {
      let original = clone(doc());
      for (let h of [...v.history].reverse()) {
        let t = original.transactions.find((x) => "AJE-" + x.id === h.id);
        t.recorded = h.original;
      }
      let rep = await call("review", { doc: original });
      if (
        rep.unresolved_count ||
        JSON.stringify(rep.adjusted_tb) !== JSON.stringify(r.unadjusted_tb)
      )
        throw Error("Confirmed balances do not reconcile.");
      let tax_account_mapping = Object.fromEntries(
        accounts.map((x, i) => {
          let category = val("cat" + i),
            evidence = val("proof" + i);
          if (!category || !evidence) throw Error("Complete all mappings");
          return [
            x.account,
            { category, evidence, tax_treatment_verified: true },
          ];
        }),
      );
      if (!/^\d+(\.\d{1,2})?$/.test(val("paid")))
        throw Error("Check estimated payments");
      if (
        !confirm(
          "Confirm every adjustment, the fictional tax scope, separate supporting evidence and payments?",
        )
      )
        return;
      let confirmation = {
        ...meta.tax,
        entity_id: "FIC-AG-01",
        estimated_payments: val("paid"),
        tax_account_mapping,
        accepted_adjustment_ids: [...new Set(rep.adjustments.map((x) => x.id))],
      };
      json("review", rep);
      pop(
        "TaxGuard handoff",
        "<p>Save the separate confirmation alongside review.json for TaxGuard’s integration_demo.</p>" +
          btn(
            "Download confirmation",
            () => json("confirmation", confirmation),
            "primary",
          ),
      );
    },
    "primary",
  )}`;
}
let reviewFilter="All";
function filters(){
  const {matched,review}=tally(r.findings);
  return '<div class="filters" aria-label="Filter transactions">'+map([["All",r.findings.length],["Needs review",review],["Matched",matched]],([name,n])=>
    `<button aria-pressed="${reviewFilter===name}" data-a="${act(()=>{reviewFilter=name;render();$(".filters [aria-pressed=true]").focus({preventScroll:true})})}">${name} <b>${n}</b></button>`
  )+"</div>";
}
function view() {
  let tx = doc().transactions,
    F = r.findings,
    mat = r.materiality;
  switch (screen) {
    case "Builder": return builder();
    case "Source checks": return sourceView();
    case "Transactions": {
      const rows=tx.map((t,i)=>({...t,review:F[i]})).filter(t=>reviewFilter==="All"||(t.review.status==="NO EXCEPTION")===(reviewFilter==="Matched"));
      return (tx.length?filters():"") + (tx.length && matchMedia("(max-width:560px)").matches
        ? grid("Entry|#Debit USD", rows, (t, i) => [
            ref(t.id) + "<br>" + esc(t.date) + "<br>" + label(t.kind),
            num(t.review.amount) + '<div class="right">' + status(t.review) + "</div>",
          ])
        : tx.length
          ? grid(
              "Reference|Date|Transaction|Source|#USD|Review",
              rows,
              (t, i) => [
                ref(t.id),
                esc(t.date),
                t.kind === "cogs" ? "Cost of goods sold" : label(t.kind),
                esc(t.source),
                num(t.review.amount),
                status(t.review),
              ],
            )
          : `<div class="drop" id="empty">Drop a fictional workbook or add your first transaction. ${btn("Opening balances", opening)}</div>`);
    }
    case "General journal":
      return (
        btn("Manual journal entry", () => manual(true)) +
        grid(
          "Reference|Date|Account|#Debit|#Credit|Revision",
          tx.flatMap((t, index) =>
            t.recorded.map((l) => ({ ...l, id: t.id, date: t.date, index })),
          ),
          (l) => [
            ref(l.id),
            esc(l.date),
            esc(l.account),
            num(l.debit || 0),
            num(l.credit || 0),
            btn("Edit lines", () => editJournal(l.index), "link"),
          ],
        )
      );
    case "General ledger":
      return ledger();
    case "Chart of accounts":
      return (
        btn("Add account", () =>
          pop(
            "Add account",
            field("Name", "acct") +
              select("Category", "cls", [...new Set(Object.values(meta.coa))]) +
              btn("Save account", () => {
                let k = val("acct");
                if (!k || k in r.chart_of_accounts)
                  throw Error("Choose a unique account name");
                return change((n) => {
                  n.doc.additional_accounts ??= {};
                  n.doc.additional_accounts[k] = val("cls");
                }, "Chart");
              }),
          ),
        ) +
        grid("Account|Category", accounts(), (k) => [
          esc(k),
          label(r.chart_of_accounts[k]),
        ])
      );
    case "Trial balance":
      return (
        btn("Opening balances", opening) +
        "<h3>Selected records</h3>" +
        tb(r) +
        "<details><summary>Opening trial balance</summary>" +
        lines(r.opening) +
        "</details>"
      );
    case "GAAP review":
    case "Adjustments":
      return `<p>Open a reference to compare recorded and expected entries. Proposals never post automatically.</p>${grid(
        "Reference|Status|Finding|Risk|Review note",
        F.filter((x) => screen === "GAAP review" || x.adjustment?.length),
        (x) => [
          ref(x.id),
          status(x),
          esc(x.finding),
          esc(x.risk),
          esc(v.notes[x.id]),
        ],
      )}<h3>Confirmed in this simulation</h3>${map(v.history, (h) => "<p>" + esc(h.id) + " · " + esc(h.source) + "</p>" + lines(h.lines)) || "None"}`;
    case "Statements":
      return `<p>Select a figure to trace its source · Recorded tax only · ${r.unresolved_count} unresolved</p>${btn(
        "Reconcile",
        () =>
          pop(
            "Reconcile a statement line",
            select("Measure", "measure", [...income, ...balance]) +
              field("Reported USD", "reported") +
              btn("Calculate difference", () => {
                if (!/^-?\d+(\.\d{1,2})?$/.test(val("reported")))
                  throw Error("Enter a dollar amount");
                tell(
                  "Computed less reported · " +
                    fmt(delta(r.before[val("measure")], val("reported"))),
                );
              }),
          ),
      )} ${btn("Preview proposals", () => pop("Illustration only · includes rejected proposals", statements(r.after, r.before, true)))}${statements(r.before)}<details><summary>Cash flow & retained earnings · all proposed changes included</summary>${raw(r.cash_flow)}${raw(r.retained_earnings_illustration)}</details>`;
    case "Compare":
      return compareView();
    case "Controls & risk":
      return `<p>Illustrative materiality · Edit the example benchmark before relying on a threshold. Qualitative review remains necessary.</p><div class="pair">${field("Benchmark USD", "bm", mat.benchmark)}${field("Rate as decimal", "rate", mat.rate)}</div>${btn(
        "Recalculate",
        () =>
          change((n) => {
            n.doc.materiality_benchmark = val("bm");
            n.doc.materiality_rate = val("rate");
          }, "Risk"),
      )}${table("Overall|Performance|Clearly trivial", [[fmt(mat.overall), fmt(mat.performance), fmt(mat.clearly_trivial)]])}<h3>Journal indicators</h3>${btn(
        "Systematic sample",
        () => {
          let k = Number(
            prompt("Select every nth entry starting with the first", "3"),
          );
          if (!Number.isInteger(k) || k < 1)
            throw Error("Use a positive interval");
          pop(
            "Nonstatistical sample · no population inference",
            grid(
              "Reference|Source",
              tx.filter((_, i) => i % k === 0),
              (x) => [ref(x.id), esc(x.source)],
            ),
          );
        },
      )}${grid("Reference|Indicators|Assertions", r.journal_risks, (x, i) => [ref(x.id), esc(x.indicators.join(", ") || "None flagged"), esc(F[i]?.assertions.join(", "))])}`;
    case "Accounts payable":
      return `<p>Separate invoice checks. No payments or ledger postings. Use AuditGuard AP JSON.</p><div class="actions">${btn("Run synthetic invoice set", () => ap())}${pick("Review AP JSON", ap, ".json")}</div>${grid(
        "Invoice|Vendor|Decision|Exceptions",
        v.ap,
        (x, i) => [
          btn(
            x.invoice_id,
            () =>
              pop(
                x.invoice_id,
                table(
                  "Control|Outcome|Expected",
                  x.checks.map((c) => [
                    esc(c.control),
                    esc(c.outcome),
                    esc(c.expected),
                  ]),
                ) + raw(x),
              ),
            "link",
          ),
          esc(x.vendor_id),
          esc(x.status),
          esc(x.exception_codes.join(", ")),
        ],
      )}`;
    case "Workpapers":
      return `<p>Workbook shows selected records as unadjusted and all remaining engine proposals as illustrative, including rejected items. Use the selected trial balance for confirmed figures.</p><div class="actions">${btn(
        "Download Excel",
        async () =>
          download(
            "financial_workpaper.xlsx",
            Uint8Array.from(
              atob(
                await call("xlsx", {
                  doc: doc(),
                  version: v.name,
                  notes: v.notes,
                  history: v.history,
                  ap: v.ap,
                }),
              ),
              (c) => c.charCodeAt(0),
            ),
          ),
        "primary",
      )}${btn("Trial balance JSON", () => json("trial-balance", r.unadjusted_tb))}${btn("Review JSON", () => json("review", r))}${btn("Engagement backup", () => json("engagement", book))}</div>${tb(r)}`;
    case "Evidence":
      return `<p>Attach fictional evidence by reference. Files remain opaque and are never executed or previewed.</p>${select(
        "Transaction",
        "evid",
        tx.map((t) => t.id),
      )}${pick(
        "Attach file",
        async (f) => {
          if (!/^[-\w. ]+\.(?:pdf|png|jpg|txt)$/i.test(f.name))
            throw Error("Use a simple filename and PDF, PNG, JPG or TXT");
          let id = val("evid");
          if (!id) throw Error("Select a transaction");
          let data = await bytes(f);
          await change(
            (n) => n.files.push({ id, name: f.name, data }),
            "Evidence",
          );
        },
        ".pdf,.png,.jpg,.txt",
      )}${table(
        "Reference|File|Action",
        v.files.map((x) => [
          ref(x.id),
          esc(x.name),
          btn("Download", () =>
            download(
              "evidence-" + x.name.replace(/[^\w.-]/g, "_"),
              Uint8Array.from(atob(x.data), (c) => c.charCodeAt(0)),
            ),
          ),
        ]),
      )}`;
    case "TaxGuard":
      return tax();
    case "Version history":
      return table(
        "Version|Parent|Records|Action",
        book.versions.map((x, i) => [
          esc(x.name),
          esc(book.versions[x.parent]?.name || "—"),
          x.doc.transactions.length,
          btn("Open", () => openBook(book, i)),
        ]),
      );
  }
}
async function ap(f) {
  if (f?.size > 4000000) throw Error("4 MB maximum");
  let results = await call("ap", { text: f ? await f.text() : null });
  await change((n) => (n.ap = results), "AP");
}
function status(f) {
  return f.status === "NO EXCEPTION"
    ? '<span class="ok">✓ Matched</span>'
    : `<span class="warn">${f.status === "PROPOSED ADJUSTMENT" ? "Review before applying" : f.status==="HOLD"?"Hold for evidence":f.status==="ESCALATE"?"Escalate before posting":esc(f.status)}</span>`;
}
matchMedia("(max-width:560px)").onchange = () => {
  if (book && !modal.open && !dirtyPlan()) render();
};
function render() {
  const leaving = !!book && document.body.classList.contains("landing");
  storyContext?.revert();
  storyContext = null;

  document.body.classList.toggle("landing", !book);
  if (leaving || !book) window.scrollTo(0, 0);

  document.body.classList.remove("expanded");
  modal.close();
  handlers = [];
  root.innerHTML =
    header() +
    (book
      ? `<div class="workspace"><nav>${map(nav, (s, i) => ([0, 5, 9, 14].includes(i) ? "<small>" + { 0: "BOOKS", 5: "REVIEW", 9: "REPORTS", 14: "ENGAGEMENT" }[i] + "</small>" : "") + btn(s, () => go(s), s === screen ? "active" : ""))}${btn("Methodology", method)}</nav><div class="compactNav"><select id="jumpPage" aria-label="Workspace section">${opts([...nav,"Methodology"],screen)}</select></div><main>
 <div class="tabs">${map(book.versions, (x, i) => btn(x.name, () => openBook(book, i, screen), x === v ? "selected" : ""))}${btn("+ Version", fork)}</div>
 ${
   guide
     ? `<aside>Walkthrough · Add a cash sale, confirm it, then inspect the ledger. Open Adjustments, review a correction and apply it to compare versions. Run invoice checks and download Excel. For TaxGuard, switch to the 2025 sample. ${btn(
         "End tour",
         () => {
           guide = false;
           render();
         },
         "link",
       )}</aside>`
     : ""
 }
 <div class="row"><div><small>${esc(doc().period_start)} — ${esc(doc().period_end)} &nbsp; / &nbsp; USD</small><h2>${screen}</h2></div><div class="actions">${btn("Import records", imports)}${btn("+ Add transaction", () => manual(), "primary")}</div></div>
 ${screen==="Statements"&&Object.keys(planOf().values).length?'<aside>These reports cover posted ledger activity. Open Builder for the combined statements with base inputs.</aside>':""}
 <div class="strip">${map(
   [
     ["Transactions", r.findings.length],
     ["Trial balance · debits", fmt(r.totals.debit)],
     ["Trial balance · credits", fmt(r.totals.credit)],
     [
       "Open proposals",
       r.differences.filter(
         (f) => v.notes[f.id]?.startsWith?.("Rejected") !== true,
       ).length,
     ],
   ],
   ([k, x]) => `<div>${k}<strong>${x}</strong></div>`,
 )}</div>
 ${view()}<footer>Educational simulation · Fictional records only · No assurance or actual posting</footer></main></div>`
      : home());
  if (book) {
    $("#jumpPage").onchange=e=>{if(dirtyPlan()){e.target.value=screen;tell("Save your version first.");return;}const target=e.target.value;if(target==="Methodology"){e.target.value=screen;method()}else go(target)}
    $("#switcher").onchange = (e) => dirtyPlan()?(e.target.value=books.indexOf(book),tell("Save your version first.")):
      safe(() => openBook(books[e.target.value]));
    if ($("#baseline"))
      $("#baseline").onchange = (e) =>
        safe(() => {
          compare = +e.target.value;
          return openBook(book, book.current, "Compare");
        });
    if(screen==="Builder"){paintStudio();window.scrollTo(0,0)}
    drop("empty", parseFile);
    $(".selected")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  } else {
    storytelling();
    drop("landingDrop", (f) => create(f));
  }
}
async function init() {
  const result = call("init");
  try {
    db = await new Promise((ok, no) => {
      let req = indexedDB.open("auditguard-local-v1", 1);
      req.onupgradeneeded = () => req.result.createObjectStore("engagements");
      req.onerror = no;
      req.onsuccess = () => ok(req.result);
    });
    let existing = await storeBooks(true);
    if (existing) {
      saved = true;
      books = existing;
    }
  } catch {}
  meta = await result;
  render();
  if (books.length) library();
}
document.addEventListener("dragover", (e) => {
  if (e.dataTransfer.types.includes("Files")) e.preventDefault();
});
document.addEventListener("drop", (e) => {
  if (e.defaultPrevented || !e.dataTransfer.files.length) return;
  e.preventDefault();
  if(dirtyPlan()){tell("Save a version before uploading.");return;}
  if (!modal.open)
    safe(() =>
      book
        ? parseFile(e.dataTransfer.files[0])
        : create(e.dataTransfer.files[0]),
    );
});
init().catch((e) => (root.textContent = "Unable to start · " + e.message));
