// Ve giao dien tu (man, moc): panel ket luan, bang 3 cot, cot man, chip tren video.
import { S, nameOf, planData, judged, reScored, bandShown, hidden, guessOf, guessed, guessTally, phrMode, reading } from "./model.js";
import { $, esc, fmt, sgn, iconHtml, markHtml, escW, CHECK_SVG, WARN_SVG, put, flash, flashState, PLANS, PLAN_LABEL, PLAN_NAME, ROUTE_LABEL, BAND_COLOR, chipPlans } from "./util.js";

const CELLS = ["h", "s", "p", "r"];
const setq = (el, html) => { if (el.innerHTML !== html) el.innerHTML = html; };

// ---- cau Gemini (chi khi nut "Cau" = Gemini va server co ban da qua cong); thieu -> cau mau ----
const CHK = `<i class="chk" title="Đã kiểm: qua cổng kiểm tất định">${CHECK_SVG}</i>`;
const gem = (alt) => (phrMode() === "gemini" && alt && alt.gemini ? alt.gemini : null);
const linesHtml = (lines, sep = " · ") => lines.map((l) => (l.src === "gemini" ? CHK : "") + escW(l.text)).join(sep);
const linesText = (lines, sep = " · ") => lines.map((l) => l.text).join(sep);

// ---- khung bang: dung 1 lan, sau do chi doi noi dung tung o (khong xe dich) ----
export function buildCmp() {
  // moi hang boc trong .row (display:contents) de co role table/row/cell cho trinh doc man hinh
  const cells = (pre, cls = "") => [0, 1, 2].map((j) => `<div class="${cls}" role="cell" data-k="${pre}${j}"></div>`).join("");
  let h = '<div class="row" role="row"><div class="detbtn" role="columnheader"><button class="btn" id="bDet" title="Thành phần điểm: gốc / hướng / lõi / khác">Chi tiết</button></div>' +
    [0, 1, 2].map((j) => `<div class="h" role="columnheader" data-k="h${j}"></div>`).join("") + "</div>";
  h += '<div class="row" role="row"><div class="lab" role="rowheader" id="labS">Điểm</div>' + cells("s") + "</div>";
  h += '<div class="row" role="row"><div class="lab selc" role="rowheader"><span class="lab" id="labP">Hợp hướng</span><div class="seg" id="seg" role="group" aria-label="Chọn hướng">' +
    ["all", "fast9", "fast8", "reroll"].map((k) => `<button data-plan="${k}" title="${PLAN_LABEL[k]}" aria-pressed="false">${k === "all" ? "Mọi" : PLAN_LABEL[k]}</button>`).join("") + "</div></div>" + cells("p") + "</div>";
  h += '<div class="row" role="row"><div class="lab rsc phc" role="rowheader"><span id="labR">Lý do</span><div class="seg" id="phr" role="group" aria-label="Kiểu câu" hidden>' +
    [["template", "Mẫu", "Câu mẫu của engine"], ["phrasebook", "Sổ", "Sổ câu đã duyệt (chưa có)"], ["gemini", "AI", "Gemini diễn đạt lại, đã qua cổng kiểm (✓)"]]
      .map(([k, t, tip]) => `<button data-mode="${k}" title="${tip}" aria-pressed="false">${t}</button>`).join("") + "</div></div>" + cells("r", "rsc") + "</div>";
  $("cmp").innerHTML = h;
  new ResizeObserver(fitReasons).observe($("cmp"));
}

// So dong "Ly do" theo chieu cao that cua hang (1fr): luon cat tron dong + "…", khong cat ngang chu.
const RS_LINE = 19;
export function fitReasons() {
  const r = cell("r0");
  if (!r) return;
  const cs = getComputedStyle(r);
  const n = Math.max(1, Math.floor((r.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom)) / RS_LINE));
  if ($("cmp").style.getPropertyValue("--rs-lines") !== String(n)) $("cmp").style.setProperty("--rs-lines", n);
}

function cell(k) { return document.querySelector(`#cmp [data-k="${k}"]`); }

