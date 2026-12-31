"""The object library. To add your own: write a builder returning shapes (see render.py)
and call reg(...) at the bottom of this file. See CONTRIBUTING.md."""
import math
from dataclasses import dataclass, field
from typing import Callable, List, Optional

# kinds: walk | hop | bounce | fly | float | fall | swing | idle
CATEGORIES = ["Animals", "Birds & Sea", "Characters", "Swingers", "Flyers",
              "Floaters", "Fallers", "Ballers", "Corner Decor",
              "Fruits & Vegetables", "Colors", "Car Parts", "Bikes", "Human Parts",
              "Letters & Numbers"]

# The two "Letters & Numbers" gallery objects are single dynamic tiles (see
# custom.make_sequence_tile) rather than one static object per character -
# this is what the object's id maps to for the Play/Pause cycling in
# actors.PetActor and the narration in sound.py. Order matters: index 0 is
# shown before the first "Play" press and is what ui.preview_pixmap renders.
SEQUENCES = {
    "alphabet": list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    "numbers": list("0123456789"),
}


@dataclass
class Spec:
    id: str
    name: str
    kind: str
    cat: str
    shapes: list = field(default_factory=list)
    legs: Optional[tuple] = None
    custom: Optional[Callable] = None      # custom painter(p, ctx) for hand-coded characters
    w: int = 100
    h: int = 100
    ground: bool = False                   # draw a ground shadow
    no_flip: bool = False                  # never horizontally mirror (for text/characters)


REGISTRY: "dict[str, Spec]" = {}


def reg(id, name, kind, cat, shapes=None, legs=None, custom=None, w=100, h=100, no_flip=False):
    REGISTRY[id] = Spec(id, name, kind, cat, shapes or [], legs, custom, w, h,
                        ground=kind in ("walk", "hop", "bounce"), no_flip=no_flip)


def eyes(x1, x2, y, r=4, pupil="#111111", white="#ffffff"):
    out = []
    for x in (x1, x2):
        out += [("e", x, y, r, r, white), ("e", x + 1, y, r * 0.55, r * 0.55, pupil)]
    return out


def paint_drop(color, hi="#ffffff"):
    """A simple paint-drop icon - reused for every Colors entry."""
    return [("p", [(50, 8), (76, 48), (74, 70), (56, 90), (44, 90), (26, 70), (24, 48)], color),
            ("e", 38, 46, 8, 6, (hi, 0.45))]


def bike(body, wheel="#222222", wheels=2, seat="#2a2a2a"):
    """A simple 2-wheel (or 1/3-wheel) bike silhouette - reused for every Bikes entry.
    Wheels spin continuously (not tied to walking speed, just a steady "anim: spin")."""
    centers = {1: [(26, 74)], 3: [(22, 74), (50, 80), (78, 74)]}.get(wheels, [(22, 74), (78, 74)])
    s = []
    for wx, wy in centers:
        s.append(("e", wx, wy, 16, 16, wheel))
        s.append(("anim", "spin", (wx, wy), 0, 6, [
            ("l", wx, wy, wx, wy - 13, "#cccccc", 1.6),
            ("l", wx, wy, wx + 11, wy + 7, "#cccccc", 1.6),
            ("l", wx, wy, wx - 11, wy + 7, "#cccccc", 1.6)]))
        s.append(("e", wx, wy, 5, 5, "#999999"))
    s += [("l", 22, 74, 46, 36, body, 5), ("l", 46, 36, 78, 74, body, 5), ("l", 46, 36, 50, 74, body, 5),
          ("l", 46, 36, 40, 18, body, 4), ("l", 32, 16, 48, 16, body, 4),
          ("r", 40, 70, 16, 6, seat, 3)]
    return s


# ───────────────────────── quadrupeds ─────────────────────────
def quad(body, belly, ear="point", tail="up", snout=None, nose="#222222",
         back=(), front=(), legc=None):
    s = list(back)
    tl = {"up": [("l", 18, 62, 8, 38, body, 6)],
          "curl": [("l", 18, 62, 8, 46, body, 6), ("l", 8, 46, 16, 38, body, 6)],
          "fluffy": [("e", 12, 56, 9, 12, belly if body != belly else "#ffffff")],
          "short": [("e", 16, 62, 5, 5, belly)],
          "none": []}[tail]
    s.append(("anim", "rot", (18, 62), 14, 5, tl))
    s += [("e", 45, 64, 30, 20, body), ("e", 45, 73, 22, 9, belly)]
    s.append(("e", 76, 46, 17, 15, body))
    if ear == "point":
        s += [("p", [(66, 36), (68, 14), (80, 32)], body), ("p", [(74, 33), (84, 14), (90, 36)], body),
              ("p", [(69, 33), (70, 21), (76, 31)], "#f4b6c0")]
    elif ear == "round":
        s += [("e", 66, 33, 6, 6, body), ("e", 85, 33, 6, 6, body)]
    elif ear == "long":
        s += [("e", 69, 18, 5, 17, body), ("e", 80, 18, 5, 17, body), ("e", 69, 19, 2.5, 12, "#f4b6c0")]
    elif ear == "floppy":
        s += [("e", 68, 44, 7, 14, belly if body == "#ffffff" else legc or body)]
    s.append(("e", 89, 52, 9, 7, snout or belly))
    s.append(("e", 96, 49, 2.8, 2.2, nose))
    s += [("e", 80, 42, 3, 3.4, "#111111"), ("e", 81, 41, 1, 1, "#ffffff")]
    s += [("a", 90, 54, 4, 3, 200, 140, "#222222", 1.2)]
    s += list(front)
    legs = (legc or body, [(26, 74), (38, 76), (54, 76), (64, 74)], 18, 8)
    return s, legs


def add_quad(id, name, *a, **k):
    s, legs = quad(*a, **k)
    reg(id, name, "walk", "Animals", s, legs)


add_quad("cat", "Orange Cat", "#f0a040", "#fff0d8", "point", "up", legc="#e08a28",
         front=[("l", 92, 50, 104, 46, "#555555", 1), ("l", 92, 53, 104, 55, "#555555", 1)])
add_quad("cat_black", "Black Cat", "#2a2a33", "#44444f", "point", "up", nose="#ff88aa", legc="#2a2a33",
         front=[("e", 80, 42, 3.2, 3.6, "#ffe14a"), ("e", 80.6, 42, 1.1, 3, "#111111")])
add_quad("fox", "Fox", "#e8742a", "#fff4e8", "point", "fluffy", legc="#3a2a22")
add_quad("bunny", "Bunny", "#f4f4f4", "#ffffff", "long", "short", snout="#ffffff", nose="#ff9aa8", legc="#e6e6e6")
add_quad("bear", "Brown Bear", "#8a5a34", "#c9a07a", "round", "short", legc="#6e4527")
add_quad("pig", "Piggy", "#f6a8bc", "#ff90ac", "round", "curl", snout="#ff90ac", nose="#b04464", legc="#e88aa4")
add_quad("husky", "Husky", "#8c98a8", "#f4f6fa", "point", "curl", legc="#6f7b8b",
         front=[("p", [(70, 36), (76, 44), (70, 48)], "#f4f6fa")])
add_quad("panda", "Panda", "#ffffff", "#ffffff", "round", "short", legc="#222222",
         back=[], front=[("e", 66, 33, 6, 6, "#222222"), ("e", 85, 33, 6, 6, "#222222"),
                         ("e", 80, 42, 5, 6, "#222222"), ("e", 81, 41, 1.6, 1.6, "#ffffff")])
add_quad("cow", "Cow", "#ffffff", "#f6c8c8", "floppy", "short", snout="#f6c8c8", legc="#2a2a2a",
         front=[("e", 40, 62, 9, 7, "#2a2a2a"), ("e", 52, 70, 6, 5, "#2a2a2a"), ("e", 78, 36, 5, 4, "#2a2a2a"),
                ("l", 70, 30, 66, 22, "#d8c8a8", 3), ("l", 84, 30, 88, 22, "#d8c8a8", 3)])
add_quad("sheep", "Sheep", "#f2f2f2", "#e6e6e6", "floppy", "short", snout="#3a3a3a", nose="#111111", legc="#3a3a3a",
         back=[("e", 36, 58, 16, 14, "#f6f6f6"), ("e", 52, 56, 16, 14, "#f6f6f6")],
         front=[("e", 62, 38, 10, 7, "#f6f6f6")])

add_quad("wolf", "Wolf", "#7a828c", "#e6e6e6", "point", "up", legc="#5a626c")
add_quad("tiger", "Tiger", "#e8832a", "#fff2d8", "round", "up", legc="#b5631c",
         front=[("l", 26, 50, 22, 78, "#1a1a1a", 4), ("l", 38, 48, 36, 80, "#1a1a1a", 4),
                ("l", 52, 48, 52, 80, "#1a1a1a", 4), ("l", 66, 50, 68, 78, "#1a1a1a", 4)])
