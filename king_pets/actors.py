"""One transparent, click-through window per object (pet / badge)."""
import zlib
import math, random
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QFontMetrics
from PySide6.QtWidgets import QWidget

from .render import Ctx, draw_shapes, draw_legs, draw_shadow, _line
from .config import pet_cfg
from .sprites import SEQUENCES
from . import sound as SND


class OverlayWindow(QWidget):
    def __init__(self, cfg):
        super().__init__()
        flags = Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
        if cfg["always_on_top"]:
            flags |= Qt.WindowStaysOnTopHint
        if cfg["click_through"]:
            flags |= Qt.WindowTransparentForInput
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        if cfg["click_through"]:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)


def zone_lane(zone):
    return {"top": 0.0, "middle": 0.5, "bottom": 1.0}.get(zone.split("-")[0] if "-" in zone else zone, None)


class PetActor(OverlayWindow):
    PAD = 22          # extra logical room for rotating "fall" sprites

    def __init__(self, spec, cfg, screen, index=0):
        super().__init__(cfg)
        self.spec, self.cfg, self.index = spec, cfg, index
        pc = pet_cfg(cfg, spec.id)
        self.pc = pc
        self.s = pc["scale"] * cfg["global_scale"]
        self.spd = pc["speed"] * cfg["global_speed"]
        self.kind = spec.kind
        self.geo = screen.geometry()
        self.avail = screen.availableGeometry()
        self.rng = random.Random(zlib.crc32(f"{spec.id}:{index}".encode()))
        self.t = self.rng.random() * 10
        self.gait = 0.0
        self.rot = 0.0
        self.dir = 1 if (pc["flip"] != cfg["mirror_all"]) else -1   # default: start right, walk left
        self.rest_until = 0.0
        self.now = 0.0
        self.moving = True
        self.rope = cfg["swing_rope"]

        # logical (unscaled) size
        if self.kind == "swing":
            amp = cfg["swing_amplitude"]
            self.LW = int(2 * (self.rope * math.sin(min(amp, 1.2)) + 70))
            self.LH = int(self.rope + 120)
            self.off = (0, 0)
        elif self.kind == "fall":
            self.LW = spec.w + 2 * self.PAD
            self.LH = spec.h + 2 * self.PAD
            self.off = (self.PAD, self.PAD)
        else:
            self.LW, self.LH = spec.w, spec.h
            self.off = (0, 0)
        self.resize(int(self.LW * self.s) + 1, int(self.LH * self.s) + 1)
        self.setWindowOpacity(pc["opacity"] * cfg["global_opacity"])
        self._place_initial()

        # Alphabet/Numbers sequence tiles (see sprites.SEQUENCES): which
        # character is currently showing, and the Play/Pause + speed
        # controls from the object's settings panel (pc["seq_playing"] /
        # pc["seq_interval"]). None of this applies to any other object.
        self.seq_chars = SEQUENCES.get(spec.id)
        self.seq_index = 0
        self.seq_accum = 0.0
        self.cur_glyph = self.seq_chars[0] if self.seq_chars else ""
        if self.seq_chars and pc["seq_playing"]:
            SND.speak(self.cur_glyph)

    # ── geometry helpers ──
    @property
    def Wp(self): return self.width()
    @property
    def Hp(self): return self.height()

    def _lane_y(self):
        c, z = self.cfg, self.pc["zone"]
        lane = zone_lane(z)
        if lane is None or z == "auto":
            lane = 1.0 if self.kind in ("walk", "hop", "bounce") else None
        top = self.geo.top() + c["top_offset"]
        bot = self.avail.bottom() - self.Hp + 1 - c["bottom_offset"]
        if self.kind in ("walk", "hop", "bounce"):
            return top + (bot - top) * (lane if lane is not None else 1.0)
        if self.kind == "fly":
            if z == "auto":
                frac = (0.10 + (self.index * 0.137 + (sum(map(ord, self.spec.id)) % 7) * 0.05) % 0.5) \
                    if c["spread_lanes"] else 0.15
            else:
                frac = {0.0: 0.12, 0.5: 0.45, 1.0: 0.8}[lane]
            return top + frac * (bot - top)
        return top

    def _swing_x(self):
        z = self.pc["zone"]
        if "left" in z: return self.geo.left() + 8
        if "right" in z: return self.geo.right() - self.Wp - 8
        return self.geo.left() + (self.geo.width() - self.Wp) // 2

    def _corner(self):
        z = self.pc["zone"]
        corner = z if "-" in z and z.split("-")[0] in ("top", "bottom") else None
        if corner is None:
            corner = ["bottom-left", "top-left", "bottom-right"][sum(map(ord, self.spec.id)) % 3]
        m = 14
        x = self.geo.left() + m if "left" in corner else self.geo.right() - self.Wp - m
        y = self.geo.top() + self.cfg["top_offset"] + m if "top" in corner else self.avail.bottom() - self.Hp - m
        return x, y

    def _place_initial(self):
        g, k = self.geo, self.kind
        self.y0 = self._lane_y()
        if k == "swing":
            self.fx = self._swing_x(); self.fy = g.top() + self.cfg["top_offset"]
        elif k == "idle":
            self.fx, self.fy = self._corner()
        elif k == "float":
            self.x0 = self.rng.uniform(g.left(), g.right() - self.Wp)
            self.fx, self.fy = self.x0, self.rng.uniform(g.top(), g.bottom())
        elif k == "fall":
            self.x0 = self.rng.uniform(g.left(), g.right() - self.Wp)
            self.fx, self.fy = self.x0, self.rng.uniform(g.top() - self.Hp, g.bottom())
        else:
            right_start = "right" in self.pc["zone"] or self.pc["zone"] == "auto"
            span = g.width() - self.Wp
            self.fx = g.left() + (span * (0.85 if right_start else 0.15)) + self.rng.uniform(-60, 60)
            self.fy = self.y0
        self.move(int(self.fx), int(self.fy))

    # ── simulation ──
    def step(self, dt):
        c, k = self.cfg, self.kind
        self.now += dt
        self.t += dt * self.spd
        g = self.geo
        if k in ("swing", "idle"):
            return
        mg = c["edge_margin"]
        if k in ("walk", "hop", "bounce", "fly"):
            if self.now >= self.rest_until:
                self.moving = True
                if c["random_pause"] and k in ("walk", "hop") and self.rng.random() < c["pause_chance"] * dt:
                    self.moving = False
                    self.rest_until = self.now + c["pause_length"] * self.rng.uniform(0.6, 1.4)
            else:
                self.moving = False
            if c["random_turn"] and self.rng.random() < c["turn_chance"] * dt:
                self.dir *= -1
            sp = {"walk": c["walk_speed"], "hop": c["walk_speed"] * 1.1, "bounce": c["walk_speed"] * 1.3,
                  "fly": c["fly_speed"]}[k] * self.spd
            if self.moving:
                self.fx += self.dir * sp * dt
                self.gait += dt * self.spd
            lo, hi = g.left() - mg, g.right() - self.Wp + mg
            if self.fx < lo: self.fx, self.dir = lo, 1
            if self.fx > hi: self.fx, self.dir = hi, -1
            y = self.y0
            if k == "hop":
                y -= abs(math.sin(self.t * 5)) * c["hop_height"] * self.s
            elif k == "bounce":
                y -= abs(math.sin(self.t * 2.2)) * c["bounce_height"] * self.s
            elif k == "fly":
                y += math.sin(self.t * 1.6 + self.index) * c["fly_wobble"] * self.s
            self.fy = y
        elif k == "float":
            self.fy -= c["float_speed"] * self.spd * dt
            self.fx = self.x0 + math.sin(self.t * 0.9) * c["fall_sway"] * self.s
            if self.fy < g.top() - self.Hp:
                self.fy = g.bottom() + 5
                self.x0 = self.rng.uniform(g.left(), g.right() - self.Wp)
        elif k == "fall":
            self.fy += c["fall_speed"] * self.spd * dt
            self.fx = self.x0 + math.sin(self.t * 1.1) * c["fall_sway"] * self.s
            self.rot = math.sin(self.t * 1.1) * 35
            if self.fy > g.bottom():
                self.fy = g.top() - self.Hp
                self.x0 = self.rng.uniform(g.left(), g.right() - self.Wp)
        self.move(int(self.fx), int(self.fy))
        if self.seq_chars:
            if self.pc["seq_playing"]:
                self.seq_accum += dt
                interval = max(0.3, self.pc["seq_interval"])
                if self.seq_accum >= interval:
                    self.seq_accum -= interval
                    self.seq_index = (self.seq_index + 1) % len(self.seq_chars)
                    self.cur_glyph = self.seq_chars[self.seq_index]
                    SND.speak(self.cur_glyph)
            else:
                self.seq_accum = 0.0

    # ── click-to-speak ──
    def mousePressEvent(self, ev):
        # Only ever reached when the global "Click-through" setting is off -
        # with it on (the default), clicks pass straight through to whatever
        # is underneath, by design, so there's nothing to hook here. Gated by
        # the single global "Sound" switch (cfg["sound_enabled"]) - there is
        # no per-object sound setting any more.
        if ev.button() == Qt.LeftButton and self.cfg["sound_enabled"]:
            SND.speak(self.cur_glyph if self.seq_chars else self.spec.name)
        super().mousePressEvent(ev)

    # ── drawing ──
    def make_ctx(self):
        c = self.cfg
        return Ctx(t=self.t, dir=self.dir,
                   sat=c["saturation"], bri=c["brightness"],
                   outline=c["outline"], shadow=c["shadow"], shadow_op=c["shadow_opacity"],
                   W=self.LW, H=self.LH, rope=self.rope,
                   ang=math.sin(self.t * c["swing_speed"]) * c["swing_amplitude"],
                   rot=self.rot, gait=self.gait, glyph=self.cur_glyph)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, self.cfg["smooth"])
        p.scale(self.s, self.s)
        paint_sprite(p, self.spec, self.make_ctx(), self.off, self.dir)


