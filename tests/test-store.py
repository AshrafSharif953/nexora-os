#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Headless test for the NEXORA Store and its root helper.

Two things matter here: the catalog is a data file a non-programmer can edit, so it
is validated, and the helper is the only root surface, so it is pushed hard: names
that are not in the catalog, shell syntax, option injection, too many packages, and
removing something the desktop needs. It never actually installs anything.

    python3 tests/test-store.py
"""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP = os.path.join(ROOT, "app-store", "nexora-store.py")
HELPER = os.path.join(ROOT, "app-store", "nexora-store-helper")
CATALOG = os.path.join(ROOT, "app-store", "catalog.json")

failures = []


def check(name, condition, detail=""):
    if condition:
        print("ok:   %s" % name)
    else:
        print("FAIL: %s %s" % (name, detail))
        failures.append(name)


def load_module():
    spec = importlib.util.spec_from_file_location("nexora_store", APP)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


store = load_module()
catalog = store.load_catalog(CATALOG)

# ---- the catalog itself
problems = store.validate_catalog(catalog)
check("catalog validates", not problems, "; ".join(problems))
check("catalog has entries", len(catalog["packages"]) >= 40, len(catalog["packages"]))
check("catalog has bundles", len(catalog["bundles"]) >= 3, len(catalog["bundles"]))
check("every package has an Arabic name",
      all(entry.get("name_ar") for entry in catalog["packages"]))
check("every package has an Arabic description",
      all(entry.get("desc_ar") for entry in catalog["packages"]))
check("no entry is in an unknown category",
      {entry["category"] for entry in catalog["packages"]} <=
      {category["id"] for category in catalog["categories"]})
check("the data pack is there", any(bundle["id"] == "bundle-data" for bundle in catalog["bundles"]))
check("the office pack is there", any(bundle["id"] == "bundle-office" for bundle in catalog["bundles"]))
check("the store never points at a paid source",
      "non-free" not in json.dumps(catalog) and "contrib" not in json.dumps(catalog))

# ---- the helper: only catalog names, only package-shaped names
def helper(*args, env_extra=None):
    env = dict(os.environ)
    env["NEXORA_STORE_CATALOG"] = CATALOG
    if env_extra:
        env.update(env_extra)
    result = subprocess.run(["bash", HELPER] + list(args), capture_output=True, text=True,
                            timeout=120, env=env)
    return result.returncode, result.stdout, result.stderr


code, out, err = helper("--check", "install", "python3-pandas", "libreoffice-writer")
check("helper accepts catalog packages", code == 0 and "ok:" in out, err)
code, out, err = helper("--check", "install", "evil-package")
check("helper refuses a package outside the catalog", code == 2 and "not in the NEXORA catalog" in err, err)
for bad in ("python3-pandas; rm -rf /", "$(id)", "../../etc/passwd", "-y", "Python3-Pandas",
            "python3-pandas --force-yes", "a" * 80):
    code, out, err = helper("--check", "install", bad)
    check("helper refuses %r" % bad, code == 2, err.strip().splitlines()[:1])
code, out, err = helper("--check", "install", *["python3-pandas"] * 13)
check("helper refuses more than 12 packages", code == 2 and "too many" in err, err)
code, out, err = helper("--check", "install")
check("helper refuses an action with no packages", code == 2, err)
code, out, err = helper("--check", "upgrade", "python3-pandas")
check("helper refuses an action that is not install or remove", code == 2, err)
code, out, err = helper("--check", "remove", "xfce4-session")
check("helper refuses to remove the desktop", code == 2 and "part of the system" in err, err)
code, out, err = helper("--check", "remove", "lightdm")
check("helper refuses to remove the display manager", code == 2, err)
code, out, err = helper("--check", "install", "python3-pandas", env_extra={"NEXORA_STORE_CATALOG": "/nonexistent"})
check("helper refuses to run without a catalog", code == 4, err)

# ---- the helper really needs root, and really does not act without it
code, out, err = helper("install", "python3-pandas")
check("helper refuses to install as a normal user", code == 3 and "must run as root" in err, err)

# ---- the app's own checks
result = subprocess.run([sys.executable, APP, "--validate"], capture_output=True, text=True, timeout=120)
check("store --validate passes", result.returncode == 0, result.stdout + result.stderr)
result = subprocess.run([sys.executable, APP, "--self-test"], capture_output=True, text=True, timeout=180)
check("store --self-test passes", result.returncode == 0, result.stdout + result.stderr)
result = subprocess.run([sys.executable, APP, "--list"], capture_output=True, text=True, timeout=120)
check("store --list prints Arabic names", "القاهرة" not in result.stdout and "بانداس" in result.stdout,
      result.stdout[:200])
check("store --list prints every bundle", result.stdout.count("bundle-") >= 4)

if failures:
    print("\ntest-store: %d FAILED" % len(failures))
    sys.exit(1)
print("\ntest-store: OK")
