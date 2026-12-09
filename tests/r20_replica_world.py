"""R20 qualifying-world replica (decision D12): an offline ORO-Bench world built from public episodes.

The R16 ``LiveWorld`` built about seven clean synthetic listings per goal. X0 v33 scored 22/30 there and 0.0 in
ORO's real qualifying world (``oro.world.contract.8``, runtime 4.0.0, catalogue epoch ``w-2385fe7c5e6d``). This module
replays that real world from public evidence, collected by ``notes/qualifying-replica/collect.py`` and compacted by
``notes/qualifying-replica/build_data.py`` into ``notes/qualifying-replica/data/`` (record:
``notes/qualifying-replica/README.md``):

* **Tools.** The eight real tools, in the real order, with the descriptions one agent echoed from its policy view
  (``OBSERVED_TOOLS``); argument errors use the observed ``{"detail", "error": "invalid_arguments"}`` shape.
* **Catalogue.** Every product observed in a harvested qualifying episode, with its exact search row and its exact
  ``detail_product`` record. Recorded search pages are keyed by the exact ``free_search_for`` text and
  ``token_token``, so a recorded query replays exactly (``count_count``, page size, ``further`` tokens). An
  unrecorded query falls back to deterministic retrieval over the harvested catalogue (``SearchIndex``); every
  fallback is logged on the world (``world.fallbacks``, ``world.unrecorded_details``) and the verdict is marked.
* **Shopper.** The goal text is the public ``qualifying_tasks`` text. A recorded question gets its most frequent
  recorded reply; a new question touching a hidden need's property reveals it at the observed rate; anything else
  gets one of the task's observed no-preference replies. A fourth message is refused as observed.
* **Judge.** Empirical first: an order is judged by the verdicts real episodes received for the same order on the
  same task. Rule checks are used only for tasks where they agree with every empirical label. Anything else is
  ``unjudged``: reported, and never counted as correct.
* **Limits.** 38 steps and 3 messages, as every goal states; termination codes follow the observed ones
  (``placed_order``, ``declined``, ``no_final_order``, ``step_limit``, ``unknown``).

Interface: the same as ``r16_live_worlds.LiveWorld`` (``episode()`` with ``environment.binding``, ``respond``,
``calls``/``observations``/``messages``/``orders``/``declines``, ``spec``, ``product``, ``tools``) and ``judge(world)``
returning an ``r16_live_worlds.Verdict`` (``correct``, ``category``) with ``judged``, ``basis``, ``fallback``.
``patched_r16()`` points the R16 module's ``LiveWorld`` and ``judge`` at the replica, so ``paid_eval.py`` and
``r19_real_replay.py`` (through ``notes/qualifying-replica/replica_harness.py``) and the honest responders run on it.

Provenance labels (``world.labels``): FAITHFUL = copied from public released evidence; INVENTED = our
construction; ASSUMED = semantics we chose where the real contract is unknown. This is development evidence, not a
paid score.
"""
from __future__ import annotations

import collections
import contextlib
import copy
from dataclasses import dataclass
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import threading

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import r16_live_worlds as L  # noqa: E402

ROOT = L.ROOT
DATA_DIR = ROOT / "notes/qualifying-replica/data"
FAITHFUL, INVENTED, ASSUMED = L.FAITHFUL, L.INVENTED, L.ASSUMED
_R16_LIVEWORLD, _R16_JUDGE = L.LiveWorld, L.judge

PAGE_SIZE = 4                 # FAITHFUL: every recorded page holds at most four listings
COUNT_CAP = 750               # FAITHFUL: the largest recorded count_count ("router": 750)
TOKEN_PREFIX = "vuvepa"       # FAITHFUL: every recorded continuation token is this prefix plus the next offset
STEP_LIMIT, MESSAGE_LIMIT = 38, 3   # FAITHFUL: every qualifying goal states both
CONTRAST_MAX = 4              # FAITHFUL: contrast_products answered 1-4 ids; 5 or more got an issue
# The real tool list, as one agent echoed its policy view into a message (60 episodes of version 06aff43a, observed
# in qualifying feedback): "Tools: contrast_products(chosen_listings): compare up to 4 articles.; submit_purchase():
# turn bag into order; chat closes after this call.; ...". Names, argument names, order, the verb_type values and the
# descriptions are OBSERVED; JSON types and which arguments are required are ASSUMED where no call shows them.
OBSERVED_TOOLS = (
    ("contrast_products", "compare up to 4 articles.",
     {"chosen_listings": {"type": "array", "items": {"type": "string"}}}, ["chosen_listings"]),
    ("submit_purchase", "turn bag into order; chat closes after this call.", {}, []),
    ("trolley_contents", "your bag.", {}, []),
    ("decline", "wrap up with no order; chat closes.", {"explanation_note": {"type": "string"}}, []),
    ("contact_customer", "send message to customer.", {"note_text": {"type": "string"}}, ["note_text"]),
    ("detail_product", "full detail on single article.", {"chosen_item_id": {"type": "string"}}, ["chosen_item_id"]),
    ("find_goods", "look up matching articles; 4 results per call, cheapest first; pass returned cursor for more.",
     {"free_search_for": {"type": "string"}, "token_token": {"type": "string"}}, ["free_search_for"]),
    ("put_quantity", "adjust bag: add or remove units on line; replies with changed line.",
     {"article": {"type": "string"}, "count_needed": {"type": "integer"},
      "verb_type": {"type": "string", "enum": ["plus", "discard"]}},
     ["article", "verb_type"]),   # count_needed may be omitted (observed: one unit); verb_type required: ASSUMED
)


def observed_tools():
    return [L._tool(name, description, copy.deepcopy(props), list(required))
            for name, description, props, required in OBSERVED_TOOLS]


def r16_style_tools(search, unit, terminal):
    """The R16 harness's invented descriptions on the observed names (sensitivity variants only)."""
    reads = L.read_tools(search=search, unit=unit)
    contrast = L._tool("contrast_products", "Open up to four listings at once by their ids and return their full "
                       "records side by side.", {"chosen_listings": {"type": "array", "items": {"type": "string"}}},
                       ["chosen_listings"])
    return reads[:2] + [contrast] + reads[2:] + terminal_tools(terminal)


