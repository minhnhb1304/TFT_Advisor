# ko-tft-apps

Cảnh quan công cụ TFT Hàn Quốc: cách hiển thị lời khuyên 증강체 (augment) trong game và trên web. Chỉ tìm bằng tiếng Hàn, 7 vòng (search + fetch/scrape bằng puppeteer), ngày 2026-11-21.

## Tóm tắt

- Chỉ **OP.GG for Desktop** có overlay đè lên màn chọn 증강체 ở KR. Mỗi thẻ có **một dải số liệu nằm ngang** (평균 순위 / 1등 확률 / 순방 확률 / 게임 수), không có tier badge, không có tag deck, không có verdict "chọn cái này".
- **DAK.GG Desktop** (chủ của 롤체지지/lolchess.gg) **không có overlay augment**; chỉ có 추천 메타, 상점 알림, 최근 등수, 라운드 상세.
- Web (lolchess.gg, OP.GG) xếp augment theo **tier S/A/B dạng lưới icon, không kèm số**; tier OP.GG là do biên tập viên chấm ("랭커, 크리에이터의 의견을 반영").
- Chính sách Riot cho TFT cấm khuyến nghị **thay đổi real-time theo hành động người chơi và kê đơn trực tiếp** → rủi ro chính sách cho phần verdict/plan-conditioned của luận văn.

## Theo từng công cụ

