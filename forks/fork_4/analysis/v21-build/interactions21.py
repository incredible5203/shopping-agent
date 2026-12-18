"""Recheck both historical choice groups independently of the comparison's ranking setup."""
from pathlib import Path
import json
import runpy
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL,FILES,HERE,actual,plan,v

def run():
    old=HERE.parent/'v7-plan'
    api=runpy.run_path(str(old/'interactions.py'))
    test=runpy.run_path(str(old/'choice/probe.py'))
    sys.path.insert(0,str(HERE.parent/'v6-build'))
    import execution
    reference=v.c.read(v.HERE/'out'/(plan.ARM+'.json'))['checks']['interactions']['selected']
    report={}
    api['v'].TMP.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=api['v'].TMP) as folder:
        legacy=api['v'].write('v6',Path(folder))
        for label,path in dict(v6=legacy,v20=CONTROL,**FILES).items():
            if label in FILES:
                actual(path)
            a=execution.w.load(path)
            data={'choice':test['prior']['suite'](a),'supplement':test['supplemental'](a)}
            if label=='v6':
                original=data
            result={}
            for name,rows in data.items():
                changed=api['changes'](original[name],rows)
                assert not changed,(label,name,changed)
                result[name]=dict(n=len(rows),passed=sum(r['pass'] is True for r in rows.values()),
                                  digest=api['digest'](rows))
                assert all(reference[name][k]==x for k,x in result[name].items()),(label,name,result[name])
            report[label]=dict(sha256=a.source_digest,groups=result)
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
