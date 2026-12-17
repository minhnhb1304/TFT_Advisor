# Plan Labels

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Nhãn hướng trên thẻ lõi: thẻ nào hiện, gắn hướng nào. Thảo luận với người chơi 2026-11-21,
**đang chốt từng câu, chưa code** (phần đã code ở mục 11 [next-steps](../../local_docs/next-steps.md) sẽ thay).

## Luật hiện thẻ (đã chốt)

Cách tính điểm theo hướng giữ nguyên (`rank_by_plan()`); chỉ đổi cách đọc bảng điểm hướng × thẻ.

| Bước | Luật |
|---|---|
| 1 | **Sửa 2026-12-04:** mỗi thẻ mang nhãn theo **bản chất lõi** (bảng dưới), không theo hướng cho nó điểm cao nhất |
| 2 | Hai thẻ khác nhóm: hiện cả hai. Cùng nhóm: chỉ thẻ tổng điểm cao hơn |
| 3 | ~~Nhóm không có thẻ nào thuộc về: vẫn hiện thẻ tổng điểm cao nhất của nhóm đó (phương án b)~~ **Bỏ 2026-12-05** ([plan-selector.md](plan-selector.md)): nhóm không có thẻ thuộc về thì không có nhãn. Thẻ nào hợp hướng nào giờ là **dấu hướng** `▸F9 F8` / `▸R` / `▸Mọi hướng` (top của từng hướng) và nút chọn hướng |

Nhãn theo bản chất lõi (người chơi chốt 2026-12-04):

