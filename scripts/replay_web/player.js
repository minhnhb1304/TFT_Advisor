// Phat video + dong bo su kien (timeupdate + rAF) + timeline.
import { S, locate, hidden, reading, guessEv } from "./model.js";
import { $, mmss, flashState } from "./util.js";
import { renderSide, renderPanel, renderCmp, renderChips, renderMarks, placeChips, buildCmp } from "./view.js";

const SPEEDS = [0.5, 1, 2, 4];
let last = { scr: -1, ev: -2, idle: null };
let raf = 0;
let lockStage = null;   // man dang khoa vi chua doan (de chi dung video 1 lan khi vao man)
export const vid = () => $("vid");
export const duration = () => (S.game && S.game.duration) || vid().duration || 0;

// ve lai theo vi tri video hien tai; force = ve ca khi khong doi moc (doi huong, game moi...)
export function sync(force = false) {
  const v = vid(), t = v.currentTime || 0, dur = duration();
  $("now").textContent = mmss(t);
  $("tot").textContent = mmss(dur);
  $("done").style.width = dur ? Math.min(100, (t / dur) * 100) + "%" : "0%";
  const tr = $("track"), tv = mmss(t) + " / " + mmss(dur);
  if (tr.getAttribute("aria-valuetext") !== tv) { // gia tri cho trinh doc man hinh, chi doi khi doi giay
    tr.setAttribute("aria-valuenow", Math.floor(t)); tr.setAttribute("aria-valuemax", Math.floor(dur));
    tr.setAttribute("aria-valuetext", tv);
  }
  const pos = S.game && locate(t);
  if (!pos) return;
  const same = pos.scr === last.scr && pos.ev === last.ev && pos.idle === last.idle;
  if (same && !force) return;
  const scr = S.game.screens[pos.scr];
  // truoc man chon loi dau tien: chua co ket qua nao de hien (khong lo ket qua 2-1 luc 0:00)
  const ev = pos.ev >= 0 && !(pos.idle && t < scr.open_s) ? scr.events[pos.ev] : null;
  // doan truoc: vao man chua doan thi dung video, dua ve moc dau doc du 3 the
  if (S.guess.on && hidden(scr) && !pos.idle && ev) {
    if (lockStage !== scr.stage) {
      lockStage = scr.stage;
      if (!v.paused) v.pause();
      const g = guessEv(scr);
      if (pos.ev !== g || v.currentTime < scr.events[g].t) { v.currentTime = scr.events[g].t; return sync(true); }
    }
  } else lockStage = null;
  flashState.on = pos.scr === last.scr && !force;
  renderSide(pos.scr);
  renderMarks(pos.scr, dur);
  renderPanel(scr, ev, pos.idle, t);
  renderCmp(scr, ev, pos.idle);
  renderChips(scr, ev, !pos.idle && !!ev);
  $("video").classList.toggle("dim", pos.idle);
  last = pos;
  flashState.on = false;
}
// bam 1/2/3 (hoac bam dau cot): ghi lai o doan cho man dang xem, tra true neu nhan, "locked" neu man da doan
export function makeGuess(j) {
  const pos = S.game && locate(vid().currentTime);
  const scr = pos && S.game.screens[pos.scr];
  if (!scr || pos.idle || pos.ev < 0 || !S.guess.on) return false;
  if (!hidden(scr)) return "locked"; // man nay da doan: khoa, khong doi o
  if (reading(scr, scr.events[pos.ev])) return "reading"; // con o chua doc: chua cho doan
  S.guess.picks[scr.stage] = j;
  sync(true);
  return true;
}
export function toggleGuess() {
  S.guess.on = !S.guess.on;
  S.guess.picks = {};
  lockStage = null;
  sync(true);
}
export const resetLast = () => { last = { scr: -1, ev: -2, idle: null }; };

export function seek(t) {
  const v = vid();
  v.currentTime = Math.max(0, Math.min(duration() || 1e9, t));
  sync();
}
export const togglePlay = () => { const v = vid(); if (v.paused) v.play().catch(() => {}); else v.pause(); };
export const stepFrame = (dir) => { const v = vid(); if (v.paused) seek(v.currentTime + dir / ((S.game && S.game.fps) || 30)); };

// Diem tiep can man: dang phat -> open_s - 2 (thay luc the hien ra); dang dung -> open_s + 0.5 (nam trong man de tieu de + cot trai dung man dich, khong o trang thai idle cua man truoc)
const landing = (s) => (vid().paused ? s.open_s + 0.5 : Math.max(0, s.open_s - 2));
// man ke / truoc: nhay toi diem tiep can
export function jumpScreen(dir) {
  if (!S.game) return;
  const t = vid().currentTime, sc = S.game.screens;
  const tgt = landing;
  if (dir > 0) { const n = sc.find((s) => tgt(s) > t + 0.5); if (n) seek(tgt(n)); }
  else { const p = [...sc].reverse().find((s) => tgt(s) < t - 1); if (p) seek(tgt(p)); }
}
export const gotoScreen = (i) => { const s = S.game && S.game.screens[i]; if (s) seek(landing(s)); };

export function cycleSpeed() {
  const v = vid();
  const i = SPEEDS.indexOf(v.playbackRate);
  v.playbackRate = SPEEDS[(i + 1) % SPEEDS.length];
  $("bSpeed").textContent = String(v.playbackRate).replace(".", ",") + "×";
  $("bSpeed").setAttribute("aria-label", "Tốc độ phát " + $("bSpeed").textContent);
}

function loop() { sync(); raf = requestAnimationFrame(loop); }

export function initPlayer() {
  buildCmp();
  const v = vid();
  const stopLoop = () => { cancelAnimationFrame(raf); raf = 0; };
  v.addEventListener("play", () => { $("bPlay").classList.add("on"); if (!raf) loop(); });
  v.addEventListener("pause", () => { $("bPlay").classList.remove("on"); stopLoop(); sync(); });
  v.addEventListener("ended", () => { $("bPlay").classList.remove("on"); stopLoop(); });
  for (const ev of ["timeupdate", "seeked", "seeking", "loadedmetadata"]) v.addEventListener(ev, () => sync());
  v.addEventListener("click", togglePlay);
  $("bPlay").addEventListener("click", togglePlay);
  $("bSpeed").addEventListener("click", cycleSpeed);
  $("bSpeed").textContent = "1×";

  // keo thanh: pointer capture, tua theo vi tri con tro
  const tr = $("track");
  const at = (e) => { const r = tr.getBoundingClientRect(); return Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * duration(); };
  let drag = false;
  tr.addEventListener("pointerdown", (e) => {
    const mk = e.target.closest(".mk");
    if (mk) { gotoScreen(+mk.dataset.i); return; }
    drag = true; tr.setPointerCapture(e.pointerId); seek(at(e));
  });
  tr.addEventListener("pointermove", (e) => { if (drag) seek(at(e)); });
  tr.addEventListener("pointerup", () => { drag = false; });
  tr.addEventListener("pointercancel", () => { drag = false; });
  window.addEventListener("resize", placeChips);
}
