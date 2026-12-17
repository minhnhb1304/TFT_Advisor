# Admin Hub

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

Trang quản trị cục bộ cho actor **Người quản trị tri thức** (UC-04…UC-09, Hình 2.1). Kế hoạch lập 2026-11-20; **làm xong 2026-12-03** trên nhánh `feat/admin-hub`.

```
.venv\Scripts\python scripts\admin_hub.py        # mở http://127.0.0.1:8770
```

## Mục tiêu

- Gom các công cụ đang rời rạc (4 trang duyệt, khoảng 40 script dòng lệnh) vào **một trang** `http://127.0.0.1:8770/`.
- Demo được UC-05, UC-06, UC-09 trước hội đồng mà không cần gõ lệnh; có ảnh chụp cho chương 3.
- Làm lộ trạng thái dữ liệu (phiên bản, nguồn nhãn, cảnh báo) ở một chỗ.

**Không làm:** CSDL, đăng nhập/phân quyền, viết lại 4 trang duyệt. (Ban đầu cũng không làm nút crawl/fetch; 2026-12-03 đổi: hub là bàn điều khiển của người vận hành nên có cập nhật theo patch, nhưng khoá chặt, xem [operations.md](operations.md).)

## Hiện trạng (khảo sát 2026-11-20)

| Trang | Cổng | Ghi vào |
|---|---|---|
| `review_playtest_labels.py <labels>` | 8765 | file nhãn video |
| `review_augment_features.py` | 8766 | `data/eval/augment_feature_review.json` (ghi nguyên tử) |
| `review_core_items.py` | 8767 | `core_items.overrides.json` rồi sinh lại `core_items.json` |
| `review_item_labels.py serve` | **8766** (trùng) | `data/eval/items/unit_items.json` |

Cả 4 trang dùng `ThreadingHTTPServer` của thư viện chuẩn, cùng khuôn: `GET /`, `GET /api/state`, `POST /api/save`. Repo không có Flask/FastAPI, nên hub cũng dùng thư viện chuẩn.

## Thiết kế

**Một server, 4 trang duyệt gộp vào làm tính năng** (D1, chốt 2026-11-20).

```
admin_hub.py (8770) ──┬─ /api/overview            đọc meta các file data/, split.json, nguồn nhãn
                      ├─ /api/features            bảng đặc trưng (chỉ đọc)
                      ├─ /api/jobs                chạy script trong danh sách trắng, 1 job/lần, timeout
                      ├─ /review/playtest/<stem>/ ┐
                      ├─ /review/features/        │ 4 trang duyệt cũ, mỗi trang một "feature":
                      ├─ /review/core-items/      │ GET / · GET api/state · POST api/save · GET file/…
                      └─ /review/item-labels/     ┘
admin_hub.html ── 4 tab: Tổng quan · Duyệt & gắn nhãn · Bảng đặc trưng · Đánh giá
```

- Mỗi trang là một lớp con `Feature` (`state()`, `save(payload)`, `get`/`post` cho route riêng, `summary()` cho thẻ ở hub). Server dùng chung ở `src/admin_hub/server.py`. **Đổi so với kế hoạch:** lớp `Feature` của từng trang nằm ngay trong `scripts/review_*.py` chứ không chuyển sang `src/admin_hub/features/`, vì chúng import `build_core_items`, `review_item_labels`… từ `scripts/`; `src` không phụ thuộc ngược vào `scripts`. Script cũ vẫn **chạy riêng như cũ** (`serve_feature`).
- Trong 4 file HTML, đổi đường dẫn tuyệt đối (`/api/state`, `/api/save`, `/api/snapshot`, `/file/…`) sang **tương đối** (`api/state`…), để trang chạy được cả ở gốc `/` lẫn dưới tiền tố `/review/<tên>/`.
- Bỏ được 4 bản sao của đoạn khởi tạo server (`_send`, `_json`, `log_message`, vòng `serve_forever`). Mỗi feature có khoá ghi riêng, vì giờ 4 trang chạy chung một tiến trình.
- Ngoài phạm vi gộp: các lệnh `build`/`templates` của `review_item_labels.py` vẫn chạy bằng dòng lệnh như cũ.

| Tab | Use case | Nội dung |
|---|---|---|
| Tổng quan | UC-07, UC-08 | Phiên bản 18.6, `generated_at`/`fetched_at` từng file; số dòng theo nguồn nhãn (luật / LLM / duyệt tay); số video dev/held-out; **cảnh báo** (44 bản sửa `item_grants` chờ extractor v2, dòng chưa duyệt). Lệnh cập nhật chỉ **hiện để copy**, không chạy |
| Duyệt & gắn nhãn | UC-05, UC-06 | 4 trang duyệt (+ trang **Nhãn hướng**, 2026-12-04) ngay trong hub (chọn file nhãn video từ danh sách); nút **Áp bản duyệt**: chạy thử trước, xem báo cáo, xác nhận rồi mới `--write` |
| Bảng đặc trưng | UC-06 | Tìm theo tên; lọc theo loại, nguồn nhãn, vòng xuất hiện, `econ_type`; xem chi tiết một lõi |
| Cập nhật dữ liệu | UC-07 | Độ tươi từng bảng, dò patch + kế hoạch (chỉ đọc), chạy cập nhật qua 4 lớp khoá: [operations.md](operations.md) |
| Đánh giá | UC-09 | Nút chạy `eval_plan_advice` (0,6 s), `eval_item_reading` (3,5 s), `run_evaluation` (9 s); hiện kết quả lần chạy gần nhất |

## Quyết định (chốt 2026-11-20)

| # | Câu hỏi | Chốt |
|---|---|---|
| D1 | Bật 4 trang con bằng subprocess, hay gộp vào một server? | **Gộp**: 4 trang thành 4 feature của hub |
| D2 | Có nút **ghi** "Áp bản duyệt" (`--write`) không? | Có, kèm bước xác nhận; script đã tự chặn khi vi phạm bất biến |
| D3 | Log các lần chạy đánh giá lưu ở đâu? | `.cache/admin_hub/` (thêm vào `.gitignore`), không lẫn vào `data/` |

## An toàn

- Chỉ bind `127.0.0.1`.
- Job lấy từ **danh sách trắng cố định**, không nhận tham số tự do từ trình duyệt.
- Đường dẫn file kiểm tra nằm trong repo, giống `GET /file/` của các trang hiện có.
- Ghi file theo kiểu nguyên tử (`.tmp` rồi `replace`) cho cả 4 feature. Hiện chỉ trang đặc trưng làm vậy.

## Related

- [phases.md](phases.md): các bước, test, tiêu chí xong
- [design.md](design.md): giao diện (theo skill `ui-ux-pro-max`)
- [operations.md](operations.md): tab Cập nhật dữ liệu, 4 lớp khoá ghi
- [local_docs/next-steps.md](../../local_docs/next-steps.md): dòng 6 (`item_grants`)
