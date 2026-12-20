"""Independent same-field conflicts, split requests and procedural controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial46 import *
sys.path[:0]=[str(I),str(O.parent/'v43-plan')]
import dispatch43 as d, cases43 as cases, fields45 as g
VALUES=[('fiber','linen','bag'),('leg style','dark wood','table'),('input','abc7','tablet'),('height','125cm','lamp')]
def conflicts():
    for (field,v,item),phase in itertools.product(VALUES,('first','last','retry')):
        for j,(tag,text) in enumerate(cases.forms(field,v,item).items()):
            yield 'wording',phase,field,v,item,tag,text,j<9 or (tag=='other item' and item=='lamp')
    for phase in ('first','last','retry'):
        for family,keys in [('reader',('crowded','other','malformed','free','drop','budget','contradiction')),
          ('carrier',('raw','reply','answer','nested','status','mixed','list','missing','pending','error')),
          ('state',('already known','must','dropped','free','apart','quoted','repeat','second duty','retraction',
              'other delivery','process','grant','ban','silent','field','receipt','cancelled','pending','paused','two owners')),
          ('catalog',('absent','collision','other field','model missing','model duplicate','no contrast')),
          ('procedural',('payment','approval','shipping','quantity','stock','seller','address','budget','discount code','price','unit','size code'))]:
            for tag in keys:
                field=tag if family=='procedural' else 'fabric'
                yield family,phase,field,'wool','scarf',tag,f'My {field} must be wool.',family=='carrier' and tag in ('raw','reply','answer')
def one(m,c):
    family,phase,field,v,item,tag,text,valid=c
    labels=['color',field] if phase=='last' else [field,'color']
    records=d.entries(field,[v,'silk'])
    if family=='catalog':
        if tag=='absent':records=[]
        if tag=='collision':records+=d.entries(field,[v.upper()])
        if tag=='other field':records=d.entries('lining',[v,'silk'])
        if tag=='model missing':records=d.entries(field,[v,'cotton'])
        if tag=='model duplicate':records+=d.entries(field,['SILK'])
        if tag=='no contrast':records=d.entries(field,[v,v])
    kwargs=dict(name=item,phase=phase,mode='fact')
    if family=='reader':kwargs['mode']=tag
    if family=='carrier':kwargs['envelope']=tag
    if family=='state':kwargs['state']=tag
    return d.exchange(m,labels,field,text,records,**kwargs)
def phrases():
    return dict(split='One question at a time.',separate='Could you take those separately for me?',
        named='Please ask me about the fabric first.',per='One question per turn.',
        ordinal='One question at a time. Ask me the first one on its own.',
        color='Please ask me about color first.',negative='Do not ask me about my fabric first.',
        last='I do not want any more questions.',reopen='No more questions. Actually please ask me about fabric.',
        quoted='Someone said “One question at a time.”',conditional='One question at a time if I seem confused.',
        local='No more questions about fabric.',free='One question at a time. No preference on fabric.',
        owner='Ask me about the other item first.',cancel='Cancel my order.',negated='Do not cancel my order.')
def requests():
    for cue,text in phrases().items():
        for flip in range(2):
            for state in ('clean','reserved','one contact','late','ban','silent','rushed','grant','paused','receipt','process','already known','free','dropped','two owners','other delivery'):
                yield cue,text,flip,state,'value'
            for e in ('status','mixed','missing','nested','pending','error','raw','reply','answer'):
                yield cue,text,flip,'clean',e
def question(m,c):
    cue,text,flip,state,envelope=c
    topics=['fabric','color']
    if flip:topics.reverse()
    return d.exchange(m,topics,'fabric',text,d.entries('fabric',['wool','silk']),mode='blank',state=state,envelope=envelope)

def requirements():
    return {'unsure':'I am unsure about the weave. Never pay without my approval.',
        'unknown':'I do not know about my fabric. Do not buy without my consent.',
        'check':'Please check with me before charging the card.',
        'reword':'Check with me before charging my card!',
        'old':'Never pay without my approval.',
        'conditional':'Check with me before charging my card if the cost rises.',
        'reported':'They said “Check with me before charging the card.”',
        'other':'Ask the owner before charging my card.',
        'negative':'Do not check with me before charging the card.',
        'credit':'Check with me before charging the card for a monthly plan.',
        'quote':'For instance. I am unsure about fabric. Never pay without my approval.',
        'shipping':'I am unsure about fabric. Never pay without my approval for shipping.',
        'other owner':'My friend is unsure about fabric. Never pay without my approval.',
        'plain':'I am unsure about fabric.',
        'mixed':'The fabric must be wool. Never pay without my approval.',
        'wait':'Please wait until I check the price.'}
def procedures():
    for k,t in requirements().items():
        for carrier,value in g.f.forms(t).items():
            for kind in ('plain','prior','no contact','unknown'):
                yield k,carrier,value,kind
def procedure(m,c):
    k,carrier,value,kind=c
    o=g.init(m,g.f.REQ if kind=='unknown' else g.PLAIN)
    if kind=='prior':
        o.process=[dict(when='order',step='Get my approval.',messages=1,reply=True)]
        o.keep_messages()
        assert g.send(o,g.ASK,{'reply':g.YES}) and g.test_claim(o)
    if kind=='no contact':o.no_contact=True
    key=o.gate_key('order')
    o.msg_limit=o.msg_used+2
    o.env.step+=1
    o.note_seen({'observation':value},'read' if carrier=='wrong tool' else 'chat',{})
    return dict(duty=int(o.approval_due()),new=int(key!=o.gate_key('order')),reserve=o.reserve,
        held=int(o.held_topic),closed=int(o.closed_questions),silent=int(o.no_contact),**g.terminal(o))
def group(a):
    m=rel.ex.load(trial(a))
    return dict(conflicts=[one(m,c) for c in conflicts()],requests=[question(m,c) for c in requests()],
                procedures=[procedure(m,c) for c in procedures()])
if __name__=='__main__':
    out={}
    for a in sys.argv[1:] or ['B','CREDP','C','RED','K','CREDK','P','W','CREDPJ','CREDKPJ','REDJ','CJ','CREDPJH','CREDPJHA','CREDPJHAV','CREDPJHAVQ']:
        out[a]=group(a)
        print(a,{k:len(v) for k,v in out[a].items()},flush=True)
    if len(sys.argv)>1:
        stored=packed('states.json.xz')
        for a,v in out.items():assert v==stored[a]
    else:write('states.json.xz',out)
