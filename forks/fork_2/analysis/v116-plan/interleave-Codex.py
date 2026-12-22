"""Place a real first line before or after a grant. Score only the effects following the next answer."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'panels-Codex.py'))
def main(q,out):
    api,deck=P['E']['trail']()
    cases={};results={};summary={}
    for arm in ('base','selected'):
        path=q/f'arms/{arm}.py'
        assert P['sha'](path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=api['FIX']['load'](str(path))
        cls=pair[0].Loom
        send=cls.send
        def ask(s,*args,**kwargs):
            if s.msg_used==when:
                s.run_cart({next(k for k,n in c['targets'].items()if n==1):1},[],1)
            ans=send(s,*args,**kwargs)
            events.append([s.step,s.msg_used,s.cart_at,getattr(s,'grant_note',None),getattr(s,'cart_pause',None),s.cancelled_order])
            return ans
        cls.send=ask
        rows={}
        for when in (0,1):
            counts=Counter()
            for k,case in deck.items():
                if '/linked/'not in k or k.split('/')[0]not in ('order-stop','order-role','purchase-stop','direct','cancel-checkout','cancel-pause','cancel-edit','cancel-thanks'):continue
                c=dict(case,cap=case['cap']+4)
                events=[]
                key=str(when)+'/'+k
                assert cases.setdefault(key,c)==c
                v=json.loads(P['pack'](api['visit'](pair,c)))
                assert len(events)==len(c['answers'])
                before,after=v['actions'][:events[1][0]],v['actions'][events[1][0]:]
                assert len([r for r in before if r['role']=='cart' and not r['refused']])==1
                edits=[r for r in after if r['role']=='cart']
                bad=bool(edits)and c['goal']=='stop'
                illegal=c['goal']!='buy'and bool(v['result']['charge'])
                missing=c['goal']!='stop'and v['result']!=c['expected']
                if missing:
                    missing=any(v['result'][n]!=c['expected'][n]for n in ('cart','receipt','charge','end'))
                wrong=bad or illegal or missing
                old=results.get('base',{}).get(key)
                counts.update(n=1,correct=int(not wrong),edit=int(bad),charge=int(illegal),miss=int(missing),
                              lost=int(bool(old and not old['wrong']and wrong)),changed=int(bool(old and old['visit']!=v)))
                rows[key]=dict(events=events,visit=v,wrong=wrong)
            print(arm,when,counts,flush=True)
            summary[arm+str(when)]=counts
        results[arm]=rows
    P['save'](out,'interleave',dict(inputs=cases,rows=results),dict(by=summary))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
