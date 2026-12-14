#!/usr/bin/env python3
"""Headless test for the NEXORA System Manager.

Checks the real data collection on the host it runs on, and checks that the
privileged helper refuses everything it is not supposed to do. It does not run
the GUI and does not perform privileged actions.

    python3 tests/test-system-manager.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP = os.path.join(ROOT, "system-manager", "nexora-system", "nexora-system.py")
HELPER = os.path.join(ROOT, "system-manager", "nexora-system", "nexora-system-helper")

failures = []


def check(name, condition, detail=""):
    if condition:
        print("ok:   %s" % name)
    else:
        print("FAIL: %s %s" % (name, detail))
        failures.append(name)


def run(cmd, env=None):
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180,
                          env=env, shell=isinstance(cmd, str))
    return proc.returncode, proc.stdout, proc.stderr


def main():
    env = dict(os.environ)
    env["LANG"] = "ar_EG.UTF-8"

    rc, out, err = run([sys.executable, APP, "--self-test"], env=env)
    check("self-test exits 0", rc == 0, err[-300:])
    for section in ("== system", "== packages", "== services", "== updates", "== privileges"):
        check("self-test prints %s" % section.strip("= "), section in out)
    check("self-test reports a distro", "distro: " in out and "?" not in out.split("distro:")[1].splitlines()[0],
          out[:200])
    packages_line = [l for l in out.splitlines() if l.startswith("installed: ")]
    check("self-test counts installed packages",
          bool(packages_line) and int(packages_line[0].split(":")[1]) > 10, str(packages_line))
    check("self-test reports the memory line", "memory: " in out)

    # helper: argument validation, no privileges needed
    cases_ok = [
        ["--check", "update-lists"],
        ["--check", "upgrade"],
        ["--check", "service", "restart", "cups.service"],
        ["--check", "service", "stop", "systemd-journald.service"],
    ]
    for case in cases_ok:
        rc, out, err = run([HELPER] + case)
        check("helper accepts %s" % " ".join(case[1:]), rc == 0 and "ok:" in out, err[-200:])

    cases_bad = [
        ["--check"],
        ["--check", "update-lists", "extra"],
        ["--check", "rm-rf"],
        ["--check", "service", "restart"],
        ["--check", "service", "explode", "cups.service"],
        ["--check", "service", "restart", "cups.service; rm -rf /"],
        ["--check", "service", "restart", "$(id).service"],
        ["--check", "service", "restart", "cups"],
        ["--check", "service", "restart", "../../etc/passwd"],
        ["--check", "upgrade", "--force"],
    ]
    for case in cases_bad:
        rc, out, err = run([HELPER] + case)
        check("helper refuses %s" % " ".join(case[1:]) or "empty", rc != 0, "exit %s" % rc)

    # helper: refuses to act without root
    rc, out, err = run([HELPER, "update-lists"])
    check("helper refuses to run as non-root", rc == 3, "exit %s %s" % (rc, err[-120:]))

    if failures:
        print("test-system-manager: FAILED (%d)" % len(failures))
        return 1
    print("test-system-manager: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
