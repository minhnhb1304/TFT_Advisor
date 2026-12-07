"""Token mau/chu cua vo replay (docs/playtest-fixes/ui-tokens.md).

MOT NOI DUY NHAT chua mau. Widget khong duoc viet hex roi rac - sua mot mau ma
phai di tim sau cho la cach mot bang mau chet.

Co HAI bang mau de doi chieu (`apply("amber")` / `apply("blitz")`):

  amber - ban dau: nen nga am, mot mau nhan vang, tier tu vang -> lam -> xam.
  blitz - do thang tu CSS that cua blitz.gg: nen hue 222 gan den (#14171f),
          the chi sang hon nen mot chut va VIEN moi la thu tach khoi, tier chay
          vang -> ngoc lam -> nhat dan roi chim han vao nen o bac cuoi.

Nen khong bao gio den thuan; chu dung do mo, khong dung hex dac.
"""

from __future__ import annotations

import string
from dataclasses import dataclass
from pathlib import Path

from ..decision.scoring.plan_fit import PlanSettings
from ..decision.scoring.types import ScoringConfig

WEIGHTS_PATH = Path(__file__).resolve().parents[2] / "config" / "scoring_weights.yaml"

# --- token ---------------------------------------------------------------

PALETTES: dict[str, dict[str, object]] = {
    # MAC DINH tu 2026-11-14 (ui-ux-pro-max + mau Blitz): nen than lanh gan den,
    # be mat tach bang do sang + vien 6% trang, ngoc = so cua minh / hanh dong
    # CHON, vang = bac va canh bao/DOI. Khong neon, khong tim.
    "arena": {
        "BG": "#0a0d13", "SURFACE_1": "#10141c", "SURFACE_2": "#151b26", "SURFACE_3": "#1d2533",
        "BORDER": "#222b3a", "BORDER_STRONG": "#303c51",
        "ACCENT": "#2ee6c5", "WARN": "#f5b544", "DANGER": "#D55E00", "OK": "#009E73",
        # B: ngoc nhat cung ho A (nhu Blitz), khong dung xanh duong - trung chip Reroll #56B4E9.
        "TIER_COLORS": {"S": "#f5b544", "A": "#2ee6c5", "B": "#9DD5D7", "C": "#9aa4b2",
                        "D": "#5c6676", "": "#5c6676"},
    },
    # --- nhom "song dong": mau nhan bao hoa cao tren nen gan trung tinh -------
    # Tim dien + hong: nang luong cao nhat, nen van giu bao hoa thap de mau nhan
    # khong bi nen tranh cho.
    "neon": {
        "BG": "#0c0c0e", "SURFACE_1": "#121217", "SURFACE_2": "#181821", "SURFACE_3": "#23232e",
        "BORDER": "#272733", "BORDER_STRONG": "#3b3b4c",
        "ACCENT": "#a855f7", "WARN": "#fbbf24", "DANGER": "#fb5c7d", "OK": "#4ade80",
        "TIER_COLORS": {"S": "#f472b6", "A": "#a78bfa", "B": "#60a5fa", "C": "#94a3b8",
                        "D": "#64748b", "": "#94a3b8"},
    },
    # Do rua (kieu Valorant) tren nen den am: manh, dut khoat, khong dinh navy.
    "ember": {
        "BG": "#101013", "SURFACE_1": "#16161a", "SURFACE_2": "#1c1c21", "SURFACE_3": "#26262d",
        "BORDER": "#2a2a31", "BORDER_STRONG": "#3f3f49",
        "ACCENT": "#ff4655", "WARN": "#ffb020", "DANGER": "#ff6b6b", "OK": "#4ade80",
        "TIER_COLORS": {"S": "#ff4655", "A": "#ff9f1c", "B": "#ffd166", "C": "#9aa0a6",
                        "D": "#5f6368", "": "#9aa0a6"},
    },
    # Chanh dien: mau nhan sang nhat trong nhom, hop voi nen rat toi.
    "citrus": {
        "BG": "#0c0d0c", "SURFACE_1": "#121412", "SURFACE_2": "#181a18", "SURFACE_3": "#232622",
        "BORDER": "#272a26", "BORDER_STRONG": "#3b403a",
        "ACCENT": "#a3e635", "WARN": "#fbbf24", "DANGER": "#f87171", "OK": "#4ade80",
        "TIER_COLORS": {"S": "#a3e635", "A": "#fbbf24", "B": "#60a5fa", "C": "#9ca3af",
                        "D": "#6b7280", "": "#9ca3af"},
    },
    # Hong canh sen: hiem gap trong cong cu game nen de nho, van du sang de doc.
    "magenta": {
        "BG": "#0f0d11", "SURFACE_1": "#161219", "SURFACE_2": "#1b1620", "SURFACE_3": "#26202c",
        "BORDER": "#2b2432", "BORDER_STRONG": "#3f3548",
        "ACCENT": "#ff4d9d", "WARN": "#fbbf24", "DANGER": "#fb7185", "OK": "#4ade80",
        "TIER_COLORS": {"S": "#ff4d9d", "A": "#c084fc", "B": "#60a5fa", "C": "#a1a1aa",
                        "D": "#6b6b75", "": "#a1a1aa"},
    },

    # Radix slate (toi) + xanh ngoc hextech cua Riot. Vang chi con la mau trang
    # thai, khong phai mau thuong hieu -> tranh cap navy+vang cua esports doi cu.
    "hextech": {
        "BG": "#111113", "SURFACE_1": "#18191b", "SURFACE_2": "#212225", "SURFACE_3": "#292b2e",
        "BORDER": "#2b2d30", "BORDER_STRONG": "#43484e",
        "ACCENT": "#0ac8b9", "WARN": "#e3ae28", "DANGER": "#e84057", "OK": "#5ad0ac",
        "TIER_COLORS": {"S": "#e3ae28", "A": "#41c8f6", "B": "#5ad0ac", "C": "#acb9c3",
                        "D": "#6b7075", "": "#6b7075"},
    },
    # Vercel Geist: thang xam bao hoa 0% o CA 10 buoc, toan bo mau nam o mau nhan.
    "geist": {
        "BG": "#0a0a0a", "SURFACE_1": "#111111", "SURFACE_2": "#171717", "SURFACE_3": "#222222",
        "BORDER": "#282828", "BORDER_STRONG": "#3d3d3d",
        "ACCENT": "#0070f3", "WARN": "#f5a623", "DANGER": "#e5484d", "OK": "#45d483",
        "TIER_COLORS": {"S": "#0070f3", "A": "#45d483", "B": "#f5a623", "C": "#8f8f8f",
                        "D": "#5c5c5c", "": "#8f8f8f"},
    },
    # Linear: nen sau nhat trong nhom (#08090a), mau nhan tim cham (iris).
    "linear": {
        "BG": "#08090a", "SURFACE_1": "#0f1011", "SURFACE_2": "#16181a", "SURFACE_3": "#1f2124",
        "BORDER": "#24282c", "BORDER_STRONG": "#2a2e33",
        "ACCENT": "#5e6ad2", "WARN": "#f2b25c", "DANGER": "#eb5757", "OK": "#4cb782",
        "TIER_COLORS": {"S": "#7c8aff", "A": "#4cb782", "B": "#f2b25c", "C": "#8a8f98",
                        "D": "#5b6068", "": "#8a8f98"},
    },
    # Semi Design (ByteDance): con mot hoi lanh (8% bao hoa), xanh sang.
    "semi": {
        "BG": "#16161a", "SURFACE_1": "#1c1d22", "SURFACE_2": "#232429", "SURFACE_3": "#35363c",
        "BORDER": "#2f3036", "BORDER_STRONG": "#4f5159",
        "ACCENT": "#54a9ff", "WARN": "#f7c034", "DANGER": "#f54e4e", "OK": "#30c9c9",
        "TIER_COLORS": {"S": "#54a9ff", "A": "#30c9c9", "B": "#f7c034", "C": "#7b7c85",
                        "D": "#5a5b63", "": "#7b7c85"},
    },
    # Arco (ByteDance) + xanh ngoc lam: mau chua bi esports-vang hay SaaS-xanh chiem.
    "teal": {
        "BG": "#17171a", "SURFACE_1": "#1d1d20", "SURFACE_2": "#232326", "SURFACE_3": "#2e2e30",
        "BORDER": "#303033", "BORDER_STRONG": "#48484a",
        "ACCENT": "#30c9c9", "WARN": "#f7c034", "DANGER": "#f54e4e", "OK": "#57d675",
        "TIER_COLORS": {"S": "#30c9c9", "A": "#6bb7ff", "B": "#f7c034", "C": "#7a7a7d",
                        "D": "#5a5a5d", "": "#7a7a7d"},
    },
    # Ant Design nen den sau + tim (mau ByteDance danh cho boi canh AI).
    "violet": {
        "BG": "#0d0d0f", "SURFACE_1": "#141416", "SURFACE_2": "#1b1b1f", "SURFACE_3": "#26262b",
        "BORDER": "#2a2a2f", "BORDER_STRONG": "#424247",
        "ACCENT": "#9f7aea", "WARN": "#f7c034", "DANGER": "#f54e4e", "OK": "#4ade9b",
        "TIER_COLORS": {"S": "#9f7aea", "A": "#54a9ff", "B": "#f7c034", "C": "#77777e",
                        "D": "#56565c", "": "#77777e"},
    },
    # --- Tu dot thu ui-ux-pro-max (2026-12-03): uupm-devtool = MAC DINH theme toi, uupm-gaming = tuy chon ----------
    # Gaming: nen #0F0F23, the #1E1C35, tim #7C3AED. #7C3AED chi 2,6:1 tren thanh tua (#27273B) -> nang
    # thanh #884DEF (>= 3:1, chu trang van 4,8:1); chu/vien accent dung tim nhat #A78BFA; vien chinh
    # #4C1D95 chi ~1,5:1 -> vien nut dung #8B5CF6; do #EF4444 4,4:1 tren the -> #F04B4B.
    "uupm-gaming": {
        "BG": "#0F0F23", "SURFACE_1": "#17172C", "SURFACE_2": "#1E1C35", "SURFACE_3": "#27273B",
        "BORDER": "#4C1D95", "BORDER_STRONG": "#8B5CF6",
        "ACCENT": "#884DEF", "WARN": "#f5b544", "DANGER": "#F04B4B", "OK": "#009E73",
        "TIER_COLORS": {"S": "#F43F5E", "A": "#A78BFA", "B": "#7aa2ff", "C": "#94A3B8",
                        "D": "#94A3B8", "": "#94A3B8"},
        "OVERRIDES": {
            "TEXT": "#E2E8F0", "TEXT_2": "rgba(226,232,240,0.72)", "TEXT_MUTED": "#94A3B8",
            "TEXT_FAINT": "rgba(148,163,184,0.5)", "ON_ACCENT": "#FFFFFF", "ACCENT_INK": "#A78BFA",
        },
    },
    # DevTool: nen slate #0F172A, xanh la #22C55E (chu tren nut: #0F172A). Vien #475569 chi ~2,1:1 ->
    # vien nut dung #64748B; do #EF4444 4,2:1 tren the -> #F05252.
    "uupm-devtool": {
        "BG": "#0F172A", "SURFACE_1": "#151D30", "SURFACE_2": "#1B2336", "SURFACE_3": "#272F42",
        "BORDER": "#475569", "BORDER_STRONG": "#64748B",
        "ACCENT": "#22C55E", "WARN": "#f5b544", "DANGER": "#F05252", "OK": "#009E73",
        "TIER_COLORS": {"S": "#f5b544", "A": "#22C55E", "B": "#7aa2ff", "C": "#94A3B8",
                        "D": "#94A3B8", "": "#94A3B8"},
        "OVERRIDES": {
            "TEXT": "#F8FAFC", "TEXT_2": "rgba(248,250,252,0.72)", "TEXT_MUTED": "#94A3B8",
            "TEXT_FAINT": "rgba(148,163,184,0.5)", "ON_ACCENT": "#0F172A",
        },
    },
    # DOI CHUNG: bang mau cu, do tu blitz.gg. Giu lai de so sanh chu khong de dung:
    # nen bao hoa 22% (chuan hien dai <= 8%) va vang nam dung o cho cua mau CANH BAO.
    "blitz": {
        "BG": "#14171f", "SURFACE_1": "#171a21", "SURFACE_2": "#1a1d23", "SURFACE_3": "#23262d",
        "BORDER": "#31343a", "BORDER_STRONG": "#43464d",
        "ACCENT": "#f4af25", "WARN": "#e8935c", "DANGER": "#e84057", "OK": "#30d9d3",
        "TIER_COLORS": {"S": "#f4af25", "A": "#30d9d3", "B": "#9dd5d7", "C": "#c0d4d8",
                        "D": "#585c65", "": "#585c65"},
    },
}

