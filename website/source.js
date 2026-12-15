function sourceResults(src, saved = false) {
  const a = src.result;
  return `<div class="sourceResults">${src.originalText ? "<details><summary>Original PDF extraction</summary><pre>"+esc(src.originalText)+"</pre></details>" : ""}<small>${esc(src.name)} · ${esc(src.title)} · USD scale × ${esc(a.scale)}</small><h3>${a.checks} checks run · ${a.issues.length} items to review</h3>
 ${!a.checks ? "<p>No supported numerical comparisons found. Inspect labels and source text manually.</p>" : ""}
 ${
   a.issues.length
     ? table(
         "Source|Priority|Finding",
         a.issues.map((i) => [esc(i.ref), esc(i.level), esc(i.message)]),
       )
     : ""
 }
 ${
   !saved
     ? btn(
         "Save source review",
         () =>
           change(
             (n) => {
               n.reports ??= [];
               n.reports.push(src);
             },
             "Review",
             "Source checks",
             true,
           ),
         "primary",
       )
     : ""
 }
 ${btn("Print / PDF", () => window.print())}
 ${map(Object.keys(a.inputs || {}), (y) => btn("Map " + y + " to builder", () => mapPeriod(src, y)))}
 ${src.journals ? btn("Validate journal groups", () => validate(src.journals), "primary") : ""}
 ${
   a.journal.length
     ? btn("Review as opening balances", () => {
         opening();
         $("#rows").innerHTML = map(a.journal, line);
       })
     : ""
 }
 ${a.notes.length ? "<h3>Transaction evidence</h3><p>Drafts assume the indicated USD scale. Verify timing and avoid posting activity already included in reported balances.</p>" : ""}
 ${map(a.notes, (x) => `<details><summary>${esc(x.ref)} · ${esc(x.text)}</summary><p>${esc(x.question)}</p>${x.lines.length ? lines(x.lines) + btn("Review draft", () => manual(true, null, { ...x, ref: src.title + " " + x.ref }), "primary") : "No supported draft. Review manually."}</details>`)}
 ${
   saved
     ? `<details><summary>Reviewed source rows</summary>${table(
         "Reference|Values",
         src.rows.map((r, i) => [
           esc(src.loc.rows[i]),
           r
             .map((x, j) =>
               x == null ? "" : esc(src.loc.columns[j]) + " " + esc(x),
             )
             .join(" "),
         ]),
       )}</details>`
     : ""
 }</div>`;
}
function sourceView() {
  return (v.reports || []).length
    ? map([...v.reports].reverse(), (src) => sourceResults(src, true))
    : '<div class="drop">Import a statement or supporting document to review it here.</div>';
}
function scheduleType(data, loc) {
  const header = data[0].map((x) =>
    String(x || "")
      .toLowerCase()
      .trim(),
  );
  if (header.includes("kind")) return "";
  const text = data.slice(0, 25).flat().join(" ");
  if (
    /balance sheet|income statement|cash flow|statement of (operations|financial position|earnings)|total assets|net income|annual transactions/i.test(
      text,
    )
  )
    return "Financial statements";
  if (/\bdebit\b/i.test(text) && /\bcredit\b/i.test(text))
    return /\bdate\b/i.test(text) ? "General journal" : "Trial balance";
  if (
    data.some((row) =>
      row.some((v) => typeof v === "string" && /\$\s*\d/.test(v)),
    )
  )
    return "Written transactions";
  return loc.percent?.length || data[0].filter((x) => x != null).length <= 1
    ? "Supporting schedule"
    : "";
}
async function runSource(name, title, rows, loc, cells, originalText) {
  const result = await call("sourceReview", {
    rows,
    loc,
    cells,
    scale: +($("#sourceScale")?.value || 1),
  });
  const src = { name, title, rows, loc, cells, result, originalText };
  const keys = rows[0].map((x) =>
    String(x ?? "")
      .trim()
      .toLowerCase(),
  );
  if (
    ["date", "account", "id", "debit", "credit"].every((x) => keys.includes(x))
  ) {
    const grouped = new Map();
    rows.slice(1).forEach((row, i) => {
      const rec = Object.fromEntries(keys.map((k, j) => [k, row[j]]));
      if (
        !rec.id &&
        !rec.date &&
        (!rec.account || /^total$/i.test(rec.account))
      )
        return;
      const key = String(rec.id || "row" + loc.rows[i + 1]);
      if (!grouped.has(key))
        grouped.set(key, {
          id: key,
          source: rec.source || title + " / " + key,
          kind: "manual",
          date: rec.date,
          recorded: [],
          origin: {
            row: loc.rows[i + 1],
            headers: rows[0],
            values: row,
            columns: loc.columns,
            cells: [],
            edits: [],
            lineRows: [],
          },
        });
      const t = grouped.get(key);
      if (t.date !== rec.date || (rec.source && t.source !== rec.source))
        t.source_error = "Conflicting dates or source references";
      t.origin.lineRows.push({ row: loc.rows[i + 1], values: row });
      t.recorded.push({
        account: rec.account,
        debit: rec.debit || "0",
        credit: rec.credit || "0",
      });
    });
    if (grouped.size) src.journals = [...grouped.values()];
  }
  const target = $("#findSource");
  target.innerHTML = sourceResults(src);
  target.scrollIntoView({ block: "start" });
}
const blobScript = (s) =>
  URL.createObjectURL(new Blob([s], { type: "text/javascript" }));
