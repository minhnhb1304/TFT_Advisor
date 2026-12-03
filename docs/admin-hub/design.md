# Admin Hub Design

Thiết kế giao diện, lập 2026-12-03 theo skill `ui-ux-pro-max` (`--design-system`, density 8, variance 3, motion 2). Áp cho trang hub và 4 trang duyệt khi chạy trong hub.

## Hướng chung

| Mục | Chốt | Lý do |
|---|---|---|
| Phong cách | Minimalism & Swiss, nền tối, dày thông tin | Công cụ nội bộ, nhiều bảng; uupm xếp hạng cao nhất cho dashboard/admin |
| Font | `system-ui` (chữ), `ui-monospace, Consolas` (số, mã, `api_name`) | uupm gợi ý Fira Sans/Fira Code qua Google Fonts; **bỏ** vì hub phải chạy offline. Số liệu dùng `font-variant-numeric: tabular-nums` |
| Hiệu ứng | Chỉ đổi màu viền/nền khi hover, 150 ms; tắt hết khi `prefers-reduced-motion` | Motion 2/10; không dùng GSAP, không scroll reveal |
| Icon | SVG nội tuyến (Lucide, nét 1,5 px, 16 px), không emoji | Không thêm thư viện, không CDN |
| Bỏ khỏi kết quả uupm | Mục "Pattern: Operations Landing" (hero, CTA dùng thử) | Đó là landing page bán hàng, không hợp trang quản trị |

## Token màu

Một file `scripts/admin_hub/tokens.css` dùng chung. 4 trang duyệt **giữ tên biến cũ** (`--bg`, `--card`…) nhưng trỏ sang token mới, nên chỉ đổi khối `:root`, không viết lại CSS.

| Token | Giá trị | Biến cũ ánh xạ | Dùng cho |
|---|---|---|---|
| `--c-bg` | `#0F172A` | `--bg` | Nền trang |
| `--c-surface` | `#1B2336` | `--card` | Thẻ, bảng |
| `--c-muted` | `#272F42` | – | Nền nút, hàng hover, header bảng |
| `--c-border` | `#475569` | `--line` | Viền, vạch chia |
| `--c-fg` | `#F8FAFC` | `--text` | Chữ chính (≈17:1 trên nền) |
| `--c-fg-dim` | `#94A3B8` | `--dim` | Chữ phụ (≈7:1 trên nền, ≈6:1 trên thẻ) |
| `--c-primary` | `#3B82F6` | `--accent` | Nút chính, tab đang chọn, link |
| `--c-ok` | `#22C55E` | `--ok` | Đạt, đã duyệt |
| `--c-warn` | `#F59E0B` | `--warn` | Cảnh báo, chờ duyệt |
| `--c-bad` | `#EF4444` | `--bad` | Lỗi, nút ghi (`--write`) |
| `--c-ring` | `#FFFFFF` | – | Viền focus 2 px, cách 2 px |

Màu trạng thái **luôn đi kèm chữ hoặc icon** ("Đạt", "3 cảnh báo"), không dùng màu một mình.

## Khoảng cách, cỡ chữ

- Lưới 4 px. Dense: `--s-1` 4 · `--s-2` 8 · `--s-3` 12 · `--s-4` 16 · `--s-6` 24 · `--s-8` 32.
- Cỡ chữ: 12 (nhãn bảng, chú thích) · 14 (thân) · 16 (tiêu đề thẻ) · 20 (tiêu đề tab). Thân 14 px vì là trang desktop dày dữ liệu; không chữ nào dưới 12 px.
- Bo góc 6 px; không đổ bóng (Swiss), tách lớp bằng nền + viền.
- Nội dung tối đa 1440 px; bảng rộng nằm trong khung `overflow-x: auto`.

## Bố cục

```
┌ TFT Admin Hub · 18.6 ──────────────── [● dữ liệu: 12-02 14:30] ┐  header dính, 48 px
│ Tổng quan │ Duyệt │ Bảng đặc trưng │ Cập nhật dữ liệu │ Đánh giá  │  tab, gạch chân 2 px khi chọn
├──────────────────────────────────────────────────────────────────┤
│ nội dung tab                                                     │
```

- Tab là `role="tablist"`, đổi bằng phím ←/→; tab đang mở ghi vào hash (`#features?q=…`) để F5 và chia sẻ link giữ nguyên.
- **Tổng quan:** hàng 4 thẻ số (phiên bản · video dev/held-out · lõi theo nguồn nhãn · cảnh báo). Dưới là bảng file dữ liệu (tên, `generated_at`, patch, nguồn) và danh sách cảnh báo, mỗi dòng có nút dẫn tới chỗ xử lý. Lệnh cập nhật hiện trong khối mã có nút **Sao chép**.
- **Duyệt & gắn nhãn:** 4 thẻ, mỗi thẻ một trang duyệt (mô tả 1 dòng, số dòng chưa duyệt, nút **Mở**). Trang playtest có ô chọn file nhãn video. Trang duyệt mở **cùng tab** tại `/review/<tên>/`, có thanh "← Hub" ở trên. Khối **Áp bản duyệt** nằm riêng cuối tab: nút "Chạy thử" (chính) → báo cáo → nút "Ghi" màu đỏ, phải xác nhận.
- **Bảng đặc trưng:** thanh lọc (ô tìm + chip lọc loại, nguồn nhãn, vòng, `econ_type`; chip xuống dòng khi hẹp). Bảng dính tiêu đề, sắp xếp được (`aria-sort`), cột số căn phải. Bấm dòng mở ngăn chi tiết bên phải (mô tả tiếng Anh, nguồn từng trường); `Esc` đóng.
- **Đánh giá:** 3 thẻ job (tên, thời gian chạy ước tính, lần chạy gần nhất + kết quả). Khi chạy: nút khoá, hiện "Đang chạy… 2 s", các job khác bị khoá kèm lý do. Xong: khối stdout cuộn được, đánh dấu Đạt/Lỗi bằng chữ.

## Trạng thái và phản hồi

| Tình huống | Hiển thị |
|---|---|
| Đang tải | Khung xám giữ chỗ đúng kích thước (không nhảy bố cục) |
| Rỗng | Câu giải thích + việc cần làm ("Chưa có lần chạy nào. Bấm Chạy.") |
| Lỗi API | Hộp đỏ ngay chỗ lỗi, nêu nguyên nhân + nút Thử lại |
| Lưu xong | Toast góc dưới, `aria-live="polite"`, tự tắt sau 4 s |
| Dữ liệu cũ | Chấm ở header chuyển vàng kèm chữ "cũ hơn split.json" |

## Kiểm trước khi giao

- [ ] Tương phản chữ ≥ 4,5:1, viền focus thấy rõ trên mọi phần tử bấm được.
- [ ] Dùng hết bằng bàn phím: Tab theo thứ tự nhìn, ←/→ đổi tab, `Esc` đóng ngăn/hộp thoại.
- [ ] Nút icon có `aria-label`; icon cạnh chữ có `aria-hidden="true"`.
- [ ] `cursor: pointer` trên mọi phần tử bấm được; vùng bấm ≥ 24×24 px.
- [ ] `prefers-reduced-motion` tắt mọi transition.
- [ ] Ở 1024 px và 1440 px không có cuộn ngang ngoài khung bảng.

## Related

- [overview.md](overview.md): mục tiêu, kiến trúc server, quyết định D1–D3
- [phases.md](phases.md): các bước làm
- [operations.md](operations.md): khoá ghi; nhãn khoá vàng ở header, nút ghi viền đỏ, hộp thoại phải gõ cụm từ