add_quad("lion", "Lion", "#d8a648", "#f4dca0", "round", "short", legc="#b5832e",
         back=[("e", 95, 46, 13, 14, "#a0681c"), ("e", 85, 29, 13, 14, "#a0681c"),
               ("e", 66, 29, 13, 14, "#a0681c"), ("e", 57, 46, 13, 14, "#a0681c"),
               ("e", 66, 63, 13, 14, "#a0681c"), ("e", 85, 63, 13, 14, "#a0681c")])
add_quad("leopard", "Leopard", "#e8b86a", "#fff4e0", "round", "up", legc="#c99a4a",
         back=[("e", 30, 50, 4, 4, "#3a2a18"), ("e", 42, 56, 4, 4, "#3a2a18")],
         front=[("e", 58, 46, 4, 4, "#3a2a18"), ("e", 68, 56, 4, 4, "#3a2a18")])
add_quad("hyena", "Hyena", "#c8a878", "#f0e0c0", "point", "up", legc="#8a6a44",
         back=[("e", 32, 52, 3.5, 3.5, "#3a2a18"), ("e", 46, 58, 3.5, 3.5, "#3a2a18")],
         front=[("e", 60, 48, 3.5, 3.5, "#3a2a18")])
add_quad("lynx", "Lynx", "#c0b090", "#f0e8d8", "point", "short", legc="#8c7a5c")
add_quad("deer", "Deer", "#a0703c", "#f0dcc0", "long", "short", snout="#f0dcc0", legc="#7a5228",
         front=[("l", 69, 18, 62, 6, "#7a5228", 2), ("l", 80, 18, 87, 6, "#7a5228", 2)])
add_quad("goat", "Goat", "#e8e0d0", "#ffffff", "floppy", "short", legc="#c8c0ac",
         front=[("l", 70, 24, 64, 14, "#e0d8b8", 3), ("l", 82, 24, 88, 14, "#e0d8b8", 3)])
add_quad("donkey", "Donkey", "#a89888", "#f0e8dc", "long", "short", legc="#7c6e60")
add_quad("horse", "Horse", "#6e4527", "#d8c0a0", "point", "up", legc="#4c2f1a",
         back=[("e", 66, 24, 10, 14, "#3a2314")])
add_quad("raccoon", "Raccoon", "#707070", "#e8e8e8", "round", "fluffy", legc="#4a4a4a",
         front=[("e", 74, 38, 6, 5, "#1a1a1a"), ("e", 86, 45, 6, 5, "#1a1a1a")])
add_quad("squirrel", "Squirrel", "#a85a2c", "#f0d8b8", "round", "fluffy", legc="#7a3e1c")
add_quad("hedgehog", "Hedgehog", "#8a7256", "#e8d8c0", "none", "none", legc="#5e4c38",
         back=[("p", [(20, 46), (28, 34), (34, 50)], "#5e4c38"),
               ("p", [(30, 40), (38, 28), (44, 44)], "#5e4c38"),
               ("p", [(40, 36), (48, 24), (54, 40)], "#5e4c38")])
add_quad("otter", "Otter", "#6e5440", "#dcc8a8", "round", "short", legc="#4a3626")
add_quad("koala", "Koala", "#aab0b4", "#e8e8e8", "round", "short", legc="#808888",
         back=[("e", 66, 24, 9, 9, "#aab0b4"), ("e", 92, 32, 9, 9, "#aab0b4")])
add_quad("skunk", "Skunk", "#232323", "#2e2e2e", "round", "fluffy", legc="#141414",
         back=[("e", 20, 56, 10, 30, "#ffffff")])
add_quad("badger", "Badger", "#3a3a3a", "#e8e8e8", "round", "short", legc="#1e1e1e",
         front=[("e", 92, 48, 4, 10, "#ffffff")])
add_quad("red_panda", "Red Panda", "#9a4a24", "#f0d8b8", "round", "fluffy", legc="#6e3016",
         back=[("e", 22, 58, 10, 10, "#f0d8b8"), ("e", 36, 50, 10, 10, "#2a1a10")])
add_quad("mouse", "Mouse", "#c9c9c9", "#ffffff", "round", "short", legc="#9c9c9c")
add_quad("chipmunk", "Chipmunk", "#b5793a", "#f0d8b0", "round", "fluffy", legc="#7c4e1e",
         back=[("l", 20, 52, 48, 58, "#5a3a16", 3)])
add_quad("zebra", "Zebra", "#f5f5f5", "#ffffff", "round", "up", legc="#1a1a1a",
         front=[("l", 24, 48, 20, 80, "#1a1a1a", 3), ("l", 34, 46, 32, 82, "#1a1a1a", 3),
                ("l", 46, 46, 46, 82, "#1a1a1a", 3), ("l", 58, 46, 60, 82, "#1a1a1a", 3),
                ("l", 68, 50, 70, 78, "#1a1a1a", 3)])

# more wild animals - same quad() template, just new colours/patterns/ears
add_quad("elephant", "Elephant", "#9a9aa0", "#c8c8d0", "floppy", "short", legc="#7a7a82",
         front=[("l", 94, 54, 98, 66, "#9a9aa0", 7), ("l", 98, 66, 94, 76, "#9a9aa0", 7)])
add_quad("giraffe", "Giraffe", "#e8c468", "#f6e8c0", "round", "short", nose="#3a2a18", legc="#c8a048",
         back=[("e", 40, 58, 8, 7, "#8a5a28"), ("e", 55, 65, 7, 6, "#8a5a28"), ("e", 30, 70, 6, 5, "#8a5a28")],
         front=[("e", 70, 20, 3, 5, "#e8c468"), ("e", 84, 20, 3, 5, "#e8c468")])
add_quad("rhino", "Rhino", "#8a8f8a", "#c8ccc8", "round", "short", legc="#6a706a",
         front=[("p", [(94, 46), (102, 50), (94, 54)], "#d8d0c0")])
add_quad("hippo", "Hippo", "#9a7a82", "#dcb8be", "round", "short", nose="#5a3a3e", legc="#7a5a62")
add_quad("kangaroo", "Kangaroo", "#b5793a", "#f0d8b0", "point", "up", legc="#8a5a28")
add_quad("cheetah", "Cheetah", "#e8c878", "#fff4d8", "round", "curl", legc="#c9a858",
         back=[("e", 30, 50, 3.4, 3.4, "#2a2a2a"), ("e", 42, 56, 3.4, 3.4, "#2a2a2a"), ("e", 54, 48, 3.4, 3.4, "#2a2a2a")],
         front=[("e", 62, 56, 3.4, 3.4, "#2a2a2a"), ("e", 70, 48, 3.4, 3.4, "#2a2a2a")])
add_quad("jaguar", "Jaguar", "#d8a048", "#fff0d0", "round", "short", legc="#a8782c",
         back=[("e", 30, 50, 5, 5, ("#000000", 0)), ("a", 30, 50, 4, 4, 0, 360, "#3a2a18", 1.6),
               ("a", 44, 58, 4, 4, 0, 360, "#3a2a18", 1.6)],
         front=[("a", 60, 50, 4, 4, 0, 360, "#3a2a18", 1.6)])
add_quad("gorilla", "Gorilla", "#2e2e2e", "#4a4a4a", "round", "none", legc="#1a1a1a")
add_quad("chimpanzee", "Chimpanzee", "#6a4a32", "#c9a878", "round", "none", legc="#4a3220")
add_quad("moose", "Moose", "#5a4330", "#8a6a48", "round", "short", legc="#3a2a1a",
         front=[("l", 70, 20, 60, 6, "#3a2a1a", 3), ("l", 84, 20, 94, 6, "#3a2a1a", 3),
                ("l", 70, 16, 64, 10, "#3a2a1a", 2), ("l", 84, 16, 90, 10, "#3a2a1a", 2)])
add_quad("bison", "Bison", "#5a3e28", "#8a6a48", "round", "short", legc="#3a2818",
         front=[("l", 70, 30, 64, 20, "#2a1c10", 3), ("l", 82, 30, 88, 20, "#2a1c10", 3)])
add_quad("camel", "Camel", "#d8b878", "#f0e0c0", "round", "short", legc="#b89858",
         front=[("e", 58, 46, 12, 14, "#d8b878")])
add_quad("polar_bear", "Polar Bear", "#f4f4f4", "#ffffff", "round", "short", nose="#1a1a1a", legc="#d8d8d8")
add_quad("meerkat", "Meerkat", "#c8a868", "#f0e0c0", "round", "up", nose="#3a2a18", legc="#9a7a48")
add_quad("wild_boar", "Wild Boar", "#4a3a2a", "#6a5a48", "point", "short", legc="#2a1e14",
         front=[("p", [(88, 56), (96, 54), (90, 60)], "#f4f0e0"), ("p", [(88, 58), (94, 62), (88, 64)], "#f4f0e0")])
add_quad("antelope", "Antelope", "#c89a5c", "#f0e0c0", "round", "short", legc="#9a7238",
         front=[("l", 70, 20, 66, 2, "#3a2a18", 2), ("l", 82, 20, 86, 2, "#3a2a18", 2)])
add_quad("wombat", "Wombat", "#8a6a48", "#c9a878", "round", "short", legc="#5a4530")
add_quad("armadillo", "Armadillo", "#a89880", "#d8c8ac", "round", "short", legc="#7a6a52",
         front=[("l", 35, 50, 35, 78, "#7a6a52", 2), ("l", 45, 48, 45, 80, "#7a6a52", 2), ("l", 55, 48, 55, 80, "#7a6a52", 2)])
