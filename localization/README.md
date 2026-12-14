# localization/ — Arabic first

NEXORA's policy is that Arabic is the default experience, not a translation
layered on later.

What the build does today (all in
`core/live-build/config/hooks/live/0100-nexora-branding.hook.chroot`):

| setting | value |
| --- | --- |
| `LANG` | `ar_EG.UTF-8` |
| `LANGUAGE` | `ar` (falls back to English where an app has no Arabic catalog) |
| `LC_TIME`, `LC_NUMERIC`, … | `ar_EG.UTF-8` |
| keyboard | `eg,us` with `grp:alt_shift_toggle` |
| timezone | `Africa/Cairo` (changeable at install) |
| locales generated | `ar_EG.UTF-8`, `en_US.UTF-8` |

Fonts installed: Noto Sans Arabic (UI), Noto Kufi Arabic (headings), Noto Naskh
Arabic, Amiri, KACST, Noto Color Emoji. Arabic spell-check: `hunspell-ar`.
Arabic language pack: Firefox ESR. LibreOffice is not in the 0.1.0 image (see
`docs/RELEASE-NOTES.md`), so its language pack is not installed either.

Known gaps, not hidden:

- NEXORA's own two applications carry Arabic and English strings in a dictionary
  inside the source, not gettext catalogs. That is fine for two apps and wrong at
  ten; gettext arrives with the first packaged application.
- No Arabic translation of the Debian installer yet. It follows the installer
  branding work.
- No RTL-specific review of every stock XFCE dialog has been done. XFCE honours
  the locale, but nobody has walked through every window.
