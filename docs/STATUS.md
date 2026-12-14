<div dir="rtl">

# حالة المشروع — NEXORA OS 0.3.0 «نور»

آخر تحديث: 2026-12-14. هذا الملف هو المصدر الوحيد للحقيقة.

## يعمل ومُتحقَّق منه

| المكوّن | الدليل |
| --- | --- |
| ISO هجين من Debian 13 (trixie) يُبنى على GitHub Actions | 0.2.0 في السجل أدناه؛ 0.3.0 هو التشغيل 7 |
| **اختبار الإقلاع في CI** (جديد في 0.3.0) | التشغيل 7: الـISO يُقلع في QEMU على الـrunner، ويُصوَّر سطح المكتب، ثم يُقلع مُدخل التثبيت ويُصوَّر. الصور في حزمة `nexora-os-boot-evidence` ومرفقة بالإصدار. لو لم يصل البناء إلى العلامة المنتظرة، الوظيفة تفشل ولا يُنشر ISO |
| **هوية نكسورا في المثبّت** (جديد في 0.3.0) | `scripts/brand-installer.py` يستبدل شعار دبيان داخل initrd المثبّت الرسومي (initrd النصّي لا شعار فيه، ويُترك كما هو)، و`installer/nexora-preseed.cfg` يضبط العربية ولوحة `eg` والقاهرة. 19 فحصًا، والبناء يفشل لو لم يُستبدل الشعار أو لم يُوصَّل الـpreseed |
| عربي أولًا: `ar_EG.UTF-8`، لوحة مفاتيح `eg,us`، القاهرة | `verify-iso.sh` يفحص المحتوى داخل الـsquashfs |
| الهوية: شعار، خلفية، ثيم GTK، شاشة دخول، شاشة إقلاع | `verify-iso.sh` يفحص وجود الملفات |
| مساعد نكسورا | عميل المزوّد + التاريخ + إدارة السياق مُختبرة مقابل Ollama وهمي ومزوّد OpenAI وهمي: 23 فحصًا |
| مدير نظام نكسورا | جمع البيانات على جهاز البناء + سياسة الصلاحيات + رفض المساعد المُميّز للأوامر غير المسموحة: 25 فحصًا |
| تسمية قائمة الإقلاع «NEXORA OS» | أُصلحت في 0.2.0 ومُتحقَّق منها في ISO منشور، والبناء يفشل الآن إن بقيت التسمية دبيان، والخطاف نفسه مُختبر: 12 فحصًا |
| سجل الاختبارات كاملًا | `docs/TESTING.md`: 90 فحصًا، صفر فشل |

## جزئي

| المكوّن | الحالة |
| --- | --- |
| المُثبِّت | هوية نكسورا (شعار + عربية + لوحة + توقيت) على مثبّت دبيان نفسه. القرار في `docs/adr/0006`. النصوص العربية تأتي من ترجمة دبيان الرسمية، لا نصوص نكسورا الخاصة |
| مركز الأمان | سطر أوامر للقراءة فقط؛ لا واجهة رسومية ولا إصلاح تلقائي |
| التقوية الأمنية | بعض قيم sysctl؛ لا جدار ناري ولا AppArmor في وضع الحظر |
| إجراءات مدير النظام | تُنفَّذ عبر `pkexec` والمساعد المُميّز؛ لم تُجرَّب في بيئة polkit حقيقية بعد |

## لم يبدأ

متجر التطبيقات · Developer Studio · Data Lab · مستودع حزم نكسورا · التحديثات الآلية ·
حزم `.deb` خاصة بنكسورا.

## العيوب المفتوحة

