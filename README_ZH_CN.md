<a id="automated-deployment-of-3x-ui--xray-core-on-your-own-vps"></a>
<a id="3x-ui-auto-nginx"></a>
<a id="-从哪里开始"></a>

<p align="center">
<a href="README.md"><img src="docs-site/assets/readme/horizon/tab-ru.png" width="95" alt="Русский"></a><a href="README_EN.md"><img src="docs-site/assets/readme/horizon/lang-en.png" width="85" alt="English"></a><a href="#3x-ui-auto-nginx"><img src="docs-site/assets/readme/horizon/tab-zh.png" width="90" alt="简体中文"></a><a href="README_ES.md"><img src="docs-site/assets/readme/horizon/lang-es.png" width="80" alt="Español"></a><a href="README_TR.md"><img src="docs-site/assets/readme/horizon/lang-tr.png" width="69" alt="Türkçe"></a><a href="README_AR.md"><img src="docs-site/assets/readme/horizon/lang-ar.png" width="62" alt="العربية"></a><a href="README_FA.md"><img src="docs-site/assets/readme/horizon/lang-fa.png" width="61" alt="فارسی"></a>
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
<a id="在自己的-vps-上自动部署-3x-ui--xray-core"></a>
<a id="使用-nginx-在自己的-vps-上自动安装-3x-ui-和-xray"></a>
<a id="-为什么选择这个项目"></a>
<a id="why-this-project"></a>

<a id="一个订阅三种连接方式"></a>

## 在 VPS 上搭建自己的代理服务器，用 3X-UI 管理

免费的 **AUTO NGINX** 管理器会安装并配置 3X-UI、Xray、Nginx 和 HTTPS。一个订阅链接就能切换三种连接方式：**VLESS REALITY**、**XHTTP** 和 **Hysteria2**。

**需要更多选择？** 安装时还可以添加 **AmneziaWG 3.1**、**XTLS Vision**、**VLESS WebSocket** 和 **Trojan gRPC**，也可以选择预先配置好的 **CDN 专用 XHTTP 配置**，使用 GET 请求和额外的 VLESS ML-KEM-768 加密。

[了解协议和连接选项 ↗](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/)

<p align="center">
<a href="#cover-sites"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-wall-phone.png" /><img src="docs-site/assets/readme/horizon/en-wall.png" width="50%" alt="Cover sites. 2,592 design and content options"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-tower-phone.png" /><img src="docs-site/assets/readme/horizon/en-tower.png" width="50%" alt="VPS security. HTTPS, UFW and rate limits"></picture></a><br>
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-bridge-phone.png" /><img src="docs-site/assets/readme/horizon/en-bridge.png" width="50%" alt="Cascade. Link two servers and choose a route"></picture></a><a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/"><picture><source media="(max-width: 760px)" srcset="docs-site/assets/readme/horizon/en-globe-phone.png" /><img src="docs-site/assets/readme/horizon/en-globe.png" width="50%" alt="Personal DNS with AdGuard Home"></picture></a>
</p>

<a id="你将获得什么"></a>

<details>
<summary><strong>AUTO NGINX 还能做什么？</strong></summary>

你可以在 3X-UI 面板中添加用户，设置流量上限和到期时间。为用户添加新的连接后，用户刷新订阅即可在客户端中看到它们。

