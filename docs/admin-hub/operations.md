# Operations

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Admin hub là bàn điều khiển cho **một người vận hành**: mọi việc vận hành đều đưa vào hub, nhưng việc **ghi dữ liệu** luôn bị khoá chặt (chốt 2026-12-03). Việc đầu tiên đưa vào là cập nhật dữ liệu theo patch (UC-07), ở tab **Cập nhật dữ liệu**.

## Phần chỉ đọc (dùng tự do, kể cả khi khoá)

| Việc | Cách làm | Ghi file? |
|---|---|---|
| Độ tươi từng bảng | `check_all` của `src/knowledge/data_freshness.py`, so với `data/patch_state.json` | Không |
| Dò patch + kế hoạch | `refresh_data.py --preview`: hỏi MetaTFT/TFT Academy/lolchess, lập kế hoạch so với **patch vừa dò** | Không (khác `--dry-run`, vẫn ghi `patch_state.json`) |
| Áp bản duyệt: chạy thử | `apply_manual_review.py` không `--write` | Không |
| Cảnh báo ở Tổng quan | Bảng `stale`/`missing`/`unreadable` thành cảnh báo dẫn sang tab Cập nhật | Không |

## Job ghi: 4 lớp khoá, kiểm ở server

Job ghi hiện có: `refresh_run` (`refresh_data.py`) và `apply_review_write` (`apply_manual_review.py --write`). Giao diện chỉ phản ánh lại; gọi thẳng API cũng gặp đủ 4 lớp.

| # | Lớp | Bị từ chối khi | Mã |
|---|---|---|---|
| 1 | Đóng băng `config/data_freeze.yaml` | `frozen` không phải `false`, thiếu file, file hỏng | 423 |
| 2 | Git sạch | `data/` hoặc `config/data_sources.yaml` có file sửa chưa commit, hoặc không hỏi được git | 409 |
| 3 | Kế hoạch trước | Không có mã kế hoạch cùng họ từ lần chạy thử thành công; mã quá 10 phút; mã đã dùng; có kế hoạch mới hơn | 403 |
| 4 | Gõ xác nhận | Chữ gõ khác cụm từ server đưa ra: patch đích (vd `19.1`) hoặc `ghi <số lõi>` | 403 |

Qua đủ 4 lớp thì hub **sao lưu** `data/*.json`, `data/cdragon_cache/*.json` (git không giữ), `config/data_sources.yaml` vào `.cache/admin_hub/backup-<thời gian>/` (giữ 5 bản), rồi mới chạy.

Lần chạy thử không cấp mã khi: script lỗi, kế hoạch không có bước `run`, hoặc không có lõi nào cần áp.

## Khoá đóng băng

```yaml
# config/data_freeze.yaml
frozen: true
patch: "18.6"
since: 2026-12-02
reason: "Patch 18.6 là bản cuối của đồ án; ..."
```

- Hub **không có API nào** sửa file này.
- **Mở khoá** chỉ có hiệu lực sau khi khởi động lại hub (hub đọc trạng thái khoá lúc khởi động). Sửa file khi hub đang chạy thì hub vẫn khoá và báo "khởi động lại để có hiệu lực".
- **Khoá lại** có hiệu lực ngay, không cần khởi động lại.

## Lưu ở các trang duyệt (từ 2026-12-17)

- Khi đóng băng, 5 trang ghi **dữ liệu tri thức** (đặc trưng lõi, nhãn hướng, đồ core, số lượng đồ, kind câu) từ chối lưu (423), header hiện huy hiệu "Đã khoá ghi" và nút Lưu tắt.
- Nhãn playtest vẫn lưu được để gắn nhãn; **nhãn held-out bị khoá** khi đã có `data/eval/heldout_scored.json` (do `scripts/eval_plan_advice.py --heldout --freeze-ok` ghi sau lần chấm). Cùng file này mở khoá phần khớp/lệch của replay cho video held-out.
- Nút "Chạy" ở tab Đánh giá ghi vào `data/eval/runs/hub/`, không lẫn với bản ghi chốt.
- Trường không áp được vào engine thì chỉ xem (vd `board_condition`, `trait_affinity`), hoặc server từ chối khi lưu.

## Quy trình cập nhật thật (khi có lý do)

1. Commit hết thay đổi trong `data/`.
2. Sửa `frozen: false`, khởi động lại hub.
3. Tab Cập nhật dữ liệu → **Dò patch**, đọc kế hoạch (bước `làm tay` không tự chạy: `augment_features` cần LLM + duyệt, `item_stats` cần mã patch tactics.tools).
4. **Cập nhật lên X…**, gõ `X`.
5. Kiểm kết quả, chạy lại test; hỏng thì `git checkout -- data config/data_sources.yaml` (hoặc chép từ bản sao lưu cho `cdragon_cache`).
6. Đặt lại `frozen: true`.

## Trạng thái 2026-12-03

Dò được patch **19.1** (MetaTFT; TFT Academy còn 18.7b). Kế hoạch: 10 bước chạy, 2 bước làm tay, tức là thay gần hết dữ liệu 18.6. Vì vậy khoá đang bật. Ngay cả so với 18.6, `item_stats` và `lolchess_guide` vẫn cũ; cảnh báo ở tab Tổng quan.

## Related

- [overview.md](overview.md): kiến trúc hub
- [design.md](design.md): giao diện
- [phases.md](phases.md): P7 là phần này
- [local_docs/next-steps.md](../../local_docs/next-steps.md)
