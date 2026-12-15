<div dir="rtl">

# حالة المشروع — NEXORA OS 0.7.0 «ضحى»

آخر تحديث: 2026-12-15. هذا الملف هو المصدر الوحيد للحقيقة.

## يعمل ومُتحقَّق منه

| المكوّن | الدليل |
| --- | --- |
| ISO هجين من Debian 13 (trixie) يُبنى على GitHub Actions | 0.2.0 في السجل أدناه؛ 0.3.0 هو التشغيل 7 |
| **اختبار الإقلاع في CI** (جديد في 0.3.0) | وظيفة منفصلة عن النشر: تُقلع الـISO في QEMU، تضغط Enter على قائمة الإقلاع، وتنتظر رسائل النواة ثم وصول userspace على الـserial console (حد 20 دقيقة)، ثم تُقلع مُدخل التثبيت وتصوّر شاشته. الشاشات وآخر 100 سطر من كل لوج في `nexora-os-boot-evidence`. **النتيجة تُسجَّل هنا ولا تمنع النشر** — القرار في القسم «اختبار الإقلاع» أدناه |
| **مركز الأمان** (جديد في 0.4.0) | تطبيق GTK للقراءة فقط: التحديثات، الجدار الناري، تشفير القرص، المنافذ المستمِعة، الحسابات وصلاحياتها، وسجل الدخول — كلها من النظام الحقيقي. إجراء واحد فقط (تشغيل/إيقاف الجدار الناري) بموافقة صريحة في النافذة ثم `pkexec` عبر مساعد بقائمة بيضاء: 45 فحصًا |
| **هوية نكسورا في المثبّت** (0.3.0، ورسومي بالعربي من 0.4.0) | `scripts/brand-installer.py` يستبدل شعار دبيان داخل initrd المثبّت الرسومي (initrd النصّي لا شعار فيه، ويُترك كما هو)، و`installer/nexora-preseed.cfg` يُحقن داخل initrd المثبّت نفسه (d-i يقرأه قبل تركيب القرص) فيضبط العربية ولوحة `eg` والقاهرة. 21 فحصًا، والبناء يفشل لو لم يُستبدل الشعار أو لم يُوصَّل الـpreseed |
| عربي أولًا: `ar_EG.UTF-8`، لوحة مفاتيح `eg,us`، القاهرة | `verify-iso.sh` يفحص المحتوى داخل الـsquashfs |
| الهوية: شعار، خلفية، ثيم GTK، شاشة دخول، شاشة إقلاع | `verify-iso.sh` يفحص وجود الملفات |
| مساعد نكسورا | عميل المزوّد + التاريخ + إدارة السياق مُختبرة مقابل Ollama وهمي ومزوّد OpenAI وهمي: 23 فحصًا |
| مدير نظام نكسورا | جمع البيانات على جهاز البناء + سياسة الصلاحيات + رفض المساعد المُميّز للأوامر غير المسموحة: 25 فحصًا |
| تسمية قائمة الإقلاع «NEXORA OS» | أُصلحت في 0.2.0 ومُتحقَّق منها في ISO منشور، والبناء يفشل الآن إن بقيت التسمية دبيان، والخطاف نفسه مُختبر: 12 فحصًا |
| سجل الاختبارات كاملًا | `docs/TESTING.md`: 139 فحصًا، صفر فشل |
| **تحديثات نكسورا** (جديد في 0.7.0) | نافذة تعرض الحزم القابلة للتحديث وإصداراتها الحالية والمتاحة، وتثبّتها عبر مساعد واحد تحت pkexec (`refresh`/`upgrade` فقط)، وتقارن إصدار النظام بأحدث إصدار منشور على GitHub وتعطي الرابط. وخلفها مؤقّت systemd يحدّث قوائم الحزم بعد الإقلاع بثلاث دقائق ثم يوميًا ويسجّل الحالة، وإشعار سطح مكتب مرة واحدة في اليوم عند وجود تحديثات. 30 فحصًا |
| **مفتاح لغة الواجهة** (جديد في 0.7.0) | في مدير النظام: يكتب كتلة واحدة معلّمة في `~/.xsessionrc` لهذا الحساب فقط، فتصبح الواجهة كلها بلغة واحدة عند الدخول التالي. الحل الصادق لخلط اللغات: الترجمة العربية الجزئية في بعض البرامج خاصية في دبيان لا تُصلَح من طرفنا |
| **صورة أصغر بمساحة مقاسة** (جديد في 0.7.0) | خطاف `0999-nexora-slim` يحذف ما لا يستخدمه أحد ويطبع ما وفّره: فهارس apt وكاشها، وترجمات لغات لا يمكن اختيارها (العربية والإنجليزية فقط مولّدتان)، والتوثيق وصفحات man، وبرامج ثابتة لكرت شبكات خادم |
| **مختبر البيانات** (جديد في 0.6.0) | تطبيق GTK عربي أولًا: CSV/TSV بكل الفواصل وبترميز UTF-8 وCP1256، وJSON وSQLite وExcel، ونوع لكل عمود وإحصاؤه، وتجميع، واستعلام SQL للقراءة فقط، ورسم أعمدة/خط/دائري بخطوط عربية موصولة واتجاه من اليمين. الأرقام العربية الهندية (١٢٠) تُقرأ كأرقام، و«غير متوفر» قيمة ناقصة لا صفر. 46 فحصًا، ويعمل أيضًا من سطر الأوامر |
| **متجر نكسورا** (جديد في 0.6.0) | 48 حزمة مجانية من مستودع دبيان و4 حزم جاهزة، بوصف عربي، وتثبيت عبر apt بمساعد واحد تحت pkexec لا يقبل إلا أسماء في الكتالوج ولا يمسّ حزم النظام. البناء يفشل لو كان اسم في الكتالوج غير موجود في الأرشيف. 29 فحصًا |
| **تثبيت كامل من البداية للنهاية في QEMU** (جديد في 0.4.0) | التشغيل 18: تثبيت غير مراقب على قرص virtio، 176 صورة شاشة للخطوات، ثم إقلاع القرص نفسه والدخول عليه: `NEXORA OS 0.4.0 (fajr)`، `nexora@nexora:~$`، و`/etc/os-release` من النظام المثبّت يقول نكسورا 0.4.0 |
| **شاشة الإقلاع وزخرفة النوافذ وخلفية سطح المكتب** (0.5.0، والخلفية مُتحقَّق منها في 0.5.1) | شاشة plymouth على الشاشة (`live-frame-03`: شعار نكسورا على خلفية داكنة)، وشريط عنوان داكن بالعربية على نافذة طرفية في النظام المثبّت، و`.disk/info` يقول «NEXORA OS 0.5.1 (fajr)»، وخلفية نكسورا ظاهرة على سطح المكتب في صورة اختبار التثبيت (التشغيل 49544098419) |

