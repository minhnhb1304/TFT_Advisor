# Form ý kiến chuyên gia và lời mời

Dùng cho SPEC §12.3 (đồng thuận chuyên gia, `src/eval/expert_study.py`). Chuyên gia **không** thấy
gợi ý của hệ thống, lựa chọn của người chơi, hướng thật hay hạng cuối ván. Ảnh nguyên màn hình (chỉ che chat/logo stream, overlay bên thứ ba) và phần HUD bị che:
`screens.md` / `screens/` cùng thư mục. Chỗ `[...]` là bạn điền.

## Lời mời (Messenger / email)

> Chào anh/chị [tên], em là [tên], sinh viên [trường/khoa], hiện chơi ĐTCL ở rank Thách Đấu
> server VN. Em đang làm đồ án tốt nghiệp về **công cụ gợi ý chọn lõi** cho ĐTCL, và cần ý kiến
> của người chơi đỉnh cao để đánh giá công cụ.
>
> Em xin anh/chị khoảng **[20–30] phút** làm một Google Form: [N] màn chọn lõi cắt từ các ván
> bản 18.6 (bản CKTG). Mỗi màn có ảnh và thông tin HUD bị màn chọn lõi che; anh/chị chỉ cần chọn
> lõi mình sẽ lấy.
>
> Form không hiện gợi ý của công cụ để ý kiến của anh/chị độc lập. Câu trả lời chỉ dùng cho đồ án;
> nếu anh/chị đồng ý, em xin ghi công anh/chị (tên in-game và tên thật) trong báo cáo; anh/chị chọn ở đầu form.
>
> Link: [link form]. Em cảm ơn anh/chị nhiều!

## Google Form

Cấu trúc theo research nhẹ 2026-12-08 ([261208-expert-form-intro](../261208-expert-form-intro/)): trang đầu
ngắn (mục đích, việc cần làm, thời gian, dữ liệu dùng vào đâu, cảm ơn), khuyến khích làm kỹ bằng cách nói
câu trả lời được dùng làm gì, không dặn "hãy nghiêm túc"; hướng dẫn chi tiết tách sang trang 2. Mỗi dòng `>`
là một đoạn/gạch đầu dòng (giữ xuống dòng trong Google Form).

**Phần mở đầu** (mô tả form, trang 1):

> Form này phục vụ đồ án tốt nghiệp của em về một công cụ gợi ý chọn lõi cho ĐTCL. Anh/chị sẽ xem 15 màn chọn lõi cắt từ 5 ván bản 18.6 và chọn lõi mình sẽ lấy ở mỗi màn, mất khoảng 20–30 phút.
>
> Công cụ sẽ được đánh giá bằng cách so với lựa chọn của những người chơi đỉnh cao như anh/chị, nên mỗi màn anh/chị chọn sẽ trở thành một mốc chuẩn cho đồ án. Em mong anh/chị chọn như khi đang thật sự ngồi trong ván đó.
>
> Câu trả lời chỉ dùng cho đồ án. Em cảm ơn anh/chị đã dành thời gian!

**Trang hướng dẫn** (trang 2, tiêu đề "Cách trả lời", không có câu hỏi):

> - Mỗi trang là một ván, gồm các màn chọn lõi 2-1 → 3-2 → 4-2 theo đúng thứ tự: lựa chọn ở màn trước ảnh hưởng đến màn sau, như trong ván thật.
> - Ảnh là nguyên màn hình lúc chọn lõi. Ảnh trên (Ban đầu): 3 lõi được đưa ra lúc đầu. Ảnh dưới (Sau khi đổi): 3 lõi sau khi người chơi đổi lõi, thẻ mới có nhãn "đã đổi". Màn không đổi lõi chỉ có một ảnh.
> - Phần chữ dưới tên màn ghi những gì màn chọn lõi che mất: vàng, cấp/XP, chuỗi thắng/thua, lõi đã có. Tộc/hệ, máu, bàn cờ xem trên ảnh.
> - Ô 1 / 2 / 3 tính từ trái sang.
> - Mỗi màn có tối đa 3 câu: chọn 1 trong 3 lõi sau khi đổi; nếu màn có đổi lõi, anh/chị có muốn lấy lại một lõi đã bị đổi đi không; ghi chú (không bắt buộc) về góc nhìn, lý do của anh/chị: đây là phần em mong được đọc nhất.
> - Không có đáp án đúng, và anh/chị không cần đoán người chơi trong video đã chọn gì: hãy chọn theo đánh giá của chính mình.

