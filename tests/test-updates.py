#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Headless test for NEXORA Updates and the interface-language switch.

Nothing here installs anything or touches the real system: the helper is only ever
asked to validate arguments, the state file is written to a temporary directory, and
the language switch is pointed at a temporary home.

    python3 tests/test-updates.py
"""
import importlib.util
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP = os.path.join(ROOT, "updates", "nexora-updates.py")
HELPER = os.path.join(ROOT, "updates", "nexora-updates-helper")
SYSTEM = os.path.join(ROOT, "system-manager", "nexora-system", "nexora-system.py")

failures = []


def check(name, condition, detail=""):
    if condition:
        print("ok:   %s" % name)
    else:
        print("FAIL: %s %s" % (name, detail))
        failures.append(name)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


updates = load(APP, "nexora_updates")

# ---- parsing what apt prints
sample = ("Listing... Done\n"
          "bash/trixie 5.2.37-1 amd64 [upgradable from: 5.2.21-2]\n"
          "firefox-esr/trixie-security 128.5.0esr-1 amd64 [upgradable from: 128.4.0esr-1]\n")
check("apt output parses", updates.parse_upgradable(sample) ==
      [("bash", "5.2.21-2", "5.2.37-1"),
       ("firefox-esr", "128.4.0esr-1", "128.5.0esr-1")],
      updates.parse_upgradable(sample))
check("the listing header is ignored", updates.parse_upgradable("Listing... Done\n") == [])
check("junk lines are ignored", updates.parse_upgradable("hello\n\nworld") == [])

# ---- version comparison for the release check
check("0.10.0 is newer than 0.9.0", updates.is_newer("0.10.0", "0.9.0"))
check("0.9.0 is not newer than 0.10.0", not updates.is_newer("0.9.0", "0.10.0"))
check("the same version is not newer", not updates.is_newer("0.7.0", "0.7.0"))
check("an empty version parses to zero", updates.parse_version("") == (0,))
check("a version with a suffix parses", updates.parse_version("0.7.0+deb13") == (0, 7, 0, 13))

# ---- the state file, written somewhere harmless
tmp = tempfile.mkdtemp(prefix="nexora-updates-test-")
updates.STATE_FILE = os.path.join(tmp, "updates.state")
code = updates.write_state()
check("write_state succeeds", code == 0, code)
state = updates.read_state()
check("state has a timestamp", "checked_at" in state, state)
check("state has a count", isinstance(state.get("count"), int), state)
check("state lists packages", isinstance(state.get("packages"), list), state)

# ---- the helper: only two commands, no arguments, root only
def helper(*args):
    result = subprocess.run(["bash", HELPER] + list(args), capture_output=True, text=True, timeout=120)
    return result.returncode, result.stdout, result.stderr


code, out, err = helper("--check", "refresh")
check("helper accepts refresh", code == 0 and "ok:" in out, err)
code, out, err = helper("--check", "upgrade")
check("helper accepts upgrade", code == 0, err)
for bad in ("install", "remove", "refresh --force", "upgrade bash", "", "REFRESH"):
    code, out, err = helper("--check", bad) if bad else helper("--check")
    check("helper refuses %r" % bad, code == 2, err)
code, out, err = helper("refresh")
check("helper refuses to run as a normal user", code == 3 and "must run as root" in err, err)

# ---- the app's own checks
result = subprocess.run([sys.executable, APP, "--self-test"], capture_output=True, text=True, timeout=180)
check("updates --self-test passes", result.returncode == 0, result.stdout + result.stderr)
result = subprocess.run([sys.executable, APP, "--check"], capture_output=True, text=True, timeout=180)
check("updates --check runs without a display", result.returncode == 0, result.stdout + result.stderr)
check("updates --check reports a count", "upgradable:" in result.stdout, result.stdout[:120])

# ---- the interface language switch, pointed at a temporary home
system = load(SYSTEM, "nexora_system")
home = tempfile.mkdtemp(prefix="nexora-home-")
old_home = os.environ.get("HOME")
os.environ["HOME"] = home
try:
    written = system.write_user_language("en")
    check("language switch writes en_US", written == "en_US.UTF-8", written)
    text = open(os.path.join(home, ".xsessionrc"), encoding="utf-8").read()
    check("xsessionrc exports the language", "export LANGUAGE=en" in text, text)
    check("xsessionrc has one marked block", text.count(system.LANGUAGE_BLOCK_BEGIN) == 1, text)
    system.write_user_language("ar")
    text = open(os.path.join(home, ".xsessionrc"), encoding="utf-8").read()
    check("switching back rewrites the same block", text.count(system.LANGUAGE_BLOCK_BEGIN) == 1, text)
    check("switching back exports Arabic", "export LANGUAGE=ar" in text, text)
    system.write_user_language("en")
    text = open(os.path.join(home, ".xsessionrc"), encoding="utf-8").read()
    check("switching again does not grow the file", text.count("export LANG=") == 1, text)
finally:
    if old_home is None:
        os.environ.pop("HOME", None)
    else:
        os.environ["HOME"] = old_home

if failures:
    print("\ntest-updates: %d FAILED" % len(failures))
    sys.exit(1)
print("\ntest-updates: OK")
