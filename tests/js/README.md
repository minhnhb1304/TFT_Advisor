# tests/js

Test trình duyệt cho admin hub và các trang duyệt (puppeteer + `node:test`).

```bash
cd tests/js
npm install && npm test
```

- Cần Node 18+ và venv Python của repo (`.venv`); đặt `HUB_PYTHON` nếu Python nằm chỗ khác.
- `serve_hub.py` chạy hub thật trên cổng trống, đọc/ghi **bản sao** file nhãn trong thư mục tạm
  (không bao giờ ghi `data/`), khoá đóng băng luôn bật, job ghi bị tắt. Lỗi tải / Lưu bị từ chối
  được giả bằng chặn request trong puppeteer.
- `tests/test_hub_js.py` chạy bộ này trong pytest; bỏ qua khi máy không có `node` hoặc chưa `npm install`.

Phủ: ô gợi ý dùng chung (gõ không dấu, chuột, Enter, chuyển ô nhanh, tên có dấu phẩy, ARIA),
nháp khi Lưu bị từ chối, `beforeunload` khi còn sửa, trang duyệt gộp, huy hiệu khoá ghi,
khung lỗi khi `api/state` hỏng, tìm lõi theo tên Việt không dấu.

## Related
- [admin hub](../../docs/admin-hub/overview.md)
