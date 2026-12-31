---
title: "VPM guide"
description: "Install VPM, move from AUTO NGINX, configure apps and cascades, update components, or restore a backup."
tags:
  - VPM
hide:
  - tags
---

# *VPM* guide {.vpm-guide .vpm-index}

[Premium overview](../index.md)

## Get started

- [:lucide-server: Install and activate VPM on a clean VPS](setup.md)
- [:lucide-terminal: Set up an XRAY proxy from scratch](first.md)
- [:lucide-users: Move clients from 3X-UI AUTO NGINX](transfer.md)
- [:lucide-archive: Restore all VPM apps on a new VPS](backup.md#migrate)
- [:lucide-activity: Test a new VPS before installing (optional)](setup.md#test)
- [:lucide-life-buoy: Get access after payment](troubleshooting.md#payment)

## Choose your apps

[Check domain requirements](setup.md#choose-apps). If you only need Telegram, start with Telegram Proxy. For other proxies, choose 3X-UI or XRAY. AdGuard Home works with any of them or on its own.

- [:lucide-panels-top-left: 3X-UI](3x-ui.md#install) for managing users in a web panel
- [:lucide-terminal: XRAY](xray.md#install) for managing users in the terminal
- [:lucide-send: Telegram Proxy](telegram.md) for personal links, stats, and limits
- [:lucide-shield-check: AdGuard Home](adguard.md) for DNS filtering

## Manage your server

- [Update VPM or individual components](updates.md)
- [Replace websites without reinstalling](updates.md#sites)
- [Add an XRAY client and choose connections](xray.md#clients)
- [Replace a leaked XRAY link](xray.md#reissue)
- [View XRAY client traffic](xray.md#stats) or [check connections from the VPS](xray.md#check)
- [Adjust XRAY rules for Russian traffic and BitTorrent](xray.md#routing)
- [Share a personal Telegram link and set limits](telegram.md#clients)
- [Connect two servers in a cascade](cascade.md#connect)
- [Reinstall 3X-UI and keep clients](transfer.md#reinstall)
- [Create or restore a backup](backup.md)
- [Configure IPv6, the firewall, and swap](settings.md)
- [Manage linked servers in VPM Assistant](setup.md#my-vps)

[FAQ](faq.md) · [Troubleshooting](troubleshooting.md) · [Interactive demo](../index.md#demo)

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/)

    [Terms of use for project materials](../../terms.md)
