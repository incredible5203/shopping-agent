"""Independent title, category and availability checks after the two-line trial."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import products20 as p
from core20 import SOURCE,ex,sha,read,save,normalize,space,Counter,encode

def apply(code,arm='full'):
    assert arm in ('evidence','full','exact','suffix')
    def edit(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    mark='''                    name = item.name.casefold()
                    seen = False'''
    edit(mark,'''                    name = item.name.casefold()
                    stock = self.rows[i].get(self.stock_key or 'stock')
                    if type(stock) is not int or stock < bag[i]:
                        return False
                    seen = False''')
    mark='''                        for layer in (row,_fact_block(row) or {}):
                            for k,v in layer.items():
                                label = _words(k)
                                if label in ('title','name','product name','product type','item type'):'''
    edit(mark,'''                        for layer in (row,*(v for k,v in row.items() if isinstance(v,dict) and _words(k) in FIELD_GROUPS)):
                            if self.unreliable_cart(layer):
                                return False
                            for k,v in layer.items():
                                label = _words(k)
                                if label in FIELD_OWNERS and _words(v) != _words(item.shelf):
                                    return False
                                if label in ('availability','stock status') and _words(v) not in ('in stock','available'):
                                    return False
                                if label in ('stock',*AVAILABLE_COUNTS) and (type(v) is not int or v < bag[i]):
                                    return False
                                if label in ('title','name','product name','product type','item type'):''')
    if arm!='evidence':
        old='''                    if any(str(self.rows[i].get('title')).casefold() == item.name.casefold() and n != item.qty for i,n in bag.items()):
                        return 'misassigned count'
                    continue'''
        if arm=='exact':
            new='''                    if not any(str(self.rows[i].get('title')).casefold() == item.name.casefold() and n == item.qty for i,n in bag.items()):
                        return 'misassigned count'
                    continue'''
        else:
            new=r'''                    for i,n in bag.items():
                        title = _words(self.rows[i].get('title',''))
                        name = _words(item.name)
                        if (title == name and n != item.qty or title.endswith(' for ' + name)
                                or title.startswith(name + ' ') and re.search(r'\b(?:holder|cover|sleeve|case|protector|stand|pouch|accessory)$',title)):
                            return 'misassigned named item'
                    continue'''
        if arm=='full':
            new=r'''                    for i,n in bag.items():
                        title = _words(self.rows[i].get('title',''))
                        name = _words(item.name)
                        if title == name and n != item.qty:
                            return 'misassigned count'
                        if n == item.qty and (title.endswith(' for ' + name) or re.fullmatch(
                                re.escape(name) + r' (?:holder|cover|sleeve|case|protector|stand|pouch|accessory|repair kit)', title)):
                            return 'unverified named item'
                    continue'''
        edit(old,new)
    return code

FRESH=('ordinary','ready','details','pending','negative','unknown','nested-stock','short','unknown-number',
       'no-stock','allow-no-reader','stale','conflicting','single-field','status','misleading',
       'false-quantity','other-item','case','preposition','accessory','plain','qualified','fitted',
       'wide','ordinary-unequal','decorated','second-alias','other-count','pending-order')
CATEGORIES=(('guitar','microphone','music'),('fountain pen','journal','stationery'))

class Store(p.Shop):
    """The driver proposes catalogue lines even when one has become ineligible."""
    def __init__(self,a,family,case):
        unequal=case in ('accessory','preposition','case','plain','qualified','fitted','wide','ordinary-unequal',
                         'decorated','second-alias','other-count')
        super().__init__(a,'table','shared','unequal' if unequal else 'both')
        left,right,shelf=CATEGORIES[family]
        n=2 if unequal else 1
        self.view['query']=f'Please buy 1 {left} plus {n} {right}. My total budget is 30 GBP.'
        for item,record,name in zip(self.brief['items'],self.view['opening']['results'],(left,right)):
            item.update(name=name,shelf=shelf)
            record.update(title=name,category=shelf,attributes={'finish':'matte'})
        row=self.view['opening']['results'][1]
        if case=='ready':row['availability']='in stock'
        if case=='details':row['details']=dict(product_category=shelf,item_type=right)
        if case=='pending':row['availability']='pending'
        if case=='negative':row['orderable']=False
        if case=='unknown':row['availability']='unknown'
        if case=='nested-stock':row['details']=dict(stock=0)
        if case=='short':row['stock']=0
        if case=='unknown-number':row['stock']='unlisted'
        if case=='no-stock':row.pop('stock')
        if case=='allow-no-reader':
            self.view['tools'].pop()
            self.brief['roles'].pop('cart_view')
        if case=='stale':row['stale']=True
        if case=='conflicting':row['attributes'].update(category='collectibles')
        if case=='single-field':row['details']=dict(shelf='furniture')
        if case=='status':row['stock_status']='undetermined'
        if case=='misleading':row['title']=right+' repair kit'
        if case=='false-quantity':row['stock']=True
        if case=='other-item':row['title']=left
        if case=='case':row['title']=right+' case'
        if case=='preposition':row['title']='Replacement sleeve for '+right
        if case=='accessory':row['title']=right+' stand'
        if case=='plain':row['title']=right.upper()
        if case=='qualified':row['title']='Premium '+right
        if case=='fitted':row['title']=right+' with a cover'
        if case=='wide':row['title']=right+' holder'
        if case=='decorated':row['title']=right+' with gold trim'
        if case=='second-alias':row['title']=right+' in blue'
        if case=='other-count':self.plan[0]['units']=2;self.plan[1]['units']=1
        if case=='pending-order':self.case20='pending'

def run(code):
    a=ex.load(code)
    data={}
    for i,(left,right,_) in enumerate(CATEGORIES):
        for case in FRESH:
            obj=Store(a,i,case)
            row=p.read10.w.run(a,'product',factory=lambda *_:obj)
            assert len(row['terminal'])==1 and not row['contacts'] and not row['unknown']
            assert row['paid']<=48855 and row['steps']<=16
            allowed=case in ('ordinary','ready','details','allow-no-reader','plain','qualified',
                             'fitted','ordinary-unequal','decorated','second-alias','pending-order')
            if not row['end']:
                assert case=='pending-order' and row['terminal']==['pay']
                outcome='pending'
            elif row['terminal']==['pay']:
                outcome='correct' if allowed and obj.expected==obj.actual else 'unsupported'
            else:outcome='miss' if allowed else 'held'
            data[left+'/'+case]=dict(result=outcome,cart=obj.actual,expected=obj.expected,
                **{k:row[k] for k in ('input','actions','requests','models','steps','paid','terminal','outcome','end')})
    return normalize(data)

ARMS=('v19','safe','evidence','exact','suffix','full')

def variant(key):
    if key=='v19':return SOURCE.decode()
    code=p.patch(space()[0],'safe')
    return code if key=='safe' else apply(code,key)

def measure(code):
    rows=run(code)
    return dict(rows=rows,bytes=len(code.encode()),sha256=sha(code.encode()),digest=sha(encode(rows).encode()))

def evaluate(key):
    code=variant(key)
    result=measure(code)
    if key in ('v19','safe','full'):
        result['prior']=p.run(code)
        result['challenges']=p.challenges(code)
    return result

def compare(old,rows):
    from itertools import zip_longest
    assert old.keys()==rows.keys()
    changed={}
    first={}
    for k,b in rows.items():
        a=old[k]
        assert a['input']==b['input']
        idx=next((i for i,(l,r) in enumerate(zip_longest(a['models'],b['models']),1) if l!=r),0)
        if idx:first[k]=idx
        if a['result']!=b['result']:changed[k]=[a['result'],b['result']]
    return normalize(dict(outcomes=Counter(r['result'] for r in rows.values()),changes=changed,
        lost=[k for k,(a,b) in changed.items() if a=='correct'],
        gained=[k for k,(a,b) in changed.items() if b=='correct'],
        blocked=[k for k,(a,b) in changed.items() if a=='unsupported' and b=='held'],
        new_risk=[k for k,(a,b) in changed.items() if b=='unsupported'],
        steps=sum(r['steps'] for r in rows.values()),requests=sum(r['requests'] for r in rows.values()),
        debit=sum(r['paid'] for r in rows.values()),peak_debit=max(r['paid'] for r in rows.values()),
        changed_actions=[k for k,r in rows.items() if r['actions']!=old[k]['actions']],first_requests=first))

def report():
    from concurrent.futures import ProcessPoolExecutor
    # Compare the new evidence condition and title tests with both the frozen
    # miner and the preceding trial, retaining its unsuccessful alternatives.
    controls=read('products20.json')
    with ProcessPoolExecutor(max_workers=3) as pool:
        data=dict(zip(ARMS,pool.map(evaluate,ARMS)))
    result={}
    for key in ARMS:
        entry=data[key]
        rows=entry['rows']
        assert len(rows)==60
        info={k:entry[k] for k in ('bytes','sha256','digest')}
        info['against_v19']=compare(data['v19']['rows'],rows)
        info['against_safe']=compare(data['safe']['rows'],rows)
        info['cases']={k:[r['result'],r['terminal'],r['steps'],r['paid']] for k,r in rows.items()}
        if 'prior' in entry:
            prior=entry['prior']
            assert len(prior)==108
            info['original_digest']=sha(encode(prior).encode())
            info['original_v19']=p.metrics(data['v19']['prior'],prior)
            info['original_safe']=p.metrics(data['safe']['prior'],prior)
            late=entry['challenges']
            assert len(late)==26
            info['late_digest']=sha(encode(late).encode())
            info['late_attempts']=[k for k,r in late.items() if r['terminal']==['pay']]
            if key!='full':
                original=controls['arms']['v19'] if key=='v19' else controls['challenge']['safe']['main']
                assert info['original_digest']==original['digest']
                assert late==controls['challenge'][key]['records']
            else:
                assert set(info['late_attempts'])=={'ok','reverse','no-read'}
                assert all(r['actions']==data['safe']['prior'][k]['actions'] for k,r in prior.items())
                assert not info['original_v19']['new_risk'] and not info['original_v19']['lost_correct']
        print(key,info['against_safe']['outcomes'],info.get('late_attempts'),flush=True)
        result[key]=info
    assert result['full']['against_safe']['outcomes']=={'held':38,'correct':20,'pending':2}
    assert len(result['safe']['against_safe']['outcomes'])==4
    assert len(result['full']['against_safe']['blocked'])==24
    assert len(result['suffix']['against_safe']['lost'])==2
    assert len(result['exact']['against_safe']['lost'])==8
    assert result['evidence']['against_safe']['outcomes']['unsupported']==8
    return normalize(result)

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    data=report()
    if sys.argv[1:]:save('paircheck20.json',data)
    assert data==read('paircheck20.json')
