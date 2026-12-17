---
title: "3x-ui, Xray and VPS setup guides"
description: "Guides to installation, updates, backups, connections, routing and VPS security with 3X-UI AUTO NGINX."
hide:
  - toc
---

# Guides and tutorials

Here you will find step-by-step guides to installing, securing and maintaining your own VPS. They are listed **in alphabetical order** for easy reference. All the main guides are available directly on this website.

**New server?** Start with the dedicated guide, which takes you from preparing your VPS to your first working connection.

[Getting started: step-by-step installation](../start.md){ .md-button .md-button--primary }
[Prepare your VPS and domain](vps-domain.md){ .md-button }
[Update an existing VPS](update.md){ .md-button }

<a class="vpm-guide" href="../premium/">
  <i aria-hidden="true">:lucide-crown:</i>
  <strong>VPS Premium Manager</strong>
  <span>Move your apps and settings to a new VPS with a single backup.</span>
  <b>Explore VPM →</b>
</a>

## All guides in alphabetical order

<div class="grid cards guide-cards" markdown>

-   :material-lan:{ .lg .middle } **Add a second VPS as a node**

    Manage multiple 3x-ui panels from one place using an API token, and include connections from different servers in the client's existing subscription.

    [Add a node](nodes.md)

-   :material-import:{ .lg .middle } **Add an outbound server**

    Add another server to 3x-ui outbounds using VLESS REALITY or XHTTP, save and test the connection over HTTP.

    [Add an outbound server](import-reality.md)

-   :material-backup-restore:{ .lg .middle } **Backups and clients**

    Full Backup and Restore of a working server with another provider. Transfer clients and preserve subscription paths in a fresh installation.

    [Backup, Restore and client transfer](backup.md)

-   :material-swap-horizontal:{ .lg .middle } **Balancer and backup VPS**

    Automatically switch a cascade to a backup server abroad when the primary one fails: Least ping, Fallback and Observatory.

    [Configure failover](balancer.md)

-   :material-lan:{ .lg .middle } **Best Xray clients**

    Happ, v2rayN, v2rayNG and other apps for desktop and mobile devices, plus PassWall2 and XKeen for routers.

    [Choose an Xray client](clients.md)

-   :material-source-branch:{ .lg .middle } **Cascade across two VPS instances**

    Connect entry and exit servers, route traffic, verify the connection and disable the cascade.

    [Set up a cascade](cascade.md)

-   :material-web:{ .lg .middle } **Change domains**

    Change the panel and REALITY domains without reinstalling, while keeping clients and server settings.

    [Change domains](domains.md)

-   :material-lan:{ .lg .middle } **Connections and nginx**

    REALITY, XHTTP, Hysteria2, additional protocols, personal subscriptions and automatic HTTPS certificates.

    [Understand your connection options](connections.md)

-   :material-lock:{ .lg .middle } **Disable SSH password login**

    Disable password authentication after setting up a key, either manually or with a ready-made script, including verification and rollback.

    [Disable password login](ssh-password.md)

-   :material-shield-lock:{ .lg .middle } **Personal DNS**

    AdGuard Home, ad blocking, DNS-over-HTTPS in Happ, optional ClientID and Private DNS on Android.

    [Set up AdGuard Home and DNS](dns.md)

-   :material-dns:{ .lg .middle } **Prepare your VPS and domain**

    Choose a VPS, register one domain, create subdomains, and point DNS records to your server.

    [Prepare your VPS and domain](vps-domain.md)

-   :material-key-variant:{ .lg .middle } **SSH keys**

    Why keys are safer than passwords, how to create and add a key to your VPS using Termius or PowerShell on Windows 11, and how to verify SSH access.

    [Add an SSH key](ssh-keys.md)

-   :material-send:{ .lg .middle } **Telegram: your own web proxy**

    Real HTTPS, Telemt and a fully functional cover website. Installation through the manager, direct egress and SOCKS5 through a Russian cascade entry server.

    [Install a Telegram web proxy](telegram-web-proxy.md)

-   :material-routes:{ .lg .middle } **Traffic routing**

    Cascade routing rules and four examples: YouTube, all traffic, blocking traffic for a client and a dedicated XHTTP inbound.

    [Configure routing](routing.md)

-   :material-update:{ .lg .middle } **Update the project or migrate to a new version**

    In-place updates starting with v3.0.0, and migration from 2.x through a fresh installation with client and subscription recovery.

    [Move to a new version](update.md)

-   :material-swap-horizontal:{ .lg .middle } **VLESS REALITY, XHTTP or Hysteria2**

    Compare the three primary connections, XHTTP modes, performance and the project's architecture.

    [Choose a connection](protocols.md)

-   :material-shield-check:{ .lg .middle } **VPS security**

    UFW firewall, Fail2ban, encrypted DNS, automatic nginx and kernel updates, scheduling and verification.

    [Secure your server](security.md)

-   :material-console:{ .lg .middle } **XRAY AUTO LITE**

    Your own proxy server without a web panel: REALITY Vision, XHTTP, subscriptions, VPS security and a comparison with AUTO NGINX.

    [Choose the right project](xray-auto-lite.md)

</div>
