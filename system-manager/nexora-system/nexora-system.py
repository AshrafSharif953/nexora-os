#!/usr/bin/env python3
"""NEXORA System Manager - inspect the machine and change it.

Reads real state from the running system (os-release, /proc, dpkg, systemctl) and
performs real actions (refresh package lists, install upgrades, start/stop
services) through one small privileged helper:

    pkexec /usr/local/libexec/nexora-system-helper <command> [args]

The helper is the only thing that runs as root, it validates every argument, and
the app never builds a shell string. If polkit is unavailable the app says so
instead of failing quietly.

    nexora-system.py --self-test     print the four data sections and exit
"""
import os
import platform
import shutil
import subprocess
import sys
import threading

HELPER = "/usr/local/libexec/nexora-system-helper"

LANGUAGE_BLOCK_BEGIN = "# BEGIN NEXORA language"
LANGUAGE_BLOCK_END = "# END NEXORA language"


def current_ui_language():
    value = (os.environ.get("LANGUAGE") or os.environ.get("LC_MESSAGES")
             or os.environ.get("LANG") or "")
    return "en" if value.lower().startswith("en") else "ar"


def write_user_language(code):
    """Write the interface language for this user only, and return what was written.

    ~/.xsessionrc is sourced by the X session before the desktop starts, so the next
    login comes up in the chosen language. Only this account changes: the login screen
    and other users keep theirs. No root is needed and no shell string is built.
    """
    lang = "ar_EG.UTF-8" if code == "ar" else "en_US.UTF-8"
    language = "ar" if code == "ar" else "en"
    home = os.path.expanduser("~")
    block = "\n".join([LANGUAGE_BLOCK_BEGIN,
                       "export LANG=%s" % lang,
                       "export LANGUAGE=%s" % language,
                       "export LC_MESSAGES=%s" % lang,
                       LANGUAGE_BLOCK_END])
    path = os.path.join(home, ".xsessionrc")
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().split("\n")
    except OSError:
        lines = []
    kept, skipping = [], False
    for line in lines:
        if line.strip() == LANGUAGE_BLOCK_BEGIN:
            skipping = True
            continue
        if line.strip() == LANGUAGE_BLOCK_END:
            skipping = False
            continue
        if not skipping:
            kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    kept.append(block)
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(kept) + "\n")
    except OSError as error:
        return "error: %s" % error
    return lang

