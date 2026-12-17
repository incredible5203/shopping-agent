"""Recompute the original 37 variants in parallel, then apply the original grader unchanged."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import multiprocessing
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import controls

original=runpy.run_path
matrix_file=controls.v.HERE.parent/'v7-plan/matrix.py'


def evaluate(file):
    return sha256(file.read_bytes()).digest(), original(str(matrix_file))['run'](file)


def load(path,*args,**kwargs):
    api=original(path,*args,**kwargs)
    if Path(path).resolve()!=matrix_file:
        return api
    generate=api['matrix']
    trials=api['v']
    def parallel(extra):
        assert not extra
        labels=list(trials.read(matrix_file.with_suffix('.json')))
        assert len(labels)==37
        with tempfile.TemporaryDirectory(dir=trials.TMP) as folder:
            inputs=[]
            for label in labels:
                path=Path(folder)/(label+'.py')
                path.write_text(trials.trial(label))
                inputs.append(path)
            with ProcessPoolExecutor(max_workers=5,mp_context=multiprocessing.get_context('fork')) as pool:
                results={}
                for label,(digest,rows) in zip(labels,pool.map(evaluate,inputs),strict=True):
                    results[label]=(digest,rows)
                    print('measured',label,file=sys.stderr,flush=True)
            selected=controls.previous.b.p.r.ARM
            def measured(file):
                label=selected if file.stem not in results else file.stem
                expected,rows=results.pop(label)
                assert sha256(file.read_bytes()).digest()==expected
                return rows
            with patch.dict(generate.__globals__,run=measured):
                outcome=generate(extra)
            assert not results
            return outcome
    api['matrix']=parallel
    return api


if __name__=='__main__':
    with patch.object(runpy,'run_path',load):
        controls.run(sys.argv[1],'matrix',None)
