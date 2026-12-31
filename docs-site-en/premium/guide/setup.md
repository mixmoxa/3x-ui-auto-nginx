---
title: "Install and activate VPM"
description: "Prepare your VPS, get the install command from VPM Assistant, activate the manager, and choose apps."
tags:
  - VPM
hide:
  - tags
---

# Install and activate VPM {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

VPM runs on your VPS. The VPM Assistant bot in Telegram gives you the installation command and activation code. After activation, use the VPM menu to install 3X-UI or XRAY, set up a Telegram proxy, and add private DNS.

Premium includes four apps, updates, and access to the private Telegram group. Hosting and domain registration are separate. You can activate VPM before setting up a domain.

**Already running a server?** Before reinstalling the OS, see how to [transfer clients from AUTO](transfer.md#auto), [restore a VPM backup](backup.md#migrate), or [switch from VPM 1.x](#migration).

[Install VPM](#activate) · [Choose apps](#choose-apps) · [My VPS](#my-vps) · [No access after payment](troubleshooting.md#payment)

<vpm-faq></vpm-faq>
<details id="test" markdown="1">
<summary>Optional: test a new VPS before installation</summary>

VPM TEST lets you check how a proxy works on a new VPS for free before installing VPM or subscribing. No domain is required.

Use a clean Ubuntu 24.04 or 26.04 amd64 VPS with a public IPv4 address, root access over SSH, and an available TCP port 443 reachable from the internet. You need Bash, curl, Python 3, and CA certificates. If your minimal image lacks these packages, install them in the VPS terminal as root: `apt-get update && apt-get install -y curl python3 ca-certificates`.

1. Open [VPM Assistant](https://t.me/VPManagerApp), select a language and choose **🔍 Test VPS for free**.
2. Select **📋 Copy command**. Connect to the new VPS over SSH as root and run the command in Bash.
3. Import the VLESS REALITY Vision link or scan the QR code in an Xray-core app.
4. Connect and test the sites and connection speed on the network where you plan to use the proxy.
5. Press Enter in the terminal to end the test early. The connection ends automatically after 15 minutes. VPM TEST removes its temporary files.

If the connection works, you can continue with Premium installation. The result applies to this VPS and your network conditions at the time of the test.

</details>

## Prepare your VPS and activate VPM {#activate}

Use a clean, dedicated VPS running **Ubuntu 24.04 or 26.04 LTS** on **amd64** with a public IPv4 address. A VPS is a rented server. Install VPM in the server's terminal over SSH.

1. **Telegram.** [Subscribe to Premium](../index.md#subscription) and join the private group with the same Telegram account. Open [@VPManagerApp](https://t.me/VPManagerApp), send `/start`, and select a language.
2. **VPS terminal.** [Connect over SSH](../../guides/vps-domain.md#4-connect-to-your-vps). If your provider gave you a regular account with sudo access, run `sudo -i` to open Bash as root. Skip this command if you logged in as root. If your minimal image lacks curl or root certificates, run `apt-get update && apt-get install -y curl ca-certificates` as root.
3. **VPM Assistant.** Select **🚀 Install or update** → **📋 Copy command**.
4. **In the VPS terminal**, paste the command, press Enter, and choose the Manager language. If verification of the downloaded file fails, copy a fresh command from the bot.
5. **Wait for the terminal prompt.** In the bot, select **🔑 Get activation code** → **📋 Copy code**.
6. **VPS terminal.** Paste the code into the terminal and press Enter. The terminal hides your input. Each code works once and expires after 5 minutes. If it is rejected, [get a fresh code](troubleshooting.md#activation).
7. **VPS terminal.** When installation succeeds, run this command.

    ```bash
    vpm
    ```

    Check that the main menu lists the apps and shows **Access** as **Verified**. Use the same command whenever you return. Select **[9] Change language** to change the Manager language, or select **🌐 Change language** in the bot.

**VPM is ready.** You can now install apps. For a step-by-step example, [set up an XRAY proxy and test your connection](first.md#install).

## Choose apps and prepare domain names {#choose-apps}

**For your own proxy, choose one of these two options.** 3X-UI includes the Xray core, so you can't install the panel and standalone XRAY together on one VPS.

- **[3X-UI](3x-ui.md#install)** lets you manage users and connections in a browser.
- **[XRAY](xray.md#install)** lets you manage them in the VPM terminal menu without a web panel. It's also a good choice for a VPS with limited memory.

**Telegram Proxy and AdGuard Home** work independently or together. You can add either or both to 3X-UI or XRAY.

- **[Telegram Proxy](telegram.md#install)** provides a personal Telegram proxy link for each user. One domain name covers all clients.
- **[AdGuard Home](adguard.md#install)** filters DNS requests and can block ads and trackers.

### How many domain names do you need?

One registered domain is enough. Create a different subdomain for each role. Enter the full name in VPM, such as `panel.example.com`. Select an app in the table to open its installation guide.

| App | Names required | Example |
| --- | --- | --- |
| [3X-UI](3x-ui.md#install) | Two | `panel.example.com`, `edge.example.com` |
| [XRAY](xray.md#install) | One for REALITY or XHTTP, two for both | `vision.example.com`, `http.example.com` |
| [Telegram Proxy](telegram.md#install) | One | `tg.example.com` |
| [AdGuard Home](adguard.md#install) | One | `dns.example.com` |

In your DNS dashboard, [create A records](../../guides/vps-domain.md#create-a-records) with your VPS's public IPv4 address. For direct access in Cloudflare, select **DNS only**. Each name needs one A record. If the VPS has working public IPv6, you can add AAAA records for any of the four apps. VPM automatically enables inbound IPv6 during setup. [IPv6 requirements and settings](settings.md#network).

## My VPS in VPM Assistant {#my-vps}

In the bot, open **🖥 My VPS**. Select a server to view its IPv4 address, activation date, and link status. Choose **✏️ Rename VPS** to help identify your servers.

After reinstalling Ubuntu on the same linked IPv4 address, reinstall VPM and request a fresh code. A different IPv4 address requires a new activation.

If you no longer need a server, select **🔓 Unlink VPS**, read the warning, and confirm. This revokes that installation's access to VPM but does not remove the apps or their data. Linking it again counts as a new activation.

## Move from VPM 1.x or a free project {#migration}

**3X-UI AUTO NGINX 3.1.0 or later.** [Save your clients and subscription links](transfer.md#auto) before reinstalling the OS. Install VPM on a clean system. Choose client transfer during 3X-UI setup.

**VPM 1.x or another project.** Save the data you need off the server and start with a clean Ubuntu installation. VPM cannot upgrade those installations in place or restore their backups.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/setup/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/setup/)

    [Terms of use for project materials](../../terms.md)
