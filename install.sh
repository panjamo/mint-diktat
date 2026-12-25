#!/bin/bash
# Richtet dieses Repo auf dem Rechner ein. --pruefen zeigt nur, was fehlt. Siehe README.md.
set -uo pipefail
REPO="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
. "$REPO/einrichten.sh"
optionen "$@"

pakete python3-gi gir1.2-gtk-3.0 gir1.2-gdkpixbuf-2.0 xdotool xclip x11-utils ffmpeg pulseaudio-utils
programm keyring-secret "aus dem Repo linux-werkzeuge: ./install.sh system"
programm claude "https://claude.com/claude-code, nur für die Tasten T und C"
ordner "$REPO"
for f in "$REPO"/config/*.* "$REPO"/config/icons/*; do verknuepfe "$f" "$HOME/.config/diktat/${f#"$REPO"/config/}"; done
kuerzel Diktat "$BIN/diktat.py" '<Super>v'
von_hand "Gemini-Schlüssel (https://aistudio.google.com/apikey) in den Schlüsselbund legen; der Befehl wartet auf die Eingabe: keyring-secret store gemini-api 'Gemini API'"
fertig
