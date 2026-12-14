"""Kinds of shopper reply in the public race bodies, for the F4 scripts.

kind(reply, stock, generic_class): 'pacing', 'did not follow', 'no preference' or 'other'. fork_2's own classifier
(analysis/tools/shopper_replies.generic_class) is asked first, then the wider patterns of questions.py, then the
patterns below, which were written from the 62 recurring reply texts of races 49 to 53 that the first two leave
unlabelled (4,544 replies). A reveal is decided by the caller: a reply that is not a stock reply (met in fewer than
five tasks of its race) and holds a held-back property's words.
"""
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fork2-phase1-phase2-wesley-2026-12-13', 'scripts'))
import questions as Q  # noqa: E402

FOLLOW = re.compile(r"repeat(?:ing)? that|understood none|half the steps missing|lost on what|quite lost|put that again|did that mean|adrift|say it differently|make out its meaning|"
                    r"take it from the top|tangled|too technical|send (?:it|your last message) (?:again|afresh)|send it afresh|tell me again|fresh explanation|which bit do you want|"
                    r"sailed straight over|have that again|ran together|put that differently|do not understand|wanted a translator|what exactly (?:are|were) you asking|start that over|"
                    r"lost on that one|cannot tell what you are asking|can't make it out|give it to me again|squinting", re.I)
NO_VIEW = re.compile(r"ask the cat|not to fuss|toss a coin|not given it a thought|never given that a thought|wide open|blank slate|never cared|calling for any particular answer|"
                     r"whichever way you lean|open to anything|haven't a preference|why would i mind|no bother what|neutral|nothing in my day depends|do i look like i care|"
                     r"no particular choice|go either side|haven't a view|man with opinions|any option is acceptable|whichever you like|any option will serve|nothing to favour|no stake|"
                     r"any answer will do", re.I)
PACE = re.compile(r"one enquiry from you|most important thing first", re.I)
NAMES = {'confused': 'did not follow', 'pacing': 'pacing', 'no preference': 'no preference', 'nopref': 'no preference', 'no_preference': 'no preference'}


def kind(reply, generic_class):
    first = Q.reply_kind(str(reply), False, generic_class)
    if first in NAMES:
        return NAMES[first]
    text = str(reply)
    if PACE.search(text):
        return 'pacing'
    if FOLLOW.search(text):
        return 'did not follow'
    if NO_VIEW.search(text):
        return 'no preference'
    return 'other'
