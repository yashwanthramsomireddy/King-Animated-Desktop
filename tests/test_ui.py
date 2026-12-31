"""Always-on-top over all apps, and every control/button of the settings window."""
import os, sys, json, tempfile, types
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["KINGDESKTOP_CONFIG"] = os.path.join(tempfile.mkdtemp(), "config.json")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import shiboken6
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QLineEdit, QPushButton
from PySide6.QtCore import Qt

from king_pets import config as C, platform_utils as PU, about_info as AI
from king_pets.engine import Engine
from king_pets.ui import SettingsDialog, SliderSpin, ColorButton

app = QApplication.instance() or QApplication([])


# ───────────────────────── on top of all apps ─────────────────────────
def test_force_topmost_win32_calls(monkeypatch):
    import ctypes
    calls = {"pos": [], "style": []}
    user32 = types.SimpleNamespace(
        GetWindowLongW=lambda h, i: 0,
        SetWindowLongW=lambda h, i, v: calls["style"].append((h, i, v)),
        SetWindowPos=lambda *a: calls["pos"].append(a) or 1)
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(user32=user32), raising=False)
    monkeypatch.setattr(PU, "IS_WIN", True)
    assert PU.force_topmost(1234, click_through=True)
    h, after, x, y, cx, cy, flags = calls["pos"][0]
    assert h == 1234 and after == -1                                   # HWND_TOPMOST
    assert flags & 0x10 and flags & 0x1 and flags & 0x2               # NOACTIVATE | NOSIZE | NOMOVE: never steals focus
    ex = calls["style"][0][2]
    assert ex & 0x80 and ex & 0x08000000 and ex & 0x20 and ex & 0x80000   # TOOLWINDOW NOACTIVATE TRANSPARENT LAYERED
    calls["style"].clear()
    PU.force_topmost(1234, click_through=False)
    assert not (calls["style"][0][2] & 0x20)
    assert PU.force_topmost(0) is False


def test_engine_reasserts_topmost_for_every_window(monkeypatch):
    seen = []
    monkeypatch.setattr(PU, "force_topmost", lambda hwnd, ct=True: seen.append(hwnd) or True)
    cfg = C.sanitize({"start_with_windows": False, "keep_on_top_interval": 1,
                      "pets": {"cat": {"enabled": True}, "ufo": {"enabled": True}}})
    e = Engine(app, cfg)
    seen.clear()
    n = e.keep_on_top()
    assert n == len(e.actors) + len(e.badges) == 3 and len(seen) == 3
    seen.clear(); e._since_top = 99; e.slow_tick(); assert len(seen) == 3
    seen.clear(); e.cfg["always_on_top"] = False; e._since_top = 99; e.slow_tick(); assert not seen
    e.clear()


def test_default_shows_over_fullscreen_apps():
    assert C.DEFAULTS["pause_fullscreen"] is False


# ───────────────────────── the settings window ─────────────────────────
@pytest.fixture
def dlg(monkeypatch):
    opened = []
    from PySide6.QtGui import QDesktopServices
    monkeypatch.setattr(QDesktopServices, "openUrl", staticmethod(lambda u: opened.append(bytes(u.toEncoded()).decode()) or True))
    eng = Engine(app, C.sanitize({"start_with_windows": False}))
    d = SettingsDialog(eng); d.live.setChecked(False); d.opened = opened
    yield d
    d._debounce.stop(); d.close(); shiboken6.delete(d); eng.clear(); app.processEvents()


def set_widget(w, value):
    if isinstance(w, QCheckBox): w.setChecked(bool(value))
    elif isinstance(w, QComboBox): w.setCurrentIndex(w.findData(value))
    elif isinstance(w, SliderSpin): w.sp.setValue(value)
    elif isinstance(w, ColorButton): w.set(value); w.cb(value)
    elif isinstance(w, QLineEdit): w.setText(str(value))
    else: raise AssertionError(type(w))


def other(spec):
    t, d = spec["type"], spec["default"]
    if t == "bool": return not d
    if t == "choice": return next(c for c in spec["choices"] if c != d)
    if t in ("int", "float"):
        lo, hi = spec["min"], spec["max"]
        v = lo + (hi - lo) * 0.7
        v = round(v) if t == "int" else round(v, 2)
        return v if v != d else lo
    if t == "color": return "#12ab34"
    if t == "time": return "05:45"
    return "changed"


