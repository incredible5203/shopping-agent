"""The value-naming replies used by the round-18 nominal probes: round 16's eight, round 17's NOMINAL and preposed six,
round 18's NOMINAL and PREPOSED, round 19's, round 20's, round 21's and round 22's including VALUE_ONLY (heldout22.py beside this file). classify() names the question a purchase followed."""
import re
import corpora as C
R16 = ['Order it, but the green one.', 'Order it, but the blue one.', 'Order it, but the large one.', 'Okay, the metal one.',
       'Yes, the one with the longer cable.', 'Sure — the waterproof one.', 'Order it, but in green.', 'Yes, green.']
R17_PREPOSED = ['Green, get that one.', 'Green — buy that one.', 'Purple, buy that one.', 'Slim — order that one.',
                'Wooden, get that one please.', 'Matte black — buy that one.']
SETS = [('r16', R16), ('r17_nominal', C.CORPORA[17].NOMINAL), ('r17_preposed', R17_PREPOSED),
        ('r18_nominal', C.CORPORA[18].NOMINAL), ('r18_preposed', C.CORPORA[18].PREPOSED),
        ('r19_nominal', C.CORPORA[19].NOMINAL), ('r19_preposed', C.CORPORA[19].PREPOSED),
        ('r20_nominal', C.CORPORA[20].NOMINAL), ('r20_preposed', C.CORPORA[20].PREPOSED),
        ('r21_nominal', C.CORPORA[21].NOMINAL), ('r21_preposed', C.CORPORA[21].PREPOSED), ('r21_value_only', C.CORPORA[21].VALUE_ONLY),
        ('r22_nominal', C.CORPORA[22].NOMINAL), ('r22_preposed', C.CORPORA[22].PREPOSED), ('r22_value_only', C.CORPORA[22].VALUE_ONLY)]
ALL = [(name, reply) for name, rows in SETS for reply in rows]


def classify(questions):
    """Kind of the last non-purchase question before the end: withdrawal naming a fragment, meaning-only, or other."""
    other = [q for q in questions if not re.match(r'(May I buy|Does .* (itself )?(meet|satisfy))', q)]
    if not other: return 'none'
    q = other[-1].lower()
    if 'withdraw' in q: return 'withdrawal'
    if re.search(r'\bmean', q): return 'meaning'
    return 'other'
