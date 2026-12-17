# UI Overhaul

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Kế hoạch 2026-12-03, áp [local_docs/research/261121-overlay-replay-ui.md](../../local_docs/research/261121-overlay-replay-ui.md)
vào code. **Xong P0–P5** (2026-12-03, chưa merge) trên nhánh `feat/ui-overhaul`. Mốc cứng: tuần 12 (từ **2026-12-21**) đóng băng số; ngưỡng dải chỉnh trên
dev nên phải chốt trước mốc này.

## Mục tiêu

| Mặt | Vai trò trong luận văn | Đích |
|---|---|---|
| Replay | Mặt dùng được, demo chính (video 18.6) | Bố cục kiểu chess.com Game Review: so "bạn chọn / gợi ý", dải mức, nhảy giữa các màn |
| Overlay live | Nguyên mẫu nghiên cứu, **không phát hành** (chính sách Riot) | Chế độ gọn: mỗi thẻ một chip, không số thô, chỉ nổi bật khi thẻ vượt rõ |
| Chung | Một hệ nghĩa | Cùng dải, cùng token và màu hướng, màu luôn kèm chữ |

Ngoài phạm vi: logic chấm điểm (`rank_by_plan`, trọng số), luật hiện thẻ trong
[plan-labels.md](../directional-augment/plan-labels.md), panel cũ `src/overlay/widgets/augment_panel.py`.

## Hiện trạng (khảo sát 2026-12-03)

| Đã có | Thiếu |
|---|---|
| `build_view` / `build_plans` (viewmodel thuần Python) dùng chung cho live và replay | Khái niệm dải, "sát nút" (`VerdictVM.delta` chỉ là chữ) |
| `replay/overlay.paint` vẽ huy hiệu `#rank + điểm + bậc`, viền khuyên, pill hướng, verdict | Lựa chọn thật của người chơi trong replay |
| Replay: video trái (stretch 6), cột phải cuộn, `Timeline` chấm theo màn | Phím nhảy màn, tab mức chi tiết, tóm tắt ván |
| Live: click-through, cùng bộ vẽ | Chế độ gọn / đầy đủ / tắt |
| `margin.compare/explain` tách chênh theo thành phần | `PLAN_COLORS` có cặp đỏ (fast8) – xanh lá (cash) |

## Các pha

| Pha | Nội dung | File | Ngày (dự kiến) |
|---|---|---|---|
| P0 | Hệ nghĩa chung: dải, token, bảng màu Wong; hiệu chuẩn dải trên dev | [shared-semantics.md](shared-semantics.md) | 12-04 → 12-05 |
| P1 | Overlay live gọn | [live-overlay.md](live-overlay.md) | 12-06 → 12-08 |
| P2 | Replay: nguồn "bạn chọn" + viewmodel so sánh | [replay.md](replay.md) | 12-09 → 12-11 |
| P3 | Replay: bố cục, timeline màu, phím, tab, tóm tắt | [replay.md](replay.md) | 12-12 → 12-16 |
| P4 | (Tuỳ chọn) chế độ "đoán trước" cho buổi bảo vệ | [replay.md](replay.md) | 12-17 |
| P5 | Kiểm: test, chụp màn trên `minh_11`, audit tương phản, cập nhật dev_log | dưới đây | 12-18 → 12-20 |
| P6 | Chỉn chu giao diện replay + theme sáng/tối/theo hệ thống (research 261203) | [visual-polish.md](visual-polish.md) | xong 12-03 |
| P7 | Bố cục lại: thanh phát 2 hàng, header gọn + menu "⋯", panel phải bỏ thẻ trùng, 2 tab; theme sáng mặc định uupm-analytics (research 261203-layout) | [layout-rework.md](layout-rework.md) | xong 12-03 |

Thứ tự: P0 chặn mọi pha sau (dải và token dùng ở cả hai mặt). P1 và P2 độc lập, làm song song được.
Nếu trễ: cắt P4, rồi tab "Toàn ván" của P3; không cắt P0/P2.

## Quyết định (người chơi chốt cả 6 theo đề xuất, 2026-12-03)

| # | Câu hỏi | Đã chốt | Chặn pha |
|---|---|---|---|
| Q1 | Ngưỡng dải: lấy theo khe tự nhiên của dev hay phân vị? | Khe tự nhiên (0,015–0,022 ⇒ "sát nút" < 0,02), kiểm lại bằng script P0 | P0 |
| Q2 | Tên 4 dải | Khớp / Sát nút / Lệch / Lệch xa | P0 |
| Q3 | Token hướng ngắn | `F9` / `F8` / `R`; "Thiếu kinh tế" là ghi chú `$`, không phải token hướng | P0, P1 |
| Q4 | Nhãn hướng "mượn" (plan-labels #4) | Không vẽ trên thẻ; live: bỏ; replay: dòng dự phòng "R → ô 2" ở tab Chi tiết | P1, P3 |
| Q5 | Live hiện mọi hướng hay hướng người chơi chọn bằng phím | Mặc định mọi hướng (đúng quyết định "không suy hướng"); phím chọn hướng để sau | P1 |
| Q6 | Replay so "bạn chọn" với gợi ý của hướng nào | Hướng `plan.route` trong file nhãn nếu có, không thì xếp hạng chung; bong bóng ghi rõ hướng | P2 |

## P5: kiểm thử và nghiệm thu (2026-12-03)

| Kiểm | Đạt khi | Kết quả |
|---|---|---|
| `pytest` | Toàn bộ xanh; test mới cho dải, token, `ChoiceVM`, phím nhảy màn | **1393 xanh**; replay window 29 test (cache, đoán trước, vạch timeline) |
| Chụp màn `minh_11` ở replay | Ảnh lưu `img/` | `replay-ketluan`, `-chitiet`, `-toanvan`, `-timeline`, `-guess`, `-guess-hidden` (.png); đã sửa vạch vị trí timeline, Δ hướng, thanh dưới lộ lời khuyên khi đoán |
| Chụp `run_live.py --video` 16:10 | Mỗi thẻ ≤ 1 khối tín hiệu | `img/live-compact-dat01-3-2.png` (`dat_01`, 1728×1080): một chip mỗi thẻ, vừa ô |
| Tương phản | Chữ trên chip ≥ 4,5:1; chữ ≥ 18 px ở 1080p; không còn cặp đỏ–xanh lá | Đạt (test kiểm tương phản P0); dải "Sát nút" dùng xám `TEXT_2`, gần màu "chưa biết" của chấm timeline |
| Đối chiếu nhãn | Bong bóng "bạn chọn" khớp `picked` ở 15/15 màn held-out 18.6 tự quay | 15/15 (test nhãn thật, P2) |
| Không đổi số | `eval_plan_advice.py` trên dev đúng số trước khi đổi UI | Đạt: top-1 tắt 9/15 · bật 12/15; lõi chọn trong dòng chính 13/15 · kể cả phụ 14/15 |
| Nhất quán | Cùng màn, cùng dải dù đi bằng N hay phát liên tục | `minh_11` 3-2: −0,01 Sát nút ở cả hai (trước: −0,05 Lệch qua N) |

## Related

- [shared-semantics.md](shared-semantics.md) · [live-overlay.md](live-overlay.md) · [replay.md](replay.md)
- [Research](../../local_docs/research/261121-overlay-replay-ui.md) · [Plan labels](../directional-augment/plan-labels.md) · [Next steps](../../local_docs/next-steps.md)
