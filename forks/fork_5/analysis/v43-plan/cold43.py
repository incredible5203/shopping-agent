"""Reproduce the discarded draft against a hearing fixture without an outgoing message."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial43 import *
def build():
    code=trial('TRVJ')
    draft=sub(code,'and self.pair_reply==batch[0] and self.msg_limit==2 and self.msg_used==1',
                   'and self.msg_limit==2 and self.msg_used==1 and self.pair_reply==batch[0]')
    draft=sub(draft,'len(batch)==1 and self.sole_answer==(labels[0],batch[0][1],batch[0][2])\n         and self.msg_used==self.msg_limit==2 and not any(heard.values()))',
           'len(batch)==1 and self.msg_used==self.msg_limit==2\n         and self.sole_answer==(labels[0],batch[0][1],batch[0][2]) and not any(heard.values()))')
    assert sha(draft.encode())=='4a115ce22a34597e74862eab3ae77df3f8c64f7661b920ab168690c84d9ca48a'
    from types import SimpleNamespace
    out=[]
    for arm,raw in [('B',BASE),('draft',draft),('TRVJ',code)]:
        m=rel.ex.load(raw)
        for labels in (['material'],['material','size']):
            o=m.Loom.__new__(m.Loom)
            m.Interview._state(o)
            o.items=[SimpleNamespace(name=name,shelf=name,musts=[],told=[],free=[],dropped=[]) for name in ('coat','boots')]
            o.full={}
            o.key_table=lambda:[('',x,1,[]) for x in ('color','material','size')]
            o.title_key=lambda:None
            o.refs=[]
            o.lanes={1:['material','size','color'],2:['color','length']}
            o.trace=[]
            o.limits=m._Limits()
            o.hear=lambda batch,size:dict(needs=[dict(item=1,need='material: denim')],crowded=[],free=[],drop=[])
            o.category_key=lambda:None
            error=''
            try:o.hear_answer(1,labels,False,[(1,'Which '+' or '.join(labels)+'?','The material has to be denim.')],[])
            except AttributeError as ex:error=ex.name
            if arm=='draft':assert error==('msg_used' if len(labels)==1 else 'msg_limit')
            else:assert not error and o.items[0].told==['material: denim']
            out.append(dict(arm=arm,width=len(labels),missing=error,stored=repr(o.items[0].told),done=repr(sorted(o.done_labels))))
    assert [{**r,'arm':'B'} for r in out[4:]]==out[:2]
    return out
if __name__=='__main__':write('cold.csv',table(build()))
