"""Break one link at the reply boundary. These mutations never reach an installed agent."""
from pathlib import Path
import runpy,json,sys
from collections import Counter
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'panels-Codex.py'))
def inject(cls,field,log):
    original=cls.note_reply
    def reply(s,*args,**kw):
        key='grant_note' if field=='grant_turn' else field
        previous=getattr(s,key,None)
        if previous is not None:
            now=s.cart_at
            value=previous
            if field=='grant_turn':value=(previous[0]-1,previous[1])
            if field=='waived_swap'and previous==now:value=now+1
            if field in ('grant_note','swap_at')and previous[1]==now:value=(previous[0],now+1)
            if field in ('resumed_at','cart_pause') and previous:value=0
            if field=='copy_left'and previous:value=0
            if field=='delivery_turn'and previous==s.msg_used:value=previous-1
            if value!=previous:
                log.append([s.msg_used,field,previous,value])
                setattr(s,key,value)
        return original(s,*args,**kw)
    cls.note_reply=reply
def main(q,out):
    base=P['raw'](out/'base-visits-Codex.json.xz')['rows']|P['raw'](out/'bounded-visits-Codex.json.xz')['rows']
    api,deck=P['E']['camp']()
    path=q/'arms/selected.py'
    meta=json.loads((q/'meta.json').read_bytes())['selected']
    assert meta['sha256']==P['sha'](path.read_bytes())
    rows={};stats={}
    for field in ('control','waived_swap','grant_turn','swap_at','grant_note','copy_left','delivery_turn','cart_pause','resumed_at'):
        pair=api['FIX']['load'](str(path))
        log=[]
        if field!='control':inject(pair[0].Loom,field,log)
        counts=Counter()
        for k,c in deck.items():
            log.clear()
            visit=json.loads(P['pack'](api['visit'](pair,c)))
            errors=sorted(set(api['errors'](c,visit)))
            old=base['camp/'+k]
            if field=='control':assert visit==old['visit']and errors==old['errors']
            a,b=set(old['errors']),set(errors)
            counts.update(n=1,intervened=int(bool(log)),lost=int(not a and bool(b)),gain=int(bool(a)and not b),
                         new_charge=int('unauthorized payment'in b-a),new_edit=int('unauthorized edit'in b-a),
                         new_miss=int('missed order'in b-a))
            if log:rows.setdefault(k,{})[field]=dict(changes=list(log),visit=visit,errors=errors)
        stats[field]=counts
        print(field,counts,flush=True)
    P['save'](out,'edges',rows,dict(program=meta,stats=stats))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
