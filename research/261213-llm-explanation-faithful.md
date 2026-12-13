# Gemini cho câu lý do mà vẫn trung thực, nhanh, kiểm được (2026-12-13)

> Medium, EN + ZH, 5 researcher + 1 kiểm nguồn. Chi tiết: [en-faithfulness](261213-llm-explanation-faithful/en-faithfulness.md), [zh-faithfulness](261213-llm-explanation-faithful/zh-faithfulness.md), [en-latency](261213-llm-explanation-faithful/en-latency.md), [en-applied](261213-llm-explanation-faithful/en-applied.md). Ba nguồn chính đã mở trang gốc xác minh (INLG 2026 long.45, arXiv 2611.21545, 2610.00833); số còn lại từ tóm tắt, kiểm lại trước khi trích.

## Khuyến nghị

**Engine chọn nội dung, Gemini chỉ diễn đạt, code kiểm rồi mới hiện; sai thì dùng câu mẫu.** Mọi hệ chạy tốt (LoL item assistant, CueTip, chess commentary, ToolPoker, TactiNavi) giữ quyết định ở bộ chấm cố định. Nghiên cứu INLG 2026: để LLM tự chọn ý thì ~một nửa ý nêu ra không liên quan ở mọi cỡ mô hình; khi bộ chấm chọn ý, LLM chỉ viết lại thì precision/recall gần tuyệt đối với cùng độ trôi chảy.

Ba tầng, làm theo thứ tự:

| Tầng | Cách | Trễ | Trung thực | Hợp với đồ án |
|---|---|---|---|---|
| 1. Sổ câu offline | Gemini viết sẵn 3–5 cách diễn đạt cho mỗi loại ý (mẫu có chỗ trống: tên lõi, vàng, Máu, hướng), người chơi duyệt trên admin hub như bảng đặc trưng; runtime chọn tất định | 0 ms | theo cấu trúc (số và tên do code điền) | rất cao: cùng mô hình "LLM offline + người duyệt" đã có |
| 2. Viết lại có kiểm ở replay web | 1 lần gọi cho cả 3 thẻ, `thinking` tắt, nhiệt độ 0; đầu vào = các ý engine đã chọn (slot id); đầu ra JSON {câu, slot dùng}; cổng kiểm; đạt thì thay câu mẫu, cache theo (video, màn, hướng) | không giới hạn (replay) | cổng kiểm + cache tái lập | cao: replay là nơi người chơi đọc kỹ |
| 3. Overlay live | như tầng 2, bắn ngay khi thẻ chốt, hiện câu mẫu trước, đổi nếu đạt trong ~3 s | TTFT ~0,3–0,4 s khi tắt thinking (bật: 4–10 s) | như tầng 2 | thấp: ván live đã dừng 2026-12-02; chỉ thử nghiệm |

**Cổng kiểm tất định (không cần mô hình thêm):**
- mọi số trong câu ∈ tập số engine cung cấp; mọi tên lõi/tướng/tộc hệ/trang bị ∈ danh sách cho phép;
- từ so sánh ("gần ngang", "hơn rõ", "kém") khớp dải Khớp/Sát nút/Lệch/Lệch xa; câu thẻ sát nút phải giữ cụm "gần ngang" ở đầu (chống automation bias, Kim FAccT'24, Vered 2023);
- không có từ tiêu chí nào ngoài các slot (từ điển: kinh tế, trang bị, Máu, tộc/hệ, hướng…), không có từ cấm (jargon trong audit);
- mỗi slot bắt buộc phải được nhắc; độ dài ≤ giới hạn ô;
- trượt → câu mẫu; tối đa 1 lần sửa (VerityGate: lần sửa thứ hai không thêm gì).

NLI/MiniCheck bỏ: huấn luyện tiếng Anh, chưa có bằng chứng tiếng Việt.

## Đo (đưa được vào quyển)

- Tỉ lệ câu qua cổng trên 27 màn dev (gọi là tỉ lệ bị cổng loại, không phải tỉ lệ bịa).
- Causal precision/recall: ý trong câu có thuộc lý do thật của engine không; có đủ ý không.
- Thử nhiễu: đổi điểm một thành phần, sinh lại, câu phải đổi theo.
- Chạy lại 3 lần cùng đầu vào: độ lệch giữa các lần (TactiNavi: 38,4% lỗi biến mất khi chạy lại).
- Người chơi chấm mù câu mẫu vs câu Gemini (dễ hiểu, đúng) trên một số màn.

## Mâu thuẫn và giới hạn

- Giải thích trôi chảy làm tăng tin cả khi máy sai (Bansal CHI'21; Princeton N=308); giải thích tương phản giúp người học (d=0,35) nhưng không giúp bắt lỗi. Vì vậy cụm "gần ngang"/cảnh báo phải do code cố định, LLM không được bỏ.
- TTFT Gemini 3.x Flash-Lite khi tắt thinking chưa có số chính thức; tham số mới có thể là `thinking_level` thay `thinking_budget`. Phải tự đo từ mạng VN.
- Nguồn tiếng Trung chỉ có lời khuyên chung (kiểm sau sinh bằng luật, chặn bằng guardrail), không có pipeline có số đo.
- Không tìm thấy nghiên cứu so sánh tin quá mức giữa "chỉ bộ chấm" và "bộ chấm + LLM" trong game: khoảng trống, đồ án có thể đo.

## Chưa trả lời

- Độ trễ thật của `gemini-3.5-flash-lite` (thinking tắt, JSON) từ máy người dùng.
- Gemini có giữ đúng thuật ngữ client tiếng Việt không (cần thử trên dev).
