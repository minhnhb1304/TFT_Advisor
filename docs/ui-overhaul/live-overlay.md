# Live Overlay

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Pha P1 của [UI overhaul](overview.md). Overlay live là **nguyên mẫu nghiên cứu, không phát hành**:
chính sách TFT cấm gợi ý theo trạng thái trận dù thiết kế gọn đến đâu; thiết kế chỉ giảm mức "ra
lệnh". Demo chạy trên video 18.6 (`run_live.py --video`), không chơi ván thật.

## Hiện trạng → đích

| Thành phần | Nay (`replay/overlay.paint`) | Đích chế độ gọn |
|---|---|---|
| Huy hiệu trên thẻ | ô bậc + `#rank` + điểm số | **Bỏ** |
| Chip đáy thẻ | không có (pill hướng dưới ô chữ) | **Một chip cố định** ngay trên nút đổi: chữ bậc + token hướng (`A · F9`), không che mô tả |
| Viền thẻ khuyên | luôn vẽ cho hạng 1 | Chỉ khi `is_clear_lead`; sát nút thì không viền, verdict ghi "Sát nút: ô 1 ≈ ô 2" |
| Nhãn hướng mượn / dòng phụ (`secondary`) | pill mờ (2026-12-04: viền màu trên nền tối) | **Bỏ** ở live (Q4); 2026-12-05 bỏ hẳn ở engine, thay bằng dấu hướng trong chip (`A · Reroll · ▸R`, [plan-selector](../directional-augment/plan-selector.md)) |
| Vòng nút đổi + chữ "ĐỔI" | khi ĐỔI | Giữ, chỉ khi được khuyên đổi (luật 3) |
| Verdict giữa trên | headline + `delta_text` + edge | Một dòng ≤ 2 chữ lý do; bỏ `delta_text` số |
| Chữ | `bh*0.52`, tối thiểu 9 px, Segoe UI | ≥ 18 px ở 1080p, nền đặc, font theme |

## Chế độ

| Chế độ | Nội dung | Mặc định |
|---|---|---|
| Gọn | Bảng trên | ✓ |
| Đầy đủ | Như hiện nay (số, `#rank`, dòng phụ) để so khi demo | |
| Tắt | Không vẽ gì, giữ viên trạng thái | |

- Enum `OverlayMode` trong `src/replay/overlay.py`; `paint(..., mode=)` rẽ nhánh rõ ràng, không cờ rải rác.
- Phím: `--video` (preview, nhận input) dùng `keyPressEvent` (`M` xoay vòng chế độ). Khi click-through
  không nhận phím: dùng `src/utils/hotkeys.py` **chỉ nếu** nối được dưới nửa ngày; không thì cờ
  `--mode compact|full|off` trên `run_live.py`. Replay dùng cùng enum (phím `O` hiện có thành xoay vòng).

## Việc

| # | Việc | File | Kiểm bằng | Trạng thái |
|---|---|---|---|---|
| L1 | `OverlayMode` + tách `paint` thành `_paint_compact` / `_paint_full` | `src/replay/overlay.py` | Test: chế độ gọn không sinh chuỗi số nào trong các nhãn vẽ | done (`compact_labels`) |
| L2 | Hàm thuần `compact_chips(slots, plans) -> list[ChipVM]` (chữ bậc + token, 1 chip/thẻ, thẻ trống hướng → chỉ bậc) | `src/replay/viewmodel.py` | Test: mỗi thẻ ≤ 1 chip; dòng `secondary` không vào chip | done; `$` (cash) cũng bị loại |
| L3 | Vị trí chip từ `regions` (`card_text_i`, `reroll_i`): đáy ô chữ, trên nút đổi | `overlay.layout` | Test layout: chip không giao ô mô tả, không giao nút đổi | done (1080p, 16:10, 900p) |
| L4 | Viền/verdict theo `is_clear_lead` + câu "Sát nút" | `overlay.py`, `viewmodel.py` | Test: gap < `close` → không viền | done; ĐỔI cũng không viền thẻ (chỉ vòng nút) |
| L5 | Phím `M` / cờ `--mode` (2026-12-05: thêm cụm nút chuột kéo thả `PlanControls`: hướng + Gọn/Đầy đủ/Tắt) | `live_window.py`, `run_live.py` | `test_live_shell` thêm case | done (test ở `test_overlay_compact.py`); `O` ở replay cũng xoay vòng; hotkey toàn cục: **skipped** (cần khoá mới trong settings, không kiểm được khi không có desktop game) |
| L6 | Chụp `run_live.py --video` trên `minh_11` 3 màn, cả 3 chế độ | `--shot` | Ảnh vào `docs/ui-overhaul/img/` | done (9 ảnh `live-<chế độ>-<màn>.png`); `dat_01` 16:10 chỉ test layout, chưa chụp |

## Rủi ro

| Rủi ro | Xử lý |
|---|---|
| Chip che chữ mô tả ở 16:10 (`dat_01`) | L3 tính theo `regions` từng profile; chụp thêm 1 màn `dat_01` |
| Bậc không có (lõi chưa có tier) | Chip chỉ hiện token; không bịa bậc |
| Ngưỡng `close` chưa hiệu chuẩn | P1 dùng giá trị từ P0; P0 chặn L4 |

## Related

- [Overview](overview.md) · [shared-semantics.md](shared-semantics.md) · [replay.md](replay.md)
- [Research: overlay live](../../local_docs/research/261121-overlay-replay-ui.md)