// ---- cot trai ----
const routeText = (g) => ROUTE_LABEL[g.plan_key] || ROUTE_LABEL[g.plan_route] || g.plan_route || "—";
const TRAFFIC = { match: "tg", close: "ty", off: "tr", far: "tr" };
export function renderSide(cur) {
  const g = S.game;
  const items = g.screens.map((s, i) => {
    const b = bandShown(s), ready = s.status === "done", lock = hidden(s);
    const pick = lock ? `<span class="cl2 muted">${ready ? "Chưa đoán" : "Đang phân tích…"}</span>` : ready && s.picked ? `${iconHtml(s.picked, nameOf(s.picked))}<span class="cl2">${esc(nameOf(s.picked))}</span>`
      : `<span class="cl2 muted">${ready ? "Chưa rõ lõi đã chọn" : "Đang phân tích…"}</span>`;
    // Chi con cham mau kieu den giao thong (xanh khop / vang sat nut / do lech + lech xa); "Lech xa" van phan biet o nhan chu.
    const vd = lock ? `<span class="dot"></span><span class="muted">Gợi ý đang ẩn</span>` : ready && b ? `<span class="dot ${TRAFFIC[b.key]}"></span>${esc(b.label)}`
      : `<span class="dot"></span><span class="muted">${ready ? "Chưa kết luận" : s.status === "analyzing" ? "Đang phân tích" : "Chờ"}</span>`;
    const tip = lock || !(ready && s.picked) ? "" : ` title="${esc(nameOf(s.picked))}"`;
    return `<button class="scr${i === cur ? " on" : ""}" data-i="${i}"${i === cur ? ' aria-current="true"' : ""}${tip}><span class="st num">${esc(s.stage)}</span><span class="pk">${pick}</span><span class="vd">${vd}</span></button>`;
  });
  setq($("screens"), items.join(""));
  const sm = S.guess.on ? (({ n, match }) => ({ judged: n, matched: match }))(guessTally()) : g.summary || { judged: 0, matched: 0 };
  if (g.heldout_locked && !S.guess.on) { // held-out chua cham: server da bo lua chon/khop-lech, o day chi bao ly do
    setq($("sum"), `<span class="muted">${esc(g.heldout_note || "Video held-out: ẩn so sánh với lựa chọn người chơi tới khi chấm (sau 21/12)")}</span><br>Hướng: ${esc(routeText(g))}`);
    return;
  }
  setq($("sum"), `<b class="num">${sm.matched} / ${sm.judged}</b>${S.guess.on ? "màn đoán khớp gợi ý" : "màn khớp gợi ý"}<br>${S.guess.on ? "Chế độ đoán trước" : "Hướng: " + esc(routeText(g))}`);
}

// ---- panel ket luan ----
const READING = '<span class="muted">Đang đọc thẻ…</span>';
function vlineHtml(scr, ev, idle, before) {
  if (before) return '<span class="muted">Chưa tới màn chọn lõi đầu tiên</span>';
  if (hidden(scr)) return `<span class="muted">${idle ? "Đoán trước · gợi ý màn " + esc(scr.stage) + " đang ẩn" : ev ? "Video đã dừng · gợi ý đang ẩn" : "Đang phân tích màn này…"}</span>`;
  if (idle) return `<span class="muted">Đang ngoài màn chọn lõi · giữ kết quả ${esc(scr.stage)}</span>`;
  if (!ev) return '<span class="muted">Đang phân tích màn này…</span>';
  if (reading(scr, ev)) return READING;
  const g = guessOf(scr);
  const rr = rerolls(planData(ev));
  if (g) { // phan "Nguoi choi chon" chuyen xuong tieu de, dong nay chi giu ket qua doan
    let line = g.line.split(" · Người chơi")[0];
    // ket luan DOI: dai la so voi o diem cao nhat (khong phai o nen doi), khong goi la "goi y"
    if (rr) line = line.replace(/gợi ý ô (\d)/, "ô điểm cao nhất là ô $1").replace("Khớp gợi ý", "Khớp ô điểm cao nhất");
    return `<span style="color:${g.band ? BAND_COLOR[g.band.key] : "var(--t2)"}" title="${esc(g.line)}">${g.band ? markHtml(g.band.mark) + " " : ""}${escW(line)}</span>`;
  }
  const j = judged(scr, ev);
  if (!scr.picked || !j.c) return `<span class="muted">Chưa rõ lõi bạn chọn · gợi ý theo ${esc(PLAN_NAME[S.sel])}</span>`;
  const same = (j.c.plan_key || "all") === S.sel;
  if (same) {
    const b = j.c.band;
    if (!b) return '<span class="muted">Lõi bạn chọn không nằm trong 3 ô lúc này</span>';
    // ket luan DOI: dai la so voi o diem cao nhat, khong phai o nen doi (bands.py / review.build_choice)
    return `<span style="color:${BAND_COLOR[b.key]}">${markHtml(b.mark)} ${esc(b.label)}${rr ? " ô điểm cao nhất" : ""} theo ${esc(PLAN_NAME[S.sel])}</span>`;
  }
  const r = reScored(scr, ev);
  if (!r) return `<span class="muted">Lõi bạn chọn không có trong 3 ô lúc này · theo ${esc(PLAN_NAME[S.sel])}</span>`;
  if (rr) { // scr.picked = lua chon CUOI cua man (nhan), khong phai o dang doi luc do
    if (r.same) return `<span style="color:var(--close)">Bạn giữ ô hệ thống khuyên làm mới · theo ${esc(PLAN_NAME[S.sel])}</span>`;
    const pk = planData(ev).slots.find((x) => x.api_name === scr.picked);
    return `<span style="color:var(--t2)">Ô nên làm mới: ô ${planData(ev).slots.find((x) => x.recommended).slot + 1} · bạn lấy ô ${pk.slot + 1}</span>`;
  }
  return r.same ? `<span style="color:var(--ok)">${CHECK_SVG} Khớp gợi ý theo ${esc(PLAN_NAME[S.sel])}</span>`
    : `<span style="color:var(--t2)">Khác gợi ý theo ${esc(PLAN_NAME[S.sel])}</span>`;
}