| # | العيب | الخطورة | الحالة في 0.3.0 |
| --- | --- | --- | --- |
| 2 | `.disk/info` يقول «Debian GNU/Linux» (اسم وحدة التخزين نفسها `NEXORA_OS`) | منخفضة | مسجّل، لم يُصلح |
| 4 | زخرفة النوافذ (xfwm4) ثيمها «Default» لأن لا ملفات ثيم xfwm4 في المستودع | متوسطة | مسجّل، لم يُصلح |
| 5 | شاشة الإقلاع (plymouth) لم تُرَ على شاشة حقيقية؛ اختبار الإقلاع يرى نهاية الإقلاع لا شاشة الإقلاع نفسها | متوسطة | مسجّل |
| 6 | تخطيط اللوحة وملفات xfconf لم تُرَ في جلسة حقيقية قبل 0.3.0؛ صورة التشغيل 7 هي أول دليل | متوسطة | صار له دليل بصري في 0.3.0 |
| 8 | LibreOffice غير موجود (حد 2 جيجابايت) | متوسطة | مسجّل |
| 9 | `LANGUAGE=ar` يجعل التطبيقات غير المترجمة ترجع للإنجليزية، فتُخلط اللغات في بعض النوافذ | منخفضة | مسجّل |
| 10 | الهامش تحت سقف 2 جيجابايت ضيّق (‏41.8 ميجابايت في 0.2.0)؛ أي إضافة كبيرة تحتاج حذف غيرها | قيد | مسجّل، والبناء يفشل عند تجاوز السقف |
| 11 | واجهات GTK لا يختبرها أي اختبار آلي؛ صورة الإقلاع تُثبت أنها تُرسم، لا أنها تعمل | بنيوية | مسجّل |
| 12 | اختبار الإقلاع يعمل داخل QEMU على الـrunner، وقد يعمل بمحاكاة كاملة بلا `/dev/kvm`؛ عندها يكون أبطأ بكثير وقد يصل للحد الزمني | متوسطة | مُقاس في التشغيل 7 ويُطبع في السجل |

## سجل البناء

| التشغيل | النتيجة |
| --- | --- |
| 1 (2026-12-14) | فشل: `fonts-kacst` غير موجود في دبيان 13، و`live-installer-launcher` غير موجود في دبيان |
| 2 (2026-12-14) | بُني ISO بحجم 2,216,116,224 بايت ونجحت فحوصه، لكن رُفض رفعه إلى Releases (سقف 2 جيجابايت) |
| 3 (2026-12-14) | نجح بالكامل: 2,103,607,296 بايت، sha256 `738b7405…` |
| 4 (0.2.0) | فشل عند حارس قائمة الإقلاع: الخطاف لم يُنفَّذ بعد (كان في مسار لا يقرأه live-build). الحارس منع شحن ISO ثاني بهوية دبيان |
| 5 (0.2.0) | نجح: 2,105,671,680 بايت، sha256 `8d792e59…`، وقائمة الإقلاع صارت «NEXORA OS (live)» في isolinux و«NEXORA OS live» في GRUB. بقيت مُدخلات المثبّت تقول «Start installer» فأُصلحت |
| 6 (0.2.0) | **نجح**: 2,105,671,680 بايت، sha256 `d3ef750d60fd879bd8042f6993f4c81e03619352683bb7a66256eedad1576357`. تحقّقت من الـISO المنشور بنفسي: «NEXORA OS (live)» في isolinux و«NEXORA OS live» في GRUB و«Install NEXORA OS» في قائمة التثبيت |
| 7 (0.3.0) | قيد التشغيل: 49348333037، مع وظيفة إقلاع جديدة بين البناء والنشر |

## ما لم يُختبر بعد

**الإقلاع على جهاز حقيقي.** اختبار الإقلاع في CI يُقلع الـISO داخل QEMU على الـrunner،
لا على عتاد حقيقي. أول إقلاع على جهاز المستخدم يبقى تجربة المستخدم، وما يُثبته التشغيل 7
هو أن الصورة تصل إلى سطح المكتب وإلى مثبّت حيّ في جهاز افتراضي. كذلك لم تُجرَّب إجراءات
مدير النظام التي تحتاج صلاحيات (`pkexec`) في جلسة polkit حقيقية.

</div>

---

# Project status — NEXORA OS 0.3.0 "Nur"

Last updated: 2026-12-14. This file is the single source of truth.

## Works and is verified

| Component | Evidence |
| --- | --- |
| A hybrid ISO from Debian 13 (trixie), built by GitHub Actions | 0.2.0 in the build log below; 0.3.0 is run 7 |
| **Boot test in CI** (new in 0.3.0) | Run 7: the ISO boots in QEMU on the runner, the desktop is screenshotted, then the installer entry is booted and screenshotted. The images are in the `nexora-os-boot-evidence` artifact and attached to the release. A build that does not reach its marker fails, and no ISO is published |
| **NEXORA identity in the installer** (new in 0.3.0) | `scripts/brand-installer.py` replaces the Debian banner inside the graphical installer's initrd (the text installer's initrd has no banner and is left as it is), and `installer/nexora-preseed.cfg` sets Arabic, the `eg` keyboard and Cairo. 19 checks; the build fails if the banner is not replaced or the preseed is not wired in |
| Arabic first: `ar_EG.UTF-8`, `eg,us` keyboard, Cairo | `verify-iso.sh` reads the contents of the squashfs |
| Identity: logo, wallpaper, GTK theme, login screen, boot splash | `verify-iso.sh` asserts the files are inside the image |
| NEXORA Assistant | Provider client, history and context trimming tested against a fake Ollama and a fake OpenAI-compatible server: 23 checks |
| NEXORA System Manager | Data collection on the build host, the privilege policy, and 25 checks that the privileged helper refuses everything it must refuse |
| Boot menu labelled "NEXORA OS" | Fixed in 0.2.0 and verified in a published ISO; the build fails if the menu is still Debian's; the hook has 12 checks |
| A full test log | `docs/TESTING.md`: 90 checks, 0 failures |

