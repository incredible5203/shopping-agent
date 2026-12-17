"""Recheck the prior choice wording proposal with both current checkout treatments."""
import json
from pathlib import Path
import runpy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity as c
import economy

P=c.HERE.parent/'v7-plan'/'choice'
report=runpy.run_path(str(P/'report.py'))
tests=report['P']
old=report['old']
retry=runpy.run_path(str(c.HERE/'retry/retry.py'))

def run():
    output={}
    groups={}
    for name in ('base','trial','choice','joint'):
        src=c.control()
        if name in ('trial','joint'):
            src=retry['apply'](src)
        if name in ('choice','joint'):
            src=tests['trial']['sequence'](src)
        src=c.adjust(src,2)
        if name in ('trial','joint'):
            src=economy.apply(src,'issue')
        if name=='trial':
            assert c.info(src)==c.read(c.HERE/'trial.json')
        path=c.LAB/('choice-'+name+'.py')
        path.write_text(src)
        a=old['load'](path)
        grade=old['suite'](a)
        states=old['state_controls'](a)
        more=tests['supplemental'](a)
        seq=tests['stale'](a)
        groups[name]=(grade,states,more,seq)
        previous,_,prior,_=groups['base']
        result=report['stats'](previous,grade)
        supplement=report['stats'](prior,more)
        ungraded=[k for k,x in more.items() if x['pass'] is None]
        output[name]=dict(**c.info(src),entries=result,additional=supplement,states=len(states),stale=seq,
                          ungraded_orders=sum(more[k]['bought'] and not prior[k]['bought'] for k in ungraded),
                          adverse_changed=sum(x['wire']!=prior[k]['wire'] for k,x in more.items() if k not in ungraded))
    assert groups['base']==groups['trial']
    assert groups['choice']==groups['joint']
    return output

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
