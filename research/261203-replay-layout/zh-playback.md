# zh-playback: bố cục playback controls + timeline (nguồn tiếng Trung)

Agent: researcher (ZH) | 4 iterations | scope: cụm playback + timeline

## 0. Đánh giá thẳng
- Nguồn ZH công khai KHÔNG có spec px cho control bar của Bilibili/PotPlayer/腾讯/爱奇艺/LOL replay. Các trang chính thức fetch được đều rỗng chi tiết.
- Không tìm được guidance của Ant Design / TDesign / Arco cho media player (không có component này).
- Số px bên dưới = chuẩn chung (Google/Material, convention) hoặc suy luận, KHÔNG phải số đo từ Bilibili. Đã đánh dấu [suy luận].
- Confidence thấp-vừa. Nên đối chiếu với EN agent.

## 1. Findings có nguồn

| # | Finding | Nguồn |
|---|---------|-------|
| 1 | Bilibili: "高能进度条" (energy curve trên progress), 分P/章节 chọn nhanh; trang giới thiệu không nêu layout/px/phím | [关于bilibili新版播放页的使用说明书](https://www.bilibili.com/blackboard/activity-webplayer_.html) |
| 2 | Bilibili hotkey (extension bên thứ 3 nêu): `,` / `.` = lùi/tiến 1 frame khi pause; `+`/`-` đổi speed ±0.25 (0.25x–5x); `0` reset 1x. Đây là hotkey, không phải nút | [Extension for Bilibili Player](https://chrome.google.com/webstore/detail/extension-for-bilibili-pl/ffoljpljalicgkljioegejmigkkkincm?hl=en) |
| 3 | Aliplayer marker (进度条标记): data = `{offset(giây), text, isCustomized}`; hover marker -> tooltip text (events `markerDotOver/Out`); API tách chế độ edit marker. Mẫu tooltip custom 210x80px. Không nêu size dot | [阿里云 Aliplayer 进度条标记](https://developer.aliyun.com/article/686043) |
| 4 | xgplayer (ByteDance) progressDot: `{time, text?, duration?, color?, style?}`; hover = time preview + thumbnail + text của key point; `duration` cho phép dot thành đoạn (range) | [progresspreview](https://h5player.bytedance.com/en/plugins/internalplugins/progresspreview.html) |
| 5 | xgplayer progress: `fragments` chia thanh theo % (segment), `isDragingSeek` mặc định true trên PC (seek live khi kéo), `isPauseMoving`, `isCloseClickSeek`, ngưỡng drag miniMoveStep=5 / miniStartStep=2 | [progress](https://h5player.bytedance.com/en/plugins/internalplugins/progress.html) |
| 6 | xgplayer: plugin gắn vào vùng `CONTROLS_LEFT` / `CONTROLS_RIGHT` -> convention: trái = play/time, phải = speed/volume/fullscreen; progress là hàng riêng phía trên | [xgplayer search result / config](https://h5player.bytedance.com/en/config) |
| 7 | Sports analysis (CoachView): bookmark (annotation) để nhảy nhanh tới khoảnh khắc; speed preset 1/10, 1/4, 1/2, 3/4, 1x, 1.5x, 2x; frame-by-frame là tính năng lõi | [CoachView App Store CN](https://apps.apple.com/cn/app/coachview-%E6%85%A2%E5%8A%A8%E4%BD%9C%E8%A7%86%E9%A2%91%E6%92%AD%E6%94%BE%E5%99%A8/id1662383024) |
| 8 | Hudl Replay: marker hiện trong group/row riêng ("Coach Review") — tức event theo loại tách hàng; không có chi tiết nav | [Hudl blog CN](https://www.hudl.com/blog/新的教练标记功能增强了-hudl-replay) |
| 9 | Short-video progress bar (人人都是产品经理): thanh rest = trắng độ mờ thấp; kéo thì hiện cả current + total time; dùng font monospace để số không nhảy độ rộng; mở rộng hit zone để khỏi chạm nhầm control kề bên; thumbnail preview khi video >30s | [woshipm 5157664](https://www.woshipm.com/pd/5157664.html) |
| 10 | Thứ tự control chuẩn Google (media nói chung): [queue] [prev] [play/pause] [next] [optional ở cực phải]; tối đa 5 control/hàng; nhóm prev-play-next liền nhau | [Android Auto customize playback](https://developer.android.com/design/ui/cars/guides/app-types/customize-playback-controls?hl=zh-cn), [Google control bar](https://developers.google.com/cars/design/automotive-os/components/control-bar?hl=zh-cn) |
| 11 | Replay game: marker trên timeline cho kill/death/skill; cần filter ẩn/hiện loại marker; khi nhiều event sát nhau -> cho nhiều điểm chọn (cluster/expand). Thanh nền hiển thị cường độ hoạt động, chấm = tag, click bất kỳ chỗ = seek | [Deadlock forum thread](https://forums.playdeadlock.com/threads/replay-system-has-been-great-but-can-we-get-an-update-when-the-actual-timeline-events-will-be-fixed-accurate.40795), [iSpy timeline](https://www.ispyconnect.com/zh-cn/docs/agent/timeline) |
| 12 | Sạch ý tưởng: web player tự-ẩn control sau ~3s (không áp dụng desktop review tool — luôn hiện) | [Aliyun/Juejin custom H5 player](https://juejin.cn/post/6844903976312242183) |

## 2. Pattern đồng thuận (ZH + chung)
1. Hai hàng: timeline full-width ở TRÊN, hàng nút ở DƯỚI (xgplayer, Bilibili, YouTube-like). Inline 1 hàng chỉ hợp player nhỏ/nhạc (Tencent music sample: slider riêng phía trên, nút 20px).
2. Hàng nút chia 3 vùng: TRÁI = transport (prev, play, next) + time; GIỮA = (tùy) skip; PHẢI = speed, tuỳ chọn khác.
3. Time `cur / total` cạnh nút play (trái), dùng tabular/monospace.
4. Marker: dot nằm trên/ngay trên thanh, hover = tooltip (time + text), click = seek. Data tối thiểu `{time, text, color}`.
5. Frame-step & prev/next-event nên là hotkey, nút phụ nhỏ hoặc ẩn; speed = combo/menu bên phải.
6. Nhiều event gần nhau -> cluster hoặc zoom; cần filter loại event.

## 3. Số px đề xuất [suy luận, không phải từ nguồn Trung]
| Phần tử | Giá trị |
|---------|---------|
| Chiều cao hàng nút | 36–40 px |
| Nút icon-only | 32x32 px (icon 18–20 px; Tencent sample dùng 20px) |
| Nút Play (primary) | 36–40 px, tròn/filled |
| Track timeline rest | 4–6 px; hover/drag 8–10 px |
| Hit area timeline (vùng click) | cao >= 20–24 px dù track mảnh |
| Marker dot | đường kính 8–10 px, hover phóng 12–14 px, hit area >= 16 px |
| Playhead | thumb 12–14 px hoặc vạch dọc 2 px cao hơn track |
| Gap giữa nút | 4–8 px; giữa nhóm 16 px |
| Time font | tabular-nums, 12–13 px |

## 4. Layout khuyến nghị cho bar của ta
```
Hàng 1 (trên):  [========●====o==o======|==== timeline, full width ====]
Hàng 2 (dưới):  [|<ev] [-5s] [ PLAY ] [+5s] [ev>|]  11:04 / 24:25  ......  [1.0x v]
                 └─ nhóm transport (trái/giữa) ──┘   └ time ┘            └ phải ┘
```
- Timeline lên hàng riêng phía trên nút (thay vì inline giữa nút). Lý do: timeline đủ dài để dot không dồn cụm; mọi framework ZH (xgplayer) làm vậy.
- Nhóm transport liền nhau: prev-event | -5s | Play | +5s | next-event. Play là nút duy nhất primary/filled, nằm giữa nhóm.
- Prev/next event = nút icon cạnh -5s/+5s (đối xứng, Shift+N/N trùng hotkey), tooltip hiện phím. Đây là hành động chính của tool review nên đáng có nút (khác player thường).
- Time ngay sau nhóm transport; tabular-nums.
- Speed combo ở cực phải, một mình.
- Marker: dot 8–10 px màu theo band, hover tooltip "mm:ss + loại/band", click seek; playhead là vạch dọc 2 px + progress fill. Nếu nhiều dot trùng gần nhau (<~6 px) -> gộp / chỉ dot gần chuột phóng to.
- Frame-step: chỉ hotkey (`,` `.` theo Bilibili), không cần nút — video đã quay sẵn, review theo screen không cần frame accuracy.
- Icon-only + tooltip cho -5s/+5s (có thể icon kèm chữ "5" như replay5), text chỉ cho time và speed.

## 5. Chưa giải quyết
- Không có số đo thật của Bilibili/PotPlayer (cần DevTools inspect CSS thực tế: `.bpx-player-progress`, height rest/hover).
- LOL/王者 replay UI, 5E/完美 demo, 剪映 timeline, 少数派/站酷/UI中国 bài phân tích: không tìm thấy bài đủ chi tiết trong 4 iteration.
- Chưa xác nhận hover-enlarge của marker ở player nào là chuẩn hoá.
- PotPlayer shortcut (frame step/bookmark) fetch thất bại (zhihu rỗng).

## Sources
- https://www.bilibili.com/blackboard/activity-webplayer_.html
- https://chrome.google.com/webstore/detail/extension-for-bilibili-pl/ffoljpljalicgkljioegejmigkkkincm?hl=en
- https://developer.aliyun.com/article/686043
- https://h5player.bytedance.com/en/plugins/internalplugins/progresspreview.html
- https://h5player.bytedance.com/en/plugins/internalplugins/progress.html
- https://h5player.bytedance.com/en/config
- https://apps.apple.com/cn/app/coachview-%E6%85%A2%E5%8A%A8%E4%BD%9C%E8%A7%86%E9%A2%91%E6%92%AD%E6%94%BE%E5%99%A8/id1662383024
- https://www.hudl.com/blog/新的教练标记功能增强了-hudl-replay
- https://www.woshipm.com/pd/5157664.html
- https://developer.android.com/design/ui/cars/guides/app-types/customize-playback-controls?hl=zh-cn
- https://developers.google.com/cars/design/automotive-os/components/control-bar?hl=zh-cn
- https://forums.playdeadlock.com/threads/replay-system-has-been-great-but-can-we-get-an-update-when-the-actual-timeline-events-will-be-fixed-accurate.40795
- https://www.ispyconnect.com/zh-cn/docs/agent/timeline
- https://juejin.cn/post/6844903976312242183
- https://developer.cloud.tencent.com/article/2573099
