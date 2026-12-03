# zh-tft-apps

Nghiên cứu cảnh quan công cụ TFT/云顶之弈 phía Trung Quốc: cách hiển thị lời khuyên 海克斯强化 (augment). Chỉ search tiếng Trung, 7 vòng lặp. Ngày: 2026-11-21.

## Tóm tắt

- Mẫu phổ biến nhất trên card: **chỉ 1 chữ tier lớn (S/A/B) + tối đa 1 số liệu** (选取率). Mọi lý do, phương án, điểm số chi tiết đều đẩy ra panel/hover.
- Công cụ gần với dự án nhất là **海斗小助手** (cho LoL 海克斯大乱斗, cùng UI 3 chọn 1): một dải nổi nằm ngang, mỗi card 1 ô, ô tốt nhất có ruy băng "高分推荐", tag phương án "方案核心/推荐相关", điểm hiển thị dạng `76 + 40 = 116`, chi tiết mở bằng hover, phương án dự phòng gom vào 1 dòng "本阶备选".
- Bên chính thức Tencent cho ra trợ lý trong client với 3 mức **完整提示 / 精简提示 / 关闭**, có nút "不再弹出". Đây là cách họ xử lý quá tải thông tin.
- Về tuân thủ: các tool thứ ba ở Trung Quốc đều tự quảng cáo là "OCR/截图识别 + 官方接口, 不注入/不读内存". Riot chặn truy cập bộ nhớ từ 2026-10-06 nhưng không ban người dùng. Còn tool **tự động thao tác** (auto-click) thì bị cộng đồng coi là "必定封号".

## Theo từng tool

