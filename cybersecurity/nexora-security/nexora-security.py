#!/usr/bin/env python3
"""NEXORA Security Centre - the security posture of this machine, and one action.

Everything here is read from the running system: the package lists, the firewall
state, the disks, the listening sockets, the accounts and the login record. Nothing
is invented, and a check that cannot be answered says so with the reason instead of
guessing.

The one thing it can change is the firewall, and only through one small privileged
helper started by pkexec:

    pkexec /usr/local/libexec/nexora-security-helper firewall-enable
    pkexec /usr/local/libexec/nexora-security-helper firewall-disable

The application itself always runs as the normal user, the helper validates its
arguments, and every action asks for confirmation in the window first, every time.

    nexora-security.py --self-test     print every section and exit (no GTK needed)
"""
import os
import shutil
import subprocess
import sys
import threading

HELPER = "/usr/local/libexec/nexora-security-helper"
LISTS_STAMP = "/var/lib/apt/periodic/update-success-stamp"
LISTS_DIR = "/var/lib/apt/lists"

S = {
    "ar": {
        "title": "مركز الأمان",
        "sub": "حالة أمان هذا الجهاز، كما هي الآن",
        "tab_overview": "نظرة عامة",
        "tab_network": "الشبكة",
        "tab_accounts": "الحسابات",
        "tab_actions": "إجراءات",
        "refresh": "تحديث",
        "firewall": "الجدار الناري",
        "updates": "التحديثات",
        "encryption": "تشفير القرص",
        "ports": "المنافذ المفتوحة",
        "users": "حسابات المستخدمين",
        "logins": "سجل الدخول",
        "active": "مُفعَّل",
        "inactive": "غير مُفعَّل",
        "unknown": "غير معروف",
        "up_to_date": "لا توجد تحديثات معلّقة",
        "pending": "%d حزمة قابلة للتحديث",
        "lists_age": "قوائم الحزم عمرها %s",
        "lists_never": "قوائم الحزم لم تُحدَّث قط",
        "no_luks": "لا يوجد قرص مشفّر (الجلسة الحالية تعمل من الـISO)",
        "luks": "%d قرص مشفّر (LUKS)",
        "no_ports": "لا منافذ مُستمِعة",
        "no_sudo": "لا مستخدمين في مجموعة sudo",
        "sudo_users": "%d مستخدم في مجموعة sudo",
        "no_login_log": "سجل الدخول غير متاح: %s",
        "action_firewall_on": "تفعيل الجدار الناري",
        "action_firewall_off": "إيقاف الجدار الناري",
        "confirm_on": "سيتم تفعيل الجدار الناري ورفض الاتصالات الواردة. سيُطلب منك تأكيد صلاحيات المدير بعد ذلك. متابعة؟",
        "confirm_off": "سيتم إيقاف الجدار الناري بالكامل. متابعة؟",
        "no_polkit": "pkexec غير مثبّت، لا يمكن تنفيذ إجراءات تحتاج صلاحيات.",
        "no_ufw": "ufw غير مثبّت على هذا النظام، فلا يوجد جدار ناري يمكن تشغيله من هنا.",
        "running": "جارٍ التنفيذ…",
        "done_ok": "تم بنجاح",
        "done_fail": "فشل (رمز %s)",
        "readonly_note": "كل ما في هذه النافذة للقراءة فقط. الإجراء الوحيد المتاح هو الجدار الناري، وبموافقتك الصريحة.",
        "log": "سجل الإجراءات",
        "action_hint": "الإجراءات تحتاج صلاحيات المدير، وستُطلب منك الموافقة في كل مرة.",
        "not_available": "غير متاح: %s",
    },
    "en": {
        "title": "Security Centre",
        "sub": "The security posture of this machine, as it is now",
        "tab_overview": "Overview",
        "tab_network": "Network",
        "tab_accounts": "Accounts",
        "tab_actions": "Actions",
        "refresh": "Refresh",
        "firewall": "Firewall",
        "updates": "Updates",
        "encryption": "Disk encryption",
        "ports": "Open ports",
        "users": "User accounts",
        "logins": "Login record",
        "active": "active",
        "inactive": "inactive",
        "unknown": "unknown",
        "up_to_date": "nothing pending",
        "pending": "%d packages can be upgraded",
        "lists_age": "package lists are %s old",
        "lists_never": "package lists have never been updated",
        "no_luks": "no encrypted disk (this session runs from the ISO)",
        "luks": "%d encrypted disk(s) (LUKS)",
        "no_ports": "no listening sockets",
        "no_sudo": "no users in the sudo group",
        "sudo_users": "%d user(s) in the sudo group",
        "no_login_log": "login record unavailable: %s",
        "action_firewall_on": "Turn the firewall on",
        "action_firewall_off": "Turn the firewall off",
        "confirm_on": "The firewall will be enabled and incoming connections refused. You will be asked to confirm administrator rights afterwards. Continue?",
        "confirm_off": "The firewall will be switched off completely. Continue?",
        "no_polkit": "pkexec is not installed, so actions that need administrator rights cannot run.",
        "no_ufw": "ufw is not installed on this system, so there is no firewall to switch on from here.",
        "running": "Running…",
        "done_ok": "done",
        "done_fail": "failed (code %s)",
        "readonly_note": "Everything in this window is read-only. The only action is the firewall, and only with your explicit agreement.",
        "log": "Action log",
        "action_hint": "Actions need administrator rights, and you will be asked every time.",
        "not_available": "not available: %s",
    },
}


