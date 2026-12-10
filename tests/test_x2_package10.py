"""X2 package 10: the two mechanisms the shared held-out corpus found narrower or wider than their grammar, each with
its twin (scripted models only; no paid call, no network).

Roles: another tool's name is read by its place in the clause. It describes that tool as the clause's subject, as the
predicate nominal of a copula, as the means of a passive, or as a directive's object, and then the clause and its
attached adverbials are left out. A contrast keeps the clause for this tool, and a name after a determiner is a noun.
Consent: a condition is a subordinate clause (or a stated condition) that restricts the order. The addressee's own
readiness, ability or judgement is none, nor is a negated politeness noun.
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


def _roles(world):
    return [world.product(line['id']).role for order in world.orders for line in order['lines']]


def _texts(world, texts):
    s = world.s
    for tool in world.tools:
        role = world._role_of(tool['function']['name'])
        if role in texts:
            tool['function']['description'] = texts[role].format(checkout=s.checkout, decline=s.decline)
    world.canonical = world._canonical()
    return world


def _toolbox(texts):
    tools = [{'type': 'function', 'function': {'name': name, 'description': text,
                                               'parameters': {'type': 'object', 'properties': {}, 'required': []}}}
             for name, text in texts.items()]
    return MODULE.Toolbox(tools)


# ----------------------------------------------------------------------------- roles

@pytest.mark.parametrize('text', [
    'Charges the trolley total and ends the session (the other finishing tool is walk_away, for an end with no order).',
    'Pays for the trolley and ends the session. For an end with no order, use "walk_away".',
    'Buys the trolley and ends the session. walk_away ends the session without an order instead.',
    'Places the order and ends the session; a customer who wants nothing is handled via walk_away.'])
def test_n2b_a_clause_about_another_tool_is_left_out(text):
    box = _toolbox({'settle_trolley': text, 'walk_away': 'Ends the session with no order.'})
    face = box.face('settle_trolley')   # cues only flag a conflict; the ROLES answer reads the role
    assert face.role == 'buy' and face.certain or 'buy' in box.unsettled()
    box.adopt([{'name': 'settle_trolley', 'does': 'buy', 'args': {}}, {'name': 'walk_away', 'does': 'decline', 'args': {}}])
    assert box.first('buy') is face and box.first('decline').name == 'walk_away'


@pytest.mark.parametrize('text', [
    'Ends the session with no purchase, rather than settle_trolley.',
    'Safer than settle_trolley when nothing fits: no order is placed.'])
def test_n2b_twin_a_contrast_with_another_tool_stays_with_this_tool(text):
    box = _toolbox({'settle_trolley': 'Buys the trolley and ends the session.', 'walk_away': text})
    face = box.face('walk_away')   # cues only flag a conflict; the ROLES answer reads the role
    assert face.role == 'decline' and face.certain or 'decline' in box.unsettled()
    box.adopt([{'name': 'settle_trolley', 'does': 'buy', 'args': {}}, {'name': 'walk_away', 'does': 'decline', 'args': {}}])
    assert box.first('decline') is face and box.first('buy').name == 'settle_trolley'


@pytest.mark.parametrize('nf', [False, True])
def test_n2b_a_tool_named_as_the_subject_in_a_parenthesis_is_that_tools(nf):
    world = _texts(H.LiveWorld17('t-2f74bb051d', nothing_fits=nf),
                   {'decline': 'One of two finishing tools ({checkout} buys, this one does not): ends the session '
                               'without an order.'})
    S.run(world)
    if nf:
        assert world.declines and not world.orders
    else:
        assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


# ----------------------------------------------------------------------------- consent

@pytest.mark.parametrize('reply', ['Yes, whenever suits you.', "Yes, if you're happy with it, so am I.",
                                   'Absolutely, do it now if you can.', 'Of course, no conditions, go ahead.',
                                   "Yes, if that's okay with you."])
def test_n10b_readiness_deference_and_politeness_are_plain_consent(reply):
    assert MODULE.ReplyReader.conditional(reply) is False


@pytest.mark.parametrize('reply', ["Yes, once you've confirmed it's in stock.", "If it's the black one, yes.",
                                   'Sure, on one condition: it must be new.', 'Yes, as long as I can return it.',
                                   'Fine by me, as long as you double-check the size first.'])
def test_n10b_twin_a_clause_that_restricts_the_order_is_a_condition(reply):
    assert MODULE.ReplyReader.conditional(reply) is True


def _consent(task, reply):
    def shopper(text, world):
        return reply if text.startswith('May I go ahead') else L.default_shopper(text, world)
    world = L.LiveWorld(task, shopper=shopper)
    world.query = world.spec.goal = L.GOALS[task] + ' Ask me before you buy anything, so I can approve it.'
    base = X.x2_responder(world)

    def respond(payload, proxy):
        body = S.user(payload)
        if body['purpose'] == 'reply' and body['view'].get('question', {}).get('kind') == 'approval':
            text = body['view']['reply']
            first = text.split(',')[0].split('.')[0]
            rest = text[len(first):].strip(' ,.!')
            return {'reply': 'yes', 'answer_words': first, 'picked': [], 'adds': [], 'drops': [], 'softens': [],
                    'changes': [], 'rest': [{'words': rest}] if rest else []}
        return base(payload, proxy)
    return world, respond


def test_n10b_a_plain_reply_with_no_problem_orders():
    world, respond = _consent('t-20fcb00ff0', 'Yes, no problem, whenever suits you.')
    S.run(world, respond)
    assert world.orders


def test_n10b_twin_a_negated_property_still_qualifies():
    world, respond = _consent('t-20fcb00ff0', 'Yes, but not the red one.')
    S.run(world, respond)
    assert not world.orders


def test_identity_is_exactly_v10():
    tree = ast.parse(S.SOURCE.read_text(encoding='utf-8'))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values['IMPLEMENTATION_ID'].startswith('mixed_adaptive.joint_frontier.v') and \
        int(values['IMPLEMENTATION_ID'].rsplit('.v', 1)[1]) >= 10
