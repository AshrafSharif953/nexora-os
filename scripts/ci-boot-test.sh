#!/bin/bash
# Boot the built ISO in QEMU and look for real evidence that it boots.
#
#   scripts/ci-boot-test.sh <iso> [outdir]
#
# Two runs, both bounded in time:
#
#   live      - wait for the boot menu to appear (that alone proves the ISO booted
#               through the firmware), press Enter to boot the default entry, then look
#               for kernel output and then userspace output on the serial console. This
#               is the "it boots" evidence; it does not wait for a desktop session.
#   installer - press Down Down Enter to choose "Install NEXORA OS", require the boot
#               menu to be replaced by something else, then screenshot what the installer
#               draws. That is the evidence that branding the installer did not break it.
#
# The exit code is non-zero when the evidence is missing, but the workflow runs this job
# with continue-on-error: the ISO is published either way and this result is recorded in
# docs/STATUS.md. Artifacts always include the screenshots and the last 100 lines of each
# serial log, so a failure is diagnosable from the log rather than guessed at.
#
#   NEXORA_BOOT_MAX_WAIT   seconds allowed for the kernel to appear (default 600)
#   NEXORA_USER_MAX_WAIT   seconds allowed after that for userspace (default 600)
set -uo pipefail

ISO="${1:?usage: ci-boot-test.sh <iso> [outdir]}"
OUT="${2:-dist/boot-evidence}"
mkdir -p "$OUT"
KERNEL_WAIT="${NEXORA_BOOT_MAX_WAIT:-600}"
USER_WAIT="${NEXORA_USER_MAX_WAIT:-600}"

ACCEL=""
if [ -w /dev/kvm ]; then
    ACCEL="-enable-kvm -cpu host"
    echo "accelerator: kvm"
else
    echo "accelerator: tcg (no /dev/kvm on this runner, so the guest is fully emulated)"
fi

monitor() {  # monitor <socket> <command...>
    local sock="$1"; shift
    python3 - "$sock" "$@" <<'PY'
import socket, sys, time
sock_path = sys.argv[1]
commands = sys.argv[2:]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(sock_path)
time.sleep(0.3)
try:
    s.recv(65536)
except OSError:
    pass
for cmd in commands:
    s.sendall((cmd + "\n").encode())
    time.sleep(0.6)
    try:
        s.recv(65536)
    except OSError:
        pass
s.close()
PY
}

ppm2png() {  # ppm2png <in.ppm> <out.png> - no ffmpeg on the runner, so do it here
    python3 - "$1" "$2" <<'PY'
import struct, sys, zlib

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
if not raw.startswith(b'P6'):
    sys.exit("not a binary PPM")
vals = []
i = 2
while len(vals) < 3:
    while raw[i:i+1].isspace():
        i += 1
    if raw[i:i+1] == b'#':
        while raw[i:i+1] != b'\n':
            i += 1
        continue
    j = i
    while not raw[j:j+1].isspace():
        j += 1
    vals.append(int(raw[i:j]))
    i = j
i += 1
w, h, _maxv = vals
px = raw[i:i + w * h * 3]
if len(px) < w * h * 3:
    sys.exit("truncated PPM")
rows = b''.join(b'\x00' + px[y * w * 3:(y + 1) * w * 3] for y in range(h))


def chunk(kind, data):
    body = kind + data
    return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)


png = (b'\x89PNG\r\n\x1a\n'
       + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
       + chunk(b'IDAT', zlib.compress(rows, 9))
       + chunk(b'IEND', b''))
open(dst, 'wb').write(png)
print("png: %dx%d %d bytes" % (w, h, len(png)))
PY
}

shoot() {  # shoot <socket> <outfile.png>
    local sock="$1" png="$2" ppm="${2%.png}.ppm"
    rm -f "$ppm" "$png"
    monitor "$sock" "screendump $ppm"
    sleep 2
    if [ ! -s "$ppm" ]; then
        echo "FAIL: screendump produced nothing for $png"
        return 1
    fi
    if ! ppm2png "$ppm" "$png"; then
        echo "note: could not convert $ppm, keeping the PPM"
        return 1
    fi
    echo "screenshot: $png ($(stat -c%s "$png") bytes)"
    return 0
}

