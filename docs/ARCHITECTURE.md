# Architecture

Descriptive reference for how the project is built and deployed. Agent rules are in [AGENTS.md](../AGENTS.md); release process and local commands are in [CONTRIBUTING.md](../CONTRIBUTING.md); vulnerability reports in [SECURITY.md](../SECURITY.md).

## Purpose, sources and licensing

The project automates deployment of the official 3x-ui panel, its bundled Xray and the supporting nginx/VPS infrastructure. Supported systems are Ubuntu 24.04, Ubuntu 26.04 and Debian 13 (see `check_os()` in `x-ui-latest.sh`).

It is developed independently of the reference-only fork origin [mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro); there is no automatic upstream sync. Attribution to mozaroc and [MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui), and previous authors' rights, are preserved. Original xPROMSx work is GPL-3.0-only under [LICENSE](../LICENSE) and [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md); there is no repository-wide relicensing claim for inherited material. LibreSpeed keeps its LGPL notices.

Panel and Xray versions and archive pins live only in `verified_panel_release()` in `x-ui-latest.sh`. Archive integrity across architectures is not proof of functional compatibility: full transport integration runs on amd64; ARMv5/v6/v7 have extra QEMU CLI/key/config checks; other architectures are accepted separately.

## Project ref and release assets

Project-owned assets are fetched from `GITHUB_RAW`, derived from `PROJECT_REF="${XUI_AUTO_REF:-main}"`. Allowed values: `main`, an exact 40-hex commit SHA, or a stable `vMAJOR.MINOR.PATCH` tag. The default raw base is `https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/main`. All assets follow the same selected tree, with no per-file fallback to main. Official upstream archives use their own validated release contract; `-version` is an explicit stable selection. Downloaded executables are not run before integrity/layout checks.

Published `x-ui-latest.sh` release assets default to the exact 40-hex release commit. `tools/prepare_release.py` takes an existing stable tag and its SHA, reads Git content, validates Bash/source initialization and writes a reproducible asset plus a SHA-256 sidecar without touching the working source. It stamps the verified project tag into the manager header. Source checkouts display `(dev)` from the first language prompt. The displayed version belongs to the manager file and is independent of the installed panel and Xray. Before fetching assets, `pin_project_source()` compares the manager to the selected Git source with only the exact stamped source default and version value normalized.

Release flow: after review and merge, the owner runs **Actions → Prepare Release → Run workflow** on `main` with a new stable version. The manual-only workflow verifies the protected main SHA, rejects existing tags/releases, creates a lightweight tag and a **Draft Release** with `x-ui-latest.sh` and its checksum, then downloads both to verify bytes, checksum and source. Only that job has `contents: write` (standard `GITHUB_TOKEN`). The workflow never publishes, overwrites or deletes; a failed or partial run is inspected by the owner. The owner writes release notes and publishes as stable Latest.

Primary install URL: `https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh`. Version-specific `releases/download/vX.Y.Z/...` stays that version. The only documented fallback is Raw GitHub from `main` (inside localized `<details>` in the READMEs). There is no CDN fallback, telemetry or download badge. Release notes describe user-visible changes and compatibility.

## Components

