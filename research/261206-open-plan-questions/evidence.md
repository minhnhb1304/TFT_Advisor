# Bằng chứng cho các câu còn bàn (trước đóng băng 2026-12-21)

Tạo 2026-12-06, **chỉ đọc + mô phỏng** (monkeypatch trong process, không sửa `src/`, `data/`, `config/`, `tests/`, `docs/`). Chỉ dùng 15 màn dev (`dat_01`, `minh_03`–`minh_06`; `minh_01/02` không có nhãn, `minh_07/08` chưa có `plan.route`). Không đụng held-out. Script nằm cùng thư mục: `sim_cash.py`, `analyze2.py`, `sim_roll.py`, `sim_roll2.py`, `make_note.py`.

Quy ước: **[ĐO]** = số/giá trị đo được từ code + dữ liệu dev. **[Ý KIẾN]** = nhận định của tôi, bạn quyết. Mọi số điểm là tổng điểm hướng (cùng thang với panel).

---

## Q1. Dòng `$` "Thiếu kinh tế"

### 1.1 Hiện chấm thế nào [ĐO]

| Bước | Vị trí | Nội dung |
|---|---|---|
| Hồ sơ | `config/scoring_weights.yaml:130-137` | `cash` là hướng thứ 4 trong `plan_fit.plans`: `eco 0.20`, `power 0.0`, `econ_type {gold 0.10, xp 0.10}`, `short_on_cash: true`. Giống hồ sơ F9 (`eco 0.20`, `gold/xp 0.10`) trừ `reroll 0.02` và `min_hp 40` |
| Chấm fit | `src/decision/scoring/plan_fit.py:189-193` | Lõi eco: `delta += (eco + Σ econ_type) × max(econ_value,1)/3`. Lõi `power`: `delta += power` (= 0 với `$`/F9). Điểm fit = `0.5 + delta` |
| Cờ `short_on_cash` | `plan_fit.py:203` | Chỉ dùng ở một chỗ: tắt luật "đã ≥ 2 lõi combat thì thêm combat" (`stack_combat`). Không đọc HUD (comment `plan_fit.py:199-201`: người chơi tự chọn dòng này) |
| Tổng | `src/decision/augment_advisor.py:357-358` | `total = rank() + 0.15 × (fit − 0.5) + combo_delta` (+ `core_fit`) |
| Phạt lệch hướng | `augment_advisor.py:344-346, 367-371`; `src/decision/scoring/plan_label.py:40, 156` | `off_plan_penalties()` chỉ duyệt `PENALTY_PLANS = (fast9, fast8, reroll)` nên `rule.get("cash")` luôn `None` → `$` không bao giờ bị trừ. Khoá bằng `tests/test_off_plan_penalty.py:142-149` (`$` không phạt) và `:172` (`penalty_by_plan` có `cash` bị từ chối) |
| Hiện ra UI | `augment_advisor.py:393-405` | Dòng gộp theo lõi top: `$` đứng chung dòng với hướng nào cùng top (vd `Muốn lên 9 / Thiếu kinh tế → X`). `$` không có dấu `▸` và không vào chip thẻ (`src/replay/viewmodel.py:148, 178, 203`; `src/replay/detail.py:155`) |

Hệ quả [ĐO]:

- Lõi eco chỉ được cộng thêm ≈ `0.15 × 0.3 × econ_value/3` ≈ **+0.045** (lõi 3 vàng) so với điểm cơ sở, nên một lõi combat có điểm cơ sở cao vẫn đứng top `$` (vd `minh_03` 2-1: Seraphim's Staff cơ sở 0.681; Hustler cơ sở ≈ 0.580).
- Vì `$` ≈ F9 và không bị phạt, **`$` trùng top F9 ở 14/15 màn**. Khác duy nhất: `minh_06` 2-1 (F9 bị phạt vì Trade Sector là `reroll`, `$` thì không → `$` = Trade Sector 0.703, F9 = Seraphim's Staff). Nghĩa là hiện `$` hầu như không mang thông tin riêng.
- Số liệu chính của `eval_plan_advice.py` (tắt 9/15, bật 12/15, đồng ý 8/15, tách hướng 6/7) chỉ đọc F9/F8/R nên **không đổi ở mọi phương án dưới** (suy từ code). Chỉ số "lõi đã chọn nằm trong các dòng" (13/15) có đọc `$`; hiện `$` đóng góp 0 (bỏ `$` vẫn 13/15).

**Lưu ý trái với ghi chú next-steps:** hôm nay `minh_06` 2-1 `$` ra **Trade Sector**, không phải Seraphim's Staff (Seraphim's Staff là top của F9 và F8 ở màn đó). Seraphim's Staff nằm ở dòng `$` của `minh_03` 2-1. Dưới phương án (b), `minh_06` 2-1 `$` mới thành Seraphim's Staff.

### 1.2 Các phương án mô phỏng

- (a) hiện tại: `$` miễn phạt.
- (b) `$` chịu phạt chung (`off_plan_penalty`): `$` không thuộc nhóm nào nên bị phạt mọi lúc lõi có phạt chung (patch `off_plan_penalties` thêm `cash`). Phạt riêng `penalty_by_plan` không có khoá `cash` nên không đổi.
- (c1) `$` chỉ xét lõi có phần kinh tế (`is_eco`); (c1b) chỉ lõi kinh tế thuần (có eco, không combat).
- (c2) `$` chỉ hiện khi vàng < 50 (ngưỡng lãi `interest_cap_gold`, config `:69`). Thử thêm điều kiện cấp < nhịp cấp (`level_pace`) cho kết quả **y hệt** trên dev nên gộp một cột. Định nghĩa "thiếu" này là của tôi, không phải luật hiện có.
- (b)+(c1b) gộp.

Top của dòng `$` theo từng màn (cột F9/F8/R để so):

| Màn | vàng · cấp | Đã chọn | F9 | F8 | R | (a) hiện tại | (b) phạt chung | (c1) chỉ lõi kinh tế | (c1b) kinh tế thuần | (c2) chỉ khi vàng < 50 |
|---|---|---|---|---|---|---|---|---|---|---|
| dat_01 2-1 | 0 · L3 | Birthday Reunion | Birthday Reunion | Money Hungry | Money Hungry | Birthday Reunion | Money Hungry | Birthday Reunion | Money Hungry | Birthday Reunion |
| dat_01 3-2 | 40 · L5 | Booster Pack+ | Booster Pack+ | Booster Pack+ | Booster Pack+ | Booster Pack+ | Booster Pack+ | Booster Pack+ | Booster Pack+ | Booster Pack+ |
| dat_01 4-2 | 53 · L7 | Duo Queue | Duo Queue | Duo Queue | Duo Queue | Duo Queue | Duo Queue | Duo Queue | — | — |
| minh_03 2-1 | 13 · L3 | Seraphim's Staff | Seraphim's Staff | Seraphim's Staff | Seraphim's Staff | Seraphim's Staff | Seraphim's Staff | Clear Mind | Clear Mind | Seraphim's Staff |
| minh_03 3-2 | 50 · L5 | Sweet Treats | Sweet Treats | Sweet Treats | Sweet Treats | Sweet Treats | Sweet Treats | — | — | — |
| minh_03 4-2 | 80 · L7 | Twin Guardians | Twin Guardians | Twin Guardians | Twin Guardians | Twin Guardians | Twin Guardians | — | — | — |
| minh_04 2-1 | 0 · L3 | Expected Unexpectedness | Shimmerscale Essence | Shimmerscale Essence | Shimmerscale Essence | Shimmerscale Essence | Shimmerscale Essence | Shimmerscale Essence | Going Long | Shimmerscale Essence |
| minh_04 3-2 | 55 · L4 | Missed Connections | Missed Connections | Twin Guardians | Missed Connections | Missed Connections | Missed Connections | Missed Connections | Missed Connections | — |
| minh_04 4-2 | 62 · L7 | Baron's Lair | Baron's Lair | Baron's Lair | Baron's Lair | Baron's Lair | Baron's Lair | Money Monsoon | Money Monsoon | — |
| minh_05 2-1 | 0 · L3 | Warpath | Hard Bargain | Hard Bargain | Hard Bargain | Hard Bargain | Hard Bargain | Hard Bargain | Hard Bargain | Hard Bargain |
| minh_05 3-2 | 46 · L5 | Slammin'+ | Slammin'+ | Slammin'+ | Gold Destiny+ | Slammin'+ | Slammin'+ | Slammin'+ | Slammin'+ | Slammin'+ |
| minh_05 4-2 | 62 · L7 | Invested++ | Invested++ | Jeweled Lotus II | Jeweled Lotus II | Invested++ | Jeweled Lotus II | Invested++ | Invested++ | — |
| minh_06 2-1 | 2 · L3 | Seraphim's Staff | Seraphim's Staff | Seraphim's Staff | Trade Sector | Trade Sector | Seraphim's Staff | Trade Sector | Trade Sector | Trade Sector |
| minh_06 3-2 | 30 · L5 | Bonus Gifts+ | Explosive Growth | Explosive Growth | Bonus Gifts+ | Explosive Growth | Bonus Gifts+ | Explosive Growth | Explosive Growth | Explosive Growth |
| minh_06 4-2 | 53 · L7 | Booster Pack++ | Booster Pack++ | Booster Pack++ | Glass Cannon II | Booster Pack++ | Booster Pack++ | Booster Pack++ | Booster Pack++ | — |

Tổng hợp:

| Phương án | `$` hiện (/15) | `$` = top F9 | `$` = lõi đã chọn | lõi đã chọn nằm trong các dòng (kể cả `$`) |
|---|---|---|---|---|
| (a) miễn phạt (hiện tại) | 15 | 14 | 11 | 13/15 |
| (b) `$` chịu phạt chung | 15 | 12 | 11 | 13/15 |
| (c1) `$` chỉ xét lõi kinh tế (kể cả eco+combat) | 13 | 10 | 7 | 13/15 |
| (c1b) `$` chỉ xét lõi kinh tế thuần (không combat) | 12 | 7 | 5 | 13/15 |
| (c2) `$` chỉ hiện khi vàng < 50 | 8 | 7 | 4 | 13/15 |
| (b)+(c1b) gộp | 12 | 6 | 7 | 14/15 |

"Lõi đã chọn" = lựa chọn của MỘT người chơi, không phải đáp án đúng.

### 1.3 Đọc kết quả

| Màn | (a) | (b) | (c1 / c1b) | (c2) | Nhận định |
|---|---|---|---|---|---|
| `dat_01` 2-1 | Birthday Reunion (0.739; dòng gộp `F9 / $`, kèm cảnh báo "phải chốt fast 9 từ 2-1") | Money Hungry (gold thuần; BR bị trừ 0.4 → 0.443) | c1: BR · c1b: Money Hungry | hiện (vàng 0) | **[Ý KIẾN]** BR là lõi ép F9, đứng dưới nhãn "Thiếu kinh tế" là sai ngữ nghĩa; (b) hoặc (c1b) sửa được |
| `minh_03` 2-1 | Seraphim's Staff (combat thuần) | giữ | Clear Mind (XP) | hiện | **[Ý KIẾN]** lõi combat dưới "thiếu kinh tế" vô nghĩa; (b) không sửa, (c1/c1b) sửa |
| `minh_04` 2-1 | Shimmerscale Essence (eco+combat) | giữ | c1 giữ · c1b: Going Long (vàng+XP) | hiện | c1b tốt hơn về ngữ nghĩa |
| `minh_05` 4-2 | Invested++ (lõi ép F9) | Jeweled Lotus II (combat) | Invested++ | ẩn (vàng 62) | (b) làm `$` rơi vào lõi combat; (c2) ẩn là hợp lý vì đã trên mốc lãi |
| `minh_06` 2-1 | Trade Sector (vàng + roll) | Seraphim's Staff | Trade Sector | hiện | **[Ý KIẾN]** Trade Sector (3 vàng + 1 roll mỗi vòng) hợp "thiếu tiền" hơn Seraphim's Staff; (b) làm xấu ca này |
| `minh_06` 3-2 | Explosive Growth (XP, ép F9) | Bonus Gifts+ (gold) | Explosive Growth | hiện (vàng 30) | (b) hợp lý: lõi gold thay lõi ép F9 |
| 4-2 các màn (vàng 53–80) | giữ top | đa số giữ | `minh_03` 4-2 không còn lõi eco → `—` | ẩn cả 5 | (c2) biến `$` thành thứ chỉ có ở 2-1/3-2 |

**[ĐO]** (b) đổi top `$` ở 4/15 màn: tốt hơn ở `dat_01` 2-1 và `minh_06` 3-2; xấu hơn ở `minh_05` 4-2 (sang lõi combat) và `minh_06` 2-1 (sang lõi combat). Phạt chung của (b) tính theo "lõi lệch hướng" chứ không theo "lõi hợp tiền", nên không trả lời đúng câu hỏi của dòng `$`. (c1b) và (c2) nhắm đúng vào ngữ nghĩa của `$`. (b)+(c1b) là phương án duy nhất làm "đã chọn nằm trong dòng" lên 14/15 (`minh_04` 2-1: Expected Unexpectedness); đó là 1 màn trong mẫu 15, không nên đọc quá.

**[Ý KIẾN]** Phương án đỡ rủi ro nhất: (c1b) (hoặc (c1) nếu coi eco+combat như Shimmerscale là chấp nhận được), thêm (c2) nếu muốn ẩn khi đã trên mốc lãi. Lý do: sửa thẳng chỗ sai ngữ nghĩa (combat / ép F9 dưới nhãn kinh tế), không đụng điểm F9/F8/R nên không đổi số liệu chính; (b) có 2 ca xấu đi. Cái giá: (c1b) làm `$` bớt trùng F9 (7/15), nên dòng `$` bắt đầu mang thông tin riêng và cần được giải thích. Nếu theo (b) phải sửa test `tests/test_off_plan_penalty.py:142-149`.

---

## Q2. Lõi lượt roll ở 4-2

### 2.1 Lõi cho roll được chào ở 4-2 [ĐO]

Nguồn: `data/augment_features.json` (`econ_type` có `reroll`, `live`), `data/augment_rounds.datatft.json` (vòng chào, khớp `offer_rounds`), mô tả cdragon `data/cdragon_cache/en_us.json`, nhãn `data/augment_plan_labels.json`.

| Lõi | Bậc | Vòng chào | Hiệu ứng (cdragon) | Nhãn hiện tại | Phạt hiện tại |
|---|---|---|---|---|---|
| Commerce Core | 3 | 4-2 | roll miễn phí ngay + mỗi vòng đến hết ván (hai hằng số 3 và 16 trong dữ liệu, tên bị mã hoá nên chưa biết cái nào là cái nào) | `none` (không nhãn) | không |
| Invested++ | 3 | 4-2 | +45 vàng; đầu vòng, mỗi 10 vàng trên 50 (tối đa 80) cho 1 roll | `fast9` | F8 và R −0.2 |
| Max Build | 2 | 4-2 | 10 roll ngay; đến cấp 9: +3 roll + 1 Champion Duplicator | `fast9` | F8 và R −0.3 |
| Rolling For Days | 1 | 3-2, 4-2 | 10 roll miễn phí | `none` | F9 −0.15 |

Không có lõi roll nào khác chào ở 4-2. Lõi roll chào ở vòng khác (không bàn ở 4-2): 2-1: Calculated Loss, Crafted Crafting, Epoch, Patience Is A Virtue, Prismatic Ticket, Shopping Spree, Trade Sector, Upward Mobility; 3-2: Cognitive Overload, Epic Rolldown (20 roll khi cấp 8, nhãn `fast`), Epoch+, Invested+, Prismatic Ticket, Recombobulator, Trade Sector+, Rolling For Days. Forge A Friend và Heroic Grab Bag++ cũng chào ở 4-2 (nhãn `reroll`) nhưng không cho lượt roll.

Cơ chế điểm ở 4-2 [ĐO]: hồ sơ R từ stage 4 dùng số của F8 nhưng `econ_type` rỗng (`by_stage: 4: {eco -0.10, power 0.20, econ_type {}}`, config `:128-129`). Nên chênh F8 − R của một lõi chưa nhãn rất nhỏ (≤ 0.013 trong bảng dưới); khác biệt lớn đến từ phạt nhãn.

### 2.2 Điểm theo hướng tại 5 màn dev 4-2 (nhãn hiện tại, S0)

Chỉ `minh_05` 4-2 có lõi roll thật (Invested++ trong 5/6 lần chào; Commerce Core ở lần chào thứ 5 rồi mất sau reroll; người chơi chọn Invested++ ở lần chào cuối). Các ô còn lại là **giả định**: thêm lõi đó làm thẻ thứ 4 vào 3 thẻ thật của màn, giữ nguyên trạng thái ván.

| Màn 4-2 | vàng · cấp · máu | Lõi | F9 | F8 | R | `$` | tốt nhất của 3 thẻ thật (F9 / F8 / R) |
|---|---|---|---|---|---|---|---|
| dat_01 | 53 · L7 · 76 | Commerce Core (giả định thêm) | 0.632 | 0.587 | 0.584 | 0.629 | 0.595 / 0.595 / 0.595 · thắng: fast9 |
| dat_01 | 53 · L7 · 76 | Invested++ (giả định thêm) | 0.533 | 0.387 | 0.344 | 0.530 | 0.595 / 0.595 / 0.595 · thắng: không |
| dat_01 | 53 · L7 · 76 | Max Build (giả định thêm) | 0.593 | 0.384 | 0.381 | 0.590 | 0.595 / 0.595 / 0.595 · thắng: không |
| dat_01 | 53 · L7 · 76 | Rolling For Days (giả định thêm) | 0.440 | 0.473 | 0.470 | 0.515 | 0.595 / 0.595 / 0.595 · thắng: không |
| minh_03 | 80 · L7 · 88 | Commerce Core (giả định thêm) | 0.652 | 0.607 | 0.604 | 0.664 | 0.574 / 0.604 / 0.604 · thắng: fast9,fast8,reroll |
| minh_03 | 80 · L7 · 88 | Invested++ (giả định thêm) | 0.553 | 0.403 | 0.392 | 0.565 | 0.574 / 0.604 / 0.604 · thắng: không |
| minh_03 | 80 · L7 · 88 | Max Build (giả định thêm) | 0.613 | 0.398 | 0.395 | 0.625 | 0.574 / 0.604 / 0.604 · thắng: fast9 |
| minh_03 | 80 · L7 · 88 | Rolling For Days (giả định thêm) | 0.457 | 0.493 | 0.490 | 0.550 | 0.574 / 0.604 / 0.604 · thắng: không |
| minh_04 | 62 · L7 · 53 | Commerce Core (giả định thêm) | 0.581 | 0.536 | 0.533 | 0.578 | 0.671 / 0.701 / 0.701 · thắng: không |
| minh_04 | 62 · L7 · 53 | Invested++ (giả định thêm) | 0.569 | 0.416 | 0.405 | 0.566 | 0.671 / 0.701 / 0.701 · thắng: không |
| minh_04 | 62 · L7 · 53 | Max Build (giả định thêm) | 0.542 | 0.348 | 0.346 | 0.539 | 0.671 / 0.701 / 0.701 · thắng: không |
| minh_04 | 62 · L7 · 53 | Rolling For Days (giả định thêm) | 0.471 | 0.509 | 0.506 | 0.551 | 0.671 / 0.701 / 0.701 · thắng: không |
| minh_05 | 62 · L7 · 66 | Commerce Core (giả định thêm) | 0.620 | 0.575 | 0.572 | 0.617 | 0.542 / 0.546 / 0.546 · thắng: fast9,fast8,reroll |
| minh_05 | 62 · L7 · 66 | Invested++ (thẻ thật) | 0.542 | 0.394 | 0.351 | 0.539 | 0.516 / 0.546 / 0.546 · thắng: fast9 |
| minh_05 | 62 · L7 · 66 | Max Build (giả định thêm) | 0.581 | 0.375 | 0.373 | 0.578 | 0.542 / 0.546 / 0.546 · thắng: fast9 |
| minh_05 | 62 · L7 · 66 | Rolling For Days (giả định thêm) | 0.448 | 0.482 | 0.479 | 0.524 | 0.542 / 0.546 / 0.546 · thắng: không |
| minh_06 | 53 · L7 · None | Commerce Core (giả định thêm) | 0.632 | 0.587 | 0.584 | 0.629 | 0.610 / 0.560 / 0.550 · thắng: fast9,fast8,reroll |
| minh_06 | 53 · L7 · None | Invested++ (giả định thêm) | 0.533 | 0.387 | 0.376 | 0.530 | 0.610 / 0.560 / 0.550 · thắng: không |
| minh_06 | 53 · L7 · None | Max Build (giả định thêm) | 0.593 | 0.384 | 0.381 | 0.590 | 0.610 / 0.560 / 0.550 · thắng: không |
| minh_06 | 53 · L7 · None | Rolling For Days (giả định thêm) | 0.440 | 0.473 | 0.470 | 0.515 | 0.610 / 0.560 / 0.550 · thắng: không |

Đọc [ĐO]: với nhãn hiện tại, Invested++ và Max Build có F8 ≈ R ≈ 0.35–0.41, thấp hơn F9 khoảng 0.15–0.2: hệ thống coi chúng thuộc người đi lên 9, không phải F8. Commerce Core (không nhãn, không phạt) cao ở cả ba hướng (F9 > F8 ≈ R). Rolling For Days thấp cả ba (≈ 0.44–0.49) vì `eco −0.10` của F8/R ở stage 4 và lõi không có `power`.

### 2.3 Đổi nhãn: màn dev nào đổi?

Hai kịch bản áp cho 4 lõi trên (patch trong process):

- **S1 = Fast8/9**: nhóm `fast`, không phạt F9/F8, R bị phạt 0.2.
- **S2 = nghiêng F8**: F8 không phạt, F9 và R bị phạt 0.15 (độ lớn là mẫu của tôi).

| Màn 4-2 | Lõi (giả định thêm thành thẻ thứ 4) | S0 hiện tại: F9/F8/R | S1 Fast8/9: F9/F8/R | S2 nghiêng F8: F9/F8/R |
|---|---|---|---|---|
| dat_01 | Commerce Core | 0.632*/0.587/0.584 | 0.632*/0.587/0.467 | 0.537/0.587/0.496 |
| dat_01 | Invested++ | 0.533/0.387/0.344 | 0.533/0.483/0.344 | 0.453/0.483/0.365 |
| dat_01 | Max Build | 0.593/0.384/0.381 | 0.593/0.548/0.436 | 0.504/0.548/0.463 |
| dat_01 | Rolling For Days | 0.440/0.473/0.470 | 0.518/0.473/0.376 | 0.440/0.473/0.399 |
| minh_03 | Commerce Core | 0.652*/0.607*/0.604* | 0.652*/0.607*/0.483 | 0.554/0.607*/0.513 |
| minh_03 | Invested++ | 0.553/0.403/0.392 | 0.553/0.503/0.392 | 0.470/0.503/0.416 |
| minh_03 | Max Build | 0.613*/0.398/0.395 | 0.613*/0.568/0.452 | 0.521/0.568/0.480 |
| minh_03 | Rolling For Days | 0.457/0.493/0.490 | 0.538/0.493/0.392 | 0.457/0.493/0.416 |
| minh_04 | Commerce Core | 0.581/0.536/0.533 | 0.581/0.536/0.426 | 0.494/0.536/0.453 |
| minh_04 | Invested++ | 0.569/0.416/0.405 | 0.569/0.520/0.405 | 0.484/0.520/0.430 |
| minh_04 | Max Build | 0.542/0.348/0.346 | 0.542/0.497/0.395 | 0.461/0.497/0.420 |
| minh_04 | Rolling For Days | 0.471/0.509/0.506 | 0.554/0.509/0.405 | 0.471/0.509/0.430 |
| minh_05 | Commerce Core | 0.620*/0.575*/0.572* | 0.620*/0.575*/0.458 | 0.527/0.575*/0.486 |
| minh_05 | Invested++ | 0.542*/0.394/0.351 | 0.542*/0.492/0.351 | 0.460/0.492/0.373 |
| minh_05 | Max Build | 0.581*/0.375/0.373 | 0.581*/0.536/0.426 | 0.494/0.536/0.453 |
| minh_05 | Rolling For Days | 0.448/0.482/0.479 | 0.527/0.482/0.383 | 0.448/0.482/0.407 |
| minh_06 | Commerce Core | 0.632*/0.587*/0.584* | 0.632*/0.587*/0.467 | 0.537/0.587*/0.496 |
| minh_06 | Invested++ | 0.533/0.387/0.376 | 0.533/0.483/0.376 | 0.453/0.483/0.399 |
| minh_06 | Max Build | 0.593/0.384/0.381 | 0.593/0.548/0.436 | 0.504/0.548/0.463 |
| minh_06 | Rolling For Days | 0.440/0.473/0.470 | 0.518/0.473/0.376 | 0.440/0.473/0.399 |

(dấu `*` = lõi đó là top của hướng khi đặt cạnh 3 thẻ thật)

Chạy lại logic của `eval_plan_advice` trên 15 màn dev với 4 lõi đổi nhãn [ĐO]:

| Kịch bản | Tắt | Bật | Đồng ý F9/F8/R | Tách hướng, lõi chọn có dấu | Màn khác S0 |
|---|---|---|---|---|---|
| S0 hiện tại | 9/15 | 12/15 | 8/15 | 6/7 | — |
| S1 Fast8/9 | 9/15 | 12/15 | 8/15 | 6/7 | không có |
| S2 nghiêng F8 | 9/15 | 11/15 | 9/15 | 5/6 | `minh_05` 4-2 |

- S1: không màn dev nào đổi top; chỉ F8 của Invested++ tăng 0.394 → 0.492 (vẫn dưới Hold The Line 0.546).
- S2: `minh_05` 4-2 top F9 chuyển từ Invested++ sang Hold The Line, trong khi `plan.route` của ván là `fast9` và người chơi chọn Invested++ → bật 12 → 11/15. Chỉ 1 màn, trong mẫu.
- Lần chào thứ 5 của `minh_05` 4-2 (Invested++, Hold The Line, Commerce Core): ở S0 Commerce Core đứng top cả F9/F8/R (0.620 / 0.575 / 0.572); S1 làm top R chuyển sang Hold The Line; S2 làm top F9 chuyển sang Hold The Line.

### 2.4 Khung "fast 8 roll down ở 4-1/4-2 thì ai hưởng?"

- **[ĐO]** Dev không có ca nào xác nhận hay bác bỏ: chỉ 1 màn có lõi roll ở 4-2 và ván đó là `fast9`. Không có ván dev `fast8` nào gặp lõi roll ở 4-2 (`minh_06` fast8 gặp Booster Pack++).
- **[ĐO]** Điểm hiện tại gần như không phân biệt F8 với R ở 4-2 (chênh ≤ 0.013); thứ tách là nhãn/phạt.
- **[Ý KIẾN]** Nếu bạn khẳng định lõi roll ngay (Commerce Core, Rolling For Days, phần 10 roll của Max Build) hợp F8 hơn R ở 4-2, nhãn đúng hơn là `fast` cho Commerce Core / Rolling For Days (hiện `none`), và Max Build dùng `penalty_by_plan` riêng (hiện phạt F8 0.3 ngang R). Tác động lên số dev: S1 không đổi số nào, nên đây là quyết định ngữ nghĩa, không đổi con số báo cáo; chỉ kiểu S2 (phạt F9) làm mất 1 ca dev, mà ca đó khớp nhãn F9 của Invested++.

---

## Q3. Chú thích `Fast8/9` ↔ panel F9/F8/R (không đổi code)

Thẻ ghi `Fast8/9` (`src/decision/scoring/plan_label.py:33` `GROUP_LABELS`; nhóm `fast89` = `fast9`+`fast8`, `GROUP_PLANS` `:36`) còn panel và nút tách F9 / F8 / R. Các chỗ có thể đặt chú thích [ĐO: danh sách vị trí; chưa kiểm chỗ có đủ diện tích không]:

| # | Vị trí | Hiện có | Ghi chú |
|---|---|---|---|
| 1 | `src/replay/widgets.py:905-907` | Tiêu đề panel "theo hướng đi" + gợi ý "chọn dòng hợp hướng của bạn" | Chỗ tự nhiên nhất ở replay: thêm "Fast8/9 = F9 + F8" |
| 2 | `src/replay/viewmodel.py:207-210` (`PLAN_CHOICES`) | Tooltip 4 nút `Mọi hướng / F9 / F8 / R` | Một lần sửa phủ cả replay (`widgets.py:1253-1264`, caption "Xem theo hướng") và live (`src/overlay/plan_controls.py:94-115`, dùng chung tuple) |
| 3 | `src/replay/widgets.py:859, 879` | Tooltip chip dòng hướng (chỉ tên nhãn) và tooltip cả dòng | Thêm giải nghĩa token/nhãn |
| 4 | `src/replay/overlay.py:113-117` (`plan_pills`); vẽ chip hai nửa `:333`, `:471` | Chip trên thẻ vẽ lên video (replay) | Overlay xuyên chuột, không có tooltip; chỉ chữ hiển thị được |
| 5 | `src/overlay/widgets/augment_panel.py:86` | Chip thẻ live (hai nửa cam / hồng) | Cũng không tooltip; chỗ nhận chuột duy nhất trên live là cụm nút `plan_controls.py` |
| 6 | `src/replay/theme.py:285` (`PLAN_SPLIT`) | Màu hai nửa | Màu gợi "F9 / F8" nhưng không có chữ giải thích |

**[Ý KIẾN]** Ít sửa nhất mà phủ cả hai bề mặt: #2 (tooltip nút, dùng chung replay + live) cộng #1 (dòng gợi ý ở replay).

---

## Việc để bạn quyết

| Câu | Cần quyết | Gợi ý của tôi (ý kiến) |
|---|---|---|
| Q1 | Chọn (a) giữ / (b) / (c1) / (c1b) / (c2) / gộp. Nếu đổi: sửa `plan_fit.py` hoặc `augment_advisor.py` và test `tests/test_off_plan_penalty.py:142-149` | (c1b), thêm (c2) nếu muốn ẩn khi vàng ≥ 50; (b) một mình không đủ |
| Q2 | Nhãn Commerce Core / Rolling For Days / Max Build ở 4-2 | Quyết theo luật người chơi; số dev không đổi với S1 |
| Q3 | Có thêm chú thích không, ở đâu | #2 + #1 |
