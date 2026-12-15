<div dir="rtl">

# نكسورا OS — NEXORA OS

توزيعة لينكس **عربية أولًا** مبنية على **Debian 13 (trixie)**، بهوية بصرية خاصة، تُبنى آليًا إلى ملف ISO حقيقي على GitHub Actions.

**الإصدار: 0.7.0 «ضحى» — نسخة تجريبية للمطوّرين، ليست جاهزة للاستخدام اليومي بعد.**

## ما هذا المشروع فعلًا

سطح مكتب XFCE كامل ومُهيَّأ بالعربية (لغة، لوحة مفاتيح مصرية، خطوط عربية، اتجاه من اليمين لليسار) فوق قاعدة Debian حقيقية، مع هوية نكسورا: الاسم، الشعار، الخلفية، شاشة الإقلاع، شاشة تسجيل الدخول، وثيم GTK خاص. كل هذا يُجمَّع إلى ISO قابل للإقلاع عبر `live-build`، ويُبنى تلقائيًا في GitHub Actions.

## ما هذا المشروع ليس

- ليس سطح مكتب مكتوبًا من الصفر. سطح المكتب هو XFCE، ونكسورا هي الهوية والإعدادات والتطبيقات فوقه. راجع `docs/adr/0002-desktop-environment.md`.
- ليس توزيعة جاهزة للإنتاج. المرحلة الأولى تُنتج ISO للإقلاع والتجربة، وليست بديلًا مستقرًا لنظامك الحالي.
- لا يحتوي على متجر تطبيقات ولا مساعد ذكاء اصطناعي بعد. هذه مذكورة في `docs/STATUS.md` كـ «لم يبدأ».

## التنزيل والبناء

أحدث ISO (2.0 جيجابايت، لا يحتاج تسجيل دخول):

https://github.com/AshrafSharif953/nexora-os/releases/download/nightly/nexora-os-0.7.0-amd64.iso

بصمة الملف موجودة في `SHA256SUMS` بجواره في نفس القسم. اكتبه على فلاشة 4 جيجا
واقلع منها (التفاصيل في `docs/INSTALL.md`).

- البناء الآلي: تبويب **Actions**، أو قسم **Releases** (وسم `nightly`).
- البناء على جهازك: `docs/BUILD.md`.

## الحالة الحقيقية للمشروع

اقرأ `docs/STATUS.md` وسجل الاختبارات `docs/TESTING.md`. هو الملف الذي يقول بالضبط ما يعمل، وما هو جزئي، وما لم يبدأ. لا نكتب في هذا المستودع أن ميزة تعمل قبل أن تعمل.

## بنية المستودع

```
core/              إعدادات live-build (القاعدة، الحزم، الخطافات)
desktop/           إعدادات سطح المكتب (XFCE) والجلسة
ai/                مساعد نكسورا (Ollama أو مفتاحك السحابي)
cybersecurity/     مركز الأمان
developer-studio/  بيئة المطوّر — لم يبدأ
data-lab/          مختبر البيانات
system-manager/    مدير النظام وتطبيقات نكسورا
updates/           تحديثات نكسورا (تحديثات الحزم وإصدارات النظام)
app-store/         المتجر
installer/         المُثبِّت
packages/          حزم إضافية خاصة بنكسورا
themes/            الثيم والشعار والخلفيات
localization/      سياسة العربية والخطوط والترجمة
security/          سياسة الأمان والتقوية
tests/             اختبارات آلية
scripts/           سكربتات البناء
docs/              التوثيق وقرارات التصميم
```

## الترخيص

كود نكسورا الخاص: GPL-3.0-or-later (انظر `LICENSE`). حزم Debian المضمَّنة تحتفظ بتراخيصها الأصلية.

</div>

---

# NEXORA OS (English)

An **Arabic-first** Linux distribution built on **Debian 13 (trixie)** with its own visual identity, assembled into a real bootable ISO with `live-build` and built automatically by GitHub Actions.

**Version 0.7.0 "Duha" — developer preview, not a daily driver.**

- What it is: a configured XFCE desktop on a real Debian base, Arabic locale and keyboard by default, NEXORA branding, and two NEXORA applications (an assistant that talks to your own Ollama or cloud key, and a system manager that shows and changes system state), packaged as a hybrid ISO.
- What it is not: a desktop environment written from scratch, or a production-ready distribution.
- Download: https://github.com/AshrafSharif953/nexora-os/releases/download/nightly/nexora-os-0.7.0-amd64.iso (2.0 GB, no login needed; verify it against `SHA256SUMS` next to it).
- Status: `docs/STATUS.md` is the source of truth for what works, what is partial and what has not started; `docs/TESTING.md` records every test and its result.
- Build: `.github/workflows/build-iso.yml` (CI) or `docs/BUILD.md` (local).

License: GPL-3.0-or-later for NEXORA's own code; bundled Debian packages keep their own licenses.
