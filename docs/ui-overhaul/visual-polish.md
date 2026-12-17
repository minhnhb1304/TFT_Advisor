# Visual Polish

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Pha P6 của [UI overhaul](overview.md), 2026-12-03, **xong** 2026-12-03 (chưa commit). Áp [research 261203](../../local_docs/research/261203-replay-visual.md)
và [audit uupm](../../local_docs/research/261203-replay-visual/audit-uupm.md) cho cửa sổ replay. Không đổi
logic, dải, số; overlay live giữ nguyên (chỉ dùng token tối như hiện nay).

## V1 Token và theme

| Việc | Chi tiết | Trạng thái |
|---|---|---|
| Token theo chế độ | `theme.TOKENS = {"dark", "light"}`; widget đọc `theme.C.<TÊN>` lúc vẽ / lúc dựng. Biến module cũ (`theme.ACCENT`, `TEXT`, `BAND_COLORS`...) giữ nguyên là bảng **tối** để overlay video và live không đổi | xong |
| Màu Wong | Chip = nền Wong + chữ đen (≥ 6,86:1) ở cả hai theme; chữ / chấm dùng `theme.ink()` / `band_ink()`: tối = Wong (cam đỏ `#E8681A` thay `#D55E00` vì 4,46:1), sáng = `#976800 #B94786 #1777AE #007F5D #BB5300`; vàng `$` chỉ chip | xong |
| Media well | `MEDIA_BG` + overlay trên video cố định tối | xong |
| `ThemeManager` | `src/replay/theming.py`: `mode` system/light/dark, `changed(effective)`, `set_mode`, `cycle`; `QStyleHints.setColorScheme` (Qt ≥ 6.8) ép sáng/tối, `colorSchemeChanged` đọc lại sau một nhịp `QTimer(0)` vì tín hiệu bắn trước khi palette cập nhật; Fusion + `QPalette` khớp token | xong |
| QSS | Một `string.Template` (`theme.QSS_TEMPLATE`, `theme.qss(mode)`), vai trò qua property `role` / `objectName`; màu theo dữ liệu (dải, bậc, hướng) vẫn inline và áp lại bằng `restyle()` khi `changed` | xong |
| Widget tự vẽ | `Timeline`, `ScoreBar`, `VideoView` đọc token lúc `paintEvent`; không còn `QColor` tính lúc import | xong |
| Chọn theme | Nút header (icon vẽ tay + chữ Tự động / Sáng / Tối), phím `T`, trong `?`; lưu `QSettings` ini ở `.cache/ui_prefs.ini` (repo chưa có chỗ lưu tuỳ chọn UI; `config/settings.yaml` là cấu hình nghiệp vụ). CLI: `--theme system|light|dark`, `--palette` chỉ đổi bảng màu của theme tối | xong |

## V2 Bố cục và chữ

| # | Việc (audit) | Kết quả | Trạng thái |
|---|---|---|---|
| L1 (A1) | Video vừa tỉ lệ khung | `VideoView` có `heightForWidth`; `_fit_left_column` giới hạn bề rộng cột trái theo chiều cao còn lại, phần thừa sang cột phải | xong |
| L2 (A2) | Gộp timeline vào thanh tua | Một `Timeline` duy nhất trong thanh điều khiển dưới video: vạch đã xem, chấm dải (rỗng = chưa biết), con trỏ, kéo = tua, bấm chấm = nhảy màn | xong |
| L3 (A7) | Bỏ nút mốc ở header | Header: Mở / Quét / Đọc lại / Theme | xong |
| L4 (A3) | Bong bóng kết luận | 16 px / 600, nền theo dải, ≤ 2 dòng, `ô` + NBSP + số; "Tiếp [N]" là nút viền, "Phát" là nút chính duy nhất | xong |
| L5 (A6) | Thang chữ | `theme.TYPE` 12/14/16/22, đậm 400/600; nhãn phụ `TEXT_2`; `TEXT_MUTED` nâng lên ≥ 4,5:1; line-height ~1,5 cho khối nhiều dòng (rich text 116% của dòng tự nhiên) | xong |
| L6 (A4) | Tab theo nội dung | `FitStack` + danh sách "Toàn ván" cao theo số dòng, ẩn khi rỗng | xong |
| L7 (A5) | Lý do dạng gạch đầu dòng | `bullets()`: tối đa 4 ý, xuống dòng ở 72 ký tự | xong |
| L8 (A8) | Tab pill | `PillTabs`, nút cao 32 px, mục chọn nền + viền accent | xong |
| L9 | Khoảng cách 4/8/12/16 | Margin / spacing đổi theo bậc; nút / tab / combo 32 px | xong |

## Kiểm

| Kiểm | Kết quả |
|---|---|
| Tương phản (`tests/test_replay_theme.py`) | Chữ nhỏ nhất: tối 5,05:1, sáng 4,83:1 (≥ 4,5). Viền điều khiển / chấm / vạch nhỏ nhất: tối 3,12:1, sáng 3,47:1 (≥ 3). Viền trang trí `BORDER` không tính |
| Đổi theme | `set_mode` đổi QSS, palette, tín hiệu; pixel test `Timeline` / `ScoreBar` ở cả hai theme; phím `T`; lưu / đọc lại |
| `pytest` | 1422 xanh (1393 cũ + 29 mới) |
| Ảnh | `img/replay-{light,dark}-{ketluan,chitiet,toanvan}.png` (`minh_11` 3-2, 1440×860); `replay-ketluan/chitiet/toanvan/timeline/guess/guess-hidden.png` chụp lại bằng giao diện mới (tối) |

## Ghi chú

- Sửa kèm vì làm `pytest` sập (access violation) khi gom nhiều cửa sổ: tín hiệu `ScanWorker.progress` nối bằng lambda giữ `self`
  nay là phương thức `_on_scan_progress`; `SlotRow.reasons` (ElidedLabel ẩn) chỉ nhận chữ thường, không nhận HTML.
- Chưa đo: Windows scale 125–150%, thanh tiêu đề Windows 10 theo theme (Qt 6.11 đặt qua `setColorScheme`, chưa thử trên máy thật).

## Related

- [Overview](overview.md) · [replay.md](replay.md) · [shared-semantics.md](shared-semantics.md)