| Công cụ | Nội dung trên thẻ augment | Vị trí | Nhiều plan/deck | Mật độ / style | Nguồn | Tin cậy |
|---|---|---|---|---|---|---|
| OP.GG Desktop – 증강체 정보 | Tên + 4 số: Avg. Rank, 1st Rate, Games, TOP4 | Dải đen mờ bo góc vắt ngang **giữa** thẻ, che phần mô tả; thẻ hover phóng to hơn | Không có | 1 hàng tên + 1 hàng 4 cột label nhỏ/số đậm, màu trung tính, không màu xếp hạng | [overlays](https://op.gg/desktop/ko/overlays), ảnh `img/ko-opgg-1.png` | Cao |
| OP.GG Desktop – 상점 알림 / 시너지 추천 | Logo OP.GG nhỏ ở góc thẻ shop + viền tím; chip "2" (kích hoạt, viền liền) hoặc "2/3" (đang tiến, viền đứt) | Góc trên-phải thẻ | Theo deck đã chọn | Rất tối giản: 1 chip/ thẻ | `img/ko-opgg-3.png`, `img/ko-opgg-4.png` | Cao |
| OP.GG Desktop – 덱 정보 | Panel nổi "MetaTrends": deck đã chọn, early/mid/late board, item ưu tiên; nút "Deck change" | Panel bên trái, có tab Comps/Emblem/★★★ | Chọn 1 deck, "*The first deck will be automatically selected" | Dày, nhưng nằm ngoài vùng thẻ | `img/ko-opgg-2.png` | Cao |
| OP.GG web augment tier | Lưới icon theo tier, Silver/Gold/Prism, theo patch | Trang web | Không | Không số | [meta-trends/augments](https://op.gg/tft/meta-trends/augments?hl=ko_KR) | TB |
| DAK.GG Desktop | Không có augment. Comps list có tag chữ 1 ký tự (HOT, U, N); shop alert = badge logo nhỏ góc phải thẻ | Panel phải (comps), góc thẻ (shop) | List nhiều comp, mỗi dòng: tên + icon trait + 8 tướng | Nhẹ | [dak.gg/desktop](https://desktop.dak.gg/), `img/ko-dakgg-1..5.jpg` | Cao |
| lolchess.gg (롤체지지, PlayXP/DAK.GG) | Tab 증강체 가이드 / 증강체 티어 / 증강체 확률 / 증강체 배제 목록; filter 실버/골드/프리즘 và 2-1/3-2/4-2; trang tier = lưới icon S…, không số | Web | Trang 추천 메타: tên comp ngắn có prefix `[상징]`, `[유물]`, `[영브]`, hậu tố `리롤`, tag `HOT` | Thưa, tên + icon | [augments tier](https://lolchess.gg/augments/set18/tier), [meta](https://lolchess.gg/meta), `img/ko-lolchess-1.png` | Cao |
| MetaTFT (dùng ở KR) | (ngoài phạm vi ngôn ngữ; xem báo cáo EN) | — | — | — | Thảo luận DC: [4234587](https://gall.dcinside.com/mgallery/board/view/?id=tft&no=4234587) | TB |
| 덱지지 (deck.gg) | Không tìm thấy sản phẩm TFT nào | — | — | — | search không ra | Cao (vắng mặt) |

Ghi chú: patch note OP.GG 2026-02-04 "챔피언에 맞는 최적의 증강체를 오버레이로!" và 2026-06-08 "증강체 칼바람 전적" là của LoL (Arena/ARAM), không phải TFT ([patch-notes](https://op.gg/desktop/ko/patch-notes)) — tin cậy TB.

## Chính sách Riot (bản KR + doc TFT)

| Điểm | Nội dung | Nguồn |
|---|---|---|
| Cấm chung | "플레이 도중 플레이어 대신 결론 도출" — app không được kết luận thay người chơi; khuyên "먼저 게임을 플레이한 다음 복기하고 분석" | [third-party-applications](https://support.riotgames.com/ko-kr/riot/events/third-party-applications) |
| TFT dev policy | Static recommendation pre-game OK; "Issues arise when the recommendations adjust in real time based on the player's actions in game and give direct prescriptions of what to do." | [developer.riotgames.com/docs/tft](https://developer.riotgames.com/docs/tft) |
| Memory access | Từ 2026-10-06 chặn app đọc memory chưa được duyệt; app đã biết gia hạn tới 2027-04; app chỉ chụp màn hình không bị ảnh hưởng; dùng app không gây ban | [game-memory-access](https://support.riotgames.com/ko-kr/riot/performance/game-memory-access-removed-for-third-party-apps) |

Suy ra (của tôi, chưa kiểm chứng): OP.GG an toàn vì số liệu augment là **tĩnh, giống nhau cho mọi người**, không có verdict. Overlay của mình (verdict "pick/reroll slot n" theo plan) nằm đúng vùng xám mà policy mô tả → hợp lý cho luận văn/replay, rủi ro nếu phát hành.

## Phản ứng cộng đồng (DC 롤토체스 마이너 갤러리)

| Ý | Trích | Nguồn |
|---|---|---|
| Người mới tăng rank nhờ chọn augment theo tool | "메타tft 이거 설치하고나서 점수 ㅈㄴ 잘오름 / 증강 사기인거 고르는게 실력이네" | [4234587](https://gall.dcinside.com/mgallery/board/view/?id=tft&no=4234587) |
| Nhiều nguồn tier mâu thuẫn gây rối | "롤체지지랑 아카데미랑 메타tft같이보니까 헷갈리는데 … 어디믿어야함" | [4233021](https://gall.dcinside.com/mgallery/board/view/?id=tft&no=4233021) |
| Hỏi overlay nào tốt nhất, không ai trả lời | "오버레이 goat가 머임??" / "통계 프로그램 이런건 보통 어떤거 씀?" | [4237555](https://gall.dcinside.com/mgallery/board/view/?id=tft&no=4237555), [4228387](https://gall.dcinside.com/mgallery/board/view/?id=tft&no=4228387) |
| Từ lóng: "평등" = 평균 등수 (avg placement), metric người KR nói hằng ngày | "근본챌은 700판박고 평등3.8" | [search 평등](https://gall.dcinside.com/mgallery/board/lists?id=tft&s_type=search_subject_memo&s_keyword=%ED%8F%89%EB%93%B1) |

Không tìm thấy (Inven, DC) phàn nàn cụ thể về overlay augment che thẻ hay lag. Tín hiệu cộng đồng mỏng.

## Pattern nên copy

1. **Một khối/ thẻ, một hàng** (OP.GG): tên + ≤4 số cùng định dạng label-nhỏ/số-to. Không chồng badge+bar+pill+verdict.
2. **Chip góc thẻ** (OP.GG shop/synergy, DAK.GG shop): 1 chip nhỏ góc trên-phải; viền liền vs viền đứt để mã hoá "đã đạt" vs "đang tiến" — thay pill màu dài.
3. **Nhấn mạnh bằng kích thước, không bằng màu**: thẻ hover/được chọn phóng to dải số (OP.GG).
4. **Tag 1 ký tự / từ ngắn**: `HOT`, `U`, `N` (DAK.GG); prefix `[상징]`, hậu tố `리롤` (lolchess). → plan pill nên rút về 1 token ngắn ("9", "8", "R"/"리롤").
5. **Deck/plan chọn sẵn ở panel riêng**, overlay thẻ chỉ phản ánh plan đang chọn (OP.GG "first deck auto-selected").
6. Dùng **평등/평균 등수** làm số chính — người KR quen; tier chữ để cho web.

## Anti-pattern

- Nhiều nguồn/tín hiệu mâu thuẫn trên cùng quyết định → "어디 믿어야함" (DC 4233021). Overlay hiện tại có tier + rank + score + pills + verdict = 5 tín hiệu có thể lệch nhau.
- Dải số đặt giữa thẻ che mô tả augment (OP.GG) — chấp nhận được vì 4 số; nếu dày hơn sẽ che chữ cần đọc.
- Verdict real-time kê đơn ("pick slot 2") — vùng Riot policy nêu rõ là có vấn đề.

## Câu hỏi chưa giải quyết

- lolchess tier chấm bằng thống kê hay biên tập? Trang không ghi.
- Bản "Enhanced" của OP.GG augment overlay khác gì bản thường? Ảnh marketing giống hệt nhau (md5 trùng, đã xoá bản trùng).
- Streamer KR (방송) có bật overlay augment khi live không — không tìm được bằng chứng.
- Riot đã từng yêu cầu gỡ overlay augment nào ở KR chưa — không tìm thấy.

## Sources

- https://op.gg/desktop/ko/overlays ; https://op.gg/desktop/ko/games/tft ; https://op.gg/desktop/ko/patch-notes
- https://op.gg/tft/meta-trends/augments?hl=ko_KR
- https://desktop.dak.gg/ (→ dak.gg/desktop)
- https://lolchess.gg/augments/set18 ; https://lolchess.gg/augments/set18/tier ; https://lolchess.gg/meta
- https://support.riotgames.com/ko-kr/riot/events/third-party-applications
- https://support.riotgames.com/ko-kr/riot/performance/game-memory-access-removed-for-third-party-apps
- https://developer.riotgames.com/docs/tft
- https://gall.dcinside.com/mgallery/board/view/?id=tft&no=4234587 ; …no=4233021 ; …no=4237555 ; …no=4228387
