"""Rebuild proposed sources, independently score observations and verify evidence for the v111 decision."""
from pathlib import Path
import ast,sys,runpy,json,lzma,csv
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v110-build'
P=A/'v110-plan'
F=A.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
I,read,sha=T['I'],T['read'],T['sha']
freeze='dc7c10ef130bf6ec1c856efab509b18548c72543'
def doc(n):return read(J/(n+'-Codex.json'))
def raw(n):return (J/(n+'-Codex.json.xz')).read_bytes()
def data(n):return json.loads(lzma.decompress(raw(n)))
def module(n):return runpy.run_path(str(J/(n+'-Codex.py')))
def check():
    assert sys.flags.isolated and __debug__
    source=(F/'agent_v110.py').read_bytes()
    for f in ('agent_v110.py','agent.py','dist/agent.py'):
        assert source==I['git']('show',freeze+':forks/fork_2/'+f)
    assert sha(source)==I['PIN']==doc('residual')['program']==doc('graph')['source']
    assert read(F/'agent_v110.json')['artifact']==dict(bytes=len(source),sha256=sha(source))
    variants=dict(T['variants'](source))
    meta={}
    for a,s in variants.items():
        b=s.encode()
        compile(b,'trial.py','exec')
        assert len(b)<900000
        meta[a]=dict(bytes=len(b),sha256=sha(b),room=899999-len(b))
    assert meta==doc('pilot')['programs']
    old,new=ast.parse(source),ast.parse(variants['guard'])
    I['method'](new,'note_reply').body=I['method'](old,'note_reply').body
    assert ast.dump(new)==ast.dump(old) and b'copy_left'not in source
    chosen=meta['guard']
    assert chosen['bytes']==898836
    for n in ('residual','repeat','first','ledger','routes','branches','pilot','combined','causes','duty','approval','constraints','edits','effort','products','full-guard','screen-guard','dialogue'):
        assert sha(raw(n))==doc(n)['archive'],n
    assert sha(raw('cases'))==doc('ledger')['cases']
    assert doc('residual')['classes']==dict(correct=34624,edit_only=16)
    assert doc('ledger')['count']==16 and doc('ledger')['calls']==4704
    assert doc('repeat')==module('repeat')['compare'](raw('repeat'))
    assert module('transition')['generate']()==(J/'transition-Codex.tsv').read_text()
    assert doc('graph')['fields']==615 and doc('flow')['counts']['loads']==45472
    assert doc('branches')==module('branches')['audit'](raw('branches'))
    assert all(r['base110']==r['guard']for r in doc('branches')['paths'].values())
    rows=list(csv.DictReader((J/'timing-Codex.tsv').read_text().splitlines(),delimiter='\t'))
    assert len(rows)==2496 and sum(t['completed_answers']=='2'for t in rows)==2112
    R=module('revisions')
    for n in ('pilot','combined','approval','constraints','causes','duty','scope'):
        lib=R if n in ('pilot','combined')else module(n)
        fn={'causes':'audit','duty':'verify','scope':'audit'}.get(n,'score')
        t,table=lib[fn](raw(n))
        assert t==doc(n)and table==(J/(n+'-Codex.tsv')).read_text()
        assert all(m==meta[a]for a,m in t.get('programs',{}).items())
    assert doc('duty')['program']==chosen['sha256']
    E=module('edits')
    assert E['score'](raw('edits'))==doc('edits')
    assert {a:sha(s.encode())for a,s in E['trials'](variants['guard'])}==doc('edits')['programs']
    assert doc('delivery')==module('delivery')['stats'](raw('delivery'))
    assert doc('delivery')['stats']['fee']['fee/conditional-free']['lost']==16
    assert doc('edits')['stats']['fixed']['staged']['new']==240
    assert doc('pilot')['stats']['loose']['all']['lost_payment']==36
    c=doc('combined')
    assert all(c['digests'][a]==c['digests']['base110']for a in ('ceiling','intent','compact','duty'))
    assert all([a,i]in c['orders']for a in ('guard','base110')for i in range(3))
    assert c['digests']['text']==c['digests']['guard']==c['digests']['together']
    for a,g in c['stats'].items():
        assert c['programs'][a]==meta[a]
        assert not any(g['all'][k]for k in ('lost','new','added_charge','added_edit','altered_write','more','contacts','prompts','extra','lost_payment','wrong_item','unfinished'))
    result=c['stats']['guard']['all']
    assert tuple(result[k] for k in ('n','correct','gain','charge','edit','miss','valid','calls'))==(3080,2976,408,40,0,64,1400,20500)
    combined=data('combined')
    won=lambda a:{(n,k)for n,g in combined['delta'][a].items()for k,t in g.items()if not t['errors']and combined['base'][n][k]['errors']}
    assert won('guard')==won('protected')|won('compound')
    assert [len(won(a))for a in ('protected','compound','guard')]==[392,16,408]
    prior=R['control']()
    reference=R['reference']()
    for n,b in combined['base'].items():
        if n in reference:assert b==reference[n]
        if n in prior:assert all(sha(R['pack'](prior[n][k]))==t['digest']for k,t in b.items())
    E=module('effort')
    E['stats'].__globals__.update(d=combined,groups=R['U']['groups']())
    assert E['stats'](raw('effort'))==doc('effort')
    assert doc('effort')['cpu']['all']['n']==9240 and doc('causes')['effort']['more_visits']==344
    for n,goal in [('approval',(376,292,10,0,84)),('constraints',(152,118,6,11,23))]:
        r=doc(n)['stats']['guard']['all']
        assert tuple(r[k]for k in ('n','correct','gain','charge','miss'if n=='approval'else 'missed'))==goal
        assert not any(r[k]for k in ('lost','new','contacts','more'))
        assert data(n)['rows']['guard'].keys()==data(n)['rows']['base110'].keys()
    ap=data('approval')['rows']
    assert ap['compact']==ap['base110']and ap['ceiling']==ap['guard']and ap['duty']==ap['together']
    for a in ('base110','guard'):assert ap[a]['prior']==data('duty')['rows'][a]
    for n in ('screen-guard','full-guard','contracts','products'):assert doc(n)['program']==chosen
    for n,r in doc('products')['panels'].items():
        assert r['control']==doc('backlog')[n]['observed']
        if n=='pairs':assert r['control']==r['observed']and r['stats']['correct']==4328
        else:assert r['stats']['correct']==c['stats']['guard'][n]['correct']
    screen=doc('screen-guard')['results']
    assert sum(x['n']for x in screen.values())==39554 and not data('screen-guard')
    for n,r in screen.items():assert r['baseline']==r['observed']==read(B/'physical-Codex.json')['panels'][n]['observed']
    assert not any(data('full-guard').values())
    assert doc('full-guard')['stats']==read(P/'full-bundle-Codex.json')['stats']
    x=runpy.run_path(str(A/'v109-plan/dialogue-Codex.py'))
    report,table=x['score'](raw('dialogue'))
    assert report==doc('dialogue')and table==(J/'dialogue-Codex.tsv').read_text()
    d=data('dialogue')
    original=x['D']['unpack'](P/'dialogue-Codex.json.xz')
    assert d['inputs']==original['inputs']
    assert d['base']=={n:g|original['delta']['bundle'][n]for n,g in original['base'].items()}
    assert not any(d['delta']['guard'].values())
    after={n+'/'+k:r for n,g in d['base'].items()for k,r in g.items()}
    co=doc('contracts')
    assert co['dialogue']==[sha(x['pack'](after))]*3
    previous=read(P/'contracts-Codex.json')
    assert co['retained']['results']==previous['retained']['results']
    for n,r in co['sellers']['records'].items():
        z=x['D']['unpack'](A/f'v104-plan/{n}-Codex.json.xz')
        assert r['digest']==sha(x['pack']({k:g if k=='cases'else {'guard':g['renew']} for k,g in z.items()}))
    for n in ('scaled','scale-actors','scale-scope','wide'):assert co[n]==previous[n]
    dialog=report['stats']['guard']['all']
    assert (dialog['correct'],dialog['gains'],dialog['forbidden_ops'])==(4569,0,4885)
    g=doc('gates-guard')
    module('gates')['check'](g,'guard')
    evidence={p.name:sha(p.read_bytes()) for p in sorted(J.iterdir())if p.is_file()and p.name!='decision-Codex.json'and p.suffix!='.md'}
    return dict(freeze=freeze,control=meta['base110'],variants=meta,selected='guard',candidate=chosen,
        intervention_gains={a:g['all']['gain']for a,g in c['stats'].items()},products=result,
        approval=doc('approval')['stats']['guard']['all'],constraints=doc('constraints')['stats']['guard']['all'],
        dialogue=dialog,unchanged_shops=39554,chronology=doc('full-guard')['stats']['chronological'],attempts=doc('causes')['effort'],
        independent=g['gates']['current_passed'],compared=g['builder']['compared'],peers=len(g['peers'])-2,files=evidence)
if __name__=='__main__':
    dst=J/'decision-Codex.json'
    result=check()
    if sys.argv[1:]==['--capture']:dst.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert result==read(dst)
    print('Verified',result['candidate'])
