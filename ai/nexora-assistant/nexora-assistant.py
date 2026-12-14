#!/usr/bin/env python3
"""NEXORA Assistant - a desktop assistant that talks to a provider you own.

Design rules this file follows:

* No model ships inside the ISO. The assistant is a client.
* It talks to Ollama on localhost if Ollama is running, and to an
  OpenAI-compatible endpoint if the user configures one with their own key.
* If neither is available it says so, in the interface, in words. It never fails
  silently and never pretends to answer.
* Conversations are saved to ~/.local/share/nexora/assistant so history survives a
  restart, and the context sent to the provider is trimmed to a budget the user can
  set; when messages are dropped the window says so.
* The API key never goes into the repository. It is stored in the system keyring
  when secret-tool is available, otherwise in a 0600 file the settings dialog
  warns about.

The provider client and the history/context layer are separated from the GTK code so
they can be tested headlessly (tests/test-assistant-client.py).
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "nexora")
CONFIG_PATH = os.path.join(CONFIG_DIR, "assistant.json")
DATA_DIR = os.path.join(os.path.expanduser("~"), ".local", "share", "nexora", "assistant")
KEYRING_ATTR = ("nexora", "cloud-api-key")
DEFAULT_CONFIG = {
    "provider": "auto",
    "ollama_url": "http://localhost:11434",
    "ollama_model": "",
    "cloud_url": "https://api.openai.com/v1",
    "cloud_model": "gpt-4o-mini",
    "context_chars": 12000,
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
# conversation history and context
# --------------------------------------------------------------------------
def _chats_dir():
    os.makedirs(DATA_DIR, mode=0o700, exist_ok=True)
    return DATA_DIR


def new_chat_id():
    return time.strftime("%Y%m%d-%H%M%S", time.localtime())


def chat_path(chat_id):
    return os.path.join(_chats_dir(), "%s.json" % chat_id)


def save_chat(chat_id, messages):
    """Persist one conversation. Messages are plain {"role","content"} dicts."""
    path = chat_path(chat_id)
    tmp = path + ".tmp"
    payload = {"id": chat_id, "updated": time.time(), "messages": messages}
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)
    return path


def load_chat(chat_id):
    try:
        with open(chat_path(chat_id), encoding="utf-8") as fh:
            return json.load(fh).get("messages", [])
    except (OSError, ValueError):
        return []


def delete_chat(chat_id):
    try:
        os.unlink(chat_path(chat_id))
        return True
    except OSError:
        return False


def chat_title(messages, limit=60):
    for message in messages:
        if message.get("role") == "user":
            text = " ".join(message.get("content", "").split())
            return text[:limit] or "—"
    return "—"


def list_chats():
    """Newest first: [(chat_id, title, updated)]."""
    rows = []
    try:
        names = os.listdir(DATA_DIR)
    except OSError:
        return rows
    for name in names:
        if not name.endswith(".json"):
            continue
        chat_id = name[:-5]
        try:
            with open(os.path.join(DATA_DIR, name), encoding="utf-8") as fh:
                payload = json.load(fh)
        except (OSError, ValueError):
            continue
        messages = payload.get("messages", [])
        if len([m for m in messages if m.get("role") != "system"]) == 0:
            continue
        rows.append((chat_id, chat_title(messages), payload.get("updated", 0)))
    rows.sort(key=lambda row: row[2], reverse=True)
    return rows


def trim_context(messages, max_chars, keep_system=True):
    """Fit a conversation into a character budget.

    Keeps the system message (if any) and the most recent messages, always
    including the last one. Returns (messages_to_send, dropped_count).
    """
    system = []
    rest = list(messages)
    if keep_system and rest and rest[0].get("role") == "system":
        system = [rest.pop(0)]

    budget = max(200, int(max_chars))
    kept = []
    used = sum(len(m.get("content", "")) for m in system)
    for message in reversed(rest):
        size = len(message.get("content", ""))
        if kept and used + size > budget:
            break
        kept.append(message)
        used += size
    kept.reverse()
    dropped = len(rest) - len(kept)
    return system + kept, dropped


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
        "new_chat": "محادثة جديدة",
        "delete_chat": "حذف",
        "history": "المحادثات",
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
        "s_context": "أقصى حجم للسياق (أحرف)",
        "s_key_note": "يُحفظ في مخزن مفاتيح النظام إن وُجد، وإلا في ملف خاص بك فقط (0600).",
        "s_save": "حفظ",
        "s_cancel": "إلغاء",
        "s_saved": "تم الحفظ",
        "key_file_warning": "تحذير: مخزن مفاتيح النظام غير متاح، سيُحفظ المفتاح في ملف 0600.",
        "err_empty": "اكتب رسالة أولًا.",
        "trimmed": "تم تجاهل %d رسالة قديمة لتوفير مساحة السياق.",
        "retry": "أعد المحاولة: الرسالة رجعت إلى صندوق الكتابة.",
        "saved_chat": "محادثة محفوظة",
    },
    "en": {
        "title": "NEXORA Assistant",
        "placeholder": "Ask something…",
        "send": "Send",
        "settings": "Settings",
        "new_chat": "New chat",
        "delete_chat": "Delete",
        "history": "Conversations",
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
        "s_context": "Context budget (characters)",
        "s_key_note": "Stored in the system keyring when available, otherwise in a private 0600 file of your own.",
        "s_save": "Save",
        "s_cancel": "Cancel",
        "s_saved": "Saved",
        "key_file_warning": "Warning: no system keyring, the key will be saved in a 0600 file.",
        "err_empty": "Type a message first.",
        "trimmed": "%d older messages were dropped to fit the context budget.",
        "retry": "Retry: the message went back into the input box.",
        "saved_chat": "Conversation saved",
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
        self.chat_id = new_chat_id()
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.busy = False
        self.provider = "none"
        self.models = []

        if ui_lang() == "ar":
            Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)

        self.win = Gtk.Window(title=self.s["title"])
        self.win.set_default_size(1000, 640)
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
        settings_btn = Gtk.Button(label=self.s["settings"])
        settings_btn.connect("clicked", self.on_settings)
        header.pack_end(settings_btn, False, False, 0)
        outer.pack_start(header, False, False, 0)

        self.banner = Gtk.Label(xalign=0)
        self.banner.set_line_wrap(True)
        self.banner.set_border_width(8)
        outer.pack_start(self.banner, False, False, 0)

        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        outer.pack_start(body, True, True, 0)

        # history sidebar
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        side.set_border_width(8)
        side.set_size_request(240, -1)
        side_head = Gtk.Label(xalign=0)
        side_head.set_markup("<b>%s</b>" % self.s["history"])
        side.pack_start(side_head, False, False, 0)
        new_btn = Gtk.Button(label=self.s["new_chat"])
        new_btn.connect("clicked", self.on_new_chat)
        side.pack_start(new_btn, False, False, 0)
        self.history_list = Gtk.ListBox()
        self.history_list.connect("row-selected", self.on_history_selected)
        side_scroll = Gtk.ScrolledWindow()
        side_scroll.add(self.history_list)
        side.pack_start(side_scroll, True, True, 0)
        del_btn = Gtk.Button(label=self.s["delete_chat"])
        del_btn.connect("clicked", self.on_delete_chat)
        side.pack_start(del_btn, False, False, 0)
        body.pack_start(side, False, False, 0)

        # chat area
        chat = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        scroller = Gtk.ScrolledWindow()
        self.view = Gtk.TextView()
        self.view.set_editable(False)
        self.view.set_cursor_visible(False)
        self.view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.view.set_left_margin(12)
        self.view.set_right_margin(12)
        self.view.set_top_margin(8)
        self.view.set_bottom_margin(8)
        scroller.add(self.view)
        chat.pack_start(scroller, True, True, 0)

        entry_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        entry_box.set_border_width(10)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text(self.s["placeholder"])
        self.entry.connect("activate", self.on_send)
        self.send_btn = Gtk.Button(label=self.s["send"])
        self.send_btn.connect("clicked", self.on_send)
        entry_box.pack_start(self.entry, True, True, 0)
        entry_box.pack_end(self.send_btn, False, False, 0)
        chat.pack_start(entry_box, False, False, 0)
        body.pack_start(chat, True, True, 0)

        self.refresh_provider()
        self.refresh_history()

    # -- helpers ----------------------------------------------------------
    def append(self, text):
        buf = self.view.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        return False

    def system_line(self, text):
        self.append("\n— %s —\n" % text)

    def refresh_history(self):
        self._loading = True
        for row in self.history_list.get_children():
            self.history_list.remove(row)
        for chat_id, title, _updated in list_chats():
            row = self.Gtk.ListBoxRow()
            label = self.Gtk.Label(label=title, xalign=0)
            label.set_line_wrap(True)
            row.chat_id = chat_id
            row.add(label)
            self.history_list.add(row)
            row.show_all()
        self._loading = False

    def render_messages(self):
        self.view.get_buffer().set_text("")
        for message in self.messages:
            role = message.get("role")
            if role == "user":
                self.append("\n%s: %s\n" % (self.s["you"], message.get("content", "")))
            elif role == "assistant":
                self.append("\n%s: %s\n" % (self.s["assistant"], message.get("content", "")))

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

    # -- history actions --------------------------------------------------
    def on_new_chat(self, _btn=None):
        self.chat_id = new_chat_id()
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.view.get_buffer().set_text("")
        self.history_list.unselect_all()

    def on_history_selected(self, _listbox, row):
        if row is None or getattr(self, "_loading", False):
            return
        self.chat_id = row.chat_id
        self.messages = load_chat(self.chat_id) or [{"role": "system", "content": SYSTEM_PROMPT}]
        self.render_messages()

    def on_delete_chat(self, _btn):
        row = self.history_list.get_selected_row()
        if row is None:
            return
        dialog = self.Gtk.MessageDialog(
            transient_for=self.win, modal=True,
            message_type=self.Gtk.MessageType.QUESTION,
            buttons=self.Gtk.ButtonsType.OK_CANCEL,
            text="%s?" % row.get_child().get_text())
        response = dialog.run()
        dialog.destroy()
        if response == self.Gtk.ResponseType.OK:
            delete_chat(row.chat_id)
            if row.chat_id == self.chat_id:
                self.on_new_chat()
            self.refresh_history()

    # -- settings ---------------------------------------------------------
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

        context_spin = Gtk.SpinButton.new_with_range(2000, 60000, 1000)
        context_spin.set_value(float(self.cfg.get("context_chars", 12000)))
        labelled(self.s["s_context"], context_spin)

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
            cfg["context_chars"] = int(context_spin.get_value())
            key = key_entry.get_text().strip()
            if key and not store_api_key(key):
                cfg["api_key"] = key
            save_config(cfg)
            self.system_line(self.s["s_saved"])
            self.refresh_provider()
        dialog.destroy()

    # -- conversation -----------------------------------------------------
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
        payload, dropped = trim_context(self.messages, self.cfg.get("context_chars", 12000))
        if dropped:
            self.system_line(self.s["trimmed"] % dropped)
        self.busy = True
        self.send_btn.set_sensitive(False)
        self.entry.set_sensitive(False)
        threading.Thread(target=self._worker, args=(payload, text), daemon=True).start()

    def _worker(self, payload, user_text):
        def token(piece):
            self.GLib.idle_add(self.append, piece)

        try:
            if self.provider == "ollama":
                model = self.cfg.get("ollama_model") or (self.models[0] if self.models else "")
                if not model:
                    raise ProviderError(self.s["no_model"])
                reply = ollama_chat(self.cfg["ollama_url"], model, payload, token)
            else:
                reply = openai_chat(self.cfg["cloud_url"], self.cfg.get("cloud_model", ""),
                                    load_api_key(self.cfg), payload, token)
            self.messages.append({"role": "assistant", "content": reply})
            save_chat(self.chat_id, self.messages)
            self.GLib.idle_add(self.append, "\n")
            self.GLib.idle_add(self.refresh_history)
        except ProviderError as exc:
            self.GLib.idle_add(self.append, "\n[%s]\n" % str(exc))
            self.GLib.idle_add(self._offer_retry, user_text)
        except Exception as exc:  # noqa: BLE001 - never die silently
            self.GLib.idle_add(self.append, "\n[%s: %s]\n" % (type(exc).__name__, exc))
            self.GLib.idle_add(self._offer_retry, user_text)
        finally:
            self.GLib.idle_add(self._done)

    def _offer_retry(self, user_text):
        # put the failed message back so the user can resend without retyping
        if self.messages and self.messages[-1].get("role") == "user":
            self.messages.pop()
        self.entry.set_text(user_text)
        self.system_line(self.s["retry"])
        return False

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
        # Headless check used by tests/test-assistant-client.py: report what this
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