function headHtml(scr, ev, idle) {
  const pd = planData(ev);
  if (hidden(scr)) return `<span class="s">Đoán trước màn ${esc(scr.stage)}</span><br>${idle ? "Video sẽ dừng khi tới màn này" : "Bấm 1 / 2 / 3 để chọn ô bạn sẽ lấy"}`;
  if (reading(scr, ev)) return READING;
  const g = guessOf(scr), gs = g && pd ? pd.slots.find((s) => s.slot === g.picked_slot) : null;
  if (gs && !gs.unread) {
    const rec = pd.slots.find((s) => s.recommended);
    if (rec) { // dung thi con cho ghi nguoi choi chon; sai thi tieu de da day 2 dong (nguoi choi chon: xem cot trai / the "Ban chon")
      const who = scr.picked ? ` <span class="muted">Người chơi chọn ${esc(nameOf(scr.picked))}.</span>` : "";
      if (rerolls(pd)) return (gs.slot === rec.slot ? `Bạn đoán <span class="s">${esc(gs.name)}</span>, cũng là ô nên làm mới.` : `Bạn đoán ${esc(gs.name)}. Nên làm mới ô ${rec.slot + 1}: <span class="s">${esc(rec.name)}</span>.`) + who;
      return gs.slot === rec.slot ? `Bạn đoán <span class="s">${esc(gs.name)}</span>, đúng gợi ý.${who}` : `Bạn đoán ${esc(gs.name)}. Gợi ý: <span class="s">${esc(rec.name)}</span>.`;
    }
  }
  const j = judged(scr, ev);
  if (rerolls(pd)) { // o "recommended" la o nen DOI, khong phai goi y chon: khong in "dung goi y"
    const rec = pd.slots.find((s) => s.recommended);
    if (j.pickedName && rec) return j.pickedName === rec.name ? `Bạn lấy <span class="s">${esc(j.pickedName)}</span>. Nên làm mới chính ô này (ô ${rec.slot + 1}).`
      : `Bạn lấy ${esc(j.pickedName)}. Nên làm mới ô ${rec.slot + 1}: <span class="s">${esc(rec.name)}</span>.`;
    return esc(pd.verdict.headline || "");
  }
  let sug = null;
  if (j.c && (j.c.plan_key || "all") === S.sel) sug = j.sugName;
  else { const r = reScored(scr, ev); sug = r ? r.sugName : null; }
  if (!j.pickedName || !sug) return esc(pd && pd.verdict ? pd.verdict.headline : "");
  const pk = esc(j.pickedName), sg = esc(sug);
  return j.pickedName === sug ? `Bạn lấy <span class="s">${pk}</span>, đúng gợi ý.` : `Bạn lấy ${pk}. Gợi ý: <span class="s">${sg}</span>.`;
}

// Thieu vang ghi theo "co/can + moc" (it gay hoang hon con so thieu tran): can = vang len cap + vang phai con.
const shortGoal = (sh) => (sh.need_level && sh.level_cost ? `lên ${sh.need_level} + giữ ${sh.need_gold}` : `giữ ${sh.need_gold}`);
const shortHave = (sh) => `Vàng ${sh.gold}/${sh.level_cost + sh.need_gold} cho mốc ${sh.stage} (${shortGoal(sh)})`;

