"""Goi Gemini dien dat lai cac y (tang 2): prompt tieng Viet, thinking tat, temperature 0, JSON; model du phong
khi 429/503 (nhu `augment_reader`); truot cong -> sua DUNG 1 lan voi danh sach vi pham.

    Rephraser(model, fallbacks, call=None).run(gate_input) -> Result

`call(model, prompt) -> str` tiem duoc (test offline). Day la noi duy nhat trong `src/phrasing` goi mang, va chi
`scripts/rewrite_reasons.py` dung no - server replay chi doc cache.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from . import gate
from .inputs import GateInput

PROMPT_VERSION = "v4"
RETRYABLE_CODES = (404, 429, 503)       # 404: model du phong da bi go khoi API
MAX_REPAIRS = 1

RULES = """Bạn là biên tập viên tiếng Việt cho công cụ gợi ý lõi nâng cấp trong Đấu Trường Chân Lý.
Nhiệm vụ: DIỄN ĐẠT LẠI các ý bên dưới cho người chơi dễ hiểu. Chỉ diễn đạt lại, KHÔNG thêm ý, KHÔNG bỏ ý, KHÔNG đổi ý.

Cấu trúc đầu ra: mỗi khối chỉ MỘT câu.
- "cx" (bối cảnh): một câu gộp mọi ý của khối. Ý có "slots" (ví dụ "Ô 1, Ô 2") chỉ đúng với các ô đó: câu phải nói rõ ô nào.
- "c0", "c1", "c2": mỗi thẻ một câu giải thích, nhắc ĐỦ mọi ý của thẻ đó.
- "edge": code đã viết sẵn phần đầu `head`. Bạn CHỈ viết đuôi `tail` ngắn, không lặp lại head; mở bằng "vì ..." (lý do hơn), có thể thêm ", dù kém hơn về ..." (đánh đổi). Không dùng từ mức khác như "gần ngang", "hơn hẳn", "vượt trội".

Luật cứng (một máy kiểm tra sẽ loại cả khối nếu vi phạm):
1. Mỗi ý có một id. MỌI id của khối phải được trích đúng 1 lần, trong câu của khối đó; chỉ dùng id có trong đúng khối đó (c1i0 chỉ thuộc khối c1).
2. Mỗi câu tối đa max_words tiếng (tiếng = từ cách nhau bởi khoảng trắng); đầu vào có input_words là tổng tiếng của các ý, thường DÀI HƠN max_words nên PHẢI RÚT GỌN mạnh: nói một lần ý lặp (vd "chậm 2 cấp"), bỏ từ nối/đệm ("được", "là", "để", "lại", "đang", "nên dùng"), viết "ô 1, 3" thay "Ô 1, Ô 3". Giữ mọi con số, tên, chiều tốt/xấu. Câu dài hơn max_words bị loại.
3. Chép NGUYÊN VĂN từng con số trong ý, kể cả số nhỏ (0, 1, 2) và số đi kèm đơn vị hay chữ ("ô 2", "cấp 9", "ít nhất 1", "0 vàng", "52 vàng", "13 lần"). Gộp nhiều ý thì số của TẤT CẢ các ý đều phải còn. Tuyệt đối không thêm, bớt, đổi số. Giữ NGUYÊN mọi tên (lõi, trang bị, tướng, tộc/hệ, Fast 9, Fast 8, Reroll); không thêm tên nào khác.
4. Không nhắc tới tiêu chí nằm ngoài các ý được trích (kinh tế, trang bị, Máu, tộc/hệ, hướng, cấp, nhịp, sức mạnh...).
5. Giữ nguyên chiều của ý: ý tiêu cực (kém, thiếu, chậm, không hợp) vẫn phải tiêu cực; ý tích cực không được nghe như chê.
6. KHÔNG viết số điểm, dấu +/- trước số thập phân, mã tiếng Anh/camelCase, hay lời khẳng định quá mức ("chắc chắn", "luôn", "tốt nhất", "bắt buộc").
7. Thuật ngữ theo client tiếng Việt: lõi (không viết augment), trang bị, trang bị thành phần / mảnh, Máu (không viết HP), Vàng, Cấp, Kinh nghiệm, tộc/hệ, Ấn, Búa Rèn, hàng chờ, vòng (không viết stage). Tên hướng giữ Fast 9 / Fast 8 / Reroll.