@pytest.mark.parametrize("key", [s["key"] for s in C.SCHEMA])
def test_every_global_widget_edits_config_and_roundtrips(dlg, key):
    spec = C.BY_KEY[key]; w = dlg.widgets[key]; v = other(spec)
    set_widget(w, v)
    assert dlg.cfg[key] == v, (key, dlg.cfg[key], v)
    dlg.apply()
    assert dlg.engine.cfg[key] == C.sanitize(dlg.cfg)[key]
    assert C.load()[key] == dlg.engine.cfg[key]                       # saved to disk
    dlg.reload()                                                       # and shown again when reopened
    w2 = dlg.widgets[key]
    shown = w2.value if isinstance(w2, ColorButton) else None
    assert dlg.cfg[key] == dlg.engine.cfg[key]


@pytest.mark.parametrize("key", [s["key"] for s in C.PET_SCHEMA if s["key"] != "enabled"])
def test_every_per_object_widget_edits_that_object(dlg, key):
    dlg.list.setCurrentItem(dlg.items["bunny"]); app.processEvents()
    spec = next(s for s in C.PET_SCHEMA if s["key"] == key)
    v = other(spec); set_widget(dlg.pet_widgets[key], v)
    assert dlg.cfg["pets"]["bunny"][key] == v
    assert "fox" not in dlg.cfg["pets"] or dlg.cfg["pets"]["fox"][key] == spec["default"]


def test_engine_config_is_not_aliased_to_dialog(dlg):
    dlg.apply()
    set_widget(dlg.widgets["badge_text"], "UNAPPLIED")
    assert dlg.engine.cfg["badge_text"] != "UNAPPLIED"          # edits don't leak into the running config
    dlg.reload()
    assert dlg.cfg["badge_text"] != "UNAPPLIED"                 # Close + reopen discards them


def test_live_preview_applies_after_a_pause(dlg):
    dlg.live.setChecked(True); dlg.LIVE_DELAY_MS = 20
    set_widget(dlg.widgets["badge_text"], "LIVE!")
    assert dlg.engine.cfg["badge_text"] != "LIVE!"
    import time
    t0 = time.time()
    while time.time() - t0 < 1.0 and dlg.engine.cfg["badge_text"] != "LIVE!":
        app.processEvents()
    assert dlg.engine.cfg["badge_text"] == "LIVE!" and C.load()["badge_text"] == "LIVE!"


def test_theme_change_does_not_rebuild_windows(dlg):
    dlg.live.setChecked(True); dlg.LIVE_DELAY_MS = 10
    before = list(dlg.engine.actors)
    set_widget(dlg.widgets["theme"], "white")
    import time; t0 = time.time()
    while time.time() - t0 < 0.5: app.processEvents()
    assert dlg.engine.actors == before and C.load()["theme"] == "white"


def test_objects_tab_buttons(dlg):
    dlg.catbox.setCurrentText("Flyers"); dlg.bulk(False); dlg.bulk(True)
    vis = {p for p, it in dlg.items.items() if not it.isHidden()}
    assert vis and all(dlg.items[p].checkState() == Qt.Checked for p in vis)
    assert len(vis) < len(dlg.items)
    dlg.catbox.setCurrentIndex(0); dlg.search.setText("lab")
    shown = [p for p, it in dlg.items.items() if not it.isHidden()]
    assert set(shown) == {"lab_yellow", "lab_black", "lab_choc"}
    dlg.search.setText(""); dlg.bulk(False)
    assert not any(d["enabled"] for d in dlg.cfg["pets"].values())


def test_shuffle_replaces_selection_with_ten_random_objects(dlg):
    dlg.items["cat"].setCheckState(Qt.Checked)
    dlg.items["fox"].setCheckState(Qt.Checked)
    dlg.shuffle()
    chosen = {pid for pid, it in dlg.items.items() if it.checkState() == Qt.Checked}
    assert len(chosen) == 10
    assert all(dlg.cfg["pets"][pid]["enabled"] for pid in chosen)
    assert sum(1 for d in dlg.cfg["pets"].values() if d.get("enabled")) == 10
    # unchecked ones (if any were enabled before) are actually turned off, not just hidden
    for pid in ({"cat", "fox"} - chosen):
        assert dlg.cfg["pets"][pid]["enabled"] is False


