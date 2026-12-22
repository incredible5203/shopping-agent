"""Re-run all primary failures with nested, ordered state snapshots and a per-visit index."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,functools
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J.parent/'v98-plan/path-Codex.py'))
D,H,pack,sha=[X[k]for k in ('D','H','pack','sha')]
fields=X['fields']+('swap_at copy_due copy_at copy_left price_reply order_events tag_left cart_rule cart_pause condition_stop fixed_at withdraw_at count_lock proven_refused refused_orders cart_view msg_limit eta label_at resumed_at term_turn free_seen duty_limit personal_stop cart_cancelled scheduled_cap refused_baskets reply_failed payment_context price_hold basket_clause cancelled_order tag_left fee_turn free_due '
 'checkout_quote_checked cart_lines checkout_quote_start checkout_blocked edit_hold cart_seen_at cart_at failed_edits checkout_permission checkout_terms').split()
methods=('current_view','held_cart','cart_matches','order_question','convert_money','money_unit','cart_calls','cap_stop','read_limits','read_budget','read_request','same_instruction','approval_context','cart_payment_view','payable_amount','whole_cart','opening_block','order_approval_steps','set_cart','order_proven','proven_basket','cart_basket','approval_hold','quote_lines','check_payment_scope','act','send','note_reply','record_spending','purchase_hold','purchase_duty_hold','note_cart','cart_revision',
 'refusal_stands','checkout_refused','checkout_note_stock','checkout_observed','check_offer_change','refresh_checkout',
 'late_swap','finish','run_cart','note_exclusions','reply_holds','request_scope','free_shipping')
def snap(ep):
    # Missing and explicit null differ. Archive only simple values of the named fields.
    return json.loads(json.dumps({k:vars(ep)[k]for k in fields if k in vars(ep)},default=str,sort_keys=True))
def trace(pair):
    cls=pair[0].Loom
    entries=[]
    hooks={n:getattr(cls,n)for n in methods}
    def watch(n,f):
        @functools.wraps(f)
        def run(ep,*args,**kw):
            row=dict(name=n,at=ep.step,before=snap(ep),line=f.__code__.co_firstlineno)
            if n=='act':row['tool']=args[0]
            entries.append(row)
            answer=f(ep,*args,**kw)
            row.update(end=len(entries),to=ep.step,after=snap(ep))
            if isinstance(answer,(str,bool))or answer is None:row['answer']=answer
            return answer
        return run
    for n,f in hooks.items():setattr(cls,n,watch(n,f))
    return entries
def count(d):
    counts=Counter()
    for r in d.values():
        for k in {e['name']for e in r['log']}:counts[k]+=1
    return counts
def run():
    source=J.parent.parent/'agent_v110.py'
    assert sha(source.read_bytes())==json.loads((J/'residual-Codex.json').read_bytes())['program']
    inputs=D['unpack'](J/'cases-Codex.json.xz')
    category=runpy.run_path(str(J.parent/'v96-plan/overlap-Codex.py'))['category']
    bad={(n,k):g for n,k,g in D['unpack'](J/'residual-Codex.json.xz')['failures']}
    pair=H['load'](str(source))
    log=trace(pair)
    d={}
    index=['panel\tkey\tclass\tscript\tturns\tfirst_forbidden_call\tpaid\texpected\tsteps\tlimit\tfunctions']
    for n,rows in inputs.items():
        m,cs,_=D['K']['panel'](n)
        for k,(c,old)in sorted(rows.items(),reverse=True):
            log.clear()
            assert json.loads(pack(cs[k]))==c
            t=H['visit'](m,pair,cs[k])
            assert t==old,(n,k)
            name=n+'/'+k
            g=bad[n,k]
            assert g==category(c,t)
            observed=t['result']
            first=''
            ordinal=0
            for i,a in enumerate(t['actions'],1):
                if a['role']=='cart':
                    assert a['args']==observed['writes'][ordinal]
                    ordinal+=1
                    if observed['writes'][:ordinal]!=c['expected']['writes'][:ordinal]:
                        first=str(i)+'/cart'
                        break
                if a['role']=='buy'and not c['expected']['paid']:
                    first=str(i)+'/buy'
                    break
            assert first
            d[name]=dict(group=g,log=list(log),observed=sha(pack(t)),first=first)
            calls=list(dict.fromkeys(str(x['line'])+'/'+x['name']for x in log))
            index.append('\t'.join(map(str,[n,k,g,c['script'],len(t['contacts']),first,observed['paid'],
                   c['expected']['paid'],len(t['actions']),c['limit'],','.join(calls)])))
        print(n,len(d),flush=True)
    assert len(d)==len(bad)==16
    (J/'ledger-Codex.tsv').write_text('\n'.join(index)+'\n')
    raw=lzma.compress(pack(d),preset=3)
    (J/'ledger-Codex.json.xz').write_bytes(raw)
    (J/'ledger-Codex.json').write_text(json.dumps(dict(program=sha(source.read_bytes()),archive=sha(raw),
        cases=sha((J/'cases-Codex.json.xz').read_bytes()),count=len(d),calls=sum(len(r['log'])for r in d.values()),
        visits_by_function=count(d)),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run()
