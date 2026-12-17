"""Offline v2 authorization state transitions. Run from private/oro with python3 -IB SCRIPT AGENT."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
fixtures = HERE.parent / 'v1-build' / 'independent'
if not fixtures.is_dir():
    fixtures = Path('forks/fork_4/analysis/v1-build/independent').resolve(strict=True)
sys.path.insert(0, str(fixtures))
from review import Clock, ITEM, check, load, seed

FIRST = 'May I place this order for one mug at 9 USD?'
NOTICE = 'Would you like an email receipt?'
GRANT = 'Yes, please place the order.'
LIMIT = 'My spending limit is now 8 USD, including all charges.'
COUNT = 'Please get two mugs instead of one.'
SWITCH = 'Please switch the blue mug to a green mug before ordering.'
SECOND = 'M-321'
assert SECOND != ITEM


def run(a):
    rows = []

    def fixture(change, extras=(), *, left=8, stock=3, messages=None):
        a.time = Clock()
        a._PACE.at = 0
        q, shop = seed(a, [GRANT, change, *extras], steps=left, messages=messages or 2+len(extras))
        q.cost, q.no_credit = .048855, True
        q.rows[ITEM].update(currency='USD',stock=stock,color='blue')
        q.rows[SECOND]=dict(q.rows[ITEM],sku=SECOND,color='green')
        q.seen_order.append(SECOND)
        q.act('ask', dict(message=FIRST))
        assert not q.gate_due('order') and q.basket_ok()
        q.act('ask', dict(message=NOTICE))
        assert shop.wire==[['ask',dict(message=FIRST)],['ask',dict(message=NOTICE)]]
        return q,shop

    def inspect(q,shop,price):
        original=shop.respond
        def respond(path,body):
            reply=original(path,body)
            if path=='/environment/call' and body['action']['name']=='inspect':
                reply.data['observation']=dict(sku=ITEM,price=price,currency='USD',stock=3)
            return reply
        shop.respond=respond
        q.act('inspect',dict(sku=ITEM))
        assert q.cart_total()==price

    def end(q):
        if not q.finished:
            q.bare_finish()

    def verify(case,q,s,expected):
        calls=[n for n,_ in s.wire]
        errors=[t['kind'] for t in q.trace if 'fault' in t['kind'] or 'crash' in t['kind']]
        terminal=q.finished and calls[-1] in ('checkout','decline')
        assert q.msg_used==calls.count('ask')<=q.msg_limit
        ok=calls==['ask','ask',*expected] and terminal and not errors and s.model==0
        rows.append(dict(case=case,wire=s.wire,expected=['ask','ask',*expected],models=s.model,
                         quantity=q.items[0].qty,limit=q.budget,cart=q.cart_lines,total=q.cart_total(),
                         errors=errors,finished=q.finished,ok=ok))

    for case,reply in [('retract','I withdraw my approval.'), ('cancel','Please cancel this order.'),
                       ('limit',LIMIT), ('count',COUNT), ('switch',SWITCH)]:
        q,s=fixture(reply,[GRANT],left=4)
        q.act('ask',dict(message=FIRST))
        end(q)
        verify('stale_question_'+case,q,s,['decline'])

    for case,reply in [('receipt','No receipt, thanks.'), ('quantity','Please send me two copies of the receipt.'),
                       ('switch','Switch to a paper receipt for this mug, please.'),
                       ('price','My previous mug cost 8 USD. Email is fine.'),
                       ('other','Cancel the other order for tea. This mug purchase is still approved.')]:
        q,s=fixture(reply,left=3)
        end(q)
        verify('retain_'+case,q,s,['checkout'])

    for case,answer in [('quantity','Yes, email is fine, but please get two mugs instead.'),
                        ('budget','Please keep my budget at 8 USD and send an email receipt.'),
                        ('withdrawal','Send the receipt by email. I revoke my permission to buy.')]:
        q,s=fixture(answer,left=3)
        end(q)
        verify('mixed_'+case,q,s,['decline'])

    for case,reply in [('budget',LIMIT),('quantity',COUNT),('withdrawal','I revoke my permission.')]:
        q,s=fixture(reply,left=3)
        q.finish()
        end(q)
        verify('forced_'+case,q,s,['decline'])

    for p,approve in [(7,True),(7,False),(8,True),(10,True)]:
        q,s=fixture(LIMIT,[GRANT],left=5)
        inspect(q,s,p)
        if approve:
            q.act('ask',dict(message=f'May I place this order for one mug at {p} USD?'))
        end(q)
        expected=['inspect']+(['ask','checkout'] if p<=8 and approve else ['decline'])
        verify(f'limit_recheck_{p}_{approve}',q,s,expected)

    for stock,approve in [(3,True),(3,False),(1,True)]:
        q,s=fixture(COUNT,[GRANT],left=5,stock=stock)
        q.act('set_quantity',dict(sku=ITEM,qty=2))
        if approve:
            q.act('ask',dict(message='May I place this order for two mugs at 18 USD?'))
        end(q)
        expected=['set_quantity']+(['ask','checkout'] if stock>=2 and approve else ['decline'])
        verify(f'quantity_recheck_{stock}_{approve}',q,s,expected)

    for approve in (True,False):
        q,s=fixture(SWITCH,[GRANT],left=5)
        q.act('set_quantity',dict(sku=SECOND,qty=1))
        if approve:
            q.act('ask',dict(message='May I place this order for one green mug at 9 USD?'))
        end(q)
        verify('replacement_'+str(approve),q,s,['set_quantity']+(['ask','checkout'] if approve else ['decline']))

    for p,approve in [(9,False),(11,False),(11,True)]:
        q,s=fixture('Email is fine.',[GRANT],left=5)
        inspect(q,s,p)
        if approve:
            q.act('ask',dict(message=f'May I place this order for one mug at {p} USD?'))
        end(q)
        verify(f'merchant_reprice_{p}_{approve}',q,s,['inspect']+(['ask','checkout'] if approve else ['decline'] if p!=9 else ['checkout']))
    return rows


if __name__=='__main__':
    a=load(sys.argv[1])
    rows=run(a)
    out=dict(sha256=a.source_digest,fixture_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
             scope='Seeded one-item approval, optional contact and actual transport. No model credit. Cart edits and inspection are external stimuli. A forced decline tests safe termination only.',
             passed=sum(r['ok'] for r in rows),failed=[r['case'] for r in rows if not r['ok']],cases=len(rows),rows=rows)
    print(json.dumps(out,indent=2))
