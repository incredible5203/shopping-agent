"""Reconcile each failure to its reply and payment guard history, including missing caps."""
from pathlib import Path
from collections import Counter,defaultdict
import lzma,json,sys
J=Path(__file__).resolve().parent
def read(n):return json.loads(lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes()))
def generate():
    ledger,inputs=read('ledger'),read('cases')
    totals=Counter()
    groups=defaultdict(Counter)
    for n,rows in inputs.items():
        for k,(c,obs)in rows.items():
            r=ledger[n+'/'+k]
            seq=r['log']
            replies=[e for e in seq if e['name']=='note_reply']
            guards=[e for e in seq if e['name']=='purchase_hold']
            assert replies
            first=replies[0]['before']
            last=replies[-1]['after']
            def amount(s):return bool(s.get('pay_term'))
            removed=any(e['name']=='record_spending' and amount(e['before'])and not amount(e['after'])for e in seq)
            t=Counter(visits=1,initial=amount(first),first_reply=amount(replies[0]['after']),last=amount(last),cleared=removed,
                paused=bool(last.get('cart_pause')),active_wait=last.get('delivery_turn',-1)==last['msg_used'],
                empty_guard=any(e['answer']==''for e in guards),blocked=any(bool(e['answer'])for e in guards),
                paid=bool(obs['result']['paid']),late_read=any(e['name']=='refresh_checkout'for e in seq))
            totals[amount(first),amount(last)]+=1
            groups[r['group'],n,c['script']]+=t
    assert totals=={(False,False):360,(False,True):32,(True,False):240,(True,True):32}
    assert len(ledger)==sum(totals.values())==664 and len(groups)==27
    cols='visits initial first_reply last cleared paused active_wait empty_guard blocked paid late_read'.split()
    output=['\t'.join(['class','panel','script',*cols])]
    for k,t in sorted(groups.items()):output.append('\t'.join([*k,*[str(t[c])for c in cols]]))
    return '\n'.join(output)+'\n'
if __name__=='__main__':
    text=generate()
    p=J/'transition-Codex.tsv'
    if '--capture'in sys.argv:p.write_text(text)
    assert p.read_text()==text
    print('Reconciled 27 histories and 664 visits')
