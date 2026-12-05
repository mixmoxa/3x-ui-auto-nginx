---
title: "Best Xray clients for Windows, Android, iOS and macOS"
description: "Choose a client for VLESS REALITY, XHTTP and Hysteria2. Compare Happ, v2rayN, v2rayNG, INCY, Streisand, Shadowrocket, PassWall2 and XKeen."
---

# Best Xray clients for Windows, Android, iOS and macOS

Once you have set up your own proxy server, you need an app to connect to it. Your choice affects ease of use, performance, connection stability, battery life and access to modern Xray features.

This guide covers desktop and mobile apps as well as solutions for home routers. We will explain what each offers and help you choose the right client.

## Why an up-to-date client matters

Xray-core is actively developed. Its developers continue to refine REALITY, XHTTP, Hysteria2, cryptographic algorithms and traffic handling.

Not all client apps receive new features at the same time, however.

An app may support VLESS REALITY, for example, while using an older core that lacks certain XHTTP or VLESS Encryption features.

When developing 3X-UI AUTO NGINX, we consider both what the server can do and which technologies are available on users' devices.

We follow updates to Xray-core and client apps, test compatibility, run experiments and measure performance.

Our goal is to make modern technologies accessible without requiring users to understand every Xray configuration option.

## Which app should you choose?

| Platform | Our first choice | Alternatives |
| --- | --- | --- |
| Windows | Happ | v2rayN |
| Android | Happ | v2rayNG, INCY |
| iOS and iPadOS | Happ | INCY, Streisand, Shadowrocket |
| macOS | Happ | v2rayN, INCY |
| Linux | v2rayN | Happ |
| OpenWrt | PassWall2 | PassWall |
| Keenetic / Netcraze | XKeen | — |

If you are new to running your own proxy server, we recommend starting with Happ.

## Happ: a versatile Xray client

Happ is a modern cross-platform app built on Xray-core. It is suitable for beginners and experienced users alike.

It is our primary desktop and mobile client for developing and testing 3X-UI AUTO NGINX.

### Supported platforms

- Windows.
- Android.
- iOS and iPadOS.
- macOS.
- Linux.
- Android TV and Apple TV.

### Key benefits

- VLESS REALITY, XHTTP and Hysteria2 support.
- Easy subscription management.
- Flexible traffic routing.
- Encrypted DNS support.
- Xray configuration import.
- A modern interface.
- Free to use.

One particularly convenient feature is that you can use the same family of apps and the same subscription link on both your computer and your phone.

### Why we recommend Happ

We use Happ to test our project on Windows, Android, iOS and macOS.

This lets us evaluate connections across different operating systems and network conditions.

Happ also works well with optional project features. For example, you can configure your own encrypted DNS in the app using AdGuard Home, which is available through the 3X-UI AUTO NGINX manager.

