"""Reconcile scheduled two-condition decisions to the first actual reply and final guard."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
V=runpy.run_path(str(J/'constraints-Codex.py'))
read,pack,sha=[V[k]for k in ('read','pack','sha')]
L=runpy.run_path(str(J/'ledger-Codex.py'))
L['fields'].extend('request msg_used free_due scheduled_cap pay_term checkout_permission checkout_terms mandate cancelled_order personal_stop held_call held_grant price_reply delivery_turn checkout_pending refused_orders'.split())
def original():return json.loads(lzma.decompress((J/'constraints-Codex.json.xz').read_bytes()))
def run(q):
    sys.argv.append('--duty')
    ref=original()
    cases=V['inputs']()
    assert ref['inputs']==cases
    out={}
    for arm in ('base110','guard','together'):
        file=A.parent/'agent_v110.py' if arm=='base110'else q/f'arms/{arm}.py'
        assert sha(file.read_bytes())==ref['programs'][arm]['sha256']
        s=runpy.run_path(str(A/'v50-plan/contact-Codex.py'))
        env=s['play'].__globals__
        pair=s['S']['F']['load'](str(file))
        notes=L['trace'](pair)
        for k,c in cases.items():
            w=c['words']
            env.update(CODE='c-39de4',COST=1129,FEE=c['fee'],ASK='May I '+c['verb']+'?',
                CAP='Do not check out if the cost exceeds '+str(c['cap'])+' US cents.',APPROVAL=w if c['permit']else 'Unused approval')
            notes.clear()
            row=s['play'](pair,16,c['initial'],1800,w,False)
            assert json.loads(pack(row))==ref['rows'][arm][k]
            traces=[e for e in notes if e['name']in ('note_reply','purchase_duty_hold','approval_hold','purchase_hold','record_spending','reply_holds','request_scope')]
            out.setdefault(arm,{})[k]=traces
        print(arm,len(cases),flush=True)
    return lzma.compress(pack(out),preset=2)
def audit(blob):
    ref=original()
    d=json.loads(lzma.decompress(blob))
    lines=['version\tconditions\tbefore_amount\tafter_amount\tapproval\tfree_required\tmandate\tscheduled\tanswer_seen\tblocking_decisions\tpaid\tissues']
    assert d.keys()==ref['rows'].keys()
    for arm,g in d.items():
        assert g.keys()==ref['inputs'].keys()
        for k,events in sorted(g.items()):
            row=ref['rows'][arm][k]
            replies=[e for e in events if e['name']=='note_reply']
            assert len(replies)==len(row['public']['history'])<=1
            r=replies[0] if replies else {'before':{},'after':{}}
            a=r['after']
            b=sorted(set(e['answer']for e in events if e['name']in ('purchase_hold','approval_hold','reply_holds') and isinstance(e.get('answer'),str)and e['answer']))
            lines.append('\t'.join(map(str,(arm,k,r['before'].get('pay_term'),a.get('pay_term'),(a.get('checkout_permission')or [None,None])[1],a.get('free_due'),a.get('mandate'),a.get('scheduled_cap'),len(replies),b,bool(row['public']['payments']),row['errors']))))
    return dict(archive=sha(blob),programs=ref['programs'],rows=len(lines)-1),'\n'.join(lines)+'\n'
if __name__=='__main__':
    dst=J/'scope-Codex.json.xz'
    if len(sys.argv)>1:
        raw=run(Path(sys.argv[1]))
        info,t=audit(raw)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        (J/'scope-Codex.tsv').write_text(t)
    info,t=audit(dst.read_bytes())
    assert info==read(dst.with_suffix('')) and t==(J/'scope-Codex.tsv').read_text()
