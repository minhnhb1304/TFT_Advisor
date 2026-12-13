// Tien ich dung chung: dinh dang so, thoat HTML, icon loi, set + nhay o doi.
export const PLANS = [["fast9", "F9"], ["fast8", "F8"], ["reroll", "R"]];
export const PLAN_LABEL = { all: "Mọi hướng", fast9: "F9", fast8: "F8", reroll: "R" };
// Ten day du trong cau (nut chon huong van dung token ngan PLAN_LABEL).
export const PLAN_NAME = { all: "mọi hướng", fast9: "Fast 9", fast8: "Fast 8", reroll: "Reroll" };
export const ROUTE_LABEL = { fast9: "Fast 9", fast8: "Fast 8", reroll: "Reroll", all: "Mọi hướng" };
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
