# Bảng "cần" kinh tế theo hướng ở 3-2 / 4-2

Research 2026-12-06, mode medium, EN + ZH + tài liệu local. Chi tiết:
[en](261206-plan-econ-needs/en-gold-thresholds.md) ·
[zh](261206-plan-econ-needs/zh-gold-thresholds.md) ·
[local](261206-plan-econ-needs/local-sources.md).
Mục đích: "thiếu" = cần (theo hướng đã chốt) − đang có (HUD), xem `local_docs/next-steps.md` mục 0.2.

## Kết luận

- **Nguồn ngoài mỏng.** Không nguồn Set 18 nào cho đủ mốc vàng ở 3-2 / 4-2. Mobalytics trả 403 (chỉ có snippet); NGA/zhihu/bilibili chặn. PDF `economy_in_tft` là mô hình lãi, không có mốc theo hướng.
- **Mô hình đề xuất:** cần(hướng, mốc) = **vàng để lên cấp mục tiêu** (từ XP trên HUD) + **vàng hướng muốn còn lại** (ngân sách roll hoặc tiền giữ). Số do người chơi (Challenger) chốt, nguồn dưới đây chỉ làm điểm tựa.
- **Dữ liệu thật lệch sách 1 cấp:** 10 ván có `plan.route` đều L5 ở 3-2 (sách L6), L7 ở 4-2 (sách L8). F8 và F9 ở 4-2 giống nhau (L7, > 50 vàng): khác nhau ở việc **sắp làm** (F8 lên 8 rồi roll, F9 lên 8 rồi giữ).

## Điểm tựa từ nguồn

| Hướng | 3-2 | 4-2 | Máu | Nguồn (độ tin) |
|---|---|---|---|---|
| Fast 9 | L6, không roll, không bắt buộc giữ 50 | L7 ở 4-1 với ≥ 50; lên 8 rồi giữ ≥ 30–50; 8→9 tốn 68 vàng (18.2); tới 9 với ~20 để tìm tướng 5 vàng | Top-4 trung bình 65 máu ở 4-1; dưới ~40 bỏ F9 (code `min_hp` 40) | Mobalytics snippet (thấp), tftsense (cao), metabot (vừa) |
| Fast 8 | L6 | Lên 8 ở 4-1/4-2 với ~50, roll down ~30–40 (về ~10) | < 40: đứng 7 roll ~15; ≥ 60: giữ lên 8 | Reddit/17173 (thấp–vừa), ZH 10.3 (vừa) |
| Reroll 1 vàng | L4–5, đã roll ở 3-1 (về ≥ 32 hoặc ~20), slow roll trên 50 | thường đã đủ form | 60–80 lý tưởng | BunnyMuffins (vừa) |
| Reroll 2 vàng | L6, roll ở 3-2, slow roll trên 50 | tìm 3 sao trước 4-1 | — | BunnyMuffins (vừa) |
| Reroll 3 vàng | L6, chưa roll | L7, slow roll trên 50 | — | metabot (vừa) |

Vàng kỳ vọng để lên 3 sao khi đã có 3 bản: ~70 (1 vàng), ~90 (2 vàng), ~110 (3 vàng): snippet zhihu, suy từ xác suất (thấp).

## HUD thật (10 ván có `plan.route`)

| Ván | Hướng | 3-2 (vàng · cấp · máu) | 4-2 |
|---|---|---|---|
| dat_01 | fast9 | 40 · L5 · 96 | 53 · L7 · 76 |
| minh_03 | fast9 | 50 · L5 · 100 | 80 · L7 · 88 |
| minh_05 | fast9 | 46 · L5 · 87 | 62 · L7 · 66 |
| minh_11 | fast9 | 50 · L5 · 75 | 81 · L7 · 35 |
| minh_06 | fast8 | 30 · L5 · 87 | 53 · L7 · — |
| minh_12 | fast8 | 50 · L5 · 62 | 54 · L7 · 53 |
| minh_04 | reroll1 | 55 · L4 · 73 | 62 · L7 · 53 |
| minh_14 | reroll1 | 52 · L4 · 79 | 46 · L5 · 62 |
| chien_01 | reroll3 | 52 · L5 · 71 | 59 · L7 · 40 |
| minh_13 | reroll3 | 55 · L5 · 65 | 52 · L7 · 20 |

`minh_11`–`14`, `chien_01` là held-out: chỉ dùng để mô tả, **không** chỉnh ngưỡng theo chúng.

## Mâu thuẫn / câu hỏi mở

- Reroll là 3 hồ sơ khác nhau (1/2/3 vàng) nhưng hệ thống chỉ có một nút R.
- Fast 9 giữ bao nhiêu sau khi lên 8: 30 (snippet) hay 50 (ZH, lãi tối đa).
- XP: HUD cho L7→8 = 56, L8→9 = 68/66; cần kiểm lại trước khi quy XP ra vàng.

## Related

- [Luật nhịp cấp](261113-tft-leveling-rules.md) · [Câu hỏi mở 12-06](261206-open-plan-questions/evidence.md)
