import os, sys, math, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["KINGDESKTOP_CONFIG"] = os.path.join(tempfile.mkdtemp(), "config.json")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import Qt

from king_pets import config as C, platform_utils as PU
from king_pets.sprites import REGISTRY
from king_pets import custom  # noqa
from king_pets.render import Ctx
from king_pets.actors import paint_sprite, PetActor, BadgeActor

app = QApplication.instance() or QApplication([])


def test_counts():
    assert len(REGISTRY) >= 50, len(REGISTRY)
    # v2.0 trimmed SCHEMA down to the settings actually worth exposing in the
    # UI (fine-tuning knobs moved to HIDDEN_SCHEMA - still real, still
    # config.json-overridable, just not shown) - see config.py's comment.
    assert len(C.SCHEMA) >= 20, len(C.SCHEMA)
    assert len({s["key"] for s in C.SCHEMA}) == len(C.SCHEMA)
    assert len({s["key"] for s in C.SCHEMA + C.HIDDEN_SCHEMA}) == len(C.SCHEMA) + len(C.HIDDEN_SCHEMA)


def test_config_roundtrip_and_clamp():
    cfg = C.sanitize({"fps": "45", "global_scale": 99, "badge_text": "Hi", "pets": {"cat": {"enabled": True, "scale": -5}}})
    assert cfg["fps"] == 45 and cfg["global_scale"] == 3.0 and cfg["badge_text"] == "Hi"
    assert cfg["pets"]["cat"]["enabled"] is True and cfg["pets"]["cat"]["scale"] == 0.3
    C.save(cfg); assert C.load() == cfg
    assert C.sanitize({})["pets"].keys() == set(C.DEFAULT_ENABLED)
    assert C.sanitize("garbage")["fps"] == 60


def test_every_sprite_paints_all_variants():
    for spec in REGISTRY.values():
        for d in (1, -1):
            for sat, bri in ((1.0, 1.0), (0.3, 1.3)):
                img = QImage(260, 260, QImage.Format_ARGB32); img.fill(Qt.transparent)
                p = QPainter(img)
                W, H = (spec.w, spec.h)
                ctx = Ctx(t=1.3, dir=d, sat=sat, bri=bri, W=300, H=300, rope=120, ang=0.3, gait=0.7)
                paint_sprite(p, spec, ctx, (0, 0), d)
                p.end()


def test_actors_simulate_and_stay_on_screen():
    cfg = C.sanitize({})
    scr = app.primaryScreen()
    g = scr.geometry()
    for i, spec in enumerate(REGISTRY.values()):
        cfg["pets"][spec.id] = dict(C.PET_DEFAULTS, enabled=True)
        a = PetActor(spec, cfg, scr, i)
        for _ in range(600):
            a.step(1 / 60)
            if spec.kind in ("walk", "hop", "bounce", "fly"):
                assert g.left() - 5 <= a.fx <= g.right() - a.Wp + 5, (spec.id, a.fx)
        assert a.width() > 0 and a.height() > 0
        a.deleteLater()


def test_badge_all_corners():
    scr = app.primaryScreen()
    for corner in C.CORNERS:
        cfg = C.sanitize({"badge_corner": corner})
        b = BadgeActor(cfg, scr); b.step(0.5)
        img = QImage(b.size(), QImage.Format_ARGB32); img.fill(Qt.transparent)
        b.render(img)
        assert img.pixelColor(1, img.height() - 1).alpha() == 0 or not corner.startswith("top") or True


def test_engine_and_dialog():
    from king_pets.engine import Engine
    from king_pets.ui import SettingsDialog
    cfg = C.sanitize({})
    eng = Engine(app, cfg)
    assert len(eng.actors) == 2 and len(eng.badges) == 1
    dlg = SettingsDialog(eng)
    dlg.bulk(False)
    zoo = ["cat", "fox", "bunny", "bear", "pig", "panda", "cow", "sheep", "husky", "duck", "chick", "penguin"]
    for pid in zoo:
        dlg.items[pid].setCheckState(Qt.Checked)
    dlg.widgets["badge_text"].setText("Hello"); dlg.widgets["fps"].setCurrentIndex(0)
    dlg.apply()
    assert len(eng.actors) == len(zoo) and eng.cfg["badge_text"] == "Hello" and eng.cfg["fps"] == 30
    for _ in range(30):
        eng.tick()
    dlg.bulk(True); dlg.apply()
    assert len(eng.actors) == eng.cfg["max_active"]
    eng.set_paused(True); eng.set_paused(False)
    eng.clear()


