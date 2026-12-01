"""Local fixtures for the shared release artifact cache."""
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

import artifact_cache
import release_contract
import test_real_integration as integration


class ArtifactCache(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(Path, 'home', return_value=self.root))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.cache = self.root/'.cache/3x-ui-auto-nginx'
        self.target = self.root/'fixture.gz'
        self.payload = b'official archive'
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.download = Mock(side_effect=lambda url, target: target.write_bytes(self.payload))

    def fetch(self, digest=None, offline=None):
        artifact_cache.fetch_archive(self.target, 'fixture URL', digest or self.digest,
                                     self.download, offline)
        self.assertEqual(self.target.read_bytes(), self.payload)
        self.target.unlink()

    def test_missing_cache_downloads_directly(self):
        self.fetch()
        self.fetch()
        self.assertEqual(self.download.call_count, 2)
        self.download.assert_called_with('fixture URL', self.target)
        self.assertFalse(self.cache.exists())

    def test_cold_warm_and_new_digest(self):
        self.cache.mkdir(parents=True)
        self.fetch()
        self.assertEqual(self.download.call_count, 1)
        self.fetch()
        self.assertEqual(self.download.call_count, 1)
        original = self.payload
        self.payload = b'updated archive'
        self.fetch(hashlib.sha256(self.payload).hexdigest())
        self.assertEqual(self.download.call_count, 2)
        self.payload = original
        self.fetch()
        self.assertEqual(self.download.call_count, 2)

    def test_corrupt_cached_archive_is_replaced_once(self):
        self.cache.mkdir(parents=True)
        self.fetch()
        (self.cache/self.digest/'archive').write_bytes(b'corrupt')
        self.fetch()
        self.fetch()
        self.assertEqual(self.download.call_count, 2)

    def test_failed_download_or_verification_leaves_only_lock(self):
        self.cache.mkdir(parents=True)
        successful_download = self.download.side_effect
        for error in (OSError, ValueError):
            with self.subTest(error=error):
                def fail(url, target):
                    target.write_bytes(b'partial or corrupt')
                    if error is OSError:
                        raise OSError('download failed')

                self.download.side_effect = fail
                with self.assertRaises(error):
                    self.fetch()
                self.assertEqual(list(self.cache.iterdir()), [self.cache/(self.digest+'.lock')])
                self.assertFalse(self.target.exists())
        self.download.side_effect = successful_download
        self.fetch()
        self.assertEqual(self.download.call_count, 3)

    def test_concurrent_processes_download_once(self):
        self.cache.mkdir(parents=True)
        context = multiprocessing.get_context('fork')
        start = context.Barrier(2)
        downloads = self.root/'downloads'

        def worker(index):
            def download(url, target):
                with downloads.open('a') as log:
                    log.write('download\n')
                time.sleep(0.2)
                target.write_bytes(self.payload)

            start.wait(timeout=5)
            target = self.root/f'worker-{index}.gz'
            artifact_cache.fetch_archive(target, 'fixture URL', self.digest, download)
            self.assertEqual(target.read_bytes(), self.payload)

        processes = [context.Process(target=worker, args=(index,)) for index in range(2)]
        for process in processes:
            process.start()
        try:
            for process in processes:
                process.join(timeout=10)
                self.assertEqual(process.exitcode, 0)
        finally:
            for process in processes:
                if process.is_alive():
                    process.terminate()
                process.join()
        self.assertEqual(downloads.read_text(), 'download\n')

    def test_explicit_offline_archive_takes_priority(self):
        self.cache.mkdir(parents=True)
        self.fetch()
        offline = self.root/'offline'
        offline.mkdir()
        archive = offline/self.target.name
        with self.assertRaises(FileNotFoundError):
            self.fetch(offline=offline)
        archive.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
            self.fetch(offline=offline)
        archive.write_bytes(self.payload)
        self.fetch(offline=offline)
        self.assertEqual(self.download.call_count, 1)

    def test_panel_sidecar_and_explicit_sources(self):
        self.cache.mkdir(parents=True)
        archive, sidecar = self.root/'x-ui.tar.gz', self.root/'x-ui.sha256'
        checksum = self.digest+'  x-ui-linux-amd64.tar.gz\n'
        offline = self.root/'offline'
        offline.mkdir()
        candidate = self.root/'candidate'
        candidate.mkdir()
        descriptor = candidate/'candidate.json'
        descriptor.write_text(json.dumps({'version':'v3.10.0', 'arch':'amd64', 'sha256':self.digest}))
        baseline = {'version':'v3.10.0', 'archives':{'amd64':self.digest}, 'xray':'26.1.1'}

        def download(url, target):
            target.write_bytes(checksum.encode() if url.endswith('.sha256') else self.payload)

        with (patch.object(release_contract, 'baseline', return_value=baseline),
              patch.object(integration, 'download', side_effect=download) as fetch):
            integration.prepare_panel(archive, sidecar, release_contract.selection())
            integration.prepare_panel(archive, sidecar, release_contract.selection())
            self.assertEqual(fetch.call_count, 2)
            (self.cache/self.digest/'sidecar').write_text('corrupt')
            integration.prepare_panel(archive, sidecar, release_contract.selection())
            self.assertEqual(fetch.call_count, 4)
            with patch.dict(os.environ, {'INTEGRATION_ARTIFACTS':str(offline)}):
                with self.assertRaises(FileNotFoundError):
                    integration.prepare_panel(archive, sidecar, release_contract.selection())
                (offline/archive.name).write_bytes(self.payload)
                (offline/sidecar.name).write_text('corrupt')
                with self.assertRaisesRegex(ValueError, 'sidecar mismatch'):
                    integration.prepare_panel(archive, sidecar, release_contract.selection())
                with patch.dict(os.environ, {'UPSTREAM_CANDIDATE':str(descriptor)}):
                    (candidate/archive.name).write_bytes(self.payload)
                    candidate_checksum = checksum.replace('  ', ' *')
                    (candidate/sidecar.name).write_text(candidate_checksum)
                    integration.prepare_panel(archive, sidecar, release_contract.selection())
                    self.assertEqual(sidecar.read_text(), candidate_checksum)
                    (candidate/archive.name).write_bytes(b'corrupt candidate')
                    with self.assertRaisesRegex(ValueError, 'archive digest mismatch'):
                        integration.prepare_panel(archive, sidecar, release_contract.selection())
            self.assertEqual(fetch.call_count, 4)
