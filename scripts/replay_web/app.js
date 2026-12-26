// Khoi dong: nap game, polling trang thai, hop thoai, phim, theme, kiem tra xe dich (?audit=1).
import { S, setGame, defaultSel, lsGet, lsSet, guessTally } from "./model.js";
import { $, esc, mmss } from "./util.js";
import { renderCmp, placeChips } from "./view.js";
import { vid, sync, resetLast, seek, togglePlay, stepFrame, jumpScreen, gotoScreen, initPlayer, duration, makeGuess, toggleGuess } from "./player.js";
import { runAudit } from "./audit.js";

const Q = new URLSearchParams(location.search);
const j = async (url, body) => {
  const r = await fetch(url, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || r.statusText);
  return data;
};

// ---- theme: system -> light -> dark ----
const MODES = ["system", "light", "dark"];
function applyMode(mode) {
  const r = document.documentElement;
  r.dataset.mode = mode;
  r.dataset.theme = mode === "system" ? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light") : mode;
  const names = { system: "theo hệ thống", light: "sáng", dark: "tối" };
  $("bTheme").title = "Giao diện: " + names[mode] + " (T)";
  $("bTheme").setAttribute("aria-label", "Đổi giao diện, đang " + names[mode]);
}
const cycleTheme = () => {
  const n = MODES[(MODES.indexOf(document.documentElement.dataset.mode) + 1) % 3];
  lsSet("replay-theme", n); applyMode(n);
};

// ---- bo doc the (OCR / OCR + Gemini / Gemini), nho lua chon o localStorage ----
const READER_NAMES = { ocr: "OCR", hybrid: "OCR + Gemini", gemini: "Gemini" };
async function initReader(noVideo) {
  const sel = $("selReader");
  let info;
  try { info = await j("api/readers"); } catch (e) { sel.hidden = true; return; }
  for (const o of sel.options) {
    if (o.value !== "ocr" && !info.gemini) { o.disabled = true; o.title = "chưa có GEMINI_API_KEY"; }
  }
  if (!info.gemini) sel.title = "Gemini: chưa có GEMINI_API_KEY";
  const saved = lsGet("replay-reader");
  sel.value = noVideo && saved && saved !== info.current && [...sel.options].some((o) => o.value === saved && !o.disabled) ? saved : info.current;
  if (sel.value !== info.current) await j("api/reader", { card_reader: sel.value }).catch(() => { sel.value = info.current; });
}
async function changeReader() {
  const sel = $("selReader");
  try { await j("api/reader", { card_reader: sel.value }); lsSet("replay-reader", sel.value); S.videoId = null; poll(); }
  catch (e) { $("pillT").textContent = e.message; sel.value = S.game ? S.game.card_reader : sel.value; }
}

// ---- trang thai (pill o header) ----
function renderPill(st) {
  const g = S.game, p = $("pill");
  let cls = "", txt = st.message || "";
  if (st.phase === "scanning") { cls = "busy"; txt = st.total ? `Đang quét ${st.done}%` : st.message; }
  else if (st.phase === "analyzing") { cls = "busy"; txt = `Phân tích ${Math.min(st.done + 1, st.total)}/${st.total} màn`; }
  else if (st.phase === "error") { cls = "err"; }
  else if (st.phase === "ready") {
    cls = "ok"; txt = (g && g.summary && g.summary.text) || "Sẵn sàng";
    // nut tim "Đoán trước" da hien canh pill, khong lap chu o day
    if (S.guess.on) { const { n, match } = guessTally(); txt = n ? `Đúng gợi ý ${match}/${n} màn đã đoán` : "Chưa đoán màn nào"; }
    if (g && !g.codec_ok) { cls = "warn"; txt = g.codec_hint || `Codec ${g.fourcc} trình duyệt có thể không phát được`; }
    else if (g && !g.screens.length) cls = "warn";
    else if (st.stale) { cls = "warn"; txt = "Kết quả đã lưu · " + txt; }
  }
  p.className = "pill " + cls;
  $("pillT").textContent = txt || "Chưa mở video";
  p.title = (st.message || "") + (g && g.card_reader ? ` · đọc thẻ: ${READER_NAMES[g.card_reader] || g.card_reader}` : "") +
    (st.phase === "ready" && st.stale ? "\nNạp kết quả quét lần trước (--trust-cache), code đã đổi từ đó" : "");
  document.querySelectorAll("#bReread").forEach((b) => { b.disabled = !g || st.phase === "scanning" || st.phase === "analyzing"; });
}

