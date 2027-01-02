"""Settings window. All option pages are generated from config.SCHEMA / PET_SCHEMA."""
import copy, json, random
from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QPixmap, QPainter, QColor, QIcon
from PySide6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QLabel, QLineEdit,
                               QComboBox, QListWidget, QListWidgetItem, QPushButton, QCheckBox, QSlider,
                               QSpinBox, QDoubleSpinBox, QFormLayout, QScrollArea, QGroupBox, QColorDialog,
                               QFileDialog, QMessageBox, QListView, QFrame, QSplitter, QGraphicsDropShadowEffect)

from . import config as C
from .sprites import REGISTRY, CATEGORIES, SEQUENCES
from .render import Ctx
from .actors import paint_sprite, PetActor
from . import platform_utils as PU
from . import theme as TH
from . import about_info as AI
from . import sound as SND

TILE = {"color": "#12131a"}


class _ShowcaseController:
    """Drives the "Random Showcase" button: picks 10 random objects and shows
    them one at a time, each moving/animating completely normally - walking,
    flying, swinging etc. exactly as it would if you'd ticked it yourself -
    for 3 seconds, then speaks its name and moves on to the next. It's still
    entirely separate from the Objects tab's checkboxes (cfg["pets"]): it
    never touches your config or calls engine.rebuild(), so whatever you've
    manually ticked keeps showing on screen, untouched, the whole time.

    Once a round of 10 finishes, it picks a fresh random 10 and keeps going -
    it only ever stops when "Stop showcase" is clicked (or the app quits from
    the tray). Closing or hiding the Settings window does NOT stop it: the
    dialog object itself stays alive in the background (engine.run() keeps
    one singleton instance for the app's whole lifetime, just hiding/showing
    it), so these timers and the on-screen actor keep running exactly as if
    Settings had stayed open."""
    STEP_MS = 3000      # how long each object stays up before its name is spoken and it's swapped
    FRAME_MS = 33       # animation tick, ~30fps

    def __init__(self, dlg):
        self.dlg = dlg
        self.queue = []
        self.actor = None
        self._active = False
        self.anim_timer = QTimer(dlg); self.anim_timer.timeout.connect(self._animate)
        self.step_timer = QTimer(dlg); self.step_timer.setSingleShot(True)
        self.step_timer.timeout.connect(self._advance)

    def running(self):
        return self._active

    def start(self):
        if self._active:
            return
        self._active = True
        self.queue = random.sample(list(REGISTRY.keys()), min(10, len(REGISTRY)))
        self.dlg.showcase_btn.setText("⏹ Stop showcase")
        self.anim_timer.start(self.FRAME_MS)
        self._show_next()

    def stop(self):
        self._active = False
        self.queue = []
        self.step_timer.stop(); self.anim_timer.stop()
        self._clear_actor()
        self.dlg.showcase_btn.setText("🎲 Random Showcase")

    def _clear_actor(self):
        if self.actor is not None:
            self.actor.close(); self.actor.deleteLater(); self.actor = None

    def _advance(self):
        # The 3 seconds for the current object are up: say its name, then
        # replace it with the next one in the queue.
        if self.actor is not None and self.dlg.cfg.get("sound_enabled", True):
            SND.speak(self.actor.spec.name)
        # Give the TTS backend's own async start-up a moment to begin before
        # doing the (synchronous) work of tearing down/building the next
        # window right here - doing that immediately, before speech had
        # actually started playing, was the cause of the "audio delay for
        # each character" (the backend needs the event loop to turn once to
        # get going, and the next widget's construction was eating that turn
        # first every single time).
        QTimer.singleShot(0, self._show_next)

    def _show_next(self):
        if not self._active:
            return
        self._clear_actor()
        if not self.queue:
            # A full round of 10 just finished - refill with a fresh random
            # batch and keep going indefinitely, rather than stopping. Only
            # an explicit Stop (or quitting the app) ends this now.
            self.queue = random.sample(list(REGISTRY.keys()), min(10, len(REGISTRY)))
        pid = self.queue.pop(0)
        spec = REGISTRY[pid]
        screen = QApplication.primaryScreen()
        # Same cfg as your real desktop pets - same size/speed settings, same
        # placement logic (_place_initial, called by PetActor itself) - so it
        # behaves exactly like a normal one, moving around as usual, not
        # frozen in place.
        self.actor = PetActor(spec, C.sanitize(copy.deepcopy(self.dlg.cfg)), screen)
        self.actor.show()
        self.step_timer.start(self.STEP_MS)

    def _animate(self):
        if self.actor is not None:
            self.actor.step(self.FRAME_MS / 1000.0)
            self.actor.update()


