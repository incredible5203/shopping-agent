"""Synthetic replacement decisions with a fixed set of service contracts."""
from pathlib import Path
import sys
import json
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as p
from review import seed,Clock,ITEM

# Only these controls establish equivalent eligibility and a cheapest-first goal.
KEEP={'identical','qualifier'}
CASES=['identical','qualifier','opposite','stock_zero','review_failed','cheaper_new',
       'unknown_terms','different_kind','different_kind_qualifier','finish_conflict','no_details','packaging','other_goal']


def run(a,group,case):
    a.time=Clock()
    q,shop=seed(a,require=False,steps=4)
    q.no_credit=True
    old,new=ITEM,'N-57111'
    q.brief['pick']='most' if case=='other_goal' else 'cheapest'
    q.items[0].musts=['colour: moss']
    q.rows={i:{'sku':i,group:'mugs','title':'Stone mug','stock':3,
               'price':8 if i==old else 7 if case=='cheaper_new' else 12} for i in [old,new]}
    if case=='stock_zero':
        q.rows[old]['stock']=0
    if case in ('different_kind','different_kind_qualifier'):
        q.rows[old]['title']='Stone mug lid only'
    if case=='finish_conflict':
        q.items[0].musts.append('finish: gloss')
    q.seen_order=[old,new]
    q.full={i:dict(q.rows[i],facts={'colour':'moss','finish':'gloss'}) for i in q.rows}
    if case in ('qualifier','different_kind_qualifier'):
        q.full[old]['facts']['colour']='light moss'
    if case=='opposite':
        q.full[old]['facts']['colour']='ivory'
    if case=='no_details':
        del q.full[old]
    if case=='finish_conflict':
        q.full[old]['facts']['finish']='matte'
    if case=='unknown_terms':
        q.unclear=True
    if case=='review_failed':
        q.verdicts[q.check_key(q.cart_ids())]=False
    if case=='packaging':
        # The same literal pair describes packing, and must never produce a cart removal.
        desc='Packing preference. Discard the box or add extra packaging. Quantity is absolute.'
    else:
        desc='Discard removes the given number of units. Plus adds that number of units.'
    q.schemas['set_quantity']['properties']['change']=dict(type='string',enum=['discard','plus'],description=desc)
    calls=[dict(id=str(n),type='function',function=dict(name='set_quantity',arguments=json.dumps(
        dict(sku=i,qty=1,change=val)))) for n,(i,val) in enumerate([(old,'discard'),(new,'plus')])]
    moves=q.reply_moves(calls,'set_quantity')
    held=q.notation_swap(calls)
    assert not shop.wire and not shop.model and not any('crash' in e['kind'] for e in q.trace)
    removal=any(off and i==old for _,i,off in moves)
    if case=='packaging':
        # Test role classification only. The existing policy on adding a second article
        # is deliberately outside this control.
        correct=not removal
    elif case in KEEP:
        correct=set(held)=={'0','1'}
    else:
        correct=not held
    return dict(correct=correct,held=sorted(held),classified_remove=removal)


def compare():
    src=p.control()
    arms=['v6','loose','enum','price','evidence','enum_price','enum_evidence','literal','literal_evidence']
    out={}
    p.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=p.TMP) as folder:
        for name in arms:
            path=p.BASE
            if name!='v6':
                path=Path(folder)/(name+'.py')
                path.write_text(p.change(src,name))
            a=p.tape.load(path)
            prev={r['field']+'/'+r['case']:r for r in p.old.seeded(a)}
            extra={g+'/'+k:run(a,g,k) for g in ('category','department') for k in CASES}
            if name=='v6':
                old,base=prev,extra
            def summary(rows,reference):
                return dict(cases=len(rows),passed=sum(x['correct'] for x in rows.values()),
                    gains=[k for k in rows if rows[k]['correct'] and not reference[k]['correct']],
                    losses=[k for k in rows if not rows[k]['correct'] and reference[k]['correct']],
                    false_removals=[k for k,v in rows.items() if k.endswith(('/packaging','/unrelated_enum'))
                                    and (v['classified_remove'] if 'classified_remove' in v else v['removed'])],
                    blocked_replacements=[k for k,v in rows.items() if v['held'] and
                        k.split('/')[1] not in KEEP|{'equal_fit','discard','packaging','unrelated_enum'}])
            out[name]=dict(sha256=a.source_digest,bytes=path.stat().st_size,
                           original=summary(prev,old),supplement=summary(extra,base))
    assert len(out['price']['original']['losses'])==6
    assert len(out['enum']['supplement']['false_removals'])==2
    return out


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,sort_keys=True))