def ui_lang():
    return "ar" if (os.environ.get("LANG") or os.environ.get("LC_ALL") or "").startswith("ar") else "en"


def run(cmd, timeout=20):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (out.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return ""


# --------------------------------------------------------------------- firewall
def firewall_state():
    """Read-only. `ufw status` needs root, so this reads ufw's own config and the
    service state instead of running a command that would just fail."""
    ufw_present = shutil.which("ufw") is not None or os.path.exists("/usr/sbin/ufw")
    if ufw_present:
        conf = read("/etc/ufw/ufw.conf")
        enabled = any(line.strip() == "ENABLED=yes" for line in conf.splitlines())
        service = run(["systemctl", "is-active", "ufw"])
        state = "active" if (enabled and service == "active") else (
            "inactive" if not enabled else "unknown")
        return {
            "state": state,
            "tool": "ufw",
            "detail": "ufw: ENABLED=%s, service %s" % ("yes" if enabled else "no",
                                                       service or "unknown"),
        }
    rules = run(["nft", "list", "ruleset"])
    if rules:
        return {"state": "active", "tool": "nftables",
                "detail": "nftables: %d rule lines loaded" % len(rules.splitlines())}
    if shutil.which("nft") is None:
        return {"state": "unknown", "tool": None,
                "detail": "no firewall tool installed (no ufw, no nft)"}
    return {"state": "inactive", "tool": "nftables", "detail": "nftables: no rules loaded"}


def firewall_actionable():
    return shutil.which("ufw") is not None or os.path.exists("/usr/sbin/ufw")


# ---------------------------------------------------------------------- updates
def _human_age(seconds):
    if seconds < 3600:
        return "%d min" % max(1, int(seconds // 60))
    if seconds < 86400:
        return "%d h" % int(seconds // 3600)
    return "%d days" % int(seconds // 86400)


def updates_state():
    pending = None
    detail = ""
    if shutil.which("apt-get") is None:
        return {"pending": None, "age": None, "detail": "apt-get not available"}
    out = run(["apt-get", "-s", "-o", "Debug::NoLocking=1", "upgrade"], timeout=60)
    if "Inst " in out:
        pending = sum(1 for line in out.splitlines() if line.startswith("Inst "))
    elif out:
        pending = 0
    age = None
    for path in (LISTS_STAMP, LISTS_DIR):
        try:
            import time
            age = time.time() - os.path.getmtime(path)
            break
        except OSError:
            continue
    if pending is None:
        detail = "apt-get could not answer"
    return {"pending": pending, "age": age, "detail": detail}


# ------------------------------------------------------------------- encryption
def encryption_state():
    out = run(["lsblk", "-o", "NAME,FSTYPE,TYPE", "-n", "-l"])
    if not out:
        return {"luks": 0, "detail": "lsblk not available"}
    devices = [line.split() for line in out.splitlines() if line.strip()]
    luks = [d[0] for d in devices if len(d) >= 2 and d[1] == "crypto_LUKS"]
    return {"luks": len(luks), "devices": luks,
            "detail": ", ".join(luks) if luks else "no crypto_LUKS device"}


# ------------------------------------------------------------------ open ports
def open_ports():
    out = run(["ss", "-tulnH"])
    ports = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        proto = parts[0]
        local = parts[4]
        addr, _, port = local.rpartition(":")
        ports.append({"proto": proto, "addr": addr or "*", "port": port})
    return ports


# --------------------------------------------------------------------- accounts
def user_accounts():
    users = []
    groups = {}
    for line in read("/etc/group").splitlines():
        f = line.split(":")
        if len(f) >= 4:
            groups[f[0]] = [m for m in f[3].split(",") if m]
    privileged = set()
    for name in ("sudo", "wheel", "admin"):
        privileged.update(groups.get(name, []))
    for line in read("/etc/passwd").splitlines():
        f = line.split(":")
        if len(f) < 7:
            continue
        name, uid, shell = f[0], f[2], f[6]
        if not uid.isdigit():
            continue
        uid = int(uid)
        if uid < 1000 or uid >= 65534:
            continue
        users.append({
            "name": name,
            "uid": uid,
            "shell": shell,
            "sudo": name in privileged,
            "groups": [g for g, members in groups.items() if name in members],
        })
    return users


def login_record(limit=20):
    if shutil.which("last") is None:
        return {"entries": [], "error": "last is not installed"}
    out = run(["last", "-n", str(limit), "-w"])
    if not out:
        return {"entries": [], "error": "wtmp is empty or not readable"}
    entries = []
    for line in out.splitlines():
        line = line.strip()
        if not line or line.startswith("wtmp") or line.startswith("reboot"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        entries.append({"user": parts[0], "tty": parts[1], "from": parts[2]})
    if not entries:
        return {"entries": [], "error": "wtmp has no readable login records"}
    return {"entries": entries, "error": ""}


# --------------------------------------------------------------------- actions
def requires_confirmation(args):
    """Every privileged action asks the person first, every time."""
    return bool(args) and args[0] in ("firewall-enable", "firewall-disable")


def helper_argv(args):
    """pkexec, the helper path and each argument separately. Never a shell string."""
    return ["pkexec", HELPER] + list(args)


def have_polkit():
    return shutil.which("pkexec") is not None


def snapshot():
    return {
        "firewall": firewall_state(),
        "updates": updates_state(),
        "encryption": encryption_state(),
        "ports": open_ports(),
        "users": user_accounts(),
        "logins": login_record(),
    }


def self_test():
    snap = snapshot()
    print("firewall:  ", snap["firewall"])
    print("updates:   ", snap["updates"])
    print("encryption:", snap["encryption"])
    print("ports:     ", len(snap["ports"]), snap["ports"][:6])
    print("users:     ", snap["users"])
    print("logins:    ", snap["logins"]["error"] or snap["logins"]["entries"][:5])
    print("polkit:    ", have_polkit(), "| ufw:", firewall_actionable())
    return 0



class SecurityWindow:
    """The GTK front end. Built here rather than at import time so --self-test and the
    tests can use everything above without a display or GTK installed."""

    def __init__(self, Gtk, GLib):
        self.Gtk = Gtk
        self.GLib = GLib
        self.s = S[ui_lang()]
        s = self.s

        # An Arabic window should be laid out right to left, tabs and buttons included.
        if ui_lang() == "ar":
            Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)

        self.win = Gtk.Window(title=s["title"])
        self.win.set_default_size(860, 620)
        self.win.set_border_width(10)
        self.win.connect("destroy", Gtk.main_quit)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.win.add(outer)

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title = Gtk.Label(xalign=0)
        title.set_markup("<b>%s</b>\n<small>%s</small>" % (s["title"], s["sub"]))
        head.pack_start(title, True, True, 0)
        refresh = Gtk.Button(label=s["refresh"])
        refresh.connect("clicked", lambda *_: self.reload())
        head.pack_end(refresh, False, False, 0)
        outer.pack_start(head, False, False, 0)

        self.notebook = Gtk.Notebook()
        outer.pack_start(self.notebook, True, True, 0)

        # ---- overview
        self.overview = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.overview_rows = {}
        for key in ("firewall", "updates", "encryption"):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            name = Gtk.Label(xalign=0)
            name.set_markup("<b>%s</b>" % s[key])
            name.set_size_request(180, -1)
            value = Gtk.Label(xalign=0)
            row.pack_start(name, False, False, 0)
            row.pack_start(value, True, True, 0)
            self.overview.pack_start(row, False, False, 0)
            self.overview_rows[key] = value
        note = Gtk.Label(xalign=0, wrap=True)
        note.set_markup("<small>%s</small>" % s["readonly_note"])
        self.overview.pack_end(note, False, False, 6)
        self.notebook.append_page(self._padded(self.overview), self.Gtk.Label(label=s["tab_overview"]))

        # ---- network
        net_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.ports_store = Gtk.ListStore(str, str, str)
        net_box.pack_start(self._table(self.ports_store, [s["ports"], "", ""]), True, True, 0)
        self.ports_count = Gtk.Label(xalign=0)
        net_box.pack_start(self.ports_count, False, False, 0)
        self.notebook.append_page(self._padded(net_box), self.Gtk.Label(label=s["tab_network"]))

        # ---- accounts
        acc_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.users_store = Gtk.ListStore(str, str, str)
        acc_box.pack_start(self._table(self.users_store, [s["users"], "UID", "sudo"]), False, False, 0)
        acc_box.pack_start(Gtk.Label(label=s["logins"], xalign=0), False, False, 0)
        self.logins_store = Gtk.ListStore(str, str, str)
        acc_box.pack_start(self._table(self.logins_store, ["", "", ""]), True, True, 0)
        self.logins_note = Gtk.Label(xalign=0, wrap=True)
        acc_box.pack_start(self.logins_note, False, False, 0)
        self.notebook.append_page(self._padded(acc_box), self.Gtk.Label(label=s["tab_accounts"]))

        # ---- actions
        act_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        hint = Gtk.Label(xalign=0, wrap=True)
        hint.set_markup("<small>%s</small>" % s["action_hint"])
        act_box.pack_start(hint, False, False, 0)
        self.btn_on = Gtk.Button(label=s["action_firewall_on"])
        self.btn_on.connect("clicked", self.on_firewall_on)
        self.btn_off = Gtk.Button(label=s["action_firewall_off"])
        self.btn_off.connect("clicked", self.on_firewall_off)
        act_box.pack_start(self.btn_on, False, False, 0)
        act_box.pack_start(self.btn_off, False, False, 0)
        self.action_note = Gtk.Label(xalign=0, wrap=True)
        act_box.pack_start(self.action_note, False, False, 0)
        act_box.pack_start(Gtk.Label(label=s["log"], xalign=0), False, False, 0)
        self.log_buffer = Gtk.TextBuffer()
        view = Gtk.TextView(buffer=self.log_buffer)
        view.set_editable(False)
        view.set_cursor_visible(False)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(view)
        act_box.pack_start(scroll, True, True, 0)
        self.notebook.append_page(self._padded(act_box), self.Gtk.Label(label=s["tab_actions"]))

        self.reload()

    # -- helpers ----------------------------------------------------------
    def _padded(self, widget):
        box = self.Gtk.Box(orientation=self.Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(8)
        box.pack_start(widget, True, True, 0)
        return box

    def _table(self, store, headers):
        view = self.Gtk.TreeView(model=store)
        for i, text in enumerate(headers):
            if not text:
                continue
            view.append_column(self.Gtk.TreeViewColumn(text, self.Gtk.CellRendererText(), text=i))
        scroll = self.Gtk.ScrolledWindow()
        scroll.set_policy(self.Gtk.PolicyType.AUTOMATIC, self.Gtk.PolicyType.AUTOMATIC)
        scroll.add(view)
        return scroll

    def log(self, text):
        end = self.log_buffer.get_end_iter()
        self.log_buffer.insert(end, text + "\n")

    # -- data -------------------------------------------------------------
    def reload(self):
        s = self.s
        snap = snapshot()

        fw = snap["firewall"]
        state = {"active": s["active"], "inactive": s["inactive"]}.get(fw["state"], s["unknown"])
        self.overview_rows["firewall"].set_text("%s — %s" % (state, fw["detail"]))

        up = snap["updates"]
        if up["pending"] is None:
            self.overview_rows["updates"].set_text(s["unknown"])
        else:
            text = s["up_to_date"] if up["pending"] == 0 else s["pending"] % up["pending"]
            if up["age"] is not None:
                text += " — " + s["lists_age"] % _human_age(up["age"])
            self.overview_rows["updates"].set_text(text)

        enc = snap["encryption"]
        self.overview_rows["encryption"].set_text(
            s["luks"] % enc["luks"] if enc["luks"] else s["no_luks"])

        self.ports_store.clear()
        for port in snap["ports"]:
            self.ports_store.append([port["proto"], port["addr"], port["port"]])
        self.ports_count.set_text(s["no_ports"] if not snap["ports"] else "%d" % len(snap["ports"]))

        self.users_store.clear()
        for user in snap["users"]:
            self.users_store.append([user["name"], str(user["uid"]),
                                     "yes" if user["sudo"] else "no"])

        self.logins_store.clear()
        logins = snap["logins"]
        if logins["error"]:
            self.logins_note.set_text(s["no_login_log"] % logins["error"])
        else:
            self.logins_note.set_text("")
            for entry in logins["entries"]:
                self.logins_store.append([entry["user"], entry["tty"], entry["from"]])

        if not have_polkit():
            self.action_note.set_text(s["no_polkit"])
            self.btn_on.set_sensitive(False)
            self.btn_off.set_sensitive(False)
        elif not firewall_actionable():
            self.action_note.set_text(s["no_ufw"])
            self.btn_on.set_sensitive(False)
            self.btn_off.set_sensitive(False)
        else:
            self.action_note.set_text("")

    # -- actions ----------------------------------------------------------
    def confirm(self, message):
        dialog = self.Gtk.MessageDialog(
            transient_for=self.win, modal=True, message_type=self.Gtk.MessageType.QUESTION,
            buttons=self.Gtk.ButtonsType.OK_CANCEL, text=message)
        answer = dialog.run()
        dialog.destroy()
        return answer == self.Gtk.ResponseType.OK

    def on_firewall_on(self, *_):
        if self.confirm(self.s["confirm_on"]):
            self.run_action(["firewall-enable"])

    def on_firewall_off(self, *_):
        if self.confirm(self.s["confirm_off"]):
            self.run_action(["firewall-disable"])

    def run_action(self, args):
        argv = helper_argv(args)
        self.log("%s  %s" % (self.s["running"], " ".join(argv)))
        self.btn_on.set_sensitive(False)
        self.btn_off.set_sensitive(False)

        def worker():
            try:
                proc = subprocess.run(argv, capture_output=True, text=True, timeout=180)
                code, out = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
            except (OSError, subprocess.SubprocessError) as exc:
                code, out = -1, str(exc)
            self.GLib.idle_add(self.finish, code, out)

        threading.Thread(target=worker, daemon=True).start()

    def finish(self, code, out):
        verdict = self.s["done_ok"] if code == 0 else self.s["done_fail"] % code
        self.log("%s\n%s" % (verdict, out.strip()[-2000:]))
        self.btn_on.set_sensitive(True)
        self.btn_off.set_sensitive(True)
        self.reload()
        return False

    def run(self):
        self.win.show_all()
        self.Gtk.main()
        return 0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk, GLib
    except (ImportError, ValueError) as exc:
        print("NEXORA Security Centre needs GTK 3: %s" % exc, file=sys.stderr)
        return 1
    return SecurityWindow(Gtk, GLib).run()


if __name__ == "__main__":
    sys.exit(main())
