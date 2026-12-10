# Service

Pha W1 của [Replay Web](overview.md). Tách phần "phân tích cả ván" của replay PyQt ra lớp Python
thuần, trả JSON. Không viết lại pipeline: dùng lại `build_session`, `scan.find_screens`,
`LiveSession`, `viewmodel`, `review`, `detail`, `ChoiceSource`.

## Việc

| Việc | File | Kiểm bằng |
|---|---|---|
| Dời `build_session` khỏi `window.py` sang chỗ không Qt (`src/replay/session_factory.py`); `window.py` import lại | `src/replay/` | `test_replay_window.py` vẫn xanh |
| `ReplayService`: một luồng làm việc + `queue`, tuần tự mọi lệnh (`LiveSession` không an toàn đa luồng) | `src/replay_web/service.py` | test lệnh nối tiếp, huỷ giữa chừng |
| Quét: `find_screens(progress, cancelled)` → danh sách màn | như trên | test có video mẫu ngắn |
| Phân tích cả ván: lặp như `worker._run_batch` (seek `open_s − 10`, `warm_up`, chạy tới `close_s + 8`, lấy mẫu theo `analysis_fps`) bằng `cv2` trong luồng làm việc | như trên | so với `_run_batch` cùng video |
| Dòng sự kiện mỗi màn: mỗi `AdviceReady` mới → một mốc `{t, view}`; `Idle` có `state` → cập nhật lõi đã có | như trên | ≥ 1 mốc / màn trên `minh_11` |
| `serialize.py`: event → JSON (xem dưới) | `src/replay_web/serialize.py` | test khoá khoá JSON |
| Cache đĩa (Q1): `.cache/replay_web/<stem>-<sha1 12>.json`, kèm phiên bản schema + patch | `service.py` | mở lại không quét lại |
| Đọc lại 1 màn (F3): xoá mốc của màn đó, phân tích lại chỉ màn đó | `service.py` | test |

## JSON một mốc

```python
{
  "t": 666.5,                       # giây trong video
  "stage": "3-2",
  "hud": {...},                     # asdict(StripVM) + "line", "hud_warnings"; số cũ → null
  "verdict": {...},                 # asdict(VerdictVM) + "headline", "delta_text", band → {key,label,mark}
  "slots": [{...}, {...}, {...}],   # SlotVM theo thứ tự ô 1-2-3 (không theo hạng), + "score_text"
  "plans": [{...}],                 # PlanLineVM (theo hướng đi)
  "chips": [{...}],                 # compact_chips → chip trên video
  "choice": {...} | None,           # ChoiceVM (bạn chọn vs gợi ý, dải) từ build_choice
  "detail": {"fast9": {...}, ...},  # build_detail cho từng hướng (W4, Q4)
  "held": ["DA_BirthdayReunion"],   # lõi đã có
  "unread": [{"slot": 2, "raw": "..."}]   # ô chưa đọc được: giữ chữ OCR thô
}
```

Toàn ván: `{video, size, fps, duration, patch, plan_route, screens: [{stage, open_s, close_s,
picked, band, events: [mốc...]}], summary}`. `summary` lấy từ `GameReviewVM.summary`.

Quy tắc giữ nguyên từ PyQt: giao diện không tự đọc thẻ / HUD, mọi số đến từ `AdviceReady`;
`Band` không hard-code ngưỡng (đọc `config/ui_bands.yaml`).

## Rủi ro

| Rủi ro | Xử lý |
|---|---|
| Phân tích cả ván lâu (video 25 phút) | Trả màn nào xong màn đó; giao diện hiện "Đang phân tích i/n" |
| Video có codec trình duyệt không phát | Kiểm lúc mở (`cv2` đọc fourcc); không phải H.264 thì báo rõ, gợi ý lệnh `ffmpeg` |
| JSON lệch với VM PyQt | Test so trường với VM gốc trên cùng event |

## Related

- [overview.md](overview.md) · [server.md](server.md) · [Replay (PyQt)](../ui-overhaul/replay.md)
