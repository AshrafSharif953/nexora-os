<div dir="rtl">

# حالة المشروع — NEXORA OS 0.2.0 «شروق»

آخر تحديث: 2026-12-14. هذا الملف هو المصدر الوحيد للحقيقة.

## يعمل ومُتحقَّق منه

| المكوّن | الدليل |
| --- | --- |
| ISO هجين من Debian 13 (trixie) يُبنى على GitHub Actions | التشغيل 3 (0.1.0) نجح؛ 0.2.0 في السجل أدناه |
| عربي أولًا: `ar_EG.UTF-8`، لوحة مفاتيح `eg,us`، القاهرة | `verify-iso.sh` يفحص المحتوى داخل الـsquashfs |
| الهوية: شعار، خلفية، ثيم GTK، شاشة دخول، شاشة إقلاع | `verify-iso.sh` يفحص وجود الملفات |
| **مساعد نكسورا** (جديد في 0.2.0) | عميل المزوّد + التاريخ + إدارة السياق مُختبرة مقابل Ollama وهمي ومزوّد OpenAI وهمي: 23 فحصًا |
| **مدير نظام نكسورا** (جديد في 0.2.0) | جمع البيانات على جهاز البناء + سياسة الصلاحيات + رفض المساعد المُميّز للأوامر غير المسموحة: 25 فحصًا |
| تسمية قائمة الإقلاع «NEXORA OS» | أُصلحت في 0.2.0، والبناء يفشل الآن إن بقيت التسمية دبيان، والخطاف نفسه مُختبر: 9 فحوص |
| سجل الاختبارات كاملًا | `docs/TESTING.md`: 68 فحصًا، صفر فشل |

## جزئي

| المكوّن | الحالة |
| --- | --- |
| المُثبِّت | مثبّت دبيان الرسمي من قائمة الإقلاع، بلا هوية نكسورا |
| مركز الأمان | سطر أوامر للقراءة فقط؛ لا واجهة رسومية ولا إصلاح تلقائي |
| التقوية الأمنية | بعض قيم sysctl؛ لا جدار ناري ولا AppArmor في وضع الحظر |
| إجراءات مدير النظام | تُنفَّذ عبر `pkexec` والمساعد المُميّز؛ لم تُجرَّب في بيئة polkit حقيقية بعد |

## لم يبدأ

متجر التطبيقات · Developer Studio · Data Lab · مستودع حزم نكسورا · التحديثات الآلية ·
ترجمة عربية للمثبّت · حزم `.deb` خاصة بنكسورا.

## مراجعة 0.1.0 — العيوب التي وجدتها فعلًا

فُحص المستودع، وتنزيل الـISO المنشور (2,103,607,296 بايت، البصمة مطابقة)، ومحتواه
(`isolinux/live.cfg`، `boot/grub/grub.cfg`، `.disk/info`، `.disk/mkisofs`)، وسجل بناء
التشغيل 3. النتائج:

| # | العيب | الخطورة | الحالة في 0.2.0 |
| --- | --- | --- | --- |
| 1 | قائمة الإقلاع تقول «Live system (amd64)» لا «NEXORA OS». السبب: الخطاف كان في `config/binary_local-hooks/` وlive-build 3 لا يقرأ هذا المسار | عالية | **أُصلح ومُتحقَّق منه في ISO منشور**: الخطاف الآن في `config/hooks/live/9000-nexora-boot-branding.binary`، والبناء يفشل إن لم تتغيّر التسمية، وقرأت التسميات من داخل الـISO بعد تنزيله |
| 2 | `.disk/info` يقول «Debian GNU/Linux 0.1.0 "Trixie"» (اسم وحدة التخزين نفسها `NEXORA_OS`، لكن هذا الملف يظهر في أدوات قراءة الأقراص) | منخفضة | مسجّل، لم يُصلح |
| 3 | لا أحد أقلع الـISO، ولا اختبار إقلاع في CI | عالية | مسجّل، خارج نطاق هذه الجولة |
| 4 | زخرفة النوافذ (xfwm4) ثيمها «Default» لأن لا ملفات ثيم xfwm4 في المستودع | متوسطة | مسجّل، لم يُصلح |
| 5 | شاشة الإقلاع (plymouth) لم تُرَ على شاشة حقيقية قط | متوسطة | مسجّل |
| 6 | تخطيط اللوحة وملفات xfconf لم تُرَ في جلسة حقيقية | متوسطة | مسجّل |
| 7 | المثبّت بهوية دبيان | متوسطة | مسجّل |
| 8 | LibreOffice غير موجود (حد 2 جيجابايت) | متوسطة | مسجّل |
| 9 | `LANGUAGE=ar` يجعل التطبيقات غير المترجمة ترجع للإنجليزية، فتُخلط اللغات في بعض النوافذ | منخفضة | مسجّل |
| 10 | الهامش تحت سقف 2 جيجابايت = 43,876,352 بايت فقط؛ أي إضافة كبيرة تحتاج حذف غيرها | قيد | مسجّل، والبناء يفشل عند تجاوز السقف |
| 11 | واجهات GTK لا يختبرها أي اختبار؛ المُختبر هو طبقة البيانات والعميل فقط | بنيوية | مسجّل |

