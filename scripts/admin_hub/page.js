// Tien ich dung chung cho cac trang duyet (server phuc vu o /_hub/page.js). Nap SOM trong <head>
// (khong defer) de lop "embedded" co truoc khi ve trang.
//   HubPage.loadState()          -> JSON cua api/state, hoac null + khung loi (khong treo "Đang tải…")
//   HubPage.trackDirty(fn)       -> beforeunload hoi lai khi fn() true; HubPage.isDirty() cho trang gop
//   HubPage.draft / offerDraft   -> nhap localStorage khi Luu bi tu choi, hoi khoi phuc sau khi tai lai
//   HubPage.status(el, kind, t)  -> dong trang thai luu thong nhat (aria-live)
//   HubPage.bindSave(fn)         -> nut #save + Ctrl+S
(() => {
  const root = document.documentElement;
  if (location.pathname.startsWith("/review/")) root.classList.add("in-hub");
  // Trong iframe cua trang duyet gop: an thanh "← Về Admin Hub" (bam vao se mo hub ben trong khung)
  let framed = false;
  try { framed = window.self !== window.top; } catch (e) { framed = true; }
  if (framed || new URLSearchParams(location.search).has("embed")) root.classList.add("embedded");

  const norm = (s) => String(s ?? "").normalize("NFD").replace(/\p{Mn}/gu, "")
    .replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().trim();
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  class LoadError extends Error {
    constructor(message, detail) { super(message); this.detail = detail || ""; }
  }

  async function fetchJson(url) {
    let res;
    try { res = await fetch(url); } catch (e) {
      throw new LoadError("Không kết nối được máy chủ (script còn chạy trong terminal không?)", e.message);
    }
    const text = await res.text();
    let data = null;
    try { data = JSON.parse(text); } catch (e) { /* khong phai JSON */ }
    if (!res.ok || data === null) {
      const msg = data && (data.error || (data.errors || []).join("; "));
      throw new LoadError(msg || `Máy chủ trả lỗi HTTP ${res.status}`, data ? "" : text.slice(0, 2000));
    }
    return data;
  }

  // Khung loi thay cho noi dung trang; "Thử lại" tai lai ca trang (state moi, khong lech).
  function showLoadError(err, opts = {}) {
    const box = document.createElement("div");
    box.className = "hub-error";
    box.setAttribute("role", "alert");
    box.innerHTML = `<b>Không tải được dữ liệu.</b> <span>${esc(err.message)}</span>
      ${err.detail ? `<details><summary>Chi tiết</summary><pre>${esc(err.detail)}</pre></details>` : ""}
      <div><button type="button" class="hub-retry">Thử lại</button></div>`;
    box.querySelector(".hub-retry").onclick = () => location.reload();
    for (const sel of opts.clear || []) {
      const el = document.querySelector(sel);
      if (el) el.textContent = "";
    }
    const host = (opts.into && document.querySelector(opts.into)) || document.querySelector("main") || document.body;
    host.prepend(box);
    const save = document.getElementById("save");
    if (save) save.disabled = true;      // khong co du lieu thi khong cho Luu de ghi de file
    return box;
  }

  async function loadState(url = "api/state", opts = {}) {
    try { return await fetchJson(url); } catch (err) {
      showLoadError(err instanceof LoadError ? err : new LoadError(err.message), opts);
      return null;
    }
  }

  let dirtyFn = () => false;
  function trackDirty(fn) { dirtyFn = fn; }
  function isDirty() { try { return !!dirtyFn(); } catch (e) { return false; } }
  window.addEventListener("beforeunload", (ev) => {
    if (isDirty()) { ev.preventDefault(); ev.returnValue = ""; }
  });

  // Nhap theo file nhan: khoa = duong dan trang (/review/playtest/<stem>/ khac nhau theo file).
  function draft(key = location.pathname) {
    const k = "hub-draft:" + key;
    return {
      save(data) {
        try { localStorage.setItem(k, JSON.stringify({ at: new Date().toISOString(), data })); return true; }
        catch (e) { return false; }
      },
      load() {
        try { const raw = localStorage.getItem(k); return raw ? JSON.parse(raw) : null; }
        catch (e) { return null; }
      },
      clear() { try { localStorage.removeItem(k); } catch (e) { /* khong co storage */ } },
    };
  }

  // Thanh hoi khoi phuc nhap (neu co). onRestore(data) nap lai vao trang.
  function offerDraft(onRestore, key) {
    const d = draft(key);
    const saved = d.load();
    if (!saved || saved.data == null) return null;
    const bar = document.createElement("div");
    bar.className = "hub-draft";
    bar.setAttribute("role", "status");
    const when = new Date(saved.at);
    bar.innerHTML = `<span>Có bản nháp chưa lưu lúc ${esc(isNaN(when) ? saved.at : when.toLocaleString("vi-VN"))}
      (lần Lưu trước bị từ chối).</span>
      <button type="button" class="hub-draft-restore">Khôi phục nháp</button>
      <button type="button" class="hub-draft-drop">Bỏ nháp</button>`;
    bar.querySelector(".hub-draft-restore").onclick = () => { bar.remove(); onRestore(saved.data); };
    bar.querySelector(".hub-draft-drop").onclick = () => { bar.remove(); d.clear(); };
    const header = document.querySelector("header");
    if (header) header.insertAdjacentElement("afterend", bar); else document.body.prepend(bar);
    return bar;
  }

  // kind: "" (thuong) | "busy" | "ok" | "bad" | "dirty"
  function status(el, kind, text) {
    if (typeof el === "string") el = document.querySelector(el);
    if (!el) return;
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    el.classList.add("hub-status");
    el.classList.remove("ok", "bad", "busy", "dirty");
    if (kind) el.classList.add(kind);
    el.textContent = text;
  }

  function bindSave(fn) {
    const btn = document.getElementById("save");
    if (btn) btn.addEventListener("click", () => { if (!btn.disabled) fn(); });
    document.addEventListener("keydown", (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && (ev.key === "s" || ev.key === "S")) {
        ev.preventDefault();
        if (!btn || !btn.disabled) fn();
      }
    });
  }

  // Loi cua api/save: errors[] hoac error, hoac HTTP.
  async function postJson(url, body) {
    let res;
    try {
      res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    } catch (e) {
      return { ok: false, errors: ["Không kết nối được máy chủ: " + e.message] };
    }
    let data = null;
    try { data = await res.json(); } catch (e) { /* khong phai JSON */ }
    if (!data) return { ok: false, errors: [`Máy chủ trả lỗi HTTP ${res.status}`] };
    if (!res.ok && data.ok === undefined) data.ok = false;
    if (data.ok === false && !data.errors) data.errors = [data.error || `HTTP ${res.status}`];
    return data;
  }

  window.HubPage = { norm, esc, fetchJson, loadState, showLoadError, trackDirty, isDirty, draft, offerDraft,
                     status, bindSave, postJson };
})();
