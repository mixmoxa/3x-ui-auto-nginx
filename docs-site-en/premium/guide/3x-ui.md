---
title: "3X-UI"
description: "Install 3X-UI in VPM, select connections, create or transfer clients, and test a subscription on your device."
tags:
  - VPM
hide:
  - tags
---

# 3X-UI {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

Install the web dashboard with its built-in Xray core, create your first client, and connect a device. If 3X-UI is already installed, see [client management](#clients), [changing domains](#domains), or [updates](updates.md#panel).

Already have clients? [Switch from AUTO NGINX](transfer.md#auto) or [reinstall 3X-UI in VPM](transfer.md#reinstall).

## Install and make your first connection {#install}

Use an [activated VPM](setup.md#activate) with no standalone XRAY installation. [Prepare two different names](setup.md#choose-apps) with A records pointing to your VPS's IPv4 address. If you need IPv6, add [AAAA records](settings.md#network). The defaults are enough for your first connection. If you need additional connection types, select them now. VPM cannot add skipped types after installation.

1. **VPS terminal, root.** Run `vpm`, open **[1] 3X-UI**, and select **[1] Install 3X-UI**.
2. Enter the dashboard and subscription name, such as `panel.example.com`, then the REALITY name, such as `edge.example.com`. Enter names without `https://` or a path.
3. At **Add more connections?**, press Enter for the default VLESS REALITY Vision and VLESS XHTTP. Select **Yes, choose connections** to pick extras. See the [options and requirements](#extra).
4. On the **Routing** screen, select **Keep default settings** for a first connection. This choice concerns Russian IP addresses and domains. You can block them or route them through Cloudflare WARP. Choosing WARP registers it and accepts Cloudflare's terms.
5. Under **Clients and subscriptions**, select **[1] Create the first client and subscription** to connect a device now. **[2]** [transfers clients from backup](transfer.md#install). **[3]** installs without clients. In that case, [add a user](#clients) before connecting.
6. Compare the IPv4 address with the one in your hosting account. Check the domains, connections, and client on **Setup summary**, then confirm.
7. If prompted, choose your [Ubuntu update settings](settings.md#automatic).
8. On **Save credentials**, store the full dashboard URL, login, password, and any subscription link shown somewhere secure. VPM displays the password during installation. Press Enter to page through the details. If you created a client, select **[1]** for the subscription QR code. If it will not fit in your terminal, copy the link.

**In a browser**, open the full dashboard URL and sign in with the credentials you saved.

### Connect your device {#connect-device}

1. Install [Happ](https://happ.info/) or a [compatible app](../../guides/clients.md) on your device.
2. Copy the subscription URL on that device. Keep it private. In Happ, tap **+** and import from the clipboard.
3. Refresh the subscription and select **VLESS REALITY Vision**.
4. Connect and open a site. Check that Happ shows an active connection and that the traffic counters increase.

[Happ import instructions](https://www.happ.su/main/faq/adding-configuration-subscription) · [Connection troubleshooting](troubleshooting.md#panel)

## Extra connections {#extra}

| Setup option | What to do after installation |
| --- | --- |
| Hysteria2 | Check that your provider allows the UDP port and use a compatible client. |
| VLESS WebSocket + Trojan gRPC | Check that your app supports the connection type you select. |
| AmneziaWG 3.1 | [Create a separate profile](#awg). |
| VLESS XHTTP CDN | [Connect your CDN](#cdn). |

### AmneziaWG 3.1 {#awg}

1. In 3X-UI, open the AmneziaWG inbound and add a separate client for your device. Save it.
2. Restarting Xray briefly interrupts active connections. When convenient, restart Xray in the panel to apply the changes.
3. Import that client's configuration into an AmneziaWG app. Disconnect your previous proxy, connect with the new profile, and check that traffic flows.

### XHTTP through a CDN {#cdn}

The inbound starts disabled. Leave it off if you do not have a CDN configured.

1. Set up a public hostname with your CDN provider and point the origin to your VPS. Note the hostname your devices will use, for example `cdn.example.com`.
2. In 3X-UI, open the Hosts list and find **xhttp CDN**. Use the hostname configured with your provider, without `https://` or a path. Keep the original REALITY entry unchanged.
3. Enable the corresponding XHTTP CDN inbound and save. Refresh the subscription on your device and test that profile. Keep your working direct profile while you test.

## Server details and client management {#clients}

### Sign in again

1. In the VPS terminal, open `vpm` → **[1] 3X-UI** → **Server details and diagnostics**. Copy the full dashboard URL and note the login.
2. Open the URL in a browser. Use the password you saved during setup. If you lost it, run `x-ui` over SSH and select **7. Reset Username & Password**. Save the new credentials.

### Add a user

1. In the dashboard, open **Clients** → **Add Clients**.
2. Enter a unique name in **Email**. Keep the client enabled and select the connections under **Attached inbounds**.
3. Save the client. To suspend access later, disable that client.

### Get a subscription link

1. Under **Clients**, select the client and choose **Sub links** from the actions menu.
2. Copy the URL and [test it on the device](#connect-device). Share it only with that user.

### What you can change

You can rename, enable, or disable connections and edit client quotas and routes. Wait until VPM finishes any ongoing operation before saving routing changes, especially during [cascade setup](cascade.md).

`x-ui` opens the panel's native SSH menu for maintenance and supported updates. For the panel and built-in core, start with [VPM's update process](updates.md#panel). Nginx relies on managed ports and paths for the dashboard and subscriptions. Editing them by hand can break URLs and affect maintenance. Use the procedure below to change domain names.

## Change domains {#domains}

1. **DNS dashboard.** Prepare A records for the new names. If you use IPv6, also prepare [AAAA records](settings.md#network). Keep the old records until verification is complete. Tell your users their links will change and [save a backup](backup.md#create).
2. **VPS terminal, root.** In `vpm` → **[1] 3X-UI**, select **Change domains**. Choose **Panel and subscription domain**, **REALITY domain**, or **Both domains**. Enter your unused names as prompted and review the summary. Avoid saving dashboard changes during the switch. Connections may briefly drop.
3. **Browser and client apps.** Open the new full dashboard URL from the server details. Give clients their current subscription links and updated settings for manual connections, including AmneziaWG. Verify at least one connection with the new address before removing old DNS records.

Changing a domain keeps the existing site. To refresh the design and content on both domains, check for [site updates](updates.md#sites). If the Update center offers an [Nginx configuration update](updates.md#nginx), review the summary.

If the operation was interrupted, [return through VPM](troubleshooting.md#recovery).

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/3x-ui/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/3x-ui/)

    [Terms of use for project materials](../../terms.md)
