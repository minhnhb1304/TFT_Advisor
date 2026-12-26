// Trang thai + logic thuan (khong DOM): vi tri theo thoi gian, "ban chon", ten lõi.
import { prettyApi } from "./util.js";

export const S = {
  game: null, videoId: null, regions: null,
  sel: "fast9",          // huong dang xem (all|fast9|fast8|reroll)
  detail: false,         // "Chi tiet" diem
  guess: { on: false, picks: {} },   // W6 doan truoc: picks[stage] = o (0..2) nguoi xem doan; chi giu trong phien
  overlay: "compact",    // compact | off
  phr: { on: false, phrasebook: false, mode: "template" },   // nut "Cau": chi hien khi server bat phrasing.replay_rewrite
  names: new Map(),
  status: { phase: "idle", done: 0, total: 0, message: "" },
};
const TAIL = 1.0;        // giay giu man sau close_s

export function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
export function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* bo qua */ } }

export function setGame(game) {
  S.game = game;
  S.names = new Map();
  S.phr.on = false;
  for (const sc of game.screens) for (const ev of sc.events) {
    if (ev.phrasing) { S.phr.on = !!ev.phrasing.toggle; S.phr.phrasebook = !!ev.phrasing.phrasebook; }
    for (const s of ev.slots || []) if (s.api_name && s.name) S.names.set(s.api_name, s.name);
  }
}
// che do cau dang xem (template | phrasebook | gemini); so cau chua co -> mau
export function phrMode() {
  const m = lsGet("replay-phrase");
  const mode = S.phr.on && ["phrasebook", "gemini"].includes(m) ? m : "template";
  return mode === "phrasebook" && !S.phr.phrasebook ? "template" : mode;
}
export const nameOf = (api) => S.names.get(api) || prettyApi(api);

// huong mac dinh: nho o localStorage, khong co thi theo huong cua video
export function defaultSel(game) {
  const saved = lsGet("replay-plan");
  if (["all", "fast9", "fast8", "reroll"].includes(saved)) return saved;
  return game && ["fast9", "fast8", "reroll"].includes(game.plan_key) ? game.plan_key : "all";
}

// (man, moc, ngoai-man) tai thoi diem t; ngoai man giu man gan nhat
export function locate(t) {
  const scr = S.game ? S.game.screens : [];
  if (!scr.length) return null;
  let i = scr.findIndex((s) => t >= s.open_s && t <= s.close_s + TAIL);
  let idle = false;
  if (i < 0) {
    idle = true;
    i = 0;
    scr.forEach((s, k) => { if (s.open_s <= t) i = k; });
  }
  const evs = scr[i].events || [];
  let e = -1;
  if (!evs.length) e = -1;
  else if (idle) e = evs.length - 1;
  else { e = 0; evs.forEach((x, k) => { if (x.t <= t) e = k; }); }
  return { scr: i, ev: e, idle };
}

export const planData = (ev, sel = S.sel) => (ev && ev.by_plan && (ev.by_plan[sel] || ev.by_plan.all)) || null;

// "Ban chon" cua man: moc co dai thi dung cua moc; khong thi dung cua man (luot cuoi)
export function judged(scr, ev) {
  const own = ev && ev.choice && ev.choice.band ? ev.choice : null;
  const c = own || scr.choice || null;
  const src = own ? ev : scr.events[scr.events.length - 1];
  const slots = (src && src.slots) || [];
  const sug = c && c.suggested_slot != null ? slots.find((s) => s.slot === c.suggested_slot) : null;
  const pickedName = scr.picked ? nameOf(scr.picked) : null;
  return { c, sugName: sug ? sug.name : null, pickedName, own: !!own };
}

// khi nguoi dung doi huong khac huong cua man: so lai bang diem cua huong do (khong co dai)
export function reScored(scr, ev) {
  const pd = planData(ev);
  if (!pd || !scr.picked) return null;
  const rec = pd.slots.find((s) => s.recommended);
  const pick = pd.slots.find((s) => s.api_name === scr.picked);
  if (!rec || !pick || rec.score == null || pick.score == null) return null;
  return { gap: rec.score - pick.score, sugName: rec.name, same: rec.slot === pick.slot };
}

export function bandOf(scr) { return scr.band || (scr.choice && scr.choice.band) || null; }

// ---- doan truoc (W6) ----
export const guessed = (scr) => scr.stage in S.guess.picks;
export const hidden = (scr) => S.guess.on && !guessed(scr);          // man chua doan: an goi y
// Moc con o "Chua doc duoc" trong khi moc sau cua man doc du 3 the: dang doc, chua dua ket luan (audit UI 2026-12-26 #2)
export const reading = (scr, ev) => !!(ev && (ev.unread || []).length && (scr.events || []).some((e) => e.t > ev.t && !(e.unread || []).length));
// Moc dau doc du 3 the - moc cham "Doan truoc" (server: serialize.first_read); cache cu khong co -> moc 0
export const guessEv = (scr) => scr.guess_ev || 0;
export const guessOf = (scr) => (S.guess.on && guessed(scr) && scr.guess ? scr.guess[S.guess.picks[scr.stage]] || null : null);
// dai hien ra: dang doan thi chi dai cua o da doan (khop goi y?), khong thi dai that
export const bandShown = (scr) => (S.guess.on ? (guessOf(scr) || {}).band || null : bandOf(scr));
export function guessTally() {
  const g = S.game ? S.game.screens.map(guessOf).filter((c) => c && c.band) : [];
  return { n: g.length, match: g.filter((c) => c.band.key === "match").length };
}
