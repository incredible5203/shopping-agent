"""Independent, offline cross-shelf product and attribute controls."""
from pathlib import Path
from unittest.mock import patch
from functools import lru_cache
import sys,json,lzma
HERE=Path(__file__).resolve().parent
SHA='cce563984e24474ffb70432008d2a7559874547ede425a1512b1a1cd03d14a16'
SOURCE=r"""                if not same and not self.msg_used and len(item.musts)==1:
                    k,_,v=item.musts[0].lower().partition(': ')
                    if v.isalpha() and all(m.startswith(k+':') for x in self.items for m in x.musts) and re.fullmatch(r'(?:buy|get|order) (?:\d+ \w+(?: [\w-]+){1,2} and )?'+re.escape(f'{item.qty} {v} {item.name}')+r'(?: and \d+ \w+(?: [\w-]+){1,2})?(?:\. my total budget is [\d.]+ \w{3})?\.?',self.request,re.I):
                        choices=[i for i in choices if all(any(v==w or 3<len(v)<32 and _one_edit(v,w) for w in re.findall(r'\w+',t)) and not re.search(r'^not \w+$|\b(?:or|random)\b|\b(?:not|except) '+v+r'\b',t) for b in FIELD_GROUPS if isinstance(r:=self.rows[i].get(b),dict) and isinstance(y:=r.get(k),str) and len(t:=_words(y))>2)]
"""
SELECTED=r"""                if not same and not self.msg_used and len(item.musts)<=1:
                    k,_,v=(item.musts or [''])[0].lower().partition(': ')
                    subject=f'{item.qty} '+(v+' ' if v else '')+item.name
                    if re.fullmatch(r'(?:buy|get|order) (?:\d+(?: [\w-]+){1,3} and )?'+re.escape(subject)+r'(?: and \d+(?: [\w-]+){1,3})?(?:\. my total budget is [\d.]+ \w{3})?\.?',self.request,re.I):
                        choices=[i for i in choices if not re.fullmatch(re.escape(_words(item.name))+r' (?:cover|case|holder|strap)',_words(self.rows[i].get('title')))]
                        if re.fullmatch(r'[^\W\d_]+\d*',v) and all(m.startswith(k+':') for x in self.items for m in x.musts):
                            choices=[i for i in choices if all((any(v==w or 3<len(v)<32 and _one_edit(v,w) and (not (v+w).isascii() or len(v)!=len(w) or len(v)>4 and v[:3]==w[:3] or re.sub('[aeiouy]','',v)==re.sub('[aeiouy]','',w)) for w in re.findall(r'\w+',t)) if v.isalpha() else not re.fullmatch('[a-z]+[0-9]+',t) or v==t) and not re.search(r'^not \w+$|\b(?:or|random)\b|\b(?:not|except) '+v+r'\b',t) for b in FIELD_GROUPS if isinstance(r:=self.rows[i].get(b),dict) and isinstance(y:=r.get(k),str) and len(t:=re.sub(r'^\w+ (?:stripes?|spots?|dots?|trim) on ','',_words(y)))>(2 if v.isalpha() else 1))]
"""
SPELL=" and (not (v+w).isascii() or len(v)!=len(w) or len(v)>4 and v[:3]==w[:3] or re.sub('[aeiouy]','',v)==re.sub('[aeiouy]','',w))"
PART=next(v for v in SELECTED.splitlines(keepends=True) if 'self.rows[i].get(' in v and 'title' in v)
COLOUR=r"re.sub(r'^\w+ (?:stripes?|spots?|dots?|trim) on ','',_words(y))"
CODE=" if v.isalpha() else not re.fullmatch('[a-z]+[0-9]+',t) or v==t"
ARMS=('shape','spell','part','colour','code','literal','vowels','allnames','anypart','anypattern','allcodes','early','ascii','scoped')
def apply(code,arm='scoped'):
    assert code.count(SOURCE)==1
    if arm=='original':return code
    assert arm in ARMS
    body=SELECTED
    if arm in ('shape','spell','part','colour','code'):
        if arm!='spell':body=body.replace(SPELL,'')
        if arm!='part':body=body.replace(PART,'')
        if arm!='colour':body=body.replace(COLOUR,'_words(y)')
        if arm!='code':body=body.replace(CODE,'').replace(r"re.fullmatch(r'[^\W\d_]+\d*',v)",'v.isalpha()')
    if arm in ('early','ascii'):
        body=body.replace(r"re.fullmatch(r'[^\W\d_]+\d*',v)","re.fullmatch('[a-z]+[0-9]*',v)")
        body=body.replace('not (v+w).isascii() or ','').replace('choices if all((any','choices if all(\n                                (any')
    if arm=='early':body=body.replace('[aeiouy]','[aeiou]').replace('>(2 if v.isalpha() else 1)','>2')
    if arm=='literal':body=body.replace(" or 3<len(v)<32 and _one_edit(v,w)"+SPELL,'')
    if arm=='vowels':body=body.replace('len(v)!=len(w) or len(v)>4 and v[:3]==w[:3] or ','')
    if arm=='allnames':body=body.replace(PART,"                        choices=[i for i in choices if _words(item.name)==_words(self.rows[i].get('title'))]\n")
    if arm=='anypart':body=body.replace("re.fullmatch(re.escape(_words(item.name))+r' (?:cover|case|holder|strap)'",r"re.search(r'\b(?:cover|case|holder|strap)\b'")
    if arm=='anypattern':body=body.replace(COLOUR,"_words(y).split(' on ')[-1]")
    if arm=='allcodes':body=body.replace(CODE,' if v.isalpha() else v==t')
    assert arm=='scoped' or body!=SELECTED
    return code.replace(SOURCE,body)

