"""Run the historical readers independently. Keep completed review exits visible."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v10-build'


def run(path, stages, jobs):
    path = path.resolve()
    data = path.read_bytes()
    pin = sha256(data).hexdigest()
    assert len(data) < 900000
    dest = path.parent
    for stage in stages:
        reg = stage in ('suite', 'replay')
        args = [path,pin]
        if reg:
            reader = HERE.parent/'v8-build/regression.py'
            args += ['--only',stage,'--jobs',jobs]
        elif stage == 'archived':
            reader = HERE.parent/'v8-recovery/archived.py'
            args.append(dest/'archived.json')
        else:
            reader = (HERE if stage=='trace' else OLD)/(stage+'.py')
            if stage == 'audit':
                args.append(dest/'audit.json')
        log = dest/('trace-v11.log' if stage=='trace' else stage+'.log')
        with log.open('x') as out:
            ret = subprocess.run([sys.executable,'-I','-B',str(reader),*map(str,args)],
                                 stdout=out,stderr=subprocess.STDOUT,timeout=3600)
        print(stage,pin,ret.returncode,flush=True)
        if reg and ret.returncode in (0,1):
            folder = Path(log.read_text().splitlines()[0])
            result = json.loads((folder/'result.json').read_text())
            assert result['complete'] and result['sha256']==pin
            raw = (folder/(stage+'.json')).read_bytes()
            assert json.loads(raw)['sha256']==pin
            with (dest/(stage+'.json')).open('xb') as f:
                f.write(raw)
        elif stage=='audit' and ret.returncode==1 and (dest/'audit.json').is_file():
            assert json.loads((dest/'audit.json').read_bytes())['proposal']==pin
            print('Review required: detached proposal disagreed',flush=True)
        else:
            assert ret.returncode==0, log
            if stage=='trace':
                trace = Path(log.read_text().splitlines()[-1].split(' ',1)[0])
                raw = trace.read_bytes()
                assert json.loads(raw)['sha256']==pin
                with (dest/'trace.json').open('xb') as f:
                    f.write(raw)
        assert path.read_bytes()==data


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('source',type=Path)
    arg.add_argument('stages',nargs='+',choices=['replay','suite','archived','audit','trace'])
    arg.add_argument('--jobs',type=int,default=5)
    a = arg.parse_args()
    run(a.source,a.stages,a.jobs)
