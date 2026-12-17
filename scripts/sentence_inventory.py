"""Kiem ke MOI cau ly do hien thi (buoc 1 cua audit cau chu): kind -> cho goi part()/idea(), o trong, mau that, so lan hien.

    python scripts/sentence_inventory.py            # ghi local_docs/sentence-audit/inventory.json
    python scripts/sentence_inventory.py --check    # chi doi chieu (khong ghi), thoat 1 neu thieu

Nguon:
  - AST cua src/**/*.py: moi loi goi part(...) / idea(...) / Part(...) -> file, dong, ma nguon cua cau, ham chua no.
    Kind dong (f"edge_why_{lead}", `kind` la bien) duoc giai bang catalogue; danh dau `dynamic_kind`.
  - src/phrasing/catalogue.py: tieu chi / cuc tinh / khoa.
  - data/reason_kind_matrix.json + tests/fixtures/reason_golden.json: mau that; so lan hien tren 27 man dev x 4 huong
    (dung lai resolve_all cua scripts/reason_kinds_inventory.py: moi dong hien thi -> cac y).
  - PSEUDO: cau ghep NGOAI part() ma nguoi choi thay (thanh trang thai, tieu de ket luan, ...): kind gia `ui_*`.
Khong sua code / du lieu nao; chi ghi inventory.json.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.phrasing.catalogue import CATALOGUE  # noqa: E402

SRC = ROOT / "src"
OUT = ROOT / "local_docs" / "sentence-audit" / "inventory.json"
MATRIX = ROOT / "data" / "reason_kind_matrix.json"
GOLDEN = ROOT / "tests" / "fixtures" / "reason_golden.json"
CATALOGUE_PY = SRC / "phrasing" / "catalogue.py"
CALL_NAMES = {"part", "Part"}                       # `idea` la bi danh cua part trong core_fit.py
INFRA = {"src/decision/ideas.py", "src/phrasing/inputs.py"}      # noi tao Part, kind la bien truyen vao
ALIASES = {"src/decision/scoring/core_fit.py": {"idea"}}
VI = re.compile(r"[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]", re.I)

# be mat (surface cua reason_kinds_inventory) -> mo ta cho nguoi doc
SURFACE_TEXT = {
    "card": "card line (dong ly do duoi moi the)",
    "shared": "shared strip line (dai chung tren 3 the, ke ca cau trang thai state_note)",
    "edge": "comparison edge (cau so sanh the dau vs the nhi)",
    "note": "verdict note (ghi chu DOI/CHON)",
    "econ": "advice strip (dong loi khuyen kinh te)",
}
# kind chua co trong golden: suy be mat tu tien to
PREFIX_SURFACE = (("edge_", "edge"), ("verdict_", "note"), ("evidence_", "note"), ("state_", "shared"),
                  ("advice_", "econ"))

# Cau ghep NGOAI part() ma nguoi choi thay. (ten, file, [doan nguon de tim dong], be mat, ghi chu)
PSEUDO: list[tuple[str, str, list[str], str, str]] = [
    ("ui_verdict_headline", "src/replay/viewmodel.py", ['f"{self.action}{where} · {self.name}"'],
     "verdict headline", "tieu de ket luan: 'ĐỔI Ô 2 · <ten the>' / 'CHỌN Ô 1 · <ten>'; action = 'CHỌN'|'ĐỔI' (viewmodel._verdict)"),
    ("ui_verdict_delta_text", "src/replay/viewmodel.py", ['"đổi gần như không mất gì"', '"đổi có lợi"', '"kém hơn"', '"sát nút"'],
     "verdict delta label", "muc chenh bang chu canh tieu de (VerdictVM.delta_text)"),
    ("ui_compact_verdict", "src/replay/viewmodel.py", ['f"{verdict.band.label}: ô {a + 1} {verdict.band.mark} ô {b + 1}"'],
     "verdict (compact mode)", "ket luan che do gon khi 2 the sat nut"),
    ("ui_strip_line", "src/replay/viewmodel.py", ['f"{self.stage}  ·  Cấp {self.level}'],
     "state strip HUD line", "dong so HUD: vong, cap, XP, vang, Mau, chuoi (StripVM.line)"),
    ("ui_hud_warning", "src/replay/viewmodel.py", ['"số chưa đọc được: "', '"số trước màn chọn lõi: "'],
     "state strip warning", "canh bao so HUD chua doc / cu (StripVM.hud_warnings)"),
    ("ui_strip_warning_unread", "src/replay/viewmodel.py", ['"chưa đọc được ô "'],
     "state strip warning", "o the khong doc duoc (viewmodel._strip)"),
    ("ui_strip_warning_stale", "src/replay/viewmodel.py", ['f"dữ liệu cũ hơn patch hiện tại ({len(stale)} bảng)"'],
     "state strip warning", "bang du lieu cu hon patch (viewmodel._strip)"),
    ("ui_strip_sources", "src/decision/scoring/base.py", ['f"bậc lấy từ {stats.source} — xếp hạng chủ quan'],
     "state strip sources (noi 1 lan)", "xuat xu bang bac, khong the bo (rao chan trung thuc); qua detail['caveat'] -> StripVM.sources"),
    ("ui_owner_prefix", "src/replay/viewmodel.py", ['lines.append(f"{where}: {reason}")'],
     "shared strip line prefix", "'Ô 1, Ô 3: <cau>' - cau chung cho mot phan cac o (_shared_reasons); OWNER_PREFIX trong ideas.py cat lai"),
    ("ui_plan_chooser_tooltip", "src/replay/viewmodel.py", ['"Mỗi thẻ ghi hướng nào chọn nó"', '"Fast 9: viền và điểm theo hướng Fast 9"'],
     "plan chooser tooltip", "chu giai thich nut chon huong (Mọi hướng / Fast 9 / Fast 8 / Reroll)"),
    ("ui_plan_summary", "src/replay/detail.py", ['f"nhờ {k} +{_fmt(v)}" if v > 0 else f"kém {k} {_fmt(abs(v))}"'],
     "detail tab summary", "tom tat chenh lech theo thanh phan: '+0,01: nhờ trang bị +0,08 · kém nhịp độ 0,05'"),
    ("ui_borrowed_line", "src/replay/detail.py", ['f"{token} → ô {line.slot + 1}"', '"Hướng khác: "'],
     "detail tab line", "dong du phong: huong khac dang chi o nao (detail.borrowed_line)"),
    ("ui_live_headline", "src/overlay/widgets/augment_panel.py", ['f"▶ {label} ô {advice.target_slot + 1}{keep}{mark}"', '", giữ ô {advice.fallback_slot + 1}"'],
     "live overlay headline", "tieu de live: '▶ ĐỔI ô 2, giữ ô 3' (augment_panel)"),
    ("ui_live_plan_hint", "src/overlay/widgets/augment_panel.py", ['"lõi kinh tế, cần nâng sao đội hình mới mạnh"', '"lõi sức mạnh, đủ đội hình là mạnh"'],
     "live overlay card hint", "ghi chu loai loi tren the live"),
    ("ui_review_line", "src/replay/review.py", ['f"Bạn chọn ô {picked.slot + 1} · gợi ý ô {suggested_slot + 1} · {band.label} {tag}"', '"Chưa có màn nào so được"'],
     "replay review banner", "dong so sanh nguoi choi vs goi y o che do xem lai (review.py); khong thuoc overlay live"),
]


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


# ---------------------------------------------------------------- site extraction (AST)

def _fn_chain(tree: ast.AST) -> dict[int, str]:
    """id(node) -> ten ham long nhau (Class.method.inner) cua node, de ghi `function`."""
    out: dict[int, str] = {}

    def walk(node: ast.AST, stack: list[str]) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                walk(child, stack + [child.name])
            else:
                out[id(child)] = ".".join(stack) or "<module>"
                walk(child, stack)

    walk(tree, [])
    return out


def _enclosing_func(tree: ast.AST, lineno: int) -> ast.AST | None:
    best = None
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.lineno <= lineno <= (n.end_lineno or n.lineno):
            if best is None or n.lineno >= best.lineno:
                best = n
    return best


def _template_regex(node: ast.JoinedStr) -> re.Pattern[str]:
    pieces = []
    for v in node.values:
        pieces.append(re.escape(v.value) if isinstance(v, ast.Constant) else r"[a-z0-9_]+")
    return re.compile("^" + "".join(pieces) + "$")


def _local_assign_sources(func: ast.AST | None, name: str, src: str, before: int) -> list[str]:
    """Nguon cac phep gan `name = ...` trong ham truoc dong `before` (de thay cau goc khi text la bien)."""
    out: list[str] = []
    if func is None:
        return out
    for n in ast.walk(func):
        if isinstance(n, ast.Assign) and n.lineno < before and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            out.append((ast.get_source_segment(src, n.value) or "")[:600])
        elif isinstance(n, ast.AnnAssign) and n.lineno < before and isinstance(n.target, ast.Name) and n.target.id == name and n.value:
            out.append((ast.get_source_segment(src, n.value) or "")[:600])
    return out


def _module_assign(tree: ast.Module, src: str, name: str) -> str:
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            return (ast.get_source_segment(src, n.value) or "")[:900]
        if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == name and n.value:
            return (ast.get_source_segment(src, n.value) or "")[:900]
    return ""


def _resolve_kinds(kind_node: ast.AST | None, func: ast.AST | None) -> tuple[list[str], str]:
    """(cac kind co the, cach giai): const | const_ifexp | template | func_constants | unresolved."""
    if kind_node is None:
        return [], "unresolved"
    if isinstance(kind_node, ast.Constant) and isinstance(kind_node.value, str):
        return [kind_node.value], "const"
    if isinstance(kind_node, ast.IfExp):
        ks: list[str] = []
        for br in (kind_node.body, kind_node.orelse):
            got, how = _resolve_kinds(br, func)
            if how == "unresolved":
                return [], "unresolved"
            ks += got
        return sorted(set(ks)), "const_ifexp"
    if isinstance(kind_node, ast.JoinedStr):
        rx = _template_regex(kind_node)
        return sorted(k for k in CATALOGUE if rx.match(k)), "template"
    if isinstance(kind_node, ast.Attribute):
        return [], "forwarded"          # `x.kind`: boc lai mot Part da tao o noi khac (kind da ghi o loi goi do)
    if isinstance(kind_node, ast.Name) and func is not None:
        # bien: gom chuoi kind trong ve phai cac phep gan `kind = ...` / `kind, head = ...` cua ham
        found: set[str] = set()
        for n in ast.walk(func):
            if isinstance(n, ast.Assign) and any(
                    (isinstance(t, ast.Name) and t.id == kind_node.id)
                    or (isinstance(t, ast.Tuple) and any(isinstance(e, ast.Name) and e.id == kind_node.id for e in t.elts))
                    for t in n.targets):
                found |= {c.value for c in ast.walk(n.value) if isinstance(c, ast.Constant) and c.value in CATALOGUE}
        if found:
            return sorted(found), "local_assign"
    return [], "unresolved"


def extract_sites() -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """-> (moi loi goi part, mentions {kind: [dong co chuoi kind nhung khong phai loi goi part]})."""
    sites: list[dict[str, Any]] = []
    mentions: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for path in sorted(SRC.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        fn_of = _fn_chain(tree)
        names = CALL_NAMES | ALIASES.get(rel(path), set())
        call_ids: set[int] = set()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
            if nm not in names or not node.args:
                continue
            if rel(path) in INFRA:
                continue                                    # ham dung Part/part (ideas.py, phrasing/): khong phai cau
            kind_node = node.args[0]
            if isinstance(kind_node, ast.Name) and kind_node.id == "RAW":
                continue                                    # Part(RAW, ...) cua ideas.py: y tho, khong phai kind
            for c in ast.walk(node):
                call_ids.add(id(c))
            text_node = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == "text"), None)
            func = _enclosing_func(tree, node.lineno)
            kinds, how = _resolve_kinds(kind_node, func)
            text_src = ast.get_source_segment(src, text_node) if text_node is not None else ""
            via: list[str] = []
            if isinstance(text_node, ast.Name):
                via = _local_assign_sources(func, text_node.id, src, node.lineno) or [_module_assign(tree, src, text_node.id)]
            elif isinstance(text_node, ast.Subscript) and isinstance(text_node.value, ast.Name):
                via = [text_node.value.id + " = " + _module_assign(tree, src, text_node.value.id)]
            elif isinstance(text_node, ast.Call):
                via = [ast.get_source_segment(src, text_node) or ""]
            for v in list(via):                              # bang tra: `LEAD_FALLBACK.get(k)` / `TRADE_WORDS[k]` -> noi dung bang
                m = re.match(r"^([A-Za-z_]\w*)(?:\.get\(|\[)", v)
                if m and (tbl := _module_assign(tree, src, m.group(1))):
                    via.append(f"{m.group(1)} = {tbl}")
            sites.append({
                "file": rel(path), "line": node.lineno, "end_line": node.end_lineno, "function": fn_of.get(id(node), "<module>"),
                "kind_expr": ast.get_source_segment(src, kind_node), "kinds": kinds, "kind_resolution": how,
                "source": text_src, "source_via": [v for v in via if v],
                "slot_names": sorted(k.arg for k in node.keywords if k.arg),
            })
        if path.name != "catalogue.py":
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in CATALOGUE and id(node) not in call_ids:
                    mentions[node.value].append({"file": rel(path), "line": node.lineno, "function": fn_of.get(id(node), "<module>"),
                                                 "source": src.splitlines()[node.lineno - 1].strip()[:300]})
    return sites, mentions


# ---------------------------------------------------------------- real samples

def golden_run() -> dict[str, Any]:
    """Chay lai tung man dev (dung lai resolve_all) -> dem theo kind / be mat, mau, dong chua."""
    import reason_golden  # noqa: PLC0415
    import reason_kinds_inventory as rki  # noqa: PLC0415

    fixture = json.loads(GOLDEN.read_text(encoding="utf-8"))
    inputs = [{k: v for k, v in row.items() if k != "out"} for row in fixture["screens"]]
    cache: dict[str, Any] = {}
    count: Counter[str] = Counter()
    surf: dict[str, Counter[str]] = defaultdict(Counter)
    texts: dict[str, Counter[str]] = defaultdict(Counter)
    slots: dict[str, dict[str, Any]] = defaultdict(dict)
    lines: dict[str, list[str]] = defaultdict(list)
    raw_lines = 0
    for spec in inputs:
        event = reason_golden.event_of(reason_golden.make_advisor(spec["video"], cache), spec)
        for surface, _plan, text, found in rki.resolve_all(event):
            for p in found.parts:
                if p.kind == "raw":
                    raw_lines += 1
                    continue
                count[p.kind] += 1
                surf[p.kind][surface] += 1
                texts[p.kind][str(p)] += 1
                for k, v in p.slots.items():
                    slots[p.kind].setdefault(k, v)
                if len(lines[p.kind]) < 2 and str(text) not in lines[p.kind]:
                    lines[p.kind].append(str(text))
    return {"count": count, "surf": surf, "texts": texts, "slots": slots, "lines": lines, "raw": raw_lines,
            "screens": len(inputs), "fixture": fixture}


def pick_samples(texts: list[str], n: int = 5) -> list[str]:
    """Toi da n mau khac nhau: ngan nhat, dai nhat, va cac mau rai deu giua."""
    uniq = sorted(set(texts), key=lambda t: (len(t), t))
    if len(uniq) <= n:
        return uniq
    idx = sorted({round(i * (len(uniq) - 1) / (n - 1)) for i in range(n)})
    return [uniq[i] for i in idx]


# ---------------------------------------------------------------- pseudo kinds

def _pseudo_site(rel_file: str, snippet: str) -> dict[str, Any] | None:
    path = ROOT / rel_file
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn_of = _fn_chain(tree)
    best: ast.AST | None = None
    for n in ast.walk(tree):
        if isinstance(n, (ast.JoinedStr, ast.Constant)) and getattr(n, "end_lineno", None):
            seg = ast.get_source_segment(src, n) or ""
            if snippet in seg and (best is None or len(seg) < len(ast.get_source_segment(src, best) or "")):
                best = n
    if best is not None:
        return {"file": rel_file, "line": best.lineno, "function": fn_of.get(id(best), "<module>"),
                "source": ast.get_source_segment(src, best)}
    for i, line in enumerate(src.splitlines(), 1):                  # doan nguon nam trong mot f-string ghep nhieu dong
        if snippet.strip() in line:
            node = next((n for n in ast.walk(tree) if isinstance(n, ast.stmt) and n.lineno <= i <= (n.end_lineno or n.lineno)
                         and not isinstance(n, (ast.FunctionDef, ast.ClassDef))), None)
            return {"file": rel_file, "line": i, "function": fn_of.get(id(node), "<module>") if node else "<module>",
                    "source": line.strip()}
    return None


def pseudo_entries(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    owner = re.compile(r"^(Ô \d+(?:, Ô \d+)*): ")
    got: dict[str, Counter[str]] = defaultdict(Counter)
    for row in fixture["screens"]:
        out = row["out"]
        for s in out["strip"]["sources"]:
            got["ui_strip_sources"][s] += 1
        for w in out["strip"]["warnings"]:
            got["ui_strip_warning_stale" if w.startswith("dữ liệu cũ") else "ui_strip_warning_unread"][w] += 1
        for line in out["strip"]["shared"]:
            if owner.match(line):
                got["ui_owner_prefix"][owner.match(line).group(1) + ": …"] += 1
        for plan in out["plans"].values():
            card = {c["slot"]: c["name"] for c in plan["cards"]}
            if plan["action"]:
                got["ui_verdict_headline"][f"{plan['action']} Ô {plan['slot'] + 1} · {card.get(plan['slot'], '')}".strip(" ·")] += 1
    entries = []
    for name, file, snippets, shown, note in PSEUDO:
        sites = [s for s in (_pseudo_site(file, sn) for sn in snippets) if s]
        texts = got.get(name, Counter())
        samples = pick_samples(list(texts))
        entries.append({
            "kind": name, "pseudo": True, "sites": sites, "slots": [], "catalogue_meta": None,
            "samples": samples, "golden_count": sum(texts.values()), "shown_where": shown, "note": note,
            "char_len": {"min": min(map(len, texts)), "max": max(map(len, texts))} if texts else None,
            "flags": (["no_sample"] if not samples else []) + (["site_not_found"] if len(sites) < len(snippets) else []),
        })
    return entries


# ---------------------------------------------------------------- build

def catalogue_lines() -> dict[str, tuple[int, str]]:
    out = {}
    for i, line in enumerate(CATALOGUE_PY.read_text(encoding="utf-8").splitlines(), 1):
        w = line.split()
        if w and w[0] in CATALOGUE and len(w) >= 3 and w[2] in ("pos", "neg", "neu"):
            out[w[0]] = (i, line.strip())
    return out


def build() -> dict[str, Any]:
    sites, mentions = extract_sites()
    cat_line = catalogue_lines()
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))["kinds"]
    g = golden_run()

    by_kind: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for s in sites:
        for k in s["kinds"]:
            by_kind[k].append(s)
    forwarded = [{k: s[k] for k in ("file", "line", "function", "kind_expr", "source")} for s in sites if s["kind_resolution"] == "forwarded"]

    all_kinds = list(CATALOGUE) + sorted(k for k in set(by_kind) | set(g["count"]) | set(matrix) if k not in CATALOGUE)
    entries: list[dict[str, Any]] = []
    for kind in all_kinds:
        flags: list[str] = []
        ks = []
        for s in by_kind.get(kind, []):
            ks.append({k: s[k] for k in ("file", "line", "end_line", "function", "source", "source_via", "slot_names", "kind_expr")}
                      | {"dynamic_kind": s["kind_resolution"] in ("template", "local_assign", "const_ifexp")})
        if not ks and mentions.get(kind):
            ks = [m | {"dynamic_kind": True, "via": "literal_mention"} for m in mentions[kind]]
            flags.append("site_by_mention_only")
        if not ks:
            flags.append("no_site")        # dong catalogue chet: khong dong code nao tao kind nay
        if any(x.get("dynamic_kind") for x in ks):
            flags.append("dynamic_kind")
        spec = CATALOGUE.get(kind)
        if spec is None:
            flags.append("not_in_catalogue")
        elif spec.locked:
            flags.append("locked")
        m_samples = [s["text"] for s in matrix.get(kind, {}).get("samples", [])]
        g_samples = list(g["texts"].get(kind, {}))
        distinct = set(m_samples) | set(g_samples)
        samples = pick_samples(list(distinct))
        if not distinct:
            flags.append("no_sample")
        surfaces = dict(g["surf"].get(kind, {}))
        if surfaces:
            where = "; ".join(f"{SURFACE_TEXT[s]} x{n}" for s, n in sorted(surfaces.items(), key=lambda kv: -kv[1]))
        else:
            guess = next((s for pre, s in PREFIX_SURFACE if kind.startswith(pre)), "card")
            where = SURFACE_TEXT[guess] + " (suy tu tien to; chua hien tren man dev)"
        slot_names = sorted({n for x in ks for n in x.get("slot_names", [])} | set(g["slots"].get(kind, {})))
        entries.append({
            "kind": kind, "pseudo": False, "sites": ks, "slots": slot_names,
            "slot_examples": {k: v for k, v in g["slots"].get(kind, {}).items() if isinstance(v, (str, int, float, bool))},
            "catalogue_meta": None if spec is None else {
                "line": cat_line.get(kind, (0, ""))[0], "row": cat_line.get(kind, (0, ""))[1],
                "criteria": sorted(spec.criteria), "polarity": spec.polarity, "locked": spec.locked},
            "samples": samples, "sample_src": ["golden" if t in g["texts"].get(kind, {}) else "matrix" for t in samples],
            "n_distinct_texts": len(distinct), "golden_count": g["count"].get(kind, 0), "golden_by_surface": surfaces,
            "golden_line_examples": g["lines"].get(kind, []), "shown_where": where,
            "char_len": {"min": min(map(len, distinct)), "max": max(map(len, distinct))} if distinct else None,
            "flags": flags,
        })

    entries += pseudo_entries(g["fixture"])
    return {
        "meta": {
            "purpose": "Kiem ke cau ly do hien thi: moi kind (part/idea) + kind gia ui_* cho cau ghep ngoai part(). Sinh boi scripts/sentence_inventory.py.",
            "wording_rules": "local_docs/reason-text-audit.md",
            "golden": {"screens": g["screens"], "plans_per_screen": 4, "raw_lines": g["raw"]},
            "counts": {
                "kinds": sum(1 for e in entries if not e["pseudo"]), "pseudo_kinds": sum(1 for e in entries if e["pseudo"]),
                "sites": sum(len(e["sites"]) for e in entries if not e["pseudo"]), "call_sites": len(sites), "forwarded_sites": len(forwarded),
                "no_sample": sum(1 for e in entries if "no_sample" in e["flags"]),
                "no_site": sum(1 for e in entries if "no_site" in e["flags"]),
            },
        },
        "kinds": entries,
        "forwarded_sites": forwarded,
        "other_vi_literals": other_vi_literals(sites),
    }


def other_vi_literals(sites: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chuoi tieng Viet trong src/ KHONG nam trong loi goi part(): de soat xem con cau nguoi choi thay ngoai kind khong.

    Bo qua docstring, phrasing/, admin_hub/, eval/, vision/, knowledge/ (khong hien thi tren overlay). Con lai la ung vien:
    manh noi vao part qua bien (da co `source_via`), cau cua comp_selector/position_advisor (khong thuoc loi khuyen lõi), thong bao log.
    """
    skip_dirs = {"phrasing", "admin_hub", "eval", "vision", "knowledge", "__pycache__"}
    out: list[dict[str, Any]] = []
    for path in sorted(SRC.rglob("*.py")):
        if skip_dirs & set(path.parts):
            continue
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        fn_of = _fn_chain(tree)
        skip: set[int] = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                f = n.func
                nm = f.id if isinstance(f, ast.Name) else getattr(f, "attr", None)
                if nm in CALL_NAMES | ALIASES.get(rel(path), set()):
                    skip.update(id(c) for c in ast.walk(n))
            if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module, ast.AsyncFunctionDef)) and n.body \
                    and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant):
                skip.add(id(n.body[0].value))
            if isinstance(n, ast.JoinedStr):
                skip.update(id(c) for c in ast.walk(n) if c is not n)
        for n in ast.walk(tree):
            if id(n) in skip or not (isinstance(n, ast.JoinedStr) or (isinstance(n, ast.Constant) and isinstance(n.value, str))):
                continue
            seg = ast.get_source_segment(src, n) or ""
            if VI.search(seg):
                out.append({"file": rel(path), "line": n.lineno, "function": fn_of.get(id(n), "<module>"), "source": seg[:300]})
    return out


