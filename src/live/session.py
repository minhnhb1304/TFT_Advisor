"""Vong lap doc khung hinh -> loi khuyen, dung chung cho replay va live (moc M1).

KHONG Qt, KHONG chup man hinh, KHONG thread. Chi: nhan mot `Frame`, tra ve mot
`LiveEvent`. Nho vay hanh vi tren ban record BANG hanh vi trong tran - hai vo
chi khac nhau o nguon khung hinh va cach hien.

BON QUY TAC RUT RA TU BUOI TEST 2026-09-16 (docs/playtest-fixes/eval-dataset.md):

1. DOC LAI SAU MOI LAN REROLL. Doc mot lan luc mo man thi 0/16 lan reroll bat
   duoc, va 18 o hien SAI ma khong bao gi.
2. DOC HUD NGOAI MAN CHON AUGMENT. Man chon augment che mat vang/cap/XP, nen
   doc dung luc do thi khong bao gio co so that.
3. AN MAN CHON AUGMENT KHONG PHAI LA DONG MAN. Nguoi choi an ~10 s de xem ban
   co roi mo lai; coi do la man moi thi mat sach luot reroll da dung.
4. VO KHONG TU DUNG GameState. State di kem su kien, dung cai da dung de tinh.

Doc HUD ton ~1 s (5 lan OCR), nen truoc moi lan doc co mot phep kiem RE: vung
HUD co doi so voi lan doc truoc khong. Pixel y nguyen thi so cung y nguyen.
Trong tran, dieu do cat phan lon cong doc khi nguoi choi dang cho; khi tua
video no la khac biet giua 12 phut va vai phut cho mot van 36 phut.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Sequence

from ..capture.frame_source import Frame
from ..capture.regions import ScreenRegions
from ..decision.augment_advisor import AugmentChoice
from ..decision.reroll_policy import RerollState
from ..eval.scenario_logger import derive_game_id
from ..game_state.models import stage_key
from ..game_state.state_tracker import GameStateTracker
from ..vision.augment_reader import CardRead
from ..vision.held_augments import HeldAugmentTracker, card_icon, rounds_between
from ..vision.hud_reader import HudReading
from .card_reader import SLOTS, CardReader
from .events import AdviceReady, Cleared, Idle, LiveEvent, Status
from .item_tracker import ItemTracker, mark_items_unread
from .screen_tracker import AugmentScreenTracker, thumb_diff

log = logging.getLogger(__name__)

# O HUD dung de nhan ra "khung nay khong co gi moi de doc".
HUD_SIGNATURE_FIELDS = ("gold", "level", "xp", "hp", "stage")


@dataclass
class LiveSession:
    """May trang thai cua mot phien doc man chon augment."""

    card_reader: CardReader
    hud_reader: Any
    reroll_reader: Any
    advisor: Any
    regions: ScreenRegions
    game_tracker: GameStateTracker = field(default_factory=GameStateTracker)
    hud_every_s: float = 3.0
    grace_s: float = 30.0
    stable_frames: int = 3
    # Dinh danh nguon khung hinh: `video_id` khi phat lai, moc thoi gian phien
    # khi choi truc tiep. Rong thi `game_id` khong duoc sinh ra va scenario ghi
    # ra KHONG dung duoc cho SPEC 12.2 - xem `_game_id`.
    source_id: str = ""
    # Doc loi DA CHON tu dai icon huong 10 gio -> `GameState.augments` (luat can
    # bang va combo cua directional). None = tat, augments luon rong nhu cu.
    held_tracker: HeldAugmentTracker | None = None
    # Doc do tren tuong minh -> `GameState.completed_items/item_components`
    # (CoreFit theo huong). None = tat, do luon rong nhu cu.
    item_tracker: ItemTracker | None = None

    def __post_init__(self) -> None:
        self.screen_tracker = AugmentScreenTracker(self.regions, stable_frames=self.stable_frames)
        self._cards: list[CardRead | None] = [None] * SLOTS
        self._traits: dict[str, int] = {}
        # Toc/he da doc duoc o man chon loi hien tai chua. Trong luc chon loi ban co
        # khong doi, ma OCR bang toc/he ton hon doc mot o the (minh_06: ~450 ms so voi
        # ~250 ms) - doc lai sau moi lan reroll la phi.
        self._screen_traits_read = False
        # Trang 1 cua bang toc/he (>= 10 toc/he thi chia trang) doc luc cho ngoai man.
        # Man chon loi mo o trang 2 thi dung trang 1 nay: nhan toc/he chi lay trang 1.
        self._page1_traits: dict[str, int] = {}
        self._last_pager_t = float("-inf")
        # Chot the som theo TEN: hai khung lien tiep doc tieu de ra cung ten thi hien
        # luon, khong doi anh dung yen - con tro chuot luot qua the lam lech anh (~7 >
        # nguong 2) nen cac o tung bi doc lan luot, tre toi 1,5 s (minh_06 4-2).
        self._peeks: list[tuple[str, ...]] = [()] * SLOTS
        self._shown: list[tuple[str, ...]] = [()] * SLOTS
        self._rerolls = RerollState()
        self._in_screen = False
        self._last_present_t = float("-inf")
        self._last_hud_t = float("-inf")
        self._last_t = float("-inf")
        self._last_emit: tuple | None = None
        self._hud_signature: list | None = None
        # Van thu may TRONG nguon nay. Chi tang khi PHAT HIEN duoc mot van moi
        # (`_detect_new_game`), KHONG tang trong `new_game()`: replay tua lui
        # cung goi `new_game()` de reset state, ma tua lui khong phai van moi -
        # tang o day thi cung mot van doi khoa khoi moi lan tua.
        self._game_index = 1
        # So lan doc HUD lien tiep thay stage tut ve 1-x (can 2 moi tinh la van moi).
        self._new_game_votes = 0
        # Man chon loi CO DANG HIEN o khung vua xu ly khong. Khac `_in_screen`:
        # man an tam (< grace_s) thi `_in_screen` van True nhung man khong hien -
        # overlay trong tran phai thoi ve len ban co luc do.
        self.screen_visible = False
        self._screen_stage = "1-1"
        # Thoi gian lan doc HUD gan nhat (ms) - vo live ghi log de do NFR trong tran.
        self.last_hud_ms: float | None = None

    # -- dieu khien tu vo --------------------------------------------------

    def new_game(self) -> None:
        """Van moi: quen HUD da nho va man dang theo doi.

        KHONG tang `_game_index`: replay tua lui cung goi ham nay de reset state,
        ma tua lui khong phai van moi. Chi `_detect_new_game` moi tang.
        """
        self.game_tracker.reset()
        self._new_game_votes = 0
        self._page1_traits = {}
        if self.held_tracker is not None:
            self.held_tracker.reset()
        if self.item_tracker is not None:
            self.item_tracker.reset()
        self._reset_screen()
        self._last_t = float("-inf")
        # Tua lui: moc doc HUD/trang trang tuong lai khong duoc chan viec doc o doan vua tua toi.
        self._last_hud_t = float("-inf")
        self._last_pager_t = float("-inf")

    def set_source(self, source_id: str) -> None:
        """Doi nguon khung hinh: video khac, hoac phien live moi.

        Dat lai bo dem van ve 1 - nguon moi thi van dau tien cua no la van 1.
        Khong dat lai thi mo video thu hai se cho `game_id` la `...#2` cho van
        dau cua no, va khoa khoi khong con khop file nhan.
        """
        self.source_id = str(source_id or "")
        self._game_index = 1
        self.new_game()

    def force_refresh(self) -> None:
        """Nguoi dung bam doc lai (F3 / nut Quet lai)."""
        self.screen_tracker.force_refresh()
        self._last_emit = None
        self._screen_traits_read = False
        self._peeks = [()] * SLOTS
        self._shown = [()] * SLOTS

    def seek(self, t: float) -> None:
        """Replay tua. Lui ve qua khu thi coi nhu van moi; tua toi gan thi giu HUD da doc.

        Tua toi xa (qua `grace_s`) thi HUD da doc la cua mot vong khac - giu lai
        se in vang/cap/stage cu len man chon loi. Quen no, nhung giu so van.
        """
        if t < self._last_t:
            self.new_game()
        elif t - self._last_t > self.grace_s:
            self.game_tracker.reset()
            self._hud_signature = None
            self._reset_screen()
        else:
            self._reset_screen()
        self._last_t = t

    # -- vong lap ----------------------------------------------------------

    def step(self, frame: Frame) -> LiveEvent:
        t = frame.t
        self._last_t = t
        latency: dict[str, float] = {}

        t0 = time.perf_counter()
        try:
            reading = self.reroll_reader.read(frame.image)
        except Exception:                             # noqa: BLE001 - loi doc nut khong duoc giet vong lap
            # Chi tiet loi vao log; UI chi hien cau ngan (khong in loi Python len overlay).
            log.warning("doc nut doi the loi", exc_info=True)
            return Status(t, "không đọc được nút đổi thẻ, đang thử lại")
        latency["gate"] = (time.perf_counter() - t0) * 1000.0

        self.screen_visible = bool(reading.screen_present)
        if not reading.screen_present:
            return self._step_outside(frame, latency)

        self._last_present_t = t
        if not self._in_screen:
            self._in_screen = True
            self.screen_tracker.reset()
            self._cards = [None] * SLOTS
            self._last_emit = None
            self._screen_traits_read = False
            self._peeks = [()] * SLOTS
            self._shown = [()] * SLOTS
            self._read_stage_in_screen(frame, latency)
            self._screen_stage = self.game_tracker.state().stage
            if self.held_tracker is not None:
                self.held_tracker.closed = False
        if reading.settled:
            self._rerolls = reading.to_reroll_state(self._rerolls)

        ready = self.screen_tracker.update(frame.image, [r.state for r in reading.reads])
        t0 = time.perf_counter()
        early = self._agreed_titles(frame, ready)
        if early:
            latency["peek"] = (time.perf_counter() - t0) * 1000.0
        if not ready and not early:
            return Idle(t, screen_visible=True)

        t0 = time.perf_counter()
        for slot in sorted((*ready, *early)):
            t_slot = time.perf_counter()
            try:
                self._cards[slot] = self.card_reader.read_slot(
                    frame.image, slot, self._screen_stage, self._peers(slot)
                )
            except Exception:                         # noqa: BLE001
                log.warning("doc the o %d loi", slot + 1, exc_info=True)
                self._cards[slot] = CardRead(slot, "", "", (), 0.0, "lỗi khi đọc thẻ")
            # Tung o rieng: log live cho biet o nao duoc doc lai va ton bao nhieu.
            latency[f"card_{slot}"] = (time.perf_counter() - t_slot) * 1000.0
            self._shown[slot] = self._peeks[slot] if slot in early else tuple(self._cards[slot].api_names)
        # Chi o DA DUNG YEN moi xong: o chot som van cho doc lai mot lan khi anh yen,
        # de icon the (mau cho dai loi da chon) cat tu khung khong con truot.
        self.screen_tracker.mark_read(ready)
        if self._screen_traits_read:
            traits = dict(self._traits)
        else:
            t_traits = time.perf_counter()
            traits = self._read_traits(frame)
            latency["traits"] = (time.perf_counter() - t_traits) * 1000.0
        latency["cards"] = (time.perf_counter() - t0) * 1000.0

        cards = tuple(self._cards[i] or CardRead(i, "", "", (), 0.0, "chưa đọc") for i in range(SLOTS))
        choices = [
            AugmentChoice(list(c.api_names), c.confidence, c.title, slot=c.slot)
            for c in cards if c.api_names
        ]
        if not choices:
            return Status(t, "đang ở màn chọn lõi nhưng chưa đọc được thẻ nào",
                          tuple(f"ô {c.slot + 1}: {c.reason}" for c in cards))

        state = self.game_tracker.state(traits=traits)
        if self.item_tracker is not None:
            self.item_tracker.apply(state)
        else:
            state.unread = mark_items_unread(state.unread)
        # Icon cat tu the o khung vua doc (the da on dinh `stable_frames`): mau so
        # sanh cho dai loi da chon, va icon de ve khi CDragon khong co.
        icons = {a: card_icon(frame.image, c.slot) for c in choices if c.slot is not None
                 for a in c.api_names}
        if self.held_tracker is not None:
            # Lan chao CUOI truoc khi man dong la lan nguoi choi chon tu do.
            self.held_tracker.offer_seen(
                [a for c in choices for a in c.api_names], state.stage, t, icons
            )
            state.augments = self.held_tracker.known
        t0 = time.perf_counter()
        bundle = self.advisor.advise(
            state=state,
            choices=choices,
            rerolls=self._rerolls,
            frame_ref=frame.ref,
            game_id=self._game_id(),
        )
        latency["advise"] = (time.perf_counter() - t0) * 1000.0

        note = self._state_note(choices, state, bundle)
        key = self._emit_key(cards, state)
        if key == self._last_emit:
            return Idle(t, screen_visible=True)
        self._last_emit = key

        return AdviceReady(
            t=t,
            stage=state.stage,
            bundle=bundle,
            state=state,
            cards=cards,
            rerolls=self._rerolls,
            stale_fields=self.game_tracker.stale,
            never_seen=self.game_tracker.never_seen,
            state_note=note,
            latency_ms=latency,
            card_icons=icons,
        )

    # -- ben ngoai man chon augment ----------------------------------------

    def _step_outside(self, frame: Frame, latency: dict[str, float]) -> LiveEvent:
        t = frame.t
        stage = self.game_tracker.state().stage
        if self.held_tracker is not None:
            # LUON quan sat khi con mot lan chon dang cho, ke ca sau khi man da dong
            # vi stage doi (icon co the hien muon). Re: ~1 ms, khong lam gi neu khong cho.
            self.held_tracker.observe(frame.image, t, stage=stage)
        left_screen = self._in_screen and self._screen_done(frame, stage)
        if left_screen:
            self._reset_screen()
        if self.item_tracker is not None and self.item_tracker.observe(frame.image, t):
            latency["items"] = self.item_tracker.last_ms or 0.0
        if t - self._last_pager_t >= self.hud_every_s:
            self._last_pager_t = t
            t0 = time.perf_counter()
            if self._remember_page1(frame):
                latency["traits"] = (time.perf_counter() - t0) * 1000.0

        if t - self._last_hud_t >= self.hud_every_s:
            self._last_hud_t = t
            if self._hud_unchanged(frame.image):
                return Cleared(t) if left_screen else Idle(t)
            t0 = time.perf_counter()
            try:
                reading = self.hud_reader.read(frame.image)
                self._detect_new_game(reading)
                self.game_tracker.update(reading)
            except Exception:                         # noqa: BLE001
                log.warning("doc HUD loi", exc_info=True)
                if left_screen:                       # roi man thi van phai xoa loi khuyen cu (audit A5)
                    return Cleared(t)
                return Status(t, "không đọc được thanh thông tin, đang thử lại")
            latency["hud"] = (time.perf_counter() - t0) * 1000.0
            self.last_hud_ms = latency["hud"]
            if not left_screen:
                return Idle(t, state=self._hud_state(), stale_fields=self.game_tracker.stale,
                            never_seen=self.game_tracker.never_seen)

        return Cleared(t) if left_screen else Idle(t)

    def _hud_state(self) -> Any:
        """GameState cho thanh trang thai ngoai man: HUD vua doc + loi da cam."""
        state = self.game_tracker.state()
        if self.held_tracker is not None:
            state.augments = self.held_tracker.known
        return state

    def _screen_done(self, frame: Frame, stage: str) -> bool:
        """Man chon loi nay DA XONG chua - theo dau hieu, khong theo thoi gian an man.

        Nguoi choi an man de di xem nha khac roi mo lai, nhieu lan, bao lau tuy y;
        nhu vay van la CUNG mot man. Man xong khi:
          - dai loi da chon (huong 10 gio) co them icon khop loi vua chao, ke ca loi
            Van Menh them HAI icon (HeldAugmentTracker.closed); hoac
          - stage da sang vong khac (du phong khi khong doc duoc dai).
        Khong co bo doc dai (held_tracker = None) thi dung nguong `grace_s` cu.
        """
        if self.held_tracker is None:
            return frame.t - self._last_present_t > self.grace_s
        return self.held_tracker.closed or rounds_between(self._screen_stage, stage) >= 1

    def _read_stage_in_screen(self, frame: Frame, latency: dict[str, float]) -> None:
        """Man chon loi che vang/cap/mau nhung VAN hien stage: lay rieng stage.

        Cac truong con lai giu gia tri truoc man (tracker danh dau stale).
        """
        t0 = time.perf_counter()
        try:
            reading = self.hud_reader.read(frame.image)
        except Exception:                             # noqa: BLE001 - thieu stage khong lam hong chu ky
            return
        stage = reading.find("stage") if hasattr(reading, "find") else None
        if stage is None or not stage.present or not stage.value:
            return
        self.game_tracker.update(HudReading(fields=(stage,)))
        latency["hud"] = (time.perf_counter() - t0) * 1000.0

    def _hud_unchanged(self, image: Any) -> bool:
        """Vung HUD y het lan doc truoc -> khoi OCR lai (~1 s moi lan)."""
        import cv2  # noqa: PLC0415

        signature = []
        for name in HUD_SIGNATURE_FIELDS:
            try:
                crop = self.regions.crop(image, "hud", name)
            except Exception:                         # noqa: BLE001 - ROI thieu thi bo qua toi uu
                return False
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
            signature.append(cv2.resize(gray, (16, 8), interpolation=cv2.INTER_AREA).astype("float32"))

        same = self._hud_signature is not None and all(
            thumb_diff(a, b) < 0.5 for a, b in zip(self._hud_signature, signature)
        )
        self._hud_signature = signature
        return same

    def _state_note(self, choices: Sequence[Any], state: Any, bundle: Any) -> str:
        """Trang thai tran da doi xep hang the nao - de nguoi choi thay no co tac dung."""
        engine = getattr(self.advisor, "augment_advisor", None)
        ranking = getattr(bundle, "ranking", None)
        if engine is None or ranking is None:
            return ""
        try:
            from ..decision.state_effect import explain, measure  # noqa: PLC0415

            return explain(measure(engine, choices, state), state, ranking)
        except Exception:                             # noqa: BLE001 - phan phu, khong duoc lam hong chu ky
            return ""

    def _detect_new_game(self, reading: Any) -> None:
        """Stage tut nguoc ve 1-x = van moi. Quen HUD cua van truoc."""
        field_read = reading.find("stage") if hasattr(reading, "find") else None
        new_key = stage_key(getattr(field_read, "value", None))
        if new_key is None:
            return
        old_key = stage_key(self.game_tracker.state().stage)
        old_major = old_key[0] if old_key else 0
        if new_key[0] == 1 and old_major >= 3:
            # Phai 2 lan doc lien tiep moi reset: mot lan misread khong duoc xoa state (audit A1).
            self._new_game_votes += 1
            if self._new_game_votes >= 2:
                self._new_game_votes = 0
                self.new_game()
                self._game_index += 1
        else:
            self._new_game_votes = 0

    def _game_id(self) -> str | None:
        """Khoa khoi cap van cho ScenarioLogger, hoac None khi khong biet nguon.

        `source_id` rong -> None, KHONG phai mot chuoi doan bua. Mot khoa bia ra
        con te hon khong co khoa: `correlation` se tin no va gop cac van khac
        nhau vao cung mot khoi.
        """
        if not self.source_id:
            return None
        return derive_game_id(self.source_id, self._game_index)

    def _peers(self, slot: int) -> tuple[str, ...]:
        """Loi da chot (mot ten) o cac o khac cua man nay - cung bac voi o `slot`."""
        return tuple(
            c.api_names[0] for i, c in enumerate(self._cards)
            if i != slot and c is not None and len(c.api_names) == 1
        )

    def _agreed_titles(self, frame: Frame, ready: Sequence[int]) -> tuple[int, ...]:
        """O chua du khung yen nhung hai khung lien tiep doc tieu de ra cung mot ten moi."""
        peek = getattr(self.card_reader, "peek_title", None)
        if peek is None:
            return ()
        candidates = self.screen_tracker.peekable(exclude=ready)
        agreed = []
        for slot in range(SLOTS):
            if slot not in candidates:
                self._peeks[slot] = ()            # phai LIEN TIEP: khung lat/da doc thi dem lai
                continue
            try:
                key = tuple(peek(frame.image, slot))
            except Exception:                     # noqa: BLE001 - doc thu hong thi cho anh yen nhu cu
                key = ()
            # Vua bam doi ma tieu de van la the cu (`_shown`) thi chua chot.
            if key and key == self._peeks[slot] and key != self._shown[slot]:
                agreed.append(slot)
            self._peeks[slot] = key
        return tuple(agreed)

    def _trait_page(self, frame: Frame) -> int | None:
        page_fn = getattr(self.card_reader, "trait_page", None)
        if page_fn is None:
            return None
        try:
            return page_fn(frame.image)
        except Exception:                             # noqa: BLE001 - nhu khong phan trang
            return None

    def _remember_page1(self, frame: Frame) -> bool:
        """Ngoai man: bang dang o trang 1 thi doc va nho lai. Chi mot lan rec nho neu khong."""
        if self._trait_page(frame) != 1:
            return False
        try:
            traits = self.card_reader.read_traits(frame.image)
        except Exception:                             # noqa: BLE001
            return False
        if traits:
            self._page1_traits = traits
        return True

    def _read_traits(self, frame: Frame) -> dict[str, int]:
        page = self._trait_page(frame)
        try:
            # Trang 2 chi con toc/he 1 tuong chua kich hoat: lay trang 1 da nho.
            traits = dict(self._page1_traits) if page == 2 else self.card_reader.read_traits(frame.image)
        except Exception:                             # noqa: BLE001 - toc/he la phu, khong duoc lam hong chu ky
            traits = {}
        if traits and page == 1:
            self._page1_traits = dict(traits)
        if traits:
            self._traits = traits
            # Doc rong (OCR hong) thi lan doc sau o man nay thu lai.
            self._screen_traits_read = True
        return dict(self._traits)

    # -- noi bo ------------------------------------------------------------

    def _reset_screen(self) -> None:
        self._in_screen = False
        self._cards = [None] * SLOTS
        self._rerolls = RerollState()
        self.screen_tracker.reset()
        self._last_emit = None

    @staticmethod
    def _emit_key(cards: Sequence[CardRead], state: Any) -> tuple:
        return (
            tuple(tuple(c.api_names) for c in cards),
            state.gold, state.level, state.hp, state.xp, state.stage,
            # Chi doi trait/do/loi cung phai ra goi y moi (truoc day bi dedup nuot).
            tuple(sorted(state.active_traits.items())),
            tuple(sorted(state.completed_items)), tuple(sorted(state.item_components)),
            tuple(sorted(state.augments)),
        )
