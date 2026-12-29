---
title: "Transfer clients from 3X-UI AUTO NGINX to VPM"
description: "Check a Backup v3 archive, move your 3X-UI clients to VPM, and keep subscription links. Includes steps for reinstalling the panel in Premium."
---

# Move your clients to VPM {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

**Keep your existing subscription links** by using the same panel domain and pointing it to the destination VPS. The IP address and REALITY domain can change. Users just refresh their subscription on each device.

For example, if the panel and subscriptions use `panel.example.com` and REALITY uses `edge.example.com`, keep the first name. You can choose a new name for REALITY.

## Choose your task

- [Switch from the free 3X-UI AUTO NGINX project](#auto) on a new VPS or your current one.
- [Reinstall 3X-UI in Premium](#reinstall) to change the connection types.
- [Move all VPM apps](backup.md#migrate) with settings and certificates.

You can transfer clients **only when installing a new panel**. You cannot merge an archive into a running panel. For client transfers, you can switch between Ubuntu 24.04 and 26.04. Full VPM restores require the same Ubuntu version.

## Switch from 3X-UI AUTO NGINX {#auto}

You need a Backup v3 archive from 3X-UI AUTO NGINX 3.1.0 or later, DNS access, and a clean installation of Ubuntu 24.04 or 26.04 LTS on amd64 with a public IPv4 address and root access over SSH.

!!! warning "Before you start"
    Store a copy off the VPS. The archive contains passwords and private keys. Note who has access to specific connections only. Everyone gets the same set of connections after the transfer, which can expand access for some users. Schedule downtime and notify your users.

1. **Source VPS.** In AUTO NGINX, select **[3] Backups → [1] Create backup**. Wait for confirmation that the archive was created and verified. [Download the file](../../guides/backup.md#download-backup) from `/var/backups/x-ui/` to your computer. Check the name and size. Keep the archive intact.

    In AUTO NGINX 3.4.0 you can also start with **[7] VPS PREMIUM MANAGER → [1] Prepare to transfer clients from AUTO NGINX**. If you have a recent backup, you can use it.

2. **Choose the destination.** On a new VPS you can check the archive before switching DNS. Keep the old server running until you verify the result. To reuse the same VPS, save everything you need elsewhere first. **Reinstalling Ubuntu erases the data on that VPS.** To check the archive in VPM before reinstalling Ubuntu, you need a separate VPS with VPM.
3. **Clean VPS.** [Install and activate VPM](setup.md#activate). Leave the apps uninstalled. [Upload the archive](backup.md#upload) to `/var/backups/vpm/`. Substitute the original AUTO NGINX filename in the examples. Both the file and directory must belong to `root:root`. Use mode `0600` for the archive and `0700` for the directory.
4. [Check the archive](#check), then [set up DNS and install the panel](#install). Do not run a full restore with an AUTO NGINX archive.

## Reinstall 3X-UI in Premium {#reinstall}

To add a connection type you skipped, reinstall only 3X-UI. Regular [panel or core updates](updates.md#panel) do not require reinstallation.

!!! warning "Before removing 3X-UI"
    Record each user's access restrictions. After the transfer, everyone gets the same set of connections until you restore individual permissions. Notify users of the downtime. Keep the backup private. It contains passwords and private keys.

1. **VPS running VPM.** [Update the manager](updates.md#manager) to 2.6 or later. [Create a full VPM backup](backup.md#create) and download it to your computer. Use a VPM 2.x archive with 3X-UI clients. Leave the original in `/var/backups/vpm/`.
2. [Check the backup](#check) before removing the panel. Confirm that the client count matches.
3. **This step interrupts 3X-UI connections.** In `vpm`, select **[1] 3X-UI → Remove 3X-UI**. Review the summary and confirm removal of the panel only. The manager, activation, Telegram Proxy, and AdGuard Home stay in place.
4. [Install the panel and transfer clients](#install). Skip DNS changes if the server addresses and domains are unchanged.

## Check the archive {#check}

This optional check leaves your installation unchanged. The transfer happens later.

1. In the destination VPS terminal as root, open `vpm` → **[6] Backup → [4] Check client transfer compatibility**. Select the archive by name.
2. Look for **Clients can be transferred**. Check the source and total client count against the old panel. A client can have several restrictions, so the individual counts may overlap.

If the file is missing, check the directory, ownership, and permissions. If the check fails or the total differs, verify the filename and create a fresh backup if necessary. Keep the working panel and existing DNS until you resolve the issue.

[Continue from AUTO NGINX](#install) · [Resume the Premium reinstall](#reinstall)

## Install 3X-UI and transfer clients {#install}

1. **DNS dashboard.** Point the A records for the panel and REALITY to the destination IPv4 address. Update stale AAAA records to the working IPv6 address of that VPS or remove them. [Check both names](troubleshooting.md#dns). Connections may drop while DNS updates.
2. **Destination VPS, SSH as root.** In `vpm`, select **[1] 3X-UI → [1] Install 3X-UI**. Enter the panel and subscription domain, then a different name for REALITY. Choose [connection types](3x-ui.md#extra) and routing. Old routing rules, server keys, and administrator credentials do not transfer.
3. Under **Clients and subscriptions**, select **[2] Transfer clients from backup** and choose the archive. Check the IPv4 address, domains, client count, subscription link status, and connection types. Confirm if everything matches.
4. Wait for setup to finish. Save the new panel URL, username, and password securely.

## Verify the result {#verify}

**In the 3X-UI panel**, open **Clients**. Check the total, names, expiration dates, limits, and access status. Disabled, expired, and over-quota clients remain restricted. Review **Attached inbounds** and reapply individual restrictions. Set up [AmneziaWG](3x-ui.md#awg), [XHTTP over CDN](3x-ui.md#cdn), and [cascades](cascade.md#connect) separately if needed.

| What changed | What to do on each device |
| --- | --- |
| Same panel domain, DNS points to the destination VPS | Open the existing subscription and refresh it. No need to remove or reimport it. |
| New panel domain or a client without a previous link | In **Clients**, select the user and choose **Sub links**. Send each user their own link to [import](3x-ui.md#connect-device). |
| Manually added connection | The old profile may fail. Get current details from the panel or import a subscription. |

**On one device**, select a connection from the refreshed list, connect, and open a website. Check that traffic counters increase. Then ask other users to refresh their subscriptions.

### If setup fails {#recovery}

VPM rolls back to the state just before the new installation. This will not bring back a panel you already removed. If SSH disconnects, [reopen VPM](troubleshooting.md#recovery). If the old VPS is still running, you can point DNS back to it. To recover a removed installation, use its full backup in the original project on a compatible OS version. See [AUTO NGINX recovery](../../guides/backup.md#same-host-restore) or [full VPM restore](backup.md#restore). A full VPM restore replaces all apps with the contents of the backup.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)

    [Terms of use for project materials](../../terms.md)
