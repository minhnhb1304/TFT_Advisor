# Plan Selector

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Kế hoạch (2026-12-05, **đã duyệt D1–D5; code xong cả 6 phase**, chưa commit): bỏ nhãn mượn. Thay bằng **dấu hướng** trên thẻ và **nút chọn hướng bấm chuột**
`Mọi hướng | F9 | F8 | R` (kiểu Blitz). Căn cứ: [local_docs/research/261205-per-plan-card-markers](../../local_docs/research/261205-per-plan-card-markers/overview.md), [plan-labels.md](plan-labels.md).

## Luật hiển thị

| Trạng thái | Viền CHỌN | Trên mỗi thẻ |
|---|---|---|
| **Mọi hướng** (mặc định) | Xếp hạng chung, như hiện nay | Nhãn bản chất (chỉ nhãn gốc) + dấu `▸F9 ▸F8` / `▸R` ở thẻ mà hướng đó chọn. Cả 3 hướng cùng một thẻ thì gộp thành `▸Mọi hướng` |
| **Đã chọn F9 / F8 / R** | Thẻ đứng đầu `rankings[hướng]`; dải chênh tính theo khoảng cách top1 − top2 của hướng đó | Nhãn bản chất; ẩn các dấu hướng |

- Hướng `$` (Thiếu kinh tế) không có dấu: đây là ghi chú trạng thái, như luật hiện tại.
- Lời khuyên ĐỔI (reroll policy, chấm theo xếp hạng chung) giữ nguyên ở mọi trạng thái. Chọn hướng chỉ đổi **ô** của lời khuyên CHỌN.
- Hình thức để không lẫn hai nghĩa: nhãn bản chất là **chip nền đặc, ghi đủ chữ** (`Reroll`); dấu hướng là **token có mũi tên** trên nền tối (`▸R`).
- Chọn hướng được **giữ lại** qua các màn sau, đến khi bấm đổi. Phạm vi: cả phiên live, hoặc cả ván ở replay.

Dev 15 màn (đo 2026-12-05): 8 màn mọi hướng đồng ý (`▸Mọi hướng`), 7 màn có hướng tách thẻ.

## Các phase

| # | Việc | File chính | Kiểm |
|---|---|---|---|
| 1 | Engine: bỏ bước 3 (nhãn mượn); `CardLabel` bỏ `borrowed` | `src/decision/augment_advisor.py:415`, `tests/test_card_labels.py` | Test: nhóm không có thẻ thuộc về thì **không** có nhãn; điểm/xếp hạng không đổi một byte. **Xong 2026-12-05:** dev tắt 9/15 · bật 12/15 · dòng 13/15 (không đổi); thẻ mang nhãn 4/15 (trước 14/15, đúng dự kiến); 1517 test xanh |
| 2 | VM: `plan_marks(event) → {ô: (khoá hướng,…)}` + cờ đồng ý; `apply_plan(slots, verdict, event, plan_key or None)` dùng lại `with_plan_totals` / `review._ranking` | `src/replay/viewmodel.py` | Test thuần (không Qt): đồng ý → một dấu `Mọi hướng`; tách → đúng ô; chọn R → viền theo `rankings["reroll"].top`, ĐỔI không đổi. **Xong:** `PlanMarkVM`, `plan_marks`, `apply_plan`, `PLAN_CHOICES` ở `viewmodel.py`; `tests/test_plan_selector.py` |
| 3 | Vẽ: chế độ đầy đủ = huy hiệu điểm theo hướng đang chọn + hàng nhãn bản chất + hàng dấu hướng dưới ô chữ; chế độ gọn = `bậc · nhãn bản chất · ▸F9 F8` (D3) | `src/replay/overlay.py` | Test hình học: không đè ô mô tả / nút đổi; tương phản ≥ 4,5; render khung 3-2 thật để xem bằng mắt. **Xong:** ca dài nhất đo bằng font thật: `A · Fast8/9 · ▸F9 F8` 159 px, `A · Reroll · ▸Mọi hướng` 195 px / chỗ 249 px (1080p, 16:10); 131–163 / 207 (900p) → 1 dòng; tràn thì 2 dòng (`chip_rows`). **Đổi so với kế hoạch:** chế độ đầy đủ đặt nhãn bản chất + dấu vào **khe chip** (giữa thẻ và nút đổi), không ngay dưới ô chữ: ảnh 3-2 `minh_11` cho thấy mô tả dài của game tràn qua đáy `card_text` |
| 4 | Replay: thanh `PillTabs` "Mọi hướng / F9 / F8 / R" ngay trên video; lưu `QSettings replay/plan`; overlay video theo thanh này | `src/replay/window.py`, `widgets.py:1246`, `theming.py` | Test cửa sổ: bấm F8 thì overlay đổi viền; mở lại vẫn giữ lựa chọn. **Xong:** `widgets.PlanBar` trên video, `theming.load_plan/save_plan` (`replay/plan`); viền gợi ý / bạn chọn (review) vẫn theo hướng trong nhãn (D1) |
| 5 | Live: cụm nút nhỏ nhận chuột, kéo thả được (`Tool`, `WindowDoesNotAcceptFocus`, `WA_ShowWithoutActivating`), chỉ hiện ở màn chọn lõi; vị trí lưu theo tỉ lệ cửa sổ game; overlay chính vẫn xuyên chuột | `src/overlay/live_window.py`, `overlay_window.py:126` (`create_windows`), `run_live.py` | Test trạng thái và vị trí; chạy `--video` preview để bấm thử. **Không kiểm được trên game thật** (dừng test live từ 2026-12-02): báo cáo ghi rõ. **Xong:** `src/overlay/plan_controls.py` (`PlanControls`, `place/fraction`, `live/controls_pos`); `LiveOverlay.set_plan/set_mode`; `run_live.py` nối cụm nút và sửa `line.secondary`. Không dùng `create_windows` (cửa sổ trần, không có nút). **Chưa kiểm trên game thật** (focus game khi bấm, vị trí trên màn hình thật) |
| 6 | Eval + docs: bỏ `card_cover`; thêm "đồng ý x/15" và "khi tách hướng, lõi người chơi chọn mang dấu hướng thật y/7"; cập nhật `plan-labels.md` (bước 3, Q4), `ui-overhaul/*`, `next-steps.md`, ảnh chụp | `scripts/eval_plan_advice.py`, docs | Số dev ghi lại trước 2026-12-21; held-out chấm khi đóng băng. **Xong:** dev đồng ý 8/15; tách hướng: lõi người chơi chọn mang dấu hướng thật 6/7; top-1 tắt 9/15 · bật 12/15, dòng 13/15 không đổi. Ảnh `docs/ui-overhaul/img/live-*-3-2.png`, `live-compact-4-2.png`, `live-controls.png` |