ACTIVE = "arena"

BG = SURFACE_1 = SURFACE_2 = SURFACE_3 = BORDER = BORDER_STRONG = ""
ACCENT = WARN = DANGER = OK = ""
ACCENT_FILL = ""
TIER_COLORS: dict[str, str] = {}

TEXT = "rgba(255,255,255,0.92)"
TEXT_2 = "rgba(255,255,255,0.62)"
TEXT_MUTED = "rgba(255,255,255,0.55)"   # >= 4,5:1 tren moi be mat toi (truoc: 0,42 -> 3,9:1)
TEXT_FAINT = "rgba(255,255,255,0.28)"


# --- theme sang / toi (docs/ui-overhaul/visual-polish.md, V1) -----------------
# Cac bien module o tren (BG, TEXT, ACCENT, TIER_COLORS, BAND_COLORS...) la bang mau TOI co dinh:
# overlay tren video va overlay live doc chung, nen KHONG doi theo theme. Cua so replay doc
# mau theo che do qua `C.<TEN>` (xem `tokens`).
MEDIA_BG = "#07090d"            # nen vung video: toi o moi theme
CHIP_TEXT = "#000000"           # chu tren chip Wong (nen Wong, chu den) - dung o ca hai theme
DOT_UNKNOWN = "#737a8c"         # man chua biet dai (chua phat qua / chua co nhan); #6b7080 -> #737a8c de >= 3:1 tren muted #272F42 cua uupm

