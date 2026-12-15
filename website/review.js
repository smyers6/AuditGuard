async function parseFile(f) {
  if(/\.pdf$/i.test(f.name))return parsePdf(f);
  const { sheets, audit, positions } = await call("parse", {
    name: f.name,
    raw: await bytes(f),
  });
  const titles = Object.keys(sheets),
    edits = new Map();
  if (!titles.length) throw Error("No worksheets");
  pop(
    "Review import",
    fromTemplate(sheets,positions,audit,f.name)+select("Worksheet", "sheet", titles) + '<div id="mapping"></div>',
  );
  modal.classList.add("wide");
  $("#sheet").value = titles.find(name=>sheets[name].length>1) || titles[0];
  function draw() {
    const title = $("#sheet").value,
      [h, ...rows] = sheets[title],
      cells = audit[title] || [],
      errors = cells.filter((c) => c.problem);
    const location = positions[title] || {};
    const sourceRow = i => location.rows?.[i+1] ?? i+2;
    let mount = $("#mapping");
    if (!h?.length || h.length > 40 || rows.length > 10000) {
      mount.textContent =
        "Empty or oversized sheet. Select a sheet with up to 40 columns and 10,000 data rows.";
      return;
    }
    const keys = h.map((x, i) => String(x ?? ("Column " + (location.columns?.[i] ?? i+1))).trim());
    const names = keys.map((k, i) =>
      keys.indexOf(k) === i ? k : k + " [" + (i + 1) + "]",
    );
    const byRow = new Map();
    for (let c of cells) {
      if (!byRow.has(c.row)) byRow.set(c.row, []);
      byRow.get(c.row).push(c);
    }
    if (!edits.has(title)) edits.set(title, new Map());
    const changed = edits.get(title);
    const original=sheets[title],type=scheduleType(original,location)
    const loc=location.columns?location:{columns:names.map((_,i)=>"C"+(i+1)+" · R"),rows:original.map((_,i)=>i+1)}
    const report = type ? reportPreview(original, loc, cells)||table("Source|Original values",original.slice(0,100).map((row,i)=>[esc(loc.rows[i]),esc(row.join(" · "))])):"";
    const action=()=>runSource(f.name,title,original,loc,cells)
    let page = 0;
    const get = (i, j) =>
      changed.has(i + ":" + j) ? changed.get(i + ":" + j) : rows[i][j];
    mount.innerHTML = `${report ? `<h3>${type}</h3><div class="tools">${btn("Validate records",action,"primary")}${select("USD per unit if unspecified","sourceScale",["1","1000","1000000"])}</div><p>Checks use original saved values. Transaction mapping edits are separate.</p><div id="findSource"></div>${report}<details class="sourceMapping"><summary>Map as transactions instead</summary>` : ""}<div class="row"><p>${rows.length} data rows · ${names.length} columns · ${cells.filter((x) => x.formula).length} formulas · ${errors.length} cells to check</p></div>
   ${cells.length ? `<aside>Using the last results saved by Excel. They can be stale. Recalculate and save in Excel to refresh them. Rows with missing or erroneous mapped results need a replacement. Editing other cells here does not recalculate formulas.</aside><details ${errors.length ? "open" : ""}><summary>Inspect formulas & errors</summary>${grid("Cell|Formula|Saved value|Status", [...errors, ...cells.filter((c) => !c.problem)], (c) => [esc(c.cell), esc(c.formula), esc(c.value ?? "—"), esc(c.problem || "Saved")])}</details>` : ""}
   <div class="row"><h3>Edit import copy</h3><span id="count"></span></div><div id="sheetgrid"></div><details><summary>Map transaction fields</summary><div class="mapfields">${map(
     columns,
     (k) =>
       select(
         label(k),
         "col" + k,
         ["", ...names],
         names.find((x) => x.toLowerCase() === k),
       ),
   )}</div></details>
   ${btn(
     report?"Validate mapped ledger":"Validate records",
     async () => {
       const mapped = columns
         .map((k) => [k, names.indexOf($("#col" + k).value)])
         .filter((x) => x[1] >= 0);
       if(!["id","kind","date","source"].every(k=>mapped.some(([a])=>k===a))){
         if(type)return action()
         throw Error("Choose ID, date, kind and source in Column mapping, or review this sheet as a report.")
       }
       const recs = rows.map((row, i) => {
         let t = Object.fromEntries(mapped.map(([k, j]) => [k, get(i, j)]));
         t.batch = f.name + " / " + title;
         let formulas = (byRow.get(sourceRow(i)) || []).map((c) =>
           changed.has(i + ":" + c.column)
             ? { ...c, override: get(i, c.column) }
             : c,
         );
         let issues = formulas.filter(
           (c) =>
             c.problem &&
             mapped.some(([, j]) => j === c.column) &&
             !String(c.override ?? "").trim(),
         );
         if (issues.length)
           t.source_error = issues
             .map((x) => x.cell + " " + x.problem)
             .join(", ");
         t.origin = {
           row: sourceRow(i),
           columns: location.columns,
           headers: h,
           values: row,
           cells: formulas,
           edits: names.flatMap((k, j) =>
             changed.has(i + ":" + j) ? [{ column: k, value: get(i, j) }] : [],
           ),
         };
         return t;
       });
       await validate(recs);
     },
     "primary",
   )}${report?"</details>":""}`;
    const mapping = mount.querySelector(".mapfields").parentElement;
    const required = ["id", "date", "kind", "source"];
    function updateMappingCount() {
      const count = columns.filter(k => $("#col" + k).value).length;
      mapping.querySelector("summary").textContent = "Column mapping · " + count + " matched";
    }
    mapping.onchange = updateMappingCount;
    updateMappingCount();
    mapping.open = required.some(k=>!$("#col"+k).value);
    function paint() {
      const start = page * 20;
      $("#count").textContent = rows.length
        ? `Rows ${sourceRow(start)}–${sourceRow(Math.min(rows.length-1,start+19))}`
        : "No data rows";
      $("#sheetgrid").innerHTML =
        table(
          "Row|" + names.map((k) => k.replaceAll("|", " ")).join("|"),
          rows.slice(start, start + 20).map((row, index) => {
            let i = start + index;
            return [
              sourceRow(i),
              ...names.map((k, j) => {
                let cell = (byRow.get(sourceRow(i)) || []).find((x) => x.column === j),
                  v = get(i, j);
                return `<input class="sheetcell ${cell?.problem ? "bad" : cell ? "formula" : ""}" aria-label="${esc(k)} row ${sourceRow(i)}" title="${esc(cell?.formula || k)}" data-cell="${i}:${j}" placeholder="${esc(cell?.problem || "")}" value="${esc(typeof v === "object" && v !== null ? JSON.stringify(v) : v)}">`;
              }),
            ];
          }),
        ) +
        `<div class="actions">${
          page
            ? btn("Previous rows", () => {
                page--;
                paint();
              })
            : ""
        }${
          start + 20 < rows.length
            ? btn("Next rows", () => {
                page++;
                paint();
              })
            : ""
        }${btn(
          "Reset edits",
          () => {
            changed.clear();
            paint();
          },
          "link",
        )}</div>`;
      $("#sheetgrid").oninput = (e) => {
        if (e.target.dataset.cell) {
          changed.set(e.target.dataset.cell, e.target.value);
          e.target.classList.add("edited");
        }
      };
    }
    if(!report)mount.insertAdjacentHTML("afterbegin",'<div id="findSource"></div>'+btn("Review as a report",action,"link"))
    paint();
  }
  $("#sheet").onchange = draw;
  draw();
}
function sourceRecord(t, version) {
  const origin = t.origin;
  let files = (version.files || []).filter((x) => x.id === t.id);
  return `<details class="source"><summary>Supporting record · ${esc(t.source)}</summary>
 ${
   origin
     ? `<p>${esc(t.batch)} · Row ${esc(origin.row)}</p>${table(
         "Column|Original value",
         origin.headers.map((k, i) => [
           esc(origin.columns?.[i] ? origin.columns[i]+" · "+(k??"") : k),
           esc(
             typeof origin.values[i] === "object"
               ? JSON.stringify(origin.values[i])
               : origin.values[i],
           ),
         ]),
       )}
 ${
   origin.cells.length
     ? table(
         "Cell|Original formula|Saved result|Override",
         origin.cells.map((c) => [
           esc(c.cell),
           esc(c.formula),
           esc(c.problem || c.value),
           esc(c.override ?? "—"),
         ]),
       )
     : ""
 }
 ${origin.lineRows?.length?raw(origin.lineRows):""}
 ${origin.edits.length ? "<h3>Import edits</h3>" + raw(origin.edits) : ""}`
     : raw({
         reference: t.source,
         description: t.description,
         date: t.date,
         facts: t.facts,
         original:
           version.history.find((h) => h.id === "AJE-" + t.id)?.original ||
           t.recorded,
       })
 }
 ${t.revisions?.length ? "<h3>Journal revisions</h3>" + raw(t.revisions) : ""}
 ${map(files, (x) => btn("Download " + x.name, () => download("evidence-" + x.name.replace(/[^\w.-]/g, "_"), decode64(x.data))))}</details>`;
}
function figure(key, amount, version, proposed = false) {
  return btn(fmt(amount), () => trace(key, version, proposed), "figure");
}
async function trace(key, version, proposed = false) {
  const data = await call("trace", {
    measure: key,
    doc: version.doc,
    proposed,
  });
  pop(
    label(key),
    `<small>${esc(version.name)} · ${proposed ? "All proposals" : "Selected books"}</small><div class="traceTotal">$${fmt(data.amount)}</div><p>Account contributions reconcile to this figure. Expand an account to inspect its journal lines and original evidence.</p>${
      map(
        data.accounts,
        (a) =>
          `<details class="trace" ${data.accounts.length === 1 ? "open" : ""}><summary>${esc(a.account)} <b>${fmt(a.amount)}</b></summary><p>Signed opening balance · ${fmt(a.opening)} &nbsp; / &nbsp; Statement multiplier · ${esc(a.weight)}</p>${table(
            "Journal|Date|#Debit|#Credit|Source",
            a.postings.map((l) => {
              let t = version.doc.transactions[l.index];
              return [
                btn(
                  (l.proposal ? "AJE-" : "") + t.id,
                  () => {
                    pop(
                      t.id + " · " + t.kind,
                      `${btn("← Back to figure", () => trace(key, version, proposed), "link")}<h3>${esc(t.source)} · ${esc(t.date)}</h3>${lines(t.recorded)}${l.proposal ? "<h3>Proposed movement</h3>" + lines(a.postings.filter((x) => x.index === l.index && x.proposal)) : ""}${sourceRecord(t, version)}${version === v ? btn("Inspect review finding", () => inspect(l.index), "primary") : ""}`,
                    );
                    $(".source").open = true;
                  },
                  "link",
                ),
                esc(t.date),
                num(l.debit || 0),
                num(l.credit || 0),
                esc(t.source),
              ];
            }),
          )}</details>`,
      ) || "No contributing account activity."
    }`,
  );
}
function journalTotals() {
  let box = $("#rows");
  if (!box) return;
  box.insertAdjacentHTML(
    "afterend",
    '<div id="livebalance" aria-live="polite"></div>',
  );
  function calc() {
    let n = $("#livebalance");
    if (!n) return;
    let d = 0n,
      c = 0n;
    for (let l of readLines()) {
      if (![l.debit, l.credit].every((x) => /^\d+(\.\d{0,2})?$/.test(x))) {
        n.textContent = "Enter nonnegative amounts to two decimal places.";
        return;
      }
      d += cents(l.debit);
      c += cents(l.credit);
    }
    n.textContent = `Debit ${fmt(Number(d) / 100)}   ·   Credit ${fmt(Number(c) / 100)}   ·   ${d === c && d > 0 ? "Balanced" : "Difference " + fmt(Number(d - c) / 100)}`;
    n.className = d === c && d > 0 ? "ok" : "warn";
  }
  box.oninput = calc;
  new MutationObserver(calc).observe(box, { childList: true });
  calc();
}

