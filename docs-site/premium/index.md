---
title: "VPS Premium Manager (VPM)"
description: "Управляй прокси и DNS на одном VPS. Выбирай подключения для каждого клиента XRAY, выдавай личные ссылки Telegram и обновляй приложения из одного меню."
hide:
  - tags
  - navigation
  - toc
tags:
  - VPM
---

<div class="vpm2">
<div class="hero">
<canvas aria-hidden="true">
</canvas>
<div class="wrap split">
<div>
<h1 class="label">
<span class="crown" aria-hidden="true"></span>VPS Premium Manager</h1>
<div class="slogan">Твой VPS<br><em>в одном меню</em></div>
<p class="lead">Установи прокси для сайтов и Telegram, добавь личный DNS. VPM настроит Nginx и HTTPS. Управляй доступом, обновляй приложения по отдельности и переноси их вместе на другой VPS.</p>
<p class="vpm-requires">В подписку входят обновления и помощь в закрытой группе. Цена указана в Tribute. Чистый VPS с Ubuntu 24.04 или 26.04 amd64 и домен оплачиваются отдельно.</p>
<div class="actions">
<a class="btn" href="https://web.tribute.tg/s/1fBI">Оформить подписку ↗</a>
<button type="button" class="link try" data-demo="0">Открыть демо ↗</button>
</div>
<div class="jump">
<a href="#compare">Сравнить с AUTO</a>
<a href="guide/setup.md">Установить VPM</a>
<a href="#apps">Приложения</a>
<a href="guide/index.md">Руководство</a>
</div>
</div>
<div class="fit">
<div id="demo">
<div class="demo-task">
<label for="task">Демо</label>
<select id="task">
<option value="">Выбери задачу</option>
<option value="start">Настроить прокси XRAY</option>
<option value="domains">Сменить домен 3X-UI</option>
<option value="family">Лимиты Telegram</option>
<option value="sites">Обновить сайты</option>
<option value="move">Переехать на новый VPS</option>
<option value="exit">Сменить страну выхода</option>
</select>
</div>
<div class="profiles" id="servers"></div>
<div class="demo-hint" id="demoHint">В демо показана часть меню. У каждой вкладки свой VPS. Выбери пункт или нажми его номер.</div>
<div class="term">
<div class="bar">Демо · Без доступа к VPS</div>
<div class="screen" id="screen" tabindex="0" aria-live="polite">VPS PREMIUM MANAGER<br>3X-UI · XRAY · Telegram Proxy · AdGuard Home</div>
</div>
<div class="demo-tools"><a class="link" id="demoGuide" target="_self" href="guide/index.md">Инструкция ↗</a><button id="resetDemo">Сбросить</button><button id="expandDemo">Развернуть ⤢</button></div>
</div>
<dialog id="demoModal" aria-label="VPM"></dialog>
</div>
</div>
</div>
<div class="wrap highlights">
<a data-xray href="#xray"><span>Настрой каждое устройство отдельно<small>На телефоне оставь REALITY и XHTTP, на роутере только REALITY.</small></span></a>
<a href="#telegram"><span>Подключи семью к Telegram<small>Выдай каждому личную ссылку и задай лимит трафика.</small></span></a>
<a href="guide/transfer.md#auto"><span>Перенеси клиентов из AUTO NGINX<small>Сохрани домен панели, чтобы не раздавать ссылки заново.</small></span></a>
<a href="#cascade"><span>Смени страну выхода<small>Замени второй VPS сразу для всех устройств.</small></span></a>
<a href="#updates"><span>Обнови только то, что нужно<small>Выбери приложение или замени сайты без переустановки.</small></span></a>
</div>
<section id="compare">
<div class="wrap">
<div class="label">3X-UI AUTO NGINX · VPS Premium Manager</div>
<h2>Что даёт VPM по сравнению с AUTO</h2>
<p class="lead">Для прокси с панелью 3X-UI достаточно бесплатного AUTO NGINX. Выбирай VPM, если хочешь из одного меню управлять доступом, обновлять приложения по отдельности и переносить их вместе.</p>
<div class="compare">
<div><strong>3X-UI AUTO NGINX</strong><strong>VPS Premium Manager</strong></div>
<div><span>Панель 3X-UI со встроенным Xray</span><span>Выбирай между 3X-UI и XRAY без панели. Telegram Proxy и AdGuard Home работают с любым из них и отдельно.</span></div>
<div><span>Telegram Web Proxy Manager открывается отдельно</span><span>В одном меню выдай каждому личную ссылку Telegram, посмотри расход и задай лимиты трафика и IP.</span></div>
<div><span>Каскад с 3X-UI на обоих серверах</span><span>Можно использовать и XRAY без панели. Смени выходной VPS сразу для всех устройств, сохранив их настройки.</span></div>
<div><span>С версии 3.4.0 панель и Xray обновляются через 3X-UI</span><span>В Центре обновлений сравни версии приложений, обнови нужное или замени только сайты. Сам VPM обновляется без перезапуска приложений.</span></div>
<div><span>Копия AUTO NGINX и его компонентов</span><span>Перенеси все приложения VPM, клиентов, ключи, сайты и сертификаты одним архивом на ту же версию Ubuntu.</span></div>
<div><span>Перенос клиентов в новую установку AUTO NGINX</span><span>Проверь архив AUTO до смены DNS. Перенеси клиентов при установке 3X-UI в VPM, даже если меняешь Ubuntu 24.04 на 26.04 или наоборот.</span></div>
</div>
<p class="lead">Уже пользуешься AUTO NGINX 3.1.0 или новее? Создай резервную копию, установи VPM на чистую Ubuntu и выбери архив при установке 3X-UI.</p>
<div class="move-actions">
<a class="link" href="guide/transfer.md">Как перейти и сохранить ссылки ↗</a>
<button type="button" class="link try" data-demo="6" data-check>Проверить копию в демо ↗</button>
</div>
<p>В подписку входят помощь в закрытой группе Telegram, авторские инструкции и участие в выборе новых функций.</p>
<a class="btn" href="https://web.tribute.tg/s/1fBI">Оформить подписку ↗</a>
</div>
</section>
<section id="apps">
<span id="foundations"></span>
<span id="profiles"></span>
<div class="wrap">
<div class="label">Приложения Premium</div>
<h2>Что запустить на своём VPS?</h2>
<p>Для прокси выбери 3X-UI с веб-панелью или XRAY с управлением через терминал. Telegram Proxy и AdGuard Home можно добавить к любому из них или использовать отдельно.</p>
<div id="xray"></div>
<div class="tabs" id="tabs">
</div>
<div class="box split app-panel">
<div>
<div class="label">3X-UI</div>
<h3>Свой прокси для семьи и друзей</h3>
<p>Создай два поддомена на одном домене и выбери нужные подключения. VPM настроит панель, Xray, сайты, NGINX и HTTPS. Базовый набор включает VLESS REALITY Vision и VLESS XHTTP.</p>
<p>При установке VPM может создать первого клиента и показать ссылку или QR-код подписки. Уже есть пользователи? <a class="link" href="guide/transfer.md">Перенеси их из резервной копии ↗</a></p>
<p>В веб-панели 3X-UI <a class="link" href="guide/3x-ui.md#clients">управляй клиентами ↗</a>, выдавай ссылки и отключай доступ. После входа можно проверить скорость и маршрут соединения.</p>
<p>В VPM меняй домены и обновляй панель и Xray. При установке можно направить трафик к российским сайтам через Cloudflare WARP.</p>
<details>
<summary>Дополнительные подключения</summary>
<p>При установке можно добавить Hysteria2, AmneziaWG 3.1, пару VLESS WebSocket и Trojan gRPC, а также XHTTP для CDN. Для AmneziaWG создай отдельного клиента. Настрой и включи CDN в панели. <a class="link" href="guide/transfer.md#reinstall">Как изменить набор при переустановке панели ↗</a></p>
</details>
<div class="move-actions">
<button type="button" class="link try" data-demo="1">Открыть в демо ↗</button>
<a class="link" href="guide/3x-ui.md#install">Инструкция ↗</a>
</div>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">XRAY · VPM 2.9</div>
<h3>Личный доступ без веб-панели</h3>
<p>Выдай каждому устройству свою подписку или QR-код. В карточке клиента видно, пользуется ли он прокси сейчас и сколько данных получил и отправил с запуска Xray.</p>
<p>Если ссылка попала к посторонним, перевыпусти ключи одного клиента. У остальных ссылки останутся прежними.</p>
<p>Для REALITY Vision или XHTTP хватит одного адреса. Если выберешь оба варианта, создай два поддомена на одном домене. VPM подготовит сайты, NGINX и сертификаты.</p>
<details>
<summary>Управление через терминал</summary>
<p>Найди клиента по части имени. В его карточке можно сменить имя, выбрать REALITY, XHTTP или оба подключения и временно закрыть доступ. <a href="guide/xray.md#clients" class="link">Как управлять клиентами ↗</a></p>
</details>
<details>
<summary>Статистика, проверка связи и маршруты</summary>
<p><a href="guide/xray.md#stats" class="link">Посмотри трафик</a> всех клиентов или одного. Если связь пропала, <a href="guide/xray.md#check" class="link">проверь сертификаты, подписки и передачу данных</a> прямо с VPS. В <a href="guide/xray.md#routing" class="link">маршрутизации</a> можно отдельно настроить доступ к российским ресурсам и BitTorrent.</p>
</details>
<div class="move-actions">
<button type="button" class="link try" id="tryXray" data-demo="2" data-clients>Открыть клиентов XRAY в демо ↗</button>
<a class="link" href="guide/xray.md#install">Инструкция ↗</a>
</div>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">Telegram Proxy</div>
<h3>Один домен для сайта и Telegram</h3>
<p>В браузере откроется сайт. В Telegram личная ссылка подключит тебя к WEB-прокси через HTTPS. На телефоне достаточно самого Telegram.</p>
<p>Можно начать с одного Telegram Proxy. VPM установит Telemt, настроит Nginx и сертификат, проверит подключение и покажет первую ссылку. Остальных клиентов добавишь в том же меню.</p>
<details>
<summary>Как работает WEB</summary>
<p>Веб-транспорт сохраняет штатное шифрование MTProto. Соединение похоже на посещение HTTPS-сайта. Доступны прямое подключение и работа через SOCKS5.</p>
</details>
<div class="move-actions">
<button type="button" class="link try" data-demo="3" data-telegram>Попробовать Telegram Proxy ↗</button>
<a class="link" href="guide/telegram.md#clients">Инструкция ↗</a>
</div>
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
<div class="move-actions">
<button type="button" class="link try" data-demo="4">Открыть в демо ↗</button>
<a class="link" href="guide/adguard.md#install">Инструкция ↗</a>
</div>
</div>
<div class="show" hidden>
</div>
</div>
<div class="gallery" id="sites">
<div class="split">
<div>
<div class="label">Генератор сайтов VPM</div>
<h2>Свой сайт на каждом домене прокси</h2>
<p class="lead">Сразу после установки прокси по его адресу в браузере откроется готовый сайт со статьями и иллюстрациями. Если у приложения два домена, VPM создаст два сайта с разным дизайном.</p>
<div class="jump"><a class="link" href="#updates">Как обновить сайты без переустановки ↓</a></div>
</div>
<div class="site-count">
<p><strong>19 584</strong> сочетания названий, цветов, иллюстраций и текстов</p>
<div class="line">3X-UI и XRAY<b>5 184</b></div>
<div class="line">Telegram Proxy<b>14 400</b></div>
</div>
</div>
<div class="vpm-grid block">
<button type="button" aria-label="Увеличить пример Signalbay Operations">
<img loading="lazy" alt="Главная страница Signalbay Operations" src="../assets/vpm-signal.png">
<span>Signalbay Operations　⤢</span></button>
<button type="button" aria-label="Увеличить пример Sundayline Studio">
<img loading="lazy" alt="Главная страница Sundayline Studio" src="../assets/vpm-studio.png">
<span>Sundayline Studio　⤢</span></button>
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
<h3>Какие приложения совместимы?</h3>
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
<div class="box wide split" id="telegram">
<div>
<div class="label">Telegram Proxy</div>
<h3>У каждого своя ссылка</h3>
<p>Дай близким доступ к Telegram через свой VPS. Создай до 32 профилей с личными ссылками и QR-кодами. Для каждого можно посмотреть расход, задать объём трафика и ограничить число одновременных IP.</p>
<p>Кто-то переслал ссылку в общий чат? Смени ключ только у этого клиента. Остальным ничего менять не придётся.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="3" data-telegram>Открыть менеджер в демо ↗</button>
<a class="link" href="guide/telegram.md">Инструкция ↗</a>
</div>
</div>
<div>
<div class="label">Выбери клиента в демо</div>
<div id="clientPreview"></div>
<div class="caption">Попробуй изменить лимит. Результат появится здесь.</div>
</div>
</div>
<div class="box wide split" id="cascade">
<div>
<div class="label">Каскады</div>
<h3>Два VPS, одна панель</h3>
<p>Оставь 3X-UI на входном сервере, а на выходном установи XRAY с REALITY. Например, российские сайты можно открывать напрямую через VPS в России, остальные через VPS в Германии.</p>
<p>Решил сменить страну? Создай ключ на новом выходном VPS и замени выход в меню «Каскады» на входном сервере. У пользователей останутся прежние профили.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="7">Подключить каскад в демо ↗</button>
<a class="link" href="guide/cascade.md#connect">Инструкция ↗</a>
</div>
</div>
<div class="route-map">
<div class="route-node">01　Входной VPS · Россия</div>
<div class="route-branch">↳　Российские сайты</div>
<div class="route-node">02　Выходной VPS · Германия</div>
<div class="route-branch">↳　Остальные сайты</div>
</div>
</div>
<div class="box" id="updates">
<div class="label">Центр обновлений</div>
<h3>Новые сайты без переустановки</h3>
<p>Когда в VPM появятся новые сайты, их можно установить через Центр обновлений. Выбери приложение и проверь, какие домены и настройки затронет обновление. Ты сам решаешь, когда его применить.</p>
<p>Если меняются только сайты, приложения продолжают работать, а ссылки остаются прежними. Для 3X-UI менеджер отдельно проверит версии панели и ядра Xray и предложит обновить устаревшие компоненты.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="5">Обновить сайты в демо ↗</button>
<a class="link" href="guide/updates.md#sites">Как это работает ↗</a>
</div>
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
<div class="move-actions">
<button type="button" class="link try" data-demo="6">Создать копию в демо ↗</button>
<a class="link" href="guide/backup.md#create">Инструкция ↗</a>
</div>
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
<p>Скачай копию на компьютер. На новом VPS с той же версией Ubuntu amd64 активируй VPM, загрузи архив и проверь его в списке. Затем переключи DNS, восстанови приложения и проверь прежние подключения.</p>
<p>Восстановление полностью заменит состав приложений на целевом сервере. Архив не зашифрован и содержит закрытые ключи. Храни его в защищённом месте вне VPS.</p>
<a class="link" href="guide/backup.md#migrate">Инструкция по переезду ↗</a>
</details>
</div>
</div>
<div class="box wide split" id="settings">
<div>
<div class="label">Настройки VPS</div>
<h3>Обновления Ubuntu и Nginx</h3>
<p>Выбери время перезагрузки на случай, если она понадобится. VPM настроит установку исправлений безопасности, стабильных обновлений Ubuntu и Nginx Stable. Если подключена Ubuntu Pro, доступны и исправления ESM.</p>
<p>Обновления приложений останутся под твоим контролем.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="8">Посмотреть настройки ↗</button>
<a class="link" href="guide/settings.md#automatic">Инструкция ↗</a>
</div>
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
<p>Для нескольких приложений достаточно одного домена с поддоменами. Укажи в записях A публичный IPv4 сервера. Если используешь IPv6, укажи AAAA с действующим IPv6 этого VPS.</p>
<br>
<div class="move-actions">
<a class="link" href="guide/first.md">Свой прокси через XRAY с нуля ↗</a>
<a class="link" href="../guides/vps-domain.md">Как подготовить VPS и домен ↗</a>
</div>
<p class="test-note"><strong>Сомневаешься в выборе нового VPS?</strong> Проверь прокси-подключение бесплатно с VPM TEST. <a class="link" href="guide/setup.md#test">Как проверить ↗</a></p>
</div>
<div class="steps">
<div class="step">
<h3>Оформи подписку</h3>
<p>После оплаты в <a class="link" href="https://web.tribute.tg/s/1fBI">Tribute</a> вступи в закрытую группу Telegram. Для работы с VPM оставайся в группе.</p>
<a class="link" href="guide/troubleshooting.md#payment">Оплатил, но доступа нет ↗</a>
</div>
<div class="step">
<h3>Открой VPM Assistant</h3>
<p>Запусти бота <a class="link" href="https://t.me/VPManagerApp">@VPManagerApp</a>, выбери язык и нажми «🚀 Установить или обновить» → «📋 Скопировать команду».</p>
</div>
<div class="step">
<h3>Установи менеджер</h3>
<p>Подключись по SSH и выполни команду в Bash от имени root. Выбери язык интерфейса.</p>
</div>
<div class="step">
<h3>Активируй Premium</h3>
<p>Когда терминал запросит код, нажми в боте «🔑 Получить код активации» → «📋 Скопировать код». Вставь код в терминал и нажми Enter. Ввод скрыт. Код действует 5 минут и подходит для одной активации.</p>
</div>
<div class="step">
<h3>Открой главное меню</h3>
<p>Выполни команду и выбери первое приложение. Этой же командой ты сможешь открыть VPM в следующий раз.</p>
<div class="code line">
<code>vpm</code>
<button class="link" id="copy">Скопировать</button>
</div>
<a class="link" href="guide/setup.md#choose-apps">Выбрать приложение ↗</a>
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
<p>В закрытой группе можно задать вопрос разработчику, обсудить настройку сервера и предложить новую функцию.</p>
<p><a class="link" href="guide/faq.md">Все вопросы о VPM ↗</a></p>
</div>
<div>
<details>
<summary>Нужно ли заново выдавать ссылки после перехода с AUTO NGINX?</summary>
<p>Если домен панели прежний и ведёт на новый VPS, достаточно обновить подписку на устройстве. При смене домена панели нужны новые ссылки. <a class="link" href="guide/transfer.md#verify">Как проверить результат ↗</a></p>
</details>
<details>
<summary>Чем Premium отличается от бесплатных проектов?</summary>
<p>В одном меню доступны четыре приложения, настройка каскадов, обновления по компонентам и общий архив. <a class="link" href="#compare">Сравнить возможности ↑</a></p>
</details>
<details>
<summary>Мне нужен только Telegram. Можно обойтись без панели?</summary>
<p>Да. Установи Telegram Proxy на одном домене. Добавлять клиентов, менять ключи и настраивать лимиты можно прямо в VPM. <a class="link" href="guide/telegram.md#install">Начать установку ↗</a></p>
</details>
<details>
<summary>Что выбрать, 3X-UI или XRAY?</summary>
<p>Выбери 3X-UI для управления в браузере и большего выбора подключений. Для REALITY и XHTTP без веб-панели подойдёт XRAY. <a class="link" href="guide/xray.md#clients">Как выдать личный доступ ↗</a></p>
</details>
<details>
<summary>Можно ли заменить 3X-UI на XRAY?</summary>
<p>Да. Сначала создай резервную копию, затем удали 3X-UI и установи XRAY. Другие приложения останутся. Автоматического переноса пользователей между этими двумя приложениями нет.</p>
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
<h2>Одна подписка на четыре приложения</h2>
<p>На одном VPS выбери 3X-UI или XRAY. Telegram Proxy и AdGuard Home можно добавить к любому из них или установить отдельно. В подписку входят обновления, инструкции и помощь в закрытой группе Telegram.</p>
<a class="btn" href="https://web.tribute.tg/s/1fBI">Оформить подписку ↗</a>
<br>
<br>
<a class="link" href="https://t.me/tribute/app?startapp=s1fBI">Открыть Tribute в Telegram ↗</a>
<div class="caption">Стоимость и условия указаны в Tribute. VPS и домен оплачиваются отдельно.</div>
<div class="jump paid-links">
<a href="guide/setup.md#activate">Уже оплатил? Активируй VPM ↗</a>
<a href="guide/troubleshooting.md#payment">Нет доступа после оплаты ↗</a>
</div>
</div>
</section>
<dialog>
<button>Закрыть ×</button>
<img alt="Пример сайта">
</dialog>
<vpm-init></vpm-init>
</div>

!!! note "Авторство и использование материалов"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Копирование и распространение нашего материала разрешено на условиях GNU GPL-3.0-only с сохранением авторства и ссылки на оригинал.

    **Первоисточник:** [https://xpromsx.github.io/3x-ui-auto-nginx/premium/](https://xpromsx.github.io/3x-ui-auto-nginx/premium/)

    [Условия использования материалов](../terms.md)
