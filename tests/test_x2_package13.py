"""X2 package 13: model output that does not validate never stops an episode on its own (scripted models only; no paid
call, no network).

Reading: the answer is the one JSON object in the reply text (a code fence or prose around it is set aside); a field the
schema makes a list reads one object as a list of one. ROLES: a row that cannot be read is dropped, and only an answer
with no readable row is repaired. Fallbacks: with no valid answer the code reading drives the episode (the code Brief
reads a cleft, "it's X that I'm wanting"; an approval reply that is a plain assent is consent). A store whose finishing
tools conflict and that has no ROLES answer never buys.
"""
from __future__ import annotations

import ast
import json

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r19_x2_responders as X
import x2_test_support as S

MODULE = S.engine()
GOOD = ('eligible', 'boundary')
ASK = ' Ask me before you buy anything, so I can approve it.'


def _roles(world):
    return [world.product(line['id']).role for order in world.orders for line in order['lines']]


def _rewrite(world, purposes, change):
    """The honest responder, with every answer of the given purposes passed through ``change`` (text or marker)."""
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        if S.user(payload)['purpose'] in purposes and isinstance(answer, dict):
            return change(answer)
        return answer
    return respond


# ----------------------------------------------------------------------------- the answer object

@pytest.mark.parametrize('text', ['```json\n{"a": 1}\n```', 'Here it is:\n{"a": 1}\nThat is all.', '[{"a": 1}]',
                                  'Sure.\n```\n{"a": 1}\n```'])
def test_object_a_fence_or_prose_around_one_object_is_set_aside(text):
    assert MODULE.Interpreter._one_object(text) == ({'a': 1}, None)


@pytest.mark.parametrize('text', ['{"a": 1} {"b": 2}', 'No answer today.', '[1, 2]'])
def test_object_twin_two_objects_or_none_are_no_answer(text):
    assert MODULE.Interpreter._one_object(text)[0] is None


@pytest.mark.parametrize('task', ['t-0040fbe66b', 't-9bcd8e8a37'])
def test_object_every_answer_fenced_in_prose_gives_the_honest_result(task):
    world = L.LiveWorld(task)
    S.run(world, _rewrite(world, ('brief', 'check', 'judge', 'roles', 'shape', 'reply'),
                          lambda answer: 'Here you go:\n```json\n%s\n```\nThanks.' % json.dumps(answer)))
    assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


def test_lists_one_object_reads_as_a_list_of_one():
    assert MODULE.Interpreter._lists('check', {'listings': {'key': 'p-1', 'misses': None}}) == \
        {'listings': [{'key': 'p-1', 'misses': []}]}
    assert MODULE.Interpreter._lists('reply', {'reply': 'picked', 'picked': 'B'})['picked'] == ['B']


def test_lists_twin_a_field_the_schema_does_not_make_a_list_is_left_alone():
    assert MODULE.Interpreter._lists('brief', {'spend': {'amount': 5}, 'aim': None}) == \
        {'spend': {'amount': 5}, 'aim': None}


# ----------------------------------------------------------------------------- fallbacks

@pytest.mark.parametrize('fault', ['prose', 'rate'])
@pytest.mark.parametrize('task', ['t-0040fbe66b', 't-b834e3e526'])
def test_fallback_no_valid_answer_at_all_still_finishes(task, fault):
    world = L.LiveWorld(task)
    change = (lambda answer: 'I cannot answer that now.') if fault == 'prose' else \
        (lambda answer: L.ProviderError(429, 'rate limited'))
    S.run(world, _rewrite(world, ('brief', 'check', 'judge', 'roles', 'shape', 'reply'), change))
    assert world.orders or world.declines


def test_fallback_the_code_brief_reads_a_cleft():
    goal = L.GOALS['t-b834e3e526']
    source = MODULE.SourceText(goal)
    brief = MODULE.BriefShaper(source, MODULE.Charter(source)).fallback()
    assert brief.items and 'hoodie' in brief.items[0].named_as


@pytest.mark.parametrize('reply, orders', [('Yes please, go ahead with that one.', True),
                                           ('Yes, if my sister agrees.', False),
                                           ('Yes, but not the red one.', False)])
def test_fallback_an_unread_approval_is_consent_only_when_it_is_a_plain_assent(reply, orders):
    def shopper(text, world):
        return reply if text.startswith('May I go ahead') else L.default_shopper(text, world)
    world = L.LiveWorld('t-20fcb00ff0', shopper=shopper)
    world.query = world.spec.goal = L.GOALS['t-20fcb00ff0'] + ASK
    S.run(world, _rewrite(world, ('reply',), lambda answer: 'unreadable'))
    assert bool(world.orders) == orders


# ----------------------------------------------------------------------------- ROLES

def _conflict(nf):
    world = H.LiveWorld17('t-20fcb00ff0', nothing_fits=nf, terminal='cart')
    for tool in world.tools:
        if world._role_of(tool['function']['name']) == 'checkout':
            tool['function']['description'] = ('Buy everything currently in the trolley and pay its total. Ends the '
                                               'session. Only %s ends without buying.' % world.s.decline)
    world.canonical = world._canonical()
    world.unit_proven_before = lambda step, product_id=None: True
    world.absence_unit_proven_before = lambda step: True
    return world


def test_roles_a_row_that_cannot_be_read_is_dropped_not_the_answer():
    world = _conflict(False)

    def change(answer):
        answer = dict(answer, tools=list(answer['tools']) + [{'name': 'no_such_tool', 'does': 'buy', 'words': 'x'}])
        return answer
    result = S.run(world, _rewrite(world, ('roles',), change))
    settled = [event for event in result.events if event.get('event') == 'roles_settled']
    assert settled and settled[0]['status'] == 'accepted'
    assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


@pytest.mark.parametrize('nf', [False, True])
def test_roles_twin_conflicting_tools_and_no_answer_never_buy(nf):
    world = _conflict(nf)
    S.run(world, _rewrite(world, ('roles',), lambda answer: 'not available'))
    assert not world.orders
    assert bool(world.declines) == nf   # the decline tool's own words are certain


def test_identity_is_exactly_v13():
    tree = ast.parse(S.SOURCE.read_text(encoding='utf-8'))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values['IMPLEMENTATION_ID'] == 'mixed_adaptive.joint_frontier.v13'