S = {
    "ar": {
        "title": "مدير نظام نكسورا",
        "tab_system": "النظام",
        "tab_packages": "الحزم",
        "tab_services": "الخدمات",
        "tab_updates": "التحديثات",
        "refresh": "تحديث",
        "hostname": "اسم الجهاز",
        "distro": "التوزيعة",
        "kernel": "النواة",
        "arch": "المعمارية",
        "cpu": "المعالج",
        "memory": "الذاكرة",
        "uptime": "مدة التشغيل",
        "locale": "اللغة",
        "language": "لغة الواجهة",
        "lang_ar": "العربية",
        "lang_en": "English",
        "lang_saved": "حُفظت لغة الواجهة: %s",
        "lang_note": "تُطبَّق بعد تسجيل الخروج والدخول من جديد. بعض البرامج ترجمتها العربية جزئية، فتخلط العربية والإنجليزية في النافذة نفسها؛ اختيار الإنجليزية يجعل الواجهة كلها بلغة واحدة.",
        "disk": "الأقراص",
        "search": "بحث في الحزم المثبّتة…",
        "packages_count": "%d حزمة مثبّتة",
        "service_hint": "اختر خدمة ثم نفّذ إجراءً. الإجراءات تحتاج صلاحيات المدير.",
        "start": "تشغيل",
        "stop": "إيقاف",
        "restart": "إعادة تشغيل",
        "updates_count": "%d حزمة قابلة للتحديث",
        "updates_none": "لا توجد تحديثات معلّقة",
        "update_lists": "تحديث قوائم الحزم",
        "do_upgrade": "تثبيت التحديثات",
        "confirm_upgrade": "سيتم تثبيت %d تحديث. متابعة؟",
        "confirm_stop": "إيقاف الخدمة %s؟",
        "confirm_service": "تنفيذ «%s» على الخدمة %s؟ سيُطلب منك تأكيد صلاحيات المدير بعد ذلك.",
        "confirm_update_lists": "تحديث قوائم الحزم من الشبكة؟ سيُطلب منك تأكيد صلاحيات المدير بعد ذلك.",
        "no_polkit": "pkexec غير مثبّت، لا يمكن تنفيذ إجراءات تحتاج صلاحيات.",
        "no_systemd": "systemd غير متاح في هذه الجلسة.",
        "running": "جارٍ التنفيذ…",
        "done_ok": "تم بنجاح",
        "done_fail": "فشل (رمز %s)",
        "log": "سجل الإجراءات",
    },
    "en": {
        "title": "NEXORA System Manager",
        "tab_system": "System",
        "tab_packages": "Packages",
        "tab_services": "Services",
        "tab_updates": "Updates",
        "refresh": "Refresh",
        "hostname": "Hostname",
        "distro": "Distribution",
        "kernel": "Kernel",
        "arch": "Architecture",
        "cpu": "CPU",
        "memory": "Memory",
        "uptime": "Uptime",
        "locale": "Locale",
        "language": "Interface language",
        "lang_ar": "العربية",
        "lang_en": "English",
        "lang_saved": "Interface language saved: %s",
        "lang_note": "Takes effect after logging out and back in. Some programs have partial Arabic translations and mix Arabic and English in the same window; choosing English makes the whole interface one language.",
        "disk": "Disks",
        "search": "Search installed packages…",
        "packages_count": "%d packages installed",
        "service_hint": "Pick a service, then run an action. Actions need admin rights.",
        "start": "Start",
        "stop": "Stop",
        "restart": "Restart",
        "updates_count": "%d packages can be upgraded",
        "updates_none": "No pending updates",
        "update_lists": "Refresh package lists",
        "do_upgrade": "Install updates",
        "confirm_upgrade": "This installs %d updates. Continue?",
        "confirm_stop": "Stop the service %s?",
        "confirm_service": "Run '%s' on the service %s? You will be asked for admin rights next.",
        "confirm_update_lists": "Refresh the package lists from the network? You will be asked for admin rights next.",
        "no_polkit": "pkexec is not installed, privileged actions are unavailable.",
        "no_systemd": "systemd is not available in this session.",
        "running": "Running…",
        "done_ok": "Done",
        "done_fail": "Failed (exit %s)",
        "log": "Action log",
    },
}


def ui_lang():
    return "ar" if (os.environ.get("LANG") or "").startswith("ar") else "en"


def run(cmd, timeout=30):
    """Run a read-only command and return (rc, stdout, stderr)."""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return ""


# --------------------------------------------------------------------------
# data collection (also used by --self-test)
# --------------------------------------------------------------------------
def os_release():
    data = {}
    for line in read("/etc/os-release").splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            data[key] = value.strip().strip('"')
    return data


def cpu_model():
    for line in read("/proc/cpuinfo").splitlines():
        if line.lower().startswith("model name"):
            return line.split(":", 1)[1].strip()
    return platform.processor() or "?"


def memory():
    total = available = 0
    for line in read("/proc/meminfo").splitlines():
        if line.startswith("MemTotal:"):
            total = int(line.split()[1])
        elif line.startswith("MemAvailable:"):
            available = int(line.split()[1])
    if not total:
        return "?"
    return "%.1f GiB (%.1f GiB free)" % (total / 1024 / 1024, available / 1024 / 1024)


def uptime():
    try:
        seconds = float(read("/proc/uptime").split()[0])
    except (IndexError, ValueError):
        return "?"
    hours, rest = divmod(int(seconds), 3600)
    minutes = rest // 60
    return "%d h %d min" % (hours, minutes)


