# heldout-bottom-review

Duyệt tay 12 màn held-out (11 màn quy đổi) mà **bật hướng** xếp bét lõi người chơi chọn.
Nguồn: `summaries.heldout.bottom_on` của `data/eval/runs/advice_20261223T041820Z.json`.

## Chạy

```
.venv\Scripts\python scripts\review_heldout_bottom.py        # mở http://127.0.0.1:8781
.venv\Scripts\python scripts\heldout_bottom_pack.py          # (chỉ khi cần dựng lại pack.json + frames/, đọc video ~1 phút)
```

Phím: `←` / `→` chuyển màn, `1`–`5` chọn kết luận. Mọi thay đổi tự lưu vào `review.json`. Nút "Tổng kết" đếm kết luận và nguyên nhân.

## Các khối trên trang

| Khối | Ý nghĩa |
|---|---|
| Dòng vàng | Tóm tắt tự động: top (bật) hơn lõi người chơi bao nhiêu, và 1–3 khoản chênh dương lớn nhất |
| Ảnh | Khung video giữa lượt chào đầu và lượt chào cuối (bấm để phóng to); link ảnh chụp lúc gắn nhãn |
| Bối cảnh | HUD, tộc/hệ, lõi đã cầm, trang bị máy đọc (giống lần chấm), nhãn hướng, hạng cuối |
| Ba thẻ | Tên VN/EN, độ hiếm, bậc tier (bảng tier của patch dữ liệu), loại, mô tả |
| Bảng điểm | C1..C5 = điểm thô × trọng số = phần đóng góp; Chỉ bậc = C1; Tắt hướng = Σ wᵢ·Cᵢ; rồi dịch nhịp (Reroll), PlanFit w·(F−0,5), Δcombo, Δthiếu, T, CoreFit (thưởng cộng / chấp nhân 0,15), phạt lệch hướng p, Bật hướng |
| Nếu theo hướng khác | Điểm và top của từng hướng F9/F8/Reroll, các dòng overlay và nhãn trên thẻ |
| Δthiếu | Vàng cần / đang có / chi phí lên cấp, áp lực máu, fill, accum của từng thẻ |
| Lý do engine | Câu overlay (≤3 ý) và các ý còn lại, cảnh báo, câu CoreFit / lệch hướng |
| Chuỗi lượt chào | Mọi lượt kèm ô vừa đổi (ô cam); chỉ lượt cuối được chấm |

Đánh giá: kết luận (4 lựa chọn), nguyên nhân (chọn nhiều), ghi chú.

## Lưu ý khi đọc

- Mọi điểm cuối (chỉ bậc/tắt/bật) của lượt cuối đã được tính lại bằng engine đóng băng và kiểm khớp bản ghi chấm (sai số 1e-6). Lượt trước reroll chỉ để tham khảo.
- Hướng (`plan`) gắn **sau** khi xem cả ván; với `maris` do người gắn nhãn suy ra từ diễn biến.
- Chỉ một người gắn nhãn (tác giả).
- `maris_06` 3-2 và 4-2 hòa đáy với thẻ khác nên chỉ tính 0,5 mỗi màn.
- Đây là phân tích sau khi chấm: không sửa engine hay số held-out dựa trên kết quả duyệt.
- `frames/` có khung hình VOD giải (chưa xin phép): không commit.

## Kết quả duyệt (2026-12-24, người chơi Challenger)

| Kết luận | Số màn | Màn |
|---|---|---|
| Hệ thống hợp lý hơn | 4 | minh_10 2-1, dat_04 3-2, maris_01 3-2, maris_06 4-2 |
| Ngang nhau | 1 | maris_03 2-1 |
| Quyết định cá nhân, máy khó đoán | 2 | minh_11 4-2, minh_12 2-1 |
| Người chơi tốt hơn | 5 | maris_03 3-2, maris_05 2-1, maris_06 3-2, maris_07 4-2, minh_12 4-2 |

5 màn người chơi tốt hơn: 3 do CoreFit (maris_06 3-2 chưa ghép đồ → trung bình 21 comp Fast 8; maris_07 4-2 nhãn AP của tướng thích ứng Akali/Yi tắt luật chấp AD/AP; maris_05 2-1 CoreFit +0,100 với lõi thưởng ngẫu nhiên), 2 sát nút < 0,02 (maris_03 3-2, minh_12 4-2).

Phát hiện ngoài phần chấm (sửa sau chấm, xem `local_docs/next-steps.md` khối 2026-12-24 tối): CoreFit thưởng sai khi chưa ghép đồ; nhãn sát thương tướng thích ứng; lệch ItemFit/EconFit (maris_03 2-1: lõi thêm đồ thua lõi kinh tế cùng bậc chỉ vì C3). maris_03 3-2: đổi 3 mảnh → đồ tạo tác trong giao tranh 3-1, máy đọc trễ một vòng; chạy lại với đồ đúng không đổi điểm.

## Related

- [Phụ lục D](../../../local_docs/bao-cao/v2/phu-luc.md)