| **المثبّت رسومي وبالعربي افتراضيًا** (جديد في 0.4.0) | صورة الشاشة من اختبار الإقلاع: شعار نكسورا أعلى الشاشة، العنوان «اكتشاف عتاد الشبكة»، النص محاذى لليمين، والأزرار «استمر / رجوع» بترتيب من اليمين لليسار. اللغة العربية تُختار من الـpreseed، فلا يظهر سؤال اللغة أصلًا |

## جزئي

| المكوّن | الحالة |
| --- | --- |
| المُثبِّت | شعار نكسورا مُتحقَّق منه داخل initrd الـISO المنشور، و`preseed.cfg` داخله أيضًا. لكن آخر اختبار إقلاع شغّل المقدّمة النصّية وسأل عن اللغة بالإنجليزية، فالعربية على الشاشة **غير مُثبتة**. القرار في `docs/adr/0006` |
| مركز الأمان | الواجهة الرسومية الجديدة للقراءة فقط؛ الإصلاح التلقائي غير موجود، وإجراء الجدار الناري لم يُجرَّب في جلسة polkit حقيقية بعد |
| التقوية الأمنية | بعض قيم sysctl؛ لا جدار ناري ولا AppArmor في وضع الحظر |
| إجراءات مدير النظام | تُنفَّذ عبر `pkexec` والمساعد المُميّز؛ لم تُجرَّب في بيئة polkit حقيقية بعد |

## لم يبدأ

متجر التطبيقات · Developer Studio · Data Lab · مستودع حزم نكسورا · التحديثات الآلية ·
حزم `.deb` خاصة بنكسورا.

## العيوب المفتوحة

