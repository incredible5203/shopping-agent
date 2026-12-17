"""Trace v6 replacements and test negative controls. Never change a working agent."""
import copy
from collections import Counter
import json
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[2]
ROOT=FORK.parents[1]
P=FORK/'analysis/v3-plan'
sys.path[:0]=[str(P),str(P/'stock')]
import ranking as old
import recordings as tape

BUILD='adece856652369a72edc26d601be88638ed59f14'
PIN='4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906'
BASE=FORK/'dist/agent.py'
TMP=Path('/tmp/oro-f4-v1')
TARGETS={'t-32cbbe307e':'first','t-b47de9595e':'second'}


def control():
    src=BASE.read_bytes()
    assert __debug__ and sha256(src).hexdigest()==PIN and len(src)==899982
    for f in (BASE,FORK/'agent.py'):
        assert f.read_bytes()==src==subprocess.check_output(
            ['git','show',BUILD+':'+str(f.relative_to(ROOT))],cwd=ROOT)
    return src.decode('utf-8')


def change(src,arm):
    if arm=='v6':
        return src
    if arm=='loose':
        return old.change(src,'operation')
    off="off = self.edit_kind(cart,args)=='remove'"
    assert src.count(off)==1
    if 'literal' in arm:
        src=src.replace(off,off+' or any(v=="discard" and spec.get(k,{}).get("enum")==["discard","plus"] and spec[k].get("description")=="Discard removes the given number of units. Plus adds that number of units." for k,v in args.items())')
    if 'enum' in arm:
        src=src.replace(off,off+""" or any(v=='discard' and k in ('action','verb','verb_type','change','operation') and sorted(spec.get(k,{}).get('enum',[]))==['discard','plus'] for k,v in args.items())""")
    if 'price' in arm or 'evidence' in arm:
        src=old.change(src,'price' if 'price' in arm else 'evidence')
    return src


def tag(a,observed):
    original=a.Heron.notation_swap
    def track(self,calls):
        cart=self.cart_tool
        if not cart or not self.cart_lines:
            return original(self,calls)
        sim=copy.copy(self)
        sim.trace=list(self.trace)
        sim.hr_stated_seen=set(getattr(self,'hr_stated_seen',set()))
        moves=sim.reply_moves(calls,cart)
        held=original(self,calls)
        if not moves:
            return held
        live=sim.cart_ids()
        if len(live)!=1:
            return held
        old_id=live[0]
        adds=[i for _,i,off in moves if not off and i!=old_id]
        if len(adds)!=1:
            return held
        new_id=adds[0]
        verdict=sim.verdicts.get(sim.check_key(live))
        p,q=sim.price_of(old_id),sim.price_of(new_id)
        keys=[(k,v) for f in calls if f['function']['name']==cart
              for k,v in json.loads(f['function']['arguments']).items()]
        observed.append(dict(before_step=sim.step,old_price=p,new_price=q,cheapest=sim.cheapest,
            declared_discard=any(v=='discard' for k,v in keys),
            classified_remove=any(i==old_id and off for _,i,off in moves),
            active_cart=sim.basket_ok(),old_confirmed=verdict,
            new_confirmed=sim.verdicts.get(sim.check_key([new_id])),
            same_category=bool(sim.same_item(old_id,new_id)),
            old_states_needs=sim.states_needs(old_id,1),same_stated=bool(sim.same_stated(old_id,new_id,1)),
            both_inspected=all(i in sim.full for i in [old_id,new_id]),held=len(held),prices_rise=bool(p and q and q>p)))
        return held
    a.Heron.notation_swap=track


def replay(base,agent,arm):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    prefixes={(r['cell'],r['task']):r for r in tape.read(P/'prefixes.json')['rows']}
    events=[]
    tag(agent,events)
    detail={}
    totals=Counter()
    for folder in sorted(base.glob('*-v2-s0')):
        plan=tape.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==tape.PIN and not plan['dry']
        calls={}
        with (folder/'calls.jsonl').open() as receipts:
            for r in map(json.loads,receipts):
                calls.setdefault(r['episode'],[]).append(r)
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            row=prefixes[k]
            w=tape.read(folder/'worlds'/f'{slot}-{task}.json')
            events.clear()
            result=tape.run(agent,w,calls[slot+':'+task])
            if arm=='v6':
                assert result==row['trial'],k
            exact=result['stop'] is None and result['terminal'] is not None
            if exact:
                assert result['models']==row['logged']['models'] and result['actions']==row['logged']['actions']
            totals['replayed']+=1
            totals['exact']+=exact
            credited=row['logged']['original_credit']
            totals['credited_exact']+=bool(exact and credited)
            totals['changed']+=result!=row['trial']
            totals['changed_credited']+=bool(result!=row['trial'] and credited)
            totals['single_line_replacement_proposals']+=len(events)
            totals['episodes_with_proposals']+=bool(events)
            totals['credited_episodes_with_proposals']+=bool(events and credited)
            totals['credited_episodes_with_dearer_proposals']+=bool(credited and any(e['prices_rise'] for e in events))
            totals['changed_failing_prefixes']+=bool(result!=row['trial'] and not credited)
            if task in TARGETS and k[0]=='smoke-single':
                detail[TARGETS[task]]=dict(record=result,proposals=list(events))
    assert totals['replayed']==74 and len(detail)==2
    return dict(summary=totals,examples=detail)


if __name__=='__main__':
    base=Path(sys.argv[1])
    arms=sys.argv[2:] or ['v6','enum','enum_evidence','enum_price','literal','literal_evidence']
    TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=TMP) as folder:
        src=control()
        reports={}
        for arm in arms:
            path=BASE
            if arm!='v6':
                path=Path(folder)/(arm+'.py')
                path.write_text(change(src,arm))
            a=tape.load(path)
            s=replay(base,a,arm)
            reports[arm]=dict(sha256=a.source_digest,bytes=path.stat().st_size,**s)
            print(arm,s['summary'],file=sys.stderr,flush=True)
        print(json.dumps(reports,sort_keys=True,indent=2))
