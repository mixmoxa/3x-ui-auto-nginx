<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="автоматическое-развёртывание-3x-ui--xray-core-на-собственном-vps"></a>
<a id="автоматическая-установка-3x-ui-и-xray-на-vps-с-nginx"></a>
<a id="3x-ui-auto-nginx"></a>
<a id="автоматическая-установка-3x-ui-и-xray-core-на-vps"></a>
<a id="-с-чего-начать"></a>
<a id="с-чего-начать"></a>

<p align="center">
<a href="#3x-ui-auto-nginx"><img src="docs-site/assets/readme/horizon/lang-ru.png" width="95" alt="Русский"></a><a href="README_EN.md"><img src="docs-site/assets/readme/horizon/lang-en.png" width="85" alt="English"></a><a href="README_ZH_CN.md"><img src="docs-site/assets/readme/horizon/lang-zh.png" width="90" alt="简体中文"></a><a href="README_ES.md"><img src="docs-site/assets/readme/horizon/lang-es.png" width="80" alt="Español"></a><a href="README_TR.md"><img src="docs-site/assets/readme/horizon/lang-tr.png" width="69" alt="Türkçe"></a><a href="README_AR.md"><img src="docs-site/assets/readme/horizon/lang-ar.png" width="62" alt="العربية"></a><a href="README_FA.md"><img src="docs-site/assets/readme/horizon/lang-fa.png" width="61" alt="فارسی"></a>
</p>

<h1 align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/start/"><picture><source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/cover-mobile.png" /><img src="docs-site/assets/readme/horizon/cover.png" width="100%" alt="3X-UI AUTO NGINX. Свой прокси-сервер на VPS. Руководство по установке"></picture></a><br>
<a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases"><img src="https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=%D0%97%D0%B0%D0%B3%D1%80%D1%83%D0%B7%D0%BA%D0%B8&amp;style=flat&amp;labelColor=102f2c&amp;color=00745e" width="134" alt="Загрузки"></a> <a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest"><img src="https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx?label=%D0%A0%D0%B5%D0%BB%D0%B8%D0%B7&amp;style=flat&amp;labelColor=102f2c&amp;color=195a53" width="128" alt="Релиз"></a>
</h1>

<p align="center">
<a href="#installation"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/start-phone.png" /><img src="docs-site/assets/readme/horizon/start.png" width="50%" alt="Установка на чистый VPS"></picture></a><a href="#installation-vs-update"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/maintain-phone.png" /><img src="docs-site/assets/readme/horizon/maintain.png" width="50%" alt="Обслуживание работающего сервера"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/guides-phone.png" /><img src="docs-site/assets/readme/horizon/guides.png" width="33.3333%" alt="Документация"></picture></a><a href="https://t.me/promsdev"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/telegram-phone.png" /><img src="docs-site/assets/readme/horizon/telegram.png" width="33.3333%" alt="Telegram"></picture></a><a href="#support-development"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/help-phone.png" /><img src="docs-site/assets/readme/horizon/help.png" width="33.3333%" alt="Поддержать"></picture></a>
</p>

<a id="-why-this-project"></a>
<a id="why-this-project"></a>
<a id="-почему-этот-проект"></a>
<a id="возможности"></a>
<a id="что-умеет-auto-nginx"></a>

<a id="три-подключения-в-одной-подписке"></a>

## Свой прокси на VPS с панелью 3X-UI

Бесплатный менеджер **AUTO NGINX** установит и настроит 3X-UI, Xray, Nginx и HTTPS. Одна ссылка на подписку, три готовых подключения на выбор: **VLESS REALITY**, **XHTTP** и **Hysteria2**.

**Нужно больше возможностей?** При установке можно добавить **AmneziaWG 3.1**, **XTLS Vision**, **VLESS WebSocket**, **Trojan gRPC** и подготовленный профиль **XHTTP для CDN** с GET-запросами и дополнительным шифрованием VLESS ML-KEM-768.

