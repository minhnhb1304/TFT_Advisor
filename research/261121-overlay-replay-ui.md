# Overlay & Replay UI: Research Để Đại Tu

Nghiên cứu 2026-11-21/22, mức high: 9 agent = 3 chủ đề × EN/ZH/KO, mỗi agent 5–8 vòng; lead tự
xem ảnh then chốt và đọc lại nguồn chính sách. Báo cáo con ở [261121-overlay-replay-ui/](261121-overlay-replay-ui/),
ảnh ở `img/`. Giới hạn chung: Reddit, Bilibili, vài trang hãng chặn công cụ đọc web, nên phản hồi
người dùng phần lớn lấy từ đoạn trích tìm kiếm.

## Khuyến nghị

1. **Replay là mặt chính, overlay live tối giản.** Riot khuyến khích phân tích sau trận và cấm kết
   luận thay người chơi trong trận. Lý do, điểm chi tiết, so "bạn chọn / gợi ý" chuyển hết sang replay.
2. **Overlay live: mỗi thẻ một chip cố định ở đáy thẻ** (trên nút đổi, không che mô tả), gồm chữ bậc
   + token hướng ngắn (F9/F8/R kèm màu). Bỏ khỏi live: thanh điểm, hạng, viền CHỌN chung, số thô.
3. **Chỉ làm nổi bật khi một thẻ vượt rõ** (theo dải chênh điểm, xem mục Dải). Sát nút thì nói "sát nút".
4. **Replay theo bố cục chess.com Game Review**: video ~60–65% trái; phải là bong bóng một dòng
   (bạn chọn · gợi ý · chênh · mức), nút Giải thích / Tiếp, ba cột thẻ có nhãn "Bạn chọn", timeline
   có mốc tô màu theo mức, phím nhảy giữa các màn chọn lõi.
5. **Một hệ nghĩa chung** cho live và replay: cùng dải mức, cùng token và màu hướng, màu luôn kèm chữ.

## Chính sách Riot (lead đã đọc nguồn gốc 2026-11-21)

