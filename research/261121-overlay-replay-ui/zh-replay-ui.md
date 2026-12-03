# zh-replay-ui

Nghiên cứu nguồn tiếng Trung: UI 复盘 (post-game review) giải thích quyết định. Phạm vi: chỉ replay viewer, không overlay live. 7 vòng search-fetch.

## Tóm tắt

- Nguồn mạnh nhất là **cờ vây/cờ tướng AI 复盘** (野狐 绝艺复盘, 弈客 鹰眼, 天天象棋 智能复盘, LizzieYzy, KaTrain). Chúng đã giải xong đúng bài toán của ta: điểm quyết định → 实战 vs 推荐 → cái giá (胜率损失) → lời giải thích.
- **TFT/金铲铲/掌盟/王者营地**: không tìm được trang mô tả UI 复盘 giải thích quyết định. Thứ có thật chỉ là 战绩 (thống kê) và replay video (tua, 0.5x/1x/2x) ([pp.cn 王者万象棋](https://wap.pp.cn/news/1351725.html)). Đây là khoảng trống, tức là cơ hội cho luận văn.
- Phản ứng người dùng (qua báo, không phải 贴吧/NGA): người chơi nghiệp dư thấy "冰冷的胜率、目差、招法推荐" khó hiểu, "知其然不知其所以然", nên cần lời giải thích bằng ngôn ngữ tự nhiên ([虎嗅](https://m.huxiu.com/article/504781.html)). Người ta cũng hay coi con số 胜率 là chân lý tuyệt đối, trong khi mô hình giả định "双方完全理性" ([新浪](https://news.sina.cn/bignews/insight/2026-07-30/detail-inikquqc1210014.d.html)).

## Bảng pattern

| # | Pattern | Tool | Nguồn | Ảnh | Áp dụng cho viewer |
|---|---------|------|-------|-----|--------------------|
| 1 | Dòng so sánh **绝艺(J) vs 实战(S)** kèm badge xếp loại ("优秀") ngay dưới bàn cờ, ở nước đang chọn | 野狐 绝艺复盘 | [App Store](https://apps.apple.com/cn/app/id1663752303) | img/zh-replay-yehu-1.png | Cao: verdict card ghi "Khuyên: slot 2 · Bạn chọn: slot 1 · Δ −x" + badge |
| 2 | Tab **胜率曲线 / 发挥水准 / 坏棋诊断**: cùng một vị trí, ba mức chi tiết | 野狐 | như trên | yehu-1 | Cao: panel phải chia tab Verdict / Score breakdown / Toàn ván |
| 3 | Đường cong 胜率 + 目差 hai trục, con trỏ dọc đồng bộ với slider và nút ◁ ▷ | 野狐, LizzieYzy | như trên; [LizzieYzy](https://gitee.com/basyosan/lizzieyzy) | yehu-1, lizzieyzy-1 | Trung bình: TFT không có win-rate; thay bằng đường HP/gold theo stage, đánh dấu các điểm augment |
| 4 | **Bảng ứng viên có chèn dòng "实战"** (ví dụ `3(实战) ↓-4.6`): nước thật được xếp vào bảng xếp hạng AI, có mũi tên giảm | LizzieYzy | [GitHub](https://github.com/yzyray/lizzieyzy) | lizzieyzy-1 | **Rất cao**: 3 cột card giữ nguyên, cột người chơi đã chọn được gắn nhãn "实战/Bạn chọn" và ghi Δ so với top |
| 5 | Danh sách nước dạng chấm màu (xanh/vàng/cam/đỏ theo độ lỗ) ở rìa, bấm vào để nhảy tới | LizzieYzy, KaTrain | [KaTrain](https://gitee.com/jiajunxi/katrain) | lizzieyzy-1, katrain-1 | Cao: marker trên timeline tô màu theo mức lệch giữa pick và advice |
| 6 | Phân cấp lỗi **疑问手 / 不妥 / 恶手**, mỗi lỗi kèm số lỗ ("损失约7目"), cộng số đếm toàn ván | 弈客 鹰眼 | [新浪 报告](https://sports.sina.cn/2026-08-24/detail-inipmsvh9969958.d.html?vt=4) | – | Cao: 3 mức (khớp / lệch nhẹ / lệch nặng) theo ngưỡng Δ score |
| 7 | 吻合度 (% khớp AI), tách theo giai đoạn (布局/中盘) | 弈客 鹰眼, 绝艺 | như trên; [IT之家](https://www.ithome.com/0/606/250.htm) | – | Trung bình: "khớp advice x/y augment", tách theo 2-1 / 3-2 / 4-2 |
| 8 | Báo cáo tổng: 综合表现, điểm theo 开局/中局/残局, **失误摘要 "2个" là link** để drill-down | 天天象棋 | [App Store](https://apps.apple.com/cn/app/id403941510) | tiantianxiangqi-1 | Cao: màn tóm tắt ván, mỗi số đếm đều bấm được để nhảy tới điểm đó |
| 9 | Tab **重试 / 自我分析**: chơi thử lại nhánh khác từ vị trí đó | 天天象棋 ([头条](https://www.toutiao.com/zixun/7546074533329979418/)) | App Store | tiantianxiangqi-1 | Thấp (TFT không mô phỏng được), bỏ qua |
| 10 | Phím **n / Shift-n**: nhảy tới lỗi tiếp theo/trước đó (dừng ngay trước nước lỗi); F3 mở báo cáo | KaTrain | [gitee](https://gitee.com/jiajunxi/katrain) | katrain-1 | **Rất cao**: N/Shift+N = augment screen kế tiếp/trước; nhảy tới vài giây trước screen |
| 11 | Panel thu gọn được (▸▸), checkbox bật/tắt lớp hiển thị (Top Moves / Dots...) | KaTrain | như trên | katrain-1 | Cao: progressive disclosure, mặc định chỉ hiện verdict, mở rộng để xem breakdown |
| 12 | Kích thước chấm = lỗi có bị trừng phạt thật không; màu = độ lớn lỗi | KaTrain | như trên | katrain-1 | Trung bình: có thể tô theo placement cuối ván (lệch mà vẫn top 4 thì chấm nhỏ) |
| 13 | Ván không được lưu replay mặc định, phải bấm "保存录像" | 王者万象棋 | [pp.cn](https://wap.pp.cn/news/1351725.html) | – | Bài học ngược: viewer nên tự scan, không bắt người dùng tự đánh dấu |

Ghi chú: KaTrain là tool phương Tây nhưng có bản mirror/bản dịch Trung và được cộng đồng 围棋 dùng. Ảnh lấy từ repo/App Store, không phải ảnh chụp app thật.

## Khuyến nghị (xếp hạng)

1. **Chèn "Bạn chọn" vào bảng xếp hạng card** (pattern 4+1). Giữ 3 cột, cột đã pick có viền/nhãn "实战" và ghi `Δ = score_pick − score_top`. Đây là cách diễn đạt 实际 vs 推荐 rõ nhất, lại tốn ít diện tích.
2. **Marker timeline tô 3 màu theo Δ** (khớp / lệch nhẹ / lệch nặng; pattern 5+6). Ngưỡng cố định trong config. Bấm vào marker là nhảy tới.
3. **Phím N / Shift+N** nhảy tới augment screen kế tiếp/trước, seek về trước screen ~2 s (pattern 10). Thêm ←/→ để tua frame và Space để play/pause.
4. **Progressive disclosure 3 tầng qua tab** (pattern 2+11): tầng 1 Verdict (pick/reroll + 1 câu lý do), tầng 2 Breakdown (`base + Δ = total` theo từng thành phần), tầng 3 Toàn ván. Mặc định mở tầng 1.
5. **Lý do bằng chữ phải đi trước con số**: nỗi đau "冰冷的数字" đã được ghi nhận. Mỗi Δ trong breakdown có một nhãn ngữ nghĩa (ví dụ "+12 hợp plan 速8"), không để số trơ trọi.
6. **Màn tóm tắt ván** kiểu 天天象棋 报告 (pattern 8+7): "khớp advice 2/3", liệt kê các lần lệch, mỗi dòng là link nhảy tới. Hữu ích cho buổi demo trước hội đồng.
7. **Đường HP/gold theo stage** đặt dưới video, có con trỏ đồng bộ (pattern 3). Chỉ làm nếu đã OCR được HP/gold theo thời gian. Không bịa ra "win-rate".
8. (Tuỳ chọn) Kích thước marker phản ánh hậu quả thật (pattern 12). Dễ gây hiểu sai, chỉ làm khi còn thời gian.

## Câu hỏi chưa giải

- Không lấy được bài/ảnh UI thật của 掌盟/WeGame/小黑盒/金铲铲 về 复盘 TFT. Có thể các app này không có tính năng giải thích quyết định (chưa xác nhận).
- Chưa lấy được thread 贴吧/NGA trực tiếp. Phản ứng người dùng chỉ có qua bài báo (虎嗅, 新浪).
- Không tìm thấy ngưỡng cụ thể của 疑问手/恶手 ở 弈客 (chỉ có ví dụ "损失约3.9目 = 不妥", "约7目 = 恶手").

## Sources

- https://apps.apple.com/cn/app/id1663752303 (野狐 绝艺复盘)
- https://apps.apple.com/cn/app/id403941510 (天天象棋)
- https://apps.apple.com/cn/app/id988682022 (弈客)
- https://gitee.com/basyosan/lizzieyzy , https://github.com/yzyray/lizzieyzy
- https://gitee.com/jiajunxi/katrain , https://github.com/sanderland/katrain
- https://sports.sina.cn/2026-08-24/detail-inipmsvh9969958.d.html?vt=4
- https://sports.sina.cn/2026-03-14/detail-inhqwzau0654363.d.html
- https://news.sina.cn/bignews/insight/2026-07-30/detail-inikquqc1210014.d.html
- https://m.huxiu.com/article/504781.html
- https://www.ithome.com/0/606/250.htm
- https://www.toutiao.com/zixun/7546074533329979418/
- https://wap.pp.cn/news/1351725.html
- https://news.qq.com/rain/a/20260626A02DSI00 (掌盟 hướng dẫn 海克斯 live, ngoài phạm vi)