在 AUTO NGINX 菜单中，你可以直接更换域名，无需重新安装，还可以[创建备份](#backup--restore)和打开 [Telegram Web Proxy Manager](#telegram-web-proxy-manager)。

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
<a id="-快速开始"></a>
<a id="-quick-start"></a>
<a id="quick-start"></a>

## <img src="docs-site/assets/readme/horizon/chapter-install.png" width="32" alt=""> 在全新的 VPS 上安装

准备 **一个域名** 和 **一台全新的 VPS**。系统须为 amd64（x86_64）架构的 Ubuntu 24.04、Ubuntu 26.04 或 Debian 13。初次使用请先看[如何选择 VPS 和配置域名](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/vps-domain/)。

1. 将两个子域名解析到服务器的 IP 地址。例如，`panel.example.com` 用于面板和订阅，`edge.example.com` 用于 REALITY。也可以使用两个独立域名。
2. 如果服务商限制入站流量，请放行 TCP 80、443 和 UDP 443 端口。[查看完整要求](#technical-details)。
3. 以 `root` 身份[通过 SSH 登录 VPS](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-ssh)。如果使用的是有 sudo 权限的账户，请在服务器上执行 `sudo -i`。

**在 VPS 终端中运行以下命令**，管理器会先让你选择语言。下文按英文菜单说明，配套指南也为英文。

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

> [!CAUTION]
> **已经安装了 AUTO NGINX？请转到[服务器维护](#installation-vs-update)。** 确认重新安装后，管理器会删除项目配置和 3X-UI 数据库。

在全新的 VPS 上依次选择 **1. English** 和 **1. Installation**。如果想立即连接设备，请在询问是否创建用户和订阅时输入 `Y`。看到最终报告后再关闭终端。

<a id="installation-options"></a>
<a id="安装选项"></a>
<a id="1--3x-ui-面板域名"></a>
<a id="2-️-vless-reality-域名"></a>
<a id="3--vps-增强安全设置"></a>
<a id="5--通过-cloudflare-warp-访问俄罗斯网站"></a>
<a id="7--自动创建客户端和订阅"></a>
<a id="8--自动创建客户端和订阅"></a>
<a id="8--automatic-client-and-subscription"></a>

<details>
<summary><strong>如何回答安装程序的七个问题</strong></summary>

首次在单台 VPS 上安装时，可以参考以下设置。

| 问题 | 建议选择 |
| --- | --- |
| 1. 面板域名 | 第一个子域名，例如 `panel.example.com` |
| 2. REALITY 域名 | 第二个子域名，例如 `edge.example.com` |
| 3. 是否加强 VPS 防护？ | 输入 `Y` 启用 Fail2ban、加密 DNS 和自动安全更新。如需重启，服务器会在当地时间 04:38 重启，即使仍有活动连接。 |
| 4. 是否添加其他连接？ | 输入 `N` 保留三种默认配置。[查看可选连接](#connection-profiles)。 |
| 5. 是否使用 Cloudflare WARP？ | 默认选 `N`。仅在需要通过 Cloudflare 访问部分俄罗斯网站时选 `Y`。**级联入口服务器必须选 `N`。** |
| 6. 是否安装 AdGuard Home？ | 只需要代理就选 `N`。如需在设备上过滤广告，请选 `Y` 并配置[个人 DNS](#personal-dns)。 |
| 7. 是否创建用户和订阅？ | 选 `Y` 立即获取链接。如需从备份导入用户，请选 `N`。 |

启用 WARP 后，安装程序会向 Cloudflare 注册设备并接受其服务条款。部分网站可能变慢或无法访问。

</details>

保存好**完整的面板地址、用户名、密码**以及创建用户后获得的订阅链接。请勿公开这些信息。如果安装程序提示重启，请手动重启 VPS。

<a id="device-setup"></a>

### 连接手机或电脑

1. [选择适合你设备的客户端](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/clients/)，导入安装报告中的订阅链接。
2. 刷新订阅，选择一种连接配置并开启代理。
3. 通过代理打开网站，确认 3X-UI 面板中该用户的流量计数在增加。

<details>
<summary><strong>在哪里找到面板地址和订阅链接？</strong></summary>

打开面板时，地址必须包含域名后面的完整路径。如果看到的是普通网站，请在 AUTO NGINX 的 **6. My server details** 中核对地址。这里还能查看用户名，但不会显示密码。

如果安装时跳过了创建用户的步骤，请在 3X-UI 的客户端列表中添加客户端。在 **Email** 中填写名称，选择要绑定的入站连接并保存。

在列表中选中该用户，打开订阅链接列表并复制链接。

</details>

<details>
<summary><strong>安装未完成或无法连接怎么办？</strong></summary>

如果报告显示 `PARTIAL`，请检查 **Core stack** 和警告内容。查明原因后再重试。[检查安装结果](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/#start-check)。

如果能打开面板，请确认 Xray 正在运行。刷新订阅并尝试其他连接配置。必要时对照[安装指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)核对域名和端口。

</details>

<a id="download-manager"></a>
<a id="一个管理器管理服务器"></a>
<a id="-更新或迁移到新版本"></a>
<a id="installation-vs-update"></a>

## <img src="docs-site/assets/readme/horizon/chapter-service.png" width="32" alt=""> 维护已有服务器

通过 SSH 登录 VPS，以 `root` 身份运行以下命令，打开最新版管理器。仅打开菜单不会更改服务器配置。

```bash
curl -fSL https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh -o x-ui-latest.sh && bash x-ui-latest.sh
```

选择 **1. English**。**已在使用的服务器请跳过 1. Installation。** 确认重新安装会删除项目配置和 3X-UI 数据库。


<details>
<summary><strong>AUTO NGINX 菜单功能速查</strong></summary>

- **2. Change Domains** 更换面板和 REALITY 域名。
- **3. Backups** [备份设置或迁移用户](#backup--restore)。
- **4. Telegram Web Proxy Manager** 打开 [Telegram 代理管理器](#telegram-web-proxy-manager)。
- **5. Cascade** [将两台 VPS 级联](#cascade)。
- **6. My server details** 查看服务地址和登录名。
- **7. VPS PREMIUM MANAGER** [为迁移到 VPM 做准备](#vps-premium-manager)。

</details>

<a id="update-in-place"></a>
<a id="更新项目"></a>
<a id="updating-the-project"></a>
<a id="无需重装的更新"></a>

<details>
<summary><strong>更新 3X-UI 面板或 Xray 内核</strong></summary>

请先[创建备份](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#create-backup)并将文件保存到 VPS 以外的地方。更新可能导致连接短暂中断。

- **3X-UI 面板。** 在 VPS 终端中以 `root` 身份执行 `x-ui`，选择更新面板。
- **Xray 内核。** 登录 3X-UI 网页面板，选择所需的内核版本。

每次只更新一个组件。更新后重新登录面板，使用原有连接打开网站进行测试。

[更新面板和内核](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#components) · [项目更新中断后的处理](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#update-error)

</details>

<a id="change-domains"></a>
<a id="-更换域名"></a>

<details>
<summary><strong>无需重装即可更换域名</strong></summary>

将新域名解析到 VPS，确保 TCP 80 端口可用于签发证书。在 **2. Change Domains** 中选择更换面板域名、REALITY 域名或两者。

管理器会备份数据并配置证书，保留用户和流量统计。更换面板域名后，订阅地址也会变化。请在 **6. My server details** 中核对新地址，并在设备上更新。

如果出现 `ROLLBACK_UNVERIFIED`，请保留备份和恢复文件。检查服务器状态后再重试。

[更换域名的步骤](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/) · [出错后恢复](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/domains/#domain-error)

</details>

<a id="backup--restore"></a>
<a id="backup-restore"></a>
<a id="-备份与恢复"></a>
<a id="备份"></a>
<a id="-backup--restore"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-stone-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-stone.png" width="100%" alt="Backup and restore guide">
</picture></a>
</p>

选择 **3. Backups → 1. Create backup**。看到 **Archive created and verified** 后，[将备份复制到电脑](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#download-backup)。服务器上的备份位于 `/var/backups/x-ui/`。文件中含有密码和密钥，请妥善保管。

<a id="restore-on-new-vps"></a>
<a id="在新-vps-上恢复"></a>
<a id="recovery-on-a-new-vps"></a>

<details>
<summary><strong>将整个 AUTO NGINX 迁移到另一台 VPS</strong></summary>

1. 准备一台操作系统、版本和架构均相同的全新 VPS。**无需预先安装 AUTO NGINX。**
2. 将 Backup v3 备份上传到新 VPS，[启动管理器](#download-manager)，选择 **3. Backups → 3. Restore backup**。
3. 确认前核对系统、架构和组件列表。恢复会覆盖目标 VPS 上的项目数据。如果管理器正在等待系统更新完成，请勿重启服务器。
4. 将域名指向新 IP，测试面板登录和设备连接。

如果目标 VPS 已安装 Telegram Web Proxy Manager，管理器会阻止完整恢复。请单独备份 Telegram 代理。

[完整恢复](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#full-restore) · [在原 VPS 上恢复](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#same-host-restore)

</details>

<a id="update-from-2x"></a>
<a id="restore-clients"></a>
<a id="从-2x-迁移"></a>
<a id="恢复客户端和订阅"></a>

<details>
<summary><strong>将用户导入全新安装的 AUTO NGINX</strong></summary>

1. 将 Backup v3 备份保存到电脑。如需继续使用原链接，请保留面板域名和订阅类型。
2. [重新安装](#installation)时，在询问是否创建首个用户时选 `N`。将备份上传到 VPS。
3. 选择 **3. Backups → 4. Restore clients and subscriptions**。查看恢复报告，逐一核对用户可用的连接并测试原链接。

默认情况下，用户会获得新系统中所有兼容且已启用的本地入站连接。请在面板核对各用户的绑定关系，并重新配置路由和级联。

[重装前的准备](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#client-reinstall) · [导入用户的步骤](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/#import-clients)

</details>

[将用户迁移到 VPM →](#vps-premium-manager)

<a id="cascade"></a>
<a id="-两台服务器级联"></a>
<a id="准备工作"></a>
<a id="1-在出口服务器创建密钥"></a>
<a id="2-连接入口服务器"></a>
<a id="3-检查状态"></a>
<a id="4-断开级联"></a>
<a id="注意事项"></a>

## <img src="docs-site/assets/readme/horizon/chapter-routes.png" width="32" alt=""> 两台 VPS 级联

<p align="center">
<picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-paths-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-paths.png" width="100%" alt="Traffic to Russian sites goes directly from the entry VPS. Other eligible traffic goes through the exit VPS.">
</picture>
</p>

设备先连接入口 VPS。默认情况下，入口服务器直接访问俄罗斯网站，将其他符合级联规则的流量转发到出口 VPS。

请关闭**入口 VPS** 上的 WARP。出口 VPS 可以继续使用 WARP。

<details>
<summary><strong>连接两台服务器并验证路由</strong></summary>


确认两个 3X-UI 面板都能登录，分别备份两台服务器。在两台 VPS 上都[启动管理器](#installation-vs-update)并选择 **5. Cascade**。

1. 在出口 VPS 上选择 **1. Create key (exit server)**。复制 `vless://` 链接。持有链接即可使用该连接，请勿外泄。
2. 在入口 VPS 上选择 **2. Connect exit server (entry server)**，粘贴链接。设置期间连接可能短暂中断。
3. 在两台服务器上打开 **3. Status**。连接入口 VPS，访问应经出口服务器转发的网站，核对公网 IP。

**断开级联前**，如果使用负载均衡器，请先[从负载均衡配置中移除级联](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/balancer/)。在入口服务器选择 **4. Disable**。确认没有其他服务器使用该出口后，再在出口端停用级联。

AmneziaWG 流量不经过级联。自定义规则可能改变路由。自动故障切换需要备用出口和负载均衡器。

[配置级联](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/cascade/) · [路由设置](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/routing/) · [使用其他出口](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/import-reality/)

</details>

<a id="services"></a>

## <img src="docs-site/assets/readme/horizon/chapter-network.png" width="32" alt=""> 连接和服务

<a id="-connection-profiles"></a>
<a id="4--额外连接"></a>
<a id="41-websocket-和-trojan-grpc"></a>
<a id="44--面向-cdn-的-vless--xhttp"></a>
<a id="-连接配置"></a>
<a id="订阅"></a>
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
<summary><strong>如何选择额外的连接配置</strong></summary>

默认订阅包含 **VLESS REALITY、VLESS XHTTP 和 Hysteria2**，初次使用这三种即可。在面板中调整可用配置后，请在客户端刷新订阅。

| 可选配置 | 要求 |
| --- | --- |
| VLESS WebSocket 和 Trojan gRPC | 安装时一起启用 |
| VLESS XTLS Vision | 第三个解析到 VPS 的域名 |
| AmneziaWG 3.1 | 在面板中新建独立客户端，放行 UDP 8443 端口 |
| 用于 CDN 的 XHTTP | 先在 CDN 服务商处配置。该配置默认关闭，需要手动启用并绑定用户。 |

对于不用的预设入站连接，请在面板中**停用**，保留连接及其 Host 记录。管理器更换域名时需要用到它们。

[连接配置和 WARP](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/connections/) · [面板中可以修改的设置](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/update/#manual-changes)

</details>

<a id="cover-sites"></a>
<a id="-伪装网站与-http3"></a>
<a id="1--3x-ui-panel-domain"></a>
<a id="2--vless-reality-domain"></a>
<a id="2-️-vless-reality-domain"></a>

<details>
<summary><strong>面板和 REALITY 域名上的伪装网站</strong></summary>

直接访问域名会看到带插图和导航的多页网站。安装程序从 2,592 种文案与设计组合中为两个域名分别生成网站。

REALITY 域名通过 HTTPS 和 HTTP/3 显示相同的网站。要打开面板，请使用 **6. My server details** 中的完整地址。

Nginx 仅限制公开网页的请求频率，不影响代理连接、面板和订阅。

</details>

<a id="nodes"></a>
<a id="-通过-3x-ui-节点管理多台-vps"></a>

<details>
<summary><strong>在一个面板管理多台 VPS</strong></summary>

[将其他服务器添加为 3X-UI 节点](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/nodes/)，即可集中管理用户，把不同 VPS 的连接合并到一个订阅中。无需配置级联。

在客户端确认新连接可用后，再停用旧连接。

</details>

<a id="personal-dns"></a>
<a id="6-️-adguard-home--dns-over-https-和-dns-over-tls"></a>
<a id="个人-dns"></a>
<a id="7--adguard-home--dns-over-https"></a>
<a id="6--adguard-home--dns-over-https"></a>
<a id="61-dns-over-tls-dot"></a>

<details>
<summary><strong>使用 AdGuard Home 搭建个人 DNS</strong></summary>

安装时启用 AdGuard Home，即可在手机和电脑上过滤广告。保存管理密码和个人 DNS-over-HTTPS（DoH）地址。将地址填入设备或应用设置，请勿公开。

Android 的“私人 DNS”可以使用 DNS-over-TLS（DoT）。启用后会开放 TCP 853 端口，**知道服务器地址的任何人都能发送查询**。如果只用 DoH，请保持 DoT 关闭。

[设置 AdGuard Home](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/) · [在 Happ 中使用 DoH](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#happ-doh) · [Android 私人 DNS](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/dns/#device-dot)

</details>

<a id="telemt-web-manager"></a>
<a id="telegram-web-proxy-manager"></a>
<a id="️-telegram-web-proxy-manager"></a>

<details>
<summary><strong>设置 Telegram 代理</strong></summary>

在 Ubuntu 24.04 或 26.04 上先安装 AUTO NGINX，然后从主菜单选择 **4. Telegram Web Proxy Manager** 并确认，即可安装 [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager) 的最新稳定版。

请单独备份 Telegram 代理配置。AUTO NGINX 备份不包含这些数据。

[常规安装](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#direct-install) · [俄罗斯 VPS 使用境外出口](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/#cascade-socks)

</details>

<a id="windows-flag-emojis"></a>
<a id="️-windows-11-中的国家旗帜"></a>

<details>
<summary><strong>在 Windows 11 上显示国旗</strong></summary>

如果 Chrome、Edge 或 Brave 将国旗显示为 `FI` 或 `DE`，可以使用 [Flag Emojis Windows Installer](https://github.com/xPROMSx/flag-emojis-windows-installer)。之后可以恢复原字体。

</details>

<a id="-security"></a>
<a id="-安全性"></a>
<a id="security"></a>
<a id="3--enhanced-vps-security"></a>

## <img src="docs-site/assets/readme/horizon/chapter-security.png" width="32" alt=""> 安全与 SSH 访问

AUTO NGINX 会配置 HTTPS 和证书自动续期。你可以自行选择 SSH 登录方式。

1. [设置 SSH 密钥登录](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-keys/)。
2. 保持当前会话打开，在新的终端窗口中测试密钥登录。
3. 确认能用密钥登录后，如果不再需要密码，请[关闭密码登录](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/ssh-password/)。

<a id="technical-details"></a>
<a id="️-技术细节与兼容性"></a>
<a id="-technical-details-and-compatibility"></a>
<a id="technical-details-and-compatibility"></a>
<a id="️-technical-details-and-compatibility"></a>

<details>
<summary><strong>系统要求、端口和服务器防护</strong></summary>

- **系统。** Ubuntu 24.04、Ubuntu 26.04 或 Debian 13，amd64（x86_64）架构。
- **端口。** 基本安装需要 TCP 80、443 和 UDP 443。如果服务商限制访问，使用 AmneziaWG 时还需放行 UDP 8443，使用 DoT 时需放行 TCP 853。
- **防火墙。** 安装程序会在启用 UFW 前检查 SSH。如果无法确认仍能登录，会显示警告并保持 UFW 关闭。
- **额外防护。** 可选功能包括 Fail2ban、VPS 加密 DNS 和自动安全更新。必要的重启可能中断当前连接。

[了解 VPS 防护](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/security/)

</details>

<details>
<summary><strong>AUTO NGINX 使用指南（英文）</strong></summary>

- [首次安装和域名配置](https://xpromsx.github.io/3x-ui-auto-nginx/en/start/)
- [服务器维护](#installation-vs-update)
- [连接手机或电脑](#device-setup)
- [备份和用户迁移](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/backup/)
- [安装 Telegram 代理](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/telegram-web-proxy/)
- [迁移到 VPM](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/)
- [全部 AUTO NGINX 和 3X-UI 指南](https://xpromsx.github.io/3x-ui-auto-nginx/en/guides/)

</details>

<a id="-vps-premium-manager"></a>
<a id="vps-premium-manager"></a>

## <img src="docs-site/assets/readme/horizon/chapter-premium.png" width="32" alt=""> 从 AUTO NGINX 迁移到 VPM

**VPS PREMIUM MANAGER** 将代理和 DNS 管理整合到一个菜单中。你可以分别更新 3X-UI 和 Xray，为每位用户生成专属 Telegram 代理链接，并将所有应用备份到一个文件中。VPM 需要付费订阅。

[与 AUTO 对比](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#compare) · [在浏览器中体验](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/#demo)

<a id="transfer-to-vpm"></a>

### 如何保留原有订阅链接

在 VPM 中安装 3X-UI 时，从 AUTO NGINX 备份导入用户。到期时间和流量限制会保留。将原面板域名指向运行 VPM 的 VPS 后，用户只需刷新订阅。

[**查看用户迁移指南 →**](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#auto)

<details>
<summary><strong>迁移前需要准备什么？</strong></summary>

使用 AUTO NGINX 3.1.0 或更高版本生成的 Backup v3 备份。在当前菜单中选择 **7. VPS PREMIUM MANAGER → 1. Prepare to transfer clients from AUTO NGINX**。将备份保存到电脑。

准备一台运行 Ubuntu 24.04 或 26.04（amd64）的全新 VPS。需要公网 IPv4、域名 DNS 管理权限以及 `root` 的 SSH 登录权限。

**提前记录各用户的访问限制。** 导入后所有用户起初都能使用同一组连接。请检查绑定关系，恢复各自的限制，并重新配置级联和自定义路由。

无法将备份中的用户导入已安装的面板。如果有第二台 VPS，可以[在更改 DNS 前验证备份](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/transfer/#check)。在原 VPS 上重装 Ubuntu 会清空数据，请先将备份和所需文件保存到电脑。

</details>

<a id="️-支持开发"></a>
<a id="-support-development"></a>
<a id="support-development"></a>
<a id="️-support-development"></a>

<p align="center">
<a href="https://xpromsx.github.io/3x-ui-auto-nginx/en/support/"><picture>
  <source media="(max-width: 680px)" srcset="docs-site/assets/readme/horizon/en-sail-mobile.png" />
  <img src="docs-site/assets/readme/horizon/en-sail.png" width="100%" alt="Support the project. Ways to donate">
</picture></a>
</p>

你的捐助将用于租用测试服务器，帮助我们在发布前验证新版本。

- **俄罗斯境内**可通过 [CloudTips](https://pay.cloudtips.ru/p/9f240c8b) 使用 SBP、Mir 卡或银行应用。
- **其他地区**可通过 [Tribute](https://web.tribute.tg/d/S0p) 使用银行卡。
- **加密货币**支持 [USDT、USDC、GRAM 和 Bitcoin](docs/SUPPORT_ZH_CN.md#cryptocurrency)。

你也可以[在 GitHub 上给项目加星](https://github.com/xPROMSx/3x-ui-auto-nginx)、分享项目或[报告问题](https://github.com/xPROMSx/3x-ui-auto-nginx/issues)。

<a id="-credits--origins"></a>
<a id="-致谢与项目来源"></a>
<a id="credits--origins"></a>

<details>
<summary><strong>作者与许可</strong></summary>

AUTO NGINX 基于 [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro) 独立开发，源自 [mozaroc/x-ui-pro](https://github.com/mozaroc/x-ui-pro) 和最初的 [GFW4Fun/x-ui-pro](https://github.com/GFW4Fun/x-ui-pro)。

面板本身来自 [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui)。第三方组件的权利及其现有许可仍归原作者所有。

xPROMSx 贡献者原创的开发内容和修改部分以 [GNU GPL-3.0-only](LICENSE) 授权。Copyright (C) 2026 xPROMSx contributors. 此许可仅适用于贡献者有权授权的内容，不会自动为继承代码重新授权，也不意味着整个仓库均采用 GPL。许可范围及第三方组件声明详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

**如果你想使用我们的代码。** 只是安装和使用本项目，无需额外操作，项目仍然免费。如果你发布自己的版本，或把我们的代码用于其他项目，请在 README 中保留 `© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx` 署名；如果你的项目有交互式安装程序，也要在启动界面或主菜单中显示这行署名。请明确说明你的版本经过修改，不要把我们的工作说成自己的。完整条款见 [docs/NOTICE.md](docs/NOTICE.md)。

如需传播、翻译或改编我们的文章，请阅读 [项目资料使用条款](https://xpromsx.github.io/3x-ui-auto-nginx/en/terms/).

</details>

---

<div align="center">

[安装](#installation) · [维护](#installation-vs-update) · [文档](https://xpromsx.github.io/3x-ui-auto-nginx/en/) · [版本发布](https://github.com/xPROMSx/3x-ui-auto-nginx/releases) · [问题反馈](https://github.com/xPROMSx/3x-ui-auto-nginx/issues) · [返回顶部](#3x-ui-auto-nginx)

</div>
