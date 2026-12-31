---
title: "Установка 3x-ui и Xray на VPS"
description: "Бесплатный установщик собственного прокси-сервера на Ubuntu и Debian: панель 3x-ui, Xray, nginx, HTTPS, VLESS REALITY, XHTTP и Hysteria2."
hide:
  - tags
  - navigation
  - toc
tags:
  - AUTO
---

<div class="landing-hero" markdown>

<section class="landing-intro" markdown>

<div class="landing-art" aria-hidden="true">
  <img src="assets/auto-stack.png" width="768" height="768" alt="" fetchpriority="high">
</div>

<div class="landing-intro-copy" markdown>

<p class="landing-eyebrow">3X-UI AUTO NGINX · Открытый код</p>

# Свой прокси *на VPS*

AUTO бесплатно настроит 3X-UI, Xray, Nginx и HTTPS. Выбери в панели способы подключения и выдай каждому свою ссылку на подписку.

</div>

[Установить AUTO →](start.md){ .md-button .md-button--primary }
[Обслуживание](guides/update.md){ .md-button }
[Инструкции](guides/index.md){ .md-button }

<div class="landing-setup" markdown="span">
  <a href="guides/vps-domain.md">
    <span class="landing-hub-mark" aria-hidden="true">:lucide-book-open:</span>
    <span class="landing-hub-copy"><strong>Как подготовить VPS и домен</strong><small>Ubuntu 24.04/26.04 LTS или Debian 13 · amd64</small><small>Достаточно одного домена</small></span>
    <span class="landing-next" aria-hidden="true">:lucide-chevron-right:</span>
  </a>
  <a class="setup-hosting" href="beget/index.md">
    <span class="landing-hub-mark" aria-hidden="true">:lucide-server:</span>
    Выбрать VPS в России<span class="landing-next" aria-hidden="true">:lucide-arrow-right:</span>
  </a>
</div>

</section>

<section class="landing-vpm" aria-label="VPS Premium Manager" markdown>
  <div class="landing-vpm-heading" markdown="span">
    <a href="premium/index.md"><span class="landing-hub-mark" aria-hidden="true">:lucide-crown:</span><strong>VPS Premium Manager</strong><span class="landing-next" aria-hidden="true">:lucide-arrow-right:</span></a>
  </div>
  <p>Управляй 3X-UI, Xray, Telegram Proxy и личным DNS из одного меню. Обновляй приложения по отдельности и переноси их на другой VPS одним архивом.</p>
  <div class="landing-vpm-actions" markdown="span">
    <a class="landing-demo" href="premium/index.md#demo"><span aria-hidden="true">:lucide-play:</span>Открыть демо</a>
    <a href="premium/index.md#compare">Сравнить с AUTO<span class="landing-next" aria-hidden="true">:lucide-chevron-right:</span></a>
  </div>
  <nav class="vpm-routes" aria-label="Инструкции VPM" markdown="span">
      <a href="premium/guide/setup.md"><span aria-hidden="true">:lucide-server:</span>Установить VPM<span class="landing-next" aria-hidden="true">:lucide-chevron-right:</span></a>
      <a href="premium/guide/transfer.md#auto"><span aria-hidden="true">:lucide-arrow-right-left:</span>Перейти с AUTO<span class="landing-next" aria-hidden="true">:lucide-chevron-right:</span></a>
      <a href="premium/guide/index.md"><span aria-hidden="true">:lucide-book-open:</span>Руководство VPM<span class="landing-next" aria-hidden="true">:lucide-chevron-right:</span></a>
  </nav>
</section>

