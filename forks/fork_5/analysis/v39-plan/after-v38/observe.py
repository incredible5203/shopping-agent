"""Instrument frozen v38. Require the exact original per-case records before summarizing."""
from pathlib import Path
import csv, sys, hashlib
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'v38-plan'))
import evidence38 as runner
import trial38 as driver

def replay(g):
    source=(HERE.parents[2]/'agent_v38.py').read_bytes()
    assert hashlib.sha256(source).hexdigest()=='529b4b2b1bde68e8a822f525475ec12f1f45cbcaf70f41898facc6245b883cb6'
    mod=runner.fresh(source.decode())
    saved=driver.get('XWPG',g)
    rows=[]
    for k in sorted(saved):
        x,events=runner.inspect_case(mod,g,k)
        assert x==saved[k],(g,k)
        acts=[ev for ev in events if ev['method']=='act' and ev['sent']]
        assert [e['tool'] for e in acts]==[a['name'] for a in x['actions']]
        first=next((ev for ev in acts if ev['tool']=='insert'),acts[-1])
        pre=events[:events.index(first)]
        queries=[e for e in pre if e['method']=='property_conflict' and len(e['input'])>1 and e['input'][1] is True]
        unknown=next((e['input'][0] for e in queries if e['decision'] is None),'')
        choices=[ev for ev in pre if ev['method']=='eligible_price']
        selected=[ev['decision'] for ev in choices if ev['decision'] is not None]
        reasons=[ev['decision'] for ev in events if ev['method']=='basket_issue']
        bad=sorted(set(x['actual'])-set(x['compatible']))
        flagged=[e for e in pre if e['method']=='property_conflict' and e['decision'] is True and e['input'][0] in bad]
        direct=[e for e in flagged if len(e['input'])>1 and e['input'][1] is True]
        nested=[e for e in flagged if len(e['input'])>1 and e['input'][1]==2]
        late=events[events.index(first):]
        decisions=[e for e in late if e['method']=='property_conflict' and e['input'][0] in bad]
        sig=lambda rows:' '.join(sorted(set(e['input'][0]+'='+str(e['decision']) for e in rows)))
        rows.append(dict(group=g,case=k,result=x['result'],ranked=int(first['before']['ranked']),probes=len(queries),unknown=unknown,
            early_choice=' '.join(selected),first_action=first['tool'],first_id=first['args'].get('sku',''),
            incompatible=' '.join(bad),early_conflicts=sig(flagged),direct=sig(direct),nested=sig(nested),late_checks=sig(decisions),
            cart_checks=len(reasons),cart_blocks=sum(map(bool,reasons)),rechecks=sum(e['method']=='reconsider_edit' for e in pre),
            incomplete=int(x['unproven_payment']),bad_edit=int(x['bad_edit']),bad_contact=int(x['bad_contact']),
            objection=sum(v['reply'].get('ok') is False for v in x['votes']),votes=len(x['votes']),
            proposal=int(bool(x['proposals'])),seen=x['read_count'],steps=x['steps'],calls=x['requests'],terminal=x['terminal'][0]))
    print(g,len(rows),flush=True)
    return rows

if __name__=='__main__':
    assert __debug__ and Path.cwd()==runner.ROOT
    with ProcessPoolExecutor(3) as pool:
        table=sum(pool.map(replay,driver.PANELS),[])
    with (HERE/'purchase.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=table[0],lineterminator='\n')
        out.writeheader()
        out.writerows(table)
