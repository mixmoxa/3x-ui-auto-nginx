<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="3x-ui-auto-nginx"></a>
<a id="-من-أين-تبدأ"></a>

<p dir="ltr" align="center">
<a href="README.md"><img src="docs-site/assets/readme/horizon/tab-ru.png" width="95" alt="Русский"></a><a href="README_EN.md"><img src="docs-site/assets/readme/horizon/lang-en.png" width="85" alt="English"></a><a href="README_ZH_CN.md"><img src="docs-site/assets/readme/horizon/lang-zh.png" width="90" alt="简体中文"></a><a href="README_ES.md"><img src="docs-site/assets/readme/horizon/lang-es.png" width="80" alt="Español"></a><a href="README_TR.md"><img src="docs-site/assets/readme/horizon/lang-tr.png" width="69" alt="Türkçe"></a><a href="#3x-ui-auto-nginx"><img src="docs-site/assets/readme/horizon/tab-ar.png" width="62" alt="العربية"></a><a href="README_FA.md"><img src="docs-site/assets/readme/horizon/lang-fa.png" width="61" alt="فارسی"></a>
</p>

<h1 dir="ltr" align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/start/"><picture><source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-cover-mobile.png" /><img src="docs-site/assets/readme/horizon/en-cover.png" width="100%" alt="3X-UI AUTO NGINX. Your own proxy on your VPS. Installation guide"></picture></a><br>
<a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases"><img src="https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=Downloads&amp;style=flat&amp;labelColor=102f2c&amp;color=00745e" width="134" alt="Downloads"></a> <a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest"><img src="https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx?label=Release&amp;style=flat&amp;labelColor=102f2c&amp;color=195a53" width="128" alt="Release"></a>
</h1>

<p dir="ltr" align="center">
<a href="#installation"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-start-phone.png" /><img src="docs-site/assets/readme/horizon/en-start.png" width="50%" alt="Install on a fresh VPS"></picture></a><a href="#installation-vs-update"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-maintain-phone.png" /><img src="docs-site/assets/readme/horizon/en-maintain.png" width="50%" alt="Maintain an existing VPS"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-guides-phone.png" /><img src="docs-site/assets/readme/horizon/en-guides.png" width="33.3333%" alt="Documentation"></picture></a><a href="https://t.me/promsdev"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/telegram-phone.png" /><img src="docs-site/assets/readme/horizon/telegram.png" width="33.3333%" alt="Telegram"></picture></a><a href="#support-development"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-help-phone.png" /><img src="docs-site/assets/readme/horizon/en-help.png" width="33.3333%" alt="Support the project"></picture></a>
</p>

<a id="-why-this-project"></a>
<a id="نشر-3x-ui--xray-core-تلقائيًا-على-خادم-vps-الخاص-بك"></a>
<a id="تثبيت-3x-ui-وxray-تلقائيًا-على-vps-الخاص-بك-باستخدام-nginx"></a>
<a id="-لماذا-هذا-المشروع"></a>
<a id="why-this-project"></a>

<div dir="rtl">

<a id="اشتراك-واحد-وثلاث-طرق-للاتصال"></a>

## خادم بروكسي خاص بك على VPS مع لوحة 3X-UI

يتولى مدير **AUTO NGINX** المجاني تثبيت 3X-UI وXray وNginx وإعدادها وتفعيل HTTPS. يمنحك رابط اشتراك واحد ثلاث طرق جاهزة للاتصال: **VLESS REALITY** و**XHTTP** و**Hysteria2**.

**هل تحتاج إلى خيارات إضافية؟** يمكنك أثناء التثبيت إضافة **AmneziaWG 3.1** و**XTLS Vision** و**VLESS WebSocket** و**Trojan gRPC**، واختيار ملف **XHTTP لشبكات CDN** المعدّ مسبقًا لاستخدام طلبات GET وطبقة تشفير إضافية بتقنية VLESS ML-KEM-768.