add_quad("sloth", "Sloth", "#9a9080", "#c8c0a8", "round", "none", legc="#6a6050")
add_quad("orangutan", "Orangutan", "#b5541c", "#e89a52", "round", "none", legc="#8a3a14")


# ───────────────────────── birds & sea ─────────────────────────
reg("penguin", "Penguin", "walk", "Birds & Sea", [
    ("e", 50, 50, 24, 38, "#23262f"), ("e", 54, 56, 16, 28, "#ffffff"),
    ("anim", "rot", (28, 40), 12, 5, [("e", 27, 52, 6, 17, "#23262f")]),
    ("e", 52, 22, 15, 14, "#23262f"), ("e", 58, 25, 10, 8, "#ffffff"),
    *eyes(50, 62, 20, 3.5), ("p", [(64, 26), (80, 30), (64, 34)], "#ff9f1c")],
    ("#ff9f1c", [(42, 86), (58, 86)], 8, 9))
reg("duck", "Duck", "walk", "Birds & Sea", [
    ("e", 42, 62, 28, 20, "#ffd23c"), ("e", 38, 62, 14, 9, "#e9b81e"),
    ("e", 70, 40, 15, 15, "#ffd23c"), ("e", 78, 38, 3.4, 3.4, "#ffffff"), ("e", 79, 38, 1.8, 1.8, "#111111"),
    ("e", 88, 46, 11, 5, "#ff8a1c"), ("p", [(14, 58), (6, 46), (20, 52)], "#ffd23c")],
    ("#ff8a1c", [(36, 78), (50, 78)], 14, 6))
reg("chick", "Chick", "walk", "Birds & Sea", [
    ("e", 50, 58, 27, 27, "#ffe14a"), ("e", 34, 60, 10, 14, "#f2c92a"),
    ("p", [(76, 54), (92, 58), (76, 62)], "#ff8a1c"),
    ("e", 66, 48, 4, 4.5, "#111111"), ("e", 67, 47, 1.3, 1.3, "#ffffff"),
    ("l", 50, 32, 46, 22, "#f2c92a", 3), ("l", 54, 32, 58, 22, "#f2c92a", 3)],
    ("#ff8a1c", [(42, 82), (58, 82)], 10, 5))
reg("frog", "Frog", "hop", "Birds & Sea", [
    ("e", 50, 66, 30, 22, "#5cc84a"), ("e", 50, 74, 20, 10, "#d8f4c0"),
    ("e", 34, 44, 11, 11, "#5cc84a"), ("e", 66, 44, 11, 11, "#5cc84a"),
    *eyes(34, 66, 44, 7), ("a", 52, 66, 16, 8, 200, 140, "#1f6b2a", 2),
    ("e", 28, 80, 9, 5, "#4aae3a"), ("e", 72, 80, 9, 5, "#4aae3a")])
reg("turtle", "Turtle", "walk", "Birds & Sea", [
    ("e", 86, 62, 10, 8, "#8ac86a"), ("e", 88, 60, 2, 2, "#111111"),
    ("e", 50, 58, 33, 26, "#4a9a4a"), ("p", [(36, 48), (50, 40), (64, 48), (60, 62), (40, 62)], "#6cc070"),
    ("l", 36, 48, 28, 58, "#357a35", 2), ("l", 64, 48, 72, 58, "#357a35", 2), ("l", 50, 40, 50, 32, "#357a35", 2),
    ("p", [(16, 66), (8, 72), (18, 72)], "#8ac86a")],
    ("#8ac86a", [(34, 76), (64, 76)], 12, 9))
reg("snail", "Snail", "walk", "Birds & Sea", [
    ("e", 52, 78, 38, 9, "#cfc4a0"), ("e", 84, 70, 9, 11, "#cfc4a0"),
    ("l", 86, 62, 90, 48, "#cfc4a0", 3), ("l", 80, 62, 78, 48, "#cfc4a0", 3),
    ("e", 90, 47, 3, 3, "#111111"), ("e", 78, 47, 3, 3, "#111111"),
    ("e", 40, 52, 26, 26, "#c0763a"), ("a", 40, 52, 16, 16, 40, 270, "#8a4c1c", 3),
    ("a", 40, 52, 8, 8, 100, 270, "#8a4c1c", 3)])
reg("crab", "Crab", "walk", "Birds & Sea", [
    ("anim", "rot", (22, 50), 16, 6, [("e", 14, 36, 10, 9, "#e8483a"), ("l", 22, 52, 14, 40, "#e8483a", 4)]),
    ("anim", "rot", (78, 50), -16, 6, [("e", 86, 36, 10, 9, "#e8483a"), ("l", 78, 52, 86, 40, "#e8483a", 4)]),
    ("e", 50, 62, 30, 18, "#e8483a"),
    ("l", 42, 50, 40, 40, "#e8483a", 3), ("l", 58, 50, 60, 40, "#e8483a", 3),
    *eyes(40, 60, 38, 4), ("a", 50, 64, 8, 5, 200, 140, "#7a1c14", 1.6)],
    ("#e8483a", [(28, 76), (40, 78), (60, 78), (72, 76)], 10, 4))

# ───────────────────────── humanoid characters ─────────────────────────
reg("robot", "Robo", "walk", "Characters", [
    ("l", 50, 12, 50, 3, "#9aa4b4", 2), ("e", 50, 3, 3.5, 3.5, "#ff4a4a"),
    ("anim", "rot", (34, 40), 20, 4, [("r", 24, 40, 8, 22, "#9aa4b4", 3)]),
    ("anim", "rot", (66, 40), -20, 4, [("r", 68, 40, 8, 22, "#9aa4b4", 3)]),
    ("r", 34, 36, 32, 32, "#c0c8d4", 6), ("r", 40, 44, 20, 10, "#5ad0f0", 3), ("e", 50, 60, 3, 3, "#ff4a4a"),
    ("r", 34, 12, 32, 22, "#d8dee8", 6), ("r", 38, 18, 24, 8, "#1c2a3a", 3),
    ("e", 45, 22, 3, 3, "#5af0ff"), ("e", 55, 22, 3, 3, "#5af0ff")],
    ("#7c8696", [(43, 68), (57, 68)], 22, 8))
reg("alien", "Alien", "walk", "Characters", [
    ("l", 40, 10, 34, -4 + 8, "#4adf8a", 2), ("e", 34, 6, 3.5, 3.5, "#ff6ad8"),
    ("l", 60, 10, 66, 4, "#4adf8a", 2), ("e", 66, 2, 3.5, 3.5, "#ff6ad8"),
    ("e", 50, 52, 12, 18, "#4adf8a"), ("e", 50, 28, 22, 20, "#4adf8a"),
    ("e", 40, 28, 7, 10, "#0a1a12"), ("e", 60, 28, 7, 10, "#0a1a12"),
    ("e", 42, 25, 2, 3, "#ffffff"), ("e", 62, 25, 2, 3, "#ffffff"),
    ("a", 50, 40, 6, 3, 200, 140, "#0a1a12", 1.4)],
    ("#3ac87a", [(45, 64), (55, 64)], 22, 6))
reg("ninja", "Ninja", "walk", "Characters", [
    ("anim", "rot", (34, 42), 20, 5, [("r", 26, 42, 8, 20, "#2a2a33", 3)]),
    ("anim", "rot", (66, 42), -20, 5, [("r", 66, 42, 8, 20, "#2a2a33", 3)]),
    ("r", 36, 36, 28, 30, "#2a2a33", 6), ("r", 36, 54, 28, 5, "#e8402a", 1),
    ("e", 50, 22, 15, 15, "#2a2a33"), ("r", 38, 17, 24, 9, "#f2d2b0", 3),
    ("e", 44, 21, 2.5, 2.5, "#111111"), ("e", 56, 21, 2.5, 2.5, "#111111"),
    ("r", 34, 11, 32, 5, "#e8402a", 1), ("p", [(66, 12), (82, 8), (76, 18)], "#e8402a")],
    ("#2a2a33", [(43, 66), (57, 66)], 22, 9))
reg("wizard", "Wizard", "walk", "Characters", [
    ("p", [(32, 36), (68, 36), (78, 90), (22, 90)], "#4a52d8"),
    ("e", 50, 28, 12, 12, "#f2d2b0"), ("p", [(50, 4), (28, 24), (72, 24)], "#4a52d8"),
    ("r", 24, 22, 52, 5, "#3a42b8", 2), ("e", 50, 13, 2.5, 2.5, "#ffe14a"),
    ("p", [(40, 32), (60, 32), (54, 54), (46, 54)], "#f4f4f4"),
    ("e", 45, 27, 2, 2, "#111111"), ("e", 55, 27, 2, 2, "#111111"),
    ("anim", "rot", (74, 44), 14, 4, [("l", 76, 40, 90, 60, "#8a5a34", 3), ("e", 76, 40, 4, 4, "#5af0ff")])],
    ("#3a42b8", [(42, 88), (58, 88)], 6, 9))
