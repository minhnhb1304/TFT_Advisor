"""Sinh data/augment_gold_now.json: "vang dung ngay" (gold_now) tu dong cho moi loi kinh te.

    .venv\\Scripts\\python scripts\\gen_augment_gold_now.py          # ghi lai file
    .venv\\Scripts\\python scripts\\gen_augment_gold_now.py --table  # in them bang (ten | gia tri | cach tinh)

Luat doi (chuyen gia chot 2026-12-06, docs/directional-augment/plan-shortage.md):
  vang = so vang | 1 luot roll = 2 vang | XP: chi phan CHAN, 2*floor(xp/2)
  tuong cho = gia ban: 1 sao = gia tuong, 2 sao 1-cost = 3 (2 sao cost c>1 = 3c-1; 3 sao 1-cost = 9, c>1 = 9c-1)
  "N vang tuong ngau nhien" = N, tru 5 neu bao dam 5-cost; tuong 5-cost = 0 (nguoi choi khong ban)
  do / an / duplicator / loi ngau nhien... = 0 (chi tinh phan vang)
  cai gi tre/lap lai (moi vong, sau N vong, khi len cap, moi lan..., trung no sau) KHONG phai "ngay" -> chi tinh phan ngay.
Mo ta lay tu cdragon (render_desc ghep gia tri effects vao van ban), tach cau + loc cum tre. Engine chi doc file ket qua.
Test (tests/test_review_plan_labels.py) khoa gia tri va so file da commit voi ket qua sinh lai.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from review_augment_features import render_desc  # noqa: E402
from src.decision.scoring.plan_label import is_gold_now_econ  # noqa: E402
from src.knowledge.augment_features import FeatureTable  # noqa: E402
from src.knowledge.cdragon_client import apply_overrides  # noqa: E402

OUT = ROOT / "data/augment_gold_now.json"
CACHE = ROOT / "data/cdragon_cache"
REROLL_GOLD = 2
NEVER_SOLD_COST = 5
WORD_NUM = {"a": 1, "an": 1, "another": 1, "two": 2, "three": 3}

# Cum bat dau phan TRE / co dieu kien: tu day tro di khong tinh. "each" khong tinh khi la "each 1-cost champion" (Missed Connections).
RE_DELAY = re.compile(
    r"\b(?:at the (?:start|end) of|for the next|for every|twice per|the first time|round start|on stage|at level|"
    r"on \d-\d|next \d+ (?:rounds?|stages?|combats?|times)|every|each(?!\s+\d-cost)|whenever|when|afterwards|after|if|once|then)\b",
    re.IGNORECASE)
RE_NOW_PREFIX = re.compile(r"^Now,?\s*(?:and\s+)?(?:at the start of [^,]+|for the next [^,]+),\s*", re.IGNORECASE)
RE_NOW_WORD = re.compile(r"\b(?:now|immediately)\b", re.IGNORECASE)
RE_BOOSTER = re.compile(r"(\d+)\s+gold of random champions", re.IGNORECASE)
RE_EACH_COST = re.compile(r"\bcopy of each (\d)-cost champion", re.IGNORECASE)
RE_CHAMP = re.compile(
    r"\b(\d+|an?|another|two|three)\s+(?:copies\s+of\s+(?:an?\s+)?)?(?:random\s+)?(?:(\d)-star\s+)?(\d)-cost\s+champions?\b",
    re.IGNORECASE)
RE_GOLD = re.compile(r"\b(\d+)\s+gold\b", re.IGNORECASE)
RE_XP = re.compile(r"\b(\d+)\s+XP\b")
RE_ROLL = re.compile(r"\b(\d+|an?)\s+(?:free\s+)?(?:shop\s+)?(?:re-?rolls?|refreshes)\b", re.IGNORECASE)
RE_GAIN = re.compile(r"\bgain", re.IGNORECASE)
RE_GUARANTEE5 = re.compile(r"\(\s*at least one 5-cost guaranteed", re.IGNORECASE)

# Loi ma van ban khong du de tinh (so ngau nhien, "sau khi mo anvil", "xxx = Stage"); nguoi duyet da chot tay.
MANUAL = {
    "DA_LevelUp": (10, "tay: 'Gain 10 immediately' = 10 XP -> 10"),
    "DA_HardCommit": (5, "tay: 3 vàng + tướng 1 sao cost = Stage 2 (chào 2-1) = 2"),
    "DA_NestingAnvils": (6, "tay: 6 vàng sau khi mở 2 anvil (mở ngay trong vòng)"),
    "DA_NestingAnvilsPlus": (8, "tay: 8 vàng sau khi mở 2 anvil (mở ngay trong vòng)"),
    "DA_LoadedDice": (7, "tay: 18.6 xúc xắc của nó luôn 6 + đồng xu luôn ngửa 1 = 7"),
    "DA_FeelingLucky": (14, "tay: kỳ vọng: 12 + nửa đồng xu 4 = 14"),
}


def sell_value(cost: int, star: int = 1) -> int:
    """Gia ban cua tuong: 1 sao = cost; 2 sao = 3c-1; 3 sao = 9c-1 (cost 1 khong tru 1). 5-cost = 0."""
    if cost >= NEVER_SOLD_COST:
        return 0
    return {1: cost, 2: 3 * cost - (cost > 1), 3: 9 * cost - (cost > 1)}[star]


def champion_costs(path: Path = CACHE / "tftchampions-teamplanner.json") -> dict[str, int]:
    """{ten tuong: cost} cua set moi nhat trong file teamplanner (TFTSet<N> lon nhat)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    latest = max(data, key=lambda k: int(re.sub(r"\D", "", k) or 0))
    return {c["display_name"]: int(c["tier"]) for c in data[latest]}