Ví dụ rút gọn (cx, max_words 25): shi0 "Chỉ bậc B theo chuyên gia, yếu hơn lõi bậc S và A" (slots "Ô 1, Ô 2") + eci0 "Còn 50 Kinh nghiệm lên cấp 8: 52 vàng, 13 lần mua" -> {"text":"Ô 1, 2 chỉ bậc B, yếu hơn bậc S và A; còn 50 Kinh nghiệm lên cấp 8 cần 52 vàng, 13 lần mua","ids":["shi0","eci0"]}.
Ví dụ thẻ: c0i0 "Fast 9 cần ít nhất 1 lõi kinh tế để lên cấp 9" + c0i1 "đang thiếu 10 vàng" -> {"slot":0,"text":"Fast 9 cần ít nhất 1 lõi kinh tế để lên cấp 9, mà đang thiếu 10 vàng","ids":["c0i0","c0i1"]} (còn đủ 1, 9, 10).

Định dạng trả về: DUY NHẤT một object JSON, không markdown, chỉ gồm các khối có trong đầu vào (không có "edge" trong đầu vào thì KHÔNG viết "edge"):
{"context":{"text":"...","ids":["shi0","eci0"]},
 "cards":[{"slot":0,"text":"...","ids":["c0i0","c0i1"]}],
 "edge":{"tail":"vì ...","ids":["edi0"]}}
