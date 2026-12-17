# Replay

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Pha P2–P4 của [UI overhaul](overview.md). Replay là mặt chính: phân tích sau trận đúng tinh thần
chính sách Riot, và là phần **chưa công cụ TFT nào có** (so lõi người chơi chọn với gợi ý).

## P2: "Bạn chọn" và viewmodel so sánh

Nguồn lựa chọn thật, theo thứ tự:

| Nguồn | Khi nào | Ghi chú |
|---|---|---|
| File nhãn `data/eval/playtest/<video>.json` → `screens[].picked`, ghép màn theo `open_s`/`close_s` | Video đã gắn nhãn (mọi video demo 18.6) | Chính xác; tên video lấy như `data_patch_for` |
| `HeldAugmentTracker` (dải icon, 15/15 dev) sau khi màn đóng | Video chưa nhãn | Đến muộn vài giây sau màn; bong bóng hiện "đang chờ…" |
| Không có | | Bong bóng chỉ hiện gợi ý, không dải |

```python
@dataclass(frozen=True)
class ChoiceVM:
    stage: str
    plan_key: str | None     # plan.route trong nhãn (Q6), None = xếp hạng chung
    suggested_slot: int
    picked_slot: int | None
    gap: float | None        # điểm thẻ gợi ý − điểm thẻ đã chọn, cùng Ranking
    band: Band | None
    source: str              # "label" | "icons" | "none"
    line: str                # "Bạn chọn ô 2 · gợi ý ô 1 · −0,04 · Lệch"
```

| Việc | File | Kiểm bằng | Trạng thái |
|---|---|---|---|
| R1 đọc nhãn, ghép màn theo thời gian, fallback `IconChoices` | `src/replay/choice_source.py` | `tests/test_replay_review.py`; 15/15 màn trên nhãn thật minh_11–14, chien_01 | xong |
| R2 `build_choice(event, picked, plan_key)` | `src/replay/review.py` | khớp → "Khớp"; lõi không có trong offer cuối → ghi rõ, không dải | xong |
| R3 `GameReviewVM`: ChoiceVM theo màn, tóm tắt "Khớp 2/3", danh sách lệch | `src/replay/review.py` | tóm tắt, vào lại màn thì thay | xong |

Đổi so với bản đầu: R2/R3 nằm ở `review.py` (không phải `viewmodel.py`) để tránh đụng P1.
`plan.route` (vd `standard`) được ánh xạ sang khoá hướng của engine (`fast8`) qua `routes` trong
`config/scoring_weights.yaml`; hướng chỉ áp dụng từ màn `plan.since`. `ChoiceVM.plan_key` là hướng
**đã dùng** (None = xếp hạng chung, dòng ghi "(chung)"). Nối vào cửa sổ ở P3: `ChoiceSource.for_video`,
`note_screen(stage)` mỗi `AdviceReady`, `note_held(api)` khi có lõi cầm mới, `pick_for(t, stage)`.

## P3: bố cục và điều hướng

Trạng thái 2026-12-03: xong (đã commit `9e587ac`). Code: `window.py`, `widgets.py`, `detail.py`, `overlay.py`, `worker.py`.

| # | Luật (research) | Việc | Trạng thái |
|---|---|---|---|
| 1 | Video ~60–65% trái | Stretch 6:5 → 13:7; cột phải bỏ cuộn khi đủ chỗ ở 1300×780 | xong; dải trạng thái trận xuống dưới video, `SlotRow` xếp ngang (3 cột không vừa 430 px) |
| 2 | Cột phải theo thứ tự | Bong bóng → **Giải thích** / **Tiếp** → tab → điều khiển (P6: timeline nhỏ đã gộp vào thanh tua dưới video) | xong |
| 3 | Dải có tên | Bong bóng + thẻ dùng `BAND_COLORS` + dấu ✓ ≈ ! !! | xong |
| 4 | Timeline màu, phím | Chấm theo dải; `N`/`Shift+N` (tới `open_s − 2 s`), `Home`/`End`, `A`, `?` | xong; reroll chưa có dữ liệu rẻ nên `rerolls=[]` giữ nguyên |
| 5 | Tab mức chi tiết | **Kết luận** / **Chi tiết điểm** (P7: nay là tab Màn này + mục thu gọn) `gốc + Δ hướng = tổng` + dòng hướng khác (Q4) / **Toàn ván** | xong (`detail.py`; chữ Δ dùng Chakra Petch vì Be Vietnam Pro thiếu glyph) |
| 6 | Tóm tắt ván | "Khớp 2/3", mỗi lần lệch là một dòng nhảy màn | xong; nút "Phân tích cả ván" chạy qua `AnalysisWorker` (không phát video) |
| 7 | Viền trên video | Gợi ý: liền ACCENT; đã chọn: nét đứt màu dải; trùng → một viền ✓ | xong (`overlay.pick_borders` + `paint_borders`, phím `A`) |

