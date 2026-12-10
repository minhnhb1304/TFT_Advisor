"""Form Google: parser du 15 man, .gs khong ro ri nhan/huong, chuoi JS dung."""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import pytest  # noqa: E402
from build_google_form import (  # noqa: E402
    DEFAULT_FORM_DIR, DEFAULT_INTRO_SRC, parse_intro, parse_paste, render_gs, render_preview,
)

PASTE = DEFAULT_FORM_DIR / "form-paste.md"
pytestmark = pytest.mark.skipif(not PASTE.exists(), reason="chua co form-paste.md")


@pytest.fixture(scope="module")
def screens():
    return parse_paste(PASTE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def intro():
    return parse_intro(DEFAULT_INTRO_SRC.read_text(encoding="utf-8"))


def test_parser_15_screens_and_titles(screens):
    assert [s.code for s in screens] == [f"M{i:02d}" for i in range(1, len(screens) + 1)]
    for s in screens:
        two = bool(s.q_first)
        assert s.q_pick == f"{s.page_title} — " + (
            'Người chơi đã đổi lõi. Với 3 lựa chọn cuối cùng (ảnh "Sau khi đổi"), anh/chị chọn lõi nào?' if two else "Anh/chị chọn lõi nào?")
        assert [c[:3] for c in s.pick_choices] == ["Ô 1", "Ô 2", "Ô 3"] and all(" — " in c for c in s.pick_choices)
        if two:
            assert [c[:3] for c in s.first_choices[:3]] == ["Ô 1", "Ô 2", "Ô 3"]
            assert s.first_choices[3:] == ["Chưa quyết định"]
        assert s.q_note == f"{s.page_title} — Ghi chú"
        assert re.match(r"Ván \d+/\d+ · Màn \d-\d", s.description)


def test_gs_each_title_once_and_balanced(screens, intro):
    gs = render_gs(screens, intro)
    for s in screens:
        for t in (s.q_first, s.q_roll, s.q_pick, s.q_note):
            if not t:
                continue
            assert gs.count(json.dumps(t, ensure_ascii=False)) == 1
    stripped = re.sub(r'"(?:[^"\\]|\\.)*"', '""', gs)  # bo noi dung chuoi
    for o, c in ("{}", "()", "[]"):
        assert stripped.count(o) == stripped.count(c)
    for s in screens:  # thu tu tren trang: a, c, d
        pos = [gs.index(json.dumps(t, ensure_ascii=False)) for t in (s.q_first, s.q_roll, s.q_pick, s.q_note) if t]
        assert pos == sorted(pos)
    assert "FOLDER_ID" in gs and "getEditUrl" in gs and "getPublishedUrl" in gs


def test_gs_strings_are_json_escaped(screens, intro):
    gs = render_gs(screens, intro)
    assert json.dumps(intro, ensure_ascii=False) in gs
    from build_google_form import screen_body

    for s in screens:
        assert json.dumps(screen_body(s), ensure_ascii=False) in gs


def test_no_label_leak(screens, intro):
    gs = render_gs(screens, intro)
    page = render_preview(screens, intro)
    for text in (gs, page):
        for bad in ("Bạn chọn", "plan", "route", "hạng"):
            assert bad not in text, bad


def test_intro_and_guide_have_no_markdown_bold(intro):
    from build_google_form import parse_guide

    guide = parse_guide(DEFAULT_INTRO_SRC.read_text(encoding="utf-8"))
    assert "**" not in intro and "**" not in guide
    assert "Ban đầu" in guide and "Sau khi đổi" in guide and "Ban đầu" not in intro  # chi tiet sang trang 2


def test_intro_is_short_and_guide_is_its_own_page(screens, intro):
    from build_google_form import GUIDE_TITLE, parse_guide

    guide = parse_guide(DEFAULT_INTRO_SRC.read_text(encoding="utf-8"))
    assert len(intro) < 800 and "cảm ơn" in intro.lower()          # trang 1 ngan: tom tat + 3 van bat buoc + cam on
    assert "Ban đầu" in guide and "Ô 1 / 2 / 3" in guide and "\n- " in guide  # chi tiet o trang 2, giu dong
    gs = render_gs(screens, intro, guide)
    page_break = gs.index(json.dumps(GUIDE_TITLE, ensure_ascii=False))
    assert gs.index('"Tên thật"') < page_break < gs.index(json.dumps(screens[0].page_title, ensure_ascii=False))
    page = render_preview(screens, intro, guide)
    n_opt = len({s.description.split(" · ")[0] for s in screens if s.optional})
    n = len(screens) // 3 + 2 + n_opt   # thong tin + huong dan + moi van 1 trang + trang hoi truoc van tuy chon
    assert f"Trang 2/{n}" in page and f"Trang {n}/{n}" in page


def test_one_page_per_game_with_screens_in_time_order(screens, intro):
    from build_google_form import group_by_game, screen_body

    games = group_by_game(screens)
    n = len(screens) // 3
    assert [t.removesuffix(" (không bắt buộc)") for t, _, _ in games] == [f"Ván {k}/{n}" for k in range(1, n + 1)]
    assert [s.code for _, _, g in games for s in g] == [s.code for s in screens]
    for _, help_text, g in games:
        stages = [s.page_title.split(" · ")[1] for s in g]
        assert stages == sorted(stages) and " → ".join(stages) in help_text
        assert all(screen_body(s).startswith("Vàng: ") and "Màn " not in screen_body(s) for s in g)
    gs = render_gs(screens, intro)
    n_opt = sum(1 for t, _, _ in games if t.endswith("(không bắt buộc)"))
    assert gs.count("addPageBreakItem") == n + n_opt and gs.count("addSectionHeaderItem") == 1 + len(screens)


def test_optional_games_come_last_behind_a_continue_or_submit_page(screens, intro):
    from build_google_form import CONTINUE_Q, SUBMIT_CHOICE, checkpoint, group_by_game

    games = group_by_game(screens)
    flags = [g[0].optional for _, _, g in games]
    assert flags == sorted(flags)  # van bat buoc truoc, van tuy chon sau
    assert all(all(s.optional == g[0].optional for s in g) for _, _, g in games)
    gs = render_gs(screens, intro)
    for i, (title, _, g) in enumerate(games):
        cp = checkpoint(games, i)
        assert (cp is not None) == g[0].optional
        if cp:  # trang hoi dung ngay truoc trang van, co lua chon gui luon
            assert gs.index(json.dumps(cp[0], ensure_ascii=False)) < gs.index(json.dumps(title, ensure_ascii=False))
            assert cp[2] == f"Làm tiếp ván {i + 1}"
    n_opt = sum(flags)
    assert gs.count("PageNavigationType.SUBMIT") == n_opt and gs.count(json.dumps(CONTINUE_Q, ensure_ascii=False)) == n_opt
    if n_opt:
        first = checkpoint(games, flags.index(True))
        assert "bắt buộc" in first[0] and SUBMIT_CHOICE in first[1] and "rất mong" in first[1]
        assert "data-submit=1" in render_preview(screens, intro)
    for t in (CONTINUE_Q, SUBMIT_CHOICE):  # scorer chi doc cot co ma Mxx
        assert not re.search(r"(?<![A-Za-z0-9])[Mm]\s*\d", t)


def test_embed_images_makes_a_single_file_preview(tmp_path):
    from build_google_form import embed_images

    (tmp_path / "M01.jpg").write_bytes(b"\xff\xd8abc")
    page = embed_images('<img src="upload/M01.jpg" alt="x">', tmp_path)
    assert page == '<img src="data:image/jpeg;base64,/9hhYmM=" alt="x">'
    with pytest.raises(FileNotFoundError):
        embed_images('<img src="upload/M02.jpg">', tmp_path)


def test_initial_pick_and_roll_questions_in_page_order(screens, intro):
    from build_google_form import screen_questions

    gs = render_gs(screens, intro)
    for s in screens:
        keys = [k for _, k, _, _ in screen_questions(s)]
        assert keys == (["b", "e", "a"] if s.q_first else ["a", "e"])
        assert [c[:3] for c in s.roll_choices] == ["Ô 1", "Ô 2", "Ô 3"]  # khong co "Không roll", cau khong bat buoc
        assert json.dumps(s.q_roll, ensure_ascii=False) in gs
        pos = [gs.index(json.dumps(q, ensure_ascii=False)) for _, _, q, _ in screen_questions(s)]
        assert pos == sorted(pos)
    assert gs.count("addCheckboxItem") == len(screens)
    assert render_preview(screens, intro).count("<input type=checkbox") == 3 * len(screens)