async function parsePdf(f) {
  if (f.size > 20000000) throw Error("PDF exceeds 20 MB.");
  pop("Review PDF", '<p id="pdfProgress">Reading pages on this device…</p>');
  modal.classList.add("wide");
  const load = async (key) => import(blobScript(decode64(pdfFiles[key])));
  globalThis.pdfjsWorker ??= await load("worker");
  const pdf = await load("lib");
  pdf.GlobalWorkerOptions.workerSrc = blobScript(decode64(pdfFiles.worker));
  const file = await pdf.getDocument({
    data: new Uint8Array(await f.arrayBuffer()),
    isEvalSupported: false,
    useSystemFonts: true,
  }).promise;
  let ocr;
  async function show(n) {
    const page = await file.getPage(n),
      size = page.getViewport({ scale: 1 });
    const viewport = page.getViewport({
      scale: Math.min(2, 2200 / Math.max(size.width, size.height)),
    });
    const canvas = document.createElement("canvas");
    canvas.width = viewport.width;
    canvas.height = viewport.height;
    await page.render({ canvasContext: canvas.getContext("2d"), viewport })
      .promise;
    let lines = [],
      quality = "Embedded text · verify column alignment";
    const items = (await page.getTextContent()).items.filter((x) =>
      x.str?.trim(),
    );
    if (items.length) {
      const buckets = new Map();
      for (let i of items) {
        let y = Math.round(i.transform[5] / 3);
        if (!buckets.has(y)) buckets.set(y, []);
        buckets.get(y).push(i);
      }
      lines = [...buckets.keys()]
        .sort((a, b) => b - a)
        .map((y) =>
          buckets
            .get(y)
            .sort((a, b) => a.transform[4] - b.transform[4])
            .map((i) => i.str)
            .join(" "),
        );
    } else {
      if (!ocr) {
        const code =
          new TextDecoder().decode(decode64(pdfFiles.core)) +
          "\n;const nativeFetch=self.fetch.bind(self);self.fetch=async u=>String(u).startsWith('data:')?nativeFetch(u):new Response(Uint8Array.from(atob('" +
          pdfFiles.eng +
          "'),c=>c.charCodeAt(0)));\n";
        ocr = await Tesseract.createWorker("eng", 1, {
          workerPath: blobScript(
            [code].join("") + new TextDecoder().decode(decode64(pdfFiles.ocr)),
          ),
          workerBlobURL: false,
          cacheMethod: "none",
          langPath: "https://offline.invalid",
        });
      }
      const result = (await ocr.recognize(canvas)).data;
      lines = result.text.split("\n").filter((x) => x.trim());
      quality =
        "English OCR · " +
        Math.round(result.confidence) +
        "% page confidence · verify every amount";
    }
    const title = "Page " + n;
    modal.innerHTML = `<div class="row"><h2>Review PDF</h2>${btn("Close", () => modal.close())}</div><div class="tools">${n > 1 ? btn("Previous page", () => show(n - 1)) : ""}${title} of ${file.numPages} ${n < file.numPages ? btn("Next page", () => show(n + 1)) : ""}${btn(
      "Validate records",
      async () => {
        if (!items.length && !$("#checkedOCR").checked)
          throw Error(
            "Compare the scanned numbers with the page and confirm them first.",
          );
        const rows = $("#pdfText")
          .value.split("\n")
          .filter((s) => s.trim())
          .map((line) => {
            const match = line.match(
              /^(.+?)\s+((?:\(?-?\$?[\d,.]+\)?(?:\s+|$))+)$/,
            );
            return match ? [match[1], ...match[2].trim().split(/\s+/)] : [line];
          });
        if (!rows.length)
          throw Error(
            "No text available. Enter the source lines before validating.",
          );
        const loc = {
          columns: Array.from(
            { length: Math.max(1, ...rows.map((r) => r.length)) },
            (_, i) => (i ? "C" + i + " · L" : "L"),
          ),
          rows: rows.map((_, i) => i + 1),
        };
        await runSource(f.name, title, rows, loc, [], lines.join("\n"));
      },
      "primary",
    )}</div><p>${quality}. Review one page at a time. Put the statement name and years on the first line for comparisons.</p>${!items.length ? '<label><input type="checkbox" id="checkedOCR"> I compared the extracted numbers and column spacing with the scan.</label>' : ""}<div class="pair"><div id="pageImage"></div><textarea id="pdfText" aria-label="Page text">${esc(lines.join("\n"))}</textarea></div><div id="findSource"></div><div id="err" role="alert"></div>`;
    $("#pageImage").append(canvas);
    modal.scrollTop = 0;
  }
  modal.addEventListener(
    "close",
    () => {
      ocr?.terminate();
      file.destroy();
    },
    { once: true },
  );
  await show(1);
}
function mapPeriod(src, year) {
  const a = src.result,
    fields = a.inputs[year];
  if (![1, 1000, 1000000].includes(a.scale))
    throw Error(
      "Convert this schedule to dollars, thousands or millions before mapping.",
    );
  pop(
    "Check " + year + " inputs",
    `<p>USD × ${a.scale}. Starting a separate statement version preserves the source. It excludes existing ledger transactions and opening balances to avoid counting them twice. Check each sign and amount. Missing lines stay blank. Totals recalculate from selected inputs.</p>
 ${table(
   "Cell|Source|Builder|#Amount",
   Object.entries(fields).map(([k, x], i) => [
     esc(x.ref),
     esc(x.label),
     esc(k),
     `<input aria-label="${esc(k)}" id="mapped${i}" value="${esc(x.value)}">`,
   ]),
 )}
 ${btn(
   "Create statement version",
   () =>
     change(
       async (n) => {
         n.doc.transactions = [];
         n.doc.opening_balances = {};
         n.notes = {};
         n.history = [];
         n.ap = [];
         n.files = [];
         n.doc.period_start = year + "-01-01";
         n.doc.period_end = year + "-12-31";
         const profile = planOf().profile;
         n.doc.additional_accounts = {
           ...profileData(profile, "Detailed"),
           ...n.doc.additional_accounts,
         };
         n.reports = [src];
         n.plan = {
           profile,
           method: "Indirect",
           detail: "Detailed",
           scale: a.scale,
           source: src.name + " / " + src.title,
           origins: fields,
           values: {},
         };
         Object.keys(fields).forEach((k, i) => {
           if (val("mapped" + i)) n.plan.values[k] = val("mapped" + i);
         });
         await call("studio", { doc: n.doc, plan: n.plan });
       },
       "FY " + year,
       "Builder",
       true,
     ),
   "primary",
 )}`,
  );
  modal.classList.add("wide");
}
function fromTemplate(sheets, positions, audit, file) {
  const keys = ["Income", "Balance", "Cash flows"];
  if (
    !keys.every(
      (k) =>
        sheets[k]?.[3]?.[1] === "Base input" && sheets[k][3][2] === "Ledger",
    )
  )
    return "";
  return btn(
    "Load template inputs",
    async () => {
      const next = {
        ...planOf(),
        values: {},
        origins: {},
        detail: "Detailed",
        source: file,
        scale: Number(
          String(sheets.Income[1][0]).match(/(\d+) per unit/)?.[1] || 1,
        ),
      };
      const data = clone(doc());
      data.additional_accounts = {
        ...profileData(next.profile, "Detailed"),
        ...data.additional_accounts,
      };
      const m = await call("studio", { doc: data, plan: next });
      const valid = new Set(m.rows.filter((x) => !x.terms).map((x) => x.name));
      for (const key of keys) {
        const loc = positions[key],
          sheet = sheets[key];
        for (let i = 4; i < sheet.length; i++) {
          const [k, val, ledger] = sheet[i],
            ref = key + "!B" + loc.rows[i];
          if (ledger != null && ledger !== "")
            throw Error(
              "This workbook includes posted activity. Import its Journal sheet separately and avoid counting its ledger twice.",
            );
          if (
            audit[key].some(
              (c) => c.row === loc.rows[i] && c.column === 1 && c.problem,
            )
          )
            throw Error("Check saved formula result at " + ref);
          if (val == null || val === "") continue;
          if (!valid.has(k))
            throw Error(
              "Check " +
                ref +
                " and the selected industry or cash method for " +
                k +
                ". Only input accounts may be loaded.",
            );
          next.values[k] = String(val);
          next.origins[k] = { ref, value: val, label: k };
        }
      }
      await call("studio", { doc: data, plan: next });
      pop(
        "Review base inputs",
        `<p>${Object.keys(next.values).length} accounts · USD × ${next.scale}. Includes the current engagement ledger separately. A new version will replace its base inputs.</p>${table(
          "Reference|Account|#Value",
          Object.entries(next.origins).map(([k, x]) => [
            esc(x.ref),
            esc(k),
            esc(x.value),
          ]),
        )}${btn(
          "Apply template inputs",
          () =>
            change(
              (n) => {
                n.plan = next;
                n.doc = data;
              },
              "Imported template",
              "Builder",
              true,
            ),
          "primary",
        )}`,
      );
    },
    "primary",
  );
}