reg("astronaut", "Astronaut", "walk", "Characters", [
    ("r", 28, 40, 12, 28, "#a8b0c0", 4),
    ("r", 36, 38, 28, 30, "#f4f6fa", 7), ("r", 44, 48, 12, 8, "#ff5a3a", 2),
    ("e", 50, 24, 19, 19, "#f4f6fa"), ("e", 54, 24, 13, 11, "#1c2a5a"), ("e", 50, 20, 4, 3, "#9ac8ff"),
    ("anim", "rot", (66, 42), -18, 4, [("r", 64, 42, 9, 20, "#f4f6fa", 4)])],
    ("#dde2ee", [(43, 68), (57, 68)], 22, 10))

# ───────────────────────── swingers (hang from top) ─────────────────────────
reg("monkey", "Monkey", "swing", "Swingers", [
    ("l", 40, 40, 30, 4, "#8a5a34", 5), ("l", 60, 40, 70, 4, "#8a5a34", 5),
    ("e", 50, 56, 18, 24, "#a8703c"), ("e", 50, 62, 11, 14, "#f0d0a0"),
    ("e", 50, 28, 17, 15, "#a8703c"), ("e", 33, 28, 6, 6, "#a8703c"), ("e", 67, 28, 6, 6, "#a8703c"),
    ("e", 50, 32, 11, 9, "#f0d0a0"), *eyes(44, 56, 25, 3), ("a", 50, 35, 5, 3, 200, 140, "#6a3c1c", 1.4),
    ("l", 40, 78, 32, 98, "#a8703c", 5), ("l", 60, 78, 68, 98, "#a8703c", 5),
    ("anim", "rot", (50, 78), 20, 4, [("l", 50, 78, 70, 92, "#a8703c", 4)])])
reg("spider", "Little Spider", "swing", "Swingers", [
    *[("l", 50, 60, 50 + dx, 60 + dy, "#222222", 2.5)
      for dx, dy in ((-34, -14), (-38, 6), (-32, 26), (-22, 38), (34, -14), (38, 6), (32, 26), (22, 38))],
    ("e", 50, 42, 13, 15, "#222222"), ("e", 50, 66, 20, 22, "#2a2a33"), ("e", 50, 70, 6, 8, "#d83030"),
    ("e", 44, 40, 3.5, 3.5, "#ff4a4a"), ("e", 56, 40, 3.5, 3.5, "#ff4a4a")])
reg("bat", "Bat", "swing", "Swingers", [
    ("anim", "scalex", (50, 40), 0.25, 3, [
        ("p", [(46, 40), (6, 58), (14, 78), (28, 64), (38, 82), (46, 62)], "#4a3a66"),
        ("p", [(54, 40), (94, 58), (86, 78), (72, 64), (62, 82), (54, 62)], "#4a3a66")]),
    ("e", 50, 52, 10, 16, "#3a2c52"), ("e", 50, 34, 10, 10, "#3a2c52"),
    ("p", [(42, 28), (40, 14), (48, 24)], "#3a2c52"), ("p", [(58, 28), (60, 14), (52, 24)], "#3a2c52"),
    ("e", 46, 33, 2.4, 2.4, "#ff5a5a"), ("e", 54, 33, 2.4, 2.4, "#ff5a5a"),
    ("p", [(47, 38), (50, 44), (53, 38)], "#ffffff")])
reg("lantern", "Lantern", "swing", "Swingers", [
    ("r", 38, 4, 24, 8, "#d8a020", 2), ("e", 50, 50, 28, 36, "#e83a2a"),
    ("a", 50, 50, 14, 36, 0, 360, "#a82014", 1.5), ("l", 50, 14, 50, 86, "#a82014", 1.5),
    ("r", 38, 84, 24, 8, "#d8a020", 2), *[("l", 50 + d, 92, 50 + d, 106, "#d8a020", 2) for d in (-8, 0, 8)],
    ("anim", "pulse", (50, 50), 0.04, 4, [("e", 50, 50, 10, 14, ("#ffd25a", 0.55))])])
