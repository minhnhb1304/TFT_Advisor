"""Goi duyet tay cac man held-out ma "bat huong" xep BET loi nguoi choi chon.

    .venv\\Scripts\\python scripts\\heldout_bottom_pack.py            # dung goi -> data/eval/heldout_bottom_review/
    .venv\\Scripts\\python scripts\\review_heldout_bottom.py          # mo trang duyet (127.0.0.1:8781)

Danh sach man lay tu `summaries.heldout.bottom_on` cua lan cham held-out duy nhat
(data/eval/runs/advice_20261223T041820Z.json). Moi man duoc cham LAI bang engine dong bang,
lap y het `scripts/eval_plan_advice.py::evaluate` (cung state_of / with_items / items_before /
card_scores, cung Settings.for_patch theo data_patch), roi tach tung so hang:

    tier = C1 (base)                       off = sum w_i * C_i
    on   = ((off + dich_tempo + w_plan*(PlanFit - 0.5) + Dcombo + Dthieu) -> chap x0.15 | + w_core*thuong) * (1 - p)

Diem cuoi cua moi he thong phai TRUNG diem da luu trong ban ghi (sai so 1e-6); lech la dung
lai va bao, khong xuat so sai. Script chi DOC: khong sua engine, nhan hay ban ghi.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import eval_plan_advice as EPA  # noqa: E402  (cung ham voi lan cham that)
from review_augment_features import render_desc  # noqa: E402

from src.decision.advisor import Advisor  # noqa: E402
from src.decision.augment_advisor import AugmentChoice  # noqa: E402
from src.decision.scoring import PlanSettings  # noqa: E402
from src.decision.scoring.core_fit import CoreFitSettings  # noqa: E402
from src.decision.scoring.plan_fit import MAX_LIVES, NEUTRAL_LOW, accum_strength, is_eco, lives  # noqa: E402
from src.decision.scoring.plan_label import OFF_PLAN  # noqa: E402
from src.eval.advice_metrics import group_of  # noqa: E402
from src.eval.playtest_labels import load, route_at  # noqa: E402
from src.knowledge import random_rewards  # noqa: E402
from src.replay.viewmodel import MAX_REASONS, _without_pace, ideas, plan_ideas  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

RUN = ROOT / "data/eval/runs/advice_20261223T041820Z.json"
SPLIT = ROOT / "data/eval/split.json"
OUT = ROOT / "data/eval/heldout_bottom_review"
TOL = 1e-6
BASE_KEYS = ("base", "board_fit", "econ_fit", "item_fit", "tempo_fit")
BASE_LABELS = {"base": "C1 Bậc (Base)", "board_fit": "C2 Bàn cờ (BoardFit)", "econ_fit": "C3 Kinh tế (EconFit)",
               "item_fit": "C4 Trang bị (ItemFit)", "tempo_fit": "C5 Nhịp (TempoFit)"}
PLAN_LABELS = {"fast9": "Fast 9", "fast8": "Fast 8", "reroll": "Reroll"}
GROUP_NAMES = {"A": "A · tác giả (minh)", "B": "B · bạn bè (dat/chien)", "C": "C · VOD giải (maris)"}


class PackError(RuntimeError):
    pass


# -- tri thuc hien thi ----------------------------------------------------------

def load_locale(name: str) -> dict:
    return json.loads((ROOT / "data/cdragon_cache" / f"{name}.json").read_text(encoding="utf-8"))


class Names:
    def __init__(self) -> None:
        en, vi = load_locale("en_us"), load_locale("vi_vn")
        self.en = {str(i.get("apiName")): i for i in en.get("items", [])}
        self.vi = {str(i.get("apiName")): i for i in vi.get("items", [])}
        self.traits: dict[str, str] = {}
        for loc in (en, vi):          # vi de len en
            for s in (loc.get("sets") or {}).values():
                for t in s.get("traits", []):
                    self.traits[str(t.get("apiName"))] = str(t.get("name") or "")

    def augment(self, api: str) -> dict:
        e, v = self.en.get(api, {}), self.vi.get(api, {})
        return {"name_en": e.get("name") or "", "name_vi": v.get("name") or "",
                "desc_en": render_desc(e.get("desc") or "", e.get("effects") or {}),
                "desc_vi": render_desc(v.get("desc") or "", v.get("effects") or {})}

    def item(self, api: str) -> str:
        return (self.vi.get(api) or self.en.get(api) or {}).get("name") or api

    def trait(self, api: str) -> str:
        return self.traits.get(api) or api


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items() if k != "ideas"}
    if isinstance(x, (list, tuple, set)):
        return [jsonable(v) for v in x]
    if isinstance(x, (int, float, bool)) or x is None:
        return x
    return str(x)


# -- tach diem ----------------------------------------------------------------

def base_breakdown(entry, config) -> dict:
    comps = {}
    for k in BASE_KEYS:
        c = entry.components[k]
        w = config.weight(k)
        comps[k] = {"label": BASE_LABELS[k], "raw": c.score, "weight": w, "contrib": w * c.score,
                    "reason": str(c.reason or ""), "detail": jsonable(c.detail or {})}
    total = sum(v["contrib"] for v in comps.values())
    if abs(total - entry.total) > 1e-9:
        raise PackError(f"{entry.api_name}: tổng 5 thành phần {total} != rank().total {entry.total}")
    return comps


def shortage_inputs(eng, settings: PlanSettings, plan, state, feature, api: str) -> dict:
    """Dau vao cua Dthieu, tinh lai y nhu PlanFitScorer (chi de hien; tong van lay tu engine)."""
    p = plan.at_stage(state.stage_number)
    missing, need, cost = settings.shortage(state, p)
    gold_now = eng.plan_labels.gold_now(api)
    hp_unread = "hp" in state.unread
    low = NEUTRAL_LOW if hp_unread else 1.0 - min(lives(state.hp, p.push_hp, settings.life_hp), MAX_LIVES) / MAX_LIVES
    eco = bool(feature is not None and is_eco(feature))
    return {
        "missing": missing, "behind": missing > 0 and missing >= settings.shortage_min,
        "need_gold": need.gold if need else None, "need_level": need.level if need else None,
        "level_cost": cost, "gold": state.gold, "level": state.level, "xp": state.xp, "hp": state.hp,
        "hp_unread": hp_unread, "low_hp": low, "push_hp": p.push_hp, "gold_now": gold_now, "eco": eco,
        "fill": (min(gold_now, missing) / missing if (eco and missing > 0) else 0.0),
        "accum": accum_strength(feature, gold_now) if feature is not None else 0.0,
        "rule": {"k_now": p.shortage.k_now, "k_acc": p.shortage.k_acc,
                 "low_hp_boost": p.shortage.low_hp_boost, "calm_tempo": p.shortage.calm_tempo},
    }


def plan_breakdown(eng, settings, core_settings, plan, e0, ep, state) -> dict:
    """Tach diem theo huong cua MOT loi va kiem lai bang cong thuc rank_by_plan."""
    w = eng.config.weight
    shift = 0.0
    shifted = {}
    for k in ("tempo_fit", "item_fit"):
        a, b = e0.components.get(k), ep.components.get(k)
        if a is not None and b is not None and b is not a and abs(b.score - a.score) > 0:
            shift += w(k) * (b.score - a.score)
            shifted[k] = {"general": a.score, "plan": b.score, "reason": str(b.reason or "")}
    fit = ep.components["plan_fit"]
    d = fit.detail or {}
    plan_term = settings.weight * (fit.score - 0.5)
    combo = float(d.get("combo_delta") or 0.0)
    short = float(d.get("shortage_delta") or 0.0)
    t = e0.total + shift + plan_term + combo + short
    core = ep.components.get("core_fit")
    core_info = None
    t2 = t
    if core is not None:
        cd = core.detail or {}
        if cd.get("off_damage"):
            s = float(cd.get("off_damage_strength", 1.0))
            factor = core_settings.off_damage_factor if s >= 1.0 else 1.0 - s * (1.0 - core_settings.off_damage_factor)
            t2 = t * factor
            core_info = {"kind": "chap", "factor": factor, "strength": s, "bonus": 0.0, "delta": t2 - t}
        else:
            bonus = float(cd.get("bonus") or 0.0)
            t2 = t + core_settings.weight * bonus
            core_info = {"kind": "thuong" if bonus else "none", "bonus": bonus, "weight": core_settings.weight,
                         "delta": t2 - t}
        core_info.update({"score": core.score, "reason": str(core.reason or ""),
                          "n_candidates": cd.get("n_candidates"), "fallback": cd.get("fallback")})
    off = ep.components.get(OFF_PLAN)
    penalty = float((off.detail or {}).get("penalty") or 0.0) if off is not None else 0.0
    final = t2 * (1.0 - penalty)
    if abs(final - ep.total) > 1e-9:
        raise PackError(f"{ep.api_name} [{plan.key}]: tách điểm {final} != engine {ep.total}")
    return {
        "plan": plan.key, "label": PLAN_LABELS.get(plan.key, plan.key),
        "general_total": e0.total, "tempo_shift": shift, "shifted": shifted,
        "plan_fit": fit.score, "plan_weight": settings.weight, "plan_term": plan_term,
        "plan_fit_reason": str(fit.reason or ""), "combo": combo, "shortage_delta": short,
        "shortage_bonus": float(d.get("shortage_bonus") or 0.0), "tempo_calm": float(d.get("tempo_calm") or 0.0),
        "warnings": [str(x) for x in d.get("warnings") or []],
        "T": t, "core": core_info, "after_core": t2,
        "penalty": penalty, "off_plan_reason": str(off.reason) if off is not None else "",
        "final": ep.total,
        "shortage_in": shortage_inputs(eng, settings, plan, state, eng.features.get(ep.api_name), ep.api_name),
    }


def score_offer(eng, settings, core_settings, offer_cards, state, names: Names) -> dict:
    """Cham mot luot chao (3 o) duoi ca ba he thong + moi huong."""
    choices = [AugmentChoice(list(slot), slot=i) for i, slot in enumerate(offer_cards) if slot]
    ranking = eng.rank(choices, state)
    advice = eng.rank_by_plan(choices, state)
    slots = [c.slot for c in choices]
    general = {e.api_name: e for e in ranking.entries}
    cards = []
    for c in choices:
        for api in c.api_names:
            e0 = general[api]
            feat = eng.features.get(api)
            per_plan = {}
            for key, rk in advice.rankings.items():
                ep = next(x for x in rk.entries if x.api_name == api)
                plan = next(p for p in settings.plans if p.key == key)
                pb = plan_breakdown(eng, settings, core_settings, plan, e0, ep, state)
                pb["rank"] = 1 + sum(1 for x in rk.entries if x.total > ep.total + 1e-12)
                pb["overlay"] = ideas([*plan_ideas(ep), *_without_pace(e0.reasons, ep)])[:MAX_REASONS]
                pb["all_reasons"] = ideas([*plan_ideas(ep), *_without_pace(e0.reasons, ep)])
                per_plan[key] = pb
            bd = e0.components["base"].detail or {}
            cards.append({
                "slot": c.slot, "api": api, "ambiguous": c.ambiguous, **names.augment(api),
                "engine_name": e0.name,
                "rarity": feat.tier if feat else None,
                "category": feat.category if feat else None,
                "categories": list(feat.categories) if feat else [],
                "random_mixed": bool(random_rewards.is_mixed(api)),
                "plan_group": eng.plan_labels.group(api, feat, state.stage_number),
                "tier_grade": bd.get("tier") or "", "tier_source": str(bd.get("source") or ""),
                "components": base_breakdown(e0, eng.config),
                "tier_score": e0.components["base"].score, "off_score": e0.total,
                "off_rank": 1 + sum(1 for x in ranking.entries if x.total > e0.total + 1e-12),
                "general_reasons": ideas(e0.reasons),
                "plans": per_plan,
            })
    tops = {k: advice.top_for(k) for k in advice.rankings}
    return {
        "choices": [list(c.api_names) for c in choices], "slots": slots, "cards": cards,
        "ranking": ranking, "advice": advice, "top_off": ranking.top.api_name if ranking.top else None,
        "top_per_plan": tops,
        "lines": [{"label": ln.label, "api": ln.entry.api_name, "warnings": list(ln.warnings)} for ln in advice.lines],
        "card_labels": [{"label": cl.label, "api": cl.entry.api_name} for cl in advice.cards],
        "shortages": {k: s.to_dict() for k, s in advice.shortages.items()},
    }


def slot_score(cards: list[dict], slot: int, getter) -> float:
    return max(getter(c) for c in cards if c["slot"] == slot)


# -- tom tat -----------------------------------------------------------------

def gap_summary(picked: dict, top: dict, plan_key: str) -> tuple[str, list[dict]]:
    """Cac khoan chenh (top - nguoi chon) theo dong gop vao tong 'bat', lon nhat truoc."""
    pp, tp = picked["plans"][plan_key], top["plans"][plan_key]
    gaps = []
    for k in BASE_KEYS:
        gaps.append({"key": k, "label": BASE_LABELS[k].split(" (")[0],
                     "gap": top["components"][k]["contrib"] - picked["components"][k]["contrib"]})
    gaps.append({"key": "tempo_shift", "label": "Dịch nhịp/đồ (Reroll)", "gap": tp["tempo_shift"] - pp["tempo_shift"]})
    gaps.append({"key": "plan_term", "label": "PlanFit", "gap": tp["plan_term"] - pp["plan_term"]})
    gaps.append({"key": "combo", "label": "Δcombo", "gap": tp["combo"] - pp["combo"]})
    gaps.append({"key": "shortage", "label": "Δthiếu", "gap": tp["shortage_delta"] - pp["shortage_delta"]})
    gaps.append({"key": "core", "label": "CoreFit (thưởng/chấp)",
                 "gap": (tp["after_core"] - tp["T"]) - (pp["after_core"] - pp["T"])})
    gaps.append({"key": "penalty", "label": "Phạt lệch hướng p",
                 "gap": (tp["final"] - tp["after_core"]) - (pp["final"] - pp["after_core"])})
    gaps = [g for g in gaps if abs(g["gap"]) > 1e-9]
    gaps.sort(key=lambda g: -abs(g["gap"]))
    total = tp["final"] - pp["final"]
    pos = [g for g in gaps if g["gap"] > 0][:3]
    name_p = picked["name_vi"] or picked["api"]
    name_t = top["name_vi"] or top["api"]
    if abs(total) < 1e-9:
        head = f"Hòa điểm với {name_t} (cùng đáy) — "
    else:
        head = f"{name_t} hơn {name_p} {total:+.3f}: "
    text = head + (", ".join(f"{g['label']} {g['gap']:+.3f}" for g in pos) if pos else "không khoản nào dương")
    return text, gaps


# -- video ---------------------------------------------------------------------

def grab_frame(cap, t: float, path: Path) -> bool:
    import cv2  # noqa: PLC0415

    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, frame = cap.read()
    if not ok:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    h, w = frame.shape[:2]
    if w > 1600:
        frame = cv2.resize(frame, (1600, int(h * 1600 / w)), interpolation=cv2.INTER_AREA)
    return bool(cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85]))


# -- chinh ---------------------------------------------------------------------

def build(run_path: Path, out: Path, no_frames: bool = False) -> dict:
    run = json.loads(run_path.read_text(encoding="utf-8"))
    bottoms = run["summaries"]["heldout"]["bottom_on"]
    stored = {(r["video"], r["stage"]): r for r in run["rows"]}
    split_info = EPA.split_videos(SPLIT)
    names = Names()
    base_settings = Settings.load()
    from src.vision.unit_items import UnitItemReader  # noqa: PLC0415
    import cv2  # noqa: PLC0415

    reader = UnitItemReader(ROOT / "data/item_icons", ROOT / "data/item_templates")
    wanted: dict[str, list[str]] = {}
    for b in bottoms:
        wanted.setdefault(b["video"], []).append(b["stage"])
    rounds: dict[tuple[str, str], dict] = {}
    problems: list[str] = []

    for vid, stages in wanted.items():
        labels = load(ROOT / "data/eval/playtest" / f"{vid}.json")
        patch = EPA.data_patch(SPLIT, vid)
        advisor = Advisor(settings=base_settings.for_patch(patch))
        eng = advisor.augment_advisor
        settings = PlanSettings.from_config(eng.config)
        core_settings = CoreFitSettings.from_config(eng.config)
        video = EPA.VIDEO_DIR / f"{vid}.mp4"
        if not video.exists():
            raise PackError(f"thiếu video {video}: không đọc được đồ, số sẽ khác lần chấm")
        cap = cv2.VideoCapture(str(video))
        info = split_info.get(vid, {})
        group = group_of(info.get("role"), info.get("player_id"))
        held: list[str] = []
        for screen in labels.screens:
            if not (screen.verified and screen.picked and screen.offers):
                if screen.picked:
                    held.append(screen.picked)
                continue
            if screen.stage not in stages:
                held.append(screen.picked)
                continue
            route = route_at(labels.plan, screen.stage)
            plan = settings.plan_for_route(route)
            state = EPA.state_of(screen, held)
            t_items, completed, parts = EPA.items_before(cap, reader, screen.open_s)
            EPA.with_items(state, completed, parts)
            offers = []
            for k, offer in enumerate(screen.offers):
                scored = score_offer(eng, settings, core_settings, offer.cards, state, names)
                offers.append((offer, scored))
            final_offer, final = offers[-1]
            slots = final["slots"]
            mine = {
                "tier": [slot_score(final["cards"], s, lambda c: c["tier_score"]) for s in slots],
                "off": [slot_score(final["cards"], s, lambda c: c["off_score"]) for s in slots],
                "on": [slot_score(final["cards"], s, lambda c: c["plans"][plan.key]["final"]) for s in slots],
            }
            # Doi chieu voi card_scores cua chinh engine (cung ham voi lan cham) va voi ban ghi.
            engine_scores = {
                "tier": EPA.card_scores(final["ranking"].entries, slots, lambda e: e.components["base"].score),
                "off": EPA.card_scores(final["ranking"].entries, slots, lambda e: e.total),
                "on": EPA.card_scores(final["advice"].rankings[plan.key].entries, slots, lambda e: e.total),
            }
            row = stored[(vid, screen.stage)]
            for sysk in ("tier", "off", "on"):
                for i, (a, b, c) in enumerate(zip(mine[sysk], engine_scores[sysk], row["scores"][sysk])):
                    if abs(a - c) > TOL or abs(b - c) > TOL:
                        problems.append(f"{vid} {screen.stage} {sysk} thẻ {i}: tính lại {a:.9f} / engine {b:.9f}"
                                        f" != bản ghi {c:.9f}")
            if [list(x) for x in final["choices"]] != row["cards"]:
                problems.append(f"{vid} {screen.stage}: thẻ offer cuối {final['choices']} != bản ghi {row['cards']}")
            if final["top_off"] != row["top_off"] or final["top_per_plan"].get(plan.key) != row["top_on"]:
                problems.append(f"{vid} {screen.stage}: top khác bản ghi")
            picked_slot = row["picked_card"]
            picked_api = screen.picked
            picked_card = next(c for c in final["cards"] if c["api"] == picked_api)
            top_card = next(c for c in final["cards"] if c["api"] == row["top_on"])
            summary, gaps = gap_summary(picked_card, top_card, plan.key)

            frames = []
            if not no_frames:
                picks = [(0, "lượt chào đầu")] + ([(len(screen.offers) - 1, "lượt chào cuối")]
                                                  if len(screen.offers) > 1 else [])
                for k, note in picks:
                    # Giua luot chao: at_s la luc the vua doi, khung ngay do co the con the cu.
                    end = screen.offers[k + 1].at_s if k + 1 < len(screen.offers) else screen.close_s
                    t = (float(screen.offers[k].at_s) + float(end)) / 2.0
                    rel = Path("frames") / f"{vid}_{screen.stage}_offer{k + 1}.jpg"
                    if grab_frame(cap, t, out / rel):
                        frames.append({"path": rel.as_posix(), "t": t, "note": f"{note} ({t:.2f}s)"})
            bottom = next(b for b in bottoms if b["video"] == vid and b["stage"] == screen.stage)

            def strip(s: dict) -> dict:
                return {k: v for k, v in s.items() if k not in ("ranking", "advice")}

            rounds[(vid, screen.stage)] = {
                "key": f"{vid}@{screen.stage}", "video": vid, "group": group,
                "group_name": GROUP_NAMES.get(group or "", group), "stage": screen.stage,
                "data_patch": patch, "game_patch": info.get("game_patch"),
                "open_s": screen.open_s, "close_s": screen.close_s,
                "hud": dict(screen.hud or {}), "unread": list(state.unread),
                "traits": [{"api": a, "name": names.trait(a), "count": n}
                           for a, n in sorted((screen.traits or {}).items(), key=lambda kv: -kv[1])],
                "traits_checked": screen.traits_checked,
                "held": [{"api": a, **names.augment(a)} for a in held],
                "items": {"t": t_items, "completed": [{"api": a, "name": names.item(a)} for a in completed],
                          "components": [{"api": a, "name": names.item(a)} for a in parts],
                          "source": "đọc từ video giống lần chấm (items_before, 60 s trước khi mở màn)"},
                "plan_label": dict(labels.plan or {}), "route": route, "plan_key": plan.key,
                "plan_name": PLAN_LABELS.get(plan.key, plan.key),
                "placement": labels.final_placement, "encounter": labels.encounter,
                "notes": screen.notes,
                "picked": picked_api, "picked_slot": picked_slot, "top_on": row["top_on"],
                "top_off": row["top_off"], "credit": bottom["credit"],
                "stored_scores": row["scores"], "metrics": row["metrics"],
                "offers": [{**strip(s), "index": k + 1, "at_s": o.at_s, "rerolled_slot": o.rerolled_slot,
                            "cards": [list(x) for x in o.cards], "scored_cards": s["cards"]}
                           for k, (o, s) in enumerate(offers)],
                "summary": summary, "gaps": gaps, "frames": frames,
                "label_snapshots": [o.snapshot for o in screen.offers if o.snapshot],
            }
            print(f"{vid} {screen.stage}: {summary}", flush=True)
            held.append(screen.picked)
        cap.release()

    if problems:
        raise PackError("Điểm tính lại KHÔNG khớp bản ghi:\n  " + "\n  ".join(problems))
    missing = [f"{b['video']} {b['stage']}" for b in bottoms if (b["video"], b["stage"]) not in rounds]
    if missing:
        raise PackError(f"không dựng được: {missing}")
    ordered = [rounds[(b["video"], b["stage"])] for b in bottoms]
    pack = {
        "meta": {
            "run": run_path.relative_to(ROOT).as_posix(), "run_commit": run["git"]["commit"],
            "scored_utc": run["created_utc"], "built_with_head": EPA.git_info()["commit"],
            "tolerance": TOL, "asserted": "tier/off/on khớp bản ghi cho mọi thẻ offer cuối",
            "weights": {k: v for k, v in Advisor(settings=base_settings).augment_advisor.config.weights.items()},
            "credit_total": sum(b["credit"] for b in bottoms),
            "caveats": [
                "Hướng (plan) gắn SAU khi xem cả ván; với maris do người gắn nhãn suy ra.",
                "Một người gắn nhãn (tác giả), không có người thứ hai.",
                "Hai màn maris_06 (3-2, 4-2) hòa đáy với thẻ khác: chỉ tính 0,5.",
                "Chỉ chấm offer CUỐI; offer trước reroll chỉ để tham khảo (không kiểm với bản ghi).",
            ],
        },
        "rounds": ordered,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "pack.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return pack


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Dựng gói duyệt các màn held-out bật hướng xếp bét")
    ap.add_argument("--run", default=str(RUN))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--no-frames", action="store_true")
    args = ap.parse_args(argv)
    try:
        pack = build(Path(args.run), Path(args.out), args.no_frames)
    except PackError as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    print(f"\n{len(pack['rounds'])} màn, tổng quy đổi {pack['meta']['credit_total']:g} -> {Path(args.out) / 'pack.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
