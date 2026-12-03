# Audit UUPM: Replay Window

Audit 2026-12-03 trên ảnh `docs/ui-overhaul/img/replay-{ketluan,chitiet,toanvan}.png` (1440×860,
`minh_11` 3-2) theo checklist ui-ux-pro-max (§1 accessibility, §5 layout, §6 typography/color).

## Phát hiện

| # | Vấn đề | Luật | Mức |
|---|---|---|---|
| A1 | Vùng video có hai dải đen trống ~50 px trên/dưới (khung 16:9 nằm trong ô cao hơn), phí chỗ dọc | `whitespace-balance`, `content-priority` | Cao |
| A2 | Hai thanh thời gian: timeline chấm màn (cột phải) tách khỏi thanh tua (dưới cùng); chấm màn xa video | `consistency`, gộp điều khiển cùng chức năng | Cao |
| A3 | Phân cấp ngược: nút "Tiếp [N]" là khối sáng nhất, còn bong bóng kết luận (thông tin chính) chữ nhỏ, nền tối | `primary-action`, `visual-hierarchy` | Cao |
| A4 | Tab Chi tiết / Toàn ván để trống ~50% chiều cao cột phải; ô danh sách lệch cao cố định dù chỉ 1 dòng | `whitespace-balance`, `content-jumping` | Trung bình |
| A5 | Dòng lý do dưới video dài ~140 ký tự/dòng, nhiều câu nối bằng "·" | `line-length` (60–75) | Trung bình |
| A6 | Nhãn phụ 11–12 px (`gốc`, `Δ hướng`, `VÒNG`, `LÕI ĐÃ CẦM`) mờ `TEXT_MUTED` (0,42 alpha) → tương phản có thể < 4,5:1 | `color-contrast`, `font-scale` | Trung bình |
| A7 | Nút mốc màn trên header trùng chức năng với chấm timeline và phím N | `overloaded nav` | Thấp |
| A8 | Tab dạng gạch chân mảnh, trạng thái chọn khó thấy | `nav-state-active` | Thấp |
| A9 | Theme: `theme.py` chỉ có palette tối; chữ là chuỗi `rgba(255,…)` cố định; ~60 `setStyleSheet` rải trong `widgets.py`, nhiều `QColor` đọc lúc import → không đổi theme lúc chạy được | `token-driven theming`, `dark-mode-pairing` | Cao (cho yêu cầu sáng/tối) |
| A10 | Wong vàng `#F0E442` (token `$`) và xanh trời sẽ không đọc được trên nền sáng nếu dùng làm màu chữ | `color-accessible-pairs` | Cao (theme sáng) |

## Giữ nguyên (đang tốt)

- Màu luôn kèm dấu + chữ (✓ ≈ ! !!), token hướng có chữ.
- Số dùng font Chakra Petch, căn theo cột ở tab Chi tiết.
- Bố cục video trái / phân tích phải đúng research 261121.

## Related

- [Research 261121](../261121-overlay-replay-ui.md) · [UI overhaul](../../docs/ui-overhaul/overview.md)
