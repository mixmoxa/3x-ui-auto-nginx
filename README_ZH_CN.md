<div align="center">

[🇷🇺 Русский](README.md) · [🇬🇧 English](README_EN.md) · [🇪🇬 العربية](README_AR.md) · [🇮🇷 فارسی](README_FA.md) · 🇨🇳 **简体中文** · [🇪🇸 Español](README_ES.md) · [🇹🇷 Türkçe](README_TR.md)

<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="在自己的-vps-上自动部署-3x-ui--xray-core"></a>

<img src="docs-site/assets/readme/architecture-en.png" width="900" alt="使用 nginx 在自己的 VPS 上自动安装 3x-ui 和 Xray">

<h1 align="center">3X-UI AUTO NGINX</h1>

<a id="使用-nginx-在自己的-vps-上自动安装-3x-ui-和-xray"></a>

<h2>在自己的 VPS 上自动安装 3x-ui 和 Xray-core</h2>

<p>VLESS REALITY · XHTTP · Hysteria2 · Nginx</p>

[![安装](https://img.shields.io/badge/%E5%AE%89%E8%A3%85-F57833?style=for-the-badge)](#installation)
[![更新](https://img.shields.io/badge/%E6%9B%B4%E6%96%B0-356FA8?style=for-the-badge)](#installation-vs-update)
[![文档](https://img.shields.io/badge/%E6%96%87%E6%A1%A3-7046A8?style=for-the-badge)](https://xpromsx.github.io/3x-ui-auto-nginx/en/)
[![支持项目](https://img.shields.io/badge/%E6%94%AF%E6%8C%81%E9%A1%B9%E7%9B%AE-EA4AAA?style=for-the-badge)](#support-development)

[![Releases](https://img.shields.io/github/v/release/xPROMSx/3x-ui-auto-nginx)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Downloads](https://img.shields.io/github/downloads/xPROMSx/3x-ui-auto-nginx/total?label=Downloads)](https://github.com/xPROMSx/3x-ui-auto-nginx/releases)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?logo=ubuntu&logoColor=white)](#technical-details)
[![Debian](https://img.shields.io/badge/Debian-13-A81D33?logo=debian&logoColor=white)](#technical-details)

[📣 Telegram 频道](https://t.me/promsdev) · [📚 项目与 3x-ui 的全部指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/">
  <picture>
    <source media="(max-width: 680px)" srcset="docs-site/assets/readme/premium-en-mobile.svg">
    <img src="docs-site/assets/readme/premium-en.svg" width="900" alt="了解 VPS PREMIUM MANAGER">
  </picture>
</a>

</div>

**3X-UI AUTO NGINX** 是一款免费的安装工具，可在自己的 VPS 上部署 [3x-ui](https://github.com/MHSanaei/3x-ui) 和 Xray。只需填写两个域名并运行一条命令。脚本会配置 Nginx、HTTPS 证书、REALITY、XHTTP、Hysteria2、订阅链接及伪装网站。通过菜单还可更换域名、管理备份、配置两台 VPS 的级联，以及部署个人 DNS 服务器。 现在，兼容的安装可以直接就地更新，无需重装服务器。

> [!IMPORTANT]
> **每次维护前请下载[当前稳定版管理器](#download-manager)。** 单独运行 `bash x-ui-latest.sh` 只会启动已保存的脚本，不会下载新版本。
>
> - 更新已运行的服务器时，请选择 **7 — Update**，不要选择 Installation。确认后，Installation 会替换原有的受管理数据。
> - 请通过项目管理器更新 3x-ui。不需要的预配置入站请禁用，不要删除或重建，并保留关联的受管理 Host 记录。
>
> [可以手动修改的内容](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes) · [更新指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/)

<a id="-why-this-project"></a>
<a id="why-this-project"></a>

## ✨ 为什么选择这个项目？

<div align="center">

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/start/"><img src="docs-site/assets/readme/install-en.png" alt="首次安装项目" width="400"></a>
<a href="#cover-sites"><img src="docs-site/assets/readme/web-en.png" alt="🌐 伪装网站与 HTTP/3" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><img src="docs-site/assets/readme/cascade-en.png" alt="级联" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><img src="docs-site/assets/readme/security-en.png" alt="VPS 安全指南" width="400"></a>

<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/"><img src="docs-site/assets/readme/backup-en.png" alt="备份、恢复与客户端" width="400"></a>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><img src="docs-site/assets/readme/dns-en.png" alt="AdGuard Home 与个人 DNS" width="400"></a>

</div>

### 你将获得什么

- **无需手动配置的可用服务器。** 自动配置 REALITY、XHTTP 和 Hysteria2，提供面板地址，创建首个客户端后获得订阅链接。无需 Docker 或额外 Web 服务器。
- **[就地更新项目](#installation-vs-update)。** 兼容的 v3.0.0 及以上安装无需重装，修改前创建备份并保留客户端、订阅、密钥和设置。
- **完整的伪装网站。** 带导航和插图的多页面网站，至少 2592 种设计与文本组合，支持 Hysteria2 HTTP/3 伪装。
- **通过一个菜单管理。** 更换域名、备份、级联和查看服务地址；Let's Encrypt 证书自动续期，无需停止 nginx。
- **级联、灵活路由与故障切换。** 连接多台 VPS，按网站和客户端选择路由，并添加负载均衡器。
- **备份与客户端迁移。** Backup v3 可恢复整个环境，也可将客户端和原订阅路径迁入全新安装，保留面板域名及所需订阅类型即可继续使用原链接。
- **VPS 安全保护。** HTTPS、保留 SSH 访问的 UFW、公共网站限流，以及可选的 Fail2ban、加密 DNS 和自动安全更新。
- **个人 DNS 与 Telegram WEB 代理。** AdGuard Home 支持 DoH 和可选 DoT，独立 Telegram 代理管理器可从菜单打开。

**项目完全免费。** 所有功能均无强制订阅或付费限制。

<p align="center">
<a href="docs/SUPPORT_ZH_CN.md"><img src="docs-site/assets/readme/support-en.png" alt="支持项目" width="586"></a>
</p>

## 📚 从哪里开始

| 目标 | 指南 |
| --- | --- |
| 首次安装项目 | [入门指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/) |
| 更新或迁移到新版本 | [更新指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/) |
| 备份或迁移数据 | [备份、恢复与客户端](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/) |
| 配置个人 DNS 和 Happ DoH | [AdGuard Home 与个人 DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) |
| 连接两台 VPS | [级联](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| 搭建自己的 Telegram 代理 | [Telegram WEB 代理](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/) |

[所有英文指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/) · [最新版本](https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest)

<a id="installation"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## 🚀 快速开始

**准备工作：**
- 一台运行 Ubuntu 24.04、26.04 或 Debian 13 的全新 VPS。
- 两个不同域名，DNS 均指向 VPS IP，分别用于面板和 REALITY。
- 入站 TCP/80、TCP/443 和 UDP/443 可访问；仅 DoT 需要 TCP/853。
- 具有 root 权限的 SSH 访问；使用普通 sudo 用户登录时先在 VPS 执行 `sudo -i`。

如果这是你的第一台服务器，请先阅读分步安装指南，包括域名准备和首次连接测试。 [入门指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/).

> [!CAUTION]
> 在运行中的 VPS 上，**1 - Installation** 仅用于有意重装：确认后会删除旧的受管理配置。兼容的 v3.0.0 及以上安装请使用 Update；否则先将 Backup 保存到 VPS 之外，再按全新安装与客户端迁移指南操作。 [全新安装与客户端恢复](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall).
>
> 如果发现已有安装，脚本会警告将删除所管理的数据，并要求准确输入 **YES**。重装将替换 3X-UI 数据库及 nginx 配置。此外：
> - 如果之前安装了 XTLS Vision，但本次不再选择，或改用其他域名，安装器会删除此前由它创建的旧 Vision 域名证书，并在要求输入 YES 之前警告；
> - 如果此前安装了 AmneziaWG，但本次不再选择，8443/udp 端口将关闭（不会另行警告）。
>
> **请提前将 Backup 保存到 VPS 之外。**

在 VPS 上以 root 身份执行（如果使用具有 sudo 权限的普通用户登录，请先运行 `sudo -i`）：

<a id="download-manager"></a>

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

选择 **1 — English**进入主菜单。全新 VPS 请选择 **1 — Installation**。安装完成后，妥善保存面板凭据和订阅 URL，将订阅添加到客户端应用并测试连接。

### 一个管理器管理服务器

<p align="center">
  <img src="docs-site/assets/readme/menu-en.png" alt="3X-UI AUTO NGINX 英文主菜单" width="512">
</p>

通过菜单可安装和更新项目、更换域名、创建或恢复备份、设置级联及 Telegram 代理。**6 - My server details** 显示服务地址和用户名，不显示密码。**7 - Update** 适用于 v3.0.0 及以上兼容安装。不带参数运行会打开管理器，需要交互式 SSH 终端。

<details>
<summary><strong>备用下载 — GitHub Releases 不可用时</strong></summary>

**`main` 分支包含项目的 Alpha 测试版。** 不建议安装。请使用上方主命令安装稳定版本。

```bash
curl -fSL https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/main/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

</details>

<a id="installation-options"></a>

### 安装选项

安装包含七个主要问题，其中部分会有追问。大多数用户可以使用默认值。

| # | 问题 | 建议 |
| --- | --- | --- |
| 1 | 面板域名 | 你的第一个域名 |
| 2 | REALITY 域名 | 你的第二个域名 |
| 3 | VPS 增强安全 | `Y` |
| 4 | 额外连接（分别选择） | `N` 暂时不需要时 |
| 5 | 俄罗斯网站使用 WARP | `N` 普通国际环境和级联入口 VPS |
| 6 | AdGuard Home | `N` 不需要个人 DNS 时 |
| 7 | 客户端和订阅 | `Y` 首次安装，迁移客户端时选 `N` |

[入门指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)

<details>
<summary><strong>域名、启动参数和额外选项</strong></summary>

<a id="1--3x-ui-panel-domain"></a>

### 1. 🌐 3X-UI 面板域名

填写用于访问管理面板、订阅及其他 Web 服务的域名。

<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

### 2. 🛰️ VLESS REALITY 域名

填写 REALITY 使用的第二个域名。两个域名的 DNS 记录都必须指向 VPS 的 IP 地址。

**警告：** 携带安装参数运行脚本会直接开始 Installation，跳过语言选择和主菜单。仅用于全新 VPS，或在将 Backup 保存到 VPS 之外后有意重装。可以直接传入两个域名：

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh -subdomain panel.example.com -reality_domain reality.example.com
```

将 `panel.example.com` 和 `reality.example.com` 替换为自己的域名。其他可选功能仍需在安装过程中选择。

<a id="3--enhanced-vps-security"></a>

### 3. 🔐 VPS 增强安全设置

安装程序会配置 Fail2ban 保护 SSH、加密系统 DNS（DoT）和自动安全更新。如果条件允许，无论是否选择增强安全选项，都会创建 1 GiB 的 swap 文件。

- **自动安全更新。** 02:30 更新软件包列表，02:50 安装安全更新。
- **自动重启 — 04:38。** 如果更新要求重启，系统将在指定时间重启，**即使用户仍有活动会话**，连接也可能因此中断。

所有时间均以 VPS 的本地时区为准。

**注意：** 此选项不会关闭 SSH 密码登录，也不能替代日常服务器管理。建议先配置 SSH 密钥登录，确认可正常使用后再自行关闭密码认证。

[VPS 安全设置](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

### 4. 🧩 额外连接

默认设置 REALITY、XHTTP 和 Hysteria2。你还可以选择 VLESS WebSocket、Trojan gRPC、XTLS Vision、AmneziaWG 以及面向 CDN 的 XHTTP。

选择 `N` 时不会创建任何额外连接，也不会询问 4.1 至 4.4。选择 `y` 后逐一选择。

#### 4.1. WebSocket 和 Trojan gRPC

选择 `y` 时同时创建并启用两种连接；选择 `N` 时两者都不创建。

<a id="4--vless-xtls-vision"></a>

#### 4.2. 🔗 VLESS XTLS Vision

**XTLS Vision 需要第三个独立域名**，不能与面板或 REALITY 域名相同。其 DNS 记录必须指向 VPS IP；HTTPS 证书与 nginx 路由将自动配置。

<a id="5--amnezia-wg"></a>

#### 4.3. 🔑 Amnezia WG

安装程序会在 **UDP/8443** 上配置 AmneziaWG 3.1，并自动添加所需的 UFW 规则。

安装完成后，请在 3X-UI 面板中单独创建客户端，获取适用于兼容 Amnezia 应用的配置文件或 `vpn://` 链接。

安装程序仅创建服务端连接，不会自动生成 AmneziaWG 客户端。

<a id="xhttp-cdn"></a>

#### 4.4. 🌐 面向 CDN 的 VLESS + XHTTP

> `Add an additional CDN-compatible XHTTP connection? [y/N]:`

默认启用客户端与 Xray 之间的 VLESS ML-KEM-768 native 附加加密，并支持 Vision。客户端内核必须支持 VLESS Encryption；可在面板中关闭加密。

*附加连接 · 默认不安装（`N`）*

创建一个独立的 VLESS 连接，使用 packet-up 模式的 XHTTP 传输，并预先配置好用于 CDN 的服务端参数。该连接在 3X-UI 面板中创建时处于禁用状态。

使用面板现有的 HTTPS 域名，无须额外的域名或证书。启用后，也可以不经过 CDN，直接连接。

如需通过 CDN 使用，用户须自行配置 CDN 服务商，并在 3X-UI 中修改 Host 参数。安装程序不配置 CDN 服务，只提供便于后续使用的服务端配置。

<a id="warp-ru"></a>

### 5. 🌐 通过 Cloudflare WARP 访问俄罗斯网站

*可选路由功能 · 俄语菜单默认启用（`Y`），英语菜单默认关闭（`N`）*

如果准备将此 VPS 用作级联入口服务器，请选择 `N`。入口服务器不兼容 WARP，但出口服务器可以使用 WARP。

启用该功能时，安装程序会向 Cloudflare 注册一台设备并接受其服务条款。

安装程序会在 Xray 配置中新增一个名为 `warp-masque` 的出站连接和三条路由规则：

- **WARP - RU：** `geosite:category-ru` 中的俄罗斯域名。
- **WARP - RU2：** `geoip:ru` 中的 IP 地址。
- **WARP - RU3：** `ipify.org`、`ifconfig.me`、`checkip.amazonaws.com`、`ipapi.is`、`iplocate.io`、`ip.sb` 和 `2gis.com`。

这些规则会追加到路由列表末尾，前面的规则仍具有更高优先级。这不是独立的客户端连接配置，也不是整个系统的 VPN：路由只在 Xray 内生效。

[连接、nginx 与 WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>

### 6. 🛡️ AdGuard Home + DNS-over-HTTPS 和 DNS-over-TLS

个人 DNS 可拦截广告和跟踪、管理设备，并加密 DNS 查询。设备可使用 DoH 或可选的 DoT，例如 Android 的“私人 DNS”。

无需额外域名。

安装完成后以及菜单 **6 - My server details** 中会显示这些地址。AdGuard Home 的密码之后无法查看，请在安装时保存。

AdGuard Home 与 VPS 的系统 DNS 相互独立。安装它不会自动将 VPS、Xray 或客户端应用的 DNS 查询转向它。请在需要使用的设备或应用中配置 DNS，然后检查 AdGuard Home 查询日志。

如果未设置允许客户端列表，随机生成的 DoH 路径即可用于个人使用。请妥善保管 URL：随机路径难以猜测，但不等同于身份认证。

[ClientID](https://adguard-dns.io/kb/adguard-home/clients/#clientid) 是可选项，可用于区分设备、设置独立规则和限制访问，尤其适合仍使用可预测的 `/dns-query` 路径的旧安装。创建具有长随机标识的持久客户端；若需限制访问，在 **Settings → DNS settings → Access settings → Allowed clients** 中加入这些标识，并保留其他必要条目。

[AdGuard Home 与个人 DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/)

#### 6.1. DNS-over-TLS (DoT)

DoT 主要用于 Android 的“私人 DNS”，该设置仅接收主机名。若不需要，请保留默认 `N`。

- DoT 在 `panel.example.com` 的 **853** 端口接收查询。安装器会自动加入 UFW 规则并使用面板域名证书。
- **853 端口向整个互联网开放。** DoT 不传递 ClientID，因此知道地址的人均可连接。每个来源 IP 同时连接数限制在约 50 个。
- DoT 查询在 AdGuard Home 日志中显示为 `127.0.0.1`，因为 Nginx 在同一服务器上进行本地转发。因此无法在日志中区分各个 DoT 设备。
- 若设置了允许客户端列表，请加入 `127.0.0.1` 以保持 DoT 正常工作；参见上方 ClientID 说明。

[配置或关闭 DoT](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

<a id="7--自动创建客户端和订阅"></a>

<a id="8--自动创建客户端和订阅"></a>

<a id="7--automatic-client-and-subscription"></a>
<a id="8--automatic-client-and-subscription"></a>

### 7. 👤 自动创建客户端和订阅

首次创建客户端请选择 Y；若计划从 Backup 恢复客户端请选择 N。将订阅链接添加到兼容应用。

</details>

安装报告会显示 **面板地址、用户名和密码、诊断地址及订阅链接**（如果选择自动创建客户端）。启用 AdGuard Home 时，还会显示其管理地址、密码和 DoH 端点。 报告中还会显示 WARP 的配置结果。

> [!IMPORTANT]
> 如果 Installation 报告 `PARTIAL` 或警告，请检查最终报告中的 **Core stack**（核心服务状态）和 **Project Update**（更新可用性）。可选功能（例如系统 DoT）安全回滚后，核心服务仍可能正常运行，Update 仍可能可用。不要盲目重装；若核心服务状态或回滚尚未确认，请先排查报告中的错误。

如果操作系统更新后需要重启，安装程序会给出提示。**首次重启需手动执行** `sudo reboot`。

<a id="installation-vs-update"></a>

## 🔄 更新或迁移到新版本

<a id="更新项目"></a>
<a id="update-in-place"></a>
<a id="updating-the-project"></a>

### 无需重装的更新

**兼容的 v3.0.0 及更高版本：** 即使 VPS 已有脚本，也请下载当前稳定版管理器。管理器会检查兼容性，在修改前创建并验证 Backup v3，更新受管理的配置及需要升级的旧组件。客户端、订阅、密钥、面板设置、级联和路由规则均会保留。

> [!CAUTION]
> **保持与 Update 的兼容性。** 不需要的预配置入站请禁用，不要删除或重新创建，也不要删除其受管理的 Host 记录。可以添加自己的入站。建议通过项目更新 3x-ui；如果面板版本高于已下载管理器验证的版本，Update 会拒绝更新。如果当前稳定版管理器已支持安装的面板版本，则会保留该面板，无需降级。支持手动更新 Xray：Update 会保留相同或更新的内核，并升级较旧的内核。建议使用已验证面板自带的内核，其他版本可能影响面板功能或连接。手动修改前请先备份。[详情](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes)。

**[就地更新分步指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#why-no-update)**

在运行中的 VPS 上以 root 身份执行（如有需要，先运行 `sudo -i`）：

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

选择 **1 — English → 7 — Update**，阅读警告并输入 `y` 确认。

`SUCCESS` 表示更新完成，`UP TO DATE` 表示无需更新。之后检查面板和客户端连接，如创建了新备份，请在 VPS 之外保存。连接可能短暂中断；受管理的伪装网站可能重新生成，手动修改的受管理 Nginx 或传输配置可能被替换。必要时刷新客户端配置。

Update 需要兼容的安装（`update_contract=1`），不会补装此前未选择的安装选项。更新失败时请查看错误及回滚结果。如果出现 `ROLLBACK UNVERIFIED`，请停止操作，保留备份和恢复文件，不要重装。

[更新错误处理指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

<a id="update-from-2x"></a>

### 从 2.x 迁移

**从 2.x 迁移、从尚未确认 Update 兼容性的安装迁移，或主动重新建立干净的配置：**

1. 创建 Backup v3 并下载到 VPS 之外，另外保存自定义出站、路由规则及其他设置。
2. 在当前或新的 VPS 上安装新版本。保留原面板域名以保留订阅 URL，并跳过自动创建客户端。
3. 选择 **3 — Backups → 4 — Restore clients and subscriptions**，指定备份归档。
4. 重新应用需要的自定义设置，刷新订阅并测试连接。

完整 Restore 用于恢复归档中的配置，并非升级项目。

**[全新安装与客户端恢复](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)**

[完整恢复](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore)

请通过项目的 Update 获取经过验证的组件版本。较新的面板可能阻止 Update，但相同或更新的 Xray 内核会保留。nginx、Linux 内核及其他系统软件包请使用操作系统工具单独更新。

<a id="cover-sites"></a>

## 🌐 伪装网站与 HTTP/3

**告别简单的占位页，使用完整网站。**全新安装会自动为面板和 REALITY 创建不同的多页面网站。项目提供至少 2592 种现成的设计与文案组合，网站包含可用的导航、插图和适配手机的布局。启用可选的 XTLS Vision 后，它也会获得独立的网站。

**每次安装都有自己的风格。**网站名称、配色、图片、图标和文案会自动个性化配置。附加页面包含不同内容和发布日期。执行 Backup/Restore 或更换域名时，已选定的网站会保留。 Update 可能重新生成受项目管理的伪装网站。

**Hysteria2 的 HTTP/3 伪装。**在 REALITY 域名下，普通 TCP HTTPS 请求和未经认证的 UDP HTTP/3 请求都会获得同一个完整网站。面板和订阅接口与公开的 HTTP/3 伪装服务保持隔离。

**防止过量 HTTP 请求。** 从 v2.9.0 起，全新安装中的 Nginx 对公开伪装网站限制每个 IP 对每个站点每秒 20 个请求，每站点总体每秒 200 个请求，并允许短时间突发流量。超额请求返回 HTTP 429 和与站点风格一致的错误页。限制不影响代理连接、面板、订阅、AdGuard Home 或 Telegram WEB Proxy，也不能替代 DDoS 防护。

<a id="-connection-profiles"></a>

<a id="connection-profiles"></a>

## 🚀 连接配置

| 连接 | 创建条件 |
| --- | :---: |
| VLESS + REALITY | ✅ 始终创建并启用 |
| VLESS + XHTTP | ✅ 始终创建并启用 |
| Hysteria2 | ✅ 始终创建并启用 |
| VLESS + WebSocket (TLS) | 🔧 可选，选择后启用 |
| Trojan + gRPC | 🔧 可选，选择后启用 |
| VLESS + XTLS Vision | 🔧 可选，需要第三个域名 |
| Amnezia WG | 🔧 可选 |
| VLESS + XHTTP for CDN | 🔧 可选，创建后关闭 |

REALITY、XHTTP 和 Hysteria2 安装后即可使用。其他连接只有在第 4 步选择开启额外连接时才会创建；未选择的连接完全不创建。

面向 CDN 的 XHTTP 默认关闭，启用并绑定客户端前不会出现在订阅中。2.7.0 之前安装的服务器保留原来已创建但关闭的 WebSocket 和 Trojan gRPC。

可以在安装时或之后在面板中创建客户端。AmneziaWG 客户端需单独创建。兼容性取决于客户端程序与版本，CDN XHTTP 还受到 CDN 服务商设置限制。

[连接、nginx 与 WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<a id="subscriptions"></a>

### 订阅

普通订阅、JSON 和 **Mihomo / Clash** 均通过 nginx 的 HTTPS 提供。`provider=1` 返回供代理提供者使用的原始订阅，而不是完整的 Clash 配置。

<a id="nodes"></a>

## 🌐 通过 3x-ui 节点管理多台 VPS

节点是由主面板管理的另一台 3x-ui 面板。你可以集中管理多台服务器的客户端和入站，并将不同服务器的连接配置合并到同一订阅中。例如，将级联入口 VPS 添加到现有出口面板，为部分客户端仅保留入口连接，或提供两台 VPS 的 XHTTP 连接，无需更换订阅 URL。

**移除旧连接前：** 检查主面板的订阅更新间隔，以及客户端应用是否启用了自动更新。先添加新连接，确认客户端已下载且可正常使用，再解除旧入站的绑定。节点管理与级联路由是不同功能。请通过项目管理器更新各台面板，不要在 Nodes 页面更新。

[分步指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/) · [3x-ui 多节点文档（英语）](https://github.com/MHSanaei/3x-ui/blob/v3.12.0/docs/content/docs/en/operations/multi-node.mdx).

<a id="change-domains"></a>

## 🌐 更换域名

在主菜单中选择 **2 — Change Domains**。无需重装服务器，即可更换面板域名、REALITY 域名或两者。新的 DNS 记录必须指向该 VPS，且 TCP/80 端口须可访问以申请证书。各域名必须互不相同，也不能与 Vision 域名相同。

更改前会自动创建完整的 Backup v3。客户端、密钥、设置和流量统计数据都会保留。Vision 域名不变。更改后可能需要更新订阅 URL 和客户端配置。

仅支持能够明确识别的项目安装，包括兼容的 v2.1.7 安装。如果出现错误，**请勿删除备份或恢复数据**。若出现 `ROLLBACK_UNVERIFIED`，请停止操作并保留诊断信息。[详情、限制和恢复说明](docs/MANAGER.md#change-domains)。

[更换域名分步指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/)

<a id="backup--restore"></a>

<a id="backup-restore"></a>

## 💾 备份与恢复

在主菜单中打开 **3 — Backups**，即可创建备份、查看备份文件或执行 Restore。重装操作系统后，或者迁移到另一台 VPS 时，都可以使用备份。恢复时，操作系统、其版本和处理器架构必须与备份一致。

完整 Backup v3 恢复归档中的受管理服务，而 **Restore clients and subscriptions** 仅将用户数据迁移到全新安装。兼容安装请使用 [Update](#installation-vs-update)。当前管理器支持 Backup v3（从项目 v2.4.0 起创建），不支持更早的归档格式。备份格式版本与项目版本不同。TWPM 数据单独管理，目标 VPS 已安装 TWPM 时将阻止完整 Restore。

在全新 VPS 上通过菜单执行 Restore 时，安装器会等待自动系统更新结束（最长 60 分钟）；此期间不要重启服务器。

Backup v3 归档位于 `/var/backups/x-ui/`。请在 VPS 之外保存副本，归档包含密码、私钥和客户端数据。

| 目标 | 指南 |
| --- | --- |
| 创建并下载备份 | [创建备份](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup) |
| 恢复旧状态或迁移整个环境 | [完整恢复](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) |
| 在全新安装中保留客户端与订阅路径 | [迁移客户端](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) |

<a id="recovery-on-a-new-vps"></a>

<a id="restore-on-new-vps"></a>

### 在新 VPS 上恢复

使用与备份归档的操作系统系列、版本和架构一致的全新 VPS。将 Backup v3 归档复制到 VPS 上的私有目录，例如 `/var/backups/x-ui/`。如果 IP 已变更，将域名指向新的 IP。

1. 通过 SSH 以 root 身份连接，使用[快速开始](#installation)中的命令下载并运行稳定版管理器。
2. 选择 **3 — Backups → 3 — Restore backup**，而不是 Installation。选择归档并确认。
3. 按提示配置 Security 和 UFW。检查面板、订阅、代理连接及其他服务。

不要预先安装项目。完整 Restore 会恢复归档中的配置。SSH 访问、操作系统设置及其他独立服务仍由管理员负责。目标 VPS 安装了 TWPM 时会阻止完整 Restore；请单独保存和管理 TWPM 数据。

<details>
<summary><strong>高级用户命令与紧急提取</strong></summary>

也可以使用以下命令（以 root 身份运行）：

```bash
x-ui-backup backup
x-ui-backup list
```

**恢复前：**恢复命令会替换受管理的数据。与菜单不同，它不会启用 UFW 或配置额外的 Security 设置。将 `ARCHIVE.tar.gz` 替换为可信备份的文件名。

```bash
x-ui-backup restore /var/backups/x-ui/ARCHIVE_NAME.tar.gz
```

如果无法执行 Restore，可以提取文件以便手动恢复，无需安装软件包或启动服务。需要 Bash、Python 3 以及归档和目标目录的访问权限，不要求 root：

```bash
x-ui-backup extract /path/to/archive.tar.gz ./recovered-backup
```

目标目录必须是新目录；原始路径保存在 `files/` 中，符号链接会被跳过。数据包含敏感信息，覆盖运行中的服务器之前请仔细检查。

</details>

<a id="restore-clients"></a>

### 恢复客户端和订阅

在新 VPS 或重装后的 VPS 上完成安装后，打开 **3 — Backups → 4 — Restore clients and subscriptions**。按编号选择普通的 Backup v3 归档，或输入绝对路径。输入新面板登录凭据及已启用时的 2FA 验证码。此操作将用户数据导入当前安装，不会替换整个服务栈。

从归档恢复客户端标识、凭据、状态、限额、到期时间、受支持的计数器，以及共用的 RAW 和 JSON 路径。客户端会获得当前服务器上所有符合条件且已启用的本地连接。域名、证书、连接设置和其余基础设施沿用当前安装。AmneziaWG 地址由面板从当前子网分配。 不会导入自定义入站、客户端的单独绑定、出站、路由规则、负载均衡器及其他服务器设置；请重新创建所需配置。

成功导入后，若保留原面板域名及所需订阅类型，原订阅 URL 仍有效。若 IP 发生变化，通过 DNS 将域名指向新 VPS。新安装此前用不同路径生成的订阅可能失效。请在客户端应用中刷新订阅以加载新连接设置；单独的连接链接可能变化。

若电子邮件地址或订阅标识冲突，会保留现有记录并跳过归档中的客户端。订阅标识为空或在归档中被多条记录共用时也会跳过。`PARTIAL` 表示订阅路径已应用，但有客户端被跳过、记录不完整或验证未能确认连接正常。请在 3x-ui 中检查客户端、限额、到期时间及连接。

[迁移客户端](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients) · [从 2.x 迁移](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall)

<a id="cascade"></a>

## 🔗 两台服务器级联

<p align="center">
<img src="docs-site/assets/readme/cascade-routing-en.png" width="900" alt="默认路由：橙色实线经出口 VPS，蓝色虚线经入口 VPS 直接访问俄罗斯资源。">
<br><sub>默认路由：橙色实线经出口 VPS，蓝色虚线经入口 VPS 直接访问俄罗斯资源。</sub>
</p>

级联可以将两台运行 3X-UI AUTO NGINX 的 VPS 串联起来：设备连接入口服务器，再通过出口服务器访问互联网。如果你连接某台 VPS 时遇到问题，或者希望通过其他国家的服务器访问互联网，这项功能可能会有帮助。

俄罗斯网站和俄罗斯 IP 地址默认由入口服务器直接访问。完成配置后，可以在入口 VPS 的路由规则中关闭这一行为。其他未被前面路由规则匹配的流量则经出口服务器转发。

在主菜单选择 **5 — Cascade** 即可配置，无须手动修改配置文件。

- **WARP：**入口服务器不兼容 WARP。如果已配置，请先在 3X-UI 面板中删除对应出站连接和路由规则。出口服务器允许使用 WARP。
- **AmneziaWG：**此类连接不会经过出口服务器。
- **路由规则：**之前定义的规则可能将部分流量导向其他路径。管理器会在连接前提示。
- **出口不可用：**经该出口转发的流量会停止，直到出口恢复；除非已配置带备用出口的负载均衡器。
- **Vision 上的 QUIC：**此级联无法转发 UDP/443。
- **更换域名：**如果修改出口 VPS 的域名，需要在入口服务器重新连接出口。

| 目标 | 指南 |
| --- | --- |
| 连接两台 VPS | [级联](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) |
| 通过 REALITY 或 XHTTP 添加出站服务器 | [通过 REALITY 或 XHTTP 添加出站服务器](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/) |
| 为网站、客户端和入站选择路由 | [为网站、客户端和入站选择路由](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) |
| 故障时切换到备用出口 | [故障时切换到备用出口](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/) |

<details>
<summary><strong>如何配置级联、检查状态和断开连接</strong></summary>

### 准备工作

修改前请将两台 VPS 的 Backup 保存到服务器之外。在两台服务器上以 root 身份下载[当前稳定版管理器](#download-manager)。

- 两台已正常安装 3X-UI AUTO NGINX 的 VPS。
- 两台服务器各自的 3X-UI 面板用户名和密码。
- 包含 **5 — Cascade** 菜单项的最新安装脚本。
- 入口服务器不得配置 WARP（可以手动删除）。

### 1. 在出口服务器创建密钥

在你希望用来访问互联网的 VPS 上运行最新安装脚本。

选择 **5 — Cascade → 1 — Create key (exit server)**。

输入 3X-UI 面板用户名和密码。输入时不会显示字符，凭据也不会保存。管理器会在现有 REALITY 连接中创建名为 `cascade` 的客户端，并显示以 `vless://` 开头的密钥链接。

复制链接，下一步在另一台服务器上使用。

**不要公开密钥链接：**获得它的人可以使用该客户端连接。

### 2. 连接入口服务器

在你的设备所连接的 VPS 上运行最新安装脚本。

选择 **5 — Cascade → 2 — Connect exit server (entry server)**。

输入 3X-UI 面板用户名和密码（同样不会保存），然后粘贴第一步复制的密钥链接。粘贴时链接会显示在终端上，但不会保存。

管理器先测试与出口服务器的连接。测试通过后，会添加名为 `cascade-exit` 的出站连接和三条 `CASCADE` 路由规则。

俄罗斯网站和 IP 地址默认从入口服务器直接访问，也可以之后关闭对应规则。其他符合条件的流量经出口服务器转发。

**应用设置时，所有用户的连接可能短暂中断几秒。** 如果检查失败，管理器会尝试恢复原有配置并报告结果。

现有客户端连接和订阅仍可使用，不必为级联单独创建客户端配置。

### 3. 检查状态

在每台 VPS 上选择 **5 — Cascade → 3 — Status**。

与其他操作一样，管理器会要求输入面板用户名和密码。

它会显示该服务器的入口和出口角色是否已配置，以及 Xray 是否运行。此操作不会修改设置。

随后从连接入口 VPS 的设备检查公网 IP。

### 4. 断开级联

先在入口 VPS 上通过 **5 — Cascade → 4 — Disable** 禁用入口角色。只有其他入口服务器不再使用出口客户端时，才删除它。如果负载均衡器依赖 `cascade-exit`，请先按[负载均衡器指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/)解除依赖。

**在入口服务器上，**管理器会询问是否删除 `cascade-exit` 以及三条 `CASCADE` 规则。其他连接和面板规则保留。

**在出口服务器上，**只会删除 `cascade` 客户端。使用这把密钥的入口服务器随后无法再通过该出口转发流量。

每个角色的移除都需要单独确认。在入口服务器应用改动时，用户连接可能短暂中断。

### 注意事项

- **更换域名：**如果修改出口 VPS 的域名，需要在入口服务器重新连接出口。

### 备份

Backup v3 会保存级联设置。在入口服务器恢复备份后，级联配置会与其他 3X-UI 数据一起保留。 就地 Update 也会保留级联；全新安装后若仅导入客户端，则需重新配置级联。

</details>

<a id="-security"></a>

<a id="security"></a>

## 🔐 安全性

服务接口不会直接暴露到互联网：面板、订阅和附加服务通过 nginx 和 HTTPS 提供，内部端口保持本地监听。只有自行启用 DNS-over-TLS (DoT) 时才会额外开放公网 853 服务端口。客户端连接端口本来就是公网开放的：TCP 和 UDP 443，选择 AmneziaWG 时还有 UDP 8443。

**不确定怎样保护自己的 VPS？** 安装时可以启用增强安全配置，由安装程序自动设置 SSH 防暴力破解、加密 DNS 和安全更新。启用前请先阅读“快速开始”中的详细说明和夜间自动重启计划。

**注意：** 请妥善保护服务器登录方式。建议使用 SSH 密钥，确认密钥登录正常后再关闭密码认证。安装程序不会自动关闭密码登录。

[VPS 安全指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

- [设置 SSH 密钥](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/)
- [禁用 SSH 密码登录](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/)

### 个人 DNS

个人 DNS 可拦截广告和跟踪、管理设备，并加密 DNS 查询。设备可使用 DoH 或可选的 DoT，例如 Android 的“私人 DNS”。

AdGuard Home 与 VPS 的系统 DNS 相互独立。安装它不会自动将 VPS、Xray 或客户端应用的 DNS 查询转向它。请在需要使用的设备或应用中配置 DNS，然后检查 AdGuard Home 查询日志。

如果未设置允许客户端列表，随机生成的 DoH 路径即可用于个人使用。请妥善保管 URL：随机路径难以猜测，但不等同于身份认证。

**DoT 与允许客户端列表：**DoT 不传递 ClientID。如果同时使用列表与 DoT，请加入 `127.0.0.1`，否则 DoT 将停止响应。这意味着知道服务器地址的人均可使用 DoT。

[配置个人 DNS 和 Android 私人 DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [Happ 中的 DoH](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh)

<a id="telegram-web-proxy-manager"></a>

<a id="telemt-web-manager"></a>

## ✈️ Telegram Web Proxy Manager

[Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager) 是一个独立的配套项目，可部署自己的 Telegram WEB Proxy，提供 HTTPS、伪装网站，以及支持回滚的更新。

**TWPM 不包含在 3X-UI 的默认安装中。**主菜单选项 4 可启动此管理器，或在确认后单独安装。两个项目分别管理。

Telegram Web Proxy Manager 可安装在 Ubuntu 24.04 和 26.04 上。

TWPM 使用 Telemt、真实 HTTPS、独立域名及同一 Nginx 实例。也可以配置 SOCKS5，通过现有级联转发其出站流量。请单独备份 TWPM，其数据不包含在本项目的 Backup v3 中。

- [普通 VPS 安装](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install)
- [俄罗斯 VPS 安装并通过境外服务器出站](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<a id="technical-details"></a>

## ⚙️ 技术细节与兼容性

- **系统：** Ubuntu 24.04、Ubuntu 26.04 和 Debian 13。
- **UFW：**允许 80/tcp、443/tcp 和 443/udp（选择 AmneziaWG 时开放 8443/udp，选择 DoT 时开放 853/tcp）。Installation 期间，只有确认 SSH 访问安全后才会启用 UFW；否则保持关闭并显示警告。通过菜单执行 Restore 后，**只有明确选择启用**且通过安全检查时，管理器才会启用 UFW。独立命令 `x-ui-backup restore` 不会启用 UFW。
- **证书：** 通过 Let's Encrypt webroot 和系统 `certbot.timer` 自动续期，无需停止 nginx。

- **3x-ui 版本：**默认安装针对本项目配置验证过的最新版本，不一定是上游最新发行版。兼容安装请通过 Update 获取已验证的 3x-ui 和 Xray 版本。高于已下载管理器验证版本的面板可能阻止 Update；相同或更新的 Xray 内核会保留。安装器也接受通过 `-version <tag>` 指定其他稳定版（最低 v3.8.0），尚未验证兼容性时会显示警告。

<a id="-credits--origins"></a>
<a id="credits--origins"></a>

## 🤝 致谢与项目来源

本项目基于 mozaroc 的 [3x-ui-pro](https://github.com/mozaroc/3x-ui-pro) 开发。该项目由 [x-ui-pro](https://github.com/mozaroc/x-ui-pro) 的一个分支演变而来，最早可追溯至 GFW4Fun 的原始 [x-ui-pro](https://github.com/GFW4Fun/x-ui-pro) 项目。本项目目前独立维护。Fork 之后，对 nginx/SNI 路由和 XHTTP 配置进行了大幅重构，重新设计了 TLS 证书签发与自动续期流程，并引入支持恢复和回滚的 Backup / Restore v3。此外还增加了运行于 UDP/443 的 Hysteria2，并修复了已发现的安全问题。 此外还实现了保留数据的就地更新，以及经过验证的回滚机制。

面板本身来自 [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui)。第三方组件的权利及其现有许可仍归原作者所有。

xPROMSx 贡献者原创的开发内容和修改部分以 [GNU GPL-3.0-only](LICENSE) 授权。Copyright (C) 2026 xPROMSx contributors. 此许可仅适用于贡献者有权授权的内容，不会自动为继承代码重新授权，也不意味着整个仓库均采用 GPL。许可范围及第三方组件声明详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

**如果你想使用我们的代码。** 只是安装和使用本项目，无需额外操作，项目仍然免费。如果你发布自己的版本，或把我们的代码用于其他项目，请在 README 中保留 `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` 署名；如果你的项目有交互式安装程序，也要在启动界面或主菜单中显示这行署名。请明确说明你的版本经过修改，不要把我们的工作说成自己的。完整条款见 [docs/NOTICE.md](docs/NOTICE.md)。

如需传播、翻译或改编我们的文章，请阅读 [项目资料使用条款](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

<a id="windows-flag-emojis"></a>

## 🖥️ Windows 11 中的国家旗帜

如果在 Windows 11 上使用 **Chrome、Edge 或 Brave** 打开 **3x-ui** 面板时，国家旗帜显示为双字母代码（`FI`、`DE`、`US`），可以试试我们的小工具 [**Flag Emojis Windows Installer**](https://github.com/xPROMSx/flag-emojis-windows-installer)。它可以恢复国旗表情的正常显示，保留 Windows 原始字体，并支持卸载后恢复原有设置。

<a id="-support-development"></a>
<a id="️-support-development"></a>

## 💎 VPS PREMIUM MANAGER

通过一个菜单管理 VPS。VPS PREMIUM MANAGER 集成了 3X-UI AUTO NGINX、XRAY AUTO LITE 和 Telegram Web Proxy Manager。

- Premium 专属功能
- 抢先体验重大更新
- 私享社区和技术支持
- 参与决定优先开发哪些功能

各项目的独立版本仍可免费使用，无需订阅。

[**了解 VPS PREMIUM MANAGER**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/)

<a id="support-development"></a>

## ❤️ 支持开发

如果这个项目对你有帮助，欢迎自愿支持后续开发。无论是否捐赠，项目及其所有功能始终免费且开源。

Tribute 支持 Visa 和 Mastercard；CloudTips 是俄罗斯银行用户的备选方式。捐赠用于测试 VPS、新功能开发及维护文档。

<div align="center">

[![通过 Tribute 捐赠](https://img.shields.io/badge/%E9%80%9A%E8%BF%87%20Tribute%20%E6%8D%90%E8%B5%A0-EA4AAA?style=for-the-badge)](https://web.tribute.tg/d/S0p)
[![在 Telegram 中捐赠](https://img.shields.io/badge/%E5%9C%A8%20Telegram%20%E4%B8%AD%E6%8D%90%E8%B5%A0-356FA8?style=for-the-badge)](https://t.me/tribute/app?startapp=dS0p)
[![所有支持方式](https://img.shields.io/badge/%E6%89%80%E6%9C%89%E6%94%AF%E6%8C%81%E6%96%B9%E5%BC%8F-355A78?style=for-the-badge)](docs/SUPPORT_ZH_CN.md)

</div>

- **🌍 国际:** [通过 Tribute 支持（银行卡）](https://web.tribute.tg/d/S0p)
- **🇷🇺 俄罗斯:** [通过 SBP / Mir 支持（银行应用）](https://pay.cloudtips.ru/p/9f240c8b)
- **加密货币:** [USDT, USDC, GRAM, Bitcoin](docs/SUPPORT_ZH_CN.md#cryptocurrency).

[在英文网站支持项目](https://xpromsx.github.io/3x-ui-auto-nginx/en/support/)

⭐ 如果这个安装脚本对你有帮助，欢迎在 [GitHub 上点个 Star](https://github.com/xPROMSx/3x-ui-auto-nginx)，让更多人发现它。

<div align="center">

**两个域名，几分钟，搭建自己的 3x-ui / Xray 服务器。**

[安装](#installation) · [更新](#installation-vs-update) · [文档](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [发布版本](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [问题反馈](https://github.com/xPROMSx/3x-ui-auto-nginx/issues)

</div>
