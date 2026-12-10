# UI Audit

Kiểm giao diện [Replay Web](overview.md) bằng skill `ui-ux-pro-max` (2026-12-10): Quick Reference
ưu tiên 1→10 + checklist trước khi giao, tìm thêm bằng CLI (`--domain ux`: focus, target size,
reduced motion, loading, contrast, live region; `--domain icons`: nhãn nút icon).

Phạm vi: app desktop (cửa sổ 1440×880 và 1920×1080). **Bỏ** luật chỉ dành cho mobile: safe area,
haptic, 44pt/48dp, 375px, bottom nav, Dynamic Type. Bố cục đã duyệt **không đổi**; chỉ sửa token,
trạng thái, ngữ nghĩa, chi tiết.

Bằng chứng: headless Chrome (puppeteer) 2 theme × trong màn / ngoài màn / Chi tiết / đoán trước /
phím tắt / Mở video / menu / đang phân tích; đo thứ tự Tab, cỡ mục tiêu, cỡ chữ, màu tính ra.

## Kết quả

Tổng 20 mục: Critical 0 · High 2 · Medium 9 · Low 8 · Đạt 1.

| ID | Luật (uupm) | Mức | Chỗ | Bằng chứng | Quyết định | Trạng thái |
|---|---|---|---|---|---|---|
| U1 | `color-contrast` | High | Bảng khi ngoài màn (`.cmp.dim`) | `opacity:.55` kéo chữ `--t3` còn ~2,1:1, `--t2` ~3:1 | Bỏ opacity, dùng `filter:grayscale(1)`; tín hiệu "ngoài màn" đã có ở video mờ + dòng trên | Đã sửa |
| U2 | `keyboard-nav` | High | Phím toàn cục (`app.js`) | Tab tới "Mở video" rồi Space → phát video thay vì mở hộp thoại; bấm chuột vào nút rồi Space → bấm lại nút đó | Nút focus bằng Tab: Space/Enter bấm nút; focus do chuột: bỏ focus, Space phát/dừng | Đã sửa |
| U3 | `keyboard-nav`, `escape-routes` | Medium | Menu "…" | Không `aria-expanded`, Esc không đóng, không đưa focus vào menu, không mũi tên | `aria-expanded`, focus mục đầu, ↑↓ Home End, Esc/Tab đóng và trả focus | Đã sửa |
| U4 | `web-target-size` | Medium | Chấm màn trên timeline | 12×12px, chồng lên vùng tua | Vùng bấm 28px bằng `::before`, hình giữ 12px | Đã sửa |
| U5 | `color-accessible-pairs` (non-text 3:1) | Medium | Thanh thời gian | Rail `--line` 1,16:1 (sáng), 1,34:1 (tối) | Token `--rail` (#868e9a / #616c86) ≥ 3:1; test mới | Đã sửa |
| U6 | `heading-hierarchy` | Medium | Toàn trang | h5 → h2 → h6, không có h1 | h1 tên app, h2 cột màn + kết luận, h3 "Lõi đã có" / "Lời khuyên" | Đã sửa |
| U7 | `voiceover-sr`, `data-table` | Medium | Bảng so sánh | Lưới `div`, trình đọc không biết ô thuộc cột nào | `role=table/row/columnheader/rowheader/cell`; hàng bọc `display:contents` | Đã sửa |
| U8 | `aria-labels`, `icon-context` | Medium | Cột màn, nút hướng, icon | `aria-label="Màn 3-2"` che mất lõi + dải; nút F9/F8/R thiếu `aria-pressed`; SVG trang trí, chip trên video bị đọc | Bỏ aria-label (đọc nội dung), `aria-current`, `aria-pressed`, `aria-hidden` cho SVG + chip | Đã sửa |
| U9 | `keyboard-nav` | Medium | Thanh tua | `div` không focus, không vai trò | `role=slider`, `tabindex=0`, `aria-valuetext` "11:06 / 24:25"; ←→ Home End sẵn có | Đã sửa |
| U10 | `truncation-strategy` | Medium | Lõi đã có, tên lõi cột trái, dòng kết luận | Cắt "…" không có toàn văn | `title` toàn văn | Đã sửa |
| U11 | `font-scale` | Medium | `app.css` | 9 cỡ chữ: 9 / 10 / 11 / 11,5 / 12 / 12,5 / 13 / 17,5 / 20 | Gom về 10 / 11 / 12 / 13 / 17,5 / 20 | Đã sửa |
| U12 | `contextual-live-badge-updates` | Low | Pill trạng thái, lỗi hộp thoại | Không đọc khi đổi | Pill `role=status`, lỗi `role=alert` | Đã sửa |
| U13 | `reduced-motion` | Low | `.video`, `.cmp` | Chuyển cảnh filter chưa tắt | Thêm vào khối `prefers-reduced-motion` | Đã sửa |
| U14 | `press-feedback` | Low | Nút, nút hướng, màn, menu | Chỉ có hover | `:active` nền `--line` | Đã sửa |
| U15 | `aria-labels` | Low | Nút giao diện, tốc độ | Tên tĩnh; "1×" mơ hồ | `aria-label` theo trạng thái ("đang tối", "Tốc độ phát 2×") | Đã sửa |
| U16 | `color-not-only` | Low | Chấm timeline | Dải chỉ bằng màu | Hoãn: chấm 12px không đủ chỗ ký hiệu; cột trái cùng màn có ✓ ≈ ! + chữ; tooltip + aria có nhãn | Hoãn |
| U17 | `keyboard-nav` | Low | Đầu cột khi đoán trước | Bấm chuột được, Tab không tới | Hoãn: phím 1/2/3 làm đúng việc đó, nhãn "Bấm n" hiện ngay trên cột | Hoãn |
| U18 | `skip-links` | Low | Đầu trang | Không có link bỏ qua | Hoãn: chỉ 4 nút header trước nội dung | Hoãn |
| U19 | `image-optimization` | Low | Icon lõi thiếu | 404 trên console, rơi về chữ cái đầu | Hoãn: đường dự phòng có chủ đích | Hoãn |
| U20 | `no-emoji-icons`, `icon-style-consistent` | Đạt | Toàn trang | SVG cùng một họ (nét 2); ✓ ≈ ! là ký hiệu chữ đi kèm nhãn | Giữ | Đạt |

Đạt sẵn (không thành mục): vòng focus 2px `--focus` (6,3:1 sáng, 8:1 tối), `<dialog>` có Esc +
nút Đóng + trả focus, nút icon có `aria-label`, chữ ≥ 4,5:1 (test cũ), cursor pointer, nút tắt có
`opacity .5` + `disabled`, số `tabular-nums`, trạng thái đang quét / phân tích / lỗi có chữ ở pill.

## Kế hoạch sửa (theo mức)

1. High: U1 (bảng ngoài màn), U2 (Space trên nút).
2. Medium: U3 menu → U9 thanh tua → U4 vùng bấm → U5 `--rail` → U6–U8, U7 ngữ nghĩa → U10 title → U11 cỡ chữ.
3. Low rẻ: U12–U15. Hoãn U16–U19 (lý do ở bảng).

## Kiểm sau sửa

| Kiểm | Kết quả |
|---|---|
| `?audit=1` 1440×880, 1920×1080, sáng + tối | 128 trạng thái, **0 khối xê dịch**, video → timeline **10px** |
| `pytest` 4 file replay web | **105 xanh** (thêm `test_non_text_tokens_reach_3`: `--rail`, `--focus` ≥ 3:1) |
| Phím (puppeteer) | Tab + Space trên "Mở video" mở hộp thoại; Enter mở menu, ↓ chuyển mục, Esc trả focus; bấm chuột rồi Space phát video; bấm lệch chấm 9px vẫn nhảy màn |
| Ảnh | `img/w_*.png` chụp lại, thêm `w_menu_focus_dark.png` |

## Related

- [overview.md](overview.md) · [frontend.md](frontend.md) · [verification.md](verification.md)