<aside markdown class="landing-hub" aria-label="Сообщество, хостинг и поддержка">
  <div class="landing-hub-items" markdown="span">
    <a class="vps-choice" href="beget/index.md">
      <span class="vps-rack" aria-hidden="true"><i></i><i></i><i></i></span>
      <span class="vps-choice-copy"><strong>VPS в России</strong><small><span>Beget на AMD EPYC</span> <span>HSVDS от 205,92 ₽/мес.</span></small></span>
      <span class="vps-choice-action">Выбрать VPS<span aria-hidden="true">→</span></span>
    </a>
    <a class="landing-hub-card" href="https://t.me/promsdev" target="_blank" rel="noopener noreferrer">
      <span class="landing-hub-mark" aria-hidden="true">:lucide-send:</span>
      <span class="landing-hub-copy"><strong>Telegram проекта</strong><small>Новости, релизы и обсуждения</small></span>
      <span class="landing-hub-arrow" aria-hidden="true">↗</span>
    </a>
    <a class="landing-hub-card" href="support/">
      <span class="landing-hub-mark" aria-hidden="true">:lucide-heart:</span>
      <span class="landing-hub-copy"><strong>Поддержать разработку</strong><small>Проект бесплатный. Поддержка добровольная</small></span>
      <span class="landing-hub-arrow" aria-hidden="true">→</span>
    </a>
  </div>
</aside>

</div>

## Возможности AUTO NGINX {#capabilities}

<nav class="landing-capabilities" aria-label="Возможности AUTO NGINX" markdown="span">
  <a href="#vps-security">
    <span aria-hidden="true">:lucide-shield-check:</span>
    <span><strong>Защита VPS</strong><small>При установке включи защиту SSH, шифрованный DNS сервера и автообновления безопасности.</small></span>
    <span aria-hidden="true">:lucide-arrow-up-right:</span>
  </a>
  <a href="#personal-dns">
    <span aria-hidden="true">:lucide-shield:</span>
    <span><strong>Личный DNS</strong><small>Настрой фильтрацию рекламы в AdGuard Home и подключи устройства по зашифрованному каналу.</small></span>
    <span aria-hidden="true">:lucide-arrow-up-right:</span>
  </a>
  <a href="#client-transfer">
    <span aria-hidden="true">:lucide-archive:</span>
    <span><strong>Резервные копии и переезд</strong><small>Восстанови весь проект на другом VPS или перенеси только клиентов в новую установку.</small></span>
    <span aria-hidden="true">:lucide-arrow-up-right:</span>
  </a>
  <a href="#cascade">
    <span aria-hidden="true">:lucide-git-branch:</span>
    <span><strong>Каскад из двух VPS</strong><small>Подключайся к одному серверу, а выходи в интернет через другой, например в другой стране.</small></span>
    <span aria-hidden="true">:lucide-arrow-up-right:</span>
  </a>
  <a href="guides/telegram-web-proxy.md">
    <span aria-hidden="true">:lucide-send:</span>
    <span><strong>Telegram через HTTPS</strong><small>Запусти Telemt и сайт на одном домене. Для прокси можно использовать уже настроенный каскад.</small></span>
    <span aria-hidden="true">:lucide-arrow-up-right:</span>
  </a>
  <a href="#project-update">
    <span aria-hidden="true">:lucide-refresh-cw:</span>
    <span><strong>Обслуживание сервера</strong><small>Меняй домены, создавай резервные копии и обновляй панель 3X-UI и ядро Xray по отдельности.</small></span>
    <span aria-hidden="true">:lucide-arrow-up-right:</span>
  </a>
</nav>

## Два бесплатных проекта для VPS {#choose-project}

<div class="project-pair">
  <div class="project-option">
    <div class="project-view panel-view" aria-hidden="true"><span><i></i><i></i><i></i></span></div>
    <div class="project-info">
      <small>Веб-панель</small>
      <h3>3X-UI AUTO NGINX</h3>
      <p>Управляй клиентами и маршрутами в браузере. Панель поддерживает REALITY, XHTTP и Hysteria2. Настройки и клиентов можно сохранить в резервной копии.</p>
      <a href="start.md">Установить AUTO NGINX <span aria-hidden="true">→</span></a>
    </div>
  </div>
  <div class="project-option">
    <div class="project-view shell-view" aria-hidden="true"><span><i></i><i></i><i></i></span></div>
    <div class="project-info">
      <small>Терминал</small>
      <h3>XRAY AUTO LITE</h3>
      <p>Управляй Xray-core и Nginx без веб-панели. Выбирай один или два домена, выдавай подписки REALITY Vision и XHTTP, обновляй LITE без переустановки.</p>
      <a href="guides/xray-auto-lite.md">Подробнее о LITE <span aria-hidden="true">→</span></a>
    </div>
  </div>
