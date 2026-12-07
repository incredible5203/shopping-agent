import json, gzip, sys
R='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical/'
ORDER_FIELDS=("orders","purchases","bought","order_info")
def load(side, inv):
    return json.load(gzip.open(f'{R}{side}/{inv:04d}.trace.json.gz'))
def console(side, inv, kind='stdout'):
    return gzip.open(f'{R}{side}/{inv:04d}.{kind}.gz','rt',errors='replace').read()
def order_view(e):
    w=e.get('world') or {}
    present=[f for f in ORDER_FIELDS if f in w]
    if present:
        v={f:w[f] for f in present if w[f] not in (None,[],{},False,'',0)}
        return {'source':'world','value':v} if v else None
    calls=[[r['name'],r['args']] for r in e.get('terminal_calls',[])]
    return {'source':'terminal_calls','value':calls} if calls else None
def short(e):
    seq=e.get('env_sequence') or []
    return {'cand':(e.get('candidate') or {}).get('identity'),'ord':e.get('ordinal'),'steps':e.get('env_steps'),'inf':e.get('inference_calls'),
            'first':seq[0][:2] if seq else None,'order':order_view(e),'dlg':[(d.get('text') if isinstance(d,dict) else d) for d in (e.get('dialogue') or [])][:4]}
if __name__=='__main__':
    inv=int(sys.argv[1]); n=int(sys.argv[2]) if len(sys.argv)>2 else 3
    for side in ('control','current'):
        t=load(side,inv)
        print(side, len(t['episodes']), t['case_labels'][:5])
        for e in t['episodes'][:n]:
            print('  ', json.dumps(short(e),default=str)[:700])
