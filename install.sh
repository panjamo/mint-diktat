#!/bin/bash
# Richtet dieses Repo auf dem Rechner ein. --pruefen zeigt nur, was fehlt. Siehe README.md.
set -uo pipefail
REPO="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
. "$REPO/einrichten.sh"
optionen "$@"

pakete python3-gi gir1.2-gtk-3.0 gir1.2-gdkpixbuf-2.0 xdotool xclip x11-utils ffmpeg pulseaudio-utils
programm keyring-secret "aus dem Repo mint-werkzeuge: ./install.sh system"
programm claude "https://claude.com/claude-code, nur für die Tasten T und C"
ordner "$REPO"
for f in "$REPO"/config/*.* "$REPO"/config/icons/*; do verknuepfe "$f" "$HOME/.config/diktat/${f#"$REPO"/config/}"; done
# Super+Leertaste wechselt in Cinnamon ab Werk das Tastaturlayout und muss dafür frei sein
layout=$(gsettings get $KB.wm switch-input-source 2>/dev/null)
if [[ $layout == *"'<Super>space'"* ]]; then
    offen "Super+Leertaste ist noch mit dem Wechsel des Tastaturlayouts belegt"
    if [ -z "$PRUEFEN" ] && frage "  Für das Diktat freigeben?"; then
        gsettings set $KB.wm switch-input-source "['XF86Keyboard']"; layout=''
    fi
fi
if [ -z "$PRUEFEN" ] && [[ $layout == *"'<Super>space'"* ]]; then
    von_hand "Tastenkürzel „Diktat“ → $BIN/diktat.py auf eine freie Kombination legen"
else
    kuerzel Diktat "$BIN/diktat.py" '<Super>space'
fi
von_hand "Gemini-Schlüssel (https://aistudio.google.com/apikey) in den Schlüsselbund legen; der Befehl wartet auf die Eingabe: keyring-secret store gemini-api 'Gemini API'"
fertig