| Nguồn | Nội dung |
|---|---|
| [developer.riotgames.com/docs/tft](https://developer.riotgames.com/docs/tft) | "Having a static recommendation for a player pre-game is acceptable"; "Issues arise when the recommendations adjust in real time based on the player's actions in game…"; augment: "An app cannot make suggestions based on the player's current game state"; "Products should not remove game decisions, but may highlight decisions that are important" (được đưa nhiều lựa chọn); Not approved: "Apps that dictate player decisions", "Apps that provide dynamic, real-time information" |
| [support: third-party-applications](https://support.riotgames.com/en-us/riot/events/third-party-applications) (2025-02-10) | Cấm "Drawing conclusions for you during gameplay (ie we want to see you play the game first, then analyze and reflect later!)" |

Hệ quả, nói thẳng: overlay live gợi ý theo trạng thái trận **vẫn trái chính sách TFT dù thiết kế
gọn đến đâu**; thiết kế chỉ giảm mức "ra lệnh", không hợp lệ hoá. Luận văn nên trình bày overlay live
là nguyên mẫu nghiên cứu không phát hành, replay là mặt dùng được (đã ghi từ
[261007-overwolf-overlay](261007-overwolf-overlay.md); nay có trích nguyên văn).

## Overlay live: luật thiết kế (hội tụ cả 3 ngôn ngữ)

| # | Luật | Bằng chứng chính |
|---|---|---|
| 1 | Một thẻ, một khối tín hiệu, mọi tín hiệu suy từ cùng một điểm (không thể mâu thuẫn) | MetaTFT chip đáy thẻ ([ảnh](261121-overlay-replay-ui/img/en-metatft-1.png)); 虎牙 một huy hiệu bậc ([ảnh](261121-overlay-replay-ui/img/zh-huya-1.png)); Hick: hiện ~12 kích thích, mục tiêu ~4 (zh-overlay-ux) |
| 2 | Đọc được bằng khoé mắt: một chữ lớn; chuỗi chữ và sắc độ không lọt vào thị giác ngoại vi | Riot "Clarity in League"; nghiên cứu thị giác ngoại vi (en-overlay-ux) |
| 3 | Nổi bật chỉ ngoại lệ; tín hiệu đổi thẻ chỉ ở nút đổi khi được khuyên | 金铲铲 智能助手 精简: chỉ highlight lõi 质变, bỏ chữ ([news.qq.com](https://news.qq.com/rain/a/20260626A02DSI00)) |
| 4 | Lý do trong trận ≤ 2 chữ hoặc icon; "vì sao" đầy đủ ở replay | Dota 2 (N=111): "what" ngắn giúp, "why" chi tiết tăng tải; giải thích dài không giảm làm-theo-mù (en-overlay-ux) |
| 5 | Không số thô trong trận; độ tin 3 mức chỉ khi điểm đã hiệu chuẩn | "Nghịch lý giải thích", % bị đọc thành giấy phép (zh); gợi ý AI đưa trước khi nghĩ: làm theo cả khi sai 41% → 59% (arXiv 2306.07458) |
| 6 | Mặc định chế độ gọn, phím chuyển đầy đủ / tắt (overlay click-through không có hover) | Tencent 完整 / 精简 / 关闭 |
| 7 | Màu kèm chữ/hình; bảng Wong; bỏ cặp đỏ–xanh lá; chữ ≥ 18 px ở 1080p trên nền đặc, tương phản ≥ 4,5:1 | XAG 101–103; 5,9% nam Hàn có sắc giác đỏ–xanh (ko-overlay-ux) |
| 8 | Chuyển động chỉ một nhịp khi gợi ý đổi | en-overlay-ux |

## Replay: luật thiết kế

| # | Luật | Bằng chứng |
|---|---|---|
| 1 | Bố cục video trái ~60–65%, cột phải: bong bóng một dòng → nút → ba cột thẻ → timeline nhỏ → điều khiển | chess.com Game Review ([ảnh](261121-overlay-replay-ui/img/en-replay-chesscom-1.png)) |
| 2 | Lựa chọn thật chèn vào bảng ứng viên: cột "Bạn chọn" + chênh so với thẻ đầu; khớp thì "✓ Khớp" | LizzieYzy "3(实战) ↓-4.6"; lichess "(-0.41 → 0.14) Inaccuracy. Bd7 was best." |
| 3 | Chênh điểm chia **dải có tên** (khớp / sát nút / lệch / lệch xa), số luôn kèm chữ | chess.com dải 0/0,02/0,05/0,10/0,20; 弈客 疑问手/不妥/恶手; 타이젬 6 mức |
| 4 | Mốc timeline tô màu theo dải, bấm để nhảy; phím tới/lùi màn chọn lõi, dừng ~2 s trước màn | KaTrain `n`/`Shift+n`; lichess ←/→, Home/End, `a` ẩn/hiện mũi tên, `?` trợ giúp |
| 5 | Mức chi tiết bằng tab: Kết luận (mặc định) / Chi tiết điểm `gốc + Δ hướng = tổng` / Toàn ván | 野狐 3 tab; 海斗小助手 "76+40=116" ([ảnh](261121-overlay-replay-ui/img/zh-haidou-1.png)); Leetify thanh theo vòng |
| 6 | Tóm tắt ván: "khớp gợi ý 2/3", mỗi lần lệch là link nhảy | 天天象棋 报告; chess.com tổng kết |
| 7 | Trên video: viền thẻ được gợi ý và thẻ đã chọn, khác cả màu lẫn kiểu viền | chess.com mũi tên xanh/đỏ |
| 8 | Tuỳ chọn "đoán trước": ẩn gợi ý tới khi người xem chọn (hợp buổi bảo vệ) | chess.com Retry |

Khoảng trống: không tìm thấy công cụ TFT nào (EN/ZH/KO) so lõi người chơi chọn với gợi ý và giải thích
quyết định; lolchess/DAK.GG chỉ có thống kê theo vòng, công cụ Trung chỉ có 战绩 + tua video. Đây là
phần đóng góp riêng của replay.

## Dải chênh điểm: nối với câu 3 của nhãn hướng

Cả ba nguồn replay dùng dải cố định, không một "đáp án đúng". Đề xuất dùng **một bộ dải** cho cả live
(ngưỡng nổi bật, "sát nút") và replay (mức của lựa chọn). Ngưỡng phải lấy từ dữ liệu dev của mình,
không chép cờ vua. Dev 2026-11-21: khoảng hơn hướng kế tiếp có khe tự nhiên 0,015–0,022
([plan-labels.md](../docs/directional-augment/plan-labels.md)).

## Bất đồng giữa nguồn

| Chủ đề | Bên A | Bên B | Gợi ý |
|---|---|---|---|
| Điểm sát nhau | Không nổi bật thẻ nào (ZH) | Nổi bật thẻ đầu + ghi "sát nút" (KO) | Chọn B: vẫn trả lời được, nói rõ độ chắc |
| Nhãn hướng "mượn" | Bỏ, thay dòng dự phòng "Reroll → B" (EN) | Đã chốt phương án b: hướng trống vẫn hiện thẻ cao nhất (mình, 2026-11-21) | Cần người chơi quyết: nhãn mờ trên thẻ hay dòng dự phòng ngoài thẻ |
| Hiện mọi hướng hay chỉ hướng của mình | Chỉ hướng người chơi chọn (Mobalytics, TFT Academy, OP.GG) | Hiện mọi hướng (thiết kế hiện tại, không suy hướng) | Người chơi **tự chọn** hướng bằng phím là hợp lệ với quyết định "không suy hướng" |
| Số trong trận | Bỏ (ZH, EN) | OP.GG / 海斗 hiện số | Bỏ ở live, giữ ở replay |

## Chưa trả lời

- Không có nghiên cứu nào về overlay màn chọn của game auto-battler; bằng chứng đến từ FPS/MOBA, y khoa, trực quan hoá.
- Điểm của mình đã hiệu chuẩn chưa (điều kiện của luật 5 live): cần đo trên held-out.
- Thời gian đọc thật: đo trong playtest từ lúc màn mở tới lúc chọn.
- Chưa có ảnh Set 18 của overlay MetaTFT/Mobalytics/TFT Academy; ảnh MetaTFT là Set 9.

## Related

- Báo cáo con: [en](261121-overlay-replay-ui/en-tft-apps.md)/[zh](261121-overlay-replay-ui/zh-tft-apps.md)/[ko](261121-overlay-replay-ui/ko-tft-apps.md) app TFT ·
  [en](261121-overlay-replay-ui/en-overlay-ux.md)/[zh](261121-overlay-replay-ui/zh-overlay-ux.md)/[ko](261121-overlay-replay-ui/ko-overlay-ux.md) UX overlay ·
  [en](261121-overlay-replay-ui/en-replay-ui.md)/[zh](261121-overlay-replay-ui/zh-replay-ui.md)/[ko](261121-overlay-replay-ui/ko-replay-ui.md) replay
- [261007-blitz-overlay.md](261007-blitz-overlay.md) · [261007-overwolf-overlay.md](261007-overwolf-overlay.md) · [plan-labels.md](../docs/directional-augment/plan-labels.md)
