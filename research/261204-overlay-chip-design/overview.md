# overview

Các bên làm overlay / tier list LoL-TFT tô màu chip thế nào, và mình có nên học theo không (2026-12-04, mức low).
Chi tiết: [en-web-tierlists.md](en-web-tierlists.md), [en-overlays.md](en-overlays.md), [zh-tools.md](zh-tools.md).
Blitz đo trực tiếp trong phiên (CSS trang tier list lõi).

## Bảng so sánh

| Bên | Màu bậc | Bậc thấp nhạt dần | Nhãn phụ | Số chiều màu / dòng |
|---|---|---|---|---|
| Blitz (web) | S `#F4AF25`, A `#30D9D3`, B `#9DD5D7`, C `#C0D4D8`, D `#585C65` | **Có** | Trung tính, viền xám | 1 |
| MetaTFT (web) | S `#FF7E83` → D `#BFFE7F` pastel, chữ tối | Không | **Có màu theo nghĩa**: viền 1px + nền tô 12% + chữ cùng màu viền, kèm icon (Fast 8 `#1999BC`, Reroll `#978956`) | 3–4 |
| MetaTFT (overlay trong trận) | Huy hiệu chữ cái | — | Chữ thường trên tấm nền tối | ~1 |
| Mobalytics | Huy hiệu lục giác | ? | Pill loại lõi **viền, nền trong suốt**: Combat `#FC7C00`, Economy `#F2BF43`, Items `#85D0FF` | 2 |
| tactics.tools | Không dùng chữ bậc | — | Tất cả cùng một kiểu viền xanh | 0 |
| TFTAcademy | S `#D81F3C` → C `#B0FE01` bão hoà | Không | (bị modal che) | ? |
| 掌盟 lol.qq.com/tft | Huy hiệu kim cương vàng cho mọi bậc | — | Trung tính | 1 |

Mức kiểm chứng: hex lấy từ CSS trang thật. Ảnh overlay MetaTFT là bản 2023 và đã xem lại bằng mắt.
Chưa xem được overlay trong trận của Blitz TFT, Mobalytics, OP.GG, WeGame.

## Điểm chung

- **Nền đặc = thông tin chính, viền = thông tin phụ.** MetaTFT: bậc tô nền đặc, playstyle chỉ có viền và nền tô 12%. Mobalytics: pill loại lõi chỉ có viền. Khắp nơi: bo góc 6–8 px, chữ 12 px, viền 1 px.
- **Không bên nào dùng lại màu của chiều này cho chiều khác.** Mobalytics có tô màu loại lõi, nhưng dùng bộ hue riêng.
- **Overlay trong trận rất tiết chế:** một tấm nền tối dưới mỗi thẻ (MetaTFT, Blitz LoL) và khoảng một màu.
  Chống rối bằng công tắc mật độ: TFTAcademy có nút ẩn, trợ lý chính thức của CN có ba chế độ đầy đủ/rút gọn/tắt. Không ai giải quyết bằng màu.
- **Không bên nào tô màu dải chênh điểm.** Cũng không bên nào gắn nhãn hướng theo từng thẻ. OP.GG gợi ý theo comp đã chọn, gần với gợi ý theo hướng của mình nhất.

## Kết luận cho 3 ý

| Ý | Bằng chứng | Quyết |
|---|---|---|
| 1. Pill KINH TẾ/COMBAT mượn màu F9/F8 | Không bên nào làm vậy. Hai hướng làm phổ biến: trung tính (Blitz, tactics.tools, CN) hoặc hue riêng có viền (Mobalytics) | **Đổi sang viền xám trung tính.** Bảng Wong đã hết hue riêng |
| 2. Bậc thấp chuyển xám | Chỉ Blitz làm; MetaTFT, TFTAcademy, Mobalytics dùng cầu vồng đủ màu | **Không bắt buộc**, bằng chứng chia đôi. Chỉ đáng làm vì thẻ mình đã có 3 chiều màu |
| 3. Màu overlay live lệch theme | Không phải câu hỏi research: là lỗi nhất quán | **Sửa** |

Học thêm (chưa làm): nhãn hướng **mượn** có thể chuyển sang kiểu viền + tô 12% như playstyle của MetaTFT, thay vì giảm alpha.

## Related

- [en-web-tierlists.md](en-web-tierlists.md)
- [en-overlays.md](en-overlays.md)
- [zh-tools.md](zh-tools.md)
- [../../docs/ui-overhaul/shared-semantics.md](../../docs/ui-overhaul/shared-semantics.md)
