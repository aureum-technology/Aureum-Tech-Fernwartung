#!/usr/bin/env python3
"""Rendert die Aureum-Bildmarke in alle Icon-Formate des Projekts.

Quelle der Geometrie ist flutter/assets/icon.svg. Bestehende Dateien werden in
ihrer jeweils vorhandenen Kantenlaenge neu erzeugt, damit Layouts und
Plattform-Manifeste unveraendert bleiben.

    python res/gen_icon_aureum.py

Benoetigt Pillow.
"""

import os
import sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Aus flutter/assets/icon.svg, viewBox 0 0 64 64
DARK = (0x0D, 0x14, 0x1F, 255)
GOLD = (0xC9, 0xA2, 0x27, 255)
VB = 64.0
SS = 8  # Supersampling-Faktor


def render(size, fg=None, pad=0.0):
    """Zeichnet die Bildmarke als RGBA-Bild der Kantenlaenge `size`.

    fg  - erzwingt eine einfarbige Variante (Tray, Android-Statusleiste)
    pad - Randanteil je Seite, z. B. 0.20 fuer Androids adaptiven Vordergrund
    """
    n = int(size * SS)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    inner = n * (1.0 - 2 * pad)
    s = inner / VB           # Skalierung SVG-Einheit -> Pixel
    off = (n - inner) / 2.0

    def px(v):
        return off + v * s

    stroke = max(1, round(3 * s))
    outline = fg if fg else DARK
    fill = fg if fg else GOLD

    # Aeusserer Ring: cx=32 cy=32 r=25.5
    d.ellipse([px(32 - 25.5), px(32 - 25.5), px(32 + 25.5), px(32 + 25.5)],
              outline=outline, width=stroke)
    # Die beiden Querstriche: M10 32 H24 und M40 32 H54
    for x0, x1 in ((10, 24), (40, 54)):
        d.line([px(x0), px(32), px(x1), px(32)], fill=outline, width=stroke)
    # Innerer Kreis: r=9, gefuellt
    d.ellipse([px(32 - 9), px(32 - 9), px(32 + 9), px(32 + 9)],
              fill=fill, outline=outline, width=stroke)

    return img.resize((int(size), int(size)), Image.LANCZOS)


def existing_size(path, default):
    """Kantenlaenge einer vorhandenen Datei, sonst `default`."""
    full = os.path.join(ROOT, path)
    if os.path.exists(full):
        try:
            with Image.open(full) as im:
                return im.size[0]
        except Exception:
            pass
    return default


def write_png(path, size, fg=None, pad=0.0, flatten=None):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    img = render(size, fg=fg, pad=pad)
    if flatten:
        bg = Image.new("RGB", img.size, flatten)
        bg.paste(img, mask=img.split()[3])
        img = bg
    img.save(full)
    return path, f"{size}x{size}"


def write_ico(path, sizes):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    base = render(max(sizes))
    base.save(full, format="ICO", sizes=[(s, s) for s in sizes])
    return path, ",".join(str(s) for s in sizes)


def main():
    done = []

    # --- Windows -----------------------------------------------------------
    # Taskleiste und Fenstersymbol (Runner.rc: IDI_APP_ICON)
    done.append(write_ico("flutter/windows/runner/resources/app_icon.ico",
                          [16, 24, 32, 48, 64, 128, 256]))
    # Tray, per include_bytes! in src/tray.rs eingebettet
    done.append(write_ico("res/tray-icon.ico", [16, 20, 24, 32, 48]))
    # Installer und Verknuepfungen
    done.append(write_ico("res/icon.ico", [16, 32, 48, 64, 128, 256]))
    # Von get_custom_icon() erwartet: data\flutter_assets\assets\icon.ico
    done.append(write_ico("flutter/assets/icon.ico", [16, 32, 48, 64, 128, 256]))

    # --- Linux / allgemein -------------------------------------------------
    for p, default in (("res/icon.png", 1024), ("res/32x32.png", 32),
                       ("res/64x64.png", 64), ("res/128x128.png", 128),
                       ("res/128x128@2x.png", 256)):
        done.append(write_png(p, existing_size(p, default)))

    # --- macOS -------------------------------------------------------------
    done.append(write_png("res/mac-icon.png", existing_size("res/mac-icon.png", 1024)))
    # Tray-Vorlagen: macOS faerbt sie selbst ein, Form zaehlt
    done.append(write_png("res/mac-tray-dark-x2.png",
                          existing_size("res/mac-tray-dark-x2.png", 60),
                          fg=(0, 0, 0, 255)))
    done.append(write_png("res/mac-tray-light-x2.png",
                          existing_size("res/mac-tray-light-x2.png", 60),
                          fg=(255, 255, 255, 255)))
    icns = os.path.join(ROOT, "flutter/macos/Runner/AppIcon.icns")
    try:
        render(1024).save(icns, format="ICNS")
        done.append(("flutter/macos/Runner/AppIcon.icns", "icns"))
    except Exception as e:
        print(f"  ! AppIcon.icns nicht erzeugt: {e}", file=sys.stderr)

    # --- Android -----------------------------------------------------------
    for dens in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        base = f"flutter/android/app/src/main/res/mipmap-{dens}"
        for name in ("ic_launcher.png", "ic_launcher_round.png"):
            p = f"{base}/{name}"
            if os.path.exists(os.path.join(ROOT, p)):
                done.append(write_png(p, existing_size(p, 48)))
        # Adaptives Icon: Motiv muss in der inneren Sicherheitszone bleiben
        p = f"{base}/ic_launcher_foreground.png"
        if os.path.exists(os.path.join(ROOT, p)):
            done.append(write_png(p, existing_size(p, 108), pad=0.22))
        # Statusleiste: Android nutzt nur die Alphamaske
        p = f"{base}/ic_stat_logo.png"
        if os.path.exists(os.path.join(ROOT, p)):
            done.append(write_png(p, existing_size(p, 24), fg=(255, 255, 255, 255)))

    # --- iOS ---------------------------------------------------------------
    ios = "flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset"
    ios_dir = os.path.join(ROOT, ios)
    if os.path.isdir(ios_dir):
        for name in sorted(os.listdir(ios_dir)):
            if name.endswith(".png"):
                p = f"{ios}/{name}"
                # App-Store-Icons duerfen keinen Alphakanal haben
                done.append(write_png(p, existing_size(p, 60), flatten=(255, 255, 255)))

    # --- Store-Metadaten ---------------------------------------------------
    p = "fastlane/metadata/android/en-US/images/icon.png"
    if os.path.exists(os.path.join(ROOT, p)):
        done.append(write_png(p, existing_size(p, 512)))

    for path, info in done:
        print(f"  {path}  [{info}]")
    print(f"\n{len(done)} Dateien geschrieben.")


if __name__ == "__main__":
    main()
