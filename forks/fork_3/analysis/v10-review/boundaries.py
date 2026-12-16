"""Reproduce the two recorded build prefixes between terminal and consent."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'v10-build'


def main(work, source):
    pins = {k:(int(size),h) for k,size,h in
            (line.split() for line in (OLD/'out/build.txt').read_text().splitlines())}
    src = source.read_text()
    assert (len(src.encode()),sha256(src.encode()).hexdigest())==pins['terminal']
    for name in ('limits','receipt'):
        src = runpy.run_path(str(OLD/(name+'.py')))['patch'](src)
        raw = src.encode()
        assert (len(raw),sha256(raw).hexdigest())==pins[name]
        dest = work/name/'agent.py'
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            with dest.open('xb') as f:
                f.write(raw)
        assert dest.read_bytes()==raw
        print(name,*pins[name],flush=True)

    # Reuse the standard source checker and content-addressed input fingerprints.
    sys.path.insert(0,str(OLD))
    import stages
    for name in ('limits','receipt'):
        folder = work/name
        mod = stages.reader()
        mod.ProcessPoolExecutor = stages.Reuse
        sys.argv = ['compare',str(folder/'agent.py'),pins[name][1],str(folder/'gate'),'--jobs','8']
        mod.main()


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
