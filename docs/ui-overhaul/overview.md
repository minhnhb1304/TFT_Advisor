# UI Overhaul

Kế hoạch 2026-12-03, áp [research/261121-overlay-replay-ui.md](../../research/261121-overlay-replay-ui.md)
vào code. **Đang làm** trên nhánh `feat/ui-overhaul`. Mốc cứng: tuần 12 (từ **2026-12-21**) đóng băng số; ngưỡng dải chỉnh trên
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

## P5: kiểm thử và nghiệm thu

| Kiểm | Đạt khi |
|---|---|
| `pytest` | Toàn bộ xanh; test mới cho dải, token, `ChoiceVM`, phím nhảy màn |
| Chụp màn `minh_11` (5 màn) ở replay và `run_live.py --video` | Ảnh lưu `docs/ui-overhaul/img/`; mỗi thẻ ≤ 1 khối tín hiệu ở live |
| Tương phản | Chữ trên chip ≥ 4,5:1; chữ ≥ 18 px ở 1080p; không còn cặp đỏ–xanh lá |
| Đối chiếu nhãn | Bong bóng "bạn chọn" khớp `picked` ở 15/15 màn held-out 18.6 tự quay |
| Không đổi số | `scripts/eval_plan_advice.py` trên dev cho ra đúng số trước khi đổi UI |

## Related

- [shared-semantics.md](shared-semantics.md) · [live-overlay.md](live-overlay.md) · [replay.md](replay.md)
- [Research](../../research/261121-overlay-replay-ui.md) · [Plan labels](../directional-augment/plan-labels.md) · [Next steps](../next-steps.md)