| # | العيب | الخطورة | الحالة |
| --- | --- | --- | --- |
| 2 | `.disk/info` يقول «Debian GNU/Linux» | منخفضة | **أُصلح في 0.5.0**: الخطاف يكتبه بإصدار البناء، والبناء يفشل لو لم يبدأ بـ«NEXORA OS» |
| 4 | زخرفة النوافذ (xfwm4) ثيمها «Default» | متوسطة | **أُصلح في 0.5.0**: ثيم `Nexora-Dark` بمحتوياته، وصورة سطح المكتب من التشغيل 49526725219 تُظهر شريط عنوان داكنًا بالعربية |
| 5 | شاشة الإقلاع (plymouth) لم تُرَ على شاشة حقيقية؛ اختبار الإقلاع يرى نهاية الإقلاع لا شاشة الإقلاع نفسها | متوسطة | مسجّل |
| 6 | تخطيط اللوحة وملفات xfconf | متوسطة | **أُصلح في 0.5.0**: اللوحة وأيقونات سطح المكتب ظهرت في جلسة حقيقية. أما الخلفية فبقت خلفية XFCE الافتراضية، وهو العيب 14 |
| 8 | LibreOffice غير موجود (حد 2 جيجابايت) | متوسطة | **حُلّ عمليًا في 0.6.0**: المتجر يثبّت حزمة المكتب بضغطة واحدة من مستودع دبيان، والصورة تبقى تحت السقف |
| 9 | `LANGUAGE=ar` يجعل التطبيقات غير المترجمة ترجع للإنجليزية، فتُخلط اللغات في بعض النوافذ | منخفضة | **مُخفَّف في 0.7.0**: مفتاح لغة الواجهة في مدير النظام يجعل الواجهة كلها لغة واحدة عند الحاجة. السبب نفسه (ترجمة عربية جزئية) في دبيان |
| 10 | الهامش تحت سقف 2 جيجابايت ضيّق (‏41.8 ميجابايت في 0.2.0)؛ أي إضافة كبيرة تحتاج حذف غيرها | قيد | مسجّل، والبناء يفشل عند تجاوز السقف |
| 11 | واجهات GTK لا يختبرها أي اختبار آلي؛ صورة الإقلاع تُثبت أنها تُرسم، لا أنها تعمل | بنيوية | مسجّل |
| 12 | اختبار الإقلاع يعمل داخل QEMU على الـrunner، وقد يعمل بمحاكاة كاملة بلا `/dev/kvm`؛ عندها يكون أبطأ بكثير وقد يصل للحد الزمني | متوسطة | مُقاس: التشغيل 8 طبع `accelerator: tcg (no /dev/kvm ...)`، والحد 20 دقيقة. النتيجة تُسجَّل ولا تمنع النشر |
| 13 | المثبّت الرسومي كان يرجع للمقدّمة النصّية (`Framebuffer not available`)، والمقدّمة النصّية لا تستطيع رسم العربي أصلًا | عالية | **أُصلح ومُتحقَّق منه بالصورة** (التشغيل 15): مدخلات التثبيت بقت `console=tty0` وحدها، لأن d-i مع وجود preseed في الـinitramfs يشغّل مثبّتًا واحدًا على الكونسول المفضّل، والكونسول التسلسلي كان يكسب فيختار المقدّمة النصّية. الـpreseed بقى يشغّل `modprobe bochs` وينتظر `/dev/fb0` ويكتب `NEXORA-FRAMEBUFFER-OK`، والمثبّت بقى رسوميًا وبالعربي كما في صورة الاختبار |
| 14 | خلفية سطح المكتب لا تُطبَّق في النظام المثبّت | متوسطة | **أُصلح في 0.5.1 ومُتحقَّق منه بالصورة** (التشغيل 49544098419): ملف إعداد xfconf كان اسمه `xfdesktop.xml`، وxfconf لا يقرأ إلا ملفًا باسم القناة نفسه (`xfce4-desktop.xml`)، وسكربت الخلفية كان يضبط خصائص موجودة فقط، والبروفايل الجديد لا يحوي أي خصائص. الآن الملف باسمه الصحيح في `/etc/skel` و`/etc/xdg`، والسكربت ينشئ خصائص الخلفية لكل شاشة ولكل workspace، ولوجّه وقائمة الخصائص الحقيقية تُطبع في دليل الاختبار |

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
| 13 (0.4.0) | بُني ونُشر. اختبار الإقلاع: `NEXORA-PRESEED-LOADED` ظهر (الـpreseed يُقرأ فعلًا)، ثم `Framebuffer not available` — المثبّت نصّي، وقائمة لغاته فيها «C» و«English» فقط، وهذا سبب استحالة العربي في النصّي |
| 14 (0.4.0) | أُضيف `modprobe bochs` وانتظار `/dev/fb0`: اللوج يقول `NEXORA-FRAMEBUFFER-OK`، والمثبّت **ما زال نصّيًا**. أول تشغيل لاختبار التثبيت: التثبيت غير المراقب اشتغل، والقرص المثبَّت أقلع إلى شاشة دخول نكسورا، لكن الوظيفة قالت FAIL لأنها كانت تنتظر نصًا إنجليزيًا |
| 15 (0.4.0) | `debian-installer/framebuffer boolean true` — ما زال نصّيًا. السبب الحقيقي: `reopen-console` في d-i مع وجود preseed يشغّل مثبّتًا واحدًا على الكونسول المفضّل، والكونسول التسلسلي كان يكسب |
| 16 (0.4.0) | **نجح**: مدخلات التثبيت بقت `console=tty0` وحدها → المثبّت رسومي وبالعربي (صورة في التقرير). اختبار التثبيت: التثبيت اكتمل والنظام المثبّت أقلع إلى شاشة دخول نكسورا الرسومية، والوظيفة سجّلت FAIL لأن علامة الانتهاء كانت تُنتظر على الـserial |
| 17 (0.4.0) | التثبيت اكتمل بعد 960 ثانية، والقرص أقلع ووصل إلى `login:` — لكن الدخول الآلي فشل: الاختبار كان ينتظر كلمة «assword» والموجّه عربي («كلمة السر»). ومن نفس اللوج ظهر عيب آخر: شاشة الدخول كانت تكتب «NEXORA OS 0.1 (nawah)» على نسخة 0.4.0 |
| 18 (0.4.0) | **نجح بالكامل** (التشغيل 49508125818، 9fb17ad): المثبّت رسومي وبالعربي، والتثبيت غير المراقب اكتمل بعد 1020 ثانية، والقرص سليم (`qemu-img check`: No errors)، والنظام المثبّت أقلع إلى شاشة دخول نكسورا، ووظيفة التثبيت سجّلت PASS في التقييمات الثلاثة. جلسة الـserial من النظام المثبّت: `NEXORA OS 0.4.0 (fajr)` على شاشة الدخول، `nexora login: nexora`، موجّه كلمة السر بالعربي «كلمة السر»، ثم `nexora@nexora:~$`، و`uname -r` أعطى `6.12.121+deb13-amd64`، و`/etc/os-release` يقول `PRETTY_NAME="NEXORA OS 0.4.0 (fajr)"`، والقرص `/dev/vda1 12G 3.5G مستخدم` |
| 19 (0.5.0) | **نجحت الوظائف الأربع** (التشغيل 49534784581، 7156814): 2,105,671,680 بايت، sha256 `2f902340…`، واختبار التثبيت سجّل PASS في التقييمات الثلاثة. لكن صورة سطح المكتب في النظام المثبّت أظهرت خلفية XFCE الافتراضية، فالعيب 14 كان لا يزال قائمًا: ملف الإعداد كان باسم خاطئ والسكربت لا ينشئ خصائص |
| 20 (0.5.1) | **نجح بالكامل** (التشغيل 49544098419، 075644d): 2,105,671,680 بايت، sha256 `6a727bcf248ec45a973fe2e52939b114395855d98d639cdde064ae62fce45480`، ونزّلت الـISO المنشور بنفسي وحسبت بصمته فطابقت `SHA256SUMS`. اختبار الإقلاع PASS، واختبار التثبيت PASS (التثبيت اكتمل، القرص أقلع، الدخول نجح، `qemu-img check`: No errors). لوج `nexora-set-wallpaper` من النظام المثبّت يبيّن أنه ضبط `/backdrop/screen0/monitorVirtual-1/workspace0..3/last-image`، وصورة سطح المكتب تُظهر خلفية نكسورا |

