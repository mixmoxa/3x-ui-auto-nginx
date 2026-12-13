---
title: "VPS PREMIUM MANAGER"
description: "Manage your VPS from one menu. Explore Premium features, early access to updates, a private community, and subscription options."
hide:
  - navigation
  - toc
---

<div class="vpm-hero" markdown>

<div markdown>

:lucide-crown: VPS PREMIUM MANAGER
{ .vpm-brand }

# A new level of VPS management.

3X-UI AUTO NGINX, XRAY AUTO LITE, and Telegram Web Proxy Manager in one evolving ecosystem.

Install the apps you need, manage them, and get updates from a single menu.

- Exclusive Premium features
- Get major updates first
- Help shape the product
- A private community, guides, and technical support

[Subscribe](https://web.tribute.tg/s/1fBI){ .md-button }
[Premium benefits](#benefits){ .md-button }
[Start from scratch](../guides/vps-domain.md){ .md-button }

</div>

![](../assets/vpm.png)

</div>

## Three projects. One ecosystem. {#foundations}

<span id="profiles"></span>Premium builds on familiar projects from xPROMSx. Use the tools that fit your server.

<div class="grid cards vpm-foundations" markdown>

-   :lucide-panels-top-left:

    **3X-UI AUTO NGINX**

    Your own proxy server with a 3X-UI web panel for managing connections. Includes Xray, Nginx, backups, and personal DNS with AdGuard Home.

-   :lucide-terminal:

    **XRAY AUTO LITE**

    A lightweight proxy server built on Xray and Nginx. Manage it from the terminal without a web panel.

-   :lucide-send:

    **Telegram Web Proxy Manager**

    Your own Telegram proxy powered by Telemt. Run it on its own or add it to AUTO NGINX or LITE.

</div>

<div class="vpm-open" markdown>

**The free projects remain open source.** You can still use [3X-UI AUTO NGINX](../start.md), [XRAY AUTO LITE](../guides/xray-auto-lite.md), and [Telegram Web Proxy Manager](../guides/telegram-web-proxy.md) as standalone projects without a subscription. Premium builds on that foundation.

</div>

## What Premium gives you {#benefits}

<div class="grid cards vpm-benefits" id="included" markdown>

-   :lucide-terminal: **One manager**

    Install and manage apps from a single menu in English or Russian. Just run `vpm` to open it.

-   :lucide-key-round: **One subscription**

    Access to every product in VPS PREMIUM MANAGER, including new products as they're introduced.

-   :lucide-send: **Easy setup**

    VPM Assistant helps you get started with Premium. Get your installation command and activation code directly in Telegram.

-   :lucide-arrow-up-circle: **Early access to updates**

    Be among the first to get major updates and new Premium features.

-   :lucide-messages-square: **Help shape the product**

    Discuss new features, share ideas, and help guide the development of Premium.

</div>

## Where Premium is headed {#roadmap}

We want to make managing your VPS even easier. Together with the community, we'll improve existing features and introduce new ones.

<div class="vpm-roadmap" markdown>

**What we're planning for future updates**

1. **Manage apps without rebuilding your VPS.** We plan to let you remove AUTO NGINX or XRAY AUTO LITE and replace one with the other, install and remove AdGuard Home independently, and work with Telegram Web Proxy Manager more flexibly.
2. **Easier server cascades.** Simplify setups that link multiple VPS instances, including cascades with AUTO NGINX on one server and XRAY AUTO LITE on another.
3. **A growing knowledge base.** More practical guides, tested configurations, and useful instructions for the private community.
4. **Up-to-date settings.** Work together to find and discuss the best settings for different networks, devices, and clients.
5. **New features.** Develop features users actually need, guided by your feedback and suggestions.

</div>

## More than a manager. A private community. {#community}

In the private Telegram group, you can find guides and talk about real challenges in setting up and maintaining your VPS.

- Practical guides and step-by-step instructions.
- Discussions about current configurations.
- Recommendations for different networks and setups.
- Technical support and shared experiences.
- Discussions about updates and new features.
- Ideas and suggestions for improving Premium.

## How to get started {#join}

<span id="start"></span>Before installing, [check the VPS requirements](#requirements). If you still need a VPS or domain, start with our [setup guide](../guides/vps-domain.md). You'll get everything you need to activate Premium in Telegram.

1. [Subscribe through Tribute](https://web.tribute.tg/s/1fBI).
2. Join the private Telegram group.
3. Open the pinned "Getting started" section and follow the link to **VPM Assistant**.
4. Copy the installation command from the bot. Connect to your VPS over SSH, obtain root privileges, and run the command.
5. When the terminal asks for an activation code, get it from the bot and enter it in the terminal.
6. After installation, run `vpm` to open the manager and choose the app you want to install.

## VPS requirements {#requirements}

To get started with Premium, you'll need a VPS with a clean installation of Ubuntu.

- Ubuntu 24.04 LTS or 26.04 LTS on amd64 (x86_64).
- SSH access with the ability to obtain root privileges.
- One registered domain and the subdomains your apps need. You do not need to buy a separate domain for each app.
- A Telegram account and an active Premium subscription.

**What can you install on one VPS?** AUTO NGINX and XRAY AUTO LITE serve the same purpose, so you can only use one of them on a given VPS. Choose AUTO NGINX if you want a web panel, or LITE if you prefer the terminal.

Telegram Web Proxy Manager can run on a separate VPS or alongside AUTO NGINX or LITE. If you want to use them together, install AUTO NGINX or LITE first, then Telegram Web Proxy Manager.

## Subscription terms {#subscription}

One subscription gives you access to all Premium features. Current pricing and terms are available on Tribute. VPS hosting and domains are paid for separately.

[Subscribe](https://web.tribute.tg/s/1fBI){ .md-button .md-button--primary }

Prefer Telegram? [Open the subscription page in Telegram](https://t.me/tribute/app?startapp=s1fBI).

During the beta, you can use one subscription on as many VPS instances of your own as you need.

If your subscription expires, the Premium menu and updates will become unavailable. Your data stays on the server, and installed services keep running.

To use Premium again, renew your subscription and rejoin the private group. Activate the manager again through the bot if needed.

## Frequently asked questions {#faq}

??? question "How does Premium differ from the free projects?"
    Premium lets you manage apps from one menu and gives you access to new features, early access to updates, and a private community.

??? question "Will the free versions of the projects still be available?"
    Yes. You can still use the standalone projects without a subscription.

??? question "Do I need to pay separately for each product?"
    No. One subscription covers all products in VPS PREMIUM MANAGER.

??? question "Can I use my subscription on multiple servers?"
    Yes. During the beta, there's no limit on how many VPS instances of your own you can use with one subscription.

??? question "Should I choose AUTO NGINX or XRAY AUTO LITE?"
    Choose AUTO NGINX to manage connections through the 3X-UI web panel, or LITE if you prefer the terminal. Use one of these two projects per VPS. For now, switching between them requires a clean system.

??? question "Can I install a Telegram proxy on the same VPS?"
    Yes. Install AUTO NGINX or LITE first, then Telegram Web Proxy Manager. If you only need a Telegram proxy, you can install it on its own on a clean VPS.

??? question "Can I install Premium on a server that's already set up?"
    No. You'll need a VPS with a clean installation of Ubuntu. Premium doesn't currently migrate settings from existing setups.

??? question "How do I get an activation code?"
    When the terminal asks for a code, open VPM Assistant, get an activation code, and enter it in the terminal.

??? question "What happens when my subscription expires?"
    The Premium menu and updates become unavailable. Installed services keep running, and your data stays on the VPS.

??? question "How do I regain access?"
    Renew your subscription and restore access to the private group. Then run `vpm` again. Activate the manager again if needed.

??? question "How do I get updates?"
    Open `vpm` and choose the manager update option. You can update individual server apps separately from their menus.

??? question "Where can I get help?"
    Ask questions in the private Telegram group. You'll also find guides, setup recommendations, and advice from other users.

<div class="vpm-closing" markdown>

## Join VPS PREMIUM MANAGER

Manage your VPS, get new features, and help us shape the future of Premium.

[Subscribe](https://web.tribute.tg/s/1fBI){ .md-button }

</div>

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/premium/](https://xpromsx.github.io/3x-ui-auto-nginx/premium/)

    [Terms of use for project materials](../terms.md)
