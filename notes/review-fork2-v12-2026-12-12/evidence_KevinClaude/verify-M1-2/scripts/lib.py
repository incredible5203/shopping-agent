"""My own reply labels and question parser (independent of the reviewer's scripts)."""
import pickle, collections, re
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/cache'

def norm(t):
    return ' '.join(str(t or '').strip().split())

PACING = re.compile(r"one question|singly|single|lone (?:query|question)|first (?:question|matter|bit|thing|of those|on its own|and leave)|"
                    r"one at a time|in turn|separately|one matter|one subject|one query|one enquiry|in sequence|pace it|slow the pace|"
                    r"stack your questions|ask me the first|answer the first|split that up|three questions|heap of questions|"
                    r"throwing more at me|most pressing matter|a bit steadier|question apiece|next one to me after|slow down|"
                    r"too many balls|too many sails|give me the first", re.I)
CONFUSED = re.compile(r"again|simpl|another way|plain|lost|confus|follow|puzzl|baffl|fog|fathom|greek|muddle|meant|mean by|what did|"
                      r"pardon|come again|catch|clever|jumble|sense|whizzed|drum solo|squinting|driving at|at sea|register|stuck|"
                      r"break (?:it|that) down|explain|repeat|asking me|clear it up|whiteout|differently|shorter words|getting at|gist", re.I)
NOPREF = re.compile(r"mind|fussed|open|preference|opinion|favourite|leaning|fancy|choose|pick|whatever|whichever|any |anything|suits|"
                    r"thought|bother|neither|owt|nowt|surprise me|care|free hit|no say|no particular|no stake|rule in|view|wish|"
                    r"take it or leave it|in your hands|go along", re.I)
ACK = re.compile(r"thanks|cheers|ta very|smashing|perfect, understood|right you are|good to know|message received|wonderful", re.I)

OVERRIDE = {
 "Open to anything on that one, like a radio stuck between stations.": 'nopref',
 "Couldn't tell you which, as it's all the same tune to me.": 'nopref',
 "Surprisingly, I'm open on that front, so which is the sensible choice?": 'nopref',
 "I'm happy with owt on that score, being a plain man with plain tastes.": 'nopref',
 "Your message was as tangled as a bag of training bibs, and I'd be grateful if you'd untangle it for me.": 'confused',
 "With the lads shouting behind me I can't juggle a pile of questions, so give me just one and wait for my reply.": 'pacing',
 "Could you give me that once more in everyday language?": 'confused',
 "Is there an easier way to put that? It sounded like a maths exam to me.": 'confused',
 "Sorry, but I can't tell port from starboard in that last bit; what was it you wanted?": 'confused',
 "That went clean over the gunwale with me, so would you kindly send it once more?": 'confused',
 "My brain has stalled on that one, so how about another crack at it in everyday language?": 'confused',
 "Is there a catch to picking any? Because I'm happy with the lot.": 'nopref',
}
def label_text(t):
    if t in OVERRIDE: return OVERRIDE[t]
    if ACK.search(t): return 'ack'
    if PACING.search(t): return 'pacing'
    if CONFUSED.search(t): return 'confused'
    if NOPREF.search(t): return 'nopref'
    return 'UNLABELED'

def load(race):
    return pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))

def pools(runs, min_tasks=5):
    tasks = collections.defaultdict(set); fam = {}; cnt = collections.Counter()
    for r in runs:
        for _, m, rep in r['pairs']:
            if rep:
                k = norm(rep); tasks[k].add(r['task']); fam[k] = r['family']; cnt[k] += 1
    gen = {k: label_text(k) for k in cnt if len(tasks[k]) >= min_tasks}
    return gen, fam, cnt, tasks

def rclass(rep, gen):
    if not rep or not str(rep).strip():
        return 'none'
    return gen.get(norm(rep), 'specific')

def shapes(runs):
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    out, nitems = {}, {}
    for t, g in by.items():
        c = collections.Counter(r['ncart'] for r in g if r['term'] == 'placed_order' and r['ncart'])
        n = c.most_common(1)[0][0] if c else 0
        nitems[t] = n
        out[t] = 'several' if n > 1 else 'one'
    return out, nitems, by

# ---- question parser: number of properties asked in a message
VERB = (r"(?:would you like|would you prefer|do you want|do you prefer|do you need|are you after|are you looking for|"
        r"do you have in mind|did you have in mind|works? for you|suits? you|is your preference|are your preferences|"
        r"matters? (?:most )?to you|is important|are important|should)")
Q1 = re.compile(r"(?:what|which)\s+(?P<props>.+?)\s+" + VERB, re.I)
def props_of_sentence(s):
    m = Q1.search(s)
    if not m:
        return None
    p = m.group('props')
    # drop a leading "kind of"/"type of" wrapper
    parts = [x.strip() for x in re.split(r',\s*(?:or|and)?\s*|\s+or\s+|\s+and\s+|\s*/\s*', p) if x.strip()]
    return parts

def width(message):
    """number of properties asked in the message (0 if no property question parsed)."""
    text = norm(message)
    if not text:
        return 0
    n = 0
    for sent in re.split(r'(?<=\?)\s+', text):
        if '?' not in sent:
            continue
        ps = props_of_sentence(sent)
        if ps:
            n += len(ps)
    return n
