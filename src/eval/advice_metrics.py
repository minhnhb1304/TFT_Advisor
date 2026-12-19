"""Chi so cham goi y augment theo man - thuan Python, khong doc file, khong goi engine.

Dau vao moi man: diem cua tung THE (o) tren offer cuoi va vi tri the nguoi choi chon.
Mot the co the mang nhieu apiName (nhan chua chac bien the) - phia goi lay diem cao
nhat cua the do (cai the se hien), chi so tinh theo THE, khong theo apiName.

Chi so (moi bo xep hang):
  - top1   : the chon dung dau; hoa o dinh k the (gom the chon) -> 1/k.
  - last   : the chon xep bet; hoa o day k the -> 1/k.
  - rank   : hang cua the chon (1 = dau); hoa -> hang trung binh.
  - within : the chon cach top-1 < delta (= nguong `close` cua ui_bands) -> trung;
             group = so the cach top-1 < delta, ngau nhien chinh = group / n.
  - band   : dai cua top1 - top2 (sat_nut < close, lech < far, xa >= far).
Ngau nhien (giai tich): top1 = last = 1/n, rank = (n+1)/2.

Khoang tin cay: Wilson 95% voi p^ = tong diem phan so / n man. Diem phan so (1/k) la
xac suat trung khi pha hoa ngau nhien, nen tong la so trung KY VONG; cong thuc Wilson
dung p^ va n nhu binh thuong (gan dung - so trung khong con la nhi thuc nguyen). Cac man
trong cung mot van khong doc lap (cung nguoi choi, cung huong) nen khoang nay hep hon
thuc te; bao cao kem so van.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

EPS = 1e-9
RANKERS = ("random", "tier", "off", "on")
RANKER_LABELS = {"random": "ngẫu nhiên", "tier": "chỉ bậc", "off": "tắt", "on": "bật"}
BAND_KEYS = ("sat_nut", "lech", "xa")
BAND_LABELS = {"sat_nut": "Sát nút", "lech": "Lệch", "xa": "Xa"}
# Nhom held-out (split.json player_id): A = chinh tac gia, B = nguoi khac, C = VOD giai.
GROUP_OF_PLAYER = {"minh": "A", "dat": "B", "chien": "B", "maris": "C"}
GROUPS = ("dev", "A", "B", "C")
Z95 = 1.959963984540054


def group_of(role: str | None, player_id: str | None) -> str | None:
    """development -> "dev"; held-out -> A/B/C theo nguoi choi; nguoi la -> None."""
    if role == "development":
        return "dev"
    return GROUP_OF_PLAYER.get(player_id or "")


def band_of_gap(gap: float, close: float, far: float) -> str:
    if gap < close:
        return "sat_nut"
    return "lech" if gap < far else "xa"


def top1_credit(scores: Sequence[float], picked: int) -> float:
    top = max(scores)
    if scores[picked] < top - EPS:
        return 0.0
    return 1.0 / sum(1 for s in scores if s >= top - EPS)


def last_credit(scores: Sequence[float], picked: int) -> float:
    low = min(scores)
    if scores[picked] > low + EPS:
        return 0.0
    return 1.0 / sum(1 for s in scores if s <= low + EPS)


def mean_rank(scores: Sequence[float], picked: int) -> float:
    """Hang 1-based cua the chon; hoa -> trung binh cac hang ma nhom hoa chiem."""
    mine = scores[picked]
    above = sum(1 for s in scores if s > mine + EPS)
    tied = sum(1 for s in scores if abs(s - mine) <= EPS)  # gom ca chinh no
    return above + (tied + 1) / 2


def top_gap(scores: Sequence[float]) -> float | None:
    ordered = sorted(scores, reverse=True)
    return ordered[0] - ordered[1] if len(ordered) >= 2 else None


def screen_metrics(scores: Sequence[float], picked: int, *, close: float | None = None,
                   far: float | None = None) -> dict[str, object]:
    """Chi so mot man cho mot bo xep hang. `close`/`far` None -> bo `within` va `band`
    (thang diem khac, vd chi bac)."""
    if not scores or not 0 <= picked < len(scores):
        raise ValueError(f"picked={picked} ngoài {len(scores)} thẻ")
    out: dict[str, object] = {
        "top1": top1_credit(scores, picked),
        "last": last_credit(scores, picked),
        "rank": mean_rank(scores, picked),
    }
    if close is not None:
        top = max(scores)
        out["within"] = 1.0 if top - scores[picked] < close else 0.0
        out["group"] = sum(1 for s in scores if top - s < close)
        out["within_random"] = out["group"] / len(scores)
        gap = top_gap(scores)
        out["gap"] = gap
        out["band"] = band_of_gap(gap, close, far) if gap is not None and far is not None else None
    return out


def random_metrics(n: int) -> dict[str, float]:
    return {"top1": 1.0 / n, "last": 1.0 / n, "rank": (n + 1) / 2}


def wilson(successes: float, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval; `successes` duoc phep la so thuc (tong diem phan so)."""
    if n <= 0:
        return (math.nan, math.nan)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(max(p * (1 - p) / n + z * z / (4 * n * n), 0.0)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def proportion(values: Iterable[float]) -> dict[str, float]:
    vals = list(values)
    n = len(vals)
    s = float(sum(vals))
    lo, hi = wilson(s, n)
    return {"n": n, "sum": s, "rate": s / n if n else math.nan, "ci_low": lo, "ci_high": hi}


def mean(values: Iterable[float]) -> dict[str, float]:
    vals = list(values)
    return {"n": len(vals), "mean": sum(vals) / len(vals) if vals else math.nan}


def summarize(rows: Sequence[dict]) -> dict[str, object]:
    """Gop cac man. Moi row: {"video", "metrics": {ranker: screen_metrics | random_metrics}}."""
    out: dict[str, object] = {
        "n_screens": len(rows),
        "n_games": len({r["video"] for r in rows}),
    }
    for ranker in RANKERS:
        ms = [r["metrics"][ranker] for r in rows if ranker in r["metrics"]]
        if not ms:
            continue
        agg: dict[str, object] = {
            "top1": proportion(m["top1"] for m in ms),
            "last": proportion(m["last"] for m in ms),
            "rank": mean(m["rank"] for m in ms),
        }
        if all("within" in m for m in ms):
            agg["within"] = proportion(m["within"] for m in ms)
            agg["within_random"] = mean(m["within_random"] for m in ms)
            agg["group"] = mean(m["group"] for m in ms)
            agg["bands"] = {
                band: proportion(m["top1"] for m in ms if m.get("band") == band)
                for band in BAND_KEYS
            }
        out[ranker] = agg
    return out


def breakdown(rows: Sequence[dict], stages: Sequence[str] = ("2-1", "3-2", "4-2")) -> dict[str, object]:
    """{"all": ..., "2-1": ..., ...} cho mot tap man."""
    out: dict[str, object] = {"all": summarize(rows)}
    for stage in stages:
        sub = [r for r in rows if r["stage"] == stage]
        if sub:
            out[stage] = summarize(sub)
    return out


# Cap so sanh (tieu chi held-out, docs/playtest-fixes/heldout-criteria.md): chinh = bat vs chi bac.
PAIRS = (("on", "tier"), ("on", "off"), ("off", "tier"))


def sign_test(wins: int, losses: int) -> float:
    """p hai phia cua sign test chinh xac (McNemar chinh xac) tren so man bat dong; 0 man -> 1."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def paired(rows: Sequence[dict], a: str, b: str) -> dict[str, object]:
    """So cap top-1 cua `a` va `b` tren cung man: thang = a hon b (diem phan so khi hoa -> chi xet dau)."""
    diffs = [r["metrics"][a]["top1"] - r["metrics"][b]["top1"] for r in rows]
    wins = sum(1 for d in diffs if d > EPS)
    losses = sum(1 for d in diffs if d < -EPS)
    return {"a": a, "b": b, "n": len(diffs), "wins": wins, "losses": losses,
            "same": len(diffs) - wins - losses, "p_two_sided": sign_test(wins, losses)}


def bottom_screens(rows: Sequence[dict], ranker: str = "on") -> list[dict[str, object]]:
    """Cac man `ranker` xep the nguoi choi chon o cuoi (diem phan so > 0 khi hoa day)."""
    out = []
    for r in rows:
        credit = r["metrics"][ranker]["last"]
        if credit > EPS:
            out.append({"video": r["video"], "group": r.get("group"), "stage": r["stage"],
                        "picked": r["picked"], "top": r.get(f"top_{ranker}"), "credit": credit})
    return out
