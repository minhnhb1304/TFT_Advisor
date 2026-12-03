# en-tft-apps

Đối thủ cạnh tranh: các TFT companion app hiển thị augment advice như thế nào (in-game overlay + trang augment). Search EN, 8 iteration, 2026-11-21.

## Bối cảnh chính sách (ảnh hưởng mọi app)

| Mốc | Sự kiện | Nguồn | Tin cậy |
|---|---|---|---|
| 13.12 (06/2023) | Riot cấm API trả augment win rate theo stage; revert ở 9.5 mid-set (Mortdog thừa nhận "naive") | [dotesports](https://dotesports.com/tft/news/mortdog-admits-tfts-ban-on-augment-stats-sites-was-naive-as-riot-changes-course) (snippet, fetch 403) | Cao |
| 2024-11-13 (Set 13) | Bỏ augment khỏi end-of-game/API -> pick rate, win rate, placement theo augment biến mất khỏi stat site | [manifold](https://manifold.markets/Cy/tft-augment-stats-return-before-may), snippet [Riot post r/CompetitiveTFT](https://reddit.birdcat.cafe/r/CompetitiveTFT/comments/1gqln4u/update_on_augments_on_end_of_game_screen) | Cao |
| Sau 11/2024 | Cộng đồng nêu "một số người chơi cao dùng augment stat UI in-game qua 3rd-party" -> tranh cãi fairness ("Keep augment stats fair") | snippet thread [1gxghkw](https://axebps-redlib.hf.space/r/CompetitiveTFT/comments/1gxghkw/keep_augment_stats_fair) | Trung bình (chỉ snippet) |
| 2026-10-06 / 04-2027 | Riot chặn game memory access cho app lạ; app đã duyệt có grace tới 04/2027 | [Riot support](https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps) | Cao |

Hệ quả: overlay augment hiện tại = **tier letter + tag do editor/heuristic**, không còn số liệu thống kê "thật" từ Riot. tactics.tools vẫn có header cột `Games / Place / Top 4 / Win / At 2-1 / 3-2 / 4-2 / Best With` cho patch 18.7 nhưng bảng load bằng JS, không xác minh được có dữ liệu ([tactics.tools/augments](https://tactics.tools/augments)) — chưa rõ nguồn.

## Từng app

| App | Thông tin / augment card | Vị trí & mật độ | Đa khuyến nghị / freshness | Nguồn, ngày, tin cậy |
|---|---|---|---|---|
| **MetaTFT** (Overwolf, v0.2.781, cập nhật 2026-11-20) | 1 ô tier letter màu (A/B), 1 tag playstyle ("Strong Early"/"Strong Late" + chữ nhỏ "Playstyle"), hàng 5-6 icon unit "Popular with" hoặc nhãn "flexible" | Hộp tối nhỏ (~25% bề rộng card) ở **đáy card, ngay trên nút reroll**, không đè title/mô tả. Mật độ thấp | 1 hộp/card, không chọn hộ; desktop app có "Last Updated / Comps Analysed" góc phải + "Augment Assistant" (chọn augment -> lọc comp) | [ghost.metatft.com](https://ghost.metatft.com/how-to-use-the-metatft-app) 2023-08; [overwolf](https://www.overwolf.com/app/MetaTFT.com-MetaTFT); ảnh `img/en-metatft-1.png`, `img/en-metatft-2.jpg`. Cao (ảnh là Set 9, layout hiện tại chưa xác minh) |
| **OP.GG Desktop** (v2.5.4, Set 18) | Thanh stat ngang: tên augment + `Avg. Rank / 1st Rate / Games / TOP4` | Dải tối mờ **ngang giữa card** (đè phần mô tả); card đang hover phóng to + viền tím. Mật độ trung bình | Không có tier/khuyến nghị; hiển thị sample size ("Games") = tín hiệu độ tin cậy. Ảnh marketing có số liệu -> gần như chắc là trước ban 11/2024 | [op.gg/desktop tft](https://op.gg/desktop/en/games/tft), [patch notes](https://op.gg/desktop/en/patch-notes); ảnh `img/en-opgg-1.png`. Trung bình (không rõ hiện còn số liệu) |
| **TFTAcademy** (Overwolf v0.9.25, 2026-11-10) | "Recommended augments" theo comp (pro-curated), nút **hide augments**, chế độ **display-only** (click-through), HUD editing/reposition (0.9.21, 2026-09-27) | Không có ảnh màn augment công khai. Tierlist web: badge lục giác S đỏ / A cam / B vàng / C xanh, "Patch 18.7 · Last Updated 4 hours ago" | Comp-centric: chọn comp -> widget đổi theo; freshness = patch + "last updated" | [changelog](https://tftacademy.com/overlay/updates), [tierlist](https://tftacademy.com/tierlist/augments), [overwolf](https://www.overwolf.com/app/next_level_tactics_llc-tftacademy); ảnh `img/en-tftacademy-1..3.png` (1 = replay/post-game, 3 = header freshness). Trung bình |
| **Mobalytics** (TFT Companion/Desktop) | "Automatic augment suggestions" + comps do Challenger curate; tier S "Optimal"/A/B; chọn comp -> mọi widget chuyển theo comp | Không lấy được (403 mọi trang) | Comp-centric | snippet [mobalytics overlay](https://mobalytics.gg/tft-overlay/). Thấp |
| **Blitz** | (đã research trước) chỉ shield "S Tier" trên card | — | — | note caller; listicle cũ ghi "augment info & stats" [medium](https://medium.com/teamfighttactics/what-are-the-best-overlay-apps-for-teamfight-tactics-tft-83457711e66a). Trung bình |
| MetaBot.GG (v4.0.5, 2026-11-20), DAK.GG, TFTactics | Comp "ranked by live win rate", win odds, AI Coach; không mô tả overlay augment riêng | — | — | [overwolf MetaBot](https://www.overwolf.com/app/metabot.gg-metabot.gg_desktop), [overwolf TFT list](https://overwolf.com/browse-by-game/teamfight-tactics). Thấp |

## Pattern nên copy

| # | Pattern | Ai dùng | Áp vào tool của mình |
|---|---|---|---|
| 1 | **Một hộp nhỏ cố định ở đáy card, trên nút reroll** — không đè title/mô tả | MetaTFT | Gom tier + rank + score + plan vào 1 "footer chip"; bỏ pills dưới title |
| 2 | Tier = **ô vuông 1 ký tự màu**, nhãn phụ 2 từ ("Strong Late") | MetaTFT, TFTAcademy | Label plan ngắn ≤ 2 từ ("Fast 9"), không câu dài |
| 3 | Comp/plan association bằng **icon unit/trait**, không bằng chữ | MetaTFT "Popular with" | Pill plan có thể thành 1 icon + ký hiệu, tối đa 1 plan/card |
| 4 | **Comp-centric**: user chọn plan -> mọi widget lọc theo plan đó thay vì hiển thị mọi plan cùng lúc | Mobalytics, TFTAcademy | Khớp plan-conditioned advice: hiện plan đang theo, plan khác để hover/replay panel |
| 5 | Hiển thị **sample size / last updated / patch** | OP.GG (Games), TFTAcademy, MetaTFT desktop | Uncertainty: 1 dấu "low data" thay vì số; patch tag ở panel, không trên card |
| 6 | Card đang chọn được **phóng to/viền sáng**, card khác mờ | OP.GG | Verdict PICK = viền/glow 1 card, bỏ text "PICK slot n" trên từng card |
| 7 | Nút **hide**, chế độ **display-only** click-through, **reposition HUD** | TFTAcademy 0.9.6–0.9.21 | Hotkey toggle overlay; ta đã click-through |

## Anti-pattern

| Anti-pattern | Bằng chứng |
|---|---|
| Dải stat ngang đè giữa card che mô tả augment | Ảnh OP.GG `en-opgg-1.png` — phải hover mới đọc được card |
| Số liệu 4 cột (avg/1st/games/top4) cho mỗi card -> nhiều số, không có verdict | OP.GG; người chơi phải tự so sánh 12 số |
| Hiển thị stat augment in-game bị cộng đồng coi là unfair/"hidden info" sau ban Set 13 | snippet thread "Keep augment stats fair" (11/2024) |
| Overlay bật tự động mỗi game gây phiền -> phải fix | TFTAcademy 0.9.6: "augments settings were receiving automatic activation each game" |

## Câu hỏi chưa giải quyết

- Layout overlay augment hiện tại (Set 18) của MetaTFT/Mobalytics/TFTAcademy: không có ảnh mới; ảnh MetaTFT là Set 9 (2023).
- tactics.tools / OP.GG có còn augment stats sau 11/2024 không, nguồn dữ liệu là gì (app tự thu?) — không xác minh được.
- Reddit (r/CompetitiveTFT) bị chặn mọi mirror -> thiếu complaint/praise trực tiếp về overlay; chỉ có snippet.

## Sources

- https://ghost.metatft.com/how-to-use-the-metatft-app
- https://www.overwolf.com/app/MetaTFT.com-MetaTFT
- https://op.gg/desktop/en/games/tft
- https://op.gg/desktop/en/patch-notes
- https://tftacademy.com/overlay/updates
- https://tftacademy.com/tierlist/augments
- https://www.overwolf.com/app/next_level_tactics_llc-tftacademy
- https://mobalytics.gg/tft-overlay/
- https://www.overwolf.com/app/metabot.gg-metabot.gg_desktop
- https://overwolf.com/browse-by-game/teamfight-tactics
- https://tactics.tools/augments
- https://manifold.markets/Cy/tft-augment-stats-return-before-may
- https://dotesports.com/tft/news/mortdog-admits-tfts-ban-on-augment-stats-sites-was-naive-as-riot-changes-course
- https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps
- https://reddit.birdcat.cafe/r/CompetitiveTFT/comments/1gqln4u/update_on_augments_on_end_of_game_screen
- https://axebps-redlib.hf.space/r/CompetitiveTFT/comments/1gxghkw/keep_augment_stats_fair
- https://medium.com/teamfighttactics/what-are-the-best-overlay-apps-for-teamfight-tactics-tft-83457711e66a