# Ban CHU cua mau Wong cho theme sang (nen Wong tren trang chi ~2:1).
LIGHT_INK = {
    "#E69F00": "#976800", "#CC79A7": "#B94786", "#56B4E9": "#1777AE",
    "#009E73": "#007F5D", "#D55E00": "#BB5300",
}

# Theme toi: #D55E00 chi 4,46:1 tren be mat the -> ban sang hon mot chut cho CHU / vien (chip van dung #D55E00).
DARK_INK = {"#D55E00": "#E8681A"}

# Theme sang (chot 2026-12-03, docs/ui-overhaul/layout-rework.md): bang "uupm-analytics" - nen #F8FAFC, chu navy,
# nhan #1E40AF. Dieu chinh de dat tuong phan: vien #DBEAFE chi 1,2:1 (giu cho BORDER trang tri) -> BORDER_STRONG
# #3B82F6 (3,7:1); cam #D97706 chi 3,2:1 lam chu -> WARN_INK #B45309; tier B ngoc dam #0F766E (xanh duong trung Reroll).
LIGHT: dict[str, object] = {
    "BG": "#F8FAFC", "SURFACE_1": "#FFFFFF", "SURFACE_2": "#FFFFFF", "SURFACE_3": "#E9EEF6",
    "BORDER": "#DBEAFE", "BORDER_STRONG": "#3B82F6",
    "TEXT": "#1E3A8A", "TEXT_2": "#475569", "TEXT_MUTED": "#5B6B82", "TEXT_FAINT": "rgba(71,85,105,0.55)",
    "ACCENT": "#1E40AF", "ON_ACCENT": "#FFFFFF", "ACCENT_INK": "#1E40AF",
    "PROGRESS": "#64748B",       # phan da xem tren thanh tua: xam slate trung tinh, khong lan voi dai "Khop" xanh
    "WARN": "#D97706", "ON_WARN": "#000000", "WARN_INK": "#B45309",
    "OK_INK": "#007F5D", "DANGER_INK": "#DC2626",
    "TIER_COLORS": {"S": "#B45309", "A": "#1E40AF", "B": "#0F766E", "C": "#475569",
                    "D": "#475569", "": "#475569"},
}

