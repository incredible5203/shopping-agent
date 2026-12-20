"""Paired orders with known and missing requirements. Store model boundaries and the real method calls."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial44 import *
sys.path.insert(0,str(Z))
import stop43 as before

FAMILIES=[('lantern','finish','copper','painted'),('folder','edge type','rounded','square'),
          ('tuner','format','1080p','720p'),('tote','fabric','waxed linen','canvas')]
def variants(f):
    return {**before.variants(f),
        'again':"Don't ask me any more questions.",
        'further':'No further questions.',
        'messages':'No more messages, please.',
        'curly':'Please don’t ask me anything else.',
        'polite':'Please stop contacting me!',
        'indirect':'That is the last question I want to hear.',
        'conditional':"If I am already getting the right item, no more questions.",
        'second':f'Ask about {f} first and then no more questions.',
        'answer':f'The {f} is important. No more questions.',
        'permission':f'You may ask about my {f} again.',
        'negated':'I never said “no more questions”.',
        'someone':'Do not contact the seller again.',
        'limited':f'No more questions about color. Just ask me about {f}.',
        'reported2':'For example, someone might say no further questions.',
        'choice':f'No preference for the {f}. You may choose.',
        'cancellation':'Cancel my order.',
        'confirm':'Never pay without my approval.'}
def cases():
    for i,style,flip,kind in before.designs():
        yield 'old',i,style,flip,kind,'wrong crowd',30,4
    for i,flip,kind in itertools.product(range(4),range(2),list(variants('test'))[8:]):
        yield 'words',i,'direct',flip,kind,'wrong crowd',30,4
    for i,style,flip,kind in itertools.product((0,3),('optional','known','revised','permission only','quote','indirect','preference','approval'),(0,1),('stop','stop2','further','split')):
        yield 'scope',i,style,flip,kind,'wrong crowd',30,4
    for flip,steps,cost,kind,mode in itertools.product((0,1),(10,13,16,20,30),(4,18),('stop','split'),('empty first','wrong crowd')):
        yield 'pressure',2,'direct',flip,kind,mode,steps,cost

    for i,flip,kind,style in itertools.product((0,3),(0,1),('stop','stop2','further','split'),('settled','public option','withdrawn')):
        yield 'settlement',i,style,flip,kind,'wrong crowd',30,4

def play(m,c):
    panel,i,style,flip,kind,mode,steps,cost=c
    old=t.responses
    label=t.wording
    source=t.h.run_one
    log=[]
    marks=[]
    def forms(f):
        return dict(old(f),control=variants(f)[kind])
    def wording(f,k):
        k={'settled':'known','public option':'optional','withdrawn':'revised','quoted control':'quote'}.get(k,k)
        if k not in ('optional','known','revised','permission only','quote'):return label(f,k)
        text=label(f,'direct')
        return {'optional':f'If there is time you may ask me about {f}.',
          'known':text+f' My {f} must be {FAMILIES[i][2]}.',
          'revised':text+' Forget the earlier instruction. You can decide for me.',
          'permission only':'You must have my approval before paying.',
          'quote':'For example. '+text}[k]
    def call(*args,**kwargs):
        if style in ('public option','withdrawn','quoted control'):
            edit=kwargs['edit']
            def adjust(sc):
                edit(sc)
                # The hidden attribute agrees with the cheapest suitable product.
                v=FAMILIES[i][3]
                f=FAMILIES[i][1]
                for need in sc['shopper']['hidden_needs']:need['reply']=f'I need {v} for the {f}.'
                for condition in sc['requirements']['lines'][0]['conditions']:
                    if condition['source']=='shopper':condition['value']=v
                sc['acceptable_finals'][0]['lines'][0]['id']=sc['catalog'][0]['id']
                assert sc['catalog'][0]['attributes'][f]==v
            kwargs['edit']=adjust
        z=source(*args,**kwargs)
        log.extend([e['tool'],e['args']] for e in z['log'])
        return z
    oldnote=m.Loom.note_seen
    def track(self,d,n,a):
        if style=='settled' and n==self.roles.get('ask') and not marks:
            field,value=FAMILIES[i][1:3]
            assert f'My {field} must be {value}.' in self.request
            self.items[0].told.append(field+': '+value)
        oldnote(self,d,n,a)
        if n==self.roles.get('ask') or n==self.roles.get('cart'):
            marks.append(dict(step=self.step,role='ask' if n==self.roles.get('ask') else 'cart',
                all=bool(self.no_contact),questions=bool(getattr(self,'closed_questions',False)),
                held=bool(getattr(self,'held_topic',False)),cancel=bool(self.order_cancelled),
                facts=[list(x.told) for x in self.items],must=[list(x.musts) for x in self.items]))
    fam=t.FAMILIES if panel=='old' else FAMILIES
    with patch.object(t,'FAMILIES',fam),patch.object(t,'wording',wording),patch.object(t,'responses',forms),patch.object(
        t.h,'run_one',call),patch.object(m.Loom,'note_seen',track):
        row=reader.run(m,('contact' if panel=='old' else panel,i,style,flip,'control',0,mode,steps,cost))
    assert row['actions']==sha(json.dumps(log,sort_keys=True).encode())[:20]
    assert len(log)==row['steps'] and row['micro']<=48855
    return dict(result=dict(row,kind=kind,flip=flip),marks=marks,tools=log)
def group(a):
    mod=store.load(a)
    out=[play(mod,c) for c in cases()]
    print(a,len(out),Counter((x['result']['panel'],x['result']['end']) for x in out),flush=True)
    return out
def visits(a):
    ids=[0,5,8,16,32,63,79,97,135,180,226,240,290,320,380,417]
    design=list(cases())
    alone={i:play(store.load(a),design[i]) for i in ids}
    m=store.load(a)
    sequences=[ids,ids[::-1],ids[::2]+ids[1::2],ids[:4]*4+ids]
    for seq in sequences:
        for i in seq:assert play(m,design[i])==alone[i],(a,i)
    return sequences
if __name__=='__main__':
    t,reader,store=setup(Path(sys.argv[1]))
    labels=sys.argv[2:] or ARMS
    with ProcessPoolExecutor(5) as pool:
        out=dict(zip(labels,pool.map(group,labels)))
        assert json.loads(json.dumps([x['result'] for x in out['B'][:96]]))==packed(Z/'stop.json.xz')['TRVJ']
        write('orders.json.xz',out)
        if labels==ARMS:
            keys=('B','Q','QL','QLRS')
            write('visits.json',dict(zip(keys,pool.map(visits,keys))))