function editJournal(i) {
  const t = doc().transactions[i];
  if (v.history.some((h) => h.id === "AJE-" + t.id))
    throw Error("Open the parent version to revise a corrected entry.");
  pop(
    "Edit recorded lines · " + t.id,
    `<p>Source ${esc(t.source)} · Keep the original facts for comparison. These changes create a separate version.</p>${accountRows(t.recorded.length ? t.recorded : [{ account: "Cash" }, { account: "Revenue" }])}${field("Reason for the change", "reason")}${btn(
      "Review revised journal",
      async () => {
        const rec = readLines(),
          reason = val("reason");
        if (!reason) throw Error("Enter a reason for the revision.");
        const revised = clone(doc());
        revised.transactions[i].recorded = rec;
        if (!rec.length) throw Error("Enter at least two balanced lines.");
        const check = await call("review", { doc: revised });
        pop(
          "Confirm journal revision",
          `<h3>Original</h3>${lines(t.recorded)}<h3>Revised</h3>${lines(rec)}<p>${esc(check.findings[i].status)} · ${esc(check.findings[i].finding)}</p>${btn(
            "Save as new version",
            async () => {
              compare = book.current;
              await change(
                (n) => {
                  const entry = n.doc.transactions[i];
                  entry.revisions = [
                    ...(entry.revisions || []),
                    { reason, original: entry.recorded },
                  ];
                  entry.recorded = rec;
                  entry.manual = true;
                },
                "Revised",
                "Compare",
                true,
              );
            },
            "primary",
          )}`,
        );
      },
      "primary",
    )}`,
  );
}