- `x-ui-latest.sh`: interactive manager. Installation is a destructive fresh install / full rebuild, not an in-place updater. Reinstall of an existing deployment requires typing `YES`.
- `assets/domains/managed.py`: Change Domains. Bounded edits of the local SQLite DB and nginx stream config, full Backup v3 before changes, role/Host ownership checks and durable private `prepared`/`switching`/`committed` recovery state in `/var/lib/3x-ui-auto-nginx/change-domains` (outside Restore trees). Known manifest-free v2.1.7 layouts can be adopted after read-only agreement checks. Old certificates/lineages are retained.
- `assets/adguard/managed.sh`: managed AdGuard Home (AGH) config, nginx snippet, health/cleanup. Initial pin v1.0.1, initial schema 34 (native 1.0.1 writes schema 35); fresh installs update via the native web updater; updated binaries are verified against vendor signatures at Backup/Restore; v0.107.79/v0.107.80 archives stay compatible.
- `assets/amneziawg/managed.py`: optional embedded AmneziaWG 3.1 on UDP/8443 via the official panel API/session. Administrator firewall rules are left alone on failure.
- `assets/warp/managed.py`: optional fresh-install Cloudflare WARP MASQUE with the verified panel baseline. Adds `warp-masque` and three trailing routing rules: `WARP - RU` (`geosite:category-ru`), `WARP - RU2` (`geoip:ru`), and `WARP - RU3` (the helper's explicit domain list). Existing rules retain their priority. RU3 covers selected external-address requests made by applications, alongside the specified 2gis domain.
- `assets/vision/managed.py`: optional VLESS TLS/XTLS Vision on a third, distinct domain via the native panel API, with TLS fallback, owned nginx/hook state and rollback.
- `assets/client/managed.py`: optional native initial-client creation, attachment checks and validation of the official RAW/JSON/export output. There is no custom production subscription generator.
- `assets/security/managed.py`: optional Fail2ban, unattended-upgrades/timers, strict system DoT and scoped rollback. Host-specific Security state is not part of portable Backup v3.
- `assets/backup/x-ui-backup.sh`: private Backup/Restore v3 (see below).
- `assets/clash/clash.yaml`, `assets/diagnostics/`, `assets/cover-sites/`: public consumer template, authenticated diagnostics, static camouflage sites.

A shared fd-9 lock and an unfinished-journal check cover every modifying manager action and standalone Backup/Restore. A pending domain change that cannot be recovered leaves the archive list, server details, VPM information and exit available. Conflicting actions still require recovery. Maintenance follows the discovered inbound enable flags and the panel's boolean semantics. A missing or empty subscription master switch defaults to on and the JSON switch defaults to off. Probes select eligible RAW and JSON clients separately, excluding hidden inbounds and HWID-limited groups. When a format has no eligible client, a random unused subscription ID probes the route without consuming a device slot. A disabled managed AmneziaWG inbound retains its identity and address without an owner check for a running listener.

## Install lifecycle

Release, option and domain preflights and download verification run before managed destructive cleanup. One private source archive from the selected SHA supplies all installation assets, including enabled options and the Backup helper. The helper destination, including any existing file, is checked before cleanup and again on publication. Helper maintenance outside installation retains its independent selected-ref download. The installer verifies reusable TLS names, dates and keys, checks ownership of existing deploy hooks, and confirms that x-ui has stopped before removing managed state. Base OS preparation includes a mandatory initial full upgrade (it may restart services and leaves installed packages in place). Strict DNS preparation has a private rollback checkpoint. Optional 1 GiB swap is best-effort and skips unsuitable hosts.

Core health gates run before optional feature configuration. Fresh transport health is strict. Maintenance reads the enable flags of the local REALITY/Hysteria2/XHTTP roles and keeps Disable as is. New-layout Change Domains binds Hysteria2 to REALITY; Panel-only leaves it unchanged. A requested optional feature that fails yields a nonzero result even when the restored core is healthy. After the core is ready, the final output still shows the generated panel credentials on optional failure, does not claim an unverified feature is ready and does not print failed AGH credentials. A required initial reboot is manual.

New installs generate independent static Panel/REALITY cover sites once from six supplied templates; Vision uses a different template. Assets come from one pinned project source archive. See [COVER_SITES.md](COVER_SITES.md). Legacy sites are not migrated; the pages are not a proven DPI/probing defense.

The final Fresh check uses local HTTPS with the public names and verified TLS.
It checks the persisted panel base path and the prepared homepages. A failed
login page check leaves core health unverified. An isolated cover failure gives
a partial result and preserves access details and the verified core.

WARP tests real HTTP through the candidate before saving, then verifies the saved template and synthetic routes. The shell checks native Xray health. Before saving, the helper rereads the template and test URL. Rollback reconciles the live template, removes only the matching WARP additions and verifies the restart and readback. Independent rules survive. A changed URL or conflicting WARP entry prevents a blind write. Helper/API budgets are 180 seconds for apply and 60 seconds for rollback; direct shell health checks can extend the total. Sessions are temporary. An unverified rollback keeps only the private original settings and a digest of the proposed additions under /var/lib/xui-warp.* for inspection. The registration key is absent from the snapshot.

## Rendering managed resources

Installation selects domains, allocates ports and paths, and obtains keys before rendering. The Bash functions `render_acme_nginx` and `render_core_nginx` take a private directory and a Bash associative array of installation parameters, including IPv6 support and the installed nginx version. Both emit files containing the final absolute include and certificate paths. ACME and core installation validate the candidate tree under an isolated bind mount, with nginx resolving the actual include graph. The nginx dump must include the stage's sites and routes, including both domain-named core vhosts. The same private mount mechanism checks Vision and AdGuard Home. The installer restores touched files and links if activation fails. The installer checks mount namespace support before cleanup. `render_nginx_main` takes the existing main file, a separate destination and the configuration directory. It preserves the managed stream block with either its router include alone or its router and DoT includes. Change Domains and Installation share the static Hysteria cover renderer. The stream SNI, upstream and optional snippet directories remain integration points for other services.

[Core inbound definitions](../assets/inbounds/managed.py) accept existing keys, short IDs, endpoint paths and certificate paths. Only the fresh SQLite adapter initializes empty clients, enabled state, tags, counters and Host groups. The installer obtains this module from the same source archive as the cover resources before managed cleanup. Vision keeps its native API and nginx generators. The CDN definition takes an existing native VLESS encryption pair; its installation step obtains a new pair from the panel. AmneziaWG sends empty settings only for initial native server generation. Client records, inbound bindings, limits, counters, enabled flags, extra Hosts, outbounds and routing belong to the running database.

`prepare_panel_binaries` consumes the preflight-verified upstream archive in a caller-selected destination, including ARM executable normalization. CLI and unit installation are separate operations. Only fresh installation runs `_panel_initial_config`. The installer obtains apache2-utils with the base packages before cleanup. After official initialization and migration of a new database, a transaction initializes the single user and loopback panel settings. The password reaches htpasswd on stdin with bcrypt cost 10. The panel retains its standard login event logging, which can include the username. The Clash template, diagnostics page, MTR unit and certificate deploy hooks can be rendered using supplied values. Service changes, certificate issuance and OS user creation belong to the invoking operation.

For newly chosen cover roles, private `cover-sites.json` records the template, four variant indices, a per-site rendering seed and the reference date. The seed and date reproduce palette adjustments, artwork and other generated files with the same generator. `prepare --from-saved` stages a new rendering. The selection is durable before each complete directory is renamed into place. An interrupted publication can finish missing roles. Reinstall checks the rendered trees against the saved choices and removes the selection last. Independent content is retained. Before cleanup, sites with the historical template and variant selection only are copied with their selection into a private 0700 `.xui-cover-saved-*` directory beside the public web root. The installer reports the location. After package and DNS preparation it checks the sites and the existing private copy before stopping the panel. After moving the roles out of the public tree, the installer compares the moved trees, both selections and every expected historical copy before discarding any original. It removes the selection only after disposal succeeds. On failure it returns intact originals. If disposal already removed files, it stages a complete role from the private copy or reproducible selection and checks its contents before publication. An occupied destination is preserved and the installer reports the recovery location. At this boundary the previous AdGuard Home files, Vision certificates and CDN route still exist. A refusal restores the services stopped by reinstall and their previous enablement. The DNS checkpoint remains available to the existing failure handler. Destructive reinstall still requires a prior Backup. Restore preserves published files and historical selections.

## Installation metadata

The root-owned, atomically replaced 0600 file `/etc/x-ui/auto-nginx-managed.json` uses format 1 and layout `nginx-stream-v1`. Installation returns a nonzero result when a requested action fails. After mandatory checks, optional operations and final verification, a healthy installation records the full maintenance metadata when managed settings are intact or rollback was verified. Failure to create the initial client is compatible with this state. The historical integer marker `update_contract=1` selects persisted Host identities for Change Domains and identifies supported certificate history for Backup. Partial installations retain their existing metadata rules.

* `installed_by` records origin. `source_ref` identifies the applied configuration. Change Domains tracks its own source in `domain_change_source`.
* `inbound_roles` identifies installed rows. `host_roles` records the assigned SQLite or API Host IDs, verified against the associated inbound. CDN retains its existing initial Host record in `xhttp_cdn.host`. AmneziaWG uses its share address.
* `diagnostics` contains `diag_path`, `diag_token` and `mtr_backend_port`. `install_options` records the original AdGuard DoT and VPS Security choices independently of host-specific runtime state. Change Domains retains its existing `features` comparison.

Backup v3 includes both private JSON files under `/etc/x-ui` and restores the archived configuration revision.

## Network and ports

- Public TCP/443 belongs to nginx stream SNI routing: REALITY → loopback 8443, panel TLS → loopback 7443, optional Vision → its own loopback listener.
- REALITY camouflage target is TLS `127.0.0.1:9443` with a static site. Fresh REALITY stream routing has a 9443 backup with `max_fails=0` and a trusted PROXY contract.
- Fresh Hysteria2 uses UDP/443 with the REALITY domain/certificate and a static-only nginx Unix backend `/run/3x-ui-hysteria-cover.sock` serving the cover-reality site. See [HYSTERIA_COVER.md](HYSTERIA_COVER.md) and [HYSTERIA_INDEPENDENCE.md](HYSTERIA_INDEPENDENCE.md).
- XHTTP uses stream-up and its Unix socket. WS and Trojan gRPC are optional profiles with exact known paths and fixed backend ports; the split gRPC method contract and public Host/SNI/ALPN are kept. There are no request-selected `/<port>/...` localhost proxies.
- The panel listens on loopback HTTPS behind nginx; subscriptions use their configured loopback TLS backend. RAW, JSON and Clash/Mihomo public endpoints contain no internal listener ports or loopback addresses. The native Hysteria2 JSON may keep its masquerade pointing at the fixed UDS cover path. The panel-domain HTTPS API-token/multi-node path and native node mTLS are used as is.
- nginx stream supplies PROXY information to trusted backends. HTTP real-IP handling trusts loopback only. Vision terminates native TLS and forwards fallback HTTP with PROXY to a restricted static nginx listener. Client-supplied forwarding headers are not treated as verified identity.
- Both panel locations forward native 401 and 403 responses for login and CSRF
  recovery. They retain the cover 404 for backend failures. Diagnostics use
  their own session check.
- AGH HTTP and native DNS are loopback-only with native TLS off; nginx terminates TLS on the existing panel domain. Routing: exact DoH, single-segment ClientID, GET/POST limits, random `/adg-.../` admin path, cookie path/Secure policy, authenticated install probe. Public TCP/UDP 53 is never opened. See [ADGUARD_UPDATES.md](ADGUARD_UPDATES.md).
- Before reinstall, the selected helper checks AGH metadata against its managed YAML settings and the actual service command before stopping the panel. A fresh AGH directory is renamed into place with its YAML and metadata already present.
- Strict AGH health uses the vendor's `healthcheck.adguardhome.test` NODATA over native DNS
  and backend/nginx DoH, independent of upstream. External DNS failure warns without rolling
  back healthy integration or claiming DNS Ready. Fresh defaults are Cloudflare/Google DoH with bootstrap 1.1.1.1/8.8.8.8.
  Maintenance preserves user YAML, initial version and binary. The signed-binary minimum is
  the installation's initial version (.79, .80 or 1.0.1).
- VPS Security's strict `systemd-resolved` DoT is separate from AGH's upstreams: no plaintext fallback, project-scoped drop-ins, effective policy checks and verified failure recovery. Unrelated host network/SSH policy is not rewritten. UFW keeps existing rules/policy; enabling an inactive UFW requires detected/allowed SSH access; Restore never activates UFW. New DoT and AmneziaWG allows carry the `3x-ui-auto-nginx` UFW comment. Reinstall leaves existing unmarked rules, independent comments and conflicting address-family policies untouched.

## Certificates

Certbot uses the `/var/www/acme` webroot and the distro `certbot.timer`; nginx stays online during renewal. Managed deploy hooks restart x-ui for the applicable panel/Vision certificate. Official lineage validation/reconfigure rules apply; foreign certificates, hooks and accounts are left alone; legacy project cron entries are removed by exact match. There is no standalone renewal and nginx is not stopped to issue certificates.

## Stable paths

`/etc/x-ui`, `/usr/local/x-ui`, `/usr/bin/x-ui`, `/etc/nginx`, `/etc/letsencrypt`, `/root/cert`, `/opt/AdGuardHome` and the project systemd/website paths are shared with Backup ownership. Historical identifiers `/usr/local/lib/3x-ui-pro`, `/etc/sysctl.d/99-3x-ui-pro.conf`, test names and `personal-v*` releases are kept as compatibility identifiers. Changing managed paths needs a designed Backup/Restore migration.

## Backup v3

Backup v3 requires a matching OS ID/version and architecture and presence-aware managed state. The archive is trusted input from the same administrator; Restore validation detects incompatibility and corruption, it does not authenticate provenance. Flow: staged migrations and preflights (DB, TLS, AGH), authenticated pinned AGH binary before execution, private effective-nginx validation, target snapshot before replacement, replacement, post-restore core health, and rollback that restores prior service states (private recovery material is kept if health cannot be verified). Migrations change only staging, keep source archive bytes and custom state, and fail on ambiguous managed identity. Archived helpers are not sourced to establish trust. Full real-host recovery is not established by private fixtures.

Restore verifies the target AdGuard Home installation separately from the incoming archive, before stopping any services. The autonomous helper checks metadata, managed YAML fields, the command of an existing unit and the nginx route using its own trusted definitions. Restore and reinstall compare the bounded AGH command in the unit and drop-ins, including resets, with the loaded systemd ExecStart. A pending reload leaves ownership unconfirmed because systemd may still be using an older set of drop-ins. The check never reloads the manager, sources a local or archived helper or runs the target AGH binary. Restore checks again before pausing AGH and after the snapshot, while the journal still covers only service changes. Metadata and configuration can be present before the unit or route is installed. Without evidence of ownership, Restore stops because it would replace the entire AGH directory even for an archive without AGH. Recovery uses the existing journal. Before changing AGH activity or enablement, or accepting an already active AGH, recovery verifies ownership with the embedded definitions. On conflict it leaves the disputed unit untouched and keeps the journal pending while returning the other services. A live Restore that failed before touching AGH only returns the other services. Resolve the unit discrepancy before retrying recovery.

### Local recovery

Under fd 9 the installed helper records pauses in the private journal `/var/backups/x-ui/.restore-pending`. A Backup entry records paused active services and their original enablement. Backup returns x-ui through the journal policy immediately after copying the runtime, before pausing AGH or copying the websites. Backup verifies AGH again before pausing it. After copying the live trees it returns the remaining paused services through the same journal logic as interrupted Backup, before compressing the private copy. Only a recorded AGH pause requires checking ownership on return. Recovery resumes an originally active disabled service without enabling it. A new disable, mask or missing unit prevents automatic restart. An older entry cannot establish a disabled service's original policy, so recovery leaves it disabled with a warning. Restore detaches the saved panel unit and binaries before either DB switch so that reboot cannot launch an unmatched binary. It records the last returned path, finishes ACME parent metadata, UFW, cron and any legacy runtime sysctl effect separately, then retries service state recovery. An interrupted service restart never replays the file copy. Changed DB or WAL contents after cutover block an ambiguous automatic rollback. A committed Restore still retains the previous installation in `.previous-*`. Automatic recovery stops the requested action and asks for a separate retry. The portable archive format remains v3.

The snapshot also holds the selected incoming Certbot files. Only the four standard live PEM names and numbered regular archive versions belong to a selected lineage. Apply and rollback check the full set first, recheck each destination and its parents immediately before unlink or rename, and verify the final set. This detects changes during preparation of another file or of the temporary copy itself. Each rename is atomic. An external writer outside the lock can still race the final check and the filesystem operation. Independent hooks, extra files and unrelated lineages stay outside the write set. If a newly created ACME parent is no longer empty during rollback, its independent contents stay in place with a warning. A historical committed snapshot may be retired with the original verified sysctl before-image proof. It never replays the change.

After full Restore commits and closes its journal, the presence of the managed sysctl file in Backup v3 selects the same tuning as installation. Only project settings successfully applied on the target kernel are persisted. An absent file leaves target tuning alone. Older journals still require verified sysctl snapshots. Independent runtime changes and unavailable settings warn without blocking recovery.

Start with the current manager. It requires `restore-recovery:3` before dispatching recovery and can use a compatible installed helper offline. For versions 1 and 2, the manager needs access to the matching verified project source. Do not invoke an old standalone helper against a pending journal. For an old replacing or rolling-back journal, retain the current database including WAL, matching binaries, journal and private original snapshot for administrator reconciliation. Change Domains and historical Update recovery remain separate.

Before stopping the panel, client import atomically publishes `previous.json`, the two original files and the running `restore.py` in the private directory `/var/lib/xui-client-paths-pending`. The helper stays outside Backup v3. While the snapshot exists, the shared lock blocks conflicting changes and standalone Backup. On re-entry, [3] → [4] rechecks the snapshot under fd 9 and verifies the private directory and helper before running local recovery. This reconciles only the four subscription settings and two files, tests nginx and returns the services without an archive, GitHub or login. Only an older snapshot missing the helper needs the verified project source. Successful recovery retires the snapshot and ends the action. A separate import uses the current client list and bindings.

Expired certificates produce a warning before replacement and an unverified HTTPS result after data recovery. Renew the affected lineages and verify HTTPS. Key and SAN mismatches still fail before replacement. Both installation and recovery use the autonomous helper to publish sparse zero-filled speedtest files by rename. Failure to create these files warns about partial Speedtest availability and leaves the other diagnostics available.

## Credentials

Panel credentials, client UUIDs/passwords/keys, API sessions/tokens, subscription IDs/URLs, TLS keys and backup contents are private: not in commits, PR text, logs, screenshots or CI artifacts, not in process argv (private temp files/stdin instead), and session material is cleaned up on success and failure. Panel CSRF/session/API validation and initial-client reconciliation are the native ones. Diagnostics need a panel session and restricted local backends and report only safe stage/exit information. Public documented examples and funding addresses/QR codes are intentional. Suspected exposure is reported privately per [SECURITY.md](../SECURITY.md).

## Telegram Web Proxy Manager companion

Install AUTO NGINX first. On Ubuntu 24.04 or 26.04, use main-menu option 4 to install [Telegram Web Proxy Manager](https://github.com/xPROMSx/telegram-web-proxy-manager) on a separate unused subdomain. First installation checks the running stack and asks for confirmation at `[Y/n]`. TWPM uses the existing `stream-sni.d` and `stream-upstreams.d` includes and terminates HTTPS on `127.0.0.1:7444`. A marked standalone TWPM HTTPS site listening on public TCP/443 conflicts with the AUTO SNI router. Installation stops before destructive confirmation or system preparation. Reinstallation preserves TWPM's named sites and stream includes.

Option 4 downloads the official bootstrap from commit `852786ebb93c2e6ca0702f34e9da424a512beb3c` on every launch. New installations and 2.x use its default stable Latest. AUTO reads the installed manager's `SCRIPT_VERSION` without executing the file. Some early 1.x releases report an older version than their release tag. For an unambiguous stable 1.x declaration AUTO requests `--version v1.3.6` or the declared version if newer. This updates only the manager pair within 1.x. The bootstrap owns release verification, updates, recovery and refusal of cross-major changes and automatic downgrades. Existing launchers must be root-owned regular 0755 files without symlinks. AUTO never invokes them directly. Pending Change Domains recovery runs first and the stack lock is released before handoff.

Backup v3 and Restore exclude TWPM's named HTTPS and ACME files in both `conf.d` and `sites-enabled`, its stream files and deploy hook from private staging. They exclude the Certbot lineage only when all present TWPM sites identify one unshared domain. The ACME site alone can identify it after Telemt uninstall with certificate retention or in older archives. Shared or ambiguous certificates are retained. The old inline stream layout remains unsupported and full Restore still refuses a target with TWPM or its retained renewal configuration.

## CI

`tests/run_ci.py` registers every TestCase once and validates the inventory
with `--check-completeness`. The `nonroot` and `root` suites cover regressions,
including private Backup, ownership and recovery fixtures. The `integration`
suite uses real pinned x-ui, Xray, nginx and Mihomo. The `services` suite
exercises AGH, DNS, DoH and Certbot with Pebble. The `systemd` suite runs as
root inside a disposable QEMU guest.

The read-only `AUTO NGINX CI` workflow checks the exact event SHA and runs Git
identity validation on every PR. `tests/ci_scope.py` selects Fast for internal
Draft code and protected main pushes. Ready PR code runs Full on transition,
open, reopen and each new HEAD. Verified internal documentation changes use
the [smoke check](../CONTRIBUTING.md#documentation-only-ci) at either stage
and on main. Forks, uncertainty and manual dispatch require Full. Full includes
native services, systemd and four KVM Fresh groups with GitHub delivery.
`tests/ci_suites.sh` shares regression selection and parallel scheduling with
local Docker while keeping ManagerBackup exclusive.

The final job validates the checkout SHA and the results required for the
selected mode. Only a ready PR produces `CI (ready)`. Draft, main and manual
runs have [distinct check names](../CONTRIBUTING.md#required-checks).
Before release, run manual Full on the exact protected main SHA.

Upstream Canary runs daily or manually and is optional. Public DNS and
Let's Encrypt, provider firewall policy, full reboot and whole-system recovery
require [live acceptance](../CONTRIBUTING.md#acceptance-levels). See the
[history of acceptance boundaries](V2_AUDIT.md).

## VPM and historical recovery

Menu option 7 shows offline information and links. Only an explicit request to create a backup uses the ordinary locked Backup v3 action. The archive path comes from that invocation’s JSON result. The optional count includes all rows in the archived `clients` table. The installed helper extracts the database and any WAL to private temporary storage for read-only SQLite access. Transfer eligibility is checked separately in VPM. Successful interactive installation also shows links before exiting.

v3.3.0 was the last manager with Project Update. The manager no longer downloads or starts an Update worker. Native panel, Xray and AdGuard Home maintenance remain separate. A pending historical Update leaves the menu, VPM instructions and archive list available without taking the operation lock. Only recognised phases offer [R]. After explicit `YES`, the manager acquires fd9, rechecks the same journal and invokes the saved local `update/source/assets/update/driver.sh` with `recover` or, for `target_retained`, `close-retained`. Unknown phases, replaced journals and unavailable or unsupported handlers leave recovery to the administrator. Dependent changes remain blocked while the journal exists. Change Domains and systemd boot recovery keep their own existing behaviour.

Recovery uses the locally staged source, verified Backup v3 and snapshots of project-owned files taken immediately before cutover. Systemd gates starts while files and the database are being switched. After the target panel may have run, automatic recovery restores its predecessor only when an exclusive, checkpointed image still matches the pre-start SHA-256. The SQLite trigger recreation in 3.12.0 can change that digest on a normal start. A mismatch preserves the target pair and rollback evidence, with `target_retained` and `ROLLBACK UNVERIFIED`. The SHA in `source_ref` advances only after working service checks.

From SSH, the manager can explicitly close a retained Update under the same fd9 lock. It stops the panel briefly, saves its checkpointed database and binaries with the existing rollback material, restores service states and clears systemd gates before retiring the journal. The end result remains `FAILED`. Ordinary Backup and Restore become available even when Xray failed to start. Same-host Restore retains its existing pre-replacement snapshot on success, including writes made after the Update was closed. Neither snapshot is automatically deleted. Archived panel binaries and the archived database still travel together in the unchanged Backup v3 format. Existing TWPM restrictions still apply.
