---
title: "VPS in Russia: Beget and HSVDS"
description: "Why I use Beget in Moscow and when to choose a lower-cost VPS from HSVDS. Compare billing options and pick a server for your proxy or cascade."
hide:
  - tags
  - toc
tags:
  - VPS
---

# VPS in Russia {#vps-in-russia-beget}

<div class="vps-picker" markdown>

<div markdown="span" class="vps-bar">
<vps-tabs aria-label="Hosting provider">
  <a id="beget-vps" href="#beget-vps" target="_self" aria-controls="beget-vps-panel"><span aria-hidden="true">:lucide-star:</span><strong>Beget</strong><small>My pick</small></a>
  <a id="hsvds" href="#hsvds" target="_self" aria-controls="hsvds-panel"><span aria-hidden="true">:lucide-wallet:</span><strong>HSVDS</strong><small>From ₽205.92/mo</small></a>
</vps-tabs>
</div>

<section class="vps-offer" id="beget-vps-panel" aria-labelledby="why-i-recommend-beget" markdown>

## Why I recommend Beget {#why-i-recommend-beget}

I chose **Beget** for my VPS in Moscow. I particularly like the performance of AMD EPYC processors and the stable connections to servers abroad. My VPS consistently reaches 1 Gbps over IPv6.

[Choose a Beget VPS](https://beget.com/p9016959/vps){ .md-button .md-button--primary target="_blank" rel="noopener noreferrer sponsored" }

<small>Signing up through my referral link supports the project at no extra cost to you.</small>

<div class="grid cards landing-two-columns" markdown>

-   :material-cpu-64-bit:{ .lg .middle } **AMD EPYC 9654 and NVMe**

    In my experience, one virtual EPYC core can outperform four older Intel Xeon cores on a budget VPS.

-   :material-speedometer:{ .lg .middle } **Up to 1 Gbps**

    In my tests, connections to European servers stayed consistently fast. That matters when you use two servers in a cascade.

-   :material-clock-outline:{ .lg .middle } **Hourly billing**

    Rent a VPS for a few hours to test the connection to your server abroad without paying for a full month.

-   :material-lightning-bolt-outline:{ .lg .middle } **Quick reinstalls**

    You can deploy a new VPS or reinstall Ubuntu from scratch in just a few minutes.

</div>

## Which VPS to choose {#which-vps-to-choose}

For light use, start with the configuration below. For many connections or multiple apps, allow extra RAM and disk space.

| Setting | Recommendation |
|---|---|
| Location | Moscow, Russia |
| CPU | 1 vCPU |
| RAM | 1 GB |
| Storage | 10 GB NVMe |
| Operating system | A clean Ubuntu 24.04 LTS or 26.04 LTS installation (amd64, subject to image availability) |
| Network | Public IPv4 |

Before ordering, check availability in Moscow and the total price including a public IPv4 address.

[Beget's Moscow location](https://beget.com/p9016959/ru/news/2025/novaya-lokaciya-moskva-v-beget){ target="_blank" rel="noopener noreferrer sponsored" }, [network speed](https://beget.com/p9016959/ru/news/2026/beget-recovery){ target="_blank" rel="noopener noreferrer sponsored" }, [hourly billing](https://beget.com/p9016959/ru/kb/manual/virtual-servers){ target="_blank" rel="noopener noreferrer sponsored" } (in Russian).

</section>

<section class="vps-offer" id="hsvds-panel" aria-labelledby="hsvds-budget" markdown>

## A budget VPS from HSVDS {#hsvds-budget}

For a cascade, you can use the basic HSVDS plan in Moscow as your entry server. The price includes a public IPv4 address and unlimited traffic.

<div class="vps-bonus" markdown>

**20% bonus on your first deposit**

Sign up through my referral link. For example, make a first deposit of ₽500 and HSVDS will credit ₽600 to your account.

[Sign up for HSVDS](https://hsvds.ru/signup/?refid=20250713-2415361-221){ .md-button .md-button--primary target="_blank" rel="noopener noreferrer sponsored" }

<small>New customers only. The project also earns a referral commission. <a href="https://hsvds.ru/referral/?refid=20250713-2415361-221" target="_blank" rel="noopener noreferrer sponsored">Bonus terms (in Russian)</a></small>

</div>

## What's included {#hsvds-plan}

| Setting | gen2.VDS.1.1.10 |
|---|---|
| Price | **₽205.92 per month** |
| CPU | 1 Intel Xeon Gold vCPU |
| RAM | 1 GB |
| Storage | 10 GB SSD |
| Network | Public IPv4 and unlimited traffic |

Billing is daily. If you create and delete the server on the same day, you'll pay for a full day.

I tested this configuration as the entry server in a cascade. Even with 3X-UI AUTO NGINX, AdGuard Home, and Telegram Web Proxy Manager running together, I still had RAM to spare.

If you plan to store backups on the server or keep detailed logs, I'd choose 2 GB of RAM and 20 GB of storage.

Choose a clean Ubuntu 24.04 LTS or 26.04 LTS image for amd64, depending on availability. Check [HSVDS pricing](https://hsvds.ru/rates/?refid=20250713-2415361-221){ target="_blank" rel="noopener noreferrer sponsored" } before paying.

</section>

</div>

Once your VPS is ready, follow the [VPS and domain preparation guide](../guides/vps-domain.md).

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/beget/](https://xpromsx.github.io/3x-ui-auto-nginx/en/beget/)

    [Terms of use for project materials](../terms.md)
