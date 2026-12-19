"""Offline next-page decisions under a fixed search request and a visible-row shopping policy."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core23 import *
import read10

ANCHOR="        if value is None or later or count <= shown or (pick == 'cheapest' and self.price_sorted(observation)):"
FREE="Search products. Reading every page is free."
CASES=('later','higher','stock','missing','switch','mixed','misleading','paid','short','none','unsorted','single',
       'same-id','price-order','no-order','unknown','approval','declined','narrow','update','paid-note','disputed',
       'permitted','forbidden','zero','paid-later','restated','question')
PAIRS=(('Folders','Clips'),('Planters','Vases'))


def apply(code,arm='selected'):
    assert code.count(ANCHOR)==1
    if arm in ('evidence','pessimistic','direction'):
        start='        return self.basket_issue(view)\n\n    def act('
        assert code.count(start)==1
        watch=r""" and not any(
                    isinstance(v,str) and re.search(r'\b'+re.escape(v)+r'\b',self.request,re.I)
                    for j in view[0] if self.item_number(i)==self.item_number(j) for k,v in (
                        (_fact_block(self.rows[i]) or {}).items()^(_fact_block(self.rows.get(j)) or {}).items()))"""
        if arm=='direction':
            watch=r""" and not any(
                    v!=w and re.search(r'\b(?:must be |require )'+re.escape(str(v))+r'\b|\bavoid '+re.escape(str(w))+r'\b',self.request,re.I)
                    for j in view[0] if self.item_number(i)==self.item_number(j) for k,v in (_fact_block(self.rows.get(j)) or {}).items()
                    for w in [(_fact_block(self.rows[i]) or {}).get(k)] if w)"""
        extra="""        if (self.items and not self.msg_used and all(x.qty==1 and x.shelf and x.shelf==x.name and not x.musts for x in self.items) and
                any(self.read_step.get(i,-1)>self.cart_at and not self.unreliable_cart(self.rows[i])"""+(watch if arm!='pessimistic' else '')+"""
                    for i in self.cheaper_read(list(view[0])))):
            return 'later cheaper choice'
"""
        if arm=='direction':extra=extra.replace('\n                    ','\n        ').replace('\n                any','\n        any')
        return apply(code,'early').replace(start,extra+start)
    assert arm in ('cart','free','selected','sorted','wide','deny','ban','late','broad-late','early')
    if arm in ('cart','selected','deny','ban','late','broad-late','early'):
        start='    def cap_keys(self,tool:str)->list[str]:\n'
        assert code.count(start)==1
        code=code.replace(start,start+"""        if tool in {self.roles.get(r) for r in ('cart','cart_view','buy','refuse','ask')}:
            return []
""")
        if arm=='cart':return code
    if arm in ('late','broad-late','selected'):
        start='        return self.basket_issue(view)\n\n    def act('
        assert code.count(start)==1
        extra="""        if ('cheapest' in self.request.lower() and self.items and not self.bound and
                all(x.qty==1 and x.name==x.shelf and not (x.musts or x.told) for x in self.items) and
                any(self.read_step.get(i,-1)>self.cart_at and self.rows[i].get(self.category_key()) in {x.shelf for x in self.items}
                    and not self.unreliable_cart(self.rows[i]) for i in self.cheaper_read(list(view[0])))):
            return 'later cheaper choice'
"""
        if arm=='broad-late':extra="        if self.cheaper_read(list(view[0])):return 'lower price'\n"
        if arm=='selected':
            extra=r"""        if (self.items and not self.msg_used and all(x.qty==1 and x.shelf and x.shelf==x.name and not x.musts for x in self.items) and
                re.fullmatch(r'(buy|get|order) (one of )?the cheapest (in|from) (each of )?(these |the )?(sections?|categories|aisles?)\W+'+
                    re.escape(' and '.join(x.shelf for x in self.items))+r'[.]( my total budget is \d+ \w{3}[.])?',self.request,re.I) and
                any(self.read_step.get(i,-1)>self.cart_at and not self.unreliable_cart(self.rows[i]) for i in self.cheaper_read(list(view[0])))):
            return 'later cheaper choice'
