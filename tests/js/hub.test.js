// Test trinh duyet cho admin hub + trang duyet (node:test + puppeteer).
// Chay hub that (tests/js/serve_hub.py) tren BAN SAO file nhan; loi/tu choi luu gia bang chan request.
"use strict";
const { test, before, after } = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { spawn } = require("node:child_process");
const puppeteer = require("puppeteer");

const ROOT = path.resolve(__dirname, "..", "..");
const PLAYTEST = "minh_07";               // video development: luu duoc ca khi held-out da cham
let hub, base, browser;

function python() {
  if (process.env.HUB_PYTHON) return process.env.HUB_PYTHON;
  const win = path.join(ROOT, ".venv", "Scripts", "python.exe");
  const nix = path.join(ROOT, ".venv", "bin", "python");
  return fs.existsSync(win) ? win : fs.existsSync(nix) ? nix : "python";
}

before(async () => {
  hub = spawn(python(), [path.join(__dirname, "serve_hub.py")], { cwd: ROOT, stdio: ["pipe", "pipe", "pipe"] });
  let err = "";
  hub.stderr.on("data", (d) => { err += d; });
  base = await new Promise((resolve, reject) => {
    let out = "";
    const timer = setTimeout(() => reject(new Error("hub không chạy: " + err)), 120000);
    hub.stdout.on("data", (d) => {
      out += d;
      const m = out.match(/READY (\d+)/);
      if (m) { clearTimeout(timer); resolve(`http://127.0.0.1:${m[1]}`); }
    });
    hub.on("exit", (code) => reject(new Error(`hub thoát ${code}: ${err}`)));
  });
  browser = await puppeteer.launch({ headless: true });
});

after(async () => {
  if (browser) await browser.close();
  if (hub) {
    const done = new Promise((r) => hub.on("exit", r));
    hub.stdin.end();                     // server tu dung + xoa thu muc tam
    await Promise.race([done, new Promise((r) => setTimeout(r, 5000))]);
    if (hub.exitCode === null) hub.kill();
  }
});

async function open(url, { intercept } = {}) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1366, height: 768 });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  if (intercept) {
    await page.setRequestInterception(true);
    page.on("request", (req) => { if (!intercept(req)) req.continue(); });
  }
  page.errors = errors;
  await page.goto(base + url, { waitUntil: "networkidle0" });
  return page;
}

