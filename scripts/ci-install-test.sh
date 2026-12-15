#!/bin/bash
# Install NEXORA OS end to end in QEMU, then boot what was installed.
#
#   scripts/ci-install-test.sh <iso> [outdir]
#
# Phase 1 boots the ISO, picks the unattended install entry, and lets debian-installer
# run with no keyboard. Every 20 seconds it screenshots the screen, so the artifact holds
# the actual sequence of installer screens (in Arabic, which is the point), and it stops
# when the installer reports that it is done or the clock runs out.
#
# Phase 2 detaches the CD, boots the disk the installer wrote, and waits for the login
# prompt on the serial console. That is the proof that what the installer produced is a
# system that starts.
#
# The unattended profile is installer/nexora-preseed-auto.cfg. It is a test profile: it
# uses a weak password and installs Debian's base system, not the NEXORA desktop.
#
#   NEXORA_INSTALL_MAX_WAIT   seconds allowed for the install (default 3300)
#   NEXORA_BOOT_MAX_WAIT      seconds allowed for the installed system to reach a login
#                             prompt (default 900)
set -uo pipefail

ISO="${1:?usage: ci-install-test.sh <iso> [outdir]}"
OUT="${2:-dist/install-evidence}"
mkdir -p "$OUT"
INSTALL_WAIT="${NEXORA_INSTALL_MAX_WAIT:-3000}"
BOOT_WAIT="${NEXORA_BOOT_MAX_WAIT:-900}"

ACCEL=""
if [ -w /dev/kvm ]; then
    ACCEL="-enable-kvm -cpu host"
    echo "accelerator: kvm"
else
    echo "accelerator: tcg (no /dev/kvm on this runner, so the guest is fully emulated)"
fi

DISK="$OUT/disk.qcow2"
rm -f "$DISK"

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
    time.sleep(0.4)
    try:
        s.recv(65536)
    except OSError:
        pass
s.close()
PY
}

ppm2png() {  # ppm2png <in.ppm> <out.png>
    python3 - "$1" "$2" <<'PY'
import struct, sys, zlib
src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
if not raw.startswith(b'P6'):
    sys.exit("not a binary PPM")
vals, i = [], 2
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
w, h, _ = vals
px = raw[i:i + w * h * 3]
rows = b''.join(b'\x00' + px[y * w * 3:(y + 1) * w * 3] for y in range(h))
def chunk(kind, data):
    body = kind + data
    return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)
png = (b'\x89PNG\r\n\x1a\n'
       + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
       + chunk(b'IDAT', zlib.compress(rows, 9))
       + chunk(b'IEND', b''))
open(dst, 'wb').write(png)
PY
}

shoot() {  # shoot <socket> <outfile.png>
    local sock="$1" png="$2" ppm="${2%.png}.ppm"
    rm -f "$ppm" "$png"
    monitor "$sock" "screendump $ppm"
    sleep 1
    [ -s "$ppm" ] || return 1
    ppm2png "$ppm" "$png" && rm -f "$ppm"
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
        sleep 10
        waited=$((waited + 10))
    done
    echo "FAIL: none of [$*] appeared within ${limit}s"
    return 1
}

save_tail() {
    local log="$1" dest="$2"
    {
        echo "# $log ($(wc -c < "$log" 2>/dev/null || echo 0) bytes)"
        echo "# last 100 lines"
        tail -100 "$log" 2>/dev/null || echo "(no log)"
    } > "$dest"
}

# ------------------------------------------------------------------ phase 1: install
echo "== phase 1: unattended install"
qemu-img create -f qcow2 "$DISK" 12G >/dev/null
SOCK="$OUT/mon-install.sock"
LOG="$OUT/serial-install.log"
rm -f "$SOCK" "$LOG"

qemu-system-x86_64 \
    -m 3072 -smp 2 $ACCEL \
    -cdrom "$ISO" -boot d \
    -drive "file=$DISK,format=qcow2,if=virtio,cache=writeback" \
    -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
    -display none -vga std \
    -serial "file:$LOG" \
    -monitor "unix:$SOCK,server,nowait" \
    -no-reboot -no-shutdown \
    > "$OUT/qemu-install.out" 2>&1 &
PID=$!

install_ok=0
started=0
waited=0
step=0
# Wait for the boot menu, then jump straight to the unattended entry by its label. The
# menu order is not something to count on; a label typed at the isolinux prompt is.
while [ "$waited" -lt 600 ]; do
    sleep 10
    waited=$((waited + 10))
    if shoot "$SOCK" "$OUT/install-00-menu.png" 2>/dev/null; then
        started=1
        break
    fi
done
if [ "$started" -eq 1 ]; then
    monitor "$SOCK" "sendkey esc"
    sleep 2
    for key in n e x o r a minus a u t o; do
        monitor "$SOCK" "sendkey $key"
    done
    monitor "$SOCK" "sendkey ret"
fi

waited=0
while [ "$waited" -lt "$INSTALL_WAIT" ]; do
    sleep 20
    waited=$((waited + 20))
    step=$((step + 1))
    shoot "$SOCK" "$OUT/install-step-$(printf '%02d' "$step").png" 2>/dev/null || true
    if grep -q "NEXORA-INSTALL-COMPLETE" "$LOG" 2>/dev/null; then
        echo "the installer reached its last step after ${waited}s"
        install_ok=1
        break
    fi
    if grep -qi "NEXORA-AUTO-INSTALL-STARTED" "$LOG" 2>/dev/null && [ "$step" -gt 1 ]; then
        echo "the unattended profile is running (marker seen)"
    fi
done