## سجل البناء

| التشغيل | النتيجة |
| --- | --- |
| 1 (2026-12-14) | فشل: `fonts-kacst` غير موجود في دبيان 13، و`live-installer-launcher` غير موجود في دبيان |
| 2 (2026-12-14) | بُني ISO بحجم 2,216,116,224 بايت ونجحت فحوصه، لكن رُفض رفعه إلى Releases (سقف 2 جيجابايت) |
| 3 (2026-12-14) | نجح بالكامل: 2,103,607,296 بايت، sha256 `738b7405…` |
| 4 (0.2.0) | فشل عند حارس قائمة الإقلاع: الخطاف لم يُنفَّذ بعد (كان في مسار لا يقرأه live-build). الحارس منع شحن ISO ثانٍ بهوية دبيان |
| 5 (0.2.0) | نجح: 2,105,671,680 بايت، sha256 `8d792e59…`، وقائمة الإقلاع صارت «NEXORA OS (live)» في isolinux و«NEXORA OS live» في GRUB. بقيت مُدخلات المثبّت تقول «Start installer» فأُصلحت |
| 6 (0.2.0) | **نجح**: 2,105,671,680 بايت، sha256 `d3ef750d60fd879bd8042f6993f4c81e03619352683bb7a66256eedad1576357`. تحقّقت من الـISO المنشور بنفسي: «NEXORA OS (live)» في isolinux و«NEXORA OS live» في GRUB و«Install NEXORA OS» في قائمة التثبيت. بقي مُدخل واحد «Start installer with speech synthesis» — أُصلح في `main` بعد البناء وسيظهر في البناء القادم |

## ما لم يُختبر بعد

**الإقلاع.** لا اختبار إقلاع آلي، ولم يُقلع أي إصدار على جهاز حقيقي أو افتراضي حتى الآن.
كذلك لم تُجرَّب إجراءات مدير النظام التي تحتاج صلاحيات (`pkexec`) في جلسة polkit حقيقية،
ولا واجهات GTK لأي تطبيق. كل ما هو مكتوب أعلاه كـ«يعمل» يعني: مُختبر بالطريقة المذكورة
في عموده، لا أكثر.

</div>

---

# Project status — NEXORA OS 0.2.0 "Shorouk"

Last updated: 2026-12-14. This file is the single source of truth.

## Works and is verified

| Component | Evidence |
| --- | --- |
| A hybrid ISO from Debian 13 (trixie), built by GitHub Actions | Run 3 (0.1.0) succeeded; 0.2.0 in the build log below |
| Arabic first: `ar_EG.UTF-8`, `eg,us` keyboard, Cairo | `verify-iso.sh` reads the contents of the squashfs |
| Identity: logo, wallpaper, GTK theme, login screen, boot splash | `verify-iso.sh` asserts the files are inside the image |
| **NEXORA Assistant** (new in 0.2.0) | Provider client, history and context trimming tested against a fake Ollama and a fake OpenAI-compatible server: 23 checks |
| **NEXORA System Manager** (new in 0.2.0) | Data collection on the build host, the privilege policy, and 25 checks that the privileged helper refuses everything it must refuse |
| Boot menu labelled "NEXORA OS" | Fixed in 0.2.0; the build fails if the menu is still Debian's, and the hook itself has 9 checks |
| A full test log | `docs/TESTING.md`: 68 checks, 0 failures |

