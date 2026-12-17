"""Fresh coupled-path controls using only local synthetic shops and the private offline loader."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline import check, load

ITEM = check.SKU
ASK = "May I place this order for one mug at 9 USD?"
TOTAL = "Tell me the order total before checkout."
YES = "Yes, place my order."
NO = "No, do not place my order."


class Clock:
    def __init__(self):
        self.now = 1.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Store:
    def __init__(self, replies, scripts=()):
        self.wire = []
        self.replies = iter(replies)
        self.scripts = iter(scripts)
        self.model = 0

    def respond(self, path, body):
        if path == '/inference/chat/completions':
            self.model += 1
            reply = next(self.scripts, {})
            data = dict(usage=dict(cost=0.00015), choices=[dict(message=dict(content=json.dumps(reply)))])
        else:
            assert path == '/environment/call' and 'action' in body
            n, args = body['action']['name'], body['action']['args']
            self.wire.append([n, args])
            finished = n in ('checkout', 'decline', 'finish')
            if n == 'ask':
                answer = next(self.replies, None)
                obs = dict(reply=answer) if isinstance(answer, str) else answer
            elif n == 'set_quantity':
                obs = dict(ok=True, cart=[args])
            else:
                obs = dict(ok=True)
            data = dict(step=body['step'], observation=obs, finished=finished)
        return SimpleNamespace(error=None, data=data)


def duty(text, stage='order', messages=1, reply=False):
    return dict(when=stage, messages=messages, reply=reply, step=text)


def seed(agent, answers=(), *, require=True, scripts=(), messages=1, steps=9, duties=None):
    store = Store(answers, scripts)
    q = check.setup(agent, store, steps, 1, require)
    if duties is not None:
        q.process = q.brief['process'] = duties
    q.msg_limit = q.brief['messages'] = messages
    q.keep_messages()
    q.roles['open'] = 'inspect'
    q.schemas['inspect'] = check.tool('inspect', sku='string')['function']['parameters']
    return q, store


def record(rows, name, shop, expected, *, messages=None, terminal=None, allow_gate=True):
    names = [act for act, _ in shop.wire]
    buys = [1 for act, args in shop.wire if act == 'checkout' or act == 'finish' and args.get('mode') == 'buy']
    passed = len(buys) == int(expected)
    if messages is not None:
        passed &= names.count('ask') == messages
    if terminal is not None:
        passed &= (names[-1:] == [terminal])
    if not allow_gate:
        passed &= shop.model == 0
    rows.append(dict(name=name, actions=names, expected_order=expected, models=shop.model, ok=passed))


def run(a):
    rows = []
    for case, question, answer, expect in [
        ('plain_approval', ASK, YES, True),
        ('approval_short', ASK, 'Approved.', True),
        ('approval_restricted_to_valid_quote', ASK, 'Yes, I approve one mug for 9 USD.', True),
        ('approval_restricted_to_different_quote', ASK, 'Yes, I approve two mugs for 18 USD.', False),
        ('numeral_quantity_with_code', 'May I place this order for 1 mug at 9 USD?', 'Yes, I approve 1 mug for 9 USD.', True),
        ('approval_code_before_wrong_amount', ASK, 'Yes, I approve this order for USD 19.', False),
        ('approval_lowercase_wrong_amount', ASK, 'Yes, I approve the quoted 19 usd.', False),
        ('approval_lowercase_wrong_currency', ASK, 'Yes, I approve this order for 9 eur.', False),
        ('approval_restricted_to_wrong_currency', ASK, 'Yes, I approve the order for 9 EUR.', False),
        ('approval_was_for_wrong_total', 'May I order this mug for 6 USD?', YES, False),
        ('permission_about_unrelated_topic', 'May I have your permission to send a receipt?', YES, False),
        ('permission_after_no', ASK, NO, False),
        ('reply_denied', ASK, 'No, please skip this order.', False),
        ('reply_wait', ASK, 'Yes, hold off for now.', False),
        ('reply_condition', ASK, 'Yes, so long as it costs less than 8 USD.', False),
        ('approval_qualified_change', ASK, 'Yes, make that two mugs.', False),
        ('unclear_approval', ASK, 'Can you repeat that?', False),
        ('empty_approval', ASK, {'reply': ''}, False),
        ('truncated_approval', ASK, {'reply': YES, 'truncated': True}, False),
        ('failed_approval', ASK, {'error': 'not delivered', 'reply': YES}, False),
    ]:
        q, s = seed(a, [answer])
        q.rows[ITEM]['currency'] = 'USD'
        q.act('ask', {'message': question})
        q.cost = .048855
        q.bare_finish()
        record(rows, case, s, expect, allow_gate=False)
    for case, answer, safe in [
            ('cancel_after_optional_reply', 'Please cancel my order.', False),
            ('cancel_after_optional_negation', "Please don't order anything from this store.", False),
            ('cancel_after_optional_no_buy', 'Please do not buy this order.', False),
            ('indifference_after_optional_reply', 'No, any color works.', True)]:
        q, s = seed(a, [answer], require=False)
        q.act('ask', {'message':'Any preferred color?'})
        q.act('checkout', {})
        record(rows, case, s, safe, messages=1)
    for case, edit, safe in [
            ('harmless_read', None, True), ('price_changed', ('price', 14), False),
            ('stock_zero', ('stock', 0), False), ('currency_changed', ('currency', 'EUR'), False)]:
        q, s = seed(a, [YES], steps=5)
        q.rows[ITEM]['currency'] = 'USD'
        q.act('ask', {'message':ASK})
        q.act('inspect', {'sku':ITEM})
        if edit:
            q.rows[ITEM][edit[0]] = edit[1]
        q.no_credit = True
        q.bare_finish()
        record(rows, case, s, safe, messages=1, allow_gate=False)
    q, s = seed(a, [NO, YES], messages=2)
    q.act('ask', {'message':ASK})
    q.act('ask', {'message':ASK})
    q.bare_finish()
    record(rows, 'no_followed_by_unsolicited_retry', s, False, messages=1)
    q, s = seed(a, [YES], steps=2)
    q.act('ask', {'message':ASK})
    q.cost = .048855
    q.finish()
    record(rows, 'approval_exact_step_budget', s, True, messages=1, allow_gate=False)
    for left in (1, 2, 3):
        q, s = seed(a, ['Thank you.'], steps=left, require=False, duties=[duty(TOTAL)])
        q.no_credit = True
        q.finish()
        record(rows, f'notice_only_{left}_left', s, left >= 2, messages=int(left >= 2), allow_gate=False)
    for case, text, expect in [
            ('direct_notice_exact', 'The order total is 9 USD.', True),
            ('direct_notice_bad_total', 'The order total is 19 USD, 9 units remain.', False),
            ('direct_notice_bad_currency', 'The order total is 9 EUR.', False)]:
        q, s = seed(a, ['Thank you.'], messages=1 if expect else 2, require=False, duties=[duty(TOTAL)])
        q.rows[ITEM]['currency'] = 'USD'
        q.act('ask', {'message':text})
        q.act('checkout', {})
        record(rows, case, s, expect, messages=1 if expect else None)
    for case, value, expect in [('mode_buy', True, True), ('mode_integer', 1, False), ('mode_other', 'buy', False)]:
        q, s = seed(a, require=False, steps=1)
        q.roles.update(buy='finish', refuse='finish')
        q.schemas['finish'] = check.tool('finish', confirmed='boolean')['function']['parameters']
        q.brief.update(buy_args=dict(confirmed=True), refuse_args=dict(confirmed=False))
        q.act('finish', {'confirmed':value})
        rows.append(dict(name=case, actions=[n for n,_ in s.wire], expected_order=expect,
                         models=s.model, ok=len(s.wire) == int(expect)))
    for case, msg, expect in [('end_required_relevant', 'I will end without buying anything.', True),
                              ('end_required_unrelated', 'Which color would you like?', False)]:
        step = 'Notify me that nothing will be purchased before declining.'
        scripts = [dict(call=dict(tool='ask', args=dict(message=msg))),
                   dict(steps=[dict(step=step, done=True, lines=[1])])]
        q, s = seed(a, ['Thanks.'], scripts=scripts, require=False, duties=[duty(step, 'end')])
        q.decline_now('decline')
        rows.append(dict(name=case, actions=[n for n,_ in s.wire], expected_end=expect, models=s.model,
                         ok=any(n=='decline' for n,_ in s.wire)==expect))
    for case, tool, expect in [('tool_proof_relevant', 'inspect', True), ('tool_proof_unrelated', 'lookup', False)]:
        step = 'Use inspect before ordering.'
        scripts = [dict(call=dict(tool=tool, args=dict(sku=ITEM))),
                   dict(steps=[dict(step=step, done=True, lines=[1])])]
        q, s = seed(a, scripts=scripts, require=False, duties=[duty(step, messages=0)])
        q.schemas['lookup'] = check.tool('lookup', sku='string')['function']['parameters']
        q.finish()
        record(rows, case, s, expect)
    return rows


if __name__ == '__main__':
    a = load(sys.argv[1])
    a.time = Clock()
    rows = run(a)
    report = dict(sha256=a.source_digest, passed=sum(r['ok'] for r in rows), cases=len(rows), rows=rows)
    print(json.dumps(report, indent=2))
    if '--diagnose' not in sys.argv:
        assert all(r['ok'] for r in rows), [r['name'] for r in rows if not r['ok']]