| Tool | Thông tin trên mỗi card augment | Vị trí | Nhiều plan / phương án | Nguồn, ngày, độ tin cậy |
|---|---|---|---|---|
| 虎牙 云顶之弈工具 (TFT, S18) | Badge lục giác chữ tier **S/A/B** đặt giữa icon và tên, không có số nào khác. Với 奥恩神器: tier + 3 avatar tướng hợp | Gắn ngay trên card trong game | Panel comp riêng (góc trên trái, nút "阵容助手 F2"): tab A/B/C theo comp, tab 前期2阶/中期3阶/后期4阶, tag 适中/物理/赌3, hàng số `登顶率 9.7% 前四率 48.3% 平均排名 4.64` | [gametool.huya.com/lolTFT](https://gametool.huya.com/lolTFT/), hiện tại, cao (có ảnh) |
| 虎牙 海斗工具 (LoL 大乱斗) | Chữ tier rất lớn có màu (S vàng / A đỏ / B xanh), 1 dòng `选取率 12.1%`, tag nhỏ 伤害/速度. Card tốt nhất có viền phát sáng | Trên card | Không có | [lolgametool.huya.com](https://lolgametool.huya.com/), hiện tại, cao |
| 海斗小助手 desktop (LoL 大乱斗) | Mỗi ô: tier S, tag 热门, `胜率` + `选取率` + `综合评分 68+10=78` (base + điều chỉnh). Ô tốt nhất: ruy băng "高分推荐" + viền vàng | **Dải nổi ngang** riêng, không đè lên card, kéo thả được, có thể chuyển sang dạng dọc hoặc nút tròn | Tag "方案核心" (khớp plan) hoặc "推荐相关"; ô phụ "关联方案: S 暴击特效流"; dòng cuối "本阶备选 · 踢踏舞117 · 秘术冲拳117…"; hover "详情" để xem cách tính điểm | [lolhaidou.cn/desktop.html](https://lolhaidou.cn/desktop.html), chưa rõ ngày, cao (có ảnh) |
| HexBox (Hexdata, LoL 大乱斗) | "三选一推荐 + 看整局的推荐", có 桌面悬浮窗 | Cửa sổ nổi | Không rõ | [hexdata.com.cn/hexbox](https://hexdata.com.cn/hexbox), v1.1.0, trung bình (trang không có ảnh) |
| Tencent 官方 智能助手 (LoL 海克斯大乱斗, trong client) | Highlight **tương phản cao** vào augment "质变"; text giải thích augment biến đổi tướng thế nào; gợi ý combo tránh xung đột | Ngay trên card + popup + giọng nói | Không có | [news.qq.com 2026-06-26](https://news.qq.com/rain/a/20260626A02DSI00), cao (mô tả, chưa xem được ảnh) |
| 掌盟 云顶AI实时对局助手 (TFT, chính thức) | "海克斯赐福选择优先级" + "清晰的推荐理由" (补强前排 / 提升输出) dựa trên 战力, 经济, 装备 | Không rõ (app hay PC) | Có chuyển comp ("及时转阵") | [esportsgame.net 2026-10-08](https://esportsgame.net/league-of-legends/zhangmeng-tft-ai-assistant-guide), thấp (bài PR) |
| 掌上英雄联盟 app | 云顶助手, 云顶胜率阵容数据 | Trên điện thoại (màn hình thứ 2) | Không rõ | [App Store](https://apps.apple.com/cn/app/id475666808), **2.1/5 trên 27k đánh giá**, trung bình |
| WeGame 云顶助手 | Phím F2 gọi panel đề xuất comp trong game; bật ở 辅助设置 → 玩法推荐 | Panel gọi bằng hotkey | Không rõ | [3dmgame](https://ol.3dmgame.com/gl/299170.html), 2025-03, trung bình |
| 云顶攻略助手 (dev cá nhân) | 强化符文数据, 评级; không có overlay | Trên điện thoại | Không có | [App Store](https://apps.apple.com/cn/app/id1554801875), 4.5/5 trên 26k, cao |
| 小黑盒 / OP.GG 简中 overlay | Overlay augment: 平均名次, 吃鸡率, 前四率 | Overlay | Không có | [op.gg/desktop/sc/overlays](https://op.gg/desktop/sc/overlays), trung bình |

Ảnh đã lưu: `img/zh-huya-1.png` (badge tier trên card augment TFT), `zh-huya-2.png` (tier + tướng hợp), `zh-huya-3.png` (panel comp kèm số liệu), `zh-huya-4.png` (toàn màn hình: panel comp góc trên trái), `zh-huya-5.png` (tier lớn + 选取率), `zh-haidou-1..4.png` (dải nổi, tag phương án, hover tính điểm).

## Mẫu đáng học

| Mẫu | Áp dụng cho dự án |
|---|---|
| Card chỉ giữ **1 tín hiệu chính**: chữ tier lớn có màu. Card thắng được nhấn bằng viền/glow, không thêm chữ | Bỏ rank, score bar, pill khỏi card. Giữ tier badge, card được chọn thì có viền sáng |
| Ruy băng nhỏ ở mép trên card thắng ("高分推荐") | Thay verdict widget bằng 1 ruy băng ngắn: "pick" hoặc "reroll" |
| Tag phương án nằm ở **viền trên** ô, không nằm dưới tiêu đề ("方案核心" / "推荐相关") | Mỗi card chỉ hiện 1 tag plan, chữ ngắn, đặt ở mép trên |
| Các plan khác gom vào **1 dòng phụ** "本阶备选 · X 117 · Y 108" | Plan dự phòng chuyển xuống footer, không lặp lại trên từng card |
| Hiện điểm dạng `base + Δ = total`, hover "详情" mới thấy cách tính | Hợp với replay viewer: mở panel bên khi hover hoặc click. Overlay click-through thì không hover được nên đẩy phần này ra replay |
| Mức chi tiết 完整 / 精简 / 关 cộng nút "不再弹出" | Thêm chế độ compact cho game thật, chế độ full cho replay |
| Bố cục dải nổi chuyển được ngang / dọc / nút tròn, kéo thả được | Không bắt buộc. Ghi chú để làm sau |
| Panel comp chia tab theo giai đoạn (前期/中期/后期) | Không thuộc phạm vi augment |

## Phản mẫu và lời phàn nàn

| Vấn đề | Bằng chứng |
|---|---|
| Popup che màn hình nên chính chủ phải thêm "不再弹出" và chế độ 精简 | [news.qq.com](https://news.qq.com/rain/a/20260626A02DSI00) |
| App chính thức nhồi nhiều tính năng, nội dung nằm rải rác ("只有在'上手必看'才有") nên chỉ được 2.1/5 | [App Store 掌盟](https://apps.apple.com/cn/app/id475666808) |
| Người chơi thấy học như "上班", "太复杂" (nói về 海斗 nói chung) | [news.qq.com](https://news.qq.com/rain/a/20260626A02DSI00) (trích Xiaohongshu) |
| Tool auto-play (OCR + click) bị cộng đồng nói "必定封号", Tencent "定期统一大扫荡" | [V2EX t/1186873](https://www.v2ex.com/t/1186873) |

## Tuân thủ (giới hạn thiết kế)

- Riot từ 2026-10-06 chặn mọi app thứ ba chưa được phép đọc bộ nhớ game, áp dụng cả TFT. Tool đã được duyệt có hạn chuyển sang API chính thức đến 04/2027. Người dùng không bị ban. Nguồn: [Riot support](https://support.riotgames.com/zh-tw/riot/performance/game-memory-access-removed-for-third-party-apps).
- Tool thứ ba ở Trung Quốc đều dựa vào chung một lập luận: "官方接口 + OCR 屏幕识别, 没有读写内存, 理论上不会封号" ([海斗小助手](https://lolhaidou.cn/desktop.html), [HexBox](https://hexdata.com.cn/hexbox)). Overlay chỉ đọc pixel của dự án nằm cùng nhóm an toàn này.
- Ranh giới rủi ro thật nằm ở **hành vi**: tự động click, auto-play. Lý do: "大数据行为分析" ([V2EX](https://www.v2ex.com/t/1186873)). Overlay chỉ hiển thị, không click thì ngoài vùng này.

## Câu hỏi còn mở

- Chưa tìm được ảnh UI thật của 掌盟 云顶AI对局助手 / WeGame F2. Chưa rõ nó vẽ trên card hay ở panel.
- Server Trung Quốc dùng anti-cheat ACE của Tencent. Chưa tìm thấy văn bản Tencent nói rõ overlay OCR được phép hay bị cấm, chỉ có lời tự khẳng định của tool.
- Thiếu thread phàn nàn cụ thể trên 贴吧/NGA/B站 về overlay augment (B站 trả về captcha).
- Panel "阵容助手 F2" trong ảnh Huya trùng hotkey với WeGame. Chưa xác minh ai làm panel đó.

## Sources

- https://gametool.huya.com/lolTFT/
- https://hd.huya.com/hyfe/TFT_tools_for_web/index.html
- https://lolgametool.huya.com/
- https://lolhaidou.cn/desktop.html
- https://hexdata.com.cn/hexbox
- https://news.qq.com/rain/a/20260626A02DSI00
- https://esportsgame.net/league-of-legends/zhangmeng-tft-ai-assistant-guide
- https://apps.apple.com/cn/app/id475666808
- https://apps.apple.com/cn/app/id1554801875
- https://ol.3dmgame.com/gl/299170.html
- https://op.gg/desktop/sc/overlays
- https://support.riotgames.com/zh-tw/riot/performance/game-memory-access-removed-for-third-party-apps
- https://www.v2ex.com/t/1186873
- https://news.17173.com/content/05082024/154201219.shtml
- https://www.gamersky.com/news/202607/2175776.shtml
