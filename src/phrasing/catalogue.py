"""Moi kind (src/decision/ideas.py) -> tieu chi no duoc phep noi toi, cuc tinh, co khoa khong; tu vung cua cong kiem.

`locked=True`: chu chep nguyen tu du lieu / cau khac / tien de xuat xu -> KHONG gui cho LLM; lop hien thi
tu chen nguyen van. Kind la (va `raw`) cung coi nhu khoa: thieu mot dong o day khong the lam LLM duoc
viet lai mot y chua duoc duyet.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class KindSpec:
    criteria: frozenset[str]
    polarity: str          # pos | neg | neu
    locked: bool = False


# kind | tieu chi (phay) | cuc tinh | L = khoa.  `-` = khong tieu chi.
_TABLE = """
base_tier_s tier pos
base_tier_a tier pos
base_tier_b tier neg
base_tier_c tier neg
base_tier_other tier neu
base_unknown tier neg
base_measured tier neu
base_measured_thin tier neu
no_feature - neu
items_unread item neu
item_no_grant item neu
item_grant item pos
item_grant_pairs item,tempo pos
item_scales item pos
item_have_short item neg
item_have_enough item pos
item_have_surplus item neu
board_no_axis trait,damage neu
board_trait_match trait pos
board_trait_one trait neu
board_trait_none trait neg
board_damage_unknown damage neu
board_damage_match damage pos
board_damage_both damage pos
board_damage_mismatch damage neg
board_damage_mismatch_mild damage neg
econ_not_eco econ neu
econ_early econ,tempo pos
econ_early_gold econ,tempo pos
econ_early_free econ,tempo,level pos
econ_early_round econ,tempo pos
econ_early_later econ,tempo pos
econ_early_stack econ,tempo pos
econ_mid econ,tempo,level pos
econ_late econ,tempo neg
econ_minor_early econ,tempo,power,item pos
econ_minor_mid econ,tempo,power,item,level pos
econ_minor_late econ,tempo,power,item neg
econ_gold_capped econ neg
econ_gold_poor econ pos
econ_gold_below_cap econ neu
econ_scarce_42 econ,tempo pos
econ_loss_streak econ,streak,hp pos
tempo_pace level,tempo neg
tempo_hp hp neu
tempo_now_urgent tempo,power pos
tempo_now_safe tempo,power pos
tempo_now_nohp tempo,power pos
tempo_pay_now_urgent tempo pos
tempo_pay_now_safe tempo pos
tempo_pay_now_nohp tempo pos
tempo_stack_urgent tempo neg
tempo_stack_time tempo pos
tempo_stack_nohp tempo neu
tempo_round_urgent tempo neg
tempo_round_time tempo pos
tempo_round_nohp tempo neu
tempo_later_urgent tempo neg
tempo_later_time tempo pos
tempo_later_nohp tempo neu
tempo_utility_urgent tempo,power neg
tempo_utility_time tempo pos
tempo_utility_nohp tempo neu
fit_turn_cap_power plan,econ,power,hp neu
fit_turn_hp_power plan,econ,power,hp neu
fit_turn_cap_no_eco plan,econ,power,hp neu
fit_turn_hp_no_eco plan,econ,power,hp neu
fit_eco_done plan,econ,power neu
fit_needs_eco_min plan,econ,level neg
fit_prefers_eco plan,econ,power neu
fit_prefers_power plan,econ,power neu
fit_yes_eco plan,econ pos
fit_yes_eco_types plan,econ,level pos
fit_yes_eco_units plan,econ pos
fit_yes_minor_eco plan,econ,power,level pos
fit_yes_power plan,power pos
fit_yes_power_main plan,power,item,trait pos
fit_no_unwanted plan,econ,level neg
fit_no_unwanted_xp plan,econ,level neg
fit_no_power_since plan,econ,power neg
fit_no_minor_eco plan,econ,power,level neg
fit_no_needs_power plan,econ,power neg
fit_no_needs_eco plan,econ,power neg
plan_debt_eco plan,econ,power neu
plan_debt_eco_soft plan,econ,power,streak neu
plan_stack_combat plan,econ,power pos
plan_debt_combat plan,econ,power,level neu
plan_short_fill plan,econ,tempo pos
plan_short_fill_value plan,econ,tempo pos
plan_short_round plan,econ pos
plan_short_later plan,econ pos
plan_short_gives plan,econ,tempo pos
plan_short_accum plan,econ,tempo pos
plan_short_gold_first plan,econ,power neu
core_off_damage damage,plan neg
core_off_damage_mild damage,plan neg
core_missing_piece item pos
core_main_carry_needs item pos
core_no_piece item neu
off_plan plan neg
combo_pair - pos L
combo_conflict - neg L
combo_triad - pos L
edge_subject - neu L
edge_lead_near - neu L
edge_lead_far - neu L
edge_close - neu L
edge_close_tradeoff - neu L
edge_why_base_tier tier pos
edge_why_base tier pos
edge_why_off_damage damage neu
edge_why_off_plan plan neu
edge_why_plan_label plan pos
edge_why_core item pos
edge_why_board_fit trait,damage pos
edge_why_econ_fit econ pos
edge_why_item_fit item pos
edge_why_plan_idea - neu L
edge_why_core_idea - neu L
edge_why_board_fit_idea - neu L
edge_why_econ_fit_idea - neu L
edge_why_item_fit_idea - neu L
edge_why_tempo_fit_idea - neu L
edge_trade_base tier neg
edge_trade_board_fit trait,damage neg
edge_trade_econ_fit econ neg
edge_trade_item_fit item neg
edge_trade_tempo_fit tempo,hp,level neg
edge_trade_plan plan neg
edge_trade_core item neg
edge_trade_off_damage damage neg
edge_trade_off_plan plan neg
verdict_pick_ambiguous tier neu
verdict_reroll tier neu
verdict_reroll_fallback tier neu
verdict_pick_no_rerolls tier neu
verdict_pick_good tier neu
verdict_depletion tier neu
evidence_measured - neu L
evidence_ordinal - neu L
evidence_relative - neu L
state_note_up econ,level,streak,hp pos
state_note_down econ,level,streak,hp neg
state_note_higher econ,level,streak,hp pos
state_note_lower econ,level,streak,hp neg
state_gold econ neu
state_lose_streak streak neu
state_win_streak streak neu
state_low_hp hp neu
state_slow_level level neu
state_level_now level neu
state_current - neu
advice_xp_passive level neu
advice_xp_buy level,econ neu
advice_income econ neu
advice_tempo_all_in econ,tempo neu
advice_tempo_stabilize econ,tempo neu
advice_econ_hold econ neu
advice_econ_capped econ,level neu
advice_level_none level neu
advice_level_up level,econ neu
advice_level_deadline level,econ neu
advice_level_catchup level neu
advice_level_ok level neu
"""

CATALOGUE: dict[str, KindSpec] = {}
for _row in _TABLE.strip().splitlines():
    _kind, _crit, _pol, *_lock = _row.split()
    CATALOGUE[_kind] = KindSpec(frozenset() if _crit == "-" else frozenset(_crit.split(",")), _pol, bool(_lock))

_UNKNOWN = KindSpec(frozenset(), "neu", locked=True)       # raw va kind la: khoa


def spec(kind: str) -> KindSpec:
    return CATALOGUE.get(kind, _UNKNOWN)


# -- tu vung cua cong kiem ----------------------------------------------------------------------

_I = re.IGNORECASE
CRITERIA: dict[str, re.Pattern[str]] = {
    "econ": re.compile(r"kinh tế|hoàn vốn|\blãi\b|vàng|\bvốn\b", _I),
    "item": re.compile(r"trang bị|thành phần|\bmảnh\b|\bghép\b", _I),
    "hp": re.compile(r"\bmáu\b", _I),
    "trait": re.compile(r"\btộc\b|\bhệ\b", _I),
    "plan": re.compile(r"hướng|fast ?\d|\breroll\b", _I),
    "level": re.compile(r"\bcấp\b|kinh nghiệm", _I),
    "tempo": re.compile(r"nhịp|thời gian|\bkịp\b|\bngay\b|tích lũy|\bsớm\b|\bmuộn\b", _I),
    "power": re.compile(r"sức mạnh|giao tranh", _I),
    "damage": re.compile(r"sát thương|vật lý|\bphép\b", _I),
    "tier": re.compile(r"\bbậc\b|chuyên gia|bảng xếp hạng", _I),
    "streak": re.compile(r"chuỗi|\bthắng\b|\bthua\b", _I),
}

NEGATION = re.compile(r"không|chưa|\bkém\b|thiếu|\byếu\b|\bkhó\b|chậm|\bchỉ\b|\bnhưng\b|\bdù\b|mất|thấp|\bxuống\b|kị", _I)
# Cau chi co y DUONG khong duoc mang giong tieu cuc.
NEGATIVE_PHRASES = re.compile(r"không hợp|không phù hợp|\bkém\b|\byếu\b|bất lợi|không nên", _I)

# Tu cam: jargon da duyet trong reason-text-audit.md, so diem, ma tho, khang dinh qua muc.
BANNED: dict[str, re.Pattern[str]] = {
    "jargon": re.compile(r"augment|\bhp\b|\bitems?\b|\bstage\b|\bf[89]\b|fast[89]\b|\bcomponents?\b|chặng"
                         r"|chấp lõi|đổi máu lấy vốn|full form|(?<!thời )\bđiểm\b|cú đẩy combat", _I),
    "score": re.compile(r"[+\-−]\s?\d+[.,]\d+|\b\d+/3\b|\(n=|\bc=0"),
    "code": re.compile(r"[A-Za-z]+[a-z][A-Z][A-Za-z]*|DA_|\w_\w|\bboth\b|\bunknown\b"),
    "overclaim": re.compile(r"chắc chắn|\bluôn\b|bắt buộc|tốt nhất|tuyệt đối|100%", _I),
}

# Tu cua tung muc chenh lech (cau so sanh): duoi cau KHONG duoc mang tu cua muc khac.
LEVEL_WORDS: dict[str, re.Pattern[str]] = {
    "close": re.compile(r"gần ngang|sát nút|ngang ngửa|ngang nhau|xấp xỉ", _I),
    "near": re.compile(r"hơn rõ|nhỉnh hơn|hơn một chút|hơn nhẹ", _I),
    "far": re.compile(r"hơn hẳn|vượt trội|áp đảo|bỏ xa|vượt xa", _I),
}

PLAN_NAMES = frozenset({"Fast 9", "Fast 8", "Reroll"})
# Ten trung tu thuong: bo khoi bang ten de khong bat nham ("nhịp độ" vs trang bi "Nhịp").
AMBIGUOUS_NAMES = frozenset({"Nhịp", "Mưa", "Bỏng", "Sỏi", "Vi", "Mặc Cả", "Tập Sự", "Ẩn Náu", "Mở Lối", "Ép Bốn"})
