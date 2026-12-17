"""Measure public feature contrasts on separate builds. Never evaluate a projection as the candidate."""
import contextlib
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/'v13-review'
FINAL='4e6e2dd5d153eb65bddfef064586c4a4f7a69a95a6e5c9cd8e57e4e6dbb29b63'
RECIPES={
    'N':'abcq','NA':'a','NB':'b','NQ':'q','NC':'c','ND':'q','NE':'s','NQR':'s',
    'NAB':'b','NABQ':'q','NABQC':'c','NABQCD':'q','NABQCDE':'s',
    'NBQCDER':'a','NAQCDER':'b','NABCDE':'q','NABQDER':'c','NABQCER':'q','NABQCDR':'s',
    'NABQCDER':'abcqs','coverage':'c','one_page':'c'
}


def trial(job):
    parent,stage,checks=job
    build=runpy.run_path(str(HERE/'build.py'))['build']
    with contextlib.redirect_stdout(io.StringIO()):
        if stage in ('coverage','one_page'):
            partial=build(parent,'NABQ').decode()
            partial=runpy.run_path(str(HERE/'discovery.py'))['apply'](partial,reads=stage!='coverage')
            if stage=='one_page':
                assert partial.count('if pages>2:')==1
                partial=partial.replace('if pages>2:', 'if pages>1:')
            raw=partial.encode()
        else:
            raw=build(parent,stage)
    pin=sha256(raw).hexdigest()
    if stage=='NABQCDER':
        assert pin==FINAL
    result=dict(sha256=pin,bytes=len(raw))
    with tempfile.TemporaryDirectory() as work:
        source=Path(work)/'agent.py'
        source.write_bytes(raw)
        for key in checks:
            if key=='s':
                sys.path.insert(0,str(HERE/'independent'))
                from successor import new_cases, store, review
                with contextlib.redirect_stdout(io.StringIO()):
                    panel=review(source,pin,new_cases(),store)['summary']
                result['fresh_30']={k:panel[k] for k in ('n','v14','wrong','lost')}
                continue
            reader={'a':REVIEW/'receipts/check.py','b':HERE/'duty-tests/check.py',
                    'q':HERE/'basket-tests/check.py','c':HERE/'cold.py'}[key]
            proc=subprocess.run([sys.executable,'-IB',reader,source,pin],stdout=subprocess.PIPE,timeout=500)
            d=json.loads(proc.stdout)
            # The receipt reader also exits 1 on measured misses in a withdrawal.
            assert proc.returncode==(int(bool(d['mismatches'])) if key=='a' else 0),(stage,key)
            if key=='a':
                result['terms']=d['counts']['candidate']
            elif key=='q':
                result['basket']={k:v['correct'] for k,v in d['summary'].items()}
                result['empty']=sum(v['empty'] for v in d['summary'].values())
            elif key=='b':
                result['stock']=d['all']['passed']
                result['requests']=d['all']['models']
            else:
                result['search']={k:d[k] for k in ('passed','good_orders','total_store','total_models','lost')}
                result['close']=d['no_read']['matched']
        assert sha256(source.read_bytes()).hexdigest()==pin
    print(stage,pin[:10],flush=True,file=sys.stderr)
    return stage,result


if __name__=='__main__':
    assert __debug__
    parent=Path(sys.argv[1]).resolve()
    with ProcessPoolExecutor(max_workers=3) as pool:
        out=dict(pool.map(trial,[(parent,k,v) for k,v in RECIPES.items()]))
    print(json.dumps(out,indent=2))
