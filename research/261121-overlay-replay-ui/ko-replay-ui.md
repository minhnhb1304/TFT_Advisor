# ko-replay-ui

Nguồn tiếng Hàn về UI 복기 / 리플레이 분석 giải thích quyết định. 8 vòng search-fetch, 2026-11-21. Chỉ phạm vi replay viewer, không bàn live overlay.

## Tóm tắt

- Mẫu chung của mọi công cụ 복기 Hàn phổ biến (타이젬, 한게임 한돌, KaTrain/Lizzie, 체스닷컴 게임 리뷰): **승률/형세 그래프 + điểm quyết định được phân loại theo mức "mất bao nhiêu" + nút nhảy tới điểm then chốt kế tiếp**. Ví dụ: [타이젬 착수분석](https://apps.apple.com/kr/app/%ED%83%80%EC%9D%B4%EC%A0%AC-%EB%B0%94%EB%91%91-%ED%94%84%EB%A1%9C-%EB%B2%A0%ED%8C%85-%EB%8C%80%EA%B5%AD-%EC%83%9D%EC%A4%91%EA%B3%84/id634756931), [체스닷컴](https://support.chess.com/en/articles/8584089).
- Riêng TFT, lolchess.gg / DAK.GG bỏ hẳn video, chỉ dùng tab: 순위 / 라운드 상세 / 라운드 그래프 / 리롤 분석. Ba tab sau chỉ mở khi dùng desktop app (ảnh `ko-replay-lolchess-2..5`).
- Cộng đồng Hàn nhấn mạnh: **추천수만 따라두면 늘지 않는다**. Phải xem *lý do*, và 복기 bắt đầu từ chỗ 형세가 뒤바뀐 지점 ([miso.kr](https://miso.kr/blog/thread/%EB%B0%94%EB%91%91-AI-%ED%99%9C%EC%9A%A9-%EA%BF%80%ED%8C%81)). Đây là lý do để viewer luôn hiện reasons, không chỉ hiện verdict.
- Không tìm được công cụ Hàn nào cho xem "증강 고른 것 vs 추천" trong TFT. Đây vẫn là khoảng trống, tức đóng góp của đồ án.

## Bảng pattern

| # | Pattern | Tool | Nguồn | Ảnh | Áp dụng cho viewer |
|---|---------|------|-------|-----|--------------------|
| 1 | Phân loại mỗi nước thành 6 mức: 완벽함/좋음/일반/아쉬움/실수/악수, xem "한눈에" | 타이젬 AI 착수분석 | [App Store](https://apps.apple.com/kr/app/%ED%83%80%EC%9D%B4%EC%A0%AC-%EB%B0%94%EB%91%91-%ED%94%84%EB%A1%9C-%EB%B2%A0%ED%8C%85-%EB%8C%80%EA%B5%AD-%EC%83%9D%EC%A4%91%EA%B3%84/id634756931) | - | Cao: marker timeline tô màu theo mức chênh điểm giữa pick thật và advice (3-4 mức là đủ) |
| 2 | Bảng tổng kết: accuracy + đếm Best/Mistake/Blunder, rồi nút "Start Review" | 체스닷컴 게임 리뷰 | [support](https://support.chess.com/en/articles/8584089), [나무위키](https://namu.moe/w/Chess.com/%EA%B8%B0%EB%8A%A5) | `ko-replay-chesscom-1.png` | Cao: mở video ra là thấy summary "3/4 lần chọn khớp advice, 1 lệch" |
| 3 | Nút "Next" nhảy tới critical moment, phím mũi tên đi từng nước | 체스닷컴 | [support](https://support.chess.com/en/articles/8584089) | - | Cao: phím tắt nhảy tới 증강 screen kế/trước |
| 4 | Coach bubble một câu kèm icon phân loại, khi cần mới mở "게임 설명" chi tiết (gói Diamond) | 체스닷컴 | [나무위키](https://namu.moe/w/Chess.com/%EA%B8%B0%EB%8A%A5) | `ko-replay-chesscom-2.png` | Cao: verdict card một dòng, reasons/score breakdown để collapse |
| 5 | "Retry": bắt người dùng tự tìm nước tốt hơn trước khi lộ đáp án | 체스닷컴 | [support](https://support.chess.com/en/articles/8584089) | - | Thấp/tùy chọn: ẩn advice, cho user đoán trước |
| 6 | Biểu đồ 승률 + 집차이; click vào biểu đồ là nhảy tới nước đó; 鹰眼 thống kê 吻合度 và 失误手 | Lizzie/LizzieYzy (dân Hàn dùng nhiều) | [GitHub](https://github.com/yzyray/lizzieyzy) | (`zh-replay-lizzieyzy-1.png` có sẵn) | Trung bình: TFT không có win-rate. Thay bằng dải HP/gold/stage có thể click |
| 7 | Chấm trên quân cờ = số điểm mất; màu = mức độ lỗi; tự sinh review chỉ gồm các lỗi lớn nhất | KaTrain | [GitHub](https://github.com/ryanskeith/katrain) | - | Cao: cột per-card hiện "Δ điểm so với best" |
| 8 | Tối đa 3 후보수, số trong quân cờ càng cao càng tốt, màu xếp hạng (xanh > lá > vàng > cam) | AI 카타고 바둑 / Lizzie | [App Store](https://apps.apple.com/kr/app/ai-%EC%B9%B4%ED%83%80%EA%B3%A0-%EB%B0%94%EB%91%91/id1560986333), [GitHub](https://github.com/yzyray/lizzieyzy) | - | Cao: khớp 3 cột card: rank + màu nhất quán |
| 9 | "한돌 승률 그래프": phân tích ván cũ, chỉ ra 승리/패배 요인 | 한게임 바둑 | [bizwatch](https://news.bizwatch.co.kr/article/mobile/2019/01/23/0030) | - | Trung bình: tổng kết cuối video kiểu "quyết định ảnh hưởng nhất" |
| 10 | Mở rộng một trận ra thành các tab: 순위 / 라운드 상세 (bảng theo round + snapshot bàn) / 라운드 그래프 (line theo round) / 리롤 분석 (số lần champion xuất hiện) | lolchess.gg (DAK.GG) | [lolchess](https://lolchess.gg/profile/kr/%ED%81%B4%EB%A0%88%EC%8A%A4%EB%A9%94%EC%9D%B4%ED%8A%B8-KR1/set18/matches) | `ko-replay-lolchess-1..5.png` | Cao: side panel dạng tab, mỗi 증강 screen là một dòng trong "round list" |
| 11 | Tab "LP 변화 추이" ở cấp profile | lolchess.gg | như trên | `ko-replay-lolchess-1.png` | Thấp: vượt phạm vi |
| 12 | OP스코어 tính lại theo timeline (5 phút/lần), 14 keyword đặt tên theo hình dạng đồ thị (vd. 'Unstoppable') | OP.GG LoL | [help.op.gg](https://help.op.gg/hc/en-us/articles/31088715328665-OP-Score-explained) | - | Trung bình: gắn nhãn chữ cho cả ván ("bám plan 9레벨 xuyên suốt") |
| 13 | Replay 2D theo round, flow chart từng round, "코치 노트" ghi hành động cụ thể | OP.GG 발로란트 리플레이 분석 | [op.gg](https://op.gg/ko/valorant/replay) | (403, không chụp được) | Trung bình: reason viết thành câu hành động, không phải số |
| 14 | Khóa camera vào một champion thì marker kill của nó trên timeline sáng lên | LoL 리플레이 | [Riot support](https://support.riotgames.com/ko-kr/league-of-legends/gameplay/replays-faq-pro-tips) | - | Trung bình: lọc/nhấn marker theo plan (9레벨/8레벨/리롤) |
| 15 | 복기 từng chủ đề một, truy ngược từ chỗ sai, nhóm các lỗi lặp lại | blog miso.kr | [리플레이](https://miso.kr/blog/thread/%EA%B2%8C%EC%9E%84-%EB%A6%AC%ED%94%8C%EB%A0%88%EC%9D%B4-%EB%B6%84%EC%84%9D-%EA%BF%80%ED%8C%81), [바둑 AI](https://miso.kr/blog/thread/%EB%B0%94%EB%91%91-AI-%ED%99%9C%EC%9A%A9-%EA%BF%80%ED%8C%81) | - | Trung bình: viewer chỉ có một chủ đề (augment) là đúng hướng |

## Phản ứng người dùng (ít dữ liệu)

- 타이젬: 2.5/5, than "형세분석 누르면 팅길때가 많습니다", tức phân tích bị crash ([App Store](https://apps.apple.com/kr/app/%ED%83%80%EC%9D%B4%EC%A0%AC-%EB%B0%94%EB%91%91-%ED%94%84%EB%A1%9C-%EB%B2%A0%ED%8C%85-%EB%8C%80%EA%B5%AD-%EC%83%9D%EC%A4%91%EA%B3%84/id634756931)). Bài học: phân tích phải tính trước (offline), không chạy lúc bấm.
- 롤체지지 app: 2.6/5, than chuyển màn chậm, thiếu nút back, kém bản web ([App Store](https://apps.apple.com/kr/app/%EB%A1%A4%ED%86%A0%EC%B2%B4%EC%8A%A4-%EC%A0%84%EC%A0%81%EA%B2%80%EC%83%89-%EB%A1%A4%EC%B2%B4%EC%A7%80%EC%A7%80/id1470197564)). Bài học: điều hướng phải tức thì.
- 체스닷컴: review miễn phí chỉ 1 lần/ngày, phần giải thích sâu thì phải trả tiền ([나무위키](https://namu.moe/w/Chess.com/%EA%B8%B0%EB%8A%A5)). Phần "vì sao" được coi là có giá trị cao.
- Không tìm thấy thread nào ở 인벤/디시/아카라이브 bàn về UI 복기 TFT. Search chỉ trả về bài tìm đồng đội.

## Khuyến nghị xếp hạng cho viewer

1. **Marker timeline tô màu theo độ lệch** (pattern 1, 7). Mỗi 증강 screen là một tick, màu theo Δscore giữa card user chọn và card được advise: khớp / lệch nhẹ / lệch nặng. Chưa biết pick thật thì để xám.
2. **Phím nhảy critical moment** (pattern 3). `N`/`P` hoặc `]`/`[` nhảy tới 증강 screen kế/trước. Mũi tên trái/phải seek ±2s. Space để play/pause.
3. **Summary card đầu video** (pattern 2, 9): "4 lần chọn: 3 khớp, 1 lệch (2-1, Δ-12)". Bấm vào dòng nào thì nhảy tới đó.
4. **Verdict một dòng, reasons collapse được** (pattern 4, 15). Mặc định chỉ hiện verdict + 1 reason chính. Score breakdown và plan lines mở bằng toggle (`R`). Đây là progressive disclosure.
5. **Cột per-card thống nhất với convention 후보수** (pattern 8, 7). Rank 1-3, cùng một bảng màu cho rank, thêm "Δ so với best" thay vì chỉ có score tuyệt đối.
6. **Side panel dạng tab kiểu lolchess** (pattern 10): `현재 화면` (verdict + cards) / `라운드 목록` (bảng mọi 증강 screen: stage, HP, gold, held augments, pick vs advice) / `상태 그래프` (HP/gold theo stage, click được).
7. **Lọc marker theo plan** (pattern 14). Chọn 9레벨/8레벨/리롤 thì timeline nhấn các screen mà plan đó đổi lựa chọn.
8. **Chế độ "đoán trước"** (pattern 5), tùy chọn. Ẩn advice cho tới khi user bấm. Hữu ích cho demo/defence, không bắt buộc.

## Câu hỏi chưa giải quyết

- Chưa thấy nội dung thật của 라운드 상세/리롤 분석 trên DAK.GG desktop app, chỉ có ảnh preview. Muốn biết cần cài app.
- Chưa có công cụ TFT Hàn nào đo "pick thật vs advice". Chưa kiểm chứng được user Hàn có muốn kiểu chấm điểm accuracy kiểu chess cho TFT hay không.
- Trang replay 발로란트 của OP.GG trả 403 cho headless. Chưa xem được timeline thật.

## Sources

- https://apps.apple.com/kr/app/%ED%83%80%EC%9D%B4%EC%A0%AC-%EB%B0%94%EB%91%91-%ED%94%84%EB%A1%9C-%EB%B2%A0%ED%8C%85-%EB%8C%80%EA%B5%AD-%EC%83%9D%EC%A4%91%EA%B3%84/id634756931
- https://apps.apple.com/kr/app/ai-%EC%B9%B4%ED%83%80%EA%B3%A0-%EB%B0%94%EB%91%91/id1560986333
- https://apps.apple.com/kr/app/%EB%A1%A4%ED%86%A0%EC%B2%B4%EC%8A%A4-%EC%A0%84%EC%A0%81%EA%B2%80%EC%83%89-%EB%A1%A4%EC%B2%B4%EC%A7%80%EC%A7%80/id1470197564
- https://support.chess.com/en/articles/8584089 , https://namu.moe/w/Chess.com/%EA%B8%B0%EB%8A%A5
- https://github.com/yzyray/lizzieyzy , https://github.com/ryanskeith/katrain
- https://news.bizwatch.co.kr/article/mobile/2019/01/23/0030
- https://lolchess.gg/profile/kr/%ED%81%B4%EB%A0%88%EC%8A%A4%EB%A9%94%EC%9D%B4%ED%8A%B8-KR1/set18/matches
- https://help.op.gg/hc/en-us/articles/31088715328665-OP-Score-explained , https://op.gg/ko/valorant/replay
- https://support.riotgames.com/ko-kr/league-of-legends/gameplay/replays-faq-pro-tips
- https://miso.kr/blog/thread/%EB%B0%94%EB%91%91-AI-%ED%99%9C%EC%9A%A9-%EA%BF%80%ED%8C%81 , https://miso.kr/blog/thread/%EA%B2%8C%EC%9E%84-%EB%A6%AC%ED%94%8C%EB%A0%88%EC%9D%B4-%EB%B6%84%EC%84%9D-%EA%BF%80%ED%8C%81
