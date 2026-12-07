import json, sys
sys.path.insert(0,'.')
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired')
import tr
import compare as C
def pairs(inv, sorted_concurrent):
    A=tr.load('control',inv)['episodes']; B=tr.load('current',inv)['episodes']
    if sorted_concurrent:
        can=lambda r: json.dumps(C.views(r), sort_keys=True, default=str)
        A=sorted(A,key=can); B=sorted(B,key=can)
    return A,B
if __name__=='__main__':
    inv=int(sys.argv[1]); idx=[int(x) for x in sys.argv[2:]]
    recs={r['index']:r for r in json.load(open('../multi-hist-recs.json'))}
    A,B=pairs(inv, recs[inv]['comparison']['concurrent_episodes_sorted'])
    for i in idx:
        for s,e in (('ctl',A[i]),('cur',B[i])):
            print(s, i, e['candidate']['identity'], 'steps',e['env_steps'],'inf',e['inference_calls'], 'order', json.dumps(tr.order_view(e))[:200])
            print('    seq', [ (x[0], json.dumps(x[1])[:40]) for x in e['env_sequence']])
            print('    dlg', [ (d.get('text') or '')[:80] for d in (e.get('dialogue') or [])], [ (d.get('reply') if isinstance(d.get('reply'),str) else '')[:60] for d in (e.get('dialogue') or [])])
