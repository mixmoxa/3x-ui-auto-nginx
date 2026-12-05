---
title: "XRAY AUTO LITE: your own proxy server without a web panel"
description: "Lightweight Xray-core and Nginx installation on a VPS: VLESS REALITY Vision, XHTTP, HTTPS subscriptions, cover websites, security and comparison with 3X-UI AUTO NGINX."
---

# XRAY AUTO LITE: your own proxy server without a web panel

Not every proxy server needs a full-featured web panel. If you want to set up a connection for yourself, your family or a small group of users, Xray-core itself may be all you need.

That is why we developed **XRAY AUTO LITE**. It builds on our experience with 3X-UI AUTO NGINX, our research into network transports, automated Nginx configuration and a focus on VPS security.

You get a compact server built on Xray-core and Nginx without a web panel, database or Docker, with modern connections, individual subscriptions, fully functional cover websites and a command-line manager.

![Two ways to run your own proxy server: AUTO NGINX with a web panel and XRAY AUTO LITE with a command-line manager](../assets/readme/project-choice.png)

[XRAY AUTO LITE on GitHub](https://github.com/xPROMSx/Xray-Auto-Lite){ .md-button .md-button--primary target="_blank" rel="noopener noreferrer" }
[Compare the projects](#compare-projects){ .md-button }

## Why we built LITE

3X-UI AUTO NGINX remains our main project. The 3x-ui panel is particularly useful when you need to manage many clients, create different inbound and outbound connections, customize routing or link multiple servers.

Sometimes, however, you only need one or two connections and a straightforward way to share them. In that case, there is no need to maintain a full web panel.

LITE retains the key principles of AUTO NGINX: carefully designed server architecture, HTTPS, secure configuration, automated maintenance and modern Xray features. It removes the dependency on a web panel and database, leaving fewer components and background processes to maintain.

## One or two domains, modern connections

Choose a connection profile during installation:

| Profile | Domains | Connection |
| --- | --- | --- |
| REALITY | 1 | VLESS RAW REALITY Vision |
| XHTTP | 1 | VLESS XHTTP TLS |
| REALITY + XHTTP | 2 | Both connections |

In the combined profile, Nginx routes connections by hostname on the shared TCP port 443.

XHTTP uses HTTP/2 and native reverse proxying in Nginx Stable. Client links are configured for `stream-one`. Nginx forwards requests to Xray over a Unix socket without exposing internal service ports to the internet.

REALITY and XHTTP suit different network conditions. Choose the combined profile if you want an alternative transport when one connection becomes unstable.

Read more about the technologies in [VLESS REALITY, XHTTP or Hysteria2](protocols.md). That article uses AUTO NGINX as its example when describing the server architecture and available connections.

## A complete website and HTTPS on every domain

LITE sets up more than a proxy. The installer creates a fully functional cover website on each selected hostname, including regular web pages and a custom 404 page.

Opening the hostname in a browser displays a working HTTPS website. Let's Encrypt certificates are issued and renewed automatically, so there is no need to install a separate web server or configure certificate renewal by hand.

The installer uses official Nginx Stable from the nginx developers' package repository.

## VPS security

A compact deployment does not mean giving up server protection.

Xray runs under a dedicated, unprivileged user account. Internal services are not directly exposed to the internet, client subscriptions are served over HTTPS, and firewall configuration preserves SSH access.

**Enhanced security** is offered during installation and enabled by default:

- Fail2ban to protect SSH against brute-force login attempts;
- DNS-over-TLS to encrypt DNS queries from the VPS itself;
- automatic operating system security and Nginx Stable updates;
- swap setup when needed.

LITE also configures proxy routing rules to restrict BitTorrent, access to private networks and Russian resources based on the domain and IP lists in use. These rules apply to proxy traffic, not all network activity originating from the server itself.

As with our main project, we recommend [SSH keys](ssh-keys.md) instead of passwords.

## Manage connections and clients

Everyday maintenance does not require a web panel or manual editing of Xray JSON configuration files.

Connect to the VPS over SSH and open the command-line manager in English or Russian. You can add, remove, enable and disable clients, and retrieve individual VLESS links and QR codes.

Individual HTTPS subscriptions are available in three formats for compatible apps: RAW, Xray JSON and Clash / Mihomo. When both profiles are installed, each client's subscription includes both connections.

Our [Xray client guide](clients.md) helps you choose an app for your computer, smartphone or home router.

## Updates without reinstalling

When a new Xray version is released, you should not have to reinstall the server, recreate clients and send everyone new links.

LITE includes a dedicated **4 - Update** option. It updates the project, Xray-core and the GeoIP / GeoSite routing databases while retaining your existing clients, connections, certificates and settings.

With enhanced security enabled, operating system and Nginx security updates are applied separately and automatically. Xray and the routing databases are updated through the manager rather than the system's automatic updates.

## A Telegram web proxy on the same VPS

On Ubuntu 24.04 and 26.04 LTS, you can optionally install our [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager){ target="_blank" rel="noopener noreferrer" } directly from the LITE menu.

It is an independent project with its own hostname, HTTPS and cover website, sharing the existing Nginx installation. Installation is optional, and it is maintained separately from LITE.

## Which project should you choose? {#compare-projects}

Both projects are free and open source, and let you run a proxy server on your own VPS. They differ mainly in their feature sets and management interfaces.

| Feature | 3X-UI AUTO NGINX | XRAY AUTO LITE |
| --- | --- | --- |
| Management | 3x-ui web panel and manager | Command-line manager |
| Primary connections | REALITY, XHTTP, Hysteria2 | REALITY Vision, XHTTP |
| Domains at installation | Two | One or two |
| Individual subscriptions | RAW, JSON, Mihomo | RAW, JSON, Mihomo |
| Cover websites and HTTPS | Included | Included |
| Enhanced security | Optional during installation | Optional, enabled by default |
| Updates without reinstalling | For compatible installations | Included |
| Routing | Flexible panel configuration, including cascade | Preconfigured rules |
| Backup and Restore | Full restoration and client transfer | Not available yet |
| Personal DNS for devices | Optional AdGuard Home | Not included; DoT for the VPS itself |
| WARP | Optional | Not available yet |

**Choose AUTO NGINX** if you want a web panel, flexible traffic routing, backups, additional connections and the other features of 3x-ui.

**Choose LITE** if REALITY Vision and/or XHTTP, individual subscriptions and terminal-based management are enough for you. It keeps the stack compact without a web panel.

If your existing AUTO NGINX server meets your needs, there is no reason to switch to LITE. They are independent projects designed for different use cases.

## Getting started with LITE

You need a dedicated VPS running Ubuntu 24.04 LTS, Ubuntu 26.04 LTS or Debian 13 on amd64, root SSH access, one or two domains and accessible TCP ports 80 and 443.

!!! danger "Installation and updates are different operations"
    A clean LITE installation replaces the existing proxy stack and removes its data. Migrating clients from AUTO NGINX to LITE is not supported. Use a separate VPS to try LITE, and select the update option in the manager on an existing LITE server.

The project README contains the current installation commands, connection profiles and update steps. Download the latest manager from a stable release before each operation.

[Install XRAY AUTO LITE](https://github.com/xPROMSx/Xray-Auto-Lite/blob/main/README_EN.md#installation){ .md-button .md-button--primary target="_blank" rel="noopener noreferrer" }
[LITE releases](https://github.com/xPROMSx/Xray-Auto-Lite/releases){ .md-button target="_blank" rel="noopener noreferrer" }
[Install 3X-UI AUTO NGINX](../start.md){ .md-button }

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/guides/xray-auto-lite/](https://xpromsx.github.io/3x-ui-auto-nginx/guides/xray-auto-lite/)

    [Terms of use for project materials](../terms.md)
