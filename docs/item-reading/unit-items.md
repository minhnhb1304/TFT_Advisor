# Unit Items

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Bước I1: đọc đồ trên tướng (3 icon dưới thanh máu). Thuộc [item-reading](overview.md).

## Quan sát trên video của mình (`minh_06`, 1080p, 2026-11-17)

- Icon là ô phẳng, nền tối, **khoảng 23 px**, 3 ô liền nhau ngay dưới thanh máu. Đọc rõ ở cả lúc giao tranh (khung giây 1085, vòng 4-1).
- Tướng mình có thanh máu **xanh**, tướng địch có thanh **đỏ**. Chỉ đọc thanh xanh.
- Khớp với số đo của hai repo Set 18 độc lập (TFT-Copilot, Agente-TFT): icon 23×23, bước 25–26 px, góc trên trái hàng icon lệch khoảng (−5, +11) so với góc trên trái thanh máu. Nguồn: [en-recognition](../../local_docs/research/261117-tft-item-recognition/en-recognition.md).

## Cách làm

| Bước | Nội dung | Kiểm bằng |
|---|---|---|
| I1.1 | `scripts/fetch_item_icons.py`: chép logic `fetch_augment_icons.py`, tải icon 10 mảnh + đồ ghép + ấn + đồ tạo tác của Set 18 từ CDragon vào `data/item_icons/` | Đủ icon cho mọi `apiName` trong `item_recipes.json` |
| I1.2 | `src/vision/unit_items.py` · `find_health_bars(frame)`: mặt nạ màu xanh (`G>110 & G>1.65R & G>1.5B`), lọc theo kích thước thanh (~62–70 × 2–6 px) và viền tối | Unit test trên khung cắt từ `minh_06`: đếm đúng số tướng trên bàn |
| I1.3 | Cắt hàng 3 ô theo neo thanh máu, kiểm ô trống (độ lệch chuẩn xám thấp), phân loại ô có icon | Unit test: ô trống / 1 / 2 / 3 đồ |
| I1.4 | Phân loại: **thử rẻ trước** — NCC 23×23 với icon CDragon thu nhỏ, lấy argmax, ngưỡng + khoảng cách top-1/top-2. Chỉ khi đo thấy không đủ mới chuyển sang embedding (ResNet18 cosine, không cần huấn luyện) | Bảng nhầm lẫn trên bộ nhãn ở [evaluation](evaluation.md) |
| I1.5 | `LiveSession`: đọc đồ **ở đầu mỗi vòng** (khi HUD báo đổi vòng, vào pha chuẩn bị), vì vòng nào cũng có thể nhận thêm đồ từ lõi / sự kiện. Thanh máu chồng nhau thì đọc lại vài khung sau trong cùng pha. Giữ lần đọc gần nhất cho màn chọn lõi (màn này che bàn cờ) | Test máy trạng thái; log `item_ms` trong `data/live_logs` |
| I1.6 | Điền `Champion(items=…, position=…)` vào `state.board`. Tên tướng để trống: không cần, vì carry suy theo hướng ([plan-item-fit](plan-item-fit.md) I3.2) | `state.carries` không còn rỗng trên dev |

## Trạng thái (2026-11-17)

- I1.1 xong: 65 icon trong `data/item_icons/`. I1.2–I1.4 có bản đầu: `src/vision/unit_items.py`, ~60–80 ms/khung 1080p.
- Ô neo theo **mép trái** phần xanh (mất máu thì phần xanh ngắn từ bên phải), xê dịch ±3 px; gặp ô trống đầu tiên thì dừng (đồ lắp từ trái sang).
- Thanh máu phải có khung tối trên/dưới, loại vết xanh lẻ trên sàn.
- Chỉ đọc đồ thường. Đồ ánh sáng / tạo tác ngoài phạm vi: phải ra "chưa rõ", gắn nhãn "Đồ đặc biệt".
- Bộ nhãn chỉ lấy khung **chuẩn bị**: bỏ khung có thanh máu đỏ (giao tranh / xem nhà khác). Thanh shop không dùng được vì người chơi mở shop cả lúc giao tranh.
- Ô đè lên thanh máu tướng khác (tướng đứng sát) bị bỏ.
- NCC với icon CDragon: 327/536 ô máy chắc trên 63 khung dev. Phần lớn ô còn lại máy **đoán đúng nhưng điểm 0,4–0,55** (icon trong game khác hình gốc). Icon TFT Academy / MetaTFT là cùng hình gốc (lệch 4–5/255), thử trên 482 ô không hơn (283–284 vs 284). Cách sửa: mẫu cắt từ game sau khi có nhãn.

## Quy tắc

- **Không chắc thì không đoán**: thanh máu chồng nhau, thiếu thanh, ô bị hiệu ứng đè → đánh dấu "chưa rõ", không ghi "không có đồ".
- Tên đồ dùng **apiName CDragon** (`TFT_Item_…` / `DA_…` đúng như `item_recipes.json`). Không đặt tên rút gọn mới.
- Toạ độ qua `ScreenRegions` (phân số), không hardcode pixel.

## Rủi ro

| Rủi ro | Ứng phó |
|---|---|
| Đồ ánh sáng / đồ cộng dồn có số đè lên icon (TFT-Copilot báo đọc trượt) | Giữ ngưỡng chặt; ghi thành "chưa rõ" |
| Lúc **xem bàn người khác** thanh xanh vẫn là tướng của mình nhưng vị trí khác | Không phụ thuộc vị trí: neo theo thanh máu |
| Tướng trên hàng chờ cũng có thanh máu | Đồ trên tướng hàng chờ **vẫn tính** là đồ đang cầm. Chỉ ghi thêm vị trí (bàn / hàng chờ) theo vùng `bench` |

## I1.5 trong live (2026-11-18)

`src/live/item_tracker.py`: `LiveSession.item_tracker` đọc ngoài màn chọn lõi, mỗi 5 giây một lần, bỏ khung có thanh máu đỏ, giữ lần đọc gần nhất và ghi vào `GameState` khi màn chọn lõi mở. `run_live.py` ghi `item_ms`, `items_read`, và đồ đã dùng ở mỗi `AdviceReady`. `tools/live_latency_report.py` có thêm dòng `items`.

**Găng Đạo Tặc** (`held_items`): tướng cầm Găng không lắp thêm được đồ, nên 2 món còn lại trên tướng đó là đồ ngẫu nhiên đổi mỗi vòng → chỉ tính Găng, bỏ 2 món kia. Cùng món đó trên tướng khác vẫn là đồ thật. Lọc theo tướng, không thêm lớp icon (icon giống hệt nhau). Khi gắn nhãn vẫn ghi đúng icon nhìn thấy.

## Related

- [overview](overview.md) · [bench-components](bench-components.md) · [core-items](core-items.md) · [evaluation](evaluation.md)
