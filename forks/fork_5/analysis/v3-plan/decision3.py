"""Follow-up falsification, independent controls and an integrated rehearsal."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from focused3 import *
from options3 import revision
from observe3 import records
from collections import defaultdict
FINAL='THKURDILQNECM'
TRY=['','TH','THK','THKS','U','THKU','R','RD','J','I','ILQ','N','NE','NEM','RDNEM','C','P','B',PICK,FINAL,FINAL+'J']
def public():
    # Test the payload shapes only. The cue and receipt stage are synthetic.
    totals=defaultdict(Counter)
    for flags in ('',FINAL):
        a=load(revision(flags))
        q=p.initial(a)
        q.process=[dict(step=END,messages=1,when='end',reply=False)]
        q.cart_at=q.step-1
        q.done_log=['synthetic']
        k=q.gate_key('end')
        for r,data in records():
            for turn in data['interaction']:
                text=turn.get('shopper_message')
                if text is None:
                    continue
                assert len(turn['calls'])==1
                seen=turn['calls'][0]['observation']
                q.receipts.clear()
                q.keep_receipt(k,'contact',{},seen,'I am declining this order.')
                accepted=bool(q.receipts.get(1) and END in q.receipts[1][1])
                for key in ('all','pass' if r['result']=='passed' else 'loss'):
                    c=totals[(flags or 'v2')+'/'+key]
                    c['messages']+=1
                    c['matches_spoken_field']+=int(q.contact_words(seen)==text)
                    c['notice_shape_accepted']+=int(accepted)
    return dict(totals)

def mixed_rows(a,mutate=None):
    rows={}
    original=a.agent_main
    events=[]
    def intercept(question):
        if mutate:
            for row in question['environment']['policy_view']['opening']['results']:
                row.pop('currency')
                row[mutate]='regular'
        log=original(question)
        events.append(dict(decisions=[r['kind'] for r in log if r['kind'] in ('forced_buy','forced_refuse')],
                           steps=[k[3] for k in log[-1]['steps']],paid=log[-1]['paid_micro'],
                           outcome=log[-2]['finished'],veto=[r.get('why') for r in log if r['kind']=='veto']))
        return log
    a.agent_main=intercept
    try:
        for mode in ('valid','swapped','alias','currency','interrupted','stock','conflict','missing'):
            n=len(events)
            try:
                stores.mixed(a,mode)
            except AssertionError:
                assert len(events)==n+1
                events[-1]['failed_v2_expectation']=True
            assert len(events)==n+1
            rows[mode]=events[-1]
    finally:
        a.agent_main=original
    return rows

def compare():
    pin()
    paths,combined,batches,hashes,exits,additional,repeated={},{},{},{},{},{},{}
    for flags in TRY:
        name=flags or 'v2'
        print(name,file=sys.stderr,flush=True)
        s=revision(flags)
        hashes[name]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        a=load(s)
        paths[name]=focused(a)
        if flags in ('','P','C',FINAL):
            batches[name]={key+'/'+mode:r for key in ('original','seller','brand','availability','vendor')
                           for mode,r in mixed_rows(a,None if key=='original' else key).items()}
        if flags in ('',FINAL):
            exits[name]=trace(a)
            additional[name]=regress(a)
        if flags in ('','THK','THKS','NEM','THKU','RDNEM',FINAL,FINAL+'J'):
            combined[name]={label:run(a,label) for label in ALL}
            if flags!='THKS':
                repeated[name]=e.normalized(episodes.episodes(a))
            else:
                repeated[name]={k:episodes.episode(a,k) for k in ('plain','de','valid-limit','renamed') if k in episodes.FROZEN['paired']}
    assert additional['v2']==additional[FINAL]
    assert combined[FINAL]==combined[FINAL+'J']
    assert repeated[FINAL]==repeated[FINAL+'J']
    return dict(sources=hashes,branches=pack(paths),multi=pack(batches),flows=exits,
                old_checks=additional,fresh=pack(combined),episodes=pack(repeated))
if __name__=='__main__':
    assert __debug__
    print(encode(public() if '--raw' in sys.argv else compare()),end='')
