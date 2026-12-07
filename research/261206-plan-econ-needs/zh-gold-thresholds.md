# ZH: gold thresholds per plan (3-2 / 4-2) — findings

Verdict: Chinese web yields almost NO hard per-stage gold tables. Mostly qualitative ("卡50慢D", "不卡50"). Numbers below are all that survived fetch. Set 18 data: none found. Sets labeled per row. NGA/bilibili 专栏 blocked (bilibili returns captcha/empty; zhihu 403).

## Universal mechanics (high confidence, set-independent)
| Item | Value | Source |
|---|---|---|
| Interest | +1 per 10 gold, cap 5 at 50 | [toutiao 铲铲研究所 3.5a, 2023-03-25](https://www.toutiao.com/zixun/7503329279032346634/) |
| Safe HP vs full-board loss (满入) | stage2 9 / stage3 13 / stage4 16 (8-pop opp) / stage5 19 / stage6 22 / stage7 28 | same (金铲铲 3.5a; formula may shift per patch) |
| 8->9 XP | 68 | [lehui033 2026-05-23, low-quality aggregator](https://m.lehui033.com/gamezx01/18232.html) |

## Plan 1: 速九 / 九五
| Stage | Level | Gold | HP floor | Source / date / set | Conf |
|---|---|---|---|---|---|
| 3-2 | 6 | "可小D一波但不卡50" (small D ok, not holding 50) | - | [lehui033](https://m.lehui033.com/gamezx01/18232.html) 2026-05-23, set unclear | low |
| 3-2 | 7 (alt path) small roll | aim to have 50 when hitting 8 | - | search snippet of TapTap 四龙九五 (page itself not confirmed; 7723 mirror had NO numbers): [taptap](https://www.taptap.cn/moment/336117822117644787) 2022-10-31 | low |
| 3-5 | - | - | HP<70 at 3-5 -> switch comp rather than 速九 | same TapTap/7723 mirror [7723](https://3g.7723.cn/en/strategy/290334.html) 2024-12-06 (fetched; quote "如果在3-5阶段血量低于70点，就尽可能先转换阵容") | med (qual.) |
| 4-1/4-2 | 8 | >=50 target to keep interest; "每回合存款不低于50" | - | lehui033 | low |
| 4-1 | 8 | economy tiers: <30 low / 30-50 mid / >50 high | tiers: <40 low / 40-60 mid / >60 high | [paper PDF "对冲基金还是升级咯"](https://jokerofacademics.com/download.php?id=833), claims 200 王者 games, S16 福星, 2026-01~02 | **very low** (see warning) |
| 4-1 aggressive-9 go | 8->9 | gold>=40 (matrix says >50 for HP 40-60) | HP>=60 | same paper | very low |
| 4-1 abandon 速九 | - | <30 | <40 -> abandon, big D at 8 | same paper | very low |
| 8 D amount (稳健) | 8 | optimal D spend 20-30 (ETE peak); <20 useless, >40 delays 9 | - | same paper | very low |
| 5-1 | 9 | "三大经济途径兜底时 5-1拉9 往往有30+金币D牌" | - | same paper (lit review) | very low |
| 5-1 | 9 | 5-1 hit 9 then "打干梭哈" | - | [17173 2026-05-11 (121337900? the fetched one was 174256159)](https://news.17173.com/content/05112026/174256159.shtml) | low (qual.) |
| 4-5 | 9 | hit 9 at 4-5 (lehui) / by 5-1, no later than 5-3 (snippet) | - | lehui033 / snippet | low |
| level-8 D floor | - | after D 巴德 keep >=20; never spend below 10 at 7/8 | - | search snippet (bilibili cv44995427, content not fetchable) | low |
| HP "4-1 deaths" | - | - | 4-1 HP<25 -> 67.3% bust; 25-50 -> 42.9%; 50-75 -> 18.2%; 75+ -> 8.3% | paper | very low |

WARNING on the paper: author "徐灰太狼", "加刑大学金灿灿研究所", claims interest "每10金币产生2金币" and base income 5 — contradicts real mechanics (1 per 10). Looks like a joke/AI-generated piece. Do NOT use its numbers as ground truth; at most as a hypothesis (HP>=60 & gold>=40 for aggressive 9; HP<40 & gold<30 abandon). Table consistency also off (text says 40 HP, table 25).

## Plan 2: 速八 / 运营 standard 4-cost
| Stage | Level | Gold | HP | Source / date / set | Conf |
|---|---|---|---|---|---|
| 4-2/4-3 | 8 | "4-2/4-3阶段拉8人口" | - | [taptap 16条运营细则](https://www.taptap.cn/moment/307270435966290758) 2022-08-12, old set | low (no gold) |
| 4-1/4-2 | 8 | "4-1或4-2拉8大D" (2-star 4-cost core) | - | search snippet only (17173 / taptap 313693206439004178, unfetched) | low |
| 4-2 | 8 | player typically has "30多到40块" for D | - | [17173 2024-08-12](https://news.17173.com/content/08122024/103317117.shtml), set unspecified | low |
| 4-1 | 7 | hold 50, level 7 ("4-1 最重要经济节点") | - | snippet of EN guide (tacter/metatft), not ZH | low |
| 4阶段 | 8 | "正常的四费运营成型是50多块的价值，50块全D出来几乎不可能" | HP ok to 6-1 | [17173 2026-05-11](https://news.17173.com/content/05112026/174256159.shtml) (fetched) | med (qual.) |
| 3-2 | 6 | "卡30的利息搜" for 8-pop search (scoregg S3 era) | - | [tft.scoregg 05-14](https://tft.scoregg.com/post/1144009.html) S3 | low (obsolete) |

## Plan 3: 赌狗 / 追三星 (reroll)
| Stage | Level | Gold | HP | Source / date / set | Conf |
|---|---|---|---|---|---|
| 3-1 | 4-5 | 1-cost three-star expected cost ~70 gold (holding 3 copies) | - | snippet of [zhihu 623277905](https://zhuanlan.zhihu.com/p/623277905) (403 on fetch) | low-med (math-derived) |
| 3-1 | - | 1-cost: "3-1阶段直接搜光"; 2-cost: "3-2 搜全阵容2星, 4-2 搜3星主C" | - | taptap 16条 (2022-08-12) | low |
| 4-1 | 6 | 2-cost three-star expected ~90 (3 copies in hand) | - | zhihu 623277905 snippet | low-med |
| 5-1 | 7 | 3-cost three-star expected ~110 | - | zhihu 623277905 snippet | low-med |
| 3-2 | 6 | "3-2升6后卡30-50利息追3星" (魔战卡萨丁); "3-2升6后大D出核心2星, 之后50经济慢D三星" (卡牌诺手); "3-2自动拉5人口, 卡利息搜VN" | - | search snippets of 17173 (05202025/03312025/…) + [bilibili opus 961313719293313046 S12](https://www.bilibili.com/opus/961313719293313046), unfetched | low |
| 4阶段 | - | "卡50慢慢D"; 1-cost core: "存到80块再决定"(after 6-pop); 8-pop search "卡30的利息搜" | - | tft.scoregg S3 | low (obsolete set) |
| 3-5/4-1 | 6 | arrive 4-1 with 50 from 野怪, "慢慢小D" | HP "到6-1容错够" | 17173 2026-05-11 | low-med |

## Gap answer
- No source gives "3-2 应有 X 金币" per plan with confirmed provenance. Only recurring ZH rule: "卡50 (or 30-50) interest, small D above it". Best defensible plan-needs: 速九 hold 50 at 4-1/4-2 (8-pop), HP 3-5 >=70 else switch; reroll 1/2/3-cost expected three-star cost 70/90/110 (derived, needs verification against your own simulator); 速八 stage-4 expected spend 30-40 at 4-2 with ~50 pool-value to reach 成型.
- Rolldown amount at 9 and HP abandon floor: only the dubious paper; derive instead from safe-HP table (stage4 16, stage5 19) + simulation.
- Suggest: derive thresholds from your own 18.6 data/pro VODs (user's rule: desk research = hypothesis).

## Unresolved
- Set 18 specific numbers: none; sets seen S12, S16 (福星, 16.1c), S17.2.
- bilibili/zhihu/NGA fully blocked to fetch; cv44995427, zhihu 586494941, taptap 313693206439004178, 17173 05212025/05202025/03312025 unfetched (could hold numbers; try via browser tools).
- Whether the "3.5a" safe-HP table still holds this set.

## Sources
toutiao 7503329279032346634; taptap 307270435966290758, 336117822117644787; 3g.7723.cn 290334; lehui033 18232; jokerofacademics download 833; 17173 08122024/103317117, 05112026/174256159, 12212025/051700888 (no numbers); tft.scoregg 1144009; zhihu 623277905 (snippet); bilibili cv44995427 (snippet).
