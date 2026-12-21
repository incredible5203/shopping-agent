"""Pin every selected comparison to the committed freeze and reject per-visit regressions."""
from collections import Counter
from pathlib import Path
from subprocess import check_output
import sys,runpy,json,ast,io,tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=runpy.run_path(str(J/'decision-Codex.py'))
T=D['T']
F=J.parent.parent
read=T['read']
doc=lambda name:read(J/(name+'-Codex.json'))
def verify():
    assert sys.version_info[:2]==(3,12)and __debug__ and sys.flags.isolated
    freeze='bd66b27c35d970349a6c9297fed12027bf01864c'
    for p in ('agent_v94.py','agent_v94.json','dist/gate-v94.json','agent.py','dist/agent.py'):
        raw=check_output(['git','show',freeze+':'+str(F/p)])
        if p.endswith('.py'):assert raw==T['base'].encode()
        if 'v94'in p or '--installed'in sys.argv:assert raw==(F/p).read_bytes()
    assert read(F/'agent_v94.json')['build_commit']=='1b06d6f452347d2ef8fd07e9af13cd4adc14f54d'
    assert doc('graph')['source']==T['pin']and doc('graph')['fields']==601
    assert doc('flow')['counts']['loads']==44747
    assert T['report']()==doc('sources')
    trial=D['build']('bound95')
    tree=ast.parse(trial)
    assert not any(isinstance(n,ast.Expr)and isinstance(n.value,ast.Constant)and isinstance(n.value.value,str)for n in ast.walk(tree))
    assert not any(t.type==tokenize.COMMENT for t in tokenize.generate_tokens(io.StringIO(trial).readline))
    assert T['meta'](trial)==doc('decision')['sources']['bound95']==dict(bytes=899882,room=117,sha256='1a24688ee3a58d6948aff71d5fca5df06d4cbc2992e277895f7a0299d48b1dc1')
    score=doc('decision')['results']
    assert len(score)==22 and set(score)==set(D['panels'])
    final=Counter()
    for name,p in score.items():
        b=p['scores']['base94']['all']
        for arm,r in p['scores'].items():
            stats=r['all']
            assert stats['valid']==b['valid']and b['n']==stats['n']
            assert all(not stats[k]for k in ('lost','new','contacts','local','extra','sent','harmful')),(name,arm)
            assert stats['correct']-b['correct']==stats['gains']==b['charges']-stats['charges']
        f=p['scores']['bound95']['all']
        if name in D['G']['panels']:assert not f['changed']
        final.update(f)
    assert [final[k]for k in ('n','correct','gains','valid','charges','forbidden','missed','steps','attempts')]==[34640,32724,2240,10528,1636,464,144,167560,213133]
    assert doc('outcomes')['results']['nursery']['scores']['blanket']['all']['lost']==336
    assert doc('outcomes')['results']['conditions']['scores']['blanket']['all']['lost']==112
    assert doc('extensions')['results']['interaction']['arms']['strict']['all']['charges']==320
    assert doc('finish')['results']['loop-ties']['scores']['settled95']['all']['closed']==256
    assert doc('probes')['guards']['counters']['opportunities']==30
    for a,r in doc('schedules').items():
        assert sum(r['counts'].values())==r['rows']==1286 and len(r['counts'])==22
        assert len(r['schedules'])==3 and len(set(r['schedules']))==1
    debt=doc('residual')['results']['bound95']['all']
    assert debt['n']==576 and debt['correct']==296 and debt['charges']==256 and debt['unfinished']==12 and debt['gains']==64
    assert not any(debt[k]for k in ('lost','new','contacts','local','extra','sent','harmful'))
    for name in ('turns','decision','residual','outcomes','extensions','finish','cost'):
        assert D['sha']((J/(name+'-Codex.json.xz')).read_bytes())==doc(name)['archive']
    print('Verified v94 freeze and bound95 trials',T['meta'](trial),final)
if __name__=='__main__':verify()
