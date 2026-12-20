"""Control the parsed payload after hearing. Test owner, answer location and the next open field."""
from pathlib import Path
import sys,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
def measure():
    rows=[]
    for owner,labels in itertools.product((1,2),(['material'],['material','size'],['size','material'])):
        for mode,expected in [('new','fact'),('restated','fact'),('rephrased','fact'),('opposite','revision'),
                              ('drop','dropped'),('other','open'),('sibling','open'),('free','indifferent'),
                              ('unparsed','open'),('split','split'),('new pair','fact')]:
            o=sem.state()
            o.category_key=lambda:None  # empty catalog, no twin fields
            keys=['material','size','color']
            o.set_lanes({1:keys[:],2:keys[:]})
            x=o.items[owner-1]
            if mode in ('restated','rephrased','opposite','drop'):
                x.told=['material: cotton']
            value={'rephrased':'MATERIAL: Cotton','opposite':'material: wool'}.get(mode,'material: cotton')
            payload=dict(needs=[],crowded=[],free=[],drop=[])
            if mode in ('new','restated','rephrased','opposite','new pair','other','sibling'):
                payload['needs'].append(dict(item=3-owner if mode=='other' else owner,need='size: medium' if mode=='sibling' else value))
                if mode=='new pair':payload['needs'].append(dict(item=owner,need='size: medium'))
            elif mode=='drop':payload['drop'].append(dict(item=owner,property='material'))
            elif mode=='free':payload['free'].append(dict(item=owner,property='material'))
            elif mode=='split':payload['crowded']=[1]
            code=json.dumps(payload,sort_keys=True)
            o.hear=lambda batch,size:payload
            o.hear_answer(owner,labels,False,[(owner,'Which '+' or '.join(labels)+'?',mode)],[])
            active=[v for v in x.told if v not in x.dropped]
            left=[k for k in o.lanes[owner] if (owner,k) not in o.done_labels and not o.told_about(owner,k)]
            rows.append(dict(owner=owner,labels='|'.join(labels),mode=mode,expected=expected,injection=code,status=o.reply_kind,
                retired=int((owner,'material') in o.done_labels),known=int(o.told_about(owner,'material')),
                active='|'.join(active),inactive='|'.join(x.dropped),indifferent='|'.join(x.free),
                elsewhere='|'.join(o.items[2-owner].told),remaining='|'.join(left),follow_up=repr(o.follow_up),proved=o.lists_proved))
    return rows
if __name__=='__main__':
    _,_,store=setup(Path(sys.argv[1]))
    with patch.object(sys,'argv',['semantic',sys.argv[1]]):
        import semantics as sem
    rows=measure()
    save('state.csv',rows)
    print(len(rows),Counter((r['expected'],r['status'],r['retired'],r['known']) for r in rows))
