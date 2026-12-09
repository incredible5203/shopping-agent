"""X0's own listing-level check functions, called on real listings through a minimal stand-in for the plan state.

Only pure comparison and membership code of the X0 sources runs here (v33 bytes 92cf3241 and the v34 scratch
snapshot); no model call, no network. The stand-in supplies exactly the state those functions read:
- engine candidates built with the real ``StrategyEngine.upsert_candidate`` from the listing's facts;
- no literal authority record and no value resolution (the default when the model declares neither);
- the requested kind for ``title_contradicts`` and the category rule."""
import sys
from types import SimpleNamespace

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import x0load  # noqa: E402

MODULES = {'v33': x0load.load('v33'), 'v34': x0load.load('v34_snapshot')}


def _stub_class(m):
    plan_cls = m.LivePlan
    names = ['compare_requirement', 'stated_judgement', 'property_values', 'property_judgement', 'title_contradicts',
             'kind_category_now', 'listing_rows_of']
    body = {name: getattr(plan_cls, name) for name in names if hasattr(plan_cls, name)}
    for name in ['listed', 'same_property', 'property_words', 'category_alternatives', 'requirement_decision']:
        if hasattr(plan_cls, name):
            body[name] = staticmethod(getattr(plan_cls, name))
    for name in ['_CHOICE_WORDS', '_CATEGORY_WORDS']:
        if hasattr(plan_cls, name):
            body[name] = getattr(plan_cls, name)
    return type('PlanStub_' + m.__name__, (object,), body)


STUBS = {version: _stub_class(m) for version, m in MODULES.items()}


class _Evidence:
    def __init__(self, kind):
        self.intents = {'1': {'kind': kind}} if kind else {}

    def member(self, state, key, item):
        return 'member'


def state_for(version, pid, facts, title, kind, query=''):
    m = MODULES[version]
    state = STUBS[version]()
    state.engine = m.StrategyEngine()
    state.engine.upsert_candidate(pid, dict(facts or {}))
    state.plan = {'expected_quantities': {'1': 1}}
    state.value_resolutions = {}
    state.requirements = {}
    state.profile = SimpleNamespace(products={pid: SimpleNamespace(title=title or '', opened=True)})
    evidence = _Evidence(kind)
    state.decision_evidence = lambda: evidence
    state.authority_record = lambda row: None
    state.literal_authority = lambda row, actual=None: None
    state.query_text = lambda: query
    return state


def attribute(version, pid, facts, title, kind, row):
    """X0's judgement of one compiled requirement row on one listing: True (stated), False (contradicted),
    None (unknown). v33: ``compare_requirement`` on the merged field value. v34: ``property_judgement`` (D14)."""
    if facts is None:
        return None
    state = state_for(version, pid, facts, title, kind)
    key = (pid, '')
    if version == 'v34':
        return state.property_judgement(key, dict(row))
    actual, unit = state.engine._field(key, row['field'])
    return state.compare_requirement(dict(row), actual, unit)


def member_v33(aisle, kind, query):
    """v33 ``DecisionEvidence.member`` code routes that need no model confirmation (agent.py:2673-2690): the aisle
    folds to the requested kind, or the request names the aisle as its range. Anything else is 'unresolved' until a
    model membership rule or a shopper identity answer settles it."""
    m = MODULES['v33']
    if isinstance(aisle, str) and m._kind_fold(aisle) and m._kind_fold(aisle) == m._kind_fold(kind, aisle):
        return 'member'
    if isinstance(aisle, str) and m._label(aisle) in m._request_ranges(query) and m._kind_words(kind) <= m._kind_words(aisle):
        return 'member'
    return 'unresolved'


def kind_category_v34(kind, query, rows, searches, proposed=None):
    """v34 ``kind_category_now`` (D18) on the category labels the episode observed. ``rows`` are observed listing
    rows (dicts with ``aisle_name``); ``searches`` are (args, rows) for observed searches."""
    m = MODULES['v34']
    state = STUBS['v34']()
    intent = {'kind': kind}
    if proposed:
        intent['category'] = proposed
    evidence = _Evidence(kind)
    evidence.intents = {'1': intent}
    state.decision_evidence = lambda: evidence
    state.category_field = lambda: 'aisle_name'
    state.listing_rows = lambda: rows
    state.query_text = lambda: query
    state.sources = {str(index): {'kind': 'search', 'role': 'environment', 'args': args, 'value': {'listings_set': found}}
                     for index, (args, found) in enumerate(searches)}
    return state.kind_category_now(intent)


def attribute_any_value(pid, facts, title, kind, row):
    """The audited D14 contradiction, built from v34's own helpers: gather every value the listing gives for the
    property (all key spellings, held lists and selectable-variant lists alike); the requirement is stated when any
    value states it, contradicted when every value is comparable and differs, unknown otherwise. An exclusion
    (``ne``) is contradicted when a listed value is the excluded one. No key for the property: v33/v34 comparison on
    the merged field (absent stays unknown)."""
    if facts is None:
        return None
    state = state_for('v34', pid, facts, title, kind)
    key = (pid, '')
    wanted = state.property_words(row['field'])
    candidate = state.engine.candidates.get(key)
    entries = []
    for name, value in candidate.attributes.items():
        words = state.property_words(name)
        plain = tuple(word for word in words if word not in state._CHOICE_WORDS)
        if state.same_property(words, wanted) or (plain != words and state.same_property(plain, wanted)):
            entries.extend(state.listed(value))
    if not entries:
        actual, unit = state.engine._field(key, row['field'])
        return state.compare_requirement(dict(row), actual, unit)
    op = row.get('op', 'eq')
    negative = op in ('ne', 'not_contains')
    probe = dict(row, op='contains' if op in ('contains', 'not_contains') else 'eq' if negative else op)
    results = [state.compare_requirement(probe, entry, row.get('unit', '') if not isinstance(entry, str) else '') for entry in entries]
    if not negative:
        # A value that writes every requested word in another form ("embroidered" for "embroidery", "slip on" for
        # "slip-on") is not evidence against the requirement: unknown, never contradicted.
        results = [None if result is False and isinstance(entry, str) and isinstance(row.get('value'), str)
                   and stem_overlap(entry, row['value']) else result for entry, result in zip(entries, results)]
    if negative:
        return False if True in results else True if all(result is False for result in results) else None
    return True if True in results else False if all(result is False for result in results) else None


def _stem_words(text):
    import re
    return [word for word in re.findall(r'[a-z0-9]+', str(text).casefold())]


def stem_overlap(entry, value):
    """Every word of ``value`` appears in ``entry`` itself or as a word sharing a long stem (at least five letters
    and all but the last three letters of the shorter word)."""
    have = _stem_words(entry)
    need = [word for word in _stem_words(value) if len(word) >= 2]
    if not need:
        return False
    def plural(word):
        return word[:-2] if len(word) > 4 and word.endswith('es') else word[:-1] if len(word) > 2 and word.endswith('s') and not word.endswith('ss') else word
    def near(word):
        for other in have:
            if other == word or plural(other) == plural(word):
                return True
            short, long = sorted((word, other), key=len)
            prefix = 0
            while prefix < len(short) and short[prefix] == long[prefix]:
                prefix += 1
            if len(short) >= 5 and prefix >= max(5, len(short) - 3):
                return True
        return False
    return all(near(word) for word in need)
