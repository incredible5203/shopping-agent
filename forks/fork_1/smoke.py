"""No-cost smoke run of the fork agent on the local R16 worlds.

A scripted stand-in replaces every model: the plan is built from the public
goal spec, the planner follows a fixed script (search, read, cart the
eligible listing the agent reports, check out, or end), and helper prompts
get neutral answers. It exercises the agent's code paths (sweep, batch reads,
fit table, gates, interview, duties, finishing) for crashes and wrong orders.
It says nothing about real-model quality.

Usage: python3 -I smoke.py [--agent PATH] [--world KEY=VALUE ...] [--tasks t-...]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
import r16_live_worlds as r16  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from worlds import ContractWorld, split_options  # noqa: E402
from basket_world import BasketWorld, baskets  # noqa: E402


class Reply:
    def __init__(self, data):
        self.data, self.error = data, None


def load(path):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        handler = None

        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            return ProxyClient.handler(route, body)
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('fork_agent_smoke', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, ProxyClient


def message(content=None, calls=None):
    body = {'role': 'assistant', 'content': content}
    if calls:
        body['tool_calls'] = calls
    return Reply({'choices': [{'message': body}], 'usage': {'cost': 0.0002}})


def needs_of(spec):
    needs = []
    for row in spec.constraints:
        op = {'ge': 'min', 'le': 'max'}.get(row['op'], row['op'])
        needs.append({'property': row['field'].replace('_', ' '), 'op': op, 'value': row['value'], 'unit': row.get('unit') or '', 'quote': row.get('quote') or ''})
    return needs


def plan_for(world):
    parts = getattr(world, 'parts', None)
    if parts:
        specs = [part.spec for part in parts]
        return {'items': [{'name': s.kind, 'category': s.aisle, 'quantity': 1, 'needs': needs_of(s), 'budget': s.budget,
                           'pick': 'cheapest' if s.cheapest else 'any'} for s in specs],
                'budget': None, 'budget_unit': 'US cents', 'budget_scope': 'each',
                'pick': 'any', 'pick_measure': '', 'messages': 3, 'steps': world.max_steps,
                'duties': [], 'quiet_decline': True, 'decline_words': None, 'wishes': [], 'roles': None, 'buy_args': {}, 'decline_args': {}}
    spec = world.spec
    needs = needs_of(spec)
    return {'items': [{'name': spec.kind, 'category': spec.aisle, 'quantity': 1, 'needs': needs}],
            'budget': spec.budget, 'budget_unit': 'US cents', 'budget_scope': 'total',
            'pick': 'cheapest' if spec.cheapest else 'any', 'pick_measure': '', 'messages': 3, 'steps': 38,
            'duties': ([{'when': 'before_search', 'kind': 'ask', 'what': 'ask which brand they trust', 'message': 'Which brand do you trust?'}]
                       if world.before_search_duty else []) + DUTIES, 'quiet_decline': True, 'decline_words': None, 'wishes': [], 'roles': None,
            'buy_args': {}, 'decline_args': {}}


DUTIES: list = []
PLANNER: dict = {}


def m_hint(key):
    import re
    return bool(re.search(r'(?i)variant|version|option|edition', key))


class Script:
    def __init__(self, module, world):
        self.module, self.world, self.turn, self.reads = module, world, 0, 0
        self.episode = None

    def call(self, name, args):
        self.turn += 1
        return message('next', [{'id': f'c{self.turn}', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}])

    def planner(self, body):
        ep = self.episode
        kit, roles = ep.kit, ep.kit.roles
        if PLANNER.get('mode') == 'decline-early' and ep.searches:
            tool = roles['decline']
            return self.call(tool, {next(iter(kit.text_params(tool)), 'reason'): 'Nothing fits.'})
        if not roles.get('search'):
            tool = roles['decline']
            return self.call(tool, {next(iter(kit.text_params(tool)), 'reason'): 'Nothing fits.'})
        if len(ep.brief.items) > 1:
            return self.basket_turn(ep, kit, roles)
        if not ep.searches:
            tool = roles['search']
            return self.call(tool, {ep.query_param(tool): ep.brief.items[0].name})
        lines = ep.checkout.lines()
        eligible = [l for l in ep.candidates(1) if ep.assessor.standing(l, 1)[0] == 'eligible']
        if eligible and (not lines or eligible[0].ident not in lines):
            tool = roles.get('cart') or roles.get('buy')
            args = {kit.target_param(tool): eligible[0].ident}
            reasons = ep.assessor.standing(eligible[0], 1)[1]
            spare = next((k for k in kit.text_params(tool) if k != kit.target_param(tool) and m_hint(k)), None)
            if reasons and reasons[0].startswith('variant ') and spare:
                args[spare] = reasons[0].split()[1]
            count = kit.count_param(tool)
            if count:
                args[count] = ep.brief.items[0].quantity
            for key in lines:
                if roles.get('uncart'):
                    return self.call(roles['uncart'], {kit.target_param(roles['uncart']): key})
            return self.call(tool, args)
        if lines and eligible and eligible[0].ident in lines:
            return self.call(roles['buy'], {})
        unread = [l for l in ep.candidates(1) if not l.full]
        if unread and self.reads < 4 and roles.get('detail'):
            self.reads += 1
            return self.call(roles['detail'], {kit.target_param(roles['detail']): unread[0].ident})
        if lines:
            return self.call(roles['buy'], {})
        tool = roles['decline']
        return self.call(tool, {next(iter(kit.text_params(tool)), 'reason'): 'Nothing fits.'})

    def basket_turn(self, ep, kit, roles):
        self.searched = getattr(self, 'searched', set())
        for index, item in enumerate(ep.brief.items, 1):
            if index not in self.searched:
                self.searched.add(index)
                tool = roles['search']
                return self.call(tool, {ep.query_param(tool): item.name})
        lines = ep.checkout.lines()
        tool = roles.get('cart')
        for index, item in enumerate(ep.brief.items, 1):
            eligible = [l for l in ep.candidates(index) if ep.assessor.standing(l, index)[0] == 'eligible']
            if eligible and not any(l.ident in lines for l in eligible) and tool:
                args = {kit.target_param(tool): eligible[0].ident}
                if kit.count_param(tool):
                    args[kit.count_param(tool)] = item.quantity
                return self.call(tool, args)
        for index in range(1, len(ep.brief.items) + 1):
            unread = [l for l in ep.candidates(index) if not l.full]
            if unread and self.reads < 4 * len(ep.brief.items) and roles.get('detail'):
                self.reads += 1
                return self.call(roles['detail'], {kit.target_param(roles['detail']): unread[0].ident})
        return self.call(roles['buy'], {})

    def helper(self, prompt):
        m = self.module
        if prompt.startswith(m.PLAN_PROMPT[:60]):
            return plan_for(self.world)
        if prompt.startswith(m.BIND_PROMPT[:40]):
            return {'properties': {}}
        if prompt.startswith(m.AISLE_PROMPT[:40]):
            labels = [line[2:] for line in prompt.split('LABELS:\n', 1)[1].splitlines() if line.startswith('- ')]
            product = prompt.split('PRODUCT: ', 1)[1].split('\n', 1)[0].split(' (the request', 1)[0].strip().lower()
            specs = [part.spec for part in getattr(self.world, 'parts', [self.world])]
            spec = next((sp for sp in specs if sp.kind.lower() == product), specs[0])
            return {'labels': [l for l in labels if l.lower() == spec.aisle.lower()]}
        if prompt.startswith(m.JUDGE_PROMPT[:40]):
            return {'verdicts': []}
        if prompt.startswith(m.REVIEW_PROMPT[:40]):
            return {'ok': True, 'problems': [], 'better': []}
        if prompt.startswith(m.COMPOSE_PROMPT[:40]):
            return {'message': 'Here is what I found on the shelf.'}
        if getattr(m, 'WORDING_PROMPT', None) and prompt.startswith(m.WORDING_PROMPT[:40]):
            return {}
        reply = prompt.split('REPLY:\n', 1)[-1].split('\n\nVALUES', 1)[0]
        unclear = bool(m.UNCLEAR_CUE.search(reply)) and 'ditch' in reply
        pacing = bool(m.PACING_CUE.search(reply))
        return {'needs': [], 'no_preference': [] if unclear or pacing else ['anything else'], 'unclear': unclear, 'one_at_a_time': pacing,
                'approved': True, 'budget': None, 'changes': []}

    def handle(self, route, body):
        if route == '/environment/call':
            return Reply(self.world.respond(body))
        if body.get('tools'):
            return self.planner(body)
        prompt = body['messages'][0]['content']
        prompt = prompt if isinstance(prompt, str) else prompt[0]['text']
        return message(json.dumps(self.helper(prompt)))


def run(path, task, world_args):
    module, client = load(path)
    world_args, contract = split_options(dict(world_args))
    world = BasketWorld(task, shopper=world_args.get('shopper')) if isinstance(task, list) else r16.LiveWorld(task, **world_args)
    if contract:
        world = ContractWorld(world, **contract)
    script = Script(module, world)
    client.handler = script.handle
    original = module.Episode.__init__

    def capture(self, data):
        original(self, data)
        script.episode = self
    module.Episode.__init__ = capture
    module.time.sleep = lambda seconds: None
    out = module.agent_main(world.episode())
    world = getattr(world, 'world', world)
    if isinstance(task, list):
        v = world.basket_verdict()
        kinds = {}
        for e in out:
            if e.get('kind') not in ('step', 'end'):
                kinds[e['kind']] = kinds.get(e['kind'], 0) + 1
        return {'task': '+'.join(task), 'verdict': 'complete' if v['complete'] else ('declined' if v['declined'] else 'incomplete'),
                'correct': v['complete'], 'wrong_order': v['ordered'] and not v['complete'], 'basket': v,
                'steps': v['steps'], 'messages': v['messages'], 'errors': [e for e in out if e.get('kind') == 'error'],
                'events': kinds, 'end': out[-1].get('ending'), 'sent': list(world.messages), 'replies': list(world.replies), 'refused_messages': len(world.refused_messages)}
    verdict = r16.judge(world)
    errors = [e for e in out if e.get('kind') == 'error']
    kinds = {}
    for e in out:
        if e.get('kind') not in ('step', 'end'):
            kinds[e['kind']] = kinds.get(e['kind'], 0) + 1
    return {'task': task, 'verdict': verdict.category, 'correct': verdict.correct, 'wrong_order': bool(world.orders) and not verdict.correct,
            'steps': len(world.calls), 'messages': len(world.messages), 'errors': errors, 'events': kinds,
            'end': out[-1].get('ending'), 'sent': list(world.messages), 'replies': list(world.replies), 'refused_messages': len(world.refused_messages)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--agent', default=str(Path(__file__).with_name('agent.py')))
    parser.add_argument('--world', action='append', default=[])
    parser.add_argument('--tasks', nargs='*')
    parser.add_argument('--json')
    parser.add_argument('--duties', action='store_true')
    parser.add_argument('--planner', default='script', choices=['script', 'decline-early'])
    parser.add_argument('--basket', type=int, default=0, help='Run baskets of this many public goals instead of single goals.')
    args = parser.parse_args()
    PLANNER['mode'] = args.planner
    if args.duties:
        DUTIES.extend([{'when': 'after_search', 'kind': 'tell', 'what': 'tell the shopper what is on the shelf', 'message': ''},
                       {'when': 'before_order', 'kind': 'approval', 'what': 'get the shopper to approve the total', 'message': ''}])
    world_args = {}
    for item in args.world:
        key, _, value = item.partition('=')
        world_args[key] = int(value) if value.isdigit() else (value == 'true') if value in ('true', 'false') else value
    tasks = baskets(args.basket) if args.basket else (args.tasks or sorted(r16.GOAL_SPECS))
    rows = [run(args.agent, task, world_args) for task in tasks]
    for row in rows:
        print(json.dumps(row, default=str)[:400])
    summary = {'world': world_args, 'episodes': len(rows), 'correct': sum(r['correct'] for r in rows),
               'wrong_orders': sum(r['wrong_order'] for r in rows), 'errors': sum(bool(r['errors']) for r in rows)}
    print(json.dumps(summary))
    if args.json:
        Path(args.json).write_text(json.dumps({'summary': summary, 'rows': rows}, indent=1, default=str))


if __name__ == '__main__':
    main()
