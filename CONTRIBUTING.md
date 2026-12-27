# Contributing to 3x-ui Auto Nginx

## Development

`main` is the maintained production line. Create `feat/*`, `fix/*`, `docs/*` or `chore/*` branches and open pull requests against `main`. Upstream is a reference source; do not automatically synchronize it.

Create all new PRs as **Draft**. Unless the task requires keeping the PR in
Draft, the agent may mark its own PR **Ready for review** after pushing the
final commit, completing the [local checks](#local-loop-on-prepared-wsl-hosts)
and confirming that auto-merge is off. The transition starts a new validation
on the same SHA. Every subsequent push to a ready PR starts a new validation
on the new HEAD. No Draft round-trip is required.

Task completion follows the agreed criteria. If the task requires successful hosted CI, wait for those results on the final HEAD before reporting completion. Merge requires explicit owner permission. Review readiness authorizes no tags or releases, Prepare Release dispatch, publication, Settings/Rulesets changes or VPS operations.

Review product wording with the maintainer in Russian (`README.md`) first, then adapt all seven languages; Russian is the default GitHub landing page (`README.md`), and the full English adaptation is in `README_EN.md`. `README_RU.md` preserves older Russian links. Preserve exact commands, safety warnings and upstream attribution in every full translation. The maintainer has adopted `GPL-3.0-only` for original xPROMSx developments and changes. Follow the partial scope in `LICENSE` and `THIRD_PARTY_NOTICES.md`; do not claim permission to relicense inherited material. Additional attribution terms (GPL-3.0 section 7) are in docs/NOTICE.md; keep them in every document and installer screen that carries the credit.

## Required checks

The active GitHub Ruleset defines the required checks. **AUTO NGINX CI**
(`.github/workflows/ci.yml`) uses read-only permissions, full history and
the exact event head. Every PR to `main` runs the [identity check](#public-git-metadata).
`tests/ci_scope.py` selects the mode once using the event and the entire Git diff.

| Event | Internal code changes | Verified internal [docs-only](#documentation-only-ci) | Final check |
| --- | --- | --- | --- |
| Draft PR opened, reopened or updated | Fast | Smoke | `CI (draft)` |
| Ready PR opened, reopened, marked ready or updated | Full | Smoke | `CI (ready)` |
| Push to protected main | Fast | Smoke | `CI (main)` |
| Manual dispatch | Full | Full | `CI (manual)` |

Forks, missing PR metadata and uncertain scope require Full. Internal Draft
changes to workflows, tests, the installer and executable scripts follow the
same rule as other code. Fast checks whitespace, Bash and Python syntax,
ShellCheck, actionlint, the test registry and targeted nonroot and root
regressions. These include deterministic rendering and validation of all six
cover templates. Full adds exhaustive variants, complete suites, the native
and systemd matrix and all four Fresh groups. A documentation-only run skips
Fast and the heavy jobs. The site build and Canary keep independent triggers.

Only a ready PR produces **CI (ready)**. The final check verifies the scope
checkout SHA and the expected results for that mode, including the Fresh
aggregate. Failure, cancellation or an unexpected skip blocks success. Fast
cannot satisfy a ready PR. Require a successful ready check on the final HEAD
before merging. Measure elapsed time from run creation to the event-specific
final result. The four-minute Draft target is informational.

Auto rerun makes at most one automatic retry of failed jobs for a push to
`main` or a scheduled Upstream Canary run. The job summary records the
decision and the failed jobs. PR runs receive no automatic retries.
For a confirmed temporary infrastructure failure, rerun only the failed jobs
on the current PR head SHA. Fix a reproducible defect before running it again.

### Local loop on prepared WSL hosts

Use the same commands from the worktree root on either prepared host, as the
ordinary developer account. Keep the existing `auto-nginx-local-ci:24.04` image
and shared download cache. Verify the branch, HEAD and current remote main
before testing. Reassess the diff if main moved.

1. Reproduce defects with exact IDs before push, apply the fix and run the
   same IDs again. For example, run
   `~/.local/bin/auto-nginx-ci nonroot --test test_ci_scope.CIScope.test_draft_and_ready_routes_on_the_same_head`.
   Use `~/.local/bin/auto-nginx-ci --mount-ns root --test test_client_restore.ClientRestoreNginx`
   for a fixture requiring private bind mounts.
2. Check the diff, syntax, committed range and identities, then push the
   working branch. Confirm the Draft result on the pushed SHA.
3. Before Ready, run the complete affected suites using the commands below.
   Avoid repeating passed suites on an unchanged candidate. Run ManagerBackup
   after the other root shards. If local [Fresh](#full-fresh-installation-acceptance)
   is needed, use the pushed SHA and a clean tree with usable KVM. Installation
   runs exclusively in disposable guests.
4. If an environment lacks a prerequisite, require equivalent hosted coverage
   on **that SHA**. Use Full dispatch when the PR mode would omit the check.
   Investigate test failures before treating them as an environment issue.

```bash
git status -sb
git rev-parse HEAD
git ls-remote origin refs/heads/main
git diff --check
git diff --cached --check
git diff --check origin/main...HEAD
mapfile -d '' -t scripts < <(git ls-files -z -- '*.sh')
for script in "${scripts[@]}"; do bash -n "$script" || exit 1; done
shellcheck --severity=error "${scripts[@]}"
~/.local/bin/actionlint-1.7.12
python3 tests/run_ci.py --check-completeness
```

| Coverage | Command |
| --- | --- |
| Fast regression selection | `bash tests/ci_suites.sh fast` |
| Nonroot only | `~/.local/bin/auto-nginx-ci nonroot` |
| Integration shards only | `bash tests/ci_suites.sh integration` |
| Nonroot and all integration shards together | `bash tests/ci_suites.sh xhttp` |
| All root shards, then exclusive ManagerBackup | `bash tests/ci_suites.sh root` |
| Native services, including signed AGH checks requiring gpg and gpgv | `~/.local/bin/auto-nginx-ci services` |

`tests/ci_suites.sh` shares shard scheduling with hosted CI. Locally it uses
the existing Docker runner, enabling `--mount-ns` only for root shard four
(ClientRestoreNginx and Domains). Keep the host umask unchanged.

#### Updating another prepared WSL host

Use the same project Dockerfile and entrypoint under `~/.local/share/auto-nginx-ci`
and the existing launcher under `~/.local/bin`. Keep a copy of the previous
Dockerfile before updating its package list. Include `gpg` for the trusted
key fingerprint, `gpgv` for signature verification and `python3-yaml` for
workflow structure tests. Keep these packages inside the image. With local
runs stopped, save the current image under an unused rollback tag and rebuild.

```bash
docker image tag auto-nginx-local-ci:24.04 auto-nginx-local-ci:24.04-before-f01
docker build --pull=false -t auto-nginx-local-ci:24.04 ~/.local/share/auto-nginx-ci
~/.local/bin/auto-nginx-ci services --test test_real_services.RealServices.test_health_checks_preserve_restricted_clientid_access
~/.local/bin/auto-nginx-ci services
```

Expect the ClientID test and all services tests to pass. To roll back, restore
the saved Dockerfile and run
`docker image tag auto-nginx-local-ci:24.04-before-f01 auto-nginx-local-ci:24.04`.
Keep the shared download cache.

#### Disposable Ubuntu 24.04 test environment

To reproduce the full suites separately, use a disposable Ubuntu 24.04 environment.

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends nginx libnginx-mod-stream certbot sqlite3 openssl curl python3 python3-configobj python3-cryptography tar gzip shellcheck iproute2 apache2-utils python3-aioquic qemu-user gpg gpgv python3-yaml
mapfile -d '' -t scripts < <(git ls-files -z -- '*.sh')
for script in "${scripts[@]}"; do bash -n "$script"; done
shellcheck --severity=error "${scripts[@]}"
python3 tests/run_ci.py --check-completeness
NGINX_BIN=/usr/sbin/nginx python3 tests/run_ci.py --suite nonroot
export NGINX_BIN=/usr/sbin/nginx
sudo --preserve-env=NGINX_BIN python3 tests/run_ci.py --suite root
NGINX_BIN=/usr/sbin/nginx python3 tests/run_ci.py --suite integration
NGINX_BIN=/usr/sbin/nginx python3 tests/run_ci.py --suite services
git diff --check
```

Run test suites and targeted tests through the canonical runner `tests/run_ci.py`.
It collects only TestCase classes defined in each `tests/test_*.py` module, so imported classes run once. Assign every new TestCase to exactly one suite and run `--check-completeness`; completeness fails for unassigned classes or stale/duplicate entries. New test methods in an existing class are included automatically. Do not use `unittest discover` because existing imports would execute tests twice.

For targeted development checks, repeat `--test` with exact class or method IDs.
The runner validates the full registry first and runs each selected method once
in its registered suite. Empty or unknown IDs fail. Targeted runs require
`--suite`, follow its EUID rules, and cannot be combined with shards or
`--check-completeness`. Full hosted CI still runs the complete suites.

```bash
python3 tests/run_ci.py --suite nonroot --test test_release_asset.ReleaseAsset
python3 tests/run_ci.py --suite nonroot \
  --test test_release_asset.ReleaseAsset.test_reproducible_pinned_asset_override_and_interactive_stdin
```

The hosted Backup/Restore job runs four root-test shards concurrently, then
runs the `ManagerBackup` peer-lock tests exclusively. `--suite root --root-shard N`
(N = 1..5) splits `PersonalBackup` between two shards, assigns `AuditRecovery`
to the third, and the other non-lock root tests to the fourth; shard five
isolates `ManagerBackup`. The canonical collector includes new methods, and any
failed shard fails the job. Plain `--suite root` remains sequential for local use.

The hosted XHTTP job runs four non-root processes concurrently in one step:
three shards of the `integration` suite (`--integration-shard N`, N = 1..3: the
full gRPC test alone, the direct gRPC test with the other heavy transport tests,
and every remaining integration test) and the `nonroot` suite. Each process prints
its own PASS/FAIL and any failure fails the step. `run_ci.py` raises, and
`--check-completeness` fails, if a named test is missing or an integration test is
not in exactly one shard; plain `--suite integration` runs all of them sequentially
for local use. gRPC iteration counts and timeouts are the same in every process.

The `nonroot`, `integration` and `services` suites require EUID != 0; the `root` suite requires EUID 0 for ownership/permission coverage. The `systemd` suite requires EUID 0 **inside its disposable VM**, with systemd as PID 1. Do not run non-root suites under sudo. Legacy entry commands remain available for compatibility but are not the canonical CI interface.

CI checks every tracked shell script with `bash -n` and ShellCheck **error-only**. Existing warning/info/style findings are not suppressed or claimed clean. All tracked workflow YAML is checked with actionlint 1.7.12, downloaded from its official release with a pinned SHA-256 verified before extraction; the workflow records the exact download and checksum.

For a bug fix, run a reproducing RED test, apply the smallest fix to the cause,
run the same test GREEN, then run the necessary regression checks. Add tests for
material uncovered scenarios and reuse adequate existing coverage. Do not weaken
assertions, skip required checks or use retries to mask reproducible defects.

Regression testing (`nonroot`/`root`) uses fixtures, fault injection and negative paths. Real integration uses nginx, pinned/checksummed Xray from the verified 3x-ui baseline, the real private-state x-ui subscription backend and Mihomo. The integration suite downloads verified official binaries automatically; there are no silent missing-binary skips or repository secrets. For offline runs, `INTEGRATION_ARTIFACTS` may point to downloaded `x-ui.tar.gz`, `x-ui.sha256` and `mihomo.gz`, plus each `x-ui-linux-armv5/armv6/armv7.tar.gz` archive and its `.sha256` sidecar for the verified-baseline ARM checks; the same hash verification remains mandatory. All listeners and state stay local/temporary, and child processes have bounded cleanup. Most GitHub jobs have 25-minute deadlines; the full fresh-install Ubuntu 26.04 job has a 60-minute deadline, including three Change Domains operations with full Backup v3.

Real services (`services`) runs on native `ubuntu-24.04` and `ubuntu-26.04` hosted runners. The existing service fixtures cover historical official AdGuard Home v0.107.79 and loopback DNS, nginx TLS DoH/admin, and Certbot HTTP-01 issuance/renewal against pinned Pebble v2.10.1 with validation enabled and local DNS. No public DNS, Let's Encrypt or secrets are used. Both native jobs also run the pinned official panel’s embedded AmneziaWG TCP/UDP, client export, restart and cryptographic-negative test; no kernel module or external VPN server is installed. `SERVICES_ARTIFACTS` can supply `agh.tar.gz`, `agh80.tar.gz`, `agh101.tar.gz` and `pebble.tar.gz` offline; the pinned hashes are still checked before execution. The same service suite also performs real `.79 → .80` and `.79 → 1.0.1` native updater/re-exec through nginx, retaining DNS, DoH, administrator access, ClientID, rewrite, data and the official signature file. Its TLS index fixture only controls the upstream announcement/download boundary; this process-level test does not claim native systemd recovery. Full Fresh separately exercises the historical released helpers, enablement, old-archive Restore, the actual systemd updater and signed `1.0.1` Backup/Restore/Change Domains in the existing guest.

Enable the local release artifact cache with `mkdir -p ~/.cache/3x-ui-auto-nginx`.
The same user can reuse downloads across test runs, branches and Git worktrees.
The cache covers the verified amd64 3x-ui archive and its official checksum
sidecar, Mihomo, AdGuard Home (including the update test archive) and Pebble.
Each entry is keyed by the expected archive SHA-256. Tests verify the checksum
and any required sidecar on reuse, and fetch a fresh copy if verification fails.
Executables are extracted into temporary test directories, where the layout,
version and runtime checks still run.

A missing cache directory keeps downloads in temporary test directories.
`INTEGRATION_ARTIFACTS` and `SERVICES_ARTIFACTS` still take precedence for
their offline files. Canary uses its own candidate archive and sidecar.
To clear the cache and disable it, stop all tests and remove
`~/.cache/3x-ui-auto-nginx`. Recreate the directory to enable it again.

The private Backup v3 fixture restores real files and runs the verified AGH binary, DNS/DoH/admin and certificate checks. It uses sudo only for private archived ownership checks; all managed paths are relocated into temporary directories. Systemd, Xray, firewall and other core service management remain controlled fixtures, so this is **PARTIAL Restore integration**, not a full real-system recovery claim. The deploy-hook test uses actual nginx validation/reload and renewed TLS certificates; x-ui restart and systemd state are controlled fixtures.

The v2 integration case starts official 3x-ui v3.9.0 with its real client API, CSRF session, native RAW/JSON subscriptions and embedded Xray 26.9.30. It verifies REALITY/XHTTP/Hysteria2/Vision/AWG attachments and per-inbound credentials, then connects through Vision with Xray and Mihomo. HTTPS fallback, PROXY source IP, wrong UUID/SNI/ALPN/trust, closed administrative paths, restart and certificate replacement are real network checks. Certbot/Pebble separately issues and renews three webroot lineages; CI does not claim this is a complete public ACME/systemd/Xray deployment.
The same Vision/API case and native AWG transfer case run in both Ubuntu service jobs and a normal Debian 13 container. Canonical suite privilege checks remain unchanged; these selected cross-distro cases use private nonroot state.

Full CI also runs the canonical `systemd` suite against Ubuntu 24.04, Ubuntu 26.04 and Debian 13 userspace inside QEMU KVM. Docker exports each root filesystem; an ordinary container boots it with the tools image's Ubuntu kernel. No privileged Docker, host cgroups, outside network or paid infrastructure is used. Native Fail2ban/sshd, APT configuration/timers and resolved are exercised. Generated test CA and local authenticated TLS DNS endpoints provide actual TLS traffic, with packet capture excluding plaintext fallback. This tests native distro userspace with a common CI kernel, not each distro's production kernel or cloud network.

VM acceptance requires at least four available CPUs and usable KVM. The shared
preflight opens `/dev/kvm`, checks its API and creates a VM; every QEMU boot uses
`-accel kvm` without TCG fallback. Docker exposes only `/dev/kvm`, without
`--privileged`, CPU quotas or a container memory cap. Fresh retains 4096 MiB guest
RAM and systemd retains 3072 MiB. Safe job summaries report CPU/RAM availability,
QEMU peak RSS, cgroup memory/OOM and CPU throttling counters. Missing KVM is an
explicit failure, including on local machines; it never silently runs TCG. Native security
scenarios reset consumed Fail2ban start counters only between independent cases;
unit limits and within-operation failure/rollback checks remain unchanged.

See [v2 audit scope](docs/V2_AUDIT.md) for option states, ownership, portable Restore and remaining live acceptance boundaries.

### Acceptance levels

- **0** — CI for eligible documentation changes and changes adequately covered by CI that require no live acceptance.
- **1** — A justified, targeted check on a prepared test VPS.
- **2** — Full acceptance on a clean test VPS for prescribed release-candidate acceptance and changes to critical Backup/Restore, Security/DNS/firewall or first-boot behavior. Assign this level based on behavior, regardless of the file names in the diff.

Complete the agreed pre-release acceptance on the exact `main` SHA. Obtain owner
authorization before operating a VPS and use a disposable test VPS for live checks.
Do not waive required live acceptance, substitute mocks for it or report partial
checks as full acceptance. Public ACME/DNS, provider kernel/firewall and network
behavior, and full recovery of a real VPS require live acceptance. Local and
hosted Full Fresh exercise controlled VMs, including fresh installation and cold boot.
Do not run `x-ui-latest.sh` to test syntax: it removes an existing installation.

## Full fresh installation acceptance

Full CI runs `bash tests/fresh/run.sh` (Docker, Python 3, Git and passwordless
sudo required) on the exact event SHA. A newer PR run cancels the older run for
that PR. Changing Draft to Ready triggers Full for code on the same SHA.

`tests/fresh/run.sh` selects a scenario group through `XUI_FRESH_GROUP`:
`positive` (installation, consumers, cold boot, Change Domains, Restore and native AdGuard Home update),
`agh` (historical installation, interrupted Update recovery and previous-release Restore),
`negative` (clean-disk failure cases), `all` (all three Ubuntu groups in that
order) or `debian` (Debian 13 amd64 Installation, Backup v3 and Restore).
The historical installation uses `XUI_UPDATE_BASE_REF` or the default in `tests/fresh/run.sh`.
The runner exports v3.3.0 from Git using `tests/fresh/legacy-update-ref` to reproduce
the old operations in the guest. The PR head handles retained journals, Backup
and Restore. The negative group also exercises the VPM Backup path after DoT rollback.

When a local Full Fresh run is justified or required, push the committed candidate
so its exact SHA is available from GitHub. Run `bash tests/fresh/run-local.sh --all` or select
one group, for example `bash tests/fresh/run-local.sh agh`. The worktree must be
clean and KVM must be usable. Independent groups use separate containers and
4 vCPU/4096 MiB guests; concurrency is bounded by available CPU and RAM with
host overhead reserved. No host sudo is required. The runner reports the SHA,
cache and disk preparation, group results and acceptance timings. It keeps
minimal rootfs, tools image and initramfs caches in
`~/.cache/3x-ui-auto-nginx/fresh/`; installed software and test results are not
cached. To refresh base images and invalidate the affected entries, stop local
Fresh runs and run `docker pull ubuntu:24.04`, `docker pull ubuntu:26.04` and
`docker pull debian:13` as appropriate. The next run rebuilds entries whose base
image changed; old entries may be removed after all runs have stopped.

Fast gates the four independent VM jobs. It includes the Fresh infrastructure
fixtures, generated Change Domains helper and private Restore cutover snapshot
test. If this gate fails, the VM jobs are skipped and both the Fresh aggregate
and CI fail. Full requires all four groups to succeed. Docs-only and Fast
require all four to be skipped and explicitly report the omission.

The shared harness boots a minimal disk-based VM
under QEMU KVM with 4 vCPU/4 GiB RAM, runs the unmodified installer `main()` with
maximum options and one exact checkout SHA, then cold-boots the same disk.
Actual installed services, subscriptions, restricted MTR HTTP and Xray/AWG data
transfer are checked; TLS clients explicitly trust the temporary CA and reject
wrong trust, SNI and credentials. Independent clean disk copies cover mandatory
APT dependency failure and partial installation after verified DNS rollback.
The existing canonical regression preserves STOP on unverified rollback.

The Debian group uses the same Ubuntu CI kernel, 4 vCPU and 4096 MiB guest RAM.
Each of its two clean Debian disks starts without `gpgv` or the application
stack. A maximum Installation uses the PR SHA, with WARP off and the XHTTP CDN
profile created disabled. The installed VM creates the Backup v3 archive with
a DNS rewrite. Restore uses that archive on the second VM with Debian APT
Security and Fail2ban enabled, leaving UFW inactive and checking a new SSH
connection. The test verifies the signed AdGuard Home binary, DNS, HTTPS DoH
GET/POST and certificate-verified public DoT when first installed and restored
and after cold boots. System DNS-over-TLS is checked on the source, as system
resolver settings are outside the archive. Panel login and native subscriptions
are exercised with REALITY, XHTTP, Hysteria2, Vision and AmneziaWG data transfer.
WS and gRPC coverage checks profiles and listeners. The common CI kernel
exercises Debian userspace. Testing the Debian production kernel and provider
network requires the separate VPS acceptance.

Only external DNS/DoT/filter/HTTP-01 services are controlled fixtures (real Pebble
validation); official package/release downloads remain real. This does not test
public Let's Encrypt, a provider's kernel/network or full disaster recovery.
Raw installer logs, disks and private keys are never uploaded. Each dedicated job
has a 60-minute limit; the positive job includes P/R/Both changes and their three full Backups. Both ordinary native
services jobs have the standard 25-minute limit; their existing names, Debian 13
coverage and all systemd jobs remain unchanged.

### Hosted acceptance

Each new ready PR head, including a strict base update, needs its own successful
`CI (ready)`. Verify the selected mode on the final SHA. Only Full with four successful
groups establishes Full Fresh acceptance. Task-specific and pre-release
acceptance requirements still apply.

## Documentation-only CI

The scope job runs `tests/ci_scope.py` once after checkout with full history.
A nonempty, reliable Git diff may use the documentation-only
mode only for the eight listed root README files, `AGENTS.md`, `CLAUDE.md`,
`CONTRIBUTING.md`, Markdown under `docs/`, Markdown, PNG and CSS under
`docs-site/`, Markdown under `docs-site-en/`, `docs-site-en/nav.toml`,
`docs-site-overrides/main.html`, `docs-site/google8b3bf29f3d844127.html`, PNG images
under `assets/support/`, and the root `zensical.toml`.
Code, tests, unknown file types, executable files, symlinks, renames and copies
are ineligible for docs-only. PRs use the event base/head merge-base and compare
repository IDs. Main pushes use before/head across the entire change. Unreliable
diffs and manual dispatch select Full. Branch names, labels and commit messages
do not classify a diff.

The stdlib-only smoke validates changed regular paths, UTF-8, the PNG signature
and a 16 MiB size limit, local file/image references within the checkout, and diff whitespace.
It checks new/touched references and tolerates unrelated pre-existing broken links.
English Markdown references to shared `assets/` and `stylesheets/` resolve against
`docs-site/` when absent from the English source tree, matching the bilingual build.
The Jinja template receives UTF-8 and whitespace checks; its generated links are
validated by the separate strict bilingual site build rather than as source paths.
The smoke does not contact external sites or enforce Markdown style. Corrupt documents
fail the scope job and CI. Docs-only skips APT installs, binary downloads,
test suites, Docker and QEMU in the validation workflow.

The separate `Documentation website` workflow runs `python tools/build_docs.py`
on PRs targeting `main` and on pushes to `main`, independently of the docs-only
decision. Install `zensical==0.1.3` in a Python 3.12 virtual environment and run
that command from the repository root. It builds both languages in strict clean
mode, validates the result and writes the combined site to `site/`. Cloudflare
Preview must use the same build command and Zensical version.

English Markdown lives under `docs-site-en/` with the same relative path as its
Russian counterpart, for example `docs-site-en/guides/update.md`. Add its
English navigation entry to `docs-site-en/nav.toml`. Shared images are available
at the same relative `assets/` paths as in `docs-site/`; for a guide use, for
example, `![Architecture](../assets/readme/architecture.png)`. Link to English
pages using relative Markdown paths, for example `[Home](../index.md)`, and set
`title` and `description` in the page front matter. Keep the original article's
attribution notice, public URL and terms link. Adding a translation requires the
Markdown file and its navigation entry; no build code changes are needed. Pages
without counterparts have no language link to a missing page.

After the repository owner approves publication, select **GitHub Actions** as
the source in **Settings → Pages** and set the repository Actions variable
`DOCS_PAGES_ENABLED` to `true`. Run `Documentation website` manually on `main`
for the first deployment. Later pushes to `main` publish automatically while the
variable is `true`.

A verified docs-only Fresh check reports
`DOCS-ONLY: Full Fresh E2E not executed; documentation scope verified.`
Confirm hosted docs-only behavior with a separately authorized PR after merge.
Synthetic histories exercise the classifier independently of branch protection.

Ordinary workflow concurrency cancels superseded runs only for the same PR and
workflow. Main pushes and dispatches have independent run-ID groups; Canary and
release workflows remain independent. Cancelled runs are not successful checks.

Fresh diagnostics identify the failed scenario and operation, with allowlisted
locations, exit codes, Vision stages, DNS probe metrics, service names and states,
and protocol/port pairs where available. Unknown Vision stages become `unknown`.
Failure evidence comes from the current invocation. Raw logs, DNS names, packets, credentials, addresses and
URLs remain private. DNS parsing validates the expected Answer A record. The
scenario checks keep their original assertions and deadlines.

## Verified upstream baseline and Canary

`verified_panel_release()` in `x-ui-latest.sh` is the single version/digest source for production and real integration. Archive pins cover every supported download architecture; full transport integration currently covers **amd64 only**, with additional QEMU ARMv5/v6/v7 CLI, X25519 and config-validation checks. A pinned checksum does not certify architecture-specific runtime behavior.

The installer bootstraps only release-preflight dependencies, then verifies the selected official archive, sidecar and pinned/API digest and validates its layout **before managed cleanup**. Installation consumes that same private archive. Explicit `-version <tag>` requires a published stable release >= v3.8.0 with verifiable assets, and warns when outside the baseline. A manual version choice is not an automatic promotion.

`upstream-canary.yml` runs daily or manually on free Ubuntu 24.04 runners; PRs changing Canary infrastructure also validate it as a non-required check. It runs the existing integration suite with the candidate's own official x-ui and bundled Xray, including native CLI/migration/SQLite persistence, actual RAW/JSON subscriptions, five transport positive/negative pairs and Mihomo. Its report records version, archive SHA-256, bundled Xray and failure diagnostics. It is **not a required PR check**, never writes the baseline, and has no repository-secret or VPS dependency.

A small Actions cache stores only the tested result, keyed by version, digest and test-implementation fingerprint. Unchanged daily candidates reuse the latest tested PASS/FAIL report; preparation/download failures are reported but not cached as tested; changed artifacts/code, manual runs and rerun attempts execute the tests again. Each fresh result gets a unique cache key. Cache eviction causes a fresh run, not a skip. Reports/logs are retained as artifacts for 30 days.

The hosted probe uses GitHub's built-in read-only token for release metadata.
Local probes use `GITHUB_TOKEN`, fall back to `GH_TOKEN`, and use the public API anonymously if both are unset.

For an explicit local candidate run (non-root, integration dependencies installed):

```bash
python3 tests/upstream_canary.py probe --directory /tmp/xui-canary --version v3.13.0
NGINX_BIN=/usr/sbin/nginx python3 tests/upstream_canary.py run --directory /tmp/xui-canary
python3 tests/upstream_canary.py report --directory /tmp/xui-canary
```

Promote upstream only in a separate reviewed PR: independently confirm all official archive pins, update the single baseline, run all required checks, and record full installer/live acceptance. Canary **integration PASS is not full installer acceptance**: systemd lifecycle, public ACME/DNS, kernel UFW, reboot/recovery and non-amd64 behavior still require their own acceptance. Canary failures must be investigated, not hidden by changing assertions or silently substituting baseline binaries.

## AdGuard Home maintenance

Fresh installation pins official v1.0.1 and enables native web updates.
Fresh defaults use Cloudflare/Google DoH and bootstrap 1.1.1.1/8.8.8.8.
Strict AGH health requires the built-in `healthcheck.adguardhome.test` NODATA
response over local DNS and backend/nginx DoH. External DNS failure warns and
preserves healthy integration.
AGH 1.0.1 accepts the initial schema 34 and writes schema 35. The historical
.79 updater fixture is seeded from the existing initial template, since .79
cannot read schema 35; production does not downgrade or rewrite user YAML.
Controlled positive CI still requires real domain resolution.
Native services exercise local health during SERVFAIL/REFUSED on .79, .80 and
1.0.1, including real signed binaries and authenticated DNS/DoH/ClientID APIs.
`--enable-agh-updates` is a separate maintenance entry point for recognized
historical v0.107.79 installations; Installation remains a destructive rebuild.
The migration refuses implicit `main`, takes both helpers from one exact
release source (the fixed PROJECT_REF), preserves the installed binary/configuration and service state,
and uses the shared operation lock. See [the AGH update contract and future
release command](docs/ADGUARD_UPDATES.md).

Do not remove signature validation
or execute an archived helper to make a new version pass Restore. Acceptance
must distinguish a version notification from an actual upstream `.79 → 1.0.1`
update/re-exec in Full Fresh (the historical `.79 → .80` native services case remains); require the final HEAD Full Fresh and native service results.
Future upstream format/API changes may require a separately reviewed fix.

## Public Git metadata

Use the standard repository-local identity, including in Codex:

```bash
git config --local user.name xPROMSx
git config --local user.email 102687702+xPROMSx@users.noreply.github.com
```

Outside Codex, `Proms` is allowed for the author or committer only when the
connector cannot set `xPROMSx`, and only with the exact noreply address above.
Verify both author and committer of every new commit with
`git log --format=fuller <base>..HEAD`.

Keep `Co-Authored-By`, `Claude-Session` and `Generated with` lines out of public
commit messages and PR text. Remove any such lines added by the platform and
re-read the PR description after creating it.

The scope job checks only commits introduced by a PR: head reachable
commits excluding everything reachable from the actual event base. Historical
identities are preserved. Other supported identities are exact public GitHub
login/noreply pairs (optional positive numeric ID prefix), conventional `[bot]`
login/noreply pairs, and `GitHub <noreply@github.com>` web-generated metadata.
Arbitrary display-name aliases are not inferred. Invalid metadata fails with
only the commit SHA and role, never the rejected identity.

Local PR-range validation (full history required):

```bash
GITHUB_EVENT_NAME=pull_request PR_BASE_SHA=<full-base-sha> PR_HEAD_SHA=<full-head-sha> \
python3 tests/ci_git_identity.py
```

Missing, malformed, zero, unavailable, unrelated/empty ranges and shallow history
fail. The check bounds ranges to 1,000 commits and each inspected commit object to
1 MiB. Diverged target history is supported through the reachable-set difference.
Push and manual events explicitly skip this PR-only policy; they do not scan all
historical commits. This checks metadata format, not cryptographic authorship or
GitHub account ownership. Never rewrite published history without authorization.

## Main protection

The main branch protection requires PRs, the required checks and an up-to-date PR branch, with zero required external approvals. Force pushes and deletion are disallowed. Protection applies to administrators; no standing bypass actor is configured.

Emergency recovery is an explicit maintainer action: preserve the current commit, document the incident and exact intended change, and prefer a repair PR. If CI or protection configuration itself blocks recovery, the repository owner may temporarily amend the protection settings, perform the smallest repair, immediately restore the protections, rerun all required checks and record the outcome. This is not permission for routine direct pushes or a permanently exempt automation account.

## Migration compatibility

The initial main checkpoint is `e02bd9e87768afb11b7cad18fc64d77ee637c3b3`, promoted by fast-forward from `personal` after PR #5.

`personal` and historical feature branches/tags/releases are preserved. Do not remove them as part of migration or routine maintenance. Old runtime paths and test identifiers are retained for Backup/Restore compatibility.

## Releases

Only the owner publishes `vX.Y.Z` project releases, after required checks and merge to `main`, with explicit authorization. Project versions are separate from upstream 3x-ui/Xray versions; `-version <tag>` selects the panel, not this project's assets. Release notes describe user-visible project changes and compatibility limits, not CI, README edits or internal repository tooling. A short release is preferable to presenting internal maintenance as a new installer capability.

The development `x-ui-latest.sh` keeps `PROJECT_REF="${XUI_AUTO_REF:-main}"`. Prepare the release asset from **committed content**, never by editing or copying the working-tree installer manually. `tools/prepare_release.py` checks an existing stable tag against an exact source commit, pins the asset's default to that 40-hex SHA, checks Bash/source initialization and writes a new output directory with `x-ui-latest.sh` and its SHA-256 sidecar. `XUI_AUTO_REF` remains an explicit override. All project-owned helpers follow the same selected tree; no fallback to main or mixed versions is permitted. An exact SHA is immutable even if a tag moves; dynamic Latest is only a download selector, never the source ref inside an asset.

The first language screen and the shared menu header show the manager's own
version. The tracked script shows `(dev)`. The builder stamps the verified tag
into the release asset alongside its source SHA. The header works offline and
the tag stays with the file when `XUI_AUTO_REF` changes the selected source.
Source verification compares the script against the selected commit with just
the two canonical metadata values normalized.

Before release preparation, run **Actions → AUTO NGINX CI → Run workflow**
on **main**. This read-only dispatch runs Full including Fresh and creates no
release or tag. Compare the run SHA with current protected main, require
**CI (manual)** and all Full jobs to succeed, and complete the agreed live
acceptance. If main moves, repeat acceptance on the new SHA. The automatic
push result alone is insufficient. The same workflow accepts a working branch
for manual Full testing.

After acceptance and explicit owner authorization, follow these steps.

1. Open **Actions → Prepare Release → Run workflow**, select **main**, and enter the new stable project version, for example `v2.1.5`.
2. On success, open the **Draft Release** link in the job summary. The summary records the exact source SHA; the workflow has built and downloaded both attachments and verified their bytes, SHA-256, Bash syntax, tag and source-ref contract.
3. Write/review the user-facing release notes in GitHub and click **Publish release** as stable Latest. The workflow leaves notes empty and never publishes automatically.

`.github/workflows/prepare-release.yml` is manual-only, not a required PR check. It runs only for this repository's `main`, checks that the dispatched/checked-out SHA is still the current protected main commit, and rejects invalid versions and existing matching tags/releases before writing. GitHub lookup failures are failures, not evidence of absence. It uses the standard `GITHUB_TOKEN` with `contents: write` only for its preparation job; no PAT, extra secret, package installation or heavy acceptance is required. Owner approval and full required acceptance precede dispatch; this lightweight job does not establish installer acceptance.

Preparation creates the tag, invokes the existing builder, attaches both files to a new Draft Release, downloads them for byte/checksum verification, and checks the final tag/release source metadata. It finds exactly one matching tag in the paginated release list and fetches the Draft by numeric Release ID; the tag lookup endpoint is not used for Draft verification. Concurrent preparations do not cancel a running preparation. Any error fails the job without publishing. A created tag or partial Draft may remain: a repeat deliberately refuses to overwrite it. Inspect/resolve those unpublished resources as the owner before trying again; never reuse or modify a published release/tag, including `personal-v*`. The local builder remains available for independent reproduction, not as a required manual release step.

The workflow becomes dispatchable from `main` after merge. Do not run it, create tags/releases, or publish during PR development without explicit owner permission. Review the successful summary before publishing; a failed job is not a prepared release.

Publish the prepared Draft Release only with the owner's authorization, as a stable Latest (not prerelease). The asset name is always **`x-ui-latest.sh`**. Verify all of the following before declaring the release available:

- GitHub's Latest API returns the intended stable tag and lists the installer asset with `download_count`.
- `https://github.com/xPROMSx/3x-ui-auto-nginx/releases/latest/download/x-ui-latest.sh` downloads the exact built bytes/SHA-256 and source ref.
- `https://github.com/xPROMSx/3x-ui-auto-nginx/releases/download/v2.1.5/x-ui-latest.sh` serves that specific version; historical assets have not changed.
- The single Raw GitHub fallback from `main` is available. It is development source and is not promised to match the published release.

All seven READMEs recommend only the permanent GitHub Releases Latest command openly. Its published installer pins the exact release source SHA. The only fallback is `raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/main/x-ui-latest.sh`, hidden inside localized `<details>` with a short warning that main may differ from the latest release. Do not add CDN, version-pinned fallbacks or additional install methods. Future releases update Latest without README command edits. Do not add a download badge, telemetry or artificial downloads; a publication verification download checks integrity.

User-facing project releases may include a short companion-project footer linking to [Telegram Web Proxy Manager](https://github.com/xPROMSx/3x-ui-auto-nginx#telemt-web-manager); keep it secondary to the actual release changes.
