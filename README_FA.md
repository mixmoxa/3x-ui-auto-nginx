<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="3x-ui-auto-nginx"></a>
<a id="-از-کجا-شروع-کنیم"></a>

<p dir="ltr" align="center">
<a href="README.md"><img src="docs-site/assets/readme/horizon/tab-ru.png" width="95" alt="Русский"></a><a href="README_EN.md"><img src="docs-site/assets/readme/horizon/lang-en.png" width="85" alt="English"></a><a href="README_ZH_CN.md"><img src="docs-site/assets/readme/horizon/lang-zh.png" width="90" alt="简体中文"></a><a href="README_ES.md"><img src="docs-site/assets/readme/horizon/lang-es.png" width="80" alt="Español"></a><a href="README_TR.md"><img src="docs-site/assets/readme/horizon/lang-tr.png" width="69" alt="Türkçe"></a><a href="README_AR.md"><img src="docs-site/assets/readme/horizon/lang-ar.png" width="62" alt="العربية"></a><a href="#3x-ui-auto-nginx"><img src="docs-site/assets/readme/horizon/tab-fa.png" width="61" alt="فارسی"></a>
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
<a id="راهاندازی-خودکار-3x-ui--xray-core-روی-vps-شخصی"></a>
<a id="نصب-خودکار-3x-ui-و-xray-روی-vps-شخصی-با-nginx"></a>
<a id="-چرا-این-پروژه"></a>
<a id="why-this-project"></a>

<div dir="rtl">

<a id="یک-اشتراک-سه-روش-اتصال"></a>

## پروکسی اختصاصی روی VPS با پنل 3X-UI

مدیر رایگان **AUTO NGINX** پنل 3X-UI، هسته Xray و Nginx را نصب و تنظیم می‌کند و HTTPS را فعال می‌کند. با یک لینک اشتراک به سه پروفایل آماده دسترسی دارید: **VLESS REALITY**، **XHTTP** و **Hysteria2**.

**گزینه‌های بیشتری می‌خواهید؟** هنگام نصب می‌توانید **AmneziaWG 3.1**، **XTLS Vision**، **VLESS WebSocket** و **Trojan gRPC** را هم اضافه کنید. پروفایل **XHTTP برای CDN** نیز با درخواست‌های GET و یک لایه رمزگذاری اضافه با VLESS ML-KEM-768 از پیش تنظیم شده است.

