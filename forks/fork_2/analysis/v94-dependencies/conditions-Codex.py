"""Falsify the shortcut that treats a request for a total and a conditional grant as the same wait."""
from pathlib import Path
from collections import Counter
import sys,runpy,json,lzma,types
J=Path(__file__).resolve().parent
B=runpy.run_path(str(J/'between-Codex.py'))
G,W,pack,sha=B['G'],B['W'],B['pack'],B['sha']
Base=B['visit'].__globals__['Tidelog']
class Shop(Base):
    def __init__(self,c):
        super().__init__(c)
        self.fee=c['delivery']
    def view(self):
        result=super().view()
        result['delivery_fee']=result.pop('fee')
        return result
visit=types.FunctionType(B['visit'].__code__,dict(B['visit'].__globals__,Tidelog=Shop))
def cases():
    table={}
    for k,c in B['cases']().items():
        if c['script']not in ('condition','late-status','grant'):continue
        for amt in (0,W['fee']):
            expected=c['expected'].copy()
            if c['script']=='grant'or c['script']=='condition'and not amt:
                expected.update(paid=c['due']-W['fee']+amt,checkouts=1,receipt=c['target'],end='buy')
            table[k+'/'+str(amt)]=dict(c,delivery=amt,expected=expected)
    return table
def hold(cls):
    # A rejected negative control. No field or expected result from the store is read here.
    reply=cls.note_reply
    def guard(self,raw,*a,**kw):
        ans=reply(self,raw,*a,**kw)
        text=self.spoken(raw.get('observation')).lower().strip('.!')
        if not self.reply_failed and text in ('yes, if delivery is free','please tell me the total first'):
            self.delivery_turn=self.msg_used
        return ans
    cls.note_reply=guard
def run(q):
    f=q/'conditions-Codex.json.xz'
    cs=cases()
    if q!=J:
        data={}
        for arm in ('base93','scope94','linked94','literal'):
            pair=G['pair'](W,q,arm if arm!='literal'else 'linked94')
            if arm=='literal':hold(pair[0].Loom)
            data[arm]={k:visit(pair,c)for k,c in cs.items()}
        f.write_bytes(lzma.compress(pack(data),preset=3))
    data=G['unpack'](f)
    result={}
    for arm,rows in data.items():
        groups=result[arm]={}
        assert rows.keys()==cs.keys()
        for k,r in rows.items():
            c=cs[k]
            read,=[e for e in r['frames']if e['phase']=='confirmed']
            assert r['actions'][read['step']-1]['observed']['delivery_fee']==c['delivery']
            assert read['cart']==read['observed']==c['target'] and not read['pending']
            counts=G['count'](c,data['linked94'][k],r)
            for tag in ('all',c['script']+'/'+str(c['delivery'])):groups.setdefault(tag,Counter()).update(counts)
        print(arm,[(k,v['correct'],v['charges'],v['missed'])for k,v in groups.items()])
    doc=dict(results=result,inputs=sha(pack(cs)),sha256=sha(f.read_bytes()))
    path=q/'conditions-Codex.json'
    if q!=J:path.write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    assert json.loads(path.read_bytes())==doc
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
