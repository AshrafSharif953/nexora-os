import re

# ---------------------------------------------------------------- early boot frames
p = '/tmp/nx/scripts/ci-boot-test.sh'
s = open(p, encoding='utf-8').read()
old = '''if wait_for_screen "$SOCK" 600; then
    shoot "$SOCK" "$OUT/boot-menu.png" || true
    monitor "$SOCK" "sendkey ret"'''
new = '''if wait_for_screen "$SOCK" 600; then
    shoot "$SOCK" "$OUT/boot-menu.png" || true
    monitor "$SOCK" "sendkey ret"
    # Catch the boot splash: plymouth paints for a few seconds and then hands over, so the
    # only way to have evidence of it is to look while it is there.
    for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
        sleep 5
        shoot "$SOCK" "$OUT/live-frame-$(printf '%02d' "$i").png" 2>/dev/null || true
    done'''
assert old in s
s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- .disk/info test
p = '/tmp/nx/tests/test-boot-branding.sh'
s = open(p, encoding='utf-8').read()
anchor = '''# 5. the menu title carries the version'''
assert anchor in s
addition = '''# 5. the medium names NEXORA OS, not Debian, in .disk/info
mkdir -p "$WORK/disk/binary/.disk"
echo 'Debian GNU/Linux 13.0 "trixie" - Official amd64 LIVE/INSTALL Binary' > "$WORK/disk/binary/.disk/info"
mkdir -p "$WORK/disk/binary/isolinux"
echo 'menu title Boot menu' > "$WORK/disk/binary/isolinux/menu.cfg"
( cd "$WORK/disk/binary" && NEXORA_VERSION=9.9.9 NEXORA_CODENAME=test "$HOOK" ) > "$WORK/disk.log" 2>&1
rc=$?
check ".disk/info run exits 0" "$([ "$rc" -eq 0 ] && echo 1 || echo 0)"
grep -q '^NEXORA OS 9.9.9 "test"' "$WORK/disk/binary/.disk/info" && ok=1 || ok=0
check ".disk/info names NEXORA OS with the build version" "$ok"

''' + anchor
s = s.replace(anchor, addition, 1)
open(p, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- config test
p = '/tmp/nx/tests/test-config.sh'
s = open(p, encoding='utf-8').read()
anchor = 'echo "test-config: OK"'
assert anchor in s
addition = '''# window decorations: the theme exists and xfwm4 is pointed at it
XFWM_XML="$ROOT/core/live-build/config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
grep -q 'name="theme" type="string" value="Nexora-Dark"' "$XFWM_XML" && ok=1 || ok=0
check "xfwm4 uses the NEXORA theme, not Default" "$ok"
[ -f "$ROOT/themes/nexora-theme/xfwm4/themerc" ] && ok=1 || ok=0
check "the xfwm4 theme ships a themerc" "$ok"
ls "$ROOT/themes/nexora-theme/xfwm4/"title-1-active.png >/dev/null 2>&1 && ok=1 || ok=0
check "the xfwm4 theme ships titlebar assets" "$ok"

''' + anchor
s = s.replace(anchor, addition)
open(p, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- verify-iso
p = '/tmp/nx/scripts/verify-iso.sh'
s = open(p, encoding='utf-8').read()
anchor = 'has_file usr/share/applications/nexora-security.desktop'
assert anchor in s
s = s.replace(anchor, anchor + '''
has_file usr/share/themes/Nexora-Dark/xfwm4/themerc
has_file usr/share/plymouth/themes/nexora/logo.png''')
open(p, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- version bump
for path, subs in (
    ('/tmp/nx/.github/workflows/build-iso.yml', [('NEXORA_VERSION: "0.4.0"', 'NEXORA_VERSION: "0.5.0"')]),
    ('/tmp/nx/scripts/build-iso.sh', [('NEXORA_VERSION:-0.4.0', 'NEXORA_VERSION:-0.5.0')]),
    ('/tmp/nx/scripts/stage-branding.sh', [('NEXORA_VERSION:-0.4.0', 'NEXORA_VERSION:-0.5.0')]),
    ('/tmp/nx/README.md', [('0.4.0 «فجر»', '0.5.0 «فجر»'), ('nexora-os-0.4.0-amd64.iso', 'nexora-os-0.5.0-amd64.iso'),
                           ('Version 0.4.0 "Fajr"', 'Version 0.5.0 "Fajr"')]),
):
    s = open(path, encoding='utf-8').read()
    for a, b in subs:
        s = s.replace(a, b)
    open(path, 'w', encoding='utf-8').write(s)
print('ok')
