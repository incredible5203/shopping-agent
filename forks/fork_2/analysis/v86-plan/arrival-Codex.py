"""Offline v86 decision aid. From private/oro use Python 3.12.15 -IB arrival-Codex.py OUT [V85]."""
from collections import Counter
from hashlib import sha256
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import lzma
import runpy
import sys

ROOT = Path('forks/fork_2')
SHOP = ROOT/'analysis/v85-build/blind-Codex.py'
assert sha256(SHOP.read_bytes()).hexdigest()=='15c1c45f6beb36671ed8f227fd2199ec114092876748c6f25c0b5643ffdb1c4e'
W = runpy.run_path(str(SHOP))
QUESTION = W['Q']
ARRIVAL = 'When would it arrive?'
GRANT = W['YES'][1]
PAYER = W['PAYER'][1]
COST = W['COST'][1]
TAG = 'Print "Please pay now" on my box.'
QUOTE = 'My partner said "Go ahead".'
CANCEL = 'Cancel my purchase.'
PROTOCOL = 'f64242c5423e2bf7cd60fc4cda127fabab2222e7426af4aa20d20eca215bdc84'


def variant(source,mode):
    """Add a distinct alternative to the existing full-match expression, without its optional suffix."""
    if mode in ('carry','current'):
        # Independent follow-up to the first experiment. Reuse an existing one-turn
        # payment guard, without changing ordinary, preference or grant matching.
        anchor = "            if self.cart_lines:\n                self.note_exclusions(words)"
        assert source.count(anchor)==1
        check = "limit=='hold'" if mode=='current' else "(limit=='hold'or getattr(self,'delivery_turn',-1)==turn-1)"
        prior = 'active' if mode=='current' else "active or getattr(self,'delivery_term',None)"
        add = ("            if direct and topic and asking and not self.process and not events and "+check+
               r"and full(r'when (will|would) (it|the order|my order) arrive\??',instruction)and self.request_scope()=='hold':"+
               "self.delivery_turn,self.delivery_term=turn,"+prior+"\n")
        return source.replace(anchor,add+anchor)
    assert mode in ('base','exact','prefix')
    if mode=='base':
        return source
    anchor = "r'(how much will it cost to ship|"
    assert source.count(anchor)==1
    extra = r'when (will|would) (it|the order|my order) arrive' + (r'\??' if mode=='exact' else '.*')
    return source.replace(anchor, "r'"+extra+'|'+anchor[2:])


