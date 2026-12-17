# Nhật Ký Phát Triển

> Các liên kết tới `local_docs/` là ghi chép cá nhân, không nằm trong repo.

> Lịch sử dự án. Checkbox trong [`SPEC.md §7`](SPEC.md) đã lỗi thời ở vài chỗ.
> Kế hoạch hiện hành và việc tồn đọng giữa các phiên:
> [`local_docs/next-steps.md`](local_docs/next-steps.md).
>
> Cập nhật: **2026-12-17** · 2046 test xanh (+ 11 test JS ở `tests/js`). Mục 1–13 và "Dự kiến triển khai"
> viết lúc 2026-09-07, giữ làm lịch sử.

---

## Tổng quan

| | |
|---|---|
| **Track A** — lõi offline, không cần game | ✅ **Xong** |
| **Track B** — cần máy đang chạy TFT | ✅ Đường ống vision chạy trên VOD (09-09). Probe client standalone xong (10-13, 10-15), xem [mục 14](#14-probe-client-standalone-wgc-chạy-hud-chậm-khi-game-chạy). Tập tự quay đã có: 9 ván development có nhãn. Đọc HUD chỉ nhận dạng: 54 ms (máy rảnh). Vỏ live `run_live.py` đã có (mục 19–21) |
| Nút thắt hiện tại | Đã chạy `run_live.py` 3 ván thật (12-01), không dính Vanguard. Hai chỗ chậm của ván 3 (tộc/hệ ~2,5 s, thẻ nhiều bậc ~1,5 s) đã sửa trên video (12-02, mục 23); chưa có ván live để đo lại vì đã đổi set |

---

## Nhật ký theo mốc

| Ngày | Commit | Nội dung |
|---|---|---|
| 08-06 → 08-14 | `0efe27e`…`3d2dc8b` | SPEC v1→v2, báo cáo research đa ngôn ngữ |
| 08-29 → 08-31 | `c712ae8` | **Lõi Track A**: knowledge · scoring · advisor · eval harness · 155 test |
| 09-01 | `7f473c1` | Sửa bẫy `setData[0]` |
| 09-01 | `2ed54f4` | Tier 1 + Tier 3 của `local_docs/claude_feedback.md` |
| 09-01 | `a5a88a6` | Tài liệu hoá cảnh báo dữ liệu giả lập |
| 09-01 | `160fdf8` | Nạp key từ `.env` |
| 09-01 | `96dda89` | Tinh chỉnh đặc trưng bằng Gemini |
| 09-01 | `c3ddd6c` | Crawl đội hình meta thật; augment thì **không lấy được** |
| 09-02 | — | Nguồn tactics.tools + bảng tier do người xếp; **xác nhận augment tắc ở mọi nguồn** |
| 09-04 | — | Đánh giá rủi ro Vanguard (8 agent, EN+ZH+RU). Bịt 4 lỗ ở test read-only; chốt chụp theo cửa sổ; bỏ `WDA_EXCLUDEFROMCAPTURE` |
| 09-07 | `8044aac`…`61ad56b` | Capture VOD + quét khung; chính sách reroll tuần tự + Monte-Carlo; chặn nguồn giả lập; banner reroll trên overlay (mục 9–13) |
| 09-08 → 09-09 | `015a5de`…`cdd0a95` | Bảng tier TFT Academy + MetaTFT; reader nút reroll (105/105), HUD reader, Gemini augment reader; 60 khung gán nhãn. **Track B đóng** |
| 09-14 → 09-15 | `fb6e9b1`…`0b7371d` | Công thức trang bị, giá tướng; cơ chế Set 18 từ lolchess.gg; kinh tế Set 18 (chuỗi, thu nhập, XP); chọn đội hình theo archetype; báo dữ liệu cũ khi đổi patch; dữ liệu patch 18.2 |
| 09-16 → 09-19 | `fd6b54d`…`347f5d1` | Trình phát replay + live dùng chung lõi; gán nhãn và chấm bản ghi playtest; đọc máu, chuỗi, HUD mờ; gold/chuỗi/cấp đổi thứ hạng |
| 10-01 → 10-02 | `3549aa7`…`8237ae1` | Khoá khối theo ván cho tập đánh giá; bỏ đường placement từ Riot; đo khối lượng hoà điểm; runbook probe |
| 10-05 | `771689e`…`ba11239` | Audit bảng đặc trưng theo tag MetaTFT (`tempo`, `econ_value`, `trait_count_reward`); trang duyệt tay cục bộ |
| 10-08 | `410af32`…`e982018` | `categories` đa nhãn, `carry_type` both, `frontline`; `offer_rounds` từ datatft; pool reroll theo lượt chào; duyệt tay 254/254 |
| 10-11 → 10-12 | `463de63`…`4446f40` | Duyệt vòng 2 (47/47); áp nhãn tay vào bảng đặc trưng (122 dòng đổi) |
| 10-13 → 10-15 | `4153624`…`b2b7544` | Probe client standalone: dò cửa sổ, WGC, độ trễ HUD; kết quả ván đấu máy và ván Normal (mục 14) |
| 10-26 → 10-27 | `4cd3108`…`1849955` | ROI neo theo UI co giãn theo chiều cao (khung 16:10); nhãn `dat_01`; dữ liệu 18.5b, ghi đè từ client live → 258 lõi |
| 11-01 | `f12aa46`…`77ada9f` | Đọc HUD chỉ nhận dạng (1,1 s → 54 ms máy rảnh); Gemini trả theo schema |
| 11-04 → 11-06 | `a42bf67`…`7f51157` | Overlay kiểu Blitz trên video; chốt split development/held-out; 4 lỗi replay trên 6 ván dev (mục 15) |
| 11-10 | `790828f`…`a5c5424` | Bộ đọc thẻ hybrid (OCR trước, Gemini cho ô chưa chắc), replay mặc định hybrid; chấm mỗi video theo patch của nó; dữ liệu 18.6 |
| 11-13 → 11-14 | `fbb019c`…`a14b64a` | Duyệt lại 18.6, `econ_type`, nhãn hướng; gợi ý theo hướng (mục 16); đọc lõi đã chọn 15/15 (mục 17); hiện gợi ý theo hướng (mục 18); SPEC v4 |
| 11-14 → 11-16 | `c58e68d`…`9edabfb` | Vỏ live `run_live.py` (mục 19); màn chọn lõi đóng theo dấu hiệu, lõi Vận Mệnh (mục 20); live mặc định hybrid, đo indra-ocr 222/2/1 → loại (mục 21); log gắn nguồn + `tools/live_latency_report.py` |
| 12-01 | `2bfa3e2`…`35e4346` | 3 ván live trên máy test, không dính Vanguard; chỉ OCR dải tiêu đề thẻ, đọc tộc/hệ một lần mỗi màn, chốt thẻ khi tiêu đề đọc giống nhau hai khung (mục 22) |
| 12-02 | `9af1b00`…`f78a4f4` | Đọc bảng tộc/hệ theo dòng (ổn định 57% → 99%); chốt thẻ nhiều bậc từ tiêu đề theo vòng chào + bậc hiếm (65/74 không phải OCR cả thẻ); metric bắt reroll tính cả lần đọc sớm hơn nhãn (mục 23) |
| 12-03 → 12-04 | `ac621b8`…`d8a2e9c` | UI overlay/replay P0–P7 (giao diện sáng/tối); nhãn thẻ theo bản chất lõi (Fast 9 / Fast 8/9 / Reroll) |
| 12-08 → 12-10 | `154fb2d`…`b63358f` | Thiếu tiền theo hướng thay hướng `$`; form chuyên gia; nhãn `maris_01-08`; **replay web** thay PyQt làm bề mặt demo |
| 12-12 → 12-13 | `a0984f7`…`bb12cb5` | ItemFit chấm phần lệch khỏi đồ điển hình; **chỉ số chốt trước + chặn held-out** (`90a6449`); dev 27 màn; câu lý do tiếng Việt; luật Fast 9 theo nhịp |
| 12-14 → 12-16 | `8d98aa0`…`e52daa3` | Câu lý do theo kind + cổng tất định; thử Gemini diễn đạt (replay); ma trận kind × lõi; nhịp lên cấp theo hướng; audit chấm điểm câu 1–10; trang duyệt số lượng đồ |
| 12-17 | `d2d1e5b`…`84a906a` | Bảng tier 18.3 dựng từ Wayback; `item_fit` đọc bảng số lượng đồ đã duyệt |
| 12-17 | `c3e7f5b`…`5031870` | **Audit code trước đóng băng**: Tinh Linh Hoàn Tiền bỏ nhãn `trait` (dev bật 19 → **18/27**); lỗ đọc thiếu cấp/vàng; overlay bền hơn (stage bỏ phiếu); snapshot CDragon Set 18 vào git; câu mẫu ngắn (audit offline, tiếng/dòng 21,3 → 16,4), Gemini viết câu tắt; live đọc thẻ mặc định OCR; nhãn 6 ván held-out cũ (held-out đủ 19 ván / 57 màn, chưa chấm); admin hub khoá ghi + UI/UX + test JS; replay ẩn khớp/lệch cho held-out. Báo cáo: `local_docs/audit-code-2026-12-17.md`, `local_docs/admin-hub-audit-2026-12-17.md` |

---

## Đã làm

### Nền tảng dữ liệu

| Hạng mục | Kết quả |
|---|---|
| CDragon client | 6 cái bẫy im lặng thành assert runtime |
| Locale đầy đủ | `fetch_locale.py` → `data/cdragon_cache/` (en_us 23.6 MB + vi_vn 24.2 MB) |
| Bảng đặc trưng augment | 254/254, tầng 1 tất định + tầng 2 LLM (175 dòng tinh chỉnh) |
| Ánh xạ tên → `apiName` | `name_index.json` — 254 augment · 36 trait · 65 champion, VI + EN |
| Đội hình meta | **Đo thật** — 249 trận, 1988 participant, 12 đội hình |
| Đội hình meta (bên thứ ba) | tactics.tools — 456.572 ván, 12 đội hình, cỡ mẫu 819–46.091. Ghi ra **file riêng** |
| Stats unit/trait/item | tactics.tools — 74 unit · 91 trait · 131 item. **Chưa nối vào scoring engine** |
| Bảng tier augment | **Nguồn chính của w₁** (mục 13). Crawl TFT Academy + MetaTFT, 18.6; `ordinal_trust: 0.65` |
| Stats augment | ⚠️ **Không có** — mọi nguồn đo được đều đóng. w₁ chuyển sang tiên nghiệm chuyên gia (mục 13); bộ giả lập nay bị `default_provider` chặn |

### Thuật toán (trọng tâm đồ án)

5 thành phần điểm `w₁..w₅` (SPEC §3.5.4), mỗi cái trả `(score, reason)`. Trọng số nằm ở
`config/scoring_weights.yaml` để ablation tắt/bật được mà không sửa code.

Phụ trợ: comp selector · economy rules · item · position · contest score · LLM refinement
(khoá bằng `assert_order_preserved`, không được đổi thứ hạng).

### Đánh giá (SPEC §12)

Harness đủ 4 phương pháp — logger, P/R/F1, Spearman, **Brennan–Prediger S** (không phải Cohen's κ,
xem mục 8b), ablation. Số nhận diện và gợi ý đo trên nhãn playtest của 9 ván development (`scripts/eval_playtest.py`, `eval_held_augments.py`, `eval_plan_advice.py`).

Ngoại lệ: đối chứng phản thực cho chính sách reroll (mục 12) **chạy được ngay** ở cỡ mẫu tuỳ ý —
nó đo chính sách so với chính sách trên cùng hàm điểm nên không cần nhãn của người chơi.

### An toàn (SPEC §1.3)

`tests/test_readonly_invariant.py` quét AST toàn bộ `src/`, `scripts/`, `tools/`. Hotkey đi qua
`RegisterHotKey` + Qt native event filter — **không** `WH_KEYBOARD_LL`, không cần admin.

---

## Phát hiện đã đổi kế hoạch

Bốn thứ chỉ lộ ra khi chạy thật, không phải khi đọc tài liệu.

### 1. `setData[0]` không phải Set 18

Locale đầy đủ có **35 khối `setData`** không theo thứ tự; khối đầu là `TFTSet14`, còn khối Set 18
có `name = "Set10"`. Lấy nhầm thì bảng trait thành của Set 14, `trait_affinity` rỗng sạch,
`BoardFit` trung tính cho **mọi** augment — **hỏng hoàn toàn im lặng**.

> Fixture trimmed chỉ giữ một khối, nên bug này xanh hết test cho đến ngày gặp file thật.
> **Bài học**: fixture là tập con có thể giấu cái bẫy nằm ở *hình dạng* dữ liệu.

### 2. Riot đã gỡ trường `augments` — và không nguồn nào khác lấp được

Participant Set 18 của `tft-match-v1` **không còn `augments`**; cả payload không có chuỗi
`"augment"` nào (kiểm tra 3 trận ranked, vn2).

SPEC §3.4.2 gọi `RiotApiProvider` là *"bảo vệ tốt nhất trước hội đồng"* cho stats augment.
**Đường đó đã đóng** — không do rate limit hay công sức. Đã sửa SPEC thay vì để nó treo.

Nhưng `units` / `traits` / `placement` còn nguyên → **đội hình meta đo thật được**. Đó là lý do
`meta_comps.json` là thật còn `augment_stats.csv` vẫn giả.

**Kiểm chứng ngoài (09-02).** tactics.tools có sẵn bốn trường augment và **cả bốn đều rỗng** ở mọi
rank group, kể cả nhóm `all` với 1.752.735 ván. datatft nhúng bảng tier **hardcode trong bundle JS**
do ba người chơi xếp; tftacademy chỉ có S/A/B/C, không con số nào. Nghĩa là câu trả lời cho hội đồng
đổi từ *"chúng tôi không crawl được"* thành *"trang thống kê công khai lớn nhất cũng không có"* —
mạnh hơn hẳn. `augment_row_count()` đo lại điều này sau mỗi lần crawl.

### 3. `gemini-2.5-flash-lite` đã bị gỡ

API trả 404 kèm chỉ dẫn dùng `gemini-3.5-flash-lite`. Trước đó handler chỉ in tên kiểu lỗi nên
nuốt mất câu này — giờ in cả nội dung.

### 4. LLM phá dữ liệu đúng nếu không chặn

```
trait_affinity: ['DA_Riftbeast18'] -> []
item_grants:    ['AnyComponent'] -> ['component','component',...]
```

Hai trường đó chứa apiName suy từ dữ liệu có cấu trúc; LLM không thể biết chuỗi đó là gì.
**Nguyên tắc rút ra**: LLM chỉ được dùng cho phần *phán đoán đọc từ văn bản*; phần *định danh*
luôn lấy từ dữ liệu có cấu trúc.

### 5. Riot Champion Roles: cơ chế có sẵn nhưng Set 18 bị rỗng 63/65 tướng

Riot có trường `role` phân loại tướng (`ADCarry`, `APCaster`, `ADFighter`, `APTank`,...). Đo đạc
Set 14–17: **74/88** tướng có role đầy đủ. Nhưng ở **Set 18 live**: chỉ có **11/91** thực thể có
role (9 quái PvE/dummy, 2 tướng chơi được là `Kobuko` và `Alune`; 63 tướng còn lại là `None`).

- **Hiện tại**: Vẫn ưu tiên suy luận carry type từ trang bị (`infer_carry_type`), vì trang bị phản
  ánh đúng ý đồ thực tế của người chơi.
- **Sẵn sàng cho tương lai**: Đã thêm thuộc tính `Champion.role` vào data model và cơ chế fallback
  trong `infer_carry_type` để tự động kích hoạt ngay khi Riot đồng bộ dữ liệu Set 18 vào CDragon.

---

### 6. Test read-only gọi đúng tên mối nguy nhưng lại không chặn nó

`SPEC §1.3` gọi `WH_KEYBOARD_LL` là *"đúng loại hành vi anti-cheat heuristics để ý"*. Nhưng
`tests/test_readonly_invariant.py` **không có** `SetWindowsHookEx` trong danh sách cấm, và chỉ cấm các
hàm *gửi input* của `keyboard` chứ không cấm cả module. Nghĩa là:

```python
import keyboard                      # qua
keyboard.add_hotkey('f1', ...)       # qua — mà nó cài WH_KEYBOARD_LL thật
```

vẫn xanh hết 333 test. Hàng rào an toàn có lỗ ngay chỗ tài liệu chỉ tay vào.

> **Bài học**: một bất biến được "thi hành bằng test" chỉ mạnh bằng đúng danh sách trong test đó.
> Viết ra mối nguy ở tài liệu và cấm nó trong code là **hai việc khác nhau** — dễ tưởng đã làm cả hai
> khi mới làm một. Giờ mỗi ký hiệu mới đều có test riêng chứng minh scanner bắt được, chứ không chỉ nằm
> trong `frozenset`.

Cũng đã bịt: file `.py` ở gốc repo không được quét (entry point tương lai kiểu `main.py` sẽ lọt), và
giới hạn `getattr` động giờ được ghi thành test tài liệu hoá thay vì để người sau tưởng không có.

### 7. Vanguard không phải mối lo chính — nhưng lý do thì đã đổi

Đánh giá lại toàn diện (8 agent, EN+ZH+RU): [`local_docs/research/vanguard/`](local_docs/research/vanguard/overview.md).
Ba điều làm đổi thiết kế:

- **Nguồn Riot chính chủ mà pass trước bỏ sót.** [Vanguard FAQ for Third Party
  Applications](https://www.riotgames.com/en/DevRel/vanguard-faq): *"Overlays… should continue to
  function"*, *"External tools reading memory will no longer work"*, *"There is absolutely no allow list
  for Vanguard."* Đây là bằng chứng mạnh nhất cho dự án và nó **đã nằm sẵn trên web** suốt thời gian qua.
- **`vgk.sys` có hook ngay tại syscall ta định dùng.** `NtGdiDdDDIOutputDuplGetFrameInfo` (Desktop
  Duplication) và `NtUserGetWindowDisplayAffinity`. Người RE **chưa mở ra xem hook làm gì**. Không phải
  bằng chứng bị phát hiện — nhưng đủ để đổi câu nói từ *"không có bằng chứng"* thành *"Vanguard ngồi
  ngay đó và chưa ai nhìn vào"*.
- **Riot xác nhận họ chụp vùng client, để tìm ESP.** Tuyên bố 05-2024. Ta chạy borderless, overlay nằm
  trong đúng vùng đó. Đây là vector rủi ro trực tiếp nhất tìm được — và nó không nằm ở nội tại driver
  mà ở một câu Riot nói công khai.

Hai hàng trong `local_docs/research/vanguard-risk.md` bị **nói quá** và đã sửa: overlay style và DXGI đều từng ghi
"Confirmed" trong khi thực tế chỉ là *chưa có bằng chứng*, và pass trước tìm nhầm loại tài liệu —
tìm **blocking list** trong khi thứ cần tìm là **enumeration heuristic**.

> **Bài học**: tìm không thấy ở đúng một loại nguồn không có nghĩa là không tồn tại. Ghi rõ *đã tìm ở
> đâu*, để lần sau biết chỗ nào chưa tìm.

---

### 8. Ba lỗi trong bộ đánh giá — đều thổi phồng kết quả theo hướng có lợi

Phát hiện 2026-09-06 khi rà `src/eval/` trước lúc đưa dữ liệu thật vào. Cả ba đều **chưa từng
làm test đỏ**, vì chưa có dataset nào chạy qua chúng.

**8a. `export_scenarios` giấu khoá nhưng không giấu thứ tự.** Bản xuất cho chuyên gia ghi
`candidates = list(scenario.ranking)` — tức giữ **đúng thứ tự advisor đã xếp**, nên lựa chọn số 1
của advisor luôn nằm đầu danh sách. Docstring của chính hàm đó viết giấu xếp hạng là *"yêu cầu
phương pháp, không phải tuỳ chọn"*.

> Test `test_export_hides_advisor_ranking_to_avoid_anchoring` chỉ assert khoá `"ranking"` vắng
> mặt, nên nó **xanh trong khi lỗi còn nguyên** — cùng loại thất bại với [mục 6](#6-test-read-only-gọi-đúng-tên-mối-nguy-nhưng-lại-không-chặn-nó).
> **Bài học lặp lại**: test phải kiểm chứng *tính chất*, không phải *hình dạng bề mặt* của nó.

Đã sửa: xáo trộn tất định theo `scenario_id`, ghi kèm `candidate_seed` để tái lập.

**8b. Cohen's kappa tính sai đồng thuận kỳ vọng — và sai theo hướng thổi phồng.** Kappa gộp mọi
`apiName` vào **một** không gian nhãn chung, nhưng mỗi tình huống chào **ba augment khác nhau**,
gần như rời nhau. Với n = 18, mỗi nhãn chỉ còn tần suất ~1/18 nên `p_e ≈ 0.055` thay vì 1/3.

| p_o | Công thức cũ | Đúng |
|---|---|---|
| 0.60 | κ = **0.577** → *"khá"* | S = **0.40** → *"trung bình"* |

Docstring cũ đã nói đúng ý định — *"với 3 lựa chọn, đoán bừa đã trúng 33% rồi"* — nhưng cái được
cài đặt lại không làm điều đó. Đã thay bằng **Brennan–Prediger S** (`p_e` = trung bình của `1/kᵢ`),
đúng bằng con số docstring hứa.

**8c. `permutation_p_value` hoán vị tự do trên dữ liệu có cụm.** `final_placement` là đại lượng
của **một ván**: ba quyết định trong cùng ván mang đúng một giá trị Y. 18 scenario vì thế là
**6 cụm**, không phải 18 quan sát độc lập. Hoán vị tự do dựng nên phân phối null hẹp hơn thật →
p-value **dễ dãi**, tức là có thể bịa ra ý nghĩa thống kê không tồn tại.

Đo trên fixture 6 ván: `p_tự_do = 0.0005` vs `p_theo_khối = 0.0020` — **gấp 4 lần**. `rho` không đổi.

Đã sửa: thêm `Scenario.game_id` (**schema 1 → 2**, file cũ vẫn đọc được), hoán vị theo khối cấp ván.
Thiếu `game_id` thì `n_games = None` và `report()` **in cảnh báo** thay vì lặng lẽ coi là độc lập.

**8d (kèm theo). Cỡ mẫu nhỏ thì không được in nhận định bậc.** Với n = 18, KTC 95% của S là
`[0.167, 0.833]` — trải từ *"không đáng kể"* đến *"rất cao"*. `report()` giờ chỉ in bậc
Landis–Koch khi khoảng tin cậy nằm gọn trong **một** bậc; ngược lại in `CHUA KET LUAN DUOC`.

> Cả ba lỗi đều lệch **cùng một hướng**: làm kết quả trông tốt hơn thực tế. Không có lỗi nào
> lệch ngược lại. Đó là dấu hiệu nên rà tiếp phần còn lại của `src/eval/` với cùng thái độ.

Test: 341 → **353** (12 test mới, trong đó có test hồi quy cho đúng ba lỗi trên).

### 9. VOD giải tỏa Track B một phần — và bảng toạ độ SPEC §3.1 đúng là đã chết

Ngày 2026-09-06 nhận được VOD 5h03 của YBY1 (RRQ) đánh 6 ván giải APAC TPC 1, stream cá nhân,
1920×1080@60, H.264 Main 3,74 Mbps. Đây là **frame Set 18 thật đầu tiên** dự án có.

**Vai trò: tập PHÁT TRIỂN, không phải tập đánh giá.** [`local_docs/research/vanguard/testing-protocol.md`](local_docs/research/vanguard/testing-protocol.md)
bước 3 đã chốt tập cho §12.1 là bản ghi **tự quay**. Lấy chính VOD này vừa để đo ROI, chỉnh
ngưỡng, vừa để báo cáo P/R/F1 thì con số đó đo "đã vặn bao nhiêu núm", không đo độ chính xác
nhận diện — và giữ lại một ván làm held-out **không** cứu được, vì cả 6 ván dùng chung một bộ
toạ độ ROI, đúng thứ dễ sai nhất. `timeline.json` ghi sẵn `role: development`.

**Đo được gì.**

| Hạng mục | Kết quả |
|---|---|
| Toàn màn hình khi chơi | ✅ 1920×1080 — chỉ **sảnh chờ** mới ở chế độ cửa sổ. Không gian toạ độ SPEC dùng được |
| Bảng ROI SPEC §3.1 | ❌ **Sai thật** cho Set 18. Bảng panel tộc thực tế `y 258..792`, không phải `200..700` |
| Va chạm overlay | ⚠️ Khung chat với tới `x=890`, ô stage ở `x 768..815` → **chat che ô stage** không lường trước được |
| Ranked API back-fill | ❌ Sảnh là `ĐTCL Tiêu Chuẩn Tùy Chỉnh` — trận tuỳ chỉnh **không lên `tft-match-v1`**. §12.0 nói back-fill `final_placement` từ Riot API; đường đó **không tồn tại** với VOD giải. Chỉ còn đọc từ màn kết trận |
| GOP | 1,000s (18.224 I-frame). Nhưng PTS thật **lệch tới 0,5s** so với giả định 1 giây — phải đối chiếu ffprobe, không được suy ra |

**Phân đoạn ván: đi đường vòng lại đúng hơn.** Ảnh mẫu chụp màn kết trận hoá ra khớp với **cả**
màn sảnh chờ — ở 128×72 thì cả hai đều là "cửa sổ client trên nền desktop". Ban đầu tưởng nhầm,
nhưng đó mới là tín hiệu ổn định hơn vì nó **không phụ thuộc hình vẽ riêng từng ván**. Nghịch đảo
lại: đoạn nào *không* khớp là đang toàn màn hình, tức đang trong trận.

Kết quả: **đúng 6 ván**, dài 33,3–38,1 phút. Đã kiểm mắt ranh giới ván 1 (t=410 sảnh → t=440 màn
loading → t=2620 trong trận → t=2660 desktop).

**Set 18 CÓ màn chọn augment.** Điều này cần nói rõ vì [mục 2](#2-riot-đã-gỡ-trường-augments--và-không-nguồn-nào-khác-lấp-được)
dễ bị đọc thành "Set 18 bỏ augment": không phải. Màn `Chọn Một` vẫn còn, ba thẻ, có nút reroll
riêng từng thẻ, tên + mô tả tiếng Việt **đọc được** (vd `Nhân Bản`, `Cắm Rễ Phân Tán`, `Bừa Bộn`).
Riot chỉ gỡ **trường dữ liệu** khỏi API, không gỡ cơ chế. Đây đúng là thứ `NameIndex.resolve()`
cần.

Dò bằng tương quan chéo (ngưỡng 0,85, gộp 45s): **18 sự kiện, đều tăm tắp 3 mỗi ván** — khớp
đúng giả định của SPEC §12. Kiểm chéo này giờ là một bước trong `scan_vod.py`, in bảng và kêu
lên khi lệch.

**Đã trích:** 90 ảnh PNG (5 ảnh/sự kiện, 214 MB) + crop ROI + manifest. 18/18 sự kiện có ít nhất
một ảnh đã lật bài đọc được — lấy 2 ảnh/sự kiện thì trượt vài cái, vì người chơi chuyên nghiệp
bấm rất nhanh (có sự kiện chỉ dài 1 giây).

**Còn thiếu để có `Scenario` thật:** tầng nhận diện (`augment_reader` qua Gemini Vision theo
§9.3), đọc `player_pick`, đọc `final_placement` từ màn kết trận. Và cỡ mẫu: 18 quyết định là
**6 cụm độc lập** — xem [mục 8c](#8-ba-lỗi-trong-bộ-đánh-giá--đều-thổi-phồng-kết-quả-theo-hướng-có-lợi).

### 10. RapidOCR PP-OCRv6 **không đọc được tiếng Việt có dấu** — và bitrate thì vô can

Đo ngày 2026-09-07 khi trả lời câu hỏi "3,74 Mbps có đủ cho OCR không". Câu trả lời hoá ra
không nằm ở bitrate.

**Bằng chứng quyết định: charset của chính model.** `PP-OCRv6_rec_small.onnx` nhúng bảng ký tự
trong metadata (`character`, 18.709 ký tự). Đối chiếu:

| Lớp ký tự | Có trong charset |
|---|---|
| Nguyên âm biến đổi `ăâêôơưđ` | **7/7** ✅ |
| Thanh điệu đơn `àáảãạ…` | **14/25** — thiếu *toàn bộ* dạng hỏi (`ả`) và nặng (`ạ`) |
| **Chồng tầng** `ắ ầ ễ ộ ừ…` | **2/35** ❌ |

Model **không thể sinh ra** 33/35 ký tự chồng tầng. Mà **82% trong 254 tên augment Set 18**
chứa ít nhất một ký tự như vậy (`data/name_index.json`).

**Đối chứng loại trừ nén.** Render chữ **sạch, không nén**, cỡ 18→96px, rồi cho OCR đọc:
`0/5` tên đúng ở **mọi** cỡ chữ. Ở 96px vẫn ra `Nhân Bån` (thay `Nhân Bản`) và `Ba Bn`
(thay `Bừa Bộn`). Vậy đây **không phải** vấn đề độ phân giải, cũng không phải vấn đề nén.

**Còn chữ số thì bitrate thừa sức.** Trên chính VOD 3,74 Mbps:

| Vùng | Kết quả |
|---|---|
| `gold` | **42/43 = 98%** khung *có thanh HUD hiện* đọc đúng (57/57 ở lần đo đầu) |
| `xp` | đọc đúng `10/60` ở mọi mức phóng |
| `stage` | thô thì trượt; **Otsu → 3/3 đúng**. Đây là vấn đề tương phản (chữ kem trên nền lam), không phải nén |
| `level` | ra `Cp 7` — mất `ấ`, nhưng **con số 7 vẫn đúng**, đủ dùng |

> Khung "trượt" khi lấy mẫu ngẫu nhiên hầu hết là khung **không có thanh HUD** (vòng carousel,
> đang xem board người khác, màn loading) — kiểm bằng mắt 12/12 khung trượt. Đừng tính chúng
> vào tỉ lệ lỗi OCR.

**Hệ quả với SPEC.**
- §9.3 chọn Gemini Vision làm **primary** cho augment: quyết định này giờ có bằng chứng định
  lượng, không chỉ là lập luận về sprite trùng.
- `local_docs/research/vision-stack/ocr.md` chọn PP-OCRv6 vì *"model duy nhất có `vi` trong danh sách ngôn
  ngữ"*. Có `vi` trong danh sách **không đồng nghĩa** với đọc được dấu tiếng Việt. RapidOCR
  **không phải fallback** cho tên augment — nó là **không dùng được** cho việc đó.
- RapidOCR vẫn tốt cho `gold`/`xp`/`stage`/`level` (chữ số). Giữ lại đúng phạm vi đó.
- Cần thêm bước tiền xử lý **Otsu** trước khi OCR các ô số nhỏ — rẻ và biến `stage` từ trượt
  thành 3/3.

**Chroma 4:2:0 không ảnh hưởng tới bậc augment.** Bậc mã hoá bằng **màu icon** (vàng vs bạc),
không phải viền mảnh. Đo trên vùng icon: lệch chroma của nhóm vàng 73,6–80,4; nhóm bạc 6,7–13,7
→ **khoảng cách +59,9**. Hạ chroma thêm 32 lần nữa vẫn còn cách +32. Không có rủi ro nào ở đây.
(Chỉ quan sát được hai bậc vàng/bạc trong mẫu; chưa gặp prismatic.)

Công cụ: [`scripts/qualify_vod.py`](scripts/qualify_vod.py) đóng các ngưỡng này thành cổng kiểm
tự động cho VOD tiếp theo.

### 11. Rà soát tầng ingestion: 15 lỗi, trong đó 2 lỗi **im lặng báo ĐẠT**

Rà 2026-09-07 trên `scripts/{qualify_vod,scan_vod,extract_frames}.py`, `src/capture/*`,
`tools/calibrate.py`. Mọi lỗi dưới đây đều đã sửa kèm test hồi quy. **405 → 501 test.**

#### Hai lỗi nguy hiểm nhất: cổng kiểm tra báo ĐẠT *vì* nó không kiểm được gì

**11a. `all([])` là `True`.** Mục "không viền đen" viết `all(c == want for c in crops if c)`.
Khi ffmpeg không chạy được thì cả ba lần dò trả `None`, biểu thức thành `all([])` → **True**.
Nghĩa là **một máy không cài ffmpeg sẽ báo "không viền đen: ĐẠT"**. Cổng chất lượng cho kết quả
tốt nhất đúng vào lúc nó mù hoàn toàn.

> Sửa: `letterbox_check` phân biệt *không đo được* với *đo được và sạch*. Thiếu dữ liệu ⇒ HỎNG,
> kèm lý do. Đo được 2/3 mốc cũng là HỎNG — đừng đoán nốt mốc còn lại.

**11b. `_cropdetect` không bắt `FileNotFoundError`.** Thiếu ffmpeg ⇒ traceback thô, và thông báo
nói về "file không tìm thấy" khiến người đọc tưởng là nói về file **video**.

#### Lỗi làm đánh trượt oan mọi bản tải VP9

**11c. WebM/VP9 không khai báo `bit_rate` ở mức stream.** Đo thật trên một file vp9: `streams[0]`
chỉ có `codec_name` và `avg_frame_rate`; bitrate chỉ có ở `format`. Bản cũ đọc mỗi stream ⇒
`0.0000 bpp` ⇒ **trượt**. Mà VP9/AV1 lại đúng là định dạng [mục 10](#10-rapidocr-pp-ocrv6-không-đọc-được-tiếng-việt-có-dấu--và-bitrate-thì-vô-can)
khuyên dùng — tức là cổng kiểm sẽ loại đúng những VOD tốt nhất.

> Sửa: `stream` → `format` → tự tính `size×8/duration`, và **ghi rõ nguồn** trong báo cáo.

#### Lỗi im lặng theo schema thư viện

**11d. `getattr(out, "txts", None)` đọc thẳng một schema.** `requirements.txt` ghim
`rapidocr>=3.9.2` **không chặn trên**. Bản 3.x trả `RapidOCROutput.txts`; bản 1.x/2.x trả tuple
`(result, elapse)`. Đọc thẳng một kiểu thì khi thư viện đổi schema, kết quả thành **rỗng im lặng**
— không lỗi, chỉ là tỉ lệ nhận diện tụt về 0 mà không ai biết vì sao.

> Thêm bẫy: `bool(RapidOCROutput)` là **False** khi không có chữ, nên `if out:` bỏ qua cả trường
> hợp hợp lệ. Sửa: `src/vision/preprocess.ocr_texts()` chịu được 7 dạng đầu ra đã biết.

#### Còn lại

| # | Chỗ | Vấn đề |
|---|---|---|
| 11e | `video_source._run` | `FileNotFoundError` khi thiếu ffmpeg → thông báo sai đối tượng |
| 11f | `video_source.meta` | File rác / chỉ có âm thanh → lỗi ffprobe thô, không nói được gì |
| 11g | `video_source.video_id` | Tên `"[]"` cho ra `""` → **mọi VOD đổ chung một thư mục** |
| 11h | `frame_source.format_ref` | Mốc âm cho ra `-1:59:59` — chuỗi *trông* hợp lệ, dẫn người đọc tới sai chỗ |
| 11i | `video_source._parse_fps` | `"60"` (không có dấu `/`) → `0.0` |
| 11j | `regions.to_pixels` | Vùng tỉ lệ nhỏ làm tròn về 0px → crop rỗng → cv2 ném lỗi khó hiểu ở tận sau |
| 11k | `regions.load` | YAML hỏng / thiếu khoá → `TypeError` trần, không nói vùng nào sai |
| 11l | `scan_vod.cmd_detect` | Chỉ kiểm `thumbs.npy`, không kiểm `times.npy`; lệch độ dài không ai bắt |
| 11m | `scan_vod` | Ảnh mẫu ở mốc ngoài video → `argmin` lặng lẽ lấy khung đầu/cuối |
| 11n | `extract_frames._rel` | `relative_to` **ném** khi `--out-dir` nằm ngoài repo — sập sau khi đã ghi file |
| 11o | `extract_frames`, `calibrate` | Bỏ qua giá trị trả về của `cv2.imwrite` → đĩa đầy = mất ảnh im lặng |

#### Tách phần dùng lại

Otsu + phóng to 6× (thứ biến `stage` từ trượt thành 3/3) đang nằm cứng trong `qualify_vod.py`.
Đã tách ra **`src/vision/preprocess.py`**: `binarize_for_ocr`, `hud_bar_present`, `ocr_texts`,
`ocr_join`, `has_digit` — mọi HUD reader về sau dùng chung một đường.

#### Một lưu ý cho người viết test sau

Nạp script bằng `importlib` mà script có `@dataclass` thì **phải** đăng ký vào `sys.modules`
*trước* `exec_module`: `dataclasses` tra cứu `sys.modules[cls.__module__]` và sẽ ném
`AttributeError: 'NoneType' object has no attribute '__dict__'`.

### 12. Chính sách reroll augment: bài toán dừng tối ưu, và ba con số suýt sai

Set 18 cho **mỗi ô augment một nút đổi riêng** — đã đối chiếu trên frame VOD thật
(`s7h-jHMpFmQ`, chặng 3-2): ba nút riêng, ba thẻ **cùng một bậc**, và **không có bộ đếm số**
nào trên màn hình. Điều cuối quyết định kiến trúc: số lượt còn lại phải được **truyền vào**,
không suy ra được từ một khung hình.

Toàn bộ phần "optimal stopping" sụp xuống còn **một phép so sánh** `g(R) − c > B`. Ba định lý
(đổi ô tệ nhất; đổi miễn phí thì trội hơn yếu; vùng dừng liên thông nên luật một bước là luật
tối ưu) nằm ở [docs/augment-reroll/](docs/augment-reroll/overview.md). Hệ quả: mọi độ khó thật
nằm ở hàm `Score`, **không** ở luật dừng.

**Ba chỗ suýt sai, đều bị phép đo bắt được:**

**(a) Bảng `c` lệch thang đo ~10×.** Các số 0,08 / 0,01 được đặt ra mà chưa đối chiếu với
thang đo thật của `Score`. Đo ra: `sd(Score)` trên một bậc chỉ **~0,05**, và tích phân đuôi
với thẻ dẫn đầu thực tế chỉ 0,002–0,009. Đọc bảng như **tuyệt đối** thì mọi ô đều lớn hơn mọi
lợi ích có thể có → **không bao giờ đổi thẻ**, trái hẳn ý đồ. Đọc như **bội của σ** thì đúng
những con số ấy lại rơi vào chỗ: gold dừng ở ~q97 (gần như luôn đổi), prismatic 2-1 dừng ở
~q85 (dừng khi đã có thẻ mạnh). Thêm `cost_unit: sigma`; nhờ vậy bảng **không phải hiệu chỉnh
lại** khi số liệu thật thay cho `MOCK-NOT-REAL`.

**(b) `evidence` suýt chặn hành động.** Bản thiết kế đầu định: số liệu chưa đáng tin thì
không phát ngưỡng, lui về xếp hạng thuần. Sai. `B` và `F_S` cùng sinh từ **một** hàm điểm,
nên phép so sánh giữa chúng **bất biến qua mọi hiệu chỉnh đơn điệu** — nó vẫn đúng khi `Base`
trung tính ở cả 254 augment. Từ chối trả lời là vứt đi một so sánh hợp lệ chỉ vì thiếu một
phép hiệu chuẩn tuyệt đối. Giờ `evidence` hạ giọng *câu chữ*, không hạ *hành động*.
Kèm theo: bộ số giả lập bịa `sample_n > 200` nên `is_evidence` trả True cho nó — phải nhìn
thêm tên nguồn (`is_fabricated`).

**(c) Vét hết lượt đổi KHÔNG hơn gì không đổi lần nào.** Đo n = 20.000: `exhaust_all`
+0,00010 với KTC ôm lấy 0. Lượt thứ ba bắt buộc đổi chính ô đang giữ thẻ tốt nhất, nên nó trả
lại gần hết phần lợi của hai lượt đầu. Chính sách tuần tự: **+0,01791** (gold), lấy được
**89,6%** khoảng cách tới trần biết trước.

**Còn một bẫy nhỏ đáng ghi:** nhánh tailoring chạy hai lần ra số **giống hệt nhau** vì trạng
thái thử dùng tên trait của set cũ (`Ravager`) — không khớp augment Set 18 nào. Hai kết quả
giống hệt là dấu hiệu của **nhánh chết**, không phải tham số vô hại. Với trait thật
(`DA_Primal18`): β=1 đổi 2,36 lần vs β=0 đổi 2,22 — đúng hướng đã dự đoán. Nhưng chỉ **20/254**
augment có `trait_affinity` (19 trong đó là gold), nên tailoring gần như không chạm silver và
prismatic.

Độ trễ: dựng pool 1,77 ms p95 (bậc lớn nhất), mỗi quyết định 0,014 ms p95 — **không cần** viết
lại bằng NumPy. Chấm cả 254 augment là 12,24 ms p95, vỡ ngân sách; luôn lọc theo bậc trước.

`ScenarioLogger` lên **schema 3** (thêm `reroll`). 501 → **575 test**.

### 13. w₁ chuyển sang tiên nghiệm chuyên gia — và cái bẫy khiến nó suýt vô hiệu

Chốt hướng: **bỏ hẳn** việc đi tìm số liệu placement thô. Không còn nguồn đo được nào (mục 2),
nên w₁ đứng trên **bảng tier do người chơi giỏi xếp**, với `ordinal_trust` nâng **0,35 → 0,65**.

**Cái bẫy — thả bảng tier vào repo cũng không đổi được gì.** `default_provider` xếp CSV → tier →
Null, và `CompositeProvider` trả về nguồn ĐẦU TIÊN có augment đó. Bộ số giả lập bịa sẵn
`sample_n > 200` nên `is_evidence` trả **True** cho nó, và nó phủ đủ **254/254** augment. Kết quả:
`ExpertTierListProvider` **không bao giờ được hỏi tới**, ở bất kỳ augment nào. Đo trực tiếp:

```
có mock CSV:  DA_18_BigGrabBag  source=MOCK-NOT-REAL            tier=-  is_ordinal=False
bỏ mock CSV:  DA_18_BigGrabBag  source=expert-tierlist:.../18.1 tier=S  is_ordinal=True
```

Không có gì báo. Test cũ chỉ hỏi *"file có tồn tại không"*, nên nó vẫn xanh.

Đã sửa: `default_provider(..., allow_fabricated=False)` là **mặc định** — dòng nào tự khai báo là
giả thì bị bỏ ngay lúc nạp; cả file đều giả thì nguồn đó không được tính là một nguồn. Công tắc,
không phải xoá file: `build_mock_stats.py` vẫn có lý do tồn tại.

> **Bài học**: `is_evidence` chỉ nhìn `sample_n`. Một con số bịa vẫn qua được cổng đó. Khi phải
> **xếp hạng các nguồn với nhau** thì phải nhìn cả `source` — nếu không, một cái giả sẽ thắng một
> ý kiến có người ký tên.

**Một phát biểu phải nói cho đúng.** Bảng tier được chọn vì **không còn nguồn đo được**, không phải
vì nó *ưu việt hơn* placement thô. Nhiễu kỹ năng (kiểu `Cruel Pact` bị dìm placement vì người chơi
kém hay lấy) là có thật, nhưng cách xử lý chuẩn là **lọc theo nhóm rank**, không phải bỏ phép đo.
Nói quá tay ở đây thì không bảo vệ được trước hội đồng. Vì thế `is_ordinal` / `is_evidence` giữ
nguyên, và `ordinal_trust` **không** đặt 1,0.

**Nguy cơ tự xác nhận ở §12.3.** Nếu w₁ *là* bảng tier của cao thủ mà §12.3 lại nhờ cao thủ đánh
giá advisor, thì một phần đồng thuận là **tạo ra sẵn**. Luận điểm chính chuyển sang dòng
`only("base")` của §12.4 — *"ngữ cảnh bàn cờ có đánh bại một bảng tier chuyên nghiệp không"* — vì
nó miễn nhiễm với vấn đề này, và vì lần đầu tiên nó là một câu hỏi thật thay vì *"context có hơn
nhiễu giả lập không"*.

Đo được: có bảng tier thì σ bậc gold 0,0546 → 0,0590 và `evidence` chuyển `uncalibrated` → `ordinal`;
`c` **tự co giãn** theo σ nên không phải hiệu chỉnh tay. 573 → **579 test**.

⏳ **Đang chờ**: `data/augment_tiers.json` chưa tồn tại. Đường ống xong, thiếu dữ liệu — xem
[docs/expert-prior/ingestion.md](docs/expert-prior/ingestion.md). *(Đã nạp 2026-09-15: TFT Academy,
patch 18.2, 246 lõi.)*

### 14. Probe client standalone: WGC chạy, HUD chậm khi game chạy

Client TFT standalone: cửa sổ `'TFT  '`, lớp `UnrealWindow`, borderless 1920×1080. Probe phải dò
cửa sổ bằng liệt kê (`bd6e3bf`) và gắn thread vào desktop `Default` khi chạy trong shell sandbox
(`33200ed`). Kết quả ở `data/live_probe/20261013_*`, `20261015_*`.

| Mục | Kết quả |
|---|---|
| WGC | Không hộp thoại, không viền vàng, ~49,9 fps, khung đầu 0,4–0,9 s |
| HUD ván Normal, máy rảnh (10-13) | Đúng cả 7 trường, ~1,1 s |
| Màn chọn lõi ván đấu máy (10-13) | Nút đổi lõi đúng; stage, máu rỗng vì bố cục khác (lõi ở 1-5, 2-5) |
| Màn chọn lõi 4-2 ván Normal (10-15) | Stage `4-2` đúng; nút `disabled / active / active` đúng với ảnh. Thanh HUD ẩn nên vàng, cấp, máu rỗng |
| HUD khi game chạy (10-15) | **15–26 s** ở các lần đọc sau khi OCR đã nạp; CPU 97% trong ảnh. Mất stage hoặc máu ở 2 lần |

Màn chọn lõi 2-1, 3-2, 4-2 cùng bố cục, nên probe 4-2 thay cho 2-1. Hai việc còn mở: độ trễ HUD
khi game chạy, và giữ vàng/cấp/máu từ khung trước khi màn chọn lõi ẩn thanh HUD.

### 15. Replay trên 6 ván development: 4 lỗi sửa, 2 thứ trông như lỗi nhưng không phải

2026-11-06. Đổi tên 10 video tự quay thành `minh_01`…`minh_10` (tên gốc ở `rename_log.tsv`) và
chốt `data/eval/split.json` **trước** khi chạy bất cứ thứ gì: seed `20260930` bốc 6 development
`minh_03`–`minh_08`; held-out = `minh_01, 02, 09, 10` + `dat_02–05`; `dat_01` sang development
(ghi `note`). Rồi chạy replay + overlay (Gemini) không cửa sổ trên 6 ván development, 18 màn chọn lõi.

| # | Triệu chứng | Nguyên nhân | Sửa |
|---|---|---|---|
| 1 | Overlay khoanh ô 1 "U.R.F" nhưng lý do nói đổi Seraphim (ô 2); có lúc "CHỌN Ô 1 · chưa đọc được" | `LiveSession` bỏ ô chưa đọc khỏi `choices` → chỉ số bị dồn; `choice_index`, lượt đổi theo ô và `target_slot` đều theo danh sách dồn, overlay hiểu là ô màn hình | `AugmentChoice.slot`; `rank()` dùng nó làm `choice_index` |
| 2 | Stage 2-1 ở màn 3-2 (3/18 màn), vàng/cấp của màn trước | (a) tracker bỏ phiếu đa số cho cả stage — màn mở ngay đầu vòng nên lịch sử toàn vòng cũ; (b) HUD chỉ đọc ngoài màn, mà nút mốc tua tới `open_s − 1 s` (đã ở trong màn); (c) tua tới xa vẫn giữ HUD của 10 phút trước | Stage lấy giá trị mới nhất; vào màn thì đọc **riêng stage** (màn che vàng/cấp/máu, không che stage); tua tới > `grace_s` thì xoá HUD (giữ số ván); nút mốc tua `open_s − 10 s` (5 s rơi vào hiệu ứng chuyển vòng, HUD ẩn — `minh_07` 4-2) |
| 3 | Máu 8 khi thật là 87 | `HP_BOX` mép phải 0,945 (x=1814) cắt nửa chữ số thứ hai (kết thúc x≈1818) | 0,950. Quét 0,945/0,950/0,955 trên 607 khung (7 ván dev, mỗi 20 s): đọc một chữ số 48/14/16, máu "tăng" vô lý 17/4/8 |
| 4 | Gemini 3,3 s trung vị, **20,9 s** tối đa dù timeout 12 s | `with ThreadPoolExecutor` → `shutdown(wait=True)` chờ lượt gọi treo xong; mỗi lần gọi tạo `genai.Client` mới (lần đầu 3,07 s, các lần sau ~1,9 s) | Bỏ `with`, `shutdown(wait=False)`; giữ client. `thinking_level=minimal` không đổi gì (1,95 s vs 1,98 s); `thinking_budget=0` bị API từ chối |

| Chỉ số (6 ván, 18 màn) | Trước | Sau |
|---|---|---|
| Stage đúng | 15/18 | 18/18 |
| Máu < 10 (sai) | 3 | 1 |
| Khuyến nghị trỏ vào ô chưa đọc | 9 | 0 |
| Gemini đọc lõi: trung vị / p90 / max | 3,3 / 4,2 / 20,9 s | 2,2 / 2,9 / 4,2 s |

Số "sau" đo với mốc tua 10 s (bản 5 s để `minh_07` 4-2 ra vàng 0, cấp 1; giờ 56, 7, máu 69).

Máu vẫn chưa ổn: `minh_08` 3-2 đọc 2; `minh_04` và `minh_06` 4-2 đọc 100 sau khi màn trước đã là
73 và 87 — máu không bao giờ tăng, nên có thể chặn bằng luật đơn điệu, chưa làm. `dat_01` (16:10)
4-2 vẫn đọc stage `4-1`: lỗi chữ tối đã biết ở 16:10, không phải lỗi bỏ phiếu.

**Không phải lỗi:**

- **Khuyên ĐỔI 42/64 lần với lợi +0,00.** Đúng thiết kế: đổi ô *kém nhất* không bao giờ làm mất lõi
  tốt nhất ([dominance-theorem](docs/augment-reroll/dominance-theorem.md)), và `cost_matrix` ở
  stage 2–3 chỉ 0,01σ. Lỗi là cách hiện: lợi 0,004 làm tròn thành "+0,00". Giờ hiện
  `không mất gì · lợi kỳ vọng +0.004` khi lợi < 0,01.
- **Nhiều lõi đúng 0,50.** `base` lấy từ bảng tier (bậc A = 0,50) vì `augment_stats.csv` vẫn là
  `MOCK-NOT-REAL` (xem Nợ kỹ thuật); lõi không gắn tộc, không kinh tế, không trang bị thì bốn thành
  phần còn lại cũng trung tính. Hệ quả: các lõi bậc A không phân biệt được với nhau — giới hạn dữ
  liệu, phải nói rõ trong báo cáo.

Còn mở: phần `body` trong JSON Gemini chiếm phần lớn token đầu ra nhưng chỉ được truyền qua — bỏ
đi có thể nhanh hơn, chưa đo. Test 1043 → 1067.

### 16. Directional augment đổi thiết kế: gợi ý theo từng hướng, không đoán hướng

2026-11-13 → 11-14. Thiết kế: [plan-conditioned-advice](docs/directional-augment/plan-conditioned-advice.md).

**Hai ngõ cụt trước khi chốt.**

| Cách | Vì sao bỏ |
|---|---|
| Lấy hướng từ `CompSelector` | Chưa có bộ đọc bàn cờ → `state.board` rỗng → `evidence = 0` → directional luôn tắt, delta held-out = 0 |
| Suy hướng từ HUD ở mốc 3-2/3-6/4-2 | Ở 4-2 cả 5 ván dev đều cấp 7, 53–80 vàng. fast8 và fast9 khác nhau ở chỗ **roll ở cấp 8 hay cấp 9**, mà điều đó chỉ thấy được sau 4-2 |

Bảng "vàng sau khi lên 8" ghi ở next-steps hôm 11-13 là số giả định: lấy vàng trừ thẳng phần XP còn thiếu. Nó sai với cách chơi thật. fast9 giữ lợi tức: lên 8 bằng phần vàng dư trên 50, rồi lên thẳng 9, thường sau 4-4. Lên 9 ngay ở 4-2 cần 2 lõi kinh tế rất mạnh và một chuỗi dài.

**Quyết định (người chơi, từng Thách Đấu VN ~#400).**
- Hệ thống không đoán hướng. Mỗi màn, **từ 2-1**, hiện lõi tốt nhất cho từng hướng, và người chơi tự chọn dòng của mình.
- Chốt hướng sớm, kèm một đường lui dự phòng, là chiến thuật đáng hỗ trợ. Ba lõi bổ trợ nhau thì càng mạnh.
- 2-1 không phạt. Game state chỉ để hiểu game và để cảnh báo.

Luật combat/eco do người chơi đưa ra:
- Mạnh nhất là **3 lõi combat cộng full bài** (core 2 sao, hoặc 3 sao với bài reroll).
- 3 lõi combat chỉ cần **full form** (đủ đội hình, 1 sao). 3 lõi eco thì phải full bài mới mạnh.
- 3 lõi combat vẫn fast 9 được nếu đủ tiền và máu. `minh_03` là ví dụ: fast9, cả 3 lõi `econ_value 0`.
- Hệ quả: loại lõi **trực giao** với hướng.

**Triển khai.** Không thêm trường mới. Ban đầu tôi đề xuất trường `kind`, người chơi chỉ ra `categories` (econ/combat/trait/item/utility/reroll) đã có sẵn và đã duyệt tay, nên bỏ đề xuất đó.

| Phần | Nội dung |
|---|---|
| `scoring/plan_fit.py` | `PlanFitScorer(a, state, plan, held)`. eco = `econ_value > 0` hoặc có `econ`/`reroll`; power = có `combat`/`item`/`trait`. Điểm = 0,5 + `eco`×sức mạnh + tổng `econ_type` theo hướng + `power` + **nợ sức mạnh**: mỗi lõi chỉ-eco đã cầm cộng `debt_bonus` 0,05 cho lõi chỉ-combat. Câu lý do nêu cái giá: *"lõi kinh tế: phải lên full bài mới mạnh"* / *"lõi combat: full form là đủ"*. Dưới `min_hp` chỉ cảnh báo, không đổi điểm |
| `AugmentAdvisor.rank_by_plan()` | Mỗi hướng: tổng `rank()` + w × (plan_fit − 0,5). Các hướng ra cùng một lõi được gộp thành một dòng (`PlanLine`). **`rank()` không đổi một byte**, đó là dòng đối chứng ablation |
| `config/scoring_weights.yaml` `tuning.plan_fit` | 4 hướng: `fast9`, `fast8` (gồm route `standard`), `reroll` (reroll1/2/3), `cash` (thiếu tiền). Mọi số là giả định tiên nghiệm, chưa fit. `enabled: false` cho tới khi nối overlay |
| `scripts/eval_plan_advice.py` | Lấy offer cuối mỗi màn verified, lõi đã cầm đưa vào `state.augments`, dữ liệu theo `data_patch` của video. So top-1 khi tắt (`rank()`) và khi bật (dòng của `plan.route`) với `picked` |

**Kết quả trên dev (5 ván, 15 màn; chỉ để chỉnh, không báo cáo).** Top-1 khớp lựa chọn người chơi: **tắt 6/15 → bật 8/15**. Cả hai lần tăng đều ở `minh_05` (fast9): 3-2 Slammin'+ (gold+xp) và 4-2 Invested++. Không có màn nào đang khớp mà bật thành sai.

Các màn vẫn trượt cho thấy luật còn thiếu. Chưa sửa vì 15 màn quá ít, chỉnh theo chúng là overfit:

| Màn | Thấy gì | Câu hỏi cho người chơi |
|---|---|---|
| 2-1, 4/5 ván | Mọi hướng ra cùng lõi, và trượt | 2-1 do `base` (bảng tier) quyết. plan_fit không tách được lõi combat với lõi combat |
| `minh_04` 4-2 (reroll1) | Dòng Reroll → Money Monsoon (eco). Người chơi lấy Baron's Lair (combat) | Ở 4-2 bài reroll 1 vàng đã roll xong, nên eco hết giá trị. Trọng số hướng có nên đổi theo stage không? |
| `minh_06` 4-2 (fast8) | Dòng fast8 → Glass Cannon. Người chơi lấy Booster Pack++ (gold) | fast8 lấy eco ở 4-2 vì cần tiền để roll ở 8? |
| `minh_03` 2-1 (fast9) | Dòng fast8 ra đúng Seraphim, dòng fast9 thì không | Đúng luật #2: lõi combat vẫn fast 9 được. Nhãn `route` là hướng của cả ván, không phải của màn đó |

**Vòng 2 (11-14), sau khi người chơi giải thích hai màn trượt.**
- `minh_04` 4-2: đã full core 3 sao, hai lõi trước nặng eco nên đủ eco mà thiếu combat. Lúc đó còn thiếu đồ tank, và Baron's Lair là lõi combat mạnh.
- `minh_06` 4-2: lõi 1 là combat mạnh làm bàn đạp, nên cần eco để lên full bài ở 8. Lý do lớn hơn là **combo**: Booster Pack++ trả quà bằng orb, còn Bonus Gifts+ (lõi 2) có tỉ lệ cho thêm orb 3 vàng.

Hai luật thêm vào:
- **Cân bằng hai chiều.** `debt` = số lõi chỉ-eco đã cầm − số lõi chỉ-combat đã cầm. Lệch về eco thì lõi combat được cộng; lệch về combat thì lõi eco được cộng.
- **`by_stage`**: một hướng có thể đổi trọng số từ một stage nào đó. Hướng reroll từ stage 4 dùng eco −0,10, power +0,20.

Kết quả: **tắt 6/15 → bật 9/15**. `minh_04` 4-2 ra đúng Baron's Lair. Đây là **số trong mẫu**: luật `by_stage` được rút ra từ chính màn này, nên con số chỉ cho thấy luật chạy đúng, không phải bằng chứng nó tổng quát được.

`minh_06` 4-2 vẫn trượt, như dự đoán: luật chung không biết combo. Cần một **bảng combo lõi** (việc B). Kiểm cũng lộ ra một lỗ hổng: lúc chơi thật **không gì ghi `state.augments`**, chỉ script đánh giá điền từ nhãn. Như vậy luật cân bằng và combo chưa chạy trên overlay. Lõi đã chọn có hiện trên client: một dải icon khoảng 37 px ở hướng 10 giờ so với tâm màn hình (x≈511, y≈245 ở 1080p), xếp trái sang phải theo thứ tự chọn và nở ra hai bên. Cách đọc dự kiến (việc A): khi màn chọn lõi đóng, so icon mới nhất trong dải với icon CDragon của 3 lõi cuối được chào. Test → 1105.

Giới hạn phải ghi trong báo cáo: `picked` là lựa chọn của **một** người chơi, nên phép đo là độ khớp với chuyên gia, không phải độ chính xác. Số báo cáo lấy từ held-out (video 18.6). Test 1092 → 1103 (`tests/test_plan_fit.py`, 11 ca).

### 17. Đọc lõi đã chọn từ dải icon: 15/15 trên dev, nhờ icon cắt từ chính thẻ lõi

2026-11-14. Việc A của [implementation-plan](docs/directional-augment/implementation-plan.md). Trước bản này, khi chơi thật `state.augments` luôn rỗng. Luật cân bằng và combo của §16 chỉ chạy được trong script đánh giá, vì script tự điền lõi từ nhãn.

**Dải icon.** Người chơi chỉ ra vị trí: hướng 10 giờ so với tâm màn hình. Các thông số đo trên 15 màn dev:
- Mỗi icon khoảng 37 px trên nền đen. Cả dải canh giữa quanh x≈511, y≈245 ở 1080p, xếp trái sang phải theo thứ tự chọn, nở ra hai bên khi có thêm icon.
- Bản 16:10 (`dat_01`) lệch trái khoảng 100 px so với phép neo giữa, nên vùng tìm được đặt rộng.
- Vị trí giữ nguyên cả khi camera đang ở bàn người khác. Dải 10 giờ **luôn là lõi của mình**; lõi của đối thủ hiện ở hướng 2 giờ, mỗi lúc một nhà (người chơi đính chính 2026-11-14; ghi chú ban đầu "lúc đó dải là của họ" là sai).

| Phần | Nội dung |
|---|---|
| `src/vision/held_augments.py` | `find_strip`: lọc pixel tối (≤ 40), đóng hình thái, rồi tìm khối cao 0,026–0,044×H, tỉ lệ ≈ số nguyên, độ lấp ≥ 0,70. Icon bạc đo được 0,82–0,84, nên ngưỡng 0,85 ban đầu làm trượt `minh_04` và `dat_01`. `classify`: tương quan chuẩn hoá trên ảnh xám 32 px, cắt viền 10%, **chỉ giữa các lõi vừa chào**. Cần khớp ≥ 0,35 và cách ứng viên kế tiếp ≥ 0,08 |
| `HeldAugmentTracker` | `offer_seen` (trong màn: ứng viên, stage, icon thẻ) → `observe` (ngoài màn: số icon **tăng** và icon mới nhất khớp thì ghi). Lọc ứng viên theo `offer_rounds` của stage để tách bản +/++, như người chơi gợi ý. Bỏ lỡ đoạn trước (mở app giữa ván, tua video) thì các ô trước ghi `None`. Hết 120 s mà chưa chắc cũng ghi `None`, không đoán |
| `LiveSession` | Trường tuỳ chọn `held_tracker`, đưa `known` vào `state.augments`, reset khi sang ván mới. Replay luôn bật |
| `scripts/fetch_augment_icons.py` | Tải icon CDragon về `data/augment_icons/` (dự phòng). CDragon trả 403 với User-Agent mặc định, mỗi request mất khoảng 20 s, chạy song song thì bị 522. Kết quả: 213/252 icon (1,7 MB); 39 lõi lần nào cũng 522, 6 lõi không có trường `icon`. Thiếu không sao, vì đây chỉ là dự phòng |
| `scripts/eval_held_augments.py` | Mô phỏng vòng đời trên video. Ứng viên lấy từ nhãn, nên script chỉ đo bộ đọc dải icon |

**Kết quả trên 5 ván dev, 15 màn:**

| Nguồn mẫu so sánh | Đúng | Chưa rõ | Sai |
|---|---|---|---|
| Chỉ icon CDragon | 11 | 3 | **1** (`dat_01` 3-2 → Healing Orbs II, khớp 0,40) |
| Icon cắt từ thẻ, lấy ở `at_s` của lần chào cuối | 9 | 6 | 0 |
| **Icon cắt từ thẻ ngay trước khi màn đóng, lấy điểm cao hơn giữa thẻ và CDragon** | **15** | 0 | 0 |

- **Icon CDragon không trùng với icon trong game.** Bonus Gift+ trên CDragon là chữ "T", trong game là đồng xu "?". Invested++ cũng lệch, điểm khớp chỉ 0,26. Icon cắt từ chính thẻ lõi trên màn chọn (`card_icon`, đo trên 1080p, 16:10 và thẻ kim cương) khắc phục được việc này: ví dụ trên khớp 0,83 và cách lõi kế tiếp 0,52.
- **Lấy mẫu ở `at_s` thì rơi vào hiệu ứng lật thẻ sau khi đổi lõi.** Trong live, mỗi lần đọc thẻ đều đã chờ thẻ ổn định (`stable_frames`), nên lần cắt cuối nằm ngay trước khi màn đóng.
- Màn khó nhất là `dat_01` 3-2: khớp 0,62, cách lõi kế tiếp 0,215. Lõi được ghi nhận khoảng 2 s sau khi màn đóng.

Giới hạn: đây là 15 màn dev, ứng viên lấy từ nhãn. Khi chơi thật, nếu đọc thẻ sai thì bộ đọc dải sẽ chỉ ra "chưa rõ", không ra sai, vì icon không khớp ứng viên nào. Chưa kiểm trường hợp đầu ván chỉ được chọn 1 trong 2 thẻ. Test 1105 → 1119.

### 18. Hiện gợi ý theo hướng: replay, overlay trên video, panel trong trận; nâng UI kiểu Blitz

2026-11-14. Việc D của [implementation-plan](docs/directional-augment/implementation-plan.md). Người chơi đề nghị: "nâng cấp UI replay và cả HUD, đẹp như Blitz". Ảnh: [trước](docs/directional-augment/img/replay-before.png) · [sau](docs/directional-augment/img/replay-plan-advice.png) · [panel trong trận](docs/directional-augment/img/ingame-panel.png).

| Phần | Thay đổi |
|---|---|
| `Advisor.advise` | `plan_fit.enabled` (nay là **true**) thì gọi `rank_by_plan` và gắn vào `AdviceBundle.plans`. Gọi qua `_safe`, hỏng thì bảng xếp hạng vẫn hiện |
| `AdviceReady.card_icons` | Icon cắt từ thẻ ngay ở khung vừa đọc thẻ (thẻ đã ổn định). Dùng làm mẫu cho dải lõi đã chọn và làm icon để vẽ |
| Replay: dải trạng thái | Chip (VÒNG / CẤP / VÀNG / MÁU / CHUỖI / ĐỔI THẺ): nhãn viết hoa nhạt, giá trị đậm, số chưa đọc tô màu cảnh báo. Thêm hàng **LÕI ĐÃ CẦM** bằng icon. Cảnh báo gộp **một dòng** "▲ cái đầu (+n)", đủ danh sách nằm ở tooltip |
| Replay: khối mới **THEO HƯỚNG ĐI** | Mỗi dòng: viên màu theo hướng (gộp nhiều hướng thì xếp dọc) → icon + "Ô n · tên" + nhãn **KINH TẾ** "cần full bài" / **COMBAT** "full form là đủ" + cảnh báo máu |
| Replay: icon | `IconTile` vẽ icon thật, bo góc, viền theo độ hiếm, **khiên bậc** góc dưới (mẫu huy hiệu Blitz). Nguồn: CDragon, thiếu thì lấy icon cắt từ thẻ, thiếu nữa thì chữ cái |
| Overlay trên video | Viên hướng **neo ngay dưới ô chữ của thẻ** được chọn cho hướng đó (mẫu Blitz: đặt thông tin trên thứ nó giải thích) |
| Panel trong trận (`augment_panel`) | Nền kính tối bo góc 10 px, viền sáng mảnh; dòng theo hướng kèm viên màu; lý do dài thì cắt "…" |
| Màu hướng | Cố định qua mọi bảng màu, trùng nhau ở replay và panel trong trận: vàng = lên 9, đỏ = đánh ngay ở 8, ngọc = reroll, xanh lá = thiếu tiền |

**CDragon có icon giữ chỗ.** 41 lõi trỏ về `hexcore/missing-t1|t2|t3.tex`, một hình chữ "T" dùng chung, ví dụ Bonus Gift+ và Là Ta Đây. `fetch_augment_icons.py` giờ bỏ qua và xoá các icon này, còn 172 icon thật. Đọc lõi đã chọn vẫn 15/15, vì mẫu chính là icon cắt từ thẻ.

**Vòng 2 của UI (người chơi: "vẫn xấu lắm", đề nghị dùng skill ui-ux-pro-max).**
- Skill gợi ý style và typography cho gaming. Lấy Chakra Petch (kiểu esports, có dấu tiếng Việt) cho tiêu đề và số. Bỏ gợi ý tím neon và 3D, vì kiểu đó dành cho trang landing, không hợp overlay dữ liệu.
- Chữ thân dùng Be Vietnam Pro. Cả hai font đóng gói ở `assets/fonts` kèm giấy phép OFL, nạp bằng `theme.load_fonts()`.

| Phần | Thay đổi |
|---|---|
| Bảng màu `arena` (mặc định) | Nền than lạnh `#0a0d13`; ngọc `#2ee6c5` cho số liệu và CHỌN; vàng `#f5b544` cho bậc S và ĐỔI; viền 6% trắng; bo góc 10 px |
| Thẻ kết luận | Icon 64 px; nhãn hành động đặc (CHỌN/ĐỔI) và "Ô n"; tên lõi 24 px Chakra Petch; viên chênh lệch. Lý do rút còn câu đầu, bỏ chú thích nguồn `[...]`; bản đầy đủ ở tooltip |
| Thẻ ô | Icon 56 px có khiên bậc; hạng `#n` lớn; thanh điểm liền thay 6 chấm; tối đa 2 lý do, phần còn lại ở tooltip; nền gradient nhẹ theo màu bậc |
| Khung cửa sổ | Thanh đầu có chữ "TFT ADVISOR"; nút viền mảnh; nút Phát đặc màu ngọc; slider ngọc; panel phải cuộn được |
| Panel trong trận | Cùng bảng màu và font; dòng hành động có viền theo màu hành động; dòng hạng bo góc với điểm canh phải |

Lỗi gặp khi làm: tên font có dấu nháy đơn làm vỡ thuộc tính `style='...'` trong rich text, nên font không áp dụng. Sửa bằng `theme.DISPLAY_HTML`.

Chưa kiểm: ảnh chụp chỉ ở một màn (`minh_06` 4-2), tua thẳng tới đó nên hàng lõi đã cầm còn trống. Panel trong trận mới chạy qua `demo_overlay.py`, chưa chạy trong một ván thật. Test 1119 → 1126 (`tests/test_plan_display.py`).

### 19. Vỏ live: overlay ngay trong trận (`run_live.py`)

2026-11-14, bắt đầu hàng 4 của kế hoạch đã duyệt ("nhận diện và gợi ý thời gian thực, overlay"). Trước đó mọi thứ chỉ chạy trên video replay; panel trong trận mới chạy qua `demo_overlay.py` với tình huống viết tay.

| Phần | Nội dung |
|---|---|
| `src/capture/game_window.py` | Tìm cửa sổ game (tiêu đề `TFT  ` + lớp `UnrealWindow`, rút từ probe 10-13), toạ độ vùng client trên màn hình |
| `src/capture/wgc_source.py` | Chụp **theo cửa sổ game** bằng WGC (`windows-capture`, `window_hwnd`), chỉ giữ khung mới nhất, cắt viền khi game chạy ở chế độ có cửa sổ. Không lấy overlay của chính ta, nên không cần `WDA_EXCLUDEFROMCAPTURE` |
| `src/live/runner.py` | `AnalysisLoop`: luồng riêng, tối đa `fps` lần/giây, mỗi lần lấy khung mới nhất cho `LiveSession.step`; khung cũ bị bỏ; lỗi một khung không làm chết vòng lặp. `VideoClockSource` phát video theo đồng hồ thật để thử khi không có game |
| `src/overlay/live_window.py` | Cửa sổ trong suốt, click xuyên qua, phủ khít vùng client. Dùng **cùng bộ vẽ** với overlay trên video của replay (huy hiệu, viền ô, viên hướng, widget kết luận), cộng nền tối sau widget kết luận vì không có pixel game để làm mờ |
| `LiveSession.screen_visible` | Màn chọn lõi có đang hiện ở khung vừa xử lý không. `LiveSession` chờ 30 s mới coi là rời màn (để giữ lượt đổi khi người chơi ẩn màn), nên trước khi có cờ này overlay vẫn vẽ huy hiệu lên bàn cờ sau khi màn đã đóng |
| Log độ trễ | `data/live_logs/<phiên>.jsonl`: thời gian từng bước, đọc thẻ, đọc HUD. In tóm tắt khi thoát |

Lỗi gặp khi làm: luồng phân tích và luồng giao diện cùng đọc video OpenCV, gây `Assertion fctx->async_lock failed` (libavcodec). Sửa bằng khoá trong `VideoClockSource`.

Thử trên `minh_06` 4-2 ở chế độ mô phỏng: overlay đúng vị trí, tắt khi màn đóng; đọc HUD trung vị 41 ms sau lần đầu (1,5 s, do nạp OCR) trên máy rảnh. **Chưa chạy với game thật**: cần chạy trên máy chơi để đo độ trễ HUD khi game chạy (trước đây 15–26 s), kiểm toạ độ khi Windows scale ≠ 100%, và xem Vanguard có phản ứng gì không. Test 1126 → 1135 (`tests/test_live_shell.py`).

### 20. Màn chọn lõi đóng theo dấu hiệu, không theo thời gian ẩn; lõi Vận Mệnh

2026-11-14. Người chơi giải thích hai điều:
- **Màn chọn lõi bật tắt được.** Người chơi ẩn màn để đi xem nhà khác, rồi mở lại để xem 3 lựa chọn của mình, nhiều lần trong một vòng.
- **Lõi của đối thủ hiện ở hướng 2 giờ**, mỗi lúc một nhà. Dải 10 giờ **luôn** là lõi của mình. Ghi chú ở §17 "lúc đó dải là của họ" là sai, đã sửa.

Trước bản này, `LiveSession` coi "ẩn quá `grace_s` = 30 s" là đã rời màn. Đi xem 7 nhà dễ vượt 30 s, và khi vượt thì phải đọc lại thẻ. Người chơi chốt: **dùng dấu hiệu, không dùng ngưỡng**, và đếm số lần chọn khớp với từng vòng 2-1, 3-2, 4-2.

| Dấu hiệu | Xử lý |
|---|---|
| Dải 10 giờ có thêm icon khớp lõi vừa chào | `HeldAugmentTracker.closed` → `LiveSession` đóng màn (`Cleared`) |
| **Lõi Vận Mệnh** (7 lõi `DA_{Silver,Gold,Prismatic}Destiny[Plus[Plus]]`): chọn 1 lõi nhưng được 2, vì kèm một lõi ngẫu nhiên cùng bậc | Dải thêm **2 icon**. Icon kề cuối khớp lõi Vận Mệnh vừa chào → ghi là lần chọn của vòng. Icon cuối là lõi tặng, nhận diện giữa các lõi cùng bậc bằng icon CDragon, không chắc thì `None`. `picks` (mỗi vòng một phần tử) tách khỏi `held` (mọi icon) |
| Stage sang vòng khác | Đóng màn (dự phòng khi không đọc được dải) |
| Stage qua ≥ 2 vòng mà chưa có icon mới | Ghi lần chọn là `None`, không đoán. Thay cho `window_s` = 120 s |
| Không có bộ đọc dải (`held_tracker = None`) | Giữ ngưỡng `grace_s` cũ |

Bộ ghi giờ **luôn quan sát** dải khi còn một lần chọn đang chờ, kể cả sau khi màn đã đóng vì stage đổi, để không mất icon hiện muộn. Đọc lõi đã chọn trên dev vẫn 15/15 (dev không có ván nào chọn Vận Mệnh). Test 1136 → 1139.

### 21. Vỏ live dùng bộ đọc hybrid; đo thật indra-ocr và Chandra thay cho kết luận trên giấy

2026-11-14.

**`run_live.py` mặc định `--card-reader hybrid`**, giống replay (`f369e00`). Lý do: chạy thử ở chế độ OCR trên `minh_06` 4-2 thì sót thẻ "Là Ta Đây". Theo lần đo 2026-11-07, OCR cộng khớp danh mục đọc đúng 107/111 thẻ development, sai 0, sót 4. Hybrid gọi Gemini cho đúng những ô OCR không chắc. Máy không có khoá Gemini vẫn chạy được: lỗi gọi Gemini bị bắt và kết quả OCR được giữ lại (`test_gemini_error_keeps_ocr_result`).

**Chandra và indra-ocr chưa từng được đo.** Báo cáo `local_docs/research/261107-chandra-modal.md` kết luận "không nên", nhưng chỉ dựa trên tài liệu: bảng điểm tiếng Việt của Datalab đo trên trang tài liệu, các issue GitHub, giá Modal. Chính báo cáo ghi "chưa chạy thử", và còn ghi indra-ocr là "đáng thử". Sau đó kết luận này bị nhắc lại như một quyết định loại. Người chơi chỉ ra điều này. Đang làm:
- dựng `scripts/bench_card_titles.py`, chạy RapidOCR, indra-ocr (ONNX, CPU) và chandra-ocr-2 (transformers, CPU, môi trường riêng `.venv-bench`) trên cùng các thẻ development, dùng chung hàm khớp tên;
- ghi kết quả vào `local_docs/research/261115-ocr-bench.md`.

Máy đo có Ryzen 9 8945H, 28 GB RAM, không có GPU NVIDIA.

**Kết quả** (`local_docs/research/261115-ocr-bench.md`, `scripts/bench_card_titles.py`).
- Tập đo: mọi offer verified có snapshot của 7 video development, gồm 225 lượt đọc, 117 ô khác nhau, 94 lõi khác nhau.
- Mọi cách đọc dùng chung `resolve_name`, ngưỡng 0,82.

| Cách đọc | Mọi offer: đúng / sai / sót | Offer cuối (63) | p50 / p95 mỗi thẻ (CPU) |
|---|---|---|---|
| RapidOCR + khớp danh mục | **225 / 0 / 0** | 63 / 0 / 0 | 315 / 461 ms |
| indra-ocr 1.1.2 | 222 / **2** / 1 | 62 / 0 / 1 | **169 / 266 ms** |
| chandra-ocr-2 | chưa đo: tải trọng số dừng ở 8,2/10,6 GB khi chuyển sang đo trên Modal | — | — |

- **Hai lỗi sai của indra đều ở hậu tố số La Mã:** đọc "lI" thay vì "II", và rơi một chữ "I" khiến bậc III thành II. Đây là loại lỗi tệ nhất vì người chơi không phát hiện được. Riêng dấu tiếng Việt và hậu tố `+`/`++` thì indra đọc tốt.
- **Kết luận theo số đo:** giữ RapidOCR. indra nhanh hơn gần 2 lần, nhưng chỉ đáng cân nhắc nếu chặn được lỗi lẫn I/II/III.
- **Giới hạn:** đây là tập development nơi RapidOCR đã được chỉnh, nên RapidOCR có lợi thế sân nhà; ảnh là JPG nén.
- **Chandra:** đo tiếp trên Modal bằng `CHANDRA_URL`.

### 22. Ván live đầu tiên: đọc thẻ chậm vì OCR cả thẻ; chỉ đọc tiêu đề, chốt thẻ theo tên

2026-12-01, ngày cuối của patch 18.6 (hôm sau đổi set). Người chơi chạy `run_live.py` 3 ván trên máy test (không có khoá Gemini, cùng setting với các video `minh_*`). **Không dính Vanguard.** HUD khi game chạy: p50 48 ms, p90 99 ms (trước đây 15–26 s, §14). Log: `data/live_logs/live-20261201-{181022,193112,214311}.jsonl`.

**Ván 1–2 (code cũ):** bước `cards` mất 2,8–7,1 s mỗi lần đọc, so với 0,6–0,9 s khi phát lại video trên máy dev. Máy không có khoá Gemini, nên Gemini báo lỗi ngay và toàn bộ thời gian là OCR. Đo lại trên `minh_06` (máy dev): mỗi ô ~250 ms (det ~125 ms, rec đọc cả 4–5 dòng mô tả), bảng tộc/hệ ~450 ms và **bị đọc lại sau mỗi lần reroll**.

| Thay đổi (`dfde1d2`) | Lý do / số đo |
|---|---|
| Chỉ nhận dạng dải tiêu đề (28% trên của ô chữ), không det | Tên lõi luôn ở dòng đầu; `body` chỉ vào log. 2373 lượt đọc trên 12 video: ~8 ms so với ~230 ms |
| Lõi thuộc họ nhiều bậc (I/II/III, +/++; 102/258 lõi) vẫn đọc cả thẻ | Rec không det rơi chữ "I" ở 71/2373 lượt (III → II, II → I), giống lỗi của indra-ocr ở §21. Phóng to hay cắt sát dải đều không sửa được (tốt nhất 48/73) |
| Đọc tộc/hệ một lần mỗi màn | Bàn cờ không đổi khi đang chọn lõi. Thử đọc ngay lúc vào màn thì lệch 12/24 màn so với lúc đọc thẻ (bảng chưa hiện ổn) → bỏ, giữ ở lần đọc thẻ đầu |
| Chốt thẻ khi tiêu đề đọc ra cùng một tên mới ở 2 khung liên tiếp | Trước đó ô chỉ được đọc khi ảnh yên 3 khung. **Con trỏ chuột** lướt qua chữ làm ảnh ô lệch ~7 (ngưỡng 2), nên các ô hiện lần lượt, trễ tới 1,5 s (`minh_06` 4-2). Đo bằng trung vị hay bỏ 15% pixel lệch nhất đều không tách được con trỏ khỏi đuôi animation. Ô chốt sớm vẫn được đọc lại một lần khi ảnh yên, để icon cho dải lõi đã chọn cắt từ khung không trượt |
| Log thêm `card_0..2`, `traits`, `peek` | Biết ô nào được đọc và tốn bao nhiêu |

**Kiểm tra trên 5 video verified** (`dat_01`, `minh_03`–`06`, chấm lại run đã lưu với dung sai 0,5 s trước mốc nhãn):

| | Trước | Sau |
|---|---|---|
| Độ chính xác thẻ | 0,90–1,0 | 0,97–1,0 |
| Bắt reroll | dat_01 0,57, minh_03 0,67 | 0,86, 0,83 (các video khác giữ 1,0) |
| Độ trễ p95 tới lần đọc đúng | 0,79–4,18 s | 0,54–0,90 s |

Không có `wrong_silent` mới. **Lưu ý metric:** `evaluate()` chỉ tính lần đọc từ `at_s` của offer (trừ offer đầu) cho `reroll_recall` và `offers_never_correct`; đọc nhanh hơn mốc nhãn bị tính là sót, dù docstring ghi "đọc nhanh hơn nhãn không phải lỗi". Chấm nguyên bản thì minh_04/minh_05 trông như tụt bắt reroll. Chưa sửa metric.

**Ván 3 (code mới, `live-20261201-214311`):**

| Lần đọc | Ván 1–2 | Ván 3 |
|---|---|---|
| Ô lõi một bậc | (cả bước 2,8–7,1 s) | **17–35 ms** |
| Ô lõi nhiều bậc (đọc cả thẻ) | | 1,35–1,9 s |
| Bảng tộc/hệ (lần đầu mỗi màn) | | 2,45–2,6 s |
| Reroll | 2,8–7,1 s | 17 ms – 1,7 s |
| Lần đọc đầu mỗi màn | 3,4–6,5 s | 2,6–4,6 s |

Khi game chạy, OCR có det chậm ~6 lần so với máy dev rảnh (250 ms → 1,4–1,9 s), còn rec không det chỉ chậm ~2–3 lần (9 ms → 17–35 ms).

**Còn lại (làm trên video, vì 18.6 hết hạn):** bảng tộc/hệ ~2,5 s là phần lớn nhất của lần đọc đầu; thẻ nhiều bậc ~1,5 s. OCR tộc/hệ còn **không ổn định giữa các khung** (cùng màn ra Coven 2 rồi 6); chưa có nhãn tộc/hệ để biết lần nào đúng.

### 23. Bảng tộc/hệ đọc theo dòng; thẻ nhiều bậc chốt bằng vòng chào và bậc hiếm

2026-12-02 (set mới đã ra, làm trên video 18.6). Hai chỗ chậm còn lại của ván live 3 (§22).

**Bảng tộc/hệ (`9af1b00`).** OCR cả khối (det + rec) có hai lỗi làm số lượng nhảy giữa các khung: lấy số ở dòng mốc kích hoạt (`2 > 4 > 6`) làm số lượng, và gán số cho tộc/hệ kế tiếp khi OCR trả tên trước số. Ví dụ `chien_01` 2-1 ra Tiên Hắc Ám 6, thiếu Quái Rừng.

| Thay đổi | Lý do / số đo |
|---|---|
| Cắt theo dòng cao cố định (53 px trong crop 238×534 ở 1080p): ô tên x ≥ 132, ô số x 108–134, nửa trên dòng | Bỏ hẳn dòng mốc kích hoạt; số luôn thuộc đúng dòng |
| Rec không det, hai lô: 10 ô tên, rồi ô số của các dòng khớp tên | 2 lần gọi model thay vì OCR cả khối |
| Dòng không khớp tên thì bỏ qua dòng đó, không dừng | Tooltip/hiệu ứng che một dòng không làm mất các dòng dưới |
| Ngưỡng khớp tên tộc/hệ 0,72 (lõi vẫn 0,82) | "Mt Trài" vẫn ra Mặt Trời. Cặp tên tộc/hệ gần nhau nhất giống 0,875 ("thuật sĩ"/"thuật sư"), nên không thêm cặp nhầm |

Trên 12 video (máy dev rảnh): hai khung liền nhau ra cùng kết quả **417/421** (trước 242/421), p50 **112 ms** (trước ~350 ms), 0 lần đọc rỗng trên 457. 4 lần lệch còn lại là tooltip trang bị che bảng (`minh_11`).

**Thẻ nhiều bậc (`f674436`).** Rec không det rơi hậu tố bậc, nên tiêu đề chỉ cho biết **họ** lõi. Kiểm 46 họ trùng tên gốc: 27 họ tách được chỉ bằng **vòng chào** (thường 2-1, Plus 3-2, PlusPlus 4-2), 14 họ chỉ bằng **bậc hiếm** (Phước Lành Vũ Trụ I/II/III cùng chào 3-2/4-2), 2 họ cần cả hai, 3 họ không tách được (Hộp Pandora II Plus/PlusPlus, Quái Thú Bên Trong Nidalee/Sivir). Dữ liệu vòng chào (`augment_rounds.datatft.json`) dùng chung mọi server (người chơi xác nhận).

| Thay đổi | Lý do / số đo |
|---|---|
| Bậc hiếm đọc từ **màu icon** thẻ (`src/vision/card_rarity.py`), không phải khung | Khung thẻ là skin (dây leo), giống nhau ở mọi bậc. Icon bạc/xám, vàng, tím-hồng |
| Chỉ nhận bậc khi **cả ba** icon cùng ra một bậc, icon đủ sáng và không sáng chói | Ba thẻ một lượt chào luôn cùng bậc (124/124 lượt có nhãn). Lúc thẻ đang mở icon kim cương trông như bạc; chuột để lên thẻ làm icon sáng chói. Mỗi 0,1 s từ lúc mở màn trên 12 video: 1017 khung ra bậc, **sai 0**, còn lại "không rõ" |
| Ưu tiên bậc của **thẻ khác đã chốt** trên cùng màn (ý của người chơi), không có thì dùng màu | Bậc lấy từ dữ liệu nên dùng được cả lúc thẻ đang mở. Hai nguồn khác nhau → đọc cả thẻ |
| Lọc thành viên họ theo stage (session truyền xuống) **và** bậc; còn đúng một mới nhận | Stage đọc sai thì hai bộ lọc mâu thuẫn, họ rỗng, thẻ được đọc lại cả thẻ |

74 lần đọc thẻ nhiều bậc trên 12 video (máy dev rảnh):

| Nguồn | Không phải OCR cả thẻ | Trung bình |
|---|---|---|
| Không có (trước) | 0/74 | 244 ms |
| Chỉ vòng chào | 34/74 | 132 ms |
| Vòng + màu icon | 62/74 | 50 ms |
| Vòng + thẻ đã chốt | 62/74 | 48 ms |
| **Cả ba** | **65/74** | **40 ms** (p50 9 ms) |

0 thẻ sai. Eval session trên 5 video verified: mọi chỉ số giống hệt trước. 9 thẻ còn đọc cả thẻ: 3 họ không tách được, và lần đọc đầu màn khi thẻ nhiều bậc rơi vào ô đọc trước (chưa có thẻ đã chốt) lúc màu chưa rõ.

**Metric `at_s`.** `reroll_recall`/`offers_never_correct` chỉ tính lần đọc từ `at_s` của chính offer, nên đọc nhanh hơn mốc nhãn bị tính là sót. Nay cửa sổ của offer k > 0 mở từ `at_s` của offer trước: đọc ra đúng thẻ mới thì chắc chắn đã sau lúc bấm, còn thẻ cũ của ô đổi khác thẻ mới nên không tính nhầm. Không dùng dung sai cố định: nhãn lệch 0,1–0,5 s, nhưng `minh_03` 2-1 lệch 1,45 s (thẻ mới hiện lúc 106,5 s, người chơi ẩn màn, nhãn đặt lúc màn hiện lại 108,0 s). Cùng các run 12-02: bắt reroll dat_01 0,57 → 1,0, minh_03–06 0,75–0,86 → 1,0; offer không bao giờ đúng 12 → 0; độ đúng thẻ giữ 1,0.

**Chưa đo khi game chạy** (đã đổi set). Theo tỉ lệ ở §22 (rec không det chậm ~2–3 lần khi game chạy), tộc/hệ ước ~0,3 s, thẻ nhiều bậc đi đường nhanh vài chục ms.

### 24. HUD 18.6 lệch 105 px; bảng tộc/hệ chia trang; nhãn held-out 18.6

2026-12-02. Game đã sang set mới: **dừng test live**, số độ trễ live chốt ở 3 ván §22, demo kiểm tra tiến độ chạy trên video record 18.6.

**HUD (`628836a`).** Trên client 18.6 cả thanh dưới (cấp, XP, vàng, chuỗi) lệch trái 105 px (khung 1920) so với ô hiệu chỉnh 18.2: ô XP rơi vào dòng tỉ lệ shop ("45%"), ô cấp vào chữ XP, ô vàng vào số chuỗi thua. Mọi nháp 18.6 cùng ra rác (XP 75/45/16 ở 2-1/3-2/4-2), và 3 ván live 12-01 (cũng 18.6) đã dùng HUD sai (log không lưu HUD để kiểm). Bộ đọc nay thử từng bố cục cho tới khi ô XP đọc ra "x/y", chốt bố cục đó cho cả phiên; không cần biết patch, nên replay demo và VOD `maris_*` cũng được sửa. `minh_11`: khớp nhãn người chơi sửa tay 17/18 ô (ô còn lại máu 4-2: bộ đọc để trống). Thanh đồ chưa lắp (mép trái) và đồ trên tướng (neo thanh máu) không lệch.

**Bảng tộc/hệ chia trang (`b1a0ace`, `88e4c87`).** Từ 10 tộc/hệ bảng chia trang 9 dòng, nút ở dòng cuối: "N+" ở trang 1, "+N" ở trang 2. Trang 1 là 9 tộc/hệ mạnh nhất; trang 2 chỉ còn tộc/hệ 1 tướng chưa kích hoạt. Trên 36 màn có nhãn: 11 màn chia trang ở trang 1, **2 màn mở ở trang 2** (`minh_11` 4-2, `minh_12` 4-2) - bộ đọc cũ chỉ thấy trang 2. Người chơi chốt: **nhãn chỉ lấy trang 1**. Bộ đọc đọc nút bằng một lần rec nhỏ; ngoài màn, cứ `hud_every_s` thì đọc và nhớ trang 1; màn mở ở trang 2 dùng trang 1 đã nhớ. Điền sẵn/chấm lùi về khung đọc rõ "1+" gần nhất (ngay sau khi bấm, con trỏ che nút).

**Config econ (`c823daa`).** Fast 8 `gold` 0 → 0,07 (> Reroll 0,05), cả hai Fast `reroll` −0,10 → +0,02, theo luật tài nguyên của người chơi; test khoá luật. Dev bật 11/15 → 12/15 (trong mẫu).

**Nhãn held-out 18.6 (`267c819`).** `minh_11`–`14`, `chien_01`: 15/15 màn verified, tộc/hệ kiểm 15/15, `plan`, encounter, hạng 8, 4, 8, 1, 4. Trang duyệt có ô hạng (`def4136`) và điền sẵn tộc/hệ ngay trên nháp (`60aebac`), nên duyệt một lượt.

**Sự cố.** Server duyệt mở lại trên cùng cổng cho `minh_11` nhận lần lưu từ tab `minh_12` còn mở, ghi đè `minh_11.json` (file chưa commit). Dựng lại từ nháp + những gì còn ghi trong phiên (plan, encounter, lõi đã chọn, HUD); người chơi duyệt lại tên thẻ. Server nay từ chối lưu nhãn của video khác (`bd73ac4`); nhãn duyệt xong được commit ngay.

**Đồ held-out (`fee89e4`).** Nhãn ở file riêng `unit_items_heldout.json` (33 khung, 11 video tự quay × 3, máy điền sẵn, chưa kiểm). `templates` từ chối file có video held-out (rò mẫu); `eval_item_reading.py --heldout` chấm một lần ở ngưỡng đã chốt, mẫu = mọi ô dev.

### 25. UI overhaul P0–P5: dải mức, overlay gọn, replay Game Review, đoán trước

2026-12-03, nhánh `feat/ui-overhaul`. Kế hoạch và ảnh: [`docs/ui-overhaul/`](docs/ui-overhaul/overview.md). Không đổi chấm điểm: `eval_plan_advice.py` trên dev vẫn top-1 tắt 9/15 · bật 12/15, lõi đã chọn nằm trong dòng chính 13/15 · kể cả phụ 14/15.

| Pha | Kết quả |
|---|---|
| P0 | Dải mức từ gap điểm: **sát nút < 0,02**, **lệch xa ≥ 0,10** (khe tự nhiên trên dev, `config/ui_bands.yaml`); 4 tên Khớp / Sát nút / Lệch / Lệch xa, luôn kèm dấu ✓ ≈ ! !!; bảng màu Wong (không còn cặp đỏ–xanh lá); token hướng `F9`/`F8`/`R`, `$` là ghi chú |
| P1 | Overlay live gọn: một chip mỗi thẻ, không số thô, viền chỉ khi thẻ dẫn rõ (≥ 0,02); chế độ gọn / đầy đủ / tắt (phím O) |
| P2 | "Bạn chọn" từ nhãn (rồi dải icon), `ChoiceVM`: "Bạn chọn ô 2 · gợi ý ô 1 · −0,04 · Lệch (F8)", cùng Ranking với gợi ý |
| P3 | Replay kiểu chess.com Game Review: bong bóng, 3 tab (Kết luận / Chi tiết điểm `gốc + Δ hướng = tổng` / Toàn ván), timeline chấm màu theo dải, phím N / Shift+N / Home / End / A / ? |
| Nhất quán | Nhảy giữa ván mất lõi đã cầm nên cùng một màn ra dải khác nhau (`minh_11` 3-2: −0,05 Lệch qua N, −0,01 Sát nút khi phát liên tục). Nay mở video xong tự chạy "phân tích cả ván" (~60 s trên `minh_11` gồm quét) và **cache theo màn**; mọi số trên màn hình lấy từ cache khi có. Kiểm: N và phát liên tục đều ra −0,01 Sát nút |
| P4 | Phím G "đoán trước": dừng ở màn chọn lõi, ẩn gợi ý/viền/dải, bấm 1/2/3 rồi hiện dải của lựa chọn đó + lõi người chơi thật chọn |

**Lỗi tìm được khi chụp màn.** Vạch vị trí timeline chỉ cập nhật theo lần khuyên và vẽ màu đen (`QColor("rgba(...)")` không hợp lệ) nên không thấy; nay cập nhật mỗi khung, vẽ dưới các chấm. Chữ Δ: Be Vietnam Pro không có glyph, Chakra Petch có, nên nhãn đó dùng Chakra Petch.

**Test:** 1393 xanh (riêng `tests/test_replay_window.py`: 29). Dải, token, `ChoiceVM`, phím nhảy màn, cache, đoán trước, tương phản đều có test.

### 26. Replay web W1–W6: thay replay PyQt làm bề mặt demo

2026-12-10. Kế hoạch, ảnh, kết quả nghiệm thu: [`docs/replay-web/`](docs/replay-web/overview.md). Lệnh `run_replay.py --web` → `http://127.0.0.1:8772`; replay PyQt giữ làm dự phòng. Không đổi chấm điểm: dev vẫn top-1 tắt 9/15 · bật 12/15, dòng 13/15.

| Phần | Kết quả |
|---|---|
| Service | `ReplayService` không Qt, 1 luồng làm việc + hàng đợi; vòng lặp "phân tích cả ván" tách ra `src/replay/batch.py`, PyQt `worker._run_batch` gọi lại (hành vi giữ nguyên); cache `.cache/replay_web/` |
| Server | `http.server` 127.0.0.1, video có Range 206/416, `/icon`, `/api/*` |
| Giao diện | HTML/CSS/JS thuần theo mockup B, chống xê dịch, chọn hướng, chi tiết điểm, đoán trước (G) |
| Nghiệm thu W5 | 1781 test xanh; `scripts/compare_replay_web.py`: 9/9 màn khớp PyQt (`minh_11`, `minh_14`, `dat_01`); "Bạn chọn" 15/15 màn held-out; audit 128 trạng thái × 2 cỡ: 0 khối xê dịch |

**Lỗi tìm được khi nghiệm thu.** (1) F3: `/api/status` còn "ready" ngay sau POST nên trang thôi hỏi, màn đọc lại kẹt "đang phân tích": nay đặt "analyzing" lúc nhận lệnh, từ chối F3 khi đang bận. (2) Cache không biết nhãn / code / dữ liệu đổi: thêm dấu vân `inputs` (mtime `src/`, `config/`, `data/*`, `data/patches/`, file nhãn). (3) Server: chặn DNS rebinding (Host phải là máy này), POST phải `application/json` (chặn CSRF), từ chối đường dẫn UNC ở `/api/open` (lộ NTLM), giới hạn `Content-Length`; Range sai cú pháp / đơn vị lạ thì bỏ qua (RFC 9110). (4) Hàng "Lý do" ở 1920×1080 cắt nửa dòng: số dòng nay tính theo chiều cao thật (2 dòng ở 1920×1080, 5 ở 1440×880), luôn kèm "…".

### 27. ItemFit chấm phần lệch khỏi đồ điển hình; chấm dev bằng đồ đọc thật

2026-12-12, từ phân tích 3 màn lệch dev (`minh_04` 2-1 Shimmerscale Essence bậc C đứng đầu vì ItemFit). Số dev là **trong mẫu** (đã dùng để tìm lỗi).

| Phần | Thay đổi |
|---|---|
| Lỗi đo | `eval_plan_advice.py` chấm KHÔNG có đồ (`state_of` để trống → đói tối đa), khác live. Nay đọc đồ thật từ video trước mỗi màn (`items_before`, dùng chung với `eval_core_fit.py`); không thấy món nào → `unread` có `items`. Live: `ItemTracker` chưa đọc lần nào trong ván cũng đánh dấu `items` |
| Tính trùng | Bậc tier đã tính giá trị món được tặng ở ván điển hình, nhưng ItemFit cộng cho MỌI lõi tặng đồ (sàn 0,4): +1 bậc khi đủ đồ, +3 bậc khi trắng tay. Nay `0,5 + 0,5 × giá trị × độ lệch`, độ lệch = (điển hình − đang có)/điển hình ∈ [−0,5; 1]; điển hình 2-1 ~3, 3-2 ~6, 4-2 ~12 mảnh (trung vị 9 video dev, đồ ghép = 2) |
| Lõi theo số đồ | Sweet Treats, Cybernetic Implants/Uplink (mô tả CDragon: mạnh theo đồ đang cầm) đảo dấu, `scales_with_items` trong config. Lõi theo ấn/Xẻng/Chảo (Legion of Threes, Cooking Pot, URF) vào combo `spatula_users_givers`, cùng kiểu `flexible_emblems` |
| Khác | Cảnh báo `risky` Bonus Gifts/+ (chỉ hiện); lý do base "bảng tier chuyên gia" |

Dev (đồ đọc thật): top-1 tắt 7/15 · **bật 13/15**, dòng 14/15. Hai màn còn lệch là lựa chọn cá nhân (`minh_05` 2-1 Warpath: đọc lobby yếu; `minh_06` 3-2 Bonus Gifts+: lõi may mắn). `minh_04` 2-1 còn một nguyên nhân phụ: Expected Unexpectedness không có bậc vì ván 18.3 chấm bằng dữ liệu 18.2 (lõi mới ở 18.3; held-out 18.6 thiếu 0 lõi). Lõi mạnh khi ÍT đồ (Makeshift Armor, Good For Something, Slammin') không tặng đồ nên ItemFit chưa chấm: Hướng phát triển.

## Dự kiến triển khai

### Chặn mọi thứ — Track B, Phase 0 (§7)

Phải chạy trên máy đang mở TFT thật. *(Trạng thái 2026-10-15: #1–#3 đã chạy, xem mục 14; #0, #4
chưa có ghi nhận.)*

| # | Việc | Chi phí | Quyết định điều gì |
|---|---|---|---|
| **0** | **Kiểm tra đủ điều kiện Vanguard On-Demand** — Win11 25H2+, Secure Boot, TPM 2.0, IOMMU, VBS, HVCI | 10', **không cần mở game** | Nếu đủ → driver chỉ nạp lúc chơi, không nằm thường trú từ lúc boot. Là biện pháp giảm phơi nhiễm duy nhất có sẵn, và Riot chính chủ cho phép. Chỉ ~35% máy đủ điều kiện. **Làm trước mọi thứ khác** ([testing-protocol](local_docs/research/vanguard/testing-protocol.md)) |
| 1 | `tools/probe_environment.py` — build Windows, process/window class, borderless | 30' viết + 10' chạy | Mốc so sánh cho client 2026-10-09. **Không ghi bây giờ thì mất vĩnh viễn**. Chạy lúc game ĐÓNG trước, mở sau |
| 2 | Chụp 1 frame → assert không đen | 10' | Riot có bật capture protection không. Chưa ai chạy trên 18.1 |
| 3 | Benchmark RapidOCR khi game đang chạy | 30' | Mọi số latency hiện có đều đo trên máy rảnh |
| 4 | `GET 127.0.0.1:2999/liveclientdata` trong trận | 5' | Có bỏ được level/HP khỏi pipeline vision không |

### Phase 1–3 — Vision (sau Phase 0)

`preflight.py` → `screen_capture.py` → `tools/calibrate.py` → `session_detector.py` →
`augment_reader.py` (Gemini Vision primary) → champion/item/trait recognition.

> Recognizer trả `apiName` + confidence và **không chấm điểm**. Cầu nối OCR → `apiName` đã có sẵn
> (`name_index.py`), scoring engine không phải đổi một dòng.

### Phase 6 — Kết quả (cần dataset)

Gán nhãn 200–500 frame → chạy `run_evaluation.py` → viết chương kết quả. Harness sẵn sàng, chỉ
thiếu dữ liệu. **Tier 5**: nhờ 3–5 người chơi rank khá đánh giá ~50 scenario lấy Cohen's κ.

> 💡 **Việc này KHÔNG cần game chạy.** Quay vài ván bằng OBS **Display Capture** (tuyệt đối không
> Game Capture — nó inject hook DLL và đã có tiền lệ hỏng với League), rồi gán nhãn toàn bộ trên bản
> ghi. Đây là phần việc lớn nhất còn lại của dự án và nó chạy hoàn toàn offline.
>
> ⚠️ **Cảnh báo phương pháp cho §12.1**: frame từ bản ghi *hoặc* từ capture card đều bị chroma
> subsampling + nén lại — làm hỏng đúng thứ chữ nhỏ mà OCR cần. Số đo trên đó sẽ **thấp hơn có hệ
> thống** so với chụp cửa sổ trực tiếp. Phải ghi rõ mỗi số đo lấy từ đường nào, nếu không luận văn sẽ
> lẫn *"OCR của ta yếu"* với *"bàn thử của ta nhiễu"*. Điều này có lợi khi bảo vệ: rig an toàn nhất
> cho ra con số **thấp hơn thực tế**, tức là sàn chứ không phải ước lượng.

### Deadline bên ngoài — 2026-10-09

Client TFT standalone. Khả năng đổi process name / window class → vỡ window targeting và overlay
owner-window. PBE báo cáo ~09-09. **Đây là lý do việc #1 ở trên phải làm sớm.**
*(Đã qua. Client mới đổi cửa sổ thành `'TFT  '` / `UnrealWindow`; probe đã sửa theo, xem mục 14.)*

---

## Nợ kỹ thuật đã biết

| Vấn đề | Ảnh hưởng |
|---|---|
| `augment_stats.csv` giả lập | Không trích được vào báo cáo. Đã loại trừ ba nguồn ngoài (09-02) — chỉ còn chờ Riot trả lại trường |
| `tactics_tools_stats.json` chưa có ai đọc | Số unit/trait/item đã đo được nhưng chưa nối vào `item_advisor` / `board_fit`. Nối vào là thêm một đường ảnh hưởng chưa đo được trong ablation |
| Cỡ mẫu vn2 nhỏ (2 challenger / 160 apex) | Số đội hình mang bất định. Crawl lại gần deadline sẽ tốt hơn |
| Riot Personal Key hết hạn 24h | Mỗi lần crawl phải lấy key mới |
| `roll_odds.py` chưa có importer nào | Đã gắn nhãn `Unverified Data (Set 18.1)` nhưng chưa nối vào `rules_engine` |
| `styles.py` không ai import | `augment_panel` hardcode lại cùng giá trị — theme bị nhân đôi |
| `role` tướng CDragon Set 18 bị rỗng 63/65 tướng | **Đã tìm được nguồn thay thế (2026-09-18):** datatft.com công bố đủ 12 role cho cả 65 tướng. Chưa nạp — xem [`local_docs/research/unit-roles.md`](local_docs/research/unit-roles.md) để biết cách crawl và ba việc cần làm |
| Checkbox SPEC §7 lỗi thời | Nhiều mục Phase 1–3 đã xong nhưng chưa tick |

---

## Liên quan

[`SPEC.md`](SPEC.md) — đặc tả v4 · [`README.md`](README.md) — cài đặt & cảnh báo dữ liệu ·
[`local_docs/research/`](local_docs/research/overview.md) — báo cáo nghiên cứu ·
[`local_docs/research/vanguard/`](local_docs/research/vanguard/overview.md) — đánh giá rủi ro Vanguard + quy trình test ·
[`local_docs/claude_feedback.md`](local_docs/claude_feedback.md) — quyết định Tier 1–5
