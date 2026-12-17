---
title: "VPS Premium Manager (VPM)"
description: "VPS Premium Manager (VPM) автоматизирует установку, обновление и резервное копирование 3X-UI, Xray, Telegram Proxy и AdGuard Home на Ubuntu."
hide:
  - navigation
  - toc
---

<div class="vpm2">
<vpm-init></vpm-init>
<div class="hero">
<canvas aria-hidden="true">
</canvas>
<div class="wrap split">
<div>
<h1 class="label">
<span class="crown" aria-hidden="true"></span>VPS Premium Manager</h1>
<div class="slogan">Твой сервер.<br>Твои правила.<br>
<em>Одно меню.</em>
</div>
<p class="lead">VPS Premium Manager (VPM) поможет запустить свой прокси-сервер, WEB-прокси для Telegram и личный DNS. Выбери приложения, а VPM настроит NGINX и HTTPS.</p>
<div class="actions">
<a class="btn" href="https://web.tribute.tg/s/1fBI">Оформить подписку ↗</a>
<a href="#apps">Что внутри ↓</a>
<a href="#join">Как начать</a>
</div>
</div>
<div class="fit">
<div class="term" id="demo">
<div class="bar">vpm · Ubuntu 24.04</div>
<div class="screen" id="screen">VPS PREMIUM MANAGER<br>3X-UI · XRAY · Telegram Proxy · AdGuard Home</div>
</div>
<div class="caption">Интерактивная демонстрация · Выбери пункт меню</div>
</div>
</div>
</div>
<section id="apps">
<span id="foundations"></span>
<span id="profiles"></span>
<div class="wrap">
<div class="label">Приложения Premium</div>
<h2>Собери свой идеальный сервер</h2>
<p>Начни с одного приложения и добавляй остальные в любом порядке. Переустанавливать Ubuntu не придётся.</p>
<div class="tabs" id="tabs">
</div>
<div class="box split app-panel">
<div>
<div class="label">3X-UI</div>
<h3>От чистого VPS до первого подключения</h3>
<p>Создай два поддомена на одном домене и выбери нужные подключения. VPM настроит панель, Xray, сайты, NGINX и HTTPS. Базовый набор включает VLESS REALITY Vision и VLESS XHTTP.</p>
<p>Согласись создать первого клиента. Получишь ссылку на подписку и, если хватает места в терминале, QR-код. Отсканируй его в совместимом приложении. Открывать панель для первого подключения не придётся.</p>
<p>Управляй пользователями, меняй домены, выбирай маршрутизацию через Cloudflare WARP и проверяй скорость и маршрут соединения.</p>
<details>
<summary>Дополнительные подключения</summary>
<p>При установке можно добавить Hysteria2, AmneziaWG 3.1, пару VLESS WebSocket и Trojan gRPC, а также XHTTP для CDN. Для AmneziaWG создай отдельного клиента. Настрой и включи CDN в панели. Пропущенные типы через VPM позже не добавить.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">XRAY</div>
<h3>Один домен и бюджетный VPS</h3>
<p>Самостоятельный Xray работает без дополнительной веб-панели и её базы данных. Хороший выбор для личного сервера с небольшим объёмом памяти.</p>
<p>Для REALITY Vision или XHTTP хватит одного адреса. Если выберешь оба варианта, создай два поддомена на одном домене. VPM подготовит сайты, NGINX и сертификаты.</p>
<details>
<summary>Управление через терминал</summary>
<p>Добавляй и отключай пользователей, получай индивидуальные ссылки и QR-коды, выдавай подписки в форматах Xray и Clash. Ядро и геоданные можно обновить с сохранением клиентов и подписок.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">Telegram Proxy</div>
<h3>Свой WEB-прокси для Telegram</h3>
<p>На одном домене работают сайт и прокси. Если открыть адрес в браузере, загрузится сайт. Telegram по персональной ссылке передаёт данные через настоящее HTTPS-соединение с твоим доменом.</p>
<p>VPM установит Telemt, развернёт сайт, настроит NGINX и сертификат, проверит WEB и выдаст ссылку. Открой её в Telegram и добавь прокси. Отдельное VPN-приложение не требуется.</p>
<details>
<summary>Как работает WEB</summary>
<p>Веб-транспорт сохраняет штатное шифрование MTProto. Соединение похоже на посещение HTTPS-сайта. Доступны прямое подключение и работа через SOCKS5.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">AdGuard Home</div>
<h3>Свой DNS дома и в поездках</h3>
<p>Настрой фильтрацию рекламы и трекеров для телефона, компьютера и роутера. Для каждого устройства можно задать свои правила и исключения.</p>
<p>VPM установит AdGuard Home, настроит веб-панель и выдаст адрес DNS-over-HTTPS. Для частного DNS на Android можно дополнительно включить DNS-over-TLS.</p>
<details>
<summary>Фильтры и статистика</summary>
<p>В панели можно выбирать DNS-серверы, добавлять списки фильтрации и просматривать журнал запросов. DNS-фильтрация блокирует домены и не удаляет всю встроенную в контент рекламу.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="gallery">
<h2>Снаружи сайт. Внутри твой XRAY.</h2>
<p class="lead">Открой домен в браузере, и ты увидишь полноценный сайт. По тому же адресу могут работать твои подключения.</p>
<p>При установке 3X-UI и XRAY менеджер создаёт сайты с индивидуальным оформлением. Вот два примера из генератора проекта.</p>
<div class="vpm-grid block">
<button>
<img alt="Signalbay Operations" src="../assets/vpm-signal.png">
<span>Signalbay Operations　↗</span></button>
<button>
<img alt="Sundayline Studio" src="../assets/vpm-studio.png">
<span>Sundayline Studio　↗</span></button>
</div>
</div>
</div>
</section>
<section id="benefits">
<span id="included"></span>
<div class="wrap">
<div class="label">Возможности Premium</div>
<h2>Один VPS для нескольких задач</h2>
<div class="vpm-grid block">
<div class="box wide split">
<div>
<h3>Проверь свою комбинацию</h3>
<p>VPM распределяет порты и настраивает общий NGINX. Telegram Proxy и AdGuard Home работают и по отдельности, и вместе с другими приложениями.</p>
<p>В 3X-UI уже есть ядро Xray, поэтому на одном VPS нужно выбрать один из этих двух вариантов.</p>
</div>
<div>
<h3>Достаточно одного домена</h3>
<p>Создай поддомены в настройках DNS. Покупать отдельный домен для каждого приложения не нужно.</p>
<br>
<div id="choices">
</div>
<div id="combo" aria-live="polite">
</div>
</div>
</div>
<div class="box">
<div class="label">Центр обновлений</div>
<h3>Обновляй в удобное время</h3>
<p>Сравни установленные и доступные версии в одном окне. Выбери приложение, посмотри, что изменится, и подтверди обновление.</p>
<p>Обновление VPM не перезапускает работающие приложения. Самостоятельный XRAY обновляется вместе с геоданными, а для AdGuard Home менеджер проверяет последний стабильный выпуск и подпись программы.</p>
</div>
<div class="box">
<div class="label">Надёжность</div>
<h3>Если связь оборвалась</h3>
<p>При обновлении приложений VPM проверяет конфигурацию и работу служб. Если новая версия не запускается, предусмотрен возврат к прежнему состоянию.</p>
<p>Если сеанс прервался, снова открой VPM. Для поддерживаемых операций менеджер предложит локальное восстановление ещё до проверки подписки.</p>
</div>
<div class="box wide split" id="backup">
<div>
<div class="label">Резервное копирование</div>
<h3>Весь проект в одном архиве</h3>
<p>Сохрани сразу все установленные приложения, их версии, пользователей, подписки, настройки, сайты, ключи и сертификаты. Состав архива VPM определит сам.</p>
<p>При смене хостинга можно сохранить привычные домены и подключения, даже если у нового VPS другой IP-адрес.</p>
</div>
<div>
<div class="flow" id="transfer">
<div>
<i>▤</i>Твой VPS</div>
<b>→</b>
<div>
<i>▣</i>Архив VPM</div>
<b>→</b>
<div>
<i>▤</i>Новый VPS</div>
</div>
<details>
<summary>Как перенести проект</summary>
<p>Создай копию в VPM и скачай её с сервера. На новом VPS с той же версией Ubuntu и архитектурой amd64 активируй VPM. Направь прежние домены на новый IP, загрузи архив и запусти восстановление.</p>
<p>Восстановление полностью заменит состав приложений на целевом сервере. Архив не зашифрован и содержит закрытые ключи. Храни его в защищённом месте вне VPS.</p>
</details>
</div>
</div>
<div class="box wide split" id="settings">
<div>
<div class="label">Настройки VPS</div>
<h3>Сервер проще обслуживать</h3>
<p>Включи автоматические обновления безопасности Ubuntu и стабильной ветки NGINX. Выбери удобное время перезагрузки на случай, если она понадобится системе.</p>
<p>Обновления приложений останутся под твоим контролем.</p>
</div>
<div>
<details open>
<summary>Оптимизация сети</summary>
<p>VPM настраивает передачу данных для XHTTP и параметры NGINX. При установке прокси он может автоматически включить TCP BBR, если ядро его поддерживает и на сервере используются стандартные настройки CUBIC.</p>
</details>
<details>
<summary>Межсетевой экран UFW</summary>
<p>При установке приложений менеджер проверяет доступ по SSH и настраивает правила для нужных портов. Текущие правила можно посмотреть в меню.</p>
</details>
<details>
<summary>Файл подкачки Swap</summary>
<p>Если на бюджетном VPS мало оперативной памяти, из меню можно создать файл подкачки на 1 или 2 ГБ, изменить его размер или удалить.</p>
</details>
</div>
</div>
</div>
</div>
</section>
<section id="join">
<span id="start"></span>
<span id="requirements"></span>
<div class="wrap split top">
<div>
<div class="label">Первый запуск</div>
<h2>Как начать пользоваться Premium</h2>
<p class="lead">Подготовь чистый VPS с Ubuntu 24.04 или 26.04 LTS, архитектурой amd64, публичным IPv4 и доступом по SSH с правами root.</p>
<p>Для нескольких приложений достаточно одного домена с поддоменами. Укажи в записях A публичный IPv4 сервера. Для имён Telegram Proxy и AdGuard Home оставь по одной записи A без AAAA.</p>
<br>
<a class="link" href="https://xpromsx.github.io/3x-ui-auto-nginx/guides/vps-domain/">Как подготовить VPS и домен ↗</a>
</div>
<div class="steps">
<div class="step">
<h3>Оформи подписку</h3>
<p>После оплаты в <a class="link" href="https://web.tribute.tg/s/1fBI">Tribute</a> вступи в закрытую группу Telegram. Для работы с VPM оставайся в группе.</p>
</div>
<div class="step">
<h3>Открой VPM Assistant</h3>
<p>Запусти бота <a class="link" href="https://t.me/VPManagerApp">@VPManagerApp</a>, выбери язык и нажми «Установить на VPS» → «Скопировать команду».</p>
</div>
<div class="step">
<h3>Установи менеджер</h3>
<p>Подключись по SSH и выполни команду в Bash от имени root. Выбери язык интерфейса.</p>
</div>
<div class="step">
<h3>Активируй Premium</h3>
<p>Когда терминал запросит код, нажми в боте «Получить код активации» → «Скопировать код». Вставь код в терминал и нажми Enter. Ввод скрыт. Код действует 10 минут и подходит для одной активации.</p>
</div>
<div class="step">
<h3>Открой главное меню</h3>
<p>Выполни команду и выбери первое приложение. Этой же командой ты сможешь открыть VPM в следующий раз.</p>
<div class="code line">
<code>vpm</code>
<button class="link" id="copy">Скопировать</button>
</div>
</div>
</div>
</div>
</section>
<section id="faq">
<span id="community"></span>
<span id="roadmap"></span>
<div class="wrap split top">
<div>
<div class="label">FAQ</div>
<h2>Частые вопросы</h2>
<p>В закрытой группе Telegram тебя ждут авторские инструкции, материалы по CDN, помощь с настройкой и обсуждение будущих обновлений. Предлагай свои идеи и голосуй за новые функции.</p>
</div>
<div>
<details>
<summary>Чем Premium отличается от бесплатных проектов?</summary>
<p>Бесплатные проекты остаются доступны. Premium объединяет установку и обслуживание приложений, настройку VPS, обновления и резервное копирование в одном меню.</p>
</details>
<details>
<summary>Что выбрать, 3X-UI или XRAY?</summary>
<p>Для управления через браузер и большого выбора подключений подойдёт 3X-UI. Для компактной установки через терминал выбирай XRAY.</p>
</details>
<details>
<summary>Можно ли заменить 3X-UI на XRAY?</summary>
<p>Да. Сначала создай резервную копию, затем удали 3X-UI и установи XRAY. Другие приложения останутся. Автоматического переноса пользователей между этими двумя приложениями нет.</p>
</details>
<details>
<summary>Как перейти с VPM 1.x?</summary>
<p>Для версии 2.0 нужна чистая Ubuntu. Обновление поверх 1.x и импорт старых архивов не поддерживаются. До переустановки сохрани необходимые данные вне VPS.</p>
</details>
<details>
<summary>Что будет, если подписка закончится?</summary>
<p>Приложения продолжат работать, а настройки и данные останутся на VPS. Меню Premium и обновления через VPM будут недоступны. Для возврата продли подписку, вернись в группу и запусти vpm.</p>
</details>
<details>
<summary>Где искать помощь?</summary>
<p>Открой тему «Техническая поддержка» в закрытой группе Telegram. В теме «Инструкции и гайды» собраны практические руководства.</p>
</details>
</div>
</div>
</section>
<section class="end" id="subscription">
<div class="wrap">
<div class="logo" style="justify-content:center">
<span class="v"></span>VPM</div>
<h2>Одна подписка на весь Premium</h2>
<p>Все четыре приложения, новые продукты по мере выхода, ранний доступ к крупным обновлениям и поддержка в закрытом сообществе. В период беты можно подключить любое количество своих VPS.</p>
<a class="btn" href="https://web.tribute.tg/s/1fBI">Оформить подписку ↗</a>
<br>
<br>
<a class="link" href="https://t.me/tribute/app?startapp=s1fBI">Открыть Tribute в Telegram ↗</a>
<div class="caption">Стоимость и условия указаны в Tribute. VPS и домен оплачиваются отдельно.</div>
</div>
</section>
<dialog>
<button>Закрыть ×</button>
<img alt="Пример сайта">
</dialog>
</div>

!!! note "Авторство и использование материалов"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Копирование и распространение нашего материала разрешено на условиях GNU GPL-3.0-only с сохранением авторства и ссылки на оригинал.

    **Первоисточник:** [https://xpromsx.github.io/3x-ui-auto-nginx/premium/](https://xpromsx.github.io/3x-ui-auto-nginx/premium/)

    [Условия использования материалов](../terms.md)
