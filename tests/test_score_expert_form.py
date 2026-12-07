"""Cham form chuyen gia: doc CSV Google Form, ghep mapping, dong thuan, bao ve held-out."""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import score_expert_form as sef  # noqa: E402
from src.decision.augment_advisor import AugmentAdvisor  # noqa: E402
from src.eval.playtest_labels import from_dict  # noqa: E402
from src.game_state.models import GameState  # noqa: E402

from tests.test_plan_fit import FAST8, FAST9, REROLL, advisor  # noqa: E402

HEAD = ["Dấu thời gian", "Tên in-game", "Rank cao nhất ở Set 18",
        "Anh/chị có muốn được ghi công (credit) trong báo cáo đồ án không?", "Tên thật"]


def hdr(code: str) -> list[str]:
    t = f"{code} · 3-2"
    return [
        f"{t} — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?",
        f"{t} — Nếu đi theo từng hướng, anh/chị chọn ô nào? [Fast 9]",
        f"{t} — Nếu đi theo từng hướng, anh/chị chọn ô nào? [Fast 8]",
        f"{t} — Nếu đi theo từng hướng, anh/chị chọn ô nào? [Reroll]",
        f"{t} — Ghi chú (vì sao, hoặc màn này thiếu thông tin gì)",
    ]


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> Path:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return path


def person(name: str, *blocks: list[str]) -> list[str]:
    return ["2026/12/08", name, "Thách Đấu", "Không", ""] + [c for b in blocks for c in b]


# M01 va M02 cung mot van (g1), M03 van khac (g2).
MAPPING_ROWS = [
    ["code", "video", "stage", "card1", "card2", "card3"],
    ["M01", "g1", "3-2", "ECO", "XP", "COMBAT"],
    ["M02", "g1", "4-2", "ECO", "XP", "COMBAT"],
    ["M03", "g2", "3-2", "XP", "COMBAT", "ECO"],
]


@pytest.fixture
def mapping(tmp_path):
    return sef.load_mapping(write_csv(tmp_path / "m.csv", MAPPING_ROWS[0], MAPPING_ROWS[1:]))


def test_header_classification_and_accents():
    c = sef.classify_header
    assert c("M07 · 3-2 — Anh/chị chọn ô nào?") == ("M07", "a")
    assert c("M07 · 3-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?") == ("M07", "a")
    assert c("M07 · 3-2 — Anh/chị chọn lõi nào?") == ("M07", "a")
    assert c("M07 · 3-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?") == ("M07", "c")
    assert c("m7: Nếu đi theo từng hướng, anh/chị chọn ô nào? [Fast 9]") == ("M07", "fast9")
    assert c("M07 Nếu đi theo ... [ Fast  8 ]") == ("M07", "fast8")
    assert c("M07 ... [Reroll]") == ("M07", "reroll")
    assert c("M07 Ghi chú (vì sao)") == ("M07", "note")
    assert c("Tên in-game") is None
    assert sef.parse_slot("Ô 3") == 2 and sef.parse_slot("") is None
    assert sef.parse_slot("Ô 2 — Cộng Mệt Nghỉ 4") == 1 and sef.parse_slot("Ô 1 — 3 Máu") == 0
    assert sef.parse_slot("Không") is None


def test_parse_grid_columns_missing_answers_and_notes(tmp_path):
    header = HEAD + hdr("M01") + hdr("M02")
    rows = [
        person("An", ["Ô 2", "Ô 1", "Ô 2", "Ô 3", "vì tiền"], ["Ô 1", "", "", "", ""]),
        person("Bình", ["", "Ô 1", "", "Ô 3", ""], ["Ô 3", "Ô 3", "Ô 3", "Ô 3", "x"]),
    ]
    form = sef.parse_form(write_csv(tmp_path / "r.csv", header, rows))
    got = {(a.respondent, a.code, a.question): a.slot for a in form.answers}
    assert got[("R01", "M01", "a")] == 1
    assert got[("R01", "M01", "reroll")] == 2
    assert ("R01", "M02", "fast9") not in got          # bo trong = khong tra loi
    assert ("R02", "M01", "a") not in got and ("R02", "M01", "fast8") not in got
    assert got[("R02", "M01", "fast9")] == 0
    assert [a.note for a in form.answers if a.respondent == "R01" and a.code == "M01"][0] == "vì tiền"
    assert form.names == {"R01": "An", "R02": "Bình"}
    assert len(form.answers) == 4 + 1 + 2 + 4


