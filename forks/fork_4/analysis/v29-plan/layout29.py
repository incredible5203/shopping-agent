"""Only remove horizontal spaces adjoining stand-alone assignment operators."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate29 as v

def run():
    old=v.base()
    new=v.compact_tokens(old)
    assert new==v.variant('K') and v.c.equivalent(old,new)
    def tokens(text):
        return [(t.type,t.string,t.start[0],t.end[0]) for t in v.c.tokens(text)]
    x=tokens(old)
    assert x==tokens(new)
    lines=old.splitlines()
    after=new.splitlines()
    assert len(lines)==len(after)
    changed=[i for i,(b,r) in enumerate(zip(lines,after),1) if b!=r]
    assert all(b.replace(' ','')==r.replace(' ','') and len(b)>=len(r) for b,r in zip(lines,after))
    adverse=new.replace("self.stale_order==self.cart_lines","self.stale_order!=self.cart_lines",1)
    assert not v.c.equivalent(old,adverse) and x!=tokens(adverse)
    return dict(control=v.PIN,bytes_before=len(old.encode()),after=v.c.info(new),changed_lines=len(changed),
        physical_lines=len(lines),saved=len(old)-len(new),tokens=len(x),same_instructions=True,
        identical_token_and_line_sequence=True,inverted_guard_rejected=True)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
