// Tien ich dung chung: dinh dang so, thoat HTML, icon loi, set + nhay o doi.
export const PLANS = [["fast9", "F9"], ["fast8", "F8"], ["reroll", "R"]];
export const PLAN_LABEL = { all: "Mọi hướng", fast9: "F9", fast8: "F8", reroll: "R" };
// Ten day du trong cau (nut chon huong van dung token ngan PLAN_LABEL).
export const PLAN_NAME = { all: "mọi hướng", fast9: "Fast 9", fast8: "Fast 8", reroll: "Reroll" };
// Bang goi ten duy nhat: chu day du trong cau/cot trai; F9/F8/R chi o nut huong nho (PLAN_LABEL). Khoa tho cua nhan (reroll1...) cung qua day.
export const ROUTE_LABEL = { fast9: "Fast 9", fast8: "Fast 8", reroll: "Reroll", all: "Mọi hướng", standard: "Fast 8", reroll1: "Reroll", reroll2: "Reroll", reroll3: "Reroll" };
// Chip tren video: F9+F8 gop "Fast 8/9" (giong chip server), R -> "Reroll"
export const chipPlans = (tokens) => {
  const t = new Set(tokens), out = [];
  if (t.has("F9") && t.has("F8")) out.push("Fast 8/9"); else if (t.has("F9")) out.push("Fast 9"); else if (t.has("F8")) out.push("Fast 8");
  if (t.has("R")) out.push("Reroll");
  return out;
};
export const BAND_COLOR = { match: "var(--ok)", close: "var(--close)", off: "var(--off)", far: "var(--off)" };

export const fmt = (x) => (x == null || Number.isNaN(x) ? "—" : x.toFixed(2).replace(".", ","));
export const sgn = (x) => (Math.abs(x) < 0.005 ? "" : x < 0 ? "−" : "+") + fmt(Math.abs(x));
export const mmss = (t) => {
  t = Math.max(0, Math.floor(t || 0));
  return Math.floor(t / 60) + ":" + String(t % 60).padStart(2, "0");
};
export const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const $ = (id) => document.getElementById(id);

// ten dep tu api_name khi chua co ten trong du lieu
export const prettyApi = (api) =>
  String(api || "").replace(/^DA_/, "").replace(/_/g, " ").replace(/([a-z])([A-Z])/g, "$1 $2");

const initials = (name) =>
  String(name || "?").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();

// dau mark: "✓" ve bang SVG (font Be Vietnam Pro/Segoe UI khong co glyph, tuy trinh duyet ra o vuong); dau khac la chu thuong
export const CHECK_SVG = '<svg class="ck" aria-hidden="true" viewBox="0 0 12 12"><path d="M2 6.3l2.6 2.6L10 3.4"/></svg>';
export const markHtml = (m) => (m === "✓" ? CHECK_SVG : esc(m));

// canh bao "⚠" (U+26A0): cung ly do, ve bang SVG; escW = esc + doi moi ⚠ trong chu server (khong sua chu engine)
export const WARN_SVG = '<svg class="ck" aria-hidden="true" viewBox="0 0 12 12"><path d="M6 1.4L11 10.4H1z"/><path d="M6 4.8v2.6M6 8.9v.1"/></svg>';
export const escW = (s) => esc(s).replace(/⚠️?/g, WARN_SVG);

// icon: img /icon/<api>; neu 404 thi doi thanh o chu cai dau (xem listener ben duoi)
export const iconHtml = (api, name) =>
  api ? `<img src="icon/${encodeURIComponent(api)}" alt="" data-n="${esc(name || prettyApi(api))}" loading="lazy">`
      : `<span class="ph">?</span>`;

document.addEventListener("error", (e) => {
  const img = e.target;
  if (!(img instanceof HTMLImageElement) || !img.dataset.n) return;
  const ph = document.createElement("span");
  ph.className = "ph";
  ph.textContent = initials(img.dataset.n);
  img.replaceWith(ph);
}, true);

export const flashState = { on: false };
export function flash(el) {
  el.classList.remove("chg");
  void el.offsetWidth;
  el.classList.add("chg");
}
// doi noi dung chi khi khac; o doi thi nhay nen (khong nhay o lan ve dau / khi doi man)
export function put(el, html) {
  if (el.innerHTML === html) return false;
  el.innerHTML = html;
  if (flashState.on) flash(el);
  return true;
}
