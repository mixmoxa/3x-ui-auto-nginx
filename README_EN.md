<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="3x-ui-auto-nginx"></a>
<a id="-where-to-start"></a>

<p align="center">
<a href="README.md"><img src="docs-site/assets/readme/horizon/tab-ru.png" width="95" alt="Русский"></a><a href="#3x-ui-auto-nginx"><img src="docs-site/assets/readme/horizon/tab-en.png" width="85" alt="English"></a><a href="README_ZH_CN.md"><img src="docs-site/assets/readme/horizon/lang-zh.png" width="90" alt="简体中文"></a><a href="README_ES.md"><img src="docs-site/assets/readme/horizon/lang-es.png" width="80" alt="Español"></a><a href="README_TR.md"><img src="docs-site/assets/readme/horizon/lang-tr.png" width="69" alt="Türkçe"></a><a href="README_AR.md"><img src="docs-site/assets/readme/horizon/lang-ar.png" width="62" alt="العربية"></a><a href="README_FA.md"><img src="docs-site/assets/readme/horizon/lang-fa.png" width="61" alt="فارسی"></a>
</p>

<h1 align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/start/"><picture><source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-cover-mobile.png" /><img src="docs-site/assets/readme/horizon/en-cover.png" width="100%" alt="3X-UI AUTO NGINX. Your own proxy on your VPS. Installation guide"></picture></a><br>
<a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases"><img src="https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=Downloads&amp;style=flat&amp;labelColor=102f2c&amp;color=00745e" width="134" alt="Downloads"></a> <a href="https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest"><img src="https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx?label=Release&amp;style=flat&amp;labelColor=102f2c&amp;color=195a53" width="128" alt="Release"></a>
</h1>

<p align="center">
<a href="#installation"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-start-phone.png" /><img src="docs-site/assets/readme/horizon/en-start.png" width="50%" alt="Install on a fresh VPS"></picture></a><a href="#installation-vs-update"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-maintain-phone.png" /><img src="docs-site/assets/readme/horizon/en-maintain.png" width="50%" alt="Maintain an existing VPS"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-guides-phone.png" /><img src="docs-site/assets/readme/horizon/en-guides.png" width="33.3333%" alt="Documentation"></picture></a><a href="https://t.me/promsdev"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/telegram-phone.png" /><img src="docs-site/assets/readme/horizon/telegram.png" width="33.3333%" alt="Telegram"></picture></a><a href="#support-development"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-help-phone.png" /><img src="docs-site/assets/readme/horizon/en-help.png" width="33.3333%" alt="Support the project"></picture></a>
</p>

<a id="-why-this-project"></a>
<a id="automated-3x-ui-and-xray-installation-on-your-vps-with-nginx"></a>
<a id="why-this-project"></a>

<a id="three-ways-to-connect-with-one-subscription"></a>

## Your own proxy on a VPS with 3X-UI

The free **AUTO NGINX** manager installs and configures 3X-UI, Xray, Nginx and HTTPS. One subscription link gives you three ways to connect: **VLESS REALITY**, **XHTTP** and **Hysteria2**.

**Need more options?** During installation, you can add **AmneziaWG 3.1**, **XTLS Vision**, **VLESS WebSocket**, **Trojan gRPC** and a preconfigured **XHTTP profile for CDN** with GET requests and an extra layer of VLESS ML-KEM-768 encryption.

