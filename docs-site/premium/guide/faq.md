---
title: "Частые вопросы"
description: "Ответы на вопросы об активации VPM, выборе приложений, переносе клиентов 3X-UI, обновлениях и резервных копиях."
tags:
  - VPM
hide:
  - tags
---

# Частые вопросы {.vpm-guide}

[Руководство VPM](index.md) · [Обзор Premium](../index.md)

Открой нужный вопрос, чтобы увидеть ответ и перейти к подробной инструкции.

<vpm-faq></vpm-faq>

## Установка и подписка

<details class="vpm-question" id="paid" markdown="1">
<summary>Оплатил Premium, а бот не даёт установить VPM. Что делать?</summary>

Проверь, что вступил в закрытую группу с аккаунта, с которого оформил подписку. В VPM Assistant нажми **🔄 Проверить доступ**. [Проверка после оплаты](troubleshooting.md#payment).

[Ссылка на вопрос](#paid)

</details>

<details class="vpm-question" id="join-group" markdown="1">
<summary>Где найти приглашение в закрытую группу?</summary>

Открой свою подписку в Tribute с того же аккаунта Telegram. Если не получается вступить, [обратись в поддержку Tribute](troubleshooting.md#payment). Платить повторно не нужно.

[Ссылка на вопрос](#join-group)

</details>

<details class="vpm-question" id="choose" markdown="1">
<summary>Что выбрать, 3X-UI или XRAY?</summary>

Выбери 3X-UI для веб-панели и большего выбора подключений, XRAY для управления из терминала. [Сравнить приложения](setup.md#choose-apps).

[Ссылка на вопрос](#choose)

</details>

<details class="vpm-question" id="compatible" markdown="1">
<summary>Какие приложения можно использовать вместе?</summary>

Telegram Proxy и AdGuard Home работают самостоятельно, друг с другом и с любым из двух прокси-приложений. 3X-UI и самостоятельный XRAY одновременно на одном VPS не устанавливаются. [Подобрать комплект](setup.md#choose-apps).

[Ссылка на вопрос](#compatible)

</details>

<details class="vpm-question" id="one-domain" markdown="1">
<summary>Можно ли использовать один домен?</summary>

Да. Зарегистрируй один домен и сделай отдельные имена для нужных ролей. Панели 3X-UI и REALITY нужны два разных имени. [Примеры DNS](setup.md#choose-apps).

[Ссылка на вопрос](#one-domain)

</details>

<details class="vpm-question" id="transfer-clients" markdown="1">
<summary>Сохранятся ли ссылки на подписки при переходе с AUTO NGINX?</summary>

Да, если сохранить домен панели и направить его на целевой VPS. Пользователям достаточно обновить подписки. При смене домена панели раздай новые ссылки. [Как проверить архив](transfer.md#check).

[Ссылка на вопрос](#transfer-clients)

</details>

<details class="vpm-question" id="existing-panel" markdown="1">
<summary>Можно ли установить VPM поверх существующей панели?</summary>

Нет. VPM устанавливают на чистую систему. Если у тебя 3X-UI AUTO NGINX 3.1.0 или новее, сначала [сохрани клиентов](transfer.md#auto). Копии VPM 1.x не подходят.

[Ссылка на вопрос](#existing-panel)

</details>

<details class="vpm-question" id="expired" markdown="1">
<summary>Что произойдёт после окончания подписки?</summary>

Установленные службы продолжают работать, данные остаются на VPS. Платные операции и обновления через VPM ограничиваются. Для возврата продли подписку, проверь членство в группе и запусти `vpm`.

[Ссылка на вопрос](#expired)

</details>

<details class="vpm-question" id="membership" markdown="1">
<summary>Почему нужно оставаться в закрытой группе?</summary>

VPM проверяет членство при подтверждении доступа. Используй аккаунт подписчика. Если доступ ограничен, вернись в группу и [проверь доступ в боте](troubleshooting.md#activation).

[Ссылка на вопрос](#membership)

</details>

<details class="vpm-question" id="servers" markdown="1">
<summary>Что входит в подписку?</summary>

Все четыре приложения, обновления VPM, инструкции и поддержка в закрытой группе Telegram. VPS и домен ты оплачиваешь отдельно. [Актуальные условия в Tribute](https://web.tribute.tg/s/1fBI).

[Ссылка на вопрос](#servers)

</details>

<details class="vpm-question" id="private-code" markdown="1">
<summary>Когда нужно запрашивать код активации?</summary>

Когда терминал запросит код. Он одноразовый, ввод скрыт, срок действия 5 минут. [Установка и активация](setup.md#activate).

[Ссылка на вопрос](#private-code)

</details>

<details class="vpm-question" id="test-vps" markdown="1">
<summary>Можно ли проверить новый VPS до установки?</summary>

Да. VPM TEST бесплатно создаёт временное прокси-подключение VLESS REALITY Vision без подписки и домена. Ты сам проверяешь нужные сайты и скорость. [Порядок проверки](setup.md#test).

[Ссылка на вопрос](#test-vps)

</details>

<details class="vpm-question" id="reinstall" markdown="1">
<summary>Что делать после переустановки Ubuntu или смены IPv4?</summary>

Заново установи VPM на чистой системе и получи новый код. На том же активном IPv4 прежняя привязка заменяется. При смене IPv4 нужна новая активация. [Установка и активация](setup.md#activate).

[Ссылка на вопрос](#reinstall)

</details>

<details class="vpm-question" id="my-vps" markdown="1">
<summary>Где посмотреть или отвязать зарегистрированные VPS?</summary>

Открой «🖥 Мои VPS» в VPM Assistant. Выбери сервер, чтобы посмотреть данные, изменить название или отвязать его. [Управление VPS](setup.md#my-vps).

[Ссылка на вопрос](#my-vps)

</details>

## Приложения и каскады

<details class="vpm-question" id="connection-types" markdown="1">
<summary>Можно ли изменить набор подключений в 3X-UI после установки?</summary>

Подготовленные подключения можно включать и выключать. Для добавления пропущенного типа [переустанови только 3X-UI с переносом клиентов](transfer.md#reinstall). После установки верни индивидуальные привязки.

[Ссылка на вопрос](#connection-types)

</details>

<details class="vpm-question" id="x-ui" markdown="1">
<summary>Можно ли пользоваться x-ui?</summary>

Да, это штатное SSH-меню установленной 3X-UI. Например, через него можно сменить забытый пароль. [Данные сервера и обслуживание](3x-ui.md#clients).

[Ссылка на вопрос](#x-ui)

</details>

<details class="vpm-question" id="panel-settings" markdown="1">
<summary>Какие настройки 3X-UI можно менять?</summary>

Можно управлять клиентами, именами и состоянием подключений, лимитами и маршрутизацией. За портами и адресами панели и подписок стоят правила Nginx. [Границы обслуживания](3x-ui.md#clients).

[Ссылка на вопрос](#panel-settings)

</details>

<details class="vpm-question" id="xray-types" markdown="1">
<summary>Можно ли оставить клиенту XRAY только REALITY или только XHTTP?</summary>

Да, если установлены оба типа. Открой карточку клиента → **Изменить подключения**. После изменения обнови подписку на устройстве. [Выбор подключений](xray.md#access).

[Ссылка на вопрос](#xray-types)

</details>

<details class="vpm-question" id="xray-keys" markdown="1">
<summary>Ссылку XRAY переслали постороннему. Как её заменить?</summary>

В карточке клиента выбери **Перевыпустить ключи**. Его прежние ссылки и профили перестанут работать. Передай владельцу [новую подписку](xray.md#reissue).

[Ссылка на вопрос](#xray-keys)

</details>

<details class="vpm-question" id="xray-count" markdown="1">
<summary>Почему в XRAY клиент включён, хотя телефон выключен?</summary>

У клиента есть разрешение подключаться. Чтобы узнать, пользуется ли он прокси сейчас, открой его карточку и посмотри **Активность сейчас**. [Как включить статистику и читать счётчики](xray.md#stats).

[Ссылка на вопрос](#xray-count)

</details>

<details class="vpm-question" id="cascade-pairs" markdown="1">
<summary>Можно ли соединить 3X-UI и XRAY каскадом?</summary>

Да, на двух VPS можно использовать разные приложения. Выходному VPS нужен работающий REALITY. [Настроить каскад](cascade.md#connect).

[Ссылка на вопрос](#cascade-pairs)

</details>

<details class="vpm-question" id="cascade-failure" markdown="1">
<summary>Куда пойдёт трафик, если выход каскада недоступен?</summary>

Трафик, направленный в каскад, напрямую не пойдёт. Проверь соединение на входном VPS, затем восстанови или [замени выход](cascade.md#change).

[Ссылка на вопрос](#cascade-failure)

</details>

## Telegram Proxy

<details class="vpm-question" id="telegram-only" markdown="1">
<summary>Можно установить только Telegram Proxy?</summary>

Да. Достаточно VPM и одного доменного имени. На устройстве открой персональную ссылку в Telegram. [Установка и подключение](telegram.md#install).

[Ссылка на вопрос](#telegram-only)

</details>

<details class="vpm-question" id="telegram-shared" markdown="1">
<summary>Нужно ли менять общую ссылку Telegram после обновления VPM?</summary>

Нет. Она останется у клиента «Основной». Чтобы отключать людей по отдельности, [выдай каждому свою ссылку](telegram.md#upgrade).

[Ссылка на вопрос](#telegram-shared)

</details>

<details class="vpm-question" id="telegram-rotate" markdown="1">
<summary>Как отозвать одну ссылку и оставить остальные?</summary>

В карточке нужного клиента выбери **Сменить ключ**. Остальные профили продолжат работать. Для временной паузы выбери **Отключить**. [Управление доступом](telegram.md#access).

[Ссылка на вопрос](#telegram-rotate)

</details>

<details class="vpm-question" id="telegram-usage" markdown="1">
<summary>Почему текущий трафик отличается от расхода квоты?</summary>

Текущий счётчик может обнулиться после перезапуска или простоя. Расход квоты сохраняется отдельно. [Как читать статистику](telegram.md#stats) и [изменить лимит](telegram.md#limits).

[Ссылка на вопрос](#telegram-usage)

</details>

<details class="vpm-question" id="telegram-ip" markdown="1">
<summary>Один IP означает одно устройство?</summary>

Нет. Несколько устройств за одним роутером могут использовать один внешний IP. Место освободится после закрытия последнего соединения с этого адреса. [Как работает лимит IP](telegram.md#ip).

[Ссылка на вопрос](#telegram-ip)

</details>

## Обновления

<details class="vpm-question" id="panel-update" markdown="1">
<summary>Как лучше обновлять панель и ядро?</summary>

Через пункт **3X-UI** в Центре обновлений. VPM сравнивает версии по отдельности и применяет изменения одной операцией. [Порядок обновления](updates.md#panel).

[Ссылка на вопрос](#panel-update)

</details>

<details class="vpm-question" id="manager-only" markdown="1">
<summary>Почему после обновления VPM приложения остались прежними?</summary>

Обновление Manager заменяет сам менеджер, приложения продолжают работать. Для каждого приложения есть [своё действие в Центре](updates.md).

[Ссылка на вопрос](#manager-only)

</details>

<details class="vpm-question" id="site-update" markdown="1">
<summary>Как обновить сайт, если приложение уже актуально?</summary>

Выбери приложение в Центре обновлений. Если доступна **Замена сайтов**, проверь домены и весь список изменений. Само обновление VPM оставляет сайты на месте. [Как заменить сайты](updates.md#sites).

[Ссылка на вопрос](#site-update)

</details>

<details class="vpm-question" id="nginx-missing" markdown="1">
<summary>Почему нет пункта обновления конфигурации Nginx?</summary>

Пункт появляется, когда VPM подтверждает применимые отличия. Проверь, было ли сообщение об ошибке проверки. [Конфигурация Nginx](updates.md#nginx).

[Ссылка на вопрос](#nginx-missing)

</details>

<details class="vpm-question" id="adguard-late" markdown="1">
<summary>Почему обновление AdGuard Home видно не сразу?</summary>

VPM проверяет версию по запросу. Открой Центр или проверку в приложении. Результат проверки из Центра виден в главном меню в текущем сеансе. [Обновление AdGuard Home](updates.md#adguard).

[Ссылка на вопрос](#adguard-late)

</details>

<details class="vpm-question" id="skip-releases" markdown="1">
<summary>Нужно ли обновляться последовательно?</summary>

В пределах VPM 2.x используй версию, предложенную в Центре. Для Nginx достаточно применить актуальную конфигурацию. Переход с 1.x требует [чистой установки](setup.md#migration).

[Ссылка на вопрос](#skip-releases)

</details>

## Резервные копии и помощь

<details class="vpm-question" id="restore-version" markdown="1">
<summary>Можно ли восстановить копию на другой версии VPM?</summary>

Копия из 2.9.2 требует VPM 2.9.2 или новее. В 2.9.2 можно восстановить и прежние копии VPM 2.x. Версия Ubuntu на обоих серверах должна совпадать. [Что сверить перед переездом](backup.md#migrate).

[Ссылка на вопрос](#restore-version)

</details>

<details class="vpm-question" id="missing-file" markdown="1">
<summary>Почему загруженного архива нет в списке?</summary>

Дождись конца загрузки и нажми **r** в списке. Полное восстановление и перенос клиентов используют разные списки. [Проверь каталог и тип архива](troubleshooting.md#archive).

[Ссылка на вопрос](#missing-file)

</details>

<details class="vpm-question" id="restore-stuck" markdown="1">
<summary>Что делать, если восстановление не завершилось?</summary>

Сохрани исходный VPS и копию. Запиши последнее сообщение VPM. [Проверь, на каком шаге прервалось восстановление](troubleshooting.md#restore).

[Ссылка на вопрос](#restore-stuck)

</details>

<details class="vpm-question" id="keep-connections" markdown="1">
<summary>Можно ли сохранить подключения при переезде?</summary>

Для [полного переезда VPM](backup.md#migrate) сохрани версию Ubuntu, архитектуру amd64 и домены. Проверь профили с прежним IP. Если [переносишь только клиентов](transfer.md#verify), сохрани домен панели и обнови подписки, чтобы получить новые подключения.

[Ссылка на вопрос](#keep-connections)

</details>

<details class="vpm-question" id="backup-storage" markdown="1">
<summary>Где хранить резервную копию?</summary>

В защищённом месте вне VPS. Архив содержит секреты и не зашифрован. [Скачать копию](backup.md#create).

[Ссылка на вопрос](#backup-storage)

</details>

<details class="vpm-question" id="interrupted" markdown="1">
<summary>Что делать, если SSH оборвался во время операции?</summary>

Подключись к тому же VPS, запусти `vpm` и используй предложенное локальное восстановление. [Возврат после прерывания](troubleshooting.md#recovery).

[Ссылка на вопрос](#interrupted)

</details>

<details class="vpm-question" id="help" markdown="1">
<summary>Где получить помощь?</summary>

В теме **Техническая поддержка** закрытой группы Telegram. Сообщи версию, шаг и очищенную ошибку. [Что приложить к сообщению](troubleshooting.md#support).

[Ссылка на вопрос](#help)

</details>

!!! note "Авторство и использование материалов"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Копирование и распространение нашего материала разрешено на условиях GNU GPL-3.0-only с сохранением авторства и ссылки на оригинал.

    **Первоисточник:** [https://xpromsx.github.io/3x-ui-auto-nginx/premium/guide/faq/](https://xpromsx.github.io/3x-ui-auto-nginx/premium/guide/faq/)

    [Условия использования материалов](../../terms.md)
