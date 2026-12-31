---
title: "Backup, restore, and migration"
description: "Save a VPM backup, restore apps, or move them to another VPS. Learn when to transfer just your 3X-UI clients."
tags:
  - VPM
hide:
  - tags
---

# Backup, restore, and migration {.vpm-guide}

[VPM guide](index.md) · [Premium overview](../index.md)

- [Transfer just 3X-UI clients from AUTO NGINX or VPM](transfer.md)
- [Create and download a backup](#create)
- [Restore apps on the same VPS](#restore)
- [Move apps to a new VPS with a different IP](#migrate)

**Full restore requires your own VPM 2.x backup.** It contains the installed apps, settings, clients, data, and certificates. Recent backups also include the inbound IPv6 mode. This is an app backup, not an OS image. VPM 1.x and free project archives cannot restore the full setup.

<a id="versions"></a>

**Check the version before moving.** A backup from 2.9.2 requires VPM 2.9.2 or later on the destination. [Update VPM](updates.md#manager) before creating a new backup and on the destination server. VPM 2.9.2 can also restore valid backups from VPM 2.0 onward.

The backup includes the current website files. For Telegram Proxy it also preserves profiles, keys, access settings, limits, and saved quota usage. After restoring, check the [client cards](telegram.md#clients). If the archive contains older sites, [update them without reinstalling](updates.md#sites).

**For XRAY**, a backup preserves each client's name, keys, subscription, allowed connections, and access status. Restoring the backup brings back the [XRAY statistics setting](xray.md#stats). Traffic counters start over. Restoring a backup made before a key change brings back the old links. If those links may have leaked, [reissue the keys again](xray.md#reissue) and share the new subscriptions with their owners.

**The archive is unencrypted and contains secrets.** Store a copy off the VPS where only you can access it.

## Create and download a backup {#create}

1. **Source VPS, SSH as root.** Run `vpm` → **[6] Backup** → **[1] Create backup**. Read the warning and confirm. Avoid changing dashboard settings while VPM copies data. Telegram Proxy and AdGuard Home connections may briefly drop.
2. When you see **Backup created**, note the filename and size. The original stays in `/var/backups/vpm/`.

### Download the archive to your computer

**If you sign in as root**, open SFTP in your SSH client on your computer. Download the file from `/var/backups/vpm/` to a private folder. Keep its name, avoid overwriting an existing file and check the size. For a move, [continue at step 2](#migrate). The SCP alternative is below.

Use your SSH login. If you sign in as a regular user and then run `sudo -i`, [follow the sudo steps](#download-sudo).

**If you sign in as root**, open a terminal on your computer in a private backup folder. Make sure it has no file with the same name. Replace the IP and filename below. The final dot means “save here.” For a custom SSH port, add `-P 2222` after `scp`, using your port.

```bash
scp -p root@192.0.2.10:/var/backups/vpm/vpm-20261216-153000.tar.gz .
```

Check that the local filename and size match the original. For a move, [resume at step 2](#migrate).

### Download with a regular SSH account {#download-sudo}

**Source VPS.** Exit VPM. If you used `sudo -i`, run `exit` once. In your regular SSH shell, replace the filename below. These commands create a private copy in your home folder if the name is available.

```bash
archive=vpm-20261216-153000.tar.gz
test ! -e "$HOME/$archive" &&
  sudo install -o "$(id -un)" -m 0600 "/var/backups/vpm/$archive" "$HOME/$archive" &&
  ls -l "$HOME/$archive"
```

Continue only if the file is listed. **On your computer**, open a terminal in a private folder without a matching file. Replace `user`, the IP, and the filename. For a custom port, add `-P 2222` after `scp` with your port number.

```bash
scp -p user@192.0.2.10:vpm-20261216-153000.tar.gz .
```

Check the downloaded filename and size. **In the same SSH session on the source VPS**, remove only the temporary copy. The VPM original stays in place.

```bash
rm -- "$HOME/${archive:?}"
```

## Restore apps on the same VPS {#restore}

You need your own VPM 2.x archive and an activated VPM on the same Ubuntu version and amd64 architecture used for the backup. The original domain names must still point to this VPS. If your archive is only on your computer, [upload it to the VPS](#upload) using this VPS's address.

[Check backup compatibility](#versions) first. VPM restores **the app versions in the backup**, even older ones. The destination keeps its swap and automatic updates. UFW will be enabled and deny incoming connections by default. SSH access and independent rules are preserved. After the restore, [check UFW rules](settings.md#firewall).

1. **This VPS, SSH as root.** Run `vpm` → **[6] Backup** → **[3] Restore from backup**. Select the archive by filename and UTC time.
2. Review the app and removal lists. **Confirmation replaces apps and their data with the backup. Apps absent from the backup are removed.** Save any current data you need before confirming. The target's registration, Manager version, and SSH access remain in place. Restoring over an existing installation preserves its current inbound IPv6 mode. Confirm and avoid dashboard changes until restoration finishes.
3. After the success message, check the app list and statuses, sign in to dashboards, and try existing client connections. Services stopped at backup time remain stopped. If SSH drops, [return through VPM](troubleshooting.md#recovery).

## Move apps to a new VPS {#migrate}

Use a **fresh amd64 VPS with the same Ubuntu version**, access to DNS for the original domains, and an active subscription. Keep the source VPS online until you test the connections.

1. **Source VPS.** [Create a fresh backup and download it to your computer](#create). Avoid changing settings during the move.
2. **New VPS.** [Install and activate VPM](setup.md#activate). Backups from 2.9.2 require VPM 2.9.2 or later. Leave the app list empty.

    [Upload the archive and refresh the list](#upload). Check the filename and size. If the file is missing, [check the upload](troubleshooting.md#archive). **Keep DNS unchanged until the file is ready.**

3. **DNS dashboard.** Warn users about possible downtime. Point every original A record to the new IPv4 address. Remove stale AAAA records or replace them with the new VPS's working IPv6 address. VPM leaves DNS changes to you.

    Wait for [the DNS check](troubleshooting.md#dns) to show the new address. If a saved certificate has expired, make sure TCP port 80 on the new VPS is reachable for issuance.

4. **New VPS, SSH as root.** In **[6] Backup → [3] Restore from backup**, select the uploaded file. If you left the menu, run `vpm` to reopen it. If prompted for a Telegram Proxy IPv4 address, enter the new public IPv4 from your hosting dashboard.
5. **Before confirming**, review the apps and the removal list. Save any data you need from the destination first.

    !!! warning "What VPM replaces"
        VPM replaces apps and data with the contents of the backup, even if the versions are older. **Apps absent from the backup will be removed.**

    The new VPS keeps its registration, Manager version, SSH access, swap, and automatic update settings. VPM enables UFW with a default deny policy for incoming connections and preserves independent rules.

    Confirm and wait for the success message. VPM may offer automatic Ubuntu updates after the first restore. Press Enter to keep the current settings. Declining leaves restored apps in place.

6. **Check the result.** Check services and [UFW rules](settings.md#firewall) in VPM. Sign in to dashboards using the original names. Refresh subscriptions on client devices and test your proxy, Telegram, and DNS as applicable. Update profiles that use the old IP directly.

    **If you use IPv6**, check the [inbound IPv6 setting](settings.md#network). On a fresh VPS, VPM restores the saved mode if supported. Otherwise it restores over IPv4 and warns about AAAA records. If the mode was off, it stays off. Older backups without this setting also work.

    Create a new backup. Retire the source VPS only after all these checks.

**If the move fails**, [check the restore status](troubleshooting.md#restore). Keep the original VPS.

## Upload the archive to a VPS {#upload}

1. **Destination VPS, SSH as root.** Run `vpm` and open **[6] Backup**. Select **[3] Restore from backup** for a full restore or **[4] Check client transfer compatibility** to transfer 3X-UI clients. VPM 2.9.2 prepares `/var/backups/vpm/`. Keep the list open.
2. **Computer.** Connect to the destination VPS over SFTP as root. Open `/var/backups/vpm/` and check that it has no file with the same name. Upload your own backup without unpacking or renaming it. Never overwrite an existing copy. Wait for the upload to finish and compare sizes.
3. **Destination VPS.** Press **r** in the VPM list. Look for your filename. When you select a safe file owned by `root:root`, VPM restricts its permissions for you. [Verify the upload](#verify-upload).

Prefer a terminal? Complete step 1, then use [SCP as root](#scp-root) or [a regular account with sudo](#upload-sudo). Substitute the original filename of your own backup in the examples.

<a id="scp-root"></a>

### SSH login as root

**Check the name first.** SCP overwrites an existing file with the same name. **On your computer**, open a terminal in the backup folder. Use your filename and destination IP. For a custom port, add `-P 2222` after `scp` with your port number.

```bash
scp vpm-20261216-153000.tar.gz root@192.0.2.20:/var/backups/vpm/
```

**In the VPS terminal**, press **r** in the list. [Verify the upload](#verify-upload).

### Regular SSH account with sudo {#upload-sudo}

Exit VPM using **[0]**. **Target VPS.** Run `exit` to leave the `sudo -i` shell. As your regular user, create a private folder. Copy the path printed below.

```bash
mktemp -d
```

**On your computer**, open a terminal in the backup folder. Replace the filename, login, IP, and path after the colon. For a custom port, add `-P 2222` after `scp` with your port number.

```bash
scp -p vpm-20261216-153000.tar.gz user@192.0.2.20:/tmp/tmp.EXAMPLE/
```

**Target VPS.** In your regular SSH shell, use the folder path and filename from the previous steps.

```bash
archive=vpm-20261216-153000.tar.gz
transfer_dir=/tmp/tmp.EXAMPLE
sudo test ! -e "/var/backups/vpm/$archive" &&
  sudo install -o root -g root -m 0600 "$transfer_dir/$archive" /var/backups/vpm/ &&
  sudo ls -l "/var/backups/vpm/$archive"
```

### Check the upload {#verify-upload}

Compare the filename and size with the original. For sudo uploads, check the `ls` output for owner `root` and permissions `-rw-------`. If the file is missing or the size differs, [check the upload](troubleshooting.md#archive) before restoring.

Only if you used sudo, remove the temporary copy after verification in the same SSH session and return to the root shell.

```bash
rm -- "${transfer_dir:?}/${archive:?}" && rmdir -- "$transfer_dir"
sudo -i
```

**Moving clients?** [Check the archive in VPM](transfer.md#check). For a full VPM restore, [restore on this VPS](#restore) or [continue at step 3 on the new VPS](#migrate).

!!! note "Attribution and use of materials"
    **© 2026 xPROMSx contributors · 3X-UI AUTO NGINX**

    Our material may be copied and distributed under the GNU GPL-3.0-only license, provided the attribution and link to the original are retained.

    **Original source:** [https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/backup/](https://xpromsx.github.io/3x-ui-auto-nginx/en/premium/guide/backup/)

    [Terms of use for project materials](../../terms.md)