| 21 (0.6.0) | **نجح بالكامل** (التشغيل 49558935890، de3ec2f): 2,107,736,064 بايت (2010.1 ميجابايت، تحت سقف 2048)، sha256 `3cf2d86d…`، والوظائف الأربع نجحت. نزّلت الـISO المنشور وحسبت بصمته فطابقت `SHA256SUMS`. اختبار التثبيت PASS (تثبيت، إقلاع القرص، دخول، `qemu-img check`: No errors)، وصورة سطح المكتب تُظهر خلفية نكسورا وأيقونات مختبر البيانات ومدير النظام ومركز الأمان، ولوج الخلفية من النظام المثبّت يبيّن خصائص `/backdrop/screen0/monitorVirtual-1/workspace0..3` |

| 22 (0.7.0) | **نجح بالكامل** (التشغيل 49575441579، 10eb081): الوظائف الأربع نجحت. خطاف التنحيف طبع الأرقام في لوج البناء: 3355 ميجابايت قبل التنحيف و2798 بعده (557 ميجابايت أقل: فهارس apt 156، ترجمات اللغات غير المستخدمة 188، التوثيق وman 58، برامج ثابتة لكرت شبكات خادم 154، متفرقات 1). الـISO نزل من 2,107,736,064 إلى **1,984,790,528 بايت** (1892.8 ميجابايت، أقل بـ117.2)، والمساحة الفاضلة تحت السقف بقت 155.2 ميجابايت بدل 37.6. sha256 `9b78195b…`، ونزّلت الـISO وحسبت بصمته فطابقت `SHA256SUMS`. اختبار الإقلاع PASS، واختبار التثبيت PASS (تثبيت، إقلاع، دخول، `qemu-img check`: No errors)، وشاشة الدخول في الجلسة الحية عربية بالكامل بعد التنحيف، وصورة سطح المكتب المثبّت تُظهر الخلفية والأيقونات |

## اختبار الإقلاع

قرار 0.3.0: **اختبار الإقلاع لا يمنع النشر.** النشر يعتمد على البناء وعلى `verify-iso.sh`
(فحص محتوى الـsquashfs داخل البناء). اختبار الإقلاع وظيفة منفصلة `continue-on-error`،
تنتج دليلًا بصريًا وتُسجَّل نتيجتها هنا. السبب: الـrunner عادة بلا `/dev/kvm`، فالإقلاع
محاكاة كاملة، وإخفاقه يقول شيئًا عن الـrunner لا عن الصورة — وقد أثبت التشغيل 8 ذلك
بالضبط: الصورة أقلعت ووصلت لقائمة نكسورا، والاختبار هو اللي ما ضغطش زرار.