def test_load_mapping_cards_column_variant(tmp_path):
    p = write_csv(tmp_path / "m.csv", ["Code", "Video", "Stage", "Cards"], [["m3", "g2", "3-2", "A|B|C"]])
    assert sef.load_mapping(p)["M03"].cards == ["A", "B", "C"]


def truths_for(mapping, tops: dict[str, sef.AdvisorTops]) -> dict[str, sef.ScreenTruth]:
    return {c: sef.ScreenTruth(c, m.video, m.stage, m.cards, tops[c]) for c, m in mapping.items()}


def form_of(answers: list[tuple]) -> sef.FormData:
    return sef.FormData(answers=[sef.Answer(*a) for a in answers])


def test_two_respondents_agreement_and_counts(mapping):
    tops = {c: sef.AdvisorTops(0, 0, 0, 0, 0) for c in mapping}
    answers = []
    for c, (x, y) in {"M01": (0, 0), "M02": (1, 1), "M03": (2, 0)}.items():
        answers += [("R01", c, "a", x), ("R02", c, "a", y)]
    res = sef.score(form_of(answers), truths_for(mapping, tops))
    pair = res["questions"]["a"]["expert_pairs"]["R01-R02"]
    assert pair["top1_agreement"] == pytest.approx(2 / 3, abs=1e-3)
    assert pair["expected_agreement"] == pytest.approx(1 / 3, abs=1e-3)
    assert pair["kappa"] == pytest.approx(0.5, abs=1e-3)
    assert pair["counts"] == (3, 3, 2)                  # 3 cau / 3 man / 2 van
    assert "advisor_vs_expert" not in res["questions"]["fast9"]
    sef.print_score(res)


def test_single_respondent_has_no_pairs(mapping):
    tops = {c: sef.AdvisorTops(0, 0, 0, 0, 0) for c in mapping}
    res = sef.score(form_of([("R01", "M01", "a", 0)]), truths_for(mapping, tops))
    assert res["questions"]["a"]["expert_pairs"] == {}
    assert res["questions"]["a"]["advisor_vs_expert"]["top1_agreement"] == 1.0


def test_advisor_vs_expert_per_plan_and_gain_over_tier(mapping):
    # Advisor theo huong tra dung o chuyen gia chon o Fast 9; bang tier luon o 0.
    tops = {c: sef.AdvisorTops(general=0, fast9=1, fast8=0, reroll=2, tier=0) for c in mapping}
    answers = [("R01", c, "fast9", 1) for c in mapping] + [("R01", c, "a", 0) for c in mapping]
    res = sef.score(form_of(answers), truths_for(mapping, tops))
    f9 = res["questions"]["fast9"]
    assert f9["advisor_vs_expert"]["top1_agreement"] == 1.0
    assert f9["tier_vs_expert"]["top1_agreement"] == 0.0
    assert f9["gain_over_tier"]["delta_s"] == pytest.approx(1.5)   # S: 1.0 - (-0.5)
    a = res["questions"]["a"]
    assert a["gain_over_tier"]["delta_s"] == pytest.approx(0.0)    # tier = advisor o cau (a)
    assert f9["advisor_vs_expert"]["counts"] == (3, 3, 2)


def test_tidy_output_has_api_and_note(mapping, tmp_path):
    form = form_of([("R01", "M03", "a", 0, "ghi chú")])
    out = tmp_path / "t.csv"
    sef.write_tidy(form, truths_for(mapping, {c: sef.AdvisorTops() for c in mapping}), out)
    rows = list(csv.DictReader(open(out, encoding="utf-8-sig")))
    assert rows == [{"respondent": "R01", "code": "M03", "question": "a", "slot": "0",
                     "api": "XP", "note": "ghi chú"}]


# --- bao ve held-out -----------------------------------------------------------------

ROLES = {"dev1": "development", "held1": "heldout"}


