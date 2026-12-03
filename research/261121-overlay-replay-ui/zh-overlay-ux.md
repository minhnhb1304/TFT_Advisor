# zh-overlay-ux

Nghiên cứu nguồn tiếng Trung, 8 vòng, 2026-11-21. Phạm vi: nguyên tắc HUD / 悬浮窗 / cách trình
bày gợi ý. Không khảo sát lại danh sách tool. (Agent không ghi được file; lead lưu lại nguyên văn.)

## Tóm tắt

- Nguồn Trung đồng thuận về **信息优先级 theo vị trí + thời lượng hiển thị**: thông tin quan trọng nhất đặt gần điểm nhìn và hiện ngắn, thông tin phụ đẩy ra rìa ([机核](https://www.gcores.com/articles/153030)).
- **Tencent 金铲铲 智能助手** (chế độ 海斗) chỉ **高亮 lá 质变**, không chấm mọi lá; mức 精简提示 bỏ hết chữ, chỉ giữ highlight ([news.qq.com](https://news.qq.com/rain/a/20260626A02DSI00)). Tiền lệ trực tiếp nhất cho overlay 3 lá.
- **可解释性悖论**: giải thích nhiều hơn làm tăng niềm tin nhưng không làm quyết định chính xác hơn; con số kiểu "73%" bị đọc thành giấy phép làm theo ([tianpan.co](https://tianpan.co/zh/blog/2026-04-15-trust-calibration-gap-ai-product-design)).
- Không có user research định lượng (tỷ lệ tắt, A/B) cho tool phụ trợ 自走棋 / 云顶 / 金铲铲; chỉ có giai thoại và mô tả tính năng.

## Bảng nguyên tắc

| # | Nguyên tắc | Bằng chứng | Nguồn | Áp dụng cho overlay 3 lá |
|---|---|---|---|---|
| 1 | 信息优先级 = vị trí + thời lượng | Vùng quanh tâm ngắm ưu tiên cao nhất, hiện < 1 s; giữa trên/dưới vừa; 四角 thấp, thường trực | [gcores 153030](https://www.gcores.com/articles/153030) | Tier ngay trên lá; plan pill và điểm dời ra dải phụ ở rìa |
| 2 | 80/20 注意力 | ~80% chú ý cho gameplay, ~20% cho HUD (snippet; bài gốc không fetch được) | [gcores 112810](https://www.gcores.com/articles/112810) | Mỗi lá tối đa 1 tín hiệu chính |
| 3 | 精简模式 | 智能助手 có 完整 / 精简 / 关闭; 精简 = "仅保留质变海克斯高亮提醒，减少文字弹窗" | [news.qq.com](https://news.qq.com/rain/a/20260626A02DSI00) | Mặc định 精简; 完整 cho replay hoặc khi bật |
| 4 | Chỉ đánh dấu ngoại lệ | Chỉ "高亮标注专属质变强化" | cùng nguồn | Viền chỉ khi một lá vượt rõ; sát điểm thì không highlight |
| 5 | 克制 với ngắt quãng | "弹窗的使用一定要克制"; "几乎不会有用户读完你罗列的内容" | [woshipm 4153704](https://www.woshipm.com/ucd/4153704.html) | Không popup, lý do tối đa 2–4 chữ |
| 6 | 推荐理由: 可解释 + 准确 + 信服 | Lý do biến "是什么" thành "为什么", giảm 决策成本; 5 loại lý do | [woshipm 5743906](https://www.woshipm.com/pd/5743906.html) | Lý do bám plan người chơi, không chung chung |
| 7 | 可解释性悖论 / 信任校准 | Giải thích tăng tin nhưng không tăng đúng; % bị đọc thành giấy phép | [tianpan.co](https://tianpan.co/zh/blog/2026-04-15-trust-calibration-gap-ai-product-design) | Bỏ số thô trên live; breakdown ở replay |
| 8 | 多个备选, bớt giọng quá tự tin | "通过提供多个选择…"; "减少或移除过度自信的语言" | [web.dev zh-CN](https://web.dev/learn/ai/ux-patterns?hl=zh-CN) | 首选 + 备选, không viết "PICK" |
| 9 | 希克定律 | T = a + b·log2(n) | [woshipm 970017](https://www.woshipm.com/ucd/970017.html) | Hiện ~12+ kích thích; mục tiêu ~4 |
| 10 | 渐进式披露 | "一上来不要给玩家展示大量…用不上的信息" | [gcores 219732](https://www.gcores.com/articles/219732), [woshipm 5170824](https://www.woshipm.com/ucd/5170824.html) | Lớp 1 tier/highlight; lớp 2 lý do (phím nóng); lớp 3 breakdown ở replay |
| 11 | 接近原则 | Gần nhau = một nhóm | [woshipm 850301](https://www.woshipm.com/ucd/850301.html) | Tín hiệu lá sát lá; tín hiệu reroll sát nút reroll |
| 12 | Màu không là kênh duy nhất | Màu kèm hình/chữ | [MS UX guide](https://learn.microsoft.com/en-us/windows/win32/uxguide/vis-color) | Pill có chữ/icon; tránh đỏ/xanh lá làm tín hiệu duy nhất |
| 13 | Không chiếm UI gốc | Đặt HUD vào khe trống, thu nhỏ thay vì lấn | [streamhub](https://streamhub.world/zh-hans/streamer-blog/streaming/3641-best-practices-for-designing-readable-and-clean-stream-huds/) | Không phủ mô tả lõi; dùng mép trên/dưới lá |
| 14 | Kiểm từng phần tử | Có ích? Bị che? Tắt đi có tệ hơn? | cùng nguồn | Score bar và rank nhiều khả năng trượt câu 3 |

## Luật thiết kế (ưu tiên)

1. Một lá, một tín hiệu chính: live chỉ tier; bỏ score bar và rank.
2. Chỉ highlight ngoại lệ; sát điểm thì không.
3. Mặc định 精简, có 完整/关闭.
4. Lý do ngắn, bám plan; nhiều plan gộp icon, chi tiết lớp 2.
5. Không số thô trên live; Δ và breakdown ở replay.
6. Tín hiệu sát vật thể; bỏ viền verdict toàn màn hình.
7. 首选 + 备选 thay cho mệnh lệnh.
8. Màu kèm hình/chữ; không che text lõi.

## Mâu thuẫn và giới hạn

- Cá nhân hoá (lý do theo plan) và tối giản kéo ngược nhau; hướng giải: plan bằng icon nhỏ, chữ ở lớp 2.
- Overlay click-through không nhận hover; lớp 2 cần phím nóng hoặc chỉ ở replay. Không có nguồn Trung nói về pattern này.
- Nguồn HUD Trung chủ yếu FPS/MOBA; luật "< 1 s" chỉ dùng để suy thứ tự ưu tiên.

## Chưa giải quyết

- Không có số liệu 精简 vs 完整 hay tỷ lệ tắt 智能助手.
- Hexglow (nodeseek) 403; gamerboom từ chối kết nối.
- Không có bài 腾讯ISUX / 网易UEDC / 雷火UX riêng về HUD tool phụ trợ.

## Sources

gcores 153030, 112810, 209515, 219732 · m.163.com/dy/article/EL89O4QK0526DPBA · news.qq.com/rain/a/20260626A02DSI00 ·
woshipm ucd/4153704, pd/5743906, ucd/5170824, ucd/970017, ucd/850301 · tianpan.co trust-calibration ·
web.dev/learn/ai/ux-patterns?hl=zh-CN · streamhub HUD best practices · MS Win32 UX guide vis-color
