# Verified: Platform, approval and tech stack

Kiểm chứng đối kháng ngày 2026-10-07. Mọi trang `dev.overwolf.com` được mở lại qua WebFetch (bộ tóm tắt trung gian: trích dẫn là bản nó trả về, ngày tháng trong changelog KHÔNG tin được). `gh` CLI không có trên máy -> không tìm issue/code.

## Kết luận

Không khả thi để dựa vào Overwolf cho playtest 10-20 người trong ~10 tuần. Ba cổng chặn đều nằm trong tài liệu chính thức, cả ba nhà nghiên cứu đều bỏ sót hai cổng đầu:

| # | Cổng chặn | Trích dẫn chính thức | Nguồn |
|---|-----------|----------------------|-------|
| 1 | App "private" không được duyệt | "Overwolf currently doesn't approve private apps." | [ow-native roadmap](https://dev.overwolf.com/ow-native/getting-started/project-roadmap), [ow-electron roadmap](https://dev.overwolf.com/ow-electron/getting-started/project-roadmap) |
| 2 | Console (Test Channels, API key, build key) chỉ có SAU khi QA duyệt | "You will be given access to the Overwolf console ONLY after you submit your app and it's been approved by our QA team." | [developers console](https://dev.overwolf.com/ow-native/developers-console/the-developers-console), [release-your-app](https://dev.overwolf.com/ow-native/getting-started/release-your-app) |
| 3 | QA chỉ duyệt app public có ads/subscription + desktop window | "Overwolf won't approve any app that doesn't integrate Overwolf ads or Overwolf subscriptions." | [ow-native roadmap](https://dev.overwolf.com/ow-native/getting-started/project-roadmap) |

Hệ quả: lộ trình "Test Channel cho playtester không cần store approval" (EN) tự mâu thuẫn - muốn có Test Channel phải qua QA trước. Chạy trên máy của chính dev thì được, nhưng chỉ sau khi proposal được DevRel duyệt, không có SLA.

## Bảng kiểm chứng

| Claim | Trạng thái | Ghi chú |
|-------|-----------|---------|
| Native: chưa whitelist thì không load/run unpacked app, kể cả máy mình | confirmed-primary | [setting-up-dev-environment](https://dev.overwolf.com/ow-native/getting-started/onboarding-resources/setting-up-dev-environment) |
| Chỉ tài khoản whitelisted mới cài được app ngoài store (kể cả beta) | confirmed-primary | [ow-sdk-introduction](https://dev.overwolf.com/ow-native/reference/ow-sdk-introduction) |
| Whitelist chỉ qua App proposal; không công bố thời gian | confirmed-primary | Form `/app-idea-form` cần đăng nhập, không đọc được nội dung |
| "Private app" hợp với demo luận văn (EN) | contradicted | Định nghĩa đúng, nhưng câu ngay sau: không duyệt private app |
| Test Channel miễn review, có public tester link | confirmed-primary | [testing](https://dev.overwolf.com/ow-native/developers-console/releases-management/testing) - nhưng xem cổng #2 |
| Test Channel = đường tới 10-20 playtester không cần store (EN) | contradicted | Console chỉ cấp sau QA pass |
| Playtester trên Test Channel có cần whitelist không | unverifiable | Tài liệu im lặng |
| QA không có thời hạn công bố; "can vary" | confirmed-primary | [release-your-app](https://dev.overwolf.com/ow-native/getting-started/release-your-app), [ow-electron FAQ](https://dev.overwolf.com/ow-electron/getting-started/onboarding-resources/ow-electron-faq) |
| Revshare ads 70/30, subs 85/15, cả hai framework | confirmed-primary | [framework-overview](https://dev.overwolf.com/ow-native/getting-started/onboarding-resources/framework-overview); [Developer Terms](https://legal.overwolf.com/docs/overwolf/developers/developer-terms) 6.2, cập nhật 2025-10-09 |
| NET 60, tối thiểu $200, Payoneer | confirmed-primary | [monetization overview](https://dev.overwolf.com/ow-native/monetization/overview) |
| Ads bắt buộc | confirmed-primary (mâu thuẫn nội bộ) | Roadmap: bắt buộc. Terms 2.6: "may integrate". Trang monetization: chỉ cấm bên thứ ba |
| Có điều khoản riêng cho học thuật / phi thương mại | contradicted | Terms không có ngoại lệ nào; 2.4 cho Overwolf gỡ app không cần lý do |
| ow-electron dev mode cần OW_DEV_KEY (status "Approved") hoặc Console creds; không chạy trên bản đóng gói; chỉ Windows | confirmed-primary | [dev-mode](https://dev.overwolf.com/ow-electron/guides/dev-tools/dev-mode/), ow-electron >= 39.8.10 |
| ow-electron bản phát hành phải ký 2 lần, thiếu thì gaming packages không load | confirmed-primary | [app-signing](https://dev.overwolf.com/ow-electron/guides/dev-tools/app-signing) |
| Chứng thư phải từ CA tin cậy | confirmed-primary | Nằm ở FAQ ("DigiCert, Sectigo"), KHÔNG nằm ở trang app-signing như EN ghi |
| Self-signed có chạy được không; giá chứng thư | unverifiable | Không trang nào nói |
| ow-electron cho phép host/chia sẻ app ở bất kỳ đâu | confirmed-primary | FAQ + Terms Exhibit B 2.1.a; vẫn cần App UID + build key từ Console |
| Yêu cầu ký là mới (39.8.10), tutorial cũ đã stale | confirmed-primary | Changelog xác nhận nội dung; ngày tháng không xác minh |
| Overlay ow-electron: `registerGames`, `includeUnsupported` (default false) | confirmed-primary | [GamesFilter](https://dev.overwolf.com/ow-electron/reference/Overwolf-electron-APIs/overlay/interfaces/GamesFilter/); chưa ai thử với client TFT standalone |
| `passthrough` (default `noPassThrough`), `zOrder`, `ignoreKeyboardInput` | confirmed-primary | [OverlayWindowOptions](https://dev.overwolf.com/ow-electron/reference/Overwolf-electron-APIs/overlay/interfaces/OverlayWindowOptions/); 2 giá trị passThrough còn lại chưa mở được |
| Native: WebSocket/HTTP tới localhost/127.0.0.1 dưới permission "Web" | confirmed-primary | [ow-web](https://dev.overwolf.com/ow-native/reference/web/ow-web); `sendHttpRequest` ghi là "https request" - HTTP thuần chưa rõ |
| Native: Process Manager plugin chạy EXE ngoài (x64 .NET DLL) | confirmed-primary | [process-manager-plugin](https://dev.overwolf.com/ow-native/guides/dev-tools/plugins/the-process-manager-plugin); QA có soi EXE đóng kèm hay không: không nêu |
| LoL là "standard mode"; giới hạn fullscreen chỉ nêu CSGO/Warzone/Destiny 2 | confirmed-primary | [exclusive-mode-overlay](https://dev.overwolf.com/ow-native/guides/general-tech/exclusive-mode-overlay) |
| Overlay Overwolf render được trong exclusive fullscreen của LoL/TFT | unverifiable | Không có nguồn chính thức; th.gl chỉ là nguồn thứ cấp |
| TFT GEP: game ID 21570; cấm hiển thị augment data | confirmed-primary | [TFT GEP page](https://dev.overwolf.com/ow-native/live-game-data-gep/supported-games/teamfight-tactics); trang không nhắc client standalone |
| Sample app: 126 sao, bản JS thuần không cần build | confirmed-primary | [overwolf/sample-app](https://github.com/overwolf/sample-app); đổi author/name trong manifest thì không load được |
| ow-electron-packages-sample: 20 sao, cần Console creds + App UID + cert | confirmed-primary | [repo](https://github.com/overwolf/ow-electron-packages-sample) |
| TFT-Hextech-Helper (737 sao, Electron thuần) đang hỏng vì S18 | confirmed-primary | [repo](https://github.com/WJZ-P/TFT-Hextech-Helper) |
| Cửa sổ topmost thường không vẽ được trên exclusive fullscreen (ZH, RU) | confirmed-secondary | Zhihu + Habr nhất quán, không có nguồn Microsoft được mở |
| Thời gian tới cửa sổ overlay đầu tiên trên Overwolf | unverifiable | Không có báo cáo nào; bài dev.to 2023 là stale |
| MVP overlay Python thuần "vài buổi tối" (RU) | unverifiable | Năm bài viết suy đoán, không mở lại |

## Mâu thuẫn

| Mâu thuẫn | Bên nào đúng theo nguồn gốc |
|-----------|-----------------------------|
| EN: private app là lối đi vs docs: không duyệt private app | Docs. EN trích nửa đoạn |
| EN: Test Channel không cần store approval vs console chỉ có sau QA | Docs ow-native. Test Channel là công cụ sau phát hành |
| ow-electron dev mode liệt kê Console creds cho dev cục bộ vs console chỉ sau QA | Chưa giải được; có thể ow-electron cấp console sớm hơn, không trang nào nói |
| Roadmap "ads bắt buộc" vs Terms "may integrate" | Chưa giải được; cổng thực tế là QA, nên coi là bắt buộc |
| TFT GEP cấm augment data vs sản phẩm là augment advisor | Rủi ro proposal bị từ chối ngay vòng đầu (xem sub-topic policy) |

## Chưa biết + thí nghiệm rẻ

| Chưa biết | Thí nghiệm |
|-----------|-----------|
| Thời gian duyệt proposal; proposal augment advisor có được nhận không | Gửi form ngay hôm nay (miễn phí), ghi ngày; hỏi 3 câu trên Discord dev: private/academic, tester có cần whitelist, console trước QA cho ow-electron |
| Overlay không inject có đủ dùng không | Spike 1 ngày: `scripts/demo_overlay.py` (hoặc Electron trong suốt + `setIgnoreMouseEvents`) trên TFT borderless, Vanguard bật, SAU khi client standalone ra (~2026-10-09) |
| Exclusive fullscreen | Cùng spike: thử cả 3 chế độ hiển thị, ghi lại chế độ nào overlay biến mất |
| Overwolf còn nhận diện TFT standalone không | Sau 10-09: cài Overwolf + một app TFT có sẵn, xem overlay có lên không |

Khuyến nghị: mặc định giữ overlay không inject (Python hoặc Electron thuần, yêu cầu borderless); coi Overwolf là việc phụ chỉ làm nếu proposal được duyệt trong 2 tuần.

## Related

- [en-platform.md](en-platform.md), [zh-platform.md](zh-platform.md), [ru-platform.md](ru-platform.md)
- [en-policy.md](en-policy.md) - mâu thuẫn augment data / Riot TOS
- [../vanguard-risk.md](../vanguard-risk.md), [../vanguard/detection-surface.md](../vanguard/detection-surface.md)
- [../../SPEC.md](../../SPEC.md) mục 9, quyết định #5