[جزئیات پروتکل‌ها و گزینه‌های اتصال ↖](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<p dir="ltr" align="center">
<a href="#cover-sites"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-wall-phone.png" /><img src="docs-site/assets/readme/horizon/en-wall.png" width="50%" alt="Cover sites. 2,592 design and content options"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-tower-phone.png" /><img src="docs-site/assets/readme/horizon/en-tower.png" width="50%" alt="VPS security. HTTPS, UFW and rate limits"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-bridge-phone.png" /><img src="docs-site/assets/readme/horizon/en-bridge.png" width="50%" alt="Cascade. Link two servers and choose a route"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-globe-phone.png" /><img src="docs-site/assets/readme/horizon/en-globe.png" width="50%" alt="Personal DNS with AdGuard Home"></picture></a>
</p>

<a id="چه-امکاناتی-دریافت-میکنید"></a>

<details>
<summary><strong>با AUTO NGINX چه کارهای دیگری می‌توان انجام داد؟</strong></summary>

در پنل 3X-UI کاربر اضافه کنید و برای هر کاربر سقف مصرف و تاریخ انقضا تعیین کنید. کاربران با به‌روزرسانی اشتراک در برنامه، اتصال‌های جدید را می‌بینند.

از منوی AUTO NGINX می‌توانید بدون نصب مجدد دامنه‌ها را تغییر دهید، [نسخه پشتیبان بگیرید](#backup--restore) و [Telegram Web Proxy Manager](#telegram-web-proxy-manager) را باز کنید.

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
<a id="-شروع-سریع"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## <img src="docs-site/assets/readme/horizon/chapter-install.png" width="32" alt=""> نصب روی سرور تازه

به **یک دامنه** و **یک VPS با سیستم‌عامل تازه‌نصب‌شده** نیاز دارید. از Ubuntu 24.04، Ubuntu 26.04 یا Debian 13 با معماری amd64 (x86_64) استفاده کنید. اگر اولین بار است، [راهنمای انتخاب سرور و تنظیم دامنه](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/vps-domain/) را بخوانید. راهنماها و نام گزینه‌های منو به انگلیسی هستند.

1. دو زیردامنه را به IP سرور متصل کنید. برای نمونه، `panel.example.com` برای پنل و اشتراک‌ها و `edge.example.com` برای REALITY. می‌توانید از دو دامنه جداگانه هم استفاده کنید.
2. اگر ارائه‌دهنده سرور ترافیک ورودی را محدود می‌کند، پورت‌های 80 و 443 برای TCP و پورت 443 برای UDP را باز کنید. [همه پیش‌نیازها](#technical-details).
3. با حساب `root` [از طریق SSH به سرور وصل شوید](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-ssh). اگر حساب شما دسترسی sudo دارد، روی سرور `sudo -i` را اجرا کنید.

**دستور زیر را در ترمینال سرور اجرا کنید.** ابتدا منوی انتخاب زبان باز می‌شود.

<div dir="ltr" align="left">

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</div>

> [!CAUTION]
> **اگر AUTO NGINX از قبل روی سرور فعال است، به بخش [نگهداری سرور](#installation-vs-update) بروید.** با تأیید نصب مجدد، تنظیمات پروژه و پایگاه داده 3X-UI حذف می‌شوند.

روی سرور تازه، ابتدا <strong dir="ltr">1. English</strong> و سپس <strong dir="ltr">1. Installation</strong> را انتخاب کنید. برای اتصال فوری، در پاسخ به پرسش ساخت کاربر و اشتراک، `Y` را بزنید. تا نمایش گزارش نهایی ترمینال را باز نگه دارید.

<a id="installation-options"></a>
<a id="گزینههای-نصب"></a>
<a id="1--دامنهٔ-پنل-3x-ui"></a>
<a id="2-️-دامنهٔ-vless-reality"></a>
<a id="3--امنیت-پیشرفتهٔ-vps"></a>
<a id="5--سایتهای-روسی-از-طریق-cloudflare-warp"></a>
<a id="7--ساخت-خودکار-کلاینت-و-اشتراک"></a>
<a id="8--ساخت-خودکار-کلاینت-و-اشتراک"></a>
<a id="8--automatic-client-and-subscription"></a>

<details>
<summary><strong>پاسخ به هفت پرسش نصب</strong></summary>

برای اولین نصب روی یک سرور، این گزینه‌ها مناسب‌اند.

| پرسش | پیشنهاد |
| --- | --- |
| ۱. دامنه پنل | زیردامنه اول، مثلاً `panel.example.com` |
| ۲. دامنه REALITY | زیردامنه دوم، مثلاً `edge.example.com` |
| ۳. امنیت سرور بیشتر شود؟ | با `Y` قابلیت‌های Fail2ban، رمزگذاری DNS و به‌روزرسانی خودکار امنیتی فعال می‌شوند. در صورت نیاز، سرور حتی با وجود اتصال‌های فعال ساعت 04:38 به وقت محلی سرور راه‌اندازی مجدد می‌شود. |
| ۴. اتصال‌های دیگری اضافه شوند؟ | با `N` سه پروفایل اصلی باقی می‌مانند. [پروفایل‌های اختیاری](#connection-profiles). |
| ۵. از Cloudflare WARP استفاده شود؟ | گزینه پیش‌فرض `N` را نگه دارید مگر اینکه بخواهید درخواست‌های برخی سایت‌های روسی از Cloudflare عبور کنند. **روی سرور ورودی زنجیره، `N` را انتخاب کنید.** |
| ۶. AdGuard Home نصب شود؟ | اگر فقط پروکسی می‌خواهید `N` را بزنید. برای فیلتر تبلیغات، `Y` را انتخاب و [DNS شخصی](#personal-dns) را تنظیم کنید. |
| ۷. کاربر و اشتراک ساخته شود؟ | برای دریافت فوری لینک، `Y` و برای انتقال کاربران از نسخه پشتیبان، `N` را بزنید. |

با فعال‌کردن WARP، برنامه نصب یک دستگاه در Cloudflare ثبت می‌کند و شرایط سرویس را می‌پذیرد. ممکن است بعضی سایت‌ها کند شوند یا باز نشوند.

</details>

**نشانی کامل پنل، نام کاربری و رمز عبور** و در صورت ساخت کاربر، لینک اشتراک را ذخیره کنید. این اطلاعات را منتشر نکنید. اگر برنامه نصب درخواست کرد، سرور را به‌صورت دستی راه‌اندازی مجدد کنید.

<a id="device-setup"></a>

### اتصال گوشی یا رایانه

1. [برنامه مناسب دستگاهتان را انتخاب کنید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/clients/) و لینک اشتراک را از گزارش نصب به آن اضافه کنید.
2. اشتراک را به‌روز کنید، یک پروفایل را انتخاب کنید و وصل شوید.
3. سایتی را از طریق پروکسی باز کنید. در پنل 3X-UI بررسی کنید که شمارنده ترافیک کاربر افزایش یابد.

<details>
<summary><strong>نشانی پنل و لینک اشتراک کجاست؟</strong></summary>

نشانی کامل پنل را با مسیر بعد از دامنه وارد کنید. اگر یک سایت معمولی باز شد، نشانی را در <strong dir="ltr">6. My server details</strong> بررسی کنید. این بخش نام کاربری را هم نشان می‌دهد، اما رمز عبور را نمایش نمی‌دهد.

اگر هنگام نصب کاربر نساختید، در فهرست کاربران 3X-UI یک کاربر اضافه کنید. در قسمت **Email** یک نام بنویسید، ورودی‌های مجاز کاربر را انتخاب و ذخیره کنید.

کاربر را در فهرست انتخاب کنید و از بخش لینک‌های اشتراک، نشانی را کپی کنید.

</details>

<details>
<summary><strong>نصب کامل نشده یا اتصال برقرار نمی‌شود</strong></summary>

اگر وضعیت `PARTIAL` است، سطر **Core stack** و متن هشدار را بخوانید. تا مشخص‌شدن علت، نصب را تکرار نکنید. [بررسی نتیجه نصب](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-check).

اگر پنل باز می‌شود، مطمئن شوید Xray در حال اجراست. اشتراک را به‌روز کنید و پروفایل دیگری را امتحان کنید. دامنه‌ها و پورت‌ها را با [راهنمای نصب](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/) تطبیق دهید.

</details>

<a id="download-manager"></a>
<a id="یک-مدیر-برای-سرور"></a>
<a id="-بهروزرسانی-یا-مهاجرت-به-نسخهٔ-تازه"></a>
<a id="installation-vs-update"></a>

## <img src="docs-site/assets/readme/horizon/chapter-service.png" width="32" alt=""> نگهداری سرور فعال

از طریق SSH وصل شوید و دستور زیر را با حساب `root` اجرا کنید تا جدیدترین منو باز شود. بازکردن مدیر به‌تنهایی تنظیمات سرور را تغییر نمی‌دهد.

<div dir="ltr" align="left">

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</div>

گزینه <strong dir="ltr">1. English</strong> را انتخاب کنید. **روی سرور فعال از گزینه <span dir="ltr">1. Installation</span> بگذرید.** تأیید نصب مجدد، تنظیمات پروژه و پایگاه داده 3X-UI را حذف می‌کند.


<details>
<summary><strong>هر گزینه در منوی AUTO NGINX چه کاری انجام می‌دهد؟</strong></summary>

- گزینه <strong dir="ltr">2. Change Domains</strong> برای تغییر دامنه‌های پنل و REALITY.
- گزینه <strong dir="ltr">3. Backups</strong> برای [ذخیره تنظیمات یا انتقال کاربران](#backup--restore).
- گزینه <strong dir="ltr">4. Telegram Web Proxy Manager</strong> برای بازکردن [مدیر پروکسی تلگرام](#telegram-web-proxy-manager).
- گزینه <strong dir="ltr">5. Cascade</strong> برای [اتصال زنجیره‌ای دو سرور](#cascade).
- گزینه <strong dir="ltr">6. My server details</strong> برای مشاهده نشانی سرویس‌ها و نام‌های کاربری.
- گزینه <strong dir="ltr">7. VPS PREMIUM MANAGER</strong> برای [آماده‌سازی انتقال به VPM](#vps-premium-manager).

</details>

<a id="update-in-place"></a>
<a id="بهروزرسانی-پروژه"></a>
<a id="updating-the-project"></a>
<a id="بهروزرسانی-بدون-نصب-مجدد"></a>

<details>
<summary><strong>به‌روزرسانی پنل 3X-UI یا هسته Xray</strong></summary>

ابتدا [نسخه پشتیبان بگیرید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) و فایل را خارج از سرور ذخیره کنید. ممکن است اتصال برای مدت کوتاهی قطع شود.

- **پنل 3X-UI.** در ترمینال سرور با حساب `root` دستور `x-ui` را اجرا و گزینه به‌روزرسانی پنل را انتخاب کنید.
- **هسته Xray.** وارد پنل وب 3X-UI شوید و نسخه هسته را انتخاب کنید.

هر بار یک بخش را به‌روز کنید. پس از هر تغییر وارد پنل شوید و با اتصال قبلی یک سایت را باز کنید.

[به‌روزرسانی پنل و هسته](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#components) · [اگر به‌روزرسانی پروژه نیمه‌کاره ماند](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

</details>

<a id="change-domains"></a>
<a id="-تغییر-دامنهها"></a>

<details>
<summary><strong>تغییر دامنه بدون نصب مجدد</strong></summary>

دامنه جدید را به سرور متصل کنید و برای صدور گواهی از بازبودن پورت TCP 80 مطمئن شوید. در <strong dir="ltr">2. Change Domains</strong> دامنه پنل، دامنه REALITY یا هر دو را انتخاب کنید.

مدیر نسخه پشتیبان می‌گیرد و گواهی‌ها را تنظیم می‌کند. کاربران و آمار حفظ می‌شوند. تغییر دامنه پنل، نشانی اشتراک‌ها را تغییر می‌دهد. نشانی‌های جدید را در <strong dir="ltr">6. My server details</strong> بررسی و روی دستگاه‌ها به‌روز کنید.

اگر `ROLLBACK_UNVERIFIED` را دیدید، آرشیو و فایل‌های بازیابی را نگه دارید. پیش از تلاش دوباره، وضعیت سرور را بررسی کنید.

[مراحل تغییر دامنه](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/) · [بازیابی پس از خطا](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/#domain-error)

</details>

<a id="backup--restore"></a>
<a id="backup-restore"></a>
<a id="-پشتیبانگیری-و-بازیابی"></a>
<a id="نسخههای-پشتیبان"></a>
<a id="-backup--restore"></a>

<p dir="ltr" align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-stone-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-stone.png" width="100%" alt="Backup and restore guide">
</picture></a>
</p>

گزینه <strong dir="ltr">3. Backups → 1. Create backup</strong> را انتخاب کنید. پس از نمایش **Archive created and verified**، [آرشیو را روی رایانه کپی کنید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#download-backup). نسخه‌ها روی سرور در `/var/backups/x-ui/` قرار دارند. چون حاوی رمزها و کلیدها هستند، آن‌ها را در جای امن نگه دارید.

<a id="restore-on-new-vps"></a>
<a id="بازیابی-روی-vps-جدید"></a>
<a id="recovery-on-a-new-vps"></a>

<details>
<summary><strong>انتقال کامل AUTO NGINX به یک سرور دیگر</strong></summary>

1. سرور تازه‌ای با همان سیستم‌عامل، نسخه و معماری آماده کنید. **نیازی به نصب قبلی AUTO NGINX نیست.**
2. آرشیو Backup v3 را روی سرور جدید بارگذاری کنید، [مدیر را باز کنید](#download-manager) و <strong dir="ltr">3. Backups → 3. Restore backup</strong> را انتخاب کنید.
3. پیش از تأیید، سیستم‌عامل، معماری و فهرست اجزا را بررسی کنید. بازیابی، داده‌های پروژه روی سرور مقصد را جایگزین می‌کند. اگر مدیر منتظر پایان به‌روزرسانی سیستم است، سرور را راه‌اندازی مجدد نکنید.
4. دامنه‌ها را به IP جدید متصل کنید. ورود به پنل و اتصال از دستگاهتان را امتحان کنید.

اگر Telegram Web Proxy Manager روی سرور مقصد نصب باشد، بازیابی کامل امکان‌پذیر نیست. از تنظیمات پروکسی تلگرام جداگانه نسخه پشتیبان بگیرید.

[بازیابی کامل](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) · [بازیابی روی همان سرور](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#same-host-restore)

</details>

<a id="update-from-2x"></a>
<a id="restore-clients"></a>
<a id="مهاجرت-از-نسخهٔ-2x"></a>
<a id="بازیابی-کلاینتها-و-اشتراکها"></a>

<details>
<summary><strong>انتقال کاربران به نصب جدید AUTO NGINX</strong></summary>

1. آرشیو Backup v3 را روی رایانه ذخیره کنید. برای کارکردن لینک‌های قبلی، دامنه پنل و نوع اشتراک‌ها را حفظ کنید.
2. هنگام [نصب جدید](#installation) به پرسش ساخت اولین کاربر، `N` پاسخ دهید. آرشیو را روی سرور بارگذاری کنید.
3. گزینه <strong dir="ltr">3. Backups → 4. Restore clients and subscriptions</strong> را انتخاب کنید. گزارش، ورودی‌های در دسترس هر کاربر و عملکرد لینک‌های قبلی را بررسی کنید.

همه ورودی‌های محلی فعال و سازگار در نصب جدید به کاربران اختصاص می‌یابند. دسترسی هر کاربر را در پنل بازبینی کنید. مسیریابی و زنجیره سرورها را دوباره تنظیم کنید.

[آمادگی برای نصب مجدد](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall) · [مراحل انتقال کاربران](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients)

</details>

[انتقال کاربران به VPM ←](#vps-premium-manager)

<a id="cascade"></a>
<a id="-اتصال-زنجیرهای-دو-سرور"></a>
<a id="پیشنیازها"></a>
<a id="1-ساخت-کلید-روی-سرور-خروجی"></a>
<a id="2-اتصال-سرور-ورودی"></a>
<a id="3-بررسی-وضعیت"></a>
<a id="4-قطع-اتصال-زنجیرهای"></a>
<a id="محدودیتها"></a>

## <img src="docs-site/assets/readme/horizon/chapter-routes.png" width="32" alt=""> اتصال زنجیره‌ای دو سرور

<p dir="ltr" align="center">
<picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-paths-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-paths.png" width="100%" alt="Traffic to Russian sites goes directly from the entry VPS. Other eligible traffic goes through the exit VPS.">
</picture>
</p>

دستگاه شما به سرور ورودی وصل می‌شود. به‌طور پیش‌فرض، این سرور درخواست‌های سایت‌های روسی را مستقیم می‌فرستد و بقیه ترافیک مشمول قوانین زنجیره را از سرور خروجی عبور می‌دهد.

روی **سرور ورودی**، WARP را خاموش کنید. روی سرور خروجی می‌تواند روشن بماند.

<details>
<summary><strong>اتصال دو سرور و بررسی مسیر</strong></summary>


دسترسی به هر دو پنل 3X-UI را بررسی کنید و از هر سرور نسخه پشتیبان بگیرید. در هر دو سرور [مدیر را باز کنید](#installation-vs-update) و <strong dir="ltr">5. Cascade</strong> را انتخاب کنید.

1. در سرور خروجی <strong dir="ltr">1. Create key (exit server)</strong> را انتخاب کنید. لینک `vless://` را کپی کنید و محرمانه نگه دارید، چون امکان اتصال می‌دهد.
2. در سرور ورودی <strong dir="ltr">2. Connect exit server (entry server)</strong> را انتخاب و لینک را وارد کنید. اتصال ممکن است لحظه‌ای قطع شود.
3. روی هر دو سرور <strong dir="ltr">3. Status</strong> را باز کنید. به سرور ورودی وصل شوید و IP عمومی خود را در سایتی بررسی کنید که باید از سرور خروجی عبور کند.

**پیش از قطع اتصال**، اگر از متعادل‌کننده بار استفاده می‌کنید، [زنجیره را از تنظیمات آن حذف کنید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/). روی سرور ورودی <strong dir="ltr">4. Disable</strong> را انتخاب کنید. فقط زمانی زنجیره را روی سرور خروجی غیرفعال کنید که سرور دیگری از آن استفاده نکند.

ترافیک AmneziaWG از زنجیره عبور نمی‌کند. قوانین سفارشی می‌توانند مسیر را تغییر دهند. جابه‌جایی خودکار در زمان خرابی به خروجی پشتیبان و متعادل‌کننده بار نیاز دارد.

[تنظیم زنجیره](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) · [مسیریابی](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) · [انتخاب خروجی دیگر](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/)

</details>

<a id="services"></a>

## <img src="docs-site/assets/readme/horizon/chapter-network.png" width="32" alt=""> اتصال‌ها و سرویس‌ها

<a id="-connection-profiles"></a>
<a id="4--اتصالهای-اضافی"></a>
<a id="41-websocket-و-trojan-grpc"></a>
<a id="44--vless--xhttp-برای-cdn"></a>
<a id="-پروفایلهای-اتصال"></a>
<a id="اشتراکها"></a>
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
<summary><strong>انتخاب پروفایل‌های بیشتر</strong></summary>

اشتراک پایه شامل **VLESS REALITY، VLESS XHTTP و Hysteria2** است. برای شروع همین سه مورد کافی است. پس از تغییر پروفایل‌ها در پنل، اشتراک را در برنامه به‌روز کنید.

| پروفایل اختیاری | پیش‌نیاز |
| --- | --- |
| VLESS WebSocket و Trojan gRPC | هنگام نصب با هم فعال می‌شوند |
| VLESS XTLS Vision | دامنه سومی که به سرور متصل باشد |
| AmneziaWG 3.1 | کاربر جداگانه در پنل و پورت باز UDP 8443 |
| XHTTP برای CDN | سرویس را نزد ارائه‌دهنده CDN تنظیم کنید. پروفایل ابتدا غیرفعال است. آن را فعال و به کاربر متصل کنید. |

ورودی‌های پیش‌فرضی را که لازم ندارید **در پنل غیرفعال کنید**. ورودی‌ها و رکوردهای Host مربوط به آن‌ها را نگه دارید. مدیر هنگام تغییر دامنه به آن‌ها نیاز دارد.

[پروفایل‌ها و WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/) · [تنظیمات قابل تغییر در پنل](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes)

</details>

<a id="cover-sites"></a>
<a id="-وبسایتهای-پوششی-و-http3"></a>
<a id="1--3x-ui-panel-domain"></a>
<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

<details>
<summary><strong>سایت‌های پوششی روی دامنه‌های پنل و REALITY</strong></summary>

با بازکردن هر دامنه یک سایت چندصفحه‌ای مجزا با تصویر و منو می‌بینید. برنامه نصب از میان ۲٬۵۹۲ ترکیب متن و طراحی انتخاب می‌کند.

دامنه REALITY در HTTPS و HTTP/3 همان سایت را نمایش می‌دهد. برای ورود به پنل، نشانی کامل را از <strong dir="ltr">6. My server details</strong> بردارید.

محدودیت نرخ درخواست‌های Nginx فقط برای صفحات عمومی است و شامل اتصال‌های پروکسی، پنل و اشتراک‌ها نمی‌شود.

</details>

<a id="nodes"></a>
<a id="-مدیریت-چند-vps-با-گرههای-3x-ui"></a>

<details>
<summary><strong>مدیریت چند سرور از یک پنل</strong></summary>

[سرورهای دیگر را به‌عنوان گره‌های 3X-UI اضافه کنید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/) تا کاربران را از یک پنل مدیریت و اتصال‌های چند سرور را در یک اشتراک جمع کنید. نیازی به زنجیره‌کردن سرورها نیست.

پیش از غیرفعال‌کردن اتصال‌های قدیمی، اتصال‌های جدید را در برنامه امتحان کنید.

</details>

<a id="personal-dns"></a>
<a id="6-️-adguard-home--dns-over-https-وdns-over-tls"></a>
<a id="dns-شخصی"></a>
<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>
<a id="61-dns-over-tls-dot"></a>

<details>
<summary><strong>سرویس DNS شخصی با AdGuard Home</strong></summary>

برای فیلتر تبلیغات، AdGuard Home را هنگام نصب فعال کنید. رمز پنل و نشانی شخصی DNS-over-HTTPS (DoH) را ذخیره کنید. نشانی را در تنظیمات دستگاه یا برنامه وارد کنید و آن را منتشر نکنید.

برای DNS خصوصی اندروید می‌توانید DNS-over-TLS (DoT) را فعال کنید. با این کار پورت TCP 853 باز می‌شود. **هر کسی که نشانی سرور را بداند می‌تواند درخواست بفرستد.** اگر فقط از DoH استفاده می‌کنید، DoT را خاموش نگه دارید.

[تنظیم AdGuard Home](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [استفاده از DoH در Happ](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) · [DNS خصوصی اندروید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

</details>

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>
<a id="️-telegram-web-proxy-manager"></a>

<details>
<summary><strong>راه‌اندازی پروکسی تلگرام</strong></summary>

روی Ubuntu 24.04 یا 26.04 ابتدا AUTO NGINX را نصب کنید. سپس از منوی اصلی <strong dir="ltr">4. Telegram Web Proxy Manager</strong> را انتخاب و نصب آخرین نسخه پایدار [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager) را تأیید کنید.

از تنظیمات پروکسی تلگرام جداگانه نسخه پشتیبان بگیرید. آرشیو AUTO NGINX شامل این تنظیمات نیست.

[نصب معمولی](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install) · [سرور در روسیه با خروجی در کشور دیگر](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

</details>

<a id="windows-flag-emojis"></a>
<a id="️-پرچم-کشورها-در-windows-11"></a>

<details>
<summary><strong>نمایش پرچم کشورها در ویندوز ۱۱</strong></summary>

اگر Chrome، Edge یا Brave به‌جای پرچم `FI` یا `DE` نشان می‌دهد، از [Flag Emojis Windows Installer](https://github.com/xPROMSx/flag-emojis-windows-installer) استفاده کنید. امکان بازگرداندن فونت اصلی وجود دارد.

</details>

<a id="-security"></a>
<a id="-امنیت"></a>
<a id="security"></a>
<a id="3--enhanced-vps-security"></a>

## <img src="docs-site/assets/readme/horizon/chapter-security.png" width="32" alt=""> امنیت و دسترسی SSH

مدیر AUTO NGINX اتصال HTTPS و تمدید خودکار گواهی‌ها را تنظیم می‌کند. روش ورود از طریق SSH را خودتان انتخاب می‌کنید.

1. [ورود با کلید SSH را تنظیم کنید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/).
2. نشست فعلی را باز نگه دارید. در یک پنجره ترمینال جدید، ورود با کلید را امتحان کنید.
3. پس از ورود موفق، اگر دیگر به رمز نیاز ندارید، [ورود با رمز عبور را غیرفعال کنید](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/).

<a id="technical-details"></a>
<a id="️-جزئیات-فنی-و-سازگاری"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<details>
<summary><strong>پیش‌نیازها، پورت‌ها و محافظت از سرور</strong></summary>

- **سیستم‌عامل.** Ubuntu 24.04، Ubuntu 26.04 یا Debian 13 با معماری amd64 (x86_64).
- **پورت‌ها.** برای نصب پایه، TCP 80 و 443 و UDP 443 لازم‌اند. اگر ارائه‌دهنده ترافیک را محدود می‌کند، برای AmneziaWG پورت UDP 8443 و برای DoT پورت TCP 853 را هم در صورت استفاده باز کنید.
- **دیوار آتش.** پیش از فعال‌سازی UFW، برنامه نصب دسترسی SSH را بررسی می‌کند. اگر از ادامه دسترسی مطمئن نشود، هشدار می‌دهد و UFW را خاموش نگه می‌دارد.
- **محافظت بیشتر.** می‌توانید Fail2ban، رمزگذاری DNS سرور و به‌روزرسانی خودکار امنیتی را فعال کنید. راه‌اندازی مجدد ممکن است اتصال‌های فعال را قطع کند.

[اطلاعات بیشتر درباره امنیت سرور](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

</details>

<details>
<summary><strong>راهنماهای انگلیسی AUTO NGINX</strong></summary>

- [اولین نصب و تنظیم دامنه‌ها](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)
- [نگهداری سرور](#installation-vs-update)
- [اتصال گوشی یا رایانه](#device-setup)
- [پشتیبان‌گیری و انتقال کاربران](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/)
- [نصب پروکسی تلگرام](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/)
- [انتقال کاربران به VPM](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)
- [همه راهنماهای AUTO NGINX و 3X-UI](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

</details>

<a id="-vps-premium-manager"></a>
<a id="vps-premium-manager"></a>

## <img src="docs-site/assets/readme/horizon/chapter-premium.png" width="32" alt=""> مهاجرت از AUTO NGINX به VPM

با **VPS PREMIUM MANAGER** پروکسی و DNS را از یک منو مدیریت کنید. 3X-UI و Xray را جداگانه به‌روز کنید، برای هر کاربر لینک اختصاصی پروکسی تلگرام بسازید و از همه برنامه‌ها در یک آرشیو نسخه پشتیبان بگیرید. VPM به اشتراک پولی نیاز دارد.

[مقایسه با AUTO](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#compare) · [آزمایش در مرورگر](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo)

<a id="transfer-to-vpm"></a>

### حفظ لینک‌های اشتراک

هنگام نصب 3X-UI در VPM، کاربران را از نسخه پشتیبان AUTO NGINX وارد کنید. تاریخ انقضا و سقف مصرف حفظ می‌شوند. اگر دامنه قبلی پنل را به سرور VPM متصل کنید، کافی است کاربران اشتراک را در برنامه به‌روز کنند.

[**راهنمای انتقال کاربران به VPM ←**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#auto)

<details>
<summary><strong>آمادگی پیش از انتقال</strong></summary>

به آرشیو Backup v3 از AUTO NGINX نسخه 3.1.0 یا جدیدتر نیاز دارید. در منوی فعلی <strong dir="ltr">7. VPS PREMIUM MANAGER → 1. Prepare to transfer clients from AUTO NGINX</strong> را انتخاب کنید و آرشیو را روی رایانه ذخیره کنید.

یک VPS تازه با Ubuntu 24.04 یا 26.04 و معماری amd64، نشانی IPv4 عمومی، دسترسی به تنظیمات DNS دامنه و دسترسی SSH با حساب `root` آماده کنید.

**محدودیت‌های اختصاصی هر کاربر را پیش از انتقال یادداشت کنید.** ابتدا همه کاربران به مجموعه یکسانی از اتصال‌ها دسترسی دارند. دسترسی‌ها را بازبینی و محدودیت‌ها را اعمال کنید. زنجیره و قوانین مسیریابی سفارشی را دوباره تنظیم کنید.

پس از نصب پنل نمی‌توانید کاربران را از آرشیو وارد کنید. روی سرور دوم می‌توانید [پیش از تغییر DNS آرشیو را بررسی کنید](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#check). نصب مجدد Ubuntu روی سرور فعلی تمام داده‌های آن را پاک می‌کند. ابتدا نسخه پشتیبان و فایل‌های لازم را روی رایانه ذخیره کنید.

</details>

<a id="️-حمایت-از-توسعه"></a>
<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>

<p dir="ltr" align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/support/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-sail-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-sail.png" width="100%" alt="Support the project. Ways to donate">
</picture></a>
</p>

کمک شما بخشی از هزینه سرورهایی را تأمین می‌کند که برای آزمایش نسخه‌های جدید پیش از انتشار استفاده می‌شوند.

- **در روسیه** از طریق [CloudTips](https://pay.cloudtips.ru/p/9f240c8b) با SBP، کارت Mir یا برنامه بانک پرداخت کنید.
- **در کشورهای دیگر** با کارت بانکی از طریق [Tribute](https://web.tribute.tg/d/S0p) کمک کنید.
- **برای کمک با رمزارز** می‌توانید از [USDT، USDC، GRAM یا Bitcoin](docs/SUPPORT_FA.md#cryptocurrency) استفاده کنید.

همچنین می‌توانید [در GitHub به پروژه ستاره بدهید](https://github.com/xPROMSx/3x-ui-auto-nginx)، آن را به اشتراک بگذارید یا [خطا گزارش کنید](https://github.com/xPROMSx/3x-ui-auto-nginx/issues).

<a id="-credits--origins"></a>
<a id="-خاستگاه-پروژه-و-قدردانی"></a>
<a id="credits--origins"></a>

<details>
<summary><strong>پدیدآورندگان و مجوزها</strong></summary>

پروژه AUTO NGINX به‌طور مستقل بر پایه [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro) توسعه می‌یابد و ریشه در [mozaroc/x-ui-pro](https://github.com/mozaroc/x-ui-pro) و پروژه اصلی [GFW4Fun/x-ui-pro](https://github.com/GFW4Fun/x-ui-pro) دارد.

پنل اصلی از [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui) ارائه می‌شود. حقوق نویسندگان اجزای شخص ثالث و مجوزهای موجود آن‌ها محفوظ است.

توسعه‌ها و تغییرات اصیل نویسندگان xPROMSx تحت [GNU GPL-3.0-only](LICENSE) ارائه می‌شوند. Copyright (C) 2026 xPROMSx contributors. این مجوز فقط حقوقی را شامل می‌شود که مشارکت‌کنندگان بر این بخش‌ها دارند؛ کد به‌ارث‌رسیده را مجدداً مجوزدهی نمی‌کند و به معنای تحت GPL بودن کل مخزن نیست. دامنهٔ مجوز و اطلاعیه‌های اجزای شخص ثالث در [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) توضیح داده شده است.

**اگر می‌خواهید از کد ما استفاده کنید.** برای نصب و استفاده از این پروژه نیازی به انجام کاری ندارید؛ مثل قبل رایگان است. اگر نسخهٔ خودتان را منتشر می‌کنید یا کد ما را در پروژهٔ دیگری به کار می‌برید، عبارت `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` را در فایل README نگه دارید و اگر نصاب تعاملی دارید، آن را در صفحهٔ آغازین یا منوی اصلی نصاب هم نشان دهید. روشن بگویید که نسخه را تغییر داده‌اید و کار ما را به نام خودتان معرفی نکنید. متن کامل شرایط: [docs/NOTICE.md](docs/NOTICE.md).

برای انتشار، ترجمه یا اقتباس مقاله‌های ما، این شرایط را بخوانید: [شرایط استفاده از مطالب پروژه](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

</details>

</div>

---

<div align="center">

[نصب](#installation) · [نگهداری](#installation-vs-update) · [مستندات](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [نسخه‌ها](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [گزارش مشکل](https://github.com/xPROMSx/3x-ui-auto-nginx/issues) · [بازگشت به بالا](#3x-ui-auto-nginx)

</div>
