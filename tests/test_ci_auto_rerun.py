"""Exercise workflow-run decisions without GitHub write access."""
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import ci_auto_rerun


class CIAutoRerun(unittest.TestCase):
    def test_pull_request_never_reruns_or_calls_the_api(self):
        for repository in (self.repository, 'fork/project', None):
            with self.subTest(repository=repository), patch.object(ci_auto_rerun, 'gh') as gh:
                run = dict(self.run_data, event='pull_request',
                           head_repository={'full_name': repository} if repository else None)
                summary = io.StringIO()
                ci_auto_rerun.process(run, self.repository, summary)
                gh.assert_not_called()
                self.assertIn('event is ineligible', summary.getvalue())

    def test_workflow_skips_prs_and_uses_only_trusted_default_branch_script(self):
        workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/auto-rerun.yml').read_text()
        self.assertIn('      - AUTO NGINX CI', workflow)
        self.assertIn("github.event.workflow_run.event != 'pull_request'", workflow)
        self.assertIn('"repos/$GITHUB_REPOSITORY/contents/tests/ci_auto_rerun.py?ref=$GITHUB_SHA"', workflow)
        self.assertIn('python3 -I "$script"', workflow)
        for text in ('Full fresh installer acceptance', 'pull-requests: read',
                     'actions/checkout', 'download-artifact', 'workflow_run.head_sha'):
            self.assertNotIn(text, workflow)

    def setUp(self):
        self.repository = 'owner/project'
        self.run_data = {
            'id': 42, 'run_number': 17, 'name': 'AUTO NGINX CI',
            'conclusion': 'failure', 'run_attempt': 1, 'status': 'completed',
            'event': 'push', 'head_branch': 'main', 'head_sha': 'a'*40,
        }
        self.latest = {**self.run_data}
        self.endpoint = 'repos/owner/project/actions/runs/42'
        self.jobs_endpoint = self.endpoint + '/attempts/1/jobs?per_page=100'

    def evaluate(self):
        summary = io.StringIO()
        pages = [{'jobs': [{'name': 'passed job', 'conclusion': 'success'},
                           {'name': '<failed job>', 'conclusion': 'failure'}]},
                 {'jobs': [{'name': 'timed out job', 'conclusion': 'timed_out'}]}]

        def gh(*args):
            if args[0] == 'run':
                return ''
            return json.dumps(pages if args[-1] == self.jobs_endpoint else self.latest)

        with patch.object(ci_auto_rerun, 'gh', side_effect=gh) as command:
            ci_auto_rerun.process(self.run_data, self.repository, summary)
        return summary.getvalue(), [call.args for call in command.call_args_list]

    def test_failed_first_attempt_retries_only_failed_jobs_and_summarizes(self):
        summary, calls = self.evaluate()
        self.assertEqual(calls, [
            ('api', '--paginate', '--slurp', self.jobs_endpoint),
            ('api', self.endpoint),
            ('run', 'rerun', '42', '--repo', self.repository, '--failed'),
        ])
        for detail in ('Rerun requested', '&lt;failed job&gt;', 'timed out job', self.run_data['name'],
                       '17', self.run_data['head_sha']):
            self.assertIn(detail, summary)
        self.assertNotIn('passed job', summary)

    def test_timed_out_first_attempt_retries_failed_jobs(self):
        self.run_data['conclusion'] = self.latest['conclusion'] = 'timed_out'
        summary, calls = self.evaluate()
        self.assertEqual(calls[-1], ('run', 'rerun', '42', '--repo', self.repository, '--failed'))
        self.assertIn('Rerun requested', summary)

    def test_success_and_cancellation_skip(self):
        for conclusion in ('success', 'cancelled'):
            with self.subTest(conclusion=conclusion):
                self.run_data['conclusion'] = conclusion
                summary, calls = self.evaluate()
                self.assertIn('conclusion is '+conclusion, summary)
                self.assertEqual(calls, [])

    def test_second_attempt_skips(self):
        self.run_data['run_attempt'] = 2
        summary, calls = self.evaluate()
        self.assertIn('only attempt 1', summary)
        self.assertEqual(calls, [])

    def test_push_only_on_main(self):
        self.run_data['head_branch'] = 'feature'
        summary, calls = self.evaluate()
        self.assertIn('push was outside main', summary)
        self.assertEqual(calls, [])
        self.run_data['head_branch'] = 'main'
        self.assertEqual(self.evaluate()[1][-1][:2], ('run', 'rerun'))

    def test_schedule_only_for_canary_and_dispatch_skips(self):
        self.run_data['event'] = 'schedule'
        self.assertEqual(self.evaluate()[1], [])
        self.run_data['name'] = 'Upstream 3x-ui Canary'
        self.assertEqual(self.evaluate()[1][-1][:2], ('run', 'rerun'))
        self.run_data['event'] = 'workflow_dispatch'
        self.assertEqual(self.evaluate()[1], [])

    def test_run_already_retried_since_event_skips(self):
        for updates in ({'run_attempt': 2}, {'status': 'in_progress'}, {'conclusion': 'cancelled'}):
            with self.subTest(updates=updates), patch.dict(self.latest, updates):
                summary, calls = self.evaluate()
                self.assertIn('no longer a completed failure', summary)
                self.assertEqual(calls[-1], ('api', self.endpoint))

    def test_run_lookup_error_skips_rerun_and_summarizes_reason(self):
        summary = io.StringIO()
        error = subprocess.CalledProcessError(1, ['gh', 'api', self.endpoint])
        with patch.object(ci_auto_rerun, 'gh', side_effect=['[{"jobs":[]}]', error]) as command:
            with self.assertRaises(subprocess.CalledProcessError):
                ci_auto_rerun.process(self.run_data, self.repository, summary)
        command.assert_called_with('api', self.endpoint)
        self.assertEqual(command.call_count, 2)
        self.assertIn('Skipped: GitHub API or rerun command failed', summary.getvalue())

    def test_rerun_error_keeps_failed_jobs_and_decision_in_summary(self):
        summary = io.StringIO()
        pages = '[{"jobs":[{"name":"first failed job","conclusion":"failure"}]}]'
        responses = [pages, json.dumps(self.latest), OSError]
        with patch.object(ci_auto_rerun, 'gh', side_effect=responses):
            with self.assertRaises(OSError):
                ci_auto_rerun.process(self.run_data, self.repository, summary)
        self.assertIn('first failed job', summary.getvalue())
        self.assertIn('GitHub API or rerun command failed', summary.getvalue())