def check(inv: dict[str, Any], sites_total: int) -> list[str]:
    """Doi chieu: moi kind catalogue co entry; moi loi goi part() duoc ghi vao it nhat mot entry."""
    problems = []
    have = {e["kind"] for e in inv["kinds"]}
    problems += [f"thieu kind catalogue: {k}" for k in CATALOGUE if k not in have]
    seen = {(s["file"], s["line"]) for e in inv["kinds"] if not e["pseudo"] for s in e["sites"] if "via" not in s}
    all_sites, _ = extract_sites()
    for s in all_sites:
        if s["kind_resolution"] == "forwarded":
            continue
        if (s["file"], s["line"]) not in seen:
            problems.append(f"loi goi khong vao entry nao: {s['file']}:{s['line']} kind_expr={s['kind_expr']}")
    return problems


MD_OUT = OUT.with_name("inventory.md")

MD_HEAD = """# Kiem ke cau ly do hien thi (sentence-audit buoc 1)

Sinh boi `scripts/sentence_inventory.py` -> `inventory.json` (du lieu day du) + file nay. Quy tac dien dat da duyet: `local_docs/reason-text-audit.md`.

## Tong ket
{totals}

## Cac y ghep thanh dong the nao (noi nao trong code)
| Tang | Ghep | Cho |
|---|---|---|
| y -> y trong 1 thanh phan | `line(*y, sep=", ")` (mac dinh `ideas.SEP = " · "`) | tempo_fit.py:136-141, econ_fit.py:203, item_fit.py:163/173, state_effect.py:130 (`context`) |
| thanh phan -> dong | `line(a, b)` sep mac dinh " · " | plan_fit.py:657, board_fit.py:205, augment_advisor.py:301 (`scarce`) |
| dong the | `viewmodel.ideas()` cat tai " · ", bo y trung; `[:MAX_REASONS]` = 3 y | viewmodel.py:404-415, :346, :473; augment_panel.py:22 |
| dong chung 2+ o | `_shared_reasons`: cau giong nhau -> dai trang thai; chi mot phan cac o -> tien to `"Ô 1, Ô 3: "` | viewmodel.py:517-540 (kind gia `ui_owner_prefix`) |
| cau so sanh (edge) | `margin.join_compare`: "Hơn X" + `" vì "` <ly do> + `", dù kém về "` <phan> (chuoi noi KHONG thuoc y nao) | margin.py:152-157; `with_subject` them ten the: margin.py:199-208 |
| ghi chu DOI/CHON (note) | `line(verdict_*, [evidence], depletion, sep=" ")`; ngoac `[...]` cua evidence la cua cau | reroll_policy.py:535-585 |
| thanh trang thai | `strip.econ` = `idea_line(2 loi khuyen kinh te)`; `state_note` len dau `strip.shared` | viewmodel.py:_strip (~610) |

## Cong do dai hien tai
- Chi co **G8** (src/phrasing/gate.py:130): do theo SO TIENG, ap cho cau LLM viet lai: `max(mau + 5, ceil(1,3 x mau))` (inputs.py:24-37, `WORDS_SLACK=5`, `WORDS_RATIO=1.3`). Mau = tong tieng cac y duoc trich. Truot -> thay ca khoi bang cau mau.
- Chu mau (template) trong code KHONG co tran do dai nao; chi gioi han so y: MAX_REASONS = 3 (viewmodel.py:25, augment_panel.py:22).

## Cau ghep NGOAI part() ma nguoi choi thay (kind gia `ui_*`, nam trong inventory.json)
{pseudo}
Con lai (`other_vi_literals`, {n_other} chuoi tieng Viet ngoai loi goi part, da loc bo phrasing/admin_hub/eval/vision/knowledge): da so la manh noi vao part() qua bien
(co trong `source_via` cua site), thong bao log/loi, hoac cau cua comp_selector / position_advisor / contest_analyzer (khong thuoc loi khuyen lõi).
Tren 27 man dev, 0 dong hien thi la `raw` (moi dong deu quy ve kind), nen tren dev khong con cau nao ngoai kind ngoai danh sach `ui_*` o tren.

## Top 40 kind theo so lan hien tren man dev (golden_count; mau dai nhat)
| # | kind | n | be mat | dai nhat (ky tu) |
|---|---|---|---|---|
{top}

## Kind khong co mau ({n_nosample})
{nosample}
"""