## Partial

| Component | State |
| --- | --- |
| Installer | NEXORA identity (banner, Arabic, keyboard, time zone) on Debian's own installer. Decision in `docs/adr/0006`. The Arabic strings are Debian's own translations, not NEXORA's copy |
| Security centre | Command line, read-only. No GUI, no automatic remediation |
| Hardening | A few sysctl values; no firewall profile, AppArmor not enforcing |
| System manager actions | Run through `pkexec` and a small privileged helper; not exercised in a real polkit session yet |

## Not started

App store · Developer Studio · Data Lab · NEXORA package repository · automatic
updates · NEXORA `.deb` packages.

## Open defects

| # | Defect | Severity | State in 0.3.0 |
| --- | --- | --- | --- |
| 2 | `.disk/info` says "Debian GNU/Linux" (the volume label itself is `NEXORA_OS`) | low | Recorded, not fixed |
| 4 | Window decorations are the xfwm4 "Default" theme: no xfwm4 theme assets ship | medium | Recorded, not fixed |
| 5 | The plymouth splash has never been seen on a screen; the boot test sees the end of boot, not the splash itself | medium | Recorded |
| 6 | The panel layout and xfconf files had never been rendered in a real session before 0.3.0; run 7's screenshot is the first evidence | medium | Now has visual evidence |
| 8 | LibreOffice is absent (2 GiB release limit) | medium | Recorded |
| 9 | `LANGUAGE=ar` makes untranslated applications fall back to English, so some stock dialogs mix languages | low | Recorded |
| 10 | Headroom under the 2 GiB cap is thin (41.8 MB at 0.2.0): any large addition needs something removed | constraint | Recorded; the build fails when the cap is crossed |
| 11 | No automated test exercises a GTK interface; the boot screenshot shows it renders, not that it works | structural | Recorded |
| 12 | The boot test runs inside QEMU on the runner and may run fully emulated without `/dev/kvm`, where it is far slower and could hit its timeout | medium | Measured and printed in run 7's log |

## Build log

| run | result |
| --- | --- |
| 1 (2026-12-14) | Failed: `fonts-kacst` is not in Debian 13, `live-installer-launcher` does not exist in Debian |
| 2 (2026-12-14) | ISO built at 2,216,116,224 bytes and passed every content check, but the release upload was rejected (2 GiB cap) |
| 3 (2026-12-14) | Full success: 2,103,607,296 bytes, sha256 `738b7405…` |
| 4 (0.2.0) | Failed at the boot-menu guard: the hook had still never been executed (wrong path). The guard prevented a second Debian-branded ISO from shipping |
| 5 (0.2.0) | Succeeded: 2,105,671,680 bytes, sha256 `8d792e59…`, and the menu now reads "NEXORA OS (live)" in isolinux and "NEXORA OS live" in GRUB. The installer entries still said "Start installer", so that was fixed |
| 6 (0.2.0) | **Succeeded**: 2,105,671,680 bytes, sha256 `d3ef750d60fd879bd8042f6993f4c81e03619352683bb7a66256eedad1576357`. I checked the published ISO myself: "NEXORA OS (live)" in isolinux, "NEXORA OS live" in GRUB, "Install NEXORA OS" in the installer menu |
| 7 (0.3.0) | In progress: run 49348333037, with the new boot-test job between build and publish |

## Not yet tested

**Booting on real hardware.** The CI boot test boots the ISO inside QEMU on the runner,
not on physical hardware. The first boot on the user's own machine is still the user's
test; what run 7 establishes is that the image reaches a desktop and a live installer in
a virtual machine. The system manager's privileged actions have also not run in a real
polkit session.