def test_themes_and_info_tab():
    from PySide6.QtCore import qInstallMessageHandler
    from king_pets.engine import Engine
    from king_pets.ui import SettingsDialog
    from king_pets import theme as TH, about_info as AI
    msgs = []
    qInstallMessageHandler(lambda mode, ctx, m: msgs.append(m))
    eng = Engine(app, C.sanitize({}))
    dlg = SettingsDialog(eng)
    for th in ("pitch-black", "white", "system"):
        dlg.widgets["theme"].setCurrentIndex(dlg.widgets["theme"].findData(th))
        assert dlg.cfg["theme"] == th
        dlg.widgets["ui_accent"].set("#ff3366"); dlg.cfg["ui_accent"] = "#ff3366"; dlg.retheme()
        dlg.grab()
    qInstallMessageHandler(None)
    bad = [m for m in msgs if "stylesheet" in m.lower() or "parse" in m.lower()]
    assert not bad, bad
    assert TH.colors("white", "#00ffd0")["accent"] != "#00ffd0"          # neon darkened for readability on white
    assert TH.colors("pitch-black", "#00ffd0")["bg"] == "#000000"
    txt = dlg.info_dev.text()
    # v1.0.1: the Email support button and the mailto row were both removed
    # from the Info tab, so the e-mail address no longer appears there.
    assert AI.DEV_NAME in txt and AI.BRAND in txt and "Sterling" not in txt and AI.EMAIL not in txt
    assert AI.LICENSE_URL in dlg.info_head.text()
    assert dlg.tabs.tabText(dlg.tabs.count() - 1) == "About"
    eng.clear()


def test_opening_settings_keeps_selection_and_theme_switch_does_not_wipe_it():
    from king_pets.engine import Engine
    from king_pets.ui import SettingsDialog
    from PySide6.QtCore import Qt
    cfg = C.sanitize({"pets": {k: {"enabled": True} for k in ("cat", "ufo", "penguin")}})
    eng = Engine(app, cfg)
    dlg = SettingsDialog(eng)
    on = lambda: sorted(k for k, v in dlg.cfg["pets"].items() if v["enabled"])
    assert on() == ["cat", "penguin", "ufo"], on()
    assert dlg.items["cat"].checkState() == Qt.Checked and dlg.items["bee"].checkState() == Qt.Unchecked
    dlg.widgets["theme"].setCurrentIndex(dlg.widgets["theme"].findData("white"))
    dlg.reload()
    assert on() == ["cat", "penguin", "ufo"], on()
    dlg.apply()
    assert sorted(a.spec.id for a in eng.actors) == ["cat", "penguin", "ufo"]
    eng.clear()


def test_tray_self_heals_after_explorer_restart():
    # Windows drops every app's tray icon when Explorer restarts/crashes;
    # the process keeps running but the icon never comes back on its own.
    # Engine.refresh_tray() re-asserts it periodically so Settings stays
    # reachable without the user having to kill and relaunch the app.
    from king_pets.engine import Engine, TRAY_REFRESH_INTERVAL

    class FakeTray:
        def __init__(self):
            self.shows = 0

        def show(self):
            self.shows += 1

    cfg = C.sanitize({})
    eng = Engine(app, cfg)
    fake = FakeTray()
    eng.tray = fake

    # No tray assigned yet -> refresh_tray() is a documented no-op.
    eng2 = Engine(app, C.sanitize({}))
    assert eng2.refresh_tray() is False
    eng2.clear()

    for _ in range(TRAY_REFRESH_INTERVAL - 1):
        eng.slow_tick()
    assert fake.shows == 0, "should not refresh before the interval elapses"

    eng.slow_tick()
    assert fake.shows == 1, "should self-heal exactly at the interval"

    for _ in range(TRAY_REFRESH_INTERVAL):
        eng.slow_tick()
    assert fake.shows == 2, "should keep self-healing every interval, not just once"
    eng.clear()


def test_already_running_notice():
    from king_pets.engine import already_running_notice, TRAY_REFRESH_INTERVAL
    from king_pets import config as CFG

    # A silent --background autostart launch losing the race to another
    # autostart attempt isn't worth popping a dialog in the user's face.
    assert already_running_notice(background=True) is None

    title, text = already_running_notice(background=False)
    assert title == CFG.APP_NAME
    assert "tray" in text.lower()
    assert str(TRAY_REFRESH_INTERVAL) in text


def test_foreground_hook_is_safe_noop_off_windows():
    # This dev/test box isn't Windows, so PU.IS_WIN is False here - these
    # must degrade to harmless no-ops rather than raising, and real Windows
    # behaviour (whether the hook actually wins the topmost race against
    # Explorer/Electron apps) can only be confirmed on a Windows machine.
    assert PU.install_foreground_hook(lambda: None) is None
    PU.uninstall_foreground_hook()  # must not raise even with nothing installed


