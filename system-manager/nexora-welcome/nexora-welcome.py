#!/usr/bin/env python3
"""NEXORA Welcome - system information and getting-started panel.

A real GTK3 application, not a mockup: every value on screen is read from the
running system at start-up. Arabic by default, English when the locale is not
Arabic.
"""
import os
import platform
import shutil
import subprocess
import sys

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

REPO = "https://github.com/AshrafSharif953/nexora-os"
LOGO = "/usr/share/pixmaps/nexora/nexora-logo.svg"

STRINGS = {
    "ar": {
        "title": "مرحبًا بك في نكسورا",
        "subtitle": "توزيعة لينكس عربية أولا، مبنية على دبيان",
        "system": "معلومات النظام",
        "distro": "التوزيعة",
        "base": "القاعدة",
        "kernel": "النواة",
        "arch": "المعمارية",
        "desktop": "سطح المكتب",
        "locale": "اللغة",
        "keyboard": "لوحة المفاتيح",
        "timezone": "المنطقة الزمنية",
        "memory": "الذاكرة",
        "disk": "المساحة المتاحة",
        "start": "ابدأ من هنا",
        "docs": "التوثيق",
        "status": "حالة المشروع",
        "security": "فحص الأمان",
        "issues": "الإبلاغ عن مشكلة",
        "close": "إغلاق",
        "status_note": "النسخة الحالية تجريبية. راجع ملف الحالة قبل الاستخدام اليومي.",
    },
    "en": {
        "title": "Welcome to NEXORA",
        "subtitle": "An Arabic-first Linux distribution built on Debian",
        "system": "System information",
        "distro": "Distribution",
        "base": "Base",
        "kernel": "Kernel",
        "arch": "Architecture",
        "desktop": "Desktop",
        "locale": "Locale",
        "keyboard": "Keyboard",
        "timezone": "Timezone",
        "memory": "Memory",
        "disk": "Free disk",
        "start": "Start here",
        "docs": "Documentation",
        "status": "Project status",
        "security": "Security check",
        "issues": "Report an issue",
        "close": "Close",
        "status_note": "This is a developer preview. Read the status file before daily use.",
    },
}


def lang():
    return "ar" if (os.environ.get("LANG") or "").startswith("ar") else "en"


def read_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def os_release():
    data = {}
    for line in read_file("/etc/os-release").splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            data[key] = value.strip().strip('"')
    return data


def mem_total():
    for line in read_file("/proc/meminfo").splitlines():
        if line.startswith("MemTotal:"):
            kb = int(line.split()[1])
            return "%.1f GiB" % (kb / 1024 / 1024)
    return "?"


def disk_free():
    try:
        return "%.1f GiB" % (shutil.disk_usage("/").free / 1024 ** 3)
    except OSError:
        return "?"


def keyboard_layout():
    for line in read_file("/etc/default/keyboard").splitlines():
        if line.startswith("XKBLAYOUT"):
            return line.split("=", 1)[1].strip().strip('"')
    return "?"


def desktop_name():
    if shutil.which("xfce4-session"):
        return "XFCE"
    return os.environ.get("XDG_CURRENT_DESKTOP", "?")