**Trang thông tin người trả lời** (đầu form):

| Câu | Loại | Bắt buộc |
|---|---|---|
| Tên in-game | Trả lời ngắn | Có |
| Rank cao nhất ở Set 18 | Trắc nghiệm: Thách Đấu / Đại Cao Thủ / Cao Thủ / khác | Có |
| Anh/chị có muốn được ghi công (credit) trong báo cáo đồ án không? (mô tả: chọn Có thì tên in-game và tên thật của anh/chị sẽ được ghi ở phần lời cảm ơn của báo cáo) | Trắc nghiệm: Có / Không | Có |
| Tên thật (mô tả: chỉ cần điền nếu chọn Có) | Trả lời ngắn | Không |

**Mỗi ván một trang** (tiêu đề trang `Ván k/5`); trong trang, mỗi màn là một tiêu đề mục (`M07 · 3-2`, mô tả = phần HUD bị che), rồi ảnh và các câu hỏi của màn đó (người chơi 2026-12-08: ghép 3 màn của một ván cho liền mạch).
**Tiêu đề MỖI câu hỏi phải bắt đầu bằng mã màn** (`M07 · 3-2 — ...`) vì Google Sheets không xuất tiêu đề trang; script chấm đọc mã từ tiêu đề câu hỏi. Nội dung dán sẵn: `form/form-paste.md`.

Thứ tự trên trang: ảnh, a, c, d. Câu (b) theo hướng Fast 9 / Fast 8 / Reroll đã bỏ (12-07: không hợp lý khi hỏi chuyên gia). Lựa chọn của (a) và (c) ghi kèm tên lõi.

| # | Câu | Loại Google Form | Bắt buộc |
|---|---|---|---|
| a | `Mxx · y-z — Trong 3 lõi sau khi đổi, anh/chị chọn lõi nào?` (màn không đổi lõi: `... — Anh/chị chọn lõi nào?`) | Trắc nghiệm: `Ô 1 — <tên>` / `Ô 2 — <tên>` / `Ô 3 — <tên>` | Có |
| c | `Mxx · y-z — Anh/chị có muốn lấy một lõi đã bị đổi đi thay cho lựa chọn trên không?` (**chỉ màn có đổi lõi**) | Trắc nghiệm: `Không` / `Có: <tên lõi đã bị đổi>` (mỗi lõi bị đổi một lựa chọn) | Có |
| d | `Mxx · y-z — Ghi chú` (mô tả câu: Điều gì khiến anh/chị chọn lõi này? Anh/chị có phân vân giữa hai lõi, hay sẽ chọn khác nếu thấy thêm thông tin gì không? Vài dòng ngắn cũng rất quý với em.) | Đoạn | Không |

Script chấm đọc (a) theo `Ô n` ở đầu lựa chọn, (c) theo `Có: <tên>` / `Không`; (c) được báo cáo riêng, không trộn vào
độ đồng thuận của (a). `form/mapping-private.csv` có cột `rerolled_apis` / `rerolled_names` để đối chiếu (c) với apiName.

Cài đặt: tắt "Thu thập email" nếu không cần; bật "Giới hạn 1 câu trả lời" chỉ khi người trả lời
có tài khoản Google. Màn **xếp theo ván**: thứ tự ván trộn sẵn, trong ván đúng thời gian 2-1 → 3-2 → 4-2 (quyết định trước ảnh hưởng quyết định sau; màn sau không được lộ trước màn trước). Mô tả mỗi trang mở đầu bằng `Ván k/n`.

## Sau khi nhận

Google Sheets → Tải xuống CSV → script đọc vào `expert_study` (top-1 + Brennan–Prediger S, khoảng
tin cậy bootstrap; so với baseline chỉ dùng bảng tier). Báo cáo cả số màn và số ván; ghi rõ ai
đánh giá (không phải tác giả bảng tier trong hệ thống: `docs/expert-prior/evaluation-framing.md`).

## Related

- [screens.md](screens.md) · [SPEC §12.3](../../SPEC.md) · [evaluation-framing](../../docs/expert-prior/evaluation-framing.md)
