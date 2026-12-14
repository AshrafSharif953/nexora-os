# scripts/

| script | what it does |
| --- | --- |
| `build-iso.sh` | full build: copy config to `build/`, stage branding, `lb config`, `lb build`, name the ISO, checksum, verify |
| `ci-build.sh` | entry point used by the GitHub Actions workflow (checks, then builds) |
| `stage-branding.sh` | copies `themes/`, `system-manager/`, `cybersecurity/` and the installer launcher into the build tree; writes `os-release` with the build version |
| `verify-iso.sh` | checks the produced ISO: size, checksum, and that the squashfs really contains the NEXORA branding, Arabic locale, theme, apps and Debian base |
| `clean.sh` | removes `build/` and `dist/` |

All of them must run from the repository root (they `cd` there themselves).
