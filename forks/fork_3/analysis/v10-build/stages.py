"""Run the standard recovery comparison on isolated development stages.

Share the source fingerprints for identical inputs by content hash. Each stage
uses a new comparison module, input, distribution, and report directory.
"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import importlib.util
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
READER = HERE.parent / 'v8-recovery/compare.py'
cache = {}


def reader():
    spec = importlib.util.spec_from_file_location('compare', READER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class Reuse(ProcessPoolExecutor):
    def map(self, fn, paths):
        jobs = {}
        for path in paths:
            key = sha256(path.read_bytes()).hexdigest()
            if key not in cache:
                jobs[key] = self.submit(fn, path)
        for key, job in jobs.items():
            value = job.result()
            assert value is None or value[0] == key
            cache[key] = value
        for path in paths:
            yield cache[sha256(path.read_bytes()).hexdigest()]


def run(root, names):
    build = runpy.run_path(str(HERE/'build.py'))
    parent = (root.parent/'N2/agent.py').read_text()
    assert sha256(parent.encode()).hexdigest()=='5025989c9b36df99ff805e104d341487b87064b4e9874e14ac9bfb52e9ef56d8'
    for name in names:
        source = parent
        for step in build['STAGES'][name][1:]:
            source = runpy.run_path(str(HERE/(step+'.py')))['patch'](source)
        path = root/name/'agent.py'
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            with path.open('xb') as f:
                f.write(source.encode())
        assert source.encode() == path.read_bytes()
    for name in names:
        path = root/name/'agent.py'
        signature = sha256(path.read_bytes()).hexdigest()
        print(name, path.stat().st_size, signature, flush=True)
        compare = reader()
        compare.ProcessPoolExecutor = Reuse
        sys.argv = ['compare',str(path),signature,str(path.parent/'gate'),'--jobs','7']
        compare.main()


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    run(Path(sys.argv[1]).resolve(), sys.argv[2:])