| Loại lõi | Nhãn | Lý do |
|---|---|---|
| Kinh tế XP | **Fast8/9** | Đi 8 hay 9 tuỳ trạng thái ván (bàn đủ def giữ máu lên 9, không thì đánh ở 8), không tuỳ lõi. Người chơi tự chọn, đúng nguyên tắc không suy hướng |
| Kinh tế vàng, không điều kiện | Không nhãn hướng | Bài nào cũng dùng tiền để tối ưu lợi tức (người chơi, 2026-12-04) |
| Kinh tế có điều kiện fast (ôm > 50 vàng, nâng trần lãi, lên cấp, ngừng mua tướng) | **Fast8/9** | Xét điều lõi bắt làm, ví dụ Đầu Tư+/++, Hedge Fund. Điều kiện giữ ≤ 50 vàng thì không nhãn: lãi chặn ở 50 nên bài nào cũng giữ tới đó; lõi nâng trần lãi chỉ có giá trị khi G > 50 (`local_docs/economy_in_tft/TFT_Economy_Report_EN.pdf`, Part IV.3 và Conclusion 2, Set 17, số phải tính lại theo pool 18.6) |
| Kinh tế + combat | Theo phần kinh tế, cùng luật trên (vàng + combat: không nhãn; XP + combat: Fast8/9) | |
| Lesser Champion Duplicator (Máy Sao Chép Tướng Cỡ Nhỏ, tướng ≤ 3 vàng) | **Reroll**, mọi stage; lõi cho Lesser + vàng theo phần Lesser (Túi Đồ Siêu Hùng/+/++, Xây Dựng Đội Hình) | Người chơi 2026-12-04: thường giữ lại để sao chép bản cuối lên 3 sao (dùng sớm chiếm 1 ô hàng chờ và bớt 1 bản trong pool shop). Cú 2-1 dồn 2 bản lên tướng 3 vàng 2 sao là đẩy tempo theo tình huống, thuộc điểm (`tempo_fit`), không đổi nhãn. **Xong 2026-12-06:** loại tài nguyên `dupe_lesser` trong dữ liệu đặc trưng (Túi Đồ Siêu Hùng/+/++, Xây Dựng Đội Hình, Xứng Đáng Chờ Đợi); `auto_group` gán `Reroll`, hồ sơ Reroll có `econ_type.dupe_lesser` 0,20 (như `reroll`, bỏ từ stage 4). Dev không đổi (top-1 9/15 · 12/15): chỉ `dat_01` 4-2 có lõi này, mà stage 4 bỏ `econ_type`. `tempo_fit` **không** chấm cú 2-1 dồn 2 Lesser CD lên tướng 3 vàng (chỉ đọc `tempo`, HP, cấp) |
| Champion Duplicator thường (mọi giá) | Không nhãn; lõi cho nó theo phần còn lại (Một Bùa, Hai Bùa: không nhãn; Đội Hình Tối Ưu: Fast8/9 theo điều kiện cấp) | Người chơi 2026-12-04: dùng cho tướng 5 vàng 2 sao, 4 vàng 2 sao / 3 vàng 3 sao khi sắp hết máu, đôi khi 4 vàng 3 sao, 5 vàng 3 sao; tuỳ mục đích người chơi nên không ép hướng |
| Kinh tế lượt roll | **Reroll**; lõi roll có điều kiện fast (bảng "Luật người chơi" dưới) thì **Fast8/9** | Xét điều lõi bắt làm |
| Cho tướng **ngẫu nhiên** (Worth the Wait/II, Ones Two Three, Kick Start, Duo Queue, One Two Five!, Gilded Steel, Slice of Life...) | Không nhãn | Người chơi 2026-12-05: tướng random chưa chắc là tướng mạnh để xoay bài quanh, thường là tài nguyên để def hoặc bán lấy kinh tế. Chỉ khi trả tướng đẹp mới thành điều kiện đi reroll: đó là trạng thái ván, không phải bản chất lõi |
| Tướng 1 vàng **mua tiếp theo** thành 3 sao: Construct a Companion (chỉ 3-2), Forge A Friend (chỉ 4-2) | **Reroll** | Người chơi 2026-12-05: ở stage 3–4 là lõi tình huống (thiếu đúng 1 key 1 vàng 3 sao); tướng 1 vàng chủ yếu có đất diễn ở reroll. Nếu có ở 2-1 thì lại là cú đẩy tempo để đi fast 8/9, nhưng dữ liệu chào không có 2-1 |
| Missed Connections (mỗi tướng 1 vàng một bản) | Không nhãn; thưởng nhẹ reroll 1 vàng chỉ ghi ở `note`, không cộng điểm | Người chơi 2026-12-05: ≈ 14 vàng nên ngon cho cả Fast 8/9; hợp reroll nhưng chỉ ở mức 1 vàng |
| Combat không điều kiện | Không nhãn hướng (tốt cho mọi bài) | Hồ sơ F8 thắng lõi combat chỉ vì `power` cao, lõi không bắt đi hướng nào |
| Combat có điều kiện | Theo điều kiện (trường gán tay, duyệt trên trang review; mặc định không nhãn) | Mùa 18.6 không có hero augment nên nhóm này gần như rỗng |

Điểm và xếp hạng từng hướng (`rank_by_plan()`) giữ nguyên; panel "Theo hướng đi" vẫn có dòng F9 / F8 / R
riêng. Chỉ nhãn trên thẻ đổi. Nhãn viết đủ chữ `Fast8/9`, `Reroll` (không dùng token ngắn trên thẻ).

## Vướng mắc đang bàn

