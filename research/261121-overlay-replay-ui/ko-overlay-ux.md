# ko-overlay-ux

Nghiên cứu nguồn tiếng Hàn (7 vòng search+fetch, chỉ query tiếng Hàn) về nguyên tắc HUD/인게임 오버레이 nhìn lướt, cách hiển thị 추천 이유/신뢰도, và 색약 UI. Chỉ nguyên tắc, không khảo sát lại tool TFT.

## Đánh giá nguồn (thẳng thắn)

- Không tìm được bài NDC / blog UX của NEXON, NCSOFT, Krafton, Smilegate nói riêng về 정보 위계 trong HUD. Bài NDC có liên quan nhất chỉ nói về độ dễ đọc chữ trên gamepad (TL, NDC25). Blog 넥슨 UX분석실 bàn về trí nhớ, không bàn về HUD.
- Bằng chứng mạnh nhất: (a) A/B test thật về badge lý do gợi ý (+11% CTR); (b) dữ liệu 색각이상 ở Hàn (nam 5.9%); (c) các game Hàn thêm 색약 모드 vì người chơi phản ánh; (d) nhiều blog thực hành đồng thuận với nhau. Phần còn lại là blog/sách thực hành, không có dữ liệu đo.
- WebSearch chỉ chạy ở US nên ít kết quả brunch/velog. Một số URL tiếng Hàn bị lỗi khi fetch: nuli.navercorp (lỗi cert), thisisgame (403), koreascience (lỗi socket).

## Bảng nguyên tắc

