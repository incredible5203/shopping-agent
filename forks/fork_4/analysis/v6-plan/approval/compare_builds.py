"""Re-run the same public checks against selected combined planning artifacts."""
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
probe=runpy.run_path(str(HERE/'probe.py'))
experiments=runpy.run_path(str(HERE.parent/'experiments.py'))
OPEN=probe['OPEN']


def score(a):
    rows={name:OPEN[name](a) for name in ('entries','seeded','ending')}
    fn=OPEN['entries']
    samples=fn.__globals__['samples']
    try:
        fn.__globals__['samples']=lambda *_:probe['examples']()
        rows['entry']=fn(a)
    finally:
        fn.__globals__['samples']=samples
    rows['cross']=probe['cross'](a)
    return rows


def main():
    variants=sys.argv[1:] or ['FctDR','FtDR']
    out={}
    base=Path('/tmp/oro-f4-v1')
    base.mkdir(exist_ok=True,mode=0o700)
    with tempfile.TemporaryDirectory(dir=base)as folder:
        for key in ['v5']+variants:
            path=experiments['write'](Path(folder),key)
            a=probe['EVENT'].load(path)
            rows=score(a)
            if key=='v5':
                assert a.source_digest==probe['PIN']
                ref=rows
            out[key]=dict(sha256=a.source_digest,bytes=path.stat().st_size,
              summaries={g:probe['compare'](tests,ref[g]) for g,tests in rows.items()},
              changes={g:{name:r for name,r in tests.items() if r!=ref[g][name]}for g,tests in rows.items()})
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main()