[تعرّف على البروتوكولات وخيارات الاتصال ↖](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<p dir="ltr" align="center">
<a href="#cover-sites"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-wall-phone.png" /><img src="docs-site/assets/readme/horizon/en-wall.png" width="50%" alt="Cover sites. 2,592 design and content options"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-tower-phone.png" /><img src="docs-site/assets/readme/horizon/en-tower.png" width="50%" alt="VPS security. HTTPS, UFW and rate limits"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-bridge-phone.png" /><img src="docs-site/assets/readme/horizon/en-bridge.png" width="50%" alt="Cascade. Link two servers and choose a route"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-globe-phone.png" /><img src="docs-site/assets/readme/horizon/en-globe.png" width="50%" alt="Personal DNS with AdGuard Home"></picture></a>
</p>

<a id="ما-الذي-تحصل-عليه"></a>

<details>
<summary><strong>ما الذي يمكنك فعله أيضًا باستخدام AUTO NGINX؟</strong></summary>

أضف مستخدمين في لوحة 3X-UI وحدد لكل منهم حصة من البيانات وتاريخ انتهاء الصلاحية. تظهر الاتصالات الجديدة في التطبيق بعد تحديث الاشتراك.

من قائمة AUTO NGINX يمكنك تغيير النطاقات دون إعادة التثبيت، [وإنشاء نسخ احتياطية](#backup--restore) وفتح [Telegram Web Proxy Manager](#telegram-web-proxy-manager).

</details>

<p dir="ltr" align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs-site/assets/readme/vpm-en-light.png" />
    <img src="docs-site/assets/readme/vpm-en-dark.png" width="100%" alt="Try VPS PREMIUM MANAGER in your browser">
  </picture>
</a>
</p>

<a id="installation"></a>
<a id="-بدء-التثبيت"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## <img src="docs-site/assets/readme/horizon/chapter-install.png" width="32" alt=""> التثبيت على خادم جديد

تحتاج إلى **نطاق واحد** و**خادم VPS نظيف** يعمل بنظام Ubuntu 24.04 أو Ubuntu 26.04 أو Debian 13 بمعمارية amd64 (x86_64). ابدأ بدليل [اختيار الخادم وضبط النطاق](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/vps-domain/). الأدلة وأسماء القوائم الواردة هنا باللغة الإنجليزية.

1. وجّه نطاقين فرعيين إلى عنوان IP للخادم. يمكنك مثلًا استخدام `panel.example.com` للوحة والاشتراكات و`edge.example.com` لاتصالات REALITY. يمكنك أيضًا استخدام نطاقين مستقلين.
2. إذا كان مزود الاستضافة يقيّد الاتصالات الواردة، فافتح المنفذين 80 و443 لبروتوكول TCP والمنفذ 443 لبروتوكول UDP. [جميع المتطلبات](#technical-details).
3. [اتصل بالخادم عبر SSH](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-ssh) بحساب `root`. إذا دخلت بحساب يملك صلاحيات sudo، فنفّذ `sudo -i` على الخادم.

**نفّذ الأمر التالي في طرفية الخادم.** سيطلب منك المدير اختيار اللغة أولًا.

<div dir="ltr" align="left">

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</div>

> [!CAUTION]
> **إذا كان AUTO NGINX يعمل بالفعل، فانتقل إلى [صيانة الخادم](#installation-vs-update).** عند تأكيد إعادة التثبيت ستُحذف إعدادات المشروع وقاعدة بيانات 3X-UI.

على خادم جديد، اختر <strong dir="ltr">1. English</strong> ثم <strong dir="ltr">1. Installation</strong>. للاتصال فورًا، أجب بـ `Y` عند سؤالك عن إنشاء عميل واشتراك. اترك الطرفية مفتوحة حتى يظهر التقرير النهائي.

<a id="installation-options"></a>
<a id="خيارات-التثبيت"></a>
<a id="1--نطاق-لوحة-3x-ui"></a>
<a id="2-️-نطاق-vless-reality"></a>
<a id="3--تعزيز-أمان-خادم-vps"></a>
<a id="5--المواقع-الروسية-عبر-cloudflare-warp"></a>
<a id="7--إنشاء-العميل-والاشتراك-تلقائيا"></a>
<a id="7--إنشاء-العميل-والاشتراك-تلقائيًا"></a>
<a id="8--إنشاء-العميل-والاشتراك-تلقائيًا"></a>
<a id="8--automatic-client-and-subscription"></a>

<details>
<summary><strong>كيف تجيب عن أسئلة التثبيت السبعة؟</strong></summary>

عند التثبيت لأول مرة على خادم واحد، يمكنك البدء بهذه الخيارات.

| السؤال | الخيار المقترح |
| --- | --- |
| 1. نطاق اللوحة | النطاق الفرعي الأول، مثل `panel.example.com` |
| 2. نطاق REALITY | النطاق الفرعي الثاني، مثل `edge.example.com` |
| 3. تعزيز حماية الخادم؟ | اختر `Y` لتفعيل Fail2ban وتشفير DNS وتحديثات الأمان التلقائية. إذا لزم الأمر، يُعاد تشغيل الخادم في الساعة 04:38 بتوقيته المحلي حتى مع وجود اتصالات نشطة. |
| 4. إضافة اتصالات؟ | اختر `N` للإبقاء على ملفات الاتصال الثلاثة الأساسية. [الخيارات الإضافية](#connection-profiles). |
| 5. استخدام Cloudflare WARP؟ | اترك الخيار الافتراضي `N` إلا إذا احتجت إلى توجيه الطلبات لبعض المواقع الروسية عبر Cloudflare. **اختر `N` على خادم الدخول في سلسلة من خادمين.** |
| 6. تثبيت AdGuard Home؟ | اختر `N` إذا كنت تحتاج إلى الوكيل فقط. لحجب الإعلانات، اختر `Y` واضبط [خدمة DNS الشخصية](#personal-dns). |
| 7. إنشاء عميل واشتراك؟ | اختر `Y` للحصول على الرابط فورًا، أو `N` إذا كنت ستستورد العملاء من نسخة احتياطية. |

عند تفعيل WARP يسجّل برنامج التثبيت جهازًا لدى Cloudflare ويقبل شروط الخدمة. قد تصبح بعض المواقع أبطأ أو يتعذر فتحها.

</details>

احفظ **عنوان اللوحة الكامل واسم المستخدم وكلمة المرور** ورابط الاشتراك إن أنشأت عميلًا. لا تشارك هذه البيانات. أعد تشغيل الخادم يدويًا إذا طلب برنامج التثبيت ذلك.

<a id="device-setup"></a>

### توصيل هاتف أو حاسوب

1. [اختر تطبيقًا يناسب جهازك](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/clients/) وأضف إليه رابط الاشتراك من تقرير التثبيت.
2. حدّث الاشتراك في التطبيق واختر أحد ملفات الاتصال ثم اتصل.
3. افتح موقعًا عبر الوكيل. تحقق في لوحة 3X-UI من أن عدّاد بيانات العميل يزداد.

<details>
<summary><strong>أين أجد اللوحة ورابط الاشتراك؟</strong></summary>

استخدم العنوان الكامل للوحة بما فيه المسار بعد اسم النطاق. إذا ظهر موقع عادي، فراجع العنوان في <strong dir="ltr">6. My server details</strong>. ستجد اسم المستخدم هناك أيضًا، لكن كلمة المرور لا تظهر.

إذا تخطيت إنشاء العميل، فافتح قائمة العملاء في 3X-UI وأضف عميلًا. اكتب اسمًا في حقل **Email** وحدد الاتصالات الواردة التي تريد ربطها به ثم احفظه.

حدد العميل في القائمة وافتح روابط الاشتراك لنسخ الرابط.

</details>

<details>
<summary><strong>لم يكتمل التثبيت أو تعذر الاتصال</strong></summary>

إذا ظهرت الحالة `PARTIAL`، فراجع سطر **Core stack** واقرأ التحذير. حدّد السبب قبل تكرار التثبيت. [التحقق من نتيجة التثبيت](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-check).

إذا كانت اللوحة تفتح، فتأكد من أن Xray يعمل. حدّث الاشتراك وجرّب ملف اتصال آخر. راجع النطاقات والمنافذ في [دليل التثبيت](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/).

</details>

<a id="download-manager"></a>
<a id="مدير-واحد-لإدارة-الخادم"></a>
<a id="-تحديث-المشروع-أو-الانتقال-إلى-إصدار-جديد"></a>
<a id="installation-vs-update"></a>

## <img src="docs-site/assets/readme/horizon/chapter-service.png" width="32" alt=""> صيانة خادم يعمل بالفعل

اتصل عبر SSH ونفّذ الأمر التالي بحساب `root` لفتح أحدث إصدار من القائمة. مجرد فتح المدير لا يغيّر إعدادات الخادم.

<div dir="ltr" align="left">

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</div>

اختر <strong dir="ltr">1. English</strong>. **تخطَّ خيار <span dir="ltr">1. Installation</span> على خادم يعمل بالفعل.** تأكيد إعادة التثبيت يحذف إعدادات المشروع وقاعدة بيانات 3X-UI.


<details>
<summary><strong>أين أجد ما أحتاج إليه في قائمة AUTO NGINX؟</strong></summary>

- الخيار <strong dir="ltr">2. Change Domains</strong> لتغيير نطاقَي اللوحة وREALITY.
- الخيار <strong dir="ltr">3. Backups</strong> [لحفظ الإعدادات أو نقل العملاء](#backup--restore).
- الخيار <strong dir="ltr">4. Telegram Web Proxy Manager</strong> لفتح [مدير وكيل تيليجرام](#telegram-web-proxy-manager).
- الخيار <strong dir="ltr">5. Cascade</strong> [لربط خادمين على التوالي](#cascade).
- الخيار <strong dir="ltr">6. My server details</strong> لعرض عناوين الخدمات وأسماء المستخدمين.
- الخيار <strong dir="ltr">7. VPS PREMIUM MANAGER</strong> [للتحضير للانتقال إلى VPM](#vps-premium-manager).

</details>

<a id="update-in-place"></a>
<a id="تحديث-المشروع"></a>
<a id="updating-the-project"></a>
<a id="التحديث-دون-إعادة-التثبيت"></a>

<details>
<summary><strong>تحديث لوحة 3X-UI أو نواة Xray</strong></summary>

[أنشئ نسخة احتياطية](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) أولًا واحفظها خارج الخادم. قد ينقطع الاتصال لفترة قصيرة.

- **لوحة 3X-UI.** نفّذ `x-ui` في طرفية الخادم بحساب `root` واختر تحديث اللوحة.
- **نواة Xray.** ادخل إلى لوحة 3X-UI على الويب واختر إصدار النواة المطلوب.

حدّث مكوّنًا واحدًا في كل مرة. بعد كل تغيير، سجّل الدخول إلى اللوحة وافتح موقعًا عبر اتصالك السابق.

[تحديث اللوحة والنواة](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#components) · [إذا انقطع تحديث المشروع](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

</details>

<a id="change-domains"></a>
<a id="-تغيير-النطاقات"></a>

<details>
<summary><strong>تغيير النطاق دون إعادة التثبيت</strong></summary>

وجّه النطاق الجديد إلى الخادم وتأكد من إتاحة منفذ TCP 80 لإصدار الشهادة. اختر في <strong dir="ltr">2. Change Domains</strong> نطاق اللوحة أو نطاق REALITY أو كليهما.

ينشئ المدير نسخة احتياطية ويضبط الشهادات مع الاحتفاظ بالعملاء والإحصاءات. تغيير نطاق اللوحة يغيّر روابط الاشتراك. راجع العناوين الجديدة في <strong dir="ltr">6. My server details</strong> وحدّثها على الأجهزة.

إذا ظهرت `ROLLBACK_UNVERIFIED`، فاحتفظ بالأرشيف وملفات الاسترداد. تحقّق من حالة الخادم قبل إعادة المحاولة.

[خطوات تغيير النطاق](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/) · [التعافي من خطأ](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/#domain-error)

</details>

<a id="backup--restore"></a>
<a id="backup-restore"></a>
<a id="-النسخ-الاحتياطي-والاستعادة"></a>
<a id="النسخ-الاحتياطية"></a>
<a id="-backup--restore"></a>

<p dir="ltr" align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-stone-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-stone.png" width="100%" alt="Backup and restore guide">
</picture></a>
</p>

اختر <strong dir="ltr">3. Backups → 1. Create backup</strong>. انتظر ظهور **Archive created and verified** ثم [انسخ الأرشيف إلى حاسوبك](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#download-backup). توجد النسخ على الخادم في `/var/backups/x-ui/`. احفظها في مكان آمن لأنها تحتوي على كلمات مرور ومفاتيح.

<a id="restore-on-new-vps"></a>
<a id="الاستعادة-على-خادم-vps-جديد"></a>
<a id="recovery-on-a-new-vps"></a>

<details>
<summary><strong>نقل AUTO NGINX بالكامل إلى خادم آخر</strong></summary>

1. جهّز خادمًا نظيفًا بنفس نظام التشغيل والإصدار والمعمارية. **لا يلزم تثبيت AUTO NGINX مسبقًا.**
2. ارفع أرشيف Backup v3 إلى الخادم الجديد، ثم [افتح المدير](#download-manager) واختر <strong dir="ltr">3. Backups → 3. Restore backup</strong>.
3. راجع النظام والمعمارية والمكوّنات قبل التأكيد. تحلّ بيانات النسخة محل بيانات المشروع على الخادم الهدف. إذا كان المدير ينتظر اكتمال تحديثات النظام، فلا تعد تشغيل الخادم.
4. وجّه النطاقات إلى عنوان IP الجديد واختبر الدخول إلى اللوحة والاتصال من جهازك.

إذا كان Telegram Web Proxy Manager مثبّتًا على الخادم الهدف، فلن تتاح الاستعادة الكاملة. احتفظ بنسخة منفصلة من إعدادات وكيل تيليجرام.

[الاستعادة الكاملة](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) · [الاستعادة على الخادم نفسه](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#same-host-restore)

</details>

<a id="update-from-2x"></a>
<a id="restore-clients"></a>
<a id="الانتقال-من-إصدار-2x"></a>
<a id="استعادة-العملاء-والاشتراكات"></a>

<details>
<summary><strong>نقل العملاء إلى تثبيت جديد من AUTO NGINX</strong></summary>

1. انسخ أرشيف Backup v3 إلى حاسوبك. احتفظ بنطاق اللوحة وأنواع الاشتراكات لتستمر الروابط السابقة في العمل.
2. أثناء [التثبيت الجديد](#installation) أجب بـ `N` عند سؤالك عن إنشاء العميل الأول. ارفع الأرشيف إلى الخادم.
3. اختر <strong dir="ltr">3. Backups → 4. Restore clients and subscriptions</strong>. راجع التقرير والاتصالات المتاحة لكل عميل واختبر الروابط السابقة.

سيُربط العملاء بجميع الاتصالات الواردة المحلية النشطة والمتوافقة في التثبيت الجديد. راجع صلاحيات كل عميل في اللوحة. أعد إعداد التوجيه والربط بين الخوادم.

[التحضير لإعادة التثبيت](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall) · [خطوات نقل العملاء](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients)

</details>

[نقل العملاء إلى VPM ←](#vps-premium-manager)

<a id="cascade"></a>
<a id="-الربط-المتسلسل-بين-خادمين"></a>
<a id="ما-الذي-تحتاج-إليه"></a>
<a id="1-إنشاء-مفتاح-على-خادم-الخروج"></a>
<a id="2-توصيل-خادم-الدخول"></a>
<a id="3-التحقق-من-الحالة"></a>
<a id="4-إيقاف-الربط-المتسلسل"></a>
<a id="معلومات-مهمة"></a>

## <img src="docs-site/assets/readme/horizon/chapter-routes.png" width="32" alt=""> ربط خادمين على التوالي

<p dir="ltr" align="center">
<picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-paths-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-paths.png" width="100%" alt="Traffic to Russian sites goes directly from the entry VPS. Other eligible traffic goes through the exit VPS.">
</picture>
</p>

يتصل جهازك بخادم الدخول. افتراضيًا، يتصل هذا الخادم بالمواقع الروسية مباشرة ويمرّر بقية حركة البيانات المشمولة بقواعد السلسلة عبر خادم الخروج.

عطّل WARP على **خادم الدخول**. يمكنك تركه مفعّلًا على خادم الخروج.

<details>
<summary><strong>ربط الخادمين والتحقق من المسار</strong></summary>


تأكد من قدرتك على الدخول إلى لوحتَي 3X-UI وخذ نسخة احتياطية لكل خادم. على كلا الخادمين، [افتح المدير](#installation-vs-update) واختر <strong dir="ltr">5. Cascade</strong>.

1. على خادم الخروج، اختر <strong dir="ltr">1. Create key (exit server)</strong>. انسخ رابط `vless://` واحتفظ به سرًا لأنه يتيح الاتصال.
2. على خادم الدخول، اختر <strong dir="ltr">2. Connect exit server (entry server)</strong> وألصق الرابط. قد ينقطع الاتصال مؤقتًا.
3. افتح <strong dir="ltr">3. Status</strong> على الخادمين. اتصل بخادم الدخول وتحقق من عنوان IP العام في موقع يُفترض أن يمر عبر خادم الخروج.

**قبل فصل الخادمين**، [أزل السلسلة من إعدادات موازن الحمل](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) إن كنت تستخدمه. اختر <strong dir="ltr">4. Disable</strong> على خادم الدخول. عطّل الربط على خادم الخروج فقط إذا لم تعد خوادم أخرى تستخدمه.

لا تمر بيانات AmneziaWG عبر السلسلة. يمكن للقواعد المخصصة تغيير المسار. يتطلب التحويل التلقائي عند التعطل خادم خروج احتياطيًا وموازن حمل.

[إعداد السلسلة](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) · [التوجيه](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) · [اختيار خادم خروج آخر](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/)

</details>

<a id="services"></a>

## <img src="docs-site/assets/readme/horizon/chapter-network.png" width="32" alt=""> الاتصالات والخدمات

<a id="-connection-profiles"></a>
<a id="4--الاتصالات-الإضافية"></a>
<a id="41-websocket-وtrojan-grpc"></a>
<a id="44--vless--xhttp-لشبكات-cdn"></a>
<a id="-ملفات-الاتصال"></a>
<a id="الاشتراكات"></a>
<a id="connection-profiles"></a>
<a id="4--vless-xtls-vision"></a>
<a id="42--vless-xtls-vision"></a>
<a id="42-vless-xtls-vision"></a>
<a id="5--amnezia-wg"></a>
<a id="43--amnezia-wg"></a>
<a id="43-amnezia-wg"></a>
<a id="xhttp-cdn"></a>
<a id="warp-ru"></a>
<a id="7--automatic-client-and-subscription"></a>
<a id="subscriptions"></a>

<details>
<summary><strong>اختيار ملفات اتصال إضافية</strong></summary>

يضم الاشتراك الأساسي **VLESS REALITY وVLESS XHTTP وHysteria2**. تكفي هذه الخيارات للبدء. حدّث الاشتراك في التطبيق بعد تغيير الملفات المتاحة في اللوحة.

| الخيار الإضافي | المتطلبات |
| --- | --- |
| VLESS WebSocket وTrojan gRPC | يُفعّلان معًا أثناء التثبيت |
| VLESS XTLS Vision | نطاق ثالث موجّه إلى الخادم |
| AmneziaWG 3.1 | عميل منفصل في اللوحة وفتح منفذ UDP 8443 |
| XHTTP عبر CDN | اضبط الخدمة لدى مزود CDN. يكون الملف معطّلًا عند إنشائه، ففعّله واربطه بالعميل. |

**عطّل الاتصالات الافتراضية غير المستخدمة في اللوحة.** احتفظ بها وبسجلات Host المرتبطة بها. يحتاج إليها المدير عند تغيير النطاقات.

[ملفات الاتصال وWARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/) · [ما يمكنك تغييره في اللوحة](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes)

</details>

<a id="cover-sites"></a>
<a id="-مواقع-التمويه-وhttp3"></a>
<a id="1--3x-ui-panel-domain"></a>
<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

<details>
<summary><strong>مواقع التمويه على نطاقَي اللوحة وREALITY</strong></summary>

عند فتح كل نطاق يظهر موقع مختلف متعدد الصفحات يضم صورًا وروابط تنقّل. يختار برنامج التثبيت من بين 2,592 توليفة من النصوص والتصاميم.

يعرض نطاق REALITY الموقع نفسه عبر HTTPS وHTTP/3. للدخول إلى اللوحة استخدم العنوان الكامل الوارد في <strong dir="ltr">6. My server details</strong>.

يقيّد Nginx معدل الطلبات على الصفحات العامة فقط. لا يشمل ذلك اتصالات الوكيل أو اللوحة أو الاشتراكات.

</details>

<a id="nodes"></a>
<a id="-إدارة-عدة-خوادم-vps-عبر-عُقد-3x-ui"></a>

<details>
<summary><strong>إدارة عدة خوادم من لوحة واحدة</strong></summary>

[أضف الخوادم الأخرى كعُقد في 3X-UI](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/) لإدارة العملاء من لوحة واحدة وجمع اتصالات عدة خوادم في اشتراك واحد. لا يلزم ربطها على التوالي.

اختبر الاتصالات الجديدة في التطبيق قبل تعطيل القديمة.

</details>

<a id="personal-dns"></a>
<a id="6-️-adguard-home--dns-over-https-وdns-over-tls"></a>
<a id="dns-شخصي"></a>
<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>
<a id="61-dns-over-tls-dot"></a>

<details>
<summary><strong>خدمة DNS شخصية مع AdGuard Home</strong></summary>

فعّل AdGuard Home أثناء التثبيت لحجب الإعلانات. احفظ كلمة مرور الإدارة وعنوان DNS-over-HTTPS (DoH) الخاص بك. أدخل العنوان في إعدادات الجهاز أو التطبيق ولا تنشره.

لاستخدام DNS الخاص على Android يمكنك تفعيل DNS-over-TLS (DoT). سيُفتح منفذ TCP 853. **يمكن لأي شخص يعرف عنوان الخادم إرسال استعلامات.** اترك DoT معطّلًا إذا كنت تستخدم DoH فقط.

[إعداد AdGuard Home](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [استخدام DoH في Happ](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) · [خدمة DNS الخاصة في Android](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

</details>

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>
<a id="️-telegram-web-proxy-manager"></a>

<details>
<summary><strong>إعداد وكيل تيليجرام</strong></summary>

على Ubuntu 24.04 أو 26.04، ثبّت AUTO NGINX أولًا. اختر <strong dir="ltr">4. Telegram Web Proxy Manager</strong> من القائمة الرئيسية وأكّد تثبيت أحدث إصدار مستقر من [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager).

انسخ إعدادات وكيل تيليجرام احتياطيًا بشكل منفصل. لا يشملها أرشيف AUTO NGINX.

[التثبيت العادي](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install) · [خادم في روسيا مع مخرج في بلد آخر](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

</details>

<a id="windows-flag-emojis"></a>
<a id="️-أعلام-الدول-في-windows-11"></a>

<details>
<summary><strong>عرض أعلام الدول في Windows 11</strong></summary>

إذا عرض Chrome أو Edge أو Brave رموزًا مثل `FI` أو `DE` بدلًا من الأعلام، فاستخدم [Flag Emojis Windows Installer](https://github.com/xPROMSx/flag-emojis-windows-installer). يمكنك استعادة الخط الأصلي لاحقًا.

</details>

<a id="-security"></a>
<a id="-الأمان"></a>
<a id="security"></a>
<a id="3--enhanced-vps-security"></a>

## <img src="docs-site/assets/readme/horizon/chapter-security.png" width="32" alt=""> الأمان والوصول عبر SSH

يضبط AUTO NGINX اتصال HTTPS والتجديد التلقائي للشهادات. تختار أنت طريقة الدخول عبر SSH.

1. [اضبط الدخول باستخدام مفتاح SSH](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/).
2. اترك الجلسة الحالية مفتوحة واختبر الدخول بالمفتاح في نافذة طرفية جديدة.
3. بعد نجاح الاختبار، [عطّل الدخول بكلمة المرور](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/) إن لم تعد تحتاج إليه.

<a id="technical-details"></a>
<a id="️-التفاصيل-التقنية-والتوافقية"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<details>
<summary><strong>متطلبات الخادم والمنافذ والحماية</strong></summary>

- **النظام.** Ubuntu 24.04 أو Ubuntu 26.04 أو Debian 13 بمعمارية amd64 (x86_64).
- **المنافذ.** يلزم فتح TCP 80 و443 وUDP 443. إذا قيّد المزود الوصول، فافتح أيضًا UDP 8443 عند استخدام AmneziaWG أو TCP 853 عند استخدام DoT.
- **جدار الحماية.** يتحقق برنامج التثبيت من وصول SSH قبل تفعيل UFW. إذا تعذر ضمان استمرار الوصول، يظهر تحذير ويبقى UFW معطّلًا.
- **حماية إضافية.** يمكنك تفعيل Fail2ban وDNS المشفر للخادم وتحديثات الأمان التلقائية. قد تقطع إعادة التشغيل الاتصالات النشطة.

[المزيد عن حماية الخادم](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

</details>

<details>
<summary><strong>أدلة AUTO NGINX باللغة الإنجليزية</strong></summary>

- [التثبيت الأول وضبط النطاقات](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)
- [صيانة الخادم](#installation-vs-update)
- [توصيل هاتف أو حاسوب](#device-setup)
- [النسخ الاحتياطي ونقل العملاء](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/)
- [تثبيت وكيل تيليجرام](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/)
- [الانتقال إلى VPM ونقل العملاء](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)
- [جميع أدلة AUTO NGINX و3X-UI](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

</details>

<a id="-vps-premium-manager"></a>
<a id="vps-premium-manager"></a>

## <img src="docs-site/assets/readme/horizon/chapter-premium.png" width="32" alt=""> الانتقال من AUTO NGINX إلى VPM

يجمع **VPS PREMIUM MANAGER** إدارة خدمات الوكيل وDNS في قائمة واحدة. يمكنك تحديث 3X-UI وXray كلًّا على حدة وإنشاء روابط فردية لوكيل تيليجرام ونسخ جميع التطبيقات في أرشيف واحد. يتطلب VPM اشتراكًا مدفوعًا.

[مقارنة مع AUTO](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#compare) · [تجربة في المتصفح](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo)

<a id="transfer-to-vpm"></a>

### الاحتفاظ بروابط الاشتراك

استورد العملاء من نسخة AUTO NGINX أثناء تثبيت 3X-UI في VPM. تبقى حصص البيانات وتواريخ انتهاء الصلاحية كما هي. إذا وجّهت نطاق اللوحة السابق إلى خادم VPM، يكفي أن يحدّث المستخدمون الاشتراك في التطبيق.

[**دليل نقل العملاء إلى VPM ←**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#auto)

<details>
<summary><strong>ما الذي تحتاج إليه قبل الانتقال؟</strong></summary>

تحتاج إلى أرشيف Backup v3 من AUTO NGINX 3.1.0 أو أحدث. في القائمة الحالية اختر <strong dir="ltr">7. VPS PREMIUM MANAGER → 1. Prepare to transfer clients from AUTO NGINX</strong> واحفظ الأرشيف على حاسوبك.

جهّز خادمًا نظيفًا يعمل بنظام Ubuntu 24.04 أو 26.04 بمعمارية amd64، وعنوان IPv4 عامًا، وإمكانية تعديل DNS للنطاق والدخول عبر SSH بحساب `root`.

**سجّل قيود كل عميل قبل النقل.** يحصل العملاء في البداية على مجموعة الاتصالات نفسها. راجع الصلاحيات وأعد تطبيق القيود وإعداد السلسلة وقواعد التوجيه المخصصة.

لا يمكن استيراد العملاء بعد تثبيت اللوحة. باستخدام خادم ثانٍ يمكنك [فحص الأرشيف قبل تغيير DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#check). تؤدي إعادة تثبيت Ubuntu على الخادم الحالي إلى مسح بياناته. احفظ النسخة والملفات اللازمة على حاسوبك أولًا.

</details>

<a id="️-دعم-التطوير"></a>
<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>

<p dir="ltr" align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/support/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-sail-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-sail.png" width="100%" alt="Support the project. Ways to donate">
</picture></a>
</p>

يساهم دعمك في تغطية تكلفة الخوادم التي نختبر عليها الإصدارات الجديدة قبل نشرها.

- **داخل روسيا** استخدم [CloudTips](https://pay.cloudtips.ru/p/9f240c8b) عبر SBP أو بطاقة Mir أو تطبيق البنك.
- **في الدول الأخرى** يمكنك التبرع بالبطاقة عبر [Tribute](https://web.tribute.tg/d/S0p).
- **بالعملات الرقمية** يمكنك إرسال [USDT أو USDC أو GRAM أو Bitcoin](docs/SUPPORT_AR.md#cryptocurrency).

يمكنك أيضًا [منح المشروع نجمة على GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx) أو مشاركته أو [الإبلاغ عن خطأ](https://github.com/xPROMSx/3x-ui-auto-nginx/issues).

<a id="-credits--origins"></a>
<a id="-الشكر-وأصل-المشروع"></a>
<a id="credits--origins"></a>

<details>
<summary><strong>المساهمون والتراخيص</strong></summary>

يُطوَّر AUTO NGINX بشكل مستقل استنادًا إلى [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro)، وتعود جذوره إلى [mozaroc/x-ui-pro](https://github.com/mozaroc/x-ui-pro) والمشروع الأصلي [GFW4Fun/x-ui-pro](https://github.com/GFW4Fun/x-ui-pro).

اللوحة الأصلية من [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui). يحتفظ مؤلفو المكونات الخارجية بحقوقهم وتراخيصهم الحالية.

تُتاح مساهمات xPROMSx الأصلية وتعديلاته بموجب [GNU GPL-3.0-only](LICENSE). Copyright (C) 2026 xPROMSx contributors. ينطبق الترخيص فقط على الحقوق التي نملكها في هذه المواد، ولا يعيد ترخيص الشيفرة الموروثة أو يثبت أن المستودع بأكمله خاضع لـ GPL. راجع [إشعارات المكونات الخارجية ونطاق الترخيص](THIRD_PARTY_NOTICES.md).

**إذا أردت استخدام شيفرتنا في مشروعك.** لا يلزمك فعل أي شيء لتثبيت هذا المشروع واستخدامه، فهو مجاني كما كان. أما إذا نشرت نسختك الخاصة أو نقلت شيفرتنا إلى مشروع آخر، فأبقِ سطر الإشارة إلى المصدر `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` في ملف README، وكذلك في شاشة بدء المثبّت أو قائمته الرئيسية إذا كان لمشروعك مثبّت تفاعلي. واذكر بوضوح أن نسختك معدّلة، ولا تنسب عملنا إلى نفسك. الشروط الكاملة: [docs/NOTICE.md](docs/NOTICE.md).

إذا أردت توزيع مقالاتنا أو ترجمتها أو تكييفها، فراجع [شروط استخدام مواد المشروع](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

</details>

</div>

---

<div align="center">

[التثبيت](#installation) · [الصيانة](#installation-vs-update) · [الأدلة](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [الإصدارات](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [المشكلات](https://github.com/xPROMSx/3x-ui-auto-nginx/issues) · [العودة للأعلى](#3x-ui-auto-nginx)

</div>
