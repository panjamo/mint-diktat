#!/usr/bin/python3
"""Diktieren per Kürzel: aufnehmen, von Gemini transkribieren lassen, einfügen.

Leertaste = Pause/weiter, Enter = deutscher Text, E = englische Übersetzung,
T = Frage an Claude Code im Terminal, c/g = Claude/Gemini schreibt, Antwort wird eingefügt,
C/G (groß) = Antwort nur in einem Fenster anzeigen und ins Clipboard legen, Esc = abbrechen.
Prompts und Modell: ~/.config/diktat/   API-Key: Schlüsselbund, Dienst "gemini-api"
Kein Hintergrunddienst; das Programm endet nach jedem Diktat.
"""
import base64
import fcntl
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config/diktat")
API = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
RATE = 16000
BYTES_PER_SEC = RATE * 2
TERMINALS = ("gnome-terminal", "xterm", "kitty", "alacritty", "tilix", "terminator")
# Symbol: Datei in ~/.config/diktat/icons oder Name aus dem Icon-Thema
TASTEN = (
    ("media-playback-pause", "Leertaste", "Pause / weiter"),
    ("deutsch.svg", "Enter", "Deutsch einfügen"),
    ("englisch.svg", "E", "Englisch einfügen"),
    ("utilities-terminal", "T", "Claude im Terminal fragen"),
    ("claude.svg", "c", "Antwort von Claude einfügen"),
    ("claude.svg", "C  (Umschalt)", "Antwort von Claude anzeigen"),
    ("gemini.svg", "g", "Antwort von Gemini einfügen"),
    ("gemini.svg", "G  (Umschalt)", "Antwort von Gemini anzeigen"),
    ("process-stop", "Esc", "Abbrechen"),
)
ICON_SIZE = 20


class DiktatFehler(Exception):
    """Fehler mit einer Meldung, die so im Fenster angezeigt wird."""


def xdotool(*args):
    r = subprocess.run(["xdotool", *args], capture_output=True, text=True, timeout=5)
    return r.stdout.strip() if r.returncode == 0 else ""


def window_class(window):
    r = subprocess.run(["xprop", "-id", window, "WM_CLASS"], capture_output=True, text=True, timeout=5)
    return r.stdout.partition("= ")[2].replace('"', "").strip().lower()


def notify(text):
    subprocess.run(["notify-send", "-i", "audio-input-microphone", "Diktat", text])


def api_key():
    r = subprocess.run(
        [os.path.join(HOME, ".local/bin/keyring-secret"), "lookup", "gemini-api"],
        capture_output=True, text=True,
    )
    if r.returncode != 0 or not r.stdout.strip():
        raise DiktatFehler("Kein Gemini-API-Key im Schlüsselbund.")
    return r.stdout.strip()


def compress(pcm):
    r = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1",
         "-i", "pipe:0", "-c:a", "libopus", "-b:a", "32k", "-f", "ogg", "pipe:1"],
        input=pcm, capture_output=True,
    )
    if r.returncode != 0:
        raise DiktatFehler("Aufnahme konnte nicht umgewandelt werden (ffmpeg).")
    return r.stdout


def config(name):
    """Wert aus config.json oder Inhalt einer Prompt-Datei aus ~/.config/diktat."""
    try:
        if name.endswith(".txt"):
            with open(os.path.join(CONF, name), encoding="utf-8") as f:
                return f.read()
        with open(os.path.join(CONF, "config.json"), encoding="utf-8") as f:
            return json.load(f)[name]
    except (OSError, ValueError, KeyError) as e:
        raise DiktatFehler(f"Konfiguration in ~/.config/diktat fehlerhaft: {e}")


def gemini(model, prompt, part, timeout=60):
    """Ein Aufruf an Gemini; bei Überlastung (503) wird einmal nachgefasst."""
    body = {
        "systemInstruction": {"parts": [{"text": prompt}]},
        "contents": [{"role": "user", "parts": [part]}],
    }
    req = urllib.request.Request(
        API.format(model), data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key()},
    )
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as e:
            try:
                detail = json.load(e)["error"]["message"]
            except Exception:
                detail = e.reason
            if e.code == 503 and attempt == 1:
                time.sleep(3)
                continue
            if e.code == 503:
                raise DiktatFehler(f"Gemini ({model}) ist gerade überlastet. Gleich nochmal versuchen.")
            if e.code == 429:
                raise DiktatFehler(f"Kostenloses Limit für {model} erreicht. Später nochmal versuchen.")
            raise DiktatFehler(f"Gemini meldet Fehler {e.code}: {str(detail)[:200]}")
        except (OSError, ValueError) as e:
            raise DiktatFehler(f"Gemini nicht erreichbar: {getattr(e, 'reason', e)}")
    parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()


def transcribe(pcm, prompt_name):
    """Schickt die Aufnahme mit dem Prompt an Gemini und gibt den Text zurück."""
    audio = base64.b64encode(compress(pcm)).decode()
    text = gemini(config("modell"), config(prompt_name + ".txt"),
                  {"inlineData": {"mimeType": "audio/ogg", "data": audio}})
    if not text or text == "KEIN_TEXT":
        raise DiktatFehler("Keine Sprache erkannt.")
    return text


