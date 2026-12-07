# Overwolf Overlay Feasibility

Nghiên cứu 2026-10-07, mức high: 9 agent tìm (3 nhánh × EN/ZH/RU) + 3 agent kiểm chéo đối kháng.
Câu hỏi: dựng **cửa sổ overlay** bằng Overwolf trên backend Python sẵn có (CV giữ nguyên, không
dùng GEP) cho demo đồ án và playtest 10–20 người, hạn ~2027-01-20, có khả thi không?

## Khuyến nghị

**Không dùng Overwolf làm đường chính.** Giữ overlay không inject (Python hiện có, hoặc Electron
thuần trong suốt), yêu cầu người chơi để borderless. Overwolf chỉ là việc phụ, làm nếu proposal
được duyệt trong ~2 tuần.

Lý do không nằm ở kỹ thuật mà ở **cổng duyệt**, và cả ba cổng đều là văn bản chính thức:

| # | Cổng chặn | Nguồn |
|---|---|---|
| 1 | Chưa whitelist thì không load được app unpacked, kể cả trên máy mình. Whitelist chỉ qua App proposal, không có thời hạn công bố | [dev environment](https://dev.overwolf.com/ow-native/getting-started/onboarding-resources/setting-up-dev-environment) |
| 2 | "Overwolf currently doesn't approve private apps"; QA không duyệt app thiếu ads/subscription. Không có ngoại lệ học thuật | [roadmap](https://dev.overwolf.com/ow-native/getting-started/project-roadmap), [Developer Terms](https://legal.overwolf.com/docs/overwolf/developers/developer-terms) |
| 3 | Console (Test Channel, build key để phát cho tester) chỉ cấp **sau** khi QA duyệt; lúc phát hành còn cần Riot duyệt | [console](https://dev.overwolf.com/ow-native/developers-console/the-developers-console), [Riot compliance](https://dev.overwolf.com/ow-native/guides/game-compliance/riot-games) |
| 4 | Trang TFT của Overwolf: "DO NOT include augment data support in your apps". Sản phẩm là augment advisor, proposal dễ bị từ chối ngay vòng đầu | [TFT GEP](https://dev.overwolf.com/ow-native/live-game-data-gep/supported-games/teamfight-tactics/) |

Chi tiết: [verified-platform.md](261007-overwolf-overlay/verified-platform.md).

## Phần kỹ thuật thì làm được (trên giấy)

| Hạng mục | Kết quả | Mức chắc |
|---|---|---|
| App chỉ-overlay, không khai `game_events` | Cấu hình có trong tài liệu (`game_targeting` tách khỏi `game_events`) | Khai báo, chưa ai thử trên TFT |
| Inject vào TFT Unreal | Game list có mục 281641 (class **28164**, PBE 28162), `TFTClient-Win64-Shipping.exe`, `InjectionDecision=Supported` | Khai báo, chưa thử |
| Nối backend Python | WebSocket/HTTP tới `127.0.0.1` (permission "Web"); hoặc Process Manager plugin chạy EXE | Tài liệu chính thức |
| ow-electron | Tự host được, nhưng vẫn cần App UID + build key từ Console, và ký số 2 lần bằng chứng thư CA | Tài liệu chính thức |
| Exclusive fullscreen | Không nguồn chính thức nào xác nhận cho LoL/TFT | Không kiểm được |

Chi tiết: [verified-gep.md](261007-overwolf-overlay/verified-gep.md).

## Rủi ro mới, không riêng Overwolf

| Phát hiện | Ảnh hưởng tới đồ án |
|---|---|
| Từ **2026-10-06** Riot chặn truy cập bộ nhớ game với app lạ ở mọi tựa, kể cả TFT; tool đã duyệt được gia hạn tới 04-2027. Văn bản nhắc cả "overlays", không nêu tên Overwolf | Overlay inject (Overwolf) nằm trong vùng xám. Đọc màn hình + cửa sổ topmost không được nhắc tới: không cấm, cũng không bảo đảm. [Riot support](https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps) |
| Riot coi gợi ý thời gian thực thay đổi theo diễn biến trận, "dictate player decisions", là **không được duyệt**, trên mọi nền tảng. Dạng được phép là dữ liệu tĩnh trước trận | Xếp hạng "chọn lõi này" trên màn chọn lõi là rủi ro chính sách cao dù overlay viết bằng gì. Đọc màn hình thay cho GEP không đổi điều này. [docs/tft](https://developer.riotgames.com/docs/tft) |
| Ngày ra client standalone: Riot tự mâu thuẫn, trang tin ghi **09-10**, trang hỗ trợ ghi **03-11** | Mốc "probe trước 2026-10-09" trong `local_docs/next-steps.md` có thể sớm hơn thực tế; chạy probe sớm vẫn không hại |
| Không tìm thấy ca khoá tài khoản nào do overlay thụ động, ở cả 3 ngôn ngữ | Vắng bằng chứng, không phải bằng chứng an toàn. FAQ Vanguard là bản 2024 |

Chi tiết: [verified-policy.md](261007-overwolf-overlay/verified-policy.md).

## Sửa lại sự thật đang ghi trong repo

| Đang ghi | Đúng ra |
|---|---|
| Game ID TFT = 21570, PBE = 215701 | 21570 chỉ là ID tra trạng thái. ID để target overlay là **28164** (PBE 28162). 215701 đã chết (và trong game list là The Division 2) |
| `vanguard-risk.md`: thống kê lõi "REFUTED" | Riot bỏ **trường API**, không cấm **hiển thị**; chỉ tài liệu Overwolf gọi hiển thị là vi phạm. Cần viết lại câu, không đảo kết luận |

## Bất đồng giữa các ngôn ngữ

- EN đề xuất "private app + Test Channel" làm lối đi cho playtest; kiểm chéo bác bỏ bằng chính tài liệu Overwolf.
- RU kết luận overlay-only không bị lệnh chặn 06-10 đụng tới; văn bản Riot không cho phép nói chắc vậy.
- ZH và RU không có nội dung riêng về nền tảng Overwolf; giá trị chính là xác nhận cửa sổ topmost thường không vẽ được trên exclusive fullscreen.

## Còn chưa biết, và phép thử rẻ nhất

| Chưa biết | Phép thử |
|---|---|
| Proposal augment advisor có được nhận, mất bao lâu | Gửi form (miễn phí), hỏi Discord dev 3 câu: app học thuật, tester có cần whitelist, console trước QA cho ow-electron |
| Vanguard có phản ứng với cửa sổ topmost trên client Unreal | Chạy `scripts/demo_overlay.py` trên một ván thật, thử cả 3 chế độ hiển thị |
| App đã duyệt hiện gì trên màn chọn lõi Set 18 | Cài MetaTFT + TFT Academy, chơi một ván thường, chụp màn chọn lõi |
| Riot có chấp nhận playtest đồ án là "personal product" | Đăng ký trên Developer Portal, nêu rõ playtest |

## Related

- [verified-gep.md](261007-overwolf-overlay/verified-gep.md) · [verified-platform.md](261007-overwolf-overlay/verified-platform.md) · [verified-policy.md](261007-overwolf-overlay/verified-policy.md)
- [vanguard-risk.md](vanguard-risk.md) · [prior-art.md](prior-art.md) · [set-data.md](set-data.md)
- [../SPEC.md](../SPEC.md) §9 quyết định #5
