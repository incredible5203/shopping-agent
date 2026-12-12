import sys; sys.dont_write_bytecode=True
import re, pickle, collections
PACE = re.compile(r"one (question|query|subject|thing|matter|at a)|single (query|matter|question)|lone query|singly|in sequence|hold the rest|don't stack|stack|just the one|then wait|one go|in turn|pace it|one by one|one after|before the next|then another|then my answer|one at a time|first and hold|split|one per|separately|together|bundle|heap|pile|several things|all at once|too many (questions|balls)|questions? at once|first one|the first", re.I)
CONF = re.compile(r"again|simpl|plain|lost (you|me|my|the)|greek|didn't (follow|catch|register)|don't follow|can't follow|not following|confus|puzzl|tangled|one ear|break (it|that) down|another way|what was that|struggling|rephrase|everyday|come again|pardon|scrambled|maths exam|more coffee|holiday mode|technical bits|i'm lost|at sea|muddle|jumble|clue what|whizzed|drum solo|untangle|couldn't take it in|can't pick the line|squinting|sailed over|catch|back up a bit|what did you mean|what you meant|lost the sense|follow|over my head|meant for someone|sense of", re.I)
NOPREF = re.compile(r"mind|fussed|opinion|preference|favourite|leaning|open|whichever|whatever|any (option|of them)|anything|no say|take it or leave|neither here nor there|nowt|nothing springs|choose|pick|happy with|no (particular )?wish|free hit|troubles me|care about|no view|easygoing|flexible|nothing in mind|your own good taste|usual|common pick|most people|reckon|sensible choice|which one would you back|go with what you like|all blur|lands|carry on|not something i've|thought (about|to)|no bother", re.I)
ACK = re.compile(r"thanks|cheers|ta,|jotted|noted|in the bag|lovely|wonderful|brilliant|grand|ta very", re.I)
def classify(a):
    if PACE.search(a): return 'pacing'
    if CONF.search(a): return 'confused'
    if NOPREF.search(a): return 'nopref'
    if ACK.search(a): return 'ack'
    return 'other'
if __name__ == '__main__':
    for r in (49, 50):
        eps = pickle.load(open(f'data/qa{r}.pkl', 'rb'))
        c = collections.Counter(m['a'] for e in eps for m in e['msgs'])
        k = collections.Counter()
        for a, n in c.items():
            if n >= 15: k[classify(a)] += 1
        print(r, 'templates>=15', sum(1 for a, n in c.items() if n >= 15), dict(k))
        for cls in ('pacing', 'confused', 'nopref', 'ack', 'other'):
            rows = [(n, a) for a, n in c.items() if n >= 15 and classify(a) == cls]
            print(' ==', cls, len(rows))
            for n, a in sorted(rows, reverse=True)[: (100 if cls in ('ack','other') else 100)]:
                print(f'   {n:4d} {a[:140]}')