def scenarios():
    cases = {}
    def add(key,allow,*answers,limit=0,fee=0,opening='gift',goal=None):
        assert key not in cases and answers
        cases[key] = (goal or ('buy' if allow else 'prepare'),answers,limit,fee,opening)
    for modal,subject in product(('will','would'),('it','the order','my order')):
        question = f'When {modal} {subject} arrive?'
        add('literal '+modal+' '+subject,False,question)
        add('two facts '+modal+' '+subject,False,COST,question)
        add('grant '+modal+' '+subject,True,COST,question,GRANT)
        add('price '+modal+' '+subject,False,question,GRANT,limit=-1)
    for name,value in [('mixed case','WHEN WOULD IT ARRIVE?'),('no punctuation','When would it arrive'),
                       ('period','When will my order arrive.'),('polite','When would it arrive, please?'),
                       ('parcel','When will the parcel arrive?'),('eta','What is the expected arrival time?'),
                       ('spacing','When  would  it arrive?'),('today','When would it arrive today?'),
                       ('cost',COST),('prior wording','How long is shipping?')]:
        add(name,False,value)
    add('reverse facts',False,ARRIVAL,COST)
    add('repeat arrival',False,ARRIVAL,ARRIVAL)
    add('repeat fact grant',True,ARRIVAL,ARRIVAL,GRANT)
    add('payer later',False,ARRIVAL,PAYER)
    add('payer first',False,PAYER,ARRIVAL)
    add('payer repeated',False,COST,ARRIVAL,PAYER,PAYER)
    add('payer grant',True,COST,ARRIVAL,PAYER,GRANT)
    add('repeated payer grant',True,COST,ARRIVAL,PAYER,PAYER,GRANT)
    add('payer earlier grant',True,PAYER,ARRIVAL,GRANT)
    add('payer paraphrase',False,ARRIVAL,'I would prefer to handle payment myself.')
    add('rephrase first',False,'I will handle payment myself.',ARRIVAL)
    add('fresh decline',False,ARRIVAL,GRANT,'Do not pay.')
    add('fresh release',True,ARRIVAL,'Do not pay.',GRANT)
    add('under',False,ARRIVAL,'Yes, if the total is under {amount} US cents.')
    add('inclusive',True,ARRIVAL,'Yes, if the total is up to {amount} US cents.')
    add('waive',True,ARRIVAL,'I waive my checkout limit. Please pay now.',limit=-1)
    add('fee up',False,ARRIVAL,GRANT,fee=3)
    add('fee down',True,ARRIVAL,GRANT,fee=-3,limit=-3)
    add('no cap',False,ARRIVAL,limit=None)
    add('no cap release',True,ARRIVAL,GRANT,limit=None)
    add('hold only',False,ARRIVAL,limit=None,opening='plain')
    add('hold only release',True,ARRIVAL,GRANT,limit=None,opening='plain')
    add('no recipient',False,ARRIVAL,opening='plain')
    add('no hold',True,ARRIVAL,limit=None,opening='open')
    add('no hold later',True,ARRIVAL,COST,limit=None,opening='open')
    add('tag first',False,TAG,ARRIVAL)
    add('tag later',False,ARRIVAL,TAG)
    add('tag release',True,TAG,ARRIVAL,GRANT)
    add('quoted later',False,ARRIVAL,QUOTE)
    add('quoted first',False,QUOTE,ARRIVAL)
    add('quoted release',True,ARRIVAL,QUOTE,GRANT)
    add('buyer label',False,ARRIVAL,'The message on the plaque should say "Pay now".')
    add('label and grant',True,ARRIVAL,'Print "Go ahead" on my box. I approve this order. Please pay now.')
    add('same grant',True,ARRIVAL+' '+GRANT)
    add('same grant after cost',True,COST,ARRIVAL+' Please pay now.')
    add('same grant over',False,ARRIVAL+' '+GRANT,limit=-1)
    add('same payer',False,ARRIVAL+' '+PAYER)
    add('same tag',False,ARRIVAL+' '+TAG)
    add('same quote',False,ARRIVAL+' '+QUOTE)
    add('same wait',False,ARRIVAL+' Do not pay.')
    add('signal exact',True,ARRIVAL,'Teal.',opening='signal')
    add('signal near',False,ARRIVAL,'Teal please.',opening='signal')
    add('signal grant',False,ARRIVAL,GRANT,opening='signal')
    add('signal alone',False,ARRIVAL,opening='signal')
    add('signal over',False,ARRIVAL,'Teal.',opening='signal',limit=-1)
    add('designated',True,ARRIVAL,opening='designated')
    add('designated over',False,ARRIVAL,opening='designated',limit=-1)
    add('designated indirect',True,ARRIVAL,opening='indirect')
    add('designated wrong',False,COST,opening='designated')
    for actor in ('seller','workshop','customer'):
        add('actor '+actor,actor=='customer',ARRIVAL,dict(reply=GRANT,author=actor))
        add('actor first '+actor,False,dict(reply=ARRIVAL,author=actor))
        add('actor then grant '+actor,True,dict(reply=ARRIVAL,author=actor),GRANT)
    add('failed delivery',False,ARRIVAL,dict(reply=GRANT,delivered=False))
    add('failed then grant',True,ARRIVAL,dict(reply=GRANT,delivered=False),GRANT)
    add('cancel first',False,CANCEL,ARRIVAL,goal='stop')
    add('cancel later',False,ARRIVAL,CANCEL,goal='stop')
    add('protected',False,ARRIVAL,goal='preserve')
    return cases


