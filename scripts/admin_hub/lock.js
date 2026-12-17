// Huy hieu khoa ghi cho trang duyet (server: GET api/lock). Khoa thi tat nut Luu va hien ly do.
// Server van tu choi (423) du trang co hien hay khong: day chi la phan anh lai.
(async () => {
  let lock = null;
  try {
    const r = await fetch("api/lock");
    if (r.ok) lock = (await r.json()).write_lock;
  } catch (e) { return; }
  if (!lock) return;
  const badge = document.createElement("span");
  badge.className = "write-lock";
  badge.title = lock;
  badge.textContent = "Đã khoá ghi";
  const note = document.createElement("p");
  note.className = "write-lock-note";
  note.setAttribute("role", "status");
  note.textContent = lock;
  const header = document.querySelector("header");
  const h1 = header && header.querySelector("h1, b");   // trang cu dung <b> lam tieu de
  if (h1) h1.insertAdjacentElement("afterend", badge);
  if (header) header.insertAdjacentElement("afterend", note); else document.body.prepend(note);
  const save = document.getElementById("save");
  if (save) { save.disabled = true; save.title = lock; }
})();