Thứ tự: 1 → 2 → 3 → (4 ∥ 5) → 6. Có thể commit gộp theo cụm: (1–3) và (4–6).

## Quyết định cần chốt

| # | Câu hỏi | Đề xuất |
|---|---|---|
| D1 | Replay: overlay video theo thanh chọn, còn tab Chi tiết / Toàn ván vẫn theo hướng thật trong nhãn review? | **Chốt 2026-12-05:** có |
| D2 | Mặc định khi mở replay / bắt đầu live | **Chốt 2026-12-05:** `Mọi hướng` |
| D3 | Chế độ gọn có hiện nhãn bản chất không | **Chốt 2026-12-05:** có, chip `A · Reroll · ▸R`. Mục tiêu: nhiều thông tin nhất với ít diện tích hiển thị nhất. Phase 3 đo ca dài nhất (`A · Fast8/9 · ▸F9 ▸F8`) ở 1080p; tràn bề ngang thẻ thì xuống 2 dòng, không cắt chữ |
| D4 | Hai hướng gần hoà; có đưa điểm từng lõi trở lại? | **Chốt 2026-12-05:** chế độ gọn vẫn không có số (giữ quyết định ui-overhaul, "Sát nút" lo gần hoà); chế độ đầy đủ hiện điểm **của hướng đang chọn** (Mọi hướng = điểm chung); cụm nút kéo thả có thêm nút Gọn / Đầy đủ / Tắt để đổi chế độ bằng chuột trong trận |
| D5 | Vị trí nút ở live | **Chốt 2026-12-05 (kiểu Blitz):** cụm nút nhỏ **kéo thả được**, người chơi tự đặt vào vùng trống không đè HUD; vị trí lưu theo tỉ lệ cửa sổ game. Mặc định giữa phía trên, trên tiêu đề "Chọn Một" |

## Rủi ro

| Rủi ro | Giảm thiểu |
|---|---|
| Bấm nút làm game mất focus | Cờ không nhận focus + không kích hoạt cửa sổ; chưa kiểm được trên game: ghi rõ |
| Quên đổi hướng khi đổi bài | Thanh chọn luôn hiện hướng đang chọn, có màu hướng; `Mọi hướng` là trạng thái an toàn |
| Đổi số eval sát hạn đóng băng | Top-1 "tắt/bật" không đổi (phase 1 không chạm điểm); chỉ thay chỉ số phụ |
| `run_live.py:140` đọc `line.secondary` (trường không còn) | Lỗi riêng, sửa ở phase 5 vì đụng cùng file |

## Related

- [plan-labels.md](plan-labels.md) · [plan-conditioned-advice.md](plan-conditioned-advice.md)
- [../ui-overhaul/overview.md](../ui-overhaul/overview.md) · [local_docs/next-steps.md](../../local_docs/next-steps.md)
