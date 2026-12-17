"""Simulate genuine follow-up needs after an earlier choice, with the same scripted optional plan."""
import runpy,sys,json
from pathlib import Path
lib=runpy.run_path(str(Path(__file__).with_name('questions.py')))
fx=lib['FX']
m,c=lib['m'],lib['c']
def trial(arm,lanes,approval=False):
    rows=[]
    for i,material in enumerate(('ceramic','ceramic','steel'),1):
        facts={'material':material,'tone':'ivory','finish':'gloss' if i==1 else 'matte'}
        row=fx['LIB']['listing'](f'p-m{i}','Mugs',100*i,facts)
        row['title']=f'Mug {i}'
        rows.append(row)
    replies=['Matte please.']+['Steel please.' if name=='material' else 'Any tone is fine.' for name in lanes]
    store=fx['Store'](rows,replies=replies)
    ep=fx['episode'](m,c,store,[('mug','Mugs',1,[])],budget=1300,steps=34)
    step='Ask me which finish I prefer for the mug before choosing.'
    ep.request='Buy one mug. '+step
    ep.brief['process']=[dict(when='choose',step=step,messages=1)]
    ep.read_process(ep.brief)
    ep.msg_limit=3
    ep.keep_messages()
    ep.ask_mode='single'
    ep.widen=lambda: None
    ep.probe_first=lambda *a: None
    ep.plan_lanes=lambda n:{1:lanes[:]}
    ep.hear=lambda batch,*args: dict(needs=[{'item':1,'need':'material: steel'} for _,q,a in batch if 'material' in q and a=='Steel please.'])
    ask=ep.ask_next
    def ask_next(*args,**kwargs):
        if ep.chosen and ep.msg_used >= arm:return []
        return ask(*args,**kwargs)
    if arm<3:ep.ask_next=ask_next
    ep.interview()
    ep.finish()
    expected=('bought',{'p-m3' if 'material' in lanes else 'p-m2':1})
    return dict(arm=arm,plan=lanes,questions=store.messages,requirements=ep.items[0].told,order=store.ended,expected=expected,correct=store.ended==expected)
for plan in [['material'],['tone','material'],['tone']]:
 for arm in [3,2,1]:
    result=trial(arm,plan)
    print(json.dumps(result),flush=True)
