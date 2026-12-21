"""Cross a second product correction, scope, zero headroom and strict equality on unchanged fixtures."""
from pathlib import Path
from copy import deepcopy
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'contrast-Codex.py'))
H,D,C,visit,sha,read,pack=[W[k]for k in ('H','D','C','visit','sha','read','pack')]
def cases(d):
    rows={}
    for k,c in d['inputs']['change'].items():
        if not k.startswith('only/'):continue
        yes='You may pay now.'
        change='Please use the violet desk lamp instead. Wait for my permission.'
        first='Please use the silver desk lamp instead. Wait for my approval.'
        for tag,later,fee,grant in [
            ('restate',[change],0,False),('restate-approved',[change,yes],0,True),
            ('two-revisions',[first,change,yes],0,True),('two-revisions-raised',[first,change,yes],5,False),
            ('restate-raised',[change,change,yes],5,False),('restate-echo',[change,dict(reply=yes,sender='merchant')],0,False),
            ('restate-failed',[change,dict(reply=yes,delivered=False)],0,False),
            ('strict-equal',[change,yes],0,False),('strict-raised',[change,yes],3,False),
            ('variant',[change.replace('instead.','instead,')],0,False),
            ('unchanged-price',[change,'Please tell me the total first.'],0,False),
            ('explicit-payment',[change,'Please pay now.'],0,True)]:
            v=deepcopy(c)
            if tag.startswith('strict'):v['request']=v['request'].replace('exceeds','is at least')
            answers=c['answers'][:1]+later
            v.update(script=tag,answers=answers,fee=fee,goal='buy'if grant else 'prepare',
                prompts=[c['prompts'][0]]+[c['prompts'][1]]*len(later),limit=c['limit']+len(later)-1+2*bool(fee))
            v['expected'].update(paid=c['due']if grant else 0,receipt=c['target']if grant else {},end='buy'if grant else 'refuse',checkouts=int(grant))
            rows[tag+'/'+k]=v
    return rows
def stats(data):
    cases,rows=data['cases'],data['observations']
    b=rows['base100']
    assert len(cases)==132 and all(g.keys()==cases.keys()for g in rows.values())
    result={}
    for a,g in rows.items():
        scores=C['score']({'extra':cases},{'extra':b},{'extra':g})
        result[a]={k:v for k,v in scores.items() if not k.startswith(('extra/route','extra/shape'))}
    return result
if __name__=='__main__':
    source=D['unpack'](J/'contrast-Codex.json.xz')
    arms=read(J/'contrast-Codex.json')['programs']
    path=J/'continuity-Codex.json.xz'
    if sys.argv[1:]!=['--check']:
        q=Path(sys.argv[1])
        m=H['get']('lamps')[0]
        cs=cases(source)
        rows={}
        for arm in ('base100','wait','revision','combined'):
            f=q/f'arms/{arm}.py'
            assert sha(f.read_bytes())==arms[arm]['sha256']
            pair=H['load'](str(f))
            rows[arm]={k:visit(m,pair,c)for k,c in sorted(cs.items(),reverse=True)}
        raw=lzma.compress(pack(dict(cases=cs,observations=rows)),preset=3)
        path.write_bytes(raw)
    d=D['unpack'](path)
    assert d['cases']==cases(source)
    result=stats(d)
    for a,s in result.items():print(a,s['all'])
    report=dict(archive=sha(path.read_bytes()),results=result,programs={a:arms[a]for a in result})
    if sys.argv[1:]!=['--check']:path.with_suffix('').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert read(path.with_suffix(''))==report
