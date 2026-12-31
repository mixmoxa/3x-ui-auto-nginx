---
title: "Cascade across two VPS instances"
description: "Connect two VPS instances with 3X-UI or XRAY, check the route, and change exit servers without editing device profiles."
tags:
  - VPM
hide:
  - tags
---

# Cascade across two VPS instances {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

A cascade lets devices connect to one server while accessing the internet through another. For example, your family's devices can keep their profiles for a nearby VPS while selected traffic leaves through a second VPS.

```text
Device → entry VPS → exit VPS → internet
```

## Connect a cascade {#connect}

Use two activated VPM installations with working proxies. Each VPS can use either [3X-UI](3x-ui.md#install) or [XRAY](xray.md#install). The exit VPS must run REALITY Vision. An XHTTP-only exit cannot create a key. Check that a device can already connect normally to the entry VPS. In this example, the entry VPS serves the device and the exit VPS carries traffic to the internet.

### On the exit VPS

1. Sign in as root over SSH. Run `vpm` → **[7] Cascades** → **[1] Create cascade key**. If asked, enter the 3X-UI credentials for this server.
2. Name the client, for example `entry-home`. Select the public IPv4 address or use IPv6 if you have verified connectivity between the servers. The entry VPS only needs working outbound IPv6 for this.
3. On standalone XRAY, connections can drop briefly. Check the summary and select **Create key**.
4. Copy the **Cascade link**. Keep it private. You will paste it on the entry VPS.

If the exit VPS runs XRAY, keep REALITY enabled for the cascade client. If you [reissue its keys](xray.md#reissue), copy the new REALITY link. On the entry VPS, open **[7] Cascades** → **[3] Replace exit server** and [enter the new link](#change).

### On the entry VPS

1. Connect to the entry VPS as root over SSH. Open `vpm` → **[7] Cascades** → **[2] Connect cascade**. Use this server's 3X-UI credentials if prompted.
2. Paste the link. If the HTTPS check fails, verify the address, access to TCP port 443 on the exit server, and the link you copied.
3. After **Connection established**, select **Choose routing**. Use the table below to pick a mode.
4. Check the summary before confirming. VPM applies the rules automatically. On 3X-UI, cascade rules take priority over WARP and lower rules. Do not save routes in the panel during this step. XRAY may briefly restart.

**With XRAY on the entry VPS**, the cascade controls Russian traffic. The [BitTorrent rule](xray.md#routing) is independent and stays in effect after you disconnect the cascade. The exit VPS may have its own restrictions.

If the exit server goes offline, traffic assigned to the cascade will not switch to a direct connection.

| Mode | Where traffic goes |
| --- | --- |
| All via cascade | Through the exit VPS. |
| Russian traffic directly | Russian IP addresses and domains use the entry VPS. Other traffic uses the exit. |
| Block Russian traffic | Blocks Russian IP addresses and domains. Other traffic uses the exit. |

**Check the result.** On the entry VPS, choose **[7] Cascades** → **[1] Check connection**. A successful result means HTTPS responded through the exit. The check shows the external IP and country when available. Then connect a device with its existing entry VPS profile. Open a site that should use the cascade and check the external IP through that connection.

## How to change the exit server or route {#change}

- **Entry VPS.** In **[7] Cascades**, select **[2] Change routing**, choose the mode, confirm, and verify on your device again.
- **New exit VPS.** Prepare a working REALITY connection and create a key using the exit VPS instructions. **On the entry VPS**, select **[3] Replace exit server**, paste the new link, check the connection, and review the replacement. If the check fails, the previous exit stays in place. After applying, check the new external IP through the entry VPS.

## Disconnect the cascade {#disconnect}

1. **Entry VPS.** In **[7] Cascades**, select **[4] Disconnect cascade**. Confirm to restore normal routing. XRAY restores the original policy for Russian addresses.
2. Check the original device connection to the entry VPS. **On the exit VPS**, remove the dedicated cascade client from the 3X-UI dashboard or XRAY client menu if its key is no longer needed.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/cascade/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/cascade/)

    [Terms of use for project materials](../../terms.md)
