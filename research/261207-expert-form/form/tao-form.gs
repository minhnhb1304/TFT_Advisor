// Tao form Google cho khao sat chuyen gia. Sinh tu scripts/build_google_form.py (dung sua tay).
// Cach dung: xem huong-dan-tao-form.md. Dien FOLDER_ID roi chay taoForm().

// ID thu muc Drive chua cac file Mxx.jpg (phan cuoi URL thu muc: drive.google.com/drive/folders/<ID>)
const FOLDER_ID = "DIEN_ID_THU_MUC_DRIVE_VAO_DAY";
const TITLE = "Khảo sát ý kiến chuyên gia: chọn lõi ĐTCL bản 18.6";
const INTRO = "Form này phục vụ đồ án tốt nghiệp của em về một công cụ gợi ý chọn lõi cho ĐTCL. Anh/chị sẽ xem 15 màn chọn lõi cắt từ 5 ván bản 18.6 và chọn lõi mình sẽ lấy ở mỗi màn, mất khoảng 20–30 phút.\n\nCông cụ sẽ được đánh giá bằng cách so với lựa chọn của những người chơi đỉnh cao như anh/chị, nên mỗi màn anh/chị chọn sẽ trở thành một mốc chuẩn cho đồ án. Em mong anh/chị chọn như khi đang thật sự ngồi trong ván đó.\n\nCâu trả lời chỉ dùng cho đồ án. Em cảm ơn anh/chị đã dành thời gian!";
const IMAGES = ["M01.jpg", "M02.jpg", "M03.jpg", "M04.jpg", "M05.jpg", "M06.jpg", "M07.jpg", "M08.jpg", "M09.jpg", "M10.jpg", "M11.jpg", "M12.jpg", "M13.jpg", "M14.jpg", "M15.jpg"];

function layAnh_(folder) {
  // Kiem tra du anh truoc khi tao form, tranh de lai form do dang
  const blobs = {};
  const thieu = [];
  IMAGES.forEach(function (ten) {
    const it = folder.getFilesByName(ten);
    if (it.hasNext()) { blobs[ten] = it.next().getBlob(); } else { thieu.push(ten); }
  });
  if (thieu.length) {
    throw new Error("Thieu anh trong thu muc Drive: " + thieu.join(", ") + ". Tai len du upload/*.jpg roi chay lai.");
  }
  return blobs;
}

