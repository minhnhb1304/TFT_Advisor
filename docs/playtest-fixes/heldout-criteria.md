# Heldout Criteria

> Tiêu chí chấm held-out, **ghi trước khi chấm** (đăng ký trước). Chấm một lần sau khi đóng băng số 2026-12-21
> (`scripts/eval_plan_advice.py --heldout --freeze-ok`). Commit chứa file này là mốc thời gian.

Held-out: 19 ván / 57 màn, nhóm A `minh` 18 màn · B `dat` (16:10) + `chien` 15 · C `maris` (VOD giải) 24.

## (a) Chỉ số — chốt 2026-12-19

| Vai trò | Chỉ số | Cách đọc |
|---|---|---|
| **Chính (duy nhất)** | so cặp **bật vs chỉ bậc** trên cùng màn | đếm màn bật đúng/chỉ bậc sai và ngược lại; sign test (McNemar chính xác) **hai phía, α = 0,05**; màn hòa điểm chia lẻ → chỉ xét dấu chênh lệch |
| Phụ | bật vs tắt (ablation hướng) | cùng sign test, chỉ mô tả |
| Phụ | top-1 (CI Wilson), hạng TB, theo vòng 2-1/3-2/4-2 | mô tả |
| Phụ | tách nhóm A / B / C | mô tả, không kiểm định từng nhóm (ít màn); C độc lập nhất |
| **Xếp bét — ghi đầy đủ** | tỉ lệ lõi người chơi chọn bị xếp cuối | mọi phương pháp (ngẫu nhiên, chỉ bậc, tắt, bật) kèm CI; tách nhóm và vòng; **liệt kê từng màn bật xếp bét** (ván, vòng, lõi chọn, lõi bật đưa lên) |

- Mốc top-1 bật ≥ 0,55 tốt / 0,45–0,55 chấp nhận nếu hơn chỉ bậc, xếp bét ≤ 15%: **chỉ mô tả**, không kết luận đạt/không đạt (CI 57 màn ~±0,13). Báo cáo: vài dòng.
- Dev 0,67 đã tinh chỉnh trên chính dev: held-out thấp hơn là bình thường; dev chỉ để tham khảo.
- Tham chiếu dev (2026-12-18, `advice_20261218T164036Z.json`): bật vs chỉ bậc 12/3 (p = 0,035); bật vs tắt 9/1 (p = 0,021); tắt vs chỉ bậc 7/9 (p = 0,80).

## Diễn giải viết trước

| Kết quả | Câu kết luận |
|---|---|
| bật > chỉ bậc, p < 0,05 | Gợi ý theo hướng tốt hơn bảng bậc trên dữ liệu chưa thấy |
| bật > chỉ bậc, p ≥ 0,05 | Cùng chiều với dev nhưng chưa đủ dữ liệu để khẳng định |
| bật ≤ chỉ bậc | Kết quả âm, báo thật; phân tích theo nhóm/vòng, không sửa engine theo đó |

## (e) Lõi thưởng ngẫu nhiên — chốt 2026-12-18

Xúc Xắc Ma Pháp, Quay Trúng Thưởng, Kỳ Vọng Bất Ngờ trung lập với hướng (commit `4613a3a`). Phát hiện lúc gắn nhãn
held-out; sửa theo bảng loot 18.6 + một quy tắc, không theo kết quả chấm. Báo tách 2 màn held-out chọn lõi này
(`dat_02` 3-2, `maris_05` 2-1).

## (b) Script in so cặp + màn xếp bét — xong 2026-12-19

`scripts/eval_plan_advice.py` in cho mỗi phạm vi (dev, A, B, C, held-out gộp): xếp bét theo vòng, so cặp
(bật vs chỉ bậc, bật vs tắt, tắt vs chỉ bậc) kèm p hai phía, và danh sách màn bật xếp bét; ghi vào run JSON
(`summaries.<phạm vi>.paired`, `.bottom_on`). Chỉ in, không đổi điểm. Hàm: `sign_test`, `paired`,
`bottom_screens` trong `src/eval/advice_metrics.py`. Kiểm trên dev: 12/3, p = 0,035.

## (c) Theo hạng cuối — chốt 2026-12-19

Tách màn theo hạng cuối của ván: top 4 (1–4) / bot 4 (5–8). In một dòng mỗi nhóm: số màn, top-1 và xếp bét
của bật và chỉ bậc. **Chỉ mô tả**: không kiểm định, không loại ván, không dùng để giải thích kết quả chính.
Held-out: top 4 = 10 ván, bot 4 = 9 ván (cả ba người chơi có ván ở hai phía). Dev toàn top 4 (không so được).
Báo cáo: 1–2 dòng.

## (d) Độ chính xác đọc — số TRƯỚC KHI SỬA (2026-12-19)

