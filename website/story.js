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
function home() {
  let { before, after } = meta.story;
  return `<main id="story"><div class="sequence"><div class="scene">
 <div class="spread"><div class="lead"><div class="kicker"><i></i> Accounting & audit workspace</div>
 <h1>Every number<br>has a story.<br><em>Follow it.</em></h1>
 <p>Trace a transaction from its source to the financial statements. See what changes when you correct it.</p>
 <div class="actions">${btn("Create an engagement", () => create(), "primary")}${btn("Explore a sample", samples, "secondary")}</div>
 <div class="uploadline">${pick("↑  Import a workbook", (f) => create(f))} <span>XLSX · CSV · JSON</span></div>
 </div>
 <div class="theatre"><div class="rings"></div><div class="stack">
 <div class="paper backsheet"><span>AUDITGUARD &nbsp; / &nbsp; WORKPAPER</span></div>
 <div class="paper mid"><span>GENERAL LEDGER &nbsp; / &nbsp; 2026</span></div>
 <article class="paper front" id="folio"></article></div>
 <div class="caption"><span id="caption"></span><div>${btn("←", () => jump(-1), "prev")}${btn("→", () => jump(1), "next")}</div></div>
 </div></div>
 <div class="timeline">${map(stages, (s, i) => btn("0" + (i + 1) + "   " + s, () => chooseStage(i), "step"))}</div>
 </div></div>
 <section class="impact"><div><div class="kicker"><i></i> Review finding &nbsp; / &nbsp; C01-03</div><h2>The books balance.<br><em>The classification is wrong.</em></h2><p>This fictional manufacturer recorded equipment as an operating expense. The source record supports capitalization. Compare the income statement with just that correction applied.</p>
 ${btn(
   "Review the finding →",
   async () => {
     await sample(0);
     go("Adjustments");
     inspect(2);
   },
   "primary",
 )}</div>
 <article><small>Income statement &nbsp; / &nbsp; USD</small><div class="row"><h3>Manufacturing</h3>${btn("Show correction", toggleImpact, "switch")}</div>
 ${table(
   "Measure|#Recorded|#Preview",
   ["revenue", "cogs", "operating_expenses", "pretax_income"].map((k) => [
     label(k),
     num(before[k]),
     `<span class="num adjusted" data-key="${k}">${fmt(before[k])}</span>`,
   ]),
 )}
 <div id="impactNote" aria-live="polite">As recorded · No changes posted</div></article></section>
 <section class="begin"><h2>Open your books.</h2><div class="drop" id="landingDrop"><div><h3>Drop a workbook here</h3><p>Use fictional records. Formulas are preserved with their saved results. Files stay in your browser.</p></div>${pick("Choose file", (f) => create(f))}</div>
 <div class="actions">${btn("Start walkthrough →", () => sample(0, true), "primary")}${btn("New engagement", () => create())}</div>
 <footer>${btn("Methodology", method, "link")}${btn("Privacy & limitations", privacy, "link")}${btn("Restore backup", restore, "link")}<a href="https://github.com/smyers6/AuditGuard/tree/website/accounting-workspace" target="_blank" rel="noopener">Source & documentation ↗</a></footer><p>Educational use only · Fictional records · No audit assurance</p></section></main>`;
}
let stage = 0,
  storyTrigger,
  storyContext,
  corrected = false;
const reduce = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
function toggleImpact() {
  corrected = !corrected;
  let s = meta.story;
  document.querySelectorAll(".adjusted").forEach((e) => {
    e.textContent = fmt((corrected ? s.after : s.before)[e.dataset.key]);
    if (!reduce())
      gsap.fromTo(
        e,
        { opacity: 0.25, y: 6 },
        { opacity: 1, y: 0, duration: 0.4 },
      );
  });
  $(".switch").textContent = corrected ? "Show original" : "Show correction";
  $("#impactNote").textContent = corrected
    ? "Pretax income increases by $" +
      fmt(delta(s.after.pretax_income, s.before.pretax_income)) +
      " · Preview only"
    : "As recorded · No changes posted";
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
      folio,
      { x: 20, y: 12, rotationY: -18, opacity: 0.35 },
      {
        x: 0,
        y: 0,
        rotationY: 0,
        opacity: 1,
        duration: 0.48,
        overwrite: true,
        ease: "power3.out",
      },
    );
    gsap.from(folio.querySelectorAll(".rule,.grand"), {
      y: 8,
      opacity: 0,
      stagger: 0.045,
      duration: 0.35,
    });
    gsap.to(".mid", { rotation: 5 + i * 1.4, duration: 0.5 });
  }
}
function chooseStage(i) {
  if (storyTrigger) {
    window.scrollTo(
      0,
      storyTrigger.start + ((storyTrigger.end - storyTrigger.start) * i) / 4,
    );
    ScrollTrigger.update();
  }
  showStage(i);
}
function jump(d) {
  chooseStage((stage + d + 5) % 5);
}
function storytelling() {
  corrected = false;
  showStage(0, true);
  $(".prev").setAttribute("aria-label", "Previous document");
  $(".next").setAttribute("aria-label", "Next document");
  storyContext = gsap.context(() => {
    if (reduce()) return;
    gsap.from(".front", {
      opacity: 0,
      y: 30,
      duration: 0.65,
      ease: "power3.out",
    });
    gsap.from(".mid", { rotation: 0, duration: 0.9 });
    gsap.from(".backsheet", { rotation: 0, duration: 0.95 });
    let mm = gsap.matchMedia();
    mm.add("(min-width: 881px) and (min-height: 660px)", () => {
      storyTrigger = ScrollTrigger.create({
        trigger: ".sequence",
        start: "top top",
        end: "bottom bottom",
        onUpdate: (s) => showStage(Math.round(s.progress * 4)),
      });
      return () => {
        storyTrigger = null;
      };
    });
    ScrollTrigger.create({
      trigger: ".impact",
      start: "top 52%",
      once: true,
      onEnter: () => {
        if (!corrected) toggleImpact();
      },
    });
  }, $("#story"));
}
