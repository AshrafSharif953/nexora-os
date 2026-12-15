#!/usr/bin/env python3
"""Replace the installer banner inside a debian-installer initrd.

The Debian installer's graphical front end shows usr/share/graphics/logo_debian.png
as its banner. live-build ships Debian's own banner, which is why the installer looks
like Debian. This script rewrites that file inside the initrd (and its dark variant)
without rebuilding any udeb.

The initrd is a gzip'd newc cpio archive. Rather than depend on cpio, the archive is
parsed and rewritten here: every entry before the trailer is re-emitted with the same
header bytes, and the original trailer plus everything after it (padding, further gzip
members) is copied verbatim, so the result differs from the original only in the
replaced entries.

    brand-installer.py <initrd.gz> <banner.png>
    brand-installer.py <initrd.gz> --preseed <preseed.cfg> [--preseed-name preseed.cfg]
    brand-installer.py <initrd.gz> --list
"""
import gzip
import io
import os
import sys

MAGIC = b"070701"
TRAILER = "TRAILER!!!"
TARGETS = (
    "usr/share/graphics/logo_debian.png",
    "usr/share/graphics/logo_debian_dark.png",
)
PRESEED_NAME = "preseed.cfg"


def parse(data):
    """Return (entries, tail).

    entries: [(name, mode, header_bytes, body_bytes)] for everything before the
    trailer. tail: the trailer entry and everything after it, untouched.
    """
    entries = []
    pos = 0
    while pos + 110 <= len(data):
        if data[pos:pos + 6] != MAGIC:
            raise ValueError("not a newc cpio archive at offset %d" % pos)
        header = data[pos:pos + 110]
        fields = [int(header[6 + i * 8:6 + (i + 1) * 8], 16) for i in range(13)]
        mode, filesize, namesize = fields[1], fields[6], fields[11]
        name_start = pos + 110
        name = data[name_start:name_start + namesize - 1].decode("utf-8", "replace")
        body_start = name_start + namesize
        body_start += (4 - body_start % 4) % 4
        body = data[body_start:body_start + filesize]
        next_pos = body_start + filesize
        next_pos += (4 - next_pos % 4) % 4
        if name == TRAILER:
            return entries, data[pos:]
        entries.append((name, mode, header, body))
        pos = next_pos
    raise ValueError("archive ended without a TRAILER entry")


def emit(entries, tail):
    out = io.BytesIO()

    def pad():
        # newc pads names and bodies to a 4-byte boundary of the whole stream, and
        # the 110-byte header is not a multiple of four, so the padding depends on
        # the current offset, not only on the length of the field.
        out.write(b"\x00" * ((4 - out.tell() % 4) % 4))

    for name, mode, header, body in entries:
        name_bytes = name.encode("utf-8") + b"\x00"
        new_header = bytearray(header)
        new_header[6 + 6 * 8:6 + 7 * 8] = b"%08X" % len(body)
        new_header[6 + 11 * 8:6 + 12 * 8] = b"%08X" % len(name_bytes)
        out.write(bytes(new_header))
        out.write(name_bytes)
        pad()
        out.write(body)
        pad()

    return out.getvalue() + tail


def make_entry(name, body, mode=0o100644):
    """A new newc entry for a file that is not in the archive yet."""
    namesize = len(name.encode("utf-8")) + 1
    header = bytearray(b"070701" + b"0" * (8 * 13))
    fields = (0, mode, 0, 0, 1, 0, len(body), 0, 0, 0, 0, namesize, 0)
    for i, value in enumerate(fields):
        header[6 + i * 8:6 + (i + 1) * 8] = b"%08X" % value
    return (name, mode, bytes(header), body)


def main(argv):
    if len(argv) < 2:
        print("usage: brand-installer.py <initrd.gz> <banner.png>|--list", file=sys.stderr)
        return 2
    initrd = argv[1]
    list_only = "--list" in argv
    banner = None
    preseed = None
    preseed_name = PRESEED_NAME
    args = argv[2:]
    for i, arg in enumerate(args):
        if arg == "--preseed":
            preseed = args[i + 1] if i + 1 < len(args) else None
        elif arg == "--preseed-name":
            preseed_name = args[i + 1] if i + 1 < len(args) else PRESEED_NAME
        elif not arg.startswith("--"):
            banner = arg

    with open(initrd, "rb") as fh:
        raw = fh.read()
    data = gzip.decompress(raw)
    entries, tail = parse(data)

    if list_only:
        for name, mode, _header, body in entries:
            if name in TARGETS or name.startswith("preseed"):
                print("%s %d bytes" % (name, len(body)))
        return 0

    if preseed:
        # The preseed has to be inside the initrd: d-i reads preseed/file= at startup,
        # before the CD is mounted, so a preseed sitting on the ISO root is never read and
        # the installer falls back to asking every question from the beginning.
        if not os.path.exists(preseed):
            print("brand-installer: preseed not found: %r" % preseed, file=sys.stderr)
            return 1
        with open(preseed, "rb") as fh:
            body = fh.read()
        found = False
        new_entries = []
        for name, mode, header, old_body in entries:
            if name == preseed_name:
                old_body = body
                found = True
            new_entries.append((name, mode, header, old_body))
        if not found:
            new_entries.append(make_entry(preseed_name, body))
        out = gzip.compress(emit(new_entries, tail), compresslevel=9, mtime=0)
        with open(initrd, "wb") as fh:
            fh.write(out)
        print("brand-installer: %s: %s %d bytes of preseed, %d -> %d bytes"
              % (initrd, "replaced" if found else "added", len(body), len(raw), len(out)))
        return 0

    if not banner or not os.path.exists(banner):
        print("brand-installer: banner image not found: %r" % banner, file=sys.stderr)
        return 1
    with open(banner, "rb") as fh:
        image = fh.read()
    if not image.startswith(b"\x89PNG"):
        print("brand-installer: banner is not a PNG", file=sys.stderr)
        return 1

    replaced = 0
    new_entries = []
    for name, mode, header, body in entries:
        if name in TARGETS:
            body = image
            replaced += 1
        new_entries.append((name, mode, header, body))
    if replaced == 0:
        print("brand-installer: no banner entries found in %s" % initrd, file=sys.stderr)
        return 1

    new_data = emit(new_entries, tail)
    out = gzip.compress(new_data, compresslevel=9, mtime=0)
    with open(initrd, "wb") as fh:
        fh.write(out)
    print("brand-installer: %s: replaced %d banner image(s), %d -> %d bytes"
          % (initrd, replaced, len(raw), len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