const norm = (s) => s.normalize("NFD").replace(/\p{Mn}/gu, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
const acRows = (page) => page.$$eval("#hub-ac .hub-ac-row", (rs) => rs.map((r) => r.firstChild.textContent));
const acOpen = (page) => page.$eval("#hub-ac", (b) => b.style.display !== "none").catch(() => false);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

test("ô gợi ý playtest: gõ không dấu, Enter, chuột, phím xuống, Esc, ARIA", async () => {
  const page = await open(`/review/playtest/${PLAYTEST}/`);
  const sel = "input.picked";
  await page.click(sel);
  await sleep(50);
  assert.equal(await acOpen(page), false, "bấm vào ô không được tự bung danh sách");

  await page.$eval(sel, (i) => { i.value = ""; });
  await page.type(sel, "xuc xac");
  assert.equal(await acOpen(page), true);
  const rows = await acRows(page);
  assert.ok(rows.length > 0 && norm(rows[0]).includes("xuc xac"), `hàng đầu phải khớp "xuc xac": ${rows[0]}`);
  const aria = await page.$eval(sel, (i) => [i.getAttribute("role"), i.getAttribute("aria-expanded"), i.getAttribute("aria-activedescendant")]);
  assert.deepEqual(aria.slice(0, 2), ["combobox", "true"]);
  assert.ok(await page.$(`#${aria[2]}[role=option][aria-selected=true]`), "aria-activedescendant trỏ tới option đang chọn");
  assert.equal(await page.$eval("#hub-ac", (b) => b.getAttribute("role")), "listbox");
  await page.keyboard.press("Enter");
  assert.equal(await acOpen(page), false);
  const picked = await page.evaluate(() => STATE.labels.screens[0].picked);
  const want = await page.evaluate((v) => STATE.options.find((o) => o.vi === v).api[0], rows[0]);
  assert.equal(picked, want, "Enter chọn hàng đầu và trang đọc được apiName");

  // chuot: chon hang thu hai
  await page.$eval(sel, (i) => { i.value = ""; i.focus(); });
  await page.type(sel, "thuc vat");
  const rows2 = await acRows(page);
  assert.ok(rows2.length >= 1);
  const target = rows2[Math.min(1, rows2.length - 1)];
  const handles = await page.$$("#hub-ac .hub-ac-row");
  await handles[Math.min(1, rows2.length - 1)].click();
  assert.equal(await page.$eval(sel, (i) => i.value), target);

  // phim xuong / nhay dup: ca danh sach; Esc dong
  const total = await page.evaluate(() => STATE.options.length);
  await page.focus(sel);
  await page.keyboard.press("ArrowDown");
  assert.equal((await acRows(page)).length, total);
  await page.keyboard.press("Escape");
  assert.equal(await acOpen(page), false);
  await page.click(sel, { clickCount: 2 });
  assert.equal((await acRows(page)).length, total);
  await page.keyboard.press("Escape");
  assert.deepEqual(page.errors, []);
  await page.close();
});

test("ô gợi ý: chuyển nhanh sang ô khác không xoá ô vừa chọn, ô mới vẫn mở", async () => {
  const page = await open(`/review/playtest/${PLAYTEST}/`);
  const slot = (i) => `section.screen:first-of-type .offer:first-of-type input.card[data-slot="${i}"]`;
  await page.$eval(slot(0), (i) => { i.value = ""; i.focus(); });
  await page.type(slot(0), "xuc xac");
  const first = (await acRows(page))[0];
  await page.keyboard.press("Enter");          // chon -> change -> trang ve lai
  await page.click(slot(1));
  await page.$eval(slot(1), (i) => { i.value = ""; });
  await page.type(slot(1), "thuc vat", { delay: 5 });
  await sleep(300);                            // qua hen gio dong 120 ms cua o cu
  assert.equal(await acOpen(page), true, "danh sách của ô mới không bị hẹn giờ ô cũ đóng");
  assert.equal(await page.$eval(slot(1), (i) => i.getAttribute("aria-expanded")), "true");
  assert.equal(await page.$eval(slot(0), (i) => i.value), first, "ô trước giữ tên đã chọn");
  await page.close();
});

test("ô gợi ý: tên có dấu phẩy được khớp nguyên tên", async () => {
  const page = await open(`/review/playtest/${PLAYTEST}/`);
  const opt = await page.evaluate(() => STATE.options.find((o) => o.vi.includes(",")));
  assert.ok(opt, "dữ liệu phải có ít nhất một lõi tên có dấu phẩy");
  const sel = "input.picked";
  await page.$eval(sel, (i) => { i.value = ""; i.focus(); });
  await page.type(sel, norm(opt.vi));
  const rows = await acRows(page);
  const idx = rows.indexOf(opt.vi);
  assert.ok(idx >= 0, `danh sách phải có "${opt.vi}"`);
  for (let k = 0; k < idx; k++) await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  assert.equal(await page.evaluate(() => STATE.labels.screens[0].picked), opt.api[0]);
  assert.equal(await page.$eval(sel, (i) => i.value), opt.vi);
  await page.close();
});

test("ô gợi ý dùng chung ở core-items (itemlist) và item-labels (items)", async () => {
  const core = await open("/review/core-items/");
  await core.select("#filter", "all");
  const inp = "input[data-ac=itemlist]";
  const { label, api, champ } = await core.evaluate(() => {
    const label = S.labels.find((l) => /[^\x00-\x7F]/.test(l.split(" (")[0]));
    const input = document.querySelector("input[data-ac=itemlist]");
    return { label, api: S.byLabel[label], champ: input.dataset.api };
  });
  const before = await core.evaluate((c) => edits[c].carry.concat(edits[c].secondary).flatMap((s) => s.items).length, champ);
  await core.focus(inp);
  await core.type(inp, norm(label.split(" (")[0]));
  assert.ok((await acRows(core)).includes(label));
  const rows = await acRows(core);
  for (let k = 0; k < rows.indexOf(label); k++) await core.keyboard.press("ArrowDown");
  await core.keyboard.press("Enter");
  const items = await core.evaluate((c) => edits[c].carry.concat(edits[c].secondary).flatMap((s) => s.items), champ);
  assert.ok(items.includes(api) && items.length >= before, "món đã thêm vào bộ");
  assert.deepEqual(core.errors, []);
  await core.close();

  const il = await open("/review/item-labels/");
  assert.equal(await il.$eval("#onlyTodo", (c) => c.checked), false, "mac dinh hien tat ca khung");
  await il.waitForSelector("input[data-ac=items]");
  const opt = await il.evaluate(() => state.options.find((o) => o.vi && /[^\x00-\x7F]/.test(o.vi)));
  const box = "input[data-ac=items]";
  await il.focus(box);
  await il.type(box, norm(opt.vi));
  const r = await acRows(il);
  assert.ok(r.includes(opt.vi), `gõ không dấu phải ra "${opt.vi}"`);
  for (let k = 0; k < r.indexOf(opt.vi); k++) await il.keyboard.press("ArrowDown");
  await il.keyboard.press("Enter");
  assert.equal(await il.evaluate(() => unsaved), true);
  assert.match(await il.$eval("#status", (s) => s.textContent), /chưa lưu/);
  assert.equal(await il.$$eval("img:not([loading=lazy])", (xs) => xs.filter((x) => x.closest(".cands")).length), 0,
    "ảnh icon đồ phải lazy");
  assert.deepEqual(il.errors, []);
  await il.close();
});

test("Lưu bị từ chối: giữ nháp, tải lại thì khôi phục được, lưu được thì xoá nháp", async () => {
  let reply = { status: 400, body: { ok: false, errors: ["test: từ chối"] } };
  const intercept = (req) => {
    if (req.method() === "POST" && req.url().endsWith("/api/save")) {
      req.respond({ status: reply.status, contentType: "application/json", body: JSON.stringify(reply.body) });
      return true;
    }
    return false;
  };
  const url = `/review/playtest/${PLAYTEST}/`;
  const page = await open(url, { intercept });
  await page.evaluate(() => localStorage.clear());
  const gold = 'input.hud[data-key="gold"]';
  await page.$eval(gold, (i) => { i.value = ""; });
  await page.type(gold, "77");
  await page.$eval(gold, (i) => i.blur());
  assert.equal(await page.evaluate(() => HubPage.isDirty()), true, "sửa xong phải là chưa lưu");
  await page.keyboard.down("Control"); await page.keyboard.press("s"); await page.keyboard.up("Control");
  await page.waitForFunction(() => document.querySelector("#status").classList.contains("bad"));
  const key = `hub-draft:${new URL(page.url()).pathname}`;
  assert.ok(await page.evaluate((k) => localStorage.getItem(k), key), "phải có nháp trong localStorage");

  page.on("dialog", (d) => d.accept());       // beforeunload khi tai lai
  await page.reload({ waitUntil: "networkidle0" });
  assert.notEqual(await page.$eval(gold, (i) => i.value), "77");
  await page.waitForSelector(".hub-draft");
  await page.click(".hub-draft-restore");
  assert.equal(await page.$eval(gold, (i) => i.value), "77");

  reply = { status: 200, body: { ok: true, verified: 3 } };
  await page.click("#save");
  await page.waitForFunction(() => document.querySelector("#status").classList.contains("ok"));
  assert.equal(await page.evaluate((k) => localStorage.getItem(k), key), null, "lưu được thì xoá nháp");
  assert.equal(await page.evaluate(() => HubPage.isDirty()), false);
  await page.close();
});

test("beforeunload khi còn sửa chưa lưu (item-grants, reason-kinds)", async () => {
  for (const [url, act] of [
    ["/review/item-grants/", (p) => p.click("section.aug button.pick")],
    ["/review/reason-kinds/", async (p) => { await p.select("#filter", "all"); await p.click(".s button.pick"); }],
  ]) {
    const page = await open(url);
    await act(page);
    assert.equal(await page.evaluate(() => HubPage.isDirty()), true, url);
    const dialog = new Promise((r) => page.once("dialog", async (d) => { r(d.type()); await d.dismiss(); }));
    page.goto(base + "/").catch(() => {});
    assert.equal(await Promise.race([dialog, sleep(5000).then(() => "none")]), "beforeunload", url);
    await page.close();
  }
});

test("duyệt gộp: khung con không có link về hub, khung sửa dở làm trang gộp báo chưa lưu", async () => {
  const page = await open(`/review/playtest-all/?ids=${PLAYTEST}`);
  const frame = await (await page.waitForSelector("iframe")).contentFrame();
  await frame.waitForFunction(() => document.querySelector("input.hud"));
  assert.equal(await frame.$eval(".hub-back", (n) => getComputedStyle(n).display), "none");
  assert.equal(await page.evaluate(() => HubPage.isDirty()), false);
  await frame.$eval('input.hud[data-key="hp"]', (i) => { i.value = "42"; i.dispatchEvent(new Event("change", { bubbles: true })); });
  assert.equal(await page.evaluate(() => HubPage.isDirty()), true);
  await page.waitForFunction(() => document.querySelector("#unsaved").textContent.includes("minh_07"), { timeout: 3000 });
  await page.close();
});

test("huy hiệu khoá ghi khi đang đóng băng", async () => {
  const page = await open("/review/core-items/");
  await page.waitForSelector(".write-lock");
  assert.equal(await page.$eval(".write-lock", (n) => n.textContent), "Đã khoá ghi");
  assert.equal(await page.$eval("#save", (b) => b.disabled), true);
  await page.close();
  const pt = await open(`/review/playtest/${PLAYTEST}/`);    // playtest development van luu duoc
  await sleep(200);
  assert.equal(await pt.$(".write-lock"), null);
  await pt.close();
});

test("api/state lỗi: mọi trang duyệt hiện khung lỗi, không treo 'Đang tải…'", async () => {
  const intercept = (req) => {
    if (/\/api\/(state|review-pages)$/.test(req.url())) {
      req.respond({ status: 500, contentType: "text/plain", body: "boom" });
      return true;
    }
    return false;
  };
  for (const url of ["/review/features/", "/review/core-items/", "/review/item-labels/", "/review/plan-labels/",
                     "/review/reason-kinds/", "/review/item-grants/", `/review/playtest/${PLAYTEST}/`, "/review/playtest-all/"]) {
    const page = await open(url, { intercept });
    await page.waitForSelector(".hub-error", { timeout: 5000 });
    const text = await page.$eval(".hub-error", (n) => n.textContent);
    assert.match(text, /Không tải được dữ liệu/, url);
    assert.match(text, /HTTP 500/, url);
    assert.ok(!(await page.evaluate(() => document.body.innerText.includes("Đang tải…"))), `${url} còn "Đang tải…"`);
    const save = await page.$("#save");
    if (save) assert.equal(await save.evaluate((b) => b.disabled), true, url);
    assert.deepEqual(page.errors, [], url);
    await page.close();
  }
});

test("tìm lõi theo tên tiếng Việt không dấu (trang duyệt + bảng hub)", async () => {
  const page = await open("/review/features/");
  await page.select("#fStatus", "");
  await page.type("#q", "xuc xac");
  await sleep(100);
  const names = await page.$$eval(".card .name", (ns) => ns.map((n) => n.textContent));
  assert.ok(names.some((n) => norm(n).includes("xuc xac")), `tên Việt hiện trên thẻ: ${names.join(", ")}`);
  await page.close();

  const hub = await open("/#features");
  await hub.waitForSelector("#ft-table tbody tr");
  await hub.type("#ft-q", "xuc xac");
  await sleep(400);
  const rows = await hub.$$eval("#ft-table tbody tr b", (bs) => bs.map((b) => b.textContent));
  assert.ok(rows.length > 0 && rows.some((n) => norm(n).includes("xuc xac")), rows.join(", "));
  await hub.close();
});

test("tab tổng quan hub lỗi: icon không phóng to", async () => {
  const page = await open("/", { intercept: (req) => {
    if (req.url().endsWith("/api/overview")) { req.respond({ status: 500, body: "x" }); return true; }
    return false;
  } });
  await page.waitForSelector(".error svg");
  const w = await page.$eval(".error svg", (s) => s.getBoundingClientRect().width);
  assert.ok(w <= 20, `icon lỗi rộng ${w}px`);
  await page.close();
});