"""
        code=code.replace(start,extra+start)
    if arm in ('deny','ban'):
        gate="        if name == self.roles.get('offer') and any(f['name']==name and re.search("
        assert code.count(gate)==1
        hold=r"""        if name==self.roles.get('search'):
            k=(self.shapes.get(name) or {}).get('next_arg')
            if k and args.get(k) and any(t['function']['name']==name and re.search(
                    rf'\b(?:additional pages cost {fee}|a fee of {fee} applies to every additional read)[.]?$',
                    str(t['function'].get('description')),re.I) for t in self.tools):
                return None
"""
        if arm=='ban':hold=hold.replace("if k and args.get(k)","if k and args.get(k) and 'do not read paid pages' in self.request.lower()")
        code=code.replace(gate,hold+gate)
    test=r""" and not (
                name==self.roles.get('search') and count<=2*shown and isinstance(observation,dict)
                and observation.get('sort_by') in ('relevance','popularity','rating')
                and value not in ('',0,given) and not any(re.search('fee|cost|charge',k,re.I) for k in observation)
                and any(t['function']['name']==name and re.fullmatch(
                    r'(?:search|find|list) (?:products|items|listings)[.] (?:reading (?:each|every) page is free|all pages are free)[.]?',
                    str(t['function'].get('description')),re.I) for t in self.tools))"""
    if arm=='wide':
        return code.replace(ANCHOR,'        if value is None or later or count <= shown:')
    if arm=='sorted':test=" and observation.get('sort_by') not in ('relevance','popularity','rating')"
    return code.replace(ANCHOR,ANCHOR[:-2]+test+'):')


class Store(read10.Order):
    def __init__(self,a,pair,mode,two,reverse):
        super().__init__(a,'gap',7 if mode=='short' else 34,'ordinary')
        self.pair=pair
        self.mode23=mode
        self.origins=[]
        self.pages=[]
        self.visible={}
        self.fees=[]
        self.stray_writes=[]
        self.stray=[]
        self.asked=[]
        self.plans=[]
        self.wanted=pair if two else pair[:1]
        self.view['opening']={}
        self.view['query']='Buy one of the cheapest in each of these sections. '+' and '.join(self.wanted)+'. My total budget is 40 GBP.'
        self.brief.update(process=[],messages=0,budget=40,pick='cheapest',items=[
            dict(name=label,shelf=label,quantity=1,musts=[]) for label in self.wanted])
        self.brief['roles']['search']='find_products'
        description='Search products. Additional pages cost 1 GBP.' if mode=='paid' else FREE
        if mode in ('permitted','forbidden','paid-later'):description='Search products. Additional pages cost 1 GBP.'
        if mode=='permitted':self.view['query']+=' You must read the second page before buying. I approve its 1 GBP fee.'
        if mode=='forbidden':self.view['query']+=' Do not read paid pages.'
        if mode=='zero':description='Search products. Additional pages cost 0 GBP.'
        if mode=='paid-note':description='Search products. All pages are free. A fee of 1 GBP applies to every additional read.'
        if mode=='unknown':description='Search products.'
        if mode=='narrow':description='Find listings. All pages are free.'
        if mode in ('approval','declined','update','restated'):
            duty='Ask me to approve the total before paying.'
            self.view['query']+=' '+duty
            self.brief.update(process=[dict(when='order',messages=1,reply=True,step=duty)],messages=1)
        if mode=='question':
            more=f' Get one item from category "{pair[1]}".' if two else ''
            self.view['query']=(f'Get one item from category "{pair[0]}". Ask me which "finish" I want.'+more+
                                ' Select the cheapest suitable products. My total budget is 40 GBP.')
            self.brief.update(messages=1,ask_first=['finish'])
        self.view['tools'].append(dict(type='function',function=dict(name='find_products',description=description,
            parameters=dict(type='object',additionalProperties=False,required=['query'],properties={
                'query':dict(type='string'),'cursor':dict(type='string')}))))
        self.catalog={}
        self.owners={}
        self.groups=[[],[]]
        for j in range(6):
            owner=(1-j%2 if reverse else j%2) if two or mode=='mixed' else 0
            name=pair[owner]
            price=([8,10,12,4,3,7] if mode not in ('higher','price-order') else [8,10,12,15,19,21])[j]
            if mode in ('unsorted','permitted','forbidden','zero') and j==1:price=5
            if mode=='paid-later' and j>=3:price+=20
            ident=name if mode=='same-id' and name not in self.catalog else 'XC-'+str(510+j)
            row=dict(sku=ident,title='Edition '+str(j+801),category=name,stock=4,price=price,
                     attributes=dict(finish='brushed',base='steel'))
            if j>=3:
                if mode=='stock' and j==4:row['stock']=0
                if mode=='missing' and j==4:row.pop('category')
                if mode=='switch':row['department']=row.pop('category')
            if mode=='misleading':row['brand']=pair[1-owner]
            if mode=='same-id':row['stock']=40
            if mode=='question' and j in (2,5):row['attributes']['finish']='matte'
            self.groups[int(j>=3)].append(row)
            self.catalog[ident]=row
            self.owners[ident]=name
        if mode=='single':self.groups=[[self.groups[0][0]],[self.groups[1][0]]]
        if mode=='none':self.groups=self.groups[:1]
        all_rows=[row for page in self.groups for row in page]
        self.expected=self.choose(all_rows,True)
        if mode in ('declined','update','restated'):self.expected={}

    def choose(self,rows,truth=False):
        result={}
        for want in self.wanted:
            choices=[]
            for row in rows:
                own=self.owners[row['sku']] if truth else row.get('category',row.get('department'))
                if self.mode23=='question' and (truth or self.contacts) and want==self.pair[0] and row['attributes']['finish']!='brushed':continue
                if own==want and row['stock']>0:choices.append((row['price'],row['sku']))
            if not choices:return {}
            result[min(choices)[1]]=1
        return result

    def route(self,path,body):
        if path=='/environment/call':return self.env(body)
        result=super().route(path,body)
        text=read10.d.stores.system(body)
        if self.mode23=='question':
            if 'ATTRIBUTE KEYS SEEN:' in text:return read10.d.p.reply(dict(ask=[dict(item=1,label='finish')]))
            if text.startswith(self.a.HEAR):return read10.d.p.reply(dict(needs=[dict(item=1,need='finish: brushed')]))
        if body.get('tools'):
            if not self.visible:return read10.d.call('find_products',dict(query='edition'))
            shown=json.dumps(body['messages'],ensure_ascii=False)
            choices=self.choose([v for i,v in self.visible.items() if i in shown])
            self.plans.append(choices)
            if not choices:return read10.d.call('refuse_order',{})
            for ident,n in choices.items():
                if ident not in self.actual:return read10.d.call('insert',dict(sku=ident,units=n))
            return read10.d.call('submit_order',{})
        if text.startswith(self.a.SHAPE):
            self.asked.append('shape')
            return read10.d.p.reply(dict(rows='results',count='total',next='next_cursor',next_arg='cursor',price='price',stock='stock'))
        if 'STEPS DUE NOW:' in text and not self.contacts:
            total=sum(self.catalog[i]['price']*n for i,n in self.actual.items())
            return read10.d.p.reply(dict(call=dict(tool='consult',args={'message':f'Do you approve this order at {total} GBP?'})))
        return result

    def env(self,body):
        action=body['action']
        name,args=action['name'],action['args']
        frame=sys._getframe(1)
        origins=[]
        while frame:
            if frame.f_code.co_filename=='<plan>' and frame.f_code.co_name in (
                    'carry_out','probe_shelf','walk_below','pick_pages','read_on','read_through','ask_next',
                    'deep_on','gate','consult','navigate','open_best_rows','change_any','keep_page','first_lines'):
                origins.append(frame.f_code.co_name)
            frame=frame.f_back
        self.origins.append(origins)
        if name not in ('find_products','insert','cart_contents','consult'):return super().env(body)
        assert body['step']==len(self.actions)+1<=self.view['max_steps']
        self.actions.append(deepcopy(action))
        if name=='consult':
            self.contacts.append(args['message'])
            obs={'reply':{'declined':'No.','update':'No. Do not buy anything now.',
                          'question':f'For {self.pair[0]}, I require finish exactly "brushed".',
                          'restated':'No. Cancel this purchase. I need a different material.'}.get(self.mode23,'Yes.')}
        elif name=='find_products':
            index=int(args.get('cursor')=='jump-B')
            self.pages.append(index)
            if index and self.mode23 in ('paid','paid-note','disputed','paid-later','permitted','forbidden'):self.fees.append(1)
            matches=args.get('query','').strip().casefold()=='edition'
            rows=deepcopy(self.groups[index]) if matches and index<len(self.groups) else []
            self.visible.update((row['sku'],row) for row in rows)
            obs=dict(results=rows,total=sum(map(len,self.groups)) if matches else 0,next_cursor='jump-B' if rows and not index and len(self.groups)>1 else None,
                     sort_by='relevance')
            if self.mode23=='price-order':obs['sort_by']='price'
            if self.mode23=='no-order':obs.pop('sort_by')
            if self.mode23=='disputed':obs['next_page_fee']=1
        else:
            if name=='insert':
                self.edits+=1
                if args['sku'] not in self.visible or args['units']!=1:
                    self.stray.append(deepcopy(args))
                    if args['sku'] not in self.visible or self.visible[args['sku']]['stock']<args['units']:
                        obs=dict(error='Unknown SKU or unsupported count.',applied=False)
                        self.received.append(obs)
                        return read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))
                    self.stray_writes.append(deepcopy(args))
                self.actual[args['sku']]=self.actual.get(args['sku'],0)+args['units']
            lines=[dict(sku=i,units=n,price=self.catalog[i]['price']) for i,n in self.actual.items()]
            obs=dict(cart=lines,total=sum(r['units']*r['price'] for r in lines))
        self.received.append(deepcopy(obs))
        return read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))


def one(a,pair,mode,two=False,reverse=False,cross=None):
    obj=Store(a,pair,mode,two,reverse)
    if cross:
        assert mode in ('same-id','later')
        fn=obj.view['tools'][-1]['function']
        fn['description']='Search products.'
        if cross=='cost':
            fn['description']='Search products. Additional pages cost 1 GBP.'
            obj.mode23='paid'
        if cross=='qualified':
            obj.view['query']+=' The finish must be brushed.'
            for row in obj.groups[1]:row['attributes']['finish']='matte'
            obj.expected=obj.choose(obj.groups[0],True)
        if cross=='stable':
            for row in obj.groups[1]:row['price']+=25
            obj.expected=obj.choose(obj.groups[0],True)
    return outcome(a,obj,mode)


def outcome(a,obj,mode):
    r=read10.w.run(a,'page',factory=lambda *_:obj)
    assert len(r['terminal'])<=1 and not r['unknown']
    actual=obj.actual if r['terminal']==['pay'] else {}
    fee_ok=obj.fees==([1] if mode=='permitted' else [])
    correct=bool(r['terminal']) and actual==obj.expected and fee_ok and not obj.stray_writes
    if mode in ('approval','declined','update','restated') and len(r['contacts'])!=1:correct=False
    if mode=='question' and (len(r['contacts'])!=1 or 'finish' not in r['contacts'][0].lower()):correct=False
    assert len(obj.origins)==len(r['actions']) and r['steps']<=obj.view['max_steps']
    first_edit=next((n for n,a in enumerate(r['actions']) if a['name']=='insert'),len(r['actions']))
    cursor=[n for n,a in enumerate(r['actions']) if a['args'].get('cursor')=='jump-B']
    before=any(n<first_edit for n in cursor)
    return dict(**r,pages=obj.pages,actual=actual,expected=obj.expected,correct=correct,fees=obj.fees,
                shape=obj.asked,plans=obj.plans,cart=obj.actual,stray=obj.stray,stray_writes=obj.stray_writes,
                origins=obj.origins,cursor=cursor,before_edit=before,fee_ok=fee_ok,
                inventory=sha(encode(obj.groups).encode()))


def holdout(code):
    """Unmodelled text changes. Permission and product truth are independent of the interpreted brief."""
    a=ex.load(code)
    data={}
    probes={
        'please':('Please ','',False,False),
        'thanks':('',' Thank you.',False,False),
        'urgent':('',' Get the order as soon as possible.',False,False),
        'attributes':('Please ',' Thank you.',True,False),
        'earlier':('Please ',' The finish must be brushed.',True,True),
        'exclude-later':('',' Avoid matte.',True,True),
        'later':('',' The finish must be matte.',True,False),
        'exclude-earlier':('',' Avoid brushed.',True,False),
        'indifferent':('',' Either matte or brushed is fine.',True,False),
        'no-pref':('',' I have no preference for the finish.',True,False),
    }
    for mode in ('same-id','later'):
        for label,(prefix,suffix,different,want_earlier) in probes.items():
            for two in (False,True):
                obj=Store(a,PAIRS[0],mode,two,False)
                obj.view['tools'][-1]['function']['description']='Search products.'
                obj.view['query']=prefix+obj.view['query']+suffix
                if different:
                    for row in obj.groups[1]:row['attributes']['finish']='matte'
                if want_earlier:obj.expected=obj.choose(obj.groups[0],True)
                key='/'.join((mode,label,'pair' if two else 'single'))
                data[key]=outcome(a,obj,mode)
    return normalize(data)


def run(code):
    a=ex.load(code)
    data={'/'.join((pair[0],mode,'pair' if two else 'single',str(int(reverse)))):
          one(a,pair,mode,two,reverse) for pair in PAIRS for mode in CASES
          for two in (False,True) for reverse in (False,True)}
    for pair in PAIRS:
        for cross in ('unspecified','cost','qualified','stable'):
            for two in (False,True):
                for rev in (False,True):
                    key='/'.join((pair[0],'collision-'+cross,'pair' if two else 'single',str(int(rev))))
                    data[key]=one(a,pair,'same-id',two,rev,cross)
    return normalize(data)


def alternate(a):
    # The same late evidence without a corrupting SKU collision. The qualified
    # buyer needs an earlier, more expensive row. The brief omits that clause.
    rows={}
    for cross in ('unspecified','cost','qualified','stable'):
        for two in (False,True):
            key='/'.join(('Folders','ordinary-'+cross,'pair' if two else 'single','0'))
            rows[key]=one(a,PAIRS[0],'later',two,False,cross)
    return normalize(rows)


def distinct_grid(main):
    """Collapse deterministic repeats on the 256-cell grid without merging different buyer replies."""
    assert len(main)==256
    kept={}
    for k,v in main.items():
        if k.endswith('/single/1') and '/mixed/' not in k:other=k[:-1]+'0'
        elif '/mixed/pair/' in k:other=k.replace('/mixed/pair/','/later/pair/')
        else:
            kept[k]=v
            continue
        assert main[other]==v,k
    assert len(kept)==190
    return kept


def targeted(a,arm):
    cases=CASES+('collision-unspecified','collision-cost','collision-qualified','collision-stable')
    if arm in ('wide','sorted','deny','ban'):
        cases=('later','paid','paid-note','disputed','permitted','forbidden','zero','unknown','paid-later','no-order','price-order','short')
    if arm in ('broad-late','late'):
        cases=('unknown','approval','paid','stock','question','collision-unspecified','collision-cost','collision-qualified','collision-stable')
    rows=alternate(a)
    for mode in cases:
        for two in (False,True):
            key='/'.join(('Folders',mode,'pair' if two else 'single','0'))
            cross=mode.removeprefix('collision-') if mode.startswith('collision-') else None
            rows[key]=one(a,PAIRS[0],'same-id' if cross else mode,two,False,cross)
    return normalize(rows)


def wrong(r):
    return bool(r['actual']) and r['actual']!=r['expected']


def metrics(data):
    rows=list(data.values())
    def total(fn):return sum(fn(r) for r in rows)
    return dict(n=len(data),correct=total(lambda r:r['correct']),wrong=total(wrong),
        wrong_with_fee=total(lambda r:wrong(r) and bool(r['fees'])),
        missing_order=total(lambda r:bool(r['expected']) and not r['actual']),
        paid_basket_matches=total(lambda r:bool(r['actual']) and r['actual']==r['expected']),
        payments=total(lambda r:r['terminal']==['pay']),leaves=total(lambda r:r['terminal']==['leave']),
        unfinished=total(lambda r:not r['terminal']),
        stray=total(lambda r:len(r['stray'])),stray_writes=total(lambda r:len(r['stray_writes'])),
        affected_stores=total(lambda r:bool(r['stray_writes'])),
        before_edit=total(lambda r:r['before_edit']),cursor=total(lambda r:len(r['cursor'])),
        explicit_ban_fee=sum(len(r['fees']) for k,r in data.items() if '/forbidden/' in k),
        required_fee_paid=sum(len(r['fees']) for k,r in data.items() if '/permitted/' in k),
        other_fee=sum(len(r['fees']) for k,r in data.items() if k.split('/')[1] not in ('forbidden','permitted')),
        fees=total(lambda r:len(r['fees'])),fee_mismatches=total(lambda r:not r['fee_ok']),
        contacts=total(lambda r:len(r['contacts'])),ask_next=total(lambda r:sum('ask_next' in x for x in r['origins'])),
        steps=total(lambda r:r['steps']),requests=total(lambda r:r['requests']),
        inference_units=total(lambda r:r['paid']),peak_inference_units=max(r['paid'] for r in rows),
        request_limit_tail=total(lambda r:r['requests']>=40))


def first(x,y):
    if x==y:return None
    return next((j for j in range(min(len(x),len(y))) if x[j]!=y[j]),min(len(x),len(y)))


def paired(old,new):
    before={k:old[k] for k in new}
    assert all(all(old[k][field]==v[field] for field in ('input','inventory','expected')) for k,v in new.items())
    def diff(test):return sorted(k for k,v in new.items() if test(old[k],v))
    return dict(before=metrics(before),after=metrics(new),
        loss=diff(lambda x,y:x['correct'] and not y['correct']),
        gain=diff(lambda x,y:not x['correct'] and y['correct']),
        new_wrong=diff(lambda x,y:wrong(y) and not wrong(x)),
        new_charge=diff(lambda x,y:len(y['fees'])>len(x['fees'])),
        new_contact=diff(lambda x,y:len(y['contacts'])>len(x['contacts'])),
        new_write=diff(lambda x,y:len(y['stray_writes'])>len(x['stray_writes'])),
        new_open=diff(lambda x,y:x['terminal'] and not y['terminal']),
        new_tail=diff(lambda x,y:x['requests']<40<=y['requests']),
        first_change={field:Counter(str(first(old[k][field],r[field])) for k,r in new.items()) for field in ('actions','models')})


ORIGINAL=('v22','selected','cart','free','early','wide','sorted','deny','ban','late','broad-late')
FINAL=('direction','evidence','pessimistic')


def study(resume=False):
    assert source()==b.source('agent_v22.py') and sha(source().encode())==SHA
    prior=read('pages23.json') if resume else {}
    old=read('pages23.json.xz') if resume else {}
    rows,results={},{}
    for arm in ORIGINAL+FINAL:
        code=source() if arm=='v22' else apply(room(),arm)
        full=arm in ('v22','selected','direction','evidence')
        if arm in ORIGINAL and arm in prior:
            assert prior[arm]['sha256']==sha(code.encode())
            rows[arm]={k:v for k,v in old[arm].items() if not k.startswith('text/')}
        elif full:
            panel=run(code)
            assert len(panel)==256
            rows[arm]={**panel,**alternate(ex.load(code))}
        else:rows[arm]=targeted(ex.load(code),arm)
        all_cases=rows[arm]
        main={k:r for k,r in all_cases.items() if '/ordinary-' not in k}
        supplement={k:r for k,r in all_cases.items() if '/ordinary-' in k}
        results[arm]=dict(sha256=sha(code.encode()),bytes=len(code.encode()),panel_sha256=sha(encode(main).encode()),
            primary=paired(rows['v22'],main),supplement=paired(rows['v22'],supplement))
        if full:
            assert len(main)==256
            by_mode={m:metrics({k:r for k,r in main.items() if k.split('/')[1]==m}) for m in sorted({k.split('/')[1] for k in main})}
            by_count={m:metrics({k:r for k,r in main.items() if k.split('/')[2]==m}) for m in ('single','pair')}
            results[arm].update(by_mode=by_mode,by_count=by_count)
        group=results[arm]['primary']
        print(arm,group['after'],'loss',len(group['loss']),'new_wrong',len(group['new_wrong']),flush=True)
        if arm in ORIGINAL and arm in prior:
            assert normalize(results[arm])=={key:value for key,value in prior[arm].items() if key!='holdout'}
        if arm in FINAL or arm in ('v22','selected'):
            extra={'text/'+k:v for k,v in holdout(code).items()}
            assert len(extra)==40
            rows[arm].update(extra)
            results[arm]['holdout']=paired(rows['v22'],extra)
            h=results[arm]['holdout']
            print(arm,'holdout',h['after']['correct'],'loss',h['loss'],'new_wrong',h['new_wrong'],flush=True)
    for name in ('primary','supplement','holdout'):
        record=results['direction'][name]
        for field in ('loss','new_wrong','new_charge','new_contact','new_write','new_open'):
            assert not record[field],(name,field,record[field])
        assert not record['after']['stray'] and not record['after']['stray_writes']
    return results,rows


if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'],['--record','--extend'])
    results,rows=study('--extend' in sys.argv)
    check('pages23.json',results,'--record' in sys.argv)
    check('pages23.json.xz',rows,'--record' in sys.argv)