function guessToggle() { toggleGuess(); $("gpill").hidden = !S.guess.on; renderPill(S.status); }
let noticeT = 0;
function notice(msg) { // bao ngan tren pill, tu tra lai sau 1,6 giay
  $("pillT").textContent = msg; clearTimeout(noticeT);
  noticeT = setTimeout(() => renderPill(S.status), 1600);
}
function guessPick(j) {
  const r = makeGuess(j);
  if (r === "locked") notice("Đã khoá lượt đoán");
  else if (r === "reading") notice("Đang đọc thẻ, đợi đọc đủ 3 ô rồi đoán");
  else if (r) renderPill(S.status);
}

let timer = 0;
async function refreshGame() {
  let g;
  try { g = await j("api/game"); } catch (e) { return false; }
  const newVideo = g.id !== S.videoId;
  setGame(g);
  $("crumbVideo").textContent = g.video.replace(/\.[^.]+$/, "");
  if (newVideo) {
    S.videoId = g.id;
    S.sel = defaultSel(g);
    if (S.guess.on) { S.guess.on = false; S.guess.picks = {}; $("gpill").hidden = true; } // video moi: tat Doan truoc (giu huong da chon)
    $("empty").parentElement.classList.remove("noclip");
    vid().src = "video/" + g.id;
    resetLast();
    try { S.regions = await j("api/regions"); placeChips(); } catch (e) { /* khong co: chip giu vi tri mac dinh */ }
  }
  $("tot").textContent = mmss(duration());
  sync(true);
  return true;
}

async function poll() {
  clearTimeout(timer);
  let st;
  try { st = await j("api/status"); } catch (e) { $("pillT").textContent = "Mất kết nối server"; $("pill").className = "pill err"; timer = setTimeout(poll, 2000); return; }
  S.status = st;
  if (st.video) await refreshGame();
  else $("video").classList.add("noclip");
  renderPill(st);
  if (st.phase === "scanning" || st.phase === "analyzing") timer = setTimeout(poll, 500);
}

// ---- hop thoai ----
async function openDialog() {
  const dlg = $("dlgOpen");
  $("dmsg").textContent = "";
  dlg.showModal();
  try {
    const { videos } = await j("api/videos");
    $("vlist").innerHTML = videos.map((v) => `<button data-p="${esc(v.path || "")}" ${v.exists ? "" : "disabled"}><span class="nm ell">${esc(v.video)}</span><small>${v.exists ? (v.labelled ? "có nhãn" : "gần đây") : "không thấy file"}</small></button>`).join("") || '<div class="dmsg" style="color:var(--t3);padding:10px">Chưa có video nào được biết.</div>';
  } catch (e) { $("dmsg").textContent = "Không đọc được danh sách: " + e.message; }
}
async function openVideo(path) {
  if (!path) return;
  $("dmsg").textContent = "";
  try { await j("api/open", { path, card_reader: $("selReader").value }); $("dlgOpen").close(); $("vpath").value = ""; S.videoId = null; poll(); }
  catch (e) { $("dmsg").textContent = e.message; }
}
async function reread() {
  const pos = document.querySelector(".scr.on");
  if (!S.game || !pos) return;
  try { await j("api/reread", { screen: +pos.dataset.i }); poll(); } catch (e) { $("pillT").textContent = e.message; }
}

// ---- menu "..." : mo thi focus muc dau, mui ten di chuyen, Esc / Tab dong ----
const menuItems = () => [...$("menu").querySelectorAll("button")];
const menuOpen = () => $("menu").classList.contains("open");
function setMenu(open, focus = false) {
  if (open === menuOpen()) return;
  $("menu").classList.toggle("open", open);
  $("bMore").setAttribute("aria-expanded", open);
  if (open && focus) menuItems()[0].focus();
  else if (!open && $("menu").contains(document.activeElement)) $("bMore").focus();
}
function menuKey(e) {
  const it = menuItems(), i = it.indexOf(document.activeElement);
  const go = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: it.length - 1 }[e.key];
  if (go != null) { e.preventDefault(); it[(go + it.length) % it.length].focus(); }
  else if (e.key === "Escape") { e.preventDefault(); setMenu(false); }
  else if (e.key === "Tab") setMenu(false);
}

