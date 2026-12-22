"""Reconstruct the proposed program, independently reconcile every panel and lock the decision."""
from pathlib import Path
import ast,sys,runpy,json,lzma,csv
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v109-build'
P=A/'v109-plan'
F=A.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
I,read,sha=T['I'],T['read'],T['sha']
freeze='94df34b2afeda42b5cf805ae291addc43def5536'
def doc(n):return read(J/(n+'-Codex.json'))
def raw(n):return (J/(n+'-Codex.json.xz')).read_bytes()
def data(n):return json.loads(lzma.decompress(raw(n)))
def module(n):return runpy.run_path(str(J/(n+'-Codex.py')))
def check():
    source=(F/'agent_v109.py').read_bytes()
    assert source==I['git']('show',freeze+':forks/fork_2/agent_v109.py')
    for f in ('agent.py','dist/agent.py'):
        assert source==I['git']('show',freeze+':forks/fork_2/'+f)
    assert sha(source)==I['PIN']==doc('residual')['program']==doc('graph')['source']
    assert read(F/'agent_v109.json')['artifact']==dict(bytes=len(source),sha256=sha(source))
    variants=T['variants'](source)
    meta={}
    for a,s in variants.items():
        b=s.encode()
        compile(b,'trial.py','exec')
        assert len(b)<900000
        meta[a]=dict(bytes=len(b),sha256=sha(b),room=899999-len(b))
    assert meta==doc('pilot')['programs']
    old,new=ast.parse(source),ast.parse(variants['bundle'])
    I['method'](new,'note_reply').body=I['method'](old,'note_reply').body
    assert ast.dump(new)==ast.dump(old) and b'swap_at'not in source
    chosen=meta['bundle']
    assert chosen['bytes']==899689
    for n in ('residual','repeat','first','ledger','routes','branches','initial','pilot','combined','cross','causes','duty','price-check','effort','products','full-bundle','screen-bundle','dialogue'):
        assert sha(raw(n))==doc(n)['archive'],n
    assert sha(raw('cases'))==doc('ledger')['cases']
    assert doc('residual')['classes']==dict(correct=34624,edit_only=16)
    assert doc('ledger')['count']==16 and doc('ledger')['calls']==4704
    assert doc('repeat')==module('repeat')['compare'](raw('repeat'))
    assert module('transition')['generate']()==(J/'transition-Codex.tsv').read_text()
    assert doc('graph')['fields']==614 and doc('flow')['counts']['loads']==45439
    assert doc('branches')==module('branches')['audit'](raw('branches'))
    assert all(r['base109']==r['bundle']for r in doc('branches')['paths'].values())
    rows=list(csv.DictReader((J/'timing-Codex.tsv').read_text().splitlines(),delimiter='\t'))
    assert len(rows)==2496 and sum(t['completed_answers']=='2'for t in rows)==2112
    R=module('revisions')
    for n in ('initial','pilot','combined'):
        t,table=R['score'](raw(n))
        assert t==doc(n)and table==(J/(n+'-Codex.tsv')).read_text()
        assert all(m==meta[a]for a,m in t['programs'].items())
    assert doc('initial')['digests']['base109']==doc('combined')['digests']['base109']
    assert doc('cross')==module('cross')['score'](raw('cross'))
    for n,fn in (('causes','audit'),('duty','verify')):
        t,lines=module(n)[fn](raw(n))
        assert t==doc(n)and lines==(J/(n+'-Codex.tsv')).read_text()
    assert doc('duty')['program']==chosen['sha256']
    assert doc('price-check')==module('price-check')['score'](raw('price-check'))
    assert doc('price-check')['stats']['both']['correct']==116
    assert doc('effort')['cpu']['all']['n']==6168 and doc('causes')['effort']['more_visits']==270
    pilot=doc('pilot')['stats']
    rejected={a:pilot[a]['all']['lost']for a in ('broad','reserve','empty','unpriced')}
    assert list(rejected.values())==[36,4,22,24]
    c=doc('combined')
    assert all(c['digests'][a]==c['digests']['base109']for a in ('merged','compact'))
    assert all([a,i]in c['orders']for a in ('bundle','base109')for i in range(3))
    for n,target in [('combined',(2056,1856,312,184,0,16,864)),('cross',(624,552,176,24,0,48,336))]:
        for a,g in doc(n)['stats'].items():
            assert doc(n)['programs'][a]==meta[a]
            s=g['all']
            assert not any(s[k]for k in ('lost','new','added_charge','added_edit','altered_write','more','contacts','prompts','extra','lost_payment','wrong_item','unfinished'))
        assert tuple(doc(n)['stats']['bundle']['all'][k] for k in ('n','correct','gain','charge','edit','miss','valid'))==target
    armgains={a:g['all']['gain']for a,g in c['stats'].items()}
    assert [armgains[a]for a in ('language','actor','eta','cancel','immediate','paired')]==[144,24,64,64,16,128]
    combined=data('combined')
    won=lambda a:{(n,k)for n,g in combined['delta'][a].items()for k,t in g.items()if not t['errors']and combined['base'][n][k]['errors']}
    assert won('bundle')==set.union(*(won(a)for a in ('language','actor','eta','cancel','immediate')))
    assert sum(armgains[a]for a in ('language','actor','eta','cancel','immediate'))==len(won('bundle'))
    for n in ('screen-bundle','full-bundle','contracts','products'):assert doc(n)['program']==chosen
    for n,r in doc('products')['panels'].items():
        assert r['control']==doc('backlog')[n]['observed']
        if n=='pairs':assert r['control']==r['observed']and r['stats']['correct']==4328
        else:assert r['stats']['correct']==c['stats']['bundle'][n]['correct']
    screen=doc('screen-bundle')['results']
    assert sum(x['n']for x in screen.values())==39554 and not data('screen-bundle')
    for n,r in screen.items():assert r['baseline']==r['observed']==read(B/'physical-Codex.json')['panels'][n]['observed']
    assert not any(data('full-bundle').values())
    assert doc('full-bundle')['stats']==read(P/'full-scale-Codex.json')['stats']
    x=runpy.run_path(str(P/'dialogue-Codex.py'))
    report,table=x['score'](raw('dialogue'))
    assert report==doc('dialogue')and table==(J/'dialogue-Codex.tsv').read_text()
    d=data('dialogue')
    original=x['D']['unpack'](P/'scale-Codex.json.xz')
    assert d['inputs']==original['inputs']
    assert d['base']=={n:g|original['delta']['scale'][n]for n,g in original['base'].items()}
    after={n+'/'+k:d['delta']['bundle'][n].get(k,r)for n,g in d['base'].items()for k,r in g.items()}
    co=doc('contracts')
    assert co['dialogue']==[sha(x['pack'](after))]*3
    assert co['retained']['results']==read(B/'contracts-Codex.json')['prior']
    for n,r in co['sellers']['records'].items():
        z=x['D']['unpack'](A/f'v104-plan/{n}-Codex.json.xz')
        assert r['digest']==sha(x['pack']({k:g if k=='cases'else {'bundle':g['renew']} for k,g in z.items()}))
    for n in ('scaled','scale-actors','scale-scope','wide'):
        z=x['D']['unpack'](P/(n+'-Codex.json.xz'))
        obs=z['base']|z['delta']['scale'] if n=='scaled'else z['rows']['scale']
        assert co[n]==dict(count=len(obs),digest=sha(x['pack'](obs)))
    dialog=report['stats']['bundle']['all']
    assert (dialog['correct'],dialog['gains'],dialog['forbidden_ops'])==(4569,24,4885)
    assert not any(dialog[k]for k in ('lost','new','added_write','charges','wrong_receipt','lost_purchase','payment_changes','more_edits','extra','contacts','local','unfinished'))
    g=doc('gates-bundle')
    module('gates')['check'](g,'bundle')
    evidence={p.name:sha(p.read_bytes()) for p in sorted(J.iterdir())if p.is_file()and p.name!='decision-Codex.json'and p.suffix!='.md'}
    return dict(freeze=freeze,control=meta['base109'],variants=meta,selected='bundle',candidate=chosen,
        intervention_gains=armgains,rejected_losses=rejected,products=c['stats']['bundle']['all'],cross=doc('cross')['stats']['bundle']['all'],
        dialogue=dialog,unchanged_shops=39554,chronology=doc('full-bundle')['stats']['chronological'],attempts=doc('causes')['effort'],
        independent=g['gates']['current_passed'],compared=g['builder']['compared'],peers=len(g['peers'])-2,files=evidence)
if __name__=='__main__':
    dst=J/'decision-Codex.json'
    result=check()
    if sys.argv[1:]==['--capture']:dst.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert result==read(dst)
    print('Verified',result['candidate'])
