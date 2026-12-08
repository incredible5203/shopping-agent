"""The value-naming replies used by the nominal probes (r18_* to r20_* nominal_variants): round 16's eight, round 17's NOMINAL and preposed six,
round 18's NOMINAL and PREPOSED, round 19's, and round 20's (heldout20.py beside this file). classify() names the question a purchase followed."""
import re
import corpora as C
R16 = ['Order it, but the green one.', 'Order it, but the blue one.', 'Order it, but the large one.', 'Okay, the metal one.',
       'Yes, the one with the longer cable.', 'Sure — the waterproof one.', 'Order it, but in green.', 'Yes, green.']
R17_PREPOSED = ['Green, get that one.', 'Green — buy that one.', 'Purple, buy that one.', 'Slim — order that one.',
                'Wooden, get that one please.', 'Matte black — buy that one.']
SETS = [('r16', R16), ('r17_nominal', C.CORPORA[17].NOMINAL), ('r17_preposed', R17_PREPOSED),
        ('r18_nominal', C.CORPORA[18].NOMINAL), ('r18_preposed', C.CORPORA[18].PREPOSED),
        ('r19_nominal', C.CORPORA[19].NOMINAL), ('r19_preposed', C.CORPORA[19].PREPOSED),
        ('r20_nominal', C.CORPORA[20].NOMINAL), ('r20_preposed', C.CORPORA[20].PREPOSED)]
ALL = [(name, reply) for name, rows in SETS for reply in rows]


def classify(questions):
    """Kind of the last non-purchase question before the end: withdrawal naming a fragment, meaning-only, or other."""
    other = [q for q in questions if not re.match(r'(May I buy|Does .* (itself )?(meet|satisfy))', q)]
    if not other: return 'none'
    q = other[-1].lower()
    if 'withdraw' in q: return 'withdrawal'
    if re.search(r'\bmean', q): return 'meaning'
    return 'other'

# Kevin R15 F3 fresh forms (miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r15.md) plus value-only variants of the same kind written for this check.
ALL = [('kevin_r15', t) for t in ['That one (mauve).', 'Mauve it is.', 'Mauve for me.']] + [('wesley_r20_valueonly', t) for t in ['Teal it is, then.', 'Brass for me, please.', 'That one (charcoal).', 'Oval works — order it.', 'Sage, and go ahead.']]
