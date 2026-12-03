# Replay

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

| # | Luật (research) | Việc |
|---|---|---|
| 1 | Video ~60–65% trái | Stretch 6:5 → 13:7; cột phải bỏ cuộn khi đủ chỗ ở 1300×780 |
| 2 | Cột phải theo thứ tự | Bong bóng `ChoiceVM.line` → nút **Giải thích** / **Tiếp** → 3 `SlotColumn` (cột thẻ đã chọn có nhãn "Bạn chọn") → timeline nhỏ → điều khiển |
| 3 | Dải có tên | Bong bóng + cột thẻ dùng `BAND_COLORS` + dấu ✓ ≈ ! !! |
| 4 | Timeline màu, phím | Chấm màn tô theo dải; `N` / `Shift+N` nhảy màn kế/trước (seek tới `open_s − 2 s`), `Home`/`End`, `A` ẩn/hiện viền trên video, `?` bảng phím |
| 5 | Tab mức chi tiết | **Kết luận** (mặc định) / **Chi tiết điểm** `gốc + Δ hướng = tổng` từ `components` (+ dòng dự phòng hướng mượn, Q4) / **Toàn ván** |
| 6 | Tóm tắt ván | Tab Toàn ván: "Khớp 2/3", mỗi lần lệch là link nhảy màn |
| 7 | Viền trên video | Thẻ gợi ý: viền liền màu ACCENT; thẻ đã chọn: viền nét đứt màu dải; trùng → một viền ✓ |

- "Giải thích" mở tab Chi tiết; "Tiếp" = `N`.
- Tóm tắt ván cần mọi màn: R3 tích luỹ khi phát qua; thêm nút "Phân tích cả ván" chạy worker
  qua từng `ScreenMarker` (đã có từ `scan.py`), không phải phát hết video.
- Sửa kèm (nhỏ, cùng chỗ): `Timeline.set_data` đang luôn nhận `rerolls=[]` (`window.py:333`);
  annotate `_overlay` sai kiểu (`window.py:129`, `:475`). Chỉ sửa vì P3 viết lại đúng các dòng này.

| Kiểm | Đạt khi |
|---|---|
| Test phím (`QTest`) trên `ReplayWindow` không video | `N` đổi màn hiện tại; `?` mở bảng |
| Test tab Chi tiết | `gốc + Σ Δ = tổng` khớp `ScoredAugment.total` (sai số làm tròn) |
| Chụp `minh_11` | 1 ảnh mỗi tab + 1 ảnh timeline |

## P4 (tuỳ chọn): đoán trước

Phím `G`: tới màn chọn lõi thì dừng video, ẩn gợi ý và viền, người xem bấm `1`/`2`/`3`, rồi hiện
gợi ý + dải của lựa chọn đó. Hợp buổi bảo vệ (hội đồng tự đoán trước). Cắt đầu tiên nếu trễ.

## Related

- [Overview](overview.md) · [shared-semantics.md](shared-semantics.md) · [live-overlay.md](live-overlay.md)
- [Labeling guide](../playtest-fixes/labeling-guide.md) · [Research: replay](../../research/261121-overlay-replay-ui.md)
