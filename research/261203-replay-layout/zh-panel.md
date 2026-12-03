# zh-panel: bố cục panel phân tích bên phải (nguồn tiếng Trung)

Mode: 4 iteration, ~12 search + 7 fetch. Kết luận trước: **evidence về LAYOUT rất mỏng**. Các app (野狐, 天天象棋, 掌盟, 云顶助手) là app-only, trang web/App Store chỉ liệt kê tính năng, không mô tả thứ tự block. Không có screenshot/UX teardown nào fetch được. Phần "recommended" bên dưới = suy luận từ tính năng + KaTrain, KHÔNG phải quan sát trực tiếp layout.

## Findings (có nguồn)

| # | Claim | Nguồn |
|---|-------|-------|
| 1 | 围棋老师: tự động 复盘, sinh đường cong 胜率, tìm 失误手, đề xuất nước tốt hơn. Thứ tự mô tả: curve -> lỗi -> thay thế (không nói layout) | [围棋老师 App Store](https://apps.apple.com/cn/app/%E5%9B%B4%E6%A3%8B%E8%80%81%E5%B8%88-%E5%86%85%E7%BD%AE%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BDkatago/id6474447676) |
| 2 | 弈客鹰眼 liệt kê dữ liệu: 胜率图 -> 选点与变化图 -> 评分 -> 吻合度 -> 复杂度/稳定性. Tức: 1 biểu đồ tổng + biến thể + chỉ số tổng hợp; "一键分析" | [弈客围棋 App Store (search snippet)](https://apps.apple.com/us/app/%E5%BC%88%E5%AE%A2%E5%9B%B4%E6%A3%8B-golinks%E5%9B%B4%E6%A3%8B%E5%AF%B9%E5%BC%88ai%E5%A4%8D%E7%9B%98app/id988682022) (fetch bị 429, chỉ snippet) |
| 3 | 野狐 绝艺 AI 棋谱分析: "失误一目了然" = lỗi được đánh dấu trực quan, không phải đọc list | [野狐围棋 App Store (snippet)](https://apps.apple.com/tw/app/%E9%87%8E%E7%8B%90%E5%9B%B4%E6%A3%8B/id1663752303) |
| 4 | 天天象棋 智能复盘: "分析对局招法优劣, 报告对局质量" = có báo cáo chất lượng tổng + đánh giá từng nước. Không có chi tiết layout/navigation | [天天象棋 App Store](https://apps.apple.com/cn/app/id403941510) |
| 5 | KaTrain (có bản gitee, cộng đồng 围棋 TQ dùng): phím [n]/[Shift-n] nhảy lỗi tiếp/trước; [F3] báo cáo thống kê cả 2 bên; top moves tô màu theo expected point loss. => navigation lỗi = phím + nút, báo cáo tổng tách riêng (không chung view với từng nước) | [KaTrain gitee](https://gitee.com/jiajunxi/katrain) |
| 6 | GoReviewPartner + PhoenixGo (bài Tencent Cloud): 3 use-case xếp thành: phân tích SGF sau ván -> gợi ý nước + % thắng -> khám phá biến thể. | [腾讯云开发者 1534521](https://cloud.tencent.com/developer/article/1534521) |
| 7 | 云顶/LOL trợ lý chính thức: chỉ có 3 mức (全能指导 / 精简提示 chỉ highlight 质变强化 / 关闭). Highlight 1 lựa chọn + 1 câu cơ chế; có "联动搭配避免冲突". Là live-assist, không phải 复盘 | [腾讯新闻 20260626A02DSI00](https://news.qq.com/rain/a/20260626A02DSI00) |
| 8 | 云顶攻略助手: dữ liệu 强化 gồm 评级 + 平均名次 (bảng xếp hạng). Là tra cứu, không so sánh 3 lựa chọn của 1 lần pick | [云顶攻略助手 App Store](https://apps.apple.com/cn/app/id1554801875) (fetch 429, snippet) |
| 9 | 掌上英雄联盟: có "AI战绩标签" cho 云顶/金铲铲 (nhãn tổng kết ván). Không tìm được mô tả layout 复盘 | [掌上英雄联盟 App Store](https://apps.apple.com/cn/app/id475666808) |

## Không tìm được (honest gaps)

- 王者营地/掌盟 复盘 UI: 0 kết quả hữu ích.
- 炉石盒子, OP.GG 中文 复盘: 0 kết quả.
- Không có nguồn nào mô tả "你的选择 vs 推荐" side-by-side hay 3 options rows vs cards.
- Không có nguồn nào nói tabs vs single scroll cho panel phân tích.
- Cần: screenshot trực tiếp app (野狐/弈客/天天象棋) hoặc video review UI; web search không đủ.

## Pattern lặp lại giữa các nguồn (độ tin: trung bình-thấp)

1. Chart tổng (胜率曲线) luôn là phần tử đầu/cố định, đánh dấu điểm lỗi trên chart -> click nhảy (#1, #2, #3). Với ta: timeline có band dots đã tương đương, nên không cần lặp trong panel.
2. Lỗi/nước tốt = đánh dấu bằng màu/biểu tượng, không bắt đọc text (#3, #5).
3. Báo cáo tổng tách khỏi view từng bước (#5 F3, #2 评分/吻合度) => tab "Whole game" riêng là đúng hướng.
4. Navigation lỗi = phím tắt + prev/next, đi cùng nhau (#5). Nút Next [N] của ta khớp.
5. Giải thích mức độ chi tiết có thể chọn (#7: đầy đủ / tối giản / tắt) => Explain nên là nút mở rộng, mặc định ngắn.
6. Chỉ số thất thoát chuẩn hóa (point loss / 胜率 loss) là thước đo chính của lỗi (#5) => "-0.01 · Close" của ta là đúng loại.

## Recommended block order (suy luận, panel 480px)

1. Conclusion bubble (câu 1 dòng: bạn chọn / gợi ý / chênh / nhãn) — giữ trên cùng.
2. Prev | Next [N] (cạnh bubble, 1 hàng) — navigation sát kết luận như KaTrain #5.
3. Pick vs Suggest: 1 hàng 2 cột "Bạn chọn" | "Gợi ý", mỗi ô icon+tên+score. Thay hero card + 3 rows tách rời.
4. 3 slot rows nén (icon, tên, score bar); đánh dấu picked/suggested bằng chip nhỏ, không viền riêng 2 kiểu. Ưu tiên rows (so sánh số trên 1 trục) hơn cards ở 480px.
5. Lý do 2 dòng + "Explain" mở rộng tại chỗ (accordion) — theo #7.
6. By plan: chip + best augment/plan, gập mặc định hoặc đặt cuối.
7. Dải trống ~180px: để Whole-game mini (sparkline band theo vòng) thay vì khoảng trắng; tabs có thể bỏ nếu 1-6 vừa 1 màn.

## Unresolved

- Tabs vs single scroll: không có bằng chứng ZH; quyết định theo thử nghiệm trên màn 860px.
- Hero card có thừa không? (không có nguồn nào dùng hero cho 1 lựa chọn; suy luận bubble + hàng suggested đã đủ).
- Cần mắt người xem screenshot app 围棋/象棋 thật để xác nhận pattern 1-6.
