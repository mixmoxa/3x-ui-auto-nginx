---
title: "Troubleshooting"
description: "Troubleshoot activation, panel access, interrupted SSH sessions, and subscription issues after a move."
tags:
  - VPM
hide:
  - tags
---

# Troubleshooting {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

Write down what you saw and at which step. If SSH dropped or VPM offered recovery, start with [returning after an interruption](#recovery).

## I paid for Premium but still can't access VPM {#payment}

1. **In Tribute**, open your subscription with the Telegram account you used to pay. Check that it's active and join the private group. If you were charged but don't see a subscription or invite, contact support on the [Tribute page](https://web.tribute.tg/s/1fBI). Don't pay again.
2. **In Telegram**, open the group with that account. Send `/start` to [@VPManagerApp](https://t.me/VPManagerApp). If access is restricted, select **🔄 Check access**. If the check is temporarily unavailable, wait and select **🔄 Check again**.
3. Once you see **🚀 Install or update**, [continue setup](setup.md#activate). If you're in the group and access is still restricted, [report the error](#support). Never share your activation code.

## Activation code rejected {#activation}

1. **Telegram.** Check that you're signed in with the subscriber account and are still in the private group. In VPM Assistant, select **🔄 Check access** if access is restricted. If the check is temporarily unavailable, wait and select **🔄 Check again**.
2. When the terminal is ready for a code again, select **🔄 Get a new code** in the bot. In the terminal, select **[1] Retry** and paste the new code in full. Input is hidden. Each code works once and expires after 5 minutes. A new code replaces the previous one.
3. Open `vpm` and check that **Access** shows **Verified**. If a fresh code is rejected even with verified access, send [support](#support) the error text with the code removed.

### Access check fails after an update or IP change

If an older VPM 2.x version displays an access verification error, use the [fresh install and update command from the bot](updates.md#manager). Your apps stay in place. You do not need to disable IPv6 or unlink the VPS.

VPM verifies the link to your public IPv4 address at sign-in. If the address changes or you reinstall Ubuntu, you may need a new code. [Manage linked VPS](setup.md#my-vps). If the error persists on the current version, send support the VPM version, step, and error text without the code.

## Domain check or certificate issuance fails {#dns}

1. **Your computer.** Run the following with the affected name. Compare IPv4 with your hosting dashboard. DNS may still show old records.

    ```bash
    nslookup -type=A panel.example.com
    nslookup -type=AAAA panel.example.com
    ```

2. **DNS dashboard.** Correct the name, A record, or obsolete AAAA record. Each name needs one A record pointing to this VPS's public IPv4 address. All AAAA records must point to its working IPv6 address. [Check inbound IPv6 settings](settings.md#network). Choose **DNS only** for direct records in Cloudflare. Check your provider's firewall rules. HTTP-01 validation requires inbound TCP/80. Regular HTTPS uses TCP/443.
3. Once DNS shows the expected address, retry the action in VPM. Check that installation or restoration finishes and the HTTPS address opens. If the name and port are correct but certificate issuance still fails, send [support](#support) the step and a redacted error.

## Dashboard or website will not open, or a connection fails {#panel}

1. **Browser or client.** Open the full HTTPS dashboard URL from **Server details and diagnostics** or **Connection details**, including its path. The bare domain can show a regular site or a 404. In your client app, check that you imported the current link and selected a supported connection type. For a certificate error, [check DNS](#dns) before using the dashboard.
2. **VPS terminal, root.** Open `vpm`, find the app, and read its status. If it shows **Stopped**, open the app and select its start action if you need the service and the item is available. **Service failed**, **Unknown status**, or **Needs attention** call for reading the reason VPM gives. If Telegram Proxy has no start action and its status does not recover, ask for help.
3. After starting, look for **Running**, then try the full URL or client connection again. If startup fails or the problem remains, save the redacted message and [contact support](#support).

## XRAY connection fails {#xray}

1. **On the VPS**, open `vpm` → **[2] XRAY**. If stopped, choose **[3] Start**.
2. In **[2] Client management**, find the client and open the card. Check access and allowed connections. If the menu looks different, [update VPM to 2.9](updates.md#manager).
3. Return to XRAY and choose **[7] Check connections**. [Review the results](xray.md#check) for certificates, subscriptions, and the connection type you use.
4. **On the device**, refresh the subscription and select an allowed connection. If the keys were reissued, [import the new subscription](xray.md#reissue). Connect and check that websites load.

## Telegram won't connect or limits are missing {#telegram}

1. **On the VPS**, open `vpm` → **[3] Telegram Proxy**. If the service is stopped, you can still view clients and links. If it has failed, [contact support](#support). A working website alone does not confirm a working proxy.
2. If just one person is affected, open **[2] Manage clients** and select their card. Check access and the remaining quota. If all IP slots are in use, close extra connections or [change the limit](telegram.md#limits). After rotating a key, send the [current link](telegram.md#connect).
3. If **[5] Limits** is missing from the card, return to Telegram Proxy and check **[5] Stats and limits**. An older installation requires [a separate activation step](telegram.md#upgrade). If stats are enabled but unavailable, usage is unknown. You can still view links.
4. **On the device**, select the correct proxy in Telegram and send a message to Saved Messages. If the issue persists, [report it](#support) without including the link or QR code.

## Expected update is missing {#updates}

1. Open **[5] Update center** and select **Check for updates**. Compare the installed version with VPM's offer. For AdGuard Home, check whether VPM reached its release source.
2. If **Nginx configuration** is absent, look for **Could not verify Nginx configuration**. Without that message, an absent item generally means there are no confirmed changes. See [how configuration applies](updates.md#nginx).
3. If a check explicitly fails, a version shows **Version unverified**, or an update source is unavailable, check the app status. If the error persists, send it to [support](#support). Independent updates may still be available.

To [replace sites](updates.md#sites), select the app even if its version hasn't changed. If the old page still appears after replacement, check for pending Nginx updates and reload the page without the browser cache.

## VPM can't find my backup {#archive}

1. **On your computer**, check the destination in SFTP. The archive must be directly in `/var/backups/vpm/` on the target VPS. Match its size to the original. Keep the exact original filename without additions like `(1)`. Don't extract the file.
2. **In VPM**, use **[6] → [3]** to restore your own VPM 2.x backup. Use **[6] → [4]** to transfer just 3X-UI clients from AUTO NGINX or VPM. Press **r**. Never rename an AUTO archive to look like a VPM backup.
3. If the file is still missing or rejected, check the [Manager version](backup.md#versions) and [upload requirements](backup.md#verify-upload). Use a regular file owned by `root:root`. If you sign in with sudo, follow the [sudo instructions](backup.md#upload-sudo). Never grant everyone access to the file.

## Restore stopped {#restore}

**Before confirmation.** Note the reason. Check that the Ubuntu versions match, then check [backup compatibility](backup.md#versions) and [DNS records](#dns) for every name. Resolve the reported issue before selecting the archive again.

**After confirmation.** Keep the source VPS and the backup. If SSH dropped or VPM offers local recovery, [return to VPM](#recovery). Wait until you know the outcome before you retry the restore or reinstall any apps.

If VPM reported success, check services, [UFW rules](settings.md#firewall), and [existing connections](#after-move). If the result is unclear, [send support](#support) the last message and the step you reached. Never send the archive. It contains private keys.

## SSH dropped or VPM offers recovery {#recovery}

1. Reconnect to the same VPS. If SSH is unavailable, open the provider's VPS console to check access.
2. **VPS terminal, root.** Run `vpm`. If it offers **Local recovery**, read which operation it applies to and confirm. VPM uses saved state to finish or roll back an interrupted operation. Local recovery can appear before subscription verification. Wait for the result.
3. If VPM exits after recovery, run `vpm` again. Check the affected app's status and test a real client connection. If recovery remains unverified, preserve the server's state and send the message to [support](#support). Keep the operation's files in place and avoid reinstalling over the existing setup.

## Old connections fail after a move {#after-move}

**Transferred only 3X-UI clients?** Refresh the existing subscription. If the panel domain changed, get a new link from **Clients → Sub links**. Check individual assignments and reconfigure any cascade. [Verify the transfer](transfer.md#verify).

**Restored all VPM apps?** Check that all original names resolve to the new IPv4 address, look for stale AAAA records, and refresh the subscription in your client. Profiles that use the old IP directly may need a new address. In VPM, check that the required services are running. Open the dashboard in a browser, then test from a device. If the issue persists, keep the source VPS available and [contact support](#support) before shutting it down.

## Get help {#support}

Open the **Technical Support** topic in the private Telegram group. Include the VPM version, Ubuntu version, app, menu action, steps you took, and a redacted error. Mention any SSH interruption or DNS or dashboard changes. Hide dashboard URLs, private IP addresses and domains, logins, passwords, keys, connection links and QR codes, activation codes, and archive contents. Keep backup archives private.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/troubleshooting/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/troubleshooting/)

    [Terms of use for project materials](../../terms.md)
