# Blitz Overlay: Cách Làm Và Cách Tái Tạo

Nghiên cứu 2026-10-07, mức medium. **Chỉ chạy được đợt tiếng Anh (3 agent)**: hạn mức tìm kiếm
web của phiên (200 lượt) hết giữa chừng, nên đợt tiếng Trung không chạy và vài câu hỏi phụ chưa
được tìm. `blitz.gg` và `support.blitz.gg` chặn công cụ đọc web (403); không có phát biểu chính
thức nào của Blitz được đọc.

## Kết luận

| Câu hỏi | Trả lời | Mức chắc |
|---|---|---|
| Blitz dựng bằng gì | App **Electron** độc lập, giao diện React; không chạy trên Overwolf | Cao cho 2019–2021; bản hiện tại chưa kiểm |
| Vẽ lên game thế nào | **Inject**: fork `electron-overlay` (addon của `goverlay`), hook DirectX rồi vẽ khung Electron dựng ngoài màn hình vào trong game | Cao về lịch sử; chưa rõ với TFT hiện nay |
| Vì sao đẹp | Giao diện web. Lớp inject chỉ đưa hình vào game | Suy luận từ thiết kế `goverlay` |
| Mình làm theo được không | Phần **giao diện**: được. Phần **inject**: không nên (Vanguard, lệnh chặn 06-10) | — |
| Blitz hiện gì ở màn chọn lõi | Chỉ **một huy hiệu "S Tier"** đặt ngay trong thẻ lõi. Không số, không "nên chọn", không lý do | Đã xem ảnh |

Điểm cuối đáng chú ý nhất: overlay lõi của Blitz hiện nay **ít thông tin hơn** panel của mình.
Cái "đẹp" của Blitz ở màn này là sự tiết chế và việc đặt thông tin ngay trên thẻ, không phải một
panel giàu chi tiết.

## Cơ chế

| Bằng chứng | Nguồn |
|---|---|
| Tổ chức GitHub của Blitz fork loạt công cụ Electron và `electron-overlay` (C++ addon, commit 2019-08 → 2020-08) | [theblitzapp/electron-overlay](https://github.com/theblitzapp/electron-overlay/commits/master) |
| `goverlay`: "DirectX hook, draw in game", "electron offscreen window overlay in game" | [hiitiger/goverlay](https://github.com/hiitiger/goverlay) |
| Tin tuyển "Reverse Engineer": "process injection, packet interception and memory scanning" | [paylocity 639547](https://recruiting.paylocity.com/Recruiting/Jobs/Details/639547) |
| NetEase cấm Blitz ở Marvel Rivals vì "injects itself into our game process" (2025-02) | [shacknews](https://www.shacknews.com/article/143188/marvel-rivals-blitz-plugin-ban) |
| Dữ liệu LoL/TFT: fork `lcu-connector`, thư viện Riot API `Riven` | [theblitzapp](https://github.com/theblitzapp) |

Chưa biết: Blitz còn inject vào tiến trình TFT (Vanguard) không; overlay TFT có sống qua client
Unreal và lệnh chặn bộ nhớ 2026-10-06 không. Chi tiết: [en-mechanism.md](261007-blitz-overlay/en-mechanism.md).

## Giao diện TFT của Blitz

Bốn overlay đang liệt kê: Comps, Leveling Info, Matchup Tracking, Augment Info. Bốn cái khác
(Benchmarking, Champion Info, Item Combinations, Stream Info) đã bị gỡ khỏi trang sau 03-2026.

Lịch sử overlay lõi: bảng số (Pick Rate / Avg Place / Top 4) tới 2024 → biến mất sau khi Riot bỏ
dữ liệu lõi (Set 13) → trở lại cuối 2025 dưới dạng "tier information", ảnh mới 03-2026.

Mẫu thiết kế lặp lại qua 8 ảnh đã lưu ở [img/](261007-blitz-overlay/img/):

| Mẫu | Mô tả |
|---|---|
| Neo vào thứ nó giải thích | Mỗi widget nằm sát phần tử game liên quan (nút mua XP, chân dung đối thủ, thẻ lõi), không gom về một panel |
| Hai kiểu bề mặt | Panel lớn: tối, gần đặc. Widget nhỏ: kính mờ (blur nền), viền sáng mảnh, bo góc |
| Vai trò màu | Xanh ngọc = số của mình, xám = số so sánh, vàng = bậc và tiêu đề |
| Chữ | Nhãn nhỏ viết hoa, giãn chữ, màu nhạt; giá trị in đậm |
| Bậc | Huy hiệu khiên nhỏ có chữ cái (vàng, đáy nhọn), dùng từ 2024 tới nay |
| Điều khiển | Bánh răng + mũi tên thu gọn ở đầu widget |

Chưa có nguồn: phím tắt, hover/thu gọn, chuyển động, kích thước thật ở 1920×1080 (ảnh đều là
ảnh quảng cáo đã cắt), ba thẻ trông thế nào cùng lúc. Chi tiết: [en-ui.md](261007-blitz-overlay/en-ui.md).

## Tái tạo không inject

| Hạng | Cách | Điểm mạnh | Điểm yếu |
|---|---|---|---|
| 1 | QtWebEngine trong cửa sổ PyQt6 hiện có | Cùng tiến trình Python, không IPC; thiết kế hai cửa sổ sẵn có khỏi cần hover-forwarding | +132 MB; có báo cáo cũ về nền đen trong cửa sổ trong suốt; chưa thấy overlay game nào dùng |
| 2 | Electron + Python qua WebSocket `127.0.0.1` | Được dùng thật (CrossOver, Awakened PoE Trade); click-through có forward chuột | Thêm runtime, hai đường đóng gói; lỗi nền đen còn mở trên một số máy ([#40515](https://github.com/electron/electron/issues/40515)) |
| 3 | Tauri v2 | Bộ cài ~6 MB | Click-through có lỗi không sửa; cần Rust |
| loại | pywebview | — | Tài liệu ghi `transparent` không hỗ trợ trên Windows |

Không cách nào vẽ được trên exclusive fullscreen; mọi dự án đều yêu cầu borderless. Không tìm
thấy báo cáo nào về Vanguard hay client TFT Unreal với các cửa sổ này.
Chi tiết: [en-stack.md](261007-blitz-overlay/en-stack.md).

## Đề xuất

1. Thử nhanh hạng 1: đặt một `QWebEngineView` nền trong suốt vào cửa sổ click-through của
   `src/overlay/overlay_window.py`, chạy trên một ván borderless thật. Nền đen hoặc Vanguard báo
   lỗi thì chuyển Electron.
2. Thiết kế theo mẫu Blitz: huy hiệu bậc **neo ngay trên từng thẻ lõi** + một widget kính mờ nhỏ
   cho dòng CHỌN/ĐỔI và lý do, thay cho một panel danh sách đứng riêng.
3. Cần một ảnh chụp thật màn chọn lõi có Blitz bật (1920×1080) để lấy đúng kích thước và vị trí.

## Related

- [261007-overwolf-overlay.md](261007-overwolf-overlay.md) — vì sao không dùng Overwolf; chính sách Riot
- [260918-gamer-ui-palette/](260918-gamer-ui-palette/) — bảng màu, token đo từ blitz.gg
- [vanguard/detection-surface.md](vanguard/detection-surface.md)
