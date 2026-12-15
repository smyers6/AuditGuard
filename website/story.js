const stages = [
  "Transaction",
  "Journal",
  "Ledger",
  "Trial balance",
  "Statements",
];
function engraving() {
  return `<svg viewBox="0 0 360 94" aria-hidden="true" class="etch"><defs><pattern id="hatch" width="3" height="3" patternUnits="userSpaceOnUse"><path d="M0 0V3" stroke="currentColor" stroke-width="1"/></pattern></defs>
 <g stroke="currentColor" fill="none" stroke-width=".7">
 ${map(Array.from({ length: 16 }), (_, i) => `<path opacity=".54" d="M 0 ${85 - i * 3} Q70 ${32 - i * 2} 151 ${64 - i * 2} T360 ${44 - i * 2}"/>`)}
 <path fill="#f6efdc" d="M40 87V53L85 39V52L130 37V51L176 37V59H204L208 9H218L222 59H235L238 22H248L251 59H302V87Z"/>
 <path fill="url(#hatch)" d="M40 87V57H175V87ZM177 87V63H302V87ZM211 9H218L222 59H214ZM242 22H248L251 59H245Z"/>
 ${map(Array.from({ length: 15 }), (_, i) => `<path fill="#f7f1df" d="M${47 + i * 17} 68h10v12h-10z"/><path d="M${52 + i * 17} 68v12m-5-7h10"/>`)}
 <path d="M22 88H330M32 91H316M205 9H220M235 22H251M40 54H176M178 60H306"/></g></svg>`;
}
let stage = 0,
  storyContext,
  preview = false;
const reduce = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
const usd = (n) =>
  Number(n).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
  });
