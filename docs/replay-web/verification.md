# Verification

Pha W5 (và W6 tuỳ chọn) của [Replay Web](overview.md).

## W5: nghiệm thu (2026-12-10: đạt)

| Kiểm | Đạt khi | Cách | Kết quả |
|---|---|---|---|
| `pytest` | Toàn bộ xanh; test replay PyQt không đổi | `.venv\Scripts\python -m pytest -q` | **1781 xanh** |
| Không đổi số | Dev đúng số trước đó | `scripts/eval_plan_advice.py` | Top-1 tắt 9/15 · bật 12/15; dòng 13/15 |
| Đối chiếu PyQt | Cùng màn: ô gợi ý, dải, ô / lõi bạn chọn, ô kết luận, delta, điểm 3 cột giống | `scripts/compare_replay_web.py` (service thật, sự kiện phát lại vào hàm `ReplayWindow`) | **9/9 màn** (`minh_11`, `minh_14`, `dat_01`; held-out chỉ in dấu khớp) |
| Tách `batch.py` | `worker._run_batch` giữ hành vi | diff với HEAD | Cùng vòng lặp, chỉ dời code |
| Nhãn thật | "Bạn chọn" khớp `picked` 15/15 màn held-out 18.6 | `test_web_picked_matches_real_labels_on_held_out_screens` | **15/15** (không chấm gợi ý) |
| Chống xê dịch | Mọi mốc `minh_11` × 8 tổ hợp hướng / chi tiết / đoán: khối không đổi | `?audit=1`, headless Chrome | 128 trạng thái, **0 khối xê dịch** ở 1440×880 và 1920×1080 |
| Không khoảng trống | Thanh thời gian cách video ≤ 10px | cùng script | 10px ở cả 2 cỡ |
| "Lý do" | Không cắt nửa dòng | đo `.rs` trong ô | 1920×1080: 2 dòng + "…"; 1440×880: 5 dòng |
| Tương phản | Chữ ≥ 4,5:1 cả 2 theme | `test_replay_web_contrast.py` | Xanh |
| Endpoint thật | `minh_11` có cache | HTTP + headless Chrome | Xem bảng dưới |
| Ảnh | 2 theme × (3-2, ngoài màn, chi tiết…) | headless Chrome | `img/w_*.png` chụp lại |

| Endpoint | Kết quả |
|---|---|
| `/api/reread` (F3) màn 0 | Trạng thái "analyzing" ngay sau POST, xong vài giây, màn 0 có lại 5 mốc |
| `/api/rescan` | Xoá cache, quét ~60 s, phân tích, ghi cache mới |
| `/api/open` video khác (`dat_01`) | Quét + phân tích ~95 s; README, file không có, UNC, JSON hỏng → 400 |
| Range | `0-99`, `-100`, `100-` → 206 đúng `Content-Range`; quá cỡ → 416; `5-3`, `items=`, nhiều đoạn → 200 cả file |
| Tua trong trình duyệt | `currentTime = 700` → `seeked`, không lỗi; pill hiện "Đang quét x%" → "Phân tích i/3" → kết quả |
| An toàn | `..`, `%2e%2e%5c` ở static / font / icon → 404; Host lạ → 403; POST không phải JSON → 415 |

## W6 (tuỳ chọn): đoán trước

Cho buổi bảo vệ: phím G bật; tới màn chọn lõi thì video dừng, ẩn gợi ý, chip, bảng điểm (giữ HUD),
hiện "Đoán trước màn X: bấm 1 / 2 / 3"; bấm xong hiện kết quả như `build_guess` (kèm ô người chơi
thật chọn). Timeline chỉ tô dải màn đã đoán. Dùng lại `review.build_guess`, không thêm logic.

## Related

- [overview.md](overview.md) · [frontend.md](frontend.md) · [UI overhaul P5](../ui-overhaul/overview.md)