def disks():
    rows = []
    wanted = {"ext2", "ext3", "ext4", "xfs", "btrfs", "vfat", "f2fs", "zfs", "squashfs"}
    for line in read("/proc/mounts").splitlines():
        parts = line.split()
        if len(parts) < 3 or parts[2] not in wanted:
            continue
        mount = parts[1].replace("\\040", " ")
        try:
            st = os.statvfs(mount)
        except OSError:
            continue
        total = st.f_blocks * st.f_frsize
        free = st.f_bavail * st.f_frsize
        if total == 0:
            continue
        rows.append((mount, parts[0], "%.1f GiB total, %.1f GiB free"
                     % (total / 1024 ** 3, free / 1024 ** 3)))
    return rows


def installed_packages():
    rc, out, _ = run(["dpkg-query", "-W", "-f=${Package}\t${Version}\t${Installed-Size}\n"], timeout=60)
    if rc != 0:
        return []
    packages = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 3:
            try:
                size = int(parts[2])
            except ValueError:
                size = 0
            packages.append((parts[0], parts[1], size))
    packages.sort(key=lambda p: p[0])
    return packages


def services():
    if shutil.which("systemctl") is None:
        return None
    rc, out, _ = run(["systemctl", "list-units", "--type=service", "--all",
                      "--no-legend", "--plain", "--no-pager"], timeout=20)
    if rc != 0:
        return None
    rows = []
    for line in out.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 4:
            continue
        unit, load, active, sub = parts[0], parts[1], parts[2], parts[3]
        desc = parts[4] if len(parts) > 4 else ""
        if not unit.endswith(".service"):
            continue
        rows.append((unit, active, sub, desc))
    rows.sort(key=lambda r: r[0])
    return rows


def upgradable():
    rc, out, _ = run(["apt-get", "-s", "-o", "Debug::NoLocking=1", "upgrade"], timeout=90)
    if rc != 0:
        return None
    return [line.split()[1] for line in out.splitlines() if line.startswith("Inst ")]


def have_polkit():
    return shutil.which("pkexec") is not None and os.path.exists(HELPER)


PRIVILEGED_ACTIONS = ("update-lists", "upgrade", "start", "stop", "restart")


def helper_argv(args):
    """The exact argv used for a privileged action: a list, never a shell string."""
    return ["pkexec", HELPER] + list(args)


def requires_confirmation(args):
    """Every privileged action needs an explicit yes from the user, every time.

    Nothing sensitive runs on a single click: the application asks, then pkexec
    asks again with its own polkit prompt.
    """
    if not args:
        return True
    if args[0] in ("update-lists", "upgrade"):
        return True
    if args[0] == "service" and len(args) > 1:
        return args[1] in PRIVILEGED_ACTIONS
    return True