def paint_sprite(p, spec, ctx, off=(0, 0), direction=1):
    """Shared by live windows, previews and tests."""
    k = spec.kind
    if k == "swing":
        if spec.custom:
            spec.custom(p, ctx)
            return
        p.save()
        p.translate(ctx.W / 2, 0)
        p.rotate(math.degrees(ctx.ang))
        _line(p, ctx, 0, 0, 0, ctx.rope + 4, "#dddddd", 1.5)
        p.translate(-50, ctx.rope)
        draw_shapes(p, spec.shapes, ctx)
        p.restore()
        return
    p.save()
    p.translate(*off)
    if k == "fall":
        p.translate(spec.w / 2, spec.h / 2); p.rotate(ctx.rot); p.translate(-spec.w / 2, -spec.h / 2)
    if direction < 0 and k != "fall" and not spec.no_flip:
        p.translate(spec.w, 0); p.scale(-1, 1)
    if spec.ground:
        draw_shadow(p, ctx, spec.w / 2, spec.h - 4, spec.w * 0.34, 4 if spec.h < 120 else 5)
    if spec.custom:
        spec.custom(p, ctx)
    else:
        if spec.legs:
            from .render import draw_legs
            draw_legs(p, spec.legs, ctx)
        draw_shapes(p, spec.shapes, ctx)
    p.restore()