function taoForm() {
  if (FOLDER_ID.indexOf("DIEN_ID") === 0) { throw new Error("Chua dien FOLDER_ID o dau file."); }
  const folder = DriveApp.getFolderById(FOLDER_ID);
  const blobs = layAnh_(folder);

  const form = FormApp.create(TITLE);
  form.setDescription(INTRO);
  form.setCollectEmail(false);
  form.setProgressBar(true);
  form.setConfirmationMessage("Em đã nhận được câu trả lời. Cảm ơn anh/chị rất nhiều!");

  // Thong tin nguoi tra loi
  form.addSectionHeaderItem().setTitle("Thông tin người trả lời");
  form.addTextItem().setTitle("Tên in-game").setRequired(true);
  form.addMultipleChoiceItem().setTitle("Rank cao nhất ở Set 18")
    .setChoiceValues(["Thách Đấu", "Đại Cao Thủ", "Cao Thủ"]).showOtherOption(true).setRequired(true);
  form.addMultipleChoiceItem().setTitle("Anh/chị có muốn được ghi công (credit) trong báo cáo đồ án không?").setHelpText("Nếu chọn Có, tên in-game và tên thật của anh/chị sẽ được ghi ở phần lời cảm ơn của báo cáo.")
    .setChoiceValues(["Có", "Không"]).setRequired(true);
  form.addTextItem().setTitle("Tên thật").setHelpText("Chỉ cần điền nếu chọn Có ở câu trên.").setRequired(false);

  form.addPageBreakItem().setTitle("Cách trả lời").setHelpText("- Mỗi trang là một ván, gồm các màn chọn lõi 2-1 → 3-2 → 4-2 theo đúng thứ tự: lựa chọn ở màn trước ảnh hưởng đến màn sau, như trong ván thật.\n- Ảnh là nguyên màn hình lúc chọn lõi. Ảnh trên (Ban đầu): 3 lõi được đưa ra lúc đầu. Ảnh dưới (Sau khi đổi): 3 lõi sau khi người chơi đổi lõi, thẻ mới có nhãn \"đã đổi\". Màn không đổi lõi chỉ có một ảnh.\n- Phần chữ dưới tên màn ghi những gì màn chọn lõi che mất: vàng, cấp/XP, chuỗi thắng/thua, lõi đã có. Tộc/hệ, máu, bàn cờ xem trên ảnh.\n- Ô 1 / 2 / 3 tính từ trái sang.\n- Mỗi màn có tối đa 3 câu: chọn 1 trong 3 lõi sau khi đổi; nếu màn có đổi lõi, anh/chị có muốn lấy lại một lõi đã bị đổi đi không; ghi chú (không bắt buộc) về góc nhìn, lý do của anh/chị: đây là phần em mong được đọc nhất.\n- Không có đáp án đúng, và anh/chị không cần đoán người chơi trong video đã chọn gì: hãy chọn theo đánh giá của chính mình.");

  // ==== Ván 1/5 ====
  form.addPageBreakItem().setTitle("Ván 1/5").setHelpText("3 màn chọn lõi của cùng một ván, theo thứ tự 2-1 → 3-2 → 4-2.");
  // ---- M01 · 2-1 ----
  form.addSectionHeaderItem().setTitle("M01 · 2-1").setHelpText("Vàng: 11 | Cấp: 3 (XP 0/6) | Chuỗi: không có\nLõi đã có: chưa có lõi nào");
  form.addImageItem().setImage(blobs["M01.jpg"]);
  form.addMultipleChoiceItem().setTitle("M01 · 2-1 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Đường Ra Trận", "Ô 2 — Củng Cố Tuyến Trước", "Ô 3 — U.R.F."]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M01 · 2-1 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Thệ Ước Bảo Hộ", "Có: Tà Thuật", "Có: Huấn Luyện Cận Vệ"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M01 · 2-1 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M02 · 3-2 ----
  form.addSectionHeaderItem().setTitle("M02 · 3-2").setHelpText("Vàng: 52 | Cấp: 5 (XP 14/20) | Chuỗi: thắng 1\nLõi đã có: Củng Cố Tuyến Trước");
  form.addImageItem().setImage(blobs["M02.jpg"]);
  form.addMultipleChoiceItem().setTitle("M02 · 3-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Vận Mệnh Vàng+", "Ô 2 — Trí Tuệ Siêu Công Nghệ", "Ô 3 — Lò Rèn Thần Thoại"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M02 · 3-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Hạ Đo Ván+", "Có: Giáp Tự Chế II"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M02 · 3-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M03 · 4-2 ----
  form.addSectionHeaderItem().setTitle("M03 · 4-2").setHelpText("Vàng: 59 | Cấp: 7 (XP 16/56) | Chuỗi: thắng 1\nLõi đã có: Củng Cố Tuyến Trước, Lò Rèn Thần Thoại");
  form.addImageItem().setImage(blobs["M03.jpg"]);
  form.addMultipleChoiceItem().setTitle("M03 · 4-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Nhà Máy Tái Chế+", "Ô 2 — Thợ Rèn Gậy", "Ô 3 — Cộng Mệt Nghỉ!"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M03 · 4-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Khảm Bảo Thạch I", "Có: Hào Quang Nhân Vật Chính", "Có: Arcane Viktor-y"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M03 · 4-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);

  // ==== Ván 2/5 ====
  form.addPageBreakItem().setTitle("Ván 2/5").setHelpText("3 màn chọn lõi của cùng một ván, theo thứ tự 2-1 → 3-2 → 4-2.");
  // ---- M04 · 2-1 ----
  form.addSectionHeaderItem().setTitle("M04 · 2-1").setHelpText("Vàng: 0 | Cấp: 3 (XP 0/6) | Chuỗi: không có\nLõi đã có: chưa có lõi nào");
  form.addImageItem().setImage(blobs["M04.jpg"]);
  form.addMultipleChoiceItem().setTitle("M04 · 2-1 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Tụ Điện II", "Ô 2 — Kiên Nhẫn Học Tập", "Ô 3 — Trượng Đại Thiên Sứ"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M04 · 2-1 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Cơn Khát Vàng", "Có: Lông Xù Bé Nhỏ", "Có: Chúc Phúc Của Bụt"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M04 · 2-1 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M05 · 3-2 ----
  form.addSectionHeaderItem().setTitle("M05 · 3-2").setHelpText("Vàng: 41 | Cấp: 6 (XP 0/36) | Chuỗi: thắng 5\nLõi đã có: Kiên Nhẫn Học Tập");
  form.addImageItem().setImage(blobs["M05.jpg"]);
  form.addMultipleChoiceItem().setTitle("M05 · 3-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Quá Tải Tư Duy", "Ô 2 — Tăng Trưởng Bùng Nổ", "Ô 3 — U.R.F."]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M05 · 3-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Cầu Hồi Phục II", "Có: Ăn Trộm"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M05 · 3-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M06 · 4-2 ----
  form.addSectionHeaderItem().setTitle("M06 · 4-2").setHelpText("Vàng: 51 | Cấp: 7 (XP 47/56) | Chuỗi: thắng 1\nLõi đã có: Kiên Nhẫn Học Tập, U.R.F.");
  form.addImageItem().setImage(blobs["M06.jpg"]);
  form.addMultipleChoiceItem().setTitle("M06 · 4-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Hộp Pandora II++", "Ô 2 — Lựa Chọn Độc Quyền", "Ô 3 — Ân Huệ Thách Đấu"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M06 · 4-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Đội Hình Tối Ưu", "Có: Tất Tay Bậc Đồng I", "Có: Tăng Trưởng Bùng Nổ+"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M06 · 4-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);

  // ==== Ván 3/5 ====
  form.addPageBreakItem().setTitle("Ván 3/5").setHelpText("3 màn chọn lõi của cùng một ván, theo thứ tự 2-1 → 3-2 → 4-2.");
  // ---- M07 · 2-1 ----
  form.addSectionHeaderItem().setTitle("M07 · 2-1").setHelpText("Vàng: 0 | Cấp: 3 (XP 0/6) | Chuỗi: không có\nLõi đã có: chưa có lõi nào");
  form.addImageItem().setImage(blobs["M07.jpg"]);
  form.addMultipleChoiceItem().setTitle("M07 · 2-1 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Chiết Xuất Trang Bị", "Ô 2 — Túi Đồ Siêu Hùng", "Ô 3 — U.R.F."]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M07 · 2-1 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Kiên Nhẫn Học Tập", "Có: Tăng Vốn II", "Có: Ma Thuật Đan Kết"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M07 · 2-1 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M08 · 3-2 ----
  form.addSectionHeaderItem().setTitle("M08 · 3-2").setHelpText("Vàng: 52 | Cấp: 4 (XP 8/10) | Chuỗi: thua 1\nLõi đã có: Túi Đồ Siêu Hùng");
  form.addImageItem().setImage(blobs["M08.jpg"]);
  form.addMultipleChoiceItem().setTitle("M08 · 3-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Nhân Bản", "Ô 2 — Vay Tạm Ứng+", "Ô 3 — Động Cơ Tăng Tốc"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M08 · 3-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Ép Bốn", "Có: Cộng Mệt Nghỉ!"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M08 · 3-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M09 · 4-2 ----
  form.addSectionHeaderItem().setTitle("M09 · 4-2").setHelpText("Vàng: 46 | Cấp: 5 (XP 10/20) | Chuỗi: thắng 2\nLõi đã có: Túi Đồ Siêu Hùng, Nhân Bản");
  form.addImageItem().setImage(blobs["M09.jpg"]);
  form.addMultipleChoiceItem().setTitle("M09 · 4-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Lựa Chọn Độc Quyền", "Ô 2 — Tiếng Gọi Hoa Nở", "Ô 3 — Túi Đồ Cỡ Đại"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M09 · 4-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Phước Lành Vũ Trụ II", "Có: Hào Quang Nhân Vật Chính"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M09 · 4-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);

  // ==== Ván 4/5 ====
  form.addPageBreakItem().setTitle("Ván 4/5").setHelpText("3 màn chọn lõi của cùng một ván, theo thứ tự 2-1 → 3-2 → 4-2.");
  // ---- M10 · 2-1 ----
  form.addSectionHeaderItem().setTitle("M10 · 2-1").setHelpText("Vàng: 1 | Cấp: 3 (XP 0/6) | Chuỗi: không có\nLõi đã có: chưa có lõi nào");
  form.addImageItem().setImage(blobs["M10.jpg"]);
  form.addMultipleChoiceItem().setTitle("M10 · 2-1 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Túi Đồ Siêu Hùng", "Ô 2 — Thua Có Tính Toán", "Ô 3 — Sinh Nhật Đoàn Tụ"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M10 · 2-1 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Nồi Nấu Ăn", "Có: Linh Hồn Chuộc Tội", "Có: Không Đối Thủ"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M10 · 2-1 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M11 · 3-2 ----
  form.addSectionHeaderItem().setTitle("M11 · 3-2").setHelpText("Vàng: 50 | Cấp: 5 (XP 2/20) | Chuỗi: thua 3\nLõi đã có: Sinh Nhật Đoàn Tụ");
  form.addImageItem().setImage(blobs["M11.jpg"]);
  form.addMultipleChoiceItem().setTitle("M11 · 3-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Đầu Tư+", "Ô 2 — Phước Lành Vũ Trụ III", "Ô 3 — Ván Cược Hoàng Kim+"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M11 · 3-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Báo Oán", "Có: Giữ Vững Hàng Ngũ"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M11 · 3-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M12 · 4-2 ----
  form.addSectionHeaderItem().setTitle("M12 · 4-2").setHelpText("Vàng: 81 | Cấp: 7 (XP 18/56) | Chuỗi: thua 3\nLõi đã có: Sinh Nhật Đoàn Tụ, Đầu Tư+");
  form.addImageItem().setImage(blobs["M12.jpg"]);
  form.addMultipleChoiceItem().setTitle("M12 · 4-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Thăng Hoa", "Ô 2 — Đội Hình Tối Ưu", "Ô 3 — Khảm Bảo Thạch I"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M12 · 4-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Trí Tuệ Siêu Công Nghệ", "Có: Hào Quang Nhân Vật Chính", "Có: Chỉ Một Con Đường II"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M12 · 4-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);

  // ==== Ván 5/5 ====
  form.addPageBreakItem().setTitle("Ván 5/5").setHelpText("3 màn chọn lõi của cùng một ván, theo thứ tự 2-1 → 3-2 → 4-2.");
  // ---- M13 · 2-1 ----
  form.addSectionHeaderItem().setTitle("M13 · 2-1").setHelpText("Vàng: 0 | Cấp: 3 (XP 0/6) | Chuỗi: không có\nLõi đã có: chưa có lõi nào");
  form.addImageItem().setImage(blobs["M13.jpg"]);
  form.addMultipleChoiceItem().setTitle("M13 · 2-1 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Chiết Xuất Trang Bị", "Ô 2 — Hạ Đo Ván", "Ô 3 — Thua Có Tính Toán"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M13 · 2-1 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Cơn Khát Vàng", "Có: NHẮM MẮT CHƠI BỪA"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M13 · 2-1 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M14 · 3-2 ----
  form.addSectionHeaderItem().setTitle("M14 · 3-2").setHelpText("Vàng: 50 | Cấp: 5 (XP 18/20) | Chuỗi: thua 6\nLõi đã có: Thua Có Tính Toán");
  form.addImageItem().setImage(blobs["M14.jpg"]);
  form.addMultipleChoiceItem().setTitle("M14 · 3-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Quà Tặng Thêm+", "Ô 2 — Linh Hồn Chuộc Tội", "Ô 3 — Trượng Đại Thiên Sứ"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M14 · 3-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Cầu Hồi Phục II", "Có: Trí Tuệ Siêu Công Nghệ"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M14 · 3-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);
  // ---- M15 · 4-2 ----
  form.addSectionHeaderItem().setTitle("M15 · 4-2").setHelpText("Vàng: 54 | Cấp: 7 (XP 46/56) | Chuỗi: thắng 4\nLõi đã có: Thua Có Tính Toán, Linh Hồn Chuộc Tội");
  form.addImageItem().setImage(blobs["M15.jpg"]);
  form.addMultipleChoiceItem().setTitle("M15 · 4-2 — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?")
    .setChoiceValues(["Ô 1 — Là Ta Đây", "Ô 2 — Cộng Mệt Nghỉ!", "Ô 3 — Tất Tay Bậc Đồng I"]).setRequired(true);
  form.addMultipleChoiceItem().setTitle("M15 · 4-2 — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?")
    .setChoiceValues(["Không", "Có: Đội Hình Tối Ưu", "Có: Dòng Tiền Mờ Ám"]).setRequired(true);
  form.addParagraphTextItem().setTitle("M15 · 4-2 — Ghi chú").setHelpText("Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.").setRequired(false);

  Logger.log("Link chinh sua (cua tac gia): " + form.getEditUrl());
  Logger.log("Link gui cho chuyen gia: " + form.getPublishedUrl());
}
