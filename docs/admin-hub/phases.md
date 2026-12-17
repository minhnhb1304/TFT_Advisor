# Admin Hub Phases

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Tổng khoảng 3,5 ngày, dự kiến 22–26/11/2026, trên nhánh `feat/admin-hub`. **Trạng thái 2026-12-03: P1–P7 xong** (1309 test xanh); còn bạn kiểm tay lưu/hoàn tác ở từng trang duyệt. Mỗi phase một commit, `pytest` xanh trước khi sang phase sau. Giao diện theo [design.md](design.md).

## P1 · Lõi server dùng chung + feature đầu tiên (0,75 ngày)

| Việc | File |
|---|---|
| Server dùng chung: bảng route theo tiền tố, `send`/`json`, phục vụ `file/<relpath>` có chặn thoát khỏi repo, `atomic_write_json`, mở trình duyệt, vòng `serve_forever` | `src/admin_hub/server.py` (mới) |
| Giao diện feature: `name`, `html_path`, `state()`, `save(payload)`, `extra_routes` | `src/admin_hub/feature.py` (mới) |
| Chuyển **review_core_items** (trang đơn giản nhất) sang feature; script cũ thành vỏ mỏng, giữ nguyên cổng 8767 và tham số | `src/admin_hub/features/core_items.py`, `scripts/review_core_items.py` |
| HTML đổi `/api/…`, `/file/…` sang đường dẫn tương đối; khối `:root` trỏ biến cũ sang token chung | `scripts/review_core_items.html` |
| Token màu, khoảng cách, focus, reduced-motion dùng chung | `scripts/admin_hub/tokens.css` (mới) |

**Test** `tests/test_admin_hub_server.py`: định tuyến theo tiền tố; `file/../..` bị chặn; ghi nguyên tử không để lại `.tmp`. Test có sẵn `tests/test_core_items.py` vẫn xanh.

## P2 · Chuyển 3 trang còn lại (0,75 ngày)

| Trang | Lưu ý |
|---|---|
| `review_augment_features` | Giữ khoá ghi và ghi nguyên tử sẵn có; `migrate_review` vẫn import được, vì `apply_manual_review.py` dùng nó |
| `review_item_labels serve` | Chỉ gộp phần `serve`; `build`/`templates` giữ nguyên; cổng mặc định khi chạy riêng đổi 8766 → **8768** để hết trùng |
| `review_playtest_labels` | File nhãn chọn theo URL `/review/playtest/<stem>/`, chỉ nhận file trong `data/eval/playtest/`; giữ route `api/snapshot` |

Ghi file của 3 trang này chuyển sang `atomic_write_json`. Khối `:root` của cả 3 trỏ sang `tokens.css` như P1.

**Test:** `tests/test_review_augment_features.py`, `tests/test_playtest_eval.py` vẫn xanh; thêm test `stem` có `..` hoặc file ngoài thư mục bị từ chối. **Kiểm tay:** chạy riêng từng script cũ, lưu 1 thay đổi rồi hoàn tác, `git diff data/` sạch.

## P3 · Hub + tab Tổng quan (0,5 ngày)

- `scripts/admin_hub.py` (cổng 8770) gắn cả 4 feature và các API của hub. `scripts/admin_hub.html` có 4 tab.
- Hàm thuần `build_overview(root)`:
  - `meta`/`_meta` của từng `data/*.json` (`generated_at` hoặc `fetched_at`, `patch`, `source`), `patch_state.json`;
  - đếm `split.json` theo `role`, đếm file nhãn video;
  - đếm `extraction_method` theo nguồn, verdict của file duyệt;
  - cảnh báo: số bản sửa trường định danh chưa áp (lấy từ phần đếm của `apply_manual_review.py`), dòng chưa duyệt.
- Lệnh cập nhật dữ liệu chỉ hiện ra để copy.

**Test** `tests/test_admin_hub.py`: `build_overview` trên thư mục tạm (file có `meta`, `_meta`, không có meta) trả đúng các trường.

## P4 · Bảng đặc trưng chỉ đọc (0,5 ngày)

