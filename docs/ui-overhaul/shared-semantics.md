# Shared Semantics

Pha P0 của [UI overhaul](overview.md). Một hệ nghĩa cho live và replay: dải chênh điểm, token
hướng, bảng màu. Thuần Python, không Qt, test được hết.

## P0.1 Dải chênh điểm

Module mới `src/replay/bands.py` (cạnh `viewmodel.py`, cũng không import Qt):

```python
@dataclass(frozen=True)
class Band:
    key: str      # "match" | "close" | "off" | "far"
    label: str    # "Khớp" | "Sát nút" | "Lệch" | "Lệch xa"
    mark: str     # "✓" | "≈" | "!" | "!!"  (hình đi kèm màu)

def band_of(gap: float, *, same_card: bool) -> Band: ...
def is_clear_lead(top1_minus_top2: float) -> bool: ...   # live: chỉ nổi bật khi True
```

| Dải | Điều kiện (ngưỡng ở config) | Dùng ở |
|---|---|---|
| Khớp | chọn đúng thẻ gợi ý | replay |
| Sát nút | `gap < close` | live (không nổi bật, ghi "sát nút") + replay |
| Lệch | `close ≤ gap < far` | replay |
| Lệch xa | `gap ≥ far` | replay |

- Ngưỡng ở `config/ui_bands.yaml` (`close`, `far`), **không** hard-code. Một `close` dùng cho cả
  "vượt rõ" ở live và "sát nút" ở replay (luật 3 + luật replay 3 của research).
- `gap` = điểm tổng thẻ gợi ý − điểm tổng thẻ được so, cùng một `Ranking`.

## P0.2 Hiệu chuẩn trên dev

`scripts/calibrate_bands.py`: chạy engine trên 15 màn dev (giống `eval_plan_advice.py`), in phân bố
`top1 − top2` và `top1 − picked`, đề xuất `close` từ khe tự nhiên (Q1), `far` từ phân vị trên.

| Bước | Kiểm bằng |
|---|---|
| Ghi kết quả + lệnh chạy vào [plan-labels.md](../directional-augment/plan-labels.md) vướng mắc #3 | Bảng phân bố trong doc |
| Ghi ngưỡng vào `config/ui_bands.yaml`, test khoá giá trị (`test_committed_bands_*`) | Test xanh |
| **Không** chạy trên held-out, không chỉnh lại sau 12-21 | Ghi rõ trong doc |

## P0.3 Token và màu hướng

| Hướng | Token | Màu hiện tại | Màu mới (Wong) |
|---|---|---|---|
| Lên 9 (`fast9`) | `F9` | `#ffb547` | `#E69F00` cam |
| Lên 8 (`fast8`) | `F8` | `#ff6b81` đỏ-hồng | `#CC79A7` tím-hồng |
| Reroll | `R` | `#3fd5ff` | `#56B4E9` xanh trời |
| Thiếu kinh tế (`cash`, ghi chú) | `$` | `#9be15d` xanh lá | `#F0E442` vàng, chỉ ở replay |

| Dải | Màu | Luôn kèm |
|---|---|---|
| Khớp | `#009E73` xanh lục-lam | ✓ + chữ |
| Sát nút | xám `TEXT_2` trong `theme.py` | ≈ + chữ |
| Lệch | `#E69F00` cam | ! + chữ |
| Lệch xa | `#D55E00` đỏ son | !! + chữ |

- Sửa `PLAN_COLORS` trong `src/replay/theme.py`; thêm `PLAN_TOKENS`, `BAND_COLORS`. `OK`/`DANGER`
  của palette `arena` đổi sang cặp Wong tương ứng để bỏ đỏ–xanh lá.
- Token lấy từ config hướng (cạnh `label`) để không lệch với engine; test: mọi plan key có token.
- Kiểm tương phản: hàm `contrast(fg, bg)` trong `theme.py` + test mọi token/dải ≥ 4,5:1 trên nền chip.

## Việc và test

| Việc | Test |
|---|---|
| `bands.py` + `config/ui_bands.yaml` | Biên ngưỡng, `same_card` luôn "Khớp", thiếu config thì lỗi rõ (không mặc định im lặng) |
| `calibrate_bands.py` | Chạy được trên dev, in bảng |
| `theme.py`: `PLAN_TOKENS`, `BAND_COLORS`, màu Wong | Tương phản, không cặp đỏ–xanh lá, plan key đủ token |
| `PlanLineVM`, `VerdictVM` thêm `token`, `band` | Test viewmodel hiện có cập nhật theo |

## Related

- [Overview](overview.md) · [live-overlay.md](live-overlay.md) · [replay.md](replay.md)
- [Plan labels](../directional-augment/plan-labels.md)
