"""Tao form Google tu form-paste.md: Apps Script mot cu bam + anh JPEG + huong dan + ban xem truoc.

    python scripts/build_google_form.py
    python scripts/build_google_form.py --form-dir research/261207-expert-form/form

Sinh ra trong thu muc form/:
  upload/Mxx.jpg          anh JPEG (rong <= 1200 px, quality 85) de tai len thu muc Drive
  tao-form.gs             Apps Script: chay taoForm() la ra form that
  huong-dan-tao-form.md   cac buoc cho tac gia
  xem-truoc.html          ban xem truoc local (mo bang double-click)

Gioi han Google: Apps Script ImageItem nhan blob anh toi ~ vai MB; script nay giu moi anh < 2 MB
(canh bao neu vuot). Tieu de cau hoi giu nguyen tu form-paste.md (phai chua ma man Mxx).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FORM_DIR = ROOT / "research" / "261207-expert-form" / "form"
DEFAULT_INTRO_SRC = ROOT / "research" / "261207-expert-form" / "form-va-loi-moi.md"

MAX_WIDTH = 1200
JPEG_QUALITY = 85
MAX_BYTES = 2 * 1024 * 1024

FORM_TITLE = "Khảo sát ý kiến chuyên gia: chọn lõi ĐTCL bản 18.6"
NOTE_HELP = "Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em."
RANKS = ["Thách Đấu", "Đại Cao Thủ", "Cao Thủ"]  # + "Khác" (showOtherOption)
# Ghi cong: "Co" = bao cao ghi ca ten thi dau va ten that (nguoi choi 12-08)
CREDIT_Q = "Anh/chị có muốn được ghi công (credit) trong báo cáo đồ án không?"
CREDIT_HELP = "Nếu chọn Có, tên in-game và tên thật của anh/chị sẽ được ghi ở phần lời cảm ơn của báo cáo."
CREDIT_CHOICES = ["Có", "Không"]
REAL_NAME_Q = "Tên thật"
REAL_NAME_HELP = "Chỉ cần điền nếu chọn Có ở câu trên."
GUIDE_TITLE = "Cách trả lời"
THANKS = "Em đã nhận được câu trả lời. Cảm ơn anh/chị rất nhiều!"


@dataclass
class Screen:
    code: str          # M01
    page_title: str    # "M01 · 2-1"
    image: str         # M01.png
    description: str   # khoi trong ``` ```
    q_pick: str
    pick_choices: list[str]   # "Ô 1 — <ten>" ...
    q_note: str
    q_swap: str = ""          # (c) chi co khi man co reroll
    swap_choices: list[str] = field(default_factory=list)  # "Không", "Có: <ten>" ...
    pending: bool = False


def parse_paste(text: str) -> list[Screen]:
    """Tach tung man tu form-paste.md (## Mxx · y-z [(cho duyet)])."""
    screens: list[Screen] = []
    parts = re.split(r"(?m)^## (?=M\d{2} )", text)[1:]
    for part in parts:
        head, _, body = part.partition("\n")
        pending = "chờ duyệt" in head
        m_title = re.search(r"Tiêu đề trang: `([^`]+)`", body)
        m_img = re.search(r"Ảnh: `([^`]+)`", body)
        m_desc = re.search(r"```\n(.*?)\n```", body, re.S)
        qs = {}
        for blk in re.split(r"(?m)^(?=- \([a-d]\) )", body)[1:]:
            m = re.match(r"- \(([a-d])\) tiêu đề câu hỏi: `([^`]+)`", blk)
            if m:
                qs[m.group(1)] = (m.group(2), re.findall(r"lựa chọn: `([^`]+)`", blk))
        if not (m_title and m_img and m_desc and {"a", "d"} <= set(qs)):
            raise ValueError(f"man thieu truong: {head!r}")
        title = m_title.group(1)
        screens.append(Screen(
            code=title.split()[0], page_title=title, image=m_img.group(1),
            description=m_desc.group(1), q_pick=qs["a"][0], pick_choices=qs["a"][1],
            q_note=qs["d"][0],
            q_swap=qs["c"][0] if "c" in qs else "", swap_choices=qs["c"][1] if "c" in qs else [],
            pending=pending))
    return screens


GAME_RE = re.compile(r"^Ván (\d+)/(\d+) · ")


def game_of(s: Screen) -> tuple[int, int]:
    """(van k, tong n) tu dong dau mo ta "Van k/n · Man ..."."""
    m = GAME_RE.match(s.description)
    if not m:
        raise ValueError(f"{s.code}: mo ta khong bat dau bang 'Ván k/n · '")
    return int(m.group(1)), int(m.group(2))


def screen_body(s: Screen) -> str:
    """Mo ta man bo dong dau "Van k/n · Man x-y": van da nam o tieu de trang, man o tieu de muc."""
    return s.description.split("\n", 1)[1] if "\n" in s.description else ""


def group_by_game(screens: list[Screen]) -> list[tuple[str, str, list[Screen]]]:
    """Mot trang mot van, giu thu tu: [(tieu de trang, mo ta trang, cac man)]."""
    out: list[tuple[str, str, list[Screen]]] = []
    for s in screens:
        k, n = game_of(s)
        title = f"Ván {k}/{n}"
        if out and out[-1][0] == title:
            out[-1][2].append(s)
        else:
            out.append((title, "", [s]))
    return [(t, f"{len(g)} màn chọn lõi của cùng một ván, theo thứ tự "
                f"{' → '.join(x.page_title.split(' · ')[1] for x in g)}.", g) for t, _, g in out]


def parse_block(text: str, label: str) -> str:
    """Lay doan blockquote ngay sau '**<label>**': moi dong '>' la mot doan/gach dau dong, dong '>' rong
    = dong trong (Google Form giu xuong dong trong mo ta)."""
    m = re.search(rf"\*\*{re.escape(label)}\*\*[^\n]*\n\n((?:>.*\n?)+)", text)
    if not m:
        raise ValueError(f"khong thay '{label}' trong file loi moi")
    lines = [re.sub(r"^> ?", "", ln).rstrip() for ln in m.group(1).splitlines()]
    return "\n".join(lines).strip().replace("**", "")  # Google Form khong render markdown


def parse_intro(text: str) -> str:
    return parse_block(text, "Phần mở đầu")


def parse_guide(text: str) -> str:
    return parse_block(text, "Trang hướng dẫn")


def make_jpegs(screens: list[Screen], form_dir: Path, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    warns = []
    for s in screens:
        src = form_dir / s.image
        if not src.exists():
            raise FileNotFoundError(f"thieu anh {src}; chay scripts/export_expert_form.py truoc")
        img = Image.open(src).convert("RGB")
        if img.width > MAX_WIDTH:
            img = img.resize((MAX_WIDTH, round(img.height * MAX_WIDTH / img.width)), Image.LANCZOS)
        dst = out_dir / (s.code + ".jpg")
        img.save(dst, "JPEG", quality=JPEG_QUALITY, optimize=True)
        if dst.stat().st_size >= MAX_BYTES:
            warns.append(f"{dst.name} = {dst.stat().st_size // 1024} KB (>= 2 MB)")
    return warns


def js(s: str) -> str:
    """Chuoi JS an toan (json.dumps), giu nguyen tieng Viet."""
    return json.dumps(s, ensure_ascii=False)


def js_list(items: list[str]) -> str:
    return "[" + ", ".join(js(i) for i in items) + "]"


def render_gs(screens: list[Screen], intro: str, guide: str = "") -> str:
    L: list[str] = []
    a = L.append
    a("// Tao form Google cho khao sat chuyen gia. Sinh tu scripts/build_google_form.py (dung sua tay).")
    a("// Cach dung: xem huong-dan-tao-form.md. Dien FOLDER_ID roi chay taoForm().")
    a("")
    a("// ID thu muc Drive chua cac file Mxx.jpg (phan cuoi URL thu muc: drive.google.com/drive/folders/<ID>)")
    a('const FOLDER_ID = "DIEN_ID_THU_MUC_DRIVE_VAO_DAY";')
    a(f"const TITLE = {js(FORM_TITLE)};")
    a(f"const INTRO = {js(intro)};")
    a(f"const IMAGES = {js_list([s.code + '.jpg' for s in screens])};")
    a("")
    a("function layAnh_(folder) {")
    a("  // Kiem tra du anh truoc khi tao form, tranh de lai form do dang")
    a("  const blobs = {};")
    a("  const thieu = [];")
    a("  IMAGES.forEach(function (ten) {")
    a("    const it = folder.getFilesByName(ten);")
    a("    if (it.hasNext()) { blobs[ten] = it.next().getBlob(); } else { thieu.push(ten); }")
    a("  });")
    a("  if (thieu.length) {")
    a('    throw new Error("Thieu anh trong thu muc Drive: " + thieu.join(", ") + ". Tai len du upload/*.jpg roi chay lai.");')
    a("  }")
    a("  return blobs;")
    a("}")
    a("")
    a("function taoForm() {")
    a('  if (FOLDER_ID.indexOf("DIEN_ID") === 0) { throw new Error("Chua dien FOLDER_ID o dau file."); }')
    a("  const folder = DriveApp.getFolderById(FOLDER_ID);")
    a("  const blobs = layAnh_(folder);")
    a("")
    a("  const form = FormApp.create(TITLE);")
    a("  form.setDescription(INTRO);")
    a("  form.setCollectEmail(false);")
    a("  form.setProgressBar(true);")
    a(f"  form.setConfirmationMessage({js(THANKS)});")
    a("")
    a("  // Thong tin nguoi tra loi")
    a('  form.addSectionHeaderItem().setTitle("Thông tin người trả lời");')
    a('  form.addTextItem().setTitle("Tên in-game").setRequired(true);')
    a('  form.addMultipleChoiceItem().setTitle("Rank cao nhất ở Set 18")')
    a(f"    .setChoiceValues({js_list(RANKS)}).showOtherOption(true).setRequired(true);")
    a(f"  form.addMultipleChoiceItem().setTitle({js(CREDIT_Q)}).setHelpText({js(CREDIT_HELP)})")
    a(f"    .setChoiceValues({js_list(CREDIT_CHOICES)}).setRequired(true);")
    a(f"  form.addTextItem().setTitle({js(REAL_NAME_Q)}).setHelpText({js(REAL_NAME_HELP)}).setRequired(false);")
    if guide:  # trang 2: chi co chu, khong co cau hoi
        a("")
        a(f"  form.addPageBreakItem().setTitle({js(GUIDE_TITLE)}).setHelpText({js(guide)});")
    for title, help_text, group in group_by_game(screens):
        a("")
        a(f"  // ==== {title} ====")
        a(f"  form.addPageBreakItem().setTitle({js(title)}).setHelpText({js(help_text)});")
        for s in group:
            a(f"  // ---- {s.page_title} ----")
            a(f"  form.addSectionHeaderItem().setTitle({js(s.page_title)}).setHelpText({js(screen_body(s))});")
            a(f"  form.addImageItem().setImage(blobs[{js(s.code + '.jpg')}]);")
            a(f"  form.addMultipleChoiceItem().setTitle({js(s.q_pick)})")
            a(f"    .setChoiceValues({js_list(s.pick_choices)}).setRequired(true);")
            if s.q_swap:
                a(f"  form.addMultipleChoiceItem().setTitle({js(s.q_swap)})")
                a(f"    .setChoiceValues({js_list(s.swap_choices)}).setRequired(true);")
            a(f"  form.addParagraphTextItem().setTitle({js(s.q_note)}).setHelpText({js(NOTE_HELP)})"
              ".setRequired(false);")
    a("")
    a('  Logger.log("Link chinh sua (cua tac gia): " + form.getEditUrl());')
    a('  Logger.log("Link gui cho chuyen gia: " + form.getPublishedUrl());')
    a("}")
    a("")
    return "\n".join(L)


GUIDE = """# Hướng dẫn tạo Google Form một lần bấm

Form có {n} màn ({first}..{last}). Không cần biết lập trình; làm lần lượt 7 bước.

## Các bước

1. Mở https://drive.google.com, tạo một thư mục mới (ví dụ `form-chuyen-gia`).
2. Kéo thả **toàn bộ** file trong `research/261207-expert-form/form/upload/` (`{first}.jpg` .. `{last}.jpg`) vào thư mục đó.
3. Mở thư mục trên Drive, nhìn thanh địa chỉ: `https://drive.google.com/drive/folders/XXXXXXXX`. Phần `XXXXXXXX` là **ID thư mục**, copy lại.
4. Mở https://script.google.com, bấm **Dự án mới** (New project).
5. Xoá hết code mẫu, dán toàn bộ nội dung file `tao-form.gs`. Ở dòng đầu thay `DIEN_ID_THU_MUC_DRIVE_VAO_DAY` bằng ID vừa copy (giữ dấu nháy kép). Bấm Lưu (Ctrl+S).
6. Chọn hàm `taoForm` ở thanh trên, bấm **Chạy** (Run). Lần đầu Google hỏi quyền (Drive + Forms): bấm Xem lại quyền, chọn tài khoản, Nâng cao, Đi tới dự án (không an toàn), Cho phép. Đây là script của chính mình nên an toàn.
7. Khi chạy xong, mở **Nhật ký thực thi** (Execution log) ở dưới: có hai dòng, `Link chinh sua` (để sửa form) và `Link gui cho chuyen gia` (gửi cho chuyên gia).

Nếu báo `Thieu anh trong thu muc Drive: ...` thì tải thiếu file ảnh; tải đủ rồi chạy lại (chưa tạo form nào).

## Sau khi tạo: kiểm tra cài đặt

| Việc | Cách làm |
|---|---|
| Xem thử | Mở link chỉnh sửa, bấm biểu tượng con mắt (Xem trước); kiểm tra ảnh, mô tả, các câu mỗi màn (a, c nếu màn có đổi lõi, d) |
| Lưu câu trả lời vào Sheets | Tab **Câu trả lời** (Responses), **Liên kết với Google Trang tính** (Link to Sheets) |
| Lấy CSV để chấm | Trong Sheets: Tệp, Tải xuống, CSV; đưa vào `scripts/score_expert_form.py` |
| Email | Script đã tắt thu thập email; không cần đổi |
| Giới hạn 1 câu trả lời | Bật chỉ khi người trả lời có tài khoản Google (Cài đặt) |

## Màn "chờ duyệt"

{pending_line}

Muốn bỏ màn chờ duyệt, hoặc nhãn đã đổi sau khi xem lại:

1. Sửa nhãn rồi chạy lại `python scripts/export_expert_form.py`, sau đó `python scripts/build_google_form.py`.
2. Tải lại `upload/*.jpg` lên Drive (ghi đè), dán lại `tao-form.gs`, chạy `taoForm`.
3. **Xoá form cũ** (Drive, chuột phải, Xoá) để không gửi nhầm bản cũ. Mỗi lần chạy `taoForm` tạo một form mới, không sửa form cũ.

## Giới hạn

- Script tạo form mới mỗi lần chạy; không cập nhật form đã có.
- Mỗi ảnh < 2 MB (script đã nén JPEG, rộng tối đa 1200 px).
- Mỗi trang một ván (các màn 2-1 → 3-2 → 4-2 liền nhau); thứ tự các ván đã trộn sẵn (seed 261207), đừng sắp xếp lại.
- Bản xem trước local: mở `xem-truoc.html` bằng double-click (chỉ để xem, không gửi được).

## Related

- [form-paste.md](form-paste.md) · [../form-va-loi-moi.md](../form-va-loi-moi.md)
"""


def render_guide(screens: list[Screen]) -> str:
    pend = [s.code for s in screens if s.pending]
    line = (f"Hiện có màn chờ duyệt (nhãn nháp, tác giả xem lại trước khi gửi): {', '.join(pend)}. "
            "Form vẫn chứa chúng; xem lại rồi mới gửi cho chuyên gia." if pend
            else "Hiện không có màn chờ duyệt.")
    return GUIDE.format(n=len(screens), first=screens[0].code, last=screens[-1].code,
                        pending_line=line)


# Ban xem truoc mo phong giao dien nguoi tra loi cua Google Form: moi muc (page break) mot trang,
# nut Tiep/Quay lai/Gui, thanh "Trang x/n", bao loi cau bat buoc, trang cam on. Chu giao dien theo
# ban tieng Viet cua Google Form.
CSS = """
:root{--p:#673ab7;--bg:#f0ebf8;--card:#fff;--line:#dadce0;--tx:#202124;--mut:#70757a;--err:#d93025}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/20px Roboto,Arial,sans-serif}
.wrap{max-width:640px;margin:0 auto;padding:12px 0 40px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:24px;margin:12px 0}
.title{border-top:10px solid var(--p);padding-top:22px}
.title h1{font-size:32px;line-height:40px;font-weight:400;margin:0 0 12px}
.title .desc{white-space:pre-wrap;margin:0}
.title .acc{border-top:1px solid var(--line);margin:16px -24px 0;padding:12px 24px 0;color:var(--err)}
.sec{padding:0;border:0;background:none}
.sec .tab{background:var(--p);color:#fff;font-size:16px;line-height:24px;padding:10px 24px;display:inline-block;
 border-radius:8px 8px 0 0}
.sec .body{background:#fff;border:1px solid var(--line);border-radius:0 8px 8px 8px;padding:16px 24px 24px;
 white-space:pre-wrap}
.h2{font-size:24px;line-height:32px;margin:0}
.shdesc{white-space:pre-wrap;margin:12px 0 0}  /* addSectionHeaderItem (khong sang trang) */
.q{font-size:16px;line-height:24px;margin:0 0 16px;white-space:pre-wrap}.req{color:var(--err)}
.help{color:var(--mut);font-size:12px;margin:-12px 0 16px}
img{max-width:100%;height:auto;display:block}
label{display:flex;align-items:center;gap:12px;min-height:32px;margin:4px 0;cursor:pointer}
input[type=radio]{accent-color:var(--p);width:20px;height:20px;margin:0;flex:none}
input[type=text],textarea{width:50%;border:0;border-bottom:1px solid var(--line);padding:4px 0;font:inherit;
 background:transparent;resize:none}
textarea{width:100%}
label input[type=text]{width:auto;flex:1}
input[type=text]:focus,textarea:focus{outline:0;border-bottom:2px solid var(--p)}
.bad{border-color:var(--err)}
.bad .errmsg{display:flex}
.errmsg{display:none;color:var(--err);font-size:12px;margin-top:12px;align-items:center;gap:8px}
.nav{display:flex;align-items:center;gap:12px;margin:16px 0 0;flex-wrap:wrap}
.btn{background:#fff;color:var(--p);border:1px solid var(--line);border-radius:4px;padding:9px 24px;
 font:500 14px Roboto,Arial,sans-serif;cursor:pointer}
.btn.pri{background:var(--p);color:#fff;border-color:var(--p)}
.prog{display:flex;align-items:center;gap:12px;font-size:12px;margin-left:auto}
.prog .bar{width:140px;height:10px;border-radius:5px;background:#e0e0e0;overflow:hidden}
.prog .bar i{display:block;height:10px;background:var(--p)}
.clear{color:var(--p);margin-left:auto;cursor:pointer;font:500 14px Roboto,Arial,sans-serif;background:none;border:0}
.page{display:none}.page.on{display:block}
.foot{color:var(--mut);font-size:12px;text-align:center;margin-top:24px}
.foot b{display:block;font-size:22px;color:#5f6368;font-weight:400;margin-top:8px}
.preview{background:#fef7e0;border:1px solid #f9ab00;border-radius:8px;padding:8px 12px;font-size:12px;margin:12px 0}
@media (max-width:672px){.wrap{padding:12px 16px 40px}}
"""

JS = """
const pages=[...document.querySelectorAll('.page')];let cur=0;
function show(i){pages.forEach((p,k)=>p.classList.toggle('on',k===i));cur=i;window.scrollTo(0,0);}
function ok(card){
  const r=card.querySelectorAll('input[type=radio]');
  let good=r.length?[...r].some(x=>x.checked):card.querySelector('input[type=text],textarea').value.trim()!=='';
  if(card.querySelector('.other:checked'))good=card.querySelector('.othertext').value.trim()!=='';
  card.classList.toggle('bad',!good);return good;
}
function pageOk(){
  const bad=[...pages[cur].querySelectorAll('.card[data-req]')].filter(c=>!ok(c));
  if(bad.length)bad[0].scrollIntoView({behavior:'smooth',block:'center'});
  return !bad.length;
}
document.addEventListener('click',ev=>{
  const b=ev.target.closest('[data-go]');if(!b)return;
  const go=b.dataset.go;
  if(go==='next'&&pageOk())show(cur+1);
  if(go==='back')show(cur-1);
  if(go==='send'&&pageOk())show(pages.length-1);
  if(go==='clear'&&confirm('Xóa hết câu trả lời?')){
    document.querySelectorAll('input[type=radio]').forEach(x=>x.checked=false);
    document.querySelectorAll('input[type=text],textarea').forEach(x=>x.value='');
    document.querySelectorAll('.bad').forEach(x=>x.classList.remove('bad'));show(0);}
});
document.addEventListener('input',ev=>{
  if(ev.target.classList.contains('othertext')&&ev.target.value)
    ev.target.closest('label').querySelector('.other').checked=true;
  const c=ev.target.closest('.card.bad');if(c)ok(c);
});
document.addEventListener('change',ev=>{const c=ev.target.closest('.card.bad');if(c)ok(c);});
const m=location.hash.match(/p=([0-9]+)/);  // #p=5: mo thang trang 5
show(m?Math.min(Math.max(+m[1],1),pages.length)-1:0);
"""

REQ_NOTE = "* Biểu thị câu hỏi bắt buộc"
ERR = "Đây là một câu hỏi bắt buộc"
PLACEHOLDER = "Câu trả lời của bạn"


def e(s: str) -> str:
    return html.escape(s, quote=True)


def _q_radio(name: str, title: str, choices: list[str], other: bool = False, help_text: str = "") -> str:
    out = [f'<div class="card" data-req=1><p class=q>{e(title)} <span class=req>*</span></p>']
    if help_text:
        out.append(f"<p class=help>{e(help_text)}</p>")
    out += [f'<label><input type=radio name="{e(name)}">{e(c)}</label>' for c in choices]
    if other:  # showOtherOption(true)
        out.append(f'<label><input type=radio class=other name="{e(name)}">Mục khác:'
                   '<input type=text class=othertext></label>')
    out.append(f"<div class=errmsg>&#9888; {ERR}</div></div>")
    return "".join(out)


def _q_text(title: str, required: bool, help_text: str = "", para: bool = False) -> str:
    req = " data-req=1" if required else ""
    star = " <span class=req>*</span>" if required else ""
    box = (f'<textarea rows=1 placeholder="{PLACEHOLDER}"></textarea>' if para
           else f'<input type=text placeholder="{PLACEHOLDER}">')
    help_html = f"<p class=help>{e(help_text)}</p>" if help_text else ""
    return (f'<div class="card"{req}><p class=q>{e(title)}{star}</p>{help_html}{box}'
            f"<div class=errmsg>&#9888; {ERR}</div></div>")


def render_preview(screens: list[Screen], intro: str, guide: str = "") -> str:
    """Mo phong giao dien nguoi tra loi: trang 1 = thong tin nguoi tra loi, moi man mot trang
    (dung thu tu va noi dung tao-form.gs), roi trang cam on. Co `guide` thi trang 2 la trang huong dan."""
    games = group_by_game(screens)
    first_game = 3 if guide else 2
    n = len(games) + first_game - 1

    def title_card(first: bool) -> str:
        desc = f"<p class=desc>{e(intro)}</p>" if first else ""
        return (f'<div class="card title"><h1>{e(FORM_TITLE)}</h1>{desc}'
                f"<div class=acc>{REQ_NOTE}</div></div>")

    def nav(k: int) -> str:
        back = "<button class=btn data-go=back>Quay lại</button>" if k > 1 else ""
        fwd = ('<button class="btn pri" data-go=send>Gửi</button>' if k == n
               else '<button class="btn pri" data-go=next>Tiếp</button>')
        prog = (f'<span class=prog><span class=bar><i style="width:{100 * k // n}%"></i></span>'
                f"Trang {k}/{n}</span>")
        return (f"<div class=nav>{back}{fwd}{prog}</div>"
                "<div class=nav><button class=clear data-go=clear>Xóa hết câu trả lời</button></div>")

    h: list[str] = []
    a = h.append
    a('<!doctype html><html lang="vi"><head><meta charset="utf-8">')
    a('<meta name="viewport" content="width=device-width,initial-scale=1">')
    a(f"<title>{e(FORM_TITLE)}</title><style>{CSS}</style></head><body><div class=wrap>")
    a("<div class=preview>Bản xem trước local (mô phỏng giao diện người trả lời), không gửi được. "
      "Form thật tạo bằng tao-form.gs.</div>")

    a("<section class=page>" + title_card(True))
    a('<div class="card"><p class=h2>Thông tin người trả lời</p></div>')
    a(_q_text("Tên in-game", True))
    a(_q_radio("rank", "Rank cao nhất ở Set 18", RANKS, other=True))
    a(_q_radio("credit", CREDIT_Q, CREDIT_CHOICES, help_text=CREDIT_HELP))
    a(_q_text(REAL_NAME_Q, False, REAL_NAME_HELP))
    a(nav(1) + "</section>")

    if guide:
        a("<section class=page>" + title_card(False))
        a(f'<div class="card sec"><span class=tab>{e(GUIDE_TITLE)}</span><div class=body>{e(guide)}</div></div>')
        a(nav(2) + "</section>")

    for k, (title, help_text, group) in enumerate(games, first_game):
        a("<section class=page>" + title_card(False))
        a(f'<div class="card sec"><span class=tab>{e(title)}</span><div class=body>{e(help_text)}</div></div>')
        for s in group:  # addSectionHeaderItem: tieu de lon + mo ta, khong sang trang
            a(f'<div class="card"><p class=h2>{e(s.page_title)}</p><p class=shdesc>{e(screen_body(s))}</p></div>')
            a(f'<div class="card"><img src="upload/{e(s.code)}.jpg" alt="{e(s.page_title)}"></div>')
            a(_q_radio(f"{s.code}a", s.q_pick, s.pick_choices))
            if s.q_swap:
                a(_q_radio(f"{s.code}c", s.q_swap, s.swap_choices))
            a(_q_text(s.q_note, False, NOTE_HELP, para=True))
        a(nav(k) + "</section>")

    a(f'<section class=page><div class="card title"><h1>{e(FORM_TITLE)}</h1>'
      f"<p>{e(THANKS)}</p></div></section>")
    a("<div class=foot>Nội dung này không phải do Google tạo ra hay xác nhận.<b>Google Biểu mẫu</b></div>")
    a(f"</div><script>{JS}</script></body></html>")
    return "\n".join(h)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--form-dir", type=Path, default=DEFAULT_FORM_DIR)
    ap.add_argument("--intro-src", type=Path, default=DEFAULT_INTRO_SRC)
    args = ap.parse_args()

    form_dir: Path = args.form_dir
    screens = parse_paste((form_dir / "form-paste.md").read_text(encoding="utf-8"))
    src = args.intro_src.read_text(encoding="utf-8")
    intro, guide = parse_intro(src), parse_guide(src)

    warns = make_jpegs(screens, form_dir, form_dir / "upload")
    (form_dir / "tao-form.gs").write_text(render_gs(screens, intro, guide), encoding="utf-8")
    (form_dir / "huong-dan-tao-form.md").write_text(render_guide(screens), encoding="utf-8")
    (form_dir / "xem-truoc.html").write_text(render_preview(screens, intro, guide), encoding="utf-8")

    sizes = [(form_dir / "upload" / f"{s.code}.jpg").stat().st_size for s in screens]
    print(f"{len(screens)} man; anh JPEG max {max(sizes) // 1024} KB, tong {sum(sizes) // 1024} KB")
    for w in warns:
        print("CANH BAO:", w, file=sys.stderr)
    print(f"Da ghi tao-form.gs, huong-dan-tao-form.md, xem-truoc.html vao {form_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
