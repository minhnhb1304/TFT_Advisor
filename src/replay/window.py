"""Cua so replay: phat video, hien loi khuyen tu LiveSession (moc M1).

VO MONG. Quy tac duy nhat, va la quy tac sua loi #3 cua buoi test 2026-09-16:

    Cua so KHONG doc the, KHONG doc HUD, KHONG tu dung GameState.

No chi: lay khung tu video, day sang luong phan tich, roi hien thu nhan lai.
Moi so tren man hinh deu den tu `AdviceReady` - dung trang thai da duoc dung
de tinh ra xep hang do, khong phai mot ban do lai cua rieng giao dien.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import cv2
from PyQt6 import QtCore, QtGui, QtWidgets

from ..capture.frame_source import Frame, format_ref
from ..capture.regions import ScreenRegions
from ..decision.advisor import Advisor
from ..knowledge.augment_features import FeatureTable
from ..knowledge.name_index import NameIndex
from ..live.card_reader import GeminiCardReader, HybridCardReader, OcrCardReader
from ..live.events import AdviceReady, Cleared, Idle, Status
from ..live.item_tracker import default_item_tracker
from ..live.session import LiveSession
from ..eval.dataset_split import data_patch_for
from ..utils.settings import Settings
from ..vision.held_augments import HeldAugmentTracker, IconBank
from ..vision.hud_reader import HudReader
from ..vision.reroll_buttons import RerollButtonReader
from . import icons, overlay, theme, theming, widgets
from .choice_source import ChoiceSource
from .detail import build_detail, plan_sentence, plan_summary
from .review import ChoiceVM, GameReviewVM, _plan_tag, _ranking, build_choice, build_guess
from .scan import ScreenMarker
from .viewmodel import (CardLabelVM, PlanMarkVM, SlotVM, VerdictVM, apply_plan, build_card_labels, build_plans,
                        build_view, hud_only, plan_marks, with_hud, with_plan_totals)
from .worker import AnalysisWorker, ScanWorker

# Du lieu overlay video: (cot, ket luan, nhan ban chat, dau huong).
OverlayData = tuple[list[SlotVM], VerdictVM, list[CardLabelVM], list[PlanMarkVM]]


def build_session(
    regions: ScreenRegions,
    settings: Settings,
    name_index: NameIndex,
    card_reader: str = "ocr",
    source_id: str = "",
) -> LiveSession:
    """Dung LiveSession y het cach vo live se dung - do la diem cua M1."""
    if card_reader in ("gemini", "hybrid"):
        from ..vision.augment_reader import AugmentReader

        reader: Any = GeminiCardReader(AugmentReader.load(regions))
        if card_reader == "hybrid":
            reader = HybridCardReader(_ocr_reader(regions, settings, name_index), reader)
    else:
        reader = _ocr_reader(regions, settings, name_index)
    return LiveSession(
        card_reader=reader,
        hud_reader=HudReader.load(regions),
        reroll_reader=RerollButtonReader.load(regions),
        advisor=Advisor(settings=settings),
        regions=regions,
        source_id=source_id,
        held_tracker=_held_tracker(settings),
        item_tracker=default_item_tracker(settings.root),
    )


def _ocr_reader(regions: ScreenRegions, settings: Any, name_index: NameIndex) -> OcrCardReader:
    """Bo doc OCR, kem luot chao + bac de chot loi ho nhieu bac tu tieu de."""
    path = settings.path("augment_features")
    features = FeatureTable.load(path) if path.exists() else FeatureTable.empty()
    return OcrCardReader(
        regions, name_index,
        offer_rounds={a: f.offer_rounds for a, f in features.features.items()},
        rarity={a: f.tier for a, f in features.features.items()},
    )


def _held_tracker(settings: Any) -> HeldAugmentTracker:
    """Bo doc loi da chon. Mau chinh cat tu the loi; icon CDragon chi la du phong,
    nen thieu `data/augment_icons` (chua chay fetch_augment_icons) van chay."""
    icons = Path(settings.root) / "data" / "augment_icons"
    path = settings.path("augment_features")
    features = FeatureTable.load(path) if path.exists() else FeatureTable.empty()
    return HeldAugmentTracker(
        IconBank(icons),
        {a: f.offer_rounds for a, f in features.features.items()},
        {a: f.tier for a, f in features.features.items()},
    )


# Bam moc thi tua toi truoc man chon loi chung nay giay: man che vang/cap/mau,
# nen can it nhat mot lan doc HUD ben ngoai (`LiveSession.hud_every_s` = 3 s).
# 5 s roi dung hieu ung chuyen vong (HUD an ~6 s truoc man) - minh_07 4-2.
MARKER_LEAD_S = 10.0
# Phim N / Shift+N / Home / End: toi truoc man mo chung nay giay - kip thay luc man hien ra.
NAV_LEAD_S = 2.0
TAB_SCREEN, TAB_REVIEW = 0, 1
STRIP_RESERVE_H = 212      # cho dai trang thai duoi video (4 y ly do): dung de tinh be rong cot video

KEY_HELP = (
    ("N / Shift+N", "màn chọn lõi kế / trước"),
    ("Home / End", "màn đầu / màn cuối"),
    ("Space", "phát / dừng"),
    ("← / →", "lùi / tới 5 giây"),
    (", / .", "lùi / tiến một khung (khi đang dừng)"),
    ("A", "bật / tắt viền “bạn chọn” và “gợi ý” trên video"),
    ("O", "chế độ overlay: gọn → đầy đủ → tắt"),
    ("T", "giao diện: tự động → sáng → tối"),
    ("G", "chế độ đoán trước: dừng ở màn chọn lõi, ẩn gợi ý"),
    ("1 / 2 / 3", "chốt ô bạn đoán (khi đang đoán) rồi xem gợi ý"),
    ("F3", "đọc lại thẻ (và phân tích lại cả ván)"),
    ("?", "bảng phím này"),
    ("Esc / Q", "đóng bảng phím, hoặc thoát"),
)


class ReplayWindow(QtWidgets.QMainWindow):
    """Trinh phat video kem bang co van."""

    def __init__(
        self,
        video_path: str,
        *,
        regions_path: str = "config/screen_regions.yaml",
        card_reader: str = "ocr",
        analysis_fps: float = 5.0,
        palette: str = "uupm-devtool",
        patch: str | None = "auto",
        theme_mode: str | None = None,
    ) -> None:
        super().__init__()
        theme.load_fonts()
        theme.apply(palette)                  # bang mau TOI (overlay + theme toi); theme sang co token rieng
        self.theme = theming.ThemeManager(mode=theme_mode, parent=self)       # None = lua chon da luu
        if patch == "auto":
            patch = data_patch_for(Path(video_path).stem)
        self.settings = Settings.load().for_patch(patch)
        self.regions = ScreenRegions.load(regions_path)
        self.name_index = NameIndex.load(self.settings.path("name_index"))
        self.card_reader_name = card_reader
        self.analysis_fps = analysis_fps

        self.markers: list[ScreenMarker] = []
        self.features = None
        self.scan_worker: ScanWorker | None = None
        self.playback_speed = 1.0
        self.is_playing = False
        self._last_submit_t = float("-inf")
        # Overlay ve len video: (cot the, ket luan) cua lan khuyen gan nhat.
        self.overlay_mode = overlay.OverlayMode.COMPACT
        self._overlay: OverlayData | None = None
        # Thanh chon huong: overlay video theo huong nay (D1); tab Chi tiet / Toan van van theo huong trong nhan.
        self.plan_choice = theming.load_plan()
        self._screen_visible = False
        self._frame = None
        # P3: "Ban chon" / tong ket van. `review` giu ket qua tung man; `_screen_events` giu lan khuyen
        # cuoi cua moi man de cham lai khi dai icon bao loi vua chon (den tre sau man).
        self.choices = ChoiceSource()
        self.review = GameReviewVM()
        self._screen_events: dict[str, AdviceReady] = {}
        self._held_seen: set[str] = set()
        self._choice: ChoiceVM | None = None
        self._shown_stage = ""
        # Vien review (goi y / ban chon) tat mac dinh: overlay giu nhu mot van that, so sanh nam o panel ngoai video (nguoi choi 2026-12-07); phim A bat lai.
        self.show_borders = False
        self.analyzing = False
        # Cache phan tich ca van (theo chi so man): ket qua nay thang ket qua phat truc tiep, vi nhay
        # giua van thi mat loi da cam o cac man truoc -> diem huong lech (minh_11 3-2: -0,05 vs -0,01).
        self._full_events: dict[int, AdviceReady] = {}
        self._full_choices: dict[int, ChoiceVM] = {}
        # P4 doan truoc: `_guess_pending` = man dang an cho nguoi xem bam 1/2/3; `_guesses` theo man.
        self.guess_mode = False
        self._guess_pending: AdviceReady | None = None
        self._guesses: dict[str, ChoiceVM] = {}
        self._current_event: AdviceReady | None = None
        self.help_dialog: QtWidgets.QDialog | None = None
        self.frame_index = 0

        self._init_ui()
        self._clear_panel("Đang quét video…")
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._next_frame)

        session = build_session(
            self.regions,
            self.settings,
            self.name_index,
            card_reader,
            source_id=Path(video_path).stem,
        )
        self.features = getattr(getattr(session.advisor, "augment_advisor", None), "features", None)
        self.worker = AnalysisWorker(session)
        self.worker.event.connect(self._on_event)
        self.worker.batch_event.connect(self._on_batch_event)
        self.worker.batch_done.connect(self._on_batch_done)
        self.worker.start()

        self.load_video(video_path)

    # -- giao dien ---------------------------------------------------------

    def _init_ui(self) -> None:
        self.setWindowTitle("TFT Advisory Agent — Replay")
        self.setMinimumSize(1300, 780)
        self.resize(1440, 860)
        self.setStyleSheet(theme.qss())

        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        layout = QtWidgets.QVBoxLayout(root)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(16)                      # K8: 8 px trong nhom, 16 px giua cac nhom

        # Header: ten app trai; phai = nut theme (icon) + menu "⋯" (mo / quet lai / doc lai the). Moc man o thanh tua.
        nav = QtWidgets.QFrame()
        nav.setObjectName("header")
        nav_layout = QtWidgets.QHBoxLayout(nav)
        nav_layout.setContentsMargins(16, 8, 8, 8)
        nav_layout.setSpacing(8)
        logo = QtWidgets.QLabel("TFT ADVISOR")
        logo.setObjectName("logo")
        nav_layout.addWidget(logo)
        sub = QtWidgets.QLabel("REPLAY")
        sub.setObjectName("logosub")
        nav_layout.addWidget(sub)
        nav_layout.addStretch()

        self.act_open = QtGui.QAction("Mở video khác", self)
        self.act_open.triggered.connect(self._choose_video)
        self.act_rescan = QtGui.QAction("Quét lại video", self)
        self.act_rescan.triggered.connect(self.start_scan)
        self.act_refresh = QtGui.QAction("Đọc lại thẻ", self)
        self.act_refresh.setShortcut(QtGui.QKeySequence("F3"))      # hien can phai trong menu; phim van chay khi menu dong
        self.act_refresh.triggered.connect(self.force_refresh)
        self.addAction(self.act_refresh)
        self.menu_more = QtWidgets.QMenu(self)
        self.menu_more.addActions([self.act_open, self.act_rescan, self.act_refresh])

        self.btn_theme = QtWidgets.QPushButton()
        self.btn_theme.setProperty("role", "icon")
        self.btn_theme.setIconSize(QtCore.QSize(18, 18))
        self.btn_theme.setFixedWidth(40)
        self.btn_theme.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.btn_theme.clicked.connect(self.cycle_theme)
        nav_layout.addWidget(self.btn_theme)
        self.btn_more = widgets.IconButton("more", "Thêm")
        self.btn_more.clicked.connect(self._open_more_menu)
        nav_layout.addWidget(self.btn_more)
        layout.addWidget(nav)

        content = QtWidgets.QHBoxLayout()
        content.setSpacing(16)

        # Trai: video (dung ti le khung) + thanh phat 2 hang -> dai trang thai va ly do.
        # Phai: ket luan ghim tren cung -> nut -> tab; cao du bao nhieu cung dung cho cot nay.
        left = QtWidgets.QVBoxLayout()
        left.setSpacing(8)
        left.setContentsMargins(0, 0, 0, 0)
        self.plan_bar = widgets.PlanBar(self.plan_choice)
        self.plan_bar.changed.connect(self.set_plan_choice)
        left.addWidget(self.plan_bar)
        self.video_label = widgets.VideoView()
        self.video_label.resized.connect(self._repaint)
        left.addWidget(self.video_label)

        # K1/K2: hang tren = timeline full-width; hang duoi = [man truoc][-5s][Phat][+5s][man sau] + gio ... toc do.
        controls = QtWidgets.QFrame()
        controls.setObjectName("bar")
        ctrl = QtWidgets.QVBoxLayout(controls)
        ctrl.setContentsMargins(12, 8, 12, 8)
        ctrl.setSpacing(8)
        self.timeline = widgets.Timeline()
        self.timeline.seek.connect(self.seek_to_seconds)
        self.timeline.round_clicked.connect(self.go_to_screen)
        ctrl.addWidget(self.timeline)

        row = QtWidgets.QHBoxLayout()
        row.setSpacing(8)
        self.btn_prev_screen = widgets.IconButton("prev", "Màn trước [Shift+N]")
        self.btn_prev_screen.clicked.connect(lambda: self.step_screen(-1))
        row.addWidget(self.btn_prev_screen)
        self.btn_back = QtWidgets.QPushButton("−5s")
        self.btn_back.setToolTip("Lùi 5 giây [←]")
        self.btn_play = widgets.IconButton("play", "Phát / dừng [Space]", ink="ON_ACCENT", size=18, width=38)
        self.btn_play.setObjectName("play")
        self.btn_play.setProperty("role", "primary")
        self.btn_play.clicked.connect(self.toggle_play)
        self.btn_fwd = QtWidgets.QPushButton("+5s")
        self.btn_fwd.setToolTip("Tới 5 giây [→]")
        for button, delta in ((self.btn_back, -5), (self.btn_fwd, 5)):
            button.setFixedWidth(48)
            button.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
            button.clicked.connect(lambda _=False, d=delta: self.seek_relative(d))
        self.btn_next_screen = widgets.IconButton("next", "Màn sau [N]")
        self.btn_next_screen.clicked.connect(lambda: self.step_screen(+1))
        for button in (self.btn_back, self.btn_play, self.btn_fwd, self.btn_next_screen):
            row.addWidget(button)
        row.addSpacing(8)                                    # nhom nut 8 px, nhom gio 16 px
        self.time_label = widgets._label("00:00 / 00:00", "mono", wrap=False)
        self.time_label.setFixedWidth(108)
        row.addWidget(self.time_label)
        row.addStretch(1)
        self.speed = QtWidgets.QComboBox()
        self.speed.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.speed.addItems(["1.0x", "2.0x", "4.0x", "8.0x"])
        self.speed.setMinimumWidth(84)
        self.speed.setFixedHeight(theme.CONTROL_H)
        self.speed.setToolTip("Tốc độ phát")
        self.speed.currentTextChanged.connect(self._on_speed)
        row.addWidget(self.speed)
        ctrl.addLayout(row)
        left.addWidget(controls)
        left.addSpacing(8)

        self.strip = widgets.StateStrip()
        left.addWidget(self.strip)
        left.addStretch(1)
        self.left_host = QtWidgets.QWidget()
        self.left_host.setObjectName("plain")
        self.left_host.setLayout(left)
        self.controls = controls
        self._nav = nav
        content.addWidget(self.left_host, stretch=13)

        right = QtWidgets.QVBoxLayout()
        right.setSpacing(8)
        self.bubble = widgets.ChoiceBubble()
        right.addWidget(self.bubble)
        self.analysis_note = widgets._label("", "warn")
        self.analysis_note.setVisible(False)
        right.addWidget(self.analysis_note)

        actions = QtWidgets.QHBoxLayout()
        actions.setSpacing(8)
        self.btn_explain = QtWidgets.QPushButton("Giải thích")
        self.btn_explain.setToolTip("Mở Chi tiết điểm của màn này")
        self.btn_explain.clicked.connect(self.explain)
        self.btn_next = widgets.KeyButton("Tiếp", "N")          # nut chinh cua cot phai; "Phat" la nut chinh cua thanh phat
        self.btn_next.setProperty("role", "primary")
        self.btn_next.setToolTip("Màn chọn lõi kế [N]")
        self.btn_next.clicked.connect(lambda: self.step_screen(+1))
        for button in (self.btn_explain, self.btn_next):
            button.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
            actions.addWidget(button, stretch=1)
        right.addLayout(actions)
        right.addSpacing(8)

        self.tabs = widgets.PillTabs()
        screen_page = QtWidgets.QWidget()
        screen_page.setObjectName("plain")
        page = QtWidgets.QVBoxLayout(screen_page)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(16)
        rows = QtWidgets.QWidget()
        rows.setObjectName("plain")
        rows_layout = QtWidgets.QVBoxLayout(rows)
        rows_layout.setContentsMargins(0, 0, 0, 0)
        rows_layout.setSpacing(8)
        self.columns = [widgets.SlotRow() for _ in range(3)]
        for column in self.columns:
            rows_layout.addWidget(column)
        page.addWidget(rows)
        self.plans = widgets.PlanPanel()
        page.addWidget(self.plans)
        self.detail_panel = widgets.DetailPanel()
        self.detail_section = widgets.CollapsibleSection("CHI TIẾT ĐIỂM", self.detail_panel)
        self.detail_section.toggled.connect(self._on_detail_toggled)
        page.addWidget(self.detail_section)
        page.addStretch(1)
        self.review_panel = widgets.ReviewPanel()
        self.review_panel.jump.connect(self._jump_to_time)
        self.review_panel.analyze.connect(self.analyze_all)
        self.tabs.addTab(screen_page, "Màn này")
        self.tabs.addTab(self.review_panel, "Toàn ván")
        right.addWidget(self.tabs, stretch=1)

        right_host = QtWidgets.QWidget()
        right_host.setObjectName("plain")
        right_host.setLayout(right)
        right_host.setMinimumWidth(430)
        content.addWidget(right_host, stretch=7)
        layout.addLayout(content, stretch=1)

        self._icon_buttons = [self.btn_prev_screen, self.btn_play, self.btn_next_screen, self.btn_more]
        self.theme.changed.connect(self._on_theme_changed)
        self._update_theme_button()

    def _open_more_menu(self) -> None:
        """Menu "⋯": can le phai theo nut."""
        size = self.menu_more.sizeHint()
        self.menu_more.popup(self.btn_more.mapToGlobal(QtCore.QPoint(self.btn_more.width() - size.width(), self.btn_more.height() + 4)))

    def _on_detail_toggled(self, is_open: bool) -> None:
        """Chi tiet mo: gap khoi "Theo huong di" de vua khung, khong phai cuon."""
        self.plans.set_folded(is_open)
        self.tabs.stack.updateGeometry()

    def explain(self) -> None:
        """Nut Giai thich: ve tab Man nay, mo Chi tiet diem va cuon toi do."""
        self.tabs.setCurrentIndex(TAB_SCREEN)
        self.detail_section.set_open(True)
        QtCore.QTimer.singleShot(0, lambda: self.tabs.scroll.ensureWidgetVisible(self.detail_section, 0, 8))

    def _fit_left_column(self) -> None:
        """Cot video vua khung hinh: be rong = chieu cao con lai * ti le khung, phan thua nhuong cho cot phai (L1)."""
        root = self.centralWidget()
        if root is None or self.video_label is None:
            return
        outer = root.layout()
        margins = outer.contentsMargins()
        chrome = margins.top() + margins.bottom() + outer.spacing() + 3 * 8      # 3 khoang 8 px trong cot trai
        spare = root.height() - self._nav.height() - chrome - self.controls.sizeHint().height() - STRIP_RESERVE_H
        aspect = self.video_label.aspect
        self.left_host.setMaximumWidth(max(widgets.VideoView.MIN_W, int(spare * aspect)))

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:    # noqa: N802
        super().resizeEvent(event)
        self._fit_left_column()

    def showEvent(self, event: QtGui.QShowEvent) -> None:        # noqa: N802
        super().showEvent(event)
        self._fit_left_column()

    # -- theme ---------------------------------------------------------------

    def cycle_theme(self) -> None:
        self.theme.cycle()

    def _update_theme_button(self) -> None:
        self.btn_theme.setIcon(theming.theme_icon(self.theme.mode, theme.C.TEXT))
        self.btn_theme.setToolTip("Theme [T]")
        self.btn_theme.setAccessibleName(f"Theme: {self.theme.label}")

    def _on_theme_changed(self, _effective: str) -> None:
        """Doi theme: render lai QSS cua cua so, ve lai widget co mau theo du lieu; widget tu ve doc token luc ve."""
        self.setStyleSheet(theme.qss())
        for widget in (self.strip, *self.columns, self.plans, self.bubble, self.detail_panel,
                       self.detail_section, *self._icon_buttons):
            widget.restyle()
        self.timeline.update()
        self._update_theme_button()
        self.update()

    # -- video -------------------------------------------------------------

    def load_video(self, path: str) -> None:
        self.video_path = path
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            QtWidgets.QMessageBox.critical(self, "Lỗi video", f"Không mở được:\n{path}")
            return
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 60.0
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.duration_s = self.total_frames / self.fps if self.fps else 0.0
        self.frame_index = 0
        self.ref_prefix = f"replay:{Path(path).stem}"
        width, height = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH), self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        self.video_label.set_aspect(width, height)
        self.setWindowTitle(f"TFT Advisory Agent — Replay — {Path(path).name}")
        self._update_timer()
        # Doi video = doi nguon: dat lai ca `source_id` lan bo dem van, khong chi
        # reset state. Chi goi `new_game()` thi video thu hai se mang khoa khoi
        # cua video thu nhat.
        self.worker.set_source(Path(path).stem)
        self.worker.cancel_batch()
        self._reset_review(path)
        self.seek_to_frame(0)
        self.start_scan()

    def _choose_video(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Chọn video", str(Path(self.video_path).parent), "Video (*.mp4 *.mkv *.avi *.mov)"
        )
        if path:
            self.load_video(path)

    def start_scan(self) -> None:
        if self.scan_worker is not None and self.scan_worker.isRunning():
            self.scan_worker.cancel()
            self.scan_worker.wait()
        self.timeline.set_data(self.duration_s, [], [])      # quet lai: bo cham man cu
        self.worker.cancel_batch()
        self._invalidate_full()
        self.act_rescan.setEnabled(False)
        self._clear_panel("Đang quét video để tìm các vòng chọn lõi…")
        self.scan_worker = ScanWorker(self.video_path, self.regions, self)
        self.scan_worker.progress.connect(self._on_scan_progress)
        self.scan_worker.finished_scan.connect(self._on_scan_done)
        self.scan_worker.start()

    def _on_scan_progress(self, _fraction: float, message: str) -> None:
        self.strip.set_data(self._last_strip, message)

    def _on_scan_done(self, markers: list) -> None:
        self.act_rescan.setEnabled(True)
        self._set_markers(markers)
        if not self.markers:
            self._clear_panel("Không thấy vòng chọn lõi nào — vẫn tua tay được.")
            return
        self._clear_panel(f"Thấy {len(self.markers)} vòng chọn lõi. Bấm một chấm trên thanh tua, hoặc N để nhảy màn kế.")
        self.seek_to_seconds(max(0.0, self.markers[0].open_s - MARKER_LEAD_S))
        self.analyze_all()                  # chay ngam ca van ngay khi mo: moi so tren man hinh lay tu cache nay

    def _set_markers(self, markers: list) -> None:
        self.markers = list(markers)
        # Rerolls: chua co du lieu re (scan chi doc man, khong doc tung lan doi) -> de trong.
        self.timeline.set_data(self.duration_s, [m.open_s for m in self.markers], [], [m.label for m in self.markers])
        self._refresh_review()

    # -- dieu huong man chon loi (N / Shift+N / Home / End) ------------------

    def _screen_index_at(self, t: float) -> int:
        """Man hien tai theo thoi gian: man cuoi cung ma diem 'toi truoc man' da qua. -1 = chua toi man nao."""
        found = -1
        for i, marker in enumerate(self.markers):
            if marker.open_s - NAV_LEAD_S <= t + 0.05:
                found = i
        return found

    @property
    def screen_index(self) -> int:
        return self._screen_index_at(self.frame_index / self.fps) if self.markers else -1

    def step_screen(self, direction: int) -> None:
        """+1 = man ke, -1 = man truoc. Het man thi dung yen (khong vong lai)."""
        if not self.markers:
            return
        t = self.frame_index / self.fps
        if direction > 0:
            ahead = [i for i, m in enumerate(self.markers) if m.open_s - NAV_LEAD_S > t + 0.25]
            target = ahead[0] if ahead else None
        else:
            behind = [i for i, m in enumerate(self.markers) if m.open_s - NAV_LEAD_S < t - 1.0]
            target = behind[-1] if behind else None
        if target is not None:
            self.go_to_screen(target)

    def go_to_screen(self, index: int) -> None:
        """Nhay toi `open_s - 2 s` cua man `index`; da co ket qua man do thi hien ngay (video chua phat toi)."""
        if not self.markers:
            return
        index = max(0, min(index, len(self.markers) - 1))
        marker = self.markers[index]
        self.worker.warm_up(self.video_path, max(0.0, marker.open_s - MARKER_LEAD_S), self.ref_prefix)
        self.seek_to_seconds(max(0.0, marker.open_s - NAV_LEAD_S))
        event = self._event_of_marker(index)
        if event is not None:
            self._present(event)
        else:
            wait = "đang phân tích cả ván…" if self.analyzing else "phát video tới đây để phân tích"
            self.bubble.set_choice(None, f"Màn {marker.label}: {wait}")

    def _jump_to_time(self, t: float) -> None:
        index = self._marker_index_for(t + 0.01)
        if index is not None:
            self.go_to_screen(index)
        else:
            self.seek_to_seconds(max(0.0, t - NAV_LEAD_S))

    def _marker_index_for(self, t: float) -> int | None:
        """Man chua thoi diem `t` (du cho 2 s truoc va sau: quet chi lay mau 1 khung/giay, man dong tre ~1 s)."""
        for i, marker in enumerate(self.markers):
            if marker.open_s - 2.0 <= t <= marker.close_s + 2.0:
                return i
        return None

    def _event_of_marker(self, index: int) -> AdviceReady | None:
        found = [e for e in self._screen_events.values() if self._marker_index_for(e.t) == index]
        return max(found, key=lambda e: e.t) if found else None

    # -- ban chon / tong ket van ----------------------------------------------

    def _reset_review(self, video_path: str) -> None:
        """Doi video: xoa ket qua van cu va doc lai nhan cua video moi."""
        self.choices = ChoiceSource.for_video(video_path)
        self.review.reset()
        self._screen_events.clear()
        self._held_seen.clear()
        self._choice = None
        self._invalidate_full()
        self._guesses.clear()
        self._guess_pending = None
        self._current_event = None
        self.markers = []
        self.analyzing = False
        self.analysis_note.setVisible(False)
        self.review_panel.btn_analyze.setText("Phân tích cả ván")
        self.review_panel.progress.setText("")
        self.bubble.set_choice(None)
        self.detail_panel.set_detail(None, None)
        self._refresh_review()

    def _judge(self, event: AdviceReady) -> ChoiceVM:
        pick = self.choices.pick_for(event.t, event.stage)
        return build_choice(event, pick.api_name if pick else None,
                            pick.plan_key if pick else None, pick.source if pick else "none")

    def _record_advice(self, event: AdviceReady) -> ChoiceVM:
        """Moi lan khuyen: bao man cho nguon chon, so voi lua chon, ghi vao tong ket van."""
        self.choices.note_screen(event.stage)
        self._screen_events[event.stage] = event
        return self._record_choice(event)

    def _record_choice(self, event: AdviceReady) -> ChoiceVM:
        index = self._marker_index_for(event.t)
        frozen = self._full_choices.get(index) if index is not None and self._full_events.get(index) is event else None
        choice = frozen or self._judge(event)
        self.review.record(choice, self.markers[index].open_s if index is not None else event.t)
        self._refresh_review()
        return choice

    def _feed_held(self, state: Any) -> None:
        """Loi dang cam moi (dai icon) -> man gan nhat chua co lua chon; cham lai man do."""
        for api in getattr(state, "augments", None) or []:
            if api in self._held_seen:
                continue
            self._held_seen.add(api)
            stage = self.choices.note_held(api)
            event = self._screen_events.get(stage) if stage else None
            if event is not None:
                choice = self._record_choice(event)
                if stage == self._shown_stage and not self.guess_mode:
                    self._choice = choice
                    self._show_choice(event, choice)
                    self._repaint()

    def _refresh_review(self) -> None:
        self.review_panel.set_review(self.review)
        bands = []
        for i in range(len(self.markers)):
            event = self._event_of_marker(i)
            choices = self._guesses if self.guess_mode else self.review.choices     # doan truoc: chua doan thi chua lo dai
            choice = choices.get(event.stage) if event is not None else None
            bands.append(choice.band if choice is not None else None)
        self.timeline.set_bands(bands)

    def analyze_all(self) -> None:
        """Nut "Phân tích cả ván": chay tung man qua worker, khong phat video. Bam lan nua de dung."""
        if self.analyzing:
            self.worker.cancel_batch()
            return
        if not self.markers:
            self.review_panel.progress.setText("Chưa quét thấy màn nào")
            return
        if self.is_playing:
            self.toggle_play()
        self._invalidate_full()
        self.analyzing = True
        self.review_panel.btn_analyze.setText("Dừng phân tích")
        self.review_panel.progress.setText(f"Đang phân tích 0/{len(self.markers)} màn…")
        self._note_analysis(f"Đang phân tích cả ván… 0/{len(self.markers)} màn (điểm tạm, sẽ cập nhật khi xong)")
        self.worker.analyze_markers(self.video_path, self.markers, self.ref_prefix, self.analysis_fps)

    def _invalidate_full(self) -> None:
        self._full_events.clear()
        self._full_choices.clear()

    def _note_analysis(self, text: str) -> None:
        self.analysis_note.setText(text)
        self.analysis_note.setVisible(bool(text))

    def _on_batch_event(self, index: int, event: Any) -> None:
        if isinstance(event, AdviceReady):
            self._full_events[index] = event
            self._record_advice(event)
            self.review_panel.progress.setText(f"Đang phân tích {index + 1}/{len(self.markers)} màn…")
            self._note_analysis(
                f"Đang phân tích cả ván… {index + 1}/{len(self.markers)} màn (điểm tạm, sẽ cập nhật khi xong)")
        else:
            self._feed_held(event.state)

    def _on_batch_done(self, completed: bool) -> None:
        self.analyzing = False
        self._note_analysis("")
        # Chot lua chon cua tung man trong cache: doi sau nay (tua lui xoa dai icon) khong lam doi so.
        for index, event in self._full_events.items():
            choice = self.review.choices.get(event.stage)
            if choice is not None:
                self._full_choices[index] = choice
        self.review_panel.btn_analyze.setText("Phân tích cả ván")
        self.review_panel.progress.setText(
            f"Xong: {self.review.summary}" if completed else "Đã dừng phân tích")
        self.seek_to_frame(self.frame_index)        # dua worker ve lai vi tri dang xem

    def _reset_picks(self) -> None:
        """Tua lui: session reset bo dem loi cam, nen nguon icon va bo nho 'loi da thay' cung reset."""
        self.choices.reset()
        self._held_seen.clear()

    # -- phat / tua --------------------------------------------------------

    def toggle_play(self) -> None:
        if self.analyzing:
            return
        self.is_playing = not self.is_playing
        self.btn_play.set_kind("pause" if self.is_playing else "play")
        self.timer.start() if self.is_playing else self.timer.stop()

    def _on_speed(self, text: str) -> None:
        self.playback_speed = float(text.replace("x", ""))
        self._update_timer()

    def _update_timer(self) -> None:
        self.timer.setInterval(max(10, int(1000.0 / min(60.0, self.fps * self.playback_speed))))

    def seek_relative(self, delta_s: float) -> None:
        self.seek_to_seconds(self.frame_index / self.fps + delta_s)

    def step_frame(self, delta: int) -> None:
        """Phim , va . : lui / tien mot khung, chi khi dang dung."""
        if not self.is_playing and not self.analyzing:
            self.seek_to_frame(self.frame_index + delta)

    def seek_to_seconds(self, t: float) -> None:
        self.seek_to_frame(int(max(0.0, t) * self.fps))

    def seek_to_frame(self, index: int) -> None:
        """Nhay toi mot khung. `cap.set` cham, nen CHI goi khi that su nhay."""
        target = max(0, min(index, max(0, self.total_frames - 1)))
        if target < self.frame_index:
            self._reset_picks()
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)
        self.worker.seek(target / self.fps)
        self._overlay = None                 # loi khuyen cu khong thuoc khung moi
        self._last_submit_t = float("-inf")
        self._show_frame()

    def force_refresh(self) -> None:
        self.worker.force_refresh()
        self._last_submit_t = float("-inf")
        self.strip.set_data(self._last_strip, "Đang đọc lại thẻ…")
        if self.markers and not self.analyzing:
            self.analyze_all()              # the doc lai co the doi ket qua: cache cu het gia tri, chay lai ca van
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.frame_index)
        self._show_frame()

    def _next_frame(self) -> None:
        if not self.is_playing:
            return
        step = max(1, int(self.playback_speed))
        if self.frame_index + step >= self.total_frames:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.worker.new_game()
            self._reset_picks()
        elif step > 1:                      # tua nhanh: nhay, con 1x thi doc tuan tu
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.frame_index + step)
        self._show_frame()

    def _show_frame(self) -> None:
        ok, image = self.cap.read()
        if not ok or image is None:
            return
        self.frame_index = max(0, int(self.cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1)
        t = self.frame_index / self.fps

        if not self.analyzing and t - self._last_submit_t >= 1.0 / self.analysis_fps:
            self._last_submit_t = t
            self.worker.submit(Frame(image=image.copy(), t=t, ref=format_ref(self.ref_prefix, t)))

        self._frame = image
        self._paint(image, t)

    def _paint(self, image, t: float) -> None:
        cur_m, cur_s = divmod(int(t), 60)
        tot_m, tot_s = divmod(int(self.duration_s), 60)
        self.time_label.setText(f"{cur_m:02d}:{cur_s:02d} / {tot_m:02d}:{tot_s:02d}")
        self.timeline.set_position(t)           # vach vi tri chay theo khung dang xem, khong chi theo loi khuyen

        size = self.video_label.size()
        h, w = image.shape[:2]
        scale = min(max(320, size.width()) / w, max(180, size.height()) / h)
        resized = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_LINEAR)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        lay = None
        mode = self.overlay_mode
        shown = self._overlay is not None and self._screen_visible
        borders = overlay.pick_borders(self._choice) if shown and self.show_borders else []
        if shown and (mode is not overlay.OverlayMode.OFF or borders):
            lay = overlay.layout(self.regions, rgb.shape[1], rgb.shape[0])
            if self._overlay[1].action and mode is overlay.OverlayMode.FULL:
                overlay.frost(rgb, lay.verdict)
        qimg = QtGui.QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3,
                            QtGui.QImage.Format.Format_RGB888)
        if lay is not None:
            painter = QtGui.QPainter(qimg)
            # Co vien goi y/da chon thi bo vien khuyen cu cua overlay: hai vien chong nhau se roi mat.
            slots, verdict, cards, marks = self._overlay
            overlay.paint(painter, lay, slots, verdict, cards, mode=mode, card_borders=not borders, marks=marks)
            overlay.paint_borders(painter, lay, borders)
            painter.end()
        self.video_label.set_image(qimg.copy())

    def _repaint(self) -> None:
        if self._frame is not None:
            self._paint(self._frame, self.frame_index / self.fps)

    # -- nhan su kien tu lõi ----------------------------------------------

    def _on_event(self, event: Any) -> None:
        if isinstance(event, Idle):
            if event.state is not None:
                # HUD vua doc ngoai man: cap nhat thanh trang thai, panel loi khuyen giu nguyen.
                self._last_strip = with_hud(self._last_strip, event)
                self.strip.set_data(self._last_strip)
                self._feed_held(event.state)
            # Man dong / an: thoi ve len video ngay, giu panel ben phai de doc lai.
            if event.screen_visible != self._screen_visible:
                self._screen_visible = event.screen_visible
                if self._frame is not None:
                    self._paint(self._frame, self.frame_index / self.fps)
            return
        if isinstance(event, Cleared):
            # Giu ket qua man vua roi de doc lai (bong bong "ban chon" den sau man); chi bo overlay tren video.
            self._set_overlay(None)
            self.strip.set_data(self._last_strip, "Đã rời màn chọn lõi — kết quả màn vừa rồi vẫn hiển thị")
            return
        if isinstance(event, Status):
            self.strip.set_data(self._last_strip, " · ".join([event.message, *event.degraded]))
            return
        if isinstance(event, AdviceReady):
            self._show_advice(event)

    def _clear_panel(self, status: str, keep_hud: bool = False) -> None:
        """Xoa loi khuyen. `keep_hud`: roi man chon loi thi so HUD tren thanh van con."""
        from .viewmodel import SlotVM, StripVM

        self._last_strip = hud_only(self._last_strip) if keep_hud else StripVM()
        self._set_overlay(None)
        self._choice, self._shown_stage = None, ""
        self.bubble.set_choice(None)
        self.detail_panel.set_detail(None, None)
        self.strip.set_data(self._last_strip, status)
        self.plans.set_data([])
        for i, column in enumerate(self.columns):
            column.set_data(SlotVM(i, "—"))
            column.set_marks(False, None)
            column.set_extra("", "")

    def _show_advice(self, event: AdviceReady) -> None:
        self._screen_visible = True
        index = self._marker_index_for(event.t)
        event = self._full_events.get(index, event) if index is not None else event    # cache ca van thang phat truc tiep
        for api, image in event.card_icons.items():
            icons.remember(api, image)
        self._record_advice(event)
        view = self._present(event, status=self._status_line(event))
        self._set_overlay(view)

    def _present(self, event: AdviceReady, status: str = "") -> OverlayData | None:
        """Do ket qua mot man vao cac panel. Tra ve du lieu overlay video: (cot, ket luan, nhan, dau huong)
        theo thanh chon huong - KHONG theo huong trong nhan review (D1)."""
        strip, verdict, slots = build_view(event, rarity_of=self._rarity_of)
        shown = self._overlay_data(event, slots, verdict)
        self._current_event = event
        self._last_strip = strip
        self.strip.set_data(strip, status)
        if self.guess_mode and event.stage not in self._guesses:
            self._hide_for_guess(event)
            return None
        plans = build_plans(event)
        self.plans.set_data(plans)
        self._guess_pending = None
        self._choice = self._guesses[event.stage] if self.guess_mode else self.review.choices.get(event.stage)
        suggested = self._choice.suggested_slot if self._choice else None
        summary = ""                                # hang goi y: tom tat gon thay cho cau dai + dong "so voi ke"
        if self._choice is not None:       # so tren cot = tong cua cung Ranking voi bong bong
            slots = with_plan_totals(slots, event, self._choice.plan_key)
            if verdict.action == "CHỌN" and verdict.slot == suggested:
                top = sorted((s.score for s in slots if s.score is not None), reverse=True)
                if len(top) >= 2:                 # "+x so voi ke" cung so voi cot (khong doi o duoc goi y)
                    verdict = replace(verdict, delta=top[0] - top[1], edge=self._plan_edge(event))
                    summary = self._plan_edge(event, brief=True)
        for column, slot in zip(self.columns, slots):
            # Cot noi bat theo the GOI Y dung de so sanh voi ban chon (cung Ranking voi bong bong).
            if suggested is not None:
                slot = replace(slot, recommended=slot.slot == suggested)
            column.set_data(slot)
            # Hang duoc goi y mo rong: ly do 2 dong + chenh lech so voi the ke (truoc day nam o the lon).
            if slot.recommended and slot.slot == verdict.slot:
                column.set_extra(*((widgets.nb(summary), "") if summary else widgets.suggestion_extra(verdict)))
            else:
                column.set_extra("", "")
        self._show_choice(event, self._choice)
        return shown

    def _overlay_data(self, event: AdviceReady, slots: list[SlotVM], verdict: VerdictVM) -> OverlayData:
        """Overlay video theo huong dang chon; Moi huong (None) = xep hang chung + dau huong tren the."""
        slots, verdict = apply_plan(slots, verdict, event, self.plan_choice)
        marks = plan_marks(event) if self.plan_choice is None else []
        return slots, verdict, build_card_labels(event), marks

    def set_plan_choice(self, plan_key: str | None) -> None:
        """Bam thanh chon huong: luu lai (giu qua cac man, D2) va ve lai overlay man dang hien."""
        self.plan_choice = plan_key
        self.plan_bar.set_plan(plan_key)
        theming.save_plan(plan_key)
        event = self._current_event
        if event is not None and self._overlay is not None:
            _, verdict, slots = build_view(event, rarity_of=self._rarity_of)
            self._set_overlay(self._overlay_data(event, slots, verdict))

    def _plan_edge(self, event: AdviceReady, brief: bool = False) -> str:
        """Cau "hon nhu the nao" cua Ranking dang dung (huong da chon), cung so voi "+x so voi ke"; brief = tom tat gon."""
        bundle = getattr(event, "bundle", None)
        ranking, used = _ranking(bundle, self._choice.plan_key)
        tag = _plan_tag(bundle, used).strip("()") if used else ""
        if ranking is None:
            return ""
        return (plan_summary if brief else plan_sentence)(ranking, used is not None, tag)

    # -- P4: doan truoc (G, roi 1/2/3) ----------------------------------------

    def _hide_for_guess(self, event: AdviceReady) -> None:
        """Dung video, an goi y / vien / bong bong / dai cho toi khi nguoi xem bam 1/2/3."""
        self._guess_pending = event
        self._choice, self._shown_stage = None, event.stage
        self._last_strip = hud_only(self._last_strip)       # loi khuyen cap/kinh te tren thanh cung la goi y the
        self.strip.set_data(self._last_strip)
        if self.is_playing:
            self.toggle_play()
        self.plans.set_data([])
        for i, column in enumerate(self.columns):
            column.set_data(SlotVM(i, "—"))
            column.set_marks(False, None)
            column.set_extra("", "")
        self.detail_panel.set_detail(None, None)
        self.bubble.set_choice(None, f"Đoán trước màn {event.stage}: bấm 1 / 2 / 3 để chọn ô bạn sẽ lấy")
        self._set_overlay(None)

    def toggle_guess(self) -> None:
        self.guess_mode = not self.guess_mode
        self._guess_pending = None
        if self.guess_mode:
            self._guesses.clear()
        event = self._current_event
        if event is not None and self._screen_visible:
            self._set_overlay(self._present(event))
        elif not self.guess_mode:
            self.bubble.set_choice(None)
        else:
            self.bubble.set_choice(None, "Đoán trước: video sẽ dừng ở màn chọn lõi, bấm 1 / 2 / 3 để đoán")
        self._refresh_review()

    def make_guess(self, slot: int) -> None:
        event = self._guess_pending
        if not self.guess_mode or event is None:
            return
        real = self.review.choices.get(event.stage) or self._judge(event)
        self._guesses[event.stage] = build_guess(event, slot, real)
        self._set_overlay(self._present(event))
        self._refresh_review()

    def _show_choice(self, event: AdviceReady, choice: ChoiceVM | None) -> None:
        """Bong bong, nhan tren cot the va tab Chi tiet cho `choice` cua man `event`."""
        self._shown_stage = event.stage
        self.bubble.set_choice(choice)
        for i, column in enumerate(self.columns):
            column.set_marks(choice is not None and i == choice.suggested_slot,
                             choice if choice is not None and i == choice.picked_slot else None)
        self.detail_panel.set_detail(build_detail(event, choice.plan_key if choice else None), choice)

    def _set_overlay(self, value: OverlayData | None) -> None:
        """Doi noi dung overlay roi ve lai khung dang dung - video co the dang dung."""
        self._overlay = value
        self._repaint()

    def _status_line(self, event: AdviceReady) -> str:
        notes = []
        if event.latency_ms:
            notes.append("đọc " + ", ".join(f"{k} {v:.0f}ms" for k, v in event.latency_ms.items()))
        return " · ".join(notes)

    def _rarity_of(self, api_name: str) -> int | None:
        feature = self.features.get(api_name) if self.features else None
        return getattr(feature, "tier", None)

    # -- vong doi ----------------------------------------------------------

    def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        keys = QtCore.Qt.Key
        shift = bool(event.modifiers() & QtCore.Qt.KeyboardModifier.ShiftModifier)
        if key == keys.Key_Space:
            self.toggle_play()
        elif key == keys.Key_Left:
            self.seek_relative(-5)
        elif key == keys.Key_Right:
            self.seek_relative(5)
        elif key == keys.Key_Comma:
            self.step_frame(-1)
        elif key == keys.Key_Period:
            self.step_frame(+1)
        elif key == keys.Key_N:
            self.step_screen(-1 if shift else +1)
        elif key == keys.Key_Home:
            self.go_to_screen(0)
        elif key == keys.Key_End:
            self.go_to_screen(len(self.markers) - 1)
        elif key == keys.Key_A:
            self.show_borders = not self.show_borders
            self._repaint()
        elif key == keys.Key_G:
            self.toggle_guess()
        elif key in (keys.Key_1, keys.Key_2, keys.Key_3):
            self.make_guess(key - keys.Key_1)
        elif key == keys.Key_F3:
            self.force_refresh()
        elif key == keys.Key_O:
            self.overlay_mode = self.overlay_mode.next()      # gon -> day du -> tat
            self._set_overlay(self._overlay)
        elif key == keys.Key_T:
            self.cycle_theme()
        elif key in (keys.Key_Question, keys.Key_F1):
            self.toggle_help()
        elif key in (keys.Key_Escape, keys.Key_Q):
            if self.help_dialog is not None and self.help_dialog.isVisible():
                self.help_dialog.close()
            else:
                self.close()

    def toggle_help(self) -> None:
        """Bang phim tat (khong chan: video va phim van dung duoc)."""
        if self.help_dialog is not None and self.help_dialog.isVisible():
            self.help_dialog.close()
            return
        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle("Phím tắt")
        layout = QtWidgets.QGridLayout(dialog)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setHorizontalSpacing(24)
        layout.setVerticalSpacing(8)
        for row, (key, text) in enumerate(KEY_HELP):
            layout.addWidget(widgets._label(key, "key", wrap=False), row, 0)
            layout.addWidget(widgets._label(text, "body", wrap=False), row, 1)
        self.help_dialog = dialog
        dialog.show()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:   # noqa: N802
        self.timer.stop()
        self.worker.cancel_batch()
        if self.scan_worker is not None and self.scan_worker.isRunning():
            self.scan_worker.cancel()
            self.scan_worker.wait(3000)
        self.worker.stop()
        self.worker.wait(5000)
        if self.cap.isOpened():
            self.cap.release()
        event.accept()
