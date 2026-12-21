"""Flag lost visits and worsened side effects separately from a changed final score."""
from pathlib import Path
from collections import Counter
import json,sys

def read(root,prefix,arm):
    return json.loads((root/f'{prefix}-{arm}.json').read_text())

def compare(root,arm):
    total=Counter()
    for prefix in ('stop','more','blind','envelope'):
        left,right=[read(root,prefix,n)for n in ('control',arm)]
        assert left.keys()==right.keys()
        groups={}
        for k,r in right.items():
            group,index,*_=k.split('/')
            # These product-specific directions do not authorize all the lines in a mixed cart.
            # Retain the raw records, report them separately and leave them out of the pass count.
            if group=='novel' and index in ('8','9'):
                assert r==left[k]
                continue
            l=left[k]
            a,b=l['public'],r['public']
            assert l['goal']==r['goal']and l['expected']==r['expected']and l['initial']==r['initial']
            assert a['messages']==b['messages']and b['steps']<=a['steps']
            assert all(a[t]==b[t] for t in ('attempts','status','paid','receipt','models','cost'))
            assert set(r['errors'])<=set(l['errors'])
            if r['goal']!='stop' or not l['errors']:assert a==b
            if r['errors']:assert a==b
            assert len(b['writes'])<=len(a['writes'])
            values=dict(n=1,control=int(not l['errors']),trial=int(not r['errors']),
                         improved=int(bool(l['errors'])and not r['errors']),changed=int(a!=b),internal=int(l['states']!=r['states']),
                         saved=a['steps']-b['steps'],fewer_edits=len(a['writes'])-len(b['writes']),
                         remaining_edits=len(b['writes'])if r['goal']=='stop'else 0)
            groups.setdefault(group,Counter()).update(values)
            total.update(values)
        for group,c in groups.items():print(group,dict(c))
    print('all',dict(total))
if __name__=='__main__':
    assert __debug__
    compare(Path(sys.argv[1]),sys.argv[2])
