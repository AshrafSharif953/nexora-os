#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NEXORA Store - the free software the image leaves out, one click away.

The ISO has to stay under the 2 GiB GitHub release limit, so the office suite and
the Python data stack are not inside it. They are one click from here instead: every
entry is a real Debian 13 package from the free `main` archive, the catalog is
Arabic-first, and the install itself is the system's own apt-get, run as root by a
small helper that accepts nothing outside this catalog.

Nothing in this store costs money and nothing here is a mockup: an entry that cannot
be installed says so, and the store prints the real output of apt.

    nexora-store.py --self-test     validate the catalog and print what is installed
    nexora-store.py --list          the catalog as text
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading

HELPER = "/usr/local/libexec/nexora-store-helper"
SYSTEM_CATALOG = "/usr/share/nexora/store/catalog.json"
HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_NAME = re.compile(r"^[a-z0-9][a-z0-9+.-]{1,60}$")

S = {
    "title": "متجر نكسورا",
    "subtitle": "برامج حرّة ومجانية من مستودع دبيان",
    "search": "ابحث عن برنامج…",
    "all": "كل البرامج",
    "bundles": "حزم جاهزة",
    "install": "تثبيت",
    "remove": "إزالة",
    "installed": "مثبّت",
    "not_installed": "غير مثبّت",
    "working": "جارٍ العمل…",
    "confirm_title": "تأكيد التثبيت",
    "confirm_remove_title": "تأكيد الإزالة",
    "confirm_body": "الحزم التالية ستُثبَّت من مستودع دبيان:",
    "confirm_body_remove": "الحزم التالية ستُزال:",
    "size_unknown": "الحجم غير معروف (قوائم الحزم قديمة أو لا يوجد اتصال).",
    "size_line": "سيُنزَّل %s، ويشغل بعد التثبيت %s.",
    "offline": "لا يوجد اتصال بالإنترنت. التثبيت يحتاج اتصالًا، لكن بقية المتجر تعمل بدونه.",
    "no_polkit": "pkexec غير مثبّت، فلا يمكن التثبيت من هنا.",
    "free": "مجاني",
    "done": "تم",
    "failed": "فشل",
    "empty": "لا يوجد برنامج مطابق",
    "refresh": "تحديث الحالة",
    "log_title": "مخرجات apt",
}

AR = {
    "install": "تثبيت", "remove": "إزالة", "bundle": "حزمة",
}


# ---------------------------------------------------------------- catalog

def catalog_path():
    for path in (SYSTEM_CATALOG, os.path.join(HERE, "catalog.json")):
        if os.path.exists(path):
            return path
    raise SystemExit("nexora-store: no catalog found")


def load_catalog(path=None):
    path = path or catalog_path()
    with open(path, encoding="utf-8") as handle:
        catalog = json.load(handle)
    catalog["_path"] = path
    return catalog


def catalog_packages(catalog):
    """Every package the catalog can touch: single entries and bundle members."""
    names = []
    for entry in catalog.get("packages", []):
        names.append(entry["id"])
    for bundle in catalog.get("bundles", []):
        names.extend(bundle.get("packages", []))
    return names


def validate_catalog(catalog):
    """Everything the store and its root helper rely on. Returns a list of problems."""
    problems = []
    categories = {entry.get("id") for entry in catalog.get("categories", [])}
    seen = set()
    for entry in catalog.get("packages", []):
        for key in ("id", "name_ar", "name_en", "desc_ar", "category"):
            if not entry.get(key):
                problems.append("package %r has no %s" % (entry.get("id"), key))
        if not PACKAGE_NAME.match(entry.get("id", "")):
            problems.append("package id is not a Debian package name: %r" % entry.get("id"))
        if entry.get("id") in seen:
            problems.append("duplicate package id: %r" % entry.get("id"))
        seen.add(entry.get("id"))
        if entry.get("category") not in categories:
            problems.append("package %r is in an unknown category %r"
                            % (entry.get("id"), entry.get("category")))
    bundle_ids = set()
    for bundle in catalog.get("bundles", []):
        if bundle.get("id") in bundle_ids:
            problems.append("duplicate bundle id: %r" % bundle.get("id"))
        bundle_ids.add(bundle.get("id"))
        for key in ("id", "name_ar", "desc_ar", "packages"):
            if not bundle.get(key):
                problems.append("bundle %r has no %s" % (bundle.get("id"), key))
        if not bundle.get("packages"):
            problems.append("bundle %r is empty" % bundle.get("id"))
        for name in bundle.get("packages", []):
            if not PACKAGE_NAME.match(name):
                problems.append("bundle %r has a name that is not a package: %r"
                                % (bundle.get("id"), name))
            if name not in seen:
                problems.append("bundle %r installs %r, which is not a catalog entry"
                                % (bundle.get("id"), name))
    for name in catalog.get("protected", []):
        if not PACKAGE_NAME.match(name):
            problems.append("protected entry is not a package name: %r" % name)
    return problems


