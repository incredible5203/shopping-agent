"""Isolate an initial no-edit instruction. Keep the two checkout guards unchanged."""
from pathlib import Path
import runpy,sys,json,hashlib,ast
K=Path(__file__).resolve().parent
D=runpy.run_path(str(K/'dispatch-Codex.py'))
M=D['M']
def main(q,out):
    base=json.loads((q/'meta.json').read_bytes())
    scratch=q/'permission'
    (scratch/'arms').mkdir(parents=True,exist_ok=True)
    stats={};meta={}
    for arm in ('base','selected'):
        p=q/f'arms/{arm}.py'
        src=p.read_text()
        assert hashlib.sha256(src.encode()).hexdigest()==base[arm]['sha256']
        mark='self.opening_block(True)and self.opening_block(False)'
        assert src.count(mark)==1
        for change in (0,1,2,3):
            name=arm+('','-only','-pause','-read')[change]
            body=src.replace(mark,'self.opening_block(True)') if change else src
            if change>=2:
                target="self.opening_block(True):\n            self.edit_hold='Shopping cancelled'"
                assert body.count(target)==1
                body=body.replace(target,target+"if self.opening_block(False)else 'Cart edits withheld'")
            if change==3:
                mark2="if self.cart_touched and self.cart_seen_at<self.cart_at and self.role('cart_view')and self.left()>self.limits.cart_view_keep"
                assert body.count(mark2)==1
                body=body.replace(mark2,"if (self.cart_touched and self.cart_seen_at<self.cart_at or self.opening_block(True)and not self.current_view()and list(self.roles.values()).count(self.role('cart_view'))==1)and self.role('cart_view')and self.left()>self.limits.cart_view_keep")
            b=body.encode()
            meta[name]=dict(bytes=len(b),room=899999-len(b),sha256=hashlib.sha256(b).hexdigest())
            (scratch/f'arms/{name}.py').write_bytes(b)
    (scratch/'meta.json').write_text(json.dumps(meta))
    sys.argv=[sys.argv[0],str(scratch),str(out)]
    for arm in meta:
        m=M['load'](scratch,arm)
        rows=stats[arm]=dict(entry=D['entries'](scratch,arm))
        for mode in ('wrong','revoked','no edit','no payment','neither','prior','scheduled','shared','dropped','kit','missing','recover','hidden','revised','zero','negative','two'):
            rows[mode]=D['step'](m,mode)
        print(arm,[(v['edits'],v['paid'],len(v['calls']),len(v['models'])) for v in rows['entry'].values()],flush=True)
    assert stats['base']==stats['selected'] and stats['base-only']==stats['selected-only']
    assert stats['base-pause']==stats['selected-pause']
    assert stats['base-read']==stats['selected-read']
    for k in stats['base']:
        if k not in ('entry','no edit'):assert stats['base'][k]==stats['base-only'][k]
    (out/'authority-Codex.json').write_text(json.dumps(dict(programs=meta,results=stats),indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