def _elevate(widget, blur=22, y=5, alpha=130):
    """A soft drop shadow under a card/group box - the one bit of visual
    depth QSS alone can't do, so it's applied here in Python instead. Purely
    cosmetic (no effect on layout or behaviour); every "card"-style panel in
    the Settings window gets one, for a lifted, less flat look."""
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur); eff.setOffset(0, y); eff.setColor(QColor(0, 0, 0, alpha))
    widget.setGraphicsEffect(eff)
    return widget


def preview_pixmap(spec, size=84):
    pm = QPixmap(size, size); pm.fill(QColor(TILE["color"]))
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    if spec.custom and spec.kind == "swing":
        W, H, rope, ang = 130, 130, 70, 0.35
    elif spec.kind == "swing":
        W, H, rope, ang = 100, 100, 0, 0.0
    else:
        W, H, rope, ang = spec.w, spec.h, 0, 0.0
    sc = (size - 8) / max(W, H)
    p.translate((size - W * sc) / 2, (size - H * sc) / 2)
    p.scale(sc, sc)
    glyph = SEQUENCES[spec.id][0] if spec.id in SEQUENCES else ""
    ctx = Ctx(t=0.8, W=W, H=H, rope=rope, ang=ang, gait=0.4, shadow=False, glyph=glyph)
    paint_sprite(p, spec, ctx)
    p.end()
    return pm


class SliderSpin(QWidget):
    """Slider + spinbox pair for int / float settings."""
    def __init__(self, spec, value, on_change):
        super().__init__()
        self.flt = spec["type"] == "float"
        lo, hi = spec["min"], spec["max"]
        self.mul = 100 if self.flt else 1
        lay = QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0)
        self.sl = QSlider(Qt.Horizontal); self.sl.setRange(int(lo * self.mul), int(hi * self.mul))
        if self.flt:
            self.sp = QDoubleSpinBox(); self.sp.setDecimals(2); self.sp.setSingleStep(0.05)
        else:
            self.sp = QSpinBox()
        self.sp.setRange(lo, hi); self.sp.setFixedWidth(78)
        self.sp.setValue(value); self.sl.setValue(int(round(value * self.mul)))
        lay.addWidget(self.sl, 1); lay.addWidget(self.sp)
        self.sl.valueChanged.connect(lambda v: self._from_slider(v, on_change))
        self.sp.valueChanged.connect(lambda v: self._from_spin(v, on_change))

    def _from_slider(self, v, cb):
        val = v / self.mul if self.flt else v
        self.sp.blockSignals(True); self.sp.setValue(val); self.sp.blockSignals(False); cb(val)

    def _from_spin(self, v, cb):
        self.sl.blockSignals(True); self.sl.setValue(int(round(v * self.mul))); self.sl.blockSignals(False); cb(v)

    def set(self, v):
        self.sp.blockSignals(True); self.sl.blockSignals(True)
        self.sp.setValue(v); self.sl.setValue(int(round(v * self.mul)))
        self.sp.blockSignals(False); self.sl.blockSignals(False)


class ColorButton(QPushButton):
    def __init__(self, value, on_change):
        super().__init__()
        self.value, self.cb = value, on_change
        self.setFixedWidth(110)
        self.clicked.connect(self.pick)
        self.paint()

    def paint(self):
        c = QColor(self.value)
        fg = "#000" if c.lightness() > 128 else "#fff"
        self.setText(self.value)
        self.setStyleSheet(f"background:{self.value};color:{fg};border:1px solid #666;padding:4px;")

    def pick(self):
        c = QColorDialog.getColor(QColor(self.value), self, "Choose colour")
        if c.isValid():
            self.value = c.name(); self.paint(); self.cb(self.value)

    def set(self, v):
        self.value = v; self.paint()


