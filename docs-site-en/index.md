---
title: "Install 3x-ui and Xray on your VPS"
description: "Free installer for a self-hosted proxy server on Ubuntu and Debian: 3x-ui, Xray, nginx, HTTPS, VLESS REALITY, XHTTP and Hysteria2."
hide:
  - toc
---

<div class="landing-hero" markdown>

<section class="landing-intro" markdown>

<p class="landing-eyebrow">Free · Open source · Your own VPS</p>

# Your own proxy server, without the complicated setup.

**3X-UI AUTO NGINX** helps you deploy your own proxy server, even if you are new to Linux. The installer sets up the 3x-ui panel, Xray, nginx, HTTPS certificates and the main connection options. It also helps secure your VPS, configure personal DNS and protect your settings.

**You stay in control of your server.** We automate the setup that would otherwise take hours of configuration and searching for instructions.

[Install on a new VPS](start.md){ .md-button .md-button--primary }
[Update the project](guides/update.md){ .md-button }
[All guides](guides/index.md){ .md-button }

<p class="landing-intro-foot">Ubuntu 24.04/26.04 LTS and Debian 13 · One domain is enough.</p>

[Prepare your VPS and domain](guides/vps-domain.md){ .landing-intro-foot }

</section>

<aside markdown class="landing-hub" aria-label="Community, hosting and support">
  <div class="landing-hub-heading">
    <span class="landing-eyebrow">Around the project</span>
    <strong>Community and useful links</strong>
  </div>
  <div class="landing-hub-items" markdown="span">
    <a class="landing-hub-card landing-hub-card--premium" href="premium/">
      <span class="landing-hub-mark" aria-hidden="true">:lucide-crown:</span>
      <span class="landing-hub-copy"><strong>VPS PREMIUM MANAGER</strong><small>3X-UI, Xray, Telegram Proxy and AdGuard Home in one menu.</small><small>Explore VPM →</small></span>
    </a>
    <a class="landing-hub-card" href="https://t.me/promsdev" target="_blank" rel="noopener noreferrer">
      <span class="landing-hub-mark" aria-hidden="true">TG</span>
      <span class="landing-hub-copy"><strong>Project Telegram channel</strong><small>News, releases and discussions</small></span>
      <span class="landing-hub-arrow" aria-hidden="true">↗</span>
    </a>
    <a class="landing-hub-card" href="https://hsvds.ru/signup/?refid=20250713-2415361-221" target="_blank" rel="noopener noreferrer sponsored">
      <span class="landing-hub-mark" aria-hidden="true">VPS</span>
      <span class="landing-hub-copy"><strong>Russian VPS for a cascade</strong><small>HSVDS · from RUB 185.76/month · 20% bonus on your first deposit</small></span>
      <span class="landing-hub-arrow" aria-hidden="true">↗</span>
    </a>
    <a class="landing-hub-card" href="support/">
      <span class="landing-hub-mark" aria-hidden="true">♥</span>
      <span class="landing-hub-copy"><strong>Support development</strong><small>Free to use. Contributions are optional</small></span>
      <span class="landing-hub-arrow" aria-hidden="true">→</span>
    </a>
  </div>
  <p class="landing-hub-note">The HSVDS link is a referral link. The hosting provider sets the <a href="https://hsvds.ru/referral/" target="_blank" rel="noopener noreferrer">bonus terms</a>.</p>
</aside>

</div>

## What's already taken care of {#capabilities}

You do not need to work out how to integrate the panel, connections, certificates, backups and system security on your own. The project handles these tasks together, and each feature comes with an explanation of what it does.

<div class="grid cards landing-capabilities" markdown>

