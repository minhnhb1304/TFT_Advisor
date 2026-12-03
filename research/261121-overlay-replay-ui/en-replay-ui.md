# en-replay-ui

Researcher EN, 8 iteration. Scope: UI/UX của replay / post-game review giải thích quyết định. Không bàn live overlay.

## Tóm tắt

- Mẫu chuẩn nhất là **chess.com Game Review**: bàn cờ ~60% bên trái, panel ~40% bên phải xếp từ trên xuống: coach bubble (icon phân loại + 1 câu lý do + eval chip) → nút ngữ cảnh (Best / Explain / Next) → move list có icon → eval graph có chấm màu → transport controls ([img](img/en-replay-chesscom-1.png)).
- "Bạn chơi X vs nên chơi Y + cái giá" có format gọn đã được chứng minh: lichess `(-0.41 → 0.14) Inaccuracy. Bd7 was best.` ([lila source](https://github.com/lichess-org/lila/blob/master/modules/tree/src/main/Advice.scala)); GTO Wizard: action + EV loss, màu xanh/vàng/đỏ ([help](https://help.gtowizard.com/tips-and-tricks-to-study-analyzed-hands/)).
- Uncertainty: mọi tool dùng **dải ngưỡng** chứ không phải 1 đáp án duy nhất — chess.com Best/Excellent/Good gần như tương đương ([thresholds](https://support.chess.com/en/articles/8572705-how-are-moves-classified-what-is-a-blunder-or-brilliant-and-etc)); GTO Wizard coi mixed strategy là "correct", chỉ đánh inaccuracy khi action <3.5% frequency.
- TFT-specific (MetaTFT/TFT Academy) mạnh về **dữ liệu theo stage** (graph Position/Health/Level/Gold by Stage + Stage History) nhưng yếu về giải thích quyết định — đó là khoảng trống luận văn có thể lấp.

## Bảng pattern theo tool

| Pattern | Tool | Nguồn | Ảnh | Áp dụng cho viewer |
|---|---|---|---|---|
| Coach bubble: icon phân loại + "X is a blunder" + eval chip + 1 câu lý do | chess.com | [redesign](https://support.chess.com/en/articles/9363826-game-review-redesign) | en-replay-chesscom-1.png | Verdict card = "PICK slot 2 — bạn chọn slot 1 (Δ −12)" + 1 reason; chi tiết ẩn sau nút |
| Nút ngữ cảnh: Best/Explain chỉ hiện khi nước đi không tốt nhất; Next luôn có | chess.com | như trên | en-replay-chesscom-2.png | Nút "Xem breakdown" chỉ nổi bật khi pick ≠ advice |
| Key Moments + Next: nhảy giữa các nước quan trọng, không phải mọi nước | chess.com | [terms](https://www.chess.com/terms/game-review) | — | Chỉ 3 điểm 2-1/3-2/4-2; Next/Prev nhảy screen |
| Retry: cho người chơi đoán trước khi lộ đáp án | chess.com, lichess "Learn from your mistakes" | [lichess blog](https://lichess.org/blog/WFvLpiQAACMA8e9D/learn-from-your-mistakes) | — | Tùy chọn "ẩn verdict" để tự chọn rồi so (tốt cho demo/hội đồng) |
| Icon phân loại đặt ngay trên quân cờ trên board | chess.com | ảnh 1-2 | en-replay-chesscom-1.png | Badge PICK/REROLL vẽ trên card trong video, không chỉ ở panel |
| Mũi tên: xanh lá = nước tốt hơn, đỏ = nước đã đi/mối nguy | chess.com | [arrows](https://support.chess.com/en/articles/17665907-what-do-the-colored-arrows-in-game-review-mean) | — |
| Mobile: eval bar ngang trên cùng; Show/Best/Retry xám (disabled) khi không áp dụng, Next là nút chính xanh | chess.com | như trên | en-replay-chesscom-3.png | Nút phụ disabled thay vì ẩn → layout không nhảy giữa các screen | Viền xanh = card khuyên; viền đỏ/cam = card người chơi chọn |
| Eval graph có chấm màu theo phân loại, click để nhảy, cursor đỏ | chess.com, lichess | [mintlify lichess](https://www.mintlify.com/lichess-org/lila/features/analysis) | en-replay-chesscom-1.png | Timeline 3 marker màu theo kết quả (đúng/lệch nhỏ/lệch lớn) |
| Comment chuẩn `(trước → sau) Phân loại. Y was best.` | lichess | [Advice.scala](https://github.com/lichess-org/lila/blob/master/modules/tree/src/main/Advice.scala) | — | `Bạn: A (62) → Khuyên: B (74), Δ −12` |
| Phím: ←/→ hoặc j/k bước; ↑/Home, ↓/End; Shift+←/→ nhánh; Space = best; a = toggle best arrow; ? = help | lichess | [keyboard.ts](https://github.com/lichess-org/lila/blob/master/ui/analyse/src/keyboard.ts) | — | Map ←/→ = prev/next screen, Space = play/pause, a = toggle overlay, ? = cheatsheet |
| Bảng sort theo EV loss, màu xanh/vàng/đỏ | GTO Wizard | [help](https://help.gtowizard.com/tips-and-tricks-to-study-analyzed-hands/) | en-replay-gtowizard-1.png | List nhiều game: sort theo Δ lớn nhất để demo case lệch |
| Mixed strategy = correct; inaccuracy chỉ khi freq <3.5% | GTO Wizard | như trên | — | Nếu Δ giữa top-2 nhỏ → "cả 2 đều ổn", không phán sai |
| Ngưỡng phân loại theo expected-points loss (0 / .02 / .05 / .10 / .20) | chess.com | [thresholds](https://support.chess.com/en/articles/8572705-how-are-moves-classified-what-is-a-blunder-or-brilliant-and-etc) | — | Định nghĩa band Δ score cố định cho Best/OK/Lệch/Lệch lớn |
| Bar +/- theo round, cộng dồn thành tổng; hover thấy thành phần | Leetify | [rating-breakdown](https://leetify.com/blog/rating-breakdown) | en-replay-leetify-1..3.png | Waterfall base + plan Δ = total cho từng card |
| Graph theo stage, radio đổi metric (Position/Health/Level/Gold) + Stage History | MetaTFT | [app guide](https://ghost.metatft.com/how-to-use-the-metatft-app) | en-replay-metatft-1.png | Trục x theo stage, không theo giây; strip HP/gold nhỏ dưới timeline |
| "Highlights key rounds, surfaces decisions that impacted placement" | TFT Academy overlay | [overlay](https://tftacademy.com/overlay) | (sibling: en-tftacademy-*) | Xác nhận hướng: replay = nơi giải thích |
| Timeline slider dính đáy, event icon trên graph | STRATZ | [medium](https://medium.com/stratz/youll-never-see-dota-the-same-7f4cc2b77db) (snippet) | — | Timeline luôn hiện, marker icon augment |
| Comment timestamp + label + tag "needs review/reviewed" | Insights.gg | [insights](https://insights.gg/blog/what-are-vod-reviews-and-why-you-should-do-them) (snippet) | — | Tùy chọn: ghi chú của người chơi tại marker (YAGNI cho thesis) |
| Summary trước, chi tiết sau: accuracy, đếm theo phân loại, graph | chess.com | [redesign news](https://chess.com/news/view/game-review-design-update) | — | Header replay: "3 screen: 2 khớp, 1 lệch (Δ −12)" |

## Khuyến nghị cho replay viewer (xếp hạng)

1. **Layout kiểu chess.com**: video ~60–65% trái, panel phải dọc: verdict card → nút ngữ cảnh → per-card columns → mini timeline. Giữ transport controls dưới video.
2. **Verdict "you vs advice" 1 dòng**: `Bạn: Slot 1 <augment> · Khuyên: Slot 2 <augment> · Δ −12` + icon phân loại. Theo format lichess (trước → sau, X was best). Nếu khớp: chỉ "✓ Khớp advice".
3. **Band phân loại có ngưỡng cố định** (Best / Gần tốt nhất / Lệch / Lệch lớn) theo Δ score; nếu Δ top-2 dưới ngưỡng → "cả 2 đều ổn" (uncertainty kiểu GTO Wizard mixed strategy). Tránh phán sai khi model không chắc.
4. **Marker timeline tô màu theo band** + click nhảy; ←/→ nhảy screen trước/sau (Key Moments). Trục phụ theo stage (MetaTFT) thay vì chỉ giây.
5. **Progressive disclosure**: mặc định 2 reason/card; nút "Explain"/"Breakdown" mở waterfall base + plan Δ = total (Leetify bar decomposition). Nút chỉ nổi bật khi pick ≠ advice.
6. **Badge trên video**: viền xanh card khuyên, viền cam card người chơi chọn (chess.com arrows) — người xem không phải liếc panel.
7. **Phím tắt** theo lichess: ←/→ (screen), Space (play/pause), Home/End, `a` toggle overlay, `?` cheatsheet.
8. (Tùy chọn) **Retry mode**: ẩn verdict tới khi người xem chọn — hữu ích cho demo bảo vệ. Ưu tiên thấp.

## Câu hỏi còn mở

- TFT Academy replay/report card thực tế hiển thị gì — trang chỉ marketing, không có ảnh chi tiết (sibling có en-tftacademy-*).
- STRATZ/Insights/Outplayed/Mobalytics/Blitz: chỉ có snippet, không fetch được (Medium lỗi) — pattern ghi nhận ở mức thấp tin cậy.
- Ngưỡng Δ score cụ thể cho band cần calibrate trên data playtest, không lấy từ chess.

## Sources

- https://support.chess.com/en/articles/9363826-game-review-redesign
- https://support.chess.com/en/articles/17665907-what-do-the-colored-arrows-in-game-review-mean
- https://support.chess.com/en/articles/8572705-how-are-moves-classified-what-is-a-blunder-or-brilliant-and-etc
- https://www.chess.com/terms/game-review
- https://chess.com/news/view/game-review-design-update
- https://github.com/lichess-org/lila (ui/analyse/src/keyboard.ts, modules/tree/src/main/Advice.scala)
- https://lichess.org/blog/WFvLpiQAACMA8e9D/learn-from-your-mistakes
- https://help.gtowizard.com/tips-and-tricks-to-study-analyzed-hands/
- https://blog.gtowizard.com/redesigned_analyzer_and_upgraded_gto_reports/
- https://leetify.com/blog/rating-breakdown
- https://ghost.metatft.com/how-to-use-the-metatft-app
- https://tftacademy.com/overlay , https://tftacademy.com/overlay/updates
- https://medium.com/stratz/youll-never-see-dota-the-same-7f4cc2b77db (snippet only)
- https://insights.gg/blog/what-are-vod-reviews-and-why-you-should-do-them (snippet only)