# --------------------------------------------------------------------------
# GTK interface
# --------------------------------------------------------------------------
class SystemWindow:
    def __init__(self):
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk, GLib

        self.Gtk = Gtk
        self.GLib = GLib
        self.s = S[ui_lang()]
        if ui_lang() == "ar":
            Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)

        self.win = Gtk.Window(title=self.s["title"])
        self.win.set_default_size(900, 640)
        self.win.connect("destroy", Gtk.main_quit)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.win.add(outer)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.set_border_width(10)
        title = Gtk.Label()
        title.set_markup("<b>%s</b>" % self.s["title"])
        header.pack_start(title, False, False, 0)
        refresh = Gtk.Button(label=self.s["refresh"])
        refresh.connect("clicked", self.on_refresh)
        header.pack_end(refresh, False, False, 0)
        outer.pack_start(header, False, False, 0)

        self.notebook = Gtk.Notebook()
        outer.pack_start(self.notebook, True, True, 0)

        # -- system tab
        self.system_grid = Gtk.Grid(column_spacing=20, row_spacing=6)
        self.system_grid.set_border_width(16)
        self.notebook.append_page(self._wrap(self.system_grid), Gtk.Label(label=self.s["tab_system"]))

        # -- packages tab
        pkg_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        pkg_box.set_border_width(12)
        self.pkg_search = Gtk.SearchEntry()
        self.pkg_search.set_placeholder_text(self.s["search"])
        self.pkg_search.connect("changed", self.on_pkg_search)
        pkg_box.pack_start(self.pkg_search, False, False, 0)
        self.pkg_label = Gtk.Label(xalign=0)
        pkg_box.pack_start(self.pkg_label, False, False, 0)
        self.pkg_store = Gtk.ListStore(str, str, str)
        pkg_view = Gtk.TreeView(model=self.pkg_store)
        for index, name in enumerate((self.s["tab_packages"], "الإصدار", "MiB")):
            renderer = Gtk.CellRendererText()
            pkg_view.append_column(Gtk.TreeViewColumn(name, renderer, text=index))
        pkg_scroll = Gtk.ScrolledWindow()
        pkg_scroll.add(pkg_view)
        pkg_box.pack_start(pkg_scroll, True, True, 0)
        self.notebook.append_page(pkg_box, Gtk.Label(label=self.s["tab_packages"]))

        # -- services tab
        svc_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        svc_box.set_border_width(12)
        hint = Gtk.Label(label=self.s["service_hint"], xalign=0)
        hint.set_line_wrap(True)
        hint.set_opacity(0.75)
        svc_box.pack_start(hint, False, False, 0)
        self.svc_store = Gtk.ListStore(str, str, str)
        self.svc_view = Gtk.TreeView(model=self.svc_store)
        for index, name in enumerate((self.s["tab_services"], "state", "description")):
            renderer = Gtk.CellRendererText()
            self.svc_view.append_column(Gtk.TreeViewColumn(name, renderer, text=index))
        svc_scroll = Gtk.ScrolledWindow()
        svc_scroll.add(self.svc_view)
        svc_box.pack_start(svc_scroll, True, True, 0)
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for label, action in ((self.s["start"], "start"), (self.s["stop"], "stop"),
                              (self.s["restart"], "restart")):
            btn = Gtk.Button(label=label)
            btn.connect("clicked", self.on_service_action, action)
            buttons.pack_start(btn, False, False, 0)
        svc_box.pack_start(buttons, False, False, 0)
        self.notebook.append_page(svc_box, Gtk.Label(label=self.s["tab_services"]))

        # -- updates tab
        upd_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        upd_box.set_border_width(12)
        self.upd_label = Gtk.Label(xalign=0)
        self.upd_label.set_line_wrap(True)
        upd_box.pack_start(self.upd_label, False, False, 0)
        upd_buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        lists_btn = Gtk.Button(label=self.s["update_lists"])
        lists_btn.connect("clicked", self.on_update_lists)
        upgrade_btn = Gtk.Button(label=self.s["do_upgrade"])
        upgrade_btn.connect("clicked", self.on_upgrade)
        upd_buttons.pack_start(lists_btn, False, False, 0)
        upd_buttons.pack_start(upgrade_btn, False, False, 0)
        upd_box.pack_start(upd_buttons, False, False, 0)
        log_head = Gtk.Label(xalign=0)
        log_head.set_markup("<b>%s</b>" % self.s["log"])
        upd_box.pack_start(log_head, False, False, 0)
        log_scroll = Gtk.ScrolledWindow()
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_monospace(True)
        log_scroll.add(self.log_view)
        upd_box.pack_start(log_scroll, True, True, 0)
        self.notebook.append_page(upd_box, Gtk.Label(label=self.s["tab_updates"]))

        self.packages = []
        self.upgrades = None
        self.load_all()

    def _wrap(self, child):
        scroll = self.Gtk.ScrolledWindow()
        scroll.add(child)
        return scroll

    # -- data ------------------------------------------------------------
    def load_all(self):
        rel = os_release()
        rows = [
            (self.s["hostname"], platform.node()),
            (self.s["distro"], rel.get("PRETTY_NAME", "?")),
            (self.s["kernel"], platform.release()),
            (self.s["arch"], platform.machine()),
            (self.s["cpu"], cpu_model()),
            (self.s["memory"], memory()),
            (self.s["uptime"], uptime()),
            (self.s["locale"], os.environ.get("LANG", "?")),
        ]
        for mount, device, usage in disks():
            rows.append(("%s %s" % (self.s["disk"], mount), "%s — %s" % (device, usage)))

        for child in self.system_grid.get_children():
            self.system_grid.remove(child)
        for index, (key, value) in enumerate(rows):
            k = self.Gtk.Label(xalign=0)
            k.set_markup("<b>%s</b>" % key)
            v = self.Gtk.Label(xalign=0, label=value)
            v.set_selectable(True)
            v.set_line_wrap(True)
            self.system_grid.attach(k, 0, index, 1, 1)
            self.system_grid.attach(v, 1, index, 1, 1)
        self.attach_language_row(len(rows))

    def attach_language_row(self, index):
        """The interface language switch. It is the answer to the one thing the
        Arabic-first setting cannot fix by itself: partial translations."""
        key = self.Gtk.Label(xalign=0)
        key.set_markup("<b>%s</b>" % self.s["language"])
        combo = self.Gtk.ComboBoxText()
        combo.append("ar", self.s["lang_ar"])
        combo.append("en", self.s["lang_en"])
        combo.set_active_id(current_ui_language())
        combo.connect("changed", self.on_language_changed)
        hint = self.Gtk.Label(xalign=0, label=self.s["lang_note"])
        hint.set_line_wrap(True)
        hint.set_max_width_chars(70)
        hint.set_opacity(0.7)
        self.system_grid.attach(key, 0, index, 1, 1)
        self.system_grid.attach(combo, 1, index, 1, 1)
        self.system_grid.attach(hint, 1, index + 1, 1, 1)

    def on_language_changed(self, combo):
        code = combo.get_active_id()
        if not code:
            return
        written = write_user_language(code)
        dialog = self.Gtk.MessageDialog(transient_for=self, flags=0,
                                        message_type=self.Gtk.MessageType.INFO,
                                        buttons=self.Gtk.ButtonsType.CLOSE,
                                        text=self.s["lang_saved"] % written)
        dialog.format_secondary_text(self.s["lang_note"])
        dialog.run()
        dialog.destroy()
        self.system_grid.show_all()

        self.packages = installed_packages()
        self.fill_packages("")

        svc = services()
        self.svc_store.clear()
        if svc is None:
            self.svc_store.append([self.s["no_systemd"], "", ""])
        else:
            for unit, active, sub, desc in svc:
                self.svc_store.append([unit, "%s (%s)" % (active, sub), desc])

        self.upgrades = upgradable()
        self.update_updates_label()

    def fill_packages(self, needle):
        needle = needle.strip().lower()
        self.pkg_store.clear()
        shown = 0
        for name, version, size in self.packages:
            if needle and needle not in name.lower():
                continue
            self.pkg_store.append([name, version, "%.1f" % (size / 1024)])
            shown += 1
            if shown >= 800:
                break
        self.pkg_label.set_text(self.s["packages_count"] % len(self.packages))

    def update_updates_label(self):
        if self.upgrades is None:
            self.upd_label.set_text("—")
        elif not self.upgrades:
            self.upd_label.set_text(self.s["updates_none"])
        else:
            self.upd_label.set_text(self.s["updates_count"] % len(self.upgrades))

    # -- actions ---------------------------------------------------------
    def on_refresh(self, _btn=None):
        self.load_all()

    def on_pkg_search(self, entry):
        self.fill_packages(entry.get_text())

    def append_log(self, text):
        buf = self.log_view.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        return False

    def ask(self, text):
        """Ask the user, in the moment, before anything privileged happens."""
        dialog = self.Gtk.MessageDialog(
            transient_for=self.win, modal=True,
            message_type=self.Gtk.MessageType.QUESTION,
            buttons=self.Gtk.ButtonsType.OK_CANCEL,
            text=text)
        response = dialog.run()
        dialog.destroy()
        return response == self.Gtk.ResponseType.OK

    def _run_helper(self, args, title, confirmed=False):
        if requires_confirmation(args) and not confirmed:
            # A programming error, not a user-facing one: refuse loudly.
            raise RuntimeError("privileged action without explicit confirmation: %r" % (args,))
        if not have_polkit():
            self.append_log("\n[%s]\n" % self.s["no_polkit"])
            return
        self.append_log("\n$ %s %s\n%s\n" % (HELPER, " ".join(args), self.s["running"]))
        self.notebook.set_current_page(3)

        def worker():
            try:
                proc = subprocess.run(helper_argv(args),
                                      capture_output=True, text=True, timeout=1800)
                output = (proc.stdout or "") + (proc.stderr or "")
                status = self.s["done_ok"] if proc.returncode == 0 else \
                    self.s["done_fail"] % proc.returncode
            except (OSError, subprocess.SubprocessError) as exc:
                output = str(exc)
                status = self.s["done_fail"] % "?"
            self.GLib.idle_add(self.append_log, output + "\n== %s ==\n" % status)
            self.GLib.idle_add(self.load_all)

        threading.Thread(target=worker, daemon=True).start()

    def on_update_lists(self, _btn):
        if not self.ask(self.s["confirm_update_lists"]):
            return
        self._run_helper(["update-lists"], self.s["update_lists"], confirmed=True)

    def on_upgrade(self, _btn):
        count = len(self.upgrades or [])
        if count == 0:
            self.append_log("\n%s\n" % self.s["updates_none"])
            return
        if self.ask(self.s["confirm_upgrade"] % count):
            self._run_helper(["upgrade"], self.s["do_upgrade"], confirmed=True)

    def on_service_action(self, _btn, action):
        model, tree_iter = self.svc_view.get_selection().get_selected()
        if tree_iter is None:
            return
        unit = model[tree_iter][0]
        if not unit.endswith(".service"):
            return
        if action == "stop":
            question = self.s["confirm_stop"] % unit
        else:
            question = self.s["confirm_service"] % (action, unit)
        if not self.ask(question):
            return
        self._run_helper(["service", action, unit], "%s %s" % (action, unit), confirmed=True)


