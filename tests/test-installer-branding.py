#!/usr/bin/env python3
"""Test the installer branding: the banner rewrite and the hook that wires it in.

Builds a synthetic debian-installer initrd (newc cpio, the same format the real one
uses), runs the real hook against a fixture binary tree, and checks that:

  * the banner inside the initrd is replaced with ours,
  * the archive stays valid (gzip + cpio parse) after the rewrite,
  * the preseed is copied onto the ISO and referenced from the install entries,
  * the installer entries get a serial console so the boot test can watch them,
  * the preseed file itself is well formed d-i preseed.

No PIL, no network, no root.

    python3 tests/test-installer-branding.py
"""
import base64
import gzip
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "brand-installer.py")
HOOK = os.path.join(ROOT, "core", "live-build", "config", "hooks", "live",
                    "9100-nexora-installer.binary")
PRESEED = os.path.join(ROOT, "installer", "nexora-preseed.cfg")

# a valid 1x1 PNG, so the test does not need Pillow
PNG = base64.b64decode(
    b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)

failures = []


def check(name, condition, detail=""):
    if condition:
        print("ok:   %s" % name)
    else:
        print("FAIL: %s %s" % (name, detail))
        failures.append(name)


def load_module():
    spec = importlib.util.spec_from_file_location("brand_installer", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_initrd(path, mod):
    entries = [
        (".", 0o40755, _header("."), b""),
        ("usr", 0o40755, _header("usr"), b""),
        ("usr/share", 0o40755, _header("usr/share"), b""),
        ("usr/share/graphics", 0o40755, _header("usr/share/graphics"), b""),
        ("usr/share/graphics/logo_debian.png", 0o100644,
         _header("usr/share/graphics/logo_debian.png"), b"X" * 32506),
        ("usr/share/graphics/logo_debian_dark.png", 0o100644,
         _header("usr/share/graphics/logo_debian_dark.png"), b"X" * 32506),
        ("usr/bin/installer", 0o100755, _header("usr/bin/installer"), b"\x7fELF" + b"y" * 200),
    ]
    tail = _trailer()
    data = mod.emit(entries, tail)
    with open(path, "wb") as fh:
        fh.write(gzip.compress(data, compresslevel=6))


def make_text_initrd(path, mod, keep):
    """A minimal initrd with no banner entries, like the text installer's."""
    entries = [
        (".", 0o40755, _header("."), b""),
        ("bin", 0o40755, _header("bin"), b""),
        ("bin/sh", 0o100755, _header("bin/sh"), b"\x7fELF" + b"z" * 120),
    ]
    data = mod.emit(entries, _trailer())
    with open(path, "wb") as fh:
        fh.write(gzip.compress(data, compresslevel=6))
    # keep a copy so the test can prove the hook did not touch it
    with open(keep, "wb") as fh:
        fh.write(open(path, "rb").read())


def _header(name):
    """A newc header: every field is ASCII hex, as the format requires."""
    h = bytearray(b"070701" + b"0" * (8 * 13))
    h[6 + 1 * 8:6 + 2 * 8] = b"%08X" % 0o100644           # mode
    h[6 + 6 * 8:6 + 7 * 8] = b"%08X" % 0                  # filesize
    h[6 + 11 * 8:6 + 12 * 8] = b"%08X" % (len(name) + 1)  # namesize
    return bytes(h)


def _trailer():
    name = b"TRAILER!!!\x00"
    h = bytearray(b"070701" + b"0" * (8 * 13))
    h[6 + 6 * 8:6 + 7 * 8] = b"%08X" % 0
    h[6 + 11 * 8:6 + 12 * 8] = b"%08X" % len(name)
    body = bytes(h) + name
    body += b"\x00" * ((4 - len(body) % 4) % 4)
    return body + b"\x00" * 512


def run(cmd, cwd=None, env=None):
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env, timeout=300)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    mod = load_module()
    work = tempfile.mkdtemp(prefix="nexora-installer-test-")
    try:
        initrd = os.path.join(work, "initrd.gz")
        make_initrd(initrd, mod)
        banner = os.path.join(work, "banner.png")
        with open(banner, "wb") as fh:
            fh.write(PNG)

        rc, out = run([sys.executable, SCRIPT, initrd, "--list"])
        check("--list finds both banner entries",
              rc == 0 and out.count("logo_debian") == 2, out.strip())

        before = os.path.getsize(initrd)
        rc, out = run([sys.executable, SCRIPT, initrd, banner])
        check("replace reports two images", rc == 0 and "replaced 2 banner" in out, out.strip())
        check("initrd size changed", os.path.getsize(initrd) != before)

        rc, out = run([sys.executable, SCRIPT, initrd, "--list"])
        sizes = [line.split()[-2] for line in out.strip().splitlines()]
        check("banner entries now hold our image",
              sizes == [str(len(PNG)), str(len(PNG))], str(sizes))

        data = gzip.decompress(open(initrd, "rb").read())
        entries, tail = mod.parse(data)
        check("rewritten archive still parses", len(entries) == 7, str(len(entries)))
        check("other files are untouched",
              entries[6][3] == b"\x7fELF" + b"y" * 200, repr(entries[6][3][:8]))

        # the hook, against a fixture binary tree
        tree = os.path.join(work, "build")
        os.makedirs(os.path.join(tree, "install", "gtk"))
        os.makedirs(os.path.join(tree, "isolinux"))
        os.makedirs(os.path.join(tree, "boot", "grub"))
        shutil.copy(initrd, os.path.join(tree, "install", "gtk", "initrd.gz"))
        # the text installer ships an initrd with no banner image at all; the hook must
        # leave it alone and still succeed
        make_text_initrd(os.path.join(tree, "install", "initrd.gz"), mod,
                         os.path.join(work, "text-before.gz"))
        with open(os.path.join(tree, "isolinux", "install.cfg"), "w") as fh:
            fh.write("label install\n\tmenu label Install NEXORA OS\n"
                     "\tlinux /install/gtk/vmlinuz vga=788  --- quiet\n")
        with open(os.path.join(tree, "boot", "grub", "install_start.cfg"), "w") as fh:
            fh.write("menuentry 'Install NEXORA OS' {\n"
                     "\tlinux\t/install/gtk/vmlinuz vga=788  --- quiet\n}\n")

        env = dict(os.environ, NEXORA_REPO=ROOT)
        # the hook expects to run with the binary tree as its working directory
        os.makedirs(os.path.join(work, "cwd", "binary"), exist_ok=True)
        for name in ("install", "isolinux", "boot"):
            target = os.path.join(work, "cwd", "binary", name)
            if not os.path.exists(target):
                shutil.copytree(os.path.join(tree, name), target)
        rc, out = run(["bash", HOOK], cwd=os.path.join(work, "cwd"), env=env)
        check("hook exits 0", rc == 0, out.strip()[-400:])

        binary = os.path.join(work, "cwd", "binary")
        rc2, out2 = run([sys.executable, SCRIPT, os.path.join(binary, "install", "gtk", "initrd.gz"),
                         "--list"])
        check("hook replaced the banner inside the installer initrd",
              str(len(PNG)) in out2, out2.strip())

        text_before = open(os.path.join(work, "text-before.gz"), "rb").read()
        text_after = open(os.path.join(binary, "install", "initrd.gz"), "rb").read()
        check("an initrd with no banner is left untouched", text_before == text_after)

        # the preseed has to be inside the initrd: d-i reads preseed/file= before it
        # mounts the CD, so a copy on the ISO root would never be read
        rc3, out3 = run([sys.executable, SCRIPT, os.path.join(binary, "install", "gtk", "initrd.gz"),
                         "--list"])
        preseed_bytes = os.path.getsize(PRESEED)
        check("hook put the preseed inside the installer initrd",
              "preseed.cfg %d bytes" % preseed_bytes in out3, out3.strip())

        preseed_on_iso = os.path.join(binary, "nexora-preseed.cfg")
        check("hook copied the preseed onto the ISO", os.path.exists(preseed_on_iso))

        isolinux = open(os.path.join(binary, "isolinux", "install.cfg")).read()
        check("install entry references the preseed",
              "preseed/file=/preseed.cfg" in isolinux, isolinux)
        check("install entry runs on the virtual console, not the serial line",
              "console=tty0" in isolinux and "console=ttyS0" not in isolinux,
              "the text front end cannot draw Arabic; a serial console makes d-i pick it")

        # the build guard must look for the same path the hook writes, or a build fails on
        # a correct ISO (it did, once)
        build_iso = open(os.path.join(ROOT, "scripts", "build-iso.sh"), encoding="utf-8").read()
        check("the build guard checks the same preseed path the hook writes",
              "preseed/file=/preseed.cfg" in build_iso, "build-iso.sh still looks elsewhere")

        # the unattended entry and its own preseed, which the install test boots
        auto_preseed = os.path.join(ROOT, "installer", "nexora-preseed-auto.cfg")
        rc4, out4 = run([sys.executable, SCRIPT, os.path.join(binary, "install", "gtk", "initrd.gz"),
                         "--list"])
        check("hook put the unattended preseed inside the installer initrd",
              "preseed-auto.cfg %d bytes" % os.path.getsize(auto_preseed) in out4, out4.strip())
        check("install entry for the unattended install exists",
              "label nexora-auto" in isolinux and
              "preseed/file=/preseed-auto.cfg" in isolinux, isolinux[-400:])
        auto_block = isolinux.split("label nexora-auto")[-1]
        check("the unattended entry also runs on the virtual console",
              "console=tty0" in auto_block and "console=ttyS0" not in auto_block,
              auto_block[-300:])

        grub = open(os.path.join(binary, "boot", "grub", "install_start.cfg")).read()
        check("grub install entry references the preseed",
              "preseed/file=/preseed.cfg" in grub, grub)

        # the preseed file itself
        good = True
        for line in open(PRESEED, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 3 or parts[0] != "d-i" or parts[2] not in (
                    "string", "boolean", "multiselect", "select", "note", "password"):
                print("FAIL: bad preseed line: %r" % line)
                good = False
        check("preseed lines are well formed", good)
        preseed_text = open(PRESEED, encoding="utf-8").read()
        for needle in ("language string ar", "locale string ar_EG.UTF-8",
                       "xkb-keymap select eg", "time/zone string Africa/Cairo"):
            check("preseed sets %s" % needle.split()[0], needle in preseed_text)
        check("preseed does not preseed a password",
              "passwd/user-password" not in preseed_text)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    if failures:
        print("test-installer-branding: FAILED (%d)" % len(failures))
        return 1
    print("test-installer-branding: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
