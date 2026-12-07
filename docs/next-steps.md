# Kế Hoạch & Nhiệm Vụ Tiếp Theo (Next Steps)

> Đọc mục này trước khi bắt đầu phiên mới. Lịch sử dự án: [`dev_log.md`](../dev_log.md).

## ⏱️ Trạng thái 2026-12-07 — đọc mục này trước

Hạn nộp: **~2027-01-20** (16 tuần từ 30-09). Trừ ngược: **4 tuần cuối viết luận văn**, **tuần 12
đóng băng số** (từ 2026-12-21). 1669 test xanh.

> **2026-12-08 — làm tiếp từ đây (dừng 2026-12-07 tối).** Chưa push 5 commit tới `d743b68` + commit handoff; **hỏi trước khi push**.
>
> - **A. Form ý kiến chuyên gia (SPEC §12.3)**, gửi pro qua mail/Messenger + Google Form; chọn 4 ván 18.6 đã duyệt `minh_11`, `minh_12`, `minh_14`, `chien_01` + **`maris_04`** (Fast 8 Sivir, hạng 3; thay `maris_03` vì trùng bài reroll 1 vàng Karma với `minh_14`; không lấy `maris_08` vì ván chung kết đau với maris) = 15 màn `M01`–`M15` (xếp theo ván: thứ tự ván trộn seed 261207, trong ván 2-1 → 3-2 → 4-2 vì quyết định trước ảnh hưởng quyết định sau; maris_04 = M04–M06). Chuyên gia không thấy gợi ý, lựa chọn, hướng thật, hạng.
>   1. ~~Duyệt maris~~ **xong 2026-12-07:** 8 ván `maris` đã duyệt (`7600b79`). Không ván nào đi Fast 9 (5 Fast 8, 2 reroll 1 vàng, 1 reroll 3 vàng). Lõi "Chế Tạo Tại Chỗ" (`DA_LivingForge`, maris_07 2-1) nháp không bắt được: OCR rơi dấu ra `Ch To Ti Ch`, độ giống 0,846 < ngưỡng nháp 0,85; bộ đọc live/replay (0,82) vẫn bắt đúng, không sửa. Chạy lại form: `.venv\Scripts\python scripts\export_expert_form.py --select minh_11 minh_12 minh_14 chien_01 maris_04 --form` rồi `scripts/build_google_form.py` (mỗi màn 1 ảnh: nguyên màn hình "Ban đầu" + "Sau khi đổi", ô đã đổi viền cam; maris che chat/donate/logo stream; mô tả chỉ ghi HUD bị che: vàng, cấp/XP, chuỗi, lõi đã có).
>   2. Tạo Google Form **tự động**: `.venv\Scripts\python scripts/build_google_form.py` → làm theo `research/261207-expert-form/form/huong-dan-tao-form.md` (tải `upload/*.jpg` lên Drive, dán `tao-form.gs` vào script.google.com, điền `FOLDER_ID`, Run `taoForm`); xem trước: mở `form/xem-truoc.html`. Nội dung gốc: `form-paste.md` (ảnh `M01.png`…; **mỗi câu hỏi phải có mã `Mxx · y-z —`** vì CSV không có tiêu đề trang). Lời mời + cấu trúc: `research/261207-expert-form/form-va-loi-moi.md`. `mapping-private.csv` **không gửi**.
>   3. Nhận CSV → `scripts/score_expert_form.py` (top-1 + Brennan–Prediger S, chuyên gia↔chuyên gia, advisor↔chuyên gia, tăng thêm so với chỉ bảng tier; báo số màn + số ván). Màn held-out bị chặn trước 12-21, cần `--freeze-ok`.
>   4. Câu (a) chọn lõi nào trong 3 lõi sau khi đổi, (c) có muốn lấy lõi đã bị đổi đi không (chấm riêng, không gộp vào S), (d) ghi chú; bỏ câu (b) theo hướng (bạn chốt 12-07); ảnh ghép "Ban đầu" / "Sau khi đổi"; bỏ câu độ chắc chắn (bạn chốt 12-07). Người đánh giá không nên là tác giả bảng tier trong hệ thống (`docs/expert-prior/evaluation-framing.md`).
> - **B. Còn mở:** 0.2 bước 3 (UI cảnh báo thiếu); 0.6 báo cáo mục dữ liệu (chờ 4 câu trả lời bên dưới); lỗi glyph ô vuông ở panel replay.
>
> **Làm tiếp từ đây (dừng 2026-12-02 tối):**
>
> 0. **2026-12-07 — làm tiếp từ đây: 6 việc** (đã xử lý 2026-12-06/07; bằng chứng + ảnh: [research/261206-open-plan-questions](../research/261206-open-plan-questions/evidence.md)). Chưa push: `e3a9293`, `7c836be` (plan-selector).
>    - ~~**0.1 Viền "Gợi ý" ở replay**~~ **xong 2026-12-07 (người chơi):** không ghi so sánh lên video: viền review "Gợi ý / Bạn chọn / Bạn chọn = gợi ý" **tắt mặc định** (`show_borders`, phím `A` bật lại), overlay giữ như một ván thật; so sánh với hướng thật của ván nằm ở panel ngoài video (bong bóng, nhãn cột). Hết lệch pill `CHỌN Ô n` ↔ viền. Còn lỗi nhỏ có từ trước: ô vuông thiếu glyph trước "Bạn chọn"/"Khớp gợi ý" ở panel. Phụ (chưa làm): cụm nút live có thể nháy 1 khung sau khi bấm hướng (`sync_controls`).
>    - **0.2 Dòng `$` → thiếu tài nguyên theo hướng** ([plan-shortage.md](directional-augment/plan-shortage.md)). **Bước 1–2 xong 2026-12-06 (chưa commit):** bỏ hướng `$`; bảng "cần" trong config (F9 3-2 ≥ 50, 4-2 lên 8 còn 40; F8 3-2 ≥ 30, 4-2 lên 8 còn 30; R 3-2 ≥ 50, 4-2 L7 + 50); `gold_now` (vàng dùng ngay, `data/augment_gold_now.json`, sửa đè ở hub cột "Vàng ngay"); thiếu tính cả vàng lên cấp từ XP HUD, HUD chưa đọc thì không tính; mạng = (máu − 30)/10; F9 thiếu thì bỏ phần đẩy combat theo máu của `tempo_fit`. Dev: 9/15 · 12/15, dòng 13/15, đồng ý 7/15 (8 → 7: `minh_04` 4-2 F9 thiếu 34 → Money Monsoon), tách hướng 7/8. **Còn bước 3 (UI cảnh báo thiếu trên dòng hướng)**: làm sau cùng.
>    - ~~**0.3 Lõi roll ở 4-2**~~ **xong 2026-12-06 (ý chuyên gia):** ở 4-2 bài F8 roll down / reroll 3 vàng cần xả tiền; reroll 1–2 vàng thường đã đủ form, chỉ lấy lõi roll khi đen (dạng thiếu `$`); F9 giữ tiền, mà giữ lượt roll thì không sinh lời. Rolling For Days giữ `none` + phạt F9 0,15; **Commerce Core** `none` + **phạt F9 0,2** (mới, `data/augment_plan_labels.json`); Invested++, Max Build giữ `fast9`. Dev không đổi (9/15 · 12/15, dòng 13/15).
>    - ~~**0.4 Chú thích `Fast8/9`**~~ **xong 2026-12-06:** không thêm chú thích; chip panel "theo hướng đi" ghi đủ tên `Fast 9` / `Fast 8` / `Reroll` (`PANEL_NAMES`, `src/replay/viewmodel.py`), `$`, nút chọn hướng, dấu `▸` trên thẻ, câu kết luận giữ token ngắn (chật chỗ). Ảnh so sánh: `research/261206-open-plan-questions/demo_fast89/`.
>    - ~~**0.5 Merge `dupe_lesser`**~~ **xong 2026-12-07:** merge nhánh `worktree-agent-a8ed478efbf4d4589` (`bb5b805`) vào `main`, xem mục Máy Sao Chép ở §3.
>    - **0.6 Báo cáo: mục "Bộ dữ liệu thử nghiệm"** (mục lục 5.1 + Phụ lục B, chưa viết chữ nào; ghi chú đầy đủ: `local_docs/bao-cao/ghi-chu-muc-du-lieu.md`). Theo khung báo cáo môn KHMT (`docs_do_an\Nhóm 4 KHMT.docx`, 2.1): nguồn → hạn chế nguồn → cấu trúc một mẫu + hình → chia tập + lý do → bảng phân phối → (thêm) gắn nhãn & độ tin cậy. Câu hội đồng hay hỏi chưa có trong báo cáo: bao nhiêu video/quyết định, chia dev/held-out & rò dữ liệu, ai gắn nhãn/đồng thuận, mẫu nhỏ (dev 15), thiên lệch (phần lớn ván của bạn, Challenger, VN), điều khoản nguồn bên thứ ba + xin phép video người khác/VOD giải, vì sao không huấn luyện mô hình. Số sẵn (`split.json`): 28 video, 4 người, 18.2–18.6; dev 9 (`minh` 8, `dat` 1), held-out 19 (`maris` 8, `minh` 6, `dat` 4, `chien` 1). Đề xuất: viết nháp phần cố định (giao thức, cách chia) ngay, số để `[chốt tuần 12]`; kèm danh sách câu hỏi + trả lời để chuẩn bị bảo vệ.
>      - **2026-12-07:** bảng sự thật nguồn + tiền xử lý: `local_docs/bao-cao/su-that-du-lieu-va-tien-xu-ly.md` (câu hội đồng chắc chắn hỏi: "data lấy từ đâu, preprocessing gì"). **Chờ bạn trả lời:** (1) video Đạt/Chiến/VOD `maris` đã xin phép chưa; (2) `chien_01` là ai; (3) `minh_11`–`14`, `chien_01` quay bằng phần mềm gì; (4) TFT Academy `robots.txt` cấm nhưng vẫn lấy `/api/tierlist`: lý do. Số nháp báo cáo lệch repo: đặc trưng lõi 169/67/22 → 179/57/22, combo 13 → 15 nhóm, core item 43 → 42 tướng.
>    - 0.1–0.5 xong 2026-12-07. Dev hiện tại: top-1 9/15 · 12/15, dòng 13/15; đồng ý 7/15, tách hướng 7/8.
>
> 1. ~~Duyệt nhãn đồ held-out~~ **xong, đã chấm một lần 2026-12-02**: đồ trên tướng precision 1,000 (132/132), phủ 0,702 (18.6 chỉ 0,429); kho đồ dự bị precision 1,000 (41/41), phủ 0,953. Xem [item-reading/evaluation.md](item-reading/evaluation.md). Không chấm lại, không chỉnh theo số này.
>    Thanh đồ chưa lắp (mép trái) **không lệch** trên 18.6 (kiểm 2026-12-02: `minh_11` ô 0 "chưa rõ", còn lại trống, đúng ảnh; `minh_06` vẫn đọc đủ 5 mảnh). Đồ trên tướng neo theo thanh máu nên không phụ thuộc bố cục.
> 2. **Nhãn `maris_*`** (8 VOD giải 18.6, held-out): **nháp đã có** (2026-12-02, 24 màn, tộc/hệ điền sẵn) - chỉ còn duyệt một lượt (lõi + HUD + tộc/hệ + `plan` + encounter + hạng), mỗi video một **cổng mới**. Overlay donate của stream che ô stage ở `maris_01`–`05`: stage đã sửa theo thứ tự màn (ghi trong notes); logo #TFTCROWN che cột máu bên phải nên máu hay trống; `maris_06` 3-2 HUD trống. Màn 5-6 giả của `maris_02` đã xoá. `plan.route` suy từ diễn biến ván.
> 3. **Nhãn hướng theo bản chất lõi: code xong 2026-12-04** ([`plan-labels.md`](directional-augment/plan-labels.md)). Nhãn trên thẻ `Fast9` / `Fast8/9` / `Reroll` / không nhãn (vàng thường, combat không điều kiện, CD thường); bạn duyệt 252 lõi trên tab hub **Nhãn hướng** (`data/augment_plan_labels.json`), phạt hướng khác = phần bị trừ (`off_plan_penalty`, `penalty_by_plan` F9/F8/R). Dòng phụ cũ đã bỏ. Dev: top-1 9/15 · 12/15 (không đổi), lõi chọn trong dòng 13/15, mang nhãn trên thẻ 14/15. **Còn bàn (trước 2026-12-21 nếu đổi điểm):**
>    - **Dòng `$` "Thiếu kinh tế":** tạm miễn phạt; cần bàn kỹ cách dòng này chấm (dev: `dat_01` 2-1 gợi ý Sinh Nhật Đoàn Tụ, lõi ép F9; `minh_06` 2-1 gợi ý Seraphim's Staff, không phải lõi kinh tế).
>    - ~~**Nhãn "mượn"** (bước 3 của luật hiện thẻ)~~ **bỏ 2026-12-05**, thay bằng dấu hướng + nút chọn hướng (mục 0).
>    - Ý 2: lõi lượt roll ở 4-2 nghiêng về ai (fast 8 roll down ở 4-1/4-2). Ý 3: thẻ ghi `Fast8/9` nhưng panel tách F9/F8/R (chú thích?). ~~Ý 4: màu `Fast8/9`~~ **xong 2026-12-04:** chip hai nửa cam F9 | hồng F8 (replay, overlay video, overlay live; chế độ gọn tô chữ hai nửa), bỏ lục `#009E73`. Học từ các bên overlay/tier list ([research](../research/261204-overlay-chip-design/overview.md)), làm mức cao 2026-12-04: pill KINH TẾ/COMBAT sang viền xám trung tính (thôi mượn màu F9/F8); màu hướng của overlay live đồng bộ bảng Wong của theme (có test khoá). Mức vừa xong: nhãn mượn (khi còn vẽ) = nền tối + viền màu + tô 12% + chữ màu hướng, thay pill mờ chữ đen (chìm vào nền thẻ); tấm nền tối: đã có sẵn (huy hiệu, chế độ gọn; chip chính nền đặc), không đổi. Mức thấp: C/D đã xám sẵn (bảng arena); bậc B xanh dương `#7aa2ff` trùng chip Reroll → ngọc nhạt `#9DD5D7` (sáng: `#0F766E`); công tắc mật độ đã có (gọn/đầy đủ/tắt).
>    - **Ghi chú chuyên gia** (trường `note` trên tab, gồm cả ý "thưởng" như Pandora's Bench, Hold The Line, Called Shot): hiện cho người xem dưới lý do thẻ ở replay, không cộng điểm.
>    - ~~**Máy Sao Chép**~~ **xong, merge 2026-12-07 (mục 0.5):** loại `dupe_lesser` (Lesser CD) tách khỏi vàng ở 5 lõi (Túi Đồ Siêu Hùng/+/++, Xây Dựng Đội Hình, Weight The Worth `live=false`); luật tự gán `Reroll`; hồ sơ Reroll `econ_type.dupe_lesser` 0,20 (bỏ từ stage 4). Dev không đổi. `tempo_fit` không chấm cú 2-1 dồn 2 Lesser CD lên tướng 3 vàng (chỉ đọc `tempo`, máu, cấp): chờ bộ đọc bàn cờ.
>    - Hướng phát triển: định giá lõi vàng theo σ (vị trí G, cách nhận) thay `econ_value / 3`, theo `research/economy_in_tft/`.
> 4. **Chấm held-out cho gợi ý lõi** khi đóng băng (tuần 12, từ 2026-12-21): 5 ván 18.6 tự quay đã đủ nhãn.
> 5. Đã push `main` lên origin (2026-12-04, tới `b652884`). Chưa push: `e3a9293` (màu chip, nhãn lõi, kế hoạch), commit `feat(plan-selector)` ngay sau nó.
> 6. **Admin hub xong (2026-12-03), đã merge vào `main` (`723976a`) và push:** `.venv\Scripts\python scripts\admin_hub.py` → `http://127.0.0.1:8770`. Gom 4 trang duyệt + tổng quan + bảng đặc trưng + cập nhật dữ liệu theo patch (**khoá** bằng `config/data_freeze.yaml`, [admin-hub/operations.md](admin-hub/operations.md)) + chạy đánh giá. Dò 2026-12-03: game đã ở **19.1**. Cổng `review_item_labels serve` đổi 8766 → 8768. Xem [admin-hub/overview.md](admin-hub/overview.md).

> Mọi mục **§1–§7 bên dưới là LỊCH SỬ** (09-09). Chúng ghi lại phép đo đã làm, giữ để tra cứu —
> nhưng kế hoạch hiện hành là mục này.

> **2026-12-02: hai chỗ chậm của ván live 3 đã sửa trên video ([dev_log §23](../dev_log.md)).** Bảng tộc/hệ đọc theo dòng: ổn định giữa các khung 57% → 99%, p50 ~350 → 112 ms (máy rảnh). Thẻ nhiều bậc chốt từ tiêu đề theo vòng chào + bậc hiếm (thẻ đã chốt trên màn, hoặc màu icon): 65/74 không phải OCR cả thẻ, 0 sai, trung bình 244 → 40 ms. Không đo khi game chạy: game đã sang set mới, **dừng test live** (2026-12-02); số độ trễ live chốt ở 3 ván 12-01, cải thiện chỉ đo trên video. **Demo kiểm tra tiến độ chạy trên video record 18.6** (overlay/replay), không chơi ván thật. Việc còn lại:
> 1. ~~Metric `at_s`~~ **Xong (12-02):** bắt reroll/độ trễ của offer k > 0 tính từ `at_s` của offer trước. Chấm lại run 12-02 trên 5 video verified: bắt reroll 0,57–0,86 → 1,0, offer không bao giờ đúng 12 → 0. Số cũ trong báo cáo (nếu có) phải chấm lại.
> 2. ~~Nhãn tộc/hệ~~ **Xong (12-02):** 5 video verified (15 màn), mọi dòng đang hiện trên bảng (kể cả chưa kích hoạt), ở `at_s` của offer đầu. `scripts/prefill_trait_labels.py` điền sẵn + lưu ảnh bảng, `--score` chấm; tool duyệt có khung sửa tộc/hệ. Nhãn = OCR theo dòng và Gemini 3.5 flash-lite đọc độc lập, **khớp 15/15** (không phải người kiểm; ghi đúng như vậy trong báo cáo). Chấm: 15/15 màn đúng hoàn toàn.
> 3. (Nhỏ) 9/74 thẻ nhiều bậc còn OCR cả thẻ: 3 họ không tách được bằng vòng/bậc, và lần đọc đầu màn khi thẻ nhiều bậc rơi vào ô đọc trước lúc màu icon chưa rõ.

> **2026-12-02: nhãn 5 ván held-out 18.6 xong (`267c819`).** `minh_11`–`14`, `chien_01`: 15/15 màn verified, tộc/hệ kiểm 15/15, có `plan`, encounter, hạng (8, 4, 8, 1, 4). Nhãn tộc/hệ **chỉ lấy trang 1** khi bảng ≥ 10 tộc/hệ chia trang; bộ đọc nhớ trang 1 lúc chờ (`b1a0ace`). Trang duyệt nay có ô hạng, và điền sẵn tộc/hệ ngay trên nháp (duyệt một lượt). Còn: nhãn held-out đọc đồ, `maris_*`.

> **2026-12-02: HUD đọc sai trên mọi video 18.6, đã sửa (`628836a`).** Thanh dưới (cấp, XP, vàng, chuỗi) của client 18.6 lệch trái 105 px so với ô hiệu chỉnh, nên vàng/cấp/XP/chuỗi của nháp 18.6 là rác. Bộ đọc nay tự dò bố cục. Đã đọc lại HUD nháp `minh_12`–`14`, `chien_01` (`minh_11` bạn đã duyệt tay, khớp bộ đọc mới 17/18 ô). 3 ván live 12-01 cũng chạy trên 18.6 nên gợi ý lúc đó dùng HUD sai (log không lưu HUD để kiểm).

> **2026-12-01: đã chạy live 3 ván, không dính Vanguard ([dev_log §22](../dev_log.md)).** Lần đọc đầu mỗi màn còn 2,6–4,6 s khi game chạy, do bảng tộc/hệ (~2,5 s) và thẻ nhiều bậc (~1,4–1,9 s): cả hai đã xử lý ở mục 2026-12-02 ở trên.

> **2026-11-14: có vỏ live `run_live.py`** ([dev_log §19](../dev_log.md)). Việc của bạn trên máy chơi: `git pull`, mở TFT ở chế độ Borderless, chạy `.venv\Scripts\python run_live.py` (mặc định `hybrid`; có khoá Gemini thì đọc bù thẻ OCR sót), chơi qua ít nhất một màn chọn lõi, Ctrl+C để thoát, rồi gửi lại file `data/live_logs/*.jsonl` và ảnh chụp màn hình.

> **2026-11-18: đọc đồ + bảng core.** Chi tiết ở [item-reading/overview.md](item-reading/overview.md) (cột trạng thái). Đã xong: nhãn 63 khung (precision dev 1,000 ở ngưỡng 0,70), đọc thanh đồ chưa lắp (15/15 màn dev có đồ). Bảng core bạn đã duyệt 43/43 tướng (`scripts/review_core_items.py`). Còn: nhãn held-out cho đọc đồ (tuần 9–11).

> **18.6: 8 ván `maris_01`–`maris_08` (VOD giải, cắt 2026-11-16) → held-out, đã ghi vào `split.json` (2026-11-16).**

> **2026-11-14: `minh_01`, `minh_02` chuyển held-out → development** (đã dùng chỉnh bộ đọc thẻ ở M0–M2, đo 2026-09-18). Split nay 9 development / 6 held-out (`minh_09`, `minh_10`, `dat_02`–`dat_05`) + mọi video 18.6.

### Phiên 2026-11-13: dừng ở thiết kế directional — làm tiếp từ đây

**Đã xong:** duyệt 18.6, Heart of Steel `live=false`, `econ_type` (gold/xp/reroll, khoá bằng test),
gắn nhãn dev `minh_03`–`minh_06` kèm hạng (1, 4, 1, 4). Dev hiện có 5 ván, 15 quyết định
(`dat_01` + `minh_03`–`06`). `minh_07`, `minh_08` có nháp, chưa duyệt (không bắt buộc).

> **Cập nhật cùng ngày: đổi thiết kế.** Không suy hướng nữa; gợi ý lõi **cho từng hướng** từ 2-1, người chơi tự chọn dòng của mình. Xem [directional-augment/plan-conditioned-advice.md](directional-augment/plan-conditioned-advice.md). **2026-11-14: đã có `rank_by_plan()` + `scripts/eval_plan_advice.py`, dev 6/15 → 9/15, số trong mẫu ([dev_log §16](../dev_log.md)); (A) ghi lõi đã chọn từ dải icon: xong, 15/15 dev ([dev_log §17](../dev_log.md)); (D) overlay/replay theo hướng + UI kiểu Blitz: xong ([dev_log §18](../dev_log.md)); còn: (B) bảng combo lõi, bạn chạy thử overlay — kế hoạch theo tuần: [directional-augment/implementation-plan.md](directional-augment/implementation-plan.md).** Bảng và luật suy hướng bên dưới giữ để tham khảo cách game vận hành; cột "còn sau khi lên 8" là giả định trừ thẳng, không phải vàng thật (vàng thật ở 4-2: 53–80).

**Directional augment: quyết định đã chốt**

| Quyết định | Nội dung |
|---|---|
| Ở 2-1 khi chưa có hướng | **Không phạt** lõi cam kết hướng. Ý của bạn: chốt hướng sớm + một hướng dự phòng là chiến thuật đáng làm. Mở rộng sau |
| Lõi chỉ gold | Trung tính, không chỉnh |
| Tín hiệu hướng | Ban đầu chọn CompSelector, nhưng **không đo được**: hệ thống không đọc bàn cờ, nên `state.board` rỗng → `evidence = 0` → directional luôn tắt, delta trên held-out = 0 |
| Thay bằng | **Suy hướng từ HUD ở các mốc** (ý của bạn), module riêng, chỉ trả nhãn hướng; `EconFit` ghép nhãn đó với `econ_type`; cờ `econ_fit.directional` |
| Rò dữ liệu tương lai | 2-1 không có mốc; 3-2 chỉ dùng HUD 3-2; 4-2 dùng 3-2, 3-6, 4-2 |

**Việc của bạn, trước khi code**

1. ~~Ghi hướng thực tế của 5 ván dev~~ **Xong (trường `plan` trong file nhãn):** `dat_01` fast9, `minh_03` fast9, `minh_04` reroll1 (Veigar), `minh_05` fast9, `minh_06` fast8. Còn thiếu (bạn bổ sung sau): mốc chốt hướng (`plan.since`), đổi hướng giữa chừng (`plan.notes`).
2. Quyết có gán thêm **mốc HUD 3-6** mỗi video không. Đo trên 5 ván dev: HUD ở 3-2 đều là cấp 5 (riêng `minh_04` cấp 4), ở 4-2 đều là cấp 7 với 53–80 vàng. Nghĩa là chỉ nhìn cấp thì không tách được hướng.
3. Chốt ngưỡng luật. Nguồn: [research/261113-tft-leveling-rules.md](../research/261113-tft-leveling-rules.md) (BunnyMuffins Set 18: standard cấp 6 ở 3-1/3-2, cấp 8 ở 4-2; reroll đứng cấp; mốc máu 40/60 chỉ có từ nguồn ZH cũ).
4. Bàn cờ: chưa có reader, để giai đoạn sau.

**Đặc trưng tempo phải tính cả XP còn thiếu** (ý của bạn, 2026-11-13): phần lớn vàng sẽ dùng để
mua cấp, nên vàng thô không đủ. HUD nhãn đã có `xp`/`xp_needed`. Mua XP theo gói 4 vàng = 4 XP.

- `cấp thực = cấp + xp / xp_needed`
- `vàng sau khi lên cấp = vàng − 4 × ⌈(xp_needed − xp) / 4⌉`

| Ván | Hướng | 3-2: cấp (XP), vàng → còn | 4-2: cấp (XP), vàng → còn sau khi lên 8 |
|---|---|---|---|
| dat_01 | fast9 | 5 (6/20), 40 → 24 | 7 (34/56), 53 → 29 |
| minh_03 | fast9 | 5 (18/20), 50 → 46 | 7 (6/56), 80 → 28 |
| minh_04 | reroll1 | 4 (8/10), 55 → 51 | 7 (2/56), 62 → 6 |
| minh_05 | fast9 | 5 (2/20), 46 → 26 | 7 (8/56), 62 → 14 |
| minh_06 | fast8 | 5 (6/20), 30 → 14 | 7 (30/56), 53 → 25 |

- **Reroll 1 vàng** tách được ngay ở 3-2: vàng nhiều nhưng không mua XP.
- **Cấp thực** sửa được cách đọc sai: `minh_03` "cấp 5" thực ra gần cấp 6 với 46 vàng.
- **fast8 và fast9 không tách được ở 4-2** (còn 6–29 vàng sau khi lên 8 ở cả hai). Mốc phân biệt
  nên là **4-5 hoặc 5-1** (fast9 giữ vàng ở cấp 8, fast8 roll xuống), thay cho 3-6. 5 ván, mới là
  dấu hiệu.

**Encounter ("map")** — [research/261113-tft-set18-maps.md](../research/261113-tft-set18-maps.md):
mỗi ván random một *Vòng Kỳ Ngộ Khai Cuộc*. Teemo cho +1 lượt đổi lõi mỗi màn (giải thích `minh_05`).
Leona/Elder Dragon ép cả 3 màn vàng/kim cương; 4 encounter khác ép màn đầu hoặc màn cuối. Việc mở:

- ~~Thêm trường `encounter` vào nhãn video~~ Xong: `encounter` + `plan` trong `src/eval/playtest_labels.py`, chọn trên trang duyệt (thanh đầu trang). Chưa gán cho video nào.
- Mô phỏng reroll đang giả định 1 lượt mỗi ô; ván Teemo có 2.
- Kiểm encounter hiện thế nào trên client (đầu một video).

### Dữ liệu game: patch 18.6 (2026-11-10), video cũ chấm theo patch của nó

Chi tiết: [playtest-fixes/patch-data.md](playtest-fixes/patch-data.md).

| Việc | Trạng thái |
|---|---|
| Tier lõi, meta comp (TFT Academy 74, MetaTFT 60) lên 18.6 | Xong. `item_stats`, lolchess vẫn cũ như ở 18.5b |
| Danh mục lõi theo CDragon 04/11: không lõi mới, không đổi mô tả, 18 lõi đổi chỉ số; CDragon bỏ Heart of Steel → giữ qua overrides, `live = null` | Xong |
| Duyệt lại 8 lõi đổi số vàng/reroll (`econ_value`) | Xong 2026-11-13: chỉ Prismatic Destiny 3 → 2 |
| Heart of Steel còn trong game 18.6 không? | Không (2026-11-13): `live = false` |
| 15 video cũ: `game_patch` 18.2 (minh_01–03, dat_01–05) / 18.3 (minh_04–10), chấm bằng `data/patches/18.2`; bản 18.5b là tag `data-18.5b` | Xong |
| **Quay video 18.6**: mọi video 18.6 → held-out; 18.6 là patch cuối cùng | Bắt đầu tuần 6 |

### Dữ liệu game: đã lên patch 18.5b (2026-10-26)

`refresh_data.py` báo 18.5b (dữ liệu cũ ghi 18.2). Đã cập nhật tier lõi và đội hình meta, rồi
CDragon (bản 21-10, bản cũ tải 01-09). Từ đó sinh lại `name_index`, bảng game, bảng đặc trưng lõi (`--migrate`:
giữ phần LLM và 157 dòng audit tay), lượt chào (datatft), tag MetaTFT, mock stats.

| Thay đổi | Hệ quả |
|---|---|
| Bỏ 6 lõi (Consuming Flora+, Cursed Crown, Double Trouble, Nesting Dolls+/++, Pandora's Items II), thêm 5 (Expected Unexpectedness, Know Your Enemy, Pandora's Items II/II+/II++) | 254 → **253** lõi; cặp trùng tên 5 → **3** |
| 18 lõi đổi mô tả, 57 lõi đổi chỉ số | Nhãn không ghi sức mạnh (sức mạnh theo patch ở `augment_tiers.json`), nên chỉ 7/18 đổi đủ để đổi nhãn; 11 lõi chỉ đổi số/câu chữ ghi ở `meta.skipped` |
| datatft (máy CN) chưa có 4 lõi mới | `offer_rounds` rỗng = không lọc theo lượt; `MIN_MATCHED` 250 → 245 |
| **CDragon /latest/ lệch client live** (đo tay 2026-10-27): Cursed Crown còn trong game; Nesting Dolls+/++, Double Trouble, Know Your Enemy không có | `data/augment_overrides.json`, gộp trong `CDragonClient.load_locale`: giữ lại 5 lõi đã bị bỏ (kèm nhãn tay cũ) → **258** lõi; cờ `live` (true/false/null) — **pool reroll chỉ lấy `live: true`**; Consuming Flora+ = `null` (chưa biết) |
| Tên vi_vn CDragon ≠ client (metatft.gg) | `vi_names`: Phình Đại, Tiếng Gọi Hoa Nở, Hộp Pandora II/II+/II++. Tên CDragon vẫn tra được (alias trong `name_index`) |

**Duyệt 12 lõi 18.5b: xong 2026-10-27** (cờ ở `data/eval/augment_review_patch_18_5b.json`, đã áp).
Đổi `live` khi thấy lõi xuất hiện/biến mất trong game: sửa `data/augment_overrides.json` rồi
`build_name_index.py` + `build_augment_features.py --offline --migrate --write`.

Còn cũ: `item_stats` (sửa tay `SET18_PATCH` trong `src/knowledge/tactics_tools.py`), lolchess (WAF).

### Live mode: client standalone

Probe đã chạy 2026-10-13 và 10-15 (`data/live_probe/`, chi tiết ở `dev_log.md` mục 14). Cửa sổ
`'TFT  '`, lớp `UnrealWindow`; WGC ~49,9 fps; màn chọn lõi 4-2 ván Normal đọc đúng stage và nút
đổi lõi (cùng bố cục với 2-1, 3-2 nên không cần probe 2-1).

| # | Việc còn mở | Ghi chú |
|---|---|---|
| 1 | **Độ trễ HUD khi game chạy: 15–26 s** (đo cũ, chế độ det+rec) | Lần đọc 2–4 (OCR đã nạp) vẫn chậm; CPU 97% trong ảnh. Máy rảnh ~1,1 s. **Đo tách khâu 2026-10-31** (`tools/bench_hud_latency.py`, kết quả ở `data/live_probe/bench/`): 6 lượt OCR mỗi lần đọc, **khâu phát hiện chữ chiếm ~85%**. Chỉ chạy nhận dạng (`use_det=False, use_cls=False`, vì ROI đã cắt sẵn): **1,1 s → 54 ms** (máy rảnh), 1,5 s → 80 ms (giả lập CPU bận 15 tiến trình). Độ chính xác trên 20 khung gán nhãn không đổi (stage 20/20, máu 3/20 ở cả hai); khung probe `165242` stage rỗng → đọc đúng `3-3`. Giả lập CPU bận **không tái hiện được 15–26 s**. **Đã chuyển (2026-11-01):** `read_digits` và `_read_stage` gọi `ocr_engine.recognize` (cờ `RECOGNIZE_ONLY`, mặc định bật; `card_reader` vẫn OCR đầy đủ vì cần phát hiện dòng chữ). Kiểm trên `dat_01` (development): 420/420 lượt đọc HUD giống hệt chế độ cũ. Còn mở: **chạy `run_live.py` trên ván thật** rồi `tools\live_latency_report.py --game-only` để xác nhận 15–26 s đã giảm |
| 2 | Màn chọn lõi ẩn thanh HUD | Giữ vàng, cấp, máu từ khung trước khi màn chọn lõi hiện |
| 3 | Máy test chưa có khoá Gemini | Không cần: hybrid chạy không khoá (giữ OCR khi Gemini lỗi) |
| 4 | ~~[live-mode/phase-0-spike.md](live-mode/phase-0-spike.md), [live-mode/probe-runbook.md](live-mode/probe-runbook.md) còn ghi tên cửa sổ cũ~~ | Xong 2026-11-16 |

Probe lại: `tools\probe_environment.py --seconds 5` trên máy test rồi push `data/live_probe/`.

### Bộ dữ liệu — đường găng của cả đồ án

Split hiện tại: **9 development** (`minh_01`–`08`, `dat_01`) / held-out `minh_09`–`10`, `dat_02`–`05` + mọi video 18.6.

| # | Việc | File hướng dẫn |
|---|---|---|
| 1 | ~~Chốt `data/eval/split.json` **trước khi gắn nhãn video đầu tiên**~~ Xong 2026-11-06 — 9 development (minh_01–08, dat_01) / held-out minh_09–10, dat_02–05 + mọi video 18.6 | [playtest-fixes/dataset-split.md](playtest-fixes/dataset-split.md) |
| 2 | Gửi giao thức ghi cho người tham gia; **thử 1 video trước** khi xin 20 cái | [playtest-fixes/recording-protocol.md](playtest-fixes/recording-protocol.md) |
| 3 | Gắn nhãn 6 ván development (tuần 1–3) → tinh chỉnh (3–8) → gắn nhãn held-out (9–11) → chạy **một lần** (tuần 12) | [playtest-fixes/labeling-guide.md](playtest-fixes/labeling-guide.md) |

⚠️ `final_placement` **do người chơi tự khai**, không back-fill Riot API (bỏ hẳn 30-09, SPEC §12.0).

**2026-10-26 — người tham gia đầu tiên (Đạt), 5 video** (Outplayed, **1728×1080 = 16:10**, tiếng Việt,
60 fps) trong `D:\workspace	ft_record`. Đã đổi tên `dat_01`…`dat_05`; tên gốc và hạng tự khai
(2, 2, 8, 3, 3) ở `rename_log.tsv` cùng thư mục.

| # | Việc | Trạng thái |
|---|---|---|
| 1 | Gắn nhãn thử `dat_01` → `data/eval/playtest/dat_01.json` (3 màn, đã verify) | Xong |
| 2 | **`dat_01` chuyển held-out → development** (dùng gắn nhãn thử + kiểm bản sửa 16:10). `dat_02–05` giữ held-out, **không chạy `eval_playtest.py`** | Ghi vào `split.json` khi tạo |
| 3 | Vùng cắt ở 16:10 lệch (ROI lưu theo bề ngang 16:9). Đã sửa: mỗi vùng có điểm neo `center`/`left`/`right` (`DEFAULT_ANCHORS` trong `src/capture/regions.py`, vì `screen_regions.yaml` bị gitignore). 16:9 không lệch pixel nào; `dat_01`: số offer 3/4/3 đúng, tên lõi 28/30, vàng/cấp/XP đúng | Xong |
| 4 | Ở 16:10 còn sai: **stage** màn chọn lõi (chữ tối, đọc 3-1 thay vì 3-2), **máu** 4-2, **chuỗi thắng/thua** — lỗi OCR, chỉ có 1 video để thử | Mở — người gắn nhãn sửa tay |
| 5 | Bảng tên phụ: client đang dùng "Phình Đại", cdragon vi_vn ghi "Hóa Lớn" (`DA_18_FaeTraitAugment`) | Mở |
| 6 | Chờ video của mình tải xong → đổi tên `<player>_NN`, tạo `split.json` (seed) | Xong (2026-11-06) |

Quy tắc HUD khi gắn nhãn: điền **giá trị cuối cùng nhìn thấy trước khi màn chọn lõi hiện**, không tự tính.

### Việc code kế tiếp, theo thứ tự

| # | Việc | Trạng thái |
|---|---|---|
| 1 | **Sửa lỗi centering `CompSelector`** — bug độc lập, phải làm trước directional | **Xong 2026-11-10** (phương án A, sàn mọi profile = 0, 2 ngưỡng quy đổi). [directional-augment/centering-fix.md](directional-augment/centering-fix.md) |
| 2 | Sửa tầng feature: `econ_type` multi-label trích tất định, **khoá bằng test** để LLM không ghi đè | **Xong 2026-11-13.** `econ_type` ⊆ (`gold`, `xp`, `reroll`), `extract_econ_type` trong `src/knowledge/augment_features.py`; LLM và audit tay không ghi được (test). 108/258 lõi có nhãn: gold 73, xp 10, reroll 10, tổ hợp ≥2 hình thái 15. 24 lõi `econ_value > 0` không có hình thái (chủ yếu cho tướng) → rỗng. Nhãn `reroll` trong `categories` đã khôi phục từ đợt duyệt tay 10/2026 (18/19; Recombobulator người duyệt để `utility`). Không nâng `EXTRACTOR_VERSION`: chỉ thêm trường, không đổi trường cũ |
| 3 | Directional augment evaluation — **tính năng bắt buộc**, phải là trục ablation tắt được | [directional-augment/architecture.md](directional-augment/architecture.md) |
| 4 | SPEC v4: viết lại §1.1 (4 đóng góp), §3.6 (bỏ widget không tồn tại), tick lại §7 | Chưa bắt đầu |
| 5 | Re-baseline tài liệu: `README` bảng trạng thái | `dev_log.md` đã thành lịch sử (2026-10-15); README chưa |
| 6 | Tách `item_grants` chi tiết hơn: `Anvil` → `ComponentAnvil` / `CompletedAnvil` / `ArtifactAnvil`, thêm `Artifact`, `RadiantItem` | **Áp nhãn duyệt: xong 2026-11-21.** 44 sửa `item_grants` của người duyệt trước đó bị bỏ qua âm thầm; nay `item_grants` là trường audit tay được (`MANUAL_AUDITABLE`), engine đọc mọi key qua `GRANT_KIND` (đe đồ lẻ = mảnh, đe hoàn chỉnh/Artifact/Radiant = đồ hoàn chỉnh), `apply_manual_review.py` báo lỗi nếu còn sửa chưa áp được. Bộ trích bỏ cụm "craft a completed item" (Crafted Crafting). Warpath đã đồng bộ vào file duyệt. Dev: top-1 tắt 7 → 9/15, bật 9 → 11/15 (số trong mẫu). **Còn mở:** bộ trích (tầng 1) vẫn chưa tự sinh các key mới; ItemFit chưa có trọng số riêng cho Artifact/Radiant |
| 7 | So `categories` với nhãn tay: Jaccard, P/R/F1 từng nhãn ([category-multilabel/phases.md](category-multilabel/phases.md) P5). Đưa phép so tay ↔ MetaTFT ↔ datatft và phép chấm lại 147 scenario vào repo (hiện là script tạm; chấm lại thì vào `directional_baseline.py` nếu cần dẫn số) | P1–P4 xong: nhãn tay đã áp vào bảng 2026-10-12 (`scripts/apply_manual_review.py`) |
| 8 | Dùng datatft làm nguồn so thứ hai (offer-rounds P6) | Mã `type` đã xác nhận (xem dưới); [offer-rounds/overview.md](offer-rounds/overview.md) vẫn ghi "chưa xác nhận", chưa sửa. `offer_rounds` và pool theo lượt chào đã xong 2026-10-08 |
| 9 | [augment-reroll/tailoring-beta-sweep.md](augment-reroll/tailoring-beta-sweep.md) vẫn dùng pool cũ N = 132 | Chạy lại nếu cần dẫn số. Monte-Carlo chính đã chạy lại 2026-10-07 ([ablation-results.md](augment-reroll/ablation-results.md)) |
| 10 | **Thanh trạng thái replay/live hiện HUD liên tục** (người chơi thấy khi diễn tập 2026-11-21). (a) Ngoài màn chọn lõi thanh trống: `Idle` không mang state, `Cleared` xoá panel (`src/replay/window.py:415`). Sửa: `Idle` mang kèm `GameState` mỗi khi `_step_outside` vừa đọc HUD, cửa sổ chỉ hiện. Vẫn giữ quy tắc "vỏ không tự dựng GameState". (b) Trong màn, vàng/cấp/XP/máu hiện `?` dù engine dùng đúng số trước màn: `_strip` (`src/replay/viewmodel.py:283`) gộp `stale_fields` với `never_seen`. Sửa: trường stale vẫn hiện số kèm màu cảnh báo, chỉ `never_seen` mới hiện `?` | **Xong 2026-11-21.** (a) `Idle` ngoài màn mang `state` (kèm lõi đã cầm) mỗi lần vừa đọc HUD; `Cleared` chỉ xoá lời khuyên, giữ số HUD. (b) stale hiện số + màu cảnh báo, dòng cảnh báo "số trước màn chọn lõi". Test: `test_idle_outside_screen_carries_hud_state_*`, `test_stale_hud_fields_*`, `test_idle_hud_updates_*`. Overlay live (`live_window.py`) chưa đổi: dòng trạng thái vẫn chỉ cập nhật ở màn chọn lõi |
| 11 | **Gợi ý theo hướng phủ ít nhất 2 lõi** (mục tiêu của người chơi, 2026-11-21). Hiện `rank_by_plan()` chỉ lấy hạng 1 mỗi hướng rồi gộp dòng trùng, nên overlay thường chỉ gắn hướng cho 1 thẻ. Mục tiêu: ít nhất 2 trong 3 lõi được đề xuất theo hướng, không chỉ lõi hạng 1. Cần chốt cách chọn lõi thứ hai (hạng 2 của hướng, hay hạng 1 của một hướng khác) và cách hiện trên overlay, rồi đo lại `scripts/eval_plan_advice.py` trên dev | **Đang làm lại** theo luật mới: [directional-augment/plan-labels.md](directional-augment/plan-labels.md) (bàn tiếp từ đó). Bản đã code 2026-11-21 (sẽ thay): lấy lõi hạng 1 khác cho một hướng, hiện dòng phụ mờ. Dòng chính giữ nguyên; nếu chúng chỉ phủ 1 thẻ thì thêm 1 dòng phụ (`PlanLine.secondary`): hướng nào có lõi tốt nhất ở thẻ khác sát điểm hạng 1 nhất thì nhận lõi đó (`_add_secondary_lines`, `MIN_PLAN_AUGMENTS = 2`). Dev: top-1 không đổi 7/15 · 9/15; lõi đã chọn nằm trong các dòng: dòng chính 12/15 → kể cả dòng phụ 15/15 (số trong mẫu; phủ 2/3 thẻ thì chọn ngẫu nhiên đã trúng khoảng 2/3) |

Trang duyệt nhãn: `.venv\Scripts\python scripts\review_augment_features.py` → `http://127.0.0.1:8766/`.

### Nhãn tay: kết quả và việc soát lại

Duyệt vòng 1 **254/254** (`data/eval/augment_feature_review.json`), vòng 2 **47/47** (2026-10-12).
Bản chốt: 155 sai · 94 đúng · 5 chưa chắc, 27 lõi có `utility`. Áp vào bảng: **122 dòng đổi**,
161 dòng `manual-audit`; 5 lõi "chưa chắc" giữ dòng máy.

| Phép đo (2026-10-12, script tạm) | Kết quả |
|---|---|
| Bảng cũ khớp nhãn tay | `categories` 64,9% (deterministic) · 78,8% (llm); `econ_value` 84,2% · 88,5%; `tempo` 84,2% · 92,0% |
| So nguồn ngoài | MetaTFT: Jaccard 0,884, trùng khít 192/253, nhãn chính ∈ tag 242/253. datatft: Jaccard 0,818, trùng khít 171/252 |
| Chấm lại 147 scenario | Hoà tuyệt đối top-1 **20 → 14/147**; cách < 0,01: 40 → 34. Top-1 đổi 9/147. `legacy_tank_direction` bật/tắt không đổi số nào |
| `econ_value = 3` | **56 → 72 lõi** (128 lõi có `econ_value > 0`) |

Danh sách soát lại:

- **21 lõi "Cần xem lại"** vì đã chấp nhận `immediate` cho lõi chỉ có ở 2-1. Hedge Fund vẫn đang `immediate` trong bảng, chờ sửa thành `scaling`.
- Vài lõi "Cần xem lại" từ đợt đổi schema (nhãn `tank` cũ, nhãn gốc đã đổi).
- 4 lõi Band of Thieves: `item_grants` phải là `CompletedItem`.
- Soát kỹ: nhãn phụ `combat` (máy đếm từ khoá), `frontline` của Forged in Strength / FOURcing / Gilded Steel, `both` (máy chỉ gắn 2 lõi), nhãn chính ★ của nhóm lõi cho ấn.
- Lõi "trả ngay một phần, còn lại scale": ghi **"lai"** vào Ghi chú.
- Omega Riftbeast có nhãn `econ` nhưng `econ_value = 0` (người duyệt giữ).

**Khuôn ghi chú** người duyệt đang dùng: `<cơ chế> => nên/không nên chọn nếu <điều kiện>` và
`đã có <lõi> => ưu tiên <lõi khác>`. Chưa code nào đọc; là nguyên liệu cho luật chuyên gia và directional.

### Quyết định đã chốt

- **4 đóng góp**, không thêm mục thứ năm. Directional **phát biểu lại đóng góp #3** chứ không phải
  Future Work.
- **Bỏ hẳn Riot API** khỏi đường `final_placement`. `riot_api.py` **vẫn dùng** cho crawl meta comp.
- Chia **9 development** (minh_01–08, dat_01) / held-out minh_09–10, dat_02–05 + mọi video 18.6, chia theo **người** trước rồi theo video.
- Mọi thay đổi scorer phải **tắt được bằng cờ** trong `config/scoring_weights.yaml`.
- **Bỏ luật "`utility` chỉ đi một mình"** (10-11): `utility` được làm nhãn phụ. [category-multilabel/definition.md](category-multilabel/definition.md)
- **Mã `type` của datatft** (từ `DatabaseView-*.js`): 1 kinh tế, 2 chiến đấu, 3 trang bị, 4 tộc hệ, 5 độc quyền, 6 khác.
- **Probe màn chọn lõi 4-2 thay cho 2-1** (10-15): cùng bố cục.

### Còn chờ bạn quyết

| Câu hỏi | Ở đâu / bối cảnh |
|---|---|
| Giữ hay bỏ hình ảnh "la bàn" trong §1 | [review-findings.md](directional-augment/review-findings.md) |
| Có dùng khung *Evaluative AI* cho ca hoà điểm | [explainability.md](directional-augment/explainability.md) |
| Có dẫn `tft.ninja` không (nguồn không nhãn set) | [review-findings.md](directional-augment/review-findings.md) |
| ~~Xoá `docs/directional-augment-evaluation.md` (bản phẳng đã bị thay thế) chưa~~ | Xoá 2026-11-16 |
| Giữ `pool_by_offer_round: true`? | Mục tiêu tăng ở 7/9 ô, **giảm nhẹ ở Kim cương 3-2** (−0,00014). [augment-reroll/offer-round-pool.md](augment-reroll/offer-round-pool.md) |
| `both_match = 0.8` có hợp lý? | Điểm BoardFit của lõi `both` trên board AD/AP. Lựa chọn thiết kế, chưa chỉnh theo dữ liệu |
| Tách `tempo` thành 3 mức (`immediate / mixed / scaling`)? | Quyết bằng số: đếm lõi có chữ "lai" trong Ghi chú |
| Ghi mục "board_condition có cấu trúc" vào việc code? | Trường chữ tự do, không code nào đọc |
| `reroll` là nhãn riêng hay gộp vào `econ`? | Tạm giữ riêng tới khi làm `econ_type` (việc code #2) |
| Dạng trang tóm tắt cho lần cô kiểm tra tiến độ 1 (dòng 1 kế hoạch) | Chưa soạn, chờ chọn dạng |

### Không làm, đã có lý do

- Tách lõi trùng tên theo lượt (offer-rounds P5): 3/5 nhóm có lượt giống hệt nhau.
- Đưa `categories` vào chấm điểm (category-multilabel P6): dễ đếm hai lần; mặc định đóng.

Trang xem/duyệt chạy cục bộ (không dùng claude.ai): `scripts/review_augment_features.py`,
`scripts/review_playtest_labels.py` (máy chủ `127.0.0.1`, lưu thẳng JSON trong repo); bảng phân loại ở `reports/augment-classification.{html,json}`.

---

> **Cập nhật ngày:** 2026-09-09 — **phần dưới đây là lịch sử, xem mục trên**  
> **Trạng thái hiện tại:**  
> - Thuật toán **Sequential Augment Reroll Policy** (`src/decision/reroll_policy.py`) và toàn bộ pipeline thị giác Track B đã hoàn thành, vượt qua **710/710 bài test** (`pytest` pass 100% offline).  
> - Đường ống dữ liệu đã chặn hoàn toàn Mock data (`allow_fabricated=False`), độ tin cậy Bảng Tier `ordinal_trust` đã được nâng lên **0.65**, lõi chưa biết hạ điểm xuống **0.35** kèm chú thích rõ ràng.  
> - **Nhiệm vụ 1 hoàn thành 100%**: Crawler tự động `scripts/crawl_tftacademy_tiers.py` cào trực tiếp 245 lõi Set 18 từ TFT Academy API (Dishsoap & Frodan, Patch 18.1d).
> - **Nhiệm vụ 2 hoàn thành 100%**: Đối chứng Monte-Carlo $N = 10.000$ trên cả ba bậc và cả hai nhánh $\beta$.
> - **Nhiệm vụ 3 hoàn thành 100%**: Cả ba chân của tầng thị giác đã nối vào `Advisor.advise()` qua `src/vision/frame_reader.py`. Đối chứng nhãn tay: nút đổi thẻ **105/105 ô = 100,00%**; §12.1 trên 60 khung cho `augment` F1 **0,986** (n = 111), `stage` **0,911**, `hp` **0,904**. ⚠ Đây là số trên **tập phát triển** — xem [Nhiệm vụ 7](#7-việc-còn-lại-sau-khi-track-b-hoàn-thành).
> - **Nhiệm vụ 5 hoàn thành 100%**: Tích hợp MetaTFT (`src/knowledge/metatft.py`, `scripts/crawl_metatft_tiers.py`) làm nguồn dự phòng thứ hai sau TFT Academy. Cào 258 lõi, đưa tỷ lệ lõi có bậc lên **253/254 (99.6%)**.
> - **Nhiệm vụ 6 hoàn thành 100%**: Tích hợp Đội hình Meta (Meta Comps) song song từ TFT Academy (chính, 53 bài có đủ `best_augments` và `core_items`) và MetaTFT (bổ trợ/dự phòng, 53 cụm K-means từ 1.931.188 trận). Nạp kết hợp `CompDatabase.load_composite` tạo 78 đội hình tối ưu, làm giàu thực nghiệm cho 31 bài đấu chuyên gia, kích hoạt cơ chế chọn bài phù hợp với lõi 2 chiều.
> - Script demo live overlay sẵn sàng tại `scripts/demo_overlay.py`.

---

## 1. Nhiệm vụ 1: Nạp Bảng Tier Set 18 của Pro Player (Đã hoàn thành ✅)

Mục tiêu: Đưa dữ liệu thật vào `data/augment_tiers.json` để kích hoạt thành phần điểm $w_1$ (Base score, chiếm 30%) và cung cấp neo phân loại S/A/B/C/D cho chính sách Reroll.

### Kết quả thực hiện:
- Đã phát triển module `src/knowledge/tftacademy.py` và công cụ tự động `scripts/crawl_tftacademy_tiers.py`.
- Tự động lấy dữ liệu từ endpoint API chính thức của TFT Academy (`https://tftacademy.com/api/tierlist/augments?set=18`), thu thập **245 lõi** (S: 50, A: 105, B: 85, C: 5) với đầy đủ provenance (Patch 18.1d, Dishsoap & Frodan).
- Khớp **99.6%** danh mục lõi chuẩn `apiName` với `data/augment_features.json`.
- Xuất dữ liệu sạch ra `data/augment_tiers.json` và `data/augment_tiers_raw.txt`.
- Bộ test suite đạt **597/597 tests pass 100%** (bao gồm 9 test unit offline cho crawler và 9 test cho hiệu chuẩn neo + bậc kế thừa).

### Hiệu chuẩn lại bộ neo `TIER_PLACEMENT` (`src/knowledge/stats_provider.py`)

Bộ neo cũ được đặt khi **chưa có bảng tier thật**, nên nó giả định các bậc trải đều nhau. Bảng thật thì không: **S 50/245 (20%), A 105/245 (43%), B 85/245 (35%), C 5/245 (2%)**. Hai hệ quả bắt buộc phải sửa:

1. **A là bậc đông đảo nhất** → phải rơi đúng `0.500`, tức là *"một lựa chọn bình thường"*, chứ không phải một tín hiệu dương.
2. **TFT Academy không xếp bậc D.** Chỉ 5 lõi nằm ở C và đó là bậc *"không nên cầm"* của họ — tức C đang giữ đúng vai trò của D. Neo C phải xuống sàn, còn D lùi về `4.95` chỉ để giữ đơn điệu `S < A < B < C < D` cho các bảng tier khác.

| Bậc | Tỷ lệ | Neo cũ | Neo mới | Điểm $w_1$ mới | Ý nghĩa |
|-----|-------|--------|---------|----------------|---------|
| S | 20% | 4.05 | **3.95** | **0.630** | Ưu tiên chốt |
| A | 43% | 4.30 | **4.25** | **0.500** | Baseline trung tính ổn định |
| B | 35% | 4.50 | **4.55** | **0.370** | Dưới chuẩn — có động cơ reroll rõ ràng |
| C | 2% | 4.70 | **4.90** | **0.218** | Sàn thật — phạt lõi chết |
| D | — | 4.90 | **4.95** | **0.197** | Chỉ để giữ đơn điệu / tương thích ngược |

*(Điểm tính với `ordinal_trust = 0.65`, cửa sổ chuẩn hoá `best_place = 3.5`, `worst_place = 5.0`.)*

### Cơ chế Bậc Kế Thừa cho bản nâng cấp (`Plus` / `PlusPlus`)

**Vấn đề:** `data/augment_features.json` lấy từ CDragon nên liệt kê **đủ mọi biến thể** (254 lõi), còn TFT Academy chỉ xếp **một dạng đại diện** (245 lõi). Ba bản nâng cấp rơi ra ngoài bảng và bị chấm `0.5` trung tính — tức là đứng **trên** chính bản gốc bậc B của nó. Đó là một **lỗi xếp hạng**, không phải một khoảng trống dữ liệu.

**Giải pháp:** `ExpertTierListProvider.get()` bóc dần từng hậu tố `Plus` (`X PlusPlus` → `X Plus` → `X`) và dừng ở dạng **đầu tiên** có trong bảng. Một bản nâng cấp không bao giờ tệ hơn bản gốc, nên đây là suy diễn **bảo thủ**: nó chỉ kéo điểm về đúng bằng bản gốc, không bao giờ đoán cao hơn.

| Lõi chưa được xếp | Kế thừa từ | Bậc | $w_1$ (trước → sau) |
|-------------------|------------|-----|---------------------|
| `DA_18_FloraFatalisAugmentPlus` | `DA_18_FloraFatalisAugment` | S | 0.500 → **0.630** |
| `DA_18_LunarTraitAugmentPlus` | `DA_18_LunarTraitAugment` | B | 0.500 → **0.370** |
| `DA_NestingDollsPlusPlus` | `DA_NestingDollsPlus` | B | 0.500 → **0.370** |

**Ràng buộc provenance:** một bậc đi mượn vẫn là một suy diễn, nên `source` phải nói rõ nó mượn từ đâu — chuỗi `(bậc kế thừa từ ...)` chạy đến tận reason string trên overlay. Các bất biến ordinal giữ nguyên: `sample_n = 0`, `is_evidence = False`, và `len(provider)` vẫn đếm 245 bậc **thật**, không đếm suy diễn.

**Độ phủ:** 244/254 → **247/254** lõi có bậc. 7 lõi độc lập còn lại **giữ nguyên trung tính 0.5 — không đoán**.

### Còn lại: 7 lõi chưa ai xếp

`DA_18_InfernoTraitAugment`, `DA_18_SprykinAugment`, `DA_BuildABud`, `DA_CalculatedLoss`, `DA_ComponentBuffet`, `DA_ConstructACompanion`, `DA_DoubleTrouble`.

Đây là các lõi **độc lập** (không phải biến thể), không có dạng gốc nào để kế thừa. Chúng ở `0.5` trung tính cho đến khi có nguồn thứ hai — xem [Nhiệm vụ 5](#5-nhiệm-vụ-5-tích-hợp-metatft-làm-nguồn-dự-phòng-thứ-hai).

> **Lưu ý ngược lại:** `DA_18_RiftbeastTraitAugmentStampede` được TFT Academy xếp bậc B nhưng **không có** trong `augment_features.json`. Nó có điểm $w_1$ nhưng thiếu feature row, nên mọi thành phần chấm điểm cần `AugmentFeature` sẽ bị suy giảm với lõi này.

---

## 2. Nhiệm vụ 2: Chạy Thử Nghiệm Mô Phỏng Monte-Carlo (Đã hoàn thành ✅)

Mục tiêu: Chứng minh tính tối ưu toán học của chính sách Reroll tuần tự và cơ chế Tailoring.

### Kết quả thực hiện

Đã chạy $N = 10.000$ tình huống cho mỗi cấu hình, `seed = 20260907`, bootstrap 2.000 vòng trên chênh lệch **đã ghép cặp**. Cờ đúng là `--trials` (không phải `--n` như bản kế hoạch ghi):

```powershell
.\.venv\Scripts\python -m src.eval.reroll_ablation --tier 2 --stage 2 --trials 10000
```

**Bậc gold (tier 2, N = 132), chặng 2-1:**

| chính sách | điểm TB | số lần đổi | $\Delta$ so với mốc [KTC 95%] |
|---|---|---|---|
| không đổi (mốc) | 0,59808 | 0,00 | — |
| chọn bừa | 0,54896 | 0,00 | −0,04912 [−0,05029, −0,04794] |
| vét hết ba lượt | 0,59845 | 3,00 | +0,00037 [−0,00064, +0,00143] |
| **tuần tự** | **0,61652** | **2,12** | **+0,01844 [+0,01783, +0,01907]** |
| biết trước (trần) | 0,61864 | 0,96 | +0,02056 [+0,01995, +0,02118] |

- **$\Delta$ dương chắc chắn ở cả ba bậc**: silver +0,02197, gold +0,01844, prismatic +0,01898 — cận dưới KTC 95% đều cách 0 rất xa. Tuần tự lấy được **78–90%** khoảng cách tới trần biết trước.
- **Vét hết ba lượt không phân biệt được với không roll** — KTC chứa 0 ở cả ba bậc. Giá trị nằm ở *luật dừng*, không ở việc roll nhiều.
- **Trần được kiểm chứng độc lập bằng công thức đóng** $E[\max_6] = \sum_k s_{(k)} \cdot C(k-1,5)/C(N,6)$: Monte-Carlo lệch $< 5 \cdot 10^{-4}$ ở $n = 10.000$ và $< 1{,}3 \cdot 10^{-4}$ ở $n = 200.000$, giảm đúng theo $1/\sqrt{n}$.
- **Nhánh $\beta$ — $\beta$ dịch mặt bằng, không dịch kết luận**: ở kịch bản mặc định $\Delta$ gần như không đổi (+0,01844 với $\beta = 1$ so với +0,01832 với $\beta = 0$, hai KTC chồng nhau); ở silver/prismatic hai nhánh **trùng khít từng chữ số** vì không lõi nào trong pool mang `trait_affinity` khớp. Ngay cả ở kịch bản áp lực tối đa (5 trait cùng bật, 11/132 lõi được nhân trọng số), $\beta$ chỉ dịch $\Delta$ đi **+0,00238**. Dấu vết rõ nhất của $\beta$ nằm ở **số lần đổi**: 2,26 ($\beta = 1$) so với 2,38 ($\beta = 0$) — bỏ qua tailoring làm pool nghèo đi nên chính sách phải đổi nhiều hơn để bù.

### Báo cáo đã xuất

- [`docs/augment-reroll/ablation-results.md`](augment-reroll/ablation-results.md) — bảng ba bậc, KTC bootstrap, kiểm chứng trần giải tích.
- [`docs/augment-reroll/tailoring-beta-sweep.md`](augment-reroll/tailoring-beta-sweep.md) — nhánh $\beta = 1$ vs $\beta = 0$.
- `evaluation.md` và `overview.md` đã cập nhật số mới — số cũ (n = 20.000) chạy **trước** khi hiệu chuẩn bộ neo `TIER_PLACEMENT` ở Nhiệm vụ 1, nên không còn dùng được.

### Hai sửa đổi nhỏ trong `src/eval/reroll_ablation.py`

1. Ép `sys.stdout` sang UTF-8. Console Windows mặc định (cp1252) làm lệnh trong tài liệu **crash** với `UnicodeEncodeError` khi in chuỗi provenance tiếng Việt có dấu (`bậc kế thừa từ ...`).
2. Thêm cờ `--traits "key:count,..."` (mặc định `DA_Primal18:3`, giữ nguyên hành vi cũ). Trait đang bật là **cần gạt duy nhất** của `--tailoring-beta`, nên nếu không có cờ này thì kịch bản áp lực tối đa của nhánh $\beta$ không tái lập được.

Bộ test suite vẫn **597/597 pass**.

### Còn lại: phép đo "thiên lệch sợ-reroll" thật sự

Lần quét trên đổi $\beta$ ở **cả** quá trình rút bài **lẫn** niềm tin của chính sách, nên nó trả lời *"thế giới có tailoring khác thế giới không có bao nhiêu"*, chứ chưa phải *"mô hình sai tailoring thì chính sách lỗ bao nhiêu"*. Câu sau cần một lần chạy **lệch pha**: rút bài với $\beta = 1$ nhưng cho `decide()` tin là $\beta = 0$. Bộ mô phỏng chưa có đường vào cho cấu hình đó.
---

## 3. Nhiệm vụ 3: Hoàn thiện Tầng Thị Giác (Track B - Vision Pipeline)

Mục tiêu: Đọc tự động trạng thái 3 nút Reroll và thẻ lõi từ VOD hoặc màn hình trực tiếp.

> **Trạng thái:** bước 1, 2 và 3 **hoàn thành ✅** — cả ba chân (bộ phân loại nút, OCR HUD qua carry-forward tracker, Gemini Vision đọc thẻ lõi & tộc hệ) đã hoàn tất và tích hợp qua `src/vision/frame_reader.py` (`FrameReader`).

### Bước 1: ROI cho 3 nút Reroll (✅)

Không đo tay: chạy Canny trên **255 khung** `augment_select` của **ba VOD** rồi lấy cột/hàng có cạnh. Cả ba VOD trả về đúng một bộ số ở 1920×1080 — `reroll_0/1/2` ở `x = 500 / 910 / 1320`, `y = 834`, `100 × 52 px`, bước nhảy 410 px khớp với bước nhảy của ba thẻ bài.

Số nằm ở `SEED_PIXELS["augment_select"]` trong `tools/calibrate.py`, không nằm trong code đọc pixel. `config/screen_regions*.yaml` là file **sinh ra**, nên `tools/calibrate.py` có thêm chế độ `--add-screen` để chèn một màn hình mới vào file đã hiệu chuẩn mà không đụng phần còn lại:

```powershell
.\.venv\Scripts\python tools/calibrate.py --add-screen --screen augment_select `
    --out config/screen_regions.s7h-jHMpFmQ.yaml --validate
```

Cả ba file cấu hình đã có đủ ba vùng, và `--validate` xác nhận không vùng nào đâm vào khung chat / mã QR của streamer.

### Bước 2: Bộ phân loại trạng thái nút (✅)

`src/vision/reroll_buttons.py`. Kế hoạch ban đầu ghi **hai** trạng thái nhị phân; khung hình thật có **ba**:

| Trạng thái | nền nút | `warm` | `fill_value` | n |
|---|---|---|---|---|
| `active` — còn lượt | nâu vàng | +24,3 … +49,6 | 39,5 … 45,8 | 350 |
| `pressed` — khung nháy lúc bấm | gần đen | −6,3 … −2,6 | 7,6 … 8,2 | 11 |
| `disabled` — đã dùng | xanh than | −8,4 … −2,1 | 29,8 … 37,9 | 148 |
| `unknown` — không phải màn chọn augment | — | −46 … +55 | 13 … 98 | 256 |

`pressed` là cái bẫy: nền gần đen nên `warm` âm y hệt nút đã dùng, đọc bằng độ sáng/màu thôi sẽ gọi nó là `disabled` — tức tự tay xoá một lượt roll người chơi vẫn còn. Chuỗi thời gian trên ba VOD cho thấy khung kế tiếp nó là một nút **sáng bình thường trở lại**. Nó có tên riêng và **không** đi vào vector bool.

Nhận biết *"có nút ở đây"* phải dùng **hình dạng**, không dùng màu: `warm` của địa hình chạy khắp khoảng (đo được một mảng cỏ **+54**, cao hơn cả nút sáng). Độ khớp lấy `max` trên bốn nửa của mẫu glyph để chịu được con trỏ chuột che một phần. Ba ngưỡng đều nằm giữa một khe đã đo: `0,68` (nút thật thấp nhất 0,723 / địa hình cao nhất 0,636), `12,0` (−2,1 / +24,3), `20,0` (8,2 / 29,8).

**Đối chứng nhãn tay: 105/105 ô = 100,00%** trên 35 khung của cả ba VOD (`data/eval/reroll_button_labels.json`). Khe tách rời không chứng minh cụm đó đúng tên, nên bộ nhãn này gán bằng mắt trước khi xem đầu ra của máy.

```powershell
.\.venv\Scripts\python scripts/read_reroll_buttons.py `
    --frames-dir data/frames/s7h-jHMpFmQ/augment_select `
    --labels data/eval/reroll_button_labels.json
```

Báo cáo đầy đủ: [`docs/vision/reroll-buttons.md`](vision/reroll-buttons.md).

### Bước 3: Nối toàn bộ đường ống (Hoàn thành ✅)

`src/vision/frame_reader.py` (`FrameReader`) hợp nhất cả ba chân:
1. `HudReader` + `GameStateTracker`: đọc stage, hp từ pixel; vàng, cấp, xp từ carry-forward tracker.
2. `AugmentReader`: đọc tên thẻ lõi và tộc hệ kích hoạt qua Gemini Vision (kèm cache aHash).
3. `RerollButtonReader`: đọc trạng thái 3 nút roll.

`scripts/advise_from_frame.py` chạy trọn đường **pixel → `FrameReader` → `Advisor.advise()`** mà không cần gõ thủ công tham số:

```powershell
# Chế độ ảnh đơn lẻ (vàng/cấp/xp báo degraded never_seen do HUD dưới bị ẩn)
.\.venv\Scripts\python scripts/advise_from_frame.py `
    --frame data/frames/5tshRxYLwv8/augment_select/augment_select_041_020047.png

# Chế độ video (duyệt lùi để prime GameStateTracker, vàng/cấp/xp thành giá trị thật)
.\.venv\Scripts\python scripts/advise_from_frame.py `
    --from-video "downloads/midfeed_tpc_final [s7h-jHMpFmQ].mkv" --at 4205
```

| Chân | Trạng thái | Module |
|------|-----------|--------|
| Bộ phân loại nút → `rerolls` | **xong** | `src/vision/reroll_buttons.py` |
| OCR HUD → `GameState` | **xong** | `src/vision/hud_reader.py` + `src/game_state/state_tracker.py` |
| Gemini Vision → `choices` + `traits` | **xong** | `src/vision/augment_reader.py` |
| Điểm hợp nhất thị giác | **xong** | `src/vision/frame_reader.py` |

Một giới hạn nữa phải nêu trong báo cáo: 255 khung này thuộc **tập phát triển** (`manifest.json` ghi `role: development`) — cùng bộ khung dùng để chỉnh ngưỡng. Con số P/R/F1 cho SPEC 12.1 phải đo trên bản ghi **tự quay**, theo `research/vanguard/testing-protocol.md` bước 3.

---

## 4. Nhiệm vụ 4: Kiểm Thử Thực Chiến & Thuyết Trình Demo

Mục tiêu: Vận hành demo thực tế cho hội đồng hoặc người dùng.

### Các kịch bản demo:
1. **Chạy Live Overlay Demo (Phương án 1)**:
   ```powershell
   .\.venv\Scripts\python scripts/demo_overlay.py
   ```
   Bấm phím `[1]`, `[2]`, `[3]` để trình diễn trực tiếp các tình huống vòng 2-1 (Chốt lõi S), 3-2 (Roll lõi tệ nhất) và 4-2 (Roll cạn lượt).
2. **Phát VOD trận chung kết giải đấu Midfeed**:
   - Mở file `downloads/midfeed_tpc_final [s7h-jHMpFmQ].mkv` toàn màn hình.
   - Bật Overlay nổi đè lên trên để trình diễn trợ lý AI hoạt động thời gian thực.

---

## 5. Nhiệm vụ 5: Tích Hợp MetaTFT Làm Nguồn Dự Phòng Thứ Hai (Đã hoàn thành ✅)

Mục tiêu: Phủ nốt các lõi mà TFT Academy chưa xếp, mà **không** phải đoán bậc.

### Kết quả thực hiện:
- **Khảo sát & Endpoint**: Trang `https://www.metatft.com/augments` tải trực tiếp dữ liệu từ REST API nội bộ:
  ```text
  GET https://api-hc.metatft.com/tft-stat-api/augments_tiers?tft_set=TFTSet18
  ```
  Endpoint trả về danh sách phân bậc (S, A, B, C) do chuyên gia **META Spencer** (MetaTFT) xếp hạng, cập nhật Patch **18.1d**. Định danh chuẩn Riot `apiName` (`DA_...`).
- **Phát triển module client & crawler**:
  - `src/knowledge/metatft.py`: Client truy vấn API nội bộ, tự động trích xuất patch từ `tft-stat-api/games?days=7`, phân tách tier list và đóng gói provenance.
  - `scripts/crawl_metatft_tiers.py`: Công cụ tự động cào và xuất dữ liệu ra `data/augment_tiers.metatft.json` và `data/augment_tiers.metatft_raw.txt`.
- **Độ phủ dữ liệu**:
  - Thu thập **258 lõi** (S: 24, A: 93, B: 117, C: 24, D: 0).
  - Khớp **253/258 (98.1%)** với `data/augment_features.json`.
  - Giải quyết thành công **6/7 lõi** mà TFT Academy trước đây bỏ sót:
    - `DA_18_SprykinAugment`: Tier B
    - `DA_BuildABud`: Tier C
    - `DA_CalculatedLoss`: Tier S
    - `DA_ComponentBuffet`: Tier A
    - `DA_ConstructACompanion`: Tier B
    - `DA_DoubleTrouble`: Tier B
  - Duy nhất `DA_18_InfernoTraitAugment` (Flame On) chưa được nguồn nào xếp, giữ nguyên trung tính 0.5 (không đoán).
  - Tỷ lệ lõi có bậc thực tế trong hệ thống nâng lên **253/254 (99.6%)**.
- **Tích hợp chuỗi ưu tiên (`CompositeProvider`)**:
  - Nối vào `src/knowledge/stats_provider.py` (`default_provider`):
    ```text
    CSV (số đo được) → TFT Academy (ý kiến chính) → MetaTFT (dự phòng) → Null
    ```
  - Cập nhật `config/settings.yaml` (`paths.augment_tiers_backup`) và `src/decision/advisor.py`.
  - Không trung bình cộng; nguồn xuất hiện trước sẽ thắng; giữ nguyên toàn vẹn chuỗi provenance (ví dụ: `expert-tierlist:MetaTFT (META Spencer)/patch=18.1d`).
- **Bộ kiểm thử (Test Suite)**:
  - Bổ sung 9 bài test unit offline (`tests/test_metatft.py`) kiểm tra parsing, format, client mock, và chuỗi ưu tiên dự phòng.
  - Toàn bộ test suite đạt **631/631 tests pass 100%**.

---

## 6. Nhiệm vụ 6: Tích Hợp Đội Hình Meta Song Song (TFT Academy & MetaTFT) (Đã hoàn thành ✅)

Mục tiêu: Xây dựng cơ chế dữ liệu đội hình meta hai nguồn song song tương tự như nguồn Lõi để kích hoạt cơ chế chọn bài phù hợp với lõi và ngược lại (2 chiều).

### Bối cảnh & Vấn đề giải quyết:
1. **Điểm mù dữ liệu Riot API:** Do Riot API ẩn trường `augments` trong match history Set 18, dữ liệu cào trực tiếp từ Riot API (`data/meta_comps.json`) có `best_augments = []`, khiến thành phần điểm `augment_score` (trọng số 0.12) của `CompSelector` hoàn toàn tê liệt.
2. **Giải pháp nguồn song song:**
   - **TFT Academy (Chính):** Cung cấp 53 đội hình meta hoàn chỉnh biên soạn bởi Dishsoap & Frodan. Có đầy đủ `core_units`, `core_items`, `earlyComp`, và đặc biệt là danh sách `best_augments` chuẩn Riot `apiName`.
   - **MetaTFT (Bổ trợ / Dự phòng):** Cung cấp 53 cụm K-means clustering phân tích từ **1.931.188 trận đấu thực tế** (`latest_cluster_info` & `comp_builds`) với cỡ mẫu `sample_n` thật và `avg_placement` đo lường được.

### Kết quả triển khai:
- **Module Client & Parser:**
  - `src/knowledge/tftacademy_comps.py`: Client và bộ parser cho endpoint `GET https://tftacademy.com/api/tierlist/comps?set=18`. Tự động ánh xạ 320 liên kết `best_augments`, đồ chuẩn `core_items`, tướng flex và form đầu trận `early_game`.
  - `src/knowledge/metatft_comps.py`: Client và bộ parser cho hai endpoint REST `latest_cluster_info` và `comp_builds`. Phân tách cụm, chuẩn hoá trait, gán `sample_n` và `avg_placement` thực tế.
  - `scripts/crawl_tftacademy_comps.py`: Tool CLI cào 53 đội hình ra `data/meta_comps.tftacademy.json`.
  - `scripts/crawl_metatft_comps.py`: Tool CLI cào 53 cụm ra `data/meta_comps.metatft.json`.
- **Cơ chế Nạp Kết Hợp Thông Minh (`CompDatabase.load_composite`):**
  - So khớp độ tương đồng Jaccard giữa tướng core của bài TFT Academy và tướng trong cụm MetaTFT (ngưỡng $\ge 40\%$).
  - **Làm giàu thực nghiệm (Enrichment):** 31 đội hình TFT Academy khớp với cụm MetaTFT được bổ sung cỡ mẫu thực tế (`sample_n > 0`) và `avg_placement` thực tế, trong khi vẫn bảo toàn 100% `best_augments` và mẹo chiến thuật của tuyển thủ.
  - **Bổ sung cụm độc lập (Append):** Bổ sung thêm các cụm bài đánh đặc thù chỉ có trên MetaTFT mà tuyển thủ chưa lên bài.
  - Tổng số đội hình nạp vào hệ thống: **78 đội hình**.
- **Cập nhật Thuật toán 2 Chiều (Lõi ↔ Bài đấu):**
  - **Chiều 1: Chọn bài đấu phù hợp với lõi (`CompSelector.augment_score`):**
    - Đã chuẩn hoá công thức: $\text{score} = \frac{|\text{best} \cap \text{have}|}{|\text{have}|}$. Tỉ lệ số lõi đang sở hữu thuộc danh sách lõi chuẩn của comp. Khi người chơi chốt lõi (ví dụ vòng 2-1), các bài đấu tận dụng tốt lõi này sẽ được nâng điểm rõ rệt.
  - **Chiều 2: Chọn lõi phù hợp với bài đấu (`AugmentAdvisor` / `BoardFitScorer`):**
    - Đánh giá tương thích theo trait kích hoạt trên bàn cờ (`state.active_traits`) và carry type suy ra từ trang bị ghép (`infer_carry_type`), kết hợp chất lượng meta cơ sở từ bảng tier ($w_1$).
- **Bộ Kiểm Thử (Test Suite):**
  - Bổ sung 14 unit test offline (`tests/test_tftacademy_comps.py` và `tests/test_metatft_comps.py`).
  - Bổ sung test kiểm thử công thức `augment_score` trong `tests/test_decision.py`.
  - Toàn bộ test suite dự án đạt **646/646 tests pass 100%**.


---

## 7. Việc Còn Lại Sau Khi Track B Hoàn Thành

> Track B đã đóng, nhưng **mọi con số nhận diện hiện có đều đo trên tập phát triển**. Mục này ghi lại những việc còn thiếu, xếp theo giá trị mang lại cho đồ án.

### Số đo hiện tại (để đối chiếu về sau)

`scripts/run_evaluation.py --with-augment`, 60 khung gán nhãn, 3 VOD phát triển:

| Thực thể | P | R | F1 | n | p50 ms | p95 ms |
|---|---|---|---|---|---|---|
| `augment` | 1,000 | 0,973 | **0,986** | 111 | 824,0 | 1103,1 |
| `stage` | 0,981 | 0,850 | **0,911** | 60 | 172,9 | 227,2 |
| `hp` | 0,945 | 0,867 | **0,904** | 60 | 158,9 | 190,8 |
| 5 cặp mập mờ | 1,000 | 1,000 | 1,000 | 5 | — | — |

`gold` / `level` / `xp` có $n = 0$ là **đúng**: thanh HUD dưới không hiển thị trên màn chọn augment.

### 7.1 Tập đánh giá tự quay — ưu tiên cao nhất

255 khung hiện dùng thuộc `role: development` trong `manifest.json` — **cùng bộ khung đã dùng để tinh chỉnh ngưỡng**. Vì thế không con số nào ở bảng trên được phép làm số liệu chính thức của SPEC §12.1.

Đây cũng là việc **rẻ nhất còn lại**: toàn bộ công cụ đã dựng xong. Quay 20–30 phút ván của chính tác giả → `scripts/extract_frames.py` → gán nhãn theo đúng khuôn `data/eval/frame_labels.json` → chạy lại. Xem `research/vanguard/testing-protocol.md` bước 3.

### 7.2 Đo độ trễ khi game đang chạy

Mọi con số latency trong repo đều đo trên **máy rảnh**. Đây là con số dễ gây bất ngờ nhất lúc demo:

- Đọc HUD 5 crop: **1,05–1,20 s** — gấp ~3,7× ngân sách ước tính 300 ms ban đầu.
- Gemini Vision: **3,10 / 3,14 / 3,16 s** (timeout đang đặt 12,0 s, ~4× headroom).

SPEC §12.1 yêu cầu đo **khi game đang chạy**; Unreal chiếm CPU/GPU nhiều hơn hẳn bản Hextech nên hai con số trên chắc chắn sẽ xấu đi.

### 7.3 Xác minh xuất xứ ROI `hp`

`tools/calibrate.py` hiện đặt `"hp": (1810, 265, 1860, 305)`. Bản kế hoạch ban đầu chỉ đưa ước lượng bằng mắt `(1785, 265, 1835, 305)` kèm ghi chú **bắt buộc đo lại**. Giá trị đang dùng lệch 25 px sang phải — có vẻ đã được đo lại, nhưng cần **xác nhận** chứ không suy đoán.

Liên quan trực tiếp: `hp` có recall 0,867, thấp thứ nhì. Nếu ROI chưa qua phương pháp Canny như các vùng khác thì đây là chỗ sinh ra phần lớn số ca trượt.

### 7.4 Recall mới là điểm yếu, không phải precision

Precision xấp xỉ 1,0 ở mọi thực thể, còn recall chạy 0,85–0,97. Đó **đúng như thiết kế**: các reader từ chối thay vì đoán bừa. Nhưng 15% số lần đọc `stage` trả về rỗng là cao, và `stage` là đầu vào của chi phí cạn lượt (`depletion cost`) trong chính sách reroll — đọc trượt `stage` làm lệch ngưỡng đổi thẻ.

Cần xem: đó là các khung **thật sự không đọc được** (chuyển cảnh, hiệu ứng đè) hay là một ngưỡng còn chỉnh được.

### 7.5 Tộc/hệ vẫn chưa đo và vẫn phụ thuộc mạng

`--entities traits` hiện **từ chối rõ ràng** thay vì im lặng trả rỗng — đó là toàn bộ cải thiện ở mảng này. Đọc tộc/hệ vẫn đi qua Gemini, tức là phụ thuộc mạng cho một trường cần dùng **ngoài** màn chọn augment nữa.

Hướng offline theo đúng SPEC §9.2 (template matching icon) cần tải **36 icon tộc/hệ** từ CommunityDragon — `data/cdragon_cache/` hiện chỉ có file JSON locale, không có ảnh.

### 7.6 Khả năng tái lập: `data/frames/` không nằm trong repo

`.gitignore` loại `data/frames/`, nên `data/eval/frame_labels.json` trỏ tới các file **không có trong bản clone**. Người khác clone về **không dựng lại được bảng §12.1** nếu không có VOD gốc.

Ba VOD nguồn nằm ở `downloads/*.mkv` (cũng bị ignore). Nếu chúng không được lưu trữ ở đâu đó thì toàn bộ ground truth trở thành không tái lập được — cần chốt phương án lưu VOD, hoặc ít nhất ghi lại URL + mốc thời gian đủ để tải lại.

## Related

- [vision/overview.md](vision/overview.md) — ba chân của tầng thị giác
- [vision/hud-reader.md](vision/hud-reader.md) · [vision/augment-reader.md](vision/augment-reader.md) · [vision/reroll-buttons.md](vision/reroll-buttons.md)
- [augment-reroll/evaluation.md](augment-reroll/evaluation.md) — phương pháp đánh giá và những gì chưa đo được
