# tests/

```bash
bash tests/run-all.sh     # everything that does not need a full ISO build
```

| test | what it proves |
| --- | --- |
| `check-repo.sh` | the repository still has the structure the project promises, scripts parse, hooks are executable, package lists are named correctly |
| `test-config.sh` | every XFCE/lightdm XML file parses, every `.desktop` file has `Type`/`Name`/`Exec`, every branding asset referenced by the configs exists |
| `test-apps.sh` | both NEXORA applications compile, and `nexora-security-check` produces a real report (exit 0 or 1, never a traceback) |

The ISO itself is verified by `scripts/verify-iso.sh`, which the build runs
automatically: it checks the ISO size and checksum, then opens
`filesystem.squashfs` and asserts that `os-release`, the Arabic locale, the
keyboard layout, the lightdm theme, the plymouth theme, the GTK theme, the
wallpaper, both applications and the Debian base are actually inside the image.

**Not tested yet:** booting the ISO. That needs a VM or hardware, which this
project does not run in CI yet. Until it does, every claim about booting is
unverified, and `docs/STATUS.md` says so.