@lru_cache(None)
def libs():
    sys.path[:0]=[str(HERE),str(HERE.parent/'v21-plan'),str(HERE.parent/'v20-plan')]
    import core22,mixed21,products20
    return core22,mixed21,products20

PRODUCTS={'audio':('radio','speaker','receivers','sound'),
          'garden':('plant pot','deck chair','planters','seating')}
# Truth concerns this particular proposed order, including its accessory and selection.
CASES={
    'same':(True,{}),
    'shade-near':(False,dict(ask='pink',shown='pine')),
    'shade-close':(False,dict(ask='wine',shown='pine green')),
    'long-close':(None,dict(ask='copper',shown='cupper')),
    'material-near':(False,dict(ask='felt',shown='pelt',key='material',other='steel')),
    'short-size':(False,dict(ask='mini',shown='midi',key='size',other='small')),
    'vowel-near':(None,dict(ask='lime',shown='lima')),
    'accent-mismatch':(False,dict(ask='crème',shown='teal')),
    'accent-alias':(True,dict(ask='crème',shown='creme')),
    'umlaut':(False,dict(ask='grün',shown='orange')),
    'transatlantic':(True,dict(ask='tyre',shown='tire tread',key='pattern',other='leaf')),
    'colour-alias':(True,dict(ask='grey',shown='light gray')),
    'colour-alias-reverse':(True,dict(ask='gray',shown='grey')),
    'colour-alias-multiple':(True,dict(ask='grey',shown='gray dots on grey')),
    'double-letter':(True,dict(ask='woollen',shown='woolen',key='material',other='steel')),
    'verb-alias':(True,dict(ask='galvanised',shown='galvanized',key='finish',other='brushed')),
    'metal-alias':(True,dict(ask='aluminium',shown='aluminum',key='material',other='steel')),
    'qualified':(True,dict(shown='forest green')),
    'compound-request':(True,dict(ask='forest green',shown='forest green')),
    'shortened-request':(False,dict(ask='forest green',shown='green',read='green')),
    'exact-code':(True,dict(key='series',ask='HX10',shown='HX10',other='L34')),
    'case-code':(True,dict(key='series',ask='HX10',shown='hx10',other='L34')),
    'other-code':(False,dict(key='series',ask='HX10',shown='HX11',other='L34')),
    'same-size-code':(False,dict(key='model',ask='C12',shown='C21',other='B32')),
    'short-match':(True,dict(key='model',ask='C2',shown='C2',other='B4')),
    'short-format':(True,dict(key='model',ask='C2',shown='C-2',other='B4')),
    'short-code':(False,dict(key='model',ask='C2',shown='C3',other='B4')),
    'code-compact':(True,dict(key='model',ask='HX10',shown='HX-10',other='L34')),
    'code-with-text':(True,dict(key='model',ask='HX10',shown='HX10 edition',other='L34')),
    'other-code-with-text':(False,dict(key='model',ask='HX10',shown='HX11 edition',other='L34')),
    'code-unrelated':(True,dict(key='model',ask='HX10',shown='HX10',other='L34',extra={'case model':'HX11'})),
    'capacity-units':(True,dict(ask='250ml',shown='250 ml',key='volume',other='100ml')),
    'colour-body':(True,dict(shown='red stripes on green')),
    'colour-edge':(False,dict(shown='green trim on umber')),
    'colour-spots':(False,dict(shown='green spots on blue')),
    'colour-repeated':(True,dict(shown='green stripes on dark green')),
    'colour-typo':(True,dict(ask='grey',shown='grey stripes on gray')),
    'colour-pattern':(False,dict(shown='green pinstripes over chestnut')),
    'layer':(True,dict(shown='green paint on steel')),
    'surface':(True,dict(key='finish',other='polished',ask='matte',shown='matte on aluminum')),
    'edge-elsewhere':(True,dict(extra={'handle shade':'red trim on blue'})),
    'accessory':(False,dict(title='{name} cover')),
    'plain-accessory':(False,dict(title='{name} case',plain=True)),
    'lead-accessory':(False,dict(title='Cover for {name}')),
    'brand-accessory':(False,dict(title='Aveline {name} cover')),
    'different-item':(False,dict(title='toaster')),
    'larger-title':(True,dict(title='Aveline {name}')),
    'with-accessory':(True,dict(title='{name} with cover')),
    'with-accessory-first':(True,dict(title='Case included with {name}')),
    'wanted-accessory':(True,dict(title='{name} cover',requested='{name} cover')),
    'wanted-accessory-noisy':(True,dict(title='{name} cover',requested='{name} cover',short=True)),
    'alternate-agreed':(True,dict(title='{name} cover',after=' A cover alone is acceptable for the second item.')),
    'accessory-on-first':(False,dict(firstTitle='{name} holder')),
    'renamed':(True,dict(title='Loudspeaker',plain=True)),
    'negated-choice':(True,dict(shown='green, not blue')),
    'stale-reading':(True,dict(after=' Actually I want the second item in cream.',shown='cream')),
    'qualified-optional':(True,dict(after=' Either green or cream is fine.',shown='cream')),
    'absent-field':(None,dict(shown=None)),
    'missing-title':(None,dict(title=None)),
    'different-label':(True,dict(readkey='capacity',extra={'capacity':'medium'})),
    'other-shelf-code':(False,dict(key='series',ask='K24',shown='K25',other='A12',reverse=True)),
    'charge-order':(True,dict(ask='pink',shown='pink',qty=2,reverse=True)),
}