TOKENS: dict[str, dict[str, object]] = {"dark": {}, "light": LIGHT}
MODE = "dark"


def _dark_tokens() -> dict[str, object]:
    pal = PALETTES[ACTIVE]
    tokens_ = {
        **{k: pal[k] for k in ("BG", "SURFACE_1", "SURFACE_2", "SURFACE_3", "BORDER")},
        # vien nut/o chon la thanh phan giao dien: can >= 3:1 (palette goc chi ~1,5:1)
        "BORDER_STRONG": (pal["BORDER_STRONG"] if contrast(str(pal["BORDER_STRONG"]), str(pal["SURFACE_2"])) >= 3
                          else "#66738a"),
        "TEXT": TEXT, "TEXT_2": TEXT_2, "TEXT_MUTED": TEXT_MUTED, "TEXT_FAINT": TEXT_FAINT,
        "ACCENT": pal["ACCENT"], "ON_ACCENT": "#06110f", "ACCENT_INK": pal["ACCENT"],
        "PROGRESS": "#94A3B8",
        "WARN": pal["WARN"], "ON_WARN": "#0a0d13", "WARN_INK": pal["WARN"],
        "OK_INK": pal["OK"], "DANGER_INK": DARK_INK.get(str(pal["DANGER"]).upper(), pal["DANGER"]),
        "TIER_COLORS": {k: (v if contrast(v, str(pal["SURFACE_2"])) >= 4.5 else "#8b95a7")     # bac D xam nham: nang len de doc duoc
                        for k, v in dict(pal["TIER_COLORS"]).items()},
    }
    tokens_.update(pal.get("OVERRIDES", {}))               # chu / chu-tren-accent rieng cua bang (uupm-*)
    return tokens_


