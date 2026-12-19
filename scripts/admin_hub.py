"""Admin hub: mot trang cuc bo gom 5 trang duyet, tong quan du lieu, bang dac trung va danh gia.

    .venv\\Scripts\\python scripts\\admin_hub.py            # mo http://127.0.0.1:8770

Thiet ke: docs/admin-hub/overview.md, giao dien: docs/admin-hub/design.md. Chi bind 127.0.0.1,
khong CSDL, khong dang nhap. Job chi lay tu danh sach trang trong src/admin_hub/jobs.py.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import apply_manual_review  # noqa: E402
import review_augment_features  # noqa: E402
import review_core_items  # noqa: E402
import review_hud_labels  # noqa: E402
import review_item_grants  # noqa: E402
import review_item_labels  # noqa: E402
import review_plan_labels  # noqa: E402
import review_playtest_labels  # noqa: E402
import review_reason_kinds  # noqa: E402
from src.admin_hub.features_table import build_feature_rows  # noqa: E402
from src.admin_hub.guard import git_dirty  # noqa: E402
from src.admin_hub.jobs import EVAL_JOBS, JobRunner  # noqa: E402
from src.admin_hub.overview import REFRESH_COMMANDS, build_overview, load_json  # noqa: E402
from src.admin_hub.server import Feature, Reply, Router, json_reply, serve  # noqa: E402
from src.knowledge.data_freshness import check_all  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

PAGE = Path(__file__).resolve().parent / "admin_hub" / "index.html"
PLAYTEST_ALL = Path(__file__).resolve().parent / "review_playtest_all.html"
FEATURES = ROOT / "data" / "augment_features.json"
REVIEWS = ROOT / "data" / "eval" / "augment_feature_review.json"
LOCALE = ROOT / "data" / "cdragon_cache" / "en_us.json"
LOCALE_VI = ROOT / "data" / "cdragon_cache" / "vi_vn.json"


def review_report() -> dict:
    """Dem cua apply_review (chay thu, khong ghi): cho canh bao o tab Tong quan."""
    payload = load_json(FEATURES)
    _, report = apply_manual_review.apply_review(payload, load_json(REVIEWS)["reviews"])
    return {"applied": len(report["applied"]), "unsure": len(report["skipped_unsure"]),
            "not_reviewed": len(report["not_reviewed"]), "identity": len(report["identity"]),
            "invalid": len(report["invalid"])}


def freshness() -> dict:
    """Do tuoi tung bang so voi data/patch_state.json (offline, chi doc)."""
    state, results = check_all(Settings.load(ROOT / "config" / "settings.yaml"))
    return {"patch": state.current_patch if state else None,
            "released_at": state.released_at if state else None,
            "rows": [{"dataset": r.dataset, "status": r.status, "detail": r.detail,
                      "file": r.path.relative_to(ROOT).as_posix() if ROOT in r.path.parents else str(r.path)}
                     for r in results]}


def feature_rows() -> list[dict]:
    reviews = load_json(REVIEWS).get("reviews", {}) if REVIEWS.is_file() else {}
    items = load_json(LOCALE).get("items", []) if LOCALE.is_file() else []
    vi_items = load_json(LOCALE_VI).get("items", []) if LOCALE_VI.is_file() else []
    return build_feature_rows(load_json(FEATURES)["augments"], reviews, items, review_augment_features.render_desc,
                              vi_items)


def safe_summary(feature: Feature) -> dict:
    try:
        return feature.summary()
    except Exception as exc:  # noqa: BLE001 - mot the hong khong duoc lam sap ca tab
        return {"error": str(exc)}


def build_router(jobs: JobRunner | None = None) -> Router:
    router = Router()
    pages: dict[str, Feature] = {
        "features": review_augment_features.make_feature(),
        "core-items": review_core_items.CoreItemsFeature(),
        "item-labels": review_item_labels.ItemLabelsFeature(),
        "plan-labels": review_plan_labels.make_feature(),
        "reason-kinds": review_reason_kinds.make_feature(),
        "item-grants": review_item_grants.make_feature(),
        "hud-labels": review_hud_labels.make_feature(),
    }
    for name, feature in pages.items():
        router.mount(f"/review/{name}/", feature)

    def reload_features_page() -> None:
        """Sau khi ap ban duyet, trang duyet dac trung phai so voi bang MOI."""
        pages["features"] = review_augment_features.make_feature()
        router.mount("/review/features/", pages["features"])

    def job_done(result: dict) -> None:
        if result.get("job") == "apply_review_write" and result.get("passed"):
            reload_features_page()

    jobs = jobs or JobRunner(ROOT, on_done=job_done)
    router.freeze = jobs.freeze      # khoa luu trang duyet theo cung khoa voi job ghi
    router.add_resolver(review_playtest_labels.playtest_resolver)

    def page(_path, _query, _payload) -> Reply:
        return Reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")

    def playtest_all(_path, _query, _payload) -> Reply:
        return Reply(200, PLAYTEST_ALL.read_bytes(), "text/html; charset=utf-8")

    def overview(_path, _query, _payload) -> Reply:
        try:
            report = review_report()
        except Exception as exc:  # noqa: BLE001
            report = {"invalid": 0, "error": str(exc)}
        try:
            fresh = freshness()
        except Exception as exc:  # noqa: BLE001
            fresh = {"patch": None, "rows": [], "error": str(exc)}
        data = build_overview(ROOT, report, fresh["rows"])
        data["review_report"] = report
        data["freeze"] = jobs.freeze()
        return json_reply(200, data)

    def review_pages(_path, _query, _payload) -> Reply:
        cards = [{"name": n, "title": f.title, "url": f"/review/{n}/", "summary": safe_summary(f)}
                 for n, f in pages.items()]
        return json_reply(200, {"pages": cards, "playtest": review_playtest_labels.playtest_files()})

    def features(_path, _query, _payload) -> Reply:
        return json_reply(200, {"rows": feature_rows(), "meta": load_json(FEATURES).get("meta", {})})

    def job_status(_path, _query, _payload) -> Reply:
        return json_reply(200, {**jobs.status(), "eval_jobs": list(EVAL_JOBS)})

    def job_run(_path, _query, payload) -> Reply:
        code, result = jobs.run(payload if isinstance(payload, dict) else {})
        return json_reply(code, result)

    def ops(_path, _query, _payload) -> Reply:
        backups = sorted((p.name for p in (ROOT / ".cache" / "admin_hub").glob("backup-*") if p.is_dir()), reverse=True)
        return json_reply(200, {"freeze": jobs.freeze(), "freshness": freshness(), "git_dirty": git_dirty(ROOT),
                                "backups": backups, "commands": REFRESH_COMMANDS})

    router.route("GET", "/", page)
    router.route("GET", "/index.html", page)
    router.route("GET", "/review/playtest-all/", playtest_all)
    router.route("GET", "/api/overview", overview)
    router.route("GET", "/api/review-pages", review_pages)
    router.route("GET", "/api/features", features)
    router.route("GET", "/api/jobs", job_status)
    router.route("GET", "/api/ops", ops)
    router.route("POST", "/api/jobs/run", job_run)
    return router


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)
    return serve(build_router(), args.port, "Admin hub: {url} . Ctrl+C để dừng.", no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