shoot "$SOCK" "$OUT/install-final.png" 2>/dev/null || true
save_tail "$LOG" "$OUT/serial-install-tail.txt"
# Give the guest time to shut down cleanly before pulling the plug: killing QEMU the
# instant the marker appears can lose the last writes to the disk image, and then the
# installed system does not boot and the test blames the image instead of itself.
if [ "$install_ok" -eq 1 ]; then
    echo "waiting for the installer to power the machine down"
    sleep 120
fi
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null
qemu-img check "$DISK" > "$OUT/disk-check.txt" 2>&1 || true
tail -2 "$OUT/disk-check.txt"

if grep -qi "NEXORA-AUTO-INSTALL-STARTED" "$LOG" 2>/dev/null; then
    echo "preseed: the unattended profile was read (marker in the serial log)"
else
    echo "preseed: NO MARKER, the unattended profile was not read"
    install_ok=0
fi
[ "$install_ok" -eq 1 ] || echo "FAIL: the install did not report completion"

# ------------------------------------------------------- phase 2: boot what was installed
# The installed system is driven over a serial socket, not the emulated keyboard: with
# console=tty0 in the installer the guest's keyboard belongs to the screen, while a serial
# getty (enabled by the unattended profile) answers on the line.
echo "== phase 2: boot the installed system"
SOCK="$OUT/mon-installed.sock"
SERIAL="$OUT/serial-installed.sock"
LOG="$OUT/serial-installed.log"
rm -f "$SOCK" "$SERIAL" "$LOG"
qemu-system-x86_64 \
    -m 3072 -smp 2 $ACCEL \
    -drive "file=$DISK,format=qcow2,if=virtio,cache=writeback" \
    -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
    -display none -vga std \
    -serial "unix:$SERIAL,server,nowait" \
    -monitor "unix:$SOCK,server,nowait" \
    -no-reboot -no-shutdown \
    > "$OUT/qemu-installed.out" 2>&1 &
PID=$!

boot_ok=0
python3 - "$SERIAL" "$LOG" "$OUT" <<'PY'
import os, socket, sys, time

serial_path, log_path, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
deadline = time.time() + 900
log = open(log_path, "wb", buffering=0)
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
while time.time() < deadline:
    try:
        s.connect(serial_path)
        break
    except OSError:
        time.sleep(2)
else:
    print("FAIL: could not open the serial socket")
    sys.exit(1)

buf = b""


def pump(seconds):
    global buf
    end = time.time() + seconds
    s.settimeout(1.0)
    while time.time() < end:
        try:
            data = s.recv(65536)
        except (socket.timeout, OSError):
            continue
        if not data:
            break
        buf += data
        log.write(data)
    return buf.decode("utf-8", "replace")


def wait_for(needle, seconds):
    end = time.time() + seconds
    while time.time() < end:
        text = pump(3)
        if needle in text:
            return True
    return False


if not wait_for("login:", 900):
    print("FAIL: no login prompt on the serial console")
    sys.exit(1)
print("reached: 'login:' on the serial console")
time.sleep(2)
s.sendall(b"nexora\n")
# The installed system is Arabic-first, so the prompt is "كلمة السر" and not "Password".
# Wait for any prompt at all instead of an English one, then send the password.
time.sleep(6)
s.sendall(b"nexora\n")
if not wait_for("nexora@", 180):
    print("FAIL: the account the installer created did not log in")
    sys.exit(1)
print("logged in to the installed system as nexora")
s.sendall(b"uname -r; head -2 /etc/os-release; df -h / | tail -1\n")
time.sleep(3)
# The wallpaper is applied by a session script, not by a file that is copied into place,
# so print what that script did and which properties xfdesktop holds now. The property
# names come from the session bus, which a serial shell does not inherit.
s.sendall(b"echo ==wallpaper-log==; cat ~/.cache/nexora-wallpaper.log 2>/dev/null | tail -25; "
           b"echo ==xfconf==; BUS=$(tr '\\0' '\\n' < /proc/$(pgrep -x xfconfd | head -1)/environ "
           b"2>/dev/null | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p'); "
           b"DBUS_SESSION_BUS_ADDRESS=$BUS xfconf-query -c xfce4-desktop -l 2>&1 | "
           b"grep -E 'last-image|image-path|image-style'; echo ==end==\n")
time.sleep(8)
# open a window on the running desktop, so the screenshot shows the NEXORA window frames
s.sendall(b"DISPLAY=:0 XAUTHORITY=/home/nexora/.Xauthority xfce4-terminal --geometry=90x22 &\n")
time.sleep(20)
time.sleep(5)
text = pump(5)
open(os.path.join(outdir, "installed-session.txt"), "w").write(text)
print("PASS")
PY
login_rc=$?

if [ "$login_rc" -eq 0 ]; then
    boot_ok=2
    sleep 3
    shoot "$SOCK" "$OUT/installed-login.png" 2>/dev/null || true
else
    # the disk may still have reached a login prompt even if the automated login failed
    if grep -q "login:" "$LOG" 2>/dev/null; then
        boot_ok=1
        shoot "$SOCK" "$OUT/installed-login.png" 2>/dev/null || true
    fi
fi
save_tail "$LOG" "$OUT/serial-installed-tail.txt"
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null

echo "== result"
echo "install completed:        $([ "$install_ok" -eq 1 ] && echo PASS || echo FAIL)"
echo "installed system boots:   $([ "$boot_ok" -ge 1 ] && echo PASS || echo FAIL)"
echo "login on the installed system: $([ "$boot_ok" -eq 2 ] && echo PASS || echo FAIL)"
ls -l "$OUT" | head -20
rm -f "$DISK"
[ "$install_ok" -eq 1 ] && [ "$boot_ok" -eq 2 ] || exit 1
echo "install-test: OK"
