"""Ma tran kind x loi x vong x huong (audit-reason-text, dot 0.1): moi kind cau ly do dang phu NHUNG LOI NAO.

    python scripts/reason_kind_matrix.py              # ghi data/reason_kind_matrix.json + in bang tom tat
    python scripts/reason_kind_matrix.py --kind econ_early_round   # in moi loi + cau cua mot kind

Golden / inventory chi chup cau tren 27 man dev, nen khong ai thay mot kind dang gan cho nhung loi nao (vd
"tích lũy dần" gan cho Bao Vang). Script nay cham MOI loi live x (2-1, 3-2, 4-2) x 3 trang thai chuan x 3 bo
loi da cam x (chung + 4 huong), roi ghi moi cap (kind, loi, cau). Kind chi co o cap man (cau so sanh, doi the,
cau trang thai, combo) lay tu 27 man dev (`reason_kinds_inventory.resolve_all`).

Moi kind giu 3-6 mau THAT (uu tien loi lai: >= 2 nhan category, roi khac nhan chinh) cho trang duyet
/review/reason-kinds/ (scripts/review_reason_kinds.py). Mau co `id` on dinh va `hash` cua cau: cau doi thi
hash doi, mau da duyet tro ve "chua duyet" (tests/test_reason_review.py).
Khong goi mang, khong goi LLM.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterator

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.decision import ideas  # noqa: E402
from src.game_state.models import Champion, GameState  # noqa: E402
from src.phrasing.catalogue import CATALOGUE, spec  # noqa: E402

OUT = ROOT / "data" / "reason_kind_matrix.json"
STAGES = ("2-1", "3-2", "4-2")
PLAN_KEYS = (None, "fast9", "fast8", "reroll")
MAX_SAMPLES = 6
MIN_SAMPLES = 3
# Trang thai chuan theo vong: (vang, cap, Mau, chuoi, so do da ghep, so manh). "chuan" ~ trung vi dev.
PROFILES: dict[str, dict[str, tuple[int, int, int, int, int, int]]] = {
    "chuan": {"2-1": (14, 3, 100, 0, 0, 3), "3-2": (32, 6, 78, 0, 2, 2), "4-2": (44, 7, 62, 0, 4, 3)},
    "ngheo": {"2-1": (4, 3, 92, -3, 0, 1), "3-2": (8, 5, 38, -4, 1, 1), "4-2": (10, 6, 30, -4, 2, 1)},
    "giau": {"2-1": (24, 4, 100, 3, 0, 6), "3-2": (56, 7, 92, 4, 4, 4), "4-2": (62, 8, 84, 4, 6, 6)},
    # HUD chua doc duoc Mau / vang / do (cac nhanh "*_nohp", "items_unread").
    "chua_doc": {"2-1": (14, 3, 100, 0, 0, 3), "3-2": (32, 6, 78, 0, 2, 2), "4-2": (44, 7, 62, 0, 4, 3)},
}
UNREAD = {"chua_doc": ("hp", "gold", "items")}
# Toc/he dang bat theo vong (minh_05, de cac nhanh board_fit hien ra).
TRAITS = {"2-1": {"DA_Juggernaut18": 2, "DA_18_Summoner": 1, "DA_18_Blossom": 1, "DA_Riftbeast18": 1},
          "3-2": {"DA_18_Rapidfire": 2, "DA_18_Summoner": 2, "DA_Juggernaut18": 2, "DA_18_Fae": 2,
                  "DA_18_Vanguard": 2, "DA_18_Coven": 1},
          "4-2": {"DA_18_Summoner": 3, "DA_Juggernaut18": 4, "DA_18_Vanguard": 2, "DA_Riftbeast18": 2,
                  "DA_18_Rapidfire": 1, "DA_18_Fae": 1}}
# Tuong chu luc cam do (de cac nhanh sat thuong vat ly / phep hien ra): chuan = vat ly, giau = phep, ngheo = chua co.
CARRY = {"chuan": ("TFT18_Xayah", 4, ("DA_Component_BFSword", "DA_Component_RecurveBow")),
         "giau": ("TFT18_Lux", 4, ("DA_Component_NeedlesslyLargeRod", "DA_Component_TearOfTheGoddess"))}
# Bo loi da cam (de cac nhanh "no suc manh" / "da co N loi" hien ra). Loi co dinh de tai lap.
HELD = {"none": (), "eco1": ("DA_GainGold",), "eco2": ("DA_GainGold", "DA_MoneyMonsoon"),
        "power2": ("DA_ComebackStory", "DA_18_ResidualMagic")}
ITEM_PARTS = ("DA_Component_BFSword", "DA_Component_RecurveBow", "DA_Component_ChainVest",
              "DA_Component_NegatronCloak", "DA_Component_GiantsBelt", "DA_Component_SparringGloves")
ITEM_DONE = ("DA_Deathblade", "DA_GargoyleStoneplate", "DA_GuinsoosRageblade", "DA_WarmogsArmor",
             "DA_RabadonsDeathcap", "DA_JeweledGauntlet")


def text_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def sendable_kinds() -> list[str]:
    """Kind khong khoa trong catalogue (khoa = chu chep nguyen, khong viet lai, khong can duyet chu)."""
    return sorted(k for k, s in CATALOGUE.items() if not s.locked)


def state_for(stage: str, profile: str, held: tuple[str, ...]) -> GameState:
    gold, level, hp, streak, done, parts = PROFILES[profile][stage]
    board = []
    if profile in CARRY and stage != "2-1":
        name, cost, items = CARRY[profile]
        board = [Champion(name, cost=cost, star_level=2, items=list(items), position=(0, 0))]
    return GameState(gold=gold, level=level, hp=hp, stage=stage, streak=streak, board=board,
                     item_components=list(ITEM_PARTS[:parts]), completed_items=list(ITEM_DONE[:done]),
                     active_traits=dict(TRAITS[stage]), augments=list(held), unread=UNREAD.get(profile, ()))


def make_advisor():
    from src.decision.advisor import Advisor  # noqa: PLC0415
    from src.eval.scenario_logger import ScenarioLogger  # noqa: PLC0415
    import tempfile  # noqa: PLC0415

    logger = ScenarioLogger(Path(tempfile.gettempdir()) / "reason_kind_matrix_unused", enabled=False)
    return Advisor(logger=logger)


def sample_id(kind: str, api: str, stage: str, plan: str, profile: str, held: str) -> str:
    return "|".join((kind, api, stage, plan, profile, held))


def parse_id(sid: str) -> dict[str, str]:
    kind, api, stage, plan, profile, held = sid.split("|")
    return {"kind": kind, "api": api, "stage": stage, "plan": plan, "profile": profile, "held": held}


def entry_parts(entry: Any) -> Iterator[ideas.Part]:
    """Moi y (Part) trong cac thanh phan cua mot the."""
    for comp in (getattr(entry, "components", None) or {}).values():
        for item in (getattr(comp, "detail", None) or {}).get("ideas", ()):
            yield from ideas._revive(item).parts


def score_case(advisor, api: str, stage: str, plan: str, profile: str, held: str) -> list[ideas.Part]:
    """Cac y cua MOT loi o mot truong hop (dung lai cho test: hash cau mau)."""
    aa = advisor.augment_advisor
    st = state_for(stage, profile, tuple(h for h in HELD[held] if h != api))
    if plan == "none":
        ranking = aa.rank([api], st)
    else:
        ranking = aa.rank_by_plan([api], st).rankings.get(plan)
    entry = ranking.entries[0] if ranking is not None and ranking.entries else None
    return list(entry_parts(entry)) if entry is not None else []


def sweep(advisor, apis: list[str]) -> list[dict[str, Any]]:
    """(kind, loi, vong, huong, trang thai, bo loi da cam, cau) cho moi loi live."""
    aa = advisor.augment_advisor
    rows: list[dict[str, Any]] = []
    for api in apis:
        for stage in STAGES:
            for profile in PROFILES:
                for held_key, held in HELD.items():
                    st = state_for(stage, profile, tuple(h for h in held if h != api))
                    rankings = {"none": aa.rank([api], st)}
                    by_plan = aa.rank_by_plan([api], st).rankings
                    rankings.update({k: by_plan[k] for k in PLAN_KEYS if k and k in by_plan})
                    for plan, ranking in rankings.items():
                        if not ranking.entries:
                            continue
                        for p in entry_parts(ranking.entries[0]):
                            rows.append({"kind": p.kind, "api": api, "stage": stage, "plan": plan,
                                         "profile": profile, "held": held_key, "text": str(p)})
    return rows


def golden_rows() -> list[dict[str, Any]]:
    """Kind cap man (cau so sanh, doi the, cau trang thai, combo...) tren 27 man dev."""
    import reason_golden  # noqa: PLC0415
    import reason_kinds_inventory as inv  # noqa: PLC0415

    fixture = json.loads(reason_golden.FIXTURE.read_text(encoding="utf-8"))
    cache: dict[str, Any] = {}
    rows = []
    for row in fixture["screens"]:
        spec_ = {k: v for k, v in row.items() if k != "out"}
        event = reason_golden.event_of(reason_golden.make_advisor(spec_["video"], cache), spec_)
        where = f"{spec_['video']} {spec_['stage']}"
        for surface, plan, text, found in inv.resolve_all(event):
            for p in found.parts:
                rows.append({"kind": p.kind, "api": "", "stage": spec_["stage"], "plan": plan, "profile": where,
                             "held": surface, "text": str(p)})
    return rows


def pick_samples(rows: list[dict[str, Any]], features: dict[str, Any], names: dict[str, str]) -> list[dict]:
    """3-6 mau: moi loi mot mau, uu tien loi lai (>= 2 nhan), roi khac nhan chinh, roi loi gap nhieu."""
    by_api: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_api[r["api"]].append(r)
    if len(by_api) > 1:                # co loi that -> mau lay tu loi, khong lay dong man dev
        by_api.pop("", None)
    if set(by_api) == {""}:            # kind cap man: mau la cac cau khac nhau
        seen, out = set(), []
        for r in rows:
            if r["text"] not in seen:
                seen.add(r["text"])
                out.append(r)
        return [_sample(r, names) for r in out[:MAX_SAMPLES]]
    count = Counter({api: len(v) for api, v in by_api.items()})

    def cats(api: str) -> list[str]:
        f = features.get(api)
        return list(f.categories) if f else []

    order = sorted(by_api, key=lambda a: (-(len(cats(a)) >= 2), -count[a], a))
    chosen: list[str] = []
    for api in order:                  # vong 1: moi nhan chinh mot loi
        main = (cats(api) or [""])[0]
        if main not in {(cats(c) or [""])[0] for c in chosen}:
            chosen.append(api)
        if len(chosen) >= MAX_SAMPLES:
            break
    for api in order:                  # vong 2: lap cho du
        if len(chosen) >= MAX_SAMPLES:
            break
        if api not in chosen:
            chosen.append(api)
    return [_sample(by_api[api][0], names) for api in chosen]


def _sample(r: dict[str, Any], names: dict[str, str]) -> dict[str, Any]:
    sid = sample_id(r["kind"], r["api"], r["stage"], r["plan"], r["profile"], r["held"])
    return {"id": sid, **r, "name": names.get(r["api"], r["api"]), "hash": text_hash(r["text"])}


def build(advisor=None) -> dict[str, Any]:
    from src.knowledge import vi_names  # noqa: PLC0415

    advisor = advisor or make_advisor()
    features = advisor.augment_advisor.features.features
    apis = sorted(a for a, f in features.items() if f.live is True)
    names = {a: vi_names.augment(a, features[a].name) for a in apis}
    rows = sweep(advisor, apis) + golden_rows()
    by_kind: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_kind[r["kind"]].append(r)
    kinds: dict[str, Any] = {}
    for kind in sorted(set(by_kind) | set(sendable_kinds())):
        found = by_kind.get(kind, [])
        sp = spec(kind)
        if sp.locked and kind != ideas.RAW and not found:
            continue
        per_api = Counter(r["api"] for r in found if r["api"])
        kinds[kind] = {
            "criteria": sorted(sp.criteria), "polarity": sp.polarity, "locked": sp.locked,
            "rows": len(found),
            "augments": [{"api": a, "name": names.get(a, a), "n": n} for a, n in per_api.most_common()],
            "texts": len({r["text"] for r in found}),
            "samples": pick_samples(found, features, names) if found else [],
        }
    missing = [k for k in sendable_kinds() if not kinds.get(k, {}).get("samples")]
    return {"meta": {"purpose": "Kind x loi live x vong x huong (scripts/reason_kind_matrix.py). Sinh lai sau moi "
                                "lan doi chu; trang duyet /review/reason-kinds/ doc file nay.",
                     "stages": list(STAGES), "profiles": PROFILES, "held": HELD,
                     "augments_live": len(apis), "kinds_sendable": len(sendable_kinds()),
                     "kinds_without_sample": missing},
            "kinds": kinds}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--kind", help="in moi loi + cau cua mot kind (khong ghi file)")
    args = ap.parse_args(argv)
    data = build()
    if args.kind:
        info = data["kinds"].get(args.kind)
        if not info:
            print(f"không có kind {args.kind}")
            return 1
        print(f"{args.kind}: {len(info['augments'])} lõi, {info['texts']} câu khác nhau")
        for a in info["augments"]:
            print(f"  {a['n']:>4}  {a['name']}")
        for s in info["samples"]:
            print(f"  mẫu: [{s['stage']} {s['plan']} {s['profile']} {s['held']}] {s['name']}: {s['text']}")
        return 0
    out = Path(args.out)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    meta = data["meta"]
    print(f"{meta['augments_live']} lõi live × {len(STAGES)} vòng × {len(PROFILES)} trạng thái × {len(HELD)} bộ lõi "
          f"đã cầm × {len(PLAN_KEYS)} hướng + 27 màn dev")
    print(f"{len(data['kinds'])} kind có mặt; {meta['kinds_sendable']} kind không khóa, "
          f"{meta['kinds_sendable'] - len(meta['kinds_without_sample'])} có mẫu")
    if meta["kinds_without_sample"]:
        print("kind không khóa chưa có mẫu:", ", ".join(meta["kinds_without_sample"]))
    print(f"Đã ghi {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