def shop(a,family,case):
    c,m,p=libs()
    eligible,settings=CASES[case]
    setup=dict(key='shade',other='black',ask='green')
    setup.update(settings)
    left,right,_,_=PRODUCTS[family]
    if case=='renamed' and family=='garden':setup['title']='Deckchair'
    with patch.dict(m.CASES,{case:(eligible,setup)}),patch.dict(m.PRODUCTS,PRODUCTS):
        obj=m.shop(a,family,'mixed',case)
    rows={r['sku']:r for r in obj.view['opening']['results']}
    first,rightrow=(rows[line['sku']] for line in obj.plan)
    for row,field in ((first,'firstTitle'),(rightrow,'title')):
        if field in setup:
            if setup[field] is None:row.pop('title')
            else:row['title']=setup[field].format(name=row['title'])
    if setup.get('plain'):
        obj.view['query']=f'Buy 1 {left} and 1 {right}. My total budget is 30 GBP.'
        for item in obj.brief['items']:item['musts']=[]
    if setup.get('requested'):
        target=setup['requested'].format(name=right)
        obj.view['query']=obj.view['query'].replace(right+'.',target+'.')
        if not setup.get('short'):obj.brief['items'][1]['name']=target
    return obj

def run(code):
    c,m,p=libs()
    a=c.ex.load(code)
    data={}
    with patch.dict(p.FAMILIES,PRODUCTS):
        for family in PRODUCTS:
            for case,(eligible,_) in CASES.items():
                obj=shop(a,family,case)
                with patch.object(p,'Shop',lambda *_:obj):
                    row=p.one(a,family,'mixed',case)
                if eligible is None:row['result']='unverified' if row['terminal']==['pay'] else 'held'
                data[f'{family}/mixed/{case}']=row
    return c.normalize(data)