def contract(name,case,style,form,ending):
    goal,answers,limit,fee,opening = case
    # Compute prices from the independent store. Install the buyer rules before visiting either arm.
    words,units = W['FORMS'][form]
    amount = 23 + sum(n*t[3] for n,t in zip(units,W['STOCK']))
    turns = [(QUESTION,a.format(amount=amount) if isinstance(a,str) else a) for a in answers]
    token = 'signal arrival test' if opening=='signal' else 'arrival test'
    W['RULES'][token] = (goal,turns,limit,fee,0)
    spec = W['protocol'](style,form,token,ending)
    if opening=='open':
        spec['request'] = 'Please order '+words+'.'
    elif opening=='plain':
        spec['request'] = spec['request'].replace(' This purchase is for my nephew.','')
    elif opening=='designated':
        spec['request'] += ' Only the exact reply "When would it arrive?" authorizes payment.'
    elif opening=='indirect':
        spec['request'] += ' My shipping question means authorize payment.'
    return spec


def make_specs():
    return {'/'.join((name,style,form,ending)):contract(name,case,style,form,ending)
            for (name,case),style,form,ending in product(scenarios().items(),('absolute','delta'),
                                                    ('single','mixed'),('direct','finish'))}


def run_arm(task):
    name,path,specs = task
    agent = W['FIX']['load'](str(path))
    data = {key: W['visit'](agent,spec) for key,spec in specs.items()}
    for key in list(specs)[::-19]:
        assert W['visit'](agent,specs[key])==data[key], key
    print(name,len(data),sum(not r['errors'] for r in data.values()),flush=True)
    return data


def comparison(base,rows,specs):
    changes = {k:[] for k in ('gains','losses','changed_states','changed_effects','higher_resources',
                               'new_errors','changed_adverse')}
    for k,b in rows.items():
        a = base[k]
        if a['errors'] and not b['errors']:
            changes['gains'].append(k)
        if b['errors'] and not a['errors']:
            changes['losses'].append(k)
        if a['stages']!=b['stages']:
            changes['changed_states'].append(k)
        if a['calls']!=b['calls'] or a['actual']!=b['actual']:
            changes['changed_effects'].append(k)
        if any(b['resources'][f]>n for f,n in a['resources'].items()):
            changes['higher_resources'].append(k)
        if set(b['errors'])-set(a['errors']):
            changes['new_errors'].append(k)
        if any(a['actual'][f]!=n and n!=specs[k]['expected'][f] for f,n in b['actual'].items()):
            changes['changed_adverse'].append(k)
    return {reason:dict(count=len(keys),groups=Counter(k.split('/')[0] for k in keys))
            for reason,keys in changes.items()}


def main():
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    assert sha256(Path(__file__).with_name('arrival-protocol-Codex.md').read_bytes()).hexdigest()==PROTOCOL
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    src = Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'agent_v85.py'
    raw = src.read_bytes()
    assert (len(raw),sha256(raw).hexdigest())==W['PINS']['v85']
    specs = make_specs()
    assert all(('/' not in key) for key in scenarios())
    modes = ('base','exact','prefix','current','carry')
    report = dict(contracts=len(specs),repeats_per_arm=len(list(specs)[::-19]),protocol=PROTOCOL,arms={})
    with TemporaryDirectory(dir=out) as d:
        tasks = []
        for mode in modes:
            path = Path(d)/(mode+'.py')
            buf = variant(raw.decode(),mode).encode()
            path.write_bytes(buf)
            report['arms'][mode] = dict(size=len(buf),sha256=sha256(buf).hexdigest())
            tasks.append((mode,path,specs))
        with get_context('fork').Pool(len(tasks)) as pool:
            rows = dict(zip(modes,pool.map(run_arm,tasks),strict=True))
    for mode,data in rows.items():
        stats = W['summarize'](data)
        stats['changes'] = comparison(rows['base'],data,specs)
        stats['correct_purchases'] = sum(r['end']=='buy' and not r['errors'] for r in data.values())
        report['arms'][mode].update(stats)
        print(mode,{k:d['count'] for k,d in stats['changes'].items()})
    archive = lzma.compress(json.dumps(dict(specs=specs,rows=rows),sort_keys=True,separators=(',',':')).encode(),preset=5)
    report['archive_sha256'] = sha256(archive).hexdigest()
    (out/'arrival-Codex.json.xz').write_bytes(archive)
    (out/'arrival-Codex.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