- `GET /api/features`: tên, `api_name`, `categories`, `econ_type`, `econ_value`, `tempo`, `carry_type`, `offer_rounds`, nguồn nhãn rút gọn, verdict. Lọc và tìm trên trình duyệt; bấm một dòng thì hiện mô tả tiếng Anh (`cdragon_cache/en_us.json`).

**Test:** `manual-audit:tempo (from llm:…)` rút gọn thành `duyệt tay · tempo`.

## P5 · Job: đánh giá + áp bản duyệt (0,5 ngày)

| Job | Lệnh | Timeout |
|---|---|---|
| `plan_advice` | `eval_plan_advice.py` + tập dev từ `split.json` | 60 s |
| `item_reading` | `eval_item_reading.py` | 60 s |
| `offline_eval` | `run_evaluation.py` (không `--with-augment`, không `--export-experts`) | 120 s |
| `apply_review_dry` / `apply_review_write` | `apply_manual_review.py` / thêm `--write`, chỉ chạy khi có `confirm: true` | 60 s |

Mỗi lần chỉ chạy một job (`threading.Lock`), qua `subprocess.run` với Python của `.venv`. Stdout ghi vào `.cache/admin_hub/<job>-<thời gian>.txt`.

**Test:** job lạ bị từ chối; `apply_review_write` thiếu `confirm` bị từ chối; dòng lệnh của từng job dựng đúng.

## P6 · Hoàn thiện + tài liệu (0,5 ngày)

- `.gitignore` thêm `.cache/`. Ghi lệnh mở hub vào `next-steps.md`.
- Chụp 2–3 ảnh (Tổng quan, Bảng đặc trưng, Đánh giá) vào `local_docs/bao-cao/hinh/chuong-3/`.
- Kiểm tay toàn luồng: mở hub → dùng cả 4 trang duyệt → chạy 3 job → áp bản duyệt ở chế độ chạy thử → `git diff data/` sạch.

## P7 · Cập nhật dữ liệu theo patch + khoá ghi (2026-12-03, sau khi xong P1–P6)

Hub là bàn điều khiển của người vận hành: thêm tab **Cập nhật dữ liệu** (UC-07) và khoá mọi job ghi. Chi tiết: [operations.md](operations.md).

| Việc | File |
|---|---|
| `refresh_data.py --preview`: dò patch + kế hoạch, không ghi `patch_state.json`; kế hoạch so với patch vừa dò | `scripts/refresh_data.py`, `src/knowledge/data_freshness.py` |
| Khoá đóng băng, git sạch, mã kế hoạch, sao lưu | `src/admin_hub/guard.py`, `config/data_freeze.yaml` |
| Job chạy nền + trang hỏi tiến độ; job ghi qua 4 lớp | `src/admin_hub/jobs.py` |
| Tab mới, nhãn khoá ở header, hộp thoại gõ xác nhận | `scripts/admin_hub/index.html` |

**Test** `tests/test_admin_hub_jobs.py`: khoá chặn mọi job ghi kể cả khi có kế hoạch hợp lệ; thiếu/hỏng file khoá = khoá; mở khoá cần khởi động lại, khoá lại có hiệu lực ngay; mã dùng một lần, quá hạn, sai họ; gõ sai; git bẩn/không hỏi được; chạy thử lỗi không cấp mã.

## Tiêu chí xong

- [x] `.venv\Scripts\python scripts\admin_hub.py` mở đủ 4 tab, 4 trang duyệt chạy trong hub, console không lỗi.
- [x] 4 script cũ vẫn chạy riêng được; không còn hai trang trùng cổng.
- [x] Demo được UC-05, UC-06, UC-09 chỉ bằng chuột.
- [x] Không file `data/` nào bị đổi nếu người dùng không bấm lưu hoặc "Áp bản duyệt (ghi)".
- [x] `pytest` xanh; test mới không bật server thật.
- [x] Qua mục "Kiểm trước khi giao" trong [design.md](design.md).

## Related

- [overview.md](overview.md)
- [design.md](design.md): giao diện, token, bố cục từng tab