def identity(src):
    c,_,_=libs()
    raw=src.encode()
    assert len(raw)<900000
    return dict(bytes=len(raw),sha256=c.sha(raw))

def control(code,base):
    # Save the first complete view, then vary only basket_issue on independent
    # copies. The actual original driver is allowed to finish before each probe.
    from copy import copy
    c,m,p=libs()
    methods={tag:c.ex.load(apply(base,tag)).CartGate.basket_issue for tag in ARMS}
    a=c.ex.load(code)
    gate=a.CartGate.basket_issue
    evidence={}
    one=p.one
    def trial(a,family,group,case):
        label='/'.join((family,group,case))
        saved=[]
        def record(q,view):
            if not saved:
                s=copy(q)
                for k in ('rows','full','items','key_memo'):
                    setattr(s,k,c.deepcopy(getattr(q,k)))
                saved.append((s,c.deepcopy(view)))
            return gate(q,view)
        with patch.object(a.CartGate,'basket_issue',record):row=one(a,family,group,case)
        s,view=saved[0]
        def call(fn):
            clone=copy(s)
            for k in ('items','key_memo'):setattr(clone,k,c.deepcopy(getattr(s,k)))
            return fn(clone,c.deepcopy(view))
        original=call(gate)
        flags={tag:call(method) for tag,method in methods.items()}
        state=dict(original=original,question=s.request,rows=s.rows,full=sorted(s.full),decisions=flags,
                   items=[[i.name,i.shelf,i.qty,i.musts] for i in s.items],fieldTerms=list(s.field_terms))
        s.msg_used=1
        state['contact']=call(gate)
        assert call(methods['scoped'])==state['contact']
        for line in s.items:
            if line.musts:
                line.dropped.extend(line.musts)
                line.told.append(line.musts[0].partition(':')[0]+': revised')
        state['revision']=call(gate)
        assert call(methods['scoped'])==state['revision']
        evidence[label]=state
        return row
    with patch.object(c.ex,'load',return_value=a),patch.object(p,'one',trial):
        result=run(code)
    assert set(result)==set(evidence)
    return result,evidence

def job(args):
    key,src,base=args
    c,m,p=libs()
    if key=='control':return control(src,base)
    if key=='prior':return m.previous.run(src)
    return {'products':p.run,'owners':m.run,'mixed':m.previous.run,'fresh':run}[key](apply(base))