## ما لم يُختبر بعد

**الإقلاع على جهاز حقيقي.** اختبار الإقلاع في CI يُقلع الـISO داخل QEMU على الـrunner،
لا على عتاد حقيقي. أول إقلاع على جهاز المستخدم يبقى تجربة المستخدم، وما يُثبته التشغيل 7
هو أن الصورة تصل إلى سطح المكتب وإلى مثبّت حيّ في جهاز افتراضي. كذلك لم تُجرَّب إجراءات
مدير النظام التي تحتاج صلاحيات (`pkexec`) في جلسة polkit حقيقية. وخلفية سطح المكتب مُتحقَّق منها من صورة اختبار التثبيت داخل QEMU فقط، لا على عتاد حقيقي.

</div>

---

# Project status — NEXORA OS 0.7.0 "Duha"

Last updated: 2026-12-15. This file is the single source of truth.

## Works and is verified

| Component | Evidence |
| --- | --- |
| A hybrid ISO from Debian 13 (trixie), built by GitHub Actions | 0.2.0 in the build log below; 0.3.0 is run 7 |
| **Boot test in CI** (new in 0.3.0) | A job separate from publishing: it boots the ISO in QEMU, presses Enter on the boot menu, waits for kernel output and then userspace on the serial console (20 minute budget), then boots the installer entry and screenshots it. The screenshots and the last 100 lines of each serial log are in the `nexora-os-boot-evidence` artifact. **The result is recorded here; it does not gate the release** — see "The boot test" below |
| **Security Centre** (new in 0.4.0) | A read-only GTK application: updates, firewall, disk encryption, listening sockets, accounts and their privileges, and the login record, all read from the real system. One action only (turn the firewall on or off) with explicit confirmation in the window and then `pkexec` through a whitelisted helper: 45 checks |
| **NEXORA identity in the installer** (0.3.0, graphical and Arabic since 0.4.0) | `scripts/brand-installer.py` replaces the Debian banner inside the graphical installer's initrd (the text installer's initrd has no banner and is left as it is), and `installer/nexora-preseed.cfg` is injected into the installer initrd itself (d-i reads it before the CD is mounted), setting Arabic, the `eg` keyboard and Cairo. 21 checks; the build fails if the banner is not replaced or the preseed is not wired in |
| Arabic first: `ar_EG.UTF-8`, `eg,us` keyboard, Cairo | `verify-iso.sh` reads the contents of the squashfs |
| Identity: logo, wallpaper, GTK theme, login screen, boot splash | `verify-iso.sh` asserts the files are inside the image |
| NEXORA Assistant | Provider client, history and context trimming tested against a fake Ollama and a fake OpenAI-compatible server: 23 checks |
| NEXORA System Manager | Data collection on the build host, the privilege policy, and 25 checks that the privileged helper refuses everything it must refuse |
| Boot menu labelled "NEXORA OS" | Fixed in 0.2.0 and verified in a published ISO; the build fails if the menu is still Debian's; the hook has 12 checks |
| A full test log | `docs/TESTING.md`: 139 checks, 0 failures |
| **NEXORA Updates** (new in 0.7.0) | A window that lists the upgradable packages with their current and available versions, installs them through one pkexec helper (`refresh`/`upgrade` only), and compares the installed NEXORA version with the newest published release, with a link. Behind it a systemd timer refreshes the lists three minutes after boot and once a day and records the state, and a session script says so once a day with a desktop notification. 30 checks |
| **Interface-language switch** (new in 0.7.0) | In the system manager: writes one marked block into `~/.xsessionrc` for that account only, so the whole interface can be one language at the next login. It is the honest answer to mixed-language windows: partial Arabic catalogs are a Debian-side property we cannot fix from here |
| **A measurably smaller image** (new in 0.7.0) | The `0999-nexora-slim` hook removes what nobody uses and prints what it freed: apt indexes and caches, catalogs for languages the image cannot select (only Arabic and English locales are generated), documentation and man pages, and firmware for server network cards |
| **Data Lab** (new in 0.6.0) | An Arabic-first GTK workbench: CSV/TSV in any delimiter and in UTF-8 or CP1256, JSON, SQLite and Excel; every column typed and described; grouping and aggregation; one read-only SQL statement; bar, line and pie charts with shaped Arabic labels, drawn right to left. Arabic-Indic digits are numbers and "غير متوفر" is missing rather than zero. 46 checks, and it also runs headless |
| **NEXORA Store** (new in 0.6.0) | 48 free Debian packages and 4 bundles with Arabic descriptions, installed through apt by one pkexec helper that accepts only catalog names and never touches system packages. The build fails if a catalog name is not in the archive. 29 checks |
| **A full install end to end in QEMU** (new in 0.4.0) | Run 18: an unattended install onto a virtio disk, 176 screenshots of the steps, then the disk itself booted and logged into: `NEXORA OS 0.4.0 (fajr)`, `nexora@nexora:~$`, and `/etc/os-release` on the installed system says NEXORA 0.4.0 |
| **Boot splash, window decorations, desktop wallpaper** (0.5.0; the wallpaper proven in 0.5.1) | The plymouth splash is on screen (`live-frame-03`: the NEXORA mark on a dark background), a dark Arabic titlebar on a terminal window in the installed system, `.disk/info` reads "NEXORA OS 0.5.1 (fajr)", and the NEXORA wallpaper is on the desktop in the install test's screenshot (run 49544098419) |

