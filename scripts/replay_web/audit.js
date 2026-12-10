// ?audit=1: duyet moi moc cua moi man, do khung cac khoi chinh; khoi nao doi vi tri/kich thuoc = xe dich.
import { S } from "./model.js";
import { renderSide, renderPanel, renderCmp, renderChips, renderMarks } from "./view.js";
import { flashState } from "./util.js";

const SEL = ["#vline", "#head", "#why", "#hud", "#held", ".tips", ".scrub", "#cmp", ".vbox", ".video", ".ctx", ".side .sum",
  "[data-k=h0]", "[data-k=h1]", "[data-k=h2]", "[data-k=h0] .tagslot", "[data-k=s1] .mini", "[data-k=p2]", "[data-k=r0]", "[data-k=r2]", "#seg", "#screens"];

// o co the vang mat (vd thanh diem khi an goi y): bo qua, khong tinh la xe dich
const box = (q) => { const el = document.querySelector(q); if (!el) return [q]; const r = el.getBoundingClientRect(); return [q, Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; };

export function runAudit() {
  const g = S.game, rows = [];
  flashState.on = false;
  const states = [];
  g.screens.forEach((scr, i) => {
    scr.events.forEach((ev, k) => states.push([i, k, false, `${scr.stage}#${k}`]));
    states.push([i, scr.events.length - 1, true, `${scr.stage} idle`]);
  });
  // moi huong x chi tiet cung phai khong xe dich
  // g: 0 = tat doan truoc, 1 = doan truoc (an goi y), 2 = doan truoc (da doan o 2 cho moi man)
  const combos = [[S.sel, false, 0], ["all", true, 0], ["fast8", false, 0], ["reroll", true, 0],
    [S.sel, false, 1], ["fast9", true, 1], [S.sel, false, 2], ["reroll", true, 2]];
  const keep = [S.sel, S.detail, S.guess];
  for (const [sel, det, gm] of combos) {
    S.sel = sel; S.detail = det;
    S.guess = { on: gm > 0, picks: gm === 2 ? Object.fromEntries(g.screens.map((s) => [s.stage, 1])) : {} };
    for (const [i, k, idle, name] of states) {
      const scr = g.screens[i], ev = k >= 0 ? scr.events[k] : null;
      renderSide(i); renderMarks(i, g.duration);
      renderPanel(scr, ev, idle, ev ? ev.t : 0); renderCmp(scr, ev, idle); renderChips(scr, ev, !idle);
      rows.push({ name: `${name} ${sel}${det ? " detail" : ""}${gm ? " guess" + gm : ""}`, boxes: SEL.map(box) });
    }
  }
  [S.sel, S.detail, S.guess] = keep;
  const bad = SEL.filter((q, n) => new Set(rows.map((r) => r.boxes[n].slice(1).join(",")).filter(Boolean)).size > 1);
  const v = document.querySelector(".video").getBoundingClientRect(), s = document.querySelector(".scrub").getBoundingClientRect();
  const out = { states: rows.length, moved: bad, gapVideoToTimeline: Math.round(s.top - v.bottom), first: rows[0].boxes.map((b) => b.join(" ")) };
  window.__audit = out;
  document.body.insertAdjacentHTML("beforeend", `<pre id="audit">${JSON.stringify(out)}</pre>`);
}
