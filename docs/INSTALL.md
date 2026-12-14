<div dir="rtl">

# تجربة نكسورا وتثبيتها

## 1. نزّل الملف

من تبويب **Releases** في المستودع (وسم `nightly`) أو من تبويب **Actions** كـ artifact.
تأكد من البصمة:

```bash
sha256sum nexora-os-0.3.0-amd64.iso
```

قارنها بمحتوى ملف `SHA256SUMS`.

## 2. اكتبها على فلاشة (4 جيجا أو أكثر)

- لينكس: `sudo dd if=nexora-os-0.3.0-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync`
- ويندوز: Rufus أو balenaEtcher، وضع ISO.
- **تنبيه:** الأمر `dd` يمسح الفلاشة بالكامل. تأكد من اسم القرص.

## 3. أقلع

اختر الفلاشة من قائمة الإقلاع (F12 أو F2 حسب الجهاز). القائمة تعرض
«NEXORA OS (live)». النسخة تعمل من الفلاشة بدون أي تغيير على القرص الصلب.

مستخدم النظام الحيّ: `nexora`. كلمة المرور الافتراضية للنظام الحيّ في دبيان هي `live`،
وهي مطلوبة فقط عند تنفيذ إجراءات تحتاج صلاحيات من مدير النظام.

## 4. جرّب العربي

- اللغة الافتراضية عربية.
- للتبديل بين العربي والإنجليزي على لوحة المفاتيح: **Alt+Shift**.

## 5. ثبّت على القرص (اختياري)

أعد الإقلاع من الفلاشة واختر **Install NEXORA OS** من قائمة الإقلاع. يفتح مثبّت
دبيان الرسمي. (لا توجد أيقونة تثبيت داخل الجلسة الحيّة في هذه النسخة.)
اقرأ كل خطوة قبل الضغط على «التالي»، خصوصًا خطوة تقسيم القرص.

**تحذير:** المثبّت في هذه النسخة هو مثبّت دبيان كما هو، بواجهة إنجليزية/عربية
لكنه ليس بهوية نكسورا، ولا يوفّر تشفيرًا للقرص بشكل افتراضي. هذه النسخة
تجريبية: لا تثبّتها على جهازك الأساسي بدون نسخة احتياطية.

</div>

---

# Installing NEXORA OS (English)

1. **Download** the ISO from Releases (`nightly`) or the Actions artifact, and
   compare its SHA-256 with `SHA256SUMS`.
2. **Write it to a USB stick** (4 GB+): `dd if=... of=/dev/sdX bs=4M oflag=sync`
   on Linux, Rufus or balenaEtcher on Windows. `dd` erases the stick.
3. **Boot** it from the firmware boot menu. The entry reads "NEXORA OS (live)".
   The live user is `nexora`; Debian's live default password is `live`, which is only
   needed when the system manager asks for admin rights.
4. **Try it**: Arabic is the default locale; `Alt+Shift` switches the keyboard
   between Egyptian Arabic and US.
5. **Install** (optional): reboot into the ISO and choose "Install NEXORA OS" in the
   boot menu; that starts the stock Debian installer. There is no install icon
   inside the live session in this version. It is not NEXORA-branded, and it does not enable disk
   encryption by default. This is a developer preview: do not install it over a
   machine you cannot rebuild.

If the ISO does not boot, that is the most valuable bug report this project can
get: open an issue with the machine model, the firmware mode (UEFI or legacy) and
where it stopped.
