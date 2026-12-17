# Frontend

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Pha W3–W4 của [Replay Web](overview.md). Chuyển mockup `local_docs/ui-mockup/b-theme.html` thành
trang thật: `scripts/replay_web/index.html`, `app.css`, `app.js` (module ES, không build).

## Bố cục (đã duyệt, không đổi cấu trúc)

```
header: tên · video / màn · trạng thái · Đọc lại thẻ · Mở video · ⋯ · sáng/tối
┌ cột màn ┬───────────── video (co giãn) ─────────────┬ panel kết luận ≥ 300px ┐
│ 2-1 ●   │ chip gọn trên 3 thẻ                       │ dải · tiêu đề 2 dòng    │
│ 3-2 ●   │                                           │ lý do 2 dòng · HUD 3×2  │
│ 4-2 ●   ├───────────────────────────────────────────┴ lõi đã có (2 dòng)    │
│ tóm tắt │ ▶ thời gian · timeline chấm màn · tốc độ                          │
│         │ bảng 3 cột theo ô 1-2-3: tên+bậc · điểm · hợp hướng · lý do        │
└─────────┴────────────────────────────────────────────────────────────────────┘
```

Lưới `.main`: hàng `auto 30px 1fr`; chiều rộng video
`min((100cqh − 244px) × 16/9, 100cqw − 316px)`; chỗ thừa dồn xuống bảng.

## Chống xê dịch (bắt buộc)

Mọi khối cố định chiều cao; chữ 1 dòng "…" hoặc đúng 2 dòng; ô nhãn "Gợi ý / Bạn chọn" luôn chừa
68px; chip F9/F8/R luôn đủ 3 (mờ khi không khớp); số tabular, 2 chữ số, dấu phẩy; ngoài màn giữ
màn gần nhất và làm mờ; ô đổi nháy nền 0,9 s (tắt khi `prefers-reduced-motion`).

## W3: việc chính

| Việc | Kiểm bằng |
|---|---|
| Token màu từ mockup (sáng B, tối C) trong `app.css`; theme theo hệ thống, nhớ ở `localStorage` | ảnh 2 theme |
| Phông Be Vietnam Pro từ `assets/fonts` (offline, không Google Fonts); số dùng `tabular-nums` | không tải mạng |
| Nạp `/api/game`, vẽ cột màn, bảng, panel từ JSON | so với mockup |
| Đồng bộ video: `timeupdate` + `requestAnimationFrame` → mốc mới nhất `t ≤ currentTime` trong màn | đổi đúng lúc reroll |
| Chip trên video: div đặt theo `/api/regions`, chỉ khi đang trong màn | khớp ô thẻ |
| Timeline: vạch tiến độ, chấm màn màu theo dải (xám = chưa biết), bấm chấm nhảy `open_s − 2` | |
| Phím: Space, ←/→ ±5s, `,`/`.` ±1 khung, N / Shift+N, Home / End, O (gọn / tắt), T (theme), F3, `?` | test thủ công + bảng phím |
| Tốc độ 0.5 / 1 / 2 / 4×; đồng hồ `mm:ss / mm:ss` | |
| Icon lõi qua `/icon/<api>` | |

## W4: trạng thái biên và phần phụ

| Việc | Hiện ở đâu |
|---|---|
| Đang quét / phân tích i/n / lỗi đọc / patch cũ | pill trạng thái ở header, một dòng, không hộp thoại |
| Ô chưa đọc được | ô bảng ghi "chưa đọc được" + chữ OCR thô, không ẩn |
| Số HUD cũ hoặc chưa đọc | `?` màu cảnh báo |
| Màn chưa phân tích xong | khung giữ chỗ, chữ "đang phân tích" |
| Chọn hướng (Q3) | dãy nút trên hàng "Hợp hướng"; đổi chip + gợi ý theo hướng; nhớ ở `localStorage` |
| Chi tiết điểm (Q4) | nút "Chi tiết" đổi 3 hàng giữa bảng sang thành phần điểm, khung giữ nguyên |
| Mở video khác | hộp chọn từ `/api/videos` + ô dán đường dẫn |

## Related

- [overview.md](overview.md) · [server.md](server.md) · [verification.md](verification.md)
- [Shared semantics](../ui-overhaul/shared-semantics.md) · [Replay UI rules](../playtest-fixes/replay-ui.md)
