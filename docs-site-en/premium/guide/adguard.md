---
title: "AdGuard Home"
description: "Set up AdGuard Home and encrypted DNS on your VPS and verify device queries."
tags:
  - VPM
hide:
  - tags
---

# AdGuard Home {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

AdGuard Home filters the DNS queries apps use to look up website addresses. Filter lists can block ad and tracker domains. Ads served from the same domain as the site may still appear. DNS over HTTPS (DoH) encrypts queries over HTTPS. DNS over TLS (DoT) uses a separate TLS port.

## Install {#install}

Use an [activated VPM](setup.md#activate) and a [dedicated domain name](setup.md#choose-apps), such as `dns.example.com`, with one A record pointing to your public IPv4 address. If IPv6 works, you can add an [AAAA record](settings.md#network). Keep TCP/80 reachable for certificate issuance and renewal and TCP/443 for the dashboard and DoH.

1. **VPS terminal, root.** In `vpm`, open **[4] AdGuard Home** → **[1] Install AdGuard Home**. Enter the domain name and check the IPv4 address.
2. At **Enable DoT?**, leave it disabled if you only need DoH. Enable it for [Android Private DNS](#dot). This opens TCP/853 to anyone who can reach the server. DoT does not have individual ClientID authorization.
3. Review **Setup summary**, confirm, and choose whether to enable [automatic updates](settings.md#automatic) if prompted. **Save the details now**, including the full dashboard URL, login, password, DoH URL, and the DoT hostname if enabled. Enter moves through the pages. **Connection details** shows the addresses and login later. The password is shown only during setup.
4. **Browser.** Open the full dashboard URL and sign in. Check the active blocklists under **Filters**. To test from a device, use [DoH](#doh) or [DoT on Android](#dot).

## DoH in Firefox on a computer {#doh}

1. Get the full HTTPS DoH URL from **Connection details** in VPM. Keep the whole path, which differs from the dashboard URL. To identify a separate client, append a slash and the ClientID you configured in AdGuard Home.
2. **Firefox.** Open **Settings** → **Privacy & Security** → **DNS over HTTPS**. Open advanced settings, select a mode that lets you choose the provider, and enter the full DoH URL as the custom provider. Labels vary by Firefox version. [Firefox Help on DoH settings](https://support.mozilla.org/en-US/kb/dns-over-https).
3. Browse to a site and check for a new entry in AdGuard Home's **Query Log**. Check the time and the site's name. This procedure configures DNS for Firefox.

## DoT on Android {#dot}

1. **VPS terminal.** If DoT is off, choose **Enable DoT** in `vpm` → **[4] AdGuard Home** and confirm opening TCP/853. Check that the provider allows the port. Find the DoT hostname under **Connection details**.
2. **Android device.** In system settings, find **Private DNS**. Choose **Private DNS provider hostname**, enter `dns.example.com` (use your hostname without a scheme or path), and save. [Android Help on Private DNS](https://support.google.com/android/answer/9654714?hl=en).
3. Open a website and check for a new entry in the **Query Log**. If sites stop loading after you save, return to the previous Private DNS setting and check the hostname, TCP/853, and AdGuard Home status.

For maintenance, use the [Update center](updates.md#adguard). Installing AdGuard Home leaves the VPS's own system DNS unchanged.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/adguard/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/adguard/)

    [Terms of use for project materials](../../terms.md)