[Подробнее о протоколах и возможностях подключения ↗](https://xpromsx.github.io/3x-ui-auto-nginx/guides/connections/)

<p align="center">
<a href="#cover-sites"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/wall-phone.png" /><img src="docs-site/assets/readme/horizon/wall.png" width="50%" alt="Сайты-прикрытия. 2 592 варианта оформления и текста"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/guides/security/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/tower-phone.png" /><img src="docs-site/assets/readme/horizon/tower.png" width="50%" alt="Защита VPS. HTTPS, UFW и лимиты запросов к сайтам"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/guides/cascade/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/bridge-phone.png" /><img src="docs-site/assets/readme/horizon/bridge.png" width="50%" alt="Каскад. Как связать два VPS и выбрать маршрут"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/guides/dns/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/globe-phone.png" /><img src="docs-site/assets/readme/horizon/globe.png" width="50%" alt="Личный DNS с AdGuard Home"></picture></a>
</p>

<a id="что-вы-получаете"></a>

<details>
<summary><strong>Что ещё умеет AUTO NGINX</strong></summary>

В панели 3X-UI можно добавлять пользователей, задавать им лимиты трафика и сроки доступа. Новые подключения появятся в приложении после обновления подписки.

Из меню AUTO NGINX можно менять домены без переустановки, создавать [резервные копии](#backup--restore) и запускать [Telegram Web Proxy Manager](#telegram-web-proxy-manager).

</details>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/vpm-ru-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs-site/assets/readme/vpm-ru-light.png" />
    <img src="docs-site/assets/readme/vpm-ru-dark.png" width="100%" alt="Открыть демо VPS PREMIUM MANAGER в браузере">
  </picture>
</a>
</p>

<a id="installation"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>
<a id="-быстрый-старт"></a>
<a id="установка-на-чистый-vps"></a>

## <img src="docs-site/assets/readme/horizon/chapter-install.png" width="32" alt=""> Установка на чистый VPS

Понадобятся **чистый VPS** с Ubuntu 24.04, Ubuntu 26.04 или Debian 13 на amd64 (x86_64) и **один домен**. Если начинаете с нуля, откройте [руководство по выбору VPS и настройке домена](https://xpromsx.github.io/3x-ui-auto-nginx/guides/vps-domain/).

1. Создайте два поддомена и направьте их на IP сервера. Например, `panel.example.com` для панели и подписок, `edge.example.com` для REALITY. Можно использовать и два отдельных домена.
2. Если хостер ограничивает входящие подключения, откройте TCP 80 и 443, а также UDP 443. [Все требования к VPS](#technical-details).
3. [Подключитесь к VPS по SSH](https://xpromsx.github.io/3x-ui-auto-nginx/start/#start-ssh) от имени `root`. Если вошли под пользователем с правами sudo, выполните на сервере `sudo -i`.

**Запустите менеджер одной командой** в терминале VPS. Сначала откроется выбор языка.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

> [!CAUTION]
> **На работающем VPS перейдите к [обслуживанию сервера](#installation-vs-update).** При повторной установке менеджер после подтверждения удалит настройки проекта и базу 3X-UI.

На чистом VPS выберите **2. Русский**, затем **1. Установка**. Чтобы сразу подключить устройство, на вопрос о создании клиента и подписки ответьте `Y`. Дождитесь итогового отчёта, не закрывая терминал.

<a id="installation-options"></a>
<a id="что-выбрать-при-установке"></a>

<details>
<summary><strong>Как ответить на семь вопросов установщика</strong></summary>

Для первого запуска на одном VPS подойдут такие настройки.

| Вопрос | Что выбрать |
| --- | --- |
| 1. Домен панели | Первый поддомен, например `panel.example.com` |
| 2. Домен REALITY | Второй поддомен, например `edge.example.com` |
| 3. Усилить безопасность VPS? | `Y` включает Fail2ban, шифрование DNS и автоматические обновления безопасности. При необходимости VPS перезагрузится в 04:38 по местному времени, даже если есть активные подключения. |
| 4. Добавить подключения? | `N` оставит три основных профиля. Дополнительные варианты описаны в [разделе о подключениях](#connection-profiles). |
| 5. Использовать Cloudflare WARP? | `Y`, если хотите направлять запросы к ряду российских сайтов через Cloudflare. На входном сервере каскада выберите **`N`**. |
| 6. Установить AdGuard Home? | `N`, если нужен только прокси. Для фильтрации рекламы на устройствах выберите `Y` и настройте [личный DNS](#личный-dns). |
| 7. Создать клиента и подписку? | `Y`, чтобы сразу получить ссылку. При переносе клиентов из копии выберите `N`. |

При выборе WARP установщик регистрирует устройство в Cloudflare и принимает условия сервиса. Некоторые сайты могут открываться медленнее или стать недоступными.

</details>

Сохраните **полный адрес панели, логин, пароль** и ссылку на подписку, если создали клиента. Не публикуйте эти данные. Если установщик попросит перезагрузить VPS, сделайте это вручную.

<a id="device-setup"></a>

### Как подключить телефон или компьютер

1. [Выберите приложение для своего устройства](https://xpromsx.github.io/3x-ui-auto-nginx/guides/clients/). В нём добавьте подписку по ссылке из отчёта установщика.
2. Обновите подписку в приложении. Выберите один из появившихся профилей и включите подключение.
3. Откройте сайт через прокси. В панели 3X-UI проверьте, что у клиента растёт счётчик трафика.

<details>
<summary><strong>Где найти панель и ссылку на подписку</strong></summary>

Для входа в 3X-UI используйте полный адрес вместе с путём после домена. Если открывается обычный сайт, проверьте адрес в пункте **6. Данные моего сервера** меню AUTO NGINX. Он показывает логин, но не пароль.

Если вы пропустили создание клиента, откройте в 3X-UI **Клиенты → Добавить клиентов**. Укажите имя в поле **Email**, выберите нужные подключения в поле **Привязанные входящие** и сохраните клиента.

Чтобы получить ссылку, отметьте нужного пользователя в разделе **Клиенты** и выберите **Sub-ссылки**.

</details>

<details>
<summary><strong>Если установка не завершилась или подключение не работает</strong></summary>

Если итоговый статус `PARTIAL`, проверьте строку «Основной стек» и текст предупреждения. Не повторяйте установку, пока не выясните причину. [Как проверить результат установки](https://xpromsx.github.io/3x-ui-auto-nginx/start/#start-check).

Если панель открывается, убедитесь, что Xray запущен. Обновите подписку в приложении и попробуйте другой профиль. При необходимости сверьте домены и порты с [пошаговой инструкцией](https://xpromsx.github.io/3x-ui-auto-nginx/start/).

</details>

<a id="download-manager"></a>
<a id="installation-vs-update"></a>
<a id="установка--не-обновление"></a>
<a id="-обновление-проекта-и-переход-на-новую-версию"></a>
<a id="обслуживание-работающего-сервера"></a>

## <img src="docs-site/assets/readme/horizon/chapter-service.png" width="32" alt=""> Обслуживание работающего сервера

Чтобы открыть меню актуальной версии, подключитесь к VPS по SSH и выполните команду от имени `root`. Запуск менеджера сам по себе не меняет настройки сервера.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

Выберите **2. Русский**. На работающем сервере **пропустите пункт 1 «Установка»**. Если подтвердить переустановку, менеджер удалит настройки проекта и базу 3X-UI.

<a id="один-менеджер-для-управления-сервером"></a>

<details>
<summary><strong>Где найти нужный пункт в меню AUTO NGINX</strong></summary>

- **2. Смена доменов** меняет адреса панели и REALITY.
- **3. Резервные копии** позволяет [сохранить настройки или перенести клиентов](#backup--restore).
- **4. Telegram Web Proxy Manager** открывает [менеджер Telegram-прокси](#telegram-web-proxy-manager).
- **5. Каскад** помогает [соединить два VPS](#cascade).
- **6. Данные моего сервера** показывает адреса сервисов и логины.
- **7. VPS PREMIUM MANAGER** помогает [подготовить переход на VPM](#vps-premium-manager).

</details>

<a id="update-in-place"></a>
<a id="обновление-без-переустановки"></a>

<details>
<summary><strong>Как обновить панель 3X-UI или ядро Xray</strong></summary>

Сначала [создайте резервную копию](https://xpromsx.github.io/3x-ui-auto-nginx/guides/backup/#create-backup) и сохраните архив вне VPS. При обновлении связь может ненадолго прерваться.

- **Панель 3X-UI.** В терминале VPS от имени `root` выполните `x-ui` и выберите обновление панели.
- **Ядро Xray.** Войдите в веб-панель 3X-UI и выберите нужную версию ядра.

Обновляйте по одному компоненту. После каждого изменения проверьте вход в панель и откройте сайт через прежнее подключение.

[Обновление панели и ядра](https://xpromsx.github.io/3x-ui-auto-nginx/guides/update/#components) · [Если обновление проекта прервалось](https://xpromsx.github.io/3x-ui-auto-nginx/guides/update/#update-error)

</details>

<a id="change-domains"></a>
<a id="-смена-доменов"></a>

<details>
<summary><strong>Как сменить домен без переустановки</strong></summary>

Направьте новый домен на VPS и проверьте доступность TCP 80 для выпуска сертификата. В пункте **2. Смена доменов** выберите домен панели, REALITY или оба сразу.

Менеджер создаст резервную копию и настроит сертификаты. Клиенты и статистика сохранятся. При смене домена панели у пользователей изменится адрес подписки. Проверьте новые адреса в пункте **6. Данные моего сервера** и обновите их на устройствах.

Если увидите `ROLLBACK_UNVERIFIED`, сохраните архив и файлы восстановления. Не запускайте смену домена повторно, пока не проверите состояние сервера.

[Смена доменов по шагам](https://xpromsx.github.io/3x-ui-auto-nginx/guides/domains/) · [Восстановление при ошибке](https://xpromsx.github.io/3x-ui-auto-nginx/guides/domains/#domain-error)

</details>

<a id="backup--restore"></a>
<a id="-backup--restore"></a>
<a id="резервные-копии-и-перенос-клиентов"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/guides/backup/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/stone-mobile.png" />
  <img src="docs-site/assets/readme/horizon/stone.png" width="100%" alt="Резервные копии. Клиенты, подписки и настройки. Перенос на новый VPS">
</picture></a>
</p>

Выберите **3. Резервные копии → 1. Создать резервную копию**. Дождитесь сообщения «Архив создан и проверен». [Скопируйте архив на компьютер](https://xpromsx.github.io/3x-ui-auto-nginx/guides/backup/#download-backup). На сервере копии хранятся в `/var/backups/x-ui/`. Внутри есть пароли и ключи, поэтому храните копию в защищённом месте.

<a id="restore-on-new-vps"></a>
<a id="recovery-on-a-new-vps"></a>
<a id="восстановление-на-новом-vps"></a>

<details>
<summary><strong>Перенести AUTO NGINX целиком на другой VPS</strong></summary>

1. Подготовьте чистый VPS с той же операционной системой, версией и архитектурой. **Заранее устанавливать AUTO NGINX не нужно.**
2. Загрузите на новый VPS свой архив Backup v3 и [запустите менеджер](#download-manager). Откройте **3. Резервные копии → 3. Восстановить резервную копию**.
3. Сверьте ОС, архитектуру и список компонентов в архиве перед подтверждением. Восстановление заменит данные проекта на целевом VPS. Если менеджер ждёт завершения системных обновлений, не перезагружайте сервер.
4. Направьте домены на новый IP и проверьте вход в панель и подключение с устройства.

Если на целевом VPS уже установлен Telegram Web Proxy Manager, полное восстановление заблокировано. Данные Telegram-прокси сохраняйте отдельно.

[Полное восстановление](https://xpromsx.github.io/3x-ui-auto-nginx/guides/backup/#full-restore) · [Возврат к копии на том же VPS](https://xpromsx.github.io/3x-ui-auto-nginx/guides/backup/#same-host-restore)

</details>

<a id="update-from-2x"></a>
<a id="переход-с-версии-2x"></a>
<a id="восстановление-клиентов-и-подписок"></a>

<details>
<summary><strong>Перенести клиентов в новую установку AUTO NGINX</strong></summary>

1. Скопируйте архив Backup v3 на компьютер. Чтобы прежние ссылки работали, сохраните домен панели и типы подписок.
2. При [новой установке](#installation) ответьте `N` на вопрос о создании первого клиента. Загрузите архив на VPS.
3. Выберите **3. Резервные копии → 4. Восстановить клиентов и подписки**. Проверьте отчёт, доступные каждому клиенту подключения и работу прежних ссылок.

Клиенты получат все подходящие активные локальные подключения новой установки. Индивидуальные привязки проверьте в панели. Маршрутизацию и каскад настройте заново.

[Как подготовиться к переустановке](https://xpromsx.github.io/3x-ui-auto-nginx/guides/update/#client-reinstall) · [Перенос клиентов по шагам](https://xpromsx.github.io/3x-ui-auto-nginx/guides/backup/#import-clients)

</details>

[Перенести клиентов в VPM →](#vps-premium-manager)

<a id="cascade"></a>
<a id="-каскад-из-двух-серверов"></a>
<a id="каскад-из-двух-vps"></a>

## <img src="docs-site/assets/readme/horizon/chapter-routes.png" width="32" alt=""> Каскад из двух VPS

<p align="center">
<picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/paths-mobile.png" />
  <img src="docs-site/assets/readme/horizon/paths.png" width="100%" alt="С входного VPS трафик к российским ресурсам идёт напрямую, остальной подходящий трафик проходит через выходной VPS.">
</picture>
</p>

Ваш телефон или компьютер подключается к первому VPS. По умолчанию сервер отправляет запросы к российским сайтам напрямую, а остальной трафик каскада направляет через второй VPS.

На первом, **входном VPS**, отключите WARP. На втором, выходном, его можно оставить включённым.

<details>
<summary><strong>Как соединить два сервера и проверить маршрут</strong></summary>

<a id="что-потребуется"></a>
<a id="1-создать-ключ-на-выходном-сервере"></a>
<a id="2-подключить-входной-сервер"></a>
<a id="3-проверить-состояние"></a>
<a id="4-отключить-каскад"></a>
<a id="что-нужно-знать"></a>
<a id="резервные-копии"></a>

Проверьте доступ к обеим панелям 3X-UI и сохраните резервную копию каждого сервера. На обоих VPS [запустите менеджер](#installation-vs-update) и выберите **5. Каскад**.

1. На выходном VPS выберите **1. Создать ключ**. Скопируйте ссылку `vless://` и держите её в секрете. Она даёт доступ к подключению.
2. На входном VPS выберите **2. Подключить выходной сервер** и вставьте ссылку. Во время настройки связь может ненадолго прерваться.
3. На обоих серверах откройте **3. Состояние**. Подключитесь к входному VPS и проверьте внешний IP на сайте, который должен открываться через выходной сервер.

**Перед отключением** [исключите каскад из настроек балансировщика](https://xpromsx.github.io/3x-ui-auto-nginx/guides/balancer/), если вы его используете. Выберите **4. Отключить** на входном сервере. Отключайте каскад на выходном VPS, только если другие серверы его больше не используют.

Каскад не передаёт трафик AmneziaWG. Пользовательские правила могут менять маршрут. Для автоматического переключения при отказе нужен резервный выход и балансировщик.

[Настройка каскада](https://xpromsx.github.io/3x-ui-auto-nginx/guides/cascade/) · [Маршрутизация](https://xpromsx.github.io/3x-ui-auto-nginx/guides/routing/) · [Другой выходной сервер](https://xpromsx.github.io/3x-ui-auto-nginx/guides/import-reality/)

</details>

<a id="подключения-и-сервисы"></a>

## <img src="docs-site/assets/readme/horizon/chapter-network.png" width="32" alt=""> Подключения и сервисы

<a id="-connection-profiles"></a>
<a id="connection-profiles"></a>
<a id="-профили-подключения"></a>
<a id="4--дополнительные-подключения"></a>
<a id="4-дополнительные-подключения"></a>
<a id="41-websocket-и-trojan-grpc"></a>
<a id="4--vless-xtls-vision"></a>
<a id="42--vless-xtls-vision"></a>
<a id="42-vless-xtls-vision"></a>
<a id="5--amnezia-wg"></a>
<a id="43--amnezia-wg"></a>
<a id="43-amnezia-wg"></a>
<a id="xhttp-cdn"></a>
<a id="44--vless--xhttp-для-cdn"></a>
<a id="44-vless--xhttp-для-cdn"></a>
<a id="warp-ru"></a>
<a id="5--российские-сайты-через-cloudflare-warp"></a>
<a id="5-российские-сайты-через-cloudflare-warp"></a>
<a id="7--automatic-client-and-subscription"></a>
<a id="7--автоматическое-создание-клиента-и-подписки"></a>
<a id="8--автоматическое-создание-клиента-и-подписки"></a>
<a id="7--автоматическое-создание-клиента-и-подписки-1"></a>
<a id="7-создание-клиента-и-подписки"></a>
<a id="subscriptions"></a>
<a id="подписки"></a>

<details>
<summary><strong>Как выбрать дополнительные профили подключения</strong></summary>

В базовую подписку входят **VLESS REALITY, VLESS XHTTP и Hysteria2**. Для первого подключения этого достаточно. Если в панели измените список доступных профилей, обновите подписку в приложении.

| Дополнительный вариант | Что понадобится |
| --- | --- |
| VLESS WebSocket и Trojan gRPC | Включаются вместе при установке |
| VLESS XTLS Vision | Третий домен, направленный на VPS |
| AmneziaWG 3.1 | Отдельный клиент в панели и доступный порт UDP 8443 |
| XHTTP для CDN | Настройка у провайдера CDN. Профиль создаётся выключенным, его нужно включить и привязать к клиенту |

Ненужные предустановленные подключения **отключайте в панели**. Не удаляйте их и связанные записи Host. Они понадобятся менеджеру при смене доменов.

[Профили и WARP](https://xpromsx.github.io/3x-ui-auto-nginx/guides/connections/) · [Что можно менять в панели](https://xpromsx.github.io/3x-ui-auto-nginx/guides/update/#manual-changes)

</details>

<a id="cover-sites"></a>
<a id="-сайты-прикрытия-и-http3"></a>
<a id="1--3x-ui-panel-domain"></a>
<a id="1--домен-панели-3x-ui"></a>
<a id="1-домен-панели-3x-ui"></a>
<a id="2--домен-vless-reality"></a>
<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>
<a id="2-️-домен-vless-reality"></a>
<a id="2-домен-vless-reality"></a>

<details>
<summary><strong>Сайты-прикрытия на доменах панели и REALITY</strong></summary>

По основному адресу домена открывается многостраничный сайт с иллюстрациями и навигацией. Для панели и REALITY установщик создаёт отдельные сайты, выбирая из 2 592 сочетаний текста и оформления.

На домене REALITY браузер увидит один и тот же сайт по HTTPS и HTTP/3. Чтобы попасть в панель, откройте полный адрес из пункта **6. Данные моего сервера**.

Nginx ограничивает частоту запросов к публичным страницам. На прокси-подключения, панель и подписки эти ограничения не распространяются.

</details>

<a id="nodes"></a>
<a id="-управление-несколькими-vps-через-узлы-3x-ui"></a>

<details>
<summary><strong>Как управлять несколькими VPS из одной панели</strong></summary>

[Добавьте другие серверы как узлы 3X-UI](https://xpromsx.github.io/3x-ui-auto-nginx/guides/nodes/). Тогда можно будет управлять клиентами из одной панели и объединять подключения разных VPS в одной подписке. Каскад для этого не нужен.

Сначала проверьте, что новые подключения появились в приложении и работают. Только после этого отключайте старые.

</details>

<a id="личный-dns"></a>
<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>
<a id="6-️-adguard-home--dns-over-https-и-dns-over-tls"></a>
<a id="6-adguard-home--dns-over-https-и-dns-over-tls"></a>
<a id="61-dns-over-tls-dot"></a>

<details>
<summary><strong>Личный DNS с AdGuard Home</strong></summary>

Чтобы фильтровать рекламу на телефоне и компьютере, включите AdGuard Home при установке. Сохраните пароль панели и личный адрес DNS-over-HTTPS (DoH). Укажите этот адрес в настройках устройства или приложения. Не публикуйте его.

Для «Частного DNS» на Android можно включить DNS-over-TLS (DoT). Он открывает TCP 853. **Запросы сможет отправлять любой, кто знает адрес сервера.** Если используете только DoH, оставьте DoT выключенным.

[Настройка AdGuard Home](https://xpromsx.github.io/3x-ui-auto-nginx/guides/dns/) · [DoH в Happ](https://xpromsx.github.io/3x-ui-auto-nginx/guides/dns/#happ-doh) · [Частный DNS на Android](https://xpromsx.github.io/3x-ui-auto-nginx/guides/dns/#device-dot)

</details>

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>
<a id="️-telegram-web-proxy-manager"></a>

<details>
<summary><strong>Как подключить Telegram-прокси</strong></summary>

На Ubuntu 24.04 или 26.04 сначала установите AUTO NGINX. Затем откройте **4. Telegram Web Proxy Manager** в главном меню AUTO NGINX и подтвердите установку. Так вы установите последнюю стабильную версию [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager).

Настройки Telegram-прокси сохраняйте отдельно. В архив AUTO NGINX они не входят.

[Обычная установка](https://xpromsx.github.io/3x-ui-auto-nginx/guides/telegram-web-proxy/#direct-install) · [Российский VPS с выходом через зарубежный сервер](https://xpromsx.github.io/3x-ui-auto-nginx/guides/telegram-web-proxy/#cascade-socks)

</details>

<a id="windows-flag-emojis"></a>
<a id="️-флаги-стран-в-windows-11"></a>

<details>
<summary><strong>Как вернуть флаги стран в Windows 11</strong></summary>

Если в Chrome, Edge или Brave панель показывает `FI` или `DE` вместо флагов, [Flag Emojis Windows Installer](https://github.com/xPROMSx/flag-emojis-windows-installer) поможет настроить их отображение в Windows 11. Исходный шрифт можно вернуть.

</details>

<a id="-security"></a>
<a id="security"></a>
<a id="-безопасность"></a>
<a id="безопасность"></a>
<a id="3--enhanced-vps-security"></a>
<a id="3--расширенная-безопасность-vps"></a>
<a id="3-расширенная-безопасность-vps"></a>

## <img src="docs-site/assets/readme/horizon/chapter-security.png" width="32" alt=""> Безопасность и доступ по SSH

AUTO NGINX настроит HTTPS и автоматическое продление сертификатов. Способ входа по SSH вы выбираете сами.

1. [Настройте вход по SSH-ключу](https://xpromsx.github.io/3x-ui-auto-nginx/guides/ssh-keys/).
2. Оставьте текущий сеанс открытым. В новом окне терминала проверьте, что можете войти по ключу.
3. Только после успешной проверки [отключите вход по паролю](https://xpromsx.github.io/3x-ui-auto-nginx/guides/ssh-password/), если он больше не нужен.

<a id="technical-details"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>
<a id="️-технические-подробности-и-совместимость"></a>

<details>
<summary><strong>Требования к VPS, порты и защита сервера</strong></summary>

- **Система.** Ubuntu 24.04, Ubuntu 26.04 или Debian 13 на amd64 (x86_64).
- **Порты.** Для базовой установки нужны TCP 80 и 443, а также UDP 443. Дополнительно откройте UDP 8443 для AmneziaWG или TCP 853 для DoT, если выбрали эти функции и хостер ограничивает доступ.
- **Сетевой экран.** Перед включением UFW установщик проверяет доступ по SSH. Если не может подтвердить, что доступ сохранится, он покажет предупреждение и оставит UFW выключенным.
- **Расширенная защита.** По вашему выбору установщик настроит Fail2ban, зашифрованный DNS для самого VPS и автоматические обновления безопасности. Если потребуется перезагрузка, она может прервать активные подключения.

[Подробнее о защите VPS](https://xpromsx.github.io/3x-ui-auto-nginx/guides/security/)

</details>

<details>
<summary><strong>Руководства по AUTO NGINX</strong></summary>

- [Первая установка и настройка доменов](https://xpromsx.github.io/3x-ui-auto-nginx/start/)
- [Обслуживание сервера](#installation-vs-update)
- [Подключение телефона или компьютера](#device-setup)
- [Резервные копии и перенос клиентов](https://xpromsx.github.io/3x-ui-auto-nginx/guides/backup/)
- [Установка Telegram-прокси](https://xpromsx.github.io/3x-ui-auto-nginx/guides/telegram-web-proxy/)
- [Переход в VPM и перенос клиентов](https://xpromsx.github.io/3x-ui-auto-nginx/premium/guide/transfer/)
- [Все инструкции по AUTO NGINX и 3X-UI](https://xpromsx.github.io/3x-ui-auto-nginx/guides/)

</details>

<a id="-vps-premium-manager"></a>
<a id="vps-premium-manager"></a>

## <img src="docs-site/assets/readme/horizon/chapter-premium.png" width="32" alt=""> Переход с AUTO NGINX на VPM

**VPS PREMIUM MANAGER** объединяет управление прокси и DNS в одном меню. Обновляйте 3X-UI и Xray по отдельности, выдавайте личные ссылки для Telegram и сохраняйте все приложения в одном архиве. VPM доступен по платной подписке.

[Сравнить с AUTO](https://xpromsx.github.io/3x-ui-auto-nginx/premium/#compare) · [Демо в браузере](https://xpromsx.github.io/3x-ui-auto-nginx/premium/#demo)

<a id="как-перенести-клиентов-и-сохранить-ссылки"></a>

### Как сохранить ссылки

При установке 3X-UI в VPM перенесите клиентов из копии AUTO NGINX. Сроки доступа и лимиты сохранятся. Если направить прежний домен панели на VPS с VPM, пользователям достаточно обновить подписку в приложении.

[**Как перенести клиентов в VPM →**](https://xpromsx.github.io/3x-ui-auto-nginx/premium/guide/transfer/#auto)

<details>
<summary><strong>Что подготовить до переезда</strong></summary>

Для переноса нужен архив Backup v3 из AUTO NGINX 3.1.0 или новее. В актуальном меню AUTO NGINX откройте **7. VPS PREMIUM MANAGER → 1. Подготовить перенос клиентов из AUTO NGINX**. Сохраните архив на компьютере.

Для VPM подготовьте чистый VPS с Ubuntu 24.04 или 26.04 на amd64, публичный IPv4, доступ к DNS домена и вход по SSH от имени `root`.

**До переноса запишите индивидуальные ограничения.** В новой панели все клиенты сначала получат общий набор подключений. Проверьте привязки и верните ограничения. Каскад и собственные правила маршрутизации настройте заново.

Перенести клиентов из архива в уже установленную панель нельзя. На втором VPS можно [проверить архив до смены DNS](https://xpromsx.github.io/3x-ui-auto-nginx/premium/guide/transfer/#check). При переустановке Ubuntu на прежнем VPS все данные на нём будут удалены. Сначала сохраните копию и нужные файлы на компьютере.

</details>

<a id="-поддержать-разработку"></a>
<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>
<a id="️-поддержать-разработку"></a>
<a id="поддержать-разработку"></a>

<p align="center">
<a href="docs/SUPPORT.md"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/sail-mobile.png" />
  <img src="docs-site/assets/readme/horizon/sail.png" width="100%" alt="Поддержать проект. На тестовые серверы и разработку. Способы поддержки">
</picture></a>
</p>

Ваша поддержка помогает оплачивать тестовые VPS и проверять новые версии перед выпуском.

- **В России** через [CloudTips](https://pay.cloudtips.ru/p/9f240c8b) по СБП, картой «Мир» или через приложение банка.
- **В других странах** банковской картой через [Tribute](https://web.tribute.tg/d/S0p).
- **Криптовалютой** в [USDT, USDC, GRAM или Bitcoin](docs/SUPPORT.md#cryptocurrency).

Помочь можно и без перевода. [Поставьте звезду на GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx), поделитесь проектом или [сообщите об ошибке](https://github.com/xPROMSx/3x-ui-auto-nginx/issues).

<a id="-credits--origins"></a>
<a id="credits--origins"></a>
<a id="-происхождение-и-авторы"></a>

<details>
<summary><strong>Авторы и лицензии</strong></summary>

AUTO NGINX развивается независимо на основе [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro). Этот проект восходит к [mozaroc/x-ui-pro](https://github.com/mozaroc/x-ui-pro) и оригинальному [GFW4Fun/x-ui-pro](https://github.com/GFW4Fun/x-ui-pro).

Панель предоставляет [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui). Права авторов сторонних компонентов и существующие лицензии сохраняются.

Собственные разработки и изменения xPROMSx распространяются под [GNU GPL-3.0-only](LICENSE). Copyright (C) 2026 xPROMSx contributors. Лицензия охватывает только наши права на эти материалы. Она не меняет лицензию унаследованного кода и не подтверждает GPL-статус всего репозитория. Подробнее об области действия лицензии и сторонних компонентах читайте в [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Если вы публикуете свою версию или переносите наш код в другой проект, оставьте ссылку `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` в README и на стартовом экране или в главном меню установщика. Укажите, что версия изменена. Не выдавайте нашу работу за свою. Точные условия приведены в [docs/NOTICE.md](docs/NOTICE.md).

Если вы хотите распространять, переводить или адаптировать наши статьи, ознакомьтесь с [условиями использования материалов проекта](https://xpromsx.github.io/3x-ui-auto-nginx/terms/).

</details>

---

<div align="center">

[Установка](#installation) · [Обслуживание](#installation-vs-update) · [Документация](https://xpromsx.github.io/3x-ui-auto-nginx/) · [Релизы](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [Ошибки](https://github.com/xPROMSx/3x-ui-auto-nginx/issues) · [Наверх](#3x-ui-auto-nginx)

</div>
