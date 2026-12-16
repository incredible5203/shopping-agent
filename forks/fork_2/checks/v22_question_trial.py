"""Scripted question scheduling and terminal controls for the isolated v22 Q arm."""

import argparse
import json
import runpy
from pathlib import Path


FORK = Path(__file__).resolve().parents[1]
FS = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FS['LIB']
PACE = 'Please ask only one question at a time.'
PREF = 'I have no preference.'
OPEN = 'What color, material or fit would you like for the cardigan?'


class Shopper(FS['Store']):
    def __init__(self, rows, first_reply, competing):
        super().__init__(rows)
        self.first_reply = first_reply
        self.competing = competing
        self.transcript = []

    def respond(self, body):
        action = body['action']
        if action['name'] == 'message_customer':
            question = action['args']['text']
            if not self.transcript:
                reply = self.first_reply
            elif question == 'What material would you like for the cardigan?':
                reply = PREF if self.competing else 'Wool, please.'
            elif question == 'What material would you like for the hoodie?':
                reply = 'Cotton, please.'
            else:
                reply = PREF
            self.replies.append(reply)
        result = super().respond(body)
        if action['name'] == 'message_customer':
            self.transcript.append((action['args']['text'], result['observation']))
        return result


def scenario(agent, count, reserve, mode, *, truncation=False, interruption=False):
    module, client = FS['load'](str(agent))
    alt = 'p-c00101'
    held = 'p-c00102'
    hoodie = 'p-h00100'
    competing = mode == 'competing'
    rows = [LIB['listing'](held, 'Cardigans', 100, {'color': 'blue', 'material': 'cotton', 'fit': 'loose'}),
            LIB['listing'](alt, 'Cardigans', 120, {'color': 'blue', 'material': 'wool', 'fit': 'regular'}),
            LIB['listing'](hoodie, 'Hoodies', 110, {'material': 'fleece' if competing else 'cotton', 'closure': 'zip'})]
    if competing:
        rows.append(LIB['listing']('p-h00101', 'Hoodies', 130, {'material': 'cotton', 'closure': 'zip'}))
    reply = {'pace': PACE, 'competing': PACE, 'unpaced': PREF, 'confused': 'I did not understand those words.',
             'silent': '', 'failed': {'error': 'message delivery failed'},
             'partial': 'Wool, please. ' + PACE}[mode]
    store = Shopper(rows, reply, competing)
    items = [('cardigan', 'Cardigans', 1, []), ('hoodie', 'Hoodies', 1, [])]
    ep = FS['episode'](module, client, store, items, budget=300, steps=50,
                       cart=[(held, 1), (hoodie, 1)])
    ep.request = 'Buy a cardigan and a hoodie for at most 300 in total.'
    ep.msg_limit = count
    ep.reserve = reserve
    ep.limits.list_pair = 3
    ep.limits.list_last = 3
    ep.set_lanes({1: ['color', 'material', 'fit'], 2: ['material', 'closure']})
    ep.plan_order = [1, 2]
    if truncation:
        message = ep.roles['ask']
        ep.schemas[message]['properties']['text']['maxLength'] = len('What color or material would you like for the cardigan?')

    def hear(batch, models=None, sizes=None):
        number, question, answer = batch[-1]
        if PACE in answer:
            return {'crowded': [1], 'needs': [{'item': number, 'need': 'material: wool'}] if mode == 'partial' else []}
        if answer == 'Wool, please.' and 'material' in question:
            return {'needs': [{'item': number, 'need': 'material: wool'}]}
        if answer == 'Cotton, please.' and 'material' in question:
            return {'needs': [{'item': number, 'need': 'material: cotton'}]}
        return {}

    ep.hear = hear
    questions = []
    told = []
    while ep.msgs_free() > 0 and not ep.finished and ep.left() > ep.limits.question_keep:
        batch = ep.ask_next(told)
        if not batch:
            break
        questions.extend((number, question) for number, question, _ in batch)
        if interruption and len(questions) == 2:
            ep.quiet_lists = [(1, ['material'])]
            ep.clear_quiet()
            ep.late_item()
    if not ep.order_proven('finish'):
        ep.finish()
    return {'questions': questions, 'told': told, 'checkout': fixture_outcome(ep, store),
            'followups': [event for event in ep.trace if event['kind'] == 'paced_followup']}


def fixture_outcome(ep, store):
    result = FS['outcome'](ep, store)
    return {key: result[key] for key in ('outcome', 'bought', 'calls')}


def suite(agent, trial):
    cases = [(count, reserve, 'pace', False, False) for count in range(1, 5) for reserve in (0, 1)]
    cases.extend((4, 0, mode, False, False) for mode in ('unpaced', 'confused', 'silent', 'failed', 'partial'))
    cases.extend([(4, 0, 'pace', True, False), (4, 0, 'pace', False, True)])
    cases.append((3, 0, 'competing', False, False))
    for case in cases:
        count, reserve, mode, truncation, interruption = case
        try:
            result = scenario(agent, *case[:3], truncation=truncation, interruption=interruption)
        except Exception as exc:
            yield case, False, {'exception': type(exc).__name__, 'detail': str(exc)}
            continue
        questions = result['questions']
        free = count - reserve
        ok = len(questions) <= free and result['checkout']['outcome'] in ('bought', 'declined')
        if free and not truncation:
            ok &= bool(questions) and questions[0] == (1, OPEN)
        followups = result['followups']
        if trial and mode == 'pace' and free >= 3:
            ok &= len(questions) >= 3 and questions[1][0] == questions[2][0] == 1
            ok &= len(questions) >= 3 and 'color' in questions[1][1] and 'material' in questions[2][1]
            ok &= any(event['item'] == 1 and event['label'] == 'material' for event in followups)
            expected = ['item 1: material: wool']
            if truncation:
                expected.append('item 2: material: cotton')
                ok &= len(questions) == 4 and questions[-1][0] == 2
            ok &= result['told'] == expected
            ok &= result['checkout']['bought'].get('p-c00101') == 1
        elif mode == 'competing':
            ok &= len(questions) == 3 and questions[-1][0] == (1 if trial else 2)
            ok &= result['checkout']['bought'].get('p-h00100' if trial else 'p-h00101') == 1
            ok &= result['told'] == ([] if trial else ['item 2: material: cotton'])
        elif mode != 'pace' or free < 3:
            ok &= not followups
            if trial:
                control = scenario(FORK / 'agent_v21.py', *case[:3], truncation=truncation,
                                   interruption=interruption)
                ok &= result == control
        if truncation:
            ok &= bool(questions) and 'fit' not in questions[0][1] and not any('fit' in event['label'] for event in followups)
        yield case, ok, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('--trial', action='store_true')
    args = parser.parse_args()
    results = list(suite(args.agent.resolve(), args.trial))
    for case, ok, result in results:
        print(f'{"ok" if ok else "BAD"} {case} {json.dumps(result, sort_keys=True)}')
    passed = sum(ok for _, ok, _ in results)
    print(f'passed {passed} of {len(results)}')
    return int(passed != len(results))


if __name__ == '__main__':
    raise SystemExit(main())
