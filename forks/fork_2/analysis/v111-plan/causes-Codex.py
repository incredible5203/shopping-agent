"""Recheck decisions in the frozen and disposable sources with per-method evidence."""
from pathlib import Path
from collections import Counter
import runpy,lzma,sys,json
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'revisions-Codex.py'))
L=runpy.run_path(str(J/'ledger-Codex.py'))
U,api,pack,sha,read,load=[R[k]for k in ('U','api','pack','sha','read','load')]
def audit(blob):
    payload=json.loads(lzma.decompress(blob))
    d=load(J/'combined-Codex.json.xz')
    table=['panel\tcase\tarm\tanswers\tceiling_after_replies\tactive_wait\tpaused\tcancelled\tchange_turn\tcopy_remaining\tcharged\tend\tlocal_vetoes\tissues']
    for arm,rows in payload.items():
        for label,record in sorted(rows.items()):
            n,k=label.split('/',1)
            t=record['visit']
            c=d['inputs'][n][k]
            ref=d['delta'][arm][n].get(k,d['base'][n][k])
            assert R['profile'](n,c,t)==ref
            states=[e['after']for e in record['events']if e['name']=='note_reply']
            assert len(states)==len(c['answers'])
            control=[e['after']for e in payload['base110'][label]['events']if e['name']=='note_reply']
            assert [s['shopper_words']for s in states]==[s['shopper_words']for s in control]
            holds=[p['veto']or p['edit']or p['tool']for p in t['attempts']if not p['dispatched']]
            table.append('\t'.join(map(str,(n,k,arm,c['answers'],[s.get('pay_term')for s in states],
                [s.get('delivery_turn')==s['msg_used']for s in states],[bool(s.get('cart_pause'))for s in states],
                [bool(s.get('cancelled_order'))for s in states],[s.get('swap_at')for s in states],[s.get('copy_left')for s in states],
                t['result']['charge'],t['result']['end'],holds,ref['errors']))))
    stats=Counter()
    for n,rows in d['base'].items():
        for k,r in rows.items():
            t=d['delta']['guard'][n].get(k,r)
            inc=t['attempts']-r['attempts']
            if inc>0:
                assert not t['prompts'] and not(set(t['errors'])-set(r['errors']))
                stats['more_visits']+=1
                stats['more_attempts']+=inc
            if inc<0:stats['fewer_visits']+=1;stats['fewer_attempts']-=inc
            stats['before']+=r['attempts']
            stats['after']+=t['attempts']
    return dict(archive=sha(blob),orders=len(payload['base110']),effort=stats),'\n'.join(table)+'\n'
def capture(q):
    d=load(J/'combined-Codex.json.xz')
    data={}
    groups=U['groups']()
    assert groups==d['inputs']
    L['fields'].append('shopper_words')
    for arm in ('base110','guard'):
        path=J.parent.parent/'agent_v110.py' if arm=='base110' else q/f'arms/{arm}.py'
        assert sha(path.read_bytes())==d['programs'][arm]['sha256']
        pair=api('office')['FIX']['load'](str(path))
        entries=L['trace'](pair)
        out=data[arm]={}
        for n,g in d['inputs'].items():
            for k,c in sorted(g.items()):
                if n in ('office','art','cross'):
                    if not k.endswith(('/single/full/direct','/linked/full/finish')):continue
                elif not k.endswith('/single/direct/pay'):continue
                c=groups[n][k]
                entries.clear()
                t=json.loads(pack(api(n)['visit'](pair,c)))
                events=[e for e in entries if e['name']in ('note_reply','purchase_hold','record_spending','act','run_cart','finish','refusal_stands','cart_calls','refresh_checkout','approval_hold')]
                out[n+'/'+k]=dict(visit=t,events=events)
    return lzma.compress(pack(data),preset=2)
if __name__=='__main__':
    dst=J/'causes-Codex.json.xz'
    if len(sys.argv)>1:
        blob=capture(Path(sys.argv[1]))
        r,table=audit(blob)
        dst.write_bytes(blob)
        dst.with_suffix('').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
        (J/'causes-Codex.tsv').write_text(table)
    r,table=audit(dst.read_bytes())
    assert r==read(dst.with_suffix(''))and table==(J/'causes-Codex.tsv').read_text()
    print(r)
