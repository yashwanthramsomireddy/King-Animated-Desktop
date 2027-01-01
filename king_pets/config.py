"""Settings schema + persistence. Every customisation is declared once in SCHEMA;
the settings window is generated from it, so adding a setting = adding one line."""
import json, os, sys, copy

APP_NAME = "King Animated Desktop"
VERSION = "2.0"


def S(key, label, typ, default, group, lo=None, hi=None, choices=None, tip=""):
    return dict(key=key, label=label, type=typ, default=default, group=group,
                min=lo, max=hi, choices=choices, tip=tip)


CORNERS = ["top-right", "top-left", "bottom-right", "bottom-left"]

SCHEMA = [
    # ── General ──────────────────────────────────────────────
    S("enabled", "Pets enabled", "bool", True, "General"),
    S("theme", "Settings window theme", "choice", "pitch-black", "General",
      choices=["pitch-black", "white", "futuristic", "system"]),
    S("ui_accent", "Settings window accent colour", "color", "#00ffd0", "General"),
    S("start_with_windows", "Start with Windows", "bool", True, "General"),
    S("fps", "Frame rate", "choice", 60, "General", choices=[30, 45, 60]),
    S("monitor", "Monitor (all = spread pets across screens)", "choice", "primary", "General",
      choices=["primary", "all", "1", "2", "3"]),
    S("always_on_top", "Always on top", "bool", True, "General"),
    S("click_through", "Click-through (never blocks your mouse; turn off so clicking an object speaks its name)", "bool", True, "General"),
    S("sound_enabled", "Sound (click an object to hear its name)", "bool", True, "General"),
    S("pause_fullscreen", "Hide while a full-screen app/game is active (off = show over everything)", "bool", False, "General"),
    S("global_scale", "Global size multiplier", "float", 1.0, "General", 0.3, 3.0),
    S("global_speed", "Global speed multiplier", "float", 1.0, "General", 0.1, 4.0),
    S("global_opacity", "Global opacity", "float", 1.0, "General", 0.1, 1.0),
    S("max_active", "Max pets on screen at once", "int", 20, "General", 1, 80),
    # ── Appearance ───────────────────────────────────────────
    S("saturation", "Saturation", "float", 1.0, "Appearance", 0.0, 2.0),
    S("brightness", "Brightness", "float", 1.0, "Appearance", 0.4, 1.6),
    S("outline", "Outline style", "choice", "auto", "Appearance",
      choices=["auto", "none", "black", "white"]),
    S("shadow", "Ground shadow", "bool", True, "Appearance"),
    # ── Behaviour ────────────────────────────────────────────
    S("random_turn", "Pets turn around randomly", "bool", True, "Behaviour"),
    S("random_pause", "Pets stop and rest randomly", "bool", True, "Behaviour"),
    S("bounce_height", "Bounce height (px)", "int", 140, "Behaviour", 20, 500),
    S("swing_speed", "Swing speed", "float", 0.9, "Behaviour", 0.2, 3.0),
    S("spread_lanes", "Spread flyers over different heights", "bool", True, "Behaviour"),
    # ── Badge ────────────────────────────────────────────────
    # Trimmed to the essentials - on/off, what it says, which corner, what
    # colour - everything else (glow, pulse, sway, thread, font, sizing) is
    # now a fixed, simple look baked into BadgeActor instead of a setting.
    S("badge_enabled", "Show neon badge", "bool", True, "Badge"),
    S("badge_text", "Badge text", "text", "TeamExyKings", "Badge"),
    S("badge_corner", "Badge corner", "choice", "top-right", "Badge", choices=CORNERS),
    S("badge_color", "Neon colour", "color", "#00ffd0", "Badge"),
]

ZONES = ["auto", "top", "middle", "bottom", "top-left", "top-right",
         "bottom-left", "bottom-right"]
PET_SCHEMA = [
    S("enabled", "Show this object", "bool", False, "Pet"),
    S("scale", "Size", "float", 1.0, "Pet", 0.3, 3.0),
    S("speed", "Speed", "float", 1.0, "Pet", 0.1, 4.0),
    S("opacity", "Opacity", "float", 1.0, "Pet", 0.1, 1.0),
    S("flip", "Face the other way", "bool", False, "Pet"),
    S("zone", "Where (lane / corner)", "choice", "auto", "Pet", choices=ZONES),
    # Only shown/used for the Alphabet and Numbers objects (see sprites.SEQUENCES) -
    # a dedicated Play/Pause control + speed slider in ui.py's object panel, rather
    # than the generic per-field widgets every other Pet setting gets, so these two
    # are filtered out of that generic form by group name (see ui.py _objects_tab).
    S("seq_playing", "Playing", "bool", False, "Sequence"),
    S("seq_interval", "Seconds per letter/number", "float", 3.0, "Sequence", 1.0, 8.0),
]

