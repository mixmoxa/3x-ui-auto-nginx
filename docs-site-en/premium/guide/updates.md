---
title: "Update center"
description: "Update VPM, apps, proxy websites, and Nginx rules without reinstalling. Learn what to select in the Update center and how to check the result."
tags:
  - VPM
hide:
  - tags
---

# Update center {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

Connect to your VPS over SSH as root, run `vpm`, and open **[5] Update center**. For routine maintenance, check the Manager first, then return to the center and update apps one at a time as needed. Before changing apps, [save a backup](backup.md#create) and pick a time when a brief interruption is acceptable.

**After upgrading to 2.9.2**, check the following.

- If automatic updates were already enabled, [decide whether to include stable Ubuntu updates](settings.md#automatic). Updating VPM leaves the existing policy in place.
- Before a move, [check the VPM version on your destination VPS](backup.md#migrate). Backups from 2.9.2 require VPM 2.9.2 or later.

**Moving from VPM 2.8 to 2.9?** [Update the manager](#manager). Your apps keep running without a restart. Enabling XRAY statistics and updating Telegram Proxy are separate, optional steps.

- **XRAY.** [Client management](xray.md#clients), [routing](xray.md#routing), and [connection checks](xray.md#check) are available immediately. To see traffic on an existing installation, [enable statistics](xray.md#stats). Confirming restarts Xray.
- **Telegram Proxy.** To switch to Telemt 3.5.18, return to the center and [update Telegram Proxy](#telegram) separately. Existing links stay valid.
- **3X-UI.** If [Nginx configuration](#nginx) is available, review the changes. The rules for service directories disable directory listings while preserving subscription links.
- **Still using older websites on your domains?** [Review the available changes](#sites). You can keep your sites until you're ready.

Choose apps by name. Numbers depend on which apps are installed. An arrow next to an app means an update is available. The **Available** count includes VPM itself, each app with an update, and applicable Nginx configuration changes.

Select **Check for updates** to refresh the list. A new release may appear in VPM later than on the developer's site.

## Update VPM {#manager}

1. In the center, select **[1] VPS Premium Manager**, compare versions, and confirm the update.
2. Wait for the menu and check the version in the header. If the session ended, run `vpm` again. The apps keep running with their current versions. A Manager update requires no VPS reboot.
3. For app maintenance, reopen **[5] Update center** and select the component you need.

If an older VPM 2.x version cannot verify access, open [VPM Assistant](https://t.me/VPManagerApp) and select **🚀 Install or update → 📋 Copy command**. Run the fresh command in the VPS terminal as root. If VPM requests a code, [get a new one](setup.md#activate) and confirm the offered update. You do not need to reinstall Ubuntu or the apps.

## Websites on proxy domains {#sites}

VPM creates websites during installation. A Manager update delivers new materials and leaves live sites in place. To replace them without reinstalling, select **the app itself**. Look for **Replace sites** in the summary even if the software version is unchanged.

1. In **[5] Update center**, apply [Nginx configuration](#nginx) first if available. This lets browsers check for updated files on the next request. Starting with the app works too.
2. Select **3X-UI**, **XRAY**, or **Telegram Proxy**. XRAY and Telegram Proxy must be running. Check the domains in the summary. VPM replaces both sites for 3X-UI, the sites for all installed XRAY transports, or the single site for Telegram Proxy.
3. Read **the full summary**. Replacing the Telegram Proxy site also applies pending shared Nginx changes, including routes for other apps. If the list includes a software update, connections may briefly drop.
4. On the final screen, **[1] Update** applies the entire list. Press **0** or Enter to postpone everything. When only sites change, VPM keeps settings and connections intact and skips software downloads and app restarts.
5. After VPM reports success, open each listed domain over HTTPS without the dashboard path. Check the home page and one internal page. If the old design still appears, reload without the browser cache. Test your usual connection and return to the center. Completed changes disappear from the list.

If Nginx configuration is still offered, apply it separately. You can leave the updated sites alone. [Restoring a backup](backup.md#restore) brings back the files in the archive, so older sites may be offered an update again.

## 3X-UI and its built-in Xray core {#panel}

1. In the center, select **3X-UI**. You can also use **[1] 3X-UI** → **Update 3X-UI**. One action compares panel and core versions independently and offers upgrades for outdated components. A component newer than VPM's offer may remain in place while the other is updated.
2. Read the summary. VPM may offer technical connection settings or a Clash template change even when versions match. An update can recreate a deleted standard connection in a disabled state, without its old clients or links. Avoid editing the dashboard during the operation. If you agree to all listed changes, confirm and wait for the result.
3. Check the versions, sign in to the dashboard, refresh a subscription in your client app, and test a connection. If the panel was already stopped, start it from the 3X-UI menu when needed.

VPM recommends this route. Supported native updates through the dashboard and `x-ui` SSH menu also work. If your panel is newer than VPM's offer, wait for a compatible release before using VPM to reconcile its technical settings.

## XRAY and geodata {#xray}

Select **XRAY** in the center or **Update XRAY and geodata** in the app menu. Geodata contains lists of addresses and domains used in routing. If XRAY is stopped, start it from its app menu first. Check both versions and confirm. Connections may briefly drop. Afterward, check the versions and an existing client connection.

## Telegram Proxy {#telegram}

1. With the proxy running, select **Telegram Proxy** in the center or open **[3] Telegram Proxy** → **[3] Update Telegram Proxy** from the main menu.
2. Check the Telemt version and review the full list. In 3.5.18, new WEB pages use PUT. Pages already open can still use POST. Links, keys, and limits stay in place. Updating Telemt may briefly interrupt connections.
3. If the list includes a [website replacement](#sites), any pending changes to the shared Nginx configuration will apply with it. Select **[1] Update** to apply the entire list or **0** to postpone it.
4. Wait for **Telegram Proxy updated**. In Telegram, check your existing connection and send a message to Saved Messages.

## AdGuard Home {#adguard}

Open the center or **[4] AdGuard Home** → **Update AdGuard Home**. VPM checks the latest stable release on request. After a check from the center, its result is visible in the main menu until the current session ends. Select **Check for updates** to refresh it. **Source unavailable** means VPM could not retrieve a result.

If AdGuard Home is stopped, start it in its app menu. Review the versions and summary, then confirm. If the summary includes AGH route changes, the update also applies the managed Nginx configuration. Web dashboard updates are disabled. Afterward, sign in to the dashboard and [test DNS from a device](adguard.md#doh).

## Nginx configuration {#nginx}

Nginx accepts HTTPS requests and routes them to installed apps. **Nginx configuration** applies the current managed settings, including routes for neighboring apps. This preserves the Nginx package version, apps, and certificates. If you skipped several releases, apply the latest configuration in one step.

1. Look for **Nginx configuration** under **[5] Update center**. The item only appears when VPM confirms applicable changes. It is absent when there are no differences or another operation has already applied them. If VPM specifically says it could not verify the configuration, see [troubleshooting](troubleshooting.md#updates).
2. Select the item and confirm **Update**. VPM checks the configuration before gracefully reloading it. Checking for updates or updating Manager alone leaves these changes pending.
3. Check for success and verify your existing dashboards and connections. Once there are no remaining changes, the item disappears. Applying configuration requires no VPS reboot.

## Ubuntu and the Nginx package {#system}

Maintain the Nginx Stable package and Ubuntu packages under [VPS settings](settings.md#automatic). If Ubuntu requests a reboot after a system update, schedule a suitable time. Run `vpm` again when the session has ended or when local recovery tells you to return.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/updates/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/updates/)

    [Terms of use for project materials](../../terms.md)
