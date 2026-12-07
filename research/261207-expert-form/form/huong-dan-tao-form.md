# Hướng dẫn tạo Google Form một lần bấm

Form có 15 màn (M01..M15). Không cần biết lập trình; làm lần lượt 7 bước.

## Các bước

1. Mở https://drive.google.com, tạo một thư mục mới (ví dụ `form-chuyen-gia`).
2. Kéo thả **toàn bộ** file trong `research/261207-expert-form/form/upload/` (`M01.jpg` .. `M15.jpg`) vào thư mục đó.
3. Mở thư mục trên Drive, nhìn thanh địa chỉ: `https://drive.google.com/drive/folders/XXXXXXXX`. Phần `XXXXXXXX` là **ID thư mục**, copy lại.
4. Mở https://script.google.com, bấm **Dự án mới** (New project).
5. Xoá hết code mẫu, dán toàn bộ nội dung file `tao-form.gs`. Ở dòng đầu thay `DIEN_ID_THU_MUC_DRIVE_VAO_DAY` bằng ID vừa copy (giữ dấu nháy kép). Bấm Lưu (Ctrl+S).
6. Chọn hàm `taoForm` ở thanh trên, bấm **Chạy** (Run). Lần đầu Google hỏi quyền (Drive + Forms): bấm Xem lại quyền, chọn tài khoản, Nâng cao, Đi tới dự án (không an toàn), Cho phép. Đây là script của chính mình nên an toàn.
7. Khi chạy xong, mở **Nhật ký thực thi** (Execution log) ở dưới: có hai dòng, `Link chinh sua` (để sửa form) và `Link gui cho chuyen gia` (gửi cho chuyên gia).

Nếu báo `Thieu anh trong thu muc Drive: ...` thì tải thiếu file ảnh; tải đủ rồi chạy lại (chưa tạo form nào).

## Sau khi tạo: kiểm tra cài đặt

| Việc | Cách làm |
|---|---|
| Xem thử | Mở link chỉnh sửa, bấm biểu tượng con mắt (Xem trước); kiểm tra ảnh, mô tả, các câu mỗi màn (a, c nếu màn có đổi lõi, d) |
| Lưu câu trả lời vào Sheets | Tab **Câu trả lời** (Responses), **Liên kết với Google Trang tính** (Link to Sheets) |
| Lấy CSV để chấm | Trong Sheets: Tệp, Tải xuống, CSV; đưa vào `scripts/score_expert_form.py` |
| Email | Script đã tắt thu thập email; không cần đổi |
| Giới hạn 1 câu trả lời | Bật chỉ khi người trả lời có tài khoản Google (Cài đặt) |

## Màn "chờ duyệt"

Hiện không có màn chờ duyệt.

Muốn bỏ màn chờ duyệt, hoặc nhãn đã đổi sau khi xem lại:

1. Sửa nhãn rồi chạy lại `python scripts/export_expert_form.py`, sau đó `python scripts/build_google_form.py`.
2. Tải lại `upload/*.jpg` lên Drive (ghi đè), dán lại `tao-form.gs`, chạy `taoForm`.
3. **Xoá form cũ** (Drive, chuột phải, Xoá) để không gửi nhầm bản cũ. Mỗi lần chạy `taoForm` tạo một form mới, không sửa form cũ.

## Giới hạn

- Script tạo form mới mỗi lần chạy; không cập nhật form đã có.
- Mỗi ảnh < 2 MB (script đã nén JPEG, rộng tối đa 1200 px).
- Mỗi trang một ván (các màn 2-1 → 3-2 → 4-2 liền nhau); thứ tự các ván đã trộn sẵn (seed 261207), đừng sắp xếp lại.
- Bản xem trước local: mở `xem-truoc.html` bằng double-click (chỉ để xem, không gửi được).

## Related

- [form-paste.md](form-paste.md) · [../form-va-loi-moi.md](../form-va-loi-moi.md)