| **Installer graphical and Arabic by default** (new in 0.4.0) | The boot-test screenshot: the NEXORA banner at the top, the heading "اكتشاف عتاد الشبكة", right-aligned Arabic text, and the "استمر / رجوع" buttons laid out right to left. The language comes from the preseed, so the language question never appears |

## Partial

| Component | State |
| --- | --- |
| Installer | The NEXORA banner is verified inside the published ISO's initrd, and so is `preseed.cfg`. But the last boot test ran the text frontend and asked for the language in English, so Arabic on screen is **not proven**. Decision in `docs/adr/0006` |
| Security Centre | The new graphical front end is read-only; there is no automatic remediation, and the firewall action has not run in a real polkit session yet |
| Hardening | A few sysctl values; no firewall profile, AppArmor not enforcing |
| System manager actions | Run through `pkexec` and a small privileged helper; not exercised in a real polkit session yet |

## Not started

App store · Developer Studio · Data Lab · NEXORA package repository · automatic
updates · NEXORA `.deb` packages.

## Open defects

| # | Defect | Severity | State |
| --- | --- | --- | --- |
| 2 | `.disk/info` says "Debian GNU/Linux" | low | **Fixed in 0.5.0**: the hook writes it with the build version, and the build fails unless it starts with "NEXORA OS" |
| 4 | Window decorations are the xfwm4 "Default" theme | medium | **Fixed in 0.5.0**: a `Nexora-Dark` xfwm4 theme ships, and the desktop screenshot from run 49526725219 shows a dark Arabic titlebar |
| 5 | The plymouth splash has never been seen | medium | **Fixed in 0.5.0**: plymouth skipped the splash because a serial console was on the command line; `plymouth.ignore-serial-consoles` fixed it, and `live-frame-03` shows the NEXORA mark on screen |
| 6 | The panel layout and xfconf files | medium | **Fixed in 0.5.0**: the panel and desktop icons rendered in a real session. The wallpaper still did not apply, which is defect 14 |
| 8 | LibreOffice is absent (2 GiB release limit) | medium | **Addressed in 0.6.0**: the store installs the office pack in one click from the Debian archive, and the image stays under the cap |
| 9 | `LANGUAGE=ar` makes untranslated applications fall back to English, so some stock dialogs mix languages | low | **Mitigated in 0.7.0**: the interface-language switch in the system manager makes the whole interface one language when that is wanted. The cause itself (partial Arabic catalogs) is Debian's |
| 10 | Headroom under the 2 GiB cap is thin (41.8 MB at 0.2.0): any large addition needs something removed | constraint | Recorded; the build fails when the cap is crossed |
| 11 | No automated test exercises a GTK interface; the boot screenshot shows it renders, not that it works | structural | Recorded |
| 12 | The boot test runs inside QEMU on the runner and may run fully emulated without `/dev/kvm`, where it is far slower and could hit its timeout | medium | Measured: run 8 printed `accelerator: tcg (no /dev/kvm ...)`, and the budget is 20 minutes. The result is recorded, not gating |
| 13 | The graphical installer used to fall back to the text frontend (`Framebuffer not available`), and the text frontend cannot draw Arabic at all | high | **Fixed and proven with a screenshot** (run 15): the install entries now carry `console=tty0` alone, because d-i with a preseed in the initramfs runs a single installer on the preferred console and the serial console was winning, which selects the text front end. The preseed loads `bochs`, waits for `/dev/fb0` and writes `NEXORA-FRAMEBUFFER-OK`, and the installer is graphical and in Arabic in the test screenshot |
| 14 | The desktop wallpaper never applied on the installed system | medium | **Fixed in 0.5.1 and proven with pixels** (run 49544098419): the xfconf config file was called `xfdesktop.xml`, and xfconf only reads a file named after the channel itself (`xfce4-desktop.xml`); the wallpaper script only set properties that already existed, and a fresh profile has none. The file now has its correct name in `/etc/skel` and `/etc/xdg`, the script creates the backdrop properties for every output and workspace, and its log plus the live property list are printed in the evidence artifact |