class Welcome(Gtk.Window):
    def __init__(self):
        self.s = STRINGS[lang()]
        Gtk.Window.__init__(self, title=self.s["title"])
        self.set_default_size(720, 640)
        self.connect("destroy", Gtk.main_quit)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(outer)

        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        header.set_border_width(24)
        header.get_style_context().add_class("nexora-header")
        if os.path.exists(LOGO):
            logo = Gtk.Image()
            logo.set_from_file(LOGO)
            logo.set_pixel_size(72)
            header.pack_start(logo, False, False, 0)
        title = Gtk.Label()
        title.set_markup("<span size='xx-large' weight='bold'>%s</span>"
                         % GLib.markup_escape_text(self.s["title"]))
        subtitle = Gtk.Label(label=self.s["subtitle"])
        subtitle.set_opacity(0.8)
        header.pack_start(title, False, False, 0)
        header.pack_start(subtitle, False, False, 0)
        outer.pack_start(header, False, False, 0)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        info.set_border_width(24)
        heading = Gtk.Label(xalign=0)
        heading.set_markup("<b>%s</b>" % GLib.markup_escape_text(self.s["system"]))
        info.pack_start(heading, False, False, 0)

        rel = os_release()
        grid = Gtk.Grid(column_spacing=24, row_spacing=6)
        grid.set_halign(Gtk.Align.START)
        rows = [
            (self.s["distro"], rel.get("PRETTY_NAME", "NEXORA OS")),
            (self.s["base"], "Debian %s" % rel.get("DEBIAN_CODENAME", "trixie")),
            (self.s["kernel"], platform.release()),
            (self.s["arch"], platform.machine()),
            (self.s["desktop"], desktop_name()),
            (self.s["locale"], os.environ.get("LANG", "?")),
            (self.s["keyboard"], keyboard_layout()),
            (self.s["timezone"], read_file("/etc/timezone") or "?"),
            (self.s["memory"], mem_total()),
            (self.s["disk"], disk_free()),
        ]
        for row, (key, value) in enumerate(rows):
            k = Gtk.Label(xalign=0)
            k.set_markup("<span weight='bold'>%s</span>" % GLib.markup_escape_text(key))
            v = Gtk.Label(xalign=0, label=value)
            v.set_selectable(True)
            grid.attach(k, 0, row, 1, 1)
            grid.attach(v, 1, row, 1, 1)
        info.pack_start(grid, False, False, 0)
        outer.pack_start(info, False, False, 0)

        actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        actions.set_border_width(24)
        start = Gtk.Label(xalign=0)
        start.set_markup("<b>%s</b>" % GLib.markup_escape_text(self.s["start"]))
        actions.pack_start(start, False, False, 0)

        buttons = Gtk.ButtonBox(orientation=Gtk.Orientation.VERTICAL)
        buttons.set_layout(Gtk.ButtonBoxStyle.EXPAND)
        buttons.set_spacing(8)
        for label, uri in [
            (self.s["docs"], REPO + "/tree/main/docs"),
            (self.s["status"], REPO + "/blob/main/docs/STATUS.md"),
            (self.s["issues"], REPO + "/issues"),
        ]:
            btn = Gtk.Button(label=label)
            btn.connect("clicked", self.open_uri, uri)
            buttons.add(btn)

        sec = Gtk.Button(label=self.s["security"])
        sec.connect("clicked", self.run_security_check)
        buttons.add(sec)
        actions.pack_start(buttons, False, False, 0)

        note = Gtk.Label(xalign=0, label=self.s["status_note"])
        note.set_line_wrap(True)
        note.set_opacity(0.7)
        actions.pack_start(note, False, False, 4)
        outer.pack_start(actions, False, False, 0)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        footer.set_border_width(12)
        close = Gtk.Button(label=self.s["close"])
        close.connect("clicked", lambda *_: Gtk.main_quit())
        footer.pack_end(close, False, False, 0)
        outer.pack_end(footer, False, False, 0)

        css = Gtk.CssProvider()
        css.load_from_data(
            b".nexora-header { background-color: #101c24;"
            b" border-bottom: 1px solid #1b2b35; }"
        )
        Gtk.StyleContext.add_provider_for_screen(
            self.get_screen(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def open_uri(self, _button, uri):
        try:
            Gtk.show_uri_on_window(self, uri, 0)
        except Exception:  # noqa: BLE001 - opening a browser must never crash the app
            pass

    def run_security_check(self, _button):
        term = shutil.which("xfce4-terminal") or shutil.which("x-terminal-emulator")
        if not term:
            return
        subprocess.Popen([term, "-e", "nexora-security-check; echo; read -r -p 'Enter...'"])


def main():
    win = Welcome()
    win.show_all()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
