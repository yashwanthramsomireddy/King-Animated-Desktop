<div align="center">

# 👑 King Animated Desktop

**Free, open-source animated companions for your Windows desktop** — a web-swinging hero, a Labrador trotting along the taskbar, a slithering snake, a neon **TeamExyKings** badge, **207 objects** (animals, fruits & vegetables, colors, car parts, bikes, human parts, and a playable, narrated Alphabet and Numbers tile for kids) to mix and match. Click any one to hear its name, or hit **Shuffle** for a random set. Kept simple and friendly for devs and kids alike. They float over every app you have open.

[![CI](https://github.com/yashwanthramsomireddy/king-animated-desktop/actions/workflows/ci.yml/badge.svg)](https://github.com/yashwanthramsomireddy/king-animated-desktop/actions)
[![License: MIT](https://img.shields.io/badge/license-MIT-00ffd0.svg)](LICENSE)

![King Animated Desktop gallery](docs/gallery.png)

</div>

## Features

- **207 objects, now with a glossy 3D look** – every object got a soft gradient/highlight polish this version (not just flatter icons any more); animals (51, including 3 snakes and 20 wild additions), birds, characters, swingers, flyers, floaters, fallers, sports balls, corner decor, **Fruits & Vegetables**, **Colors**, **Car Parts**, **Bikes**, **Human Parts** (20 each), and an **Alphabet** and **Numbers** tile for learning: press Play in its settings and it cycles A→Z (or 0→9), showing and reading out one character at a time, at a speed you control (uses Windows' own offline text-to-speech voice — no audio files ship with the app).
- **Click to hear its name**: click any object on your desktop and it speaks its name (or its current letter/number, for the Alphabet/Numbers tiles) once, gated by a single global **Sound** switch (on by default). Only works while **Click-through** is off too — with it on (the default), clicks pass straight through to whatever's underneath, by design. A **Test sound** button next to the switch speaks a test phrase immediately and tells you why if nothing came out (e.g. no text-to-speech voice installed), instead of leaving you guessing.
- **Shuffle** – one button on the Objects tab swaps whatever's currently on your desktop for 10 randomly chosen objects.
- **Random Showcase** – a black glossy 3D button next to Shuffle: picks random objects and shows each one for 3 seconds, moving/animating completely normally (walking, flying, swinging, whatever it normally does), then speaks its name and swaps to the next. Keeps cycling fresh random batches forever - it only stops when you press Stop, even if you close Settings, hit Apply/OK, or it's minimized to the tray. Never touches your actual desktop selection.
- **Sound switch, easier to find** – still one global Sound on/off for the whole app (not per-object), but now there's a quick checkbox for it right in the Objects tab next to the object you're picking, in addition to the Settings tab.
- **23 global settings + 8 per-object settings** – simplified further in v2.0: fine-tuning knobs that weren't useful day-to-day (walk/fly/float/fall speed overrides, swing rope/width, random-turn/pause timing, pixel offsets, anti-aliasing, mirror-all, re-assert interval) were pulled out of the Settings window. They're not gone - still real settings with sane fixed defaults, still overridable by hand-editing `config.json` if you want to - just no longer cluttering the UI.
- **Live preview** – changes apply on screen as you adjust them
- **Neon badge** with 4 options (show/hide, text, corner, colour) — one clean, fixed look
- **Pitch-black, White, System, and a new glowing-cyan "Futuristic" preview theme** for the settings window, with your own accent colour, now with a card-style look (soft gradients, drop shadows) instead of flat boxes
- **About tab** with developer details, privacy policy, terms, source code, licences and optional **Donate** buttons (PayPal / Razorpay) — donations unlock nothing, everything is free
- **Click-through** – pets never block your mouse; always on top of other apps (re-asserted every second so they stay visible); real per-pixel transparency
- **Autostart** with Windows (on by default, switchable), desktop shortcut, tray icon
- **No ads, no telemetry, no accounts.** The app itself makes no network connections. Settings live in `%APPDATA%\KingAnimatedDesktop\config.json`

| Pitch black (default) | White |
|---|---|
| ![Pitch black](docs/settings.png) | ![White](docs/settings_white.png) |

## Install (Windows 10 / 11)

### Option A – Installer (recommended)
Download **[`KingAnimatedDesktop_Setup_2.0.exe`](https://github.com/yashwanthramsomireddy/king-animated-desktop/releases/download/v2.0/KingAnimatedDesktop_Setup_2.0.exe)** (all versions: [Releases](https://github.com/yashwanthramsomireddy/king-animated-desktop/releases)), accept the licence, and click through. It installs to `C:\Program Files\King Animated Desktop`, and offers a **desktop shortcut** and **start with Windows** (both ticked by default).

### Option B – Run from source
```bat
git clone https://github.com/yashwanthramsomireddy/king-animated-desktop
cd king-animated-desktop
run_pets.bat          :: installs PySide6 and starts the pets
```
or `pip install -r requirements.txt && python run.py --settings`

### Build the installer yourself
Double-click **`build_windows_installer.bat`** (installs PyInstaller + Inno Setup via winget if needed) → `dist\KingAnimatedDesktop_Setup_2.0.exe`.
Maintainers: pushing a tag like `v2.0` makes GitHub Actions build and publish the installer automatically.

## Using it

| Action | How |
|---|---|
| Pick objects, customise | Tray icon → double-click (or *Settings*) |
| Pause / resume | Tray icon → right-click |
| Quit | Tray icon → right-click → *Quit King Animated Desktop* |
| Open settings from a shortcut | `KingAnimatedDesktop.exe --settings` |
| Start hidden (autostart does this) | `KingAnimatedDesktop.exe --background` |

Settings tabs: **Objects** (gallery with search, categories, Shuffle, per-object overrides), **Settings** (General + Appearance + Behaviour, merged), **Badge**, **About**. Export / import your setup as JSON.

> Known limits: exclusive full-screen games (true DirectX full-screen) draw over everything, so overlays can't appear on top of them; borderless-window games work. Objects live on the virtual desktop where they were started. The unsigned installer may trigger a Windows SmartScreen prompt (*More info → Run anyway*).

> Tip: every enabled object is its own tiny window. 10–20 at once is smooth on any PC; **Max pets on screen** (default 20) caps however many you select.

## Add your own object (5 minutes)
Objects are vector shapes in a 100×100 box – no image files. See [CONTRIBUTING.md](CONTRIBUTING.md). PRs welcome!

## Development
```bash
pip install -r requirements.txt pytest pillow
QT_QPA_PLATFORM=offscreen python -m pytest tests     # headless tests (Linux/macOS/Windows)
python tools/make_docs.py && python tools/make_web.py  # regenerate docs/*.png and the website pages
```
Platform notes: the overlay works on Windows (primary target); it also runs on macOS/Linux desktops that support transparent windows, but autostart / full-screen detection are Windows-only.

## Website pages
`index.html`, `privacy-policy.html` and `terms-of-service.html` at the repo root (self-contained, no external assets; images in `img/`) are the project's website pages, generated by `tools/make_web.py`. They're also bundled into the installer so the in-app links work offline.

## License
[MIT](LICENSE) © 2026 Yashwanth Ram Somireddy / TeamExyKings