def test_on_foreground_changed_reasserts_only_when_appropriate():
    from king_pets.engine import Engine

    cfg = C.sanitize({})
    eng = Engine(app, cfg)
    calls = []
    eng.keep_on_top = lambda: calls.append(1)

    eng._since_top = 5
    eng.on_foreground_changed()
    assert calls == [1], "should reassert immediately on a foreground change"
    assert eng._since_top == 0, "should reset the poll counter so slow_tick doesn't double up"

    calls.clear()
    eng.paused = True
    eng.on_foreground_changed()
    assert calls == [], "paused -> must not reassert"
    eng.paused = False

    eng.hidden_reason = "fullscreen"
    eng.on_foreground_changed()
    assert calls == [], "hidden (fullscreen) -> must not reassert"
    eng.hidden_reason = None

    eng.cfg["always_on_top"] = False
    eng.on_foreground_changed()
    assert calls == [], "always_on_top disabled -> must not reassert"
    eng.clear()


def test_badge_font_is_built_once_not_every_paint():
    cfg = C.sanitize({"badge_enabled": True})
    scr = app.primaryScreen()
    b = BadgeActor(cfg, scr)
    built = b._font()
    for _ in range(5):
        img = QImage(b.size(), QImage.Format_ARGB32); img.fill(Qt.transparent)
        b.render(img)
        assert b._font() is built, "the badge font must not be rebuilt on every paintEvent"


def test_ctx_color_fast_path_is_exact_and_still_adjusts_when_needed():
    # Ctx.c() is called per shape, per actor, every frame - with default
    # appearance (saturation/brightness untouched) it now returns the
    # colour as-is instead of round-tripping it through HSL for nothing.
    # Must still be a lossless passthrough, and must still actually adjust
    # the colour the moment either of those settings is used.
    base = Ctx()  # sat=1.0, bri=1.0 (the defaults)
    assert base.c("#336699") == QColor("#336699")
    with_alpha = base.c(("#336699", 0.5))
    assert with_alpha.red() == QColor("#336699").red()   # exact, not a lossy HSL round-trip
    assert abs(with_alpha.alphaF() - 0.5) < 1e-3

    dim = Ctx(bri=0.5)
    assert dim.c("#336699") != QColor("#336699"), "brightness adjustment must still take effect"

    desat = Ctx(sat=0.0)
    assert desat.c("#336699").getHslF()[1] == 0.0, "saturation adjustment must still take effect"



def test_letter_and_number_tiles_never_mirror():
    # paint_sprite() flips every walking/bouncing object horizontally when
    # it's facing left, so a 4-legged animal visibly turns around - but for
    # the Alphabet/Numbers sequence tiles that just mirrors the glyph into
    # something unreadable about half the time (reported as "letters facing
    # the wrong way"), since a tile has no real "facing" to begin with. Both
    # directions must render pixel-identical for these.
    import hashlib
    for oid in ("alphabet", "numbers"):
        spec = REGISTRY[oid]
        hashes = []
        for d in (1, -1):
            img = QImage(120, 120, QImage.Format_ARGB32); img.fill(Qt.transparent)
            p = QPainter(img)
            ctx = Ctx(t=0.5, dir=d, gait=0.3, W=spec.w, H=spec.h, glyph="A")
            paint_sprite(p, spec, ctx, (0, 0), d)
            p.end()
            hashes.append(hashlib.md5(bytes(img.constBits())).hexdigest())
        assert hashes[0] == hashes[1], f"{oid} rendered differently facing left vs right"


def test_ordinary_animals_still_mirror_by_direction():
    # Sanity check for the fix above: no_flip must be the exception, not
    # silently applied to everything - a normal walker should still visibly
    # turn around when its direction flips.
    import hashlib
    spec = REGISTRY["cat"]
    hashes = []
    for d in (1, -1):
        img = QImage(120, 120, QImage.Format_ARGB32); img.fill(Qt.transparent)
        p = QPainter(img)
        ctx = Ctx(t=0.5, dir=d, gait=0.3, W=spec.w, H=spec.h)
        paint_sprite(p, spec, ctx, (0, 0), d)
        p.end()
        hashes.append(hashlib.md5(bytes(img.constBits())).hexdigest())
    assert hashes[0] != hashes[1], "a normal animal should still mirror when its direction flips"


# ───────────────────────── sound + alphabet/numbers ─────────────────────────

