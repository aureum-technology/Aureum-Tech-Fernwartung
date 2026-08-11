#!/usr/bin/env python3
"""Rendert die Aureum-Bildmarke in alle Icon-Formate des Projekts.

Geometrie und Farben stammen aus dem Markenordner (aureum-web2/brand), Variante
"Profilbild dunkel": rundes Motiv in Hellgrau/Gold auf dunkler Vollflaeche.
Die Vollflaeche ist Absicht -- die fruehere transparente Fassung in #0D141F war
auf dunkler Taskleiste praktisch unsichtbar.

Ausnahme sind Icons, die das Betriebssystem nur als Alphamaske auswertet
(macOS-Tray, Android-Statusleiste) und der Vordergrund des adaptiven
Android-Icons. Die brauchen die transparente Marke, sonst waere die Maske ein
ausgefuelltes Quadrat.

    python res/gen_icon_aureum.py

Benoetigt Pillow. Bestehende Dateien werden in ihrer vorhandenen Kantenlaenge
neu erzeugt, damit Layouts und Plattform-Manifeste unveraendert bleiben.
"""

import os
import sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# aureum-profilbild-dunkel.svg, viewBox 0 0 64 64
BG_DUNKEL = (0x08, 0x0F, 0x1C, 255)
RING_HELL = (0xF0, 0xF2, 0xF5, 255)
GOLD = (0xC9, 0xA2, 0x27, 255)
# Die Marke sitzt im Profilbild auf 86 %, damit zum Beschnittrand Luft bleibt.
SCALE_KACHEL = 0.86
VB = 64.0
SS = 8  # Supersampling


