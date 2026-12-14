#!/usr/bin/env python3
"""NEXORA Assistant - a desktop assistant that talks to a provider you own.

Design rules this file follows:

* No model ships inside the ISO. The assistant is a client.
* It talks to Ollama on localhost if Ollama is running, and to an
  OpenAI-compatible endpoint if the user configures one with their own key.
* If neither is available it says so, in the interface, in words. It never fails
  silently and never pretends to answer.
* The API key never goes into the repository. It is stored in the system keyring
  when secret-tool is available, otherwise in a 0600 file the settings dialog
  warns about.

The provider client is separated from the GTK code so it can be tested headlessly
(tests/test-assistant-client.sh).
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request

CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "nexora")
CONFIG_PATH = os.path.join(CONFIG_DIR, "assistant.json")
KEYRING_ATTR = ("nexora", "cloud-api-key")
DEFAULT_CONFIG = {
    "provider": "auto",
    "ollama_url": "http://localhost:11434",
    "ollama_model": "",
    "cloud_url": "https://api.openai.com/v1",
    "cloud_model": "gpt-4o-mini",
}
SYSTEM_PROMPT = (
    "أنت مساعد نكسورا، مساعد سطح مكتب عربي. أجب بالعربية بإيجاز ووضوح، "
    "وإن سُئلت بالإنجليزية فأجب بالإنجليزية. لا تخترع معلومات."
)


class ProviderError(Exception):
    """Something the user needs to read, in their language."""


# --------------------------------------------------------------------------
# configuration
# --------------------------------------------------------------------------
def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as fh:
            cfg.update(json.load(fh))
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    os.makedirs(CONFIG_DIR, mode=0o700, exist_ok=True)
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, CONFIG_PATH)


def keyring_available():
    return shutil.which("secret-tool") is not None


def store_api_key(key):
    if keyring_available():
        proc = subprocess.run(
            ["secret-tool", "store", "--label", "NEXORA assistant",
             KEYRING_ATTR[0], KEYRING_ATTR[1]],
            input=key, text=True, capture_output=True, timeout=15,
        )
        return proc.returncode == 0
    return False


def load_api_key(cfg):
    if keyring_available():
        proc = subprocess.run(
            ["secret-tool", "lookup", KEYRING_ATTR[0], KEYRING_ATTR[1]],
            capture_output=True, text=True, timeout=15,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    return cfg.get("api_key", "")


# --------------------------------------------------------------------------
# provider client (no GTK here, so it can be tested on its own)
# --------------------------------------------------------------------------
def _request(url, payload=None, headers=None, timeout=10):
    data = None
    hdrs = {"Content-Type": "application/json", "User-Agent": "NEXORA-assistant/0.2"}
    if headers:
        hdrs.update(headers)
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=hdrs,
                                 method="POST" if data else "GET")
    return urllib.request.urlopen(req, timeout=timeout)


def http_json(url, timeout=5):
    with _request(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def ollama_models(base_url):
    """Return the model names Ollama reports, or raise ProviderError."""
    base = base_url.rstrip("/")
    try:
        data = http_json(base + "/api/tags", timeout=4)
    except urllib.error.URLError as exc:
        raise ProviderError(
            "تعذّر الوصول إلى Ollama على %s (%s). تأكد أنه يعمل: ollama serve"
            % (base, getattr(exc, "reason", exc))
        ) from exc
    except (ValueError, OSError) as exc:
        raise ProviderError("رد غير مفهوم من Ollama: %s" % exc) from exc
    models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
    return models


def ollama_chat(base_url, model, messages, on_token):
    """Stream a reply from Ollama. Returns the full text."""
    base = base_url.rstrip("/")
    payload = {"model": model, "messages": messages, "stream": True}
    parts = []
    try:
        with _request(base + "/api/chat", payload, timeout=120) as resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except ValueError:
                    continue
                if chunk.get("error"):
                    raise ProviderError("Ollama: %s" % chunk["error"])
                piece = (chunk.get("message") or {}).get("content", "")
                if piece:
                    parts.append(piece)
                    on_token(piece)
                if chunk.get("done"):
                    break
    except urllib.error.HTTPError as exc:
        raise ProviderError("Ollama رفض الطلب (HTTP %s). هل الموديل %s مثبّت؟"
                            % (exc.code, model)) from exc
    except urllib.error.URLError as exc:
        raise ProviderError("انقطع الاتصال بـ Ollama: %s"
                            % getattr(exc, "reason", exc)) from exc
    return "".join(parts)


def openai_chat(base_url, model, api_key, messages, on_token):
    """Stream a reply from an OpenAI-compatible endpoint. Returns the full text."""
    base = base_url.rstrip("/")
    if not api_key:
        raise ProviderError("لا يوجد مفتاح API محفوظ لهذا المزود. أضفه من الإعدادات.")
    payload = {"model": model, "messages": messages, "stream": True}
    headers = {"Authorization": "Bearer " + api_key}
    parts = []
    try:
        with _request(base + "/chat/completions", payload, headers, timeout=120) as resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except ValueError:
                    continue
                choices = chunk.get("choices") or [{}]
                piece = (choices[0].get("delta") or {}).get("content") or ""
                if piece:
                    parts.append(piece)
                    on_token(piece)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:200]
        except OSError:
            pass
        raise ProviderError("المزود رفض الطلب (HTTP %s). %s" % (exc.code, detail)) from exc
    except urllib.error.URLError as exc:
        raise ProviderError("تعذّر الوصول إلى المزود: %s"
                            % getattr(exc, "reason", exc)) from exc
    return "".join(parts)


def probe(cfg):
    """Work out what this machine can actually talk to, right now.

    Returns (provider, detail, models); provider is "ollama", "cloud" or "none".
    """
    want = cfg.get("provider", "auto")
    ollama_problem = "تم تعطيل Ollama من الإعدادات"
    if want in ("auto", "ollama"):
        try:
            models = ollama_models(cfg["ollama_url"])
            return "ollama", cfg["ollama_url"], models
        except ProviderError as exc:
            if want == "ollama":
                raise
            ollama_problem = str(exc)
    key = load_api_key(cfg)
    if want in ("auto", "cloud") and cfg.get("cloud_url") and key:
        return "cloud", cfg["cloud_url"], [cfg.get("cloud_model", "")]
    return "none", ollama_problem, []


# --------------------------------------------------------------------------
# GTK interface
# --------------------------------------------------------------------------
STRINGS = {
    "ar": {
        "title": "مساعد نكسورا",
        "placeholder": "اكتب سؤالك…",
        "send": "إرسال",
        "settings": "الإعدادات",
        "clear": "محادثة جديدة",
        "you": "أنت",
        "assistant": "نكسورا",
        "provider_ollama": "Ollama على %s — الموديل: %s",
        "provider_cloud": "مزود سحابي: %s — الموديل: %s",
        "provider_none": "لا يوجد مزود متاح: %s. افتح الإعدادات وأضف Ollama أو مفتاحًا سحابيًا.",
        "no_model": "لا يوجد موديل مثبّت في Ollama. نفّذ: ollama pull <اسم الموديل>",
        "settings_title": "إعدادات المساعد",
        "s_provider": "المزود",
        "s_auto": "تلقائي (Ollama أولًا)",
        "s_ollama": "Ollama فقط",
        "s_cloud": "مزود سحابي فقط",
        "s_ollama_url": "عنوان Ollama",
        "s_ollama_model": "موديل Ollama",
        "s_cloud_url": "عنوان المزود السحابي",
        "s_cloud_model": "الموديل السحابي",
        "s_key": "مفتاح API",
        "s_key_note": "يُحفظ في مخزن مفاتيح النظام إن وُجد، وإلا في ملف خاص بك فقط (0600).",
        "s_save": "حفظ",
        "s_cancel": "إلغاء",
        "s_saved": "تم الحفظ",
        "key_file_warning": "تحذير: مخزن مفاتيح النظام غير متاح، سيُحفظ المفتاح في ملف 0600.",
        "err_empty": "اكتب رسالة أولًا.",
    },
    "en": {
        "title": "NEXORA Assistant",
        "placeholder": "Ask something…",
        "send": "Send",
        "settings": "Settings",
        "clear": "New chat",
        "you": "You",
        "assistant": "NEXORA",
        "provider_ollama": "Ollama at %s — model: %s",
        "provider_cloud": "Cloud provider: %s — model: %s",
        "provider_none": "No provider available: %s. Open Settings and add Ollama or a cloud key.",
        "no_model": "Ollama has no model installed. Run: ollama pull <model>",
        "settings_title": "Assistant settings",
        "s_provider": "Provider",
        "s_auto": "Automatic (Ollama first)",
        "s_ollama": "Ollama only",
        "s_cloud": "Cloud provider only",
        "s_ollama_url": "Ollama URL",
        "s_ollama_model": "Ollama model",
        "s_cloud_url": "Cloud endpoint",
        "s_cloud_model": "Cloud model",
        "s_key": "API key",
        "s_key_note": "Stored in the system keyring when available, otherwise in a private 0600 file of your own.",
        "s_save": "Save",
        "s_cancel": "Cancel",
        "s_saved": "Saved",
        "key_file_warning": "Warning: no system keyring, the key will be saved in a 0600 file.",
        "err_empty": "Type a message first.",
    },
}


def ui_lang():
    return "ar" if (os.environ.get("LANG") or "").startswith("ar") else "en"


class AssistantWindow:
    def __init__(self):
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk, GLib

        self.Gtk = Gtk
        self.GLib = GLib
        self.s = STRINGS[ui_lang()]
        self.cfg = load_config()
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.busy = False
        self.provider = "none"
        self.models = []

        if ui_lang() == "ar":
            Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)

        self.win = Gtk.Window(title=self.s["title"])
        self.win.set_default_size(760, 620)
        self.win.connect("destroy", Gtk.main_quit)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.win.add(outer)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.set_border_width(10)
        if os.path.exists("/usr/share/pixmaps/nexora/nexora-logo.svg"):
            logo = Gtk.Image()
            logo.set_from_file("/usr/share/pixmaps/nexora/nexora-logo.svg")
            logo.set_pixel_size(28)
            header.pack_start(logo, False, False, 0)
        title = Gtk.Label()
        title.set_markup("<b>%s</b>" % self.s["title"])
        header.pack_start(title, False, False, 0)
        self.settings_btn = Gtk.Button(label=self.s["settings"])
        self.settings_btn.connect("clicked", self.on_settings)
        header.pack_end(self.settings_btn, False, False, 0)
        clear_btn = Gtk.Button(label=self.s["clear"])
        clear_btn.connect("clicked", self.on_clear)
        header.pack_end(clear_btn, False, False, 0)
        outer.pack_start(header, False, False, 0)

        self.banner = Gtk.Label(xalign=0)
        self.banner.set_line_wrap(True)
        self.banner.set_border_width(8)
        outer.pack_start(self.banner, False, False, 0)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.view = Gtk.TextView()
        self.view.set_editable(False)
        self.view.set_cursor_visible(False)
        self.view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.view.set_left_margin(12)
        self.view.set_right_margin(12)
        self.view.set_top_margin(8)
        self.view.set_bottom_margin(8)
        scroller.add(self.view)
        outer.pack_start(scroller, True, True, 0)

        entry_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        entry_box.set_border_width(10)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text(self.s["placeholder"])
        self.entry.connect("activate", self.on_send)
        self.send_btn = Gtk.Button(label=self.s["send"])
        self.send_btn.connect("clicked", self.on_send)
        entry_box.pack_start(self.entry, True, True, 0)
        entry_box.pack_end(self.send_btn, False, False, 0)
        outer.pack_start(entry_box, False, False, 0)

        self.refresh_provider()

    # -- helpers ----------------------------------------------------------
    def append(self, text):
        buf = self.view.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        return False

    def system_line(self, text):
        self.append("\n— %s —\n" % text)

    def refresh_provider(self):
        self.cfg = load_config()
        try:
            provider, detail, models = probe(self.cfg)
        except ProviderError as exc:
            provider, detail, models = "none", str(exc), []
        self.provider, self.models = provider, models
        if provider == "ollama":
            model = self.cfg.get("ollama_model") or (models[0] if models else "")
            self.cfg["ollama_model"] = model
            text = self.s["provider_ollama"] % (detail, model or "—")
            if not models:
                text += "\n" + self.s["no_model"]
            self.banner.set_text(text)
            self.banner.set_opacity(0.85)
        elif provider == "cloud":
            self.banner.set_text(self.s["provider_cloud"]
                                 % (detail, self.cfg.get("cloud_model", "")))
            self.banner.set_opacity(0.85)
        else:
            self.banner.set_text(self.s["provider_none"] % detail)
            self.banner.set_opacity(1.0)
        self.send_btn.set_sensitive(provider != "none")

    # -- actions ----------------------------------------------------------
    def on_clear(self, _btn):
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.view.get_buffer().set_text("")

    def on_settings(self, _btn):
        Gtk = self.Gtk
        dialog = Gtk.Dialog(title=self.s["settings_title"], transient_for=self.win)
        dialog.add_button(self.s["s_cancel"], Gtk.ResponseType.CANCEL)
        dialog.add_button(self.s["s_save"], Gtk.ResponseType.OK)
        box = dialog.get_content_area()
        box.set_spacing(6)
        box.set_border_width(12)

        grid = Gtk.Grid(column_spacing=10, row_spacing=6)
        state = {"row": 0}

        def labelled(text, widget):
            lab = Gtk.Label(label=text, xalign=0)
            grid.attach(lab, 0, state["row"], 1, 1)
            grid.attach(widget, 1, state["row"], 1, 1)
            state["row"] += 1

        combo = Gtk.ComboBoxText()
        for key, text in (("auto", self.s["s_auto"]), ("ollama", self.s["s_ollama"]),
                          ("cloud", self.s["s_cloud"])):
            combo.append(key, text)
        combo.set_active_id(self.cfg.get("provider", "auto"))
        labelled(self.s["s_provider"], combo)

        url_entry = Gtk.Entry()
        url_entry.set_text(self.cfg.get("ollama_url", ""))
        labelled(self.s["s_ollama_url"], url_entry)

        model_entry = Gtk.Entry()
        model_entry.set_text(self.cfg.get("ollama_model", ""))
        labelled(self.s["s_ollama_model"], model_entry)

        cloud_entry = Gtk.Entry()
        cloud_entry.set_text(self.cfg.get("cloud_url", ""))
        labelled(self.s["s_cloud_url"], cloud_entry)

        cloud_model_entry = Gtk.Entry()
        cloud_model_entry.set_text(self.cfg.get("cloud_model", ""))
        labelled(self.s["s_cloud_model"], cloud_model_entry)

        key_entry = Gtk.Entry()
        key_entry.set_visibility(False)
        key_entry.set_placeholder_text("sk-…")
        labelled(self.s["s_key"], key_entry)

        note = Gtk.Label(label=self.s["s_key_note"], xalign=0)
        note.set_line_wrap(True)
        note.set_opacity(0.7)
        grid.attach(note, 0, state["row"], 2, 1)
        state["row"] += 1
        if not keyring_available():
            warn = Gtk.Label(label=self.s["key_file_warning"], xalign=0)
            warn.set_line_wrap(True)
            grid.attach(warn, 0, state["row"], 2, 1)
            state["row"] += 1

        box.add(grid)
        dialog.show_all()
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            cfg = dict(self.cfg)
            cfg["provider"] = combo.get_active_id() or "auto"
            cfg["ollama_url"] = url_entry.get_text().strip() or DEFAULT_CONFIG["ollama_url"]
            cfg["ollama_model"] = model_entry.get_text().strip()
            cfg["cloud_url"] = cloud_entry.get_text().strip()
            cfg["cloud_model"] = cloud_model_entry.get_text().strip()
            key = key_entry.get_text().strip()
            if key and not store_api_key(key):
                cfg["api_key"] = key
            save_config(cfg)
            self.system_line(self.s["s_saved"])
            self.refresh_provider()
        dialog.destroy()

    def on_send(self, _widget=None):
        if self.busy:
            return
        text = self.entry.get_text().strip()
        if not text:
            self.system_line(self.s["err_empty"])
            return
        if self.provider == "none":
            self.system_line(self.s["provider_none"] % "")
            return
        self.entry.set_text("")
        self.append("\n%s: %s\n%s: " % (self.s["you"], text, self.s["assistant"]))
        self.messages.append({"role": "user", "content": text})
        self.busy = True
        self.send_btn.set_sensitive(False)
        self.entry.set_sensitive(False)
        threading.Thread(target=self._worker, args=(list(self.messages),), daemon=True).start()

    def _worker(self, messages):
        def token(piece):
            self.GLib.idle_add(self.append, piece)

        try:
            if self.provider == "ollama":
                model = self.cfg.get("ollama_model") or (self.models[0] if self.models else "")
                if not model:
                    raise ProviderError(self.s["no_model"])
                reply = ollama_chat(self.cfg["ollama_url"], model, messages, token)
            else:
                reply = openai_chat(self.cfg["cloud_url"], self.cfg.get("cloud_model", ""),
                                    load_api_key(self.cfg), messages, token)
            self.messages.append({"role": "assistant", "content": reply})
            self.GLib.idle_add(self.append, "\n")
        except ProviderError as exc:
            self.GLib.idle_add(self.append, "\n[%s]\n" % str(exc))
        except Exception as exc:  # noqa: BLE001 - never die silently
            self.GLib.idle_add(self.append, "\n[%s: %s]\n" % (type(exc).__name__, exc))
        finally:
            self.GLib.idle_add(self._done)

    def _done(self):
        self.busy = False
        self.send_btn.set_sensitive(self.provider != "none")
        self.entry.set_sensitive(True)
        self.entry.grab_focus()
        return False


def main():
    win = AssistantWindow()
    win.win.show_all()
    win.Gtk.main()
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        # Headless check used by tests/test-assistant-client.sh: report what this
        # machine can reach, without starting the interface.
        cfg = load_config()
        try:
            provider, detail, models = probe(cfg)
        except ProviderError as exc:
            print("provider=none")
            print("detail=%s" % exc)
            sys.exit(0)
        print("provider=%s" % provider)
        print("detail=%s" % detail)
        print("models=%s" % ",".join(models))
        sys.exit(0)
    sys.exit(main())
