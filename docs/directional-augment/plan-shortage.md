# Plan Shortage

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

"Thiếu tài nguyên" theo hướng đã chốt, thay dòng `$` "Thiếu kinh tế". Chốt với người chơi
(Challenger) 2026-12-06; research: [plan-econ-needs](../../local_docs/research/261206-plan-econ-needs.md).

## Nguyên tắc

| # | Luật |
|---|---|
| 1 | Thiếu chỉ xác định khi **đã chốt bài** và ước lượng được tài nguyên bài cần: thiếu = cần − có |
| 2 | Hệ thống không đọc bàn cờ: "bài đã chốt" = **hướng người chơi bấm** (F9 / F8 / R). `Mọi hướng` và 2-1: không xét |
| 3 | Bỏ hướng `$` khỏi hàng hướng (panel, overlay, chấm) |
| 4 | **Đủ tiền thì không cộng lõi tiền**, bất kể máu. Máu chỉ điều chỉnh mức cộng khi đã thiếu |
| 5 | Máu là tài nguyên đổi ra vàng: mỗi mạng dư = thêm một vòng được thua để tích tiền |

## Bảng "cần" (ở vòng chọn lõi, đọc HUD)

| Hướng | 3-2 | 4-2 |
|---|---|---|
| Fast 9 | ≥ 50 vàng | lên L8 và còn ≥ 40 |
| Fast 8 | ≥ 30 vàng | lên L8 và còn ~30 để roll down (chấp nhận được) |
| Reroll | ≥ 50 vàng | ≥ 50 vàng, không đòi cấp |

Vàng lên cấp mục tiêu tính từ XP trên HUD. Reroll một hồ sơ cho cả 3 kiểu: 1 vàng xong form
~3-4/3-5, 2 vàng ~3-7/4-1, 3 vàng ~4-5/4-7, nên ở 3-2 cả ba cần tiền, ở 4-2 mốc trên bắt reroll 3 vàng
đang slow roll và reroll 1–2 vàng "đen" chưa xong.

Reroll 4-2 chỉ xét vàng (2026-12-25): reroll không đi theo đường cấp; 4 ván reroll dev giữ ~50 vàng suốt stage 3–4
mà cấp ở 4-2 lúc 6 lúc 7, luật cũ đòi L7 gắn nhầm minh_01 4-2.

## Mạng (máu)

Máu mất khi thua: stage 4 = 8 + 1/tướng địch còn sống, stage 5 = 10 + 1/tướng (từ 14.8;
[tacter](https://www.tacter.com/tft/guides/new-player-damage-system-tft-set-11-patch-148-de50e615)).
Thua sát ở stage 4 ≈ 9–11 máu ≈ **1 mạng ~10 máu**. Fast 9 thường đánh tới còn 1 mạng (~40% ván);
2–3 mạng là đẹp nhất (thời gian, bảo hiểm). **30 máu** = mốc phải đẩy nhanh lên 9, không phải bỏ Fast 9.

## Thiếu tiền thì cộng gì

Lõi tiền chia hai loại:

| Loại | Định nghĩa | Ví dụ |
|---|---|---|
| **Tiền ngay** | cho vàng / lượt roll / XP dùng được ngay vòng này | Rolling For Days, Invested++, Commerce Core |
| **Tích lũy** | lãi, thu nhập mỗi vòng | Money Hungry, Hustler |

"Tiền ngay" là **con số** `gold_now` (vàng dùng được ngay vòng này), không phải có/không
(người chơi 2026-12-06: Kingslayer 1 vàng ≠ Invested++ 45 vàng). Quy đổi:

| Lõi cho | Vàng ngay |
|---|---|
| vàng / 1 lượt roll | = số vàng / 2 vàng |
| XP | phần chẵn: 2 XP = 2 vàng, XP lẻ vô giá trị (chỉ có giá khi đang lẻ 1 XP từ nguồn khác) |
| tướng 1–4 vàng | giá bán ("trả tướng là trả tiền", tướng cho chưa chắc dùng được) |
| tướng 5 vàng | 0 (tiếc khi phải bán, rate thấp) |
| đồ, ấn, mảnh, Máy Sao Chép, lõi ngẫu nhiên | 0 ("đồ là đồ, không phải tiền") |
| phần cho dần (mỗi vòng, sau N vòng, khi lên cấp) | không tính vào ngay = tích lũy |

Tự tính từ mô tả cdragon; người chơi sửa đè trên tab hub **Nhãn hướng** (cột "Vàng ngay").
Mức cộng khi thiếu tỉ lệ với vàng ngay so với lượng thiếu.

| Hướng | Đủ tiền | Thiếu, nhiều máu | Thiếu, ít máu (~30) |
|---|---|---|---|
| Fast 9 | chấm như thường | cộng lõi tiền vừa (ngay + tích lũy) | cộng **mạnh nhất**, ưu tiên tiền ngay; tắt cú đẩy combat của `tempo_fit` (combat trên bàn yếu không cứu được ai) |
| Fast 8 | chấm như thường | chỉ cộng **tiền ngay** (roll down ngay vòng này) | như cột trái: F8 không đổi máu lấy thời gian |
| Reroll | chấm như thường | như F8 nhưng **nhẹ hơn**; lõi tích lũy vẫn được cộng | như F8, nhẹ hơn |

Ô "Fast 9, đủ tiền, ít máu": giữ như thường (`tempo_fit` đẩy sức mạnh ngay để sống tới lúc lên 9;
chỉ 1 lõi XP chào ở 4-2 nên không thêm luật).

## Thứ tự làm

1. Cột "tiền ngay" trên hub + bảng nhãn đọc được → người chơi duyệt.
2. Điểm: bảng "cần" vào config, tính thiếu từ HUD, cộng theo bảng trên; bỏ hướng `cash`. Chạy dev trước/sau.
3. UI (cảnh báo thiếu trên dòng hướng đang chọn): **xong 2026-12-12 trên replay web**. `PlanAdvice.shortages`
   (`PlanSettings.shortage_of`) → `by_plan[k].shortage`; nút hướng đang chọn ghi `F9−24` (rê chuột: lý do đầy đủ),
   dòng kết luận thêm `⚠ thiếu ~24 vàng cho mốc 4-2 (lên 8 + giữ 40)`. `Mọi hướng` và 2-1 không hiện.
   Overlay live (PyQt) chưa hiện: không còn test live sau 2026-12-02.

## Related

- [plan-labels.md](plan-labels.md) · [plan-selector.md](plan-selector.md) · [plan-conditioned-advice.md](plan-conditioned-advice.md)