## Build log

| run | result |
| --- | --- |
| 1 (2026-12-14) | Failed: `fonts-kacst` is not in Debian 13, `live-installer-launcher` does not exist in Debian |
| 2 (2026-12-14) | ISO built at 2,216,116,224 bytes and passed every content check, but the release upload was rejected (2 GiB cap) |
| 3 (2026-12-14) | Full success: 2,103,607,296 bytes, sha256 `738b7405…` |
| 4 (0.2.0) | Failed at the boot-menu guard: the hook had still never been executed (wrong path). The guard prevented a second Debian-branded ISO from shipping |
| 5 (0.2.0) | Succeeded: 2,105,671,680 bytes, sha256 `8d792e59…`, and the menu now reads "NEXORA OS (live)" in isolinux and "NEXORA OS live" in GRUB. The installer entries still said "Start installer", so that was fixed |
| 6 (0.2.0) | **Succeeded**: 2,105,671,680 bytes, sha256 `d3ef750d60fd879bd8042f6993f4c81e03619352683bb7a66256eedad1576357`. I checked the published ISO myself: "NEXORA OS (live)" in isolinux, "NEXORA OS live" in GRUB, "Install NEXORA OS" in the installer menu |
| 7 (0.3.0) | Failed twice before the boot test could judge anything: `python3-minimal` in the build container has no `gzip` module (fixed by installing `python3`), then the hook treated the text installer's banner-less initrd as an error (fixed: the graphical initrd is mandatory, the text one is branded only if it has a banner) |
| 8 (0.3.0) | Build succeeded: 2,105,671,680 bytes, sha256 `8da0d9327a306b9900efefac2612ab8d575be0fd5de699b9cff2478210ce35dd`. The boot test failed after 40 minutes and the reason is in its artifact: the screenshot shows the **NEXORA OS boot menu** with "Press ENTER to boot or TAB to edit a menu entry". The ISO booted; the test never pressed a key, and live-build's isolinux menu has no timeout, so the guest sat at the menu until the clock ran out. The serial log was 0 bytes for the same reason. Nothing was wrong with the image. That run also showed the menu title read "NEXORA OS 0.2" on a 0.3.0 ISO |
| 9 (0.3.0) | Build succeeded and **the boot test passed**: `accelerator: tcg (no /dev/kvm …)`, the boot menu was reached, Enter was pressed, `reached: 'Linux version' after 15s`, `reached: 'Freeing unused kernel' after 5s`, and both screenshots were produced. Publishing failed for an unrelated reason: `failed to run git: fatal: not a git repository`, because the publish job has no checkout and `gh` needs a repository — fixed with `GH_REPO`. The installer screenshot also showed the truth about the preseed: the banner was NEXORA's, but the first screen was "Select a language" with English selected, because a preseed on the ISO root is read before the CD is mounted and therefore never read at all |
| 10 (0.3.0) | Cancelled by the next push (the workflow cancels superseded runs). It existed only to add `GH_REPO` |
| 11 (0.3.0) | Failed at the build's own guard: the hook put the preseed inside the initrd and pointed the entries at `preseed/file=/preseed.cfg`, but `build-iso.sh` still grepped for the old `/cdrom/...` path, so the build refused a correct image. Fixed, and a test now asserts the guard and the hook agree on the path |
| 12 (0.3.0) | **Published**: 2,103,607,296 bytes, sha256 `6a02d57e04207243dcaf2eb9d5700bb3e0344224cc606a3c6386a9d2611c3e61`. Build success, publish success, boot test **PASS** (`accelerator: tcg (no /dev/kvm …)`, `reached: 'Linux version' after 15s`, `reached: 'Freeing unused kernel' after 5s`). I downloaded the published ISO myself and checked: the sha256 matches SHA256SUMS, the graphical installer initrd carries the NEXORA banner (7082 bytes, both entries) and `preseed.cfg` (1214 bytes, byte-identical to the repo file), the install entries read `preseed/file=/preseed.cfg`, and the boot menu title reads "NEXORA OS 0.3.0". Two defects found in the same run: the graphical installer fell back to the text frontend (`Framebuffer not available; disabling graphical frontend` in its serial log), and its first screen was still "Select a language" in English, so the Arabic preseed is in the image but not proven to take effect |
| 13 (0.4.0) | Built and published. Boot test: `NEXORA-PRESEED-LOADED` appeared (the preseed really is read), then `Framebuffer not available` - text installer, and its language list holds only "C" and "English", which is why Arabic is impossible there |
| 14 (0.4.0) | Added `modprobe bochs` and a wait for `/dev/fb0`: the log says `NEXORA-FRAMEBUFFER-OK` and the installer was **still text**. First install-test run: the unattended install ran and the installed disk booted to the NEXORA login screen, but the job said FAIL because it was waiting for an English string |
| 15 (0.4.0) | `debian-installer/framebuffer boolean true` - still text. The real cause: d-i's `reopen-console` with a preseed runs one installer on the preferred console, and the serial console was winning |
| 16 (0.4.0) | **Succeeded**: the install entries carry `console=tty0` alone, so the installer is graphical and in Arabic (screenshot in the report). Install test: the install completed and the installed system booted to the graphical NEXORA login screen; the job recorded FAIL because it waited for a completion marker on the serial line |
| 17 (0.4.0) | The install completed after 960 s and the disk reached `login:` - but the automated login failed because the test waited for the word "assword" and the prompt is Arabic ("كلمة السر"). The same log showed another defect: the login banner read "NEXORA OS 0.1 (nawah)" on a 0.4.0 system |
| 18 (0.4.0) | **Fully succeeded** (run 49508125818, 9fb17ad): graphical Arabic installer, unattended install completed after 1020 s, `qemu-img check` reports no errors, the installed system booted to the NEXORA login screen, and the install job recorded PASS on all three verdicts. The serial session from the installed system: the login banner reads `NEXORA OS 0.4.0 (fajr)`, `nexora login: nexora`, the password prompt is Arabic ("كلمة السر"), then `nexora@nexora:~$`, `uname -r` gives `6.12.121+deb13-amd64`, `/etc/os-release` says `PRETTY_NAME="NEXORA OS 0.4.0 (fajr)"`, and the disk is `/dev/vda1 12G with 3.5G used` |
| 19 (0.5.0) | **All four jobs succeeded** (run 49534784581, 7156814): 2,105,671,680 bytes, sha256 `2f902340…`, and the install test recorded PASS on all three verdicts. But the desktop screenshot in the installed system showed the stock Xfce wallpaper, so defect 14 was still open: the config file was misnamed and the script never created properties |
| 20 (0.5.1) | **Fully succeeded** (run 49544098419, 075644d): 2,105,671,680 bytes, sha256 `6a727bcf248ec45a973fe2e52939b114395855d98d639cdde064ae62fce45480`; I downloaded the published ISO myself and its checksum matches `SHA256SUMS`. Boot test PASS, install test PASS (install completed, the disk booted, login succeeded, `qemu-img check`: no errors). The `nexora-set-wallpaper` log from the installed system shows it set `/backdrop/screen0/monitorVirtual-1/workspace0..3/last-image`, and the desktop screenshot shows the NEXORA wallpaper |

