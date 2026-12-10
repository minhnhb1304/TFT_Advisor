"""Khoi chu form chuyen gia: khong ro ri dap an, thieu truong thi ghi 'chưa rõ'."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from export_expert_form import (  # noqa: E402
    CARD_OVERRIDES, CROPS, build_text, clean_desc, crop_image, final_cards, render_form_paste,
    shuffle_codes, warnings_for,
)
from src.eval.playtest_labels import Offer, ScreenLabel  # noqa: E402

NAMES = {
    "DA_A": {"name": "Loi Alpha", "desc": "mo ta alpha"},
    "DA_B": {"name": "Loi Beta", "desc": "mo ta beta"},
    "DA_C": {"name": "Loi Gamma", "desc": ""},
    "DA_HELD": {"name": "Loi Da Co", "desc": ""},
    "DA_PICK": {"name": "Loi Nguoi Chon", "desc": ""},
}


def screen(hud=None, traits=None, picked="DA_PICK") -> ScreenLabel:
    return ScreenLabel(
        stage="3-2", open_s=1.0, close_s=9.0,
        offers=[Offer(at_s=2.0, cards=[["DA_A"], ["DA_B"], ["DA_C"]])],
        status="verified",
        hud={"gold": 50, "level": 5, "xp": 2, "xp_needed": 20, "hp": 75, "streak": -3} if hud is None else hud,
        traits={"T_X": 2} if traits is None else traits, traits_checked=True, picked=picked,
    )


def test_no_leaks_of_pick_or_plan():
    s = screen()
    text = build_text(s, ["DA_HELD"], NAMES)
    assert "Loi Nguoi Chon" not in text and "DA_PICK" not in text
    for banned in ("hạng", "điểm", "plan", "route", "reroll", "fast9", "chọn"):
        assert banned not in text.lower()
    assert "Loi Da Co" in text and "thua 3" in text and "XP 2/20" in text and "Vàng: 50" in text
    # thay tren anh nguyen man hinh -> khong ghi lai (nguoi choi 12-07)
    for shown in ("Loi Alpha", "mo ta alpha", "Toc X", "Máu", "Tộc/hệ"):
        assert shown not in text


def test_missing_fields_say_chua_ro():
    s = screen(hud={"gold": None, "level": 5, "xp": None, "xp_needed": None, "hp": 75, "streak": None}, traits={})
    text = build_text(s, [], NAMES)
    assert "Vàng: chưa rõ" in text and "XP chưa rõ/chưa rõ" in text
    assert "Chuỗi: chưa rõ" in text
    warns = " ".join(warnings_for(s))
    assert "thiếu HUD" in warns and "thiếu tộc/hệ" in warns and "thiếu chuỗi" in warns


def test_draft_is_warned():
    s = screen()
    s.status = "draft"
    assert "nhãn nháp (draft)" in warnings_for(s)


def test_override_picks_one_api_for_ambiguous_slot():
    s = screen()
    s.offers[-1].cards[1] = ["DA_TonsOfStatsI", "DA_TonsOfStatsII"]
    ov = {("v", "3-2", 2): "DA_TonsOfStatsII"}
    assert final_cards("v", s, ov)[1] == ["DA_TonsOfStatsII"]
    assert final_cards("other", s, ov)[1] == ["DA_TonsOfStatsI", "DA_TonsOfStatsII"]
    assert "có ô nhiều apiName" in " ".join(warnings_for(s))
    assert "có ô nhiều apiName" not in " ".join(warnings_for(s, final_cards("v", s, ov)))
    with pytest.raises(ValueError):
        final_cards("v", s, {("v", "3-2", 2): "DA_NOT_THERE"})


def test_real_overrides_target_known_ambiguous_slots():
    assert {k[:2] for k in CARD_OVERRIDES} == {("minh_12", "4-2"), ("chien_01", "4-2"), ("maris_08", "4-2")}


@pytest.mark.parametrize("raw,expected", [
    ("Nhận 2 vàng.  Tactician's Crown Truyền Thuyết & Huyền Thoại, 2026", "Nhận 2 vàng."),
    ("Choáng 1.5 giây.  TFT Paris Open, 2025", "Choáng 1.5 giây."),
    ("Cấp 8, nhận 20 lượt.  Giải Vô Địch Runeterra Tái Hợp, 2023", "Cấp 8, nhận 20 lượt."),
    ("Chống Chịu 8%.  Tactician's Crown K.O. Đại Chiến Anh Hùng, 2025", "Chống Chịu 8%."),
    ("Các tướng 1 vàng nhận gấp đôi. @TFTUnitProperty.item:X_Key@ ĐTCL Vegas Open, 2023",
     "Các tướng 1 vàng nhận gấp đôi."),
    ("Nhận 2 nếu 44 Máu, 2024 vàng.", "Nhận 2 nếu 44 Máu, 2024 vàng."),  # nam giua cau: giu nguyen
    ("Sát thương: @TFTUnitProperty.item:T@", "Sát thương:"),
])
def test_clean_desc_strips_credit_and_placeholders(raw, expected):
    assert clean_desc(raw) == expected


def records():
    out = []
    for vid in ("v1", "v2", "v3", "v4", "v5"):
        for st in ("2-1", "3-2", "4-2"):
            out.append({"id": f"{vid}_{st}", "video": vid, "stage": st,
                        "status": "draft" if vid == "v5" else "verified",
                        "text": f"Màn {st}\nVàng: 1", "cards": ["DA_A", "DA_B", "DA_C"],
                        "choices": ["Loi A", "Loi B", "Loi C"], "two_strips": st != "2-1",
                        "rerolled_apis": ["DA_X"] if st != "2-1" else [],
                        "rerolled_names": ["Loi X"] if st != "2-1" else [],
                        "initial_cards": ["DA_X", "DA_B", "DA_C"] if st != "2-1" else ["DA_A", "DA_B", "DA_C"],
                        "initial_choices": ["Loi X", "Loi B", "Loi C"] if st != "2-1" else ["Loi A", "Loi B", "Loi C"]})
    return out


def test_order_groups_by_game_in_time_order():
    a, b = shuffle_codes(records(), 7), shuffle_codes(records(), 7)
    assert [r["id"] for r in a] == [r["id"] for r in b]
    assert [r["code"] for r in a] == [f"M{i:02d}" for i in range(1, 16)]
    assert sorted(r["id"] for r in a) == sorted(r["id"] for r in records())
    # moi van lien tiep 2-1 -> 3-2 -> 4-2 (quyet dinh truoc anh huong quyet dinh sau)
    for g in range(5):
        block = a[3 * g:3 * g + 3]
        assert len({r["video"] for r in block}) == 1 and {r["game"] for r in block} == {g + 1}
        assert [r["stage"] for r in block] == ["2-1", "3-2", "4-2"]
    games = lambda seed: [r["video"] for r in shuffle_codes(records(), seed)][::3]
    assert len({tuple(games(s)) for s in range(6)}) > 1  # thu tu van doi theo seed


def test_required_games_first_rest_optional():
    req = ["v4", "v2", "v5"]
    a = shuffle_codes(records(), 7, req)
    order = [r["video"] for r in a][::3]
    assert set(order[:3]) == set(req) and all(r["optional"] == (r["video"] not in req) for r in a)
    base = [v for v in [r["video"] for r in shuffle_codes(records(), 7)][::3]]
    assert order == [v for v in base if v in req] + [v for v in base if v not in req]  # giu thu tu tron
    assert not any(r["optional"] for r in shuffle_codes(records(), 7))  # mac dinh: moi van bat buoc
    paste = render_form_paste(a, 7)
    heads = [ln for ln in paste.splitlines() if ln.startswith("## ")]
    assert [h.endswith("(không bắt buộc)") for h in heads] == [r["optional"] for r in a]
    assert "Ván không bắt buộc: 4, 5" in paste


def test_form_paste_has_no_leaks():
    shuffled = shuffle_codes(records(), 7)
    paste = render_form_paste(shuffled, 7)
    assert "chờ duyệt" in paste
    for r in shuffled:  # moi cau hoi mang ma man (Google Sheets khong xuat tieu de trang)
        code = f"{r['code']} · {r['stage']}"
        qa = 'Người chơi đã đổi lõi. Với 3 lựa chọn cuối cùng (ảnh "Sau khi đổi"), anh/chị chọn lõi nào?' if r["two_strips"] else "Anh/chị chọn lõi nào?"
        qs = [qa, "Ghi chú"]
        if r["two_strips"]:
            qs.append('Với 3 lõi ban đầu (ảnh "Ban đầu", trước khi người chơi đổi), anh/chị đã muốn chọn lõi nào chưa?')
        for q in qs:
            assert f"`{code} — {q}`" in paste
        assert "`Ô 1 — Loi A`" in paste
    for r in shuffled:
        assert f"## {r['code']} · {r['stage']}" in paste and f"`{r['code']}.png`" in paste
    low = paste.lower()
    for banned in ("v1", "v5", "da_", "fast9", "reroll1", "route", "plan", "hạng", "điểm", "placement"):
        assert banned not in low
    assert paste.count("(chờ duyệt)") == 3  # chi 3 man cua game nhap
    assert "(c) tiêu đề" not in paste and "đã bị đổi đi" not in paste  # (c) bo 2026-12-09 (trung y voi (b))
    assert paste.count("(b) tiêu đề") == 10  # b chi o man co doi loi
    assert "Fast 9" not in paste  # bo cau theo huong (nguoi choi 12-07); (b) nay la chon trong 3 loi ban dau
    for block in paste.split("## ")[1:]:  # thu tu tren trang: (b, e,) a, d
        idx = [i for i in (block.find(f"({k}) tiêu đề") for k in "ad") if i != -1]
        assert idx == sorted(idx)


def test_crop_scales_with_frame_size():
    assert "minh_11" not in CROPS and "chien_01" not in CROPS and "maris_03" in CROPS
    img = np.zeros((540, 960, 3), dtype=np.uint8)
    assert crop_image(img, (0, 190, 1600, 1080)).shape[:2] == (445, 800)
    assert crop_image(img, None) is img


def test_unlabeled_earlier_pick_makes_held_unknown():
    text = build_text(screen(), ["DA_HELD", None], NAMES)
    assert "Lõi đã có: chưa rõ" in text and "Loi Da Co" not in text


def test_mask_covers_tier_boxes_only_for_chien_and_scales():
    from export_expert_form import MASKS, mask_image

    assert set(MASKS) == {"chien_01"} and len(MASKS["chien_01"]) == 3
    img = np.full((540, 960, 3), 200, dtype=np.uint8)
    img[400:410, 270:290] = (0, 0, 255)  # "chip" do trong hop the 1 (toa do chuan x~540..580, y~800..820)
    out = mask_image(img, MASKS["chien_01"])
    assert out[405, 280].tolist() != [0, 0, 255]
    assert out.shape == img.shape and mask_image(img, None) is img


def test_cards_visible_rejects_scene_without_title_or_cards():
    from export_expert_form import cards_visible

    assert not cards_visible(np.zeros((1080, 1920, 3), dtype=np.uint8))
    scene = np.zeros((1080, 1920, 3), dtype=np.uint8)
    scene[300:700, 300:1600] = (30, 180, 30)  # bai co xanh, khong co tieu de trang
    assert not cards_visible(scene)
    scene[205:240, 880:1040] = 255
    assert cards_visible(scene)


def test_changed_slots_from_offer_apis_not_pick():
    from export_expert_form import changed_slots

    assert changed_slots([["A"], ["B"], ["C"]], [["A"], ["X"], ["C"]]) == [False, True, False]
    assert changed_slots([["A"], ["B", "B2"], ["C"]], [["A"], ["B2"], ["C"]]) == [False, False, False]


def test_text_omits_rerolled_away_cards_shown_in_first_frame():
    s = screen()
    s.offers = [Offer(at_s=1.0, cards=[["DA_A"], ["DA_B"], ["DA_C"]]),
                Offer(at_s=2.0, cards=[["DA_A"], ["DA_C"], ["DA_C"]])]
    text = build_text(s, [], NAMES)
    assert "Loi Beta" not in text and "Đã bị đổi" not in text


def test_compose_sheet_full_frames_single_without_reroll_and_marks_changes():
    from export_expert_form import CAPTION_H, CARD_X, CARD_Y, REF_SIZE, compose_sheet

    w, h = REF_SIZE
    top = np.full((h, w, 3), 60, dtype=np.uint8)
    bottom = np.full((h, w, 3), 90, dtype=np.uint8)
    single = compose_sheet(top, top, [False] * 3)
    assert single.shape == (CAPTION_H + h, w, 3)
    double = compose_sheet(top, bottom, [True, False, False])
    assert double.shape == (2 * (CAPTION_H + h), w, 3)
    # nhan cam "da doi" chi o the 1 cua dai duoi (BGR cam = (0,150,255)); khong vien quanh the
    oy = CAPTION_H + h + CAPTION_H
    tag_x = lambda k: (CARD_X[k][0] + CARD_X[k][1]) // 2 - 55
    assert tuple(double[oy + CARD_Y[0] + 26, tag_x(0)]) == (0, 150, 255)
    assert tuple(double[oy + CARD_Y[0] + 26, tag_x(2)]) != (0, 150, 255)
    assert tuple(double[oy + CARD_Y[0] + 300, CARD_X[0][0] - 6 + 2]) == (90, 90, 90)


def test_stream_cover_blacks_out_overlays_only_for_maris_and_scales():
    from export_expert_form import COVERS, cover_image

    assert "maris_03" in COVERS and "minh_11" not in COVERS and "chien_01" not in COVERS
    img = np.full((540, 960, 3), 200, dtype=np.uint8)
    out = cover_image(img, COVERS["maris_03"])
    assert out[20, 20].tolist() != [200, 200, 200]      # chat goc tren trai (chuan 40,40)
    assert out[270, 480].tolist() == [200, 200, 200]    # giua man (the) giu nguyen
    assert img[20, 20].tolist() == [200, 200, 200] and cover_image(img, None) is img


def test_rerolled_away_excludes_kept_and_dupes():
    from export_expert_form import rerolled_away

    assert rerolled_away([["A"], ["B"], ["C"]], [["A"], ["X"], ["B"]]) == ["C"]   # B van con (doi cho)
    assert rerolled_away([["A"], ["A"], ["C"]], [["X"], ["Y"], ["C"]]) == ["A"]    # bo trung
    assert rerolled_away([["A"], ["B"]], [["A"], ["B"]]) == []


def test_mapping_has_rerolled_columns(tmp_path):
    import csv

    from export_expert_form import write_form

    rec = shuffle_codes(records(), 7)
    for r in rec:
        r["rerolled_apis"], r["rerolled_names"] = ["DA_X", "DA_Y"], ["Loi X", "Loi Y"]
    write_form(rec, tmp_path, 7)
    rows = list(csv.DictReader(open(tmp_path / "form" / "mapping-private.csv", encoding="utf-8-sig")))
    assert rows[0]["rerolled_apis"] == "DA_X|DA_Y" and rows[0]["rerolled_names"] == "Loi X|Loi Y"
    assert list(rows[0])[:6] == ["code", "video", "stage", "card1", "card2", "card3"]


def test_captions_wording():
    from export_expert_form import CAP_FIRST, CAP_LAST, CAP_SAME

    assert (CAP_FIRST, CAP_LAST, CAP_SAME) == ("Ban đầu", "Sau khi đổi", "Không đổi lõi")


def test_board_image_round_trip_and_order():
    """Anh trang thai van (cuoi luot dan quan vong truoc) dung truoc anh chon loi; parser + .gs doc duoc."""
    from build_google_form import parse_paste, render_gs
    from export_expert_form import board_title, prev_round

    assert [prev_round(s) for s in ("2-1", "3-2", "4-2", "3-1")] == ["1-4", "3-1", "4-1", "2-7"]
    shuffled = shuffle_codes(records(), 7)
    shuffled[0]["board_t"] = 100.0  # chi man dau co anh trang thai
    paste = render_form_paste(shuffled, 7)
    first = shuffled[0]
    assert f"`{first['code']}_ban.png` — tiêu đề ảnh: `{board_title(first['stage'])}`" in paste
    assert paste.count("_ban.png") == 1
    screens = parse_paste(paste)
    assert screens[0].board_image == f"{first['code']}_ban.png" and screens[0].board_title == board_title(first['stage'])
    assert all(not s.board_image for s in screens[1:])
    gs = render_gs(screens, "intro")
    i_board, i_main = gs.index(f'"{first["code"]}_ban.jpg"]'), gs.index(f'"{first["code"]}.jpg"]')
    assert i_board < i_main  # anh trang thai truoc anh chon loi
    assert gs.count("_ban.jpg") == 2  # IMAGES + addImageItem


def test_board_title_hidden_panel():
    """Man 2-1: khung nguoi choi an bang loi (trong man chon loi) co tieu de rieng."""
    from export_expert_form import board_title

    assert board_title("2-1", hidden=True) == "Board state: round 2-1"
    assert board_title("2-1") == "Board state: round 1-4"


def test_plan_only_after_the_screen_that_locked_it():
    from export_expert_form import PLAN_CONTEXT, PLAN_OPEN, plan_line

    plan = {"route": "fast9", "carry": "draven", "since": "2-1", "notes": "lấy lõi 1 chốt luôn hướng lên 9"}
    assert plan_line("minh_11", plan, "2-1") == PLAN_OPEN          # man chot: chuyen gia chon mu
    after = plan_line("minh_11", plan, "3-2")
    assert after.startswith(PLAN_CONTEXT["minh_11"]) and "chốt ở 2-1" in after and "đoán" not in after
    assert "lõi 1" not in after                                     # khong chep notes (chi so o)
    assert plan_line("minh_12", {"since": "3-1"}, "2-1") == PLAN_OPEN
    assert plan_line("minh_12", {"since": "3-1"}, "3-2").endswith("(chốt ở 3-1)")
    assert plan_line("maris_04", {"since": "3-2"}, "3-2") == PLAN_OPEN
    assert "(đoán qua video" in plan_line("maris_04", {"since": "3-2"}, "4-2")  # maris: tac gia doan
    assert plan_line("x_01", None, "4-2") == PLAN_OPEN and plan_line("x_01", {"since": "2-1"}, "3-2") is None
    text = build_text(screen(), [], NAMES, plan=PLAN_OPEN)
    assert text.splitlines()[-1] == f"Hướng: {PLAN_OPEN}"


def test_form_paste_asks_initial_pick_and_roll():
    from export_expert_form import Q_B, Q_ROLL_CHANGED, Q_ROLL_SAME

    shuffled = shuffle_codes(records(), 7)
    paste = render_form_paste(shuffled, 7)
    for r in shuffled:
        code = f"{r['code']} · {r['stage']}"
        block = paste.split(f"## {code}")[1].split(chr(10) + "## ")[0]
        q_roll = Q_ROLL_CHANGED if r["two_strips"] else Q_ROLL_SAME
        assert f"- (e) tiêu đề câu hỏi: `{code} — {q_roll}` — Hộp kiểm — Không bắt buộc" in block
        assert f"`Ô 1 — {r['initial_choices'][0]}`" in block
        assert (f"`{code} — {Q_B}`" in block) == r["two_strips"]   # man khong doi: (a) da la cau nay
        assert ("`Chưa quyết định`" in block) == r["two_strips"]  # (b) co lua chon chua quyet dinh
        assert "Không roll lõi nào" not in block  # (e) bo trong = khong roll
        if r["two_strips"]:
            assert block.index("- (b)") < block.index("- (e)") < block.index("- (a)") < block.index("- (d)")


def test_initial_cards_keep_overrides_on_unchanged_slots():
    from export_expert_form import initial_cards

    s = ScreenLabel(stage="4-2", open_s=1.0, close_s=9.0, status="verified",
                    offers=[Offer(at_s=2.0, cards=[["DA_A"], ["DA_I", "DA_II"], ["DA_C"]]),
                            Offer(at_s=4.0, cards=[["DA_Z"], ["DA_I", "DA_II"], ["DA_C"]])])
    assert initial_cards("v", s) == [["DA_A"], ["DA_I", "DA_II"], ["DA_C"]]
    CARD_OVERRIDES[("v", "4-2", 2)] = "DA_I"
    try:
        assert initial_cards("v", s)[1] == ["DA_I"]
    finally:
        del CARD_OVERRIDES[("v", "4-2", 2)]


def test_compose_sheet_draws_context_inside_first_frame():
    from export_expert_form import CAPTION_H, CONTEXT_BOTTOM, CONTEXT_LEFT, CONTEXT_RIGHT, REF_SIZE, compose_sheet

    w, h = REF_SIZE
    frame = np.full((h, w, 3), 60, dtype=np.uint8)
    for changed in ([False] * 3, [True, False, False]):
        plain = compose_sheet(frame, frame, changed)
        ctx = compose_sheet(frame, frame, changed, ["M01 · Ván 1/5 · Màn 2-1", "Vàng: 10", "Hướng: chưa chốt"])
        assert ctx.shape == plain.shape                       # khong them dai/vien
        y = CAPTION_H + CONTEXT_BOTTOM - 5
        assert (ctx[y, CONTEXT_LEFT[0] + 20] != plain[y, CONTEXT_LEFT[0] + 20]).any()    # hop trai (HUD)
        assert (ctx[y, CONTEXT_RIGHT[0] + 20] != plain[y, CONTEXT_RIGHT[0] + 20]).any()  # hop phai (Huong)
        assert (ctx[:CAPTION_H + 700] == plain[:CAPTION_H + 700]).all()                  # the + nut roll khong bi de
        assert (ctx[CAPTION_H + h:] == plain[CAPTION_H + h:]).all()                       # khung sau giu nguyen

def test_image_lines_are_short_and_plan_is_route_and_carry():
    from export_expert_form import PLAN_OPEN, build_image_lines, plan_short

    plan = {"route": "fast9", "carry": "draven", "since": "2-1", "notes": "lấy lõi 1 chốt luôn hướng lên 9"}
    assert plan_short("minh_11", plan, "2-1") == PLAN_OPEN
    assert plan_short("minh_11", plan, "3-2") == "Fast 9 · Draven"            # khong ly do, khong moc chot
    assert plan_short("maris_04", {"since": "3-2"}, "4-2") == "Fast 8 · Sivir"
    lines = build_image_lines(screen(), ["DA_HELD"], NAMES, "leona", "Fast 9 · Draven")
    assert lines == ["Màn 3-2", "50 vàng · Cấp 5 (2/20) · chuỗi thua 3", "Lõi: Loi Da Co",
                     "Map: Leona — cả 3 lõi vàng", "Hướng: Fast 9 · Draven"]
    assert "Loi Nguoi Chon" not in " ".join(lines)