[Explore protocols and connection options ↗](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<p align="center">
<a href="#cover-sites"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-wall-phone.png" /><img src="docs-site/assets/readme/horizon/en-wall.png" width="50%" alt="Cover sites. 2,592 design and content options"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-tower-phone.png" /><img src="docs-site/assets/readme/horizon/en-tower.png" width="50%" alt="VPS security. HTTPS, UFW and rate limits"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-bridge-phone.png" /><img src="docs-site/assets/readme/horizon/en-bridge.png" width="50%" alt="Cascade. Link two servers and choose a route"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-globe-phone.png" /><img src="docs-site/assets/readme/horizon/en-globe.png" width="50%" alt="Personal DNS with AdGuard Home"></picture></a>
</p>

<a id="what-you-get"></a>

<details>
<summary><strong>What else can I do with AUTO NGINX?</strong></summary>

Add users in 3X-UI and set data limits and expiration dates. When you give someone access to another connection, they can refresh their subscription to see it in the app.

From the AUTO NGINX menu, you can change domains without reinstalling, [create backups](#backup--restore) and open [Telegram Web Proxy Manager](#telegram-web-proxy-manager).

</details>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/vpm-en-dark-mobile.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs-site/assets/readme/vpm-en-light.png" />
    <img src="docs-site/assets/readme/vpm-en-dark.png" width="100%" alt="Try VPS PREMIUM MANAGER in your browser">
  </picture>
</a>
</p>

<a id="installation"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## <img src="docs-site/assets/readme/horizon/chapter-install.png" width="32" alt=""> Install on a fresh VPS

You'll need **one domain** and a **fresh VPS** running Ubuntu 24.04, Ubuntu 26.04 or Debian 13 on amd64 (x86_64). [Choose a VPS and set up your domain](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/vps-domain/).

1. Point two subdomains to the server's IP address. For example, use `panel.example.com` for the panel and subscriptions and `edge.example.com` for REALITY. Two separate domains also work.
2. If your provider filters inbound traffic, allow TCP ports 80 and 443 and UDP port 443. [Check all requirements](#technical-details).
3. [Connect to the VPS over SSH](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-ssh) as `root`. If you signed in as a sudo user, run `sudo -i` on the VPS.

**Run this command in the VPS terminal.** The manager will ask you to choose a language.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

> [!CAUTION]
> **Already running AUTO NGINX? Go to [server maintenance](#installation-vs-update).** Confirming a reinstall deletes the project settings and the 3X-UI database.

On a fresh VPS, choose **1. English**, then **1. Installation**. To connect a device right away, answer `Y` when asked to create a client and subscription. Keep the terminal open until the final report appears.

<a id="installation-options"></a>
<a id="what-to-choose-during-installation"></a>
<a id="5--russian-websites-via-cloudflare-warp"></a>
<a id="8--automatic-client-and-subscription"></a>

<details>
<summary><strong>How to answer the seven setup questions</strong></summary>

For a first installation on a single VPS, start here.

| Setup question | What to choose |
| --- | --- |
| 1. Panel domain | Your first subdomain, e.g. `panel.example.com` |
| 2. REALITY domain | Your second subdomain, e.g. `edge.example.com` |
| 3. Enhance VPS security? | `Y` enables Fail2ban, encrypted DNS and automatic security updates. If a reboot is needed, the VPS can restart at 04:38 server time, even with active connections. |
| 4. Add connections? | `N` keeps the three standard profiles. [See optional profiles](#connection-profiles). |
| 5. Use Cloudflare WARP? | Leave the default `N` unless you need to route requests to selected Russian sites through Cloudflare. **Choose `N` on a cascade entry server.** |
| 6. Install AdGuard Home? | `N` for a proxy only. To filter ads on your devices, choose `Y` and configure [personal DNS](#personal-dns). |
| 7. Create a client and subscription? | `Y` to get a link now. Choose `N` if you plan to import clients from a backup. |

If you enable WARP, the installer registers a device with Cloudflare and accepts its terms. Some sites may slow down or stop loading.

</details>

Save the **full panel URL, username and password**, along with the subscription link if you created a client. Keep them private. Reboot the VPS manually if the installer asks you to.

<a id="device-setup"></a>

### Connect your phone or computer

1. [Choose an app for your device](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/clients/). Import the subscription link from the installation report.
2. Refresh the subscription, pick a profile and connect.
3. Open a website through the proxy. In 3X-UI, check that the client's traffic counter increases.

<details>
<summary><strong>Where do I find the panel and subscription link?</strong></summary>

Open the full panel URL, including the path after the domain name. If you see a regular website, check **6. My server details** in AUTO NGINX. It also shows the username, but not the password.

If you skipped client creation, open the client list in 3X-UI and add a client. Enter a name under **Email**, select the inbounds the client can use and save.

Select the client in the list and open the subscription links to copy the URL.

</details>

<details>
<summary><strong>Installation stopped or I can't connect</strong></summary>

If the report says `PARTIAL`, check **Core stack** and read the warning. Find the cause before trying again. [Check the installation result](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-check).

If the panel opens, make sure Xray is running. Refresh the subscription and try another profile. Check the domains and ports against the [setup guide](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/).

</details>

<a id="download-manager"></a>
<a id="one-manager-for-your-server"></a>
<a id="-update-the-project-or-migrate-to-a-new-version"></a>
<a id="installation-vs-update"></a>

## <img src="docs-site/assets/readme/horizon/chapter-service.png" width="32" alt=""> Maintain an existing server

Connect over SSH and run the following command as `root` to open the latest menu. Opening the manager leaves your server settings unchanged.

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

Choose **1. English**. **Skip 1. Installation on an existing server.** Confirming a reinstall deletes the project settings and the 3X-UI database.


<details>
<summary><strong>Find your way around the AUTO NGINX menu</strong></summary>

- **2. Change Domains** changes the panel and REALITY domains.
- **3. Backups** lets you [save settings or transfer clients](#backup--restore).
- **4. Telegram Web Proxy Manager** opens the [Telegram proxy manager](#telegram-web-proxy-manager).
- **5. Cascade** lets you [link two VPS instances](#cascade).
- **6. My server details** shows service URLs and usernames.
- **7. VPS PREMIUM MANAGER** helps you [prepare to switch to VPM](#vps-premium-manager).

</details>

<a id="update-in-place"></a>
<a id="updating-the-project"></a>
<a id="update-without-reinstalling"></a>

<details>
<summary><strong>Update the 3X-UI panel or Xray core</strong></summary>

[Make a backup](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) first and save it off the VPS. Updating may briefly interrupt connections.

- **3X-UI panel.** Run `x-ui` as `root` in the VPS terminal and select the panel update option.
- **Xray core.** Sign in to the 3X-UI web panel and select the core version you want.

Update one component at a time. After each change, sign in to the panel and open a website through your existing connection.

[Panel and core updates](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#components) · [Interrupted project update](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

</details>

<a id="change-domains"></a>
<a id="-change-domains"></a>

<details>
<summary><strong>Change domains without reinstalling</strong></summary>

Point the new domain to the VPS and make sure TCP port 80 is reachable for certificate issuance. In **2. Change Domains**, choose the panel domain, the REALITY domain or both.

The manager makes a backup and sets up certificates. Clients and traffic statistics stay intact. Changing the panel domain changes subscription URLs. Check the new addresses in **6. My server details** and update them on your devices.

If you see `ROLLBACK_UNVERIFIED`, keep the archive and recovery files. Check the server before retrying.

[Change domains step by step](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/) · [Recover from an error](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/#domain-error)

</details>

<a id="backup--restore"></a>
<a id="backup-restore"></a>
<a id="backups"></a>
<a id="-backup--restore"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-stone-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-stone.png" width="100%" alt="Backup and restore guide">
</picture></a>
</p>

Select **3. Backups → 1. Create backup**. Wait for **Archive created and verified**, then [copy the archive to your computer](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#download-backup). Backups are stored in `/var/backups/x-ui/` on the VPS. Protect them because they contain passwords and keys.

<a id="restore-on-new-vps"></a>
<a id="recovery-on-a-new-vps"></a>

<details>
<summary><strong>Move an entire AUTO NGINX installation to another VPS</strong></summary>

1. Prepare a fresh VPS with the same OS, version and architecture. **Skip the AUTO NGINX installation.**
2. Upload your Backup v3 archive to the new VPS, [launch the manager](#download-manager) and select **3. Backups → 3. Restore backup**.
3. Check the OS, architecture and component list before confirming. Restoring overwrites project data on the target VPS. If the manager is waiting for system updates, leave the VPS running.
4. Point your domains to the new IP, sign in to the panel and test a connection from your device.

A full restore is blocked if Telegram Web Proxy Manager is already installed on the destination VPS. Back up the Telegram proxy separately.

[Full restore](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) · [Restore on the same VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#same-host-restore)

</details>

<a id="update-from-2x"></a>
<a id="restore-clients"></a>
<a id="migrate-from-2x"></a>
<a id="restore-clients-and-subscriptions"></a>

<details>
<summary><strong>Import clients into a fresh AUTO NGINX installation</strong></summary>

1. Save the Backup v3 archive on your computer. Keep the panel domain and subscription types to reuse existing links.
2. During the [fresh installation](#installation), answer `N` when asked to create a client. Upload the archive to the VPS.
3. Select **3. Backups → 4. Restore clients and subscriptions**. Review the report, check each client's access and test the old links.

Clients get all compatible active local inbounds on the new installation. Review individual assignments in the panel. Reconfigure routing and the cascade separately.

[Prepare to reinstall](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall) · [Import clients step by step](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients)

</details>

[Move clients to VPM →](#vps-premium-manager)

<a id="cascade"></a>
<a id="-cascade-between-two-servers"></a>
<a id="what-you-need"></a>
<a id="1-create-a-key-on-the-exit-server"></a>
<a id="2-connect-the-entry-server"></a>
<a id="3-check-the-status"></a>
<a id="4-disconnect-cascade"></a>
<a id="what-to-know"></a>

## <img src="docs-site/assets/readme/horizon/chapter-routes.png" width="32" alt=""> Link two servers in a cascade

<p align="center">
<picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-paths-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-paths.png" width="100%" alt="Traffic to Russian sites goes directly from the entry VPS. Other eligible traffic goes through the exit VPS.">
</picture>
</p>

Your device connects to the entry VPS. By default, it sends requests to Russian sites directly and routes other eligible traffic through the exit VPS.

Disable WARP on the **entry VPS**. You can leave it enabled on the exit VPS.

<details>
<summary><strong>Connect the servers and check the route</strong></summary>


Check access to both 3X-UI panels and back up each server. On both VPS instances, [open the manager](#installation-vs-update) and select **5. Cascade**.

1. On the exit VPS, choose **1. Create key (exit server)**. Copy the `vless://` link. Keep it private because it grants access.
2. On the entry VPS, choose **2. Connect exit server (entry server)** and paste the link. Connections may briefly drop.
3. Open **3. Status** on both servers. Connect to the entry VPS and check your public IP on a site routed through the exit server.

**Before disconnecting**, [remove the cascade from your load balancer](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) if you use one. Choose **4. Disable** on the entry server. Disable it on the exit server only when no other servers use it.

The cascade excludes AmneziaWG traffic. Custom rules can change the route. Automatic failover requires a backup exit and a load balancer.

[Cascade setup](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) · [Routing](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) · [Use another exit server](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/)

</details>

<a id="services"></a>

## <img src="docs-site/assets/readme/horizon/chapter-network.png" width="32" alt=""> Connections and services

<a id="-connection-profiles"></a>
<a id="4--additional-connections"></a>
<a id="41-websocket-and-trojan-grpc"></a>
<a id="44--vless--xhttp-for-cdn"></a>
<a id="connection-profiles"></a>
<a id="4--vless-xtls-vision"></a>
<a id="42--vless-xtls-vision"></a>
<a id="42-vless-xtls-vision"></a>
<a id="5--amnezia-wg"></a>
<a id="43--amnezia-wg"></a>
<a id="43-amnezia-wg"></a>
<a id="xhttp-cdn"></a>
<a id="warp-ru"></a>
<a id="7--automatic-client-and-subscription"></a>
<a id="subscriptions"></a>

<details>
<summary><strong>Choose additional connection profiles</strong></summary>

**VLESS REALITY, VLESS XHTTP and Hysteria2** are included by default. Start with these three. After changing the available profiles in the panel, refresh the subscription in your app.

| Optional profile | Requirements |
| --- | --- |
| VLESS WebSocket and Trojan gRPC | Enable both together during installation |
| VLESS XTLS Vision | A third domain pointing to the VPS |
| AmneziaWG 3.1 | A separate client in the panel and an open UDP port 8443 |
| XHTTP for CDN | Configure your CDN provider, then enable the profile and assign it to the client. It starts disabled. |

**Disable unused default inbounds in the panel.** Keep them and their Host entries so the manager can change domains later.

[Profiles and WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/) · [What you can change in the panel](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes)

</details>

<a id="cover-sites"></a>
<a id="-cover-websites-and-http3"></a>
<a id="1--3x-ui-panel-domain"></a>
<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

<details>
<summary><strong>Cover sites on the panel and REALITY domains</strong></summary>

Each domain opens a separate multipage website with illustrations and navigation. The installer selects from 2,592 combinations of text and design.

The REALITY domain serves the same site over HTTPS and HTTP/3. For the panel, open the full URL shown in **6. My server details**.

Nginx rate limits apply only to public pages. Proxy traffic, panel access and subscriptions are exempt.

</details>

<a id="nodes"></a>
<a id="-manage-multiple-vps-servers-with-3x-ui-nodes"></a>

<details>
<summary><strong>Manage multiple servers from one panel</strong></summary>

[Add the other servers as 3X-UI nodes](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/) to manage clients centrally and combine connections from several servers in one subscription. No cascade is required.

Test the new profiles in your app before disabling the old ones.

</details>

<a id="personal-dns"></a>
<a id="6-️-adguard-home--dns-over-https-and-dns-over-tls"></a>
<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>
<a id="61-dns-over-tls-dot"></a>

<details>
<summary><strong>Personal DNS with AdGuard Home</strong></summary>

Enable AdGuard Home during installation to filter ads. Save the admin password and personal DNS-over-HTTPS (DoH) URL. Enter the URL in your device or app settings and keep it private.

For Android Private DNS, you can enable DNS-over-TLS (DoT). This opens TCP port 853. **Anyone who knows the server address can send queries.** Leave DoT off if you only need DoH.

[Set up AdGuard Home](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [DoH in Happ](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) · [Private DNS on Android](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

</details>

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>
<a id="️-telegram-web-proxy-manager"></a>

<details>
<summary><strong>Set up a Telegram proxy</strong></summary>

On Ubuntu 24.04 or 26.04, install AUTO NGINX first. Choose **4. Telegram Web Proxy Manager** from its main menu and confirm to install the latest stable version of [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager).

Back up Telegram proxy settings separately. The AUTO NGINX archive excludes them.

[Standard setup](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install) · [Russian VPS with an exit abroad](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

</details>

<a id="windows-flag-emojis"></a>
<a id="️-country-flags-on-windows-11"></a>

<details>
<summary><strong>Display country flags on Windows 11</strong></summary>

If Chrome, Edge or Brave shows `FI` or `DE` instead of flags, use [Flag Emojis Windows Installer](https://github.com/xPROMSx/flag-emojis-windows-installer) on Windows 11. You can restore the original font later.

</details>

<a id="-security"></a>
<a id="security"></a>
<a id="3--enhanced-vps-security"></a>

## <img src="docs-site/assets/readme/horizon/chapter-security.png" width="32" alt=""> Security and SSH access

AUTO NGINX sets up HTTPS and automatic certificate renewal. You decide how to sign in over SSH.

1. [Set up SSH key authentication](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/).
2. Keep your current session open. Test key access in a new terminal window.
3. After a successful test, [disable password login](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/) if you no longer need it.

<a id="technical-details"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<details>
<summary><strong>System requirements, ports and protection</strong></summary>

- **OS.** Ubuntu 24.04, Ubuntu 26.04 or Debian 13 on amd64 (x86_64).
- **Ports.** Allow TCP 80 and 443 and UDP 443. If your provider filters traffic, also open UDP 8443 for AmneziaWG or TCP 853 for DoT when using those features.
- **Firewall.** The installer checks SSH access before enabling UFW. If it can't verify continued access, it warns you and leaves UFW off.
- **Extra protection.** Optional features include Fail2ban, encrypted DNS for the VPS and automatic security updates. A required reboot can interrupt active connections.

[Learn about VPS security](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

</details>

<details>
<summary><strong>AUTO NGINX guides</strong></summary>

- [First installation and domain setup](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)
- [Server maintenance](#installation-vs-update)
- [Connect a phone or computer](#device-setup)
- [Backups and client transfers](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/)
- [Set up a Telegram proxy](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/)
- [Move clients to VPM](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)
- [All AUTO NGINX and 3X-UI guides](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

</details>

<a id="-vps-premium-manager"></a>
<a id="vps-premium-manager"></a>

## <img src="docs-site/assets/readme/horizon/chapter-premium.png" width="32" alt=""> Switch from AUTO NGINX to VPM

**VPS PREMIUM MANAGER** brings proxy and DNS management into one menu. Update 3X-UI and Xray separately, issue individual Telegram proxy links and back up all apps in one archive. VPM requires a paid subscription.

[Compare with AUTO](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#compare) · [Try the browser demo](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo)

<a id="transfer-to-vpm"></a>

### Keep existing subscription links

Import clients from an AUTO NGINX backup while installing 3X-UI in VPM. Access expiration dates and quotas carry over. If you point the same panel domain to the VPM server, users only need to refresh their subscriptions.

[**Transfer clients to VPM →**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#auto)

<details>
<summary><strong>Before you move</strong></summary>

Use a Backup v3 archive from AUTO NGINX 3.1.0 or later. In the current AUTO NGINX menu, choose **7. VPS PREMIUM MANAGER → 1. Prepare to transfer clients from AUTO NGINX**. Save the archive on your computer.

Prepare a fresh Ubuntu 24.04 or 26.04 VPS on amd64 with a public IPv4 address, access to your domain's DNS settings and SSH access as `root`.

**Record individual access restrictions first.** Initially all clients get the same connections. Review assignments, restore restrictions and reconfigure the cascade and custom routes.

You can only import clients during panel installation. With a second VPS, [test the archive before changing DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#check). Reinstalling Ubuntu on your current VPS erases its data. Save the backup and other files to your computer first.

</details>

<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/support/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-sail-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-sail.png" width="100%" alt="Support the project. Ways to donate">
</picture></a>
</p>

Donations help pay for test servers so we can check each release before it goes live.

- **In Russia**, use [CloudTips](https://pay.cloudtips.ru/p/9f240c8b) with SBP, a Mir card or your banking app.
- **Elsewhere**, pay by card via [Tribute](https://web.tribute.tg/d/S0p).
- **Cryptocurrency** [USDT, USDC, GRAM or Bitcoin](docs/SUPPORT.en.md#cryptocurrency).

You can also [star the project on GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx), share it or [report a bug](https://github.com/xPROMSx/3x-ui-auto-nginx/issues).

<a id="-credits--origins"></a>
<a id="credits--origins"></a>

<details>
<summary><strong>Credits and licenses</strong></summary>

AUTO NGINX is an independent project based on [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro), which traces back to [mozaroc/x-ui-pro](https://github.com/mozaroc/x-ui-pro) and the original [GFW4Fun/x-ui-pro](https://github.com/GFW4Fun/x-ui-pro).

The panel is provided by [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui). The rights of third-party component authors and their existing licenses are preserved.

Original xPROMSx developments and changes are licensed under [GNU GPL-3.0-only](LICENSE). Copyright (C) 2026 xPROMSx contributors. The license covers only our rights in these materials; it does not relicense inherited code or establish GPL status for the entire repository. The scope of our license and third-party components are described in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

**If you want to use our code.** To install and use the project, you do not need to do anything extra: it is free as before. If you publish your own version or incorporate our code into another project, keep the credit `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` in the README and on the installer startup screen or main menu, and clearly state that the version has been modified. Do not present our work as your own. Exact terms: [docs/NOTICE.md](docs/NOTICE.md).

If you want to distribute, translate or adapt our articles, see the [terms of use for project materials](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

</details>

---

<div align="center">

[Install](#installation) · [Maintenance](#installation-vs-update) · [Documentation](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [Releases](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [Issues](https://github.com/xPROMSx/3x-ui-auto-nginx/issues) · [Back to top](#3x-ui-auto-nginx)

</div>
