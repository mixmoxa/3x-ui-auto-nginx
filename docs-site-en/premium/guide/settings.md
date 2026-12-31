---
title: "VPS settings"
description: "Manage inbound IPv6, firewall settings, automatic Ubuntu updates, and swap in VPM."
tags:
  - VPM
hide:
  - tags
---

# VPS settings {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

Connect to your VPS over SSH as root, run `vpm`, and select **[8] VPS settings**. Viewing status and returning with **[0]** leave server settings unchanged.

## Ubuntu, Nginx Stable, and reboot time {#automatic}

**Automatic updates.** In **[8] → [2] Automatic updates**, choose **Enable** or **Change time**. Enter a time in HH:MM outside the 02:00 to 02:59 maintenance window, using the VPS's local clock. Enter selects 03:30. VPM may offer this mode when you install your first app. Choose [0] on that prompt to keep the OS settings as they are.

**New in VPM 2.9.2.** When you enable automatic updates, Ubuntu gets security fixes and stable packages from Updates. If Ubuntu Pro is active, eligible ESM Apps and ESM Infra security fixes are included. VPM does not subscribe you to Ubuntu Pro.

**Already using automatic updates?** Updating VPM leaves the existing policy in place. To include stable Ubuntu updates, open **[8] → [2] → [3] Expand updates**, review the changes and confirm. Your reboot time stays the same. This option only appears for the previous policy. Return to **[8] → [2]** to check the policy and time.

| VPS local time | Action |
| --- | --- |
| 02:00 | Check package indexes and download eligible updates. |
| 02:10 | Install eligible Ubuntu updates and, once the shared Nginx setup is in place, nginx.org Stable packages. |
| Chosen time | Reboot if Ubuntu requires it. |

**A reboot interrupts active connections, including SSH.** Check the saved time in the menu. The schedule follows the VPS's time zone. A busy APT can delay updates. Changing the time or choosing **Disable** leaves any reboot already scheduled by Ubuntu in place. Use `shutdown --show` to check it. If VPM marks the policy as unverified, check with support before editing OS files.

**Manual update.** Choose **[8] → [1] System update** during a maintenance window. Confirm to update available packages from configured sources. Services can restart. The existing schedule stays in place, and a manual update does not schedule a reboot. If Ubuntu recommends rebooting after success, run `sudo reboot` at a convenient time. If APT is busy, wait for it to finish. If package configuration fails, run `dpkg --audit` as root and check the error. Some packages may already have updated.

The Nginx Stable package is maintained alongside OS packages. [Nginx configuration](updates.md#nginx) applies app routing changes separately. VPM prepares its Stable base when installing apps and retains it after the last app is removed.

## Firewall and SSH {#firewall}

Go to **[8] → [3] UFW firewall** to see rules or enable protection. When installing an app, VPM enables UFW and checks the managed rules and SSH access. If the SSH check fails, keep the current session open and use the provider console to check access. Make sure you can open a second SSH session. VPM accounts for the current port and access restrictions. Installing Manager alone leaves UFW unchanged. Disabling UFW can expose services to the internet, so inspect the rules when troubleshooting.

## Swap {#swap}

Swap uses disk space when memory is under pressure. In **[8] → [4] Swap file**, view memory and swap usage, choose 1 or 2 GiB if needed, and confirm. VPM manages its own swap file and preserves other swap. Replacement needs space for the new file plus a reserve for the system. Removing swap requires available RAM. If VPM stops the operation, review the reason it gives. After a change, verify the new size in the same menu.

## Network settings and IPv6 {#network}

When installing network apps, VPM checks Nginx limits. With the default CUBIC policy and kernel support, VPM may enable BBR for new TCP connections. Explicit administrator settings are preserved. Installing AdGuard Home alone leaves the TCP algorithm unchanged. The VPS menu has no switches for these optimizations.

A public IPv4 address is enough to get started. Each domain name needs a single A record pointing to that address. You can add AAAA records for any of the four apps if all those records point to a working public IPv6 address on the same VPS. During app installation or a 3X-UI domain change, VPM automatically enables inbound IPv6 if it finds a suitable AAAA record. You do not need to enable it manually first.

### Inbound IPv6 {#inbound-ipv6}

1. In `vpm`, open **[8] VPS settings → [5] Inbound IPv6**. Check IPv6 availability on the VPS and the current inbound mode.
2. If an installed app needs IPv6, choose to enable it and confirm. VPM configures Nginx and the required UFW rules. IPv4 keeps working. If DoT is enabled, this also applies to TCP/853.
3. Check that the mode shows IPv4 + IPv6. Make sure the names point to the correct addresses and connections work over both address families.

Before disabling inbound IPv6, check the AAAA records of all VPM domains. Remove the records if those addresses should no longer accept connections. Otherwise devices may try to use unreachable IPv6 addresses. Disabling inbound IPv6 does not disable IPv6 in Ubuntu or change outbound connections from the VPS. Removing AAAA records does not disable the mode automatically.

For a cascade, you can select IPv6 if the entry VPS can reach the exit over IPv6. The entry VPS does not need inbound IPv6 for that.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/settings/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/settings/)

    [Terms of use for project materials](../../terms.md)
