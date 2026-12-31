---
title: "Standalone XRAY"
description: "Install XRAY, share a subscription, see client traffic, check connections, and change routing for Russian destinations and BitTorrent."
tags:
  - VPM
hide:
  - tags
---

# Standalone XRAY {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

XRAY lets you manage your proxy in the terminal without a web panel. If you already use [3X-UI](3x-ui.md#clients), manage clients in its web panel.

**Already running XRAY?** [Add a client](#clients), [get a QR code](#links), or [change access](#access). You can also [view statistics](#stats), [check connections](#check), and [change routing](#routing).

## Install and make your first connection {#install}

Use an [activated VPM](setup.md#activate) with no 3X-UI installation. [Prepare your names](setup.md#choose-apps) on the public IPv4 address. If you need IPv6, add [AAAA records](settings.md#network). Certificates require TCP/80 to be reachable. Clients connect on TCP/443.

1. **VPS terminal, root.** Run `vpm`, open **[2] XRAY**, and select **[1] Install XRAY**.
2. On **Connection type**, select **VLESS REALITY Vision** or **VLESS XHTTP TLS H2** if you have one name. With two names, you can select **Both** and enter a separate name for each. Choose a type your [client](../../guides/clients.md) supports.
3. Enter the domain names and verify the IPv4 address against your provider's dashboard. Choose whether to block Russian IP addresses and domains. Blocking is enabled by default. Review the **Setup summary** and confirm. If VPM offers [automatic updates](settings.md#automatic), make your choice. VPM configures UFW.
4. After installation, VPM displays the **Main subscription (RAW)** for **Default**. It includes all installed connections. Copy the link or choose **[1] Show QR code**. Share it only with the device owner.

### Connect your device {#connect-device}

1. Install [Happ](https://happ.info/) or a [compatible app](../../guides/clients.md) on your device.
2. Tap **+** in Happ. Scan the QR code from your computer screen or, if the link is on the same device, copy it and import it from the clipboard.
3. Refresh the subscription and choose one of the available connections. If only XHTTP is allowed, it will be the only option.
4. Connect and open a site. Check that Happ shows an active connection and that the traffic counters increase.

If you imported an individual VLESS link, skip the subscription refresh. [Troubleshoot a connection](troubleshooting.md#xray).

## Clients, subscriptions, and routing {#clients}

**On the VPS**, connect over SSH as root. Open `vpm` → **[2] XRAY** → **[2] Client management**. The counter shows how many clients have access. It does not count devices currently online.

Changing clients restarts Xray and may briefly interrupt all connections. Viewing or searching the list has no effect on service. If XRAY is stopped, choose **[3] Start** in the XRAY menu before making changes.

### Add a client

1. Choose **[1] Add client** and enter a unique name such as `Phone`. Enter `0` to cancel.
2. If REALITY and XHTTP are installed, press Enter to allow both or select just one. If only one is installed, VPM assigns it automatically.
3. Copy the main subscription URL or show the QR code. [Connect the device](#connect-device) and check the profile list.

### Get a link or change access

In **Client management**, select a client by number. For long lists, choose **Search by name** and enter part of the name. Press `n` or `p` to change pages. Select **All clients** to clear the filter. If a name is shortened, press `i` on the client card to check the full name.

#### Subscription and QR code {#links}

1. On an enabled client's card, choose **Subscription and QR code**. A shortcut from the XRAY menu is **[1] Connections and subscriptions**. If there is only one client, the subscription opens immediately.
2. Use **Main subscription (RAW)** for most apps. For other formats, select **[2] Xray JSON** or **[3] Clash**. For a single profile, open **[4] Individual connections** and select one if both are available.
3. Copy the URL or choose **[1] Show QR code**. If the URL is too long, press `r` and scroll up to the start of the link. Press Enter after copying it.

When XHTTP is installed, VPM serves all subscriptions on the XHTTP domain, even for clients with REALITY access only.

#### Change access {#access}

- **Rename** updates the name in the subscription. Links keep working. An imported profile may retain the old name.
- **Change connections** is available when both types are installed. If you allow XHTTP only, saved REALITY profiles stop working. Refresh the subscription on the device and check the list. Restoring REALITY makes the old link work again if the keys are unchanged.
- **Disable client** pauses proxy and subscription access. **Enable client** restores access with the current keys.
- **Delete client** removes access and subscriptions. Recreating the same name generates new keys.

If a [cascade](cascade.md#change) uses this key, disabling or deleting the client, reissuing keys, or removing REALITY may break the link between servers. Check the client name and connections before confirming. Then check the card and test the device.

#### If someone else got the link {#reissue}

1. Open the affected client's card and select **Reissue keys**. Once you confirm, all old subscriptions and profiles for that client stop working.
2. If the client was disabled, enable it when you are ready to restore access. Copy the new subscription URL and share it with the owner.
3. [Import the new subscription](#connect-device) on the device and test the connection. Other clients keep their links.

## Who is online and how much data have they used? {#stats}

Connect to the VPS over SSH as root. Open `vpm` → **[2] XRAY** → **[8] Statistics**. New XRAY installations track usage by default.

If you installed XRAY before updating VPM and see **[1] Enable statistics**, select it. Confirming restarts Xray and may briefly disconnect all clients. Press **1** to confirm or **0** to skip this for now. If XRAY is stopped, use **[3] Start** in the XRAY menu first.

- **Access enabled** counts clients allowed to connect. **Active now** counts clients using the proxy. A client using both connections counts once.
- **Received by clients** and **Sent by clients** show totals since Xray started. Counters reset whenever Xray restarts, including after client or routing changes.

Open a website through the proxy and select **[1] Refresh statistics**. For one client's activity and traffic, return to XRAY and select **[2] Client management** → the client's name.

## Check connections from the VPS {#check}

1. As root on the VPS, open `vpm` → **[2] XRAY** → **[7] Check connections**. If XRAY is stopped, this is option **[6]**. To test data transfer, use **[3] Start** first.
2. Read the results separately. VPM checks the service and listeners, certificates, RAW, Xray JSON and Clash subscription downloads, and data transfer over each installed connection type. For REALITY and XHTTP, VPM uses one eligible client per type. Test traffic counts toward that client's usage.
3. If you see **No eligible client**, review the [client's permissions](#access). If you see **Could not verify**, check outbound connectivity. For a cascade, [check the exit VPS](cascade.md#connect). Select **[1] Retry check**.

If the relevant rows show **Working**, [test the connection on your device](#connect-device). Results from the VPS may differ from what you see on your network.

## Routing and updates

### Change routing after installation {#routing}

1. As root on the VPS, open `vpm` → **[2] XRAY** → **[6] Routing**. If XRAY is stopped, use **[5]** to view the rules. To change them, choose **[3] Start** first.
2. Choose whether to allow or block Russian destinations or BitTorrent. The two settings are independent. Russian destinations include Russian IPs and domains, plus selected IP lookup services. The BitTorrent rule only applies to recognized traffic. Check your hosting provider's terms before allowing it. Private addresses are always blocked.
3. Review the new setting. Confirming restarts Xray and resets traffic counters. Clients may briefly lose their connections. Links and subscriptions stay valid. Confirm the change and verify the rule in the same menu.

**With an outbound cascade**, go to the main menu and open **[7] Cascades** → **[2] Change routing** to [choose a mode for Russian traffic](cascade.md#change). Disconnecting the cascade restores your previous rule for Russian destinations. You can still change the BitTorrent rule while the cascade is active. That setting persists after you disconnect. The exit VPS has its own restrictions.

Use the [Update center](updates.md#xray) to update the core and geodata. You can also [replace the websites](updates.md#sites) for all installed connection types.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/xray/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/xray/)

    [Terms of use for project materials](../../terms.md)