Code hiện tại (sau `4613a3a`) đọc lại 19 video held-out (`draft_playtest_labels.py` + `prefill_trait_labels.py`,
tham số mặc định), so nhãn đã duyệt bằng `scripts/eval_draft_accuracy.py --drafts`. Không đụng điểm chọn lõi
(chấm trên nhãn đã duyệt). Sửa bộ đọc sau mốc này: số đo lại ghi "sau sửa, không độc lập".

| Chỉ số | 16:9 tự quay | 16:10 | VOD giải | Tổng |
|---|---|---|---|---|
| Thẻ (từng ô) | 0,977 | 0,909 | 0,908 | 0,934 (563/603) |
| Offer đủ 3 thẻ | 0,959 | 0,818 | 0,795 | 0,861 |
| Ô đổi | 0,986 | 0,929 | 0,900 | 0,938 |
| Vòng (stage) | 1,000 | 0,083 | 0,417 | 0,561 |
| HUD vàng / cấp / xp | 1,000 | 1,000 | 0,958 | 0,982 |
| HUD máu | 0,714 | 0,667 | 0,870 | 0,768 |
| HUD chuỗi | 1,000 | 0,417 | 0,833 | 0,807 |
| Tộc/hệ (cả bảng) | 1,000 | 1,000 | 1,000 | 1,000 |

Lỗi thẻ (40 ô): 18 ô thuộc 6 offer không bắt được, 16 ô OCR ra tên nhưng không khớp được lõi (dấu tiếng Việt
rơi), 5 nhầm lõi khác, 1 nhầm biến thể (I/II). Bản nháp lúc gắn nhãn (git) cho cùng số thẻ 0,934.

### Sau sửa (2026-12-19) — KHÔNG độc lập (sửa sau khi nhìn lỗi held-out)

| Chỉ số | Trước | Sau | Sửa gì |
|---|---|---|---|
| Thẻ (từng ô) | 0,934 | 0,985 (594/603) | khớp khung phụ âm khi OCR rơi nguyên âm có dấu; hậu tố "Il" → II; tách offer đổi 2 ô liền tay theo thứ tự bấm |
| Offer đủ 3 thẻ | 0,861 | 0,975 | như trên |
| Ô đổi | 0,938 | 0,965 | như trên |
| Vòng | 0,561 | 0,982 | "4.2" → 4-2 (16:10); bỏ chữ màu (donate VOD); ô "1-4" màn 1 lệch phải; vòng kế tiếp của HUD trước màn |
| HUD máu | 0,768 | 1,000 (57/57)* | tìm khung máu riêng của người chơi bằng so mẫu (mẫu cắt từ dev); vòng vàng là dấu top 1, không phải người chơi |
| HUD vàng / cấp / xp | 0,982 | 1,000 / 0,982 / 1,000 | lấy mẫu HUD 2 khung/giây (VOD cắt bàn, thanh dưới chỉ hiện chớp nhoáng) |
| HUD chuỗi | 0,807 | 1,000 (57/57)* | cache so cả màu lửa; số chuỗi neo giữa (16:10); thanh dưới ẩn → bỏ trống; 2 khung/giây |

\* Trên nhãn đã duyệt lại (dưới). Cùng nhãn đó, bộ đọc cũ: máu 0,719, chuỗi 0,789 — thấp hơn số "Trước" vì vài nhãn
cũ lấy từ bản nháp nên khớp lỗi của bộ đọc cũ. Cấp sai 1: `dat_03` 2-1 đọc 3, nhãn 2 — ảnh ghi "Cấp 3 0/6", nhãn
nghi sai (lấy từ khung bảng thông tin che ô cấp), chưa sửa vì cấp không nằm trong đợt duyệt.

**Duyệt lại máu + chuỗi — xong 2026-12-19, trước khi chấm gợi ý held-out.** Quy ước: giá trị HUD **cuối cùng trước
khi mở màn** chọn lõi (màn chọn lõi che thanh dưới; chuỗi chỉ cập nhật sau combat nên cuối vòng trước = đầu vòng
sau). Duyệt **mù, đủ 57/57 màn** bằng `scripts/review_hud_labels.py` (chỉ ảnh, không hiện nhãn cũ hay số máy đọc),
0 màn "không rõ". Nhật ký `data/eval/hud_review.json`: **8 nhãn đổi** (máu 4: `minh_09` 4-2 1→54, `dat_04` 4-2
2→47, `maris_06` 3-2 68→56, `maris_05` 4-2 trống→15; chuỗi 4: `dat_02` 3-2 1→2, `dat_02` 4-2 -8→-1, `dat_05` 3-2
0→-1, `maris_04` 3-2 -2→1). Hai giá trị nhập nhầm lúc duyệt được người duyệt sửa lại theo ảnh (nhật ký giữ cả hai lần).

## Related

- [Dataset split](dataset-split.md) — chia dev / held-out và kỷ luật giữ held-out sạch
- [Eval dataset](eval-dataset.md) — định dạng nhãn và các chỉ số
