---
title: "Install 3x-ui on Ubuntu and Debian: getting started"
description: "Step-by-step installation of 3X-UI AUTO NGINX on a fresh VPS: prepare domains, connect via SSH, configure Xray and test your first connection."
tags:
  - AUTO
hide:
  - tags
---

# Getting started: from a fresh VPS to your first connection

This guide covers **3X-UI AUTO NGINX**. For Premium, use [the VPM installation guide](premium/guide/setup.md).

Set up 3X-UI AUTO NGINX on a fresh VPS and connect your phone or computer. Need a server or a domain? [Start with VPS and domain setup](guides/vps-domain.md).

!!! danger "Already running AUTO NGINX?"
    To keep your clients and settings, [check how to update](guides/update.md). After confirmation, **1. Installation** replaces the panel database and nginx configuration. Before reinstalling, save a backup off the VPS.

If you prefer Xray without a web panel, [compare AUTO NGINX and XRAY AUTO LITE](guides/xray-auto-lite.md).

**Contents:** [What you need](#start-requirements) · [Connect via SSH](#start-ssh) · [Download the manager](#start-download) · [Answer the prompts](#start-questions) · [Verify the result](#start-check) · [Manage an existing VPS](#manage-vps).

<a id="start-requirements"></a>

## 1. What you need

- **A fresh VPS** running Ubuntu 24.04 LTS, Ubuntu 26.04 LTS, or Debian 13. When renting your virtual server, choose **amd64 (x86_64)**. AUTO NGINX 3.5.0 and later do not support ARM.
- **SSH access** - a remote terminal. You need to log in as `root` or as a user with `sudo` privileges.
- **One registered domain and two different subdomains**: one for the panel and subscriptions, and another for the connection. You do not need to buy two domains.
- **Internet-accessible ports** TCP 80 and 443, UDP 443. Some hosting providers require you to open them in their control panel as well. TCP 853 is needed only if you enable DoT for your devices.

!!! tip "Which operating system should you choose?"
    **Ubuntu 24.04 LTS** is a good starting point for beginners because it has long-term support and extensive documentation. Ubuntu 26.04 LTS and Debian 13 are also supported. Start with a genuinely fresh OS that does not already have third-party nginx, 3x-ui or other web services installed.

### Configure your domains

Suppose you own `example.com`:

| Purpose | Subdomain | DNS record |
| --- | --- | --- |
| Panel, subscriptions and HTTPS | `panel.example.com` | A → your VPS's IPv4 address |
| REALITY connection | `reality.example.com` | A → the same IPv4 address |

These are fictional names; replace them with your own. An **A record** maps a domain to an IPv4 address. If your domain has **AAAA records** for IPv6, they must point to a working IPv6 address on the same VPS. Otherwise, some devices will reach the wrong address.

Wait until the domains resolve to the correct IP. The installer obtains certificates automatically, but the panel domain must be reachable and TCP port 80 must be open to the internet.

<a id="start-ssh"></a>

## 2. Connect via SSH

Installation and all manager operations require `root` privileges (Linux administrator access). We recommend [Termius](https://termius.com/) or the built-in Windows SSH client.

**On your computer**, for example in PowerShell on Windows 11, run:

```powershell
ssh root@YOUR_VPS_IP
```

Replace `YOUR_VPS_IP` with your server's IP address. If your provider does not allow direct root login, connect using the account it provided, for example `ubuntu`:

```powershell
ssh ubuntu@YOUR_VPS_IP
```

Only if you logged in as a regular user with sudo privileges, run **on the VPS**:

```bash
sudo -i
```

Enter your account password if prompted. Before launching the installer, check that you are running as root:

```bash
whoami
```

The result should be `root`. Run the following commands **on the VPS as root**, not on your computer. When reconnecting as a regular user, run `sudo -i` again.

**We recommend setting up SSH key authentication.** The [dedicated guide](guides/ssh-keys.md) shows how to create and upload a key using Termius or PowerShell on Windows 11, verify login and keep access to the server.

!!! danger "Reinstalling deletes managed data"
    Downloading and opening the manager does not reinstall anything. Confirming **1. Installation** replaces the 3x-ui database and nginx configuration. For an existing server, see the [maintenance guide](guides/update.md).

<a id="start-download"></a>

## 3. Download and launch the installer

**On the fresh VPS as root:**

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

This command downloads the script from the **latest stable release**, then runs it. If the download fails, installation will not begin.

In the interactive menu, choose **1. English**, then **1. Installation**. Keep the SSH session open until installation finishes.

<a id="start-questions"></a>

## 4. Answer the installer prompts

The installer asks seven main questions. For a typical first server, we recommend the following answers:

| Question | Recommendation | Why |
| --- | --- | --- |
| **1. Panel domain** | `panel.example.com` | Hosts the panel, subscriptions and cover website |
| **2. REALITY domain** | `reality.example.com` | Separate name for the REALITY connection |
| **3. Enhance VPS security?** | **Y** | Fail2ban, encrypted server DNS and automatic security updates |
| **4. Set up additional connections?** | **N** | REALITY, XHTTP and Hysteria2 are created anyway |
| **5. Route Russian websites through Cloudflare WARP?** | **N** for a typical international installation or cascade entry server; **Y** if you specifically need WARP for Russian destinations | Russian destinations selected by routing rules see Cloudflare's IP |
| **6. Install and configure AdGuard Home?** | **N** unless you need personal DNS | Not required for the proxy to work |
| **7. Create a client and display a subscription link?** | **Y** | Get a link to connect your phone or computer immediately |

### VPS security {#3-why-we-recommend-enhanced-vps-security}

**Recommendation: Y.** Extra security is particularly useful if this is your first server.

- **Fail2ban** temporarily blocks sources of repeated failed SSH login attempts. The installer does not disable password login or replace SSH keys. You can set up key authentication yourself later and disable password login after verifying access.
- **DNS-over-TLS (DoT) for the VPS itself** encrypts the server's global DNS queries via Cloudflare and Google. It is **not** a DNS server for your devices. Individual network interfaces may use their own DNS settings.
- **Security updates** run automatically. In the VPS's local time: package lists refresh at **02:30**, and updates install at **02:50**. If a reboot is required, it may happen at **04:38 even while users are connected**.

The system receives security fixes for nginx, the Linux kernel and other packages automatically. The schedule is provided in advance so you know when overnight reboots may occur.

[More about VPS security and examples of security updates](guides/security.md).

The installer may also create a 1 GiB swap file (additional disk-backed memory) if needed. This is independent of your Security choice.

### Optional connections {#4-which-additional-connections-should-you-choose}

**Recommendation: N** for your first installation. REALITY, XHTTP and Hysteria2 are already created by default.

Answering `Y` opens separate prompts for WebSocket/Trojan gRPC, XTLS Vision, AmneziaWG and additional CDN-compatible XHTTP. For example, **XTLS Vision requires a third domain**, and the CDN profile requires further configuration with your CDN provider. There is no need to enable everything at once.

### When to enable Cloudflare WARP {#5-cloudflare-warp-when-to-choose-y-or-n}

**Ordinary standalone VPS:** the English-language menu defaults to `N` (the Russian menu defaults to `Y`). If enabled and successfully configured, Russian websites and services selected by Xray routing rules will see Cloudflare's IP instead of your VPS's IP. This avoids revealing your VPS's direct address to those destinations.

WARP **does not hide your address from every website** and does not affect device traffic that was never sent through the proxy. When enabled, the installer registers a device with Cloudflare and accepts its terms of service. If Cloudflare is unavailable, WARP configuration may finish with a partial result.

!!! warning "Special case: cascade entry server"
    If this VPS will be the **entry** server in a two-VPS cascade, **choose N**. WARP on that server is incompatible with Cascade because of the Xray routing rules. WARP is allowed on the **exit** server. [Detailed cascade guide](guides/cascade.md).

### Do you need AdGuard Home? {#6-do-you-need-adguard-home}

**Recommendation: N** if you only need a proxy for now. AdGuard Home is an optional personal DNS server for ad filtering and managing your devices' DNS queries.

If you answer `Y`, you get the AdGuard Home panel and a personal DNS-over-HTTPS (DoH) address on the panel domain. The randomized path makes it harder to guess, but is not full authentication. You can optionally configure **ClientIDs** for different devices and an allowed-client list. To use personal DNS, configure your device or app separately.

Optional **DoT for devices** is suitable for Android's Private DNS feature, for example. It requires TCP 853 and does not send a ClientID, so access cannot be restricted in the same way as with DoH. Leave this option at `N` if you do not need it. [Detailed personal DNS and AdGuard Home guide](guides/dns.md).

### When to create your first client {#7-why-create-a-client-immediately}

Choose **Y** if you want your first client and a ready-to-use subscription. Choose **N** if you will import clients from a Backup or create them manually.

<a id="start-check"></a>

## 5. Verify the result

After installation, the manager displays the panel URL, username, password, and component status. If the first client's subscription passed verification, you will also see its link.

!!! warning "If you see PARTIAL"
    Check **Core stack**. If services are running, resolve the specific warning. If service health or rollback could not be verified, save the report and investigate before trying again.

Starting with v3.3.0, the installer checks the sign-in page and each cover site over HTTPS. If only one cover site fails verification, save your credentials, check the affected domain, and test your connections. You can keep the installation.

1. Save your panel credentials and subscription somewhere secure. **Do not publish** passwords, links or screenshots containing them.
2. Open the full HTTPS address shown by the installer. You can retrieve it from **6. My server details**. Include the entire path. The domain root opens the cover site. Sign in and check that Xray is running.
3. If the installer displayed a subscription link, add it to a supported app on your phone or computer. See our [Xray client guide](guides/clients.md) to choose an app.
4. Enable the proxy in the app and check access to websites. When checking your public IP, make sure the request actually goes through the proxy.
5. If the installer reports that an initial reboot is required after OS updates, perform it **on the VPS as root** at a suitable time:

```bash
reboot
```

The SSH session will close. Once the VPS has restarted, you can reconnect. Check the panel and your proxy connection again.

If something does not work, read the specific installer error first and check your DNS records and ports. **Do not run Installation again blindly.**

## 6. Manage an existing VPS {#manage-vps}

Connect to the working VPS via SSH and run `sudo -i` if necessary.

!!! warning "Always use the latest manager"
    Saved scripts do not update automatically. Download the latest stable release for maintenance. Disable unused connections in the panel. Keep preconfigured connections and Host records for [domain changes](guides/update.md#manual-changes).

**On the VPS as root**, download and launch the manager:

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

Select English. Do not select **1. Installation** on a working server.

Other menu options are available for day-to-day tasks:

- **2. Change Domains**: [replace the panel and REALITY domains](guides/domains.md) without reinstalling.
- **3. Backups**: [full Backup / Restore and client transfer](guides/backup.md) into a fresh installation.
- **4. Telegram Web Proxy Manager**: [your own Telegram web proxy with HTTPS](guides/telegram-web-proxy.md), including on a cascade entry VPS.
- **5. Cascade**: [step-by-step setup of two VPS instances](guides/cascade.md).
- **6. My server details**: view available addresses and information about your server.
- **[7] VPS PREMIUM MANAGER** shows [Premium features](premium/index.md) and helps [prepare a client transfer](premium/guide/transfer.md#auto).
- **[R] Recover interrupted Update** appears when needed. Read the [recovery steps](guides/update.md#update-error) before confirming.

[Update the panel and Xray](guides/update.md#components) · [Reinstall and keep clients](guides/update.md#client-reinstall)

[Other guides](guides/index.md){ .md-button }
[SSH keys for Ubuntu](guides/ssh-keys.md){ .md-button }
[Latest stable release](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest){ .md-button }

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/start/](https://xpromsx.github.io/3x-ui-auto-nginx/start/)

    [Terms of use for project materials](terms.md)