def _num(token: str) -> int:
    t = token.lower()
    return WORD_NUM[t] if t in WORD_NUM else int(t)


def _immediate_text(sentence: str) -> str:
    """Phan cua cau tinh la "ngay" (rong = ca cau tre / co dieu kien)."""
    s = sentence.strip()
    s = RE_NOW_PREFIX.sub("", s)
    m = RE_DELAY.search(s)
    if m is None:
        return s
    before = s[:m.start()]
    if not before.strip():
        return ""
    if RE_NOW_WORD.search(before) or before.rstrip().endswith(","):
        return before
    # cum tre dinh lien vao muc cuoi ("gain 4 XP after every combat"): bo muc cuoi
    cut = max(before.rfind(","), before.lower().rfind(" and "), before.lower().rfind(" but "))
    return before[:cut] if cut >= 0 else ""


def parse_gold_now(desc: str, champs: dict[str, int]) -> tuple[int, str]:
    """(gia tri, cach tinh) tu mo ta tieng Anh da render. Tinh cum 'Gain ...' tung cau, bo phan tre."""
    guarantee5 = bool(RE_GUARANTEE5.search(desc))
    desc = re.sub(r"\([^)]*\)", " ", desc)
    one_cost = sum(1 for c in champs.values() if c == 1)
    named = sorted(champs, key=len, reverse=True)
    parts: list[tuple[int, str]] = []
    for sentence in re.split(r"(?<=[.!?])\s+", desc):
        text = _immediate_text(sentence)
        m = RE_GAIN.search(text)
        if m is None:
            continue
        rest = text[m.start():]
        for b in RE_BOOSTER.finditer(rest):
            n = int(b.group(1)) - (NEVER_SOLD_COST if guarantee5 else 0)
            parts.append((n, f"{b.group(1)} vàng tướng ngẫu nhiên" + (" -5 (5-cost)" if guarantee5 else "")))
        rest = RE_BOOSTER.sub(" ", rest)
        for e in RE_EACH_COST.finditer(rest):
            cost = int(e.group(1))
            n = sum(1 for c in champs.values() if c == cost) * sell_value(cost)
            parts.append((n, f"{one_cost}×{cost}-cost" if cost == 1 else f"mỗi {cost}-cost"))
        rest = RE_EACH_COST.sub(" ", rest)
        for g in RE_GOLD.finditer(rest):
            parts.append((int(g.group(1)), f"{g.group(1)} vàng"))
        for x in RE_XP.finditer(rest):
            parts.append((2 * (int(x.group(1)) // 2), f"{x.group(1)} XP→{2 * (int(x.group(1)) // 2)}"))
        for r in RE_ROLL.finditer(rest):
            parts.append((REROLL_GOLD * _num(r.group(1)), f"{_num(r.group(1))} roll×2"))
        for c in RE_CHAMP.finditer(rest):
            count, star, cost = _num(c.group(1)), int(c.group(2) or 1), int(c.group(3))
            parts.append((count * sell_value(cost, star), f"{count}×{star}★ {cost}-cost" if star > 1 else f"{count}×{cost}-cost"))
        rest = RE_CHAMP.sub(" ", rest)
        for name in named:
            for _ in re.finditer(rf"\b(?:an?)\s+{re.escape(name)}\b", rest):
                parts.append((sell_value(champs[name]), f"{name} {champs[name]}-cost"))
    return sum(v for v, _ in parts), " + ".join(w for _, w in parts)


def econ_apis(features: dict) -> list[str]:
    """Cac loi kinh te dang chay: dung nhu cot 'Vang ngay' cua hub (econ_type co, hoac econ_value > 0)."""
    return [a for a, f in features.items() if f.live and is_gold_now_econ(f)]


def compute(features: dict | None = None, en_items: list[dict] | None = None, champs: dict[str, int] | None = None) -> dict:
    features = features if features is not None else FeatureTable.load(ROOT / "data/augment_features.json").features
    if en_items is None:
        en = apply_overrides(json.loads((CACHE / "en_us.json").read_text(encoding="utf-8")), "en_us")
        en_items = en.get("items", [])
    champs = champs if champs is not None else champion_costs()
    by_api = {str(i.get("apiName")): i for i in en_items if i.get("isAugment")}
    out = {}
    for api in econ_apis(features):
        item = by_api.get(api, {})
        if api in MANUAL:
            value, why = MANUAL[api]
        else:
            value, why = parse_gold_now(render_desc(item.get("desc", ""), item.get("effects", {})), champs)
        out[api] = {"name": item.get("name") or features[api].name or api, "value": value, "why": why or "không có phần dùng ngay"}
    return out


def build_file(augments: dict) -> dict:
    return {"meta": {"purpose": "Vang dung ngay (gold_now) TU DONG cho moi loi kinh te; sinh boi scripts/gen_augment_gold_now.py, dung de doi sau khi sua luat/du lieu.",
                     "rules": "vang=vang | 1 luot roll=2 | XP chi phan chan 2*floor(xp/2) | tuong cho=gia ban (5-cost=0) | do/anvil/duplicator/loi ngau nhien=0 | phan tre/lap lai khong tinh. Ghi de trong data/augment_plan_labels.json bang 'gold_now'."},
            "augments": augments}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--table", action="store_true", help="in bang ten | gia tri | cach tinh")
    args = ap.parse_args(argv)
    augments = compute()
    OUT.write_text(json.dumps(build_file(augments), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"đã ghi {OUT.relative_to(ROOT).as_posix()}: {len(augments)} lõi")
    if args.table:
        for api, a in sorted(augments.items(), key=lambda kv: kv[1]["name"].lower()):
            print(f"{a['name']} | {a['value']} | {a['why']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
