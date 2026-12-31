---
title: "Telegram Proxy"
description: "Set up Telegram Proxy, share personal links and QR codes, check traffic, limit concurrent IPs, and revoke access for one client."
tags:
  - VPM
hide:
  - tags
---

# Telegram Proxy {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

Telegram Proxy runs on its own in VPM. One domain name is enough. From the terminal, you can give each person a private link and QR code, check traffic usage, or revoke access for one profile. All you need on your phone is Telegram.

- **New VPS?** [Install the proxy](#install) and [connect your first device](#connect).
- **Already running Telegram Proxy?** [Update Telemt without changing links](updates.md#telegram) or [switch from a shared link to individual links](#upgrade).
- **Sharing access?** [Add a client](#clients) and optionally [set limits](#limits).
- **Someone forwarded a link?** [Rotate just that client's key](#access).

To manage clients, sign in to your VPS over SSH as root, run `vpm`, and select **[3] Telegram Proxy**.

## Install and connect Telegram {#install}

[Activate VPM](setup.md#activate) if needed. Prepare a dedicated name such as `tg.example.com`. In your [DNS dashboard](setup.md#choose-apps), give it one A record pointing to the public IPv4 address of the VPS. If you use AAAA, [check inbound IPv6](settings.md#network) first. Allow TCP/80 and TCP/443 for certificate issuance and the website.

1. **On the VPS over SSH as root**, run `vpm` and select **[3] Telegram Proxy** → **[1] Install Telegram Proxy**. Enter the name you prepared. If VPM cannot detect your public IPv4 address, look it up in your provider's dashboard and enter it manually.
2. On **Connection to Telegram**, press Enter for a direct connection. If the VPS needs your SOCKS5 proxy to reach Telegram, enter it as `host:port`. VPM checks connectivity before installing.
3. Review **Setup summary** and confirm. For your first app, VPM may offer [automatic Ubuntu updates](settings.md#automatic).
4. Wait for VPM to confirm that Telegram Proxy is running. Save the link for the first client, **Default**, in a secure place. A QR code appears if the terminal supports UTF-8 and has enough room. Press Enter to return to the main menu.

### Connect a device {#connect}

The link and QR code grant access to the proxy. Share them only with the intended recipient. If you already have the link, start with step 2.

1. **On the VPS**, open **[1] Links and QR codes**. If there's only one client, the link opens immediately. Otherwise, select a client by number.
2. **On your phone or computer**, open the link in Telegram or scan the QR code with your phone. Confirm that you want to add the proxy and enable it in Telegram's proxy settings.
3. Check that Telegram shows an active connection through this proxy. Send a message to Saved Messages and look for the sent check mark.

Opening the domain in a browser loads a website. This is expected for a WEB proxy. If [Telegram won't connect](troubleshooting.md#telegram), check the client profile and its link.

## Already using Telegram Proxy before 2.8? {#upgrade}

[Update VPM itself](updates.md#manager). You can keep the installed proxy. Your existing link stays with the **Default** client. If shared access works for you, you're done.

For individual control, [create separate profiles](#clients) and ask each person to test their new link. Anyone who still has the shared link can use it while it's active. Once everyone has switched, [disable Default or rotate its key](#access). If you use the shared link yourself, set up your own profile first.

**Stats and limits are optional.** On an older installation, open **[5] Stats and limits**. Pick a convenient time before confirming. If the proxy service, Telemt, is running, it will restart once and briefly disconnect everyone. Links stay valid and Nginx keeps running. A stopped service stays stopped. Select **Enable** or press **0** to cancel. With the proxy running, you'll see the counters once enabled.

## Add a client {#clients}

1. With the proxy running, open **[2] Manage clients** → **Add client**.
2. Enter a unique name such as `Anna` or `Tablet`. Start with a letter or digit. Use up to 64 characters, including single spaces, periods, hyphens, and underscores.
3. Share the new link or QR code privately and ask the recipient to [test the connection](#connect).
4. Return to the list and look for **Enabled** next to the name. Select the client by number to open the client card. Use `n` and `p` to move between pages.

One domain supports up to 32 profiles, including disabled ones. People using the same link share its counters and limits.

## Read the stats {#stats}

Stats are available immediately on a new installation. If VPM asks you to enable them, [check what will happen](#upgrade) first.

- **[5] Stats and limits** shows current traffic and active connections across all clients. If any clients have quotas, you'll also see their count, combined usage, and total remaining allowance.
- **[2] Manage clients** → **client name** shows that client's traffic, connections, and IP count. If a quota is set, the card also shows how much is used and how much is left.

Reopen the screen for fresh data. Current traffic may reset after a restart or a long idle period. Telemt tracks quota usage separately and saves it on a normal shutdown. A crash can erase recent unsaved usage. There is no daily history.

## Limit traffic or concurrent IPs {#limits}

In Telegram Proxy, open **[2] Manage clients** → **client name** → **[5] Limits**. If this option is missing, check that the proxy is running and [stats are enabled](#upgrade).

**Before confirming**, remember that changing or removing a limit closes this client's connections. The key and usage are preserved. A disabled client stays disabled. Other profiles keep working.

### Traffic allowance {#traffic}

1. If the client already has a quota, check usage on their card first. In **Limits**, select **[1] Traffic limit**. Try `2 GiB`. Uploads and downloads share the same 2 GiB allowance. There's no automatic monthly reset.
2. Check the exact byte count before confirming. If the limit is at or below usage, data transfer stops immediately. For example, with 1 GiB used and a 2 GiB limit, 1 GiB remains.
3. Select **Apply**. Check usage and the remaining allowance on the card. If it says **Exhausted**, raise the limit above usage or select **[3] Remove traffic limit** and confirm. Removing a limit does not reset usage.

Enter a positive whole number. The default unit is MiB. You can specify `B`, `KiB`, `MiB`, `GiB`, `TiB` or `Б`, `КиБ`, `МиБ`, `ГиБ`, `ТиБ`. For example, `2gib` and `2 GiB` are equivalent. Fractions, `MB`, and `GB` aren't accepted. **0** cancels the entry.

### Concurrent IPs {#ip}

1. Select **[2] IP limit** and enter a whole number such as `2`. A phone on cellular data and a laptop on home Wi-Fi may use two slots. Multiple connections from the same public IP use one slot.
2. Verify the value and select **Apply**. Reopen **[5] Limits** and check **Concurrent IPs**. A slot becomes available when the last connection from that address closes.
3. To lift the restriction, select **[4] Remove IP limit** and confirm. Check that the corresponding row shows **Unlimited**.

## Pause or revoke access {#access}

Open **[2] Manage clients** and select the name. Double-check it on the card. If several people share that link, the change affects all of them.

| Goal | Action on the card | Result |
| --- | --- | --- |
| Pause access | **[2] Disable** and confirm | The link stops working. **[2] Enable** restores access with the same link. |
| Replace a shared link | **[3] Rotate key** and confirm | The previous link stops working. Send the new one and ask the client to [reconnect](#connect). If the client was disabled, enable it separately. |
| Permanently delete a profile | **[4] Delete client** and confirm | The name disappears from the list. Reusing the name won't recover the old link. |

Keep at least one profile. You can disable all clients and leave the service running. Use a client's card to delete just that profile. **[4] Remove Telegram Proxy** in the app menu removes the entire proxy, its website, and all links.

[Update the proxy and its site](updates.md#telegram) · [Back up client profiles](backup.md#create)

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/telegram/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/telegram/)

    [Terms of use for project materials](../../terms.md)
