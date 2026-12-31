<div align="center">

[🇷🇺 Русский](README.md) · 🇬🇧 **English** · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · [🇨🇳 简体中文](README_ZH_CN.md) · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>

<img src="docs-site/assets/readme/architecture-en.png" width="900" alt="3X-UI AUTO NGINX. Ready-to-use proxy server on your VPS">

<h1 align="center">3X-UI AUTO NGINX</h1>

<a id="automated-3x-ui-and-xray-installation-on-your-vps-with-nginx"></a>

<h2>Automated 3x-ui and Xray-core installation on your VPS</h2>

<p>VLESS REALITY · XHTTP · Hysteria2 · Nginx</p>

[![Install](https://img.shields.io/badge/INSTALL-F57833?style=for-the-badge)](#installation)
[![Maintenance](https://img.shields.io/badge/MAINTENANCE-356FA8?style=for-the-badge)](#installation-vs-update)
[![Documentation](https://img.shields.io/badge/DOCUMENTATION-7046A8?style=for-the-badge)](https://xpromsx.github.io/3x-ui-auto-nginx/en/)
[![Support project](https://img.shields.io/badge/SUPPORT_PROJECT-EA4AAA?style=for-the-badge)](#support-development)

[![Releases](https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Downloads](https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=Downloads)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)](#technical-details)
[![Debian](https://img.shields.io/badge/Debian-13-A81D33?logo=debian&logoColor=white)](#technical-details)

[📣 Telegram channel](https://t.me/promsdev) · [📚 All project and 3x-ui guides](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs-site/assets/readme/vpm-en-light.png" />
    <img src="docs-site/assets/readme/vpm-en-dark.png" width="900" alt="Try the VPS PREMIUM MANAGER demo in your browser">
  </picture>
</a>

</div>

**3X-UI AUTO NGINX** is a free installer for [3x-ui](https://github.com/MHSanaei/3x-ui) and Xray on your VPS. Start with a clean server and two domains or subdomains. The installer configures Nginx, HTTPS, REALITY, XHTTP, and Hysteria2. If you create the first client during setup, you get a subscription link at the end.

> [!IMPORTANT]
> **Always download the [latest stable manager](#download-manager) before maintenance.** Running `bash x-ui-latest.sh` does not update the saved script.
>
> **You can keep your working server as it is.** In v3.3.0, option 7 updates compatible installations to that version. In v3.4.0, it opens VPS PREMIUM MANAGER. [See how to maintain an existing server](#installation-vs-update).
>
> Disable any preconfigured inbounds you no longer use. Keep the inbounds and their associated Host records.

<a id="-why-this-project"></a>
<a id="why-this-project"></a>

## ✨ Why this project?

<div align="center">

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/start/"><img src="docs-site/assets/readme/install-en.png" alt="Quick start. A working server and subscription in minutes" width="400"></a>
<a href="#cover-sites"><img src="docs-site/assets/readme/web-en.png" alt="Complete cover websites and HTTP/3" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><img src="docs-site/assets/readme/cascade-en.png" alt="Cascade, flexible routing and failover" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><img src="docs-site/assets/readme/security-en.png" alt="VPS security. HTTPS, firewall and rate limiting" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/"><img src="docs-site/assets/readme/backup-en.png" alt="Backup and restore. Restore the project or transfer clients and subscription paths" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><img src="docs-site/assets/readme/dns-en.png" alt="Personal DNS. AdGuard Home, DoH and DoT" width="400"></a>

</div>

### What you get

- **A working proxy server without manual setup.** REALITY, XHTTP and Hysteria2 are already configured. At the end of installation, you receive the panel address and, if you create your first client, a subscription link. WebSocket, Trojan gRPC, XTLS Vision, AmneziaWG and CDN-ready XHTTP are optional. Everything runs on nginx and Xray, without Docker or additional web servers.
- **Full-featured cover websites.** Instead of a default placeholder, your domains serve multi-page websites with navigation, articles and illustrations. At least 2,592 design and text combinations are available. Hysteria2 serves the same website for ordinary HTTP/3 requests.
- **One menu to manage your server.** Change panel and REALITY domains without reinstalling, create backups, set up Cascade and view service addresses. Let's Encrypt certificates renew automatically without stopping nginx.
- **Cascade, routing and failover.** Connect VPS instances in different countries, send Russian traffic directly from the entry server and other matching traffic through the exit server. Add your own outbounds, routing rules and balancers.
- **Backups and client transfer.** Full Backup v3 restores the previous configuration. When upgrading from 2.x or deliberately starting with a fresh installation, transfer clients, expiry dates, limits and previous subscription paths separately. After a successful transfer, users can keep their URLs if you retain the panel domain and relevant subscription types.
- **VPS security.** The panel and subscriptions use HTTPS without exposing internal service ports. UFW preserves SSH access, and nginx rate-limits excessive requests to public websites without affecting proxy connections. Optionally enable Fail2ban, encrypted server DNS and automatic security updates.
- **Personal DNS and Telegram WEB proxy.** AdGuard Home helps block ads and tracking on your devices via DoH and optional DoT. The separate Telegram Web Proxy Manager is available directly from the main menu, including setup through a cascade exit.

**The project is completely free.** All features are available without mandatory subscriptions or paid restrictions.

<p align="center">
<a href="docs/SUPPORT.en.md"><img src="docs-site/assets/readme/support-en.png" alt="Support project development. Your support helps cover test VPS costs, ship new features and keep the documentation up to date." width="586"></a>
</p>

## 📚 Where to start

| Your goal | Guide |
| --- | --- |
| Install the project for the first time | [Getting started](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/) |
| Maintain an existing server | [Component updates and migration](#installation-vs-update) |
| Back up or transfer your data | [Backup, Restore and clients](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/) |
| Set up personal DNS and DoH in Happ | [AdGuard Home and personal DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) |
| Connect two VPS instances in a chain | [Cascade](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| Run your own Telegram proxy | [Telegram WEB proxy](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/) |

[All guides and tutorials](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/) · [Latest release](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest)

<a id="installation"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## 🚀 Quick start

**You will need:**
- A clean VPS running Ubuntu 24.04, Ubuntu 26.04 or Debian 13.
- Two distinct domains or subdomains with DNS records pointing to the VPS IP: one for the panel and one for REALITY.
- Inbound TCP/80, TCP/443 and UDP/443. TCP/853 is needed only for DoT.
- SSH access with root privileges. If you logged in as a regular user with sudo access, run `sudo -i` on the VPS.

If this is your first server, follow the [step-by-step installation guide](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/), including domain preparation and your first connection.

> [!CAUTION]
> **After confirmation, option 1 (Installation) deletes the previous managed configuration and the 3X-UI database.** Use it on an existing VPS only for a full reinstall. Save a backup off the VPS first and review [how to transfer clients](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients).

Run **on the VPS as root**:

<a id="download-manager"></a>

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

Choose your language (**1 - English**) and select **1 - Installation** if the VPS is clean. Once installation finishes, save the panel credentials and subscription link, connect from your device and check internet access.

### One manager for your server

<p align="center">
<img src="docs-site/assets/readme/menu-en.png" alt="3X-UI AUTO NGINX main menu with VPS PREMIUM MANAGER as option 7" width="512">
</p>

*The screenshot shows the v3.4.0 menu on `main`. In v3.3.0, option 7 is Update.*

Run the manager without arguments in an interactive SSH session. You can change the panel and REALITY domains, create and restore backups, configure a cascade, and set up Telegram Web Proxy Manager. Option 6 shows service addresses and usernames. Passwords stay hidden.

<details>
<summary><strong>Fallback download - if GitHub Releases is unavailable</strong></summary>

The `main` branch contains an alpha version of the project. Installing it is not recommended. For ordinary installation, use the stable release from the main command above.

```bash
curl -fSL https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/main/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</details>

<a id="installation-options"></a>

### What to choose during installation

The installer asks seven main questions. The following answers suit most users:

| # | Question | Recommendation |
| --- | --- | --- |
| 1 | Panel domain | Your first domain |
| 2 | REALITY domain | Your second domain |
| 3 | Enhanced VPS security | `Y` |
| 4 | Additional connections | `N` if not needed |
| 5 | Russian websites via WARP | `N` for a typical international installation, **`N` for a cascade entry VPS** |
| 6 | AdGuard Home | `N` unless you need personal DNS |
| 7 | Client and subscription | `Y` on first installation, `N` when transferring clients |

[Explanation of all installer prompts](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/).

<details>
<summary><strong>Domains, startup parameters and additional options</strong></summary>

<a id="1--3x-ui-panel-domain"></a>

### 1. 🌐 3X-UI panel domain

The address of the panel, subscriptions and additional HTTPS services.

Sign in using the full HTTPS URL, including the path shown under **6. My server details**. The domain root opens the cover site.

<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

### 2. 🛰️ VLESS REALITY domain

A separate domain for the REALITY connection. Both domains must point to the VPS.

**Warning:** launching with arguments starts Installation immediately. Do not do this on a working VPS without preparing for reinstallation and saving a Backup outside the VPS. On a clean VPS, you can supply the domains in advance:

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh -subdomain panel.example.com -reality_domain reality.example.com
```

Replace the examples with your own domains. The language selection and main menu are skipped; the remaining prompts are interactive.

<a id="3--enhanced-vps-security"></a>

### 3. 🔐 Enhanced VPS security

Answering `Y` enables Fail2ban, encrypted DNS for the VPS itself and automatic security updates. Package lists refresh at 02:30, security updates install at 02:50, and the server reboots at 04:38 if required, all in the VPS's local time, **even if there are active connections**. A 1 GiB swap file is created when conditions permit, independently of this choice. SSH authentication is not changed. [VPS security settings](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/).

### 4. 🧩 Additional connections

REALITY, XHTTP and Hysteria2 are always created. Answer `Y` to select other options individually.

#### 4.1. WebSocket and Trojan gRPC

Both are created and enabled together if you select this option.

<a id="4--vless-xtls-vision"></a>

#### 4.2. 🔗 VLESS XTLS Vision

Requires a third domain with a DNS record pointing to the VPS. Its certificate and nginx configuration are handled automatically.

Disabling Vision in the panel takes its site offline until you enable Vision again. On new installations the REALITY site stays online when REALITY is disabled.

<a id="5--amnezia-wg"></a>

#### 4.3. 🔑 Amnezia WG

AmneziaWG 3.1 uses UDP/8443. The UFW rule is added automatically. Create a separate client in the panel and obtain the configuration for Amnezia. The initial client created by the installer does not include AmneziaWG.

<a id="xhttp-cdn"></a>

#### 4.4. 🌐 VLESS + XHTTP for CDN

> `Add an additional CDN-compatible XHTTP connection? [y/N]:`

Additional VLESS ML-KEM-768 native encryption is enabled by default between the client and Xray, with Vision support. The client core must support VLESS Encryption; encryption can be disabled in the panel.

*Optional connection · Not installed by default (`N`)*

A separate VLESS connection with XHTTP in packet-up mode is prepared for CDN use. It is created disabled in the 3X-UI panel.

It uses the existing HTTPS panel domain, so no additional domain or certificate is needed. Once enabled, it can also be used directly, without a CDN.

To use a CDN, configure your CDN provider separately and adjust the Host settings in 3x-ui. The installer does not configure the CDN itself; it provides a prepared server profile.

---

<a id="warp-ru"></a>

### 5. 🌐 Russian websites via Cloudflare WARP

Answering `Y` creates the `warp-masque` outbound and routing rules for Russian destinations and selected services. This is not a system-wide VPN: only matching Xray traffic exits through Cloudflare. The installer registers a device with Cloudflare and accepts its terms of service. **Choose N on a cascade entry VPS**; WARP is allowed on the exit VPS. The default is N in English and Y in Russian. [Connections and WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/).

<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>

### 6. 🛡️ AdGuard Home + DNS-over-HTTPS and DNS-over-TLS

Personal DNS for your devices with ad filtering. It uses the panel domain, so no additional domain is required. The DoH address and panel credentials are displayed after installation; save the password. Later, addresses are available under **6 - My server details**. For ordinary personal use, the generated random DoH address is sufficient; do not publish it. You can optionally configure ClientID and an allowed-client list, especially on older installations with a predictable `/dns-query` path. DNS for the VPS itself and client apps is not automatically switched to AdGuard Home. [AdGuard Home guide](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/).

#### 6.1. DNS-over-TLS (DoT)

Suitable for Android's Private DNS feature. It also opens TCP/853. **DoT is available to anyone who knows your server's address:** nginx forwards requests from 127.0.0.1, so ClientID does not work. If you only need DoH, leave this option at N. [Set up or disable DoT](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot).

<a id="7--automatic-client-and-subscription"></a>
<a id="8--automatic-client-and-subscription"></a>

### 7. 👤 Automatic client and subscription

Choose Y to create your first client, or N if you plan to restore clients from a Backup. Add the subscription link to a compatible app.

</details>

After installation, store panel credentials, subscriptions and additional service addresses securely. If the installer reports that an initial reboot is required, reboot manually at a convenient time.

<a id="installation-vs-update"></a>

## 🔄 Update the project or migrate to a new version

**No reinstall is required to keep your server running.** Downloading the manager only replaces the script. Starting with v3.4.0, the project no longer includes an in-place updater. Domain changes, backups, and restores remain available without a subscription.

**Maintaining 3x-ui and Xray.** Save a Backup v3 archive off the VPS first. Use the built-in 3x-ui updater for the panel and select the Xray core version in the panel. Compatibility is tested with specific versions, standard paths, and SQLite. Afterward, sign in to the panel and test a client connection.

**To keep clients on a fresh installation**, download a Backup v3 archive first. Skip creating the first client during setup. Choose **[3] Backups → [4] Restore clients and subscriptions**. Keep the original panel domain and subscription types to preserve subscription URLs. [Step-by-step guide](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients).

<a id="update-in-place"></a>
<a id="updating-the-project"></a>

### Update without reinstalling

**Only for upgrades to [v3.3.0](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/tag/v3.3.0).** This is the last release with option 7 (Update). For compatible installations starting with v3.0.0, follow the instructions and command in those release notes. The manager checks compatibility and creates a backup before making changes. This option cannot upgrade a server to v3.4.0. [v3.3.0 compatibility requirements](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes).

> [!CAUTION]
> Save a backup off the VPS first. Manual changes to managed configurations can be overwritten. If you see `ROLLBACK UNVERIFIED`, keep the backup and recovery files and do not reinstall. If **[R] Recover interrupted Update** appears, read the warning before confirming. Recovery may stop services and roll back data. [Recovery in v3.3.0](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error).

<a id="update-from-2x"></a>

### Migrate from 2.x

Migrating from an older installation requires a compatible Backup v3 archive, available since v2.4.0. Save routing and cascade settings separately. Reapply them after transferring clients and test the connections.

**[Fresh installation and client recovery](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)**

If you need to recover the previous configuration or move the entire stack to a compatible VPS, use [full Backup Restore](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore).

<a id="cover-sites"></a>

## 🌐 Cover websites and HTTP/3

During installation, the project automatically creates **full-featured multi-page websites** on the panel and REALITY domains, and a separate website for optional XTLS Vision. At least 2,592 design and text combinations are available, with working navigation, illustrations and mobile-friendly layouts. Names, colors and content are personalized during installation.

Ordinary HTTPS requests and unauthenticated Hysteria2 HTTP/3 requests on the REALITY domain receive the same website. The panel and subscriptions are not exposed through the public HTTP/3 cover. The selected website is preserved during Backup/Restore and domain changes.

**Protection against excessive HTTP requests.** On new installations from v2.9.0, nginx rate-limits requests to managed public websites: 20 requests per second per IP per site and 200 per second per site overall, with short bursts allowed. Requests exceeding the limits receive HTTP 429 with a matching error page. These limits do not apply to proxy connections, the panel, subscriptions, AdGuard Home or Telegram WEB proxy. This is not a replacement for full DDoS protection.

<a id="-connection-profiles"></a>
<a id="connection-profiles"></a>

## 🚀 Connection profiles

| Connection | Created when |
| --- | --- |
| VLESS + REALITY | ✅ Always, enabled |
| VLESS + XHTTP | ✅ Always, enabled |
| Hysteria2 | ✅ Always, enabled |
| VLESS + WebSocket (TLS) | Optional |
| Trojan + gRPC | Optional |
| VLESS + XTLS Vision | Optional, requires a third domain |
| AmneziaWG | Optional, separate client |
| VLESS + XHTTP for CDN | Optional, disabled until configured |

[Understand connections, nginx and WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/). Compatibility depends on your client app and network; you do not need to enable every additional profile.

<a id="subscriptions"></a>

### Subscriptions

One personal HTTPS link contains the client's supported profiles. After changing settings, refresh the subscription in the app. Standard subscriptions, JSON and Mihomo/Clash are available depending on panel settings; `provider=1` returns the original subscription for proxy providers.

<a id="nodes"></a>

## 🌐 Manage multiple VPS servers with 3x-ui nodes

Add other 3x-ui panels as nodes in your main panel. Manage inbounds and clients across multiple servers from one place, and combine connections from different VPS instances in a single subscription. You can add new connections without changing existing subscription URLs.

Nodes manage panels and subscriptions; Cascade determines traffic routes. Add new connections first, verify that client apps have received them and can connect, then remove old assignments if needed. Before updating each panel, create a backup on its VPS and download it.

[Step-by-step guide to adding a second VPS as a node](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/).

<a id="change-domains"></a>

## 🌐 Change domains

In the main menu, select **2 - Change Domains**. Change the panel domain, REALITY domain or both without reinstalling. The new domains must point to the current VPS, and TCP/80 must be reachable for certificates. The previous domains may no longer resolve or may point to a different server.

The manager creates a Backup v3 automatically, prepares certificates and updates the configuration while preserving clients, settings and statistics. The Vision domain is unchanged. Afterwards, update affected subscription links, profiles and DNS addresses.

[Step-by-step domain changes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/) · [Technical details and recovery](docs/MANAGER.md#change-domains). If you see `ROLLBACK_UNVERIFIED`, stop and preserve the Backup and recovery data.

<a id="backup--restore"></a>
<a id="backup-restore"></a>

## 💾 Backup / Restore

All operations are available under **3 - Backups**. Backup v3 archives are stored in `/var/backups/x-ui/`. Keep a copy outside the VPS: archives contain passwords, private keys and client data.

| Your goal | Guide |
| --- | --- |
| Create and download a Backup | [Create a backup](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) |
| Return to a previous state or move the entire stack | [Full Restore](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) |
| Preserve users and subscription paths in a fresh installation | [Client transfer](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) |

<a id="restore-on-new-vps"></a>
<a id="recovery-on-a-new-vps"></a>

### Recovery on a new VPS

Full Restore requires the same OS, OS version and architecture as the archive. Upload the Backup to a clean VPS, download the latest manager and choose **3 - Backups → 3 - Restore backup**. Do not install the project beforehand. The manager prepares components and restores the stack. If needed, point the previous domains to the new IP. Save all important data on the destination VPS before a full Restore.

On a clean OS, the manager waits for automatic system updates (up to 60 minutes); do not reboot during this time. Restore only your own trusted archives. TWPM is managed separately; full Restore is blocked on a destination VPS with TWPM installed. The current manager supports Backup v3 (created since project v2.4.0); older archive formats are unsupported. Do not use full Restore as an update to a newer project version.

<details>
<summary><strong>Commands for experienced users and emergency extraction</strong></summary>

If the utility is already installed, run **on the VPS as root**:

```bash
x-ui-backup backup
x-ui-backup list
```

**Warning:** full Restore replaces managed data. Unlike the menu, this command does not enable UFW or configure additional Security settings. To restore a selected trusted archive:

```bash
x-ui-backup restore /var/backups/x-ui/ARCHIVE_NAME.tar.gz
```

If Restore is unavailable, extract files into a new directory without starting services or installing packages:

```bash
x-ui-backup extract /path/to/archive.tar.gz ./recovered-backup
```

Bash, Python 3 and access to the archive and destination are required; root is not necessary. Original paths are preserved under `files/` and links are skipped. Do not copy extracted secrets or old configuration files over a working server without checking them.

</details>

<a id="restore-clients"></a>

### Restore clients and subscriptions

A fresh installation generates random RAW and JSON paths. **4 - Restore clients and subscriptions** restores previous paths from Backup v3 and transfers client identifiers, credentials, status, expiry dates, limits and supported counters. If the transfer succeeds and you keep the panel domain and subscription types, the previous URLs work.

Clients are assigned to all eligible active local inbounds of the new installation, rather than their former individual inbounds. Verify their assignments. Server keys, connection settings, outbounds, routing and other components remain new. AmneziaWG uses addresses from the current subnet. Existing clients with matching emails or subscription identifiers are not overwritten; check the report if the result is `PARTIAL`.

[Transfer clients and subscriptions](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) · [Migrate from 2.x to a new version](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)

<a id="cascade"></a>

## 🔗 Cascade between two servers

<p align="center">
<img src="docs-site/assets/readme/cascade-routing-en.png" width="900" alt="Devices connect to the entry VPS. Solid orange route: through the exit VPS. Dashed blue route: Russian resources directly through the entry VPS.">
<br><sub>Default routing: solid orange through the exit VPS, dashed blue directly to Russian resources.</sub>
</p>

Connect two VPS instances in a chain. Devices continue connecting to the entry server, and Xray chooses the onward route. By default, Russian domains and IPs from geodata use direct egress, while other matching traffic goes through the exit VPS. Set it up through **5 - Cascade**.

WARP must be disabled on the entry VPS and is allowed on the exit VPS. AmneziaWG is not routed through Cascade; QUIC over UDP/443 cannot pass through the Vision link. Earlier custom rules may change routing. There is no automatic backup exit if the main exit becomes unavailable unless you configure a balancer.

| Your goal | Guide |
| --- | --- |
| Connect two VPS instances | [Cascade across two VPS instances](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| Add another server via REALITY or XHTTP | [Add an outbound server](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/) |
| Select routes for websites, clients and inbounds | [Traffic routing](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) |
| Switch to a backup exit on failure | [Balancer and backup VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) |

<details>
<summary><strong>Set up Cascade, check its status, or disconnect</strong></summary>

### What you need

Two working project VPS instances, access to both panels and the latest manager. Save a Backup before changing anything. WARP must not be configured on the entry VPS.

### 1. Create a key on the exit server

Open **5 - Cascade → 1 - Create key (exit server)** and enter the panel credentials. The manager creates a dedicated `cascade` client and displays a secret `vless://` link. Copy it; do not publish it.

### 2. Connect the entry server

On the entry VPS, select **5 - Cascade → 2 - Connect exit server (entry server)**, enter its panel credentials and paste the key. The manager checks connectivity and creates `cascade-exit` and three CASCADE rules. Applying changes may briefly interrupt connections. If an error occurs, the manager reports the rollback result.

### 3. Check the status

On both VPS instances, open **5 - Cascade → 3 - Status**. Then check the public IP address on a device connected through the entry VPS.

### 4. Disconnect Cascade

Disable the entry role first through **5 - Cascade → 4 - Disable**. If the exit's `cascade` client is no longer needed by other servers, disable the exit role as well. If a balancer depends on Cascade, remove the dependencies first using the [guide](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/).

### What to know

Changing the exit VPS's domains may require reconnecting Cascade. If the exit becomes unavailable, check server status and routing; do not reinstall the entire stack.

### Backups

A full backup preserves cascade settings. If you transfer clients only, set up the cascade again. After a restore, verify connectivity between the servers.

</details>

<a id="-security"></a>
<a id="security"></a>

## 🔐 Security

Service interfaces are accessed through nginx and HTTPS; internal ports are not exposed directly. UFW accounts for SSH access before it is enabled. Enhanced security configures Fail2ban, encrypted DNS for the VPS itself and automatic security updates; a scheduled reboot when required may interrupt connections. Let's Encrypt certificates renew automatically without stopping nginx.

[Detailed VPS security guide](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/).

**Secure your SSH access.** The installer does not disable password login, to avoid locking you out:
- [Set up SSH keys](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/) using Termius or PowerShell.
- Verify a new key-based login before [disabling SSH password login](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/).

### Personal DNS

AdGuard Home blocks queries to known advertising and tracking domains, provides a query log and lets you choose DNS providers. You can enable it during installation. DoH receives a randomized URL, and ClientID can optionally be configured for access control and individual rules. DoT on TCP/853 does not provide the same per-client authorization and is publicly accessible. Devices and proxy apps must be configured separately to use your personal DNS. [Set up personal DNS and Android Private DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [DoH in Happ](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh).

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>

## ✈️ Telegram Web Proxy Manager

[Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager) is our separate free project for installing a Telegram WEB proxy on Ubuntu 24.04/26.04. It provides genuine HTTPS, Telemt, a complete cover website and Telemt updates with rollback. Open it through **4 - Telegram Web Proxy Manager** in 3X-UI; press Enter to confirm the first installation.

TWPM is not part of the base installation and is managed separately. Choose your scenario:

- [Standard installation on a VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install).
- [Installation on a Russian VPS with an exit server abroad](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks).

<a id="technical-details"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

## ⚙️ Technical details and compatibility

- **OS:** Ubuntu 24.04, Ubuntu 26.04 and Debian 13.
- **UFW:** allows 80/tcp, 443/tcp and 443/udp (8443/udp if AmneziaWG is selected, 853/tcp if DoT is selected). During installation, UFW is enabled only after checking SSH access; if it cannot be enabled safely, it remains disabled with a warning. After Restore through the menu, UFW can be enabled **only by separate choice** and after safety checks; the ordinary `x-ui-backup restore` command does not enable it.
- **Certificates:** Let's Encrypt webroot and `certbot.timer` renew certificates automatically without stopping nginx.
- **3x-ui version.** The installer uses tested versions of the panel and Xray by default. To select a different stable panel release, use `-version <tag>` (minimum v3.8.0). The installer warns you if compatibility has not been verified.

<a id="-credits--origins"></a>
<a id="credits--origins"></a>

## 🤝 Credits / Origins

The project is based on [3x-ui-pro](https://github.com/mozaroc/3x-ui-pro) by mozaroc, which originated from the [x-ui-pro](https://github.com/mozaroc/x-ui-pro) fork and traces back to [x-ui-pro](https://github.com/GFW4Fun/x-ui-pro) by GFW4Fun. The project is now developed independently. Since the fork was created, nginx/SNI routing and XHTTP configuration, TLS certificate issuance and automatic renewal, and Backup / Restore v3 with recovery and rollback have been substantially reworked. Hysteria2 on UDP/443 and in-place project updates that preserve data were added, and identified security issues were fixed.

The panel is provided by [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui). The rights of third-party component authors and their existing licenses are preserved.

Original xPROMSx developments and changes are licensed under [GNU GPL-3.0-only](LICENSE). Copyright (C) 2026 xPROMSx contributors. The license covers only our rights in these materials; it does not relicense inherited code or establish GPL status for the entire repository. The scope of our license and third-party components are described in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

**If you want to use our code.** To install and use the project, you do not need to do anything extra: it is free as before. If you publish your own version or incorporate our code into another project, keep the credit `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` in the README and on the installer startup screen or main menu, and clearly state that the version has been modified. Do not present our work as your own. Exact terms: [docs/NOTICE.md](docs/NOTICE.md).

If you want to distribute, translate or adapt our articles, see the [terms of use for project materials](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

<a id="windows-flag-emojis"></a>

## 🖥️ Country flags on Windows 11

If Chrome, Edge or Brave on Windows 11 displays country codes (`FI`, `DE`, `US`) instead of flags in the 3x-ui panel, use our small [**Flag Emojis Windows Installer**](https://github.com/xPROMSx/flag-emojis-windows-installer) project. It restores flag display, preserves the original Windows font and supports rollback.

## 💎 VPS PREMIUM MANAGER

Choose 3X-UI with a web panel or standalone Xray. Add Telegram Proxy and AdGuard Home as needed. Manage clients, update apps individually, and back up their settings in one archive from the same menu.

VPM is a subscription service. You can keep using 3X-UI AUTO NGINX for free.

[**Try the demo**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo) · [Compare features](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#compare) · [Transfer clients from AUTO NGINX](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)

<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>

## ❤️ Support Development

3X-UI AUTO NGINX and its documentation are completely free. Development includes new features, testing on different operating systems and real VPS instances, bug fixes, component updates and guides. Your support helps keep this work going.

<div align="center">

[![Donate via Tribute](https://img.shields.io/badge/DONATE_VIA_TRIBUTE-EA4AAA?style=for-the-badge)](https://web.tribute.tg/d/S0p)
[![Donate in Telegram](https://img.shields.io/badge/DONATE_IN_TELEGRAM-356FA8?style=for-the-badge)](https://t.me/tribute/app?startapp=dS0p)
[![All donation methods](https://img.shields.io/badge/ALL_DONATION_METHODS-355A78?style=for-the-badge)](docs/SUPPORT.en.md)

</div>

- **International:** [Tribute](https://web.tribute.tg/d/S0p), Visa and Mastercard. [Donate in Telegram](https://t.me/tribute/app?startapp=dS0p).
- **Russia:** SBP, Mir or your banking app through [CloudTips](https://pay.cloudtips.ru/p/9f240c8b).
- **Cryptocurrency:** [USDT, USDC, GRAM and Bitcoin](docs/SUPPORT.en.md#cryptocurrency).

[Support the project on our English website](https://xpromsx.github.io/3x-ui-auto-nginx/en/support/).

If you cannot contribute financially right now, [give the project a star](https://github.com/xPROMSx/3x-ui-auto-nginx), share it or report a bug. Thank you to everyone who helps develop 3X-UI AUTO NGINX.

<div align="center">

**Two domains. A few minutes. Your own 3x-ui / Xray server.**

[Installation](#installation) · [Maintenance](#installation-vs-update) · [Documentation](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [Releases](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [Issues](https://github.com/xPROMSx/3x-ui-auto-nginx/issues)

</div>
