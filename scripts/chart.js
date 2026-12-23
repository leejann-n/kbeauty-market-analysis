const NS = "http://www.w3.org/2000/svg", fmt = (n) => n.toLocaleString("ko-KR");
const S = (tag, a, text) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (text != null) e.textContent = text; return e; };
const H = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

function chart(id, o) {
  const root = document.getElementById(id); root.replaceChildren();
  const rows = o.rows, unit = o.unit || "";
  if (o.series.length > 1) {
    const lg = H("div", "legend");
    o.series.forEach((s) => { const sp = H("span"), i = H("i"); i.style.background = `var(${s.c})`; sp.append(i, s.name); lg.append(sp); });
    root.append(lg);
  }
  const box = H("div", "plot"); box.tabIndex = 0; box.setAttribute("role", "img"); box.setAttribute("aria-label", o.label); root.append(box);
  const tip = H("div", "tip"); tip.hidden = true;
  let active = -1, width = 0;
  function draw() {
    const W = width = box.clientWidth, HT = 270, m = { l: 50, r: 40, t: 22, b: 26 }, pw = W - m.l - m.r, ph = HT - m.t - m.b;
    const band = pw / rows.length, x = (i) => m.l + band * (i + .5), y = (v) => m.t + ph * (1 - v / o.max);
    const svg = S("svg", { viewBox: `0 0 ${W} ${HT}`, height: HT, "aria-hidden": "true" });
    for (let t = 0; t <= o.max; t += o.step) {
      svg.append(S("line", { x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), stroke: t ? "var(--line)" : "var(--axis)" }), S("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end" }, fmt(t)));
    }
    rows.forEach((r, i) => { if (r.label || band > 34 || (rows.length - 1 - i) % 2 === 0) svg.append(S("text", { x: x(i), y: HT - 6, "text-anchor": "middle" }, r.label ?? (band > 34 ? r.year : `'${String(r.year).slice(2)}`))); });
    const guide = S("line", { y1: m.t, y2: m.t + ph, stroke: "var(--axis)", visibility: "hidden" }); svg.append(guide);
    if (o.type === "bar") {
      const w = Math.min(24, band * .66);
      rows.forEach((r, i) => {
        let base = 0; const on = o.series.filter((s) => r[s.k] > 0);
        on.forEach((s, j) => {
          const top = y(base + r[s.k]), bottom = y(base) - (j ? 2 : 0), h = Math.max(1, bottom - top), q = j === on.length - 1 ? Math.min(4, h) : 0, L = x(i) - w / 2;
          svg.append(S("path", { d: `M${L},${bottom}V${top + q}Q${L},${top} ${L + q},${top}H${L + w - q}Q${L + w},${top} ${L + w},${top + q}V${bottom}Z`, fill: `var(${s.c})` }));
          base += r[s.k];
        });
        if (o.marks === "all" || (band > 34 ? o.marks : o.marks.slice(-1)).includes(r.year)) svg.append(S("text", { x: x(i), y: y(base) - 7, "text-anchor": "middle", class: "v" }, fmt(+base.toFixed(1))));
      });
    } else {
      o.series.forEach((s) => {
        svg.append(S("path", { d: rows.map((r, i) => `${i ? "L" : "M"}${x(i)},${y(r[s.k])}`).join(""), fill: "none", stroke: `var(${s.c})`, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
        const n = rows.length - 1, v = rows[n][s.k];
        svg.append(S("circle", { cx: x(n), cy: y(v), r: 4.5, fill: `var(${s.c})`, stroke: "var(--bg)", "stroke-width": 2 }));
        if (!s.quiet) svg.append(S("text", { x: x(n) + 9, y: y(v) + 4 + (s.dy || 0), class: "v" }, v.toFixed(1)));
        if (o.first) svg.append(S("text", { x: x(0), y: y(rows[0][s.k]) - 9, "text-anchor": "middle", class: "v" }, rows[0][s.k].toFixed(1)));
      });
    }
    box.replaceChildren(svg, tip);
    show = (i) => {
      active = i; tip.hidden = i < 0; guide.setAttribute("visibility", i < 0 ? "hidden" : "visible"); if (i < 0) return;
      guide.setAttribute("x1", x(i)); guide.setAttribute("x2", x(i));
      tip.replaceChildren(H("strong", "", rows[i].label ?? `${rows[i].year}년${rows[i].year === 2026 ? " (12/22까지)" : ""}`));
      o.series.forEach((s) => { const d = H("div"), c = H("i"); c.style.background = `var(${s.c})`; d.append(c, `${s.name} ${fmt(rows[i][s.k])}${unit}`); tip.append(d); });
      if (o.note) tip.append(H("div", "", o.note(rows[i])));
      tip.style.left = Math.max(0, Math.min(W - tip.offsetWidth, x(i) + (x(i) > W / 2 ? -tip.offsetWidth - 10 : 10))) + "px";
    };
    at = (px) => Math.max(0, Math.min(rows.length - 1, Math.floor((px - m.l) / band)));
  }
  let show, at; draw();
  const move = (e) => show(at(e.clientX - box.getBoundingClientRect().left));
  box.addEventListener("pointermove", move); box.addEventListener("pointerdown", move);
  box.addEventListener("pointerleave", () => show(-1)); box.addEventListener("blur", () => show(-1));
  box.addEventListener("keydown", (e) => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); show(Math.max(0, Math.min(rows.length - 1, active < 0 ? rows.length - 1 : active + d))); } });
  new ResizeObserver(() => { if (box.clientWidth !== width) draw(); }).observe(box);
  const det = H("details"), sc = H("div", "scroll"), t = H("table"), hr = t.createTHead().insertRow(), tb = t.createTBody();
  det.append(H("summary", "", "표로 보기")); [rows[0]?.label ? "구분" : "연도", ...o.series.map((s) => s.name)].forEach((h) => { const th = H("th", "", h); th.scope = "col"; hr.append(th); });
  rows.forEach((r) => { const tr = tb.insertRow(); tr.insertCell().textContent = r.label ?? r.year; o.series.forEach((s) => { tr.insertCell().textContent = fmt(r[s.k]) + unit; }); });
  sc.append(t); det.append(sc); root.append(det);
}
