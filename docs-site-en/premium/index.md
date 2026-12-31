---
title: "VPS Premium Manager (VPM)"
description: "Manage proxies and DNS on one VPS. Choose connections for each XRAY client, share personal Telegram links, and update your apps from one menu."
hide:
  - tags
  - navigation
  - toc
tags:
  - VPM
---

<div class="vpm2">
<div class="hero">
<canvas aria-hidden="true">
</canvas>
<div class="wrap split">
<div>
<h1 class="label">
<span class="crown" aria-hidden="true"></span>VPS Premium Manager</h1>
<div class="slogan">Your VPS<br><em>in one menu</em></div>
<p class="lead">Set up proxies for websites and Telegram, then add private DNS. VPM configures Nginx and HTTPS. Manage access, update apps individually, and move them together to another VPS.</p>
<p class="vpm-requires">Your subscription includes updates and help in the private group. See Tribute for pricing. A fresh Ubuntu 24.04 or 26.04 amd64 VPS and a domain cost extra.</p>
<div class="actions">
<a class="btn" href="https://web.tribute.tg/s/1fBI">Subscribe ↗</a>
<button type="button" class="link try" data-demo="0">Try the demo ↗</button>
</div>
<div class="jump">
<a href="#compare">Compare with AUTO</a>
<a href="guide/setup.md">Install VPM</a>
<a href="#apps">Apps</a>
<a href="guide/index.md">User guide</a>
</div>
</div>
<div class="fit">
<div id="demo">
<div class="demo-task">
<label for="task">Demo</label>
<select id="task">
<option value="">Choose a task</option>
<option value="start">Set up an XRAY proxy</option>
<option value="domains">Change a 3X-UI domain</option>
<option value="family">Set Telegram limits</option>
<option value="sites">Update websites</option>
<option value="move">Move to another VPS</option>
<option value="exit">Switch exit country</option>
</select>
</div>
<div class="profiles" id="servers"></div>
<div class="demo-hint" id="demoHint">This demo shows selected features. Each tab has its own VPS. Choose an item or press its number.</div>
<div class="term">
<div class="bar">Demo · No VPS connection</div>
<div class="screen" id="screen" tabindex="0" aria-live="polite">VPS PREMIUM MANAGER<br>3X-UI · XRAY · Telegram Proxy · AdGuard Home</div>
</div>
<div class="demo-tools"><a class="link" id="demoGuide" target="_self" href="guide/index.md">Guide ↗</a><button id="resetDemo">Reset</button><button id="expandDemo">Expand ⤢</button></div>
</div>
<dialog id="demoModal" aria-label="VPM"></dialog>
</div>
</div>
</div>
<div class="wrap highlights">
<a data-xray href="#xray"><span>Set up each device separately<small>Use REALITY and XHTTP on your phone and just REALITY on your router.</small></span></a>
<a href="#telegram"><span>Connect your family to Telegram<small>Share a personal link with each person and set a traffic limit.</small></span></a>
<a href="guide/transfer.md#auto"><span>Bring your clients from AUTO NGINX<small>Keep the panel domain so you can reuse subscription links.</small></span></a>
<a href="#cascade"><span>Switch the exit country<small>Replace the second VPS for all devices at once.</small></span></a>
<a href="#updates"><span>Choose what to update<small>Update one app or replace websites without reinstalling.</small></span></a>
</div>
<section id="compare">
<div class="wrap">
<div class="label">3X-UI AUTO NGINX · VPS Premium Manager</div>
<h2>What does VPM add to AUTO?</h2>
<p class="lead">Free AUTO NGINX covers a proxy with a 3X-UI dashboard. Choose VPM to manage access, update individual apps, and move them together from one menu.</p>
<div class="compare">
<div><strong>3X-UI AUTO NGINX</strong><strong>VPS Premium Manager</strong></div>
<div><span>3X-UI dashboard with built-in Xray</span><span>Choose 3X-UI or standalone XRAY. Telegram Proxy and AdGuard Home work with either one or independently.</span></div>
<div><span>Telegram Web Proxy Manager opens separately</span><span>Share personal Telegram links, check usage, and set traffic and IP limits in the same menu.</span></div>
<div><span>A cascade with 3X-UI on both servers</span><span>Run standalone XRAY on either VPS, too. Switch the exit server for everyone without changing device settings.</span></div>
<div><span>From 3.4.0, update the panel and Xray through 3X-UI</span><span>Compare app versions in the Update center. Update one app or just its websites. VPM itself updates without restarting apps.</span></div>
<div><span>One backup of AUTO NGINX and its components</span><span>Move all VPM apps, clients, keys, websites, and certificates in a single backup to the same Ubuntu version.</span></div>
<div><span>Transfer clients to a fresh AUTO NGINX installation</span><span>Check an AUTO backup before switching DNS. Transfer clients during 3X-UI installation in VPM even when switching between Ubuntu 24.04 and 26.04.</span></div>
</div>
<p class="lead">Already using AUTO NGINX 3.1.0 or later? Make a backup, install VPM on a clean Ubuntu system, and select the archive during 3X-UI setup.</p>
<div class="move-actions">
<a class="link" href="guide/transfer.md">Switch and keep your links ↗</a>
<button type="button" class="link try" data-demo="6" data-check>Try a backup check in the demo ↗</button>
</div>
<p>Your subscription includes help in the private Telegram group, guides from the developer, and a say in future features.</p>
<a class="btn" href="https://web.tribute.tg/s/1fBI">Subscribe ↗</a>
</div>
</section>
<section id="apps">
<span id="foundations"></span>
<span id="profiles"></span>
<div class="wrap">
<div class="label">Premium apps</div>
<h2>What will you run on your VPS?</h2>
<p>For your proxy, choose the 3X-UI web panel or manage XRAY in the terminal. Add Telegram Proxy and AdGuard Home to either setup or run them on their own.</p>
<div id="xray"></div>
<div class="tabs" id="tabs">
</div>
<div class="box split app-panel">
<div>
<div class="label">3X-UI</div>
<h3>Your own proxy for family and friends</h3>
<p>Create two subdomains under one domain and choose your connections. VPM sets up the panel, Xray, websites, NGINX and HTTPS. VLESS REALITY Vision and VLESS XHTTP are included.</p>
<p>During setup, VPM can create your first client and display a subscription link or QR code. Already have users? <a class="link" href="guide/transfer.md">Transfer them from a backup ↗</a></p>
<p>Use the 3X-UI web panel to <a class="link" href="guide/3x-ui.md#clients">manage clients ↗</a>, share links, and disable access. After signing in, you can check your connection speed and network path.</p>
<p>Use VPM to change domains and update the panel and Xray. During setup, you can route traffic to Russian sites through Cloudflare WARP.</p>
<details>
<summary>Additional connections</summary>
<p>During setup, choose Hysteria2, AmneziaWG 3.1, VLESS WebSocket paired with Trojan gRPC, or XHTTP for CDN. Create a separate AmneziaWG client. Configure and enable CDN in the panel. <a class="link" href="guide/transfer.md#reinstall">Change the selection by reinstalling the panel ↗</a></p>
</details>
<div class="move-actions">
<button type="button" class="link try" data-demo="1">Explore in demo ↗</button>
<a class="link" href="guide/3x-ui.md#install">Guide ↗</a>
</div>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">XRAY · VPM 2.9</div>
<h3>Personal access without a web panel</h3>
<p>Give each device its own subscription or QR code. Each client card shows current activity and how much data the client has received and sent since Xray started.</p>
<p>If a link leaks, reissue just that client's keys. Everyone else keeps their existing links.</p>
<p>REALITY Vision or XHTTP needs just one address. For both, create two subdomains under the same domain. VPM creates the sites, sets up NGINX and obtains certificates.</p>
<details>
<summary>Terminal controls</summary>
<p>Find a client by part of their name. Open the client card to rename them, allow REALITY, XHTTP or both, or pause access. <a href="guide/xray.md#clients" class="link">Manage clients ↗</a></p>
</details>
<details>
<summary>Statistics, connection checks, and routing</summary>
<p><a href="guide/xray.md#stats" class="link">View traffic</a> for one client or all clients. If a connection fails, <a href="guide/xray.md#check" class="link">check certificates, subscriptions, and data transfer</a> from the VPS. Set separate <a href="guide/xray.md#routing" class="link">routing rules</a> for Russian destinations and BitTorrent.</p>
</details>
<div class="move-actions">
<button type="button" class="link try" id="tryXray" data-demo="2" data-clients>Try XRAY client management ↗</button>
<a class="link" href="guide/xray.md#install">Guide ↗</a>
</div>
</div>
<div class="show" hidden>
</div>
</div>
<div class="box split app-panel">
<div>
<div class="label">Telegram Proxy</div>
<h3>One domain for your site and Telegram</h3>
<p>Visitors see a website in their browser. Your personal link connects Telegram to the WEB proxy over HTTPS. All you need on your phone is Telegram.</p>
<p>Start with Telegram Proxy alone. VPM installs Telemt, sets up Nginx and TLS, checks the connection, and shows your first link. Add more clients from the same menu.</p>
<details>
<summary>How WEB works</summary>
<p>The web transport preserves MTProto encryption. The connection resembles a visit to an HTTPS site. Choose a direct connection or SOCKS5.</p>
</details>
<div class="move-actions">
<button type="button" class="link try" data-demo="3" data-telegram>Try Telegram Proxy ↗</button>
<a class="link" href="guide/telegram.md#clients">Guide ↗</a>
</div>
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
<div class="move-actions">
<button type="button" class="link try" data-demo="4">Explore in demo ↗</button>
<a class="link" href="guide/adguard.md#install">Guide ↗</a>
</div>
</div>
<div class="show" hidden>
</div>
</div>
<div class="gallery" id="sites">
<div class="split">
<div>
<div class="label">VPM website generator</div>
<h2>A website for every proxy domain</h2>
<p class="lead">As soon as you install your proxy, anyone who visits its domain in a browser sees a full website with articles and illustrations. If an app uses two domains, VPM gives each site a different design.</p>
<div class="jump"><a class="link" href="#updates">How to refresh sites without reinstalling ↓</a></div>
</div>
<div class="site-count">
<p><strong>19,584</strong> combinations of names, colors, illustrations, and text</p>
<div class="line">3X-UI and XRAY<b>5,184</b></div>
<div class="line">Telegram Proxy<b>14,400</b></div>
</div>
</div>
<div class="vpm-grid block">
<button type="button" aria-label="Enlarge preview of Signalbay Operations">
<img loading="lazy" alt="Signalbay Operations home page" src="../assets/vpm-signal.png">
<span>Signalbay Operations　⤢</span></button>
<button type="button" aria-label="Enlarge preview of Sundayline Studio">
<img loading="lazy" alt="Sundayline Studio home page" src="../assets/vpm-studio.png">
<span>Sundayline Studio　⤢</span></button>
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
<p>Create subdomains in your DNS settings. You don't need to buy a domain for each app.</p>
<br>
<div id="choices">
</div>
<div id="combo" aria-live="polite">
</div>
</div>
</div>
<div class="box wide split" id="telegram">
<div>
<div class="label">Telegram Proxy</div>
<h3>A personal link for everyone</h3>
<p>Give friends and family access to Telegram through your VPS. Create up to 32 profiles, each with a link and a QR code. Check usage and set traffic and concurrent IP limits per client.</p>
<p>Someone posted a link in a group chat? Rotate that client's key. Everyone else keeps their existing connection.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="3" data-telegram>Try the client manager ↗</button>
<a class="link" href="guide/telegram.md">Setup guide ↗</a>
</div>
</div>
<div>
<div class="label">Pick a demo client</div>
<div id="clientPreview"></div>
<div class="caption">Try changing a limit. You'll see the result here.</div>
</div>
</div>
<div class="box wide split" id="cascade">
<div>
<div class="label">Cascades</div>
<h3>Two servers, one panel</h3>
<p>Keep 3X-UI on the entry VPS and run XRAY with REALITY on the exit VPS. For example, send traffic to Russian sites directly through the entry VPS in Russia and other traffic through Germany.</p>
<p>Moving the exit to another country? Create a key on the new exit VPS and replace the exit under Cascades on the entry VPS. Users keep their profiles.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="7">Try a cascade ↗</button>
<a class="link" href="guide/cascade.md#connect">Guide ↗</a>
</div>
</div>
<div class="route-map">
<div class="route-node">01　Entry VPS · Russia</div>
<div class="route-branch">↳　Russian sites</div>
<div class="route-node">02　Exit VPS · Germany</div>
<div class="route-branch">↳　Other sites</div>
</div>
</div>
<div class="box" id="updates">
<div class="label">Update center</div>
<h3>Fresh sites without a reinstall</h3>
<p>When new sites are available, open the Update center and select an app. Review the domains and settings that will change, then choose when to apply the update.</p>
<p>When only websites change, apps keep running and links stay valid. For 3X-UI, VPM checks the panel and Xray core versions separately and offers to update outdated components.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="5">Update demo sites ↗</button>
<a class="link" href="guide/updates.md#sites">How it works ↗</a>
</div>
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
<h3>Your whole setup in one archive</h3>
<p>Save every installed app, its version, users, subscriptions, settings, websites, keys, and certificates in one archive. VPM detects which apps to include.</p>
<p>Keep your domains and connections when switching providers, even if your new VPS has a different IP address.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="6">Try a backup ↗</button>
<a class="link" href="guide/backup.md#create">Guide ↗</a>
</div>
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
<p>Download the backup. Activate VPM on a new VPS with the same Ubuntu amd64 version. Upload the archive and find it in the list before switching DNS. Restore your apps and test your existing connections.</p>
<p>Restoring replaces the entire set of apps on the destination server. The archive contains private keys and is not encrypted. Store it securely off the VPS.</p>
<a class="link" href="guide/backup.md#migrate">Full migration guide ↗</a>
</details>
</div>
</div>
<div class="box wide split" id="settings">
<div>
<div class="label">VPS settings</div>
<h3>Ubuntu and Nginx updates</h3>
<p>Choose when the server can restart if needed. VPM sets up security patches, stable Ubuntu updates, and Nginx Stable updates. Ubuntu Pro also provides eligible ESM fixes.</p>
<p>You decide when to update your apps.</p>
<div class="move-actions">
<button type="button" class="link try" data-demo="8">Explore settings ↗</button>
<a class="link" href="guide/settings.md#automatic">Guide ↗</a>
</div>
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
<p>One domain with subdomains is enough. Point your A records to the server's public IPv4 address. If you use IPv6, point AAAA records to the VPS's working IPv6 address.</p>
<br>
<div class="move-actions">
<a class="link" href="guide/first.md">Set up an XRAY proxy from scratch ↗</a>
<a class="link" href="../guides/vps-domain.md">Prepare your VPS and domain ↗</a>
</div>
<p class="test-note"><strong>Not sure about a new VPS?</strong> Test the proxy connection for free with VPM TEST. <a class="link" href="guide/setup.md#test">How to test ↗</a></p>
</div>
<div class="steps">
<div class="step">
<h3>Subscribe</h3>
<p>After paying through <a class="link" href="https://web.tribute.tg/s/1fBI">Tribute</a> join the private Telegram group. Stay in the group to keep access to VPM.</p>
<a class="link" href="guide/troubleshooting.md#payment">Paid but missing access? ↗</a>
</div>
<div class="step">
<h3>Open VPM Assistant</h3>
<p>Start <a class="link" href="https://t.me/VPManagerApp">@VPManagerApp</a>, select a language and choose "🚀 Install or update" → "📋 Copy command".</p>
</div>
<div class="step">
<h3>Install VPM</h3>
<p>Connect over SSH and run the command in Bash as root. Select the interface language.</p>
</div>
<div class="step">
<h3>Activate Premium</h3>
<p>When prompted in the terminal, choose "🔑 Get activation code" → "📋 Copy code" in the bot. Paste the code and press Enter. Your input is hidden. Each code works once and expires after 5 minutes.</p>
</div>
<div class="step">
<h3>Open the main menu</h3>
<p>Run this command and select your first app. Use the same command whenever you want to open VPM.</p>
<div class="code line">
<code>vpm</code>
<button class="link" id="copy">Copy</button>
</div>
<a class="link" href="guide/setup.md#choose-apps">Choose an app ↗</a>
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
<p>Ask the developer a question, discuss your setup, or suggest a feature in the private group.</p>
<p><a class="link" href="guide/faq.md">Browse the full FAQ ↗</a></p>
</div>
<div>
<details>
<summary>Will my users need new links after switching from AUTO NGINX?</summary>
<p>If the same panel domain points to the new VPS, users just refresh their subscriptions. A new panel domain requires new links. <a class="link" href="guide/transfer.md#verify">Verify the transfer ↗</a></p>
</details>
<details>
<summary>How does Premium differ from the free projects?</summary>
<p>One menu covers four apps, cascades, individual component updates, and a shared backup. <a class="link" href="#compare">Compare features ↑</a></p>
</details>
<details>
<summary>Can I run Telegram Proxy without a panel?</summary>
<p>Yes. Install Telegram Proxy on one domain. Add clients, rotate keys, and set limits directly in VPM. <a class="link" href="guide/telegram.md#install">Get started ↗</a></p>
</details>
<details>
<summary>Should I choose 3X-UI or XRAY?</summary>
<p>Choose 3X-UI for browser controls and more connection types. For REALITY and XHTTP without a web panel, choose XRAY. <a class="link" href="guide/xray.md#clients">Give someone access ↗</a></p>
</details>
<details>
<summary>Can I switch from 3X-UI to XRAY?</summary>
<p>Yes. Back up first, remove 3X-UI and install XRAY. Other apps stay in place. Users are not transferred automatically between the two apps.</p>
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
<h2>One subscription for all four apps</h2>
<p>Choose 3X-UI or XRAY for each VPS. Add Telegram Proxy and AdGuard Home to either, or run them on their own. Your subscription includes updates, guides, and help in the private Telegram group.</p>
<a class="btn" href="https://web.tribute.tg/s/1fBI">Subscribe ↗</a>
<br>
<br>
<a class="link" href="https://t.me/tribute/app?startapp=s1fBI">Open Tribute in Telegram ↗</a>
<div class="caption">See Tribute for current pricing and terms. VPS hosting and domain registration are separate.</div>
<div class="jump paid-links">
<a href="guide/setup.md#activate">Already subscribed? Activate VPM ↗</a>
<a href="guide/troubleshooting.md#payment">Missing access after payment ↗</a>
</div>
</div>
</section>
<dialog>
<button>Close ×</button>
<img alt="Sample site">
</dialog>
<vpm-init></vpm-init>
</div>

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/premium/](https://xpromsx.github.io/3x-ui-auto-nginx/premium/)

    [Terms of use for project materials](../terms.md)
