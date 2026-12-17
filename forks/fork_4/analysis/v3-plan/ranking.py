"""Try two replacement vetoes on v2. These are adverse planning controls, excluded from the build."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'stock'),str(HERE.parent/'v1-build/independent')]
import matrix
import recordings
from review import seed,Clock,load,ITEM


def change(src,arm):
    if arm=='v2':
        return src
    marker='        if not now or verdict is False:\n'
    assert src.count(marker)==1
    if arm=='live':
        return src.replace(marker,"        if not self.basket_ok():\n            return {}\n"+marker)
    if arm.endswith('+operation') or arm=='operation':
        op="off = self.edit_kind(cart,args)=='remove'"
        assert src.count(op)==1
        src=src.replace(op,op+" or any(v=='discard' and v in spec.get(k,{}).get('enum',[]) for k,v in args.items())")
        if arm=='operation':
            return src
        arm=arm.split('+')[0]
    extra="" if arm=='price' else """ and verdict is not False and self.basket_ok() and self.states_needs(now[0],1) and not self.bound"""
    new="""        if len(now)==len(self.items)==1 and self.brief.get('pick')=='cheapest'"""+extra+""":
            edits = self.reply_moves(calls, cart)
            adds = [i for _,i,off in edits if not off]
            if len(edits)==2 and len(adds)==1 and any(i==now[0] and off for _,i,off in edits):
                old, new = now[0], adds[0]
                a, b = self.price_of(old), self.price_of(new)
                if self.same_item(old,new) and None not in (a,b) and a<b:
                    return {cid: 'Check the cheaper line before replacing it.' for cid,_,_ in edits}
"""
    return src.replace(marker,new+marker)


def seeded(a):
    rows=[]
    for field in ('category','department'):
        for mode,expect in [('equal_fit',True),('wrong_colour',False),('sold',False),('review_failed',False),
                            ('cheaper_new',False),('other_goal',False),('other_department',False),
                            ('unconfirmed',False),('quantity',False),('missing_fact',False),
                            ('discard',True),('unrelated_enum',False)]:
            a.time=Clock()
            q,s=seed(a,require=False,steps=4)
            q.no_credit=True
            old,new=ITEM,'B-83094'
            q.brief['pick']='most' if mode=='other_goal' else 'cheapest'
            q.items[0].musts=['colour: moss']
            q.rows={i:{'sku':i,field:'cups' if i==new and mode=='other_department' else 'mugs',
                        'title':'Morning' if i==old else 'Evening','stock':0 if mode=='sold' and i==old else 2,
                        'price':8 if i==old else (7 if mode=='cheaper_new' else 12)} for i in [old,new]}
            q.seen_order=[old,new]
            q.full={i:dict(q.rows[i],facts={'colour': 'coral' if mode=='wrong_colour' and i==old else 'moss',
                                            'volume':'8 oz'}) for i in q.rows}
            if mode=='missing_fact':
                del q.full[old]
            if mode=='unconfirmed':
                q.unclear=True
            if mode=='quantity':
                q.items[0].qty=2
            if mode=='review_failed':
                q.verdicts[q.check_key(q.cart_ids())]=False
            args=[dict(sku=old,qty=0),dict(sku=new,qty=1)]
            if mode in ('discard','unrelated_enum'):
                arg='change' if mode=='discard' else 'packaging'
                values=['discard','plus'] if mode=='discard' else ['discard','keep']
                q.schemas['set_quantity']['properties'][arg]=dict(type='string',enum=values)
                args=[dict(sku=i,qty=1,**{arg:val}) for i,val in zip((old,new),values)]
            calls=[dict(id=str(n),type='function',function=dict(name='set_quantity',arguments=json.dumps(data)))
                   for n,data in enumerate(args)]
            moves=q.reply_moves(calls,'set_quantity')
            held=q.notation_swap(calls)
            assert not s.wire and not s.model
            assert not any('crash' in e['kind'] for e in q.trace)
            removed=[i for _,i,off in moves if off]
            rows.append(dict(field=field,case=mode,expected_hold=expect,held=sorted(held),removed=removed,
                             correct=((set(held)=={'0','1'} if expect else not held) and
                                      removed==([] if mode=='unrelated_enum' else [old]))))
    return rows


def replay(base,agents):
    out=[]
    ledger=matrix.FORK/'analysis/v2-eval/episodes.jsonl'
    outcomes={(r['cell'],r['task']):r for r in map(json.loads,ledger.read_text().splitlines()) if r['version']=='v2'}
    for cell in ('smoke-single','AE'):
        d=base/(cell+'-v2-s0')
        calls={}
        with (d/'calls.jsonl').open() as receipts:
            for r in map(json.loads,receipts):
                calls.setdefault(r['episode'],[]).append(r)
        for slot,task in recordings.read(d/'plan.json')['jobs']:
            w=recordings.read(d/'worlds'/f'{slot}-{task}.json')
            ev=recordings.read(d/'events'/f'{slot}-{task}.json')
            observed=outcomes[cell,task]
            changes=[(k,o['id'],o['qty']) for k,(c,o) in enumerate(zip(w['canonical_calls'],w['canonical_observations'],strict=True),1)
                     if c['name']=='put_quantity' and 'qty' in o]
            checks=[dict(lines=t['cart'],ok=t['got'].get('ok'),better=t['got'].get('better',[])) for t in ev
                    if t['kind']=='check' and isinstance(t.get('got'),dict)]
            probes={name:recordings.run(a,w,calls[slot+':'+task]) for name,a in agents.items()}
            out.append(dict(cell=cell,task=task,observed=observed['result'],edits=changes,checks=checks,
                            probes=probes))
    return out


if __name__=='__main__':
    matrix.check_pins()
    os.environ['REPLICA_SHOPPER_SEED']='0'
    agents={}
    matrix.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=matrix.TMP) as folder:
        for name in ('v2','price','evidence','operation','price+operation','evidence+operation','live'):
            path=Path(folder)/(name+'.py')
            path.write_text(change(matrix.room.V2.read_text(),name))
            agents[name]=load(path)
        case={k:seeded(a) for k,a in agents.items()}
        examples=replay(Path(sys.argv[1]),agents)
        summary={}
        for name,a in agents.items():
            summary[name]=dict(sha256=a.source_digest,passed=sum(r['correct'] for r in case[name]),
                false_hold=[r['field']+'/'+r['case'] for r in case[name] if not r['expected_hold'] and r['held']],
                reproduced=sum(not e['probes'][name]['stop'] and bool(e['probes'][name]['terminal']) for e in examples),
                changed=[e['cell']+'/'+e['task'] for e in examples if e['probes'][name]!=e['probes']['v2']])
        print(json.dumps(dict(summary=summary,seeded=case,singles=examples),indent=2,sort_keys=True))