def test_guard_blocks_heldout_without_flag():
    with pytest.raises(SystemExit) as e:
        sef.freeze_guard(["dev1", "held1"], ROLES, freeze_ok=False)
    assert "held-out" in str(e.value)


def test_guard_unknown_video_counts_as_heldout():
    with pytest.raises(SystemExit):
        sef.freeze_guard(["khong_co"], ROLES, freeze_ok=False)


def test_guard_dev_only_passes_and_flag_warns(capsys):
    assert sef.freeze_guard(["dev1"], ROLES, freeze_ok=False) == []
    capsys.readouterr()
    assert sef.freeze_guard(["held1"], ROLES, freeze_ok=True) == ["held1"]
    assert "CẢNH BÁO" in capsys.readouterr().err


def test_main_refuses_heldout_before_scoring(tmp_path, monkeypatch):
    form = write_csv(tmp_path / "r.csv", HEAD + hdr("M01"), [person("An", ["Ô 1", "Ô 1", "Ô 1", "Ô 1", ""])])
    mp = write_csv(tmp_path / "m.csv", MAPPING_ROWS[0], MAPPING_ROWS[1:])
    split = tmp_path / "split.json"
    split.write_text('{"videos": [{"video_id": "g1", "role": "heldout"}]}', encoding="utf-8")

    def boom(*a, **k):
        raise AssertionError("khong duoc cham truoc khi qua guard")

    monkeypatch.setattr(sef, "make_real_tops_fn", boom)
    with pytest.raises(SystemExit):
        sef.main([str(form), "--mapping", str(mp), "--split", str(split)])


# --- phia advisor tren man gan nhan (engine that, du lieu gia) -------------------------


def labels_g1():
    offer = {"at_s": 1.0, "cards": [["ECO"], ["XP"], ["COMBAT"]]}

    def scr(stage, picked):
        return {"stage": stage, "open_s": 0, "close_s": 5, "offers": [offer],
                "status": "verified", "hud": {"gold": 30, "hp": 80}, "picked": picked}

    return from_dict({"video": "g1", "screens": [scr("2-1", "COMBAT"), scr("3-2", "ECO")]})


def test_score_screens_with_engine_and_held_picks(mapping):
    engine = advisor(FAST9, FAST8, REROLL)
    tier = AugmentAdvisor(engine.features, engine.stats, engine.config.only("base"),
                          plan_labels=engine.plan_labels)
    seen = {}

    def tops_fn(video, choices, state):
        seen["held"] = list(state.augments)
        return sef.engine_tops(engine, tier, choices, state)

    def state_of(screen, held):
        return GameState(stage=screen.stage, gold=30, hp=80, augments=list(held))

    warns: list[str] = []
    truths = sef.score_screens(mapping, ["M01", "M09"], lambda v: labels_g1(), tops_fn, state_of, warns)
    assert seen["held"] == ["COMBAT"]                  # loi da chon o man truoc di vao state
    t = truths["M01"]
    assert t.video == "g1" and t.open_slots == [0, 1, 2]
    tops = (t.tops.general, t.tops.fast9, t.tops.fast8, t.tops.reroll, t.tops.tier)
    assert all(v in (0, 1, 2) for v in tops)
    assert any("M09" in w for w in warns)              # ma khong co trong mapping


# --- cau (c): lay lai loi da bi doi ------------------------------------------------------

SWAP_Q = "Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?"
SWAP_MAPPING = [
    ["code", "video", "stage", "card1", "card2", "card3", "rerolled_apis", "rerolled_names"],
    ["M01", "g1", "3-2", "ECO", "XP", "COMBAT", "OLD1|OLD2", "Lõi Cũ Một|Lõi Cũ Hai"],
    ["M02", "g1", "4-2", "ECO", "XP", "COMBAT", "OLD3", "Lõi Cũ Ba"],
    ["M03", "g2", "3-2", "XP", "COMBAT", "ECO", "", ""],
]


@pytest.fixture
def swap_truths(tmp_path):
    m = sef.load_mapping(write_csv(tmp_path / "m.csv", SWAP_MAPPING[0], SWAP_MAPPING[1:]))
    return {c: sef.ScreenTruth(c, r.video, r.stage, r.cards, sef.AdvisorTops(), r.swap_apis, r.swap_names)
            for c, r in m.items()}


