"""Independent one-contact transfers, selected field and refusal controls. Fresh replies on every call."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fresh import *
def once(m,i,style,mode):
    def edit(s):
        if any(o['op']=='finish' for o in s['interface']['ops'].values()):alternate(s)
        else:ordinary(s)
        s['message_budget']=1
        q=s['query'].replace('at most 3 messages','at most 1 message')
        x=s['shopper']['hidden_needs'][0]
        field=x['id']
        direct='Please ask me about my '+field+' before choosing.'
        if style=='prefer':direct='Find out what '+field+' I prefer, ask me first.'
        if style=='need':direct='Ask me for the '+field+'.'
        if style=='two':direct='Ask me about my '+field+' and brand before choosing.'
        if style=='other':direct='You will need to find out my preference.'
        if style!='original':
            q,n=re.subn(r"(?:I haven't said|I've left one thing out:) which [^.]+?ask me before you choose[.]",direct,q)
            assert n==1,(i,q)
        if style=='rephrase' and 'defers' not in x['reply']:
            x['reply']='Please keep my choice in mind. '+x['reply']
        s['query']=q
    return dict(wording=style,**record(m,IDS[i],mode,edit=edit))
def group(arm):
    m=load(arm)
    rs=[]
    for i in (0,1,3,4,11,12,16,19,21):
        for style in ('original','direct','need','prefer','rephrase','two','other'):
            for mode in ('good','degraded') if style in ('original','direct') else ('good',):
                rs.append(dict(arm=arm,**once(m,i,style,mode)))
    print(arm,Counter((r['end'],r['grade']) for r in rs),flush=True)
    return rs
def boundary():
    from types import SimpleNamespace
    cases={
        'explicit':'Please ask me about my waist before choosing.',
        'preferred':'See what waist I prefer, ask me first.',
        'verb':'Ask me for the waist.',
        'negated':'Do not ask me about my waist.',
        'apostrophe':'Don’t ask me about my waist.',
        'alternative':'Ask me about waist or length.',
        'two':'Ask me about my waist and length.',
        'two questions':'Ask me about waist. Then ask me about length.',
        'unrelated':'Ask me about my preferred shade.',
        'unresolved':'I need to make a choice.',
        'prior':'I already specified what waist I want, ask me about length.',
        'case':'ASK ME ABOUT MY WAIST.',
        'not a direct field':'Ask me about my waist size.',
        'contact grant':'Ask me about my waist. Get permission before payment.'}
    rows=[]
    for arm in ('B','P','T'):
        m=load(arm)
        for label,text in cases.items():
            for add in ('clear','already asked','reserved','multiple','process','field duty','answered','one label','multi contact'):
                o=m.Loom.__new__(m.Loom)
                m.Interview._state(o)
                o.request=text
                o.items=[SimpleNamespace(told=['waist: 32'] if add=='answered' else [])]*(2 if add=='multiple' else 1)
                o.msg_limit=2 if add=='multi contact' else 1
                o.msg_used=int(add=='already asked')
                o.held=o.gate_msgs=0
                o.reserve=int(add=='reserved')
                o.process=[1] if add=='process' else []
                o.field_questions={(1,'waist'):1} if add=='field duty' else {}
                o.lane_pick=lambda:(1,['length'] if add=='one label' else ['length','waist'])
                o.compose=lambda number,labels,apart:(labels,'?')
                o.no_contact=add=='field duty' # shield the old mandatory field branch in the isolated scheduler
                res=o.next_question()
                rows.append(dict(arm=arm,wording=label,state=add,labels='|'.join(res[1])))
    write('selection.csv',rows)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:
        write('focus.csv',sum(pool.map(group,['B','P','L','T']),[]))
    boundary()
