"""Offline check for the reply-grounding of heard needs (v3 package H; v4 package D5 replaces it).

**The defect.** The reply reader wrote requirements that the replies do not state.
- "I'm happy with whichever you land on, just as long as it's quick." gave "speed: quick" and "latency: quick".

**H in v3: `named_needs`.** It kept a need only when the reply named its property. That relies on the reply template.
Wesley's review of v3 showed value-only answers ("Cotton only, please." to "What material ...?") losing true needs.

**D5 in v4: `grounded_needs`.** A need stands when one question and answer pair has the need's value words in the
answer, and its property words in that answer or in its question.

**What this replays.**
- **Recorded readings,** with their questions:
  - `analysis/race_hear_probe.jsonl` (probe05): 78 firm race replies;
  - `analysis/race_hear_plain_probe.jsonl` (probe09): 38 readings of frequent replies that name no asked property;
  - `analysis/hear_case_replay_quick.out` (probe08): the "quick" reply in its episode's two-message context.
- **Wesley's value-only cases** (`notes/review-fork2-v3-2026-12-11/scripts/h_value_only.py`).

**The bar for D5:**
- every true need is kept, value-only answers included;
- "speed: quick" and "latency: quick" are dropped.

**Reported, not judged:**
- "season: fall/winter": it was asked about, and the value is in the answer as the item's own category;
- "speed: quick" where the question itself asked about speed: the filler word then reads as a value of the asked
  property, and no code rule separates the two without a dialect phrase list.

Usage: python3 -I checks/heard_named.py AGENT_PATH
"""
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
QUICK_Q1 = 'What capacity or memory type would you like for the computer memory?'
QUICK = "I'm happy with whichever you land on, just as long as it's quick."
QUICK_Q2 = 'What form factor or latency would you like for the computer memory?'
QUICK_A2 = 'Neither here nor there for me, love.'
INVENTED = {'speed: quick', 'latency: quick'}
VALUE_ONLY = [('What material would you like for the shirt?', 'Cotton only, please.', 'material: cotton'),
              ('What colour would you like for the shirt?', 'Navy, nothing else.', 'colour: navy'),
              ('What size would you like for the shirt?', 'It has to be a large.', 'size: large'),
              ('What pack type would you like for the cola?', 'Singles only, no multipacks.', 'pack type: single'),
              ('What material would you like for the shirt?', "I'm firm on material: cotton.", 'material: cotton')]


def readings():
    for name in ('race_hear_probe.jsonl', 'race_hear_plain_probe.jsonl'):
        for line in open(HERE.parent / 'analysis' / name):
            row = json.loads(line)
            yield 'recorded', [(1, row['question'], row['answer'])], [str(n) for n in row.get('needs') or []]
    for line in open(HERE.parent / 'analysis' / 'hear_case_replay_quick.out'):
        if line.startswith('{'):
            row = json.loads(line)
            sent = [(1, QUICK_Q1, QUICK), (1, QUICK_Q2, QUICK_A2)] if row['case'] == 'together' else [(1, QUICK_Q1, QUICK)]
            yield 'recorded', sent, [str(n['need']) for n in row.get('needs') or []]
    for question, answer, need in VALUE_ONLY:
        yield 'value-only', [(1, question, answer)], [need]


def main():
    m, _client = LIB['load'](sys.argv[1])
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': [], 'max_steps': 38}, 'binding': {}}})
    judge = getattr(ep, 'grounded_needs', None) or getattr(ep, 'named_needs', None)
    if judge is None:
        print('this agent has no reply grounding (neither H nor D5 built)')
        return
    tally = {'true kept': 0, 'true dropped': 0, 'invented dropped': 0, 'invented kept': 0}
    for source, sent, needs in readings():
        got = judge(sent, {'needs': [{'item': 1, 'need': n} for n in needs]})
        kept = {e['need'] for e in got.get('needs') or []}
        for need in needs:
            if need.startswith('season:'):
                print('reported:', need, 'kept' if need in kept else 'dropped')
                continue
            if need in INVENTED and any(need.split(':')[0] in q.lower() for _, q, _ in sent):
                print('reported (the property was asked, so the filler word reads as its value):', need, 'kept' if need in kept else 'dropped')
                continue
            if need in INVENTED:
                tally['invented kept' if need in kept else 'invented dropped'] += 1
            else:
                tally['true kept' if need in kept else 'true dropped'] += 1
                if need not in kept:
                    print(f'BAD true need dropped ({source}):', need, '|', sent[-1][1][:80], '->', sent[-1][2][:100])
    print(', '.join(f'{k} {v}' for k, v in tally.items()))
    print('passed' if tally['true dropped'] == 0 and tally['invented kept'] == 0 and tally['invented dropped'] > 0 else 'FAILED')


if __name__ == '__main__':
    main()