## Partial

| Component | State |
| --- | --- |
| Installer | The stock Debian installer, from the boot menu, unbranded |
| Security centre | Command line, read-only. No GUI, no automatic remediation |
| Hardening | A few sysctl values; no firewall profile, AppArmor not enforcing |
| System manager actions | Run through `pkexec` and a small privileged helper; not exercised in a real polkit session yet |

## Not started

App store · Developer Studio · Data Lab · NEXORA package repository · automatic
updates · Arabic installer translation · NEXORA `.deb` packages.

## Review of 0.1.0 — the defects I actually found

I inspected the repository, downloaded the published ISO (2,103,607,296 bytes, checksum
matches), read its contents (`isolinux/live.cfg`, `boot/grub/grub.cfg`, `.disk/info`,
`.disk/mkisofs`) and the run 3 build log.

| # | Defect | Severity | State in 0.2.0 |
| --- | --- | --- | --- |
| 1 | The boot menu said "Live system (amd64)", not "NEXORA OS". Cause: the hook lived in `config/binary_local-hooks/`, which live-build 3 does not scan | high | **Fixed and verified in a published ISO**: the hook now lives at `config/hooks/live/9000-nexora-boot-branding.binary`, the build fails if the labels do not change, and I read the labels back out of the downloaded image |
| 2 | `.disk/info` says "Debian GNU/Linux 0.1.0 \"Trixie\"" (the volume label itself is `NEXORA_OS`) | low | Recorded, not fixed |
| 3 | Nobody has booted the ISO, and CI does not boot it | high | Recorded, out of scope this round |
| 4 | Window decorations are the xfwm4 "Default" theme: no xfwm4 theme assets ship | medium | Recorded, not fixed |
| 5 | The plymouth splash has never been seen on a screen | medium | Recorded |
| 6 | The panel layout and xfconf files have never been rendered in a real session | medium | Recorded |
| 7 | The installer is Debian-branded | medium | Recorded |
| 8 | LibreOffice is absent (2 GiB release limit) | medium | Recorded |
| 9 | `LANGUAGE=ar` makes untranslated applications fall back to English, so some stock dialogs mix languages | low | Recorded |
| 10 | Headroom under the 2 GiB cap is only 43,876,352 bytes: any large addition needs something removed | constraint | Recorded; the build fails when the cap is crossed |
| 11 | No test exercises any GTK interface; only the data and client layers are tested | structural | Recorded |

## Build log

| run | result |
| --- | --- |
| 1 (2026-12-14) | Failed: `fonts-kacst` is not in Debian 13, `live-installer-launcher` does not exist in Debian |
| 2 (2026-12-14) | ISO built at 2,216,116,224 bytes and passed every content check, but the release upload was rejected (2 GiB cap) |
| 3 (2026-12-14) | Full success: 2,103,607,296 bytes, sha256 `738b7405…` |
| 4 (0.2.0) | Failed at the boot-menu guard: the hook had still never been executed (wrong path). The guard prevented a second Debian-branded ISO from shipping |
| 5 (0.2.0) | Succeeded: 2,105,671,680 bytes, sha256 `8d792e59…`, and the menu now reads "NEXORA OS (live)" in isolinux and "NEXORA OS live" in GRUB. The installer entries still said "Start installer", so that was fixed |
| 6 (0.2.0) | **Succeeded**: 2,105,671,680 bytes, sha256 `d3ef750d60fd879bd8042f6993f4c81e03619352683bb7a66256eedad1576357`. I checked the published ISO myself: "NEXORA OS (live)" in isolinux, "NEXORA OS live" in GRUB, "Install NEXORA OS" in the installer menu. One isolinux label still reads "Start installer with speech synthesis"; the pattern is fixed in main and lands in the next build |

## Not yet tested

**Booting.** There is no automated boot test and no version of this image has been booted
on real hardware or in a VM. The system manager's privileged actions have not run in a
real polkit session, and no GTK window has been exercised by a test. Everything above
marked "works" means: verified the way its evidence column says, and nothing more.