class _Colors:
    """`C.SURFACE_1` = token cua che do dang dung. Doc LUC VE/LUC DUNG, khong luu lai luc import."""

    def sync(self) -> None:
        self.__dict__.update(TOKENS[MODE])


C = _Colors()


def tokens(mode: str) -> dict[str, object]:
    return TOKENS[mode]


def set_mode(mode: str) -> str:
    """Chon che do mau hieu luc cho widget cua cua so ('dark' | 'light'). Khong dong den overlay."""
    global MODE
    if mode not in ("dark", "light"):
        raise ValueError(f"che do mau khong hop le: {mode!r}")
    MODE = mode
    C.sync()
    return mode


def ink(color: str) -> str:
    """Mau CHU/VIEN cua mot mau Wong: o theme toi la chinh no, o theme sang la ban dam hon (vang: khong co)."""
    if MODE == "dark":
        return DARK_INK.get(color.upper(), color)
    return LIGHT_INK.get(color.upper(), C.TEXT_2)


def band_ink(key: str) -> str:
    """Mau chu/cham cua mot dai theo theme ('close' = chu phu)."""
    return C.TEXT_2 if key == "close" else ink(BAND_COLORS[key])


def tier_ink(tier: str) -> str:
    tiers = C.TIER_COLORS
    return tiers.get((tier or "").upper(), tiers[""])

# Do hiem cua loi trong game. "Ngoc sac" khong co mau don nao dung -> dai chuyen mau.
RARITY = {
    1: ("bạc", "#a6acb9", "#a6acb9"),
    2: ("vàng", "#ffbf50", "#ffbf50"),
    3: ("ngọc sắc", "#9b8cff", "#5ecfd6"),
}

# Mau theo HUONG di (directional) - bang Wong (an toan mu mau), khong con cap do-xanh la.
# Co dinh qua moi bang mau: nguoi choi hoc mau cua huong mot lan roi nhan ra no o
# panel, overlay tren video va overlay trong tran. Mau luon di kem token chu.
PLAN_COLORS = {
    "fast9": "#E69F00", "fast8": "#CC79A7", "reroll": "#56B4E9",
}
# Nhan the "Fast8/9" gop hai huong fast: chip hai nua mau F9 | F8, khong them mau moi
# (luc #009E73 cu trung dai "Khop"). "Fast9" dung thang mau F9 (khoa "fast9").
PLAN_SPLIT = {"fast89": ("fast9", "fast8")}
# Token chu ngan (F9/F8/R) lay tu config huong, canh `label`, de khong lech voi engine.
PLAN_TOKENS: dict[str, str] = {
    p.key: p.token for p in PlanSettings.from_config(ScoringConfig.load(WEIGHTS_PATH)).plans
}
# Dai chenh diem (src/replay/bands.py): mau luon di kem dau + chu cua dai.
BAND_COLORS = {"match": "#009E73", "close": TEXT_2, "off": "#E69F00", "far": "#D55E00"}
PLAN_FALLBACK = "#a6acb9"