# ---------------------------------------------------------------- system state

def installed(packages):
    """Which of these packages are installed, from dpkg itself."""
    if not packages:
        return {}
    state = {}
    for name in packages:
        try:
            result = subprocess.run(
                ["dpkg-query", "-W", "-f=${Status}", name],
                capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            state[name] = False
            continue
        state[name] = "install ok installed" in result.stdout
    return state


def online(timeout=2.5):
    """Is there a network that can reach the Debian archive? A quick TCP probe, so the
    store can say why an install will not work instead of failing halfway."""
    for host, port in (("deb.debian.org", 80), ("deb.debian.org", 443), ("1.1.1.1", 443)):
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            continue
    return False


def estimate(packages):
    """What apt says it will download and install, without changing anything."""
    if not packages:
        return None
    try:
        result = subprocess.run(
            ["apt-get", "-s", "--no-install-recommends", "install"] + list(packages),
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    download = after = None
    for line in result.stdout.splitlines():
        if line.startswith("Need to get"):
            download = line.split("Need to get", 1)[1].split(".")[0].strip()
        elif "After this operation" in line:
            after = line.split("After this operation", 1)[1].split("of additional disk space")[0]
            after = after.replace("will be used", "").replace(",", "").strip()
    return {"download": download, "after": after}


def helper_available():
    return shutil.which("pkexec") is not None and os.path.exists(HELPER)


def run_helper(action, packages, on_line=None):
    """pkexec, the helper and each package as its own argument. Never a shell string."""
    argv = ["pkexec", HELPER, action] + list(packages)
    try:
        process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, bufsize=1)
    except OSError as error:
        return 1, "nexora-store: %s" % error
    lines = []
    for line in process.stdout:
        lines.append(line.rstrip("\n"))
        if on_line:
            on_line(line.rstrip("\n"))
    code = process.wait()
    return code, "\n".join(lines)


# ---------------------------------------------------------------- self test

def self_test():
    catalog = load_catalog()
    problems = validate_catalog(catalog)
    if problems:
        for problem in problems:
            print("FAIL: %s" % problem)
        return 1
    packages = catalog["packages"]
    bundles = catalog["bundles"]
    print("ok: catalog %s has %d packages in %d categories and %d bundles"
          % (os.path.basename(catalog["_path"]), len(packages), len(catalog["categories"]), len(bundles)))
    state = installed(catalog_packages(catalog))
    present = sum(1 for value in state.values() if value)
    print("ok: dpkg answered for %d packages, %d installed on this machine"
          % (len(state), present))
    print("ok: network %s" % ("reachable" if online() else "not reachable"))
    print("ok: helper %s" % ("present" if helper_available() else "not installed here"))
    return 0


def print_catalog():
    catalog = load_catalog()
    state = installed(catalog_packages(catalog))
    for category in catalog["categories"]:
        print("[%s]" % category["name_ar"])
        for entry in catalog["packages"]:
            if entry["category"] == category["id"]:
                print("  %-26s %-28s %s" % (entry["id"], entry["name_ar"],
                                            "مثبّت" if state.get(entry["id"]) else ""))
    print("[حزم]")
    for bundle in catalog["bundles"]:
        print("  %-12s %-28s %s" % (bundle["id"], bundle["name_ar"],
                                    "، ".join(bundle["packages"])))
    return 0


# ---------------------------------------------------------------- window

def main_window(screenshot=None):                     # pragma: no cover - needs a display
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib, Pango

    Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)

    class StoreWindow(Gtk.Window):
        def __init__(self, screenshot=None):
            Gtk.Window.__init__(self, title="NEXORA Store · %s" % S["title"])
            self.set_default_size(1120, 720)
            self.catalog = load_catalog()
            self.state = installed(catalog_packages(self.catalog))
            self.filter_text = ""
            self.active_category = None

            header = Gtk.HeaderBar()
            header.set_show_close_button(True)
            header.set_title("NEXORA Store")
            header.set_subtitle(S["subtitle"])
            self.set_titlebar(header)
            # built before the list, because filling the list already reports a count
            self.status = Gtk.Statusbar()

            self.search = Gtk.SearchEntry()
            self.search.set_placeholder_text(S["search"])
            self.search.set_size_request(260, -1)
            self.search.connect("search-changed", self.on_search)
            header.pack_start(self.search)

            refresh = Gtk.Button.new_from_icon_name("view-refresh", Gtk.IconSize.BUTTON)
            refresh.set_tooltip_text(S["refresh"])
            refresh.connect("clicked", self.on_refresh)
            header.pack_start(refresh)

            root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            root.pack_start(self.build_categories(), False, False, 0)
            root.pack_start(self.build_list(), True, True, 0)

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.pack_start(root, True, True, 0)
            box.pack_start(self.status, False, False, 0)
            self.add(box)

            if not online():
                self.status.push(0, S["offline"])
            if not shutil.which("pkexec"):
                self.status.push(0, S["no_polkit"])
            if screenshot:
                GLib.timeout_add(2500, self.grab, screenshot)
            self.connect("destroy", Gtk.main_quit)

        def grab(self, path):
            """Draw the window into an image and quit. This renders the widget tree with
            cairo instead of reading the X window back, which the store's long list
            upsets on some servers."""
            import cairo
            width = self.get_allocated_width()
            height = self.get_allocated_height()
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
            self.draw(cairo.Context(surface))
            surface.write_to_png(path)
            print("wrote %s" % path)
            Gtk.main_quit()
            return False

        def build_categories(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            box.set_border_width(10)
            box.set_size_request(220, -1)
            listbox = Gtk.ListBox()
            listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
            self.category_rows = []
            for label, value in [(S["all"], None)] + \
                    [(entry["name_ar"], entry["id"]) for entry in self.catalog["categories"]]:
                row = Gtk.ListBoxRow()
                text = Gtk.Label(label=label, xalign=1.0)
                text.set_margin_top(6)
                text.set_margin_bottom(6)
                row.add(text)
                row.value = value
                listbox.add(row)
                self.category_rows.append(row)
            listbox.select_row(self.category_rows[0])
            listbox.connect("row-selected", self.on_category)
            scroller = Gtk.ScrolledWindow()
            scroller.add(listbox)
            box.pack_start(scroller, True, True, 0)
            return box

        def build_list(self):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            box.set_border_width(10)
            self.listbox = Gtk.ListBox()
            self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
            self.listbox.set_sort_func(lambda a, b: 0)
            scroller = Gtk.ScrolledWindow()
            scroller.add(self.listbox)
            box.pack_start(scroller, True, True, 0)
            self.populate()
            return box

        def populate(self):
            for child in self.listbox.get_children():
                self.listbox.remove(child)
            needle = self.filter_text.strip().lower()
            shown = 0
            for bundle in self.catalog["bundles"]:
                if self.matches(bundle, needle, bundle=True):
                    self.listbox.add(self.build_row(bundle, bundle=True))
                    shown += 1
            for entry in self.catalog["packages"]:
                if self.matches(entry, needle):
                    self.listbox.add(self.build_row(entry))
                    shown += 1
            self.listbox.show_all()
            self.status.push(0, "%d برنامج" % shown)

        def matches(self, entry, needle, bundle=False):
            if self.active_category and entry.get("category") != self.active_category:
                return False
            if not needle:
                return True
            haystack = " ".join([entry.get("name_ar", ""), entry.get("name_en", ""),
                                 entry.get("id", ""), entry.get("desc_ar", ""),
                                 " ".join(entry.get("packages", []))]).lower()
            return needle in haystack

        def build_row(self, entry, bundle=False):
            row = Gtk.ListBoxRow()
            grid = Gtk.Grid(column_spacing=12, row_spacing=2)
            grid.set_border_width(8)

            title = Gtk.Label(xalign=1.0)
            title.set_markup("<b>%s</b>%s" % (
                GLib.markup_escape_text(entry["name_ar"]),
                "  <small>%s</small>" % GLib.markup_escape_text(S.get("free", ""))))
            grid.attach(title, 0, 0, 1, 1)

            subtitle = Gtk.Label(xalign=1.0)
            subtitle.set_markup("<small>%s</small>" % GLib.markup_escape_text(
                entry.get("name_en", "") or "، ".join(entry.get("packages", []))))
            grid.attach(subtitle, 0, 1, 1, 1)

            desc = Gtk.Label(label=entry.get("desc_ar", ""), xalign=1.0)
            desc.set_line_wrap(True)
            desc.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
            desc.set_max_width_chars(90)
            desc.get_style_context().add_class("dim-label")
            grid.attach(desc, 0, 2, 1, 1)

            packages = entry.get("packages", [entry["id"]])
            if bundle:
                packages = entry["packages"]
            all_installed = all(self.state.get(name) for name in packages)
            label = Gtk.Label(label=S["installed"] if all_installed else S["not_installed"])
            grid.attach(label, 1, 0, 1, 1)

            button = Gtk.Button(label=S["remove"] if all_installed else S["install"])
            button.connect("clicked", self.on_action, entry, bundle, all_installed)
            grid.attach(button, 2, 0, 1, 3)
            row.add(grid)
            return row

        def on_search(self, widget):
            self.filter_text = widget.get_text()
            self.populate()

        def on_category(self, _listbox, row):
            self.active_category = row.value if row is not None else None
            self.populate()

        def on_refresh(self, _button):
            self.state = installed(catalog_packages(self.catalog))
            self.populate()

        def on_action(self, _button, entry, bundle, removing):
            packages = entry.get("packages", [entry["id"]]) if bundle else [entry["id"]]
            if not shutil.which("pkexec") or not os.path.exists(HELPER):
                self.message(S["no_polkit"])
                return
            if not removing and not online():
                self.message(S["offline"])
                return
            sizes = estimate(packages) if not removing else None
            detail = "\n".join(packages)
            if sizes and (sizes.get("download") or sizes.get("after")):
                detail += "\n\n" + S["size_line"] % (sizes.get("download") or "—",
                                                     sizes.get("after") or "—")
            elif not removing:
                detail += "\n\n" + S["size_unknown"]
            dialog = Gtk.MessageDialog(
                transient_for=self, flags=0, message_type=Gtk.MessageType.QUESTION,
                buttons=Gtk.ButtonsType.OK_CANCEL,
                text=S["confirm_remove_title"] if removing else S["confirm_title"])
            dialog.format_secondary_text(
                (S["confirm_body_remove"] if removing else S["confirm_body"]) + "\n\n" + detail)
            response = dialog.run()
            dialog.destroy()
            if response != Gtk.ResponseType.OK:
                return
            self.run_in_background("remove" if removing else "install", packages)

        def run_in_background(self, action, packages):
            log_window = Gtk.Window(transient_for=self, title=S["log_title"])
            log_window.set_default_size(760, 420)
            scroller = Gtk.ScrolledWindow()
            view = Gtk.TextView()
            view.set_editable(False)
            view.set_monospace(True)
            view.get_buffer().set_text(S["working"] + "\n")
            scroller.add(view)
            log_window.add(scroller)
            log_window.show_all()
            self.status.push(0, S["working"])

            def append(line):
                end = view.get_buffer().get_end_iter()
                view.get_buffer().insert(end, line + "\n")
                mark = view.get_buffer().create_mark(None, view.get_buffer().get_end_iter(), False)
                view.scroll_mark_onscreen(mark)
                return False

            def worker():
                code, _output = run_helper(action, packages,
                                           on_line=lambda line: GLib.idle_add(append, line))
                def finish():
                    append("— %s (%d)" % (S["done"] if code == 0 else S["failed"], code))
                    self.state = installed(catalog_packages(self.catalog))
                    self.populate()
                    self.status.push(0, S["done"] if code == 0 else S["failed"])
                    return False
                GLib.idle_add(finish)

            threading.Thread(target=worker, daemon=True).start()

        def message(self, text):
            dialog = Gtk.MessageDialog(transient_for=self, flags=0,
                                       message_type=Gtk.MessageType.INFO,
                                       buttons=Gtk.ButtonsType.CLOSE, text=text)
            dialog.run()
            dialog.destroy()

    window = StoreWindow(screenshot)
    window.show_all()
    Gtk.main()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        return self_test()
    if "--list" in argv:
        return print_catalog()
    if "--screenshot" in argv:
        path = argv[argv.index("--screenshot") + 1]
        main_window(path)
        return 0
    if "--validate" in argv:
        problems = validate_catalog(load_catalog())
        for problem in problems:
            print("FAIL: %s" % problem)
        print("ok: catalog is valid" if not problems else "catalog has %d problems" % len(problems))
        return 0 if not problems else 1
    main_window()
    return 0


if __name__ == "__main__":
    sys.exit(main())
