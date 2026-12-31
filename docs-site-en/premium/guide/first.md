---
title: "Set up your own proxy with XRAY in VPM"
description: "Start with a fresh VPS, install VPM and XRAY, get a personal link, and test your connection from a computer or phone."
tags:
  - VPM
hide:
  - tags
---

# Set up your own proxy with XRAY in VPM {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

In this example, you'll install **XRAY** on your server and get a personal link. Import it into an app on your computer or phone. You can manage your proxy and give others access from the VPM menu.

We'll use **VLESS REALITY Vision**. It needs just one domain name. To preview the steps, open the [VPM demo](../index.md#demo) and choose **Set up an XRAY proxy**. The demo link and QR code are samples only.

**Already installed VPM?** Go to [XRAY setup](#install). If XRAY is running, [find your subscription link](xray.md#links) and [import it into your app](#connect).

**Prefer a web panel?** Choose [3X-UI](3x-ui.md#install). If you only want a proxy for Telegram, [install Telegram Proxy](telegram.md#install). Neither option requires standalone XRAY.

## 1. Prepare your server {#prepare}

If you're already running AUTO or VPM, read how to [transfer your AUTO clients](transfer.md#auto) or [restore your VPM apps](backup.md#migrate) before reinstalling the OS.

- Use a fresh Ubuntu 24.04 or 26.04 LTS VPS with amd64 (x86_64), a public IPv4 address, and SSH access. For this example, TCP ports 80 and 443 must be free and reachable from the internet.
- You'll need a domain and access to its DNS records. Hosting and domain registration are separate from Premium.
- Before subscribing, you can [test the connection on this VPS for free](setup.md#test). If you started the test, stop it before installing VPM.

## 2. Install and activate VPM {#activate}

1. **In Telegram**, [subscribe to Premium](../index.md#subscription) and join the private group. Use the same account to send `/start` to [@VPManagerApp](https://t.me/VPManagerApp) and select a language. [Paid but can't access VPM?](troubleshooting.md#payment)
2. **On your computer**, [connect to your VPS over SSH](../../guides/vps-domain.md#4-connect-to-your-vps). If your provider gave you a user account with sudo access, run `sudo -i`. Skip this if you signed in as root.
3. **In the bot**, select **🚀 Install or update** → **📋 Copy command**. Paste the command into the VPS terminal, press Enter, and select a language.
4. **When the terminal asks for a code**, select **🔑 Get activation code** → **📋 Copy code** in the bot. Paste the code into the terminal and press Enter. Input is hidden. The code works once and expires in 5 minutes. [Code rejected?](troubleshooting.md#activation)
5. After installation, run `vpm` as root in the VPS terminal. Check that the main menu shows **Access** as **Verified**. [Full VPM installation guide](setup.md#activate).

## 3. Install XRAY and get your link {#install}

If you've already installed 3X-UI in VPM, [create a client in the panel](3x-ui.md#clients). The panel includes Xray.

1. **In your DNS dashboard**, [create an A record](../../guides/vps-domain.md#create-a-records) for an unused subdomain. For example, for `edge.example.com`, enter `edge` and your server's public IPv4 address. Use your own domain. In Cloudflare, choose **DNS only**.
2. **On your computer**, [check the address of the subdomain](troubleshooting.md#dns). Continue once it matches your server's IPv4 address.
3. **In the VPS terminal as root**, run `vpm` and select **[2] XRAY** → **[1] Install XRAY**. Choose **VLESS REALITY Vision**. Enter the full subdomain name and verify the IPv4 address.
4. By default, XRAY blocks Russian IP addresses and domains. Turn off blocking if you want to access those sites through your proxy. [You can change the rule later](xray.md#routing).
5. Review the **Setup summary** and confirm. VPM configures the UFW firewall. If prompted, choose a mode for [automatic Ubuntu updates](settings.md#automatic).

**What you'll see.** VPM creates your first client, **Default**. Under **Main subscription (RAW)**, you'll see a personal link with your proxy settings. Keep the link and QR code private. Anyone with either one can use your connection.

## 4. Import and test the connection {#connect}

Install [Happ](https://happ.info/) or [another compatible client](../../guides/clients.md) on the device that will use the proxy. If you closed the menu, [reopen the Default subscription](xray.md#links).

Choose one way to add the connection in Happ.

- **On the same device**, copy the entire link from the terminal. In Happ, select **+** and import from the clipboard.
- **If your terminal is on another screen**, select **[1] Show QR code** in VPM. In Happ, select **+** and scan the code.

Refresh the subscription in Happ, select **VLESS REALITY Vision**, and turn on the connection.

**Check the connection.** In VPM, open **[2] XRAY** → **[8] Statistics**. Load a website through the proxy, then select **[1] Refresh statistics** in VPM. If the site loads and the amount of data received increases, the connection works. [Troubleshoot connection issues](troubleshooting.md#xray).

[Save a backup](backup.md#create). To share access with another person, [create a separate client](xray.md#clients) so you can revoke their access independently.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/first/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/first/)

    [Terms of use for project materials](../../terms.md)
