# Layout Rework

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Pha P7 của [UI overhaul](overview.md), xong 2026-12-03. Áp [research 261203-replay-layout](../../local_docs/research/261203-replay-layout.md)
cho cửa sổ replay, kèm chốt bảng màu sau đợt thử uupm. Không đổi logic, dải hay số.

## Bảng màu

| Việc | Chi tiết |
|---|---|
| Theme sáng mặc định | `uupm-analytics` (nền `#F8FAFC`, chữ navy `#1E3A8A`, nhấn `#1E40AF`), giữ các chỉnh tương phản đã có. Bản sáng cũ (nhấn xanh ngọc) bỏ; chỉ còn một bảng sáng nên bỏ cờ `--light-palette` |
| Theme tối | Theo ý người dùng (đổi so với kế hoạch đầu): `uupm-devtool` (nền slate `#0F172A`, nhấn xanh lá `#22C55E`) là mặc định của cửa sổ replay; `arena` và `uupm-gaming` giữ làm tùy chọn `--palette`. Biến mặc định của module `theme` (overlay live) vẫn là `arena` |
| Đánh đổi đã biết | Nhấn xanh lá gần màu dải "Khớp" `#009E73`. Dải vẫn đi kèm dấu (✓ ≈ ! !!) và chữ nên nghĩa không chỉ nằm ở màu. Đã xử lý ở thanh tua: phần đã xem dùng token `PROGRESS` xám slate (tối `#94A3B8`, sáng `#64748B`), không dùng nhấn; chấm có viền 2 px màu `SURFACE_1`. Màu chấm và màu phần đã xem không thể cùng đạt 3:1 (chấm trải từ tối tới sáng), nên tách bằng viền: test kiểm viền ≥ 3:1 với phần đã xem và chấm ≥ 3:1 với viền |
| Wong | Màu hướng và dải giữ nguyên |

## Bố cục

| # | Việc | Kết quả |
|---|---|---|
| K1 | Thanh phát 2 hàng: timeline full-width trên; `[⏮][-5s][▶][+5s][⏭]` + giờ + tốc độ cực phải dưới | xong. Chấm vùng bấm 18 px; rê chuột hiện "Màn 3-2 · dải" (`Timeline.tip_at`) |
| K2 | ▶/⏸ icon đặc 38 px, nút khác 32 px; ⏮/⏭ = Shift+N / N; `,` `.` lùi/tiến một khung khi dừng | xong. Icon vẽ tay (`glyph_icon`): Segoe UI thiếu glyph ⏮ ⏭ ⋯ |
| K3 | Header: tên app trái; phải là nút theme (icon, tooltip "Theme [T]") và "⋯" | xong. Menu: Mở video khác / Quét lại video / Đọc lại thẻ (F3 căn phải, `QAction`); F3 vẫn chạy khi menu đóng |
| K4 | Panel phải: kết luận ghim trên cùng, `[Giải thích]` phụ, `[Tiếp N]` filled có chip phím | xong (`KeyButton`). "Giải thích" mở Chi tiết điểm và cuộn tới đó |
| K5 | Hai tab "Màn này" / "Toàn ván" | xong |
| K9 | Chi tiết điểm mở vừa khung 1440x860, không cuộn | xong. Mở thì gấp khối "Theo hướng đi" (`PlanPanel.set_folded`, đóng lại thì hiện lại); mỗi thẻ một dòng `gốc + Δ hướng = tổng` |
| K6 | Bỏ thẻ lớn; hàng gợi ý mở rộng; Theo hướng đi; Chi tiết điểm thu gọn | xong. Thẻ lớn (`VerdictBar`) xoá; hàng gợi ý có lý do 2 dòng và "+0,04 so với kế" (CHỌN) hoặc "ĐỔI · lợi kỳ vọng +0,01" (`suggestion_extra`) |
| K7 | Phím tắt chỉ ở tooltip, menu, bảng `?` | xong. Bảng `?` thêm `,` `.`; chỉ "Tiếp" giữ chip `N` |
| K8 | 8 px trong nhóm, 16 px giữa nhóm, không vạch kẻ | xong. Cột trái: video và thanh phát 8 px, dải trạng thái cách 16 px; cột phải: 16 px giữa các nhóm trong tab |

## Kiểm

| Kiểm | Đạt khi | Kết quả |
|---|---|---|
| `pytest` | Toàn bộ xanh; tương phản phủ `uupm-analytics` (sáng) và `uupm-devtool`, `arena`, `uupm-gaming` (tối) | 1440 test xanh |
| Test mới | Menu "⋯" 3 hành động + F3; ⏮/⏭ nhảy màn; `,` `.` bước khung; Chi tiết điểm thu/mở; 2 tab; chỉ hàng gợi ý mở rộng; tip timeline | `tests/test_replay_window.py`, `tests/test_replay_theme.py` |
| Ảnh | `replay-{light,dark}-{manhnay,toanvan}.png` + `replay-light-chitiet-open.png` trên `minh_11` 3-2, video tua vào giữa cửa sổ màn (11:06, thấy 3 thẻ lõi) + `replay-dark-chitiet-open.png` | `img/` (ảnh `toanvan` cùng tên đã ghi đè bản P6) |

## Related

- [Overview](overview.md) · [visual-polish.md](visual-polish.md) · [replay.md](replay.md)