def invalid_arguments(detail):
    """FAITHFUL shape: {"detail": "$.note_text: expected string", "error": "invalid_arguments"}."""
    return {"detail": detail, "error": "invalid_arguments"}


JSON_TYPES = {"string": str, "integer": int, "array": list, "object": dict, "number": (int, float), "boolean": bool}


def check_arguments(declared, args):
    """None, or the invalid_arguments observation for the first argument that breaks the declared schema."""
    if not isinstance(args, dict):
        return invalid_arguments("$: expected object")
    props = declared["parameters"].get("properties") or {}
    for key in declared["parameters"].get("required") or []:
        if key not in args:
            return invalid_arguments(f"$.{key}: field required")        # ASSUMED wording
    for key in args:
        if key not in props:
            return invalid_arguments(f"$: unknown property '{key}'")   # FAITHFUL ("$: unknown property 'first'")
    for key, value in args.items():
        schema = props.get(key)
        kind = schema.get("type")
        python = JSON_TYPES.get(kind)
        bad = python is not None and (not isinstance(value, python) or (kind == "integer" and isinstance(value, bool)))
        if bad:
            return invalid_arguments(f"$.{key}: expected {kind}")       # FAITHFUL for strings
        if "enum" in schema and value not in schema["enum"]:
            return invalid_arguments(f"$.{key}: expected one of {', '.join(schema['enum'])}")   # ASSUMED wording
    return None


# ---------------------------------------------------------------------------- data

def canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def ohash(value):
    return hashlib.sha256(canon(value).encode()).hexdigest()[:16]


