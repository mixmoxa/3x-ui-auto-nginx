"""Share checksum-verified release downloads across local test runs."""
import fcntl
import hashlib
from pathlib import Path
import shutil
import tempfile


def prepare(digest, download, verify, archive, sidecar=None):
    """Prepare (target, URL) pairs and verify them before publishing a cache entry."""
    sources = (archive, sidecar) if sidecar else (archive,)
    targets, urls = zip(*sources)

    def fetch(paths):
        for path, url in zip(paths, urls):
            download(url, path)
        verify(*paths)

    cache = Path.home()/'.cache/3x-ui-auto-nginx'
    if not cache.is_dir():
        fetch(targets)
        return

    entry = cache/digest
    names = ('archive', 'sidecar')[:len(sources)]
    paths = tuple(entry/name for name in names)
    with (cache/(digest+'.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if entry.exists():
            try:
                verify(*paths)
            except (FileNotFoundError, ValueError):
                shutil.rmtree(entry)
        if not entry.exists():
            # Stage on the same filesystem and publish the archive and sidecar together.
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                staging = Path(tmp)
                fetch(tuple(staging/name for name in names))
                staging.rename(entry)
        for source, target in zip(paths, targets):
            shutil.copyfile(source, target)


def fetch_archive(target, url, digest, download, offline=None):
    def verify(path):
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'{target.name} checksum mismatch')

    if offline:
        shutil.copyfile(Path(offline)/target.name, target)
        verify(target)
    else:
        prepare(digest, download, verify, (target, url))
