---
title: "Frequently asked questions"
description: "Quick answers about VPM activation, choosing apps, moving 3X-UI clients, updates, and backups."
tags:
  - VPM
hide:
  - tags
---

# Frequently asked questions {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

Pick a question to see the answer and a link to the relevant instructions.

<vpm-faq></vpm-faq>

## Installation and subscription

<details class="vpm-question" id="paid" markdown="1">
<summary>I paid for Premium. Why can't I install VPM?</summary>

Join the private group with the Telegram account you used to subscribe. In VPM Assistant, select **🔄 Check access**. [Check access after payment](troubleshooting.md#payment).

[Link to this question](#paid)

</details>

<details class="vpm-question" id="join-group" markdown="1">
<summary>Where can I find the group invite?</summary>

Open your subscription in Tribute with the same Telegram account. If you can't join, [contact Tribute support](troubleshooting.md#payment). You don't need to pay again.

[Link to this question](#join-group)

</details>

<details class="vpm-question" id="choose" markdown="1">
<summary>What should I choose, 3X-UI or XRAY?</summary>

Choose 3X-UI for a web dashboard and more connection types, or XRAY for terminal-based management. [Compare apps](setup.md#choose-apps).

[Link to this question](#choose)

</details>

<details class="vpm-question" id="compatible" markdown="1">
<summary>Which apps can I use together?</summary>

Telegram Proxy and AdGuard Home run individually, together, or with either proxy app. 3X-UI and standalone XRAY cannot share a single VPS. [Choose your apps](setup.md#choose-apps).

[Link to this question](#compatible)

</details>

<details class="vpm-question" id="one-domain" markdown="1">
<summary>Can I use one registered domain?</summary>

Yes. Register one domain and create separate names for the roles you need. The 3X-UI dashboard and REALITY need different names. [DNS examples](setup.md#choose-apps).

[Link to this question](#one-domain)

</details>

<details class="vpm-question" id="transfer-clients" markdown="1">
<summary>Will my subscription links still work after switching from AUTO NGINX?</summary>

Yes, if you keep the panel domain and point it to the new VPS. Users refresh their subscriptions. A new panel domain requires new links. [Check the archive first](transfer.md#check).

[Link to this question](#transfer-clients)

</details>

<details class="vpm-question" id="existing-panel" markdown="1">
<summary>Can I install VPM over an existing panel?</summary>

No. Install VPM on a clean system. With 3X-UI AUTO NGINX 3.1.0 or later, [back up your clients](transfer.md#auto) first. VPM 1.x backups are unsupported.

[Link to this question](#existing-panel)

</details>

<details class="vpm-question" id="expired" markdown="1">
<summary>What happens when my subscription expires?</summary>

Installed services keep running and data stays on your VPS. Paid operations and updates through VPM become unavailable. To regain access, renew, check group membership, and run `vpm`.

[Link to this question](#expired)

</details>

<details class="vpm-question" id="membership" markdown="1">
<summary>Why do I need to stay in the private group?</summary>

VPM verifies group membership when checking access. Use the subscriber account. If access is restricted, rejoin and [check access in the bot](troubleshooting.md#activation).

[Link to this question](#membership)

</details>

<details class="vpm-question" id="servers" markdown="1">
<summary>What does the subscription include?</summary>

All four apps, VPM updates, guides, and support in the private Telegram group. You pay for the VPS and domain separately. [Check the current terms on Tribute](https://web.tribute.tg/s/1fBI).

[Link to this question](#servers)

</details>

<details class="vpm-question" id="private-code" markdown="1">
<summary>When should I request an activation code?</summary>

Request it when the terminal prompts for it. It works once, input is hidden, and it expires after 5 minutes. [Install and activate](setup.md#activate).

[Link to this question](#private-code)

</details>

<details class="vpm-question" id="test-vps" markdown="1">
<summary>Can I test a new VPS before installation?</summary>

Yes. VPM TEST creates a temporary VLESS REALITY Vision proxy connection for free, with no subscription or domain required. You test your own sites and connection speed. [Test instructions](setup.md#test).

[Link to this question](#test-vps)

</details>

<details class="vpm-question" id="reinstall" markdown="1">
<summary>What should I do after reinstalling Ubuntu or changing the IPv4 address?</summary>

Reinstall VPM on a clean system and request a new code. On the same active IPv4 address, the previous link is replaced. A different IPv4 address requires a new activation. [Install and activate](setup.md#activate).

[Link to this question](#reinstall)

</details>

<details class="vpm-question" id="my-vps" markdown="1">
<summary>Where can I view or unlink registered VPS?</summary>

Open "🖥 My VPS" in VPM Assistant. Select a server to view its details, rename it, or unlink it. [Manage VPS](setup.md#my-vps).

[Link to this question](#my-vps)

</details>

## Apps and cascades

<details class="vpm-question" id="connection-types" markdown="1">
<summary>Can I change connection types after installing 3X-UI?</summary>

You can enable or disable connections you set up. To add a type you skipped, [reinstall just 3X-UI and transfer clients](transfer.md#reinstall). Review individual assignments afterward.

[Link to this question](#connection-types)

</details>

<details class="vpm-question" id="x-ui" markdown="1">
<summary>Can I use x-ui?</summary>

Yes. It is the native SSH menu for 3X-UI. For example, you can reset a forgotten password there. [Server details and maintenance](3x-ui.md#clients).

[Link to this question](#x-ui)

</details>

<details class="vpm-question" id="panel-settings" markdown="1">
<summary>Which 3X-UI settings can I change?</summary>

You can manage clients, connection names and states, quotas, and routing. Nginx rules rely on managed ports and dashboard and subscription URLs. [Management details](3x-ui.md#clients).

[Link to this question](#panel-settings)

</details>

<details class="vpm-question" id="xray-types" markdown="1">
<summary>Can I give an XRAY client just REALITY or just XHTTP?</summary>

Yes, if both are installed. Open the client card and select **Change connections**. Refresh the subscription on the device. [Choose connections](xray.md#access).

[Link to this question](#xray-types)

</details>

<details class="vpm-question" id="xray-keys" markdown="1">
<summary>How do I replace a leaked XRAY link?</summary>

Choose **Reissue keys** on the client card. That client's old links and profiles will stop working. Share the [new subscription](xray.md#reissue) with the owner.

[Link to this question](#xray-keys)

</details>

<details class="vpm-question" id="xray-count" markdown="1">
<summary>Why is an XRAY client enabled when the phone is off?</summary>

The client has permission to connect. Open the client card and check **Active now** to see whether the proxy is in use. [Enable statistics and read the counters](xray.md#stats).

[Link to this question](#xray-count)

</details>

<details class="vpm-question" id="cascade-pairs" markdown="1">
<summary>Can I cascade between 3X-UI and XRAY?</summary>

Yes. The two servers can run different apps. The exit VPS needs working REALITY. [Set up a cascade](cascade.md#connect).

[Link to this question](#cascade-pairs)

</details>

<details class="vpm-question" id="cascade-failure" markdown="1">
<summary>Where does traffic go if the cascade exit fails?</summary>

Traffic assigned to the cascade cannot fall back to direct access. Check the connection from the entry VPS, then recover or [replace the exit](cascade.md#change).

[Link to this question](#cascade-failure)

</details>

## Telegram Proxy

<details class="vpm-question" id="telegram-only" markdown="1">
<summary>Can I run just Telegram Proxy?</summary>

Yes. All you need on the server is VPM and one domain name. Open your personal link in Telegram. [Install and connect](telegram.md#install).

[Link to this question](#telegram-only)

</details>

<details class="vpm-question" id="telegram-shared" markdown="1">
<summary>Do I need to replace a shared Telegram link after updating VPM?</summary>

No. The old link stays with the Default client. To revoke access individually, [give each person a separate link](telegram.md#upgrade).

[Link to this question](#telegram-shared)

</details>

<details class="vpm-question" id="telegram-rotate" markdown="1">
<summary>Can I revoke a single link?</summary>

Yes. Select **Rotate key** on that client's card. Other profiles keep working. Use **Disable** for a temporary pause. [Manage access](telegram.md#access).

[Link to this question](#telegram-rotate)

</details>

<details class="vpm-question" id="telegram-usage" markdown="1">
<summary>Why does current traffic differ from quota usage?</summary>

The traffic counter can reset after a restart or inactivity. Quota usage is tracked separately. [Read the stats](telegram.md#stats) or [change a limit](telegram.md#limits).

[Link to this question](#telegram-usage)

</details>

<details class="vpm-question" id="telegram-ip" markdown="1">
<summary>Does one IP mean one device?</summary>

No. Several devices behind one router may share a public IP. A slot becomes available when the last connection from that IP closes. [How IP limits work](telegram.md#ip).

[Link to this question](#telegram-ip)

</details>

## Updates

<details class="vpm-question" id="panel-update" markdown="1">
<summary>How should I update the panel and core?</summary>

Use **3X-UI** in the Update center. VPM compares the versions independently and applies the changes in one operation. [Update procedure](updates.md#panel).

[Link to this question](#panel-update)

</details>

<details class="vpm-question" id="manager-only" markdown="1">
<summary>Why did app versions stay the same after a VPM update?</summary>

A Manager update replaces Manager itself while the apps keep running. Each app has [its own update action](updates.md).

[Link to this question](#manager-only)

</details>

<details class="vpm-question" id="site-update" markdown="1">
<summary>How can I update a site if the app is up to date?</summary>

Open the app in the Update center. If you see **Replace sites**, check the domains and the full list of changes. Updating VPM alone leaves sites intact. [Replace sites](updates.md#sites).

[Link to this question](#site-update)

</details>

<details class="vpm-question" id="nginx-missing" markdown="1">
<summary>Why is Nginx configuration missing from the Update center?</summary>

The item appears when VPM confirms applicable changes. Check for a configuration verification error. [Nginx configuration](updates.md#nginx).

[Link to this question](#nginx-missing)

</details>

<details class="vpm-question" id="adguard-late" markdown="1">
<summary>Why do AdGuard Home updates take time to appear?</summary>

VPM checks the version on request. Open the center or check from the app. A check from the center is reflected in the main menu for the current session. [Update AdGuard Home](updates.md#adguard).

[Link to this question](#adguard-late)

</details>

<details class="vpm-question" id="skip-releases" markdown="1">
<summary>Do I need to install each intervening release?</summary>

Within VPM 2.x, use the version offered in the center. For Nginx, apply the current configuration once. Moving from 1.x requires a [clean installation](setup.md#migration).

[Link to this question](#skip-releases)

</details>

## Backups and support

<details class="vpm-question" id="restore-version" markdown="1">
<summary>Can I restore a backup with another VPM version?</summary>

Backups from 2.9.2 require VPM 2.9.2 or later. You can also restore earlier VPM 2.x backups in 2.9.2. The Ubuntu versions must match. [Check before moving](backup.md#migrate).

[Link to this question](#restore-version)

</details>

<details class="vpm-question" id="missing-file" markdown="1">
<summary>Why is my uploaded backup missing?</summary>

Wait for the upload to finish, then press **r** in the list. Full restore and client transfer use separate lists. [Check the directory and backup type](troubleshooting.md#archive).

[Link to this question](#missing-file)

</details>

<details class="vpm-question" id="restore-stuck" markdown="1">
<summary>What if the restore didn't finish?</summary>

Keep your source VPS and backup. Note the last message VPM displayed. [Check where the restore stopped](troubleshooting.md#restore).

[Link to this question](#restore-stuck)

</details>

<details class="vpm-question" id="keep-connections" markdown="1">
<summary>Can I keep connections when moving servers?</summary>

For a [full VPM move](backup.md#migrate), keep the Ubuntu version, amd64 architecture, and domain names. Check profiles using the old IP. If you [transfer only clients](transfer.md#verify), keep the panel domain and refresh subscriptions to load the new connections.

[Link to this question](#keep-connections)

</details>

<details class="vpm-question" id="backup-storage" markdown="1">
<summary>Where should I store a backup?</summary>

Store it in a secure location off the VPS. The archive contains secrets and is unencrypted. [Download a backup](backup.md#create).

[Link to this question](#backup-storage)

</details>

<details class="vpm-question" id="interrupted" markdown="1">
<summary>What if SSH drops during an operation?</summary>

Reconnect to the same VPS, run `vpm`, and use local recovery if offered. [Return after an interruption](troubleshooting.md#recovery).

[Link to this question](#interrupted)

</details>

<details class="vpm-question" id="help" markdown="1">
<summary>Where can I get help?</summary>

Use the **Technical Support** topic in the private Telegram group. Include the version, step, and redacted error. [What to include](troubleshooting.md#support).

[Link to this question](#help)

</details>

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/faq/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/faq/)

    [Terms of use for project materials](../../terms.md)
