# mint-diktat

Diktieren per Tastenkürzel in jedes Programm: aufnehmen, von Google Gemini in sauberen Text umwandeln lassen, an der
Schreibmarke einfügen. Auf Wunsch gleich auf Englisch oder als Frage an eine KI. Kein Hintergrunddienst.

## Bedienung

`Super+Leertaste` startet die Aufnahme und öffnet ein kleines Fenster:

| Taste | Wirkung |
|---|---|
| Leertaste | Pause / weiter |
| Enter | deutschen Text einfügen |
| E | englische Übersetzung einfügen |
| T | als Frage an Claude Code in einem Terminal schicken |
| c / g (klein) | Claude / Gemini antwortet, die Antwort wird eingefügt |
| C / G (groß, mit Umschalt) | Claude / Gemini antwortet, die Antwort erscheint in einem Fenster und liegt im Clipboard |
| Esc | abbrechen |

## Einrichten

Für Linux Mint / Ubuntu mit X11. Als normaler Benutzer, ohne sudo:

```bash
git clone https://github.com/panjamo/mint-diktat.git
cd mint-diktat
./install.sh --pruefen   # zeigt nur, was fehlt
./install.sh             # richtet ein
```

Das Skript fragt, bevor es Pakete installiert, und lässt sich beliebig oft ausführen. Vorhandene andere Dateien
legt es als `.vorher` beiseite. Was von Hand zu tun bleibt, steht am Ende der Ausgabe.

`Super+Leertaste` wechselt in Cinnamon ab Werk das Tastaturlayout. Das Skript fragt, ob es die Kombination dafür freigeben darf.

Außerdem nötig:

- `keyring-secret` aus dem Repo [mint-werkzeuge](https://github.com/panjamo/mint-werkzeuge) (dort `./install.sh system`)
- ein [Gemini-Schlüssel](https://aistudio.google.com/apikey), abgelegt mit `keyring-secret store gemini-api 'Gemini API'`
- für T und C: Claude Code

## Anpassen

In `config/` (verknüpft nach `~/.config/diktat/`) stehen die Prompts `deutsch.txt`, `englisch.txt`, `antwort.txt` und in
`config.json` die Gemini-Modelle. Ist ein Modell überlastet, dort ein anderes eintragen.

Die Aufnahme geht zur Umwandlung an Google.

Installiert werden Verknüpfungen in dieses Repo: Den Ordner also behalten und Änderungen hier machen, sie wirken sofort.

## Lizenz

[MIT](LICENSE)

---

Entstanden mit [Claude Code](https://claude.com/claude-code). `einrichten.sh` enthält die Funktionen von `install.sh` und ist in allen
meinen Repos gleich.