[Download Happ](https://happ.info/){ .md-button .md-button--primary target="_blank" rel="noopener noreferrer" }

## v2rayN: a flexible desktop client

v2rayN is one of the best-known open-source projects in the Xray ecosystem.

It is available for Windows, macOS and Linux and supports several network cores, including Xray and sing-box.

### Key benefits

- Detailed connection settings.
- A choice of network cores.
- Multiple subscription management.
- Customizable routing.
- System proxy and TUN modes.
- Open-source code.

TUN uses a virtual network interface to route traffic through the proxy, including traffic from apps that do not use the system proxy.

We also use v2rayN on Windows when testing server configurations and Xray settings.

It is particularly useful when exploring new transports, analyzing connections and checking compatibility.

If you want more control over your desktop connection settings, v2rayN is an excellent choice.

[Download v2rayN](https://github.com/2dust/v2rayN/releases){ .md-button .md-button--primary target="_blank" rel="noopener noreferrer" }

## v2rayNG: an open-source Android client

v2rayNG is a popular Android app from the developer behind v2rayN.

It uses Xray-core and gives you detailed control over connection settings on your phone.

### Key benefits

- Open-source code.
- Support for modern Xray protocols.
- Subscription management.
- Connection import via links and QR codes.
- Per-app routing.
- Detailed connection settings.

v2rayNG is a good choice for Android users who prefer open-source software and want to manage their own settings.

[Download v2rayNG](https://github.com/2dust/v2rayNG/releases){ .md-button .md-button--primary target="_blank" rel="noopener noreferrer" }

## Alternative clients for iOS

The apps available on your iPhone or iPad may depend on your Apple Account region. Some clients are unavailable in certain regional App Stores.

Besides Happ, the following apps are worth considering.

### INCY

A modern cross-platform client built on Xray-core.

It supports VLESS REALITY, Hysteria2, subscriptions, flexible routing and Xray configuration import. Check the current client version for XHTTP support.

It is a good alternative to Happ if you want a user-friendly interface and modern connection options. The developers currently describe the separate desktop client as pre-alpha.

[Download INCY](https://github.com/INCY-DEV/incy-platforms){ target="_blank" rel="noopener noreferrer" }

### Streisand

An iPhone and iPad client with support for various proxy protocols, custom DNS and routing rules.

It supports VLESS REALITY and Hysteria2.

[Download Streisand](https://apps.apple.com/app/streisand/id6450534064){ target="_blank" rel="noopener noreferrer" }

### Shadowrocket

A popular paid app for Apple devices with extensive traffic management features.

It supports a wide range of protocols, flexible routing rules, encrypted DNS and connection diagnostics.

Shadowrocket has its own networking implementation, so compatibility with new Xray features should be evaluated separately.

[Download Shadowrocket](https://apps.apple.com/app/shadowrocket/id932747118){ target="_blank" rel="noopener noreferrer" }

## Connect through your home router

Running Xray directly on a router lets you provide proxy connections to your entire home network.

This is especially useful for smart TVs, game consoles and other devices that cannot run a full Xray client.

You do not have to send all internet traffic through the proxy. Modern router solutions let you select particular websites, apps and devices.

### PassWall2 for OpenWrt

PassWall2 is a proxy management solution for routers running OpenWrt.

It supports Xray, sing-box and other network cores.

Key features:

- Transparent proxying for the home network.
- Subscription management.
- Split routing.
- Per-device rules.
- DNS management.
- Load balancing and failover.

We use PassWall2 when testing our project on OpenWrt, evaluating connectivity and performance in a home network.

[PassWall2 on GitHub](https://github.com/Openwrt-Passwall/openwrt-passwall2){ target="_blank" rel="noopener noreferrer" }

### XKeen for Keenetic and Netcraze

XKeen provides transparent proxying on compatible Keenetic and Netcraze routers with Entware installed.

With Xray, you can define your own routing rules and use connections provided by 3X-UI AUTO NGINX.

XKeen is another solution we use when testing the project on routers.

[XKeen on GitHub](https://github.com/jameszeroX/XKeen){ target="_blank" rel="noopener noreferrer" }

## Why performance matters especially on routers

Home routers typically have much less CPU power than modern computers and VPS instances.

Extra encryption, complex traffic processing chains and suboptimal settings can substantially affect throughput.

On phones, unnecessary computation can also increase battery consumption.

That is why, when developing 3X-UI AUTO NGINX, we aim to provide the required connection security without putting unnecessary load on client devices.

For example, additional VLESS Encryption is used in our dedicated XHTTP profile for CDN use, where it serves a specific purpose. It is not enabled indiscriminately on every connection.

Read more about the architecture and transport choices in [VLESS REALITY, XHTTP or Hysteria2: which should you choose and why?](protocols.md).

## How to connect to your own server

After installing 3X-UI AUTO NGINX, you do not need to enter REALITY keys, XHTTP parameters or other connection settings manually.

The 3x-ui panel provides a personal HTTPS subscription link.

For most client apps, you only need to:

1. Create a client in the 3x-ui panel.
2. Copy the client's subscription link.
3. Add the subscription to your app.
4. Refresh the list of connections.
5. Select the connection you want to use.

Instead of a single profile, you get several preconfigured connection options and can switch between them freely.

When server settings change, the client app can retrieve the updated settings by refreshing the subscription.

!!! tip "One subscription for multiple servers"
    If you have multiple VPS instances, you can combine their connections in a single client subscription using 3x-ui's node system.

    [How to add a second VPS as a node](nodes.md).

!!! warning "Keep your subscription link private"
    A personal subscription contains the credentials needed to connect to your server. Do not publish it or share it with unauthorized people.

## What are RAW, JSON and Mihomo?

Different client apps use different configuration formats.

3X-UI AUTO NGINX supports several subscription formats through the native features of 3x-ui.

| Format | Purpose |
| --- | --- |
| RAW | Standard subscription containing connection links. |
| JSON | Xray configurations with additional settings. |
| Mihomo / Clash | Configurations for compatible Mihomo-based clients. |

A standard subscription is usually sufficient to get started. More advanced formats are useful for custom routing, failover and specialized client apps.

## How we test client connections

When developing 3X-UI AUTO NGINX, we test more than the server itself.

For hands-on testing, we use:

- Happ on Windows, Android, iOS and macOS.
- v2rayN on Windows.
- PassWall2 on OpenWrt routers.
- XKeen on compatible home routers.

We check server connectivity, subscription imports, data transfer and transport behavior.

We run performance experiments and consider the characteristics of different networks and client devices.

These hands-on tests are complemented by automated tests using real Xray, nginx and Mihomo software.

This helps us identify compatibility issues and evaluate new technologies before introducing them into the project's stable configuration.

## Which client is right for you?

We recommend Happ as the starting point for most users.

If you need more control over your desktop settings, try v2rayN. On Android, v2rayNG is an excellent alternative.

For your entire home network, consider PassWall2 or XKeen depending on your router model and operating system.

Keep your client apps up to date: many Xray improvements become available only after the underlying core is updated.

## Set up your own proxy server

3X-UI AUTO NGINX automatically installs and configures a server based on Xray, nginx and the 3x-ui panel.

You get ready-to-use VLESS REALITY, XHTTP and Hysteria2 connections, personal subscriptions, fully functional cover websites and automatic certificate renewal.

Manage your own server, choose the apps that work for you and use modern Xray features without relying on a particular VPN service.

[Set up your own server](../start.md){ .md-button .md-button--primary }
[Project on GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx){ .md-button target="_blank" rel="noopener noreferrer" }

If you only need REALITY Vision and XHTTP and do not want a web panel, [XRAY AUTO LITE](xray-auto-lite.md) also provides individual subscriptions for compatible clients.

## Further reading

- [VLESS REALITY, XHTTP or Hysteria2: which should you choose and why?](protocols.md).
- [Connections, nginx and cascade](connections.md).
- [Traffic routing](routing.md).
- [Personal DNS with AdGuard Home](dns.md).
- [Xray's official GUI client list](https://github.com/XTLS/Xray-core#gui-clients){ target="_blank" rel="noopener noreferrer" }.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/guides/clients/](https://xpromsx.github.io/3x-ui-auto-nginx/guides/clients/)

    [Terms of use for project materials](../terms.md)
