"""Independent counterexamples to scoped. Also test a narrower affirmative subject rule."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import controls as c
import matrix
from recordings import Clock


def affirmative(src):
    """Research arm. Require an affirmative subject with a bounded clause before blocking."""
    src=c.trial.scoped(src)
    begin=src.index('            if re.search(',src.index('    def stock_notice('))
    end=src.index('    def no_stock(',begin)
    return src[:begin]+r"""            subject = re.split(r'[.!?:]',text[:m.end(1)])[-1].strip()
            tail = text[m.end():]
            if re.match(r'\s+\w',tail) and not re.match(r' (?:and|in every warehouse|from this shop)\b',tail,re.I):
                continue
            if re.fullmatch(r'[\w-]+(?:, [\w-]+)*,? and [\w-]+',subject):
                ids = set(re.findall(r'[\w-]+',subject))-{'and'}
                if ids<=self.cart_lines.keys():
                    self.stock_risks.extend({k} for k in ids)
            elif i in self.cart_lines and re.fullmatch(r'(?:(?:the|this) (?:item|product) )?[\w-]+',subject,re.I):
                self.stock_risks.append({i})
            elif re.fullmatch(r'(?:one of (?:the |your )?(?:selected )?(?:items|products)|(?:one|this|your|the) (?:selected )?(?:product|item|listing|article|pick|choice))',subject,re.I):
                self.stock_risks.append(set(self.cart_lines))

"""+src[end:]


def probe(a,case,text,expected,replace=0):
    q,shop=c.setup(a,[(text,{})],left=10)
    q.cost=q.limits.spend_hard
    third='BX-2459'
    if replace:
        q.rows[third]=dict(sku=third,title='Bowl',category='bowls',price=3,stock=4)
        q.seen_order.append(third)
        q.items.append(a.Item('bowl','bowls',1,[]))
        q.brief['items'].append(dict(name='bowl',shelf='bowls',quantity=1,musts=[]))
        q.cart_lines[third]=shop.lines[third]=1
        q.request='Buy one mug, one plate and one bowl.'
    assert q.basket_ok() and not c.attempt(q)['finished']
    def inspect(i,n):
        shop.view[i]=dict(q.rows[i],stock=n)
        r=q.act('detail',dict(sku=i))
        q.observe('detail',r['observation'])
    for old,alt in [(c.SKU,c.ALT),(c.EXTRA,c.EXTRA2)][:replace]:
        inspect(old,0)
        q.act('set_quantity',dict(sku=alt,qty=1))
        q.act('set_quantity',dict(sku=old,qty=0))
    if replace:
        inspect(third,4)
    left=q.left()
    c.attempt(q)
    assert not shop.invalid and not shop.models and q.left()>=0 and not q.msg_used
    assert not any(t['kind']=='crash' for t in q.trace)
    return dict(case=case,text=text,want_order=expected,ordered=bool(shop.orders),ok=expected==bool(shop.orders),
                left_before_retry=left,finished=q.finished,actions=shop.actions,model_calls=shop.models)


def exercise(a):
    pair=c.SKU+' and '+c.EXTRA+' have both sold out. All other items are still available.'
    return [probe(a,*args) for args in [
        ('named_pair',pair,True,2),
        ('prefixed_pair','Stock update: '+pair,True,2),
        ('prefixed_partial','Stock update: '+pair,False,1),
        ('three_named',c.SKU+', '+c.EXTRA+', and BX-2459 are all sold out.',False,2),
        ('none','Payment interrupted. None of your items are out of stock. Please try checkout again.',True),
        ('all_warehouses',c.SKU+' is out of stock in every warehouse. It cannot ship.',False),
        ('other_channel','This item is out of stock online. Your in-store order is confirmed. Retry payment.',True),
        ('corrected','The product is out of stock. Correction: This was an error. All items are available. Retry.',True),
    ]]


def run():
    matrix.check_pins()
    arms={'v2':matrix.trial('v2',1),'Q':matrix.trial('Q',8),'VEPQC':matrix.trial('VEPQC',8),
          'affirmative':affirmative(matrix.trial('v2',1)),'VEPC':matrix.trial('VEPC',1)}
    result={}
    matrix.TMP.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=matrix.TMP) as tmp:
        for name,src in arms.items():
            path=Path(tmp)/(name+'.py')
            path.write_text(src)
            a=c.load(path)
            a.time=Clock()
            rows=exercise(a)
            if name=='v2':
                base=rows
            diff=[x for before,x in zip(base,rows,strict=True) if x!=before]
            result[name]=dict(sha256=sha256(src.encode()).hexdigest(),passed=sum(r['ok'] for r in rows),
                              gains=[r['case'] for r in diff if r['ok']],losses=[r['case'] for r in diff if not r['ok']],
                              rows=rows if name=='v2' else diff)
            if name=='affirmative':
                result[name]['earlier_controls']=c.controls(path)['arms']['candidate']
            if name=='VEPC':
                assert not diff
    assert result['VEPQC']['rows']==result['Q']['rows']
    assert {'none','prefixed_pair'}<=set(result['Q']['losses'])
    return result


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
