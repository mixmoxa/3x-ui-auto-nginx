---
title: "Standalone XRAY"
description: "Install XRAY without a web panel, add a user, and connect a device using a link or QR code."
---

# Standalone XRAY {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

XRAY handles connections without a web dashboard. VPM manages clients, subscriptions, and updates in the terminal. For the Xray core bundled with 3X-UI, use [3X-UI](3x-ui.md).

## Install and make your first connection {#install}

Use an [activated VPM](setup.md#activate) with no 3X-UI installation. [Prepare your names](setup.md#choose-apps) on the public IPv4 address. If you need IPv6, add [AAAA records](settings.md#network). Certificates require TCP/80 to be reachable. Clients connect on TCP/443.

1. **VPS terminal, root.** Run `vpm`, open **[2] XRAY**, and select **[1] Install XRAY**.
2. On **Connection type**, select **VLESS REALITY Vision** or **VLESS XHTTP TLS H2** if you have one name. With two names, you can select **Both** and enter a separate name for each. Choose a type your [client](../../guides/clients.md) supports.
3. Enter the domain names and verify the IPv4 address against your provider's dashboard. Choose whether to block Russian IP addresses and domains. Blocking is enabled by default. Review the **Setup summary** and confirm. If VPM offers [automatic updates](settings.md#automatic), make your choice. VPM configures UFW.
4. On **Installation complete**, save one of the URLs shown for the built-in **Default** client. Use a **Subscription** URL to import the profiles together, or a VLESS URL for an individual profile. You can use the connection QR code if it fits in your terminal.

### Connect your device {#connect-device}

1. Install [Happ](https://happ.info/) or a [compatible app](../../guides/clients.md) on your device.
2. Copy the subscription URL on that device. Keep it private. In Happ, tap **+** and import from the clipboard.
3. Refresh the subscription and select **VLESS REALITY Vision** if you installed it. Otherwise, select **VLESS XHTTP**.
4. Connect and open a site. Check that Happ shows an active connection and that the traffic counters increase.

If you copied a single VLESS link, import it the same way and skip the refresh. [Troubleshoot a connection](troubleshooting.md#panel).

## Clients, subscriptions, and routing {#clients}

For **Default**, open `vpm` → **[2] XRAY** → **Connections and subscriptions** to get the links again.

For other clients, open **[2] XRAY** → **Client management**. If XRAY is stopped, start it first. Changes restart Xray and may briefly interrupt other connections.

### Add a client

1. Choose **[2] Add client** and enter a unique name such as `phone`.
2. Once the client is enabled, copy its subscription URL and [connect the device](#connect-device).

### Get a link or change access

Choose the action first, then enter the client's number from the list on screen.

- **[3] Show connections and subscriptions** shows links for an enabled client. Copy the subscription URL or select a connection for its QR code.
- **[5] Disable client** temporarily suspends access. **[4] Enable client** restores it.
- **[6] Delete client** removes the client and its subscriptions. Check the name before confirming. To pause access, use **[5]** instead.

Open **[1] List clients** to verify the status. A deleted client disappears from the list.

### Routing and updates

A client uses the same identifier for both transports when both are installed. Keep links private. The starting policy for Russian IP addresses and domains is set during installation. Private address and BitTorrent restrictions apply in either mode. To route via a second server, see [Cascades](cascade.md). Use the [XRAY update](updates.md#xray) to maintain the core and geodata. You can also [replace sites](updates.md#sites) for all installed transports together.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/xray/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/xray/)

    [Terms of use for project materials](../../terms.md)
