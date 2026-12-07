# AGENTS.md - rules for any coding agent

This is the single shared rules file for this repository. CLAUDE.md points here and adds only Claude Code specifics (Plan mode).
Do not edit AGENTS.md or CLAUDE.md unless the owner's task says so.

## 1. What this project is (threat model)

- A tool for ONE administrator on THEIR OWN VPS. Not a multi-user service. Not military data.
- A Backup archive is created and restored by the same administrator: it is a TRUSTED input.
  Detect corruption, wrong OS or wrong architecture. Do not defend against a hostile archive author.
- The goal is a tool that works reliably and is easy to maintain.

## 2. Simplicity rules

1. Choose the least complex reliable solution that fully meets the agreed task.
   Judge complexity by behavior, clarity and maintenance cost. Mandatory safety and data
   preservation guarantees take precedence. Consider deleting redundant code before adding code.
2. For a new check, validation, guard or fail-closed branch, cite the concrete scenario,
   its consequences and why existing safeguards are insufficient in the PR. The basis
   must be a reproduced defect, a necessary condition for an agreed feature or a specific
   material risk. Generic warnings are insufficient. Do not duplicate adequate safeguards.
3. Whose data is it?
   - OWN data (created by this project): validate as needed.
   - FOREIGN data (other software on the VPS: Telegram Web Proxy Manager, the admin's own
     certificates, nginx rules, hooks): preserve it unless authorized to change it.
     Exclude it from managed operations using established ownership. Do not require it to
     match project templates, exact bytes or pinned digests. If managed and foreign data cannot
     be safely separated, stop the affected operation and explain the specific reason.
4. One failure = one specific message: which check, which file, which value.
   No generic "incomplete / changed / shared" text covering many checks.
5. One source of truth. Do not create a second copy of a contract (renderer, list of
   versions, expected config text). If a second copy already exists, prefer removing it.
6. No hash or version pins of this project's own files inside this project's own code.
7. No new compatibility layers for old archive or config formats without the owner's approval.
8. For recurring failures, find the cause and assess whether the mechanism can be simplified.
   A justified targeted fix is allowed. PR count alone does not justify refactoring or deletion.
9. Explain significant added complexity, new dependencies, new state and new safeguards
   in the report regardless of diff size.
10. Failure of optional diagnostics must leave healthy, independent functionality working.
    Do not hide, downgrade to a warning or bypass a mandatory check failure without separate
    approval to change the contract.

## 3. Keep (these protect real data, do not remove)

- Secrets (panel credentials, client UUIDs, keys, tokens, subscription URLs, Backup contents)
  never go to logs, argv, commits, PR text or screenshots. The repository is public.
- Preserve data, SSH access and working proxies.
- Private files stay private (0600 / 0700, root-owned).
- Backup archive integrity, SQLite quick_check, nginx -t before replacing config,
  restoring previous service states on failure, minimal tar path hygiene (no "..", no absolute paths).
- Installation is destructive: never run it on the development machine.
- Never touch a production VPS.
- Do not change architecture contracts without the owner's approval.

## 4. Workflow

- Work only from the owner's task: Goal / Context / Do / Do NOT / Criterion / Report.
  Do not widen scope. If the task seems to need more, say so in the report instead of doing it.
- Use a feature branch and open a focused Draft PR. Follow the
  [Git identity and public metadata rules](CONTRIBUTING.md#public-git-metadata).
- Follow the [PR readiness rules](CONTRIBUTING.md#development) and the task's completion criteria.
- NEVER, without explicit owner permission: merge, create tags or releases, run Prepare Release,
  change GitHub settings or rulesets, force-push, rewrite history, operate any VPS.
- Use RED/GREEN for bug fixes and choose local checks in proportion to the change.
  Follow [Required checks](CONTRIBUTING.md#required-checks) for regression coverage,
  the test runner and all required CI checks on the final HEAD.
- When removing a check, remove only the tests that assert the removed behaviour, and list them
  (names and why) in the report. Keep every other test green.
- Report the exact HEAD, actual CI status per job (PASS / FAIL / IN PROGRESS / NOT RUN / BLOCKED),
  what was read or left unread and the applicable [acceptance level](CONTRIBUTING.md#acceptance-levels).

## 5. Project facts that must not drift

- Project-owned assets follow one selected ref (PROJECT_REF: main, a 40-hex SHA, or vX.Y.Z tag).
  No per-file fallback to main.
- Panel and Xray versions: read verified_panel_release() in x-ui-latest.sh. Do not copy them elsewhere.
- Keep attribution and licenses (lineage GFW4Fun/x-ui-pro -> mozaroc/x-ui-pro -> mozaroc/3x-ui-pro, MHSanaei/3x-ui, LibreSpeed LGPL, GPL-3.0-only notices, additional terms in docs/NOTICE.md). Keep the credit line from docs/NOTICE.md in the installer start screen and main menu.
- For every original website article (including `docs-site/start.md` and individual guides under `docs-site/guides/`), keep a visible attribution notice in the Markdown source at the end of the article: copyright and authorship, the original public article URL derived from `site_url` in `zensical.toml`, and a link to the website's terms page (`docs-site/terms.md`). Follow the existing article notice format. `docs/NOTICE.md` is the source of the additional legal terms; the website terms page explains them in Russian. Do not replace the original public URL with a preview URL or add copy restrictions or clipboard modifications. Preserve attribution of third-party material and do not extend our terms to material we cannot license.
- For procedural website guides, explain the goal and expected result, then prerequisites, steps in execution order and a concrete success check. Give direct links to alternative scenarios near the beginning. Each independent scenario must be usable from preparation to verification without switching to another scenario; shared prerequisites and a clearly linked common verification are fine when genuinely identical. Put warnings and required commands before the actions they concern. State the machine and account for commands and the exact UI labels. Separate optional maintenance and rollback from the normal success path. Re-read the final guide as a novice before reporting completion. Preserve existing public anchors and attribution.
- Historical identifiers (/usr/local/lib/3x-ui-pro, personal-v* releases) are not renamed.
- README.md is the Russian source; the other language files stay semantically aligned.
- Architecture description: docs/ARCHITECTURE.md. Release process and local commands: CONTRIBUTING.md.
  Vulnerability reports: SECURITY.md.