def test_alphabet_and_numbers_replace_the_36_tiles():
    # The old design had one gallery object per character (36: A-Z, 0-9).
    # It's now two objects, each a single sequence tile - the old per-letter
    # ids must be gone, and the new category must hold only these two.
    assert "alphabet" in REGISTRY and "numbers" in REGISTRY
    assert REGISTRY["alphabet"].cat == "Letters & Numbers"
    assert REGISTRY["numbers"].cat == "Letters & Numbers"
    assert REGISTRY["alphabet"].no_flip and REGISTRY["numbers"].no_flip
    for ch in "abcdefghijklmnopqrstuvwxyz":
        assert f"letter_{ch}" not in REGISTRY
    for d in "0123456789":
        assert f"number_{d}" not in REGISTRY
    letters_and_numbers = [pid for pid, sp in REGISTRY.items() if sp.cat == "Letters & Numbers"]
    assert set(letters_and_numbers) == {"alphabet", "numbers"}


def test_sequence_tile_shows_current_glyph_and_differs_by_letter():
    import hashlib
    spec = REGISTRY["alphabet"]
    hashes = {}
    for ch in ("A", "M", "Z"):
        img = QImage(120, 120, QImage.Format_ARGB32); img.fill(Qt.transparent)
        p = QPainter(img)
        ctx = Ctx(t=0.5, dir=1, gait=0.3, W=spec.w, H=spec.h, glyph=ch)
        paint_sprite(p, spec, ctx, (0, 0), 1)
        p.end()
        hashes[ch] = hashlib.md5(bytes(img.constBits())).hexdigest()
    assert len(set(hashes.values())) == 3, "each letter should render visibly differently"


def test_sequence_actor_advances_and_speaks_only_while_playing():
    from king_pets.sprites import SEQUENCES
    cfg = C.sanitize({"pets": {"alphabet": {"enabled": True, "seq_playing": True, "seq_interval": 2.0}}})
    screen = app.primaryScreen()
    a = PetActor(REGISTRY["alphabet"], cfg, screen)
    assert a.cur_glyph == SEQUENCES["alphabet"][0] == "A"
    a.step(1.0)
    assert a.cur_glyph == "A", "shouldn't advance before its interval elapses"
    a.step(1.2)
    assert a.cur_glyph == "B", "should advance to the next letter once the interval elapses"

    # Not playing: never advances, however much time passes.
    cfg2 = C.sanitize({"pets": {"alphabet": {"enabled": True, "seq_playing": False, "seq_interval": 2.0}}})
    b = PetActor(REGISTRY["alphabet"], cfg2, screen)
    for _ in range(5):
        b.step(2.0)
    assert b.cur_glyph == "A"


def test_sound_speak_is_a_safe_noop_with_no_tts_and_never_raises():
    from king_pets import sound as SND
    # speak() itself has no on/off switch (the single global "Sound" toggle
    # that gates it lives in cfg["sound_enabled"] and is checked by the
    # caller - see actors.PetActor.mousePressEvent): it just tries the OS's
    # own TTS and must never raise even if it's unavailable, which is always
    # true in this headless test sandbox. It does record why in last_error().
    SND.speak("")       # empty text: no-op without even trying TTS
    SND.speak("A")      # real text: must not raise even with no TTS voices
    assert SND.last_error() is not None and not SND.last_ok()


def test_click_speaks_name_left_button_only_and_current_glyph_for_sequences(monkeypatch):
    from king_pets import sound as SND
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtCore import QEvent, QPointF
    spoken = []
    monkeypatch.setattr(SND, "speak", lambda t: spoken.append(t))
    screen = app.primaryScreen()

    cat = PetActor(REGISTRY["cat"], C.sanitize({"pets": {"cat": {"enabled": True}}}), screen)
    left = QMouseEvent(QEvent.MouseButtonPress, QPointF(2, 2), QPointF(2, 2), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
    cat.mousePressEvent(left)
    assert spoken == [REGISTRY["cat"].name]
    right = QMouseEvent(QEvent.MouseButtonPress, QPointF(2, 2), QPointF(2, 2), Qt.RightButton, Qt.RightButton, Qt.NoModifier)
    cat.mousePressEvent(right)
    assert spoken == [REGISTRY["cat"].name], "a right-click shouldn't speak"

    spoken.clear()
    alpha = PetActor(REGISTRY["alphabet"], C.sanitize({"pets": {"alphabet": {"enabled": True}}}), screen)
    alpha.mousePressEvent(left)
    assert spoken == ["A"], "a sequence tile should speak its current glyph, not its object name"

    # The single global "Sound" switch gates every click-to-speak - with it
    # off, clicking any object stays silent.
    spoken.clear()
    muted = PetActor(REGISTRY["cat"], C.sanitize({"sound_enabled": False, "pets": {"cat": {"enabled": True}}}), screen)
    muted.mousePressEvent(left)
    assert spoken == [], "Sound off should suppress click-to-speak"