const icon = (path) =>
  `<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
function waves() {
  return `<svg class="waves" viewBox="0 0 560 510" preserveAspectRatio="none" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width=".8">${map(Array.from({ length: 63 }), (_, i) => `<path d="M-20 ${165 + i * 6} C140 ${-180 + i * 12} 330 ${830 - i * 7} 590 ${140 + i * 6}"/>`)}</g></svg>`;
}
function tally(findings) {
  const matched = findings.filter((x) => x.status === "NO EXCEPTION").length;
  return { matched, review: findings.length - matched };
}
function home() {
  preview = false;
  const s = meta.story,
    { matched, review } = tally(s.checks),
    n = s.checks.length,
    purchase = s.finding.recorded.find((x) => x.account === "Cash").credit;
  return `<main id="auditHome">
 <section id="landingDrop">
 <div class="pitch">
 <div class="eyeline">Accounting &amp; audit workspace</div>
 <h1>Every number<br>has a story.<br><mark>Follow it.</mark></h1>
 <p>Drop in a workbook to spot potential errors, trace journal entries and see how a correction changes your financial statements.</p>
 <div class="launch">${pick(icon("M12 16V3m-5 5 5-5 5 5M4 14v6h16v-6") + "Upload file", create)}${btn("Explore a sample", samples, "example")}</div>
 <small>Drop PDF, XLSX, CSV or JSON here · Fictional data only</small>
 <div class="launchLinks">${btn("Build statements",()=>create(null,"Builder"),"link fresh")}${btn("Enter journal entries",()=>create(null,"Journal"),"link fresh")}</div>
 ${btn("Create an engagement", () => create(), "link fresh")}
 </div>
 <div class="art">${waves()}
 <div class="report">
 <div class="reportTitle"><strong>Audit overview</strong><span>Sample</span></div>
 <div class="stats">
 <div class="donut" style="--matched:${(100 * matched) / n}%"><div><b>${n}</b>Entries</div></div>
 <div class="legend"><div>Needs review<b>${review}</b></div><div>Matched<b>${matched}</b></div></div>
 </div>
 <button class="finding" data-a="${act(openFinding)}"><span>Equipment purchase</span><strong>${usd(purchase)} ${icon("M5 19 18 6M7 6h11v11")}</strong></button>
 <div class="result" aria-live="polite"><div>Pretax income<button id="income" title="Trace pretax income" data-a="${act(traceSample)}">${usd(s.before.pretax_income)}</button></div>
 <button class="toggle" aria-pressed="false" data-a="${act(toggleImpact)}">Preview fix <i></i></button></div>
 </div>
 <div class="note">${icon("M5 2v20M5 4c6-6 8 5 15 0v10c-7 5-9-6-15 0")} Expense or asset?
 <svg viewBox="0 0 108 68" aria-hidden="true"><path d="M95 2 Q114 61 6 55 M25 41 L5 55 26 65" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
 </div></section>
 <section class="walk"><div class="lesson"><small>Inside the sample audit</small><h2>Where did the ${usd(purchase)} go?</h2>
 <p>The company recorded a machine as an operating expense. Follow the purchase through the books, then review the proposed entry to move it to equipment.</p>
 <div class="steps">${map(stages, (s, i) => btn("0" + (i + 1) + "　" + s, () => showStage(i), "step"))}</div>
 ${btn("Review this entry", openFinding, "primary")}</div>
 <div class="theatre"><div class="stack"><div class="paper mid"></div><article class="paper front" id="folio"></article></div>
 <div class="caption"><span id="caption"></span><div>${btn("←", () => showStage((stage + 4) % 5), "prev")}${btn("→", () => showStage((stage + 1) % 5), "next")}</div></div></div></section>
 <footer>${btn("Start walkthrough →", () => sample(0, true), "primary")}${btn("Methodology", method, "link")}${btn("Privacy & limitations", privacy, "link")}${btn("Restore backup", restore, "link")}<a href="https://github.com/smyers6/AuditGuard/tree/website/accounting-workspace" target="_blank" rel="noopener">Source & documentation</a><div>Educational use only · No audit assurance</div></footer></main>`;
}
function traceSample() {
  const doc = clone(meta.samples[0]),
    history = [];
  if (preview) {
    const entry = doc.transactions.find((t) => t.id === meta.story.finding.id);
    history.push({ id: "AJE-" + entry.id, original: entry.recorded });
    entry.recorded = clone(meta.story.finding.expected);
  }
  return trace("pretax_income", {
    doc,
    history,
    name: preview ? "Sample with equipment correction" : "Sample as recorded",
  });
}
async function openFinding() {
  await sample(0);
  go("Adjustments");
  inspect(2);
}
function toggleImpact() {
  preview = !preview;
  $("#income").textContent = usd(
    meta.story[preview ? "after" : "before"].pretax_income,
  );
  $(".toggle").setAttribute("aria-pressed", String(preview));
  if (!reduce())
    gsap.fromTo(
      ".result",
      { opacity: 0.5, y: 4 },
      { opacity: 1, y: 0, duration: 0.32, overwrite: true },
    );
}
function storytelling() {
  showStage(0, true);
  const zone = $("#landingDrop");
  zone.ondragenter = () => zone.classList.add("dragging");
  zone.ondragleave = (e) => {
    if (!zone.contains(e.relatedTarget)) zone.classList.remove("dragging");
  };
  zone.addEventListener("drop", () => zone.classList.remove("dragging"));
  storyContext = gsap.context(() => {
    if (reduce()) return;
    gsap.from(".art", {
      y: 14,
      opacity: 0,
      duration: 0.55,
      ease: "power3.out",
    });
    gsap.from(".theatre", {
      y: 42,
      opacity: 0.82,
      ease: "none",
      scrollTrigger: {
        trigger: ".walk",
        start: "top 95%",
        end: "top 48%",
        scrub: true,
      },
    });
  }, $("#auditHome"));
}
function showStage(i, instant = false) {
  if (!$("#folio") || (!instant && stage === i)) return;
  stage = i;
  const { finding: f, opening, ledger, tb, before } = meta.story;
  let total = tb.reduce((a, x) => a + cents(x.debit), 0n),
    credits = tb.reduce((a, x) => a + cents(x.credit), 0n);
  const asset = tb.find((a) => a.account === "Cash"),
    cash = opening.find((a) => a.account === "Cash");
  let line = (a, b, cls = "") =>
    `<div class="rule ${cls}"><span>${a}</span><span>${b}</span></div>`;
  let cashPaid = f.recorded.find((x) => x.account === "Cash").credit;
  let content = [
    `<h2>Purchase record</h2>${engraving()}${line("Equipment", "01 unit")}${line("Payment", "Cash")}<div class="grand"><small>Amount paid</small>$${fmt(cashPaid)}</div><div class="stamp">RECORDED</div>`,
    `<h2>General journal</h2><p>Equipment purchase</p>${line("Account", "Debit &nbsp; / &nbsp; Credit", "ruletitle")}${map(f.recorded, (x) => line(x.account, fmt(+x.debit || +x.credit) + (+x.debit ? " Dr" : " Cr")))}<div class="grand"><small>Entry difference</small>$${fmt(delta(f.recorded[1].debit, cashPaid))}</div>`,
    `<h2>Cash ledger</h2><p>Current assets</p>${line("Opening balance", fmt(cash.signed_balance))}${map(
      ledger.filter((x) => x.account === "Cash"),
      (x) => line(x.id, fmt(delta(x.debit, x.credit))),
    )}<div class="grand"><small>Closing balance</small>$${fmt(asset.signed_balance)}</div>`,
    `<h2>Trial balance</h2><p>All ${tb.length} active accounts</p>${line("Debits", fmt(Number(total) / 100))}${line("Credits", fmt(Number(credits) / 100))}<div class="grand"><small>Difference</small>$${fmt(Number(total - credits) / 100)}</div>`,
    `<h2>Income statement</h2>${line("Revenue", fmt(before.revenue))}${line("Cost of goods sold", fmt(before.cogs))}${line("Operating expenses", fmt(before.operating_expenses))}<div class="grand"><small>Pretax income</small>$${fmt(before.pretax_income)}</div>`,
  ][i];
  let folio = $("#folio");
  folio.innerHTML = `<div class="paperhead"><b>AG / 0${i + 1}</b><span>${f.date}</span></div>${content}<div class="paperfoot">${f.source} <span>USD</span></div>`;
  $("#caption").textContent = [
    "Equipment purchase",
    "Debits equal credits",
    "Cash movement",
    "Accounts reconciled",
    "Before correction",
  ][i];
  document
    .querySelectorAll(".step")
    .forEach((x, k) => x.setAttribute("aria-current", String(k === i)));
  if (!instant && !reduce()) {
    gsap.fromTo(
      ".stack",
      { y: 9, opacity: 0.7 },
      {
        y: 0,
        opacity: 1,
        duration: 0.36,
        ease: "power3.out",
        overwrite: "auto",
      },
    );
    gsap.to(".mid", { rotation: 5 + i * 1.4, duration: 0.5 });
  }
}