</div>

[Сравнить возможности проектов →](guides/xray-auto-lite.md#compare-projects){ .compare-projects }

<section class="vpm-feature" id="premium-manager">
  <div>
    <strong class="vpm-wordmark">VPS PREMIUM MANAGER</strong>
    <h2>Прокси, Telegram и DNS в одном меню</h2>
    <p>Выбери 3X-UI с веб-панелью или XRAY с управлением через терминал. Выдавай личные ссылки, меняй выходной сервер для всех устройств и обновляй приложения из одного меню.</p>
    <p>Переходишь с AUTO NGINX? Перенеси клиентов из копии и направь домен панели на новый VPS. Пользователям останется обновить подписки.</p>
    <div class="vpm-links">
      <a href="premium/index.md#demo" class="vpm-action">Попробовать в демо →</a>
      <a href="premium/guide/transfer.md" class="vpm-move">Как перенести клиентов →</a>
    </div>
    <a class="vpm-test-mini" href="https://t.me/VPManagerApp">
      <span><strong>Проверь подключение к новому VPS</strong><small>Бесплатный тест до установки VPM.</small></span>
      <b>Проверить VPS ↗</b>
    </a>
  </div>
  <div class="vpm-sample">
    <div><b>› vpm</b><span>Выбери раздел</span></div>
    <details name="vpm-tour">
      <summary>Каскады</summary>
      <p>Замени выходной сервер для всех пользователей. Менять настройки на каждом устройстве не придётся.</p>
    </details>
    <details name="vpm-tour" open>
      <summary>Клиенты XRAY</summary>
      <p>Найди клиента по имени, выбери REALITY, XHTTP или оба подключения. Если ссылка попала к посторонним, замени ключи только у этого клиента.</p>
      <a href="premium/index.md#xray">Открыть карточку клиента →</a>
    </details>
    <details name="vpm-tour">
      <summary>Telegram Proxy</summary>
      <p>Выдай каждому свою ссылку, задай лимиты и смотри расход трафика.</p>
      <a href="premium/index.md#telegram">Попробовать в демо →</a>
    </details>
    <details name="vpm-tour">
      <summary>Центр обновлений</summary>
      <p>Обновляй приложения, правила Nginx и сайты без переустановки. Сам VPM обновляется без перезапуска приложений.</p>
    </details>
    <details name="vpm-tour">
      <summary>Резервная копия</summary>
      <p>Один архив для всех установленных приложений. Перенеси настройки, клиентов и подписки на другой VPS.</p>
    </details>
    <details name="vpm-tour">
      <summary>Настройки VPS</summary>
      <p>Включи обновления безопасности Ubuntu и стабильной ветки NGINX. Выбери время перезагрузки.</p>
    </details>
  </div>
</section>

<section class="auto-chapter" markdown>

<div class="chapter-title" markdown>

## Расширенная безопасность VPS {#vps-security}

<small class="landing-section-note">Необязательная настройка · Рекомендована при первом запуске</small>

</div>

<div class="chapter-copy" markdown>

Арендовать VPS легко. Сложнее разобраться, как защитить вход по SSH, куда уходят DNS-запросы, какие обновления нужно ставить и почему после обновления ядра может понадобиться перезагрузка. Мы включили эти задачи в установщик, чтобы новичку не пришлось собирать защиту из десятка разрозненных инструкций.

**При выборе расширенной безопасности установщик:**

- Настраивает **Fail2ban**, чтобы ограничивать многочисленные неудачные попытки входа по SSH с учётом реального порта сервера.
- Настраивает **шифрованный DNS самого VPS** через DNS-over-TLS (DoT), чтобы защищать запросы сервера при передаче по сети.
- Включает **автоматическую установку обновлений безопасности** из репозиториев ОС. Так сервер может получать исправления для nginx, системных пакетов и ядра Linux без ежедневной ручной проверки.
- Настраивает **ночную перезагрузку после обновлений**, чтобы новое ядро и системные исправления начинали работать без ручного вмешательства.

**Для чего нужны автообновления на практике.** 19 и 20 ноября 2026 года Canonical выпустила [исправления nginx](https://ubuntu.com/security/notices/USN-9159-1) и [дополнительный пакет обновлений](https://ubuntu.com/security/notices/USN-9182-1) для Ubuntu 24.04 и 26.04. Среди исправленных проблем были ошибки обработки запросов и TLS-соединений. А 18 ноября Ubuntu исправила [уязвимость needrestart](https://ubuntu.com/security/notices/USN-9151-1), позволявшую локально повысить привилегии. Установленный нами механизм обновления безопасности получает такие исправления из репозиториев Ubuntu по расписанию.

**Всё уже настроено:** обновление списков пакетов в **02:30**, установка обновлений безопасности в **02:50**, перезагрузка при необходимости в **04:38** по времени VPS. Это включает исправления nginx, системных библиотек и ядра, публикуемые в репозиториях безопасности ОС. Перезагрузка прерывает активные соединения на время запуска сервера.

Проект также настраивает минимальный размер таблицы отслеживания соединений (conntrack) с учётом оперативной памяти и ограничивает интенсивные HTTP-запросы к управляемым сайтам-прикрытиям. Эти меры не требуют отдельной настройки пользователем.

Также мы защищаем SSH-доступ при настройке firewall, размещаем панель и подписки за HTTPS и nginx, оставляя служебные порты недоступными напрямую. **Рекомендуем входить на сервер по SSH-ключу вместо пароля.** В отдельной инструкции показано, как настроить ключ через Termius или PowerShell в Windows 11.

[Всё о защите VPS](guides/security.md){ .md-button }
[Настроить SSH-ключ](guides/ssh-keys.md){ .md-button }

</div>

</section>

<section class="auto-chapter" markdown>

<div class="chapter-title" markdown>

## Защита и личный DNS {#personal-dns}

</div>

<div class="chapter-copy" markdown>

Когда ты открываешь сайт, устройство сначала обращается к DNS-серверу, чтобы узнать его IP-адрес. Такие запросы могут раскрывать список посещаемых доменов, а настройки обычного DNS-сервера могут включать нежелательную фильтрацию. В проекте предусмотрены **два разных уровня DNS-защиты**.

<div class="grid cards landing-two-columns" markdown>

-   **1. DNS самого VPS**

    При включённой расширенной безопасности сервер отправляет глобальные DNS-запросы через DoT. Это защищает их от просмотра и подмены по пути к DNS-провайдеру.

-   **2. Твой AdGuard Home**

    Установщик создаёт личный DNS-сервер с веб-панелью. Выбирай списки фильтрации, смотри запросы устройств, блокируй рекламу и отслеживающие домены.

</div>

Для устройств мы настраиваем **DNS-over-HTTPS (DoH)** через HTTPS-домен твоего сервера. Новые установки получают случайный путь DoH. При желании можно настроить индивидуальные ClientID для разных устройств. На Android можно дополнительно использовать **«Частный DNS» через DoT** с собственным доменом. Пошаговые настройки и различия DoH и DoT разобраны в отдельном руководстве.

[Подробная настройка личного DNS](guides/dns.md){ .md-button }
[Настроить ClientID (необязательно)](guides/dns.md#doh-clientid){ .md-button }

</div>

</section>

<section class="auto-chapter" markdown>

<div class="chapter-title" markdown>

## Резервная копия и перенос клиентов {#client-transfer}

</div>

<div class="chapter-copy" markdown>

**Перенести весь проект AUTO NGINX.** Восстанови Backup v3 на VPS с той же версией ОС и архитектурой. Направь домены на новый IP. В архиве сохраняются настройки проекта, клиенты и сертификаты.

**Сохранить только клиентов.** В новой установке AUTO NGINX выбери **«Восстановить клиентов и подписки»**. Вернутся прежние пути RAW и JSON. Сохрани домен панели и обнови DNS, чтобы пользователям было достаточно обновить подписки. При смене домена выдай новые ссылки.

Если [переходишь в Premium](premium/guide/transfer.md), выбери архив во время установки 3X-UI в VPM.

[Полный Backup и Restore на другом VPS](guides/backup.md){ .md-button }
[Перенос клиентов и подписок](guides/backup.md#import-clients){ .md-button }
[Переход с 2.x на новую версию](guides/update.md#client-reinstall){ .md-button }

</div>

</section>

<section class="auto-chapter" markdown>

<div class="chapter-title" markdown>

## Как обслуживать работающий VPS {#project-update}

</div>

<div class="chapter-copy" markdown>

Если сервер работает стабильно, переустанавливать его ради нового релиза не нужно. В AUTO NGINX 3.4.0 пункт **[7] VPS PREMIUM MANAGER** помогает подготовить перенос клиентов в Premium. Встроенное обновление проекта осталось в [версии 3.3.0](guides/update.md#why-no-update).

Перед обновлением панели или ядра [создай резервную копию](guides/backup.md#create-backup) и скачай её на компьютер. Обнови 3x-ui штатными средствами или выбери версию Xray в панели. Затем проверь вход в панель и подключение с устройства.

**Подписка для обслуживания AUTO NGINX не нужна.** Смена доменов, резервное копирование и восстановление доступны бесплатно.

[Обслуживание и переход на новую версию](guides/update.md){ .md-button }

</div>

</section>

<section class="auto-chapter" markdown>

<div class="chapter-title" markdown>

## Смена доменов без переустановки {#domain-change}

</div>

<div class="chapter-copy" markdown>

Домен может перестать работать, оказаться заблокированным или перейти другому владельцу, если не удалось вовремя продлить регистрацию. В такой ситуации совсем не хочется терять созданных клиентов, настройки и статистику.

В меню есть отдельная операция **«Смена доменов»**. Она позволяет заменить домен панели, домен REALITY или оба без полной переустановки. Перед изменениями создаётся Backup v3, затем проект обновляет управляемые настройки и сертификаты. Тебе понадобятся новые DNS-записи, а после смены имени части пользователей придётся обновить адрес подписки или подключения. Домен дополнительного Vision эта операция не меняет.

Так можно перевести панель и подключения на новые имена, сохранив клиентов и уже настроенный сервер.

[Пошаговая смена доменов](guides/domains.md){ .md-button }

</div>

</section>

<section class="auto-chapter" markdown>

<div class="chapter-title" markdown>

## Подключения под разные условия {#connections}

</div>

<div class="chapter-copy" markdown>

Твой интернет-провайдер, мобильная сеть и доступность сервера могут влиять на работу отдельных протоколов. Поэтому вместо одного варианта подключения установщик создаёт **REALITY, XHTTP и Hysteria2**. Дополнительно можно включить XTLS Vision, WebSocket, Trojan gRPC, AmneziaWG и отдельный профиль XHTTP для CDN. Последний потребует самостоятельной настройки CDN-провайдера.

**nginx здесь выполняет конкретную работу:** принимает HTTPS-трафик панели и подписок, обслуживает сайт-прикрытие и маршрутизирует TCP-подключения REALITY и других компонентов. Hysteria2 использует UDP/443. Сертификаты Let's Encrypt выпускаются и продлеваются автоматически через Certbot без остановки nginx.

### Каскад из двух VPS {#cascade}

<div class="landing-route" aria-label="Пример маршрута каскада">Твоё устройство <span aria-hidden="true">→</span> Входной VPS <span aria-hidden="true">→</span> Выходной VPS <span aria-hidden="true">→</span> Интернет</div>

Если удобнее подключаться к близкому серверу, но нужен выход в интернет через другую страну, можно использовать **каскад**. Устройства подключаются к входному VPS, а выбранный по правилам трафик идёт на выходной. Настройка выполняется в меню, без самостоятельного написания маршрутов Xray. Оба VPS должны быть установлены с нашим проектом.

Cloudflare WARP - отдельная возможность для маршрутизации выбранных направлений через Cloudflare. На входном VPS каскада выбери WARP = **N**, а на выходном можешь включить: так оба механизма работают в правильных ролях.

[Полный гайд по каскаду](guides/cascade.md){ .md-button }
[Подробнее о подключениях и nginx](guides/connections.md){ .md-button }

Какой транспорт выбрать для дома, мобильной сети или роутера? Разбираем преимущества каждой технологии и объясняем, как мы реализовали их в проекте. Отдельно собрали клиентские приложения для разных устройств, включая те, которые используем в собственных тестах.

[REALITY, XHTTP или Hysteria2](guides/protocols.md){ .md-button }
[Лучшие клиенты Xray](guides/clients.md){ .md-button }

### Собственный Telegram WEB-прокси {#telegram-web-proxy}

Telegram WEB Proxy использует настоящий HTTPS для передачи трафика мессенджера. Наш отдельный проект **Telegram Web Proxy Manager (TWPM)** устанавливает Telemt, выпускает сертификат и создаёт полноценный сайт-прикрытие с несколькими страницами и индивидуальным оформлением.

Обычный посетитель видит сайт в браузере, а Telegram с секретом доступа использует прокси на том же домене. Всё работает через уже настроенный nginx на TCP/443: не нужен дополнительный VPS или веб-сервер.

Если Telegram недоступен напрямую с российского VPS, можно направить Telemt через существующий каскад 3X-UI AUTO NGINX. Для этого достаточно локального входящего подключения Xray и одного правила маршрутизации.

[Установить Telegram WEB-прокси](guides/telegram-web-proxy.md){ .md-button }
[Настроить на российском каскаде](guides/telegram-web-proxy.md#cascade-socks){ .md-button }

</div>

</section>

## От чистого VPS до своего подключения {#getting-started}

<div class="grid cards landing-steps" markdown>

-   **Подготовь сервер**

    Нужен чистый VPS на Ubuntu 24.04/26.04 LTS или Debian 13, SSH-доступ и домены для панели и REALITY.

-   **Ответь на вопросы**

    Установщик предложит семь основных настроек. В руководстве объяснено, что выбирать и почему.

-   **Подключи устройство**

    По желанию скрипт создаст первого клиента и покажет HTTPS-ссылку подписки для совместимого приложения.

</div>

!!! warning "Установка - не обновление"
    На работающем VPS пункт **«1. Установка»** после подтверждения заменит управляемые данные. Перед изменениями [скачай резервную копию](guides/backup.md#download-backup). Для [обслуживания сервера](guides/update.md) и [переноса клиентов](guides/backup.md#import-clients) есть отдельные инструкции.

[Открыть пошаговую установку](start.md){ .md-button .md-button--primary }
[Все инструкции](guides/index.md){ .md-button }
[Стабильный релиз на GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest){ .md-button }

<p class="landing-endnote">Проект распространяется бесплатно и с открытым кодом. Разработан на основе 3x-ui-pro, использует официальную панель <a href="https://github.com/MHSanaei/3x-ui">3x-ui</a> и сохраняет права авторов сторонних компонентов. <a href="https://github.com/xPROMSx/3x-ui-auto-nginx">Исходный код и лицензии</a>.</p>
