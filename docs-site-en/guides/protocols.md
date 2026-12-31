---
title: "VLESS REALITY vs. XHTTP vs. Hysteria2: which should you choose?"
description: "Compare VLESS REALITY, XHTTP and Hysteria2 for bypassing censorship, including traffic camouflage, performance and how 3X-UI AUTO NGINX implements each connection."
tags:
  - VPS
hide:
  - tags
---

# VLESS REALITY, XHTTP or Hysteria2: which should you choose and why?

The technology used to circumvent internet censorship never stands still. As new traffic analysis techniques emerge, Xray developers refine existing protocols and introduce new transports.

When developing 3X-UI AUTO NGINX, we follow changes to Xray-core, study new technologies, run experiments and evaluate different server architectures.

## Our approach to configuring Xray

Enabling more features does not necessarily mean a proxy server is better configured. For example, adding another layer of encryption to an already encrypted connection without considering its benefits and overhead can be unnecessary.

We take a different approach: every feature should serve a practical purpose.

When choosing a configuration, we consider both resilience to censorship and the performance of client devices. We aim to avoid unnecessary CPU load so that phones can conserve battery power, home routers can deliver high throughput and servers can make efficient use of their resources.

We introduce new technologies where they make a meaningful difference. For instance, additional VLESS Encryption is enabled on our dedicated CDN profile, where it serves a specific purpose.

The result is a configuration that offers three primary connections out of the box: VLESS REALITY, VLESS XHTTP and Hysteria2.

Let's look at how they differ, how our project implements them and which connection to choose.

## At a glance

| Feature | VLESS REALITY | VLESS XHTTP | Hysteria2 |
| --- | --- | --- | --- |
| Transport | TCP | HTTP/2 over TCP | QUIC over UDP |
| Public port | 443 | 443 | 443 |
| Connection security | REALITY | TLS | TLS |
| Traffic camouflage | HTTPS | HTTP traffic | HTTP/3 |
| CDN support | — | Optional profile | — |
| Self-hosted cover website | Yes | Yes | Yes |
| Ready after installation | Yes | Yes | Yes |

This table describes the configuration provided by 3X-UI AUTO NGINX.

## VLESS REALITY: a proven foundation

REALITY is a transport security technology developed by Project X that uses characteristics of a conventional HTTPS website's TLS handshake.

It combines high performance with the ability to make proxy connections resemble web traffic.

### Why we use REALITY

- Good performance.
- Broad client compatibility.
- Uses the standard TCP/443 port.
- Handles ordinary HTTPS requests.
- Works on networks that restrict UDP.

### How 3X-UI AUTO NGINX implements REALITY

Many REALITY configurations use a third-party website as their target.

We take a different approach: a cover website hosted directly on your own VPS.

The installer automatically generates a fully functional, multi-page website with its own design, text, illustrations and navigation. The generator provides at least 2,592 combinations of design and content.

This gives you control over the target website without relying on the availability of an external web resource.

nginx accepts incoming TCP connections and routes them to the appropriate internal services. REALITY itself is handled by Xray-core.

### What visitors see

Open the REALITY domain in a regular browser and you will see a working HTTPS website with a valid certificate.

Connect using a compatible client app, and the same server carries your proxy traffic.

**When to choose REALITY:** for everyday use and as the first connection to try on a new server.

## VLESS XHTTP: a modern HTTP transport

XHTTP is a versatile Xray transport. It uses HTTP requests to transfer data and gives developers considerable flexibility in how network connections are handled.

Rather than relying on a separate specialized transport, XHTTP can use existing web infrastructure.

### Why we chose XHTTP

- HTTP/2 support.
- Streaming data transfer in both directions.
- Integration with nginx.
- Random padding in HTTP requests.
- Flexible connection management.
- CDN compatibility.

We follow the development of XHTTP and evaluate new modes as they become available.

### How 3X-UI AUTO NGINX implements XHTTP

Our primary XHTTP connection uses stream-up by default.

In this mode, upload and download data are streamed through separate HTTP requests. It works well with HTTP/2 and the capabilities of nginx.

nginx terminates the encrypted HTTPS connection and forwards requests to Xray over a Unix socket.

A Unix socket lets two programs on the same server communicate without using an additional TCP port.

As a result, a single domain serves several purposes:

- A fully functional cover website.
- The 3x-ui management panel.
- HTTPS client subscriptions.
- The VLESS XHTTP proxy connection.

### XHTTP operating modes

Xray supports several XHTTP modes:

| Mode | How it works |
| --- | --- |
| stream-up | Separate streams for uploading and downloading data. |
| stream-one | Upload and download within a single bidirectional HTTP request. |
| packet-up | Upload through separate HTTP requests, compatible with various CDNs. |

We use stream-up as the default while leaving room for advanced users to experiment.

If needed, you can try stream-one in a compatible client app without changing Xray's server configuration. If it does not work well with your connection, switch back to stream-up.

For packet-up, we provide a separate optional connection profile.

### What visitors see

The server hosts an ordinary HTTPS website with HTTP/2 support.

Browsers receive website content, while client apps use the configured Xray HTTP transport.

The installer sets up all of this automatically.

### XHTTP through a CDN

For more advanced use cases, we provide an optional XHTTP profile using packet-up.

We chose this mode because it works with a broad range of intermediary HTTP servers and content delivery networks (CDNs).

With a CDN, your client connects to the CDN provider's infrastructure, which forwards requests to your VPS.

On new installations, this profile also enables additional VLESS Encryption based on ML-KEM-768, a modern post-quantum cryptographic algorithm.

It adds a cryptographic layer between the client and Xray when an intermediary terminates HTTPS.

