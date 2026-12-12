"""Decision replays for the hearing layer (agent_v9 plan, section 4: H1, H2; Codex C4, C5).

**H1. Grounding keeps units, item ownership and the authority to withdraw.**
- "depth: at least 30 mm" read from "At least 30 cm deep, please." is dropped; "depth: at least 30 cm" stands.
- "colour: red" put on the hoodie (item 1) from a reply to the scarf question (item 2) is dropped; on the scarf it
  stands.
- `free: colour` from "I'm not fussy about the material." is dropped; `free: material` stands.
- A budget change the replies do not state is dropped; "I can go to $30 now." keeps 3000 (cents).
- "capacity: 0.75 l" read from "750 ml ..." stands (the unit converted within its family); "7.5 l" is dropped.
- From "I'm not fussed about colour, but it has to be leather.", `free: material` is dropped because the same reading
  requires leather; `free: colour` and the need stand. (Both found by the hear grounding probe's offline dry check.)
- To "What colour or material …?" (two properties), "Any material is fine." keeps a colour requirement: a withdrawal
  is grounded by the question only when the question asked that property alone (agent_v10 plan F9, Codex V6).

**H2. The quiet path only for a positive no-preference reading.**
- "Oak, please." goes to the reader (v8 skips it: "oak" is shorter than four letters and was left out of the known
  values).
- "Pick whichever you like, I won't be fussed." is still skipped.

Usage: python3 -I checks/hearing_layer.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
L = LIB['listing']


def cases(m, client):
    out = []
    ep, _ = LIB['episode'](m, client, [L('p-s1', 'Shelves', 900, {'depth': '32 cm'})], [('shelf', 'Shelves', 1, [])], budget=5000)
    q = [(1, 'What depth would you like for the shelf?', 'At least 30 cm deep, please.')]
    out.append(('H1 a misread unit (30 mm for 30 cm) is dropped', not ep.grounded_needs(q, {'needs': [{'item': 1, 'need': 'depth: at least 30 mm'}]}).get('needs'), ''))
    out.append(('H1 control: the stated unit stands', bool(ep.grounded_needs(q, {'needs': [{'item': 1, 'need': 'depth: at least 30 cm'}]}).get('needs')), ''))
    ep, _ = LIB['episode'](m, client, [L('p-h', 'Hoodies', 900, {'color': 'grey'}), L('p-sc', 'Scarves', 400, {'color': 'red'})], [('hoodie', 'Hoodies', 1, []), ('scarf', 'Scarves', 1, [])], budget=5000)
    q = [(2, 'What colour would you like for the scarf?', 'Red, please.')]
    out.append(('H1 a need put on the wrong item is dropped', not ep.grounded_needs(q, {'needs': [{'item': 1, 'need': 'colour: red'}]}).get('needs'), ''))
    out.append(('H1 control: on the asked item it stands', bool(ep.grounded_needs(q, {'needs': [{'item': 2, 'need': 'colour: red'}]}).get('needs')), ''))
    q = [(1, 'What material would you like for the hoodie?', "I'm not fussy about the material.")]
    out.append(('H1 a withdrawal of a property the reply does not name is dropped', not ep.grounded_needs(q, {'free': [{'item': 1, 'property': 'colour'}]}).get('free'), ''))
    out.append(('H1 control: the withdrawal the reply names stands', bool(ep.grounded_needs(q, {'free': [{'item': 1, 'property': 'material'}]}).get('free')), ''))
    out.append(('H1 a budget change no reply states is dropped', ep.grounded_needs(q, {'budget': 3000}).get('budget') is None, ''))
    out.append(('H1 control: a stated budget change stands', ep.grounded_needs([(1, 'Budget?', 'I can go to $30 now.')], {'budget': 3000}).get('budget') == 3000, ''))
    ep, _ = LIB['episode'](m, client, [L('p-b1', 'Bottles', 900, {'capacity': '750 ml'})], [('water bottle', 'Bottles', 1, [])], budget=3000)
    q = [(1, 'What capacity would you like for the water bottle?', '750 ml is the size my bag pocket takes.')]
    out.append(('H1 a need stated in a converted unit (0.75 l for 750 ml) stands', bool(ep.grounded_needs(q, {'needs': [{'item': 1, 'need': 'capacity: 0.75 l'}]}).get('needs')), ''))
    out.append(('H1 control: a wrong conversion (7.5 l) is dropped', not ep.grounded_needs(q, {'needs': [{'item': 1, 'need': 'capacity: 7.5 l'}]}).get('needs'), ''))
    ep, _ = LIB['episode'](m, client, [L('p-so', 'Sofas', 60000, {'color': 'brown', 'material': 'leather'})], [('sofa', 'Sofas', 1, [])], budget=90000)
    q = [(1, 'What colour or material would you like for the sofa?', "I'm not fussed about colour, but it has to be leather.")]
    got = ep.grounded_needs(q, {'needs': [{'item': 1, 'need': 'material: leather'}], 'free': [{'item': 1, 'property': 'colour'}, {'item': 1, 'property': 'material'}]})
    q2 = [(1, 'What colour or material would you like for the sofa?', 'Any material is fine.')]
    got2 = ep.grounded_needs(q2, {'free': [{'item': 1, 'property': 'colour'}, {'item': 1, 'property': 'material'}]}, sizes=[2])
    out.append(('H1 a withdrawal named only by a two-property question is dropped; the one the answer names stands',
                [e['property'] for e in got2.get('free') or []] == ['material'], ''))
    out.append(('H1 a no-preference entry for a property the same reply requires is dropped; the other stands',
                [e['property'] for e in got.get('free') or []] == ['colour'] and bool(got.get('needs')), ''))
    ep, _ = LIB['episode'](m, client, [L('p-d1', 'Desks', 9000, {'width': '120 cm', 'material': 'oak'}), L('p-d2', 'Desks', 7000, {'width': '120 cm', 'material': 'bamboo'})], [('desk', 'Desks', 1, [])], budget=20000)
    ep.hear_reads = 1
    out.append(('H2 a short value goes to the reader', not ep.quiet_reply([(1, 'What material would you like for the desk?', 'Oak, please.')]), ''))
    out.append(('H2 control: a no-preference reply is still skipped', ep.quiet_reply([(1, 'What finish would you like for the desk?', "Pick whichever you like, I won't be fussed.")]), ''))
    return out


def main():
    m, client = LIB['load'](sys.argv[1])
    try:
        results = cases(m, client)
    except Exception as exc:
        results = [('the cases could not run on this agent', False, repr(exc)[:160])]
    good = 0
    for name, ok, seen in results:
        good += bool(ok)
        print('ok ' if ok else 'BAD', name, seen)
    print('passed', good, 'of', len(results))


if __name__ == '__main__':
    main()