def render(size, bg=None, ring=RING_HELL, dot=GOLD, scale=SCALE_KACHEL):
    """Zeichnet die Marke zentriert als RGBA-Bild der Kantenlaenge `size`.

    bg    - Vollflaechenhintergrund, oder None fuer transparent
    ring  - Farbe von Ring und Querstrichen
    dot   - Fuellung des Kontaktpunkts
    scale - Groesse der Marke relativ zur 64er-Flaeche
    """
    n = int(size * SS)
    img = Image.new("RGBA", (n, n), bg if bg else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    u = n / VB          # eine SVG-Einheit in Pixeln
    c = n / 2.0         # Mittelpunkt
    stroke = max(1, round(3 * scale * u))

    def box(r):
        # SVG legt den Strich mittig auf den Pfad, Pillow zeichnet ihn nach innen.
        # Deshalb den Radius um eine halbe Strichbreite aufweiten, damit die
        # Kontur denselben Ring belegt wie in der Markendatei.
        rp = r * scale * u + stroke / 2.0
        return [c - rp, c - rp, c + rp, c + rp]

    # Aeusserer Ring (r=25.5)
    d.ellipse(box(25.5), outline=ring, width=stroke)
    # Querstriche: 10..24 und 40..54 bei y=32, also 22..8 Einheiten vom Zentrum
    for a, b in ((-22, -8), (8, 22)):
        d.line([c + a * scale * u, c, c + b * scale * u, c], fill=ring, width=stroke)
    # Kontaktpunkt (r=9)
    d.ellipse(box(9), fill=dot, outline=ring, width=stroke)

    return img.resize((int(size), int(size)), Image.LANCZOS)


def existing_size(path, default):
    full = os.path.join(ROOT, path)
    if os.path.exists(full):
        try:
            with Image.open(full) as im:
                return im.size[0]
        except Exception:
            pass
    return default


def write_png(path, size, flatten=None, **kw):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    img = render(size, **kw)
    if flatten:
        base = Image.new("RGB", img.size, flatten)
        base.paste(img, mask=img.split()[3])
        img = base
    img.save(full)
    return path, f"{size}x{size}"


def write_ico(path, sizes, **kw):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    render(max(sizes), **kw).save(full, format="ICO", sizes=[(s, s) for s in sizes])
    return path, ",".join(str(s) for s in sizes)


def main():
    kachel = dict(bg=BG_DUNKEL)                       # App-Icon: Vollflaeche
    done = []

    # --- Windows -----------------------------------------------------------
    # Taskleiste und Fenstersymbol (Runner.rc: IDI_APP_ICON)
    done.append(write_ico("flutter/windows/runner/resources/app_icon.ico",
                          [16, 24, 32, 48, 64, 128, 256], **kachel))
    # Tray. Vollflaeche mit Absicht: Windows faerbt Tray-Icons nicht um, eine
    # transparente Marke waere je nach Hell-/Dunkelmodus unsichtbar.
    done.append(write_ico("res/tray-icon.ico", [16, 20, 24, 32, 48], **kachel))
    # Installer, Verknuepfung, Deinstallationseintrag
    done.append(write_ico("res/icon.ico", [16, 32, 48, 64, 128, 256], **kachel))
    # get_custom_icon() sucht data\flutter_assets\assets\icon.ico
    done.append(write_ico("flutter/assets/icon.ico", [16, 32, 48, 64, 128, 256], **kachel))

    # --- Linux / allgemein -------------------------------------------------
    for p, dflt in (("res/icon.png", 1024), ("res/32x32.png", 32),
                    ("res/64x64.png", 64), ("res/128x128.png", 128),
                    ("res/128x128@2x.png", 256)):
        done.append(write_png(p, existing_size(p, dflt), **kachel))

    # --- macOS -------------------------------------------------------------
    done.append(write_png("res/mac-icon.png", existing_size("res/mac-icon.png", 1024), **kachel))
    # Tray-Vorlagen: macOS wertet nur die Alphamaske aus und faerbt selbst ein.
    # Hier darf keine Vollflaeche hin, sonst ist die Maske ein Quadrat.
    done.append(write_png("res/mac-tray-dark-x2.png",
                          existing_size("res/mac-tray-dark-x2.png", 60),
                          bg=None, ring=(0, 0, 0, 255), dot=(0, 0, 0, 255), scale=1.0))
    done.append(write_png("res/mac-tray-light-x2.png",
                          existing_size("res/mac-tray-light-x2.png", 48),
                          bg=None, ring=(255, 255, 255, 255), dot=(255, 255, 255, 255), scale=1.0))
    try:
        render(1024, **kachel).save(os.path.join(ROOT, "flutter/macos/Runner/AppIcon.icns"),
                                    format="ICNS")
        done.append(("flutter/macos/Runner/AppIcon.icns", "icns"))
    except Exception as e:
        print(f"  ! AppIcon.icns nicht erzeugt: {e}", file=sys.stderr)

    # --- Android -----------------------------------------------------------
    for dens in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        base = f"flutter/android/app/src/main/res/mipmap-{dens}"
        # Alt-Icons vor API 26: Vollflaeche
        for name in ("ic_launcher.png", "ic_launcher_round.png"):
            p = f"{base}/{name}"
            if os.path.exists(os.path.join(ROOT, p)):
                done.append(write_png(p, existing_size(p, 48), **kachel))
        # Adaptives Icon: Hintergrund kommt aus ic_launcher_background.xml,
        # der Vordergrund muss transparent bleiben und in der Sicherheitszone
        # sitzen. Dient zugleich als monochrome-Ebene, daher zaehlt das Alpha.
        p = f"{base}/ic_launcher_foreground.png"
        if os.path.exists(os.path.join(ROOT, p)):
            done.append(write_png(p, existing_size(p, 108), bg=None, scale=0.56))
        # Statusleiste: Android nutzt ausschliesslich die Alphamaske
        p = f"{base}/ic_stat_logo.png"
        if os.path.exists(os.path.join(ROOT, p)):
            done.append(write_png(p, existing_size(p, 24), bg=None,
                                  ring=(255, 255, 255, 255), dot=(255, 255, 255, 255),
                                  scale=1.0))

    # --- iOS ---------------------------------------------------------------
    ios = "flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset"
    ios_dir = os.path.join(ROOT, ios)
    if os.path.isdir(ios_dir):
        for name in sorted(os.listdir(ios_dir)):
            if name.endswith(".png"):
                p = f"{ios}/{name}"
                # App-Store-Icons duerfen keinen Alphakanal haben
                done.append(write_png(p, existing_size(p, 60),
                                      flatten=BG_DUNKEL[:3], **kachel))

    # --- Store-Metadaten ---------------------------------------------------
    p = "fastlane/metadata/android/en-US/images/icon.png"
    if os.path.exists(os.path.join(ROOT, p)):
        done.append(write_png(p, existing_size(p, 512), **kachel))

    for path, info in done:
        print(f"  {path}  [{info}]")
    print(f"\n{len(done)} Dateien geschrieben.")


if __name__ == "__main__":
    main()
