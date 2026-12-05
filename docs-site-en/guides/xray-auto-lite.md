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

## Preconfigured routing and server settings

Right after installation, Xray uses a prepared set of routing rules:

- blocks access through the proxy to Russian resources matched by the GeoIP and GeoSite databases;
- blocks BitTorrent traffic;
- blocks access through the proxy to private networks;
- restricts access to selected IP address lookup and geolocation services.

If you need to access Russian resources, route the relevant traffic directly on the client side, bypassing the proxy.

These rules apply to proxy traffic, not all network activity originating from the VPS itself. The routing databases are updated through the built-in LITE manager.

## A complete website and HTTPS on every domain

As with 3X-UI AUTO NGINX, we moved away from identical placeholder pages. LITE includes its own website generator, which independently selects design and content elements:

| Parameter | Number of variants |
| --- | ---: |
| Design templates | 6 |
| Branding | 6 |
| Color palettes | 4 |
| Illustrations | 3 |
| Copy sets | 2 |
| **Base combinations** | **864** |

Programmatic variations in color shades and SVG artwork add further diversity.

Each selected hostname gets a complete HTTPS website with its own design, copy, navigation, artwork, favicon and custom 404 page.

All assets are hosted locally. The websites do not require a database, PHP, a content management system or third-party services.

Let's Encrypt certificates are issued and renewed automatically. The installer uses official Nginx Stable from the nginx developers' package repository.

## VPS security and automated maintenance

When building LITE, we retained our main project's focus on VPS security without adding unnecessary components.

Even in a basic installation, Xray runs under a dedicated, unprivileged account, internal services are not directly exposed to the internet, client subscriptions are served over HTTPS, and firewall (UFW) configuration preserves SSH access.

**Enhanced security** is offered during installation and enabled by default:

- **Fail2ban.** Bans an IP address for seven days after five failed SSH login attempts within 30 minutes. Existing active administrator rules are preserved.
- **DNS-over-TLS (DoT).** Encrypts system DNS queries to Cloudflare and Google resolvers with mandatory TLS certificate verification.
- **Automatic OS security updates.** Installs available security fixes for the Linux kernel, system libraries and other components.
- **Automatic Nginx Stable updates.** Uses the official Nginx developers' package repository.
- **Automatic VPS reboot.** If required to apply updates, the server reboots at 03:30 in its local time zone. Connections are briefly interrupted during the reboot.
- **Swap file.** Creates a 1 GiB swap file if no swap is configured and the filesystem supports it.

As with our main project, we recommend [SSH keys](ssh-keys.md) instead of passwords.

### Why DNS-over-TLS matters

Ordinary DNS queries are sent unencrypted. DoT protects query contents against interception and tampering on the path from the VPS to the DNS resolver. LITE configures strict DoT in the global settings, without automatically falling back to unencrypted DNS.

There is no need to deploy a separate DNS server: this uses the operating system's built-in capabilities. The configuration applies to the VPS's system DNS, not every DNS query from your devices. Per-interface DNS settings may override the global policy.

### Why Linux kernel and Nginx updates matter

Nginx accepts incoming connections from the internet, while the Linux kernel underpins the entire operating system, including its network stack. Fixing vulnerabilities in these components promptly is an essential part of VPS maintenance. A reboot is normally needed to start using an updated Linux kernel.

With enhanced security enabled, LITE automates this maintenance. Xray-core, the project itself and the routing databases are updated separately through the built-in manager.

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
