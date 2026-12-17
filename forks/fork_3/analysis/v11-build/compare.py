"""Use the existing comparison unchanged with scratch space under this experiment."""
from hashlib import sha256
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STAGES = runpy.run_path(str(HERE.parent / 'v10-build/stages.py'))


class Fingerprints(ProcessPoolExecutor):
    """Only reuse metrics for identical file bytes in this process."""
    saved = {}

    def map(self, fn, paths):
        jobs = {}
        for path in paths:
            digest = sha256(path.read_bytes()).hexdigest()
            if digest not in self.saved:
                jobs[path] = self.submit(fn, path)
        for path in paths:
            if path in jobs:
                result = jobs[path].result()
                if result:
                    self.saved[result[0]] = result
            digest = sha256(path.read_bytes()).hexdigest()
            if digest not in self.saved:
                # A concurrent build can change a working source after enumeration.
                result = fn(path)
                assert result is None or result[0] == digest
                self.saved[digest] = result
            yield self.saved[digest]


def run(path, out):
    src = path.read_bytes()
    assert len(src) < 900000
    compile(src.decode('utf-8'), str(path), 'exec')
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=HERE, prefix='compare-') as tmp:
        local = Path(tmp) / 'agent.py'
        local.write_bytes(src)
        checker = STAGES['reader']()
        checker.ProcessPoolExecutor = Fingerprints
        checker.compare(local, out, 7)
        assert local.read_bytes() == path.read_bytes() == src
        assert (local.parent / 'dist/agent.py').read_bytes() == src
        print('checked', path, sha256(src).hexdigest(), flush=True)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2:
        raise SystemExit('Pass isolated source files with assertions enabled')
    commands = (line.strip() for line in sys.stdin) if sys.argv[1:] == ['-'] else sys.argv[1:]
    for target in commands:
        if target == 'quit':
            break
        source = Path(target).resolve()
        run(source, source.parent / 'gate')