def self_test():
    rel = os_release()
    print("== system")
    print("hostname: %s" % platform.node())
    print("distro: %s" % rel.get("PRETTY_NAME", "?"))
    print("kernel: %s" % platform.release())
    print("arch: %s" % platform.machine())
    print("cpu: %s" % cpu_model())
    print("memory: %s" % memory())
    print("uptime: %s" % uptime())
    for mount, device, usage in disks():
        print("disk: %s %s %s" % (mount, device, usage))
    print("== packages")
    packages = installed_packages()
    print("installed: %d" % len(packages))
    if packages:
        print("sample: %s %s" % (packages[0][0], packages[0][1]))
    print("== services")
    svc = services()
    print("systemd: %s" % ("available" if svc is not None else "not available"))
    if svc:
        print("units: %d" % len(svc))
    print("== updates")
    upgrades = upgradable()
    print("upgradable: %s" % ("unknown" if upgrades is None else len(upgrades)))
    print("== privileges")
    print("pkexec: %s" % ("yes" if shutil.which("pkexec") else "no"))
    print("helper: %s" % ("yes" if os.path.exists(HELPER) else "no"))
    return 0


def main(screenshot=None):
    win = SystemWindow()
    win.win.show_all()

    if screenshot:
        def grab():
            import cairo
            window = win.win.get_window()
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, win.win.get_allocated_width(),
                                         win.win.get_allocated_height())
            win.win.draw(cairo.Context(surface))
            surface.write_to_png(screenshot)
            print("wrote %s" % screenshot)
            win.Gtk.main_quit()
            return False
        win.GLib.timeout_add(2500, grab)

    win.Gtk.main()
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    shot = sys.argv[sys.argv.index("--screenshot") + 1] if "--screenshot" in sys.argv else None
    sys.exit(main(shot))
