// O goi y dung chung (server phuc vu o /_hub/autocomplete.js), thay <datalist> cua trinh duyet:
// datalist chi loc theo chu CO DAU chinh xac, go khong dau ("xuc xac") khong ra gi.
//
//   HubAutocomplete.register("augments", (input) => ["Xúc Xắc Ma Pháp", {value: "Kiếm B.F.", hint: "B.F. Sword"}, ...])
//   <input data-ac="augments">
//
// Hanh vi (giu nguyen ban da duyet o trang playtest):
//   - bam vao o KHONG tu bung danh sach; go chu thi hien (loc bo dau, ten bat dau bang chu go len dau)
//   - phim xuong hoac nhay dup: hien ca danh sach; len/xuong di chuyen; Enter/bam chuot chon; Esc dong
//   - chon xong: gan value + phat su kien "change" (bubbles) cho trang tu doc
//   - roi o: hen gio dong CHI khi danh sach van thuoc dung o vua roi (chuyen nhanh sang o khac khong xoa o moi)
(() => {
  const norm = (s) => String(s ?? "").normalize("NFD").replace(/\p{Mn}/gu, "")
    .replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().trim();
  const sources = {};
  const AC = { box: null, inp: null, items: [], idx: -1 };
  const BOX_ID = "hub-ac";

  const isAc = (el) => el instanceof HTMLInputElement && !!el.dataset.ac && !!sources[el.dataset.ac];
  const valueOf = (it) => (typeof it === "string" ? it : it.value);
  const hintOf = (it) => (typeof it === "string" ? "" : it.hint || "");

  function box() {
    if (!AC.box) {
      AC.box = document.createElement("div");
      AC.box.id = BOX_ID;
      AC.box.className = "hub-ac";
      AC.box.setAttribute("role", "listbox");
      AC.box.style.display = "none";
      document.body.appendChild(AC.box);
    }
    return AC.box;
  }

  function decorate(inp) {
    if (inp.getAttribute("role") === "combobox") return;
    inp.setAttribute("role", "combobox");
    inp.setAttribute("aria-autocomplete", "list");
    inp.setAttribute("aria-expanded", "false");
    inp.setAttribute("aria-controls", BOX_ID);
    inp.setAttribute("autocomplete", "off");
  }

  function open() { return !!AC.box && AC.box.style.display !== "none"; }

  function hide() {
    if (AC.box) AC.box.style.display = "none";
    if (AC.inp) { AC.inp.setAttribute("aria-expanded", "false"); AC.inp.removeAttribute("aria-activedescendant"); }
    AC.inp = null; AC.idx = -1;
  }

  function draw() {
    const b = box();
    b.textContent = "";
    AC.items.forEach((it, i) => {
      const row = document.createElement("div");
      row.className = "hub-ac-row" + (i === AC.idx ? " on" : "");
      row.id = `${BOX_ID}-opt-${i}`;
      row.setAttribute("role", "option");
      row.setAttribute("aria-selected", i === AC.idx ? "true" : "false");
      row.textContent = valueOf(it);
      const hint = hintOf(it);
      if (hint && hint !== valueOf(it)) {
        const small = document.createElement("small");
        small.textContent = hint;
        row.appendChild(small);
      }
      row.addEventListener("mousedown", (e) => { e.preventDefault(); pick(valueOf(it)); });
      b.appendChild(row);
    });
    if (AC.inp) {
      if (AC.idx >= 0) AC.inp.setAttribute("aria-activedescendant", `${BOX_ID}-opt-${AC.idx}`);
      else AC.inp.removeAttribute("aria-activedescendant");
    }
    const on = b.children[AC.idx];
    if (on) on.scrollIntoView({ block: "nearest" });
  }

  function show(inp, all = false) {
    const fn = sources[inp.dataset.ac];
    if (!fn) return;
    const src = fn(inp) || [];
    decorate(inp);
    const q = norm(inp.value);
    const key = (it) => norm(valueOf(it) + " " + hintOf(it));
    let items = all || !q ? src.slice() : src.filter((it) => key(it).includes(q));
    if (q && !all) items.sort((a, b) => (norm(valueOf(a)).startsWith(q) ? 0 : 1) - (norm(valueOf(b)).startsWith(q) ? 0 : 1));
    if (AC.inp && AC.inp !== inp) { AC.inp.setAttribute("aria-expanded", "false"); AC.inp.removeAttribute("aria-activedescendant"); }
    AC.inp = inp; AC.items = items; AC.idx = items.length ? 0 : -1;
    if (all) AC.idx = Math.max(0, items.map(valueOf).indexOf(inp.value));
    const r = inp.getBoundingClientRect();
    Object.assign(box().style, { display: items.length ? "block" : "none", left: `${r.left + scrollX}px`,
      top: `${r.bottom + scrollY + 2}px`, minWidth: `${r.width}px` });
    inp.setAttribute("aria-expanded", items.length ? "true" : "false");
    draw();
  }

  function pick(v) {
    const inp = AC.inp;
    hide();
    if (!inp) return;
    inp.value = v;
    inp._acPicked = v;
    inp.dispatchEvent(new Event("change", { bubbles: true }));
  }

  // Sau khi chon, trinh duyet van phat them mot "change" that khi o mat focus (thuong do trang ve lai
  // va go o khoi DOM): chan ban trung do de trang khong xu ly hai lan (ve lai chong len nut dang bi go).
  document.addEventListener("change", (e) => {
    const t = e.target;
    if (e.isTrusted && t instanceof HTMLInputElement && t._acPicked !== undefined) {
      const same = t._acPicked === t.value;
      delete t._acPicked;
      if (same) e.stopImmediatePropagation();
    }
  }, true);

  document.addEventListener("focusin", (e) => { if (isAc(e.target)) decorate(e.target); });
  document.addEventListener("dblclick", (e) => { if (isAc(e.target)) show(e.target, true); });
  document.addEventListener("input", (e) => {
    if (!isAc(e.target)) return;
    delete e.target._acPicked;
    show(e.target);
  });
  document.addEventListener("keydown", (e) => {
    const t = e.target;
    if (e.key === "ArrowDown" && isAc(t) && (t !== AC.inp || !open())) {
      e.preventDefault();
      show(t, true);
      return;
    }
    if (!AC.inp || t !== AC.inp || !open()) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const n = AC.items.length;
      AC.idx = (AC.idx + (e.key === "ArrowDown" ? 1 : -1) + n) % n;
      draw();
    } else if (e.key === "Enter" && AC.idx >= 0) {
      e.preventDefault();
      pick(valueOf(AC.items[AC.idx]));
    } else if (e.key === "Escape") {
      e.preventDefault();
      hide();
    }
  });
  document.addEventListener("focusout", (e) => {
    const left = e.target;
    if (left !== AC.inp) return;
    setTimeout(() => { if (AC.inp === left && document.activeElement !== left) hide(); }, 120);
  });

  window.HubAutocomplete = {
    norm,
    register(name, fn) { sources[name] = fn; },
    hide,
    isOpen: open,
  };
})();