reg("discoball", "Disco Ball", "swing", "Swingers", [
    ("e", 50, 54, 32, 32, "#b8c0d0"),
    *[("r", 24 + (i % 4) * 13, 30 + (i // 4) * 12, 11, 10, "#e8eef8" if (i + i // 4) % 2 else "#8e98aa", 1) for i in range(16)],
    ("anim", "pulse", (40, 46), 0.4, 5, [("e", 40, 46, 5, 5, "#ffffff")]),
    ("e", 50, 54, 32, 32, ("#000000", 0.0))])
reg("hangstar", "Hanging Star", "swing", "Swingers", [
    ("p", [(50, 6), (60, 34), (90, 36), (66, 54), (74, 84), (50, 68), (26, 84), (34, 54), (10, 36), (40, 34)], "#ffd23c"),
    ("anim", "pulse", (50, 46), 0.08, 3, [("e", 50, 46, 7, 7, "#fff2b0")])])

# ───────────────────────── flyers ─────────────────────────
reg("bee", "Bee", "fly", "Flyers", [
    ("anim", "scaley", (50, 40), 0.7, 28, [("e", 40, 30, 12, 18, ("#bfe8ff", 0.8)), ("e", 58, 30, 12, 18, ("#bfe8ff", 0.8))]),
    ("e", 48, 54, 28, 20, "#ffd23c"), ("r", 38, 36, 6, 36, "#2a2a2a", 0), ("r", 52, 36, 6, 36, "#2a2a2a", 0),
    ("e", 48, 54, 28, 20, ("#000000", 0)), ("e", 76, 52, 12, 11, "#2a2a2a"), ("e", 80, 50, 2.4, 2.4, "#ffffff"),
    ("p", [(20, 54), (10, 58), (20, 62)], "#2a2a2a")])
reg("butterfly", "Butterfly", "fly", "Flyers", [
    ("anim", "scalex", (50, 50), 0.85, 10, [
        ("e", 28, 36, 20, 24, "#ff7ac8"), ("e", 72, 36, 20, 24, "#ff7ac8"),
        ("e", 32, 66, 14, 16, "#b07aff"), ("e", 68, 66, 14, 16, "#b07aff"),
        ("e", 28, 36, 8, 10, "#ffe0f4"), ("e", 72, 36, 8, 10, "#ffe0f4")]),
    ("e", 50, 52, 4.5, 22, "#3a2a2a"), ("l", 48, 30, 40, 16, "#3a2a2a", 1.4), ("l", 52, 30, 60, 16, "#3a2a2a", 1.4)])
reg("ufo", "UFO", "fly", "Flyers", [
    ("e", 50, 38, 18, 16, ("#7ad8ff", 0.8)), ("e", 50, 52, 42, 14, "#aab4c4"), ("e", 50, 56, 30, 8, "#8590a2"),
    *[("anim", "pulse", (x, 55), 0.5, 6 + i, [("e", x, 55, 4, 4, c)])
      for i, (x, c) in enumerate(((24, "#ff5a5a"), (40, "#ffe14a"), (60, "#5aff8a"), (76, "#5ad0ff")))],
    ("e", 50, 32, 4, 4, "#2a8a3a")])
reg("rocket", "Rocket", "fly", "Flyers", [
    ("anim", "scalex", (22, 50), 0.4, 20, [("p", [(24, 40), (-2, 50), (24, 60)], "#ff9f1c"), ("p", [(24, 44), (10, 50), (24, 56)], "#ffe14a")]),
    ("e", 52, 50, 32, 14, "#f4f6fa"), ("p", [(82, 36), (98, 50), (82, 64)], "#e8402a"),
    ("p", [(38, 38), (24, 22), (50, 38)], "#e8402a"), ("p", [(38, 62), (24, 78), (50, 62)], "#e8402a"),
    ("e", 62, 50, 6, 6, "#5ad0f0"), ("e", 62, 50, 6, 6, ("#ffffff", 0.0))])
reg("paperplane", "Paper Plane", "fly", "Flyers", [
    ("p", [(6, 40), (96, 52), (6, 64)], "#f4f6fa"), ("p", [(6, 40), (96, 52), (34, 52)], "#d8dee8"),
    ("p", [(34, 52), (96, 52), (6, 64)], "#e8ecf4")])
reg("bird", "Blue Bird", "fly", "Flyers", [
    ("anim", "scaley", (46, 46), 0.9, 12, [("e", 42, 40, 22, 11, "#3a86e8")]),
    ("e", 48, 56, 26, 18, "#4a9af0"), ("e", 52, 66, 16, 8, "#e8f2ff"), ("e", 74, 46, 14, 13, "#4a9af0"),
    ("p", [(86, 44), (98, 48), (86, 52)], "#ffb030"), ("e", 78, 43, 2.8, 2.8, "#111111"),
    ("p", [(22, 56), (6, 48), (6, 64)], "#3a86e8")])
reg("helicopter", "Helicopter", "fly", "Flyers", [
    ("anim", "scalex", (50, 22), 0.96, 22, [("r", 6, 20, 88, 4, "#4a4a55", 2)]),
    ("r", 46, 22, 8, 12, "#4a4a55", 2), ("e", 50, 52, 30, 20, "#e8402a"), ("e", 62, 48, 14, 11, ("#bfe8ff", 0.9)),
    ("r", 8, 46, 28, 7, "#e8402a", 3), ("anim", "spin", (8, 49), 0, 16, [("r", 2, 38, 3, 22, "#4a4a55", 1)]),
    ("l", 30, 76, 76, 76, "#4a4a55", 3), ("l", 40, 70, 38, 76, "#4a4a55", 2), ("l", 64, 70, 66, 76, "#4a4a55", 2)])
reg("ghost", "Ghost", "fly", "Flyers", [
    ("p", [(20, 90), (22, 44), (30, 22), (50, 12), (70, 22), (78, 44), (80, 90), (70, 80), (60, 92), (50, 80), (40, 92), (30, 80)], ("#f4f6ff", 0.95)),
    ("e", 40, 44, 5, 7, "#2a2a44"), ("e", 60, 44, 5, 7, "#2a2a44"), ("e", 50, 62, 6, 8, "#2a2a44")])
reg("fish", "Goldfish", "fly", "Flyers", [
    ("anim", "rot", (26, 50), 18, 8, [("p", [(30, 50), (6, 30), (10, 50), (6, 70)], "#ff9f1c")]),
    ("e", 54, 50, 28, 20, "#ff8a1c"), ("p", [(48, 32), (58, 18), (68, 34)], "#ff9f1c"),
    ("e", 66, 44, 5, 5, "#ffffff"), ("e", 67, 44, 2.4, 2.4, "#111111"),
    ("a", 72, 54, 5, 3, 200, 140, "#a84a0a", 1.4), ("a", 44, 50, 9, 14, 100, 160, "#ffb860", 1.5)])

# ───────────────────────── floaters ─────────────────────────
reg("balloon", "Balloon", "float", "Floaters", [
    ("l", 50, 70, 46, 98, "#8a8a8a", 1.2),
    ("p", [(50, 68), (44, 76), (56, 76)], "#d02a3a"), ("e", 50, 38, 26, 32, "#ff3a4a"), ("e", 42, 28, 6, 10, ("#ffffff", 0.45))])
reg("cloud", "Cloud", "float", "Floaters", [
    ("e", 30, 60, 20, 16, "#f4f8ff"), ("e", 52, 46, 22, 22, "#ffffff"), ("e", 74, 58, 20, 16, "#f4f8ff"),
    ("e", 52, 64, 34, 14, "#f4f8ff"), ("e", 44, 46, 3, 3, "#2a2a44"), ("e", 60, 46, 3, 3, "#2a2a44"),
    ("a", 52, 52, 5, 3, 200, 140, "#2a2a44", 1.4)])
reg("jellyfish", "Jellyfish", "float", "Floaters", [
    *[("anim", "rot", (50 + dx, 56), 12, 3 + abs(dx) / 8, [("l", 50 + dx, 56, 50 + dx, 92, ("#ff9ad8", 0.8), 3)]) for dx in (-16, -8, 0, 8, 16)],
    ("p", [(18, 58), (22, 30), (50, 10), (78, 30), (82, 58)], ("#ff7ac8", 0.85)),
    ("anim", "pulse", (50, 36), 0.06, 4, [("e", 40, 34, 4, 5, "#ffffff"), ("e", 60, 34, 4, 5, "#ffffff")])])
reg("kite", "Kite", "float", "Floaters", [
    ("p", [(50, 4), (80, 40), (50, 76), (20, 40)], "#ff5a3a"), ("p", [(50, 4), (80, 40), (50, 40)], "#ffd23c"),
    ("p", [(20, 40), (50, 76), (50, 40)], "#3a9aff"), ("l", 50, 4, 50, 76, "#ffffff", 1.5), ("l", 20, 40, 80, 40, "#ffffff", 1.5),
    ("l", 50, 76, 40, 90, "#cccccc", 1.5), ("p", [(40, 86), (30, 90), (38, 96)], "#ffd23c"), ("p", [(36, 94), (46, 94), (40, 100)], "#3a9aff")])

# ───────────────────────── fallers ─────────────────────────
reg("snowflake", "Snowflake", "fall", "Fallers", [
    *[("l", 50, 50, 50 + 40 * math.cos(a), 50 + 40 * math.sin(a), "#cfeaff", 4)
      for a in [i * 3.14159 / 3 for i in range(6)]],
    ("e", 50, 50, 8, 8, "#ffffff")])
reg("leaf", "Autumn Leaf", "fall", "Fallers", [
    ("p", [(50, 6), (82, 30), (72, 70), (50, 92), (28, 70), (18, 30)], "#e8742a"),
    ("l", 50, 12, 50, 100, "#a8481a", 3), ("l", 50, 40, 70, 30, "#a8481a", 2), ("l", 50, 56, 30, 44, "#a8481a", 2)])
reg("heart", "Heart", "fall", "Fallers", [
    ("e", 34, 36, 20, 20, "#ff3a6a"), ("e", 66, 36, 20, 20, "#ff3a6a"),
    ("p", [(15, 46), (85, 46), (50, 92)], "#ff3a6a"), ("e", 30, 30, 5, 7, ("#ffffff", 0.5))])
reg("fallstar", "Shooting Star", "fall", "Fallers", [
    ("p", [(50, 8), (59, 32), (84, 34), (64, 50), (72, 76), (50, 62), (28, 76), (36, 50), (16, 34), (41, 32)], "#ffe14a"),
    ("l", 14, 4, 40, 40, ("#ffe14a", 0.4), 5)])
reg("raindrop", "Raindrop", "fall", "Fallers", [
    ("p", [(50, 4), (74, 52), (26, 52)], "#4aa8ff"), ("e", 50, 62, 24, 24, "#4aa8ff"), ("e", 42, 56, 5, 8, ("#ffffff", 0.6))])
reg("petal", "Sakura Petal", "fall", "Fallers", [
    ("p", [(50, 8), (74, 20), (80, 54), (62, 88), (50, 76), (38, 88), (20, 54), (26, 20)], "#ffb0cc"),
    ("l", 50, 24, 50, 70, "#ff8ab0", 2)])

# ───────────────────────── ballers ─────────────────────────
reg("soccer", "Football", "bounce", "Ballers", [
    ("e", 50, 50, 34, 34, "#ffffff"), ("p", [(50, 36), (62, 45), (57, 60), (43, 60), (38, 45)], "#222222"),
    *[("l", 50 + 12 * x, 50 + 12 * y, 50 + 33 * x, 50 + 33 * y, "#222222", 2) for x, y in
      ((0, -1), (0.95, -0.3), (0.59, 0.81), (-0.59, 0.81), (-0.95, -0.3))]])
reg("cricket", "Cricket Ball", "bounce", "Ballers", [
    ("e", 50, 50, 32, 32, "#c8281e"), ("a", 50, 50, 28, 28, -60, 120, "#ffffff", 2),
    ("a", 50, 50, 28, 28, 120, 120, "#ffffff", 2), ("l", 30, 34, 72, 66, "#ffffff", 1.5),
    ("e", 38, 38, 8, 5, ("#ffffff", 0.3))])
reg("basketball", "Basketball", "bounce", "Ballers", [
    ("e", 50, 50, 34, 34, "#ee7c1c"), ("l", 16, 50, 84, 50, "#6a3208", 2), ("l", 50, 16, 50, 84, "#6a3208", 2),
    ("a", 18, 50, 24, 34, -75, 150, "#6a3208", 2), ("a", 82, 50, 24, 34, 105, 150, "#6a3208", 2)])
reg("pumpkin", "Pumpkin", "bounce", "Ballers", [
    ("l", 50, 24, 54, 8, "#4a7a2a", 6), ("e", 32, 54, 20, 28, "#f08a1c"), ("e", 68, 54, 20, 28, "#f08a1c"),
    ("e", 50, 54, 18, 30, "#ff9a2c"), ("p", [(34, 46), (44, 46), (39, 36)], "#3a1c06"), ("p", [(56, 46), (66, 46), (61, 36)], "#3a1c06"),
    ("p", [(34, 64), (42, 72), (50, 66), (58, 72), (66, 64), (60, 80), (50, 74), (40, 80)], "#3a1c06")])
reg("beachball", "Beach Ball", "bounce", "Ballers", [
    ("e", 50, 50, 34, 34, "#ffffff"),
    ("p", [(50, 50), (50, 16), (74, 26)], "#e8402a"), ("p", [(50, 50), (84, 50), (74, 26)], "#ffd23c"),
    ("p", [(50, 50), (74, 74), (84, 50)], "#2a9aff"), ("p", [(50, 50), (50, 84), (74, 74)], "#3acf6a"),
    ("p", [(50, 50), (26, 74), (50, 84)], "#e8402a"), ("p", [(50, 50), (16, 50), (26, 74)], "#ffd23c"),
    ("p", [(50, 50), (26, 26), (16, 50)], "#2a9aff"), ("p", [(50, 50), (50, 16), (26, 26)], "#3acf6a"),
    ("e", 50, 50, 5, 5, "#ffffff")])

# ───────────────────────── corner decor ─────────────────────────
reg("sun", "Sun", "idle", "Corner Decor", [
    ("anim", "spin", (50, 50), 0, 0.6, [("l", 50 + 30 * math.cos(a), 50 + 30 * math.sin(a),
                                          50 + 46 * math.cos(a), 50 + 46 * math.sin(a), "#ffb81c", 5)
                                         for a in [i * 3.14159 / 6 for i in range(12)]]),
    ("e", 50, 50, 26, 26, "#ffd23c"), ("e", 42, 46, 3, 3.6, "#7a4a0a"), ("e", 58, 46, 3, 3.6, "#7a4a0a"),
    ("a", 50, 54, 9, 6, 200, 140, "#7a4a0a", 2)])
reg("moon", "Moon & Stars", "idle", "Corner Decor", [
    ("e", 46, 50, 30, 30, "#ffe9a0"), ("e", 58, 44, 26, 26, "#0b0f24"),
    ("anim", "pulse", (80, 22), 0.4, 3, [("p", [(80, 12), (83, 20), (92, 22), (83, 25), (80, 33), (77, 25), (68, 22), (77, 20)], "#fff2b0")]),
    ("anim", "pulse", (84, 70), 0.4, 4, [("p", [(84, 62), (86, 68), (92, 70), (86, 72), (84, 78), (82, 72), (76, 70), (82, 68)], "#fff2b0")])])
reg("coffee", "Coffee Cup", "idle", "Corner Decor", [
    ("anim", "rot", (40, 40), 6, 2, [("a", 40, 24, 6, 12, 90, 200, ("#ffffff", 0.7), 3)]),
    ("anim", "rot", (58, 40), -6, 2.6, [("a", 58, 24, 6, 12, 270, 200, ("#ffffff", 0.7), 3)]),
    ("r", 24, 44, 46, 40, "#f4f4f4", 8), ("a", 74, 62, 12, 12, -90, 180, "#f4f4f4", 6),
    ("e", 47, 46, 20, 5, "#6a3a1a"), ("e", 47, 90, 30, 4, "#cfd6e0")])
reg("cactus", "Cactus", "idle", "Corner Decor", [
    ("r", 38, 20, 24, 70, "#4aa850", 12), ("r", 14, 38, 12, 28, "#4aa850", 6), ("r", 14, 56, 28, 10, "#4aa850", 5),
    ("r", 74, 28, 12, 30, "#4aa850", 6), ("r", 58, 48, 28, 10, "#4aa850", 5),
    ("e", 50, 84, 22, 12, "#c0764a"), ("e", 50, 18, 5, 5, "#ff7ac8"),
    *[("l", 44 + 6 * i, 40 + 12 * (i % 2) + 10 * (i // 2), 44 + 6 * i, 38 + 12 * (i % 2) + 10 * (i // 2), "#dff8d0", 1.4) for i in range(4)]])
reg("campfire", "Campfire", "idle", "Corner Decor", [
    ("l", 24, 90, 76, 78, "#6a3c1a", 8), ("l", 24, 78, 76, 90, "#7c4a22", 8),
    ("anim", "pulse", (50, 80), 0.12, 9, [("p", [(50, 10), (72, 52), (68, 80), (32, 80), (28, 52)], "#ff7a1c")]),
    ("anim", "pulse", (50, 80), 0.16, 12, [("p", [(50, 34), (64, 62), (60, 80), (40, 80), (36, 62)], "#ffc21c")]),
    ("anim", "pulse", (50, 80), 0.2, 15, [("p", [(50, 54), (58, 72), (56, 80), (44, 80), (42, 72)], "#fff2a0")])])

# ───────────────────────── fruits & vegetables (fall) ─────────────────────────
reg("apple", "Apple", "fall", "Fruits & Vegetables", [
    ("e", 50, 58, 30, 28, "#e8402a"), ("l", 50, 30, 54, 14, "#5a3a1a", 3),
    ("p", [(54, 18), (68, 14), (58, 26)], "#3aa84a"),
    ("e", 38, 46, 8, 6, ("#ffffff", 0.4))])
reg("banana", "Banana", "fall", "Fruits & Vegetables", [
    ("p", [(30, 20), (70, 14), (82, 40), (70, 70), (40, 86), (26, 70), (36, 50)], "#ffd23c"),
    ("l", 32, 22, 26, 70, "#c9a21c", 2)])
reg("orange_fruit", "Orange", "fall", "Fruits & Vegetables", [
    ("e", 50, 54, 30, 28, "#ff8a1c"),
    ("p", [(50, 24), (60, 16), (54, 30)], "#3aa84a"),
    ("e", 40, 44, 7, 5, ("#ffffff", 0.35))])
reg("grapes", "Grapes", "fall", "Fruits & Vegetables", [
    ("e", 40, 36, 10, 10, "#7a3ac8"), ("e", 58, 36, 10, 10, "#7a3ac8"),
    ("e", 32, 52, 10, 10, "#8a4ad8"), ("e", 50, 52, 10, 10, "#8a4ad8"), ("e", 68, 52, 10, 10, "#8a4ad8"),
    ("e", 40, 68, 10, 10, "#7a3ac8"), ("e", 58, 68, 10, 10, "#7a3ac8"),
    ("p", [(50, 20), (56, 30), (44, 30)], "#3aa84a")])
reg("strawberry", "Strawberry", "fall", "Fruits & Vegetables", [
    ("p", [(50, 24), (76, 46), (66, 84), (34, 84), (24, 46)], "#ff3a4a"),
    ("p", [(50, 14), (60, 24), (50, 24), (40, 24)], "#3aa84a"),
    *[("e", 36 + i * 8, 44 + (i % 2) * 14, 2.2, 2.2, "#ffe14a") for i in range(5)]])
reg("watermelon_slice", "Watermelon Slice", "fall", "Fruits & Vegetables", [
    ("p", [(50, 20), (86, 70), (76, 82), (24, 82), (14, 70)], "#2a9a3a"),
    ("p", [(50, 28), (80, 70), (72, 78), (28, 78), (20, 70)], "#ff4a5a"),
    *[("e", 36 + i * 10, 58, 2.6, 2.6, "#2a2a2a") for i in range(3)]])
reg("pineapple", "Pineapple", "fall", "Fruits & Vegetables", [
    ("e", 50, 62, 26, 32, "#f0b840"),
    *[("l", 30 + i * 10, 38, 30 + i * 10, 92, "#c9941c", 1.4) for i in range(5)],
    ("p", [(50, 30), (40, 8), (50, 20), (60, 4), (62, 22), (72, 10), (58, 30)], "#3aa84a")])
reg("carrot", "Carrot", "fall", "Fruits & Vegetables", [
    ("p", [(50, 20), (66, 84), (34, 84)], "#ff8a1c"),
    ("p", [(50, 20), (40, 4), (50, 14)], "#3aa84a"), ("p", [(50, 20), (60, 2), (54, 16)], "#3aa84a")])
reg("broccoli", "Broccoli", "fall", "Fruits & Vegetables", [
    ("r", 44, 62, 12, 30, "#dcd0a8", 4),
    ("e", 36, 42, 18, 18, "#2a7a34"), ("e", 54, 36, 20, 20, "#2f8a3a"), ("e", 68, 46, 16, 16, "#2a7a34"),
    ("e", 48, 56, 18, 16, "#2f8a3a")])
reg("tomato", "Tomato", "fall", "Fruits & Vegetables", [
    ("e", 50, 58, 30, 28, "#ff3a3a"),
    ("p", [(50, 26), (58, 34), (50, 32), (42, 34)], "#3aa84a"),
    ("e", 38, 46, 7, 5, ("#ffffff", 0.35))])
reg("corn", "Corn", "fall", "Fruits & Vegetables", [
    ("e", 50, 56, 18, 36, "#ffd23c"),
    *[("e", 50 + (6 if i % 2 else -6), 28 + i * 9, 4, 4, "#f2c92a") for i in range(8)],
    ("p", [(50, 20), (34, 4), (50, 10), (66, 4)], "#3aa84a")])
reg("eggplant", "Eggplant", "fall", "Fruits & Vegetables", [
    ("e", 50, 62, 22, 32, "#5a2a7a"),
    ("p", [(50, 24), (40, 10), (50, 18), (60, 10)], "#3aa84a"),
    ("e", 40, 46, 6, 5, ("#ffffff", 0.3))])
reg("pepper_veg", "Bell Pepper", "fall", "Fruits & Vegetables", [
    ("p", [(34, 36), (66, 36), (76, 70), (58, 90), (42, 90), (24, 70)], "#ff5a1c"),
    ("l", 50, 36, 50, 18, "#3aa84a", 4), ("p", [(50, 20), (38, 10), (50, 16), (62, 10)], "#3aa84a")])
reg("mushroom", "Mushroom", "fall", "Fruits & Vegetables", [
    ("e", 50, 42, 34, 24, "#d8483a"),
    *[("e", 36 + i * 14, 34, 3.2, 2.6, "#f4ead8") for i in range(3)],
    ("r", 42, 50, 16, 34, "#f4ead8", 5)])
reg("onion", "Onion", "fall", "Fruits & Vegetables", [
    ("e", 50, 60, 28, 26, "#c87ad0"),
    ("a", 50, 60, 20, 18, 0, 360, "#9a4ab0", 1.4),
    ("l", 50, 34, 50, 16, "#c9a84a", 2)])
reg("pear", "Pear", "fall", "Fruits & Vegetables", [
    ("e", 50, 68, 22, 22, "#b8d048"), ("e", 48, 40, 15, 16, "#b8d048"),
    ("l", 48, 24, 52, 10, "#6a4a1a", 2),
    ("e", 40, 56, 6, 5, ("#ffffff", 0.3))])
reg("cherry", "Cherry", "fall", "Fruits & Vegetables", [
    ("l", 44, 30, 56, 10, "#3aa84a", 2), ("l", 56, 30, 56, 10, "#3aa84a", 2),
    ("e", 38, 60, 16, 16, "#d8202a"), ("e", 62, 64, 16, 16, "#d8202a"),
    ("e", 34, 54, 4, 3, ("#ffffff", 0.4)), ("e", 58, 58, 4, 3, ("#ffffff", 0.4))])
reg("lemon", "Lemon", "fall", "Fruits & Vegetables", [
    ("e", 50, 54, 30, 24, "#ffe14a"),
    ("p", [(18, 54), (10, 50), (10, 58)], "#ffe14a"), ("p", [(82, 54), (90, 50), (90, 58)], "#ffe14a"),
    ("e", 40, 44, 7, 5, ("#ffffff", 0.35))])
reg("avocado", "Avocado", "fall", "Fruits & Vegetables", [
    ("e", 50, 60, 24, 30, "#4a7a2a"), ("e", 50, 62, 16, 20, "#dcd49a"), ("e", 50, 62, 8, 10, "#6a4a2a")])
reg("potato", "Potato", "fall", "Fruits & Vegetables", [
    ("e", 50, 56, 30, 22, "#b5884a"),
    ("e", 36, 50, 2.6, 2.6, "#8a6230"), ("e", 60, 60, 2.6, 2.6, "#8a6230"), ("e", 48, 44, 2.2, 2.2, "#8a6230")])

# ───────────────────────── colors (float) ─────────────────────────
for _cid, _cname, _col in (
    ("color_red", "Red", "#e8402a"), ("color_orange", "Orange", "#ff8a1c"),
    ("color_yellow", "Yellow", "#ffe14a"), ("color_green", "Green", "#3aa84a"),
    ("color_blue", "Blue", "#2a6ad8"), ("color_purple", "Purple", "#7a3ac8"),
    ("color_pink", "Pink", "#ff7ac8"), ("color_cyan", "Cyan", "#2ad0e8"),
    ("color_brown", "Brown", "#8a5a34"), ("color_black", "Black", "#222222"),
    ("color_white", "White", "#f4f4f4"), ("color_gray", "Gray", "#9a9aa0"),
    ("color_teal", "Teal", "#1a8a7a"), ("color_magenta", "Magenta", "#d82ad0"),
    ("color_gold", "Gold", "#d8a820"), ("color_silver", "Silver", "#c0c4cc"),
    ("color_lime", "Lime", "#9ad820"), ("color_navy", "Navy", "#1a2a6a"),
    ("color_maroon", "Maroon", "#6a1a2a"), ("color_turquoise", "Turquoise", "#2ad0b0"),
):
    reg(_cid, _cname, "float", "Colors", paint_drop(_col))

# ───────────────────────── car parts (float) ─────────────────────────
reg("car_tire", "Car Tire", "float", "Car Parts", [
    ("e", 50, 50, 32, 32, "#222222"), ("e", 50, 50, 22, 22, "#3a3a3a"),
    ("anim", "spin", (50, 50), 0, 2, [("e", 50 + d, 50, 3, 3, "#cccccc") for d in (-14, 14)]),
    ("e", 50, 50, 9, 9, "#cccccc")])
reg("car_steering_wheel", "Steering Wheel", "float", "Car Parts", [
    ("e", 50, 50, 32, 32, "#222222"),
    ("l", 50, 28, 50, 50, "#333333", 6), ("l", 28, 62, 50, 50, "#333333", 6), ("l", 72, 62, 50, 50, "#333333", 6),
    ("e", 50, 50, 10, 10, "#555555")])
reg("car_engine", "Car Engine", "float", "Car Parts", [
    ("r", 24, 40, 52, 40, "#6a6e76", 6),
    *[("r", 30 + i * 14, 22, 8, 20, "#8a8e96", 2) for i in range(4)],
    ("r", 24, 70, 52, 10, "#4a4e56", 3)])
reg("car_headlight", "Headlight", "float", "Car Parts", [
    ("e", 50, 50, 30, 30, "#e8ecf4"), ("e", 50, 50, 20, 20, ("#fff6c8", 0.9)),
    ("anim", "pulse", (50, 50), 0.08, 2, [("e", 50, 50, 10, 10, "#ffffff")])])
reg("car_exhaust", "Exhaust Pipe", "float", "Car Parts", [
    ("r", 20, 44, 50, 16, "#888c94", 8), ("e", 70, 52, 12, 10, "#3a3a3a"), ("e", 70, 52, 7, 6, "#111111"),
    ("anim", "pulse", (84, 36), 0.5, 2, [("e", 84, 36, 7, 7, ("#cccccc", 0.5))])])
reg("car_battery", "Car Battery", "float", "Car Parts", [
    ("r", 24, 32, 52, 48, "#2a2a2a", 4),
    ("r", 36, 22, 10, 12, "#555555", 2), ("r", 54, 22, 10, 12, "#555555", 2),
    ("t", 50, 60, "+", "#ff4a4a", 20)])
reg("car_key", "Car Key", "float", "Car Parts", [
    ("e", 30, 50, 16, 16, "#c8c8c8"), ("r", 42, 46, 44, 8, "#c8c8c8", 2),
    ("l", 70, 54, 70, 62, "#c8c8c8", 4), ("l", 80, 54, 80, 62, "#c8c8c8", 4)])
reg("car_seat", "Car Seat", "float", "Car Parts", [
    ("r", 28, 20, 44, 40, "#4a3a2a", 8), ("r", 24, 58, 52, 28, "#4a3a2a", 8),
    ("r", 34, 28, 32, 24, "#6a5a48", 4)])
reg("car_mirror", "Side Mirror", "float", "Car Parts", [
    ("r", 30, 36, 44, 28, "#2a2a2a", 8), ("r", 36, 40, 32, 18, "#bfe8ff", 3),
    ("p", [(30, 64), (16, 78), (30, 70)], "#2a2a2a")])
reg("car_bumper", "Car Bumper", "float", "Car Parts", [
    ("r", 10, 44, 80, 20, "#888c94", 10),
    ("e", 26, 54, 7, 7, "#2a2a2a"), ("e", 74, 54, 7, 7, "#2a2a2a")])
reg("car_spark_plug", "Spark Plug", "float", "Car Parts", [
    ("r", 42, 14, 16, 30, "#d8c020", 3), ("r", 40, 42, 20, 24, "#f4f4f4", 2),
    ("l", 50, 66, 50, 86, "#888888", 3), ("l", 42, 86, 58, 86, "#888888", 2)])
reg("car_wiper", "Wiper Blade", "float", "Car Parts", [
    ("anim", "rot", (50, 86), 30, 2, [("l", 50, 86, 50, 20, "#2a2a2a", 4), ("l", 50, 20, 70, 20, "#2a2a2a", 3)])])
reg("car_license_plate", "License Plate", "float", "Car Parts", [
    ("r", 16, 36, 68, 28, "#f4f4f4", 3), ("t", 50, 50, "KING", "#1a3a8a", 18)])
reg("car_fuel_pump", "Fuel Pump", "float", "Car Parts", [
    ("r", 36, 20, 28, 60, "#e8402a", 6), ("r", 42, 28, 16, 20, "#f4f4f4", 2),
    ("l", 64, 50, 80, 36, "#2a2a2a", 3), ("e", 80, 32, 5, 5, "#2a2a2a")])
reg("car_brake_disc", "Brake Disc", "float", "Car Parts", [
    ("e", 50, 50, 30, 30, "#b0b4ba"),
    ("anim", "spin", (50, 50), 0, 1.6,
     [("l", 50 + 24 * math.cos(a), 50 + 24 * math.sin(a), 50 + 28 * math.cos(a), 50 + 28 * math.sin(a), "#6a6e76", 2)
      for a in [i * 3.14159 / 4 for i in range(8)]]),
    ("e", 50, 50, 8, 8, "#2a2a2a")])
reg("car_gear_shift", "Gear Shift", "float", "Car Parts", [
    ("r", 30, 60, 40, 16, "#2a2a2a", 4), ("l", 50, 60, 50, 24, "#888888", 5), ("e", 50, 18, 10, 10, "#1a1a1a"),
    ("t", 50, 22, "D", "#ffffff", 12)])
reg("car_horn", "Car Horn", "float", "Car Parts", [
    ("e", 36, 50, 18, 18, "#d8a020"), ("p", [(50, 36), (86, 20), (86, 80), (50, 64)], "#d8a020")])
reg("car_antenna", "Antenna", "float", "Car Parts", [
    ("l", 50, 90, 50, 14, "#2a2a2a", 3), ("e", 50, 12, 4, 4, "#2a2a2a"),
    ("r", 36, 86, 28, 10, "#4a4a4a", 2)])
reg("car_jack", "Car Jack", "float", "Car Parts", [
    ("l", 20, 80, 50, 30, "#888c94", 5), ("l", 80, 80, 50, 30, "#888c94", 5),
    ("r", 10, 78, 80, 10, "#4a4a4a", 3), ("r", 42, 24, 16, 10, "#d8a020", 2)])
reg("car_oil_can", "Oil Can", "float", "Car Parts", [
    ("r", 30, 30, 40, 56, "#1a1a1a", 4), ("r", 34, 36, 32, 16, "#e8c020", 2),
    ("p", [(60, 30), (76, 14), (80, 22), (66, 36)], "#1a1a1a")])

# ───────────────────────── bikes (walk, wheels always spinning) ─────────────────────────
for _bid, _bname, _body, _extra in (
    ("road_bike", "Road Bike", "#d8402a", {}), ("mountain_bike", "Mountain Bike", "#2a7a3a", {}),
    ("bmx_bike", "BMX Bike", "#2a6ad8", {}), ("cruiser_bike", "Cruiser Bike", "#d8a020", {}),
    ("electric_bike", "Electric Bike", "#1a8a7a", {}), ("motorbike", "Motorbike", "#2a2a2a", {}),
    ("scooter", "Scooter", "#e8702a", {}), ("moped", "Moped", "#7a3ac8", {}),
    ("dirt_bike", "Dirt Bike", "#d82a2a", {}), ("chopper", "Chopper", "#4a4a52", {}),
    ("tandem_bike", "Tandem Bike", "#2a9ad8", {}), ("kids_bike", "Kids Bike", "#ff7ac8", {}),
    ("folding_bike", "Folding Bike", "#5a5a5a", {}), ("cargo_bike", "Cargo Bike", "#8a5a2a", {}),
    ("unicycle", "Unicycle", "#d82a6a", {"wheels": 1}), ("tricycle", "Tricycle", "#2ad0a0", {"wheels": 3}),
    ("racing_bike", "Racing Bike", "#ffd23c", {}), ("vintage_bike", "Vintage Bike", "#8a6a48", {}),
    ("sports_bike", "Sports Bike", "#1a2a6a", {}), ("delivery_bike", "Delivery Bike", "#2a7a2a", {}),
):
    reg(_bid, _bname, "walk", "Bikes", bike(_body, **_extra))

# ───────────────────────── human parts (float) ─────────────────────────
reg("part_eye", "Eye", "float", "Human Parts", [
    ("p", [(10, 50), (50, 20), (90, 50), (50, 80)], "#f4f4f4"),
    ("e", 50, 50, 18, 18, "#4a9ae8"), ("e", 50, 50, 8, 8, "#111111"), ("e", 46, 46, 3, 3, "#ffffff")])
reg("part_ear", "Ear", "float", "Human Parts", [
    ("p", [(40, 10), (78, 24), (82, 60), (58, 92), (36, 84), (46, 60), (30, 44)], "#f0c8a8"),
    ("a", 54, 48, 14, 20, 60, 220, "#c88a60", 2)])
reg("part_hand", "Hand", "float", "Human Parts", [
    ("r", 36, 46, 28, 40, "#f0c8a8", 10),
    *[("r", 30 + i * 11, 14, 9, 36, "#f0c8a8", 5) for i in range(4)],
    ("r", 16, 54, 16, 24, "#f0c8a8", 6)])
reg("part_foot", "Foot", "float", "Human Parts", [
    ("p", [(20, 70), (26, 30), (46, 18), (54, 26), (50, 50), (88, 60), (90, 78), (20, 86)], "#f0c8a8"),
    *[("e", 32 + i * 8, 22, 4, 5, "#f0c8a8") for i in range(5)]])
reg("part_brain", "Brain", "float", "Human Parts", [
    ("e", 50, 50, 34, 28, "#f0a8b8"),
    *[("a", 30 + i * 10, 38 + (i % 2) * 16, 10, 10, 0, 300, "#c86a80", 2) for i in range(6)],
    ("l", 50, 24, 50, 76, "#c86a80", 2)])
reg("part_tooth", "Tooth", "float", "Human Parts", [
    ("p", [(34, 20), (66, 20), (74, 50), (62, 86), (54, 56), (46, 56), (38, 86), (26, 50)], "#ffffff"),
    ("e", 40, 30, 7, 5, ("#e8eef8", 0.6))])
reg("part_lips", "Lips", "float", "Human Parts", [
    ("a", 50, 44, 34, 16, 0, 180, "#d8486a", 10), ("a", 50, 60, 34, 18, 180, 180, "#c8304a", 10),
    ("l", 20, 50, 80, 50, "#8a1a30", 2)])
reg("part_nose", "Nose", "float", "Human Parts", [
    ("p", [(42, 10), (58, 10), (70, 64), (50, 80), (30, 64)], "#f0c8a8"),
    ("e", 40, 68, 6, 8, "#d8a888"), ("e", 60, 68, 6, 8, "#d8a888")])
reg("part_heart", "Heart (organ)", "float", "Human Parts", [
    ("e", 36, 44, 20, 22, "#d8303a"), ("e", 62, 38, 18, 20, "#d8303a"), ("e", 50, 60, 24, 24, "#c8202a"),
    ("l", 44, 20, 40, 8, "#8a1a20", 4), ("l", 60, 22, 66, 8, "#8a1a20", 4)])
reg("part_lung", "Lung", "float", "Human Parts", [
    ("e", 38, 54, 22, 32, "#f0a8b0"), ("e", 66, 50, 18, 28, "#f0a8b0"), ("l", 50, 20, 50, 40, "#c8c8c8", 3)])
reg("part_bone", "Bone", "float", "Human Parts", [
    ("l", 26, 26, 74, 74, "#f4f0e4", 12),
    ("e", 20, 20, 10, 10, "#f4f0e4"), ("e", 32, 20, 10, 10, "#f4f0e4"),
    ("e", 80, 80, 10, 10, "#f4f0e4"), ("e", 68, 80, 10, 10, "#f4f0e4")])
reg("part_muscle", "Muscle", "float", "Human Parts", [
    ("r", 40, 50, 20, 40, "#f0c8a8", 8), ("e", 50, 42, 26, 24, "#e8a888"),
    ("a", 38, 36, 16, 16, 200, 160, "#c88a60", 2)])
reg("part_skull", "Skull", "float", "Human Parts", [
    ("e", 50, 42, 30, 28, "#f4f4f0"), ("r", 38, 60, 24, 20, "#f4f4f0", 4),
    ("e", 40, 42, 8, 10, "#222222"), ("e", 60, 42, 8, 10, "#222222"),
    ("p", [(50, 50), (46, 62), (54, 62)], "#222222"),
    *[("l", 42 + i * 6, 76, 42 + i * 6, 84, "#f4f4f0", 3) for i in range(3)]])
reg("part_footprint", "Footprint", "float", "Human Parts", [
    ("e", 50, 60, 22, 30, "#8a5a34"),
    *[("e", 30 + i * 10, 26, 6, 8, "#8a5a34") for i in range(5)]])
reg("part_fingerprint", "Fingerprint", "float", "Human Parts", [
    *[("a", 50, 54, 10 + i * 7, 12 + i * 8, 20, 320, "#2a6ad8", 2.4) for i in range(5)]])
reg("part_tongue", "Tongue", "float", "Human Parts", [
    ("p", [(34, 20), (66, 20), (70, 60), (50, 88), (30, 60)], "#e8607a"),
    ("l", 50, 24, 50, 70, "#c8405a", 2)])
reg("part_fist", "Fist", "float", "Human Parts", [
    ("r", 28, 36, 44, 40, "#f0c8a8", 14),
    *[("l", 34 + i * 11, 36, 34 + i * 11, 20, "#f0c8a8", 8) for i in range(4)],
    ("r", 20, 50, 14, 22, "#f0c8a8", 6)])
reg("part_handshake", "Handshake", "float", "Human Parts", [
    ("r", 10, 46, 44, 18, "#f0c8a8", 8), ("r", 46, 46, 44, 18, "#e0b088", 8),
    *[("r", 26 + i * 8, 38, 7, 14, "#f0c8a8", 3) for i in range(3)],
    *[("r", 58 + i * 8, 38, 7, 14, "#e0b088", 3) for i in range(3)]])
reg("part_biceps", "Flexed Bicep", "float", "Human Parts", [
    ("p", [(20, 70), (26, 40), (46, 20), (70, 24), (78, 44), (60, 46), (54, 70)], "#f0c8a8"),
    ("e", 50, 38, 20, 16, "#e8a888")])
reg("part_spine", "Spine", "float", "Human Parts", [
    *[("e", 50, 14 + i * 8, 10, 6, "#f4f0e4") for i in range(10)],
    ("l", 50, 10, 50, 86, "#d8d0c0", 2)])


# Letters & Numbers: see custom.py for the "alphabet"/"numbers" sequence-tile
# objects themselves (they need a dynamic painter, not a fixed shape list).
