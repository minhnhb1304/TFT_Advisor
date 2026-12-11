# Evaluation

Đo phần đọc đồ và ảnh hưởng lên tư vấn lõi. Thuộc [item-reading](overview.md).

## Dữ liệu

Nhãn đồ trên tướng: **63 khung, 536 ô, 9 video dev, bạn đã kiểm hết (2026-11-18)**.

| Bộ | Nguồn | Cỡ | Ai làm |
|---|---|---|---|
| Nhãn đồ trên tướng | Khung cắt từ video **development** ở vòng chuẩn bị trước 2-1, 3-2, 4-2 (lúc ItemFit được dùng) | ~60 khung, ~300 ô đồ | Bộ đọc điền trước, **bạn sửa** trong trang review local (mẫu `scripts/review_playtest_labels.py`) |
| Nhãn mảnh trên băng ghế | Khung tìm được ở [bench-components](bench-components.md) I2.0 | ≥ 30 khung | Như trên |
| Kiểm cuối | Cùng cách lấy, trên video **held-out** | ~30 khung | Chỉ chấm một lần sau khi đóng băng ngưỡng |

Công cụ: `scripts/review_item_labels.py` (`build` chọn khung + máy điền trước, `serve` mở trang 127.0.0.1, `templates` cắt ô đã kiểm làm mẫu). Nhãn ở `data/eval/items/unit_items.json`.

**Tránh rò rỉ:** mẫu icon cắt từ chính các khung dev. Khi đo precision trên dev thì đo chéo theo video: `templates --exclude <video>` rồi chấm video đó, lặp cho từng video.

Quy tắc split giữ như cũ: chỉnh ngưỡng chỉ trên development; held-out chỉ để báo số. Bảng core 18.6 dùng được trên dev 18.2/18.3 vì đồ hợp tướng không đổi theo bản (xem [core-items](core-items.md)).

## Chỉ số

| Chỉ số | Mục tiêu | Ghi chú |
|---|---|---|
| Precision đọc đồ | ≥ 0,95 | Đọc sai tệ hơn không đọc (cùng nguyên tắc với bộ đọc thẻ) |
| Recall đọc đồ | báo số, không đặt sàn | "Chưa rõ" được phép |
| Bộ đồ cuối ván có khớp `ứng_viên(plan.route)` không: ở vòng cuối, có tướng nào cầm đủ một bộ core của ứng viên hướng đã gắn nhãn | báo số | Không cần nhãn mới: dùng nhãn `plan` có sẵn + bộ đọc đồ. Vai chính/phụ lấy từ comp TFT Academy |
| Tỷ lệ lùi: số màn chọn lõi mà đồ đã ghép không khớp comp TFT Academy nào | báo số | Đo độ phủ của mẫu chuẩn 18.6 trên ván 18.2/18.3 |
| `item_ms` p50/p95 trong `data/live_logs` | p95 < 200 ms | Đọc ngoài màn chọn lõi nên không cộng vào độ trễ khuyên |
| Ảnh hưởng lên tư vấn lõi | báo số | Chạy `scripts/eval_plan_advice.py` có/không có đồ trên 15 quyết định dev. Có thể **không đổi** nếu ít lõi tặng đồ được chào — phải báo thật. **2026-12-12:** script nay đọc đồ thật mặc định (`--no-items` để tắt); kết quả và sửa ItemFit ở [dev_log §27](../../dev_log.md) |

## Kết quả dev 2026-11-18 (`scripts/eval_core_fit.py`, chưa có mẫu cắt từ game)

| Đo | Số |
|---|---|
| Màn đọc được đồ trước khi mở màn chọn lõi | 10/15 (chưa đọc thanh đồ chưa lắp). **Cả 5 màn 2-1 không có đồ trên tướng** |
| Tỷ lệ lùi (có đồ ghép nhưng không comp nào khớp) | 1/10 (`dat_01` 3-2) |
| CoreFit đổi top-1 của hướng thật | 0/15. Chấp lõi kích hoạt 0 màn |
| Top-1 khớp lựa chọn người chơi | tắt 9/15 · bật 9/15 |

Đúng như rủi ro đã ghi: ít lõi tặng đồ được chào ở các màn dev. Chạy lại với mẫu game + ngưỡng mới (bên dưới): **số không đổi**.

