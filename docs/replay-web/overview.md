# Replay Web

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Kế hoạch 2026-12-10: viết lại giao diện replay thành web app chạy local, giữ replay PyQt làm
dự phòng. Overlay live **không đổi** (vẫn PyQt). Lý do: replay PyQt trông lỗi thời, màu và bố cục
rối; đổi framework vì mọi control đều phải vẽ lại, mà web làm việc này rẻ hơn.

Thiết kế đã duyệt: mockup `local_docs/ui-mockup/b-theme.html` (bố cục B, theme sáng = B, tối = C).
Mốc: đóng băng số 2026-12-21. Bản web **không đổi logic chấm**, nên không đụng số.

## Kiến trúc

```
run_replay.py --web  →  src/replay_web/server.py  (http.server, 127.0.0.1:8772)
                          ├─ service.py   ReplayService: mở video, quét, phân tích cả ván,
                          │               cache, đọc lại 1 màn (không Qt, 1 luồng làm việc)
                          ├─ serialize.py event → JSON qua viewmodel / review / detail sẵn có
                          └─ /video/<id>  phát video có HTTP Range
scripts/replay_web/index.html + app.css + app.js   (HTML/CSS/JS thuần, không build)
```

Ý chính: replay PyQt đã có "phân tích cả ván" (`worker._run_batch`) và kết quả của nó thắng kết
quả lúc phát. Bản web **chỉ dùng đường đó**: server phân tích trước mọi màn, trả về dòng sự kiện
theo thời gian (mỗi lượt reroll một mốc); trình duyệt phát `<video>` và hiện sự kiện mới nhất có
`t ≤ currentTime`. Không gửi khung hình qua mạng, không phân tích theo thời gian thực.

## Các pha

| Pha | Nội dung | File | Trạng thái (2026-12-10) |
|---|---|---|---|
| W1 | Service không Qt + JSON + cache đĩa | [service.md](service.md) | Xong |
| W2 | Server: API, video Range, icon | [server.md](server.md) | Xong |
| W3 | Giao diện theo mockup, đồng bộ video, phím | [frontend.md](frontend.md) | Xong |
| W4 | Trạng thái biên + chọn hướng + chi tiết điểm | [frontend.md](frontend.md) | Xong |
| W5 | Kiểm: đối chiếu PyQt, chống xê dịch, tương phản, ảnh | [verification.md](verification.md) | Xong, đạt |
| W6 | (Tuỳ chọn) chế độ đoán trước cho buổi bảo vệ | [verification.md](verification.md) | Xong |

Replay PyQt (`run_replay.py` không cờ) giữ làm dự phòng.

## Lệch so với kế hoạch

| Chỗ | Kế hoạch | Thực tế | Lý do |
|---|---|---|---|
| F3 đọc lại 1 màn | Chỉ phân tích màn đó | Chạy lại từ màn 0 tới màn đó, chỉ công bố màn đó | Cần lõi đã cầm của các màn trước (tua lùi = ván mới) |
| `slot` | Ô 1-2-3 | 0-based như `SlotVM.slot`; giao diện hiện `slot + 1` | Khớp VM PyQt, không đổi nghĩa |
| `hud.read_t` | Không có | Giây đọc HUD thành công gần nhất mỗi trường | Chỉ cảnh báo `?` khi số thật sự cũ |
| Schema | v1 | **v2** (`by_plan`, `guess`, `read_t`, `inputs` trong cache) | Cache v1 tự bỏ |
| Cache | Khoá theo video + patch | Thêm dấu vân `inputs` (code, config, dữ liệu, file nhãn) | Sửa nhãn / chấm điểm thì cache cũ hết giá trị |

## Quyết định (bạn chốt cả 5 theo đề xuất, 2026-12-10)

| # | Câu hỏi | Đã chốt |
|---|---|---|
| Q1 | Lưu kết quả phân tích xuống đĩa (`.cache/replay_web/`) | Có: mở lại video không phải chờ quét; F3 / "Quét lại" xoá |
| Q2 | Bỏ chế độ overlay "đầy đủ" và viền review (phím A) | Bỏ: chỉ còn gọn / tắt (phím O); so sánh nằm ở bảng (memory "replay = ván thật") |
| Q3 | Chỗ đặt nút chọn hướng (Mọi hướng / F9 / F8 / R) | Một dãy nút nhỏ trên hàng "Hợp hướng" của bảng, không đổi bố cục |
| Q4 | Chỗ đặt "Chi tiết điểm" (base / hướng / lõi / khác) | Nút "Chi tiết" ở cột nhãn bảng: bảng đổi 3 hàng giữa sang các thành phần điểm, khung giữ nguyên |
| Q5 | Giữ chế độ đoán trước (G, 1/2/3) | Có, nhưng là W6 tuỳ chọn |

## Ngoài phạm vi

Logic chấm (`rank_by_plan`, trọng số), overlay live, admin hub, đóng gói thành app desktop
(`pywebview` để sau nếu cần).

## Related

- [service.md](service.md) · [server.md](server.md) · [frontend.md](frontend.md) · [verification.md](verification.md) · [ui-audit.md](ui-audit.md)
- [UI overhaul](../ui-overhaul/overview.md) · [Replay (PyQt)](../ui-overhaul/replay.md) · [Admin hub](../admin-hub/overview.md)
