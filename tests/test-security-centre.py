#!/usr/bin/env python3
"""Headless test for the NEXORA Security Centre.

Runs the real read-only checks on the machine the test runs on, and checks that the
privileged helper refuses everything it is not supposed to do. It does not open a
window and it never performs a privileged action.

    python3 tests/test-security-centre.py
"""
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP = os.path.join(ROOT, "cybersecurity", "nexora-security", "nexora-security.py")
HELPER = os.path.join(ROOT, "cybersecurity", "nexora-security", "nexora-security-helper")

failures = []


def check(name, condition, detail=""):
    if condition:
        print("ok:   %s" % name)
    else:
        print("FAIL: %s %s" % (name, detail))
        failures.append(name)


def run(cmd, env=None):
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
    return proc.returncode, proc.stdout, proc.stderr


def load_module():
    spec = importlib.util.spec_from_file_location("nexora_security", APP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    env = dict(os.environ, LANG="ar_EG.UTF-8")

    rc, out, err = run([sys.executable, APP, "--self-test"], env=env)
    check("self-test runs without GTK and exits 0", rc == 0, err[-300:])
    for section in ("firewall:", "updates:", "encryption:", "ports:", "users:", "logins:"):
        check("self-test prints %s" % section.rstrip(":"), section in out, out[:300])

    mod = load_module()

    # ---- the read-only checks answer with real values, not placeholders
    fw = mod.firewall_state()
    check("firewall state is one of the three known states",
          fw["state"] in ("active", "inactive", "unknown"), str(fw))
    check("firewall state carries a detail line", bool(fw["detail"]), str(fw))

    up = mod.updates_state()
    check("updates returns an integer count or an explicit unknown",
          up["pending"] is None or isinstance(up["pending"], int), str(up))
    check("updates reports the age of the package lists or None",
          up["age"] is None or up["age"] >= 0, str(up))

    enc = mod.encryption_state()
    check("encryption counts LUKS devices", isinstance(enc["luks"], int), str(enc))
    check("encryption explains itself when there is none",
          enc["luks"] > 0 or "no crypto_LUKS" in enc["detail"], str(enc))

    ports = mod.open_ports()
    check("open ports is a list", isinstance(ports, list), str(ports)[:200])
    check("every port entry has a protocol and a port number",
          all(p.get("proto") and p.get("port", "").isdigit() for p in ports), str(ports)[:200])

    users = mod.user_accounts()
    check("accounts include the user running the test",
          any(u["name"] == os.environ.get("USER") or u["uid"] == os.getuid() for u in users),
          str(users)[:300])
    check("accounts report uid and sudo membership",
          all(isinstance(u["uid"], int) and isinstance(u["sudo"], bool) for u in users))

    logins = mod.login_record()
    check("login record is either entries or a reason",
          bool(logins["entries"]) or bool(logins["error"]), str(logins)[:200])

    snap = mod.snapshot()
    check("snapshot carries all six sections",
          set(snap) == {"firewall", "updates", "encryption", "ports", "users", "logins"},
          str(sorted(snap)))

    # ---- policy: every privileged action is confirmed first, every time
    for action in ("firewall-enable", "firewall-disable"):
        check("'%s' requires confirmation" % action, mod.requires_confirmation([action]))
    check("a read with no action does not require confirmation",
          not mod.requires_confirmation([]))
    check("an unknown action does not silently pass as confirmable",
          not mod.requires_confirmation(["something-else"]))

    argv = mod.helper_argv(["firewall-enable"])
    check("the helper is started through pkexec", argv[0] == "pkexec", str(argv))
    check("the helper path is absolute and separate from its arguments",
          argv[1] == mod.HELPER and argv[2] == "firewall-enable", str(argv))
    check("no argument carries a shell metacharacter",
          not any(ch in " ".join(argv) for ch in ";|&$`\n"), str(argv))

    # ---- the helper itself: validation without privileges
    for good in ("firewall-enable", "firewall-disable"):
        rc, out, err = run(["bash", HELPER, "--check", good])
        check("helper --check accepts %s" % good, rc == 0, err[-200:])

    bad_cases = [
        [],
        ["--check", "firewall-enable", "extra"],
        ["firewall-enable", "now"],
        ["ufw", "enable"],
        ["firewall-enable; rm -rf /"],
        ["$(id)"],
        ["../../etc/passwd"],
        ["install", "nmap"],
        ["firewall-disable", "--force"],
        ["FIREWALL-ENABLE"],
    ]
    for bad in bad_cases:
        rc, out, err = run(["bash", HELPER, "--check"] + bad)
        check("helper refuses %r" % (bad,), rc != 0, "exit %s: %s" % (rc, out))

    rc, out, err = run(["bash", HELPER, "firewall-enable"])
    check("helper refuses to run as a non-root user", rc == 3, "exit %s: %s" % (rc, err[-200:]))

    # ---- nothing offensive ships in this round
    source = open(APP, encoding="utf-8").read()
    for banned in ("nmap", "masscan", "hydra", "sqlmap", "aircrack", "metasploit"):
        check("no offensive tooling referenced (%s)" % banned, banned not in source.lower())

    if failures:
        print("test-security-centre: FAILED (%d)" % len(failures))
        return 1
    print("test-security-centre: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
