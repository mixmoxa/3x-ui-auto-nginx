#!/bin/bash
# Run the same test groups on hosted runners and in the local Docker image.
set -euo pipefail

run_suite() {
    local suite=$1
    shift
    if [[ ${GITHUB_ACTIONS:-} != true ]]; then
        local -a options=()
        # ClientRestoreNginx and Domains need unshare + a private bind mount.
        if [[ $suite == root && ${1:-} == --root-shard && ${2:-} == 4 ]]; then
            options=(--mount-ns)
        fi
        "$HOME/.local/bin/auto-nginx-ci" "${options[@]}" "$suite" "$@"
    elif [[ $suite == root ]]; then
        sudo --preserve-env=NGINX_BIN python3 tests/run_ci.py --suite root "$@"
    else
        python3 tests/run_ci.py --suite "$suite" "$@"
    fi
}

run_parallel_suites() {
    local name index failed=0
    local -a names=("$@") pids=()
    for name in "${names[@]}"; do
        case $name in
            nonroot) run_suite nonroot ;;
            *) run_suite "${name%-*}" "--${name%-*}-shard" "${name##*-}" ;;
        esac 2>&1 | sed -u "s/^/[$name] /" &
        pids+=("$!")
    done
    for index in "${!pids[@]}"; do
        if wait "${pids[$index]}"; then
            printf '%s: PASS\n' "${names[$index]}"
        else
            printf '%s: FAIL\n' "${names[$index]}"
            failed=1
        fi
    done
    return "$failed"
}

case ${1:-} in
    fast)
        run_suite nonroot \
            --test test_ci_scope.CIScope.test_draft_and_ready_routes_on_the_same_head \
            --test test_ci_scope.CIScope.test_draft_and_main_run_fast_for_regular_code_including_executables \
            --test test_ci_scope.CIScope.test_docs_smoke_at_both_pr_stages \
            --test test_ci_scope.CIScope.test_hosted_graph_routes_full_and_uses_the_event_revision \
            --test test_ci_scope.CIScope.test_fresh_scenario_groups_preserve_all_phases_and_native_agh_update \
            --test test_ci_scope.CIScope.test_fresh_final_check_fails_closed_for_all_job_results \
            --test test_ci_scope.CIScope.test_fresh_workflow_wires_independent_groups_and_kvm_budgets \
            --test test_ci_scope.CIScope.test_update_recovery_reports_each_case_and_only_public_locations \
            --test test_ci_scope.CIScope.test_native_agh_failure_reports_only_the_current_operation \
            --test test_ci_scope.CIScope.test_retained_recovery_requires_a_current_completed_onfailure_unit \
            --test test_ci_scope.CIScope.test_agh_native_update_waits_for_listeners_before_health \
            --test test_integrated_features.IntegratedFeatures.test_current_adguard_helper_builds_valid_domain_checks \
            --test test_integrated_features.IntegratedFeatures.test_required_download_failure_does_not_report_success \
            --test test_personal_xhttp.PersonalXHTTP.test_firewall_socket_activation_preserves_all_confirmed_ssh_ports \
            --test test_personal_xhttp.PersonalXHTTP.test_all_project_assets_follow_selected_ref \
            --test test_personal_xhttp.PersonalXHTTP.test_subscription_real_nginx_status_and_secret_log_boundaries \
            --test test_verified_release.VerifiedRelease.test_preflight_failure_preserves_existing_managed_state \
            --test test_cover_sites.CoverResources.test_fixed_variants_of_every_template \
            --test test_cover_sites.CoverResources.test_archive_delivery_is_pinned_and_rejects_links_and_wrong_tree
        run_suite root \
            --test test_cover_sites.CoverPublication.test_saved_selection_reproduces_every_public_file \
            --test test_personal_backup.PersonalBackup.test_same_host_restore_keeps_existing_cutover_snapshots
        ;;
    root)
        # ManagerBackup's global peer locks require an exclusive final phase.
        result=0
        run_parallel_suites root-{1..4} || result=1
        run_suite root --root-shard 5 || result=1
        exit "$result"
        ;;
    integration) run_parallel_suites integration-{1..3} ;;
    xhttp) run_parallel_suites integration-{1..3} nonroot ;;
    *) echo 'Usage: bash tests/ci_suites.sh fast|root|integration|xhttp' >&2; exit 2 ;;
esac