ppm_blank() {  # ppm_blank <file.ppm> - 0 when the screen has visible content
    python3 - "$1" <<'PY'
import sys
raw = open(sys.argv[1], 'rb').read()
if not raw.startswith(b'P6'):
    sys.exit(1)
parts, i, fields = [], 2, 0
while fields < 3 and i < len(raw):
    if raw[i:i+1].isspace():
        i += 1
        continue
    j = i
    while j < len(raw) and not raw[j:j+1].isspace():
        j += 1
    parts.append(int(raw[i:j]))
    i = j
    fields += 1
pix = raw[i + 1:]
if len(pix) < 3:
    sys.exit(0)
step = max(3, (len(pix) // 3 // 4000) * 3)
lit = n = 0
for k in range(0, len(pix) - 3, step):
    n += 1
    if pix[k] + pix[k + 1] + pix[k + 2] > 60:
        lit += 1
sys.exit(0 if n == 0 or lit / n < 0.002 else 1)
PY
}

wait_for_screen() {  # wait_for_screen <socket> <seconds>
    local sock="$1" limit="$2" waited=0
    while [ "$waited" -lt "$limit" ]; do
        if screen_ppm "$sock" "$OUT/.probe.ppm" && ! ppm_blank "$OUT/.probe.ppm"; then
            echo "the screen has content after ${waited}s"
            return 0
        fi
        sleep 5
        waited=$((waited + 5))
    done
    echo "FAIL: the screen stayed blank for ${limit}s"
    return 1
}

screen_ppm() {  # screen_ppm <socket> <outfile.ppm>
    rm -f "$2"
    monitor "$1" "screendump $2"
    sleep 2
    [ -s "$2" ]
}

wait_for() {  # wait_for <logfile> <seconds> <marker...>
    local log="$1" limit="$2"; shift 2
    local waited=0
    while [ "$waited" -lt "$limit" ]; do
        for marker in "$@"; do
            if grep -qi -- "$marker" "$log" 2>/dev/null; then
                echo "reached: '$marker' after ${waited}s"
                return 0
            fi
        done
        sleep 5
        waited=$((waited + 5))
    done
    echo "FAIL: none of [$*] appeared within ${limit}s"
    return 1
}

save_tail() {  # save_tail <logfile> <outfile> - the last 100 lines, for the artifact
    local log="$1" dest="$2"
    {
        echo "# $log ($(wc -c < "$log" 2>/dev/null || echo 0) bytes, $(wc -l < "$log" 2>/dev/null || echo 0) lines)"
        echo "# last 100 lines"
        tail -100 "$log" 2>/dev/null || echo "(no log)"
    } > "$dest"
    echo "saved $dest"
}

run_qemu() {  # run_qemu <name> <serial-log> <socket> [extra qemu args...]
    local name="$1" log="$2" sock="$3"; shift 3
    rm -f "$log" "$sock"
    qemu-system-x86_64 \
        -m 3072 -smp 2 $ACCEL \
        -cdrom "$ISO" -boot d \
        -display none -vga std -net none \
        -serial "file:$log" \
        -monitor "unix:$sock,server,nowait" \
        -no-reboot -no-shutdown "$@" \
        > "$OUT/qemu-$name.out" 2>&1 &
    echo $!
}

live_ok=0
installer_ok=0

# ---------------------------------------------------------------- live boot
# The isolinux menu has no timeout (it waits for a key, as Debian's live images do), so
# the test presses Enter on the default entry the way a person would. Everything after
# that is judged on the serial console: kernel output, then userspace.
echo "== run 1: live boot"
SOCK="$OUT/mon-live.sock"
LOG="$OUT/serial-live.log"
PID=$(run_qemu live "$LOG" "$SOCK")
if wait_for_screen "$SOCK" 600; then
    shoot "$SOCK" "$OUT/boot-menu.png" || true
    monitor "$SOCK" "sendkey ret"
    # Catch the boot splash: plymouth paints for a few seconds and then hands over, so the
    # only way to have evidence of it is to look while it is there.
    for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
        sleep 5
        shoot "$SOCK" "$OUT/live-frame-$(printf '%02d' "$i").png" 2>/dev/null || true
    done
    if wait_for "$LOG" "$KERNEL_WAIT" "Linux version"; then
        if wait_for "$LOG" "$USER_WAIT" \
                "Freeing unused kernel" "systemd[1]" "Reached target" "Run /sbin/init" \
                "Starting systemd"; then
            live_ok=1
            sleep 30          # let the session get as far as it can, for the screenshot
            shoot "$SOCK" "$OUT/boot-live.png" || true
        fi
    fi
else
    echo "the boot menu never appeared: the ISO did not boot through the firmware"
fi
save_tail "$LOG" "$OUT/serial-live-tail.txt"
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null

# ---------------------------------------------------------------- installer
# There is no reliable serial marker for debian-installer's own UI, so this run is
# judged on the screen: the boot menu must be replaced by something else, and the
# screenshot shows what.
echo "== run 2: installer"
SOCK="$OUT/mon-installer.sock"
LOG="$OUT/serial-installer.log"
PID=$(run_qemu installer "$LOG" "$SOCK")
if wait_for_screen "$SOCK" 600; then
    sleep 5
    screen_ppm "$SOCK" "$OUT/menu-before.ppm" || true
    monitor "$SOCK" "sendkey down" "sendkey down" "sendkey ret"
    changed=0
    waited=0
    while [ "$waited" -lt 600 ]; do
        sleep 10
        waited=$((waited + 10))
        if screen_ppm "$SOCK" "$OUT/.after.ppm" && ! cmp -s "$OUT/menu-before.ppm" "$OUT/.after.ppm"; then
            changed=1
            echo "the boot menu was replaced after ${waited}s"
            break
        fi
    done
    if [ "$changed" -eq 1 ]; then
        sleep 240          # let the installer finish starting and draw its interface
        shoot "$SOCK" "$OUT/boot-installer.png" && installer_ok=1
    else
        echo "FAIL: pressing Down Down Enter did not leave the boot menu"
        shoot "$SOCK" "$OUT/boot-installer-failed.png" || true
    fi
else
    echo "FAIL: the boot menu never appeared for the installer run"
fi
if grep -q "NEXORA-PRESEED-LOADED" "$LOG" 2>/dev/null; then
    echo "preseed: the installer read /preseed.cfg (marker in the serial log)"
else
    echo "preseed: NO MARKER in the serial log, the installer did not read /preseed.cfg"
fi
if grep -q "NEXORA-FRAMEBUFFER-OK" "$LOG" 2>/dev/null; then
    echo "framebuffer: /dev/fb0 exists (marker in the serial log)"
elif grep -q "NEXORA-FRAMEBUFFER-MISSING" "$LOG" 2>/dev/null; then
    echo "framebuffer: MISSING, /dev/fb0 never appeared"
fi
if grep -qi "Framebuffer not available" "$LOG" 2>/dev/null; then
    echo "frontend: text (d-i reported no framebuffer)"
else
    echo "frontend: graphical (no framebuffer complaint in the log)"
fi
save_tail "$LOG" "$OUT/serial-installer-tail.txt"
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null

rm -f "$OUT/.probe.ppm" "$OUT/.after.ppm" "$OUT/menu-before.ppm" "$OUT"/*.ppm

echo "== result"
echo "live boot evidence:      $([ "$live_ok" -eq 1 ] && echo PASS || echo FAIL)"
echo "installer boot evidence: $([ "$installer_ok" -eq 1 ] && echo PASS || echo FAIL)"
ls -l "$OUT"
[ "$live_ok" -eq 1 ] && [ "$installer_ok" -eq 1 ] || exit 1
echo "boot-test: OK"