Khối cx -> khóa "context"; khối c<N> -> một phần tử trong mảng "cards" với slot N. "context" và "edge" NGANG HÀNG với "cards".
"""


@dataclass
class Result:
    raw: list[str] = field(default_factory=list)          # moi lan goi (lan dau, lan sua)
    output: Any = None                                    # JSON da parse cua lan cuoi (None neu hong)
    first_violations: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)   # sau lan sua (neu co)
    first_failed: list[str] = field(default_factory=list)  # khoi truot lan dau
    failed: list[str] = field(default_factory=list)       # khoi truot cuoi cung
    repaired: bool = False
    latency_ms: float = 0.0
    models: list[str] = field(default_factory=list)       # model that su tra loi tung lan

    @property
    def passed(self) -> bool:
        return not self.violations

    @property
    def first_try(self) -> bool:
        return not self.first_violations

    def to_dict(self) -> dict[str, Any]:
        return {"raw": self.raw, "output": self.output, "first_violations": self.first_violations,
                "violations": self.violations, "first_failed": self.first_failed, "failed": self.failed,
                "passed": self.passed, "first_try": self.first_try, "repaired": self.repaired,
                "latency_ms": round(self.latency_ms, 1), "models": self.models}


def build_prompt(gi: GateInput) -> str:
    return f"{RULES}\nĐẦU VÀO:\n{json.dumps(gi.payload(), ensure_ascii=False, indent=1)}\n"


def repair_prompt(prompt: str, previous: str, violations: list[str]) -> str:
    lines = "\n".join(f"- {v}" for v in violations[:12])
    return (f"{prompt}\nKẾT QUẢ LẦN TRƯỚC:\n{previous}\n\nMÁY KIỂM TRA ĐÃ LOẠI VÌ:\n{lines}\n\n"
            "Sửa đúng các lỗi trên (giữ nguyên phần đã đúng) rồi trả lại JSON đầy đủ.")


def parse(raw: str) -> Any:
    """JSON tu chuoi tra ve (bo hang rao ```); hong -> None."""
    text = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw or "")
    try:
        return json.loads(text)
    except ValueError:
        return None


def default_call(model: str, prompt: str) -> str:
    """SDK Gemini: temperature 0, JSON, thinking TAT (3.x: thinking_level MINIMAL; 2.x: thinking_budget 0)."""
    from ..utils.env import load_env  # noqa: PLC0415

    load_env()
    from google import genai  # noqa: PLC0415
    from google.genai import types  # noqa: PLC0415

    thinking = (types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL) if re.search(r"gemini-3", model)
                else types.ThinkingConfig(thinking_budget=0))

    def ask(key: str) -> str:
        client = _clients.setdefault(key, genai.Client(api_key=key))
        resp = client.models.generate_content(
            model=model, contents=prompt,
            config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json",
                                               thinking_config=thinking))
        return getattr(resp, "text", "") or ""
    return with_keys(api_keys(), model, ask)


_clients: dict[str, Any] = {}
_spent: set[tuple[str, str]] = set()     # (key, model) da het han muc NGAY trong phien nay


def api_keys() -> list[str]:
    """GEMINI_API_KEYS roi GEMINI_API_KEY / GOOGLE_API_KEY (phay ngan cach, moi key 1 project rieng)."""
    names = ("GEMINI_API_KEYS", "GEMINI_API_KEY", "GOOGLE_API_KEY")   # ca 3 deu nhan danh sach phay
    keys = [k.strip() for n in names for k in os.environ.get(n, "").split(",")]
    out = list(dict.fromkeys(k for k in keys if k))
    if not out:
        raise RuntimeError("Thiếu GEMINI_API_KEYS, GEMINI_API_KEY hoặc GOOGLE_API_KEY")
    return out


def with_keys(keys: Sequence[str], model: str, ask: Callable[[str], str]) -> str:
    """Het han muc NGAY (429 PerDay) o key nay -> sang key ke; loi khac / het key -> nem ra."""
    last: Exception | None = None
    for key in keys:
        if (key, model) in _spent:
            continue
        try:
            return ask(key)
        except Exception as exc:
            if getattr(exc, "code", None) != 429 or "PerDay" not in str(exc):
                raise
            _spent.add((key, model))
            last = exc
    raise last or RuntimeError("mọi key đã hết hạn mức ngày (PerDay)")


class Rephraser:
    def __init__(self, model: str, fallback_models: Sequence[str] = (),
                 call: Callable[[str, str], str] | None = None, max_repairs: int = MAX_REPAIRS) -> None:
        self.models = (model, *fallback_models)
        self.max_repairs = max(0, max_repairs)        # 0 = live: khoi truot giu cau mau, khong goi sua
        self.call = call or default_call

    def _ask(self, prompt: str, res: Result) -> str:
        """Thu model chinh roi du phong khi 429/503; loi khac / het model -> nem ra."""
        for i, model in enumerate(self.models):
            t0 = time.perf_counter()
            try:
                raw = self.call(model, prompt)
            except Exception as exc:
                res.latency_ms += (time.perf_counter() - t0) * 1000
                if getattr(exc, "code", None) in RETRYABLE_CODES and i + 1 < len(self.models):
                    continue
                raise
            res.latency_ms += (time.perf_counter() - t0) * 1000
            res.models.append(model)
            res.raw.append(raw)
            return raw
        raise RuntimeError("không còn model nào để thử")     # khong toi duoc

    def _check(self, raw: str, gi: GateInput) -> tuple[Any, list[gate.Violation]]:
        out = parse(raw)
        if out is None:
            return None, [gate.Violation("G1", "-", "dau ra khong phai JSON")]
        return out, gate.check(out, gi)

    def run(self, gi: GateInput) -> Result:
        res = Result()
        prompt = build_prompt(gi)
        raw = self._ask(prompt, res)
        res.output, found = self._check(raw, gi)
        res.first_violations, res.first_failed = [str(v) for v in found], sorted(gate.failed_blocks(found))
        res.violations, res.failed = res.first_violations, res.first_failed
        for _ in range(self.max_repairs if found else 0):
            raw = self._ask(repair_prompt(prompt, raw, res.first_violations), res)
            res.repaired = True
            res.output, found = self._check(raw, gi)
            res.violations, res.failed = [str(v) for v in found], sorted(gate.failed_blocks(found))
        return res