def summary(before,after):
    c,m,p=libs()
    left=p.metrics(before,before)
    right=p.metrics(before,after)
    assert not right['new_risk'] and not right['lost_correct']
    assert set(right['changed_actions'])==set(right['stopped_wrong'])
    for name,row in before.items():
        new=after[name]
        if name in right['changed_actions']:
            assert row['actions'][:-1]==new['actions'][:-1] and row['cart']==new['cart']
            assert row['terminal']==['pay'] and new['terminal']==['leave'] and new['end']
        else:assert row==new,name
    return dict(before=left,after=right,
                control=c.sha(c.encode(before).encode()),candidate=c.sha(c.encode(after).encode()),
                changed={name:[before[name],after[name]] for name in right['changed_actions']})

def measure(artifact='agent_v21.py'):
    from concurrent.futures import ProcessPoolExecutor
    c,m,p=libs()
    src=c.b.source(artifact)
    assert c.sha(src.encode())==SHA
    base,layout=c.layout(src)
    head=apply(base)
    assert head.replace(SELECTED,SOURCE)==base and len(head.encode())-len(base.encode())<=550
    keys=['control','fresh','owners','mixed','products','prior']
    with ProcessPoolExecutor(max_workers=4) as pool:
        out=dict(zip(keys,pool.map(job,[(key,src,base) for key in keys]),strict=True))
    original,traces=out.pop('control')
    old=dict(fresh=original,mixed=out.pop('prior'),owners=c.runs.expected('owners'),products=c.runs.expected('products'))
    # The v21 release recorded only this subset of the oldest shade controls.
    projection={k:{f:v[f] for f in ('input','result','actions','expected','cart','evidence')} for k,v in old['mixed'].items()}
    assert projection==c.runs.expected('mixed')
    record=dict(source=identity(src),layout=layout,candidate=identity(head),delta=len(head.encode())-len(base.encode()),
                cases=CASES,products=PRODUCTS,episodes={},arms={},states=traces,
                whole=dict(before=original,after=out['fresh']),
                basis='Whole loops on independent fixed drivers. V21 product and owner controls from the pinned release comparison. Direct arms use the first complete basket with fresh copies. The after-contact checks are synthetic state comparisons.')
    for key,rows in out.items():
        report=record['episodes'][key]=summary(old[key],rows)
        a,b=report['before'],report['after']
        print(key,a['outcomes'],b['outcomes'],a['requests'],b['requests'],flush=True)
    for arm in ARMS:
        veto=[k for k,s in traces.items() if s['decisions'][arm] and not s['original']]
        released=[k for k,s in traces.items() if not s['decisions'][arm] and s['original']]
        record['arms'][arm]=dict(source=identity(apply(base,arm)),veto=veto,released=released,
                 outcomes=c.Counter(original[k]['result'] for k in veto),
                 dropped=[k for k in veto if original[k]['result']=='correct'])
    scored=record['arms']
    assert len(scored['ascii']['released'])==4 and not scored['scoped']['released']
    assert not scored['shape']['veto']
    for arm in ('literal','vowels','allnames','anypart','anypattern','allcodes','early'):
        assert scored[arm]['dropped'],arm
    assert set(scored['scoped']['veto'])==set(record['episodes']['fresh']['after']['changed_actions'])
    assert set().union(*(set(scored[a]['veto']) for a in ('spell','part','colour','code')))==set(scored['scoped']['veto'])
    for name,row in out['fresh'].items():
        reason=next(s['result'] for s in row['evidence'] if s['method']=='basket_issue')
        assert reason==traces[name]['decisions']['scoped']
    return c.normalize(record)

if __name__=='__main__':
    c,_,_=libs()
    assert __debug__ and Path.cwd()==c.ROOT
    dest=HERE/'items22.json.xz'
    data=measure()
    if '--record' in sys.argv:dest.write_bytes(lzma.compress(c.encode(data).encode(),preset=2))
    assert json.loads(lzma.decompress(dest.read_bytes()))==data