def test_parse_swap_and_mapping_columns(tmp_path):
    assert sef.parse_swap("Không") == (True, None)
    assert sef.parse_swap("Có: Lõi Cũ Một") == (True, "Lõi Cũ Một")
    assert sef.parse_swap("") == (False, None) and sef.parse_swap("linh tinh") == (False, None)
    m = sef.load_mapping(write_csv(tmp_path / "m.csv", SWAP_MAPPING[0], SWAP_MAPPING[1:]))
    assert m["M01"].cards == ["ECO", "XP", "COMBAT"]          # cot rerolled_* khong lan vao the
    assert m["M01"].swap_apis == ["OLD1", "OLD2"] and m["M03"].swap_apis == []


def test_parse_form_reads_c_and_a_with_name_suffix(tmp_path):
    t = "M01 · 3-2"
    header = HEAD + [f"{t} — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?", f"{t} — {SWAP_Q}"]
    rows = [person("An", ["Ô 2 — Hạ Đo Ván", "Có: Lõi Cũ Hai"]), person("Bình", ["Ô 1 — X", "Không"]),
            person("Cường", ["Ô 3 — Y", ""])]
    form = sef.parse_form(write_csv(tmp_path / "r.csv", header, rows))
    assert [(a.respondent, a.slot) for a in form.answers] == [("R01", 1), ("R02", 0), ("R03", 2)]
    assert [(s.respondent, s.name) for s in form.swaps] == [("R01", "Lõi Cũ Hai"), ("R02", None)]
    assert all(a.question == "a" for a in form.answers)      # (c) khong lan vao (a)


def test_swap_rates_and_agreement_separate_from_a(swap_truths):
    swaps = [("R01", "M01", "Lõi Cũ Một"), ("R02", "M01", "Lõi Cũ Một"), ("R03", "M01", None),
             ("R01", "M02", None), ("R02", "M02", "Lõi Cũ Ba"), ("R03", "M02", None),
             ("R01", "M03", None)]                        # M03 khong co loi bi doi: bo qua
    form = sef.FormData(swaps=[sef.SwapAnswer(*x) for x in swaps],
                        answers=[sef.Answer("R01", "M01", "a", 0), sef.Answer("R02", "M01", "a", 0)])
    res = sef.score(form, swap_truths)
    sw = res["swap"]
    assert sw["n_answers"] == 6 and sw["n_screens"] == 2 and sw["kept"] == 3
    assert sw["keep_rate"] == pytest.approx(0.5)
    assert sw["per_screen"]["M01"]["rate"] == pytest.approx(2 / 3)
    assert sw["per_screen"]["M02"]["rate"] == pytest.approx(1 / 3)
    # R01-R02: M01 dong y (giu lai Cu Mot), M02 khac -> top-1 0.5; k = 3 (M01) va 2 (M02)
    pair = sw["expert_pairs"]["R01-R02"]
    assert pair["top1_agreement"] == pytest.approx(0.5)
    assert pair["expected_agreement"] == pytest.approx((1 / 3 + 1 / 2) / 2, abs=1e-3)
    assert res["questions"]["a"]["expert_pairs"]["R01-R02"]["counts"][0] == 1   # (a) khong bi (c) anh huong
    sef.print_score(res)


def test_swap_unknown_name_warns_and_is_dropped(swap_truths):
    warns: list[str] = []
    form = sef.FormData(swaps=[sef.SwapAnswer("R01", "M01", "Lõi Không Có"), sef.SwapAnswer("R01", "M02", None)])
    sw = sef.score_swaps(form, swap_truths, warns)
    assert sw["n_answers"] == 1 and any("không khớp" in w for w in warns)


def test_tidy_includes_swap_rows(swap_truths, tmp_path):
    form = sef.FormData(swaps=[sef.SwapAnswer("R01", "M01", "lõi cũ hai"), sef.SwapAnswer("R02", "M01", None)])
    out = tmp_path / "t.csv"
    sef.write_tidy(form, swap_truths, out)
    rows = list(csv.DictReader(open(out, encoding="utf-8-sig")))
    assert [(r["question"], r["api"]) for r in rows] == [("c", "OLD2"), ("c", "")]