| 21 (0.6.0) | **Fully succeeded** (run 49558935890, de3ec2f): 2,107,736,064 bytes (2010.1 MiB, under the 2048 MiB cap), sha256 `3cf2d86d…`, and all four jobs passed. I downloaded the published ISO and its checksum matches `SHA256SUMS`. Install test PASS (install, disk boot, login, `qemu-img check`: no errors); the desktop screenshot shows the NEXORA wallpaper and the Data Lab, System Manager and Security Centre launchers, and the wallpaper log from the installed system lists the `/backdrop/screen0/monitorVirtual-1/workspace0..3` properties |

| 22 (0.7.0) | **Fully succeeded** (run 49575441579, 10eb081): all four jobs passed. The slim hook printed its measurements in the build log: 3355 MiB before pruning and 2798 after (557 MiB less: apt indexes 156, catalogs for unused languages 188, documentation and man pages 58, server-network-card firmware 154, leftovers 1). The ISO went from 2,107,736,064 to **1,984,790,528 bytes** (1892.8 MiB, 117.2 less), and the headroom under the cap went from 37.6 to 155.2 MiB. sha256 `9b78195b…`; I downloaded the ISO and its checksum matches `SHA256SUMS`. Boot test PASS, install test PASS (install, boot, login, `qemu-img check`: no errors), the live login screen is fully Arabic after the pruning, and the installed desktop screenshot shows the wallpaper and the launchers |

## The boot test

Decision for 0.3.0: **the boot test does not gate the release.** Publishing depends on the
build and on `verify-iso.sh` (which reads the contents of the squashfs during the build).
The boot test is a separate `continue-on-error` job that produces visual evidence and whose
result is recorded here. The reason: the runner usually has no `/dev/kvm`, so the guest is
emulated, and a failure there says something about the runner rather than the image. Run 8
proved exactly that: the image booted to the NEXORA menu, and the test was the part that
never pressed a key.

## Not yet tested

**Booting on real hardware.** The CI boot test boots the ISO inside QEMU on the runner,
not on physical hardware. The first boot on the user's own machine is still the user's
test; what run 7 establishes is that the image reaches a desktop and a live installer in
a virtual machine. The system manager's privileged actions have also not run in a real
polkit session. The desktop wallpaper is verified from the install test's screenshot inside QEMU only, not on physical hardware.
