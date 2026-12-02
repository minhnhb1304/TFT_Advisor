# Plan Labels

Nhãn hướng trên thẻ lõi: thẻ nào hiện, gắn hướng nào. Thảo luận với người chơi 2026-11-21,
**đang chốt từng câu, chưa code** (phần đã code ở mục 11 [next-steps](../next-steps.md) sẽ thay).

## Luật hiện thẻ (đã chốt)

Cách tính điểm theo hướng giữ nguyên (`rank_by_plan()`); chỉ đổi cách đọc bảng điểm hướng × thẻ.

| Bước | Luật |
|---|---|
| 1 | Mỗi thẻ thuộc hướng cho nó điểm cao nhất (điểm nền giống nhau ở mọi hướng, nên đây là độ hợp hướng) |
| 2 | Hai thẻ khác hướng: hiện cả hai. Cùng hướng: chỉ thẻ tổng điểm cao hơn |
| 3 | Hướng không có thẻ nào thuộc về: vẫn hiện thẻ tổng điểm cao nhất của hướng đó (phương án b) |

## Vướng mắc đang bàn

| # | Vướng mắc | Trạng thái |
|---|---|---|
| 1 | 4 nhãn chỉ tách được 2 nhóm (dev, 45 thẻ: Lên 9 + Thiếu tiền bằng điểm 16, Fast 8 riêng 13, Fast 8 + Reroll bằng điểm 10; Reroll chưa lần nào đứng riêng) | Đang bàn, xem dưới |
| 2 | "Thiếu tiền lên cấp" là trạng thái, không phải hướng | **Chốt 2026-11-21:** chỉ là ghi chú, không phải nhãn hướng; tên hiển thị **"Thiếu kinh tế"** (đã đổi `label` trong config). Khi làm lại luật hiện thẻ: không tham gia luật "thẻ thuộc hướng", không có viền nhãn riêng |
| 3 | Hướng thắng chỉ hơn ~0,03 (tối đa 0,10): có cần ngưỡng mới gắn nhãn | Chưa bàn |
| 4 | Một thẻ mang quá nhiều tín hiệu (viền CHỌN + nhãn của nó + nhãn mượn) | Chưa bàn |
| 5 | Tên nhãn không cùng kiểu, dài | Chưa bàn |

Nguyên nhân câu 1: ở stage 4 Reroll dùng đúng hồ sơ Fast 8 (`by_stage: 4`, luật của người chơi,
cố ý). Ở 2-1/3-2 hồ sơ Reroll nằm giữa (eco +0,05, combat +0,05), nên không bao giờ là hướng
cao nhất của thẻ nào.

## Luật người chơi: tài nguyên lõi kinh tế theo hướng

| Lõi cho | Fast 8/9 | Reroll | Lý do |
|---|---|---|---|
| Vàng | Tốt, nhỉnh hơn | Tốt | Reroll ôm bản sao trên hàng chờ để lên 3 sao, tiền bị giam vào tướng |
| XP | Hưởng lợi | Thiệt | Tỉ lệ shop theo cấp: reroll 1 vàng tối ưu cấp 5, 2 vàng cấp 6, 3 vàng cấp 7. Ngoại lệ: lõi cuối, đã roll xong muốn lên cấp |
| Lượt roll | Dùng được, kém vàng/XP | Tối ưu | |

**Luật: xét điều lõi bắt người chơi phải làm để nhận tài nguyên, không xét tài nguyên.** Lõi cho
lượt roll nhưng đòi ôm vàng, lên cấp hay ngừng mua tướng là lõi fast. Ví dụ minh hoạ của người
chơi (một ví dụ cho cả luật, không phải mục riêng): Đầu Tư+/++ cho 1 lượt roll mỗi 10 vàng trên 50
(tối đa 80) → phải ôm 60–80 vàng rồi xả lên cấp + roll trong 1–2 vòng để lật kèo; reroll tiêu vàng
ở cấp thấp nên không ăn được.

Phân loại lõi loại "lượt roll" (người chơi duyệt 2026-11-21):

| Hướng | Lõi |
|---|---|
| Fast | Đầu Tư+/++ (ôm > 50 vàng), Epic Rolldown (cấp 8), Shopping Spree, Upward Mobility (khi lên cấp), Epoch/Epoch+ (XP), Patience Is A Virtue (vòng trước không mua tướng), Max Build (tướng 4 vàng) |
| Reroll | Commerce Core, Trade Sector/+, Rolling For Days, Prismatic Ticket |
| Reroll + Fast 8, **không** Fast 9 | Calculated Loss: chuỗi thua rồi lật kèo. Fast 9 khó vì thua mất máu, lên 9 không chắc lật được ngay; thắng thì không tối ưu lõi |
| Trung tính (tiện ích, đa dụng) | Crafted Crafting, Recombobulator, Cognitive Overload, Nesting Dolls |

Đề xuất: một trường gán tay fast / reroll / trung tính cho lõi loại lượt roll, duyệt trên trang
review; lõi vàng/XP dùng luật chung ở bảng trên.

Config lệch luật (`config/scoring_weights.yaml` `plan_fit.plans`): Fast 8 `gold` 0 < Reroll 0,05
(phải ngược lại); cả hai Fast có `reroll` −0,10 (phải cộng nhẹ, dưới vàng/XP).

**Combo mới (người chơi, 2026-11-21), chưa vào `data/augment_combos.json`:** Crafted Crafting cầm
trước, các lõi sau chọn lõi trả mảnh đồ lẻ / đe đồ lẻ để có thêm lượt roll (một chiều, như Bonus
Gifts → orb). Ghép ấn (Spatula, Frying Pan) cũng tính. Nhóm = `AnyComponent` + mảnh cụ thể +
**`ComponentAnvil`**: đã áp vào bảng 2026-11-21 (next-steps mục 6), nên combo làm được. Nhãn sai
của Crafted Crafting (`CompletedItem`) đã sửa cùng ngày.

**Để sau (người chơi, 2026-11-21):** chọn lõi ở 2-1/3-2 là chuyện riêng, kể cả tách Reroll theo giá
tướng (reroll 3 vàng có thể cần XP lên 7).

## Related

- [Plan-conditioned advice](plan-conditioned-advice.md) · [Implementation plan](implementation-plan.md)
- [Augment combos](augment-combos.md) · [Next steps](../next-steps.md)
