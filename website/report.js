// Read the source independently of transaction mapping. Never post narrative amounts.
function reportPreview(rows, loc, cells) {
  if (!loc.columns || !rows.length || rows.length > 500) return "";
  const isYear = (x) => Number.isInteger(x) && x >= 1900 && x <= 2200;
  const section = (x) =>
    typeof x === "string" &&
    /balance sheet|income statement|cash flow statement|annual transactions/i.test(
      x,
    );
  if (!rows.some((row) => row.some(section)) && !loc.percent?.length) return "";
  const coords = (i, j) => loc.columns[j] + loc.rows[i];
  const percent = new Set(loc.percent);
  const formula = new Map(cells.map((c) => [c.cell, c]));
  let numeric = 0,
    statements = [],
    notes = [],
    rest = [];
  const cell = (i, j) => {
    const value = rows[i][j],
      ref = coords(i, j),
      c = formula.get(ref);
    if ((value == null || value === "") && !c) return "";
    const isNum = typeof value === "number";
    if (isNum) numeric++;
    let display = isNum
      ? value.toLocaleString("en-US", {
          maximumFractionDigits: 15,
          style: percent.has(ref) ? "percent" : "decimal",
        })
      : String(value ?? "");
    const content = esc(c?.problem || display).replace(
      /(\$\s*\d[\d,]*(?:\.\d+)?|\b\d+(?:\.\d+)?%|\b\d{1,3}(?:,\d{3})+\b)/g,
      (m) => (isNum ? m : "<mark>" + m + "</mark>"),
    );
    const text = `<span data-ref="${ref}" ${isNum ? 'data-number="' + value + '"' : ""}><small>${ref}</small> ${content}</span>`;
    return isNum || c
      ? `<details><summary>${text}</summary>Saved value · ${esc(value ?? "Unavailable")}${c?.formula ? "<br>" + esc(c.formula) : ""}</details>`
      : text;
  };
  const used = new Set();
  for (let i = 0; i < rows.length; i++) {
    rows[i].forEach((heading, j) => {
      if (!section(heading)) return;
      let end = j + 1;
      while (end < rows[i].length && isYear(rows[i][end])) end++;
      if (end === j + 1) return;
      const data = [];
      for (let r = i + 1; r < rows.length; r++) {
        if (
          section(rows[r][j]) ||
          rows[r][j] === rows[0][j] ||
          loc.rows[r] - loc.rows[r - 1] > 1
        )
          break;
        const line = [];
        for (let k = j; k < end; k++) {
          used.add(coords(r, k));
          line.push(cell(r, k));
        }
        if (line.some(Boolean)) data.push(line);
      }
      for (let k = j; k < end; k++) used.add(coords(i, k));
      const headers = ["Account"];
      for (let k = j + 1; k < end; k++) {
        numeric++;
        headers.push(loc.columns[k] + " · " + rows[i][k]);
      }
      statements.push(
        `<h3>${esc(heading)}</h3>` + table(headers.join("|"), data),
      );
    });
  }
  rows.forEach((row, i) => {
    const line = [];
    row.forEach((v, j) => {
      if (used.has(coords(i, j))) return;
      const html = cell(i, j);
      if (!html) return;
      if (typeof v === "string" && /\$\s*\d|\d%/.test(v)) notes.push([html]);
      else line.push(html);
    });
    if (line.length) rest.push([line.join(" ")]);
  });
  return `<div class="reportSource"><aside><strong>${numeric} numeric cells including year labels · ${notes.length} text cells with amounts or rates</strong><br>Original worksheet view. Expand a number for its saved value and formula. Check units before mapping. Highlighted text is evidence only and creates no journal entries.</aside>
  ${notes.length ? "<h3>Numbers in descriptions</h3>" + table("Source text", notes) : ""}
  ${statements.join("")}
  ${rest.length ? table(statements.length ? "Other source rows" : "Source rows", rest) : ""}</div>`;
}