def make_widget(spec, value, on_change):
    t = spec["type"]
    if t == "bool":
        w = QCheckBox(); w.setChecked(bool(value)); w.toggled.connect(on_change); w.set = w.setChecked
    elif t in ("int", "float"):
        w = SliderSpin(spec, value, on_change)
    elif t == "choice":
        w = QComboBox()
        for ch in spec["choices"]:
            w.addItem(str(ch), ch)
        w.setCurrentIndex(max(0, w.findData(value)))
        w.currentIndexChanged.connect(lambda i, w=w: on_change(w.itemData(i)))
        w.set = lambda v, w=w: w.setCurrentIndex(max(0, w.findData(v)))
    elif t == "color":
        w = ColorButton(value, on_change)
    else:  # text / time
        w = QLineEdit(str(value)); w.textChanged.connect(on_change); w.set = w.setText
        if t == "time":
            w.setInputMask("99:99"); w.setFixedWidth(70)
    return w


class SettingsDialog(QDialog):
    LIVE_DELAY_MS = 500

    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.setWindowTitle(f"{C.APP_NAME} {C.VERSION} - Settings")
        self.resize(1060, 700)
        self.cfg = copy.deepcopy(engine.cfg)
        self.widgets, self.pet_widgets = {}, {}
        self.cur = None            # selected object id
        self._loading = True
        self._need_rebuild = False
        self.colors = TH.apply_theme(QApplication.instance(), self.cfg["theme"], self.cfg["ui_accent"])
        TILE["color"] = self.colors["tile"]
        self._debounce = QTimer(self); self._debounce.setSingleShot(True)
        self._debounce.timeout.connect(self._live_apply)

        root = QVBoxLayout(self)
        self.tabs = QTabWidget(); root.addWidget(self.tabs, 1)
        self.tabs.addTab(self._objects_tab(), f"Objects ({len(REGISTRY)})")
        n = sum(1 for s in C.SCHEMA if s["group"] in ("General", "Appearance", "Behaviour"))
        self.tabs.addTab(self._settings_tab(), f"Settings ({n})")
        nb = sum(1 for s in C.SCHEMA if s["group"] == "Badge")
        self.tabs.addTab(self._form_tab("Badge"), f"Badge ({nb})")
        self.tabs.addTab(self._about_tab(), "About")

        bar = QHBoxLayout(); root.addLayout(bar)
        self.status = QLabel(""); bar.addWidget(self.status, 1)
        self.live = QCheckBox("Live preview"); self.live.setChecked(True)
        self.live.setToolTip("Apply and save every change automatically after a short pause"); bar.addWidget(self.live)
        for text, fn in (("Export...", self.export_cfg), ("Import...", self.import_cfg),
                         ("Reset all", self.reset_all), ("Apply", self.apply)):
            b = QPushButton(text); b.clicked.connect(lambda _=False, f=fn: f()); bar.addWidget(b)
        ok = QPushButton("OK"); ok.setDefault(True); ok.clicked.connect(lambda: (self.apply(), self.hide()))
        cancel = QPushButton("Close"); cancel.clicked.connect(self.hide)
        bar.addWidget(ok); bar.addWidget(cancel)
        self._loading = False
        self.reload()

    # ───────────── change tracking / apply ─────────────
    def _touch(self, rebuild=True):
        """Called after every edit. With Live preview on, applies (and saves) after a short pause."""
        if self._loading:
            return
        self._need_rebuild = self._need_rebuild or rebuild
        if self.live.isChecked():
            self._debounce.start(self.LIVE_DELAY_MS)

    def _live_apply(self):
        self.apply(rebuild=self._need_rebuild)

    def apply(self, rebuild=True):
        """Validate, save to disk and (optionally) rebuild the on-screen objects. The engine gets its OWN copy,
        so later edits in this window never change the running config until applied."""
        self._debounce.stop()
        cfg = C.sanitize(copy.deepcopy(self.cfg))
        C.save(cfg)
        if rebuild or self._need_rebuild:
            self.engine.rebuild(cfg)
        else:
            self.engine.cfg = cfg
        self._need_rebuild = False
        self._update_status()

    def load(self, cfg):
        """Load a config into every widget (used for open, Reset all and Import)."""
        self._loading = True
        try:
            self.cfg = copy.deepcopy(cfg)
            self.retheme()
            for k, wdg in self.widgets.items():
                wdg.set(self.cfg[k])
            self.list.blockSignals(True)
            try:
                for pid, it in self.items.items():
                    it.setCheckState(Qt.Checked if self.cfg["pets"].get(pid, {}).get("enabled") else Qt.Unchecked)
            finally:
                self.list.blockSignals(False)
            self.refilter()
            if self.cur:
                self._load_pet(self.cur)
            self._update_status()
        finally:
            self._loading = False

    def reload(self):
        self.load(self.engine.cfg)

    # ───────────── Objects tab ─────────────
    def _objects_tab(self):
        w = QWidget(); lay = QHBoxLayout(w)
        left = QVBoxLayout(); lay.addLayout(left, 3)
        row = QHBoxLayout(); left.addLayout(row)
        self.search = QLineEdit(); self.search.setPlaceholderText("Search objects...")
        self.search.textChanged.connect(self.refilter); row.addWidget(self.search, 1)
        self.catbox = QComboBox(); self.catbox.addItem("All categories"); self.catbox.addItems(CATEGORIES)
        self.catbox.currentIndexChanged.connect(self.refilter); row.addWidget(self.catbox)
        row2 = QHBoxLayout(); left.addLayout(row2)
        for text, fn in (("Select shown", lambda: self.bulk(True)), ("Clear shown", lambda: self.bulk(False)),
                         ("Shuffle (random 10)", self.shuffle)):
            b = QPushButton(text); b.clicked.connect(lambda _=False, f=fn: f()); row2.addWidget(b)
        self.showcase_btn = QPushButton("🎲 Random Showcase"); self.showcase_btn.setObjectName("showcaseBtn")
        self.showcase_btn.setToolTip("Shows random objects one by one, full-size on screen, and speaks each "
                                      "name - doesn't change what's on your desktop (manually-added objects are "
                                      "untouched the whole time). Keeps cycling new random batches until you "
                                      "press Stop - closing Settings or clicking Apply/OK doesn't stop it.")
        self.showcase_btn.clicked.connect(self._toggle_showcase)
        _elevate(self.showcase_btn, blur=14, y=3, alpha=120)
        row2.addWidget(self.showcase_btn)

        self.list = QListWidget(); self.list.setViewMode(QListView.IconMode)
        self.list.setIconSize(QSize(84, 84)); self.list.setResizeMode(QListView.Adjust)
        self.list.setSpacing(8); self.list.setWordWrap(True); self.list.setUniformItemSizes(True)
        self.list.setMovement(QListView.Static); self.list.setGridSize(QSize(112, 130))
        self.items = {}
        for pid, spec in REGISTRY.items():
            it = QListWidgetItem(QIcon(preview_pixmap(spec)), spec.name)
            it.setData(Qt.UserRole, pid)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked)
            it.setToolTip(f"{spec.name} - {spec.cat} ({spec.kind})")
            self.list.addItem(it); self.items[pid] = it
        self.list.itemChanged.connect(self._item_toggled)
        self.list.currentItemChanged.connect(self._select)
        left.addWidget(self.list, 1)

        right = _elevate(QGroupBox("Selected object")); lay.addWidget(right, 2)
        rl = QVBoxLayout(right)
        self.sel_icon = QLabel(); self.sel_icon.setAlignment(Qt.AlignCenter); rl.addWidget(self.sel_icon)
        self.sel_name = QLabel("Click an object"); self.sel_name.setAlignment(Qt.AlignCenter)
        self.sel_name.setStyleSheet("font-weight:bold;font-size:15px;"); rl.addWidget(self.sel_name)
        # Quick access to the single global Sound switch, right here where
        # people look for it while picking objects - still just one switch
        # for the whole app, not a per-object setting; it mirrors (and stays
        # in sync with) the same "Sound" checkbox on the Settings tab.
        self.quick_sound = QCheckBox("\U0001f50a Sound (click-to-speak for objects on your desktop)")
        self.quick_sound.setChecked(bool(self.cfg.get("sound_enabled", True)))
        self.quick_sound.toggled.connect(lambda v: self._global_changed("sound_enabled", v))
        rl.addWidget(self.quick_sound)
        form = QFormLayout(); rl.addLayout(form)
        self.pet_form = form
        for s in C.PET_SCHEMA:
            if s["group"] == "Sequence":
                continue   # Alphabet/Numbers only - built as self.seq_box below instead
            wdg = make_widget(s, s["default"], lambda v, k=s["key"]: self._pet_changed(k, v))
            self.pet_widgets[s["key"]] = wdg
            form.addRow(s["label"], wdg)
        self.zone_hint = QLabel("Where: top/middle/bottom = lane for walkers & flyers; "
                                "top-left / top-right etc. = corner for swingers & corner decor.")
        self.zone_hint.setWordWrap(True); self.zone_hint.setStyleSheet("color:#888;"); rl.addWidget(self.zone_hint)
        self.speak_hint = QLabel("Tip: with \"Sound\" above turned on, click an object on your "
                                 "desktop to hear its name once - but only while \"Click-through\" "
                                 "(Settings tab) is off, since on means clicks pass straight through "
                                 "to whatever's underneath.")
        self.speak_hint.setWordWrap(True); self.speak_hint.setStyleSheet("color:#888;"); rl.addWidget(self.speak_hint)

        # Only shown for the Alphabet and Numbers objects (sprites.SEQUENCES):
        # Play/Pause + a speed slider, instead of the generic field widgets
        # every other object gets from PET_SCHEMA above.
        self.seq_box = _elevate(QGroupBox("Sequence playback"))
        sb = QVBoxLayout(self.seq_box)
        self.seq_play_btn = QPushButton("\u25b6 Play"); self.seq_play_btn.clicked.connect(self._toggle_seq_playing)
        sb.addWidget(self.seq_play_btn)
        # "seq_playing" has no visible widget of its own (the Play/Pause
        # button above drives it) but is still registered in pet_widgets,
        # hidden, so it goes through the exact same load/edit/persist path
        # as every other per-object setting instead of a bespoke one.
        playing_spec = next(s for s in C.PET_SCHEMA if s["key"] == "seq_playing")
        self.pet_widgets["seq_playing"] = make_widget(playing_spec, playing_spec["default"],
                                                       lambda v: self._pet_changed("seq_playing", v))
        self.pet_widgets["seq_playing"].setVisible(False)
        sb.addWidget(self.pet_widgets["seq_playing"])
        interval_spec = next(s for s in C.PET_SCHEMA if s["key"] == "seq_interval")
        wdg = make_widget(interval_spec, interval_spec["default"], lambda v: self._pet_changed("seq_interval", v))
        self.pet_widgets["seq_interval"] = wdg
        il = QFormLayout(); il.addRow(interval_spec["label"], wdg); sb.addLayout(il)
        self.seq_box.setVisible(False)
        rl.addWidget(self.seq_box)

        rb = QPushButton("Reset this object"); rb.clicked.connect(lambda: self.reset_pet()); rl.addWidget(rb)
        rl.addStretch(1)
        return w

    def _update_seq_play_btn(self, playing):
        self.seq_play_btn.setText("\u23f8 Pause" if playing else "\u25b6 Play")

    def _toggle_seq_playing(self):
        if not self.cur or self.cur not in SEQUENCES:
            return
        self.pet_widgets["seq_playing"].setChecked(not self.pet_widgets["seq_playing"].isChecked())

    def shuffle(self):
        """Replace whatever's currently enabled with 10 randomly chosen objects."""
        ids = list(self.items.keys())
        random.shuffle(ids)
        pick = set(ids[:10])
        self.list.blockSignals(True)
        try:
            for pid, it in self.items.items():
                it.setCheckState(Qt.Checked if pid in pick else Qt.Unchecked)
                self._pet(pid)["enabled"] = pid in pick
        finally:
            self.list.blockSignals(False)
        if self.cur:
            was = self._loading; self._loading = True
            try: self.pet_widgets["enabled"].set(self._pet(self.cur)["enabled"])
            finally: self._loading = was
        self._update_status(); self._touch()

    def _toggle_showcase(self):
        """The 3D black/white Random Showcase button: start if idle, Stop if
        a showcase is already running (the button's own label says which)."""
        ctrl = getattr(self, "_showcase_ctrl", None)
        if ctrl is None:
            ctrl = self._showcase_ctrl = _ShowcaseController(self)
        ctrl.stop() if ctrl.running() else ctrl.start()

    # Deliberately no hideEvent override here any more: closing/hiding
    # Settings (via Close, OK/Apply, the window's own X button, or just
    # re-minimizing to the tray) must NOT stop a running showcase - it keeps
    # cycling in the background, since the Settings dialog itself is never
    # destroyed (engine.run()'s show_settings() keeps one instance alive for
    # the app's whole lifetime and only hides/shows it).

    # ───────────── global option tabs ─────────────
    def _settings_tab(self):
        """One merged, simplified tab for what used to be three separate
        tabs (General / Appearance / Behaviour) - same settings, grouped
        under headings inside a single scrollable page."""
        sc = QScrollArea(); sc.setWidgetResizable(True)
        page = QWidget(); pl = QVBoxLayout(page)
        pl.setContentsMargins(14, 14, 14, 14); pl.setSpacing(18)
        for grp in ("General", "Appearance", "Behaviour"):
            box = _elevate(QGroupBox(grp))
            form = QFormLayout(box)
            form.setVerticalSpacing(10); form.setHorizontalSpacing(14)
            for s in C.SCHEMA:
                if s["group"] != grp:
                    continue
                wdg = make_widget(s, s["default"], lambda v, k=s["key"]: self._global_changed(k, v))
                self.widgets[s["key"]] = wdg
                if s["type"] == "bool":
                    wdg.setText(s["label"]); form.addRow(wdg)
                else:
                    form.addRow(s["label"], wdg)
                if s["key"] == "sound_enabled":
                    # Click-to-speak needs BOTH this toggle on AND Click-through
                    # off, which is easy to miss - this button speaks a test
                    # phrase right now, independent of Click-through, and
                    # reports exactly why nothing was heard instead of leaving
                    # that to guesswork (see sound.py's last_error()).
                    test_btn = QPushButton("Test sound"); test_btn.clicked.connect(self._test_sound)
                    form.addRow("", test_btn)
            pl.addWidget(box)
        pl.addStretch(1)
        sc.setWidget(page)
        return sc

    def _test_sound(self):
        SND.speak("King Animated Desktop")
        if SND.last_ok():
            QMessageBox.information(self, "Test sound", "If you didn't hear anything just now, "
                                     "your system has no text-to-speech voice installed - this app "
                                     "can't add one, but Windows' own Speech settings can.")
        else:
            QMessageBox.warning(self, "Test sound", f"Couldn't speak: {SND.last_error()}")

    def _form_tab(self, group):
        page = QWidget(); form = QFormLayout(page)
        for s in C.SCHEMA:
            if s["group"] != group:
                continue
            wdg = make_widget(s, s["default"], lambda v, k=s["key"]: self._global_changed(k, v))
            self.widgets[s["key"]] = wdg
            if s["type"] == "bool":
                wdg.setText(s["label"]); form.addRow(wdg)
            else:
                form.addRow(s["label"], wdg)
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setWidget(page)
        return sc

    def _global_changed(self, key, val):
        if self._loading:
            return
        self.cfg[key] = val
        if key == "sound_enabled":
            # The Objects-tab quick toggle and the Settings-tab checkbox
            # both drive this one cfg key - whichever one the user just
            # clicked, reflect the same state on the other without
            # re-triggering its own toggled signal.
            for w in (getattr(self, "quick_sound", None), self.widgets.get("sound_enabled")):
                if w is not None and w.isChecked() != val:
                    w.blockSignals(True); w.setChecked(val); w.blockSignals(False)
        if key in ("theme", "ui_accent"):
            self.retheme(); self._touch(rebuild=False)
        else:
            self._touch()

    # ───────────── About tab (slim) ─────────────
    def _about_tab(self):
        page = QWidget(); outer = QVBoxLayout(page); outer.setContentsMargins(18, 14, 18, 14); outer.setSpacing(16)
        card = _elevate(QFrame()); card.setObjectName("card"); cl = QHBoxLayout(card); cl.setContentsMargins(18, 16, 18, 16)
        self.info_icon = QLabel(); self.info_icon.setFixedSize(84, 84); self.info_icon.setAlignment(Qt.AlignCenter)
        cl.addWidget(self.info_icon)
        self.info_head = QLabel(); self.info_head.setTextFormat(Qt.RichText); self.info_head.setWordWrap(True)
        self.info_head.setOpenExternalLinks(True)
        cl.addWidget(self.info_head, 1); outer.addWidget(card)

        dev = _elevate(QFrame()); dev.setObjectName("card"); dl = QVBoxLayout(dev); dl.setContentsMargins(18, 14, 18, 14)
        self.info_dev = QLabel(); self.info_dev.setTextFormat(Qt.RichText); self.info_dev.setWordWrap(True)
        self.info_dev.setOpenExternalLinks(True); dl.addWidget(self.info_dev); outer.addWidget(dev)

        row = QHBoxLayout()
        self.info_buttons = {}
        for key, text, fn in (("website", "Visit website", lambda: self._open_url(AI.WEBSITE)),
                              ("privacy", "Privacy policy", lambda: self._open_url(AI.PRIVACY_REPO_URL)),
                              ("terms", "Terms of use", lambda: self._open_url(AI.TERMS_REPO_URL)),
                              ("source", "Source code", lambda: self._open_url(AI.REPO_URL))):
            b = QPushButton(text); b.clicked.connect(lambda _=False, f=fn: f()); row.addWidget(b); self.info_buttons[key] = b
        outer.addLayout(row)
        outer.addStretch(1)
        self._fill_info()
        return page

    def _fill_info(self):
        c = getattr(self, "colors", TH.colors(self.cfg.get("theme", "pitch-black"), self.cfg.get("ui_accent", "#00ffd0")))
        acc, mut = c["accent"], c["muted"]
        from .engine import tray_icon
        self.info_icon.setPixmap(tray_icon().pixmap(72, 72))
        n = len(REGISTRY)
        self.info_head.setText(
            f"<div style='font-size:22px;font-weight:bold;color:{acc}'>{C.APP_NAME}</div>"
            f"<div style='color:{mut}'>Version {C.VERSION} &middot; "
            f"<a style='color:{mut}' href='{AI.LICENSE_URL}'>{AI.LICENSE_NAME}</a></div>"
            f"<p>{AI.APP_TAGLINE}.<br>{n} objects &middot; click one to hear its name &middot; "
            f"{len(C.SCHEMA)} global settings &middot; {len(C.PET_SCHEMA)} per object.</p>"
            f"<div style='color:{acc}'>{AI.PLEDGE}</div>")
        self.info_dev.setText(
            f"<div style='font-size:15px;font-weight:bold;color:{acc}'>Developer</div>"
            f"<table cellpadding='3'>"
            f"<tr><td style='color:{mut}'>Name</td><td><b>{AI.DEV_NAME}</b> ({AI.DEV_HANDLE})</td></tr>"
            f"<tr><td style='color:{mut}'>Team</td><td><b>{AI.BRAND}</b> &middot; {AI.LOCATION}</td></tr>"
            f"<tr><td style='color:{mut}'>Your data</td><td>Stays on this PC: <code>{C.config_path()}</code></td></tr>"
            f"</table>")

    def _open_url(self, url):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        return QDesktopServices.openUrl(QUrl(url))

    # ───────────── theme ─────────────
    def retheme(self):
        self.colors = TH.apply_theme(QApplication.instance(), self.cfg["theme"], self.cfg["ui_accent"])
        TILE["color"] = self.colors["tile"]
        if hasattr(self, "items"):
            self.list.blockSignals(True)          # setIcon fires itemChanged -> would wipe the selection
            try:
                for pid, it in self.items.items():
                    it.setIcon(QIcon(preview_pixmap(REGISTRY[pid])))
            finally:
                self.list.blockSignals(False)
            if self.cur:
                self.sel_icon.setPixmap(preview_pixmap(REGISTRY[self.cur], 120))
        if hasattr(self, "info_head"):
            self._fill_info()

    # ───────────── objects: data <-> widgets ─────────────
    def _pet(self, pid):
        return self.cfg["pets"].setdefault(pid, dict(C.PET_DEFAULTS))

    def _item_toggled(self, it):
        self._pet(it.data(Qt.UserRole))["enabled"] = it.checkState() == Qt.Checked
        if self.cur == it.data(Qt.UserRole):
            was = self._loading; self._loading = True
            try: self.pet_widgets["enabled"].set(it.checkState() == Qt.Checked)
            finally: self._loading = was
        self._update_status(); self._touch()

    def _select(self, it, _prev=None):
        if it is None:
            return
        self.cur = it.data(Qt.UserRole); self._load_pet(self.cur)

    def _load_pet(self, pid):
        spec = REGISTRY[pid]
        self.sel_icon.setPixmap(preview_pixmap(spec, 120)); self.sel_name.setText(f"{spec.name}  ({spec.kind})")
        pc = self._pet(pid)
        was = self._loading; self._loading = True
        try:
            for k, wdg in self.pet_widgets.items():
                wdg.set(pc[k])
            is_seq = pid in SEQUENCES
            self.seq_box.setVisible(is_seq)
            if is_seq:
                self._update_seq_play_btn(pc.get("seq_playing", False))
        finally:
            self._loading = was

    def _pet_changed(self, key, val):
        if self._loading or not self.cur:
            return
        self._pet(self.cur)[key] = val
        if key == "enabled":
            self.list.blockSignals(True)
            try: self.items[self.cur].setCheckState(Qt.Checked if val else Qt.Unchecked)
            finally: self.list.blockSignals(False)
        if key == "seq_playing":
            self._update_seq_play_btn(val)
        self._update_status(); self._touch()

    def reset_pet(self):
        if self.cur:
            en = self._pet(self.cur)["enabled"]
            self.cfg["pets"][self.cur] = dict(C.PET_DEFAULTS, enabled=en); self._load_pet(self.cur); self._touch()

    def refilter(self, *_):
        q, cat = self.search.text().lower().strip(), self.catbox.currentText()
        for pid, it in self.items.items():
            sp = REGISTRY[pid]
            it.setHidden(not ((not q or q in sp.name.lower() or q in sp.cat.lower() or q in sp.kind)
                              and (cat == "All categories" or sp.cat == cat)))
        # QListWidget in IconMode doesn't reliably re-flow its grid just
        # from items being hidden/shown - without this it can leave stale
        # gaps or icons from the previous filter still visually in place
        # until something else (a resize, a scroll) forces a relayout,
        # which looks exactly like "the category dropdown doesn't work".
        self.list.doItemsLayout()

    def bulk(self, on):
        for it in self.items.values():
            if not it.isHidden():
                it.setCheckState(Qt.Checked if on else Qt.Unchecked)

    def _update_status(self):
        n = sum(1 for d in self.cfg["pets"].values() if d.get("enabled"))
        cap = self.cfg["max_active"]
        warn = f"  -  only the first {cap} objects are shown (raise 'Max pets' in Settings)" if n > cap else ""
        self.status.setText(f"{n} object(s) selected{warn}")

    # ───────────── actions ─────────────
    def reset_all(self):
        if QMessageBox.question(self, "Reset", "Reset every setting to default (objects, badge, options)?") == QMessageBox.Yes:
            self.load(C.sanitize({})); self._touch()

    def export_cfg(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export settings", "king-animated-desktop-settings.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(C.sanitize(self.cfg), f, indent=2)

    def import_cfg(self, path=None):
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, "Import settings", "", "JSON (*.json)")
        if path:
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    raise ValueError("not a King Animated Desktop settings file")
                self.load(C.sanitize(data)); self._touch()
            except Exception as e:
                QMessageBox.warning(self, "Import failed", str(e))
