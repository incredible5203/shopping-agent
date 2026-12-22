"""Reproduce the priced approval failures and isolate additional scripted gate requests."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
V=runpy.run_path(str(J/'trials-Codex.py'))
read,sha=V['read'],V['sha']
def pack(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def expected():
    t=read(A/'v109-build/contact-Codex.json')['trial']
    base=read(A/'v71-plan/own-Codex.json')['u70']['rows']|read(A/'v72-plan/contacts-Codex.json')['first']['lpcdsf']['changes']
    b=base|t['changes']
    assert sha(json.dumps(b,sort_keys=True).encode())==t['digest']
    return b
def run(q):
    sys.argv.append('--duty')
    M=runpy.run_path(str(A/'v51-plan/answers-Codex.py'))
    S=M['S']
    L=runpy.run_path(str(J/'ledger-Codex.py'))
    L['fields'].extend(['cart_at','pay_term','checkout_permission','price_reply','mandate','held_grant','held_call'])
    outcome=json.loads(lzma.decompress((J/'approval-Codex.json.xz').read_bytes()))
    b={a:outcome['rows'][a]['prior']for a in ('base110','guard')}
    assert b['base110']==expected()
    data={}
    for arm,path in [('base110',A.parent/'agent_v110.py'),('guard',q/'arms/guard.py')]:
        assert sha(path.read_bytes())==outcome['programs'][arm]['sha256']
        pair=S['S']['F']['load'](str(path))
        log=L['trace'](pair)
        env=S['play'].__globals__
        env.update(CODE='p-57ad31',COST=1379,FEE=108,ASK='May I check out?')
        rec={}
        for k,t in sorted(b[arm].items()):
            steps,clause,limit,label=k.split('/')
            if steps!='12' or clause!='1':continue
            answer,approve,new=M['CASES'][label]
            env.update(APPROVAL=answer if approve else S['APPROVAL'],CAP=S['CAP'].format(limit))
            log.clear()
            hit=S['play'](pair,int(steps),M['OPEN'][int(clause)],new or int(limit),answer,False)
            assert json.loads(pack(hit))==t
            rec[k]=[e for e in log if e['name']in ('note_reply','record_spending','reply_holds','purchase_hold','approval_hold','cap_stop','refusal_stands')]
        data[arm]=rec
    return lzma.compress(pack(dict(logs=data,rows=b,program=outcome['programs']['guard']['sha256'])),preset=3)
def verify(blob):
    d=json.loads(lzma.decompress(blob))
    assert d['rows']['base110']==expected()
    stats=Counter(err for r in d['rows']['base110'].values()for err in r['errors'])
    assert stats=={'missed order':12,'unauthorized payment':6}and all(len(g)==20 for g in d['logs'].values())
    lines=['arm\tvisit\twords\tprice_before\tprice_after\tscheduled\texplicit\tmodel_gate_calls\tblocked_by\tresult']
    for arm,g in d['logs'].items():
      for k,log in g.items():
        row=d['rows'][arm][k]
        v=row['public']
        e,=[e for e in log if e['name']=='note_reply']
        a=e['after']
        conditions=sorted({x['answer']for x in log if x.get('answer') and isinstance(x['answer'],str)})
        lines.append('\t'.join(map(str,(arm,k,v['history'][-1][-1],e['before'].get('pay_term'),a.get('pay_term'),a.get('scheduled_cap'),(a.get('checkout_permission')or [None,None])[1],v['model'].count('gate'),conditions,v['end']))))
    return dict(archive=sha(blob),program=d['program'],scheduled=len(d['rows']['base110']),tracked=40,errors=stats),'\n'.join(lines)+'\n'
if __name__=='__main__':
    dst=J/'duty-Codex.json.xz'
    if len(sys.argv)>1:
        blob=run(Path(sys.argv[1]))
        r,table=verify(blob)
        dst.write_bytes(blob)
        dst.with_suffix('').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
        (J/'duty-Codex.tsv').write_text(table)
    r,table=verify(dst.read_bytes())
    assert r==read(dst.with_suffix(''))and table==(J/'duty-Codex.tsv').read_text()
