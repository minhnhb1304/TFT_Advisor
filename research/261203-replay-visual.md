# Replay Visual Polish & Theming

Nghiên cứu 2026-12-03, mức medium: 4 agent (độ dễ đọc × EN/ZH, theme × EN/ZH) + audit uupm.
Báo cáo con ở [261203-replay-visual/](261203-replay-visual/). Bố cục và ngữ nghĩa đã chốt ở
[261121](261121-overlay-replay-ui.md); đợt này chỉ chỉn chu giao diện và thêm theme sáng/tối.

## Khuyến nghị

1. **Gọn lại khung**: bỏ dải đen thừa quanh video, gộp chấm màn vào thanh tua dưới video (một
   timeline duy nhất, luôn có con trỏ vị trí), bỏ nút mốc màn trên header (trùng `N` và timeline).
2. **Đảo lại thứ bậc**: kết luận là khối nổi nhất (16 px / 600, ≤ 2 dòng, ≤ ~55 ký tự/dòng);
   "Tiếp [N]" thành nút phụ (viền), không phải khối màu sáng nhất.
3. **Thang chữ 4 cỡ, 2 độ đậm**: 12 (nhãn) / 14 (thân) / 16 (tiêu đề) / 22 (số lớn); 400 và 600.
   Không chữ nào cần thiết dưới 12 px. Line-height ≥ 1,5 (dấu tiếng Việt, khớp thực hành ZH).
4. **Khoảng cách 4/8/12/16**; nhóm bằng khoảng cách, chỉ thẻ chọn được mới là card có nền.
   Nút/tab cao 28–32 px (≥ 24 px theo WCAG 2.5.8).
5. **Theme sáng/tối/theo hệ thống**, token ngữ nghĩa, đổi lúc chạy; **vùng video luôn tối**
   (media well), overlay trên video dùng token tối ở cả hai theme.
6. **Màu Wong giữ nguyên hue**, nhưng tách hai vai: *chip* (nền Wong + chữ đen, ≥ 4,88:1 cả hai theme)
   và *chữ* (bản đậm hơn riêng cho theme sáng). Vàng `#F0E442` chỉ làm nền chip, không làm chữ.

## Bằng chứng chính

| Chủ đề | Số | Nguồn |
|---|---|---|
| Thang chữ desktop | Body 14/20, label 12/16, subtitle 16/22 (600) | [Fluent 2](https://fluent2.microsoft.design/typography), [Carbon](https://carbondesignsystem.com/elements/typography/type-sets/), [Atlassian](https://atlassian.design/foundations/typography) |
| Thực hành ZH | 14/22, 3–5 cỡ, ≤ 2 độ đậm, chữ phụ = cùng màu alpha 65% | [Ant Design font](https://ant.design/docs/spec/font-cn) |
| Khoảng cách | 8 + 8n; nhóm theo gần–xa | [Ant proximity](https://ant.design/docs/spec/proximity-cn), [Carbon 2x grid](https://carbondesignsystem.com/elements/2x-grid/overview/) |
| Độ dài dòng | 50–75 ký tự | [Baymard](https://baymard.com/blog/line-length-readability) |
| Tiết lộ dần | ≤ 2 tầng; tooltip không mang thông tin chính | [NN/g](https://www.nngroup.com/articles/progressive-disclosure/), [NN/g tooltip](https://www.nngroup.com/articles/tooltip-guidelines/) |
| Timeline luôn thấy, có con trỏ | Phàn nàn về Game Review mới của chess.com | [chess.com forum](https://www.chess.com/forum/view/site-feedback/detailed-critique-of-new-game-review-110227953) |
| Theo hệ thống | `QStyleHints.colorScheme` + `colorSchemeChanged` (Qt ≥ 6.5; repo dùng 6.11) | [Qt docs](https://doc.qt.io/qt-6/qstylehints.html) |
| Đổi QSS lúc chạy | Render lại template rồi set một lần cấp app; widget tự vẽ đọc token lúc `paintEvent`, xử lý `PaletteChange` | [Qt style-aware widgets](https://doc.qt.io/qt-6/style-aware-widgets.html), QFluentWidgets `StyleSheetManager` |
| Tối không phải đảo màu | Nền tối ~`#141414`, nâng tầng bằng nền sáng hơn, chữ 85%/65% trắng | Ant Design dark, Radix 12-step |

## Tương phản Wong (agent EN tính)

| Màu | Trên trắng | Trên nền tối | Chữ đen trên chip | Bản chữ cho theme sáng |
|---|---|---|---|---|
| `#E69F00` cam | 2,25 | 8,11 | 8,38 | `#976800` |
| `#CC79A7` hồng | 3,06 | 5,97 | 6,17 | `#B94786` |
| `#56B4E9` xanh trời | 2,31 | 7,92 | 8,18 | `#1777AE` |
| `#F0E442` vàng | 1,32 | 13,81 | 14,28 | chỉ chip |
| `#009E73` lục | 3,42 | 5,34 | 5,52 | `#007F5D` |
| `#D55E00` đỏ son | 3,87 | 4,72 | 4,88 | `#BB5300` |

## Bất đồng

| Chủ đề | A | B | Chọn |
|---|---|---|---|
| Line-height | Tây: 14/20 (1,43) | Trung: 14/22 (1,57) | 1,5: dấu tiếng Việt cần chỗ |
| Đổi theme | Qt: set QSS một lần | QFluentWidgets: áp lại từng widget | Gom QSS rải rác vào một template, render lại cấp app khi đổi |
| Màu Wong theo theme | EN: bản chữ đậm hơn | ZH: giữ nguyên, dùng chip | Cả hai: chip giữ hue, chữ dùng bản đậm ở theme sáng |

## Chưa trả lời

- Chữ 12 px khi Windows scale 125–150% (chưa đo).
- Chữ số tabular trong Chakra Petch (`QFont.setFeature`, Qt ≥ 6.7) chưa kiểm.
- Thanh tiêu đề Windows 10 có theo theme không.

## Related

- [Audit uupm](261203-replay-visual/audit-uupm.md) · [en-readability](261203-replay-visual/en-readability.md) · [zh-readability](261203-replay-visual/zh-readability.md) · [en-theming](261203-replay-visual/en-theming.md) · [zh-theming](261203-replay-visual/zh-theming.md)
- [UI overhaul](../docs/ui-overhaul/overview.md)
