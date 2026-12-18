"""Repeat the rejected pilot in isolation, preserving the later decision reports."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy24 import v,ARM,PIN
from batch24 import tasks


def run(paid,workers):
    code='CFLT'
    pin=v.c.info(v.variant(code))['sha256']
    names=[k for k,_ in tasks(paid) if k not in ('paths24','reach24')]
    assert len(names)==52
    result={}
    with tempfile.TemporaryDirectory(dir=v.HERE.parent) as temp:
        folder=Path(temp)
        for file in v.HERE.glob('*.py'):
            text=file.read_text()
            if file.name=='anatomy24.py':
                text=v.swap(text,"ARM='"+ARM+"'","ARM='"+code+"'")
                text=v.swap(text,PIN,pin)
                text=v.swap(text,'field_halt interview_summary','interview_summary')
            (folder/file.name).write_text(text)
        (folder/'out').mkdir()
        subprocess.run([sys.executable,'-IB',str(folder/'batch24.py'),paid,workers,*names],
                       check=True,stdout=sys.stderr)
        for name in names:
            report=v.c.read(folder/'out'/(name+'.json'))
            row=result[name]=dict(sha256=sha256(json.dumps(report,sort_keys=True).encode()).hexdigest())
            if name.startswith('kept-'):
                row['comparison']=report
            elif name.startswith('final-') or name in ('fresh-consent','new-consent'):
                row['trial']=report[code]['totals']
    return result


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2]),sort_keys=True))
