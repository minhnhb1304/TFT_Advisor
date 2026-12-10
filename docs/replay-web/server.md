# Server

Pha W2 của [Replay Web](overview.md). Server riêng, cùng kiểu admin hub (`http.server`, không thêm
thư viện), cổng **8772** (8766–8771 đã dùng). Không gộp vào hub: hub là bàn điều khiển ghi dữ liệu,
replay là công cụ xem.

## Route

| Method | Đường dẫn | Trả về |
|---|---|---|
| GET | `/` | `scripts/replay_web/index.html` (+ `app.css`, `app.js`, phông `assets/fonts`) |
| GET | `/api/videos` | Video đã biết: từ file nhãn `data/eval/playtest/*.json` + video mở gần đây |
| POST | `/api/open` `{path}` | Mở video, cấp `id`; bắt đầu quét / nạp cache |
| GET | `/api/status` | `{phase: scanning|analyzing|ready|error, done, total, message}` |
| GET | `/api/game` | JSON toàn ván (xem [service.md](service.md)), có cả màn đang dở |
| POST | `/api/reread` `{screen}` | F3: phân tích lại một màn |
| POST | `/api/rescan` | Xoá cache, quét lại |
| GET | `/video/<id>` | Video, **có HTTP Range** (206, `Accept-Ranges`, `Content-Range`, đọc theo khối 1 MB) |
| GET | `/icon/<api_name>` | `data/augment_icons/<api>.png` → `data/augment_icons_web/<api>.png` (chỉ để hiển thị, `scripts/fetch_web_icons.py`: CDragon → Data Dragon → MetaTFT CDN (tô lại màu theo bậc) → cắt từ khung nhãn; nguồn từng lõi ở `sources.json`) → ảnh cắt từ thẻ lúc phân tích (RAM) |
| GET | `/api/regions` | Toạ độ ô thẻ `augment_select` (tỉ lệ 0..1) để đặt chip trên video |

Tiến độ: trình duyệt hỏi `/api/status` mỗi 500 ms khi đang quét / phân tích (giống `jobs.py` của
hub), không dùng SSE.

## An toàn

| Điểm | Cách làm |
|---|---|
| Chỉ nghe `127.0.0.1` | Như hub |
| Video nằm ngoài repo (`D:\tft_records\…`) | `/video/<id>` chỉ phát file đã mở qua `/api/open`; không nhận đường dẫn trên URL |
| `/api/open` | Chỉ nhận file có đuôi video, tồn tại; không liệt kê thư mục tuỳ ý; từ chối UNC (`\\host\…`) |
| CSRF / DNS rebinding | `Host` phải là `127.0.0.1` / `localhost` (khác → 403); POST phải `application/json` (khác → 415); body ≤ 64 KB |
| Range | Sai cú pháp, đơn vị lạ, nhiều đoạn → bỏ qua, trả cả file (RFC 9110); `bytes=a-` với a ≥ cỡ file, `bytes=-0` → 416 |
| Ghi | Chỉ ghi `.cache/replay_web/`; không ghi nhãn, không ghi `data/` |

## Lệnh

```
.venv\Scripts\python run_replay.py --web [--video PATH] [--port 8772] [--no-browser]
```

Giữ nguyên `run_replay.py` không cờ `--web` = replay PyQt (dự phòng). Cờ `--card-reader`,
`--analysis-fps`, `--patch` dùng chung cho cả hai.

## Test

| Test | Kiểm |
|---|---|
| `test_replay_web_server.py` | Route trả đúng mã / kiểu; Range 206 đúng byte đầu–cuối; id lạ → 404; đường dẫn lạ ở `/api/open` → 400 |
| Dùng service giả | Không chạy OCR trong test server |

## Related

- [overview.md](overview.md) · [service.md](service.md) · [frontend.md](frontend.md)
- [Admin hub](../admin-hub/overview.md)
