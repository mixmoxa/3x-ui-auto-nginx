"""Retry failed jobs once, using only trusted workflow code and GitHub metadata."""
import html
import json
import os
from pathlib import Path
import subprocess
import sys

FAILED_CONCLUSIONS = ('failure', 'timed_out')


def skip_reason(run):
    if run['conclusion'] not in FAILED_CONCLUSIONS:
        return 'conclusion is '+str(run['conclusion'])
    if run['run_attempt'] != 1:
        return 'only attempt 1 is eligible'
    event = run['event']
    if event == 'push':
        if run['head_branch'] != 'main':
            return 'push was outside main'
    elif event != 'schedule' or run['name'] != 'Upstream 3x-ui Canary':
        return 'event is ineligible'
    return None


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True, timeout=60)


def process(run, repository, summary):
    run_id = str(int(run['id']))
    endpoint = f'repos/{repository}/actions/runs/{run_id}'
    decision = 'Skipped: GitHub API or rerun command failed'
    failed_jobs = 'unavailable'
    try:
        reason = skip_reason(run)
        if reason is not None:
            decision = 'Skipped: '+reason
            return
        pages = json.loads(gh('api', '--paginate', '--slurp', endpoint+'/attempts/1/jobs?per_page=100'))
        names = [job['name'] for page in pages for job in page['jobs']
                 if job['conclusion'] in FAILED_CONCLUSIONS]
        failed_jobs = ', '.join(names) or 'none'
        latest = json.loads(gh('api', endpoint))
        if (latest['run_attempt'] == 1 and latest['status'] == 'completed'
                and latest['conclusion'] in FAILED_CONCLUSIONS):
            gh('run', 'rerun', run_id, '--repo', repository, '--failed')
            decision = 'Rerun requested for failed jobs'
        else:
            decision = 'Skipped: run is no longer a completed failure or timeout on attempt 1'
    finally:
        for label, value in (
            ('Workflow', run['name']), ('Run', run['run_number']), ('SHA', run['head_sha']),
            ('Failed jobs on attempt 1', failed_jobs), ('Decision', decision),
        ):
            summary.write(f'<p><strong>{label}</strong> <code>{html.escape(str(value))}</code></p>\n')


def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
        process(event['workflow_run'], os.environ['GITHUB_REPOSITORY'], summary)


if __name__ == '__main__':
    sys.exit(main())
