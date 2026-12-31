---
title: "Инструкции по 3x-ui, Xray и настройке VPS"
description: "Руководства по установке, обновлению, резервному копированию, подключениям, маршрутизации и безопасности VPS с 3X-UI AUTO NGINX."
hide:
  - tags
  - toc
tags:
  - AUTO
---

# Гайды и инструкции

**Впервые ставишь AUTO NGINX?** [Подготовь VPS и домен](vps-domain.md), затем переходи к установке. Если сервер уже работает, выбери задачу или найди инструкцию ниже.

[Установить AUTO NGINX](../start.md){ .md-button .md-button--primary }
[Обслуживание VPS](update.md){ .md-button }
[Создать или восстановить копию](backup.md){ .md-button }

<a class="vpm-guide" href="../premium/guide/transfer.md">
  <i aria-hidden="true">:lucide-crown:</i>
  <strong>Переход с AUTO NGINX на VPM</strong>
  <span>Как перенести клиентов с версии 3.1.0 или новее и сохранить ссылки на подписки.</span>
  <b>Открыть инструкцию →</b>
</a>

[Все инструкции VPM](../premium/guide/index.md) · [Обзор Premium](../premium/index.md)

## Все руководства по алфавиту

<div class="grid cards guide-cards" markdown>

-   :material-swap-horizontal:{ .lg .middle } **Балансировщик и резервный VPS**

    Автоматическое переключение каскада на запасной зарубежный сервер при отказе основного: Least ping, Fallback и Observatory.

    [Настроить резервирование](balancer.md)

-   :material-shield-check:{ .lg .middle } **Безопасность VPS**

    Сетевой экран UFW, Fail2ban, защищённый DNS, автоматические обновления nginx и ядра, расписание и проверка результата.

    [Настроить защиту сервера](security.md)

-   :material-lan:{ .lg .middle } **Добавляем второй VPS в качестве узла**

    Управление несколькими панелями 3x-ui из одной, API-токен и подключения разных серверов в прежней подписке клиента.

    [Добавить узел](nodes.md)

-   :material-import:{ .lg .middle } **Добавляем исходящий сервер**

    Как добавить другой сервер в исходящие 3x-ui через VLESS REALITY или XHTTP, сохранить и проверить подключение по HTTP.

    [Добавить исходящий сервер](import-reality.md)

-   :material-source-branch:{ .lg .middle } **Каскад из двух VPS**

    Соединение входного и выходного серверов, маршрутизация трафика, проверка работы и отключение каскада.

    [Настроить каскад](cascade.md)

-   :material-key-variant:{ .lg .middle } **Ключи SSH**

    Почему ключ безопаснее пароля, создание и добавление на VPS через Termius или PowerShell в Windows 11, проверка входа.

    [Добавить SSH-ключ](ssh-keys.md)

-   :material-shield-lock:{ .lg .middle } **Личный DNS**

    AdGuard Home, блокировка рекламы, DNS-over-HTTPS в Happ, необязательный ClientID и частный DNS на Android.

    [Настроить AdGuard Home и DNS](dns.md)

-   :material-lan:{ .lg .middle } **Лучшие клиенты Xray**

    Happ, v2rayN, v2rayNG и другие приложения для компьютеров и смартфонов, PassWall2 и XKeen для роутеров.

    [Выбрать клиент Xray](clients.md)

-   :material-routes:{ .lg .middle } **Маршрутизация трафика**

    Правила каскада и четыре примера: YouTube, весь трафик, блокировка для клиента и отдельное входящее XHTTP.

    [Настроить маршрутизацию](routing.md)

-   :material-update:{ .lg .middle } **Обновление компонентов и переход на новую версию**

    Как обновить панель и Xray, восстановить работу после прерванного обновления или перенести клиентов в новую установку.

    [Выбрать способ](update.md)

-   :material-lock:{ .lg .middle } **Отключение входа по паролю SSH**

    Запрет парольного входа после настройки ключа: вручную или готовым скриптом, с проверкой и откатом.

    [Отключить вход по паролю](ssh-password.md)

-   :material-dns:{ .lg .middle } **Подготовка VPS и домена**

    Как выбрать VPS, зарегистрировать один домен, создать поддомены и направить DNS-записи на сервер.

    [Подготовить VPS и домен](vps-domain.md)

-   :material-lan:{ .lg .middle } **Подключения и nginx**

    REALITY, XHTTP, Hysteria2, дополнительные протоколы, личные подписки и автоматические HTTPS-сертификаты.

    [Разобраться в подключениях](connections.md)

-   :material-backup-restore:{ .lg .middle } **Резервные копии и клиенты**

    Полный Backup и восстановление работающего сервера у другого хостера. Перенос клиентов и сохранение путей подписок в свежую установку.

    [Backup, Restore и перенос клиентов](backup.md)

-   :material-web:{ .lg .middle } **Смена доменов**

    Замена доменов панели и REALITY без переустановки, с сохранением клиентов и настроек сервера.

    [Поменять домены](domains.md)

-   :material-send:{ .lg .middle } **Телеграм: собственный WEB-прокси**

    Настоящий HTTPS, Telemt и полноценный сайт-прикрытие. Установка через менеджер, прямой выход и SOCKS5 через российский каскад.

    [Установить Telegram WEB-прокси](telegram-web-proxy.md)

-   :material-swap-horizontal:{ .lg .middle } **VLESS REALITY, XHTTP или Hysteria2**

    Сравнение трёх основных подключений, режимы XHTTP, производительность и архитектура проекта.

    [Выбрать подключение](protocols.md)

-   :material-console:{ .lg .middle } **XRAY AUTO LITE**

    Личный прокси-сервер без веб-панели: REALITY Vision, XHTTP, подписки, защита VPS и сравнение с AUTO NGINX.

    [Выбрать подходящий проект](xray-auto-lite.md)

</div>