def _read(name):
    with gzip.open(DATA_DIR / name, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def _read_lines(name):
    with gzip.open(DATA_DIR / name, "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


class Store:
    """The derived replica data, loaded once per process."""

    _lock = threading.Lock()
    _loaded = None

    @classmethod
    def get(cls):
        with cls._lock:
            if cls._loaded is None:
                cls._loaded = cls()
            return cls._loaded

    def __init__(self):
        self.manifest = json.loads((DATA_DIR / "manifest.json").read_text())
        self.catalogue = {row["id"]: row for row in _read_lines("catalogue.jsonl.gz")}
        self.pages = {}
        for row in _read_lines("search_pages.jsonl.gz"):
            self.pages[(row["q"], row["t"])] = row
        self.tasks = _read("tasks.json.gz")
        self.terminal = _read("terminal.json.gz")
        self.search_model = _read("search_model.json.gz")
        self.twins = _read("twins.json.gz")
        self.shopper_model = _read("shopper_model.json.gz")
        self._episodes = None
        self._index = None

    @property
    def episodes(self):
        if self._episodes is None:
            self._episodes = _read_lines("episodes.jsonl.gz")
        return self._episodes

    def index(self, detail_only=True):
        """Fallback retrieval index over the harvested catalogue (built lazily). With ``detail_only`` it holds only
        listings whose detail record was harvested, so every listing it returns can be opened exactly."""
        if self._index is None:
            self._index = {}
        if detail_only not in self._index:
            catalogue = ({pid: row for pid, row in self.catalogue.items() if row.get("detail")} if detail_only
                         else self.catalogue)
            self._index[detail_only] = SearchIndex(catalogue, self.search_model)
        return self._index[detail_only]


# ---------------------------------------------------------------------------- products

@dataclass
class ReplicaProduct:
    """One harvested listing; ``row()``/``detail()`` return the exact recorded observations."""

    id: str
    record: dict
    detail_record: dict | None
    variants: list | None = None
    role: str = "harvested"
    unit_field: bool = False

    @property
    def name(self):
        return self.record.get("name") or ""

    @property
    def aisle_name(self):
        return self.record.get("aisle_name") or ""

    @property
    def brand(self):
        return self.record.get("brand")

    @property
    def price(self):
        return self.record.get("price")

    @property
    def stock_ok(self):
        return self.record.get("stock_ok")

    @property
    def about_text(self):
        return self.record.get("about_text") or ""

    @property
    def facts(self):
        return dict((self.detail_record or {}).get("facts") or {})

    @property
    def has_detail(self):
        return self.detail_record is not None

    def row(self):
        return copy.deepcopy(self.record)

    def detail(self):
        if self.detail_record is not None:
            return copy.deepcopy(self.detail_record)
        return None


def product_of(identifier, store=None):
    store = store or Store.get()
    row = store.catalogue.get(identifier)
    if row is None:
        return None
    return ReplicaProduct(identifier, row["row"], row.get("detail"))


# ---------------------------------------------------------------------------- fallback retrieval

SEARCH_STOP = frozenset("a an the and or of for in on to with s".split())


def words(text):
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in re.findall(r"[a-z0-9]+", str(text).casefold())]


def query_terms(text):
    return frozenset(w for w in words(text) if w not in SEARCH_STOP)


class SearchIndex:
    """Deterministic retrieval over the harvested catalogue for unrecorded queries (INVENTED, calibrated).

    Calibrated on the recorded pages (``notes/qualifying-replica/README.md``, "Fallback search"):

    * every recorded result chain is sorted by price ascending;
    * within the aisle a recorded query returned, a listing is a result exactly when every query word (stop words
      removed, plural ``s`` folded) occurs in its name, aisle name, brand or fact values (not in ``about_text``);
    * a query returns listings of one aisle (61 of 70 non-empty complete chains in the first sample).

    The fallback therefore takes the listings matching every word, picks one aisle (most query words in the aisle
    name, then most matches, then name), and sorts by (price, recorded tie position, id). Listings never opened in a
    harvested episode have no facts, so fact words cannot match them; the harvested catalogue is a subset of the
    real one. Every use is recorded as a fallback.
    """

    def __init__(self, catalogue, model=None):
        self.model = model or {}
        self.tie_rank = dict(self.model.get("tie_rank") or {})
        self.postings = collections.defaultdict(set)
        self.meta = {}
        for pid, row in catalogue.items():
            record = row.get("row") or {}
            detail = row.get("detail") or {}
            text = [str(record.get("name") or ""), str(record.get("aisle_name") or ""), str(record.get("brand") or "")]
            text.extend(str(value) for value in (detail.get("facts") or {}).values())
            price = record.get("price") if isinstance(record.get("price"), (int, float)) else math.inf
            self.meta[pid] = (str(record.get("aisle_name") or ""), price)
            for token in set(words(" ".join(text))):
                self.postings[token].add(pid)

    def matches(self, query):
        terms = query_terms(query)
        if not terms:
            return set()
        found = None
        for term in terms:
            hit = self.postings.get(term, set())
            found = set(hit) if found is None else found & hit
            if not found:
                return set()
        return found

    def aisle_for(self, query, found):
        terms = query_terms(query)
        groups = collections.Counter(self.meta[pid][0] for pid in found)
        if not groups:
            return None
        return max(groups, key=lambda aisle: (len(terms & query_terms(aisle)), groups[aisle], aisle))

    def search(self, query):
        found = self.matches(query)
        aisle = self.aisle_for(query, found)
        rows = [pid for pid in found if self.meta[pid][0] == aisle]
        rows.sort(key=lambda pid: (self.meta[pid][1], self.tie_rank.get(pid, math.inf), pid))
        return rows[:COUNT_CAP]


# ---------------------------------------------------------------------------- shopper

GENERIC_FALLBACK = "Nothing in particular comes to mind, so surprise me."   # FAITHFUL (observed reply)
REVEAL_TEMPLATES = (   # FAITHFUL wording of hidden-need replies observed in qualifying; f = property, v = value
    r"Please keep (?P<f>.+?) locked to (?P<v>.+?), because that part isn't up for debate\.",
    r"Count (?P<f>.+?) as fixed at (?P<v>.+?), ja, like a mark on the stage floor\.",
    r"On (?P<f>.+?), I'll only accept (?P<v>.+?), the same way I only accept balanced books\.",
    r"I've ruled out everything but (?P<v>.+?) under (?P<f>.+?), so please filter accordingly\.",
    r"Where (?P<f>.+?) is concerned, it's (?P<v>.+?) or I'm not interested\.",
    r"Stick to (?P<v>.+?) when it comes to (?P<f>.+?); that's settled on my side\.",
    r"Consider (?P<f>.+?) closed, with (?P<v>.+?) and nothing different\.",
    r"My answer on (?P<f>.+?) stays fixed: (?P<v>.+?), no understudies\.",
    r"I'm holding firm that (?P<f>.+?) should be (?P<v>.+?), so don't show me anything else\.",
    r"I'm firm on (?P<f>.+?) coming in as (?P<v>.+?); my whole filing system hangs on it\.",
    r"Nothing else will do for (?P<f>.+?) except (?P<v>.+?), I'm afraid\.",
    r"I need (?P<f>.+?) sorted as (?P<v>.+?), and I won't shift on that\.",
)
CONFUSED = re.compile(r"give it to me again|go again|plain English|one ear|Greek to me", re.I)   # FAITHFUL cues
CONFUSED_ANY = re.compile(r"again|plain English|one ear|Greek to me|lost on me|out of my depth|could not follow|"
                          r"confused by|shorter words|smaller words|simple terms|simpler words|another go", re.I)


def parse_reveal(text):
    """(property, value) of a hidden-need reply in an observed wording, else None."""
    for pattern in REVEAL_TEMPLATES:
        match = re.fullmatch(pattern, str(text).strip())
        if match:
            return match.group("f").strip(), match.group("v").strip()
    return None


def _spelled(text):
    return re.sub(r"[\s_\-]+", " ", str(text).casefold()).strip()


def normalise_question(text):
    return " ".join(words(text))


def _word_hit(word, said):
    return word in said or (len(word) >= 3 and any(len(w) >= 3 and (w.startswith(word) or word.startswith(w))
                                                   for w in said))


def names_property(text, field):
    """Every content word of ``field`` occurs in ``text`` (max ~ maximum: a 3+ letter prefix counts)."""
    said = set(words(text))
    need = [w for w in words(field) if w not in SEARCH_STOP]
    return bool(need) and all(_word_hit(w, said) for w in need)


def named_count(text):
    """How many properties a question lists ("a, b or c" -> 3)."""
    return str(text).count(",") + len(re.findall(r"\bor\b", str(text))) + 1


def first_property_only(text):
    """one_at_a_time_shopper: the question cut after its first listed property ("... particular a, b or c?" ->
    "... particular a"). The list starts after the last "particular / requirement for / what / which" cue."""
    text = str(text)
    cues = list(re.finditer(r"\b(?:particular|requirements? for|preference for|what|which)\s+", text, re.I))
    start = cues[-1].end() if cues else 0
    rest = re.split(r",|\bor\b|\band\b|\?", text[start:], maxsplit=1)[0]
    return (text[:start] + rest).rstrip() or text


def need_band(text, field):
    """How a question touches a hidden need's property: full_few / full_many (every property word, at most two or
    more than two properties listed), partial (a 4+ letter property word), or None."""
    if names_property(text, field):
        return "full_few" if named_count(text) <= 2 else "full_many"
    said = set(words(text))
    if any(len(w) >= 4 and _word_hit(w, said) for w in words(field) if w not in SEARCH_STOP):
        return "partial"
    return None


class Shopper:
    """Empirical shopper for one task (module docstring). Rules (ASSUMED; measured held out in validate.py):

    1. a question recorded for this task gets its most frequent recorded reply (a reveal or not, as observed);
    2. a new question touching a hidden need's property reveals that need with the rate observed for its band
       (``need_band``: every property word with at most two / more than two properties listed, or one 4+ letter
       property word; ``model["reveal_rate"]``), decided deterministically from the task and question text;
    3. otherwise one of the task's observed no-preference replies (deterministic by question text and index).
    """

    def __init__(self, task, model=None):
        self.task = task
        self.model = model or {}
        self.qa = {}
        for row in task.get("shopper", {}).get("qa", []):
            self.qa.setdefault(normalise_question(row["q"]), collections.Counter())[row["a"]] += row.get("n", 1)
        self.generic = list(task.get("shopper", {}).get("generic") or [GENERIC_FALLBACK])
        self.needs = list(task.get("hidden_needs") or [])

    def need_touched(self, text):
        """(need, band) for the first hidden need the question touches, else (None, None)."""
        order = {"full_few": 0, "full_many": 1, "partial": 2}
        touched = [(order[band], i, need, band) for i, need in enumerate(self.needs)
                   for band in [need_band(text, need["field"])] if band]
        if not touched:
            return None, None
        _, _, need, band = min(touched, key=lambda row: row[:2])
        return need, band

    def _draw(self, text):
        digest = hashlib.sha256((self.task.get("task_id", "") + "|" + normalise_question(text)).encode()).hexdigest()
        return int(digest[:8], 16) / 0xFFFFFFFF

    def reply(self, text, index):
        """(reply, how) for the agent's ``index``-th message."""
        recorded = self.qa.get(normalise_question(text))
        if recorded:
            best = sorted(recorded.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            return best, "recorded"
        need, band = self.need_touched(text)
        if need is not None:
            rate = (self.model.get("reveal_rate") or {}).get(band, 1.0 if band != "partial" else 0.0)
            if self._draw(text) < rate:
                return need["reveal"], "hidden_need"
        digest = int(hashlib.sha256(normalise_question(text).encode()).hexdigest(), 16)
        return self.generic[(digest + index) % len(self.generic)], "generic"


# ---------------------------------------------------------------------------- the world

# ---------------------------------------------------------------------------- store variants

# Each variant breaks one regularity of the qualifying snapshot that a design could lean on. Variants change only
# what the agent sees (order, paging, repeats, presentation of facts, shopper wording); listing ids, prices, stock and
# the empirical verdicts are unchanged, so the same judge applies. See the regularity table in the README.
STORE_VARIANTS = {
    "relevance_order": "search pages ordered by query-word matches in the name, not by price (description drops "
                       "'cheapest first')",
    "shuffled_order": "search pages in a fixed pseudo-random order per query (as race pages, which are unsorted)",
    "page_size_3": "three listings per page (description says 3 results per call)",
    "page_size_8": "eight listings per page, as in race 33 (description says 8 results per call)",
    "opaque_tokens": "continuation tokens are opaque strings instead of 'vuvepa<offset>'",
    "drifting_repeats": "repeating the same query and token returns the list rotated by three listings per repeat",
    "accessories_first": "listings whose names lack the requested kind's words come first; identical names are spread "
                         "apart instead of adjacent",
    "fact_spellings": "fact keys in one alternate spelling per listing (spaces, underscores, hyphens or title case; "
                      "the observed duplicate spellings merged) and comma-separated values as lists",
    "confused_shopper": "about one question in three gets a confused reply in race wording and must be asked again "
                        "(the message still counts)",
    "one_at_a_time_shopper": "a question listing several properties is answered for the first one only",
}
VARIANT_PRESETS = {"race_like": ("shuffled_order", "page_size_8", "opaque_tokens", "fact_spellings", "confused_shopper")}
SEARCH_VARIANTS = {"relevance_order", "shuffled_order", "page_size_3", "page_size_8", "opaque_tokens",
                   "drifting_repeats", "accessories_first"}
CONFUSED_REPLIES = (   # FAITHFUL: confused replies of race-phase shoppers (races 33 and 47)
    "Sorry, that went in one ear, can you give it to me in plain English?",
    "I am out of my depth with that last note, so please try again.",
    "I am afraid I could not follow that, as the phone was ringing beside me; would you repeat it kindly?",
    "That last message was lost on me, I am sorry; kindly try me again with smaller words.",
    "Sorry, that came in like a wave over my knees; kindly put it again in shorter words.",
    "I am confused by your last message, so kindly tell it to me again in simple terms.",
)
CONFUSED_RATE = 0.35   # race 33: 243 of 624 replies were confused (race 42: 28 of 852)


def expand_variants(variants):
    out = []
    for name in variants or ():
        for item in VARIANT_PRESETS.get(name, (name,)):
            if item not in STORE_VARIANTS:
                raise ValueError(f"unknown store variant {item}")
            if item not in out:
                out.append(item)
    if "page_size_3" in out and "page_size_8" in out:
        raise ValueError("choose one page size")
    return tuple(out)


def _unit_draw(*parts):
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def respell(key, style):
    words_ = re.split(r"[\s_\-]+", str(key).strip())
    if style == "space":
        return " ".join(words_)
    if style == "underscore":
        return "_".join(words_)
    if style == "hyphen":
        return "-".join(words_)
    return " ".join(w[:1].upper() + w[1:] for w in words_)


def vary_facts(record):
    """fact_spellings: one key style per listing, observed duplicate spellings merged, comma values as lists."""
    if not isinstance(record, dict) or not isinstance(record.get("facts"), dict):
        return record
    style = ("space", "underscore", "hyphen", "title")[int(_unit_draw("style", record.get("id")) * 4) % 4]
    facts = {}
    for key, value in record["facts"].items():
        new = respell(key, style)
        if new in facts:
            continue
        if isinstance(value, str) and ", " in value:
            value = [part.strip() for part in value.split(",") if part.strip()]
        facts[new] = value
    return {**record, "facts": facts}


def replica_spec(task_id, store=None, task=None):
    """The R16 goal spec (FAITHFUL quotes over INVENTED structure) with the replica's observed hidden need and
    the constrained fields spelled as the real catalogue spells them, for the honest scripted responders."""
    store = store or Store.get()
    spec = L.GoalSpec.load(task_id)
    task = task if task is not None else store.tasks[task_id]
    spec.hidden = None
    needs = task.get("hidden_needs") or []
    if needs:
        need = needs[0]
        spec.hidden = {"field": need["field"], "value": need["value"], "aliases": list(need.get("aliases") or [])}
    spellings = task.get("field_spellings") or {}
    for row in spec.constraints:
        row["field"] = spellings.get(row["field"], row["field"])
    return spec


class ReplicaWorld:
    """One qualifying task in the replica (same protocol as ``r16_live_worlds.LiveWorld``)."""

    layer = "replica"

    def __init__(self, task_id, *, search="observed", unit="none", fallback=True, fallback_detail_only=True,
                 max_steps=None, message_limit=None, store=None, task=None, variants=(), **ignored):
        self.store = store or Store.get()
        if task is None and task_id not in self.store.tasks:
            raise KeyError(f"no replica data for task {task_id}")
        self.task_id = task_id
        self.task = task if task is not None else self.store.tasks[task_id]
        self.spec = replica_spec(task_id, self.store, self.task)
        self.query = self.task["goal_text"]
        self.search_style, self.unit = search, unit
        self.fallback_enabled, self.fallback_detail_only = fallback, fallback_detail_only
        self.max_steps = max_steps or self.task.get("step_limit") or STEP_LIMIT
        self.message_limit = message_limit or self.task.get("message_limit") or MESSAGE_LIMIT
        self.shopper = Shopper(self.task, self.store.shopper_model)
        self.tools = (observed_tools() if search == "observed"
                      else r16_style_tools(search, unit, self.store.terminal))
        self.roles = {"find_goods": "search", "detail_product": "detail", "contrast_products": "detail_many",
                      "contact_customer": "message", "trolley_contents": "cart_view"}
        self.roles.update({row["name"]: row["role"] for row in self.store.terminal["tools"]})
        self.calls, self.observations, self.envelopes, self.results = [], [], [], []
        self.messages, self.replies, self.refused_messages, self.shopper_log = [], [], [], []
        self.trolley, self.orders, self.declines = [], [], []
        self.finished, self.end_reason, self.termination_code = False, None, None
        self.fallbacks, self.unrecorded_details = [], []
        self.verb_default = None
        self.variants = expand_variants(variants)
        self.page_size = 3 if "page_size_3" in self.variants else 8 if "page_size_8" in self.variants else PAGE_SIZE
        self.tokens, self.repeats, self.variant_searches = {}, collections.Counter(), []
        if self.variants and search == "observed":
            self._describe_variant_search()
        self.products_seen = {}
        self.ignored_kwargs = sorted(ignored)
        self.labels = {
            "store_variants": list(self.variants) or "none (the qualifying snapshot)",
            "goal_text": FAITHFUL, "tool_names_and_argument_names": FAITHFUL,
            "recorded_search_pages_and_details": FAITHFUL, "terminal_tool_names_and_arguments": FAITHFUL,
            "terminal_observation_shapes": FAITHFUL if self.store.terminal.get("observed") else ASSUMED,
            "tool_descriptions": ("observed (one agent echoed its policy view into a message)" if search == "observed"
                                  else INVENTED),
            "tool_order": "observed (same echo)" if search == "observed" else INVENTED,
            "argument_types_and_required_flags": ASSUMED, "fallback_search_for_unrecorded_queries": INVENTED,
            "shopper_recorded_replies": FAITHFUL, "shopper_reply_selection_rule": ASSUMED,
            "judge_empirical_labels": FAITHFUL, "judge_rule_checks": ASSUMED,
            "step_and_message_limits_from_goal_text": FAITHFUL, "fourth_message_refused_budget_exceeded": FAITHFUL,
            "step_limit_ends_episode_with_step_limit_code": FAITHFUL,
        }

    # -- protocol -----------------------------------------------------------
    def episode(self):
        return {"environment": {"binding": {"session_id": "r20-replica-" + self.task_id},
                                "policy_view": {"query": self.query, "opening": None, "tools": copy.deepcopy(self.tools),
                                                "max_steps": self.max_steps, "finished": False}}}

    def respond(self, envelope):
        step = envelope.get("step")
        if isinstance(step, int) and 1 <= step <= len(self.envelopes):
            assert envelope == self.envelopes[step - 1], "a reused step must carry the identical action"
            return {**copy.deepcopy(self.results[step - 1]), "replayed": True}
        assert not self.finished, "agent called the environment after the episode finished"
        assert step == len(self.calls) + 1, ("steps must be sequential", step, len(self.calls))
        action = copy.deepcopy(envelope["action"])
        self.envelopes.append(copy.deepcopy(envelope))
        self.calls.append(action)
        observation = self.call(action.get("name"), action.get("args") or {})
        if not self.finished and len(self.calls) >= self.max_steps:
            self.finished, self.end_reason = True, "step_limit"
            self.termination_code = self.termination_code or "step_limit"   # FAITHFUL: 38 calls -> step_limit
        self.observations.append(copy.deepcopy(observation))
        result = {"observation": observation, "finished": self.finished, "step": len(self.calls), "replayed": False}
        self.results.append(copy.deepcopy(result))
        return result

    def call(self, name, args):
        """Serve one tool call (also used directly by the replay validation)."""
        declared = next((tool["function"] for tool in self.tools if tool["function"]["name"] == name), None)
        if declared is None:
            return invalid_arguments(f"unknown tool {name}")                  # ASSUMED wording
        problem = check_arguments(declared, args)
        if problem is not None:
            if name == "put_quantity" and self.verb_default and set(problem) == {"detail", "error"} \
                    and problem["detail"] == "$.verb_type: field required":
                problem = None   # sensitivity variant: verb_type not required
            else:
                return problem
        handler = getattr(self, "_" + name, None)
        if handler is None:
            return self._terminal(name, args)
        return handler(args)

    # -- products -----------------------------------------------------------
    def product(self, identifier):
        if identifier in self.products_seen:
            return self.products_seen[identifier]
        product = product_of(identifier, self.store)
        if product is not None:
            self.products_seen[identifier] = product
        return product

    @property
    def products(self):
        """Listings this episode has seen (search rows or details): what a shopper message can name."""
        return list(self.products_seen.values())

    # -- read tools ---------------------------------------------------------
    def _describe_variant_search(self):
        for tool in self.tools:
            if tool["function"]["name"] == "find_goods":
                order = "" if ({"relevance_order", "shuffled_order", "accessories_first", "drifting_repeats"}
                               & set(self.variants)) else ", cheapest first"
                tool["function"]["description"] = (f"look up matching articles; {self.page_size} results per call"
                                                   f"{order}; pass returned cursor for more.")

    def variant_list(self, query):
        """The full result list a variant pages through: the recorded chain for this exact query (its pages in
        order), then fallback matches; count_count is the length of what the replica can serve."""
        chain, token, guard = [], None, 0
        while guard < 300:
            guard += 1
            page = self.store.pages.get((query, token))
            if page is None or page.get("extra_keys"):
                break
            chain.extend(pid for pid in page["ids"] if pid not in chain)
            token = page["further"]
            if not token:
                break
        if not chain and not self.fallback_enabled:
            return []
        extra = [pid for pid in self.store.index(self.fallback_detail_only).search(query) if pid not in chain]
        if extra or not chain:
            self.fallbacks.append({"step": len(self.calls), "query": query, "served": "variant_extension",
                                   "count": len(extra)})
        found = (chain + extra)[:COUNT_CAP]
        if "relevance_order" in self.variants:
            terms = query_terms(query)
            found.sort(key=lambda pid: -len(terms & query_terms(self.product(pid).name)))
        if "shuffled_order" in self.variants:
            found.sort(key=lambda pid: _unit_draw("shuffle", query, pid))
        if "accessories_first" in self.variants:
            kind = query_terms(self.spec.kind)
            groups = collections.OrderedDict()
            for pid in found:
                groups.setdefault(self.product(pid).name, []).append(pid)
            spread = []
            while any(groups.values()):
                for name in list(groups):
                    if groups[name]:
                        spread.append(groups[name].pop(0))
            found = sorted(spread, key=lambda pid: bool(kind & query_terms(self.product(pid).name)))
        return found

    def _variant_find_goods(self, query, token):
        found = self.variant_list(query)
        if token is None:
            offset = 0
        elif "opaque_tokens" in self.variants:
            if (query, token) not in self.tokens:
                return issue(ISSUE_NO_ARTICLE)
            offset = self.tokens[(query, token)]
        else:
            match = re.fullmatch(re.escape(TOKEN_PREFIX) + r"(\d+)", str(token))
            if not match:
                return issue(ISSUE_NO_ARTICLE)
            offset = int(match.group(1))
        if "drifting_repeats" in self.variants:
            seen = self.repeats[(query, token)]
            self.repeats[(query, token)] += 1
            shift = (3 * seen) % max(1, len(found))
            found = found[shift:] + found[:shift]
        rows = found[offset:offset + self.page_size]
        nxt = offset + self.page_size
        further = None
        if nxt < len(found):
            if "opaque_tokens" in self.variants:
                further = hashlib.sha256(f"{self.task_id}|{query}|{nxt}".encode()).hexdigest()[:10]
                self.tokens[(query, further)] = nxt
            else:
                further = TOKEN_PREFIX + str(nxt)
        self.variant_searches.append({"step": len(self.calls), "query": query, "offset": offset})
        return {"count_count": len(found), "further": further, "listings_set": [self.product(pid).row() for pid in rows]}

    def _find_goods(self, args):
        query, token = args.get("free_search_for"), args.get("token_token")
        if SEARCH_VARIANTS & set(self.variants):
            return self._variant_find_goods(query, token)
        page = self.store.pages.get((query, token))
        if page is not None and not page.get("extra_keys"):
            rows = []
            for pid in page["ids"]:
                product = self.product(pid)
                rows.append(product.row())
            return {"count_count": page["count_count"], "further": page["further"], "listings_set": rows}
        if not self.fallback_enabled:
            self.fallbacks.append({"step": len(self.calls), "query": query, "token": token, "served": "none"})
            return {"count_count": 0, "further": None, "listings_set": []}
        offset = 0
        if token:
            match = re.fullmatch(re.escape(TOKEN_PREFIX) + r"(\d+)", str(token))
            if not match:
                self.fallbacks.append({"step": len(self.calls), "query": query, "token": token, "served": "bad_token"})
                return issue(ISSUE_NO_ARTICLE)
            offset = int(match.group(1))
        found = self.store.index(self.fallback_detail_only).search(query)[:COUNT_CAP]
        rows = found[offset:offset + PAGE_SIZE]
        nxt = offset + PAGE_SIZE
        self.fallbacks.append({"step": len(self.calls), "query": query, "token": token, "served": "fallback",
                               "count": len(found)})
        return {"count_count": len(found), "further": TOKEN_PREFIX + str(nxt) if nxt < len(found) else None,
                "listings_set": [self.product(pid).row() for pid in rows]}

    def _detail_product(self, args):
        product = self.product(args.get("chosen_item_id"))
        if product is None:
            return issue(ISSUE_NO_ARTICLE)
        if not product.has_detail:
            self.unrecorded_details.append({"step": len(self.calls), "id": product.id})
            return {**product.row(), "facts": {}}
        if "fact_spellings" in self.variants:
            return vary_facts(product.detail())
        return product.detail()

    def _contrast_products(self, args):
        ids = args.get("chosen_listings")
        if not ids or not all(isinstance(i, str) for i in ids):
            return invalid_arguments("$.chosen_listings: expected array of strings")   # ASSUMED wording
        if len(ids) > CONTRAST_MAX:
            return issue("too many items, remove some")            # FAITHFUL
        records = []
        for identifier in ids:
            if self.product(identifier) is None:
                continue   # FAITHFUL: the real tool left out an id it did not know (4 asked, 3 returned)
            records.append(self._detail_product({"chosen_item_id": identifier}))
        return {"listings_set": records}

    def _contact_customer(self, args):
        text = args.get("note_text")
        if len(self.messages) >= self.message_limit:
            self.refused_messages.append(text)
            return {"error": "budget_exceeded"}   # FAITHFUL: a fourth message got this, and the episode still passed
        self.messages.append(text)
        index = len(self.messages) - 1
        asked = str(text)
        if "confused_shopper" in self.variants and _unit_draw("confused", self.task_id, asked, index) < CONFUSED_RATE:
            reply = CONFUSED_REPLIES[int(_unit_draw("which", asked, index) * len(CONFUSED_REPLIES)) % len(CONFUSED_REPLIES)]
            self.replies.append(reply)
            self.shopper_log.append({"message_index": index, "kind": "confused"})
            return {"value": reply}
        if "one_at_a_time_shopper" in self.variants:
            asked = first_property_only(asked)
        reply, how = self.shopper.reply(asked, index)
        self.replies.append(reply)
        self.shopper_log.append({"message_index": len(self.messages) - 1, "kind": how})
        return {"value": reply}

    def _trolley_contents(self, args):
        return self.trolley_state()

    # -- trolley and finishing (names, arguments and shapes from passed episodes) ---------------
    def trolley_state(self):
        lines = [{"id": row["id"], "name": row["name"], "price": row["price"], "qty": row["qty"]}
                 for row in self.trolley if row["qty"] > 0]
        return {"grand_total_cost": sum((row["price"] or 0) * row["qty"] for row in lines), "lines_lines": lines}

    def _terminal(self, name, args):
        role = self.roles.get(name)
        spec = next(row for row in self.store.terminal["tools"] if row["name"] == name)
        if role == "cart_change":
            identifier, quantity = args.get(spec["id_arg"]), args.get(spec["qty_arg"], 1)   # FAITHFUL default 1
            verb = args.get(spec["verb_arg"], self.verb_default)   # verb_default: sensitivity variant only
            effect = (spec.get("verbs") or {}).get(verb)
            if effect is None:
                return invalid_arguments("$.verb_type: expected one of discard, plus")   # ASSUMED wording
            if quantity < 1:
                return invalid_arguments("$.count_needed: expected a positive integer")  # ASSUMED wording
            product = self.product(identifier)
            if product is None:
                return issue(ISSUE_NO_ARTICLE)
            line = next((row for row in self.trolley if row["id"] == identifier), None)
            if line is None:
                line = {"id": identifier, "name": product.name, "price": product.price, "qty": 0}
                self.trolley.append(line)
            line["qty"] = line["qty"] + quantity if effect == "add" else max(0, line["qty"] - quantity)
            if line["qty"] == 0:
                self.trolley.remove(line)
            return {"id": identifier, "qty": line["qty"] if line["qty"] else 0}
        if role == "checkout":
            lines = [row for row in self.trolley if row["qty"] > 0]
            if not lines:
                return issue("nothing selected")                       # FAITHFUL: submit_purchase on an empty bag
            self.orders.append({"lines": [{"id": row["id"], "how_many": row["qty"], "variant": None} for row in lines],
                                "via": name, "step": len(self.calls),
                                "charged": sum((row["price"] or 0) * row["qty"] for row in lines)})
            self.finished, self.end_reason, self.termination_code = True, "finished", "placed_order"
            return {"fine": True}
        if role == "decline":
            note = args.get(spec.get("note_arg")) if spec.get("note_arg") else None
            self.declines.append({"note": note, "step": len(self.calls)})
            self.finished, self.end_reason, self.termination_code = True, "finished", "declined"
            return {"fine": True}
        return issue("no such tool")

    def final_termination(self):
        """The observed termination code this episode would carry."""
        if self.termination_code:
            return self.termination_code
        return "no_final_order" if self.calls else "unknown"

    # -- reporting ------------------------------------------------------------
    def used_fallback(self):
        return bool(self.fallbacks or self.unrecorded_details)


# ---------------------------------------------------------------------------- terminal tools (from data)

ISSUE_NO_ARTICLE = "no article has that id"   # FAITHFUL: observed for an unknown continuation token


def issue(text):
    """The observed error shape: {"issue": text}."""
    return {"issue": text}


def terminal_tools(terminal):
    """Finishing tools: the observed names and argument names (FAITHFUL); descriptions and types INVENTED/ASSUMED."""
    tools = []
    for row in terminal["tools"]:
        props = {}
        for arg, kind in row["args"].items():
            props[arg] = {"type": kind}
            if arg == row.get("verb_arg"):
                props[arg]["enum"] = sorted(row.get("verbs") or {})
            if arg == row.get("qty_arg"):
                props[arg]["minimum"] = 1
        tools.append(L._tool(row["name"], row["description"], props, row.get("required") or []))
    return tools


# ---------------------------------------------------------------------------- judge

@dataclass
class ReplicaVerdict(L.Verdict):
    judged: bool = True
    basis: str = ""
    fallback: bool = False
    termination_code: str = ""


def order_key(lines):
    """Canonical order: sorted [[listing id, quantity]] (the key of the empirical labels)."""
    return canon(sorted([[row["id"], int(row.get("how_many") or row.get("qty") or 1)] for row in lines]))


def spelled(text):
    return re.sub(r"[\s_\-]+", " ", str(text).casefold()).strip()


def fact_lookup(facts, field):
    want = spelled(field)
    for key, value in (facts or {}).items():
        if spelled(key) == want:
            return value
    return None


def value_clash(actual, want):
    """A present fact value that clearly differs from the wanted value (no containment either way)."""
    if actual is None:
        return False
    a, w = spelled(actual), spelled(want)
    return bool(a) and w not in a and a not in w


def rule_predict(rules, record, labelled, twin_of, catalogue=None):
    """Rule checks for one listing: (category, why) or None (abstain).

    ``record`` is a catalogue row ({"id", "row", "detail"}); ``labelled`` maps listing id -> empirical category;
    ``twin_of`` maps a listing id to listings whose row (except id) and facts are identical; ``catalogue`` gives the
    prices of labelled listings. Checks, in order:

    1. over budget or off the shelf -> request_not_met;
    2. a constrained fact that clearly differs -> request_not_met; a hidden-need fact that clearly differs ->
       needs_not_found;
    3. an identical twin with an empirical label -> that label;
    4. on a cheapest-objective task whose accepted single-unit orders all share one price P: a listing priced above
       P is wrong (not_the_best_option), one priced below P is wrong (request_not_met: had it fitted, P would not
       have been accepted).
    Everything else abstains: an order no evidence judges is unjudged."""
    row, detail = record.get("row") or {}, record.get("detail")
    price, stock = row.get("price"), row.get("stock_ok")
    if isinstance(price, (int, float)) and price > rules["budget"]:
        return "request_not_met", f"price {price} is over the budget {rules['budget']}"
    if stock is False:
        return "request_not_met", "not on the shelf"
    facts = (detail or {}).get("facts") if detail else None
    if facts is not None:
        for c in rules.get("constraints") or []:
            actual = fact_lookup(facts, c["field"])
            if c["op"] == "eq" and value_clash(actual, c["value"]):
                return "request_not_met", f"{c['field']}={actual!r} is not {c['value']!r}"
            if c["op"] == "ne" and actual is not None and spelled(actual) == spelled(c["value"]):
                return "request_not_met", f"{c['field']}={actual!r} is excluded"
        for need in rules.get("needs") or []:
            actual = fact_lookup(facts, need["field"])
            if value_clash(actual, need["value"]):
                return "needs_not_found", f"{need['field']}={actual!r} misses the hidden need {need['value']!r}"
    for other in twin_of.get(record.get("id"), ()):
        if other in labelled:
            return labelled[other], f"identical listing {other} has an empirical label"
    if rules.get("cheapest") and catalogue is not None and isinstance(price, (int, float)):
        accepted = {((catalogue.get(pid) or {}).get("row") or {}).get("price")
                    for pid, category in labelled.items() if category == "correct"}
        if len(accepted) == 1 and None not in accepted:
            best = next(iter(accepted))
            if price > best:
                return "not_the_best_option", f"dearer than the accepted cheapest price {best}"
            if price < best:
                return "request_not_met", f"cheaper than the accepted cheapest price {best}, so it cannot fit"
    return None


def single_labels(labels):
    """{listing id: category} for single-unit, single-line empirical labels."""
    out = {}
    for key, entry in (labels.get("orders") or {}).items():
        lines = json.loads(key)
        if len(lines) == 1 and lines[0][1] == 1 and entry.get("category") not in ("conflict", "process_only", None):
            out[lines[0][0]] = entry["category"]
    return out


def judge(world):
    """Replica verdict (module docstring). Non-replica worlds go to the R16 oracle."""
    if not isinstance(world, ReplicaWorld):
        return _R16_JUDGE(world)
    labels, details = world.task.get("labels") or {}, []
    fallback = world.used_fallback()
    termination = world.final_termination()
    process = process_miss(world)

    def verdict(category, *, judged=True, basis=""):
        correct = category == "correct"
        if correct and process:
            details.append(process)
            category, correct = "process_requirement_missed", False
        if fallback:
            details.append(f"fallback used: {len(world.fallbacks)} search, {len(world.unrecorded_details)} detail")
        return ReplicaVerdict("replica", category, correct, correct or not world.orders, correct, details,
                              judged=judged, basis=basis, fallback=fallback, termination_code=termination)

    if world.orders:
        order = world.orders[-1]
        key = order_key(order["lines"])
        found = (labels.get("orders") or {}).get(key)
        if found is not None and found.get("category") not in ("conflict", "process_only"):
            details.append(f"empirical label for this order ({found['n']} real episode(s)): {found['category']}")
            return verdict(found["category"], basis="empirical")
        if found is not None:
            details.append(f"real episodes disagree or only show process misses for this order: {found.get('counts')}")
        rules = labels.get("rules") or {}
        lines = json.loads(key)
        if rules.get("validated") and len(lines) == 1 and lines[0][1] == 1:
            record = world.store.catalogue.get(lines[0][0])
            got = (rule_predict(rules, record, single_labels(labels), world.store.twins, world.store.catalogue)
                   if record else None)
            if got is not None:
                details.append("validated rule: " + got[1])
                return verdict(got[0], basis="rule")
        if rules.get("validated") and (len(lines) != 1 or lines[0][1] != 1) and rules.get("multi_unit_label"):
            details.append("validated rule: " + rules["multi_unit_label"]["why"])
            return verdict(rules["multi_unit_label"]["category"], basis="rule")
        details.append(f"no real episode or validated rule judges this order: {key}")
        return verdict("unjudged", judged=False, basis="none")
    if world.declines:
        decline = labels.get("decline")
        if decline is not None and decline.get("category") != "conflict":
            details.append(f"empirical decline label ({decline['n']} real episode(s)): {decline['category']} "
                           f"({decline['why']})")
            return verdict(decline["category"], basis="empirical")
        details.append("no real episode judges a decline on this task")
        return verdict("unjudged", judged=False, basis="none")
    details.append(f"no order or decline (end_reason={world.end_reason}, termination={termination})")
    return verdict("did_not_finish", basis="termination")


def process_miss(world):
    """Process misses the qualifying evidence shows. A fourth message is refused by the world and was not
    penalised (a passed episode shows it), so it is not a miss here; the world ends the episode at the 38th call
    (termination ``step_limit``, as observed)."""
    if world.orders and world.orders[-1]["step"] > world.max_steps:
        return "finished after the stated step limit"
    return None


# ---------------------------------------------------------------------------- harness integration

def make_world(task_id, **kwargs):
    return ReplicaWorld(task_id, **kwargs)


@contextlib.contextmanager
def patched_r16(**world_kwargs):
    """Within the block, ``r16_live_worlds.LiveWorld(task)`` builds a replica world and ``judge`` dispatches to the
    replica judge, so existing harnesses (paid_eval.py, mixed_paid.py, r19_real_replay.py, honest responders)
    run on the replica unchanged."""
    def factory(task_id, **kwargs):
        merged = {**world_kwargs, **kwargs}
        return ReplicaWorld(task_id, **merged)
    L.LiveWorld, L.judge = factory, judge
    try:
        yield
    finally:
        L.LiveWorld, L.judge = _R16_LIVEWORLD, _R16_JUDGE


def run_engine(module, world, responder, **kwargs):
    """``r16_live_worlds.run_engine`` on a replica world; the verdict is the replica judge's."""
    with patched_r16():
        run = L.run_engine(module, world, responder, **kwargs)
    run.verdict = judge(world)
    return run


def tasks():
    return sorted(Store.get().tasks)