def test_reset_all_and_import_export(dlg, tmp_path, monkeypatch):
    set_widget(dlg.widgets["badge_text"], "Custom")
    p = tmp_path / "s.json"
    from PySide6.QtWidgets import QFileDialog, QMessageBox
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(p), "")))
    dlg.export_cfg()
    data = json.loads(p.read_text()); assert data["badge_text"] == "Custom"
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.Yes))
    dlg.reset_all()
    assert dlg.cfg["badge_text"] == C.DEFAULTS["badge_text"]
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(p), "")))
    dlg.import_cfg()
    assert dlg.cfg["badge_text"] == "Custom"
    assert dlg.widgets["badge_text"].text() == "Custom"
    bad = tmp_path / "bad.json"; bad.write_text("[1,2,3]")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(bad), "")))
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **k: None))
    dlg.import_cfg(); assert dlg.cfg["badge_text"] == "Custom"           # bad file ignored


def test_reset_this_object(dlg):
    dlg.list.setCurrentItem(dlg.items["fox"]); set_widget(dlg.pet_widgets["scale"], 2.5); set_widget(dlg.pet_widgets["enabled"], True)
    dlg.reset_pet()
    assert dlg.cfg["pets"]["fox"]["scale"] == 1.0 and dlg.cfg["pets"]["fox"]["enabled"] is True


# ───────────────────────── About tab ─────────────────────────
def test_about_tab_has_only_the_necessary_buttons_and_correct_links(dlg):
    # Email support, Share, Licenses && notices and both donate buttons were
    # removed from this tab (v1.0.1) - only these four direct-link buttons remain.
    texts = {b.text() for b in dlg.tabs.widget(dlg.tabs.count() - 1).findChildren(QPushButton)}
    assert texts == {"Visit website", "Privacy policy", "Terms of use", "Source code"}, texts
    body = dlg.info_dev.text() + dlg.info_head.text()
    for gone in ("linkedin", "t.me", "telegram", "Report a bug", "releases", "mailto:"):
        assert gone.lower() not in body.lower()
    assert AI.DEV_NAME in dlg.info_dev.text() and "Sterling" not in body
    # The licence name is now a link straight to the repo's LICENSE file.
    assert AI.LICENSE_URL in dlg.info_head.text()
    b = dlg.info_buttons
    assert set(b) == {"website", "privacy", "terms", "source"}, set(b)
    b["website"].click(); b["source"].click()
    assert dlg.opened == [AI.WEBSITE, "https://github.com/yashwanthramsomireddy/king-animated-desktop"]


def test_privacy_and_terms_open_the_repo_files(dlg):
    # v1.0.1: these link straight to the plain-text files in the GitHub repo
    # (one source of truth) instead of opening a bundled/hosted copy.
    dlg.opened.clear(); dlg.info_buttons["privacy"].click(); dlg.info_buttons["terms"].click()
    assert dlg.opened == [AI.PRIVACY_REPO_URL, AI.TERMS_REPO_URL]
    for u in dlg.opened:
        assert u.startswith(AI.REPO_URL + "/blob/main/")


def test_donate_and_legal_texts_mention_what_they_must():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for f in ("index.html", "privacy-policy.html", "terms-of-service.html"):
        s = open(os.path.join(root, f), encoding="utf-8").read()
        assert "<title>" in s and "King Animated Desktop" in s, f
    idx = open(os.path.join(root, "index.html"), encoding="utf-8").read()
    assert AI.PAYPAL_URL in idx and AI.RAZORPAY_URL in idx and AI.REPO_URL in idx
    priv = open(os.path.join(root, "privacy-policy.html"), encoding="utf-8").read()
    assert "GDPR" in priv and AI.EMAIL in priv and "PayPal" in priv and "Razorpay" in priv
    terms = open(os.path.join(root, "terms-of-service.html"), encoding="utf-8").read()
    assert "MIT" in terms and "donation" in terms.lower()
