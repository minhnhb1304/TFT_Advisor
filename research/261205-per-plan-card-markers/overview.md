# overview

Các bên hiện "thẻ nào tốt cho hướng/đội hình X" trên màn chọn như thế nào (2026-12-05, mức low).
Chi tiết: [en-tft-tools.md](en-tft-tools.md), [en-draft-analogs.md](en-draft-analogs.md), [zh-tools.md](zh-tools.md).

## Kết quả chính

**Không bên nào hiện điểm/dấu của nhiều hướng trên từng thẻ cùng lúc.** Mọi bên đều có **một ngữ cảnh đang chọn**, rồi hiện **một gợi ý**.

| Bên | Ngữ cảnh | Ai chọn ngữ cảnh | Trên thẻ |
|---|---|---|---|
| OP.GG Desktop v3.4 (2026-11-23) | Đội hình đã chọn ở Shop Highlights | Người chơi | Gợi ý lõi theo đội hình đó; "đánh dấu lựa chọn tốt nhất" |
| Mobalytics overlay | Bấm chọn một comp → mọi widget đổi theo | Người chơi | Một gợi ý |
| MetaTFT app | Không theo comp | — | Bậc chung + tag "flexible" hoặc "hay chơi với <tướng>" |
| 17Lands (MTG draft) | Cặp màu: thủ công / tự động khi lộ rõ / "All Decks" | Người chơi hoặc tự động | Một cột điểm theo cặp đang chọn |
| Arena Tracker (Hearthstone) | Lớp nhân vật | Game cố định | 3 điểm từ 3 **nguồn** (không phải 3 hướng) dưới mỗi thẻ; viền cho thẻ tốt nhất |
| Firestone BG | Tộc trong lobby | Game cố định | Cộng tác động của các tộc thành một số |
| Trợ lý chính thức Tencent (LoL Mayhem) | — | — | Một highlight + một dòng lý do; chế độ đầy đủ / rút gọn / tắt |

Mức kiểm chứng: patch note, tài liệu, guide. **Chưa xem được ảnh thẻ thật** của OP.GG và Mobalytics.

Trung Quốc chia lõi theo đúng các hướng như mình (速9/运营, 赌狗, tempo), nhưng chỉ trong bài viết, không có trên giao diện.

## Học được gì

1. **Người chơi tự chọn ngữ cảnh** là cách phổ biến nhất (OP.GG, Mobalytics, chế độ thủ công của 17Lands). Cách này **không vi phạm** luật "không suy hướng": hệ thống không đoán, người chơi bấm.
2. Có trạng thái "chưa chọn" hoặc "mọi ngữ cảnh": "All Decks" của 17Lands, "flexible" của MetaTFT. Khớp với 8/15 màn mọi hướng đồng ý.
3. Độ tin cậy hiện bằng độ đậm nền, nhãn chữ, hoặc trừ thẳng vào điểm. Mình đã có dải chênh điểm.
4. Gợi ý theo từng hướng trên mỗi thẻ là **chưa có tiền lệ**. Làm được, nhưng phải tự thiết kế và tự kiểm.

## Phương án rút ra

| | X. Người chơi chọn hướng | Y. Dấu mọi hướng trên thẻ |
|---|---|---|
| Cách làm | Phím/nút F9 / F8 / R; chưa chọn thì hiện tổng quát | Mỗi thẻ ghi hướng nào chọn nó; đồng ý thì gộp "Mọi hướng" |
| Tiền lệ | OP.GG, Mobalytics, 17Lands | Không có |
| Ưu | Thẻ gọn: một viền + nhãn bản chất; đúng chỗ mắt nhìn | Không cần thao tác |
| Nhược | Thêm một thao tác; quên đổi thì sai hướng | Nhiều chữ trên thẻ; tự thiết kế |

## Related

- [../261204-overlay-chip-design/overview.md](../261204-overlay-chip-design/overview.md)
- [../../docs/directional-augment/plan-labels.md](../../docs/directional-augment/plan-labels.md)