-   :material-shield-check:{ .lg .middle } **VPS security and automatic updates**

    Additional SSH protection, encrypted server DNS and scheduled security updates. You can enable these features during installation.

    [What's protected](#vps-security)

-   :material-shield-lock:{ .lg .middle } **Personal DNS with ad blocking**

    Optionally deploy AdGuard Home, configure DNS query filtering and connect your devices over an encrypted channel.

    [Why use personal DNS?](#personal-dns)

-   :material-backup-restore:{ .lg .middle } **Full Backup and client transfer**

    Restore the entire working stack on another VPS or transfer just the clients to a fresh installation of the project.

    [How recovery works](#client-transfer)

-   :material-source-branch:{ .lg .middle } **Cascade across two VPS instances**

    Connect to one server and access the internet through another, for example in a different country. Configure the cascade from the menu.

    [How a cascade works](#cascade)

-   :material-send:{ .lg .middle } **Telegram web proxy with HTTPS**

    Install your own Telegram proxy through the menu: real HTTPS, Telemt and a fully functional multi-page website on the same nginx server. A Russian VPS can use an existing cascade.

    [Set up a Telegram web proxy](guides/telegram-web-proxy.md)

-   :material-update:{ .lg .middle } **Update without reinstalling**

    Update the project directly on a running VPS while keeping clients, subscriptions and your settings. Available for compatible installations from v3.0.0 onward.

    [How to update](#project-update)

</div>

## Two projects for your VPS {#choose-project}

3X-UI AUTO NGINX remains our main project. If you do not need a web panel, we also offer a compact Xray-core alternative.

![Two projects: the full-featured AUTO NGINX web panel and compact XRAY AUTO LITE](assets/readme/project-choice.png)

<div class="grid cards landing-two-columns" markdown>

-   :material-monitor-dashboard:{ .lg .middle } **3X-UI AUTO NGINX**

    **Our main project.** 3x-ui web panel, REALITY, XHTTP and Hysteria2, flexible routing, backups and additional features. For users who value convenient administration and control over their server.

    [Install AUTO NGINX](start.md){ .md-button .md-button--primary }

-   :material-console:{ .lg .middle } **XRAY AUTO LITE**

    **A lightweight alternative.** Xray-core and Nginx without a web panel, one or two domains, REALITY Vision and XHTTP, individual subscriptions, VPS protection and updates without reinstalling.

    [Learn about XRAY AUTO LITE](guides/xray-auto-lite.md){ .md-button }

</div>

Both projects are free. [Compare their features and choose the right one for you](guides/xray-auto-lite.md#compare-projects).

<section class="vpm-feature" id="premium-manager">
  <div>
    <strong class="vpm-wordmark">VPS PREMIUM MANAGER</strong>
    <h2>All your apps in one menu</h2>
    <p>Install what you need today and add more services without reinstalling Ubuntu.</p>
    <p>Your subscription includes updates, original guides and support in a private Telegram group.</p>
    <a href="premium/" class="vpm-action">Explore Premium →</a>
  </div>
  <div class="vpm-sample">
    <div><b>› vpm</b><span>Choose a section</span></div>
    <details name="vpm-tour" open>
      <summary>Apps</summary>
      <p>Choose 3X-UI or Xray. Add Telegram Proxy and AdGuard Home in either order.</p>
    </details>
    <details name="vpm-tour">
      <summary>Update center</summary>
      <p>Compare versions and choose what to update. Updating VPM leaves your apps running.</p>
    </details>
    <details name="vpm-tour">
      <summary>Backup</summary>
      <p>Back up all installed apps in one archive. Move settings, clients and subscriptions to another VPS.</p>
    </details>
    <details name="vpm-tour">
      <summary>VPS settings</summary>
      <p>Enable Ubuntu security updates and NGINX stable updates. Choose a reboot time.</p>
    </details>
  </div>
</section>

## Enhanced VPS security {#vps-security}

<small class="landing-section-note">Optional configuration · Recommended for your first installation</small>

Renting a VPS is easy. Working out how to secure SSH access, where DNS queries go, which updates to install and why a kernel update might require a reboot is harder. We included these tasks in the installer so beginners do not have to piece together their own security setup from a dozen separate tutorials.

**When you enable enhanced security, the installer:**

- Configures **Fail2ban** to limit repeated failed SSH login attempts, using the server's actual SSH port.
- Configures **encrypted DNS for the VPS itself** using DNS-over-TLS (DoT), protecting server queries in transit.
- Enables **automatic security updates** from the operating system repositories. The server can receive fixes for nginx, system packages and the Linux kernel without daily manual checks.
- Schedules **overnight reboots when required after updates** so that new kernels and system fixes take effect without manual intervention.

**Why automatic updates matter in practice.** On November 19 and 20, 2026, Canonical released [nginx security fixes](https://ubuntu.com/security/notices/USN-9159-1) and [an additional set of updates](https://ubuntu.com/security/notices/USN-9182-1) for Ubuntu 24.04 and 26.04. The fixes included problems with request processing and TLS connections. On November 18, Ubuntu also fixed a [needrestart vulnerability](https://ubuntu.com/security/notices/USN-9151-1) that allowed local privilege escalation. The automatic security update mechanism configured by our installer retrieves fixes like these from the Ubuntu repositories on schedule.

**Everything is scheduled for you:** package list updates at **02:30**, security updates at **02:50**, and a reboot if needed at **04:38**, all in the VPS's local time. This covers nginx, system library and kernel fixes published in the operating system's security repositories. A reboot interrupts active connections while the server restarts.

The project also configures a minimum connection tracking table size (conntrack) based on available RAM and rate-limits heavy HTTP traffic to managed cover websites. These measures require no additional user configuration.

We also preserve SSH access when configuring the firewall and place the panel and subscriptions behind HTTPS and nginx, keeping internal service ports inaccessible directly. **We recommend using an SSH key instead of a password to log in.** Our dedicated guide explains how to set up a key using Termius or PowerShell on Windows 11.

[Learn about VPS security](guides/security.md){ .md-button }
[Set up an SSH key](guides/ssh-keys.md){ .md-button }

## Protection and personal DNS {#personal-dns}

When you open a website, your device first queries a DNS server to find its IP address. These queries can reveal which domains you visit, and an ordinary DNS server may apply filtering you do not want. The project offers **two distinct levels of DNS protection**.

<div class="grid cards landing-two-columns" markdown>

-   **1. DNS for the VPS itself**

    When enhanced security is enabled, the server sends global DNS queries using DoT. This protects them against observation and tampering in transit to the DNS provider.

-   **2. Your own AdGuard Home**

    The installer creates a personal DNS server with a web interface. Choose filtering lists, inspect device queries and block ads and tracking domains.

</div>

For your devices, we configure **DNS-over-HTTPS (DoH)** through your server's HTTPS domain. New installations receive a randomized DoH path. You can optionally assign individual ClientIDs to different devices. Android also supports **Private DNS via DoT** using your own domain. The dedicated guide explains the setup and the differences between DoH and DoT step by step.

[Set up personal DNS](guides/dns.md){ .md-button }
[Configure ClientID (optional)](guides/dns.md#doh-clientid){ .md-button }

## Full Backup and preserving clients {#client-transfer}

<small class="landing-section-note">Backup / Restore v3 · Client and subscription transfer since v2.8.0</small>

**You can restore your entire server on another VPS.** A full backup preserves managed 3x-ui, Xray and nginx data, certificates, connection settings, clients and optional project components, including AdGuard Home and Cascade. If you want to move to another hosting provider or your server fails, get a new VPS with the same OS version and architecture, restore the Backup and point your domains to the new IP. You will get your working proxy stack and its settings back, rather than an empty panel.

**What if you want to install a new version of the project from scratch?** In v2.8.0, we added **Restore clients and subscriptions** for this purpose. A fresh installation generates new random subscription paths, but the import operation **fully restores the previous shared RAW and JSON paths from Backup v3**. Clients receive the appropriate connections from the new server while retaining their identifiers and credentials.

**You do not need to issue new subscription links to users:** keep the existing panel domain and point its DNS record to the new VPS. The link path stays the same, and the subscription contains connections from the new installation. If you change the domain itself, users will need a new subscription URL.

Our guide covers **both scenarios** in detail: how to save a full archive and restore the server with another hosting provider, and how to transfer clients into a new installation without replacing its fresh settings.

[Full Backup and Restore on another VPS](guides/backup.md){ .md-button }
[Transfer clients and subscriptions](guides/backup.md#import-clients){ .md-button }
[Migrate from 2.x to a new version](guides/update.md#client-reinstall){ .md-button }

## Update the project without reinstalling {#project-update}

Compatible installations starting with version 3.0.0 can receive new project features directly on an already configured VPS. Download the latest manager and choose **7. Update**. It checks compatibility, creates a backup before making changes and updates the managed configuration and outdated components to verified versions. A verified panel version and an equal or newer Xray core are retained along with clients, subscriptions, keys and user settings.

You do not need to repeat the installation or manually rebuild your cascade and routing rules. If your installation is still on 2.x, moving to v3.0.0 requires a fresh installation with client transfer.

**Do not run an old saved copy of the manager to update the project, and do not choose Installation on a working server.**

[How to update](guides/update.md){ .md-button }

## Change domains without reinstalling the server {#domain-change}

A domain may stop working, become blocked or pass to another owner if you fail to renew the registration in time. Losing all your clients, settings and statistics because of a domain change is the last thing you want.

The manager includes a dedicated **Change Domains** operation. It lets you replace the panel domain, the REALITY domain or both without a full reinstallation. The project creates a Backup v3 before changing anything, then updates the managed settings and certificates. You need new DNS records, and some users may have to update their subscription or connection addresses after the change. The optional Vision domain is not changed by this operation.

This way, you can move the panel and connections to new names while preserving clients and the server you have already configured.

[Step-by-step domain changes](guides/domains.md){ .md-button }

## Connections for different network conditions {#connections}

Your internet provider, mobile network and server reachability can affect individual protocols. Rather than offering just one connection option, the installer creates **REALITY, XHTTP and Hysteria2**. You can also enable XTLS Vision, WebSocket, Trojan gRPC, AmneziaWG and a dedicated XHTTP profile for CDN use. The latter requires you to configure your CDN provider separately.

**nginx has a specific job here:** it handles HTTPS traffic for the panel and subscriptions, serves the cover website and routes TCP connections for REALITY and other components. Hysteria2 uses UDP/443. Let's Encrypt certificates are issued and renewed automatically by Certbot without stopping nginx.

<div class="landing-route" aria-label="Example cascade route">Your device <span aria-hidden="true">→</span> Entry VPS <span aria-hidden="true">→</span> Exit VPS <span aria-hidden="true">→</span> Internet</div>

### Cascade across two VPS instances {#cascade}

If connecting to a nearby server is more convenient but you need to access the internet through a different country, use a **cascade**. Your devices connect to the entry VPS, and traffic selected by routing rules is forwarded to the exit VPS. Configuration is available in the menu without having to write Xray routing rules yourself. Both servers must run our project.

Cloudflare WARP is a separate feature that routes selected destinations through Cloudflare. Choose WARP = **N** on the cascade entry VPS; you may enable it on the exit VPS. This keeps both mechanisms in their proper roles.

[Full cascade guide](guides/cascade.md){ .md-button }
[More about connections and nginx](guides/connections.md){ .md-button }

Which transport should you use at home, on a mobile network or on a router? We explain the benefits of each technology and how our project implements them. Our client guide also covers apps for different devices, including the ones we use in our own tests.

[REALITY, XHTTP or Hysteria2](guides/protocols.md){ .md-button }
[Best Xray clients](guides/clients.md){ .md-button }

### Your own Telegram web proxy {#telegram-web-proxy}

Telegram WEB Proxy uses real HTTPS to carry messenger traffic. Our separate project, **Telegram Web Proxy Manager (TWPM)**, installs Telemt, issues a certificate and creates a fully functional cover website with several pages and its own design.

Ordinary visitors see the website in their browser, while Telegram uses the proxy on the same domain with an access secret. Everything runs through the existing nginx setup on TCP/443; no additional VPS or web server is required.

If Telegram is not directly reachable from a Russian VPS, you can route Telemt through an existing 3X-UI AUTO NGINX cascade. This requires only a local Xray inbound and one routing rule.

[Install a Telegram web proxy](guides/telegram-web-proxy.md){ .md-button }
[Configure it on a Russian cascade entry server](guides/telegram-web-proxy.md#cascade-socks){ .md-button }

## From a fresh VPS to your own connection {#getting-started}

<div class="grid cards landing-steps" markdown>

-   **01. Prepare the server**

    You need a fresh VPS running Ubuntu 24.04/26.04 LTS or Debian 13, SSH access and domains for the panel and REALITY.

-   **02. Answer the prompts**

    The installer offers seven main settings. The guide explains what to choose and why.

-   **03. Connect your device**

    If you choose, the script creates your first client and displays an HTTPS subscription link for a compatible app.

</div>

!!! warning "Installation is not an update"
    On an existing VPS, **Installation** replaces managed data after confirmation. To update a compatible installation, use [7. Update](guides/update.md#why-no-update). Changing domains, performing a full Restore and transferring clients also have dedicated menu options. **Save a backup outside the VPS before making any changes.**

[Open the step-by-step installation guide](start.md){ .md-button .md-button--primary }
[All guides](guides/index.md){ .md-button }
[Stable release on GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest){ .md-button }

<p class="landing-endnote">The project is free and open source. It is based on 3x-ui-pro, uses the official <a href="https://github.com/MHSanaei/3x-ui">3x-ui</a> panel and respects the rights of third-party component authors. <a href="https://github.com/xPROMSx/3x-ui-auto-nginx">Source code and licenses</a>.</p>