class BadgeActor(OverlayWindow):
    # Fixed look - these used to be 15 separate settings (glow, pulse, sway,
    # hanging thread, font, border width, corner radius...); now it's just a
    # plain, friendly rounded label with the 4 things worth choosing
    # (on/off, text, corner, colour) left as settings.
    _BG = "#08080c"
    _RADIUS = 10
    _BORDER = 2
    _MARGIN = 16

    def __init__(self, cfg, screen):
        super().__init__(cfg)
        self.cfg = cfg
        self.geo = screen.geometry()
        self.t = 0.0
        # Built once here and reused by _font() below - the badge's font
        # never changes after construction (a settings change rebuilds a
        # fresh BadgeActor entirely), so rebuilding a QFont on every single
        # paintEvent (up to 60x/sec) was pure waste.
        self._cached_font = QFont("Consolas"); self._cached_font.setPointSize(11); self._cached_font.setBold(True)
        f = self._font()
        fm = QFontMetrics(f)
        self.tw = fm.horizontalAdvance(cfg["badge_text"] or " ")
        self.bw = self.tw + 28
        self.bh = f.pointSize() * 2 + 12
        self.top = cfg["badge_corner"].startswith("top")
        self.pad = 14
        W = self.bw + 2 * self.pad
        H = self.bh + 2 * self.pad
        self.resize(W, H)
        m = self._MARGIN
        self.move(self.geo.right() - W - m + 1 if "right" in cfg["badge_corner"] else self.geo.left() + m,
                  self.geo.top() + m if self.top else self.geo.bottom() - H - m + 1)
        self.setWindowOpacity(cfg["global_opacity"])

    def _font(self):
        return self._cached_font

    def step(self, dt):
        self.t += dt

    def paintEvent(self, _):
        c = self.cfg
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, c["smooth"])
        neon = QColor(c["badge_color"])
        rect = QRectF(self.pad, self.pad, self.bw, self.bh)
        bg = QColor(self._BG); bg.setAlphaF(0.92)
        p.setPen(QPen(neon, self._BORDER)); p.setBrush(bg)
        p.drawRoundedRect(rect, self._RADIUS, self._RADIUS)
        p.setFont(self._font()); p.setPen(neon)
        p.drawText(rect, Qt.AlignCenter, c["badge_text"])
