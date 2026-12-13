"""Shopper reply classes that do not depend on the race's dialect.

Phrase lists (race_process_probe.py, race_order_probe.py, failure_mechanisms.py) were written for races 48-50. Race 51's
shopper speaks a new dialect, and the lists class about 60% of its stated requirements as "other" (December 12 sample).

This module uses the shape of the race instead. The shopper's no-preference, pacing, confused and acknowledgement
replies come from fixed pools and recur across many tasks. A stated requirement carries the task's own property and
value, so its text appears in one task, or in a few tasks that share the subject.

- **generic:** the reply's text appears in at least SPREAD tasks of the race. It is then classed by the phrase lists as
  pacing, confused or no preference, or else "generic other".
- **requirement:** the text appears in fewer tasks and names a property of the task's question vocabulary, or has the
  form "<property> of the <item>".
- **unclassed:** the text appears in fewer tasks and names no property.

Usage as a module: spread = reply_spread(runs); reply_class(text, spread, vocabulary).
"""
import collections
import os
import re
import runpy

FM = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'failure_mechanisms.py'), run_name='lib')
SPREAD = 5
OF_THE = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of the [a-z]", re.I)
PACING = re.compile(r"just the first|ask the first|the first of those|most pressing|apiece|leave the rest|one at a|in turn|"
                    r"one question|single (?:enquiry|query|question)|its own turn|slow the pace|pace it", re.I)
CONFUSED = re.compile(r"did not land|fog|blew right by|repeat (?:it|that)|everyday words|clear it up|clearer|come again|"
                      r"lost me|didn't follow|simpler|another way|more coffee|at sea|port from starboard|shorter words", re.I)
NOPREF = re.compile(r"could not tell you which|never given it|relaxed about it|any old thing|no particular fancy|"
                    r"in your hands|never bothered|sits well with me|skip that matter|will do me|not something i care|"
                    r"take it or leave it|open season|won't be picky|happy with anything|no view|no leaning|"
                    r"nothing in mind|all the same|free hit|nothing i'd rule|what would you pick|which one would you back|"
                    r"content with the lot|neither option bothers|go with anything|trusts the driver", re.I)


def key(text):
    return re.sub(r'\s+', ' ', str(text or '').strip().lower())


def reply_spread(runs):
    """{reply text key: number of tasks it appears in}; runs carry 'task' and 'pairs' [(message, reply)]."""
    tasks = collections.defaultdict(set)
    for r in runs:
        for _, reply in r['pairs']:
            if reply:
                tasks[key(reply)].add(r['task'])
    return {k: len(v) for k, v in tasks.items()}


def named(text, vocabulary):
    low, out, taken = text.lower(), set(), []
    for prop in vocabulary:
        if re.search(r'\b' + re.escape(prop) + r'\b', low) and not any(prop in q for q in taken):
            out.add(prop)
            taken.append(prop)
    return out


def reply_class(text, spread, vocabulary):
    """(class, properties named)."""
    text = str(text or '')
    if not text.strip():
        return 'none', set()
    props = named(text, vocabulary)
    generic = generic_class(text)
    if spread.get(key(text), 0) >= SPREAD:
        return generic or 'generic other', set()
    hit = OF_THE.search(text)
    if hit:
        inside = named(hit.group(1), vocabulary)
        if inside:
            return 'requirement', {max(inside, key=len)}
        if props:
            return 'requirement', props
        return 'requirement', {' '.join(hit.group(1).lower().split()[-2:])}
    if props and not generic:
        return 'requirement', props
    return generic or 'unclassed', set()


def generic_class(text):
    for name, own, old in (('pacing', PACING, FM['PACING']), ('confused', CONFUSED, FM['CONFUSED']), ('no preference', NOPREF, FM['NOPREF'])):
        if own.search(text) or old.search(text):
            return name
    return None