def write_md(inv: dict[str, Any]) -> None:
    real = [e for e in inv["kinds"] if not e["pseudo"]]
    c = inv["meta"]["counts"]
    totals = "\n".join([
        f"- {c['kinds']} kind (catalogue.py) + {c['pseudo_kinds']} kind gia `ui_*`; {c['call_sites']} loi goi part()/idea()/Part() "
        f"(+{c['forwarded_sites']} loi boc lai `x.kind`), {c['sites']} cap (kind, site) vi site co kind dong gan cho nhieu kind.",
        f"- {sum(1 for e in real if e['golden_count'])} kind hien tren 27 man dev x 4 huong; {sum(1 for e in real if not e['golden_count'])} kind golden_count = 0.",
        f"- {c['no_sample']} muc khong co mau that (flag `no_sample`); {c['no_site']} dong catalogue khong co dong code nao tao (`no_site`).",
        f"- Tong so lan hien (golden): {sum(e['golden_count'] for e in real)}; 0 dong `raw`.",
    ])
    rows = []
    for i, e in enumerate(sorted(real, key=lambda e: (-e["golden_count"], e["kind"]))[:40], 1):
        longest = max(e["samples"], key=len) if e["samples"] else ""
        surf = ",".join(f"{k}:{v}" for k, v in e["golden_by_surface"].items())
        rows.append(f"| {i} | {e['kind']} | {e['golden_count']} | {surf} | {len(longest)}: {longest} |".replace("\n", " "))
    pseudo = "\n".join(
        f"- `{e['kind']}` ({e['shown_where']}; golden {e['golden_count']}) - {e['note']}"
        + (f" [{e['sites'][0]['file']}:{e['sites'][0]['line']}]" if e["sites"] else "")
        for e in inv["kinds"] if e["pseudo"])
    nos = [e["kind"] for e in real if "no_sample" in e["flags"]]
    MD_OUT.write_text(MD_HEAD.format(totals=totals, pseudo=pseudo, n_other=len(inv["other_vi_literals"]), top="\n".join(rows),
                                     n_nosample=len(nos), nosample=", ".join(f"`{k}`" for k in nos)) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="khong ghi file; chi doi chieu")
    args = ap.parse_args(argv)
    inv = build()
    problems = check(inv, inv["meta"]["counts"]["call_sites"])
    if not args.check:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(inv, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        write_md(inv)
        print(f"ghi {rel(OUT)} + {rel(MD_OUT)}")
    print(json.dumps(inv["meta"]["counts"], ensure_ascii=False))
    for p in problems:
        print("LOI:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
