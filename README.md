# diktat

Diktieren per Tastenkürzel: aufnehmen, von Gemini transkribieren lassen, an der Schreibmarke einfügen. Kein Hintergrunddienst.

`Super+V` startet die Aufnahme. Im Fenster: Leertaste Pause, Enter Deutsch, E Englisch, T Frage an Claude Code im Terminal,
C/G Antwort von Claude/Gemini einfügen, Esc abbrechen.

Braucht X11, `keyring-secret` aus dem Repo `linux-werkzeuge` (`./install.sh system`) und einen Gemini-Schlüssel im
Schlüsselbund (Dienst `gemini-api`). Für T und C außerdem Claude Code.

## Einrichten

```
./install.sh --pruefen   # zeigt nur, was fehlt
./install.sh             # richtet ein, fragt vor sudo und vor dem Einschalten von Timern
```

Beliebig oft ausführbar. Vorhandene andere Dateien werden als `.vorher` beiseitegelegt. Passwörter und Schlüssel
sind nie im Repo; was von Hand nötig ist, steht am Ende der Ausgabe. `einrichten.sh` enthält die gemeinsamen
Funktionen und ist in allen Repos gleich.

## Aufbau

- `bin/` → `~/.local/bin/`
- `config/` → `~/.config/diktat/`: Prompts, Modellnamen (`config.json`), Symbole

Änderungen immer hier machen, nicht die Verknüpfungen ersetzen (z. B. mit `sed -i`). Sie wirken sofort.
`.desktop`-Dateien sind Vorlagen (`@HOME@`): nach Änderungen `./install.sh` ausführen.

## Geschichte

Entstanden mit Claude Code. Die Commits vor dem 25.12.2026 sind nachträglich aus alten Sessions wiederhergestellt; Zwischenstände innerhalb weniger Minuten sind zusammengefasst. Ersetzt Vocalinux, dessen lokale Erkennung für den Rechner zu langsam war.