// ---- phim ----
// focus den tu chuot hay ban phim (:focus-visible luc keydown luon dung nen tu theo doi)
let viaPointer = false;
document.addEventListener("pointerdown", () => { viaPointer = true; }, true);
document.addEventListener("keydown", (e) => { if (e.key === "Tab") viaPointer = false; }, true);
function onKey(e) {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (document.querySelector("dialog[open]") || /INPUT|TEXTAREA/.test(e.target.tagName)) return;
  if (menuOpen()) return;
  // nut focus bang ban phim (Tab): Space / Enter bam nut do, khong phat video
  if ((e.key === " " || e.key === "Enter") && e.target.closest("button")) {
    if (!viaPointer) return;
    if (e.key === " ") e.target.blur(); // nut focus do bam chuot: bo focus de keyup khong bam lai nut
  }
  const v = vid(), k = e.key;
  const map = {
    " ": () => togglePlay(),
    ArrowLeft: () => seek(v.currentTime - 5), ArrowRight: () => seek(v.currentTime + 5),
    ",": () => stepFrame(-1), ".": () => stepFrame(1),
    n: () => jumpScreen(e.shiftKey ? -1 : 1), N: () => jumpScreen(-1),
    Home: () => seek(0), End: () => seek(duration()),
    o: () => { S.overlay = S.overlay === "compact" ? "off" : "compact"; lsSet("replay-overlay", S.overlay); sync(true); },
    g: guessToggle, G: guessToggle, 1: () => guessPick(0), 2: () => guessPick(1), 3: () => guessPick(2),
    t: cycleTheme, T: cycleTheme, F3: reread, "?": () => $("dlgHelp").showModal(),
  };
  const f = map[k] || (k === "O" ? map.o : null);
  if (!f) return;
  e.preventDefault(); f();
}

function wire() {
  $("bOpen").onclick = openDialog;
  $("vclose").onclick = () => $("dlgOpen").close();
  $("hclose").onclick = () => $("dlgHelp").close();
  $("vgo").onclick = () => openVideo($("vpath").value.trim());
  $("vpath").onkeydown = (e) => { if (e.key === "Enter") openVideo($("vpath").value.trim()); };
  $("vlist").onclick = (e) => { const b = e.target.closest("button[data-p]"); if (b && b.dataset.p) openVideo(b.dataset.p); };
  $("bTheme").onclick = cycleTheme;
  $("bReread").onclick = reread;
  $("selReader").onchange = changeReader;
  $("bMore").onclick = (e) => { e.stopPropagation(); setMenu(!menuOpen(), true); };
  document.addEventListener("click", () => setMenu(false));
  $("menu").addEventListener("keydown", menuKey);
  $("mHelp").onclick = () => $("dlgHelp").showModal();
  $("mRescan").onclick = async () => { try { await j("api/rescan", {}); S.videoId = null; poll(); } catch (e) { $("pillT").textContent = e.message; } };
  $("screens").onclick = (e) => { const b = e.target.closest(".scr"); if (b) gotoScreen(+b.dataset.i); };
  $("gpill").onclick = guessToggle;
  $("mGuess").onclick = guessToggle;
  $("cmp").addEventListener("click", (e) => {
    const hd = e.target.closest(".h[data-k]");
    if (hd && S.guess.on) { guessPick(+hd.dataset.k.slice(1)); return; }
    if (e.target.closest("#bDet")) { S.detail = !S.detail; sync(true); return; }
    const ph = e.target.closest("#phr button");
    if (ph) { if (!ph.disabled) { lsSet("replay-phrase", ph.dataset.mode); sync(true); } return; }
    const b = e.target.closest("#seg button");
    if (b) { S.sel = b.dataset.plan; lsSet("replay-plan", S.sel); sync(true); }
  });
  document.addEventListener("keydown", onKey);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (document.documentElement.dataset.mode === "system") applyMode("system"); });
}

async function main() {
  initPlayer();
  wire();
  applyMode(document.documentElement.dataset.mode || "system");
  S.overlay = lsGet("replay-overlay") === "off" ? "off" : "compact";
  await poll();
  await initReader(!S.status.video);
  const v = vid();
  if (!S.status.video) openDialog();
  // tham so thu nghiem: ?t=666 (giay) ?plan=fast8 ?detail=1 ?audit=1 ?overlay=off ?guess=1 ?pick=2
  if (Q.get("plan")) S.sel = Q.get("plan");
  if (Q.get("detail")) S.detail = true;
  if (Q.get("overlay")) S.overlay = Q.get("overlay");
  const t = Q.get("t");
  if (t != null && S.game) {
    const go = () => { v.pause(); v.currentTime = +t; };
    if (v.readyState >= 1) go(); else v.addEventListener("loadedmetadata", go, { once: true });
    v.addEventListener("seeked", () => {
      sync(true);
      if (Q.get("guess")) { guessToggle(); if (Q.get("pick")) guessPick(+Q.get("pick") - 1); }
      document.body.dataset.ready = "1";
    }, { once: true });
  } else document.body.dataset.ready = "1";
  if (Q.get("audit")) runAudit();
}
main();
window.__app = { S, sync };