| # | Vướng mắc | Trạng thái |
|---|---|---|
| 1 | 4 nhãn chỉ tách được 2 nhóm (dev, 45 thẻ: Lên 9 + Thiếu tiền bằng điểm 16, Fast 8 riêng 13, Fast 8 + Reroll bằng điểm 10; Reroll chưa lần nào đứng riêng) | **Chốt 2026-12-04:** chấp nhận, đổi luật bước 1 sang nhãn theo bản chất lõi. Hồ sơ R (eco 0,05, power 0,05) nằm giữa F9 và F8 nên với cờ kinh tế/combat không bao giờ cao nhất, chỉ thắng lõi lượt roll; F8 và F9 không tách được bằng lõi mà bằng trạng thái ván |
| 2 | "Thiếu tiền lên cấp" là trạng thái, không phải hướng | **Chốt 2026-11-21:** chỉ là ghi chú, không phải nhãn hướng; tên hiển thị **"Thiếu kinh tế"** (đã đổi `label` trong config). Khi làm lại luật hiện thẻ: không tham gia luật "thẻ thuộc hướng", không có viền nhãn riêng |
| 3 | Hướng thắng chỉ hơn ~0,03 (tối đa 0,10): có cần ngưỡng mới gắn nhãn | **Chốt 2026-12-03:** `close` 0,02, `far` 0,10 ở `config/ui_bands.yaml`, xem "Ngưỡng dải" dưới |
| 4 | Một thẻ mang quá nhiều tín hiệu (viền CHỌN + nhãn của nó + nhãn mượn) | **Chốt 2026-12-03** (ui-overhaul): live mỗi thẻ một chip, bỏ nhãn mượn; replay hiện nhãn mượn ở dòng dự phòng. **2026-12-05:** bỏ hẳn nhãn mượn ở engine (bước 3); thay bằng dấu hướng trên thẻ ([plan-selector.md](plan-selector.md)) |
| 5 | Tên nhãn không cùng kiểu, dài | **Chốt 2026-12-03:** token `F9`/`F8`/`R` cho dòng hướng; nhãn trên thẻ viết đủ `Fast8/9` / `Reroll` (2026-12-04) |

Nguyên nhân câu 1: ở stage 4 Reroll dùng đúng hồ sơ Fast 8 (`by_stage: 4`, luật của người chơi,
cố ý). Ở 2-1/3-2 hồ sơ Reroll nằm giữa (eco +0,05, combat +0,05), nên không bao giờ là hướng
cao nhất của thẻ nào.

## Ngưỡng dải (vướng mắc #3, chốt 2026-12-03)

Lệnh: `.venv\Scripts\python scripts\calibrate_bands.py` (chỉ 15 màn dev của 7 video; **không** chạy trên
held-out; **không** chỉnh lại sau 2026-12-21). Xem [shared-semantics](../ui-overhaul/shared-semantics.md).

| Phân bố (n) | min | p25 | med | p75 | max |
|---|---|---|---|---|---|
| top1 − top2, xếp hạng chung (15) | 0,000 | 0,030 | 0,060 | 0,075 | 0,108 |
| top1 − top2, từng hướng (15 mỗi hướng) | 0,000–0,005 | 0,021–0,026 | 0,040–0,053 | 0,067–0,079 | 0,109–0,120 |
| top1 − picked, ≠ 0 (23 / 75 cặp màn×xếp hạng) | 0,013 | 0,030 | 0,054 | 0,107 | 0,130 |

| Ngưỡng | Giá trị | Căn cứ |
|---|---|---|
| `close` | 0,02 | Khe tự nhiên: p25 top1 − top2 của từng hướng 0,021–0,026; 5 khe nhỏ nhất 0,005–0,010 |
| `far` | 0,10 | p75 của top1 − picked (≠ 0) = 0,107, làm tròn xuống |

Cả 15 `picked` đều nằm trong offer cuối.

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
| Fast (Đầu Tư++, Upward Mobility, Max Build: nhãn Fast9 từ 2026-12-04) | Đầu Tư+/++ (ôm > 50 vàng), Epic Rolldown (cấp 8), Shopping Spree, Upward Mobility (khi lên cấp), Epoch/Epoch+ (XP), Patience Is A Virtue (vòng trước không mua tướng), Max Build (tướng 4 vàng) |
| Reroll | Trade Sector/+, Prismatic Ticket (Commerce Core, Rolling For Days: không nhãn từ 2026-12-04, người chơi duyệt lại) |
| Reroll + Fast 8, **không** Fast 9 (nhãn `reroll`, 2026-12-04) | Calculated Loss: chuỗi thua rồi lật kèo. Fast 9 khó vì thua mất máu, lên 9 không chắc lật được ngay; thắng thì không tối ưu lõi |
| Trung tính (tiện ích, đa dụng) | Crafted Crafting, Recombobulator, Cognitive Overload, Nesting Dolls |

