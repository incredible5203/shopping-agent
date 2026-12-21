"""Replay both numbered sources on the four later checkout studies and preserve v95 differences."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import json,lzma,runpy,sys

HERE=Path(__file__).resolve().parent
F=HERE.parent.parent
J=HERE.parent/'v97-plan'
C=runpy.run_path(str(J/'cross-Codex.py'))
L=runpy.run_path(str(J/'language-Codex.py'))
R,W=C['R'],L['W']
Q,D,sha,pack=[R[k] for k in ('Q','D','sha','pack')]
pins={'v95':'3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82',
      'v96':'16b4c48a49e1fadce7a26a3dead9fc279f00f7ea3f2fd8d1026baad2103de740'}
def panels():
    m,cs,_=D['K']['panel']('lamps')
    return {'follow':('window',m,W['extra'](cs)),
            'language':('language',m,L['cases'](cs)),
            'recovery':('recovery-joint',R['visit'],R['cases']()),
            'cross':('cross',R['visit'],C['cases']())}
def reference(group):
    stem,_,cs=decks[group]
    f=J/(stem+'-Codex.json')
    doc=json.loads(f.read_bytes())
    raw=Path(str(f)+'.xz').read_bytes()
    assert sha(raw)==doc['archive']
    data=json.loads(lzma.decompress(raw))
    language=group in ('follow','language')
    assert sha(pack(cs))==doc['additional' if language else 'inputs']
    if language:data=data['follow']
    assert data['base96'].keys()==cs.keys()
    return data['base96'],data['window']
def visit(group):
    _,m,cs=decks[group]
    previous,_=reference(group)
    rows={}
    for version in ('v96','v95'):
        pair=Q['load'](str(F/('agent_'+version+'.py')))
        for k in sorted(cs,reverse=version=='v95'):
            outcome=D['M']['visit'](m,pair,cs[k])
            if version=='v96':
                assert outcome==previous[k],(group,k)
            elif outcome!=previous[k]:
                rows[k]=outcome
    print(group,len(cs),len(rows),flush=True)
    return group,rows
def summary(diff):
    results={}
    for group,(_,_,cs) in decks.items():
        current,trial=reference(group)
        old=current|diff[group]
        assert old.keys()==current.keys()
        stats={}
        for k,c in cs.items():
            b=old[k]
            variants={'v95':b,'v96':current[k],'trial':trial.get(k,current[k])}
            for label,t in variants.items():
                counts=Q['summarize'](c,b,t)
                result=t['result']
                counts['wrong_payment']=int(bool(result['paid'] and not c['expected']['paid']))
                counts['missed']=int(bool(not result['paid'] and c['expected']['paid']))
                counts['correct_sale']=int(bool(result['paid'] and counts['correct']))
                counts['forbidden_write']=int(bool(result['writes'] and not c['expected']['writes']))
                for scope in ('all','script/'+c['script'],'shape/'+c['shape'],'route/'+c['route']):
                    stats.setdefault(scope,{}).setdefault(label,Counter()).update(counts)
        results[group]=dict(inputs=sha(pack(cs)),frozen95=sha(pack(old)),frozen96=sha(pack(current)),
                          trial=sha(pack(current|trial)),results=stats)
    return results
def matched(diff):
    # All four histories share the same order, fee, first two answers and action budget.
    rows={}
    for group in ('recovery','cross'):
        frozen,trial=reference(group)
        rows[group]={'v95':frozen|diff[group],'v96':frozen,'trial':frozen|trial}
    positive=sorted(k for k in decks['recovery'][2] if k.startswith('positive/'))
    assert len(positive)==48 and set(diff['recovery'])==set(positive)
    assert all(not diff[g] for g in ('cross','follow','language'))
    def contract(c):
        return {k:v for k,v in c.items() if k not in ('answers','script','goal','expected')}|{'prior':c['answers'][:-1]}
    result={}
    for tag in ('fee_condition','allow','ask','conditional'):
        group='recovery' if tag=='fee_condition' else 'cross'
        counts=Counter()
        for k in positive:
            key=k if group=='recovery' else tag+'/'+k
            c=decks[group][2][key]
            assert contract(c)==contract(decks['recovery'][2][k])
            assert c['postage']==37
            counts['expected_payments']+=int(bool(c['expected']['paid']))
            for label,obs in rows[group].items():
                row=obs[key]
                assert row['result']['writes']==c['expected']['writes']
                counts[label]+=int(bool(row['result']['paid']))
        result[tag]=dict(answer=c['answers'][-1],visits=len(positive),payments=counts)
        assert counts['v95']==48 and counts['v96']==(0 if group=='recovery' else 48)
        assert counts['trial']==counts['expected_payments']==(48 if tag=='allow' else 0)
    return result

if __name__=='__main__':
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for v,pin in pins.items():assert sha((F/('agent_'+v+'.py')).read_bytes())==pin
    decks=panels()
    target=HERE/'recheck-Codex.json.xz'
    if sys.argv[1:]==['--regenerate']:
        with get_context('fork').Pool(4) as workers:diff=dict(workers.map(visit,decks))
        raw=lzma.compress(pack(diff),preset=4)
        target.write_bytes(raw)
    else:
        assert sys.argv[1:] in ([],['--check'],['--rescore'])
        raw=target.read_bytes()
        diff=json.loads(lzma.decompress(raw))
    report=dict(pins=pins,archive=sha(raw),groups=summary(diff),matched=matched(diff))
    assert sum(g['results']['all']['v95']['n'] for g in report['groups'].values())==3408
    for g,v in report['groups'].items():
        for label,r in v['results']['all'].items():
            assert not any(r[k] for k in ('lost','new','extra','local','contacts','writes','missed','forbidden_write'))
            print(g,label,*(r[k]for k in ('n','correct','wrong_payment','missed','tracking','unfinished','gains','lost','new','extra','local','contacts','writes','correct_sale')))
    if sys.argv[1:] in (['--regenerate'],['--rescore']):target.with_suffix('').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert report==json.loads(target.with_suffix('').read_bytes())