def gemini_answer(text):
    """Diktat an das bessere Gemini-Modell schicken und die Antwort zurückgeben."""
    answer = gemini(config("antwort_modell"), config("antwort.txt"), {"text": text}, timeout=180)
    if not answer:
        raise DiktatFehler("Gemini hat keine Antwort geliefert.")
    return answer


def to_clipboard(text):
    subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode(),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)


def paste(text, window):
    """Text ins Clipboard legen und in das vorher aktive Fenster einfügen."""
    text += " "  # damit das nächste Diktat direkt anschließen kann
    to_clipboard(text)
    cls = window_class(window) if window else ""
    if cls and not cls.startswith("nemo-desktop"):
        xdotool("windowactivate", "--sync", window)
        if xdotool("getactivewindow") == window:
            time.sleep(0.15)
            keys = "ctrl+shift+v" if cls.startswith(TERMINALS) else "ctrl+v"
            xdotool("key", "--clearmodifiers", keys)
            return
    notify("Text liegt im Clipboard.")


def claude_answer(text):
    """Diktat an Claude schicken (nur Text, nichts gespeichert) und die Antwort zurückgeben."""
    prompt = config("antwort.txt")
    try:
        r = subprocess.run(
            [os.path.join(HOME, ".local/bin/claude"), "-p", "--no-session-persistence",
             "--tools", "", "--strict-mcp-config", "--system-prompt", prompt, "--", text],
            capture_output=True, text=True, timeout=180, cwd="/tmp",
            env={**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"},
        )
    except subprocess.TimeoutExpired:
        raise DiktatFehler("Claude hat nicht innerhalb von 3 Minuten geantwortet.")
    answer = r.stdout.strip()
    if r.returncode != 0 or not answer:
        detail = (r.stderr or r.stdout).strip()[:200]
        raise DiktatFehler(f"Claude meldet Fehler: {detail or 'keine Antwort'}")
    return answer


def ask_claude(text):
    to_clipboard(text)
    subprocess.Popen(
        ["gnome-terminal", "--title=Claude Code", "--working-directory=" + HOME, "--",
         "bash", "-lc", '"$HOME/.local/bin/claude" -- "$1"; exec bash', "claude", text],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def focus(window):
    """Cinnamon gibt neuen Fenstern aus Kürzeln nicht immer den Fokus."""
    subprocess.Popen(["xdotool", "windowactivate", str(window.get_window().get_xid())],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return False


def show_answer(text):
    """Antwort ins Clipboard legen und in einem eigenen Fenster anzeigen, nichts einfügen."""
    to_clipboard(text)
    win = Gtk.Window(title="Diktat: Antwort (liegt im Clipboard)")
    win.set_default_size(640, 400)
    win.set_position(Gtk.WindowPosition.CENTER)
    win.set_keep_above(True)
    view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                        left_margin=12, right_margin=12, top_margin=12, bottom_margin=12)
    view.get_buffer().set_text(text)
    scroll = Gtk.ScrolledWindow(shadow_type=Gtk.ShadowType.IN)
    scroll.add(view)
    button = Gtk.Button(label="Schließen (Esc)", halign=Gtk.Align.END)
    button.connect("clicked", lambda *_: win.destroy())
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=12)
    box.pack_start(scroll, True, True, 0)
    box.pack_start(button, False, False, 0)
    win.add(box)

    def on_key(_w, event):
        if event.keyval == Gdk.KEY_Escape:
            win.destroy()
            return True
        return False

    win.connect("key-press-event", on_key)
    win.connect("map-event", lambda *_: focus(win))
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    view.grab_focus()
    Gtk.main()


class Recorder:
    """Nimmt mit parecord auf; nach einer Pause wird einfach angehängt."""

    def __init__(self):
        self.pcm = bytearray()
        self.proc = None
        self.reader = None

    def start(self):
        self.proc = subprocess.Popen(
            ["parecord", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1",
             "--latency-msec=50", "--client-name=Diktat"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        self.reader = threading.Thread(target=self._read, args=(self.proc,), daemon=True)
        self.reader.start()

    def _read(self, proc):
        while chunk := proc.stdout.read1(4096):
            self.pcm += chunk

    def stop(self):
        if self.proc:
            self.proc.terminate()
            self.reader.join(timeout=2)
            self.proc.wait()
            self.proc = None
            if len(self.pcm) % 2:  # nur ganze 16-Bit-Werte behalten
                self.pcm.pop()

    @property
    def running(self):
        return self.proc is not None and self.proc.poll() is None

    @property
    def seconds(self):
        return len(self.pcm) / BYTES_PER_SEC


class Window(Gtk.Window):
    def __init__(self, target):
        super().__init__(title="Diktat")
        self.target = target
        self.rec = Recorder()
        self.busy = False
        self.closed = False
        self.error = ""
        self.result = None  # (Funktion, Argumente), läuft nach dem Schließen

        self.set_keep_above(True)
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_skip_taskbar_hint(True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=20)
        self.status = Gtk.Label()
        self.message = Gtk.Label(wrap=True, max_width_chars=60)
        self.message.set_no_show_all(True)
        box.add(self.status)
        box.add(self.message)
        grid = Gtk.Grid(column_spacing=12, row_spacing=6, halign=Gtk.Align.CENTER)
        for row, (icon, key, text) in enumerate(TASTEN):
            grid.attach(self.icon(icon), 0, row, 1, 1)
            label = Gtk.Label(xalign=0)
            label.set_markup(f"<b>{key}</b>")
            grid.attach(label, 1, row, 1, 1)
            grid.attach(Gtk.Label(label=text, xalign=0), 2, row, 1, 1)
        box.add(grid)
        self.add(box)
        self.connect("key-press-event", self.on_key)
        self.connect("destroy", self.on_destroy)
        self.connect("map-event", self.on_map)

        self.rec.start()
        self.update()
        GLib.timeout_add(200, self.update)

    @staticmethod
    def icon(name):
        """Kleines Symbol; fehlt die Datei, bleibt der Platz einfach leer."""
        if not name.endswith(".svg"):
            return Gtk.Image.new_from_icon_name(name, Gtk.IconSize.LARGE_TOOLBAR)
        try:
            pix = GdkPixbuf.Pixbuf.new_from_file_at_size(
                os.path.join(CONF, "icons", name), ICON_SIZE, ICON_SIZE)
            return Gtk.Image.new_from_pixbuf(pix)
        except GLib.Error:
            return Gtk.Image()

    def on_map(self, *_):
        return focus(self)

    def update(self):
        if self.closed:
            return False
        s = int(self.rec.seconds)
        if self.busy:
            state = self.busy
        elif self.rec.running:
            state = f"<span foreground='#e01b24'>●</span> Aufnahme  {s // 60}:{s % 60:02d}"
        elif self.rec.proc:
            self.rec.stop()
            self.error = "Das Mikrofon liefert nichts (parecord wurde beendet)."
            state = "Aufnahme gestoppt"
        else:
            state = f"❚❚ Pause  {s // 60}:{s % 60:02d}"
        self.status.set_markup(f"<span size='x-large'>{state}</span>")
        self.message.set_text(self.error)
        self.message.set_visible(bool(self.error))
        return True

    def on_key(self, _w, event):
        key = Gdk.keyval_name(event.keyval)
        if key == "Escape":
            self.destroy()
        elif self.busy or event.state & (Gdk.ModifierType.SUPER_MASK | Gdk.ModifierType.MOD4_MASK):
            pass
        elif key == "space":
            self.error = ""
            if self.rec.proc:
                self.rec.stop()
            else:
                self.rec.start()
        elif key in ("Return", "KP_Enter"):
            self.send("deutsch", paste)
        elif key in ("e", "E"):
            self.send("englisch", paste)
        elif key in ("t", "T"):
            self.send("deutsch", ask_claude)
        elif key in ("c", "C"):
            self.send("deutsch", paste if key == "c" else show_answer, answer=claude_answer)
        elif key in ("g", "G"):
            self.send("deutsch", paste if key == "g" else show_answer, answer=gemini_answer)
        self.update()
        return True

    def send(self, prompt_name, action, answer=None):
        self.rec.stop()
        if self.rec.seconds < 0.5:
            self.error = "Aufnahme zu kurz. Leertaste drücken und weitersprechen."
            return
        self.error = ""
        self.busy = "⏳ Wird transkribiert …"
        pcm = bytes(self.rec.pcm)

        def work():
            try:
                text, err = transcribe(pcm, prompt_name), ""
                if answer:
                    who = "Claude" if answer is claude_answer else "Gemini"
                    GLib.idle_add(self.set_busy, f"⏳ {who} schreibt …")
                    text = answer(text)
            except DiktatFehler as e:
                text, err = "", str(e)
            except Exception as e:
                text, err = "", f"Unerwarteter Fehler: {e}"
            GLib.idle_add(self.done, text, err, action)

        threading.Thread(target=work, daemon=True).start()

    def set_busy(self, state):
        if not self.closed:
            self.busy = state
            self.update()
        return False

    def done(self, text, err, action):
        if self.closed:
            return False
        self.busy = False
        if err:
            self.error = err + "\nDie Aufnahme ist noch da: Enter, E, T, C oder G versucht es nochmal."
            self.update()
        else:
            self.result = (action, (text, self.target) if action is paste else (text,))
            self.destroy()
        return False

    def on_destroy(self, *_):
        self.closed = True
        self.rec.stop()
        Gtk.main_quit()


def main():
    lock = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "diktat.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(0)  # läuft schon
    win = Window(xdotool("getactivewindow"))
    win.show_all()
    Gtk.main()
    if win.result:
        Gdk.Display.get_default().sync()  # Fenster ist wirklich zu
        lock.close()  # neues Diktat geht auch, solange die Antwort noch angezeigt wird
        func, args = win.result
        func(*args)


if __name__ == "__main__":
    main()