Đề xuất: một trường gán tay fast / reroll / trung tính cho lõi loại lượt roll, duyệt trên trang
review; lõi vàng/XP dùng luật chung ở bảng trên.

Config theo luật (**sửa 2026-12-02**, khoá bằng test `test_committed_config_follows_econ_resource_rule`):
Fast 8 `gold` 0 → 0,07 (> Reroll 0,05); cả hai Fast `reroll` −0,10 → +0,02 (dưới vàng/XP). Dev
bật 11/15 → 12/15 (trong mẫu: `minh_06` 4-2 Fast 8 nay gợi ý Booster Pack++ như Fast 9). Phụ:
Fast 8 trùng Fast 9 thường hơn (`dat_01` 3-2), làm vướng mắc #1 rõ hơn.

**Combo Crafted Crafting → lõi trả mảnh (2026-11-21): xong**, luật `crafted_crafting_components` trong [augment-combos.md](augment-combos.md).

**Để sau (người chơi, 2026-11-21):** chọn lõi ở 2-1/3-2 là chuyện riêng, kể cả tách Reroll theo giá
tướng (reroll 3 vàng có thể cần XP lên 7).

## Nhãn Fast9 và hệ số lệch hướng (2026-12-04)

| Mục | Luật |
|---|---|
| Nhóm **Fast9** (chip `Fast9`, màu F9 cam) | Lõi có điều kiện **ép lên cấp 9** (vd Birthday Reunion: cấp 9 nhận tướng 5 vàng 2 sao). Chỉ thuộc hướng `fast9`; `Fast8/9` gồm `fast9` + `fast8` (chip hai nửa cam F9 | hồng F8, `theme.PLAN_SPLIT`; chốt 2026-12-04, lục `#009E73` cũ trùng dải "Khớp"). Chỉ hiện khi có thẻ **thuộc về** nhóm, không mượn thẻ khác |
| Gán tay | `data/augment_plan_labels.json`: `fast9` / `fast` / `reroll` / `none`. Seed: Birthday Reunion → `fast9`; Hedge Fund, Investment Strategy II (nâng trần lãi) → `fast` |
| `off_plan_penalty` | Dạng đầy đủ `{"group": .., "off_plan_penalty": 0,4, "penalty_by_plan": {"fast8": 0,25}, "note": ".."}`. Phạt = **phần bị trừ** của tổng (tổng nhân `1 - phạt`, sau `core_fit`), khoảng [0, 1). Từng hướng: `penalty_by_plan[hướng]` nếu có, không thì phạt chung nếu hướng **không** thuộc nhóm của lõi, không thì 0; phạt riêng dùng được cả khi lõi không nhãn (F8 và F9 chồng nhau, chỉ Reroll tách hẳn nên một số chung là chưa đủ). Hướng `$` (thiếu kinh tế) là ghi chú trạng thái, không bao giờ bị phạt. Có phạt thì bỏ phạt cộng `only_plans` ở `augment_combos.json` (không tính hai lần). Rỗng = điểm không đổi một byte |
| Replay | Phần giảm do phạt hiện riêng là "lệch hướng lõi" ở bảng chi tiết điểm, không rơi vào "khác" |
| Trang gắn | Hub tab Duyệt & gắn nhãn → **Nhãn hướng** (`/review/plan-labels/`) |

## Related

- [Plan-conditioned advice](plan-conditioned-advice.md) · [Implementation plan](implementation-plan.md)
- [Augment combos](augment-combos.md) · [Next steps](../../local_docs/next-steps.md)