def plan_color(key: str) -> str:
    """Mot mau cua khoa; khoa ghep (PLAN_SPLIT) lay mau dau - ve du hai nua thi dung `plan_fills`."""
    return PLAN_COLORS.get(PLAN_SPLIT.get(key, (key,))[0], PLAN_FALLBACK)


def plan_fills(key: str) -> tuple[str, ...]:
    """Cac mau nen chip cua khoa, trai -> phai: mot mau, hoac hai nua voi khoa ghep."""
    return tuple(plan_color(k) for k in PLAN_SPLIT.get(key, (key,)))


def apply(name: str) -> str:
    """Doi bang mau dang dung. Tra ve ten da ap dung."""
    global ACTIVE, ACCENT_FILL, TIER_COLORS
    palette = PALETTES[name]
    ACTIVE = name
    for key, value in palette.items():
        if key == "OVERRIDES":                              # chi cho token cua so, khong dong den bien overlay
            continue
        globals()[key] = dict(value) if isinstance(value, dict) else value
    ACCENT_FILL = _alpha(str(palette["ACCENT"]), 0.12)
    TOKENS["dark"] = _dark_tokens()
    C.sync()
    return name


def toggle() -> str:
    names = list(PALETTES)
    return apply(names[(names.index(ACTIVE) + 1) % len(names)])


# Be Vietnam Pro: chu than, thiet ke cho tieng Viet. Chakra Petch: tieu de, so,
# nhan viet hoa - kieu esports, co dau tieng Viet. Dong goi o assets/fonts (OFL),
# nap bang `load_fonts()`; thieu file thi roi ve Segoe UI.
FONT = "'Be Vietnam Pro', 'Segoe UI', sans-serif"
DISPLAY = "'Chakra Petch', 'Segoe UI', sans-serif"
MONO = DISPLAY
# Ban dung TRONG rich text: style='...' bao bang nhay don, nen ten font phai dung nhay kep.
DISPLAY_HTML = DISPLAY.replace("'", '"')
FONT_HTML = FONT.replace("'", '"')
FONT_DIR = __import__("pathlib").Path(__file__).resolve().parents[2] / "assets" / "fonts"


def load_fonts() -> list[str]:
    """Dang ky font dong goi voi Qt. Goi sau khi co QApplication. Tra ve ho font da nap."""
    from PyQt6 import QtGui  # noqa: PLC0415

    families: list[str] = []
    for path in sorted(FONT_DIR.glob("*.ttf")):
        font_id = QtGui.QFontDatabase.addApplicationFont(str(path))
        families += QtGui.QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
    return sorted(set(families))
# Blitz chi dung 7 co chu trong toan bo UI du lieu, khong co gi lon hon 22px.
SIZES = {"xs": 11, "sm": 12, "md": 13, "base": 14, "lg": 16, "xl": 20, "xxl": 24}
SPACE = (4, 8, 12, 16, 20)
RADIUS = 10

# Danh dau lua chon nen chon: nen accent 15% + chu accent, hoac vien 2px.
# Blitz KHONG dung thanh ben trai, khong sao, khong vien day.
ACCENT_SELECT = 0.15
# Than the nhuom mau tier 8%, hover 10%, vien 20% - mot token dung o bon do manh.
TIER_BODY = 0.08
TIER_RAIL = 0.50
DISABLED_OPACITY = 0.38


@dataclass(frozen=True)
class TierStyle:
    """Mot bac tier = ba gia tri: chu, vien, nen."""

    text: str
    border: str
    fill: str


def tier_style(tier: str) -> TierStyle:
    color = TIER_COLORS.get((tier or "").upper(), TIER_COLORS[""])
    return TierStyle(text=color, border=_alpha(color, 0.88), fill=_alpha(color, 0.12))


def rarity_style(tier: int | None) -> tuple[str, str, str]:
    """(ten, mau trai, mau phai) - hai mau bang nhau tru 'ngoc sac'."""
    return RARITY.get(int(tier or 0), ("", BORDER, BORDER))