// so HUD cu: chi canh bao khi lan doc cuoi truoc open_s - STALE_S (man che HUD nen so luc nao cung doc luc khoi dong)
const STALE_S = 15;
function hudHtml(h, t, scr) {
  const old = (f) => { const r = h.read_t && h.read_t[f]; return r == null || r < scr.open_s - STALE_S; };
  const st = new Set((h.stale || []).filter(old));
  const kv = (label, val, warn, tip = "") => {
    const bad = val == null || warn;
    return `<div><span>${label}</span><b class="num${bad ? " w" : ""}"${bad ? ` title="${esc(tip || (val == null ? "chưa đọc được" : "số cũ, đọc từ rất lâu trước màn chọn lõi"))}"` : ""}>${val == null ? "?" : esc(val)}</b></div>`;
  };
  const lv = h.level == null ? null : `${h.level} · ${h.xp ?? "?"}`;
  const streak = h.streak == null ? null : String(h.streak).replace("-", "−");
  const used = h.rerolls_left == null ? null : `${3 - h.rerolls_left}/3`;
  return kv("Cấp", lv, st.has("level") || st.has("xp")) + kv("Vàng", h.gold, st.has("gold")) +
    kv("Máu", h.hp, st.has("hp")) + kv("Chuỗi", streak, st.has("streak")) +
    kv("Đã đổi", used, false, "Số lần đã đổi thẻ lõi ở màn này (trên 3)") + kv("Thời điểm", fmtT(t), false);
}

export function renderPanel(scr, ev, idle, t) {
  $("crumbStage").textContent = scr.stage;
  const before = idle && t < scr.open_s;   // truoc man dau: player da bo ev
  put($("vline"), vlineHtml(scr, ev, idle, before));
  $("vline").title = $("vline").textContent;
  const pd = planData(ev);
  put($("head"), ev ? headHtml(scr, ev, idle) : `<span class="muted">${before ? "Video chưa tới màn 2-1" : "Đang phân tích…"}</span>`);
  const shown = ev && pd && pd.verdict && !hidden(scr) && !reading(scr, ev);
  const edgeAlt = shown ? gem(pd.verdict.edge_alt) : null;
  const edge = edgeAlt ? edgeAlt.text : shown ? (pd.verdict.edge || "") : "";
  // Thieu vang theo huong dang chon (plan-shortage.md): chi khi da chon F9/F8/R, Moi huong khong xet.
  const short = ev && pd && pd.shortage && S.sel !== "all" && !hidden(scr) ? pd.shortage.text : "";
  // Dong 2 dong: canh bao ngan ("Vang 18/70 cho moc 4-2 (len 8 + giu 40)") dung TRUOC de khong bi cat; cau day du o tooltip.
  const shortTag = short ? `<span class="short">${WARN_SVG} ${esc(shortHave(pd.shortage))}</span>` : "";
  put($("why"), shortTag + (shortTag && edge ? " · " : "") + (edgeAlt ? linesHtml([edgeAlt]) : escW(edge)));
  $("why").title = hidden(scr) ? "" : [edge, short && "⚠ " + short, ev && ev.summary].filter(Boolean).join("\n");
  put($("hud"), ev ? hudHtml(ev.hud, ev.t, scr) : ["Cấp", "Vàng", "Máu", "Chuỗi", "Đã đổi", "Thời điểm"].map((l) => `<div><span>${l}</span><b class="num muted">—</b></div>`).join(""));
  const held = ev ? ev.held || [] : [];
  put($("held"), held.length ? held.map((a) => `<span class="it" title="${esc(nameOf(a))}">${iconHtml(a, nameOf(a))}<span class="ell">${esc(nameOf(a))}</span></span>`).join("") : `<span class="none">${ev ? "Chưa có" : "—"}</span>`);
  const econAlt = ev && !hidden(scr) ? gem(ev.hud.ctx_alt) : null;
  const tips = econAlt ? linesText(econAlt) : ev && !hidden(scr) ? (ev.hud.econ || ev.state_note || "") : "";
  put($("tips"), econAlt ? linesHtml(econAlt) : esc(tips));
  $("tips").title = tips;
}
const fmtT = (t) => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");

// ---- bang so sanh ----
// Ket luan DOI: o "recommended" la o nen reroll (thuong la o kem nhat), khong phai o nen chon
const rerolls = (pd) => !!(pd && pd.verdict && pd.verdict.action === "ĐỔI");

