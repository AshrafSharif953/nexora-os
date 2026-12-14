#!/bin/bash
# Boot the built ISO in QEMU and prove it reaches a working desktop.
#
#   scripts/ci-boot-test.sh <iso> [outdir]
#
# Two runs:
#   live      - the default entry, wait until systemd reports the graphical target,
#               then screenshot the screen. This is the evidence that "it boots".
#   installer - pick "Install NEXORA OS" in the boot menu, wait until debian-installer
#               is running, then screenshot it. This is the evidence that branding the
#               installer did not break the installer.
#
# Exit code is non-zero if a run does not reach its marker in time, so a build that
# produces a non-booting image fails instead of publishing.
set -uo pipefail

ISO="${1:?usage: ci-boot-test.sh <iso> [outdir]}"
OUT="${2:-dist/boot-evidence}"
mkdir -p "$OUT"

ACCEL=""
if [ -w /dev/kvm ]; then
    ACCEL="-enable-kvm -cpu host"
    echo "accelerator: kvm"
else
    echo "accelerator: tcg (no /dev/kvm on this runner, so the guest is emulated and slow)"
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

shoot() {  # shoot <socket> <outfile.png>
    local sock="$1" png="$2" ppm="${2%.png}.ppm"
    monitor "$sock" "screendump $ppm"
    sleep 2
    if [ ! -s "$ppm" ]; then
        echo "FAIL: screendump produced nothing for $png"
        return 1
    fi
    if command -v ffmpeg >/dev/null 2>&1; then
        ffmpeg -loglevel error -y -i "$ppm" "$png" || return 1
    else
        cp "$ppm" "${png%.png}.ppm"
        echo "note: ffmpeg missing, kept the PPM instead of a PNG"
    fi
    echo "screenshot: $png ($(stat -c%s "$png" 2>/dev/null || echo '?') bytes)"
    return 0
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
    echo "--- last 40 lines of $log:"
    tail -40 "$log" 2>/dev/null
    return 1
}

screen_ppm() {  # screen_ppm <socket> <outfile.ppm>
    rm -f "$2"
    monitor "$1" "screendump $2"
    sleep 2
    [ -s "$2" ]
}

ppm_blank() {  # ppm_blank <file.ppm> - true when the screen has no visible content
    python3 - "$1" <<'PY'
import sys
raw = open(sys.argv[1], 'rb').read()
if not raw.startswith(b'P6'):
    sys.exit(1)          # unknown format: not blank, do not claim anything
parts = []
i = 2
fields = 0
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
i += 1
pix = raw[i:]
if len(pix) < 3:
    sys.exit(0)
step = max(3, (len(pix) // 3 // 4000) * 3)
lit = 0
n = 0
for k in range(0, len(pix) - 3, step):
    n += 1
    if pix[k] + pix[k+1] + pix[k+2] > 60:
        lit += 1
sys.exit(0 if n == 0 or lit / n < 0.002 else 1)
PY
}

wait_for_screen() {  # wait_for_screen <socket> <outdir> <seconds> - until the screen is not blank
    local sock="$1" out="$2" limit="$3" waited=0
    while [ "$waited" -lt "$limit" ]; do
        if screen_ppm "$sock" "$out/.probe.ppm" && ! ppm_blank "$out/.probe.ppm"; then
            echo "screen has content after ${waited}s"
            return 0
        fi
        sleep 5
        waited=$((waited + 5))
    done
    echo "FAIL: the screen stayed blank for ${limit}s"
    return 1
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

# ---------------------------------------------------------------- live desktop
echo "== run 1: live desktop"
SOCK="$OUT/mon-live.sock"
LOG="$OUT/serial-live.log"
PID=$(run_qemu live "$LOG" "$SOCK")
ok=1
if wait_for "$LOG" 2400 \
        "Reached target graphical" "Reached target Graphical" "lightdm" "login:"; then
    sleep 20   # let the session settle so the screenshot shows a real desktop
    shoot "$SOCK" "$OUT/boot-desktop.png" || ok=0
else
    ok=0
    shoot "$SOCK" "$OUT/boot-desktop-failed.png" || true
fi
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null
[ "$ok" -eq 1 ] || { echo "boot-test: FAILED at the live desktop"; exit 1; }

# ---------------------------------------------------------------- installer
# The installer entry is chosen the way a person would: wait until the boot menu is
# actually on screen, press Down twice to reach "Install NEXORA OS", press Enter, and
# then require the screen to change. There is no reliable serial marker for
# debian-installer's own UI, so the evidence is the screenshot, and the check is that
# the boot menu really was replaced by something else.
echo "== run 2: installer"
SOCK="$OUT/mon-installer.sock"
LOG="$OUT/serial-installer.log"
PID=$(run_qemu installer "$LOG" "$SOCK")
ok=1
if wait_for_screen "$SOCK" "$OUT" 600; then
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
        sleep 240          # let debian-installer finish starting and draw its UI
        shoot "$SOCK" "$OUT/boot-installer.png" || ok=0
    else
        echo "FAIL: pressing Down Down Enter did not leave the boot menu"
        ok=0
        shoot "$SOCK" "$OUT/boot-installer-failed.png" || true
    fi
else
    ok=0
    shoot "$SOCK" "$OUT/boot-installer-failed.png" || true
fi
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null
rm -f "$OUT/.probe.ppm" "$OUT/.after.ppm"
[ "$ok" -eq 1 ] || { echo "boot-test: FAILED at the installer"; exit 1; }

echo "boot-test: OK"
ls -l "$OUT"