def _rgb(color: str) -> tuple[float, float, float, float]:
    """'#rrggbb' hoac 'rgba(r,g,b,a)' -> (r, g, b, a)."""
    color = color.strip()
    if color.startswith("#"):
        h = color.lstrip("#")
        return (*(float(int(h[i:i + 2], 16)) for i in (0, 2, 4)), 1.0)
    if color.lower().startswith("rgb"):
        nums = [float(x) for x in color[color.index("(") + 1:color.rindex(")")].split(",")]
        return nums[0], nums[1], nums[2], (nums[3] if len(nums) > 3 else 1.0)
    raise ValueError(f"không đọc được màu {color!r}")


def contrast(fg: str | tuple, bg: str | tuple) -> float:
    """Ti le tuong phan WCAG 2.x. Chu/nen co alpha duoc tron len nen opaque dang sau (den)."""
    def parse(c):
        return _rgb(c) if isinstance(c, str) else (*map(float, c[:3]), (c[3] / 255 if len(c) > 3 else 1.0))

    def lum(rgb):
        lin = [(v / 255) / 12.92 if v / 255 <= 0.03928 else (((v / 255) + 0.055) / 1.055) ** 2.4 for v in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    br, bgc, bb, ba = parse(bg)
    bg_rgb = (br * ba, bgc * ba, bb * ba)             # nen trong suot -> tron len den
    r, g, b, a = parse(fg)
    fg_rgb = tuple(c * a + k * (1 - a) for c, k in zip((r, g, b), bg_rgb))
    hi, lo = sorted((lum(fg_rgb), lum(bg_rgb)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _alpha(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha:.2f})"


# --- stylesheet ---------------------------------------------------------------

# Thang chu 12/14/16/22, hai do dam 400/600 (docs/ui-overhaul/visual-polish.md L5).
TYPE = {"caption": 12, "body": 14, "title": 16, "display": 22}
CONTROL_H = 32                  # nut / tab: 28-32 px


def qcolor(css: str):
    """'#rrggbb' hoac 'rgba(r,g,b,a)' -> QColor (QColor(str) khong doc duoc rgba)."""
    from PyQt6 import QtGui  # noqa: PLC0415

    r, g, b, a = _rgb(css)
    return QtGui.QColor(int(r), int(g), int(b), round(a * 255))


QSS_TEMPLATE = string.Template("""
QWidget { background: ${BG}; color: ${TEXT}; font-family: ${FONT}; font-size: ${body}px; }
QMainWindow, QDialog { background: ${BG}; }
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
QFrame#card { background: ${SURFACE_2}; border: 1px solid ${BORDER}; border-radius: ${RADIUS}px; }
QFrame#bar { background: ${SURFACE_1}; border: 1px solid ${BORDER}; border-radius: ${RADIUS}px; }
QFrame#header { background: ${SURFACE_1}; border: 1px solid ${BORDER}; border-radius: ${RADIUS}px; }
QFrame#plain, QWidget#plain { background: transparent; border: none; }
QLabel { background: transparent; }
QLabel[role="body"] { font-size: ${body}px; }
QLabel[role="strong"] { font-size: ${body}px; font-weight: 600; }
QLabel[role="secondary"] { color: ${TEXT_2}; font-size: ${body}px; }
QLabel[role="caption"] { color: ${TEXT_2}; font-size: ${caption}px; }
QLabel[role="hint"] { color: ${TEXT_MUTED}; font-size: ${caption}px; }
QLabel[role="overline"] { color: ${TEXT_2}; font-size: ${caption}px; font-weight: 600;
    letter-spacing: 1px; font-family: ${DISPLAY}; }
QLabel[role="title"] { font-size: ${title}px; font-weight: 600; font-family: ${DISPLAY}; }
QLabel[role="display"] { font-size: ${display}px; font-weight: 600; font-family: ${DISPLAY}; }
QLabel[role="warn"] { color: ${WARN_INK}; font-size: ${caption}px; }
QLabel[role="key"] { color: ${ACCENT_INK}; font-family: ${DISPLAY}; font-weight: 600; }
QLabel[role="mono"] { color: ${TEXT_2}; font-family: ${DISPLAY}; }
QLabel#chip { background: ${SURFACE_2}; border: 1px solid ${BORDER}; border-radius: 8px; padding: 4px 12px; }
QLabel#logo { color: ${ACCENT_INK}; font-family: ${DISPLAY}; font-weight: 600; font-size: 18px;
    letter-spacing: 2px; }
QLabel#logosub { color: ${TEXT_2}; font-family: ${DISPLAY}; font-weight: 600; font-size: ${caption}px;
    letter-spacing: 2px; }
QPushButton {
    background: transparent; color: ${TEXT_2}; border: 1px solid ${BORDER_STRONG};
    border-radius: 8px; padding: 0 12px; font-family: ${DISPLAY}; font-weight: 600;
    font-size: ${body}px; min-height: ${CONTROL_H_C}px; max-height: ${CONTROL_H_C}px;
}
QPushButton:hover { background: ${SURFACE_3}; color: ${TEXT}; border-color: ${ACCENT_INK}; }
QPushButton:pressed { background: ${ACCENT_SOFT}; }
QPushButton:disabled { color: ${TEXT_FAINT}; border-color: ${BORDER}; }
QPushButton[role="primary"] { background: ${ACCENT}; color: ${ON_ACCENT}; border: 1px solid ${ACCENT}; }
QPushButton[role="primary"]:hover { background: ${ACCENT_HOVER}; color: ${ON_ACCENT}; }
QPushButton[role="icon"] { padding: 0; }
QPushButton#play { padding: 0; min-width: 36px; max-width: 36px; min-height: 36px; max-height: 36px;
    border-radius: 19px; }
QPushButton[role="section"] { border: none; background: transparent; color: ${TEXT_2}; text-align: left;
    padding: 0 4px; font-size: ${caption}px; letter-spacing: 1px; }
QPushButton[role="section"]:hover { background: transparent; color: ${TEXT}; border: none; }
QPushButton[role="tab"] {
    border: 1px solid transparent; border-radius: 16px; padding: 0 16px; color: ${TEXT_2};
}
QPushButton[role="tab"]:hover { background: ${SURFACE_3}; color: ${TEXT}; border-color: transparent; }
QPushButton[role="tab"]:checked { background: ${ACCENT_SOFT}; color: ${ACCENT_INK}; border-color: ${ACCENT_INK}; }
QMenu { background: ${SURFACE_2}; color: ${TEXT}; border: 1px solid ${BORDER_STRONG}; border-radius: 8px;
    padding: 4px; }
QMenu::item { padding: 6px 16px 6px 12px; border-radius: 4px; }
QMenu::item:selected { background: ${SURFACE_3}; color: ${TEXT}; }
QComboBox QAbstractItemView { background: ${SURFACE_2}; color: ${TEXT}; selection-background-color: ${SURFACE_3};
    selection-color: ${TEXT}; border: 1px solid ${BORDER_STRONG}; }
QListWidget#reviewlist { background: ${SURFACE_1}; border: 1px solid ${BORDER}; border-radius: ${RADIUS}px;
    outline: none; }
QListWidget#reviewlist::item { padding: 8px 12px; color: ${TEXT}; }
QListWidget#reviewlist::item:hover { background: ${SURFACE_3}; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: ${BORDER_STRONG}; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QToolTip { background: ${SURFACE_3}; color: ${TEXT}; border: 1px solid ${BORDER_STRONG};
    padding: 6px 8px; border-radius: 6px; }
""")


def qss(mode: str | None = None) -> str:
    """QSS goc cua cua so, render tu token cua `mode` (mac dinh: che do dang dung). Widget tu ve doc `C`."""
    tok = TOKENS[mode or MODE]
    values = {k: v for k, v in tok.items() if isinstance(v, str)}
    values.update(
        FONT=FONT, DISPLAY=DISPLAY, RADIUS=RADIUS, CONTROL_H=CONTROL_H, CONTROL_H_C=CONTROL_H - 2,
        ACCENT_SOFT=_alpha(str(tok["ACCENT"]), 0.14), ACCENT_HOVER=_alpha(str(tok["ACCENT"]), 0.85),
        **TYPE,
    )
    return QSS_TEMPLATE.substitute(values)


apply(ACTIVE)
