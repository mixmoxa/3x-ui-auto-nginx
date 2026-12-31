---
title: "Prepare your VPS and domain"
description: "Choose a VPS, register one domain, create subdomains, point DNS records to your server, and connect over SSH."
tags:
  - VPS
hide:
  - tags
---

# Prepare your VPS and domain

Before installing VPS PREMIUM MANAGER or one of the standalone xPROMSx projects, prepare a server and a domain name. This guide explains what to choose when ordering a VPS, how to create subdomains, and how to point them to your server.

## 1. Choose and order a VPS

A VPS (virtual private server) is a virtual server you rent from a hosting provider. Your apps will run on it, and you can manage it remotely from your computer or phone.

<div class="vps-suggestion" markdown="span">
  <a class="vps-choice" href="../beget/index.md">
    <span class="vps-rack" aria-hidden="true"><i></i><i></i><i></i></span>
    <span class="vps-choice-copy"><strong>VPS in Russia</strong><small>I chose Beget for my server in Moscow. For a lower price, consider HSVDS.</small></span>
    <span class="vps-choice-action">Compare VPS plans<span aria-hidden="true">→</span></span>
  </a>
</div>

For VPS PREMIUM MANAGER, choose:

| Setting | What to select |
|---|---|
| Server type | A VPS with full system access |
| Operating system | Ubuntu 24.04 LTS or Ubuntu 26.04 LTS |
| Architecture | amd64 (x86_64) |
| Network address | Public IPv4 |
| Access | SSH access with the ability to obtain root privileges. |

You need a clean Ubuntu installation with no third-party control panels or proxy apps already installed. Do not order shared web hosting or a preconfigured server with apps you do not need.

Check whether a public IPv4 address is included in the plan or available as an add-on. Your provider will give you the SSH connection details after the VPS is created.

If you plan to use a standalone project, check its installation guide for supported operating systems. Some projects support additional options.

## 2. Register one domain name

A domain name lets people reach your server through an easy-to-remember address instead of an IP address. For example:

`example.com`

You can register a domain with any provider available in your region that lets you manage DNS records.

### How many domains do you need?

**One registered domain is enough.** You do not need to buy a separate domain for every app.

You can create subdomains under the domain you own. For example, if you register `example.com`, you can use:

- `panel.example.com`
- `tg.example.com`
- `app.example.com`

These are just examples. The subdomains you need depend on the apps you choose. You do not register or pay for each subdomain separately. Create them in your domain's DNS settings.

### How many subdomains do you need?

**For VPM**, count the names needed by each app. Use two for 3X-UI or one or two for XRAY. Add one each for Telegram Proxy and AdGuard Home if you plan to install them. For example, XRAY with REALITY and Telegram Proxy can use `proxy.example.com` and `tg.example.com`. [Examples for each app](../premium/guide/setup.md#choose-apps).

**For the standalone free projects**

| What you're installing | Subdomains needed |
|---|---:|
| 3X-UI AUTO NGINX | 2 |
| XRAY AUTO LITE | 1 or 2 |
| Telegram Web Proxy Manager | 1 |
| AUTO NGINX + Telegram Web Proxy Manager | 3 |
| XRAY AUTO LITE + Telegram Web Proxy Manager | 2 or 3 |

One registered domain is enough in every case. The additional addresses are subdomains of that domain. XRAY AUTO LITE needs one subdomain if you choose a single connection option, or two if you use both.

## 3. Point your subdomains to the VPS

After ordering the VPS and registering your domain, connect them using DNS records.

You can usually manage DNS in your domain registrar's account. If you have delegated your domain's DNS to Cloudflare, create the records in the Cloudflare dashboard instead.

### Create A records {#create-a-records}

An A record maps a domain name to your server's IPv4 address.

Your hosting provider will give you a public IPv4 address. In the example below, replace the value with your VPS's actual IP.

| Type | Name | Value |
|---|---|---|
| A | panel | Your VPS IP |
| A | app | Your VPS IP |
| A | tg | Your VPS IP |

Create only the records required by the apps you plan to use. In the Name field, you can usually enter just the subdomain label, such as `panel`. If your DNS provider requires the full name, enter `panel.example.com`.

All subdomains under one domain can point to the same VPS IP address. That is normal.

**If you use Cloudflare**, select **DNS only** (gray cloud) for records that point directly to your VPS. Do not enable the orange-cloud proxy unless the instructions for a specific app say otherwise.

If your VPS only has IPv4, you do not need to create AAAA records. If your server has a configured public IPv6 address and you plan to use it, the AAAA record must point to that same server.

After saving the records, give DNS some time to update.

### Check your DNS records

On Windows, open PowerShell and run:

```powershell
nslookup panel.example.com
```

Replace `panel.example.com` with your own subdomain. The result should show your VPS's IPv4 address. Repeat the check for your other subdomains.

## 4. Connect to your VPS {#4-connect-to-your-vps}

After creating the server, your hosting provider will give you:

- The VPS IP address.
- A username.
- A password or SSH key.
- The SSH port, usually 22.

On Windows, you can connect through PowerShell. For example:

```powershell
ssh root@YOUR_VPS_IP
```

Replace the example with your server's IP address. If your provider gave you the `ubuntu` username, connect with that account:

```powershell
ssh ubuntu@YOUR_VPS_IP
```

If you connected as a regular user with sudo privileges, run this command on the VPS to get root access:

```bash
sudo -i
```

If you connected directly as `root`, you do not need to run this command.

If you prefer a graphical app, use Termius. Our [SSH key guide](ssh-keys.md) explains how to connect with Termius or PowerShell, create a key, and verify access to your server.

## 5. Check your setup

Before installing, make sure you have:

- A VPS with a supported operating system.
- A public IPv4 address.
- SSH access to the server.
- One registered domain name.
- Access to its DNS settings.
- A records for the subdomains you need, pointing to your VPS.

You do not need to buy separate web hosting or HTTPS certificates for a standard installation.

## 6. Choose what to install next

Your VPS and domain are ready. You can now install the project you want.

**VPS PREMIUM MANAGER**

Choose 3X-UI or XRAY and add Telegram Proxy and private DNS. Manage clients and update apps in one menu. Installation requires a subscription.

[Install and activate VPM](../premium/guide/setup.md#activate) · [Interactive demo](../premium/index.md#demo).

**3X-UI AUTO NGINX**

A proxy server with the 3X-UI web panel and management tools.

[3X-UI AUTO NGINX getting started guide](../start.md).

**XRAY AUTO LITE**

A proxy server built on Xray and Nginx, without a web panel.

[Install and configure XRAY AUTO LITE](xray-auto-lite.md).

**Telegram Web Proxy Manager**

Your own Telegram WEB proxy powered by Telemt.

[Install a Telegram WEB proxy](telegram-web-proxy.md).

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/guides/vps-domain/](https://xpromsx.github.io/3x-ui-auto-nginx/guides/vps-domain/)

    [Terms of use for project materials](../terms.md)
