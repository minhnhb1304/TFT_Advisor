# en-overlay-ux

Nguyên tắc có bằng chứng cho overlay glanceable trên màn hình chọn augment (3 card, ~30 s, người chơi vừa scout/reroll). Chỉ tìm nguồn tiếng Anh. Không khảo sát app TFT.

Độ tin cậy: **[F]** = đã đọc trang/PDF gốc; **[S]** = chỉ có snippet/abstract, chưa đọc full.

## Bảng nguyên tắc

| # | Nguyên tắc | Bằng chứng | Nguồn | Áp dụng cho overlay 3 card |
|---|---|---|---|---|
| 1 | Độ nổi phải tương ứng độ quan trọng; giữ ít noise | Riot: "the amount of attention ... should match its level of importance"; "visual noise adds up quickly" [F] | [Riot – Clarity in League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/) | Mỗi card chỉ có 1 tín hiệu nổi nhất (tier/verdict). Rank, score bar, pill là phụ: nhỏ hơn, nhạt hơn, hoặc bỏ |
| 2 | Đặt thông tin ngay cạnh vật nó giải thích (spatial contiguity / proximity compatibility) | Meta-analysis Ginns d=0.85; Cenkci & Schroeder g=0.63 (58 so sánh) [S]; Wickens PCP [S] | [Frontiers 2019](https://www.frontiersin.org/journals/education/articles/10.3389/feduc.2019.00086/pdf), [PCP – SWOV](https://swov.nl/nl/publicatie/proximity-compatibility-principle-its-psychological-foundation-and-relevance-display) | Chip đặt cố định ở footer từng card (giống MetaTFT). Bỏ verdict border toàn cục tách rời card; ring reroll chỉ nằm trên nút reroll |
| 3 | Nói thông tin ở chỗ mắt đang nhìn | Hodent: truyền tin "where the eyes are looking" thay vì ở góc màn hình [S] | [Creative Bloq – Hodent](https://www.creativebloq.com/features/how-neuroscience-and-ux-impacts-video-game-design) | Mắt người chơi ở trên tên/icon card. Không dùng panel ở góc cho quyết định chính |
| 4 | Tầm nhìn ngoại vi: chỉ đọc được 1 ký tự lớn, độ tương phản sáng/tối, chuyển động; không đọc được chuỗi chữ hay phân biệt màu | Tilford: "reading more than one solitary number or letter is extremely difficult" ngoài điểm nhìn; brightness > hue [F] | [Game Developer – Peripheral HUD](https://gamedeveloper.com/design/perceiving-without-looking-designing-huds-for-peripheral-vision) | Khi người chơi nhìn board/shop, overlay chỉ cần nói được 1 thứ: 1 chữ cái tier lớn hoặc card sáng hơn/mờ đi. Label dài ("Fast 9 borrowed") vô dụng ở ngoại vi |
| 5 | Working memory thị giác ~4 object; feature gói chung trong object thì rẻ | Luck & Vogel 1997: 4 object, kể cả object 4 feature [S] | [Nature 390](https://www.doi.org/10.1038/36846) | Toàn màn hình ≤ ~4 tín hiệu nổi (3 chip card + 1 reroll). Gộp tier+plan vào **1 chip** chứ không rải badge/pill/bar riêng |
| 6 | Kết hợp feature (conjunction) không pop-out → phải dò tuần tự | Healey: conjunction target cần serial search; luminance được ưu tiên hơn hue [S] | [Healey – Perception in Vis](https://www.csc2.ncsu.edu/faculty/healey/PP/index.html) | "Card nào vừa xanh vừa có viền vàng?" là conjunction. Mã hóa "nên lấy" bằng 1 kênh duy nhất (size+độ sáng) |
| 7 | Mã hóa thừa (màu + hình) tăng tốc tìm, nhưng không luôn luôn | Redundancy gain trong visual search; một số nghiên cứu không lặp lại được [S] | [Nothelfer et al.](https://visualcognition.psych.northwestern.edu/publications/NothelferRedundantEncoding.pdf), [Springer 1992](https://link.springer.com/article/10.3758/BF03213019) | Pill plan = màu + chữ/icon (F9/F8/R), không chỉ màu |
| 8 | Chuyển động bắt chú ý ngoại vi tốt hơn màu/hình nhưng gây xao nhãng, khó chịu | Bartram, Ware, Calvert: moticons; vài kiểu motion "much more distracting and irritating" [S] | [Moticons IJHCS 2003](https://www.interruptions.net/literature/Bartram-IJHCS03.pdf) | Chỉ 1 nhịp pulse ngắn khi khuyến nghị đổi (reroll ra card mới). Không nhấp nháy liên tục |
| 9 | Composition/ngữ nghĩa HUD tác động mạnh hơn kích thước/màu; người giỏi bị ảnh hưởng nhiều hơn | Caroux & Isbister 2016; Caroux et al. 2023: chỉ phần tử liên quan task chính mới đổi performance [S] | [IJHCS 2016](https://hal.archives-ouvertes.fr/hal-01455547/file/Caroux&Isbister-IJHCS-InPress-PrePrint.pdf), [BIT 2023](https://econpapers.repec.org/RePEc:taf:tbitxx:v:42:y:2023:i:10:p:1466-1486) | Cắt *nội dung* quan trọng hơn chỉnh style. Người dùng là Challenger → noise hại nhiều hơn |
| 10 | Spatial UI (gắn vào vật trong scene) khi cần thông tin vượt quá game | Taxonomy diegetic/meta/spatial/non-diegetic (Fagerholt & Lorentzon 2009) [F tóm tắt] | [Game Developer – UI in games](https://gamedeveloper.com/design/user-interface-design-in-video-games) | Overlay của mình là spatial: gắn vào card, không phải HUD rời |
| 11 | Riot: được highlight quyết định quan trọng và đưa nhiều lựa chọn; không được bỏ quyết định khỏi người chơi | "may highlight decisions that are important and give multiple choices" [F] | [Riot Dev Policies](https://developer.riotgames.com/policies/general) | Highlight 1 card + luôn hiển thị lựa chọn thay thế có điều kiện. Câu cấm "dictate player action" chỉ thấy ở bài thứ cấp, chưa thấy trong trang policy đã fetch |
| 12 | Hiện recommendation trước khi người dùng quyết định nhanh nhất dưới áp lực thời gian, nhưng overreliance tăng | AI-before nhanh hơn AI-after (p=0.02); overreliance 41% → 59% khi có time pressure [F] | [Swaroop et al. arXiv 2306.07458](https://ar5iv.labs.arxiv.org/html/2306.07458) | Với 30 s, hiện khuyến nghị ngay là đúng. Bù overreliance bằng confidence + backup, không bắt người chơi click thêm |
| 13 | Cognitive forcing giảm overreliance nhưng bị người dùng ghét nhất | N=199; thiết kế giảm overreliance nhiều nhất có rating thấp nhất [S] | [Buçinca et al. CHI'21](https://arxiv.org/abs/2102.09692v1) | Không dùng forcing (hỏi lại, che khuyến nghị) trong game; dành cho replay viewer nếu cần |
| 14 | Explanation chỉ giảm overreliance khi dễ đọc hơn việc tự kiểm chứng; visual highlight tốt hơn chữ | 5 study, N=731; highlight > written [F] | [Vasconcelos et al. arXiv 2212.06823](https://ar5iv.labs.arxiv.org/html/2212.06823) | "Why" trong game = icon tướng/trait đã có trên board, không phải câu văn |
| 15 | Trong real-time: prompt "what" ngắn giúp nhớ; "why" chi tiết làm tăng cognitive load | N=111 người chơi Dota 2 [F – abstract] | [Robertson et al. IUI'21](https://eprints.whiterose.ac.uk/173081/1/IUI_2021_Wait_But_Why_.pdf) | Overlay: 1–2 từ ("Fast 8"). "Why" đầy đủ đưa vào replay viewer |
| 16 | Explanation nên contrastive ("sao A mà không B") và chọn lọc | Miller 2019 tổng quan khoa học xã hội [S] | [Miller arXiv 1706.07269](https://arxiv.org/abs/1706.07269) | Backup line dạng "nếu chơi Reroll → card B" chính là contrastive |
| 17 | Confidence score giúp calibrate trust, nhưng chỉ khi model calibrated; local explanation không giúp | Zhang, Liao, Bellamy FAT* 2020 [S] | [arXiv 2001.02114](https://arxiv.org/pdf/2001.02114) | Chỉ hiện confidence nếu đã kiểm chứng trên held-out. Nếu không, đừng giả vờ có số |
| 18 | Cảnh báo phân 3 mức tốt hơn nhị phân | Likelihood alarm 3-stage giảm deficit của binary alarm (Wiczorek & Manzey) [S] | [CORE](https://core.ac.uk/download/188356033.pdf) | Confidence = 3 mức rời (mạnh / hơi hơn / ngang nhau) thay vì score bar liên tục |
| 19 | Người dùng thấy xác suất "medium" khó hiểu, muốn khuyến nghị rõ; nhưng recommendation gây phân cực | Mastrianni et al.: "If you put medium risk there, I'll be like, is it recommended, or is it not?"; recommendation + info cho quyết định đúng hơn không AI (N=35) [F] | [arXiv 2505.11996](https://arxiv.org/pdf/2505.11996) | Mức confidence phải dịch ra hành động ("lấy", "gần ngang – tùy plan"), không để số trần |
| 20 | Không truyền tin bằng màu đơn thuần; ~8–10% nam giới mù màu đỏ–lục | GAG + XAG 103: thêm shape/icon/text; cho chỉnh màu [F] | [GAG](https://gameaccessibilityguidelines.com/ensure-no-essential-information-is-conveyed-by-a-colour-alone/), [XAG 103](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/103) | Pill/tier có chữ; tránh cặp đỏ–lục cho PICK/REROLL |
| 21 | Palette an toàn cho mù màu | Wong 2011: 8 màu phân biệt được với red-green CVD [S] | [Wong, Nat Methods](https://nature.berkeley.edu/garbelottoat/wp-content/uploads/nmeth.1618.pdf-WT.pdf) | 3 plan: Blue #0072B2, Orange #E69F00, Vermillion #D55E00 hoặc Sky Blue #56B4E9; kèm chữ |
| 22 | Cỡ chữ tối thiểu PC: 18 px body height @1080p; scale tới 200% | XAG 101 [F] | [XAG 101](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/101) | Chữ phụ trên chip ≥18 px (ascender→descender), chữ tier ≥ 2× |
| 23 | Tương phản 4.5:1 (chữ thường), 3:1 (chữ lớn); outline hoặc plate mờ đục khi nằm trên gameplay | XAG 102 + ví dụ Fenyx outline đen [F 101 / S 102] | [XAG 102](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/102) | Chip dùng nền đặc (opacity ≥ ~80%) + chữ sáng; không đặt chữ trong suốt trực tiếp lên art card |

## Quy tắc thiết kế (xếp hạng)

1. **Một nguồn, một tín hiệu chính mỗi card.** Tier, rank, score, verdict đều suy ra từ cùng 1 score nên không được mâu thuẫn; chỉ hiện *một* (chip tier/verdict lớn). Bỏ verdict border toàn cục hoặc biến nó thành trạng thái của chính chip. (#1, #5, #6)
2. **Neo vào card, vị trí cố định.** 1 chip ở footer mỗi card, cùng chỗ mọi lần; tín hiệu reroll chỉ nằm trên nút reroll. Không panel góc cho quyết định chính. (#2, #3, #10)
3. **Đọc được từ ngoại vi.** Chữ tier/verdict 1 ký tự, lớn, tương phản sáng/tối; card không khuyến nghị thì mờ đi (giảm luminance) chứ không thêm badge. Tối đa ~4 tín hiệu nổi toàn màn hình. (#4, #5)
4. **Highlight + lựa chọn có điều kiện, không ra lệnh.** Card tốt nhất được highlight; plan khác hiện dạng backup line contrastive "Reroll → B". Pill plan chỉ gắn vào card *tốt nhất cho plan đó*, bỏ pill "borrowed". Đúng policy Riot và giảm automation bias. (#11, #12, #16, #19)
5. **Confidence 3 mức rời, dịch ra hành động.** Ví dụ: chênh lớn = highlight đậm; chênh nhỏ = highlight nhẹ + hiện cả 2 plan; ngang = không highlight, chỉ hiện plan. Thay score bar liên tục. Chỉ làm vậy nếu score đã kiểm chứng calibrated trên held-out. (#17, #18, #19)
6. **"Why" ngắn trong game, dài trong replay.** Overlay: ≤2 từ hoặc icon tướng/trait. Lý do đầy đủ, so sánh, forcing (nếu muốn) để ở replay viewer. (#13, #14, #15)
7. **Màu không đứng một mình.** Plan = màu Wong + chữ (F9/F8/R); tránh đỏ–lục cho PICK/REROLL; chữ phụ ≥18 px, nền chip đặc, tương phản ≥4.5:1. (#20–#23)
8. **Motion chỉ để báo thay đổi.** 1 pulse ngắn khi khuyến nghị đổi sau reroll; không animation thường trực. (#8)

## Câu hỏi chưa giải quyết

- Các con số Caroux, Healey, Matthews (glanceability), Luck & Vogel chỉ từ snippet/abstract; chưa đọc full paper.
- Không tìm được nghiên cứu nào về "conditional recommendation" (if plan X → Y) trong UI có time pressure; quy tắc 4 là suy diễn từ Miller + Mastrianni + policy Riot.
- Câu "notifications that dictate player action ... are prohibited" chỉ thấy ở bài thứ cấp (lolnow.gg), không có trong trang policy Riot đã fetch; cần kiểm lại trang Riot support third-party-applications.
- Score của mình đã calibrated chưa (điều kiện để hiện confidence)? Cần kiểm trên dữ liệu playtest.
- Chưa có nghiên cứu trực tiếp nào về overlay trên màn hình chọn của game auto-battler; mọi bằng chứng đều chuyển từ HUD FPS/MOBA, y khoa, visualization.

## Sources

Tất cả URL nằm inline trong bảng ở trên.