| # | Nguyên tắc | Bằng chứng | Nguồn | Áp dụng cho overlay 3 thẻ |
|---|---|---|---|---|
| P1 | HUD chỉ giữ thông tin "지금 행동을 바꾸게 만드는" | "HUD에는 즉시 판단에 필요한 정보만 남겨야 한다… 상세 능력치, 긴 설명은 메뉴나 도감으로" | [tilnote/wislan](https://tilnote.io/pages/6a084131215f88a030ac00c3), [wikidocs HUD](https://wikidocs.net/356741) | Trong 30 s chỉ hiện tier + một token plan. Score bar, rank, plan phụ thì đưa sang hover hoặc replay viewer |
| P2 | 상황별 UI: hiện theo ngữ cảnh | "전투 중에는 생존과 공격에 필요한 정보만… 상황에 따라 UI가 바뀌면 화면은 가벼워지고 판단은 빨라진다". Ví dụ boss UI chỉ hiện khi cần | [tilnote](https://tilnote.io/pages/6a084131215f88a030ac00c3) | Vòng reroll chỉ hiện khi khuyên reroll. Không vẽ vòng mờ trên mọi nút |
| P3 | Xếp output theo mức quan trọng × tần suất thay đổi. Để trống giữa màn hình | "중요도와 변경 빈도별로 출력물을 순위를 매기세요", "지금 당장 중요한 것만" | [Unity KR blog](https://unity.com/kr/blog/video-game-ui-ux-basics) | Bám chip vào mép thẻ, không phủ phần tên/mô tả augment mà người chơi cần đọc |
| P4 | 모든 것을 강조하면 아무것도 강조되지 않는다. Màu nhấn chỉ dùng ở một chỗ | "강조색은 한 곳에만", tối đa 3 điểm chính | [Brand Hackers](https://brandhackers.kr/journal/visual-hierarchy-product-page-layout-conversion), [kimdirector](https://www.kimdirector.co.kr/1092) | Chỉ thẻ đứng đầu có viền nhấn. Không đồng thời viền verdict toàn cục + màu tier + màu pill |
| P5 | Tạo thứ bậc bằng kích thước, chỉ 2–3 cỡ | "크기를 이용한 강조는 가장 간단하면서도 확실한 방법", 2~3개 텍스트 크기 | [mobiinside](https://www.mobiinside.co.kr/2022/11/15/visual-hierarchy/), [kimdirector](https://www.kimdirector.co.kr/1092) | Thẻ đầu chip to (L), thẻ khác M/S. Giống OP.GG phóng to khi hover |
| P6 | Khác hình dạng thì hút mắt (von Restorff) | "형태가 다른 것이 있다면 그 요소에 더 눈이 가고" | [mobiinside](https://www.mobiinside.co.kr/2022/11/15/visual-hierarchy/) | Phân biệt pick và reroll bằng hình (viền liền / viền đứt, icon ↻), không chỉ bằng màu |
| P7 | 일관된 언어: cùng nghĩa thì cùng màu, cùng icon | "같은 의미에는 같은 색, 같은 아이콘, 같은 소리" | [tilnote](https://tilnote.io/pages/6a084131215f88a030ac00c3) | Bảng màu plan dùng chung cho overlay và replay. Màu tier không được trùng màu plan |
| P8 | Icon kèm nhãn ngắn dễ hiểu hơn icon trơn | Icon có nhãn: 88% người đoán đúng chức năng; icon không nhãn: 60%. Chức năng trừu tượng thì cần chữ ngắn | [brunch ebprux](https://brunch.co.kr/@ebprux/172) (tổng hợp, gốc là UX research nước ngoài) | Token plan = icon + 1–2 ký tự ("9", "8", "↻"), không dùng nhãn dài |
| P9 | Badge 추천 이유 làm tăng tương tác | 오늘의헤드라인 A/B: badge "맞춤추천"/"급상승" giúp CTR toàn trang +11% | [hyejinni AI UX](https://hyejinni.github.io/blog/ai-ux) | Mỗi thẻ có tối đa một badge lý do rất ngắn (vd. "8렙 핵심", "이코노미"). Nguyên câu giải thích thì để ở replay |
| P10 | 설명가능 추천 làm tăng 신뢰/수용. Lý do viết ở dạng một câu ngắn | "최근에 봤던 상품과 유사한 상품이에요". Giải thích giúp tăng 투명성, 만족도 | [Blux](https://blog.blux.ai/explainable-ai-recommendation), [velog clock509](https://velog.io/@clock509/%EC%B6%94%EC%B2%9C%EC%8B%9C%EC%8A%A4%ED%85%9C%EC%9D%98-UIUX2) | Lý do bám theo plan người chơi đã chọn ("plan 8렙 기준"), không đưa ra số trừu tượng |
| P11 | 선택 과부하: giới hạn 3–4 lựa chọn và luôn làm nổi phương án gợi ý | "3~4가지 옵션으로 제한… 추천 선택 사항을 강조" | [renascence choice-overload](https://www.renascence.io/kr/behavioral-biases/choice-overload-effect), [toss feed](https://toss.im/tossfeed/article/everyday-economics-16-too-many-options) | Game đã cho sẵn 3 thẻ. Chỉ nhấn một thẻ, thẻ thứ hai sát điểm thì đánh dấu nhẹ "근소". Hợp với chính sách Riot: đưa vài lựa chọn chứ không ra lệnh |
| P12 | Màn hình là công cụ hỗ trợ phán đoán. Không chơi thay người chơi | "좋은 UI는 플레이어를 대신해 게임을 해 주지 않고… 선택의 결과를 분명히" | [tilnote UI 편의](https://tilnote.io/pages/6a084ccf215f88a030ad2ddf) | Chỉ hiện "gợi ý + lý do", không ghi "PICK THIS" |
| P13 | Không truyền thông tin chỉ bằng màu (색만으로 구분 금지) | "색만으로 정보를 구분하지 말고 모양, 패턴, 텍스트를 함께". Chữ cần độ tương phản 4.5:1, chữ lớn 3:1 | [tilnote](https://tilnote.io/pages/6a084131215f88a030ac00c3), [brunch gdolwon](https://brunch.co.kr/@gdolwon/41), [web.dev KO](https://web.dev/learn/accessibility/color-contrast/?hl=ko) | Mỗi plan có ký tự hoặc hình riêng. Chip có nền tối đặc để giữ tương phản trên nền game |
| P14 | 색각이상 phổ biến ở nam giới Hàn | Nam 5.9%, nữ 0.4%, đa số là 적록. Seoul tăng 명도/채도 cho đỏ/xanh lá thay vì bỏ hẳn hai màu này | [Seoul 안전색](https://news.seoul.go.kr/culture/?p=518221) | Tránh cặp đỏ–xanh lá cho pick/reroll. Nếu buộc dùng thì phải chênh mạnh về độ sáng |
| P15 | Game Hàn bổ sung 색약 모드 sau khi người chơi kêu | LoL, 로스트아크 (sàn đỏ khó nhìn), 7대죄 (xanh lá đổi thành vàng), PUBG M (적록/청황) | [inven LoL](https://www.inven.co.kr/board/lol/2778/567), [netmarble 7ds](https://forum.netmarble.com/7ds/view/19/132426), [PUBG M help](https://pubgmobile.helpshift.com/hc/ko/3-pubg-mobile/faq/272-how-do-i-play-in-color-weakness-mode/?p=all&l=ko) | Tách palette ra config để đổi được. Mặc định dùng palette an toàn cho 색약 |
| P16 | Phóng to có chọn lọc: chỉ phóng chữ nhỏ, giữ layout | TL NDC25: "작은 글자만 커지도록" để không vỡ layout | [inven NDC25](https://www.inven.co.kr/webzine/news/?news=307035) | Đặt cỡ chữ chip tối thiểu, tính theo độ phân giải. Không scale đều mọi thành phần |
| P17 | HUD gây phẫn nộ khi che chỉ số chính | Riot sửa HUD First Stand sau phản hồi: KDA trực quan hơn, thanh máu dễ đọc hơn | [inven 303869](https://m.inven.co.kr/webzine/wznews.php?iskin=imas&l=139484&p=3&idx=303869) | Overlay không được che tên augment hay nút reroll gốc của game |

## Luật thiết kế (xếp hạng)

1. **Một điểm nhấn cho mỗi màn hình** (P4, P5, P11). Chỉ thẻ đứng đầu có viền nhấn và chip cỡ L. Bỏ chồng ba lớp viền verdict + tier + rank.
2. **Trong 30 s chỉ hiện thứ làm đổi quyết định** (P1–P3). Mỗi thẻ hiện tier + một token plan. Score bar, rank, plan phụ, câu giải thích thì để hover hoặc replay.
3. **Nhãn thành token** (P8, P9). Dạng icon + ≤2 ký tự, kèm tối đa một badge lý do ≤4 ký tự Hàn hoặc 1–2 từ.
4. **Màu không bao giờ đứng một mình** (P6, P13–P15). Phân biệt pick/reroll bằng hình (liền/đứt, ↻). Plan phân biệt bằng ký tự. Tránh cặp đỏ–xanh lá. Chữ đạt tương phản ≥4.5:1 trên nền đặc.
5. **Gợi ý, không ra lệnh** (P11, P12). Hiện thẻ đầu + "근소" nếu thẻ hai sát điểm. Không có chữ mệnh lệnh.
6. **Bám vào đối tượng, không che thông tin gốc** (P3, P17). Chip nằm ở mép thẻ. Vòng reroll chỉ xuất hiện khi khuyên reroll.
7. **Giữ một bảng ngữ nghĩa thống nhất** (P7). Màu/icon plan dùng chung cho overlay và replay. Tier dùng chữ (S/A/B) chứ không dùng màu.
8. **Palette cấu hình được, mặc định an toàn cho 색약** (P15, P16). Chữ chip có cỡ tối thiểu theo độ phân giải.

## Câu hỏi chưa giải

- Không có số đo nào về thời gian đọc HUD trong game Hàn. Luật 1–3 nên kiểm bằng playtest: đo thời gian từ lúc mở màn augment đến lúc pick.
- Màu tier gốc của TFT (실버/골드/프리즘) có xung đột với màu nhấn của overlay không? Chưa có nguồn về 색약 cho tier augment.
- Badge lý do bằng tiếng Hàn hay tiếng Việt cho demo? Đây là quyết định của người dùng.

## Sources

- https://unity.com/kr/blog/video-game-ui-ux-basics
- https://tilnote.io/pages/6a084131215f88a030ac00c3
- https://tilnote.io/pages/6a084ccf215f88a030ad2ddf
- https://wikidocs.net/356741
- https://brandhackers.kr/journal/visual-hierarchy-product-page-layout-conversion
- https://www.kimdirector.co.kr/1092
- https://www.mobiinside.co.kr/2022/11/15/visual-hierarchy/
- https://brunch.co.kr/@ebprux/172
- https://hyejinni.github.io/blog/ai-ux
- https://blog.blux.ai/explainable-ai-recommendation
- https://velog.io/@clock509/%EC%B6%94%EC%B2%9C%EC%8B%9C%EC%8A%A4%ED%85%9C%EC%9D%98-UIUX2
- https://www.renascence.io/kr/behavioral-biases/choice-overload-effect
- https://toss.im/tossfeed/article/everyday-economics-16-too-many-options
- https://brunch.co.kr/@gdolwon/41
- https://web.dev/learn/accessibility/color-contrast/?hl=ko
- https://news.seoul.go.kr/culture/?p=518221
- https://www.inven.co.kr/board/lol/2778/567
- https://forum.netmarble.com/7ds/view/19/132426
- https://pubgmobile.helpshift.com/hc/ko/3-pubg-mobile/faq/272-how-do-i-play-in-color-weakness-mode/?p=all&l=ko
- https://www.inven.co.kr/webzine/news/?news=307035
- https://m.inven.co.kr/webzine/wznews.php?iskin=imas&l=139484&p=3&idx=303869
- https://ditoday.com/?p=108925 (넥슨 UX분석실 — about memory, not HUD; not used for any rule)
