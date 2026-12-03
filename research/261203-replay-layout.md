# Replay Layout: Controls, Buttons, Panel

Nghiên cứu 2026-12-03, mức medium: 6 agent (3 chủ đề × EN/ZH) + đối chiếu checklist uupm.
Báo cáo con ở [261203-replay-layout/](261203-replay-layout/). Màu và theme đã xử lý ở
[261203-replay-visual](261203-replay-visual.md); đợt này chỉ bàn vị trí và thứ bậc element.

## Khuyến nghị

1. **Thanh phát 2 hàng**: hàng trên là timeline full-width (chấm màn theo màu dải, playhead, hover
   hiện tên màn, click để seek). Hàng dưới là `[⏮ màn trước] [-5s] [▶ Phát] [+5s] [màn sau ⏭]`,
   rồi thời gian (số cố định độ rộng), và tốc độ ở cực phải. EN và ZH khớp nhau.
2. **Phát là icon** ▶/⏸, filled, 36–40 px. Các nút khác 32 px. Frame-step chỉ dùng phím `,` `.`.
3. **Header gọn**: tên app bên trái. Bên phải chỉ còn nút theme (icon, tooltip "Theme [T]") và
   một nút "…" chứa Mở video khác / Quét lại / Đọc lại thẻ (F3 căn phải trong menu).
4. **Một nút chính mỗi vùng**: panel phải dùng "Tiếp [N]" làm nút filled, "Giải thích" là nút phụ.
   Phím tắt chuyển vào tooltip, menu và bảng `?`. Chỉ "Tiếp" giữ một chip phím nhỏ.
5. **Panel phải bỏ thẻ lớn trùng lặp**: lõi gợi ý hiện cả ở thẻ lớn lẫn ở hàng ô 3, nên gộp lại.
   Thứ tự mới:
   - kết luận (ghim trên cùng) → Giải thích / Tiếp
   - 3 hàng ô (chip "Bạn chọn" / "Gợi ý"). Hàng gợi ý mở rộng, chứa lý do 2 dòng và "+0,04 so với kế".
   - Theo hướng đi
   - "Chi tiết điểm" thu gọn được, nằm ngay trong trang.
6. **Tab còn 2**: "Màn này" | "Toàn ván". Tab mặc định tự đứng được (NN/g: critical content
   ở tab mặc định). Khoảng trống ~180 px tự hết khi Chi tiết điểm gộp vào trang.
7. **Khoảng cách**: 8 px trong nhóm, 16 px giữa các nhóm. Tách nhóm bằng khoảng trống, không kẻ vạch.

## Bằng chứng chính

| Chủ đề | Điểm | Nguồn |
|---|---|---|
| Timeline trên, nút dưới | Fluent media playback; xgplayer (ByteDance) | [MS Learn](https://learn.microsoft.com/en-us/windows/apps/design/controls/media-playback), [zh-playback](261203-replay-layout/zh-playback.md) |
| Tách cặp chương và cặp ±N s | ModernX (mpv) có cả prev/next chapter và ±5 s | [ModernX](https://github.com/cyl0/ModernX), [mpv osc](https://github.com/mpv-player/mpv/blob/master/DOCS/man/osc.rst) |
| Play ở giữa nhóm transport | Kinovea: start, frame-back, PLAY, frame-fwd, end | [Kinovea](https://kinovea.readthedocs.io/en/latest/observation/playback_ui.html) |
| Vùng bấm | WCAG 2.5.8 ≥ 24 px; hình nhỏ hơn vùng bấm vẫn được | [W3C](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) |
| 1 primary mỗi vùng | Fluent 2, Carbon, Apple HIG, Ant Design | [Fluent](https://fluent2.microsoft.design/components/web/react/core/button/usage), [Carbon](https://carbondesignsystem.com/components/button/usage/), [Ant](https://ant.design/docs/spec/buttons-cn) |
| Ít dùng → overflow | Apple toolbars, VS Code editor actions; ZH: ≤ 5 nút, dư vào 更多 | [VS Code](https://code.visualstudio.com/api/ux-guidelines/editor-actions.md), [woshipm](https://www.woshipm.com/pd/5430015.html) |
| Phím tắt trong tooltip/menu | Win32 keyboard guide, NN/g accelerators | [MS](https://learn.microsoft.com/en-us/windows/win32/uxguide/inter-keyboard), [NN/g](https://www.nngroup.com/articles/ui-accelerators/) |
| Kết luận trên cùng, nút cạnh kết luận | chess.com coach bubble có nút Retry/Best | [en-panel](261203-replay-layout/en-panel.md) |
| Lựa chọn của bạn và nước tốt nhất cạnh nhau | Phàn nàn trên forum chess.com | [en-panel](261203-replay-layout/en-panel.md) |
| N / Shift+N nhảy lỗi | KaTrain (AI phục bàn cờ vây) | [zh-panel](261203-replay-layout/zh-panel.md) |
| Ít tab, nội dung chính ở tab mặc định | NN/g tabs | [en-panel](261203-replay-layout/en-panel.md) |

## Bất đồng

| Chủ đề | A | B | Chọn |
|---|---|---|---|
| Vị trí "Tiếp" | EN: footer dính đáy panel | ZH, chess.com: ngay dưới kết luận | Dưới kết luận, gần thông tin nó đi tiếp |
| Tab | EN: ≤ 2 tab | ZH: có thể bỏ hẳn | 2 tab: Toàn ván là view khác hẳn |
| 2 nút filled (Phát, Tiếp) | Đếm theo màn hình: 2 primary | Đếm theo vùng: mỗi vùng 1 | Giữ cả hai: hai vùng tách, Phát là icon |
| ⏮/⏭ dưới video và "Tiếp" ở panel | Trùng chức năng | Mỗi nút cạnh nội dung của nó | Giữ cả hai. Nếu ảnh thử thấy rối thì bỏ ⏮/⏭ |

## Chưa trả lời

- Số px phần lớn là suy luận từ WCAG và thực hành chung. Không lấy được CSS thật của Bilibili/YouTube.
- Bố cục phục bàn của MetaTFT, Mobalytics, HSReplay, 野狐, 王者营地 chưa xem được (lỗi 403/429, chỉ có danh sách tính năng).
- Scale 125–150% của Windows chưa đo. Ảnh chụp uupm chạy ở 150% vẫn đọc tốt.

## Related

- [en-playback](261203-replay-layout/en-playback.md) · [zh-playback](261203-replay-layout/zh-playback.md) · [en-buttons](261203-replay-layout/en-buttons.md) · [zh-buttons](261203-replay-layout/zh-buttons.md) · [en-panel](261203-replay-layout/en-panel.md) · [zh-panel](261203-replay-layout/zh-panel.md)
- [Visual polish research](261203-replay-visual.md) · [UI overhaul](../docs/ui-overhaul/overview.md)
