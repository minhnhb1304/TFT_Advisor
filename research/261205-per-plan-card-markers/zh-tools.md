# ZH tools: per-plan augment marking on offered cards (3 iterations, low signal)

## Verdict
No verified CN tool found that shows PER-LINEUP/PER-STRATEGY ranks on the 3 offered TFT augment cards. Searches for WeGame/掌盟/小黑盒/金铲铲助手 overlays returned only text guides + a LoL-ARAM assistant. Absence is partly search-engine limit (no Bilibili/NGA/Zhihu hits; screenshots not captured).

## Findings
- [VERIFIED] Official 智能助手 (news.qq.com/rain/a/20260626A02DSI00) = LoL 海克斯大乱斗 (ARAM Mayhem), NOT TFT. On augment refresh: highlights "质变强化" (transformative augments) with one-line text on what it changes for your champion; suggests synergies with already-picked augments. 3 modes: full guidance / simplified (only highlights transformative) / off; optional voice + dismissible popups. => model: single binary highlight + reason text, not per-plan score.
- [VERIFIED] 18183 plugin page (www.18183.com/soft/8927149.html; LoL Mayhem plugin): "强化胜率优先级标注" by tier (white/gold/prismatic), 海克斯套装羁绊推荐, 强化联动提示; floating window user-toggles which info shows. No per-lineup scoring. Also LoL not TFT.
- [VERIFIED] 云顶攻略助手 (iOS app, apps.apple.com id1554801875): lineup-centric (阵容评级/站位/过渡) with "智能推荐阵容支持神器选项"; pick lineup from your units/items. Augments not scored per card. Reviews: useful, too many ads.
- [VERIFIED] tft-hextech-helper (GitHub WJZ-P): auto-play bot, "阵容推荐" = one-click choose lineup; no augment scoring in README.
- [VERIFIED] Guide text on strategy-vs-augment conflict (toutiao.com/zixun/7506172528948381736): speed-9/运营 favors eco augments (升级咯, 黄金门票, 代谢); 赌狗 favors unit-quality (掷骰, DD街区); early tempo favors combat (窃贼帮派, 百宝袋). Disagreement: "存心失利" good for both gambler + eco; 彩色 rounds = tempo ("活下来就是分"), gold = eco. => the CN community frames augment->plan as a 3-way category (运营/赌狗/战力), same as ours, in prose not UI.
- [VERIFIED] 17173 S13/S14 tier lists + 法师之冕 note (8口 4外交6法师, 9口 补前排; 3-2拿 > 2-1拿): lineup+timing conditional text, per-population-level notes. news.17173.com/content/05242026/154153958.shtml, m.18183.com/gonglue/202505/iqvf1qa0.html.
- [INFERRED] CN tools mostly work as pre-pick: choose lineup (阵容) first, then augments listed per lineup on website, rather than per-card overlay.
- Not found: WeGame/掌盟/小黑盒 TFT in-game overlay, Bilibili overlay demos, user comments on overlays.

## Screenshots
None captured.

## Unresolved
- Whether 掌盟/WeGame TFT assistant has in-game augment overlay (needs Bilibili video / app screenshots; search engine did not surface).
- 云顶情报站 / 铲铲小助手 not found.
