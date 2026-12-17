---
title: "VPS Premium Manager (VPM)"
description: "VPS Premium Manager (VPM) automates setup, updates and backups for 3X-UI, Xray, Telegram Proxy and AdGuard Home on Ubuntu."
hide:
  - navigation
  - toc
---

<div class="vpm2">
<vpm-init></vpm-init>
<div class="hero">
<canvas aria-hidden="true">
</canvas>
<div class="wrap split">
<div>
<h1 class="label">
<span class="crown" aria-hidden="true"></span>VPS Premium Manager</h1>
<div class="slogan">Your server.<br>Your rules.<br>
<em>One menu.</em>
</div>
<p class="lead">VPS Premium Manager (VPM) sets up your own proxy, Telegram WEB proxy and personal DNS. Choose your apps and VPM will configure NGINX and HTTPS for you.</p>
<div class="actions">
<a class="btn" href="https://web.tribute.tg/s/1fBI">Subscribe ↗</a>
<a href="#apps">Explore the apps ↓</a>
<a href="#join">Get started</a>
</div>
</div>
<div class="fit">
<div class="term" id="demo">
<div class="bar">vpm · Ubuntu 24.04</div>
<div class="screen" id="screen">VPS PREMIUM MANAGER<br>3X-UI · XRAY · Telegram Proxy · AdGuard Home</div>
</div>
<div class="caption">Interactive demo · Choose a menu item</div>
</div>
</div>
</div>
<section id="apps">
<span id="foundations"></span>
<span id="profiles"></span>
<div class="wrap">
<div class="label">Premium apps</div>
<h2>Build the server you want</h2>
<p>Start with one app. Add the others in any order without reinstalling Ubuntu.</p>
<div class="tabs" id="tabs">
</div>
<div class="box split app-panel">
<div>
<div class="label">3X-UI</div>
<h3>From a clean VPS to your first connection</h3>
<p>Create two subdomains under one domain and choose your connections. VPM sets up the panel, Xray, websites, NGINX and HTTPS. VLESS REALITY Vision and VLESS XHTTP are included.</p>
<p>Let VPM create the first client. You’ll get a subscription link and, if the terminal is large enough, a QR code. Scan it in a compatible app to connect without opening the panel.</p>
<p>Manage users, change domains, route traffic via Cloudflare WARP and check speed and network paths.</p>
<details>
<summary>Additional connections</summary>
<p>During setup, choose Hysteria2, AmneziaWG 3.1, VLESS WebSocket paired with Trojan gRPC, or XHTTP for CDN. Create a separate AmneziaWG client. Configure and enable CDN in the panel. VPM cannot add skipped types later.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">XRAY</div>
<h3>One domain and a budget VPS</h3>
<p>Standalone Xray runs without a web panel or its database. It’s a good fit for a personal server with limited memory.</p>
<p>REALITY Vision or XHTTP needs just one address. For both, create two subdomains under the same domain. VPM creates the sites, sets up NGINX and obtains certificates.</p>
<details>
<summary>Terminal controls</summary>
<p>Add or disable users, get individual links and QR codes, and share Xray and Clash subscriptions. Update the core and geodata while keeping clients and subscriptions.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">Telegram Proxy</div>
<h3>Your own Telegram WEB proxy</h3>
<p>Visitors see a working website in their browser. Telegram uses a personal link to send traffic over a real HTTPS connection to the same domain.</p>
<p>VPM installs Telemt, deploys the website, configures NGINX and TLS, checks WEB and generates a link. Open it in Telegram and add the proxy. No separate VPN app is required.</p>
<details>
<summary>How WEB works</summary>
<p>The web transport preserves MTProto encryption. The connection resembles a visit to an HTTPS site. Choose a direct connection or SOCKS5.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">AdGuard Home</div>
<h3>Personal DNS at home and on the go</h3>
<p>Filter ad and tracking domains on your phone, computer and router. Set individual rules and exceptions for each device.</p>
<p>VPM sets up AdGuard Home and its web panel, then provides a DNS-over-HTTPS address. You can also enable DNS-over-TLS for Android Private DNS.</p>
<details>
<summary>Filters and statistics</summary>
<p>Choose upstream DNS servers, add filter lists and review queries in the panel. DNS blocks entire domains, so some ads embedded in content may remain.</p>
</details>
</div>
<div class="show" hidden>
</div>
</div>
<div class="gallery">
<h2>A website in your browser. XRAY on your server.</h2>
<p class="lead">Visit your domain in a browser to see a working website. Use the same address for your connections.</p>
<p>VPM creates individual sites when you install 3X-UI or XRAY. Here are two examples from the project’s site generator.</p>
<div class="vpm-grid block">
<button>
<img alt="Signalbay Operations" src="../assets/vpm-signal.png">
<span>Signalbay Operations　↗</span></button>
<button>
<img alt="Sundayline Studio" src="../assets/vpm-studio.png">
<span>Sundayline Studio　↗</span></button>
</div>
</div>
</div>
</section>
<section id="benefits">
<span id="included"></span>
<div class="wrap">
<div class="label">Premium features</div>
<h2>One VPS, multiple uses</h2>
<div class="vpm-grid block">
<div class="box wide split">
<div>
<h3>Choose your apps</h3>
<p>VPM assigns ports and configures a shared NGINX server. Telegram Proxy and AdGuard Home work on their own or alongside other apps.</p>
<p>3X-UI already includes Xray. Choose either 3X-UI or standalone XRAY on each VPS.</p>
</div>
<div>
<h3>One domain is enough</h3>
<p>Create subdomains in your DNS settings. You don’t need to buy a domain for each app.</p>
<br>
<div id="choices">
</div>
<div id="combo" aria-live="polite">
</div>
</div>
</div>
<div class="box">
<div class="label">Update center</div>
<h3>Update on your schedule</h3>
<p>Compare installed and available versions in one place. Choose an app, review the changes, and confirm the update.</p>
<p>Updating VPM leaves your apps running. Standalone XRAY updates include geodata. For AdGuard Home, VPM checks the latest stable release and verifies the application signature.</p>
</div>
<div class="box">
<div class="label">Reliability</div>
<h3>If your connection drops</h3>
<p>VPM checks configuration and service health during app updates. If a new version fails to start, VPM can roll back the changes.</p>
<p>Reopen VPM after an interruption. For supported operations, VPM offers local recovery before checking your subscription.</p>
</div>
<div class="box wide split" id="backup">
<div>
<div class="label">Backups</div>
<h3>All your apps in one archive</h3>
<p>Save every installed app, its version, users, subscriptions, settings, websites, keys, and certificates in one archive. VPM detects which apps to include.</p>
<p>Keep your domains and connections when switching providers, even if your new VPS has a different IP address.</p>
</div>
<div>
<div class="flow" id="transfer">
<div>
<i>▤</i>Your VPS</div>
<b>→</b>
<div>
<i>▣</i>VPM archive</div>
<b>→</b>
<div>
<i>▤</i>New VPS</div>
</div>
<details>
<summary>Move to another server</summary>
<p>Create and download a backup. Activate VPM on the new amd64 VPS running the same Ubuntu version. Point your existing domains to the new IP, upload the archive, and start the restore.</p>
<p>Restoring replaces the entire set of apps on the destination server. The archive contains private keys and is not encrypted. Store it securely off the VPS.</p>
</details>
</div>
</div>
<div class="box wide split" id="settings">
<div>
<div class="label">VPS settings</div>
<h3>Simpler server maintenance</h3>
<p>Enable automatic Ubuntu security updates and NGINX stable updates. Choose when to reboot if Ubuntu requires it.</p>
<p>You decide when to update your apps.</p>
</div>
<div>
<details open>
<summary>Network optimization</summary>
<p>VPM configures XHTTP transfers and NGINX settings. When installing a proxy, VPM can enable TCP BBR if the kernel supports it and the server uses the default CUBIC configuration.</p>
</details>
<details>
<summary>UFW firewall</summary>
<p>During app installation VPM checks SSH access and configures the required ports. Review the current rules in the menu.</p>
</details>
<details>
<summary>Swap file</summary>
<p>On a low-memory VPS, use the menu to create a 1 or 2 GB swap file, resize it, or remove it.</p>
</details>
</div>
</div>
</div>
</div>
</section>
<section id="join">
<span id="start"></span>
<span id="requirements"></span>
<div class="wrap split top">
<div>
<div class="label">Getting started</div>
<h2>How to start using Premium</h2>
<p class="lead">Use a clean Ubuntu 24.04 or 26.04 LTS VPS with amd64 architecture, a public IPv4 address, and root access over SSH.</p>
<p>One domain with subdomains is enough. Point your A records to the server’s public IPv4 address. For Telegram Proxy and AdGuard Home, use one A record and no AAAA record for each name.</p>
<br>
<a class="link" href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/vps-domain/">Prepare your VPS and domain ↗</a>
</div>
<div class="steps">
<div class="step">
<h3>Subscribe</h3>
<p>After paying through <a class="link" href="https://web.tribute.tg/s/1fBI">Tribute</a> join the private Telegram group. Stay in the group to keep access to VPM.</p>
</div>
<div class="step">
<h3>Open VPM Assistant</h3>
<p>Start <a class="link" href="https://t.me/VPManagerApp">@VPManagerApp</a>, select a language and choose "Install on VPS" → "Copy command".</p>
</div>
<div class="step">
<h3>Install VPM</h3>
<p>Connect over SSH and run the command in Bash as root. Select the interface language.</p>
</div>
<div class="step">
<h3>Activate Premium</h3>
<p>When prompted in the terminal, choose "Get activation code" → "Copy code" in the bot. Paste the code and press Enter. Your input is hidden. Each code works once and expires after 10 minutes.</p>
</div>
<div class="step">
<h3>Open the main menu</h3>
<p>Run this command and select your first app. Use the same command whenever you want to open VPM.</p>
<div class="code line">
<code>vpm</code>
<button class="link" id="copy">Copy</button>
</div>
</div>
</div>
</div>
</section>
<section id="faq">
<span id="community"></span>
<span id="roadmap"></span>
<div class="wrap split top">
<div>
<div class="label">FAQ</div>
<h2>Frequently asked questions</h2>
<p>Join the private Telegram group for guides, CDN tutorials, setup help, and early discussions about new features. Share your ideas and vote on development priorities.</p>
</div>
<div>
<details>
<summary>How does Premium differ from the free projects?</summary>
<p>The free projects remain available. Premium brings app management, VPS settings, updates and backups together.</p>
</details>
<details>
<summary>Should I choose 3X-UI or XRAY?</summary>
<p>Choose 3X-UI for browser controls and more protocols, or XRAY for a lightweight installation managed from the terminal.</p>
</details>
<details>
<summary>Can I switch from 3X-UI to XRAY?</summary>
<p>Yes. Back up first, remove 3X-UI and install XRAY. Other apps stay in place. Users are not transferred automatically between the two apps.</p>
</details>
<details>
<summary>How do I move from VPM 1.x?</summary>
<p>Version 2.0 requires a clean Ubuntu installation. In-place upgrades and imports of 1.x archives are unsupported. Save your data off the VPS before reinstalling.</p>
</details>
<details>
<summary>What happens when my subscription expires?</summary>
<p>Apps keep running and your settings and data stay on the VPS. To restore access to the Premium menu and updates, renew, rejoin the group and run vpm.</p>
</details>
<details>
<summary>Where can I get help?</summary>
<p>Visit the technical support topic in the private Telegram group or explore the guides there.</p>
</details>
</div>
</div>
</section>
<section class="end" id="subscription">
<div class="wrap">
<div class="logo" style="justify-content:center">
<span class="v"></span>VPM</div>
<h2>One subscription for all of Premium</h2>
<p>Get all four apps, future additions, early access to major updates, and community support. During beta you can use one subscription on all your own VPS instances.</p>
<a class="btn" href="https://web.tribute.tg/s/1fBI">Subscribe ↗</a>
<br>
<br>
<a class="link" href="https://t.me/tribute/app?startapp=s1fBI">Open Tribute in Telegram ↗</a>
<div class="caption">See Tribute for current pricing and terms. VPS hosting and domain registration are separate.</div>
</div>
</section>
<dialog>
<button>Close ×</button>
<img alt="Sample site">
</dialog>
</div>

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/premium/](https://xpromsx.github.io/3x-ui-auto-nginx/premium/)

    [Terms of use for project materials](../terms.md)
