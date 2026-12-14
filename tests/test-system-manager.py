#!/usr/bin/env python3
"""Headless test for the NEXORA System Manager.

Checks the real data collection on the host it runs on, and checks that the
privileged helper refuses everything it is not supposed to do. It does not run
the GUI and does not perform privileged actions.

    python3 tests/test-system-manager.py
"""
import importlib.util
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


def load_module():
    spec = importlib.util.spec_from_file_location("nexora_system", APP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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

    # privilege policy: every privileged action needs an explicit yes, and the
    # command is always an argv list, never a shell string
    mod = load_module()
    for args in (["update-lists"], ["upgrade"], ["service", "start", "cups.service"],
                 ["service", "stop", "cups.service"], ["service", "restart", "cups.service"]):
        check("confirmation required for %s" % " ".join(args), mod.requires_confirmation(args))
    argv = mod.helper_argv(["service", "restart", "cups.service"])
    check("helper argv is a list starting with pkexec",
          isinstance(argv, list) and argv[0] == "pkexec", str(argv))
    check("helper argv carries the helper path", argv[1] == mod.HELPER, str(argv))
    check("helper argv passes arguments separately, not through a shell",
          argv[2:] == ["service", "restart", "cups.service"], str(argv))
    check("helper argv contains no shell metacharacters",
          not any(any(ch in part for ch in ";|&$`><") for part in argv), str(argv))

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