Thêm thanh đồ chưa lắp ([bench-components](bench-components.md)): đọc được đồ **15/15** màn (2-1 có 1–3 mảnh), lùi 1/10. CoreFit vẫn đổi top-1 **0/15**: trong 45 lõi được chào chỉ **3** lõi cho mảnh core (SweetTreats, BirthdayReunion, DuoQueue) và cả 3 đã đứng đầu hướng sẵn.

## Precision đọc đồ trên dev (`scripts/eval_item_reading.py`, chéo theo video)

Chấm phân loại trên 536 ô đã kiểm (447 món, 44 không phải đồ, 45 đồ đặc biệt). Mẫu của video V chỉ lấy từ 8 video còn lại.

| Bộ mẫu · ngưỡng | Precision | Độ phủ |
|---|---|---|
| Chỉ icon CDragon · score ≥ 0,55 | 0,988 (318/322) | 0,711 |
| CDragon + mẫu game · score ≥ 0,55 | 0,972 (413/425) | 0,924 |
| **CDragon + mẫu game · score ≥ 0,70** (đã chốt) | **1,000 (403/403)** | **0,902** |

- 12 lỗi ở ngưỡng 0,55 đều là ô **đồ đặc biệt / không phải đồ** (icon có dấu đồng hồ, đọc thành Đai Khổng Lồ), điểm cao nhất 0,687, nên chốt 0,70. Ngưỡng chọn trên chính bộ này, nên số thật phải chờ held-out.
- Nhãn: 2 ô Trái Tim Kiên Định bị gắn nhầm thành Găng Công Lý (`minh_02@1875`, `@2235`), mình đã sửa. Đó là nguồn của 3 lỗi 0,996.
- Mẫu game: `templates` cắt 447 ô vào `data/item_templates` (45 món, 1,9 MB).

## Kiểm cuối held-out 2026-12-02 (chấm một lần, không chỉnh gì sau đó)

33 khung, 11 video held-out (3 khung/video), bạn đã kiểm hết. Nhãn ở `data/eval/items/unit_items_heldout.json`. Lệnh: `eval_item_reading.py --heldout data/eval/items/unit_items_heldout.json`. Ngưỡng giữ nguyên 0,70 / 0,08, mẫu = icon CDragon + mọi ô dev.

| Phần | Precision | Độ phủ |
|---|---|---|
| Đồ trên tướng, cả 11 video (188 món, 16 không phải đồ, 6 đồ đặc biệt) | **1,000 (132/132)** | 0,702 (132/188) |
| · 6 video 18.2/18.3 (`minh_09–10`, `dat_02–05`) | 1,000 (108/108) | 0,818 (108/132) |
| · 5 video 18.6 (`minh_11–14`, `chien_01`) | 1,000 (24/24) | 0,429 (24/56) |
| Kho đồ dự bị (bộ đọc thật, 330 ô) | **1,000 (41/41)** | 0,953 (41/43) |

- Không có ô nào bị đọc thành món sai: 0 lỗi ở cả hai phần.
- **Kho đồ:** 227/227 ô trống được nhận là trống. 60/60 ô vật đặc biệt ra "chưa rõ": 32 nam châm, 7 búa rèn, 21 vật khác. Vì vậy chúng không bị cộng nhầm vào đồ đang cầm.
- **Độ phủ 18.6 thấp:** cả 32 ô "chưa rõ" của 18.6 đều do điểm < 0,70, kể cả những món có nhiều mẫu dev (Áo Choàng Tinh Linh 13 mẫu vẫn trượt 5 ô). Nghi icon đồ trên 18.6 được vẽ khác, hoặc vị trí ô lệch như thanh HUD. Mọi video 18.6 đều là held-out, nên **không chỉnh theo số này**. Ghi vào phần hạn chế.
- `chien_01`: bạn ghi 6 ô bỏ sót, tức máy không bắt được ô. Ví dụ `chien_01@1485` thiếu Giáp Lửa, Trượng Hư Vô và Kiếm Súng Hextech. Các video khác: 0 ô bỏ sót.

## Câu hỏi cần trả lời trong chương kết quả

1. Đọc đồ trên tướng từ pixel đạt precision bao nhiêu trên client VN?
2. Bao nhiêu % màn chọn lõi mà ItemFit có dữ liệu thật (không còn trung tính)?
3. Có màn nào thứ tự khuyên đổi nhờ biết đồ không, và đổi có đúng ý người chơi không?

## Related

- [overview](overview.md) · [unit-items](unit-items.md) · [bench-components](bench-components.md) · [core-items](core-items.md)