The installer prepares the profile, while you configure the CDN provider separately. Your client core must support VLESS Encryption.

**When to choose XHTTP:** for everyday use, as an alternative to REALITY or when setting up a CDN-based connection.

## Hysteria2: an alternative transport based on QUIC

Hysteria2 uses QUIC, a modern UDP-based transport that also underpins HTTP/3.

QUIC is widely used by major web services, CDNs and modern browsers.

Its characteristics make Hysteria2 an interesting option on networks with high latency and packet loss.

### Why we added Hysteria2

REALITY and our standard XHTTP profile use TCP. Hysteria2 provides a fundamentally different way to transfer data over UDP.

This lets a single server offer connections with different network characteristics.

Key benefits:

- Potentially high throughput.
- Effective operation in challenging network conditions.
- QUIC and TLS.
- Independence from the TCP transport used by the other primary connections.

### How 3X-UI AUTO NGINX implements Hysteria2

We use Xray's native Hysteria2 implementation.

It listens on UDP/443, while nginx handles TCP/443. These transports can operate simultaneously despite using the same port number.

While developing this architecture, we specifically investigated how the server responds to ordinary HTTP/3 requests.

We compared different cover website implementations, HTTP headers, page content, error handling, redirects and access to internal services.

The resulting configuration allows Hysteria2 to serve the same fully functional cover website as REALITY.

### What visitors see

An ordinary HTTPS request over TCP returns the REALITY cover website.

An ordinary HTTP/3 request over UDP returns the same website under the same domain and certificate.

The management panel and subscriptions are not exposed through the public HTTP/3 cover website.

**When to choose Hysteria2:** for mobile networks, high-latency connections and as an alternative to TCP-based connections.

## How the server fits together

Instead of deploying separate servers for each connection, we combine these technologies in a single nginx and Xray architecture.

One VPS provides:

- REALITY over TCP/443.
- XHTTP over HTTPS through nginx.
- Hysteria2 over UDP/443.
- Fully functional cover websites.
- The 3x-ui management panel and client subscriptions.
- Automatic HTTPS certificate renewal.

The primary connections can be enabled and disabled independently.

On new installations, the REALITY cover website remains available even when the REALITY proxy connection is disabled.

This architecture makes efficient use of VPS resources and lets you manage every connection from one panel.

## Which connection should you choose?

| Situation | Suggested connection |
| --- | --- |
| First installation | REALITY |
| Fast home internet | REALITY or XHTTP |
| Mobile internet | Hysteria2 or XHTTP |
| High latency and packet loss | Hysteria2 |
| UDP restrictions | REALITY or XHTTP |
| CDN-based connection | XHTTP for CDN |

We recommend trying all three connections on your own device. Even two users on the same mobile carrier may see different results.

When comparing them, look beyond peak download speed. Consider connection stability, upload speed, video playback and how quickly websites load.

## How we develop and test the project

When selecting technologies, we study Xray-core documentation and developer discussions, evaluate new component versions and experiment with different configurations.

We measure performance on test servers, study transport behavior and take user feedback into account.

We also invest in automated testing with real Xray, nginx and client software.

For example, our connection-independence tests cover all eight combinations of enabled and disabled REALITY, XHTTP and Hysteria2 connections. They verify client connectivity, cover websites and the persistence of settings after restarts.

Full installations, backups, restores and domain changes are tested as well.

The source code, engineering decisions, change history and automated test results are publicly available on GitHub.

If you would like to explore the project's architecture in more depth:

- [3X-UI AUTO NGINX architecture](https://github.com/xPROMSx/3x-ui-auto-nginx/blob/main/docs/ARCHITECTURE.md){ target="_blank" rel="noopener noreferrer" }.
- [Hysteria2 HTTP/3 cover website research](https://github.com/xPROMSx/3x-ui-auto-nginx/blob/main/docs/HYSTERIA_COVER.md){ target="_blank" rel="noopener noreferrer" }.
- [Independence of the primary connections](https://github.com/xPROMSx/3x-ui-auto-nginx/blob/main/docs/HYSTERIA_INDEPENDENCE.md){ target="_blank" rel="noopener noreferrer" }.

## One server, multiple connections

The main benefit of this approach is flexibility.

You do not need to decide on a transport before installation, configure nginx manually or rent a separate VPS for each protocol.

Simply install 3X-UI AUTO NGINX, create a client and import its personal subscription into a compatible app.

All three primary connections will be ready to use.

[Set up your own server](../start.md){ .md-button .md-button--primary }
[Project on GitHub](https://github.com/xPROMSx/3x-ui-auto-nginx){ .md-button target="_blank" rel="noopener noreferrer" }

If REALITY Vision and XHTTP are all you need and you do not want a web panel, take a look at [XRAY AUTO LITE](xray-auto-lite.md), our separate lightweight project with a different feature set.

## Further reading

- [Best Xray clients for Windows, Android, iOS and macOS](clients.md).
- [Connections, nginx and cascade](connections.md).
- [Cascade across two VPS instances](cascade.md).
- [Official REALITY documentation](https://xtls.github.io/en/config/transports/reality.html){ target="_blank" rel="noopener noreferrer" }.
- [XHTTP explained by the Xray developers](https://github.com/XTLS/Xray-core/discussions/4113){ target="_blank" rel="noopener noreferrer" }.
- [Xray Hysteria documentation](https://xtls.github.io/en/config/transports/hysteria.html){ target="_blank" rel="noopener noreferrer" }.

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/guides/protocols/](https://xpromsx.github.io/3x-ui-auto-nginx/guides/protocols/)

    [Terms of use for project materials](../terms.md)
