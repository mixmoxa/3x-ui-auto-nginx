---
title: "Руководство VPM"
description: "Установка VPM, переход с AUTO NGINX, приложения, каскады, обновления и восстановление из резервной копии."
tags:
  - VPM
hide:
  - tags
---

# Руководство *VPM* {.vpm-guide .vpm-index}

[Обзор Premium](../index.md)

## С чего начать

- [:lucide-server: Установить и активировать VPM на чистом VPS](setup.md)
- [:lucide-terminal: Настроить свой прокси через XRAY с нуля](first.md)
- [:lucide-users: Перенести клиентов из 3X-UI AUTO NGINX](transfer.md)
- [:lucide-archive: Восстановить все приложения VPM на новом VPS](backup.md#migrate)
- [:lucide-activity: Проверить новый VPS до установки (по желанию)](setup.md#test)
- [:lucide-life-buoy: Получить доступ после оплаты](troubleshooting.md#payment)

## Выбери приложения

[Проверь, сколько нужно доменных имён](setup.md#choose-apps). Если нужен только Telegram, начни с Telegram Proxy. Для других прокси выбери 3X-UI или XRAY. AdGuard Home работает с любым из них и отдельно.

- [:lucide-panels-top-left: 3X-UI](3x-ui.md#install) для управления пользователями в браузере
- [:lucide-terminal: XRAY](xray.md#install) для управления через терминал
- [:lucide-send: Telegram Proxy](telegram.md) для личных ссылок, статистики и лимитов
- [:lucide-shield-check: AdGuard Home](adguard.md) для фильтрации DNS-запросов

## Управление сервером

- [Обновить VPM или отдельные компоненты](updates.md)
- [Заменить сайты на доменах без переустановки](updates.md#sites)
- [Добавить клиента XRAY и выбрать подключения](xray.md#clients)
- [Заменить ссылку XRAY, если она попала к посторонним](xray.md#reissue)
- [Посмотреть трафик клиентов XRAY](xray.md#stats) или [проверить подключения с VPS](xray.md#check)
- [Изменить правила XRAY для российского трафика и BitTorrent](xray.md#routing)
- [Выдать личную ссылку Telegram и настроить лимиты](telegram.md#clients)
- [Связать два сервера в каскад](cascade.md#connect)
- [Переустановить 3X-UI с сохранением клиентов](transfer.md#reinstall)
- [Создать или восстановить резервную копию](backup.md)
- [Настроить IPv6, межсетевой экран и файл подкачки](settings.md)
- [Управлять привязанными серверами в VPM Assistant](setup.md#my-vps)

[Частые вопросы](faq.md) · [Решение проблем](troubleshooting.md) · [Попробовать демо](../index.md#demo)

!!! note "Авторство и использование материалов"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Копирование и распространение нашего материала разрешено на условиях GNU GPL-3.0-only с сохранением авторства и ссылки на оригинал.

    **Первоисточник:** [https://xpromsx.github.io/3x-ui-auto-nginx/premium/guide/](https://xpromsx.github.io/3x-ui-auto-nginx/premium/guide/)

    [Условия использования материалов](../../terms.md)
