#!/usr/bin/env python3
"""Setzt unseren Vermittlungsserver in den Client-Build ein.

Laeuft im Bauvorgang, bevor kompiliert wird. Aendert nur den ausgecheckten
Arbeitsstand des Submoduls libs/hbb_common, nichts wird zurueckgeschrieben.
"""
import pathlib
import re
import sys

HOST = "fernwartung.aureum-tech.com"
KEY = "BR5scCxlMyU772URUx2PmCHwas2jiBN7eSXhsMTJgTE="

datei = pathlib.Path("libs/hbb_common/src/config.rs")
if not datei.exists():
    sys.exit(f"FEHLER: {datei} fehlt. Wurde mit submodules ausgecheckt?")

quelle = datei.read_text(encoding="utf-8")
ersetzungen = [
    (r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];',
     f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{HOST}"];'),
    (r'pub const RS_PUB_KEY: &str = "[^"]*";',
     f'pub const RS_PUB_KEY: &str = "{KEY}";'),
    # RENDEZVOUS_SERVERS ist nur das letzte Glied der Kette. Mehrere Stellen fragen
    # stattdessen get_custom_rendezvous_server(), und das liest die Konstante nie --
    # es kennt nur die Exe-Namens-Lizenz, die Option "custom-rendezvous-server" und
    # PROD_RENDEZVOUS_SERVER. Blieb das leer, galt der Client als Public-Server-Client:
    # der API-Server fiel auf https://admin.rustdesk.com zurueck (Anmeldung und
    # Adressbuch haetten Zugangsdaten und Geraete-ID dorthin geschickt), Bildqualitaet
    # und Bildrate wurden bei Relay-Sitzungen gedeckelt, und im Hauptfenster stand
    # dauerhaft die Aufforderung, einen eigenen Server einzurichten.
    (r'pub static ref PROD_RENDEZVOUS_SERVER: RwLock<String> = RwLock::new\("[^"]*"\.to_owned\(\)\);',
     f'pub static ref PROD_RENDEZVOUS_SERVER: RwLock<String> = RwLock::new("{HOST}".to_owned());'),
]

neu = quelle
for muster, ersatz in ersetzungen:
    neu, treffer = re.subn(muster, ersatz, neu)
    if treffer != 1:
        sys.exit(f"FEHLER: Muster {treffer}x statt genau 1x getroffen.\n  {muster}\n"
                 "Wahrscheinlich hat sich der Quelltext oben geaendert. "
                 "Nicht ueberspringen, sondern das Muster anpassen.")

datei.write_text(neu, encoding="utf-8")

kontrolle = datei.read_text(encoding="utf-8")
for erwartet in (f'&["{HOST}"]', f'"{KEY}"', f'RwLock::new("{HOST}".to_owned())'):
    if erwartet not in kontrolle:
        sys.exit(f"FEHLER: {erwartet} steht nach dem Schreiben nicht in der Datei.")
for verboten in ("rs-ny.rustdesk.com", "OeVuKk5nlHiXp"):
    if verboten in kontrolle:
        sys.exit(f"FEHLER: Standardserver steht noch drin ({verboten}).")

print(f"OK: {HOST} als Konstante und als PROD_RENDEZVOUS_SERVER eingetragen, "
      "oeffentlicher Schluessel gesetzt.")
