"""Independent branch tests. Scripted inputs start at a specified reader or search decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial15 import *
def setup(a,rows=None):
    obj=stores.Store(a,'cheaper')
    q=a.Loom(obj.question)
    q.roles=dict(obj.brief['roles'])
    q.brief=deepcopy(obj.brief)
    q.read_items(q.brief)
    q.read_limits(q.brief)
    q.id_key,q.price_key,q.stock_key='sku','price','stock'
    q.items[0].musts=[]
    if rows is None:rows=obj.view['opening']['results']
    q.absorb({'results':rows})
    q.collect_fields({'results':rows})
    q.full.update({r['sku']:r for r in rows})
    return q
def product(i,value,prop='finish',shelf='notebooks',other=True):
    attrs={prop:value}
    if other:attrs['weight']='standard'
    return dict(sku=i,title='Notebook',category=shelf,price=7,stock=4,currency='GBP',attributes=attrs)
def reader(a,case,v,want,held='matte',key='finish',shape='two'):
    rows=[product('NB-52',held,key,other=shape!='one')]
    if shape=='foreign':
        rows[0]['category']='covers'
        rows.append(product('NB-77','gloss'))
    if shape=='seen':
        rows.append(product('NB-77','dark matte'))
    if shape=='cross':
        rows.append(product('NB-77','satin'))
    if shape=='reverse':
        rows.insert(0,product('NB-77','satin'))
    q=setup(a,rows)
    need='finish: '+v
    expected='finish: '+want
    reply=dict(needs=[dict(item=1,need=need)])
    told=[]
    before=q.gate_key('order')
    q.take_heard(deepcopy(reply),told)
    now=q.gate_key('order')
    assert before!=now and told==q.items[0].told and len(told)==1
    active=q.needs_now()
    result=dict(need=need,kept=told[0],expected=expected,shape=shape,field=key,value=held,active=active,
                fit=q.states_needs('NB-52',1),near=q.near_states('NB-52',told[0]),
                words=q.value_words(1),order_key=sha(now[1].encode()),key_includes_term=told[0] in now[1])
    q.take_heard(deepcopy(reply),told)
    assert len(told)==1
    q.take_heard(dict(drop=[dict(item=1,property='finish')]),told)
    assert not q.needs_now() and q.gate_key('order')!=now and q.step==q.msg_used==0
    return result
def readers(a):
    keep=['no matte','avoid matte','matte free','matte without backing','no more matte','exclude matte',
          'not matte','anything but matte','never matte','dark matte','silk matte','matte finish both sides',
          'matte or gloss','matte and satin','matte or satin','matte-like','matte blue','matte with foil',
          'non-matte','semi matte','matte except embossed','under 4 matte','matte as shown on the page',
          'matte','gloss','no satin','matte with no texture','NOT MATTE','no 2 mm matte','matté matte']
    clean=['matte please','matte, please','only matte','please matte','exactly matte','matte only',
           'matte exactly','matte, nothing else']
    data={s:reader(a,s,s,s) for s in keep}
    data.update({s:reader(a,s,s,'matte') for s in clean})
    for k,s,w,h,key,kind in (
        ('one','dark matte','dark matte','matte','finish','one'),
        ('foreign','silk matte','silk matte','matte','finish','foreign'),
        ('seen','dark matte','dark matte','matte','finish','seen'),
        ('cross','matte and satin','matte and satin','matte','finish','cross'),
        ('reverse','matte and satin','matte and satin','matte','finish','reverse'),
        ('match','please deep blue','deep blue','deep blue','finish','two'),
        ('reverse tokens','please deep blue','please deep blue','blue deep','finish','two'),
        ('different key','matte please','matte please','matte','cover finish','two'),
        ('ambiguous','matte please','matte please','gloss, matte','finish','two'),
        ('other value','dark matte','dark matte','dark matte','finish','two'),
        ('second language','sans matte','sans matte','matte','finish','two'),
        ('code','XL matte','XL matte','matte','finish','two')):
        data['check/'+k]=reader(a,k,s,w,h,key,kind)
    return data

def paging(a,k):
    q=setup(a)
    tool='browse'
    q.roles['search']=tool
    q.schemas[tool]={'type':'object','properties':{'text':{'type':'string'},'after':{'type':'string'},
                       'at_least':{'type':'integer','minimum':1},'offset':{'type':'integer','default':0}},
                     'required':['text']}
    q.shapes[tool]=dict(rows='entries',next='following',count='total',next_arg='after',price='price',stock='stock')
    q.max_steps=45
    def page(first,token='Ab'):
        return dict(total=16,following=token,entries=[product('item-%06x'%i,'matte') for i in range(first,first+4)])
    def note(args,seen):
        q.env.step+=1
        q.note_read(tool,args,seen)
        q.tally_order(tool,seen)
    red={'text':'red'}
    blue={'text':'blue'}
    query=dict(red,after='Ab')
    expected=False
    if k.startswith('pair'):
        note(red,page(1))
        note(blue,page(1))
        note(dict(red,after='Ab'),page(5,'Cd'))
        query=dict(blue,after='Ab')
        if k=='pair-late':q.max_steps=q.step+q.tail()+1
        if k=='pair-known':
            note(query,page(9,'Ef'))
            expected=True
        if k=='pair-other':query['after']='Cd'
    else:
        prior=dict(red,after='Ab')
        if k=='case':query['after']='aB'
        if k=='space':query['after']=' Ab'
        if k=='term':query['text']='RED'
        if k=='quantity':query['at_least']=1
        if k=='offset':query['offset']=0
        if k=='reordered':query={'after':'Ab','text':'red'}
        if k in ('same','reordered','offset'):expected=True
        note(prior,page(5,'Cd'))
        if k=='stale':q.version+=1
    old=q.step
    hit=q.known_page(tool,query)
    reply=q.answer_known(a._Pending(tool,query,{}))
    assert q.step==old
    return dict(query=query,expected=expected,cached=hit is not None,answer=reply[:160] if reply else '',
                wrong=bool(reply and not expected and 'unverified' not in reply),
                reserve=q.tail(),left=q.left(),used=q.step-old,sorted=q.lists_by_id(),observed=len(q.read_calls))
def search(a):
    return {k:paging(a,k) for k in ('case','space','quantity','term','same','reordered','stale','offset',
                                    'pair-new','pair-other','pair-late','pair-known')}
def interview(a):
    q=setup(a)
    q.asked_lists=[(1,['aa','bb']),(1,['cc','dd'])]
    q.lanes={1:['aa','bb','cc','dd','ee','ff','gg','hh']}
    prior=deepcopy(q.asked_lists)
    labels=q.old_tail(1,['ee','ff','gg','hh'],4)
    return dict(before=prior,labels=labels,repeat=set(labels)&{'bb','dd'}!=set(),
                discover={key:key in labels for key in ['bb','dd','gg','hh']})
def run():
    data={}
    for arm in ('v14','S','A','N','F','C','T','CT','CTS'):
        a=ex.load(variant(arm))
        r=dict(reader=readers(a),pages=search(a),questions=interview(a))
        data[arm]=r
        print(arm,'reader mismatches',sum(x['kept']!=x['expected'] for x in r['reader'].values()),
              'false page', [k for k,x in r['pages'].items() if x['wrong']],
              'missed cache',[k for k,x in r['pages'].items() if x['expected'] and not x['answer']],r['questions']['labels'],flush=True)
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    write('probes.json.xz',run())
