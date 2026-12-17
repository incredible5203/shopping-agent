"""Transplant earlier proposal-only deltas onto the v10 build and the combined checkout trial."""
from difflib import SequenceMatcher
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy11 import ARM, v
import history8 as h
import choice8 as choice


def transplant(arm,name,earlier):
    c=v.c
    original=c.reduced().splitlines(keepends=True)
    revised=c.adjust(earlier,2).splitlines(keepends=True)
    src=v.variant(arm)
    edits=SequenceMatcher(None,original,revised,autojunk=False).get_opcodes()
    for change,i,j,x,y in reversed(edits):
        if change=='equal':continue
        for pad in (1,2,3,5,8):
            before=''.join(original[i-pad:j+pad])
            if src.count(before)==1:break
        replacement=''.join(original[i-pad:i]+revised[x:y]+original[j:j+pad])
        src=v.once(src,before,replacement)
    assert src!=v.variant(arm)
    path=v.LAB/(arm+'-'+name+'.py')
    path.write_text(src)
    return path


def rank():
    old=h.decisions(v.write('base'))
    results={}
    for name in ('control','enum','operation','price','evidence'):
        for arm in ('base',ARM):
            path=v.write(arm) if name=='control' else transplant(arm,name,h.proposal(v.c.control(),name))
            groups=h.compare(path,old)
            if arm=='base':expected=groups
            assert expected==groups
            results[arm+'-'+name]=dict(**v.c.info(path.read_text()),groups=groups)
    return results


def wording():
    old=choice.old
    tests=choice.tests
    groups={}
    out={}
    for name in ('original','sequence'):
        for arm in ('base',ARM):
            path=v.write(arm) if name=='original' else transplant(arm,name,tests['trial']['sequence'](v.c.control()))
            a=old['load'](path)
            grade=old['suite'](a)
            states=old['state_controls'](a)
            more=tests['supplemental'](a)
            seq=tests['stale'](a)
            groups[arm,name]=(grade,states,more,seq)
            assert groups[arm,name]==groups['base',name]
            previous,_,prior,_=groups['base','original']
            ungraded=[k for k,x in more.items() if x['pass'] is None]
            out[arm+'-'+name]=dict(**v.c.info(path.read_text()),
                 entries=choice.report['stats'](previous,grade),
                 additional=choice.report['stats'](prior,more),states=len(states),stale=seq,
                 ungraded_orders=sum(more[k]['bought'] and not prior[k]['bought'] for k in ungraded),
                 adverse_changed=sum(x['wire']!=prior[k]['wire'] for k,x in more.items() if k not in ungraded))
    return out


def reversals():
    import os
    os.environ['REPLICA_SHOPPER_SEED']='0'
    folder=Path(sys.argv[2]).resolve()/'smoke-single-v2-s0'
    receipts=[json.loads(line) for line in (folder/'calls.jsonl').read_text().splitlines()]
    result={}
    for arm in ('base',ARM):
        for name in ('control','operation','enum','price','evidence'):
            path=v.write(arm) if name=='control' else transplant(arm,name,h.proposal(v.c.control(),name))
            a=h.p.tape.load(path)
            items=[]
            h.p.tag(a,items)
            examples={}
            for task,label in h.p.TARGETS.items():
                world=v.c.read(next((folder/'worlds').glob('*-'+task+'.json')))
                rows=[r for r in receipts if r['episode'].endswith(':'+task)]
                items.clear()
                record=h.p.tape.run(a,world,rows)
                examples[label]=dict(record=record,proposals=items.copy())
            expected='base' if name=='control' else name
            assert examples==v.c.read(v.HERE.parent/'v8-plan/history.json')[expected]['examples']
            result[arm+'-'+name]=dict(**v.c.info(path.read_text()),examples=examples)
    return result


if __name__=='__main__':
    print(json.dumps({'rank':rank,'wording':wording,'reversals':reversals}[sys.argv[1]](),sort_keys=True,indent=2))
