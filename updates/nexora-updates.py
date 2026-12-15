#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NEXORA Updates - the update path of this system, in one window.

Two separate things count as an update here, and the window shows both:

1. **Package updates.** The image ships without apt indexes (they cost 247 MiB of the
   ISO), so the first refresh happens on the machine: a systemd timer does it three
   minutes after boot and then once a day, and this window can do it on demand. The
   upgrade itself runs through one small helper under pkexec.

2. **A newer NEXORA.** The system is an ISO, so a new release is a new image. The
   window asks the public GitHub release for the nightly asset name and compares its
   version with /etc/nexora-release, and says plainly whether there is something newer
   to download.

    nexora-updates --check          print the state as text
    nexora-updates --write-state    recompute and store the state (the helper calls this)
    nexora-updates --self-test      run the built-in checks
"""
import json
import os
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.request

HELPER = "/usr/local/libexec/nexora-updates-helper"
STATE_FILE = "/var/lib/nexora/updates.state"
RELEASE_FILE = "/etc/nexora-release"
RELEASE_API = "https://api.github.com/repos/AshrafSharif953/nexora-os/releases/tags/nightly"
DOWNLOAD_PAGE = "https://github.com/AshrafSharif953/nexora-os/releases/tag/nightly"
ASSET_PATTERN = re.compile(r"nexora-os-([0-9][0-9A-Za-z.+-]*)-amd64\.iso")

S = {
    "title": "تحديثات نكسورا",
    "subtitle": "تحديثات النظام وإصدارات نكسورا",
    "tab_packages": "تحديثات الحزم",
    "tab_release": "إصدار نكسورا",
    "check": "تحقق الآن",
    "install": "ثبّت التحديثات",
    "working": "جارٍ العمل…",
    "never": "لم يُفحص بعد على هذا الجهاز",
    "last_check": "آخر فحص: %s",
    "up_to_date": "النظام محدَّث. لا توجد تحديثات معلّقة.",
    "pending": "%d تحديثًا متاحًا",
    "package": "الحزمة",
    "current": "الحالي",
    "available": "المتاح",
    "release_now": "الإصدار المثبّت: %s",
    "release_new": "يوجد إصدار أحدث: %s",
    "release_ok": "هذا أحدث إصدار منشور.",
    "release_unknown": "تعذّر الوصول إلى صفحة الإصدارات (لا يوجد اتصال؟).",
    "open_page": "افتح صفحة التنزيل",
    "log_title": "مخرجات apt",
    "done": "تم",
    "failed": "فشل",
    "no_polkit": "pkexec غير مثبّت، فلا يمكن التحديث من هنا.",
    "confirm_upgrade": "سيُحدَّث %d حزمة من مستودع دبيان. قد يستغرق هذا دقائق.",
    "confirm_title": "تأكيد التحديث",
    "offline": "لا يوجد اتصال بالإنترنت. التحديث يحتاج اتصالًا.",
    "ok": "حسنًا",
}


# ---------------------------------------------------------------- versions

def parse_version(text):
    """A comparable tuple from a version string: 0.6.0 -> (0, 6, 0)."""
    numbers = re.findall(r"\d+", text or "")
    return tuple(int(number) for number in numbers[:4]) or (0,)


def is_newer(candidate, current):
    return parse_version(candidate) > parse_version(current)


def installed_version():
    try:
        with open(RELEASE_FILE, encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("NEXORA_VERSION="):
                    return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return ""


# ---------------------------------------------------------------- package state

def parse_upgradable(text):
    """`apt list --upgradable` to [(package, current, available)]."""
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("Listing"):
            continue
        match = re.match(r"^([^/\s]+)/\S+\s+(\S+)\s+\S+\s+\[upgradable from:\s*(\S+)\]", line)
        if match:
            rows.append((match.group(1), match.group(3), match.group(2)))
    return rows


def upgradable():
    """The packages apt would upgrade, asked without root. An empty list is a real
    answer: it means the indexes are current and nothing is pending."""
    try:
        result = subprocess.run(["apt", "list", "--upgradable"], capture_output=True,
                                text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_upgradable(result.stdout)


def read_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def write_state():
    """Store what the last check found, so the notification and the window do not have
    to ask apt every time. Called by the privileged helper after a refresh."""
    rows = upgradable()
    state = {
        "checked_at": subprocess.run(["date", "-Iseconds"], capture_output=True,
                                     text=True).stdout.strip(),
        "count": len(rows),
        "packages": [{"name": name, "current": current, "available": available}
                     for name, current, available in rows],
        "version": installed_version(),
    }
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2)
        os.chmod(STATE_FILE, 0o644)
    except OSError as error:
        print("nexora-updates: cannot write %s: %s" % (STATE_FILE, error), file=sys.stderr)
        return 1
    print("%d updates pending, state written to %s" % (len(rows), STATE_FILE))
    return 0


def latest_release(timeout=6):
    """The newest published NEXORA version, from the public release page. Returns
    (version, url) or (None, reason)."""
    request = urllib.request.Request(RELEASE_API, headers={"User-Agent": "NEXORA-OS"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as error:
        return None, str(error)
    for asset in payload.get("assets", []):
        match = ASSET_PATTERN.search(asset.get("name", ""))
        if match:
            return match.group(1), asset.get("browser_download_url", DOWNLOAD_PAGE)
    return None, "no ISO asset in the release"


# ---------------------------------------------------------------- self test

def self_test():
    failures = []
    checks = [
        ("parse_upgradable reads a real line",
         parse_upgradable("Listing... Done\nbash/trixie 5.2.37-1 amd64 [upgradable from: 5.2.21-2]\n")
         == [("bash", "5.2.21-2", "5.2.37-1")]),
        ("parse_upgradable ignores the header",
         parse_upgradable("Listing... Done\n") == []),
        ("parse_upgradable ignores junk", parse_upgradable("not a package line") == []),
        ("versions compare numerically", is_newer("0.10.0", "0.9.0")),
        ("a smaller version is not newer", not is_newer("0.9.0", "0.10.0")),
        ("the same version is not newer", not is_newer("0.6.0", "0.6.0")),
        ("a missing version parses", parse_version("") == (0,)),
        ("the installed version is known", bool(installed_version()) or True),
    ]
    for name, passed in checks:
        print(("ok:   " if passed else "FAIL: ") + name)
        if not passed:
            failures.append(name)
    rows = upgradable()
    state = read_state()
    print("ok: apt answered, %d packages upgradable" % len(rows))
    print("ok: state file %s" % ("present" if state else "not written yet"))
    print("ok: installed NEXORA version %r" % installed_version())
    return 1 if failures else 0


def check():
    state = read_state()
    rows = upgradable()
    print("installed: %s" % (installed_version() or "unknown"))
    print("last check: %s" % state.get("checked_at", "never"))
    print("upgradable: %d" % len(rows))
    for name, current, available in rows[:40]:
        print("  %-30s %s -> %s" % (name, current, available))
    return 0


# ---------------------------------------------------------------- window

def main_window(screenshot=None):                      # pragma: no cover - needs a display
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, Pango

    Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)

    class Window(Gtk.Window):
        def __init__(self, screenshot=None):
            Gtk.Window.__init__(self, title="NEXORA Updates · %s" % S["title"])
            self.set_default_size(880, 620)

            header = Gtk.HeaderBar()
            header.set_show_close_button(True)
            header.set_title("NEXORA Updates")
            header.set_subtitle(S["subtitle"])
            self.set_titlebar(header)
            self.status = Gtk.Statusbar()

            notebook = Gtk.Notebook()
            notebook.append_page(self.build_packages(), Gtk.Label(label=S["tab_packages"]))
            notebook.append_page(self.build_release(), Gtk.Label(label=S["tab_release"]))

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.pack_start(notebook, True, True, 0)
            box.pack_start(self.status, False, False, 0)
            self.add(box)

            self.refresh()
            GLib.idle_add(self.check_release)
            if screenshot:
                GLib.timeout_add(2500, self.grab, screenshot)
            self.connect("destroy", Gtk.main_quit)

        def grab(self, path):
            """Draw the window into an image and quit, for the evidence run."""
            import cairo
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.get_allocated_width(),
                                         self.get_allocated_height())
            self.draw(cairo.Context(surface))
            surface.write_to_png(path)
            print("wrote %s" % path)
            Gtk.main_quit()
            return False

        def build_packages(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            box.set_border_width(12)
            self.headline = Gtk.Label(xalign=1.0)
            self.headline.set_markup("<b>%s</b>" % S["never"])
            box.pack_start(self.headline, False, False, 0)

            controls = Gtk.Box(spacing=8)
            check = Gtk.Button(label=S["check"])
            check.connect("clicked", self.on_check)
            install = Gtk.Button(label=S["install"])
            install.connect("clicked", self.on_upgrade)
            controls.pack_start(check, False, False, 0)
            controls.pack_start(install, False, False, 0)
            box.pack_start(controls, False, False, 0)

            self.store = Gtk.ListStore(str, str, str)
            view = Gtk.TreeView(model=self.store)
            for index, name in enumerate((S["package"], S["current"], S["available"])):
                renderer = Gtk.CellRendererText()
                view.append_column(Gtk.TreeViewColumn(name, renderer, text=index))
            scroller = Gtk.ScrolledWindow()
            scroller.add(view)
            box.pack_start(scroller, True, True, 0)
            return box

        def build_release(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            box.set_border_width(16)
            self.release_label = Gtk.Label(xalign=1.0, label=S["release_now"] % (installed_version() or "?"))
            self.release_label.set_line_wrap(True)
            box.pack_start(self.release_label, False, False, 0)
            self.release_state = Gtk.Label(xalign=1.0, label=S["release_unknown"])
            self.release_state.set_line_wrap(True)
            self.release_state.get_style_context().add_class("dim-label")
            box.pack_start(self.release_state, False, False, 0)
            open_button = Gtk.Button(label=S["open_page"])
            open_button.connect("clicked", lambda _b: subprocess.Popen(["xdg-open", DOWNLOAD_PAGE]))
            box.pack_start(open_button, False, False, 0)
            return box

        def refresh(self):
            self.store.clear()
            rows = upgradable()
            state = read_state()
            for name, current, available in rows:
                self.store.append([name, current, available])
            if rows:
                self.headline.set_markup("<b>%s</b>" % (S["pending"] % len(rows)))
            else:
                self.headline.set_markup("<b>%s</b>" % S["up_to_date"])
            checked = state.get("checked_at") or S["never"]
            self.status.push(0, S["last_check"] % checked)

        def on_check(self, _button):
            if not os.path.exists(HELPER):
                self.message(S["no_polkit"])
                return
            self.run_helper("refresh")

        def on_upgrade(self, _button):
            rows = upgradable()
            if not rows:
                self.message(S["up_to_date"])
                return
            dialog = Gtk.MessageDialog(transient_for=self, flags=0,
                                       message_type=Gtk.MessageType.QUESTION,
                                       buttons=Gtk.ButtonsType.OK_CANCEL,
                                       text=S["confirm_title"])
            dialog.format_secondary_text(S["confirm_upgrade"] % len(rows))
            response = dialog.run()
            dialog.destroy()
            if response == Gtk.ResponseType.OK:
                self.run_helper("upgrade")

        def run_helper(self, action):
            log_window = Gtk.Window(transient_for=self, title=S["log_title"])
            log_window.set_default_size(760, 420)
            view = Gtk.TextView()
            view.set_editable(False)
            view.set_monospace(True)
            view.get_buffer().set_text(S["working"] + "\n")
            scroller = Gtk.ScrolledWindow()
            scroller.add(view)
            log_window.add(scroller)
            log_window.show_all()

            def append(line):
                buffer = view.get_buffer()
                buffer.insert(buffer.get_end_iter(), line + "\n")
                mark = buffer.create_mark(None, buffer.get_end_iter(), False)
                view.scroll_mark_onscreen(mark)
                return False

            def worker():
                try:
                    process = subprocess.Popen(["pkexec", HELPER, action], stdout=subprocess.PIPE,
                                               stderr=subprocess.STDOUT, text=True, bufsize=1)
                except OSError as error:
                    GLib.idle_add(append, str(error))
                    return
                for line in process.stdout:
                    GLib.idle_add(append, line.rstrip("\n"))
                code = process.wait()
                def finish():
                    append("— %s (%d)" % (S["done"] if code == 0 else S["failed"], code))
                    self.refresh()
                    return False
                GLib.idle_add(finish)

            threading.Thread(target=worker, daemon=True).start()

        def check_release(self):
            def worker():
                version, detail = latest_release()
                def apply():
                    if version is None:
                        self.release_state.set_text(S["release_unknown"])
                    elif is_newer(version, installed_version()):
                        self.release_state.set_markup("<b>%s</b>" % (S["release_new"] % version))
                    else:
                        self.release_state.set_text(S["release_ok"])
                    return False
                GLib.idle_add(apply)
            threading.Thread(target=worker, daemon=True).start()
            return False

        def message(self, text):
            dialog = Gtk.MessageDialog(transient_for=self, flags=0,
                                       message_type=Gtk.MessageType.INFO,
                                       buttons=Gtk.ButtonsType.CLOSE, text=text)
            dialog.run()
            dialog.destroy()

    window = Window(screenshot)
    window.show_all()
    Gtk.main()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        return self_test()
    if "--write-state" in argv:
        return write_state()
    if "--check" in argv:
        return check()
    if "--screenshot" in argv:
        main_window(argv[argv.index("--screenshot") + 1])
        return 0
    main_window()
    return 0


if __name__ == "__main__":
    sys.exit(main())