# Fine-tuning knobs that used to clutter the Settings window with little
# practical value for the app's actual audience (teachers, parents, casual
# devs) - sensible fixed values baked in below instead of exposed widgets.
# Still real cfg keys (same S() shape, same coerce/range rules), and still
# overridable by hand-editing config.json, so a dev who really wants to
# tweak e.g. fly_wobble still can - they're just no longer in the UI, and
# no longer counted in the public "N customisations" total.
HIDDEN_SCHEMA = [
    S("keep_on_top_interval", "Re-assert on-top every (seconds)", "int", 1, "General", 1, 30),
    S("shadow_opacity", "Shadow opacity", "float", 0.25, "Appearance", 0.0, 1.0),
    S("mirror_all", "Mirror all pets", "bool", False, "Appearance"),
    S("smooth", "Anti-aliasing (smooth edges)", "bool", True, "Appearance"),
    S("turn_chance", "Turn chance per second", "float", 0.05, "Behaviour", 0.0, 1.0),
    S("pause_chance", "Rest chance per second", "float", 0.06, "Behaviour", 0.0, 1.0),
    S("pause_length", "Rest length (seconds)", "float", 2.0, "Behaviour", 0.5, 10.0),
    S("edge_margin", "Walk past screen edge by (px)", "int", 0, "Behaviour", -200, 300),
    S("bottom_offset", "Lift ground pets above the bottom (px)", "int", 0, "Behaviour", 0, 500),
    S("top_offset", "Push top items down (px)", "int", 0, "Behaviour", 0, 500),
    S("walk_speed", "Walking speed (px/s)", "int", 70, "Behaviour", 10, 500),
    S("fly_speed", "Flying speed (px/s)", "int", 110, "Behaviour", 20, 700),
    S("float_speed", "Floating speed (px/s)", "int", 40, "Behaviour", 10, 300),
    S("fall_speed", "Falling speed (px/s)", "int", 70, "Behaviour", 20, 500),
    S("hop_height", "Hop height (px)", "int", 14, "Behaviour", 0, 100),
    S("swing_amplitude", "Swing width (radians)", "float", 0.65, "Behaviour", 0.1, 1.2),
    S("swing_rope", "Swing rope length (px)", "int", 200, "Behaviour", 80, 600),
    S("fly_wobble", "Flying wobble (px)", "int", 18, "Behaviour", 0, 120),
    S("fall_sway", "Floating/falling sway (px)", "int", 24, "Behaviour", 0, 150),
]

DEFAULT_ENABLED = ["spiderman", "lab_yellow"]
DEFAULTS = {s["key"]: s["default"] for s in SCHEMA + HIDDEN_SCHEMA}
PET_DEFAULTS = {s["key"]: s["default"] for s in PET_SCHEMA}
BY_KEY = {s["key"]: s for s in SCHEMA + HIDDEN_SCHEMA}


def config_path():
    env = os.environ.get("KINGDESKTOP_CONFIG")
    if env:
        return env
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
        return os.path.join(base, "KingAnimatedDesktop", "config.json")
    return os.path.join(os.path.expanduser("~"), ".config", "king-animated-desktop", "config.json")


def _coerce(spec, v):
    t = spec["type"]
    try:
        if t == "bool":
            return bool(v)
        if t == "int":
            v = int(round(float(v)))
        elif t == "float":
            v = float(v)
        elif t == "choice":
            ch = spec["choices"]
            for c in ch:                       # accept "60" for 60 etc.
                if str(c) == str(v):
                    return c
            return spec["default"]
        else:
            return str(v)
        if spec["min"] is not None: v = max(spec["min"], v)
        if spec["max"] is not None: v = min(spec["max"], v)
        return v
    except Exception:
        return spec["default"]


def sanitize(raw):
    cfg = copy.deepcopy(DEFAULTS)
    raw = raw if isinstance(raw, dict) else {}
    for s in SCHEMA + HIDDEN_SCHEMA:
        if s["key"] in raw:
            cfg[s["key"]] = _coerce(s, raw[s["key"]])
    pets = {}
    rp = raw.get("pets") if isinstance(raw.get("pets"), dict) else None
    if rp is None:                                     # first run
        rp = {pid: {"enabled": True} for pid in DEFAULT_ENABLED}
    for pid, d in rp.items():
        if not isinstance(d, dict):
            continue
        pets[pid] = {s["key"]: _coerce(s, d.get(s["key"], s["default"])) for s in PET_SCHEMA}
    cfg["pets"] = pets
    return cfg


def pet_cfg(cfg, pid):
    return cfg["pets"].get(pid) or dict(PET_DEFAULTS)


def load(path=None):
    path = path or config_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            return sanitize(json.load(f))
    except Exception:
        return sanitize({})


def save(cfg, path=None):
    path = path or config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def customisation_count(n_objects):
    return n_objects + len(SCHEMA) + len(PET_SCHEMA) * n_objects