- "Giải thích" mở mục Chi tiết điểm; "Tiếp" = `N`. (P7 đổi: xem cuối mục này.)
- Tóm tắt ván: R3 tích luỹ khi phát qua, hoặc "Phân tích cả ván" (`worker.analyze_markers`: mỗi màn chạy từ 10 s trước tới 8 s sau).
- Sửa kèm: `_overlay` đã annotate đúng kiểu. `LiveSession.new_game()` nay reset mốc đọc HUD
  (`_last_hud_t`), nếu không thì tua lui xong HUD không được đọc lại tới khi phát quá mốc cũ.
- Nhảy màn bằng `N` gọi `worker.warm_up` (đọc HUD ở `open_s − 10 s`) rồi mới tua tới `open_s − 2 s`.
- **Nhất quán (đã sửa):** nhảy vào giữa ván mất lõi đã cầm nên điểm hướng lệch (minh_11 3-2: −0,05 so với −0,01).
  Nay mở video xong tự chạy "phân tích cả ván" ngầm (ghi chú "Đang phân tích cả ván…" dưới bong bóng) và cache
  theo màn; bong bóng, tab, viền, chấm timeline, tab Toàn ván lấy từ cache khi playhead trong màn đó. `N` chỉ tua.
  "Đọc lại thẻ" (F3) và "Quét lại video" bỏ cache và chạy lại.

| Kiểm | Đạt khi | Kết quả |
|---|---|---|
| Test phím (`QTest`) trên `ReplayWindow` | `N` đổi màn hiện tại; `?` mở bảng | `tests/test_replay_window.py` |
| Test tab Chi tiết | `gốc + Σ Δ = tổng` khớp `ScoredAugment.total` | đạt (xếp hạng thật của `AugmentAdvisor`) |
| Chụp `minh_11` | 1 ảnh mỗi tab + 1 ảnh timeline | `img/replay-ketluan.png`, `-chitiet.png`, `-toanvan.png`, `-timeline.png` |

**P7 (2026-12-03) đổi bố cục trên:** còn 2 tab "Màn này" / "Toàn ván"; thẻ kết luận lớn bỏ, hàng ô được gợi ý mở rộng
(lý do 2 dòng + "+0,04 so với kế"); "Chi tiết điểm" thành mục thu gọn cuối tab Màn này; thanh phát 2 hàng
(timeline trên, `⏮ −5s ▶ +5s ⏭` dưới); header chỉ còn nút theme và menu "⋯" (Đọc lại thẻ = F3). Chi tiết ở
[layout-rework.md](layout-rework.md); ảnh mới `img/replay-{light,dark}-{manhnay,toanvan}.png`.

## P4: đoán trước (xong)

Phím `G` bật/tắt. Tới màn chọn lõi thì dừng video, ẩn gợi ý, viền, bong bóng, dải và chấm timeline của màn đó;
bấm `1`/`2`/`3` rồi hiện gợi ý + dải của ô đã đoán (`review.build_guess`, cùng Ranking với bong bóng) + lõi người chơi
thật chọn. Hợp buổi bảo vệ (hội đồng tự đoán trước). Tab Toàn ván vẫn hiện tóm tắt thật.

## Related

- [Overview](overview.md) · [shared-semantics.md](shared-semantics.md) · [live-overlay.md](live-overlay.md)
- [Labeling guide](../playtest-fixes/labeling-guide.md) · [Research: replay](../../local_docs/research/261121-overlay-replay-ui.md)