// Moi o toi da 2 the: (Goi y | Nen doi) + (Ban doan | Ban chon). O nen doi trung o da chon van giu "Ban chon".
function tagsHtml(slot, scr, reroll, rd) {
  const out = [];
  if (slot.recommended && !rd) out.push(reroll ? '<span class="tag tr" title="Ô nên làm mới (reroll), không phải ô nên chọn">Nên làm mới</span>' : '<span class="tag tg">Gợi ý</span>');
  const gi = S.guess.on && guessed(scr) ? S.guess.picks[scr.stage] : null;
  const isPick = !!(scr.picked && slot.api_name === scr.picked);
  if (gi === slot.slot) out.push(`<span class="tag tp" title="Ô bạn đoán${isPick ? " (cũng là lõi người chơi chọn)" : ""}">Bạn đoán</span>`);
  else if (isPick) out.push('<span class="tag ty">Bạn chọn</span>');
  return out;
}

export function renderCmp(scr, ev, idle) {
  const pd = planData(ev);
  const slots = pd ? pd.slots : [];
  const det = ev && ev.detail ? (ev.detail[S.sel] || ev.detail.all) : null;
  const lock = hidden(scr);
  $("cmp").classList.toggle("dim", idle);
  $("cmp").classList.toggle("lock", !!(lock && !idle && ev));
  $("bDet").classList.toggle("on", S.detail);
  $("bDet").setAttribute("aria-pressed", S.detail);
  $("labS").textContent = S.detail ? "Gốc" : "Điểm";
  $("labP").textContent = S.detail ? "Hướng" : "Hướng hợp";
  $("labP").title = S.detail ? "Điểm cộng/trừ do hướng đang chọn; tổng = gốc + hướng (đã cộng hướng)" : "Hướng nào chọn ô này: F9 / F8 / R sáng = hướng đó sẽ chọn ô này";
  $("labS").title = S.detail ? "Điểm gốc của lõi, chưa tính hướng" : "Điểm tổng của lõi (đã tính hướng đang chọn)";
  $("labR").textContent = S.detail ? "Lõi · còn lại" : "Lý do";
  $("labR").title = S.detail ? "Lõi: phần cộng/trừ do chính lõi · Còn lại: phần dư, gần 0 là bình thường" : "";
  const mode = phrMode();
  $("phr").hidden = !S.phr.on;
  document.querySelectorAll("#phr button").forEach((b) => {
    b.setAttribute("aria-pressed", b.dataset.mode === mode);
    b.classList.toggle("on", b.dataset.mode === mode);
    b.disabled = b.dataset.mode === "phrasebook" && !S.phr.phrasebook;
  });
  document.querySelectorAll("#seg button").forEach((b) => {
    const k = b.dataset.plan, on = k === S.sel;
    b.classList.toggle("on", on); b.setAttribute("aria-pressed", on);
    // Nut huong dang chon ghi so vang thieu; ro chuot -> ly do day du
    const sh = on && k !== "all" && ev && !lock && ev.by_plan[k] ? ev.by_plan[k].shortage : null;
    const base = k === "all" ? "Mọi" : PLAN_LABEL[k];
    put(b, sh ? `${esc(base)}<span class="short">${WARN_SVG}${sh.missing}</span>` : esc(base));
    b.classList.toggle("has-short", !!sh);
    b.title = sh ? `${ROUTE_LABEL[k]}: ${shortHave(sh)}, thiếu ${sh.missing} vàng` : ROUTE_LABEL[k];
  });
  const planHit = Object.fromEntries(PLANS.map(([k]) => [k, ev && ev.by_plan[k] ? ev.by_plan[k].verdict : null]));
  for (let j = 0; j < 3; j++) {
    const sl = slots.find((x) => x.slot === j);
    const d = det ? det.rows.find((r) => r.slot === j) : null;
    const hc = cell("h" + j), sc = cell("s" + j), pc = cell("p" + j), rc = cell("r" + j);
    const sug = !!(sl && sl.recommended) && !lock && !rerolls(pd);
    CELLS.forEach((c) => cell(c + j).classList.toggle("sug", sug));
    if (!sl) {
      const msg = ev ? "—" : j === 0 ? "đang phân tích" : "";
      put(hc, `<span class="muted">${msg}</span>`); put(sc, ""); put(pc, ""); put(rc, "");
      continue;
    }
    const nm = sl.unread ? "Chưa đọc được" : sl.name;
    const ic = sl.unread ? '<span class="ph">?</span>' : iconHtml(sl.api_name, sl.name);
    const tier = sl.tier && !sl.unread && !lock ? `<span class="tier t${/^[AB]$/.test(sl.tier) ? sl.tier : "C"}">${esc(sl.tier)}</span>` : "";
    const tags = lock ? (idle || !ev ? [] : [`<span class="tag ty">Bấm ${j + 1}</span>`]) : tagsHtml(sl, scr, rerolls(pd), reading(scr, ev));
    put(hc, `<span class="ic">${ic}${tier}</span><b class="cl2" title="${esc(nm)}">${esc(nm)}</b><span class="tagslot${tags.length > 1 ? " two" : ""}">${tags.join("")}</span>`);
    if (lock) {
      const dash = '<span class="muted">—</span>';
      put(sc, dash); put(pc, dash); put(rc, dash);
    } else if (S.detail && d) {
      put(sc, `<b class="num sc">${fmt(d.base)}</b><span class="mini"><i style="width:${Math.max(0, Math.min(1, d.base)) * 100}%"></i></span>`);
      put(pc, `<b class="num">${sgn(d.plan)}</b><span class="muted" title="tổng = gốc + hướng">tổng (đã cộng hướng)</span><b class="num">${fmt(d.total)}</b>`);
      put(rc, `<span class="rs det">Lõi ${sgn(d.core)} · Còn lại ${sgn(d.other)}${d.off_damage ? "<br>lệch hướng sát thương" : ""}</span>`);
    } else {
      put(sc, sl.score == null ? '<span class="muted">—</span>' : `<b class="num sc">${fmt(sl.score)}</b><span class="mini"><i style="width:${Math.max(0, Math.min(1, sl.score)) * 100}%"></i></span><span class="muted num rk">#${sl.rank ?? "–"}</span>`);
      put(pc, '<span class="pl">' + PLANS.map(([k, lb]) => { const v = planHit[k]; return `<i class="${v && v.action === "CHỌN" && v.slot === j ? "" : "off"}">${lb}</i>`; }).join("") + "</span>");
      const alt = sl.unread ? null : gem(sl.reasons_alt);
      const raw = sl.unread && sl.raw_text && sl.raw_text.trim().toLowerCase() !== "chưa đọc" ? sl.raw_text.trim() : ""; // chu tho OCR chi hien khi co noi dung that
      const why = sl.unread ? `Chưa đọc được${raw ? ": “" + raw + "”" : ""}` : alt && alt.length ? linesText(alt) : (sl.reasons || []).join(" · ") || "—";
      put(rc, `<span class="rs cl2${sl.unread ? " raw" : ""}" title="${esc(why)}">${alt && alt.length ? linesHtml(alt) : escW(why)}</span>`);
    }
  }
}

