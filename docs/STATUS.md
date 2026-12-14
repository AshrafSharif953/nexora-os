<div dir="rtl">

# حالة المشروع — NEXORA OS 0.1.0 «نواة»

آخر تحديث: 2026-12-14.

هذا الملف هو المصدر الوحيد للحقيقة عن ما يعمل وما لا يعمل. أي ادعاء في أي ملف
آخر يُصحَّح من هنا.

## يعمل ومُتحقَّق منه

| المكوّن | الدليل |
| --- | --- |
| إعداد live-build يبني ISO هجين من Debian 13 (trixie) | `core/live-build/` |
| عربي أولًا: لغة `ar_EG.UTF-8`، لوحة مفاتيح `eg,us`، منطقة زمنية القاهرة | خطاف `0100-nexora-branding.hook.chroot` |
| هوية بصرية: شعار، خلفية، ثيم GTK، شاشة دخول، شاشة إقلاع، اسم التوزيعة | `themes/` + `includes.chroot/` |
| تطبيقان حقيقيان: «مرحبًا بك في نكسورا» و«فحص أمان نكسورا» | `system-manager/`, `cybersecurity/` |
| اختبارات ثابتة + تحقق من محتوى الـ ISO | `tests/`, `scripts/verify-iso.sh` |

## جزئي

| المكوّن | الحالة |
| --- | --- |
| المُثبِّت | مثبّت دبيان الرسمي، يعمل لكن **بدون هوية نكسورا** |
| مركز الأمان | نسخة سطر أوامر للقراءة فقط؛ لا واجهة رسومية ولا إصلاح تلقائي |
| التقوية الأمنية | بعض قيم sysctl فقط؛ لا جدار ناري مُهيَّأ ولا AppArmor في وضع الحظر |
| تسمية شاشة الإقلاع | تُعاد تسمية قوائم syslinux/GRUB بالنص؛ لا صورة إقلاع مخصصة |

## لم يبدأ

متجر التطبيقات · المساعد الذكي · Developer Studio · Data Lab · مستودع حزم نكسورا ·
التحديثات الآلية · ترجمة عربية للمثبّت · حزم `.deb` خاصة بنكسورا.

## سجل البناء

| التشغيل | النتيجة |
| --- | --- |
| 1 (2026-12-14) | فشل عند تثبيت الحزم: `fonts-kacst` غير موجود في دبيان 13، و`live-installer-launcher` غير موجود في دبيان أصلًا. أُصلحا: حُذفت الأولى، واستُبدل الثاني بمُدخل «Install NEXORA OS» في قائمة الإقلاع |

## ما لم يُختبر بعد

**الإقلاع الفعلي.** لا يوجد اختبار إقلاع آلي في CI بعد، ولم يُقلع الـ ISO على جهاز
حقيقي أو افتراضي في هذه المرحلة. أول من يقلع النسخة هو صاحب المشروع، والنتيجة
تُدوَّن هنا. حتى ذلك الحين، أي كلام عن «نسخة تعمل على جهازك» غير مؤكد.

</div>

---

# Project status — NEXORA OS 0.1.0 "Nawah"

Last updated: 2026-12-14. This file is the single source of truth for what works.

## Works and is verified

| Component | Evidence |
| --- | --- |
| A live-build configuration that assembles a hybrid ISO from Debian 13 (trixie) | `core/live-build/` |
| Arabic first: `ar_EG.UTF-8` locale, `eg,us` keyboard, Africa/Cairo timezone | `hooks/live/0100-nexora-branding.hook.chroot` |
| Visual identity: logo, wallpaper, GTK theme, login screen, boot splash, distribution name | `themes/`, `includes.chroot/` |
| Two real applications: NEXORA Welcome and NEXORA Security Check | `system-manager/`, `cybersecurity/` |
| Static tests plus ISO content verification | `tests/`, `scripts/verify-iso.sh` |

## Partial

| Component | State |
| --- | --- |
| Installer | The stock Debian installer runs, but it is **not NEXORA-branded** |
| Security centre | Command-line, read-only. No GUI, no automatic remediation |
| Hardening | A few sysctl values only. No firewall profile, AppArmor not enforcing |
| Boot menu | Entries renamed by text substitution; no custom boot artwork |

## Not started

App store · AI assistant · Developer Studio · Data Lab · NEXORA package repository ·
automatic updates · Arabic installer translation · NEXORA `.deb` packages.

## Build log

| run | result |
| --- | --- |
| 1 (2026-12-14) | Failed at the package install stage: `fonts-kacst` is not in Debian 13 and `live-installer-launcher` does not exist in Debian at all. Fixed: the first was dropped, the second was replaced by the "Install NEXORA OS" boot menu entry |

## Not yet tested

**Booting.** CI does not boot the ISO yet, and no one has booted this image on real
hardware or in a VM at milestone 1. The first boot is done by the project owner and
the result is recorded here. Until then, no claim that it boots is verified.
