"""Shared: reply template classes for race 49/50 (fixed templates = replies sent >= 15 times in a race, classified by
regex with manual overrides read off tmpl.out), and message parsing."""
import sys; sys.dont_write_bytecode = True
import re, pickle, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import several_items_probe as SIP
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
from tmpl import classify as _rx
OVERRIDE = {
 "Surprisingly, I'm open on that front, so which is the sensible choice?": 'nopref',
 "Is there a catch to picking any? Because I'm happy with the lot.": 'nopref',
 "Sorry, my brain was still back at the last roundabout, so can you repeat that?": 'confused',
 "Couldn't tell you which, as it's all the same tune to me.": 'nopref',
 "Sorry, what exactly are you asking me, as I was reversing out of a tight car park?": 'confused',
 "Smashing, taken on board, like a case into the boot.": 'ack',
 "Perfect, understood, and I'm smiling about it in the car park.": 'ack',
 "Let's slow the pace, with each question given its own turn at the crease.": 'pacing',
 "Right you are, love, that's pencilled into my diary.": 'ack',
 "Keep to a single enquiry per turn, like a stamp on each envelope, and I'll answer it properly.": 'pacing',
 "There's nothing I'd rule in or out on that, so you decide.": 'nopref',
 "I've never given that a thought while lining the pitch, so any answer will do.": 'nopref',
 "Why not put the next one to me after I've answered this? The doorbell's gone twice.": 'pacing',
 "What do you mean by that, please? Keep it short for me.": 'confused',
 "What did that mean, exactly? I've a brew going cold while I try to work it out.": 'confused',
}
FIRM = re.compile(r"\bneed\b|\bonly\b|firm|made up my mind|mind's made up|won't|will not|settled|nothing but|full stop|suit|"
                  r"not budging|shifted|set on|insist|has to|must|stays|stubborn|rule|fixed|negotiat|nowt else|nothing else|"
                  r"can't proceed|simply has|after|looking at|want|holding|promise|agree|clear|not in this house|settle for|"
                  r"crease|straight bat|expect|dead set|sticking|accept|land on|lands on|requirement|stands?|look elsewhere|"
                  r"anything but|anything where|rule out|unless|owt else|pinned|locked|my answer|answer i.ll take|stay with", re.I)
def template_table(eps):
    c = collections.Counter(m['a'] for e in eps for m in e['msgs'])
    return {a: OVERRIDE.get(a, _rx(a)) for a, n in c.items() if n >= 15}
def parse(q):
    return SIP.parse(q)
def asked_props(q):
    return [p for _, ps in parse(q) for p in ps]
def names_prop(a, props):
    low = a.lower()
    return [p for p in props if re.search(r'\b' + re.escape(p.lower()) + r'\b', low)]
def klass(a, q, table):
    if a in table:
        return table[a]
    if names_prop(a, asked_props(q)) or FIRM.search(a):
        return 'firm'
    return 'other'