// ---- chip tren video ----
export function placeChips() {
  const r = S.regions;
  document.querySelectorAll(".ochip").forEach((c, j) => {
    const b = r && r.card_text && r.card_text[j];
    if (b) { c.style.left = (b.x + b.w / 2) * 100 + "%"; c.style.top = (b.y + b.h + 0.084) * 100 + "%"; }
  });
}

export function renderChips(scr, ev, show) {
  const pd = planData(ev);
  document.querySelectorAll(".ochip").forEach((c, j) => {
    const chip = pd && pd.chips.find((x) => x.slot === j);
    const sl = pd && pd.slots.find((x) => x.slot === j);
    const on = show && chip && S.overlay === "compact" && !hidden(scr);
    c.classList.toggle("hide", !on);
    c.classList.toggle("best", !!(on && sl && sl.recommended && !rerolls(pd)));
    if (!chip) return;
    const toks = (chip.mark ? chipPlans(chip.mark.tokens) : chip.tokens).join(" · ");
    c.innerHTML = `<span class="t" style="background:${chip.tier === "A" ? "#3ddc97" : "#9DD5D7"}">${esc(chip.tier || "?")}</span>${esc(toks)}`;
  });
}

// ---- timeline ----
export function renderMarks(cur, dur) {
  const g = S.game;
  const h = g.screens.map((s, i) => {
    const b = bandShown(s);
    return `<button class="mk${i === cur ? " cur" : ""}" data-i="${i}"${i === cur ? ' aria-current="true"' : ""} tabindex="-1" style="left:${(s.open_s / dur) * 100}%;${b ? `background:${BAND_COLOR[b.key]}` : ""}" aria-label="Màn ${esc(s.stage)}${b ? " · " + esc(b.label) : ""}" title="${esc(s.stage)}${b ? " · " + esc(b.label) : ""}"></button>`;
  }).join("");
  setq($("marks"), h);
}

export { flashState, flash };
