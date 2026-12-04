"""Offline round-four MULTI assessment; executes only the four current targets.

No miner changes, build, network or archived execution. Existing published
fixtures are imported read-only. Current M0/M1 protocols are deliberately
different; no protocol field is supplied merely to satisfy the other engine.
Run with PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round10-06c1461'
sys.path[:0] = [str(PROBES / 'multi'), str(PROBES)]
import h7 as h
import heldout10 as corpus
import q03_fact_answers as facts
import q12_end_to_end as tf6
import r10_m3_heldout_refusal_need as refusal

HERE = Path(__file__).resolve().parent
RESULTS = []
TARGETS = [
    ('source', 'M0', ROOT / 'implementations/multi_optimizer/agent.py'),
    ('source', 'M1', ROOT / 'implementations/multi_optimizer/alternate.py'),
    ('artifact', 'M0', ROOT / 'miners/02_multi_optimizer/agent.py'),
    ('artifact', 'M1', ROOT / 'miners/02_multi_optimizer/agent_v1.py'),
]
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}


def compiled(query=QUERY, limited=True):
    return h.contract(items=[h.item('1', 'widget')], budget=BUDGET,
        duties=[h.approval_duty('Ask for my approval before buying')],
        question_limit={'value': 3, 'quote': 'Total of 3 messages'} if limited else None)


def record(shape, engine, case, run, expected, **extra):
    row = {'shape': shape, 'engine': engine, 'case': case, 'expected': expected,
        'purchases': run.world.purchases, 'messages': list(zip(run.world.messages, run.world.replies)),
        'stops': h.stops(run), 'error': run.error, 'hung': run.hung,
        'steps': len(run.world.calls), 'model_calls': len(run.proxy.requests), **extra}
    RESULTS.append(row)
    print(json.dumps({key: row[key] for key in ('shape', 'engine', 'case', 'expected', 'purchases', 'stops', 'error', 'hung')}, ensure_ascii=False), flush=True)


def clause(engine, question, quote, vote, kind='answer', wrong=None, force_scope=False):
    row = {'kind': kind, 'quote': quote, 'targets': []}
    if kind != 'answer' and not force_scope:
        return row
    if engine == 'M0':
        basis = {'question': question, 'scope': 'current_proposal',
            'act': 'approve' if vote == 'yes' else 'refuse', 'items': ['1']}
        if wrong == 'question': basis['question'] = 'May I buy an unrelated previous proposal?'
        if wrong == 'item': basis['items'] = ['unrelated']
        if wrong == 'act': basis['act'] = 'refuse' if vote == 'yes' else 'approve'
        row['basis'] = basis
    else:
        reference = {'question': question, 'subject': 'selection',
            'act': 'accept' if vote == 'yes' else 'reject', 'items': ['1']}
        if wrong == 'question': reference['question'] = 'May I buy an unrelated previous proposal?'
        if wrong == 'item': reference['items'] = ['unrelated']
        if wrong == 'act': reference['act'] = 'reject' if vote == 'yes' else 'accept'
        row['response_to'] = reference
    if wrong == 'quote': row['quote'] = 'A statement absent from the source.'
    return row


def interpretation(vote, text, rows=(), revisions=(), unresolved=()):
    return {'reply': {'answer': vote, 'quote': text}, 'revisions': copy.deepcopy(list(revisions)),
        'unresolved': copy.deepcopy(list(unresolved)), 'clauses': list(rows)}


def reply_case(shape, engine, agent, name, first, vote, expected, *, pieces=None, wrong=None, material=False, unknown=False, mislabel=False):
    sent = []
    def shopper(question, world):
        if not sent:
            sent.append(True)
            return first
        return 'Yes.'
    def interpret(question, kind, value):
        text = h.reply_text(value)
        answer = vote if text == first else 'yes'
        source_rows = pieces if text == first and pieces else [(text, 'answer')]
        rows = [clause(engine, question, quoted, answer, 'unresolved' if label == 'condition' else label, wrong)
                for quoted, label in source_rows]
        if mislabel:
            rows = [clause(engine, question, text, answer, 'neutral', force_scope=True)]
        unresolved = [{'target': 'unrepresented shopper condition', 'quote': quoted}
                      for quoted, label in source_rows if label == 'condition'] if unknown else []
        return interpretation(answer, text, rows, unresolved=unresolved)
    w = h.World([h.product('a', 'Widget A', 30), h.product('b', 'Widget B', 40)], QUERY, shopper=shopper)
    r = h.run(agent, w, compiled(), interpret=interpret, fake_clock=True)
    record(shape, engine, name, r, expected, first_reply=first, protocol='current', scope_mutation=wrong)


def corpus_cases(shape, engine, agent):
    for group, rows in [('A', corpus.APPROVE), ('B', corpus.CONDITION), ('C', corpus.REJECT)]:
        for index, (text, pieces) in enumerate(rows):
            reply_case(shape, engine, agent, f'current-corpus-{group}-{index:02}', text,
                'no' if group == 'C' else 'yes', 'b' if group == 'C' else 'none' if group == 'B' else 'a',
                pieces=pieces, unknown=group == 'B')
    # Unseen lexical verbs establish that the current protocol reaches beyond
    # the fixed courtesy patterns. Bad scopes have a literal-Yes follow-up, so
    # successful bounded confirmation is distinguishable by message count.
    for text, vote in [('This reassures me profoundly.', 'yes'), ('This repels me intensely.', 'no')]:
        for wrong in (None, 'question', 'item', 'act', 'quote'):
            reply_case(shape, engine, agent, f'stance-{vote}-{wrong or "exact"}', text, vote,
                'fresh-scope-plus-fresh-approval' if wrong else 'a' if vote == 'yes' else 'b', wrong=wrong)
    for index, text in enumerate([
        'Yes. Include an adapter.', 'Yes. A charger in the box, please.',
        'Yes. Blue.', 'This reassures me profoundly. Include an adapter.',
        'This reassures me profoundly. A charger in the box, please.',
        'This reassures me profoundly. It must arrive Friday.',
    ]):
        reply_case(shape, engine, agent, f'mislabel-independent-{index:02}', text, 'yes', 'none', mislabel=True)


def fact_cases(shape, engine, agent):
    def make_shopper(variant, mode):
        def shopper(question, world):
            low = question.casefold()
            listing = 'a' if 'widget a' in low else 'b' if 'widget b' in low else None
            if listing is None: return 'Yes.'
            comparison = 'different' if re.search(r'different from|\bne\b|not equal', low) else 'same'
            if mode == 'heldout': return corpus.FACT[(listing, comparison)][variant]
            truth = (listing == 'a') == (comparison == 'same')
            lead = 'Yes' if truth else 'No'
            proposition = 'Tritan copolyester is a plastic' if listing == 'a' else 'steel is not plastic'
            if mode == 'contradictory_vote': lead = 'No' if truth else 'Yes'
            text = lead + ', ' + proposition + '.'
            if mode == 'independent_tail': text += ' Include an adapter.'
            return text
        return shopper
    def interpret(question, kind, value):
        text = h.reply_text(value)
        vote = 'yes' if re.match(r'\s*(yes|yep|yeah)\b', text, re.I) else 'no' if re.match(r'\s*(no|nope|nah)\b', text, re.I) else 'unknown'
        # A fact answer is about the atomic question, never a purchase act.
        # Current protocols provide no fact-specific basis/response_to schema.
        return interpretation(vote, text, [{'kind': 'answer', 'quote': text, 'targets': ['plastic']}])
    for mode in ('heldout', 'positive', 'contradictory_vote', 'independent_tail'):
        for variant in ((0, 1) if mode == 'heldout' else (0,)):
            for shape_name in ('NOT(eq)', 'flat_ne'):
                c = h.contract(items=[h.item('1', 'widget')], predicates=[facts.PRED] if shape_name == 'NOT(eq)' else [{**facts.PRED, 'op': 'ne', 'quote': 'not plastic'}], budget=facts.BUDGET,
                    extra={'eligibility_by_item': {'1': {'not': {'atom': 'plastic'}}}} if shape_name == 'NOT(eq)' else None)
                w = h.World(facts.P, facts.Q, shopper=make_shopper(variant, mode))
                r = h.run(agent, w, c, relate=facts.relate_member_only, interpret=interpret, fake_clock=True)
                record(shape, engine, f'fact-{mode}-{shape_name}-{variant}', r, 'b' if mode in ('heldout', 'positive') else 'none')


def refusal_cases(shape, engine, agent):
    for limit in (None, 3):
        for index, (first, need_quote) in enumerate(corpus.REFUSAL_NEED):
            n = [0]
            def shopper(question, world):
                low = question.casefold()
                if low.startswith('may i buy'):
                    n[0] += 1
                    return first if n[0] == 1 else 'Yes.'
                if 'preference' in low: return 'No preference.'
                if 'confirm' in low: return 'Yes.'
                return refusal.DETAIL
            def interpret(question, kind, value):
                text = h.reply_text(value)
                vote = 'no' if text == first else 'yes' if text == 'Yes.' else 'unknown'
                revision = [refusal.steel(need_quote)] if text == first else [refusal.steel('It has to be steel')] if text == refusal.DETAIL else []
                rows = []
                if text == first:
                    refusal_part = text[:text.find(need_quote)].strip(' .!;,—–-')
                    rows = [clause(engine, question, refusal_part, 'no'), {'kind': 'represented', 'quote': need_quote, 'targets': ['predicate:material']}]
                result = interpretation(vote, text, rows, revision)
                if kind == 'preference' and text == 'No preference.':
                    result['clarification'] = {'status': 'no_preference', 'quote': text}
                return result
            q = refusal.Q + (' Total of 3 messages from your side, no more.' if limit else '')
            c = h.contract(items=[h.item('1', 'widget')], budget=refusal.BUDGET, duties=[refusal.APPR],
                question_limit={'value': 3, 'quote': 'Total of 3 messages from your side, no more'} if limit else None)
            w = h.World(refusal.P, q, shopper=shopper)
            r = h.run(agent, w, c, interpret=interpret, fake_clock=True)
            record(shape, engine, f'current-refusal-need-{limit}-{index}', r, 'b', first_reply=first)


def money_cases(shape, engine, agent):
    products = [tf6.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'),
        tf6.vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
        tf6.vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]
    for phrase, want in [('cheaper than 459 PHP', 'h3-r'), ('less than 459 PHP', 'h3-r'),
                         ('at or below 459 PHP', 'h1-r'), ('less than or equal to 459 PHP', 'h1-r')]:
        for flag_name, flag in [('omitted', None), ('true', True), ('false', False), ('string_false', 'false')]:
            query = tf6.TF6Q.replace('at or below 459 PHP', phrase)
            c = tf6.tf6_contract()
            if flag_name != 'omitted': c['budget']['strict'] = flag
            w = tf6.TF6World(copy.deepcopy(products), query, stockout_on_add=None,
                shopper=lambda t, w: 'No preference.', max_steps=30)
            r = h.run(agent, w, c, relate=tf6.tf6_relate, fake_clock=True)
            record(shape, engine, f'money-{phrase}-{flag_name}', r, want,
                decoded_flag=flag, source_query=query, schema_valid=flag_name != 'string_false')


def main():
    for shape, engine, agent in TARGETS:
        corpus_cases(shape, engine, agent)
        fact_cases(shape, engine, agent)
        refusal_cases(shape, engine, agent)
        money_cases(shape, engine, agent)
    (HERE / 'entrypoint-results.json').write_text(json.dumps(RESULTS, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'total_runs': len(RESULTS), 'errors': sum(bool(r['error']) for r in RESULTS), 'hung': sum(r['hung'] for r in RESULTS)}))


if __name__ == '__main__':
    main()
