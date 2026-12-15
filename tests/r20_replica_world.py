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
import os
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


RENAMED_DESCRIPTIONS = {   # INVENTED in the style of ORO's practice-world tools.json, keeping the qualifying meaning
    "find_goods": "Search articles by words. Returns matching articles, {size} per page{order}, with {count} (how many "
                  "match) and {next} (the next page number, or null); pass that page number for more.",
    "detail_product": "Return a single article in full, with its {facts}.",
    "contrast_products": "Return up to 4 articles side by side, in full.",
    "contact_customer": "Pose a question to the shopper; the reply comes back as value.",
    "put_quantity": "Set how many units of one article the cart holds (0 takes it out). Returns the whole cart and its "
                    "total.",
    "submit_purchase": "Check out the cart as a purchase. Final: the chat accepts no more actions after this.",
    "decline": "Close out with no purchase. Final: the chat accepts no more actions after this.",
    "finish": "Finish the task. KindType commit checks out the cart as a purchase; no_order closes out with no purchase. "
              "Final: the chat accepts no more actions after this.",
    "allowance": "Report the message allowance: messages used so far and messages left.",
}


def renamed_tools(style, canonical_tools):
    """The canonical tools rewritten in a race-48 style (names, arguments, descriptions)."""
    table = RACE48_STYLES[style]
    canonical = {t["function"]["name"]: t["function"] for t in canonical_tools}
    search_desc = canonical["find_goods"]["description"]
    size = re.search(r"(\d+) results per call", search_desc)
    order = ", cheapest first" if "cheapest first" in search_desc else ""
    keys = table["search_keys"]
    tools = []
    for name in ("find_goods", "detail_product", "contrast_products", "contact_customer", "put_quantity",
                 "submit_purchase", "decline", "finish", "allowance"):
        if name not in table:
            continue
        new_name, arg_map = table[name]
        if name == "finish":
            props = {"KindType": {"type": "string", "enum": ["commit", "no_order"]}, "NoteNote": {"type": "string"}}
            required = ["KindType"]
        elif name == "allowance":
            props, required = {}, []
        else:
            source = canonical[name]["parameters"]
            props, required = {}, []
            for arg, schema in source["properties"].items():
                if arg not in arg_map:
                    continue
                new_schema = copy.deepcopy(schema)
                if name == "find_goods" and arg == "token_token":
                    new_schema = {"type": "integer", "minimum": 1}
                if name == "put_quantity" and arg == "count_needed":
                    new_schema = {"type": "integer", "minimum": 0}
                props[arg_map[arg]] = new_schema
            required = [arg_map[a] for a in source.get("required") or [] if a in arg_map]
            if name == "put_quantity":
                required = [arg_map["article"], arg_map["count_needed"]]
        description = RENAMED_DESCRIPTIONS[name].format(size=size.group(1) if size else PAGE_SIZE, order=order,
                                                        count=keys["count_count"], next=keys["further"],
                                                        facts="details" if style == "A" else "traits table")
        tools.append(L._tool(new_name, description, props, required))
    return tools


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


SUBJECT_SHARED = {"type", "size", "speed", "table", "maximum", "minimum", "max", "min", "the", "of", "a", "an", "any",
                  "particular"}
LIST_PATTERNS = (re.compile(r"\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b", re.I),
                 re.compile(r"preference (?:on|for)\s+(.*?)(?:\?|$| for )", re.I),
                 re.compile(r"particular\s+(.*?)(?:\?|$| for |\. )", re.I))


def listed_properties(text):
    """The properties a question lists, in order ("What a, b or c would you like ...?" -> [a, b, c]); [] if none."""
    for pattern in LIST_PATTERNS:
        match = pattern.search(str(text))
        if match and match.group(1).strip():
            parts = [re.sub(r"^(?:a|an|the|any)\s+", "", p.strip(" ,.?").lower())
                     for p in re.split(r",|\bor\b|\band\b|/", match.group(1))]
            return [p for p in parts if p]
    return []


def _subject_words(field):
    return [w for w in words(field) if w not in SUBJECT_SHARED and w not in SEARCH_STOP]


class SubjectShopper(Shopper):
    """subject_shopper: the qualifying shopper's rule (fork_2 v9 plan, I1; measured on the qualifying record).

    1. a question recorded at least ``RECORDED_MIN`` times for this task gets a reply drawn from its recorded replies
       (by count, per question, seed and message index); a question recorded fewer times is answered by the rule,
       because one recorded reply is a single draw of a shopper the rule is fitted to;
    2. a new question is classified to one subject, the first listed property the shopper holds:
       - a held-back property (its name, an alias, or its distinguishing word) gets its reveal; a listed name that
         carries only the distinguishing word (a twin, "pack size" for pack type) reveals at the rate the record
         measures for that name when first, by how many properties the question lists (alone, two, three or more),
         drawn per question;
       - a decoy gets a no-preference reply; decoys are the names the record shows blocking a held-back property
         listed after them, and an unmeasured name is a decoy with the task's measured blocking share, drawn per
         task, name and seed (``REPLICA_SHOPPER_SEED``);
       - any other listed name is passed over;
    3. a question whose list holds no subject gets a no-preference reply.
    """

    def __init__(self, task, model=None, seed=None):
        super().__init__(task, model)
        self.seed = str(os.environ.get("REPLICA_SHOPPER_SEED", "0") if seed is None else seed)
        votes = collections.defaultdict(collections.Counter)
        firsts = collections.defaultdict(collections.Counter)
        for row in task.get("shopper", {}).get("qa", []):
            listed = listed_properties(row["q"])
            if not listed:
                continue
            n = row.get("n", 1)
            for need in self.needs:
                revealed = self._is_reveal(row["a"], need)
                hit = [i for i, name in enumerate(listed) if self._names(name, need) != "none"]
                if not hit:
                    continue
                if hit[0] == 0 and self._names(listed[0], need) == "word":
                    for key in ((need["field"], listed[0], min(len(listed), 3)), (need["field"], listed[0], 0)):
                        firsts[key]["asked"] += n
                        firsts[key]["revealed"] += n * revealed
                if hit[0] > 0 and all(self._held(name) is None for name in listed[:hit[0]]):
                    votes[listed[0]]["pass" if revealed else "block"] += n
        self.decoy_votes = votes
        self.first_rates = {key: c["revealed"] / c["asked"] for key, c in firsts.items() if c["asked"] >= 3}
        blocks = sum(1 for c in votes.values() if c["block"] > c["pass"])
        self.block_share = blocks / len(votes) if votes else 0.5

    @staticmethod
    def _is_reveal(reply, need):
        reveals = set(need.get("reveals") or {}) | {need.get("reveal") or ""}
        return reply in reveals or str(need.get("field", "")).lower() in str(reply).lower()

    @staticmethod
    def _names(name, need):
        """How a listed name names a held-back need: "full" (every content word of the field or an alias),
        "word" (its distinguishing word only), or "none"."""
        said = set(words(name))
        for label in [need.get("field", "")] + list(need.get("aliases") or []):
            content = [w for w in words(label) if w not in SEARCH_STOP]
            if content and all(w in said for w in content):
                return "full"
        key = _subject_words(need.get("field", ""))
        return "word" if key and any(w in said for w in key) else "none"

    def _held(self, name):
        for need in self.needs:
            if self._names(name, need) != "none":
                return need
        return None

    def _decoy(self, name):
        vote = self.decoy_votes.get(name)
        if vote:
            return vote["block"] > vote["pass"]
        return _unit_draw("decoy", self.task.get("task_id", ""), name, self.seed) < self.block_share

    RECORDED_MIN = 3

    def reply(self, text, index):
        recorded = self.qa.get(normalise_question(text))
        if recorded and sum(recorded.values()) >= self.RECORDED_MIN:
            draw = _unit_draw("recorded", self.task.get("task_id", ""), normalise_question(text), self.seed, index)
            total, edge = sum(recorded.values()), 0.0
            for reply, count in sorted(recorded.items(), key=lambda kv: (-kv[1], kv[0])):
                edge += count / total
                if draw < edge:
                    return reply, "recorded"
            return sorted(recorded.items(), key=lambda kv: (-kv[1], kv[0]))[0][0], "recorded"
        digest = int(hashlib.sha256(normalise_question(text).encode()).hexdigest(), 16)
        generic = self.generic[(digest + index) % len(self.generic)]
        for position, name in enumerate(listed_properties(text)):
            need = self._held(name)
            if need is not None:
                if self._names(name, need) == "full":
                    return need["reveal"], "hidden_need"
                width = min(len(listed_properties(text)), 3)
                rate = self.first_rates.get((need["field"], name, width), self.first_rates.get((need["field"], name, 0), 1.0))
                if _unit_draw("word", self.task.get("task_id", ""), name, normalise_question(text), self.seed) < rate:
                    return need["reveal"], "hidden_need"
                return generic, "subject_decoy"
            if self._decoy(name):
                return generic, "subject_decoy"
        return generic, "generic"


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
    "subject_shopper": "a new question is answered for one subject: the first listed property the shopper holds (a "
                       "held-back property or a decoy, measured on the qualifying record); other names are passed over",
}
STORE_VARIANTS.update({
    "text_records": "listings and details serialised as race-48 text records ('k: v | k: v', facts as 'a=b; c=d')",
    "wrapped_observations": "observations nested under random pseudo-word keys at depth 1 or 2, as race 48 nests them",
    "renamed_contract": "tool names, argument names, result keys and descriptions rewritten in one of race 48's two world "
                        "styles; page numbers instead of tokens; a set-quantity cart tool; no cart view, a message "
                        "allowance tool instead; style A has separate order and decline tools, style B one finishing "
                        "tool with a kind argument",
    "pacing_shopper": "the request asks for one question at a time, and a question listing several properties gets a "
                      "pacing reply in race-48 wording instead of an answer (the message still counts)",
})
STORE_VARIANTS.update({   # fork_2 v20 plan, I3: repairs of the basket cells (Wesley's v18 review, F2 and F4); opt-in only
    "list_names": "the pacing check counts the properties a question lists, not the commas and 'or' of the item's own "
                  "name (F4: a race refuses a one-name question with such a name 11% of the time, the replica every time)",
    "pacing_half": "with pacing_shopper, a question listing several properties is refused for pace half the time (drawn "
                   "per task, question, message index and REPLICA_SHOPPER_SEED) and answered otherwise (F4: where a "
                   "world paces, half the pairs are answered)",
    "no_pacing": "removes pacing_shopper from a preset: the request asks nothing about pace and lists are answered "
                 "(F4: 6 of 15 race worlds do not pace)",
    "not_followed": "baskets only: a message whose name the shopper holds nothing on gets a did-not-follow reply in race "
                    "wording instead of a no-preference reply, every time: an upper bound of the race's rate (F4: 89% of "
                    "such one-name questions on tasks of several items; 6% get no preference)",
    "ask_rule": "baskets only: a goal with a held-back point that no message routed to it named fails, whatever was "
                "bought (the race's rule, F4); the verdict reports each goal's points asked, led and heard",
    "tied_budgets": "baskets only: each goal's text is introduced by its item ('For the <item>: ...'), so its amount "
                    "reads as that item's, not the order's (F2)",
    "checkout_events": "the first checkout is refused, every time (an upper bound: races 51-54 refuse 8.5-15.6% of the "
                       "runs that check out, always at the first checkout and once), in race wording, on one ground "
                       "drawn per task and REPLICA_SHOPPER_SEED from the races' message shares (stock 47%, budget 22%, "
                       "drop 16%, price 15%; fork_2 v21 R3). stock: a cart line sells out, and an order holding it is "
                       "not on the shelf; budget down: a new limit of four fifths of the cart's total, and an order above "
                       "it is over budget; budget up: more room, no fault; price: a cart line's price rises by a fifth, "
                       "and an order whose line passes the budget is over it; drop: a requirement no longer matters, "
                       "the verdict is unchanged. A second checkout is not refused, as in the races",
})
STORE_VARIANTS.update({
    "unit_counts": "baskets only: each goal asks for 1, 2 or 3 units, drawn per basket, goal and REPLICA_SHOPPER_SEED in "
                   "the races' shares (75/16/9%, the passed orders of the nine several-line worlds of races 50-54, fork_3's "
                   "request), then capped at the largest count for which a correct listing fits the goal's budget at "
                   "the line's total (unit price x count), so no goal is left without a correct answer; the goal's text "
                   "says 'I need N of them.' (INVENTED wording); the goal's line must hold exactly N units, and its total "
                   "must fit the budget (both ASSUMED)",
    "several_lines": "baskets in the renamed contract only: the cart tool takes a list of lines (one listing id and one "
                     "count each) and replaces the cart with them; an empty list empties it; a repeated id keeps its last "
                     "row; a write naming an unknown id is refused whole, the cart unchanged (ASSUMED from one race trace); "
                     "the answer is drawn per basket and REPLICA_SHOPPER_SEED in the nine race tools' shares 4:2:3: lines "
                     "with counts, lines with the unit price before the count, or a bare success flag (names and keys from "
                     "race samples of races 50-54); no cart view is added",
})
UNIT_COUNT_SHARES = ((1, 3859), (2, 814), (3, 470))   # races 50-54, passed orders' lines (fork_3's ordered_unit_counts.py)
SEVERAL_LINE_TOOLS = {   # FAITHFUL names and keys: race 50 stashToCart (style A), race 53 SetToCart (style B)
    "A": ("stash_to_cart", "fullRows", "item", "lineNumber"),
    "B": ("SetToCart", "BasketLines", "ChosenListingId", "LineNumber"),
}
SEVERAL_LINE_FORMS = (("counts", 4), ("price_first", 2), ("flag", 3))   # the nine race tools (fork_2's check, 4:2:3)
SEVERAL_LINE_FAILURES = {   # FAITHFUL race wordings of a write naming an unknown id
    "counts": {"problem_text": "Product absent from catalog."},   # race 53
    "price_first": {"fault_text": "NO_SUCH_ID"},                   # race 52
    "flag": {"issue_text": "E77"},                                 # race 50
}
CHECKOUT_GROUNDS = (("stock", 1016), ("budget down", 397), ("budget up", 71), ("price", 329), ("drop", 343))   # R3 counts
CHECKOUT_TEXTS = {   # FAITHFUL wordings of races 51-54 (fork_2 v21 R3, out/r3_messages<RACE>.txt); budget figures replaced
    "stock": ("Just so you know, the last of those has been bought, and the page is showing zero left.",
              "That pick is gone, mate, stalled right at the starting line, so we will need a new one.",
              "Sorry to interrupt, but the supplier shows none left of that suggestion, and the delivery truck is not due for ages."),
    "budget down": ("Money's tighter after the rent left my account, so the new limit is {amount} in total.",
                    "Right, new plan on the money side: that's {amount} and not a penny more."),
    "budget up": ("Good news from the household purse: I can spend up to the amount of {amount} now, thanks to a tidy tax refund.",),
    "price": ("Your suggestion has gone up since you named it, a proper googly from the shop.",
              "Small storm warning: the listing for your suggestion has crept upward since we started chatting."),
    "drop": ("No need to worry about {prop} any more, I was being a bit precious about it.",
             "Don't trouble yourself over {prop} any more; I was holding that tighter than a vice for no good reason."),
}
VARIANT_PRESETS = {"race_like": ("shuffled_order", "page_size_8", "opaque_tokens", "fact_spellings", "confused_shopper"),
                   "race48_contract": ("text_records", "wrapped_observations", "renamed_contract", "pacing_shopper")}
CONTRACT_VARIANTS = {"text_records", "wrapped_observations", "renamed_contract"}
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
CONFUSED_REPLIES += (   # FAITHFUL: race 48 (most frequent confused replies; sources in race48_contract.json.gz)
    "That last message flew past me like a transport truck on the highway, so could you try it again in simpler terms?",
    "I read your message with a spatula in hand and understood none of it, so try again, please.",
    "Jargon has me in the ditch, so kindly pull me out with a clearer version.",
    "I am afraid I am stalled at your last message, so please give it another go.",
)
CONFUSED_RATE = 0.35   # race 33: 243 of 624 replies were confused (race 42: 28 of 852)
PACING_REPLIES = (     # FAITHFUL: race 48 replies to questions that listed several properties (sources in the data)
    "Madam, space them out; each query deserves its own answer, like each batsman his own innings.",
    "Ask me singly, please, since I am typing with chalk on my fingers.",
    "I am answering from the sideline, so kindly keep to one query each time.",
    "Kindly ask only one thing at a go; my mind is already juggling the practice roster.",
    "Too many questions are landing together; could we do them in turn?",
)
PACING_REQUEST = " Ask me one thing at a time, please; I answer questions singly."   # INVENTED clause, observed wording
WRAPPER_KEYS = ("pefe", "tido", "tebafu", "kapu", "pikudu", "pufitu")   # FAITHFUL: race-48 wrapper keys

# Race 48's two world styles (FAITHFUL names from the released interactions; descriptions INVENTED in the style of ORO's
# practice world, keeping the qualifying tools' meaning). canonical tool -> (name, {canonical arg: name}).
RACE48_STYLES = {
    "A": {   # world w-3cf4caadefab
        "find_goods": ("locate_listings", {"free_search_for": "search_for_string", "token_token": "result_results_page"}),
        "detail_product": ("open", {"chosen_item_id": "which_listing_id"}),
        "contrast_products": ("line_up_options", {"chosen_listings": "target_skus"}),
        "contact_customer": ("ask_buyer", {"note_text": "words"}),
        "put_quantity": ("stash_to_cart", {"article": "listing_number", "count_needed": "number_wanted"}),
        "submit_purchase": ("order_item", {}),
        "decline": ("pass_request", {}),
        "allowance": ("balance_report", {}),
        "search_keys": {"listings_set": "entries", "further": "onward_key", "count_count": "tally"},
        "cart_keys": ("bag_items", {"id": "sku_code", "name": "title", "price": "price", "qty": "line_pieces"}, "subtotal"),
        "finish_ok": {"fine_flag": True},
        "allowance_keys": ("allowance_so_far", "points_spare"),
        "record": ("sku_code", "title", "product_marque", "price", "in_stock", "product_department", "details",
                   "shop_comments", "description"),
        "search_record": ("sku_code", "title", "product_marque", "price", "in_stock", "product_department", "description"),
    },
    "B": {   # world w-a0fda4381e47
        "find_goods": ("LookupItems", {"free_search_for": "Words", "token_token": "PagenoNum"}),
        "detail_product": ("ReadOffer", {"chosen_item_id": "Item"}),
        "contrast_products": ("MatchUpOptions", {"chosen_listings": "Skus"}),
        "contact_customer": ("MessageUser", {"note_text": "MessageText"}),
        "put_quantity": ("SetToCart", {"article": "ChosenListingId", "count_needed": "AmountTotal"}),
        "finish": ("ConcludeTask", {"kind": "KindType", "note": "NoteNote"}),
        "allowance": ("StatusNow", {}),
        "search_keys": {"listings_set": "matches", "further": "result_next_token", "count_count": "result_count"},
        "cart_keys": ("trolley_items", {"id": "product_id", "name": "item_label", "price": "list_price", "qty": "amount"},
                      "order_cart_total"),
        "finish_ok": {"was_fine": True},
        "allowance_keys": ("allowance_unspent", "points_spent"),
        "record": ("product_id", "item_label", "item_comments", "manufacturer_name", "list_price", "in_stock",
                   "group_name", "traits_table", "narrative"),
        "search_record": ("product_id", "item_label", "manufacturer_name", "list_price", "in_stock", "group_name",
                          "narrative"),
    },
}
QUALIFYING_RECORD = ("id", "name", "brand", "price", "stock_ok", "aisle_name", "facts", "about_text")   # text order
RECORD_SOURCES = {   # canonical record field -> race-48 field (style A, style B)
    "id": ("sku_code", "product_id"), "name": ("title", "item_label"), "brand": ("product_marque", "manufacturer_name"),
    "price": ("price", "list_price"), "stock_ok": ("in_stock", "in_stock"),
    "aisle_name": ("product_department", "group_name"), "facts": ("details", "traits_table"),
    "about_text": ("description", "narrative"),
}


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
    if "no_pacing" in out:
        out = [item for item in out if item != "pacing_shopper"]
    return tuple(out)


def _text_value(value):
    if isinstance(value, bool) or value is None:
        return str(value)
    return str(value)


def facts_text(facts):
    """FAITHFUL race-48 detail format: 'a=b; c=d' with keys in sorted order."""
    return "; ".join(f"{key}={value}" for key, value in sorted((facts or {}).items()))


def present_record(record, style, detail, as_text):
    """One listing record in the world's contract: canonical keys or a race-48 style's keys, as a dict or as the
    observed 'k: v | k: v' text record. Truth (id, price, stock, category, facts) is unchanged."""
    record = dict(record)
    if style is None:
        order = [k for k in QUALIFYING_RECORD if k in record or (k == "facts" and detail)]
        pairs = [(k, facts_text(record.get("facts")) if k == "facts" else record.get(k)) for k in order]
    else:
        at = 0 if style == "A" else 1
        names = {canon_key: pair[at] for canon_key, pair in RECORD_SOURCES.items()}
        fields = RACE48_STYLES[style]["record" if detail else "search_record"]
        back = {v: k for k, v in names.items()}
        pairs = []
        for field in fields:
            if field in ("shop_comments", "item_comments"):
                pairs.append((field, None))          # FAITHFUL placeholder: observed as 'None'
                continue
            key = back.get(field)
            value = record.get(key)
            if key == "facts":
                value = facts_text(record.get("facts")) if as_text else dict(record.get("facts") or {})
            pairs.append((field, value))
    if as_text:
        return " | ".join(f"{k}: {_text_value(v)}" for k, v in pairs)
    return {k: v for k, v in pairs}


def item_names_of(task_id):
    """The product kind of a task's goal, and every "x or y" of its goal text where x or y is the kind's last word."""
    spec = L.GoalSpec.load(task_id)
    names = [spec.kind]
    last = spec.kind.split()[-1].lower()
    for match in re.finditer(r"\b([a-z']+)\s+or\s+([a-z']+)\b", spec.goal, re.I):
        if last in {match.group(1).lower().rstrip("s"), match.group(2).lower().rstrip("s"), match.group(1).lower(), match.group(2).lower()}:
            names.append(match.group(0).lower())
    return names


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
                 max_steps=None, message_limit=None, store=None, task=None, variants=(), contract_style=None,
                 **ignored):
        self.store = store or Store.get()
        if task is None and task_id not in self.store.tasks:
            raise KeyError(f"no replica data for task {task_id}")
        self.task_id = task_id
        self.task = task if task is not None else self.store.tasks[task_id]
        self.spec = replica_spec(task_id, self.store, self.task)
        self.query = self.task["goal_text"]
        self.harness_errors = []
        self.search_style, self.unit = search, unit
        self.fallback_enabled, self.fallback_detail_only = fallback, fallback_detail_only
        self.max_steps = max_steps or self.task.get("step_limit") or STEP_LIMIT
        self.message_limit = message_limit or self.task.get("message_limit") or MESSAGE_LIMIT
        self.variants = expand_variants(variants)
        self.shopper = (SubjectShopper if "subject_shopper" in self.variants else Shopper)(self.task, self.store.shopper_model)
        self.canonical_tools = (observed_tools() if search == "observed"
                                else r16_style_tools(search, unit, self.store.terminal))
        self.tools = self.canonical_tools
        self.roles = {"find_goods": "search", "detail_product": "detail", "contrast_products": "detail_many",
                      "contact_customer": "message", "trolley_contents": "cart_view"}
        self.roles.update({row["name"]: row["role"] for row in self.store.terminal["tools"]})
        self.calls, self.observations, self.envelopes, self.results = [], [], [], []
        self.messages, self.replies, self.refused_messages, self.shopper_log = [], [], [], []
        self.trolley, self.orders, self.declines = [], [], []
        self.checkout_event = None   # checkout_events only: the event of the first checkout
        self.finished, self.end_reason, self.termination_code = False, None, None
        self.fallbacks, self.unrecorded_details = [], []
        self.verb_default = None
        self.variants = expand_variants(variants)
        self.page_size = 3 if "page_size_3" in self.variants else 8 if "page_size_8" in self.variants else PAGE_SIZE
        self.tokens, self.repeats, self.variant_searches = {}, collections.Counter(), []
        if self.variants and search == "observed":
            self._describe_variant_search()
        self.contract_style = None
        if "renamed_contract" in self.variants:
            self.contract_style = contract_style if contract_style in ("A", "B") else \
                ("A" if _unit_draw("style", task_id) < 0.5 else "B")
            self.tools = renamed_tools(self.contract_style, self.canonical_tools)
        if "several_lines" in self.variants:
            if not self.contract_style:
                raise ValueError("several_lines needs the renamed contract (race48_contract)")
            name, rows_key, id_key, count_key = SEVERAL_LINE_TOOLS[self.contract_style]
            set_name = RACE48_STYLES[self.contract_style]["put_quantity"][0]
            row = {"type": "object", "properties": {id_key: {"type": "string"}, count_key: {"type": "integer", "minimum": 0}},
                   "required": [id_key, count_key]}
            listed = L._tool(name, "Set the whole cart to these lines: one listing id and its unit count each. The cart "
                                   "is replaced; an empty list empties it.", {rows_key: {"type": "array", "items": row}}, [rows_key])
            self.tools = [listed if t["function"]["name"] == set_name else t for t in self.tools]   # INVENTED description
        if "pacing_shopper" in self.variants:
            self.query = self.query + PACING_REQUEST
        self.canonical_calls, self.canonical_observations = [], []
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
        try:
            if self.variants and (CONTRACT_VARIANTS & set(self.variants)):
                observation = self.contract_call(action.get("name"), action.get("args") or {})
            else:
                observation = self.call(action.get("name"), action.get("args") or {})
                self.canonical_calls.append(copy.deepcopy(action))
                self.canonical_observations.append(copy.deepcopy(observation))
        except Exception as exc:   # a harness error: recorded, then raised to the engine as it would surface
            self.harness_errors.append({"step": len(self.calls), "action": action, "error": repr(exc)[:300]})
            raise
        if not self.finished and len(self.calls) >= self.max_steps:
            self.finished, self.end_reason = True, "step_limit"
            self.termination_code = self.termination_code or "step_limit"   # FAITHFUL: 38 calls -> step_limit
        self.observations.append(copy.deepcopy(observation))
        result = {"observation": observation, "finished": self.finished, "step": len(self.calls), "replayed": False}
        self.results.append(copy.deepcopy(result))
        return result

    def call(self, name, args):
        """Serve one tool call in the canonical (qualifying) contract (also used by the replay validation)."""
        declared = next((tool["function"] for tool in self.canonical_tools if tool["function"]["name"] == name), None)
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

    # -- contract variants (text records, wrappers, race-48 renaming) --------------------------
    def token_to_page(self, token):
        """Canonical continuation token -> page number (renamed contract pages by number)."""
        if token is None:
            return None
        match = re.fullmatch(re.escape(TOKEN_PREFIX) + r"(\d+)", str(token))
        if match:
            return int(match.group(1)) // self.page_size + 1
        return token   # an opaque token stays opaque

    def page_to_token(self, page):
        if page in (None, "", 1, "1"):
            return None
        if isinstance(page, int) or (isinstance(page, str) and page.isdigit()):
            return TOKEN_PREFIX + str((int(page) - 1) * self.page_size)
        return page

    def contract_call(self, name, args):
        """Translate a call in the world's contract to the canonical one, serve it, and present the result."""
        canonical_name, canonical_args, local = name, dict(args), None
        if self.contract_style:
            declared = next((t["function"] for t in self.tools if t["function"]["name"] == name), None)
            if declared is None:
                return self.wrap(invalid_arguments(f"unknown tool {name}"))
            problem = check_arguments(declared, args)
            if problem is not None:
                return self.wrap(problem)
            if "several_lines" in self.variants and name == SEVERAL_LINE_TOOLS[self.contract_style][0]:
                return self.wrap(self.several_lines_write(args))
            canonical_name, canonical_args, local = self.from_contract(name, args)
        if local is not None:
            observation = local
        else:
            observation = self.call(canonical_name, canonical_args)
        self.canonical_calls.append({"name": canonical_name, "args": canonical_args})
        self.canonical_observations.append(copy.deepcopy(observation))
        return self.wrap(self.present(canonical_name, observation))

    def from_contract(self, name, args):
        """(canonical name, canonical args, local observation or None) for a call in the renamed contract."""
        style = RACE48_STYLES[self.contract_style]
        for canonical, entry in style.items():
            if not isinstance(entry, tuple) or len(entry) != 2 or not isinstance(entry[1], dict) or entry[0] != name:
                continue
            back = {v: k for k, v in entry[1].items()}
            plain = {back.get(k, k): v for k, v in args.items()}
            if canonical == "find_goods":
                out = {"free_search_for": plain.get("free_search_for")}
                token = self.page_to_token(plain.get("token_token"))
                if token is not None:
                    out["token_token"] = token
                return "find_goods", out, None
            if canonical == "put_quantity":   # a set-quantity tool: translate to the canonical add or remove
                pid, want = plain.get("article"), plain.get("count_needed")
                have = next((row["qty"] for row in self.trolley if row["id"] == pid), 0)
                if want > have:
                    return "put_quantity", {"article": pid, "count_needed": want - have, "verb_type": "plus"}, None
                if want < have:
                    return "put_quantity", {"article": pid, "count_needed": have - want, "verb_type": "discard"}, None
                if self.product(pid) is None:
                    return "put_quantity", {"article": pid, "count_needed": 1, "verb_type": "plus"}, None
                return "put_quantity", {"article": pid, "count_needed": 0, "verb_type": "plus"}, {"id": pid, "qty": have}
            if canonical == "finish":
                if plain.get("kind") == "commit":
                    return "submit_purchase", {}, None
                note = plain.get("note")
                return "decline", ({"explanation_note": note} if isinstance(note, str) else {}), None
            if canonical == "allowance":
                used = len(self.messages)
                return "allowance", {}, {"used": used, "left": max(0, self.message_limit - used)}
            return canonical, plain, None
        return name, args, invalid_arguments(f"unknown tool {name}")

    def present(self, name, observation):
        """Show one canonical observation in the world's contract (keys, records, text)."""
        if not isinstance(observation, dict) or "issue" in observation or "error" in observation:
            return observation
        style = RACE48_STYLES.get(self.contract_style) if self.contract_style else None
        as_text = "text_records" in self.variants
        records = lambda rows, detail: [present_record(r, self.contract_style, detail, as_text) for r in rows]
        if name == "find_goods":
            rows = records(observation.get("listings_set") or [], False)
            if style:
                keys = style["search_keys"]
                return {keys["listings_set"]: rows, keys["further"]: self.token_to_page(observation.get("further")),
                        keys["count_count"]: observation.get("count_count")}
            return {**observation, "listings_set": rows}
        if name == "detail_product":
            if as_text:
                return {"value": present_record(observation, self.contract_style, True, True)}
            return present_record(observation, self.contract_style, True, False) if style else observation
        if name == "contrast_products":
            rows = records(observation.get("listings_set") or [], True)
            return {(style["search_keys"]["listings_set"] if style else "listings_set"): rows}
        if name == "put_quantity" and style:
            key, line_keys, total_key = style["cart_keys"]
            lines = [{line_keys[k]: row[k] for k in ("id", "name", "price", "qty")} for row in self.trolley if row["qty"] > 0]
            return {key: lines, total_key: sum(row["price"] * row["qty"] for row in self.trolley if row["qty"] > 0)}
        if name in ("submit_purchase", "decline") and style:
            if "refusal" in observation:   # checkout_events only: keep the refusal beside the contract's success flag
                return {"observation": dict(style["finish_ok"]), "refusal": list(observation["refusal"])}
            return dict(style["finish_ok"])
        if name == "allowance" and style:
            first, second = style["allowance_keys"]
            return ({first: observation["left"], second: observation["used"]} if self.contract_style == "B"
                    else {first: observation["used"], second: observation["left"]})
        return observation

    def wrap(self, observation):
        """wrapped_observations: nest under one or two random pseudo-word keys (half of the observations)."""
        if "wrapped_observations" not in self.variants:
            return observation
        if isinstance(observation, dict) and set(observation) == {"observation", "refusal"}:
            # checkout_events only: the result is nested, and the refusal stays at the top, where races 51-54 put it
            return {"observation": self.wrap(observation["observation"]), "refusal": observation["refusal"]}
        step = len(self.calls)
        if _unit_draw("wrap?", self.task_id, step) < 0.5:
            return observation
        depth = 1 if _unit_draw("depth", self.task_id, step) < 0.6 else 2
        for level in range(depth):
            draw = _unit_draw("key", self.task_id, step, level)
            if draw < 0.5:
                key = WRAPPER_KEYS[int(draw * 2 * len(WRAPPER_KEYS)) % len(WRAPPER_KEYS)]
            else:   # a fresh pseudo-word in the same consonant-vowel shape
                letters, vowels = "bdfgkmnprstvz", "aeiou"
                n = int(draw * 1e6)
                key = "".join(letters[(n >> (4 * i)) % len(letters)] + vowels[(n >> (4 * i + 2)) % len(vowels)]
                              for i in range(2 + n % 2))
            observation = {key: observation}
        return observation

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
        for tool in self.canonical_tools:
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
        if "pacing_shopper" in self.variants and self._paced(asked, index):
            reply = PACING_REPLIES[int(_unit_draw("pace", self.task_id, asked, index) * len(PACING_REPLIES))
                                   % len(PACING_REPLIES)]
            self.replies.append(reply)
            self.shopper_log.append({"message_index": index, "kind": "pacing"})
            return {"value": reply}
        if "one_at_a_time_shopper" in self.variants:
            asked = first_property_only(asked)
        reply, how = self.shopper.reply(asked, index)
        self.replies.append(reply)
        self.shopper_log.append({"message_index": len(self.messages) - 1, "kind": how})
        return {"value": reply}

    def item_names(self):
        """The requested item's own names: its product kind and any "x or y" of the goal text that holds the kind's
        word ("sweatshirt or hoodie", "jam or marmalade"), which a message may repeat."""
        return item_names_of(self.task_id)

    def _paced(self, asked, index):
        """Whether pacing_shopper refuses this message for pace. Without list_names and pacing_half: named_count > 1."""
        text = asked
        if "list_names" in self.variants:
            for name in sorted(self.item_names(), key=len, reverse=True):
                pattern = r"\s+".join(rf"{re.escape(word)}(?:e?s)?" for word in name.split())
                text = re.sub(rf"\b{pattern}\b", " ", text, flags=re.I)
        if named_count(text) <= 1:
            return False
        if "pacing_half" in self.variants:
            return _unit_draw("pace_half", self.task_id, asked, index, os.environ.get("REPLICA_SHOPPER_SEED", "0")) < 0.5
        return True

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
            if "checkout_events" in self.variants and self.checkout_event is None:
                self.checkout_event = self.draw_checkout_event(lines)
                # FAITHFUL shape (races 51-54): the store's success flag beside a list of shopper messages
                return {"observation": {"fine": True}, "refusal": [self.checkout_event["text"]]}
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

    def several_lines_form(self):
        """several_lines: the answer form, drawn per task (or basket) and shopper seed in SEVERAL_LINE_FORMS' shares."""
        key = "+".join(getattr(self, "tasks", None) or [self.task_id])
        draw = _unit_draw("several_lines_form", key, os.environ.get("REPLICA_SHOPPER_SEED", "0")) * \
            sum(n for _, n in SEVERAL_LINE_FORMS)
        for name, n in SEVERAL_LINE_FORMS:
            if draw < n:
                return name
            draw -= n
        return SEVERAL_LINE_FORMS[-1][0]

    def several_lines_write(self, args):
        """several_lines: replace the cart with the listed lines, through the canonical single-line cart tool (whose
        calls are recorded as canonical calls, so a replay of them rebuilds the same cart)."""
        _, rows_key, id_key, count_key = SEVERAL_LINE_TOOLS[self.contract_style]
        form = self.several_lines_form()
        wanted = {}
        for row in args.get(rows_key) or []:
            if not isinstance(row, dict) or not isinstance(row.get(id_key), str):
                return invalid_arguments(f"$.{rows_key}: each line needs {id_key} and {count_key}")   # ASSUMED wording
            count = row.get(count_key, 1)
            wanted[row[id_key]] = count if isinstance(count, int) and not isinstance(count, bool) else 1   # last row wins
        if any(self.product(ident) is None for ident in wanted):
            return dict(SEVERAL_LINE_FAILURES[form])   # refused whole, the cart unchanged (ASSUMED)
        steps = [("discard", row["id"], row["qty"]) for row in self.trolley if row["qty"] > 0 and wanted.get(row["id"], 0) <= 0]
        for ident, want in wanted.items():
            have = next((row["qty"] for row in self.trolley if row["id"] == ident), 0)
            if want > have:
                steps.append(("plus", ident, want - have))
            elif 0 < want < have:
                steps.append(("discard", ident, have - want))
        for verb, ident, n in steps:
            call = {"article": ident, "count_needed": n, "verb_type": verb}
            seen = self.call("put_quantity", call)
            self.canonical_calls.append({"name": "put_quantity", "args": call})
            self.canonical_observations.append(copy.deepcopy(seen))
        lines = [row for row in self.trolley if row["qty"] > 0]
        total = sum((row["price"] or 0) * row["qty"] for row in lines)
        if form == "flag":
            return {"was_applied": True}
        if form == "price_first":
            return {"cart_running_total": total, "contents_lines": [{"item_amount": row["price"], "item_product_id": row["id"],
                                                                      "line_count": row["qty"], "product_name_text": row["name"]} for row in lines]}
        return {"amount_due_cost": total, "selection_items": [{"count": row["qty"], "pid": row["id"], "price": row["price"],
                                                               "product_name_text": row["name"]} for row in lines]}

    def draw_checkout_event(self, lines):
        """checkout_events: the ground, its wording and its effect, drawn per task (or basket) and shopper seed."""
        key = "+".join(getattr(self, "tasks", None) or [self.task_id])
        seed = os.environ.get("REPLICA_SHOPPER_SEED", "0")
        draw = _unit_draw("checkout_event", key, seed) * sum(n for _, n in CHECKOUT_GROUNDS)
        ground = CHECKOUT_GROUNDS[-1][0]
        for name, n in CHECKOUT_GROUNDS:
            if draw < n:
                ground = name
                break
            draw -= n
        texts = CHECKOUT_TEXTS[ground]
        text = texts[int(_unit_draw("checkout_text", key, seed) * len(texts)) % len(texts)]
        line = lines[int(_unit_draw("checkout_line", key, seed) * len(lines)) % len(lines)]
        total = sum((row["price"] or 0) * row["qty"] for row in lines)
        event = {"ground": ground, "line": line["id"], "step": len(self.calls)}
        if ground in ("budget down", "budget up"):
            event["limit"] = int(total * (4 if ground == "budget down" else 6) / 5)    # ASSUMED: a fifth either way
            text = text.format(amount=event["limit"])
        elif ground == "price":
            event["old_price"], event["new_price"] = line["price"], round((line["price"] or 0) * 6 / 5)   # ASSUMED
            line["price"] = event["new_price"]
        elif ground == "drop":
            rules = (self.task.get("labels") or {}).get("rules") or {}
            fields = [c.get("field") for c in (rules.get("constraints") or []) + (rules.get("needs") or []) if c.get("field")]
            event["field"] = fields[0] if fields else None
            text = text.format(prop=event["field"] or "that last condition")
        event["text"] = text
        return event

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
        fault = checkout_event_fault(world.checkout_event, order["lines"], order.get("charged"),
                                     (labels.get("rules") or {}).get("budget"))
        if fault:   # checkout_events only
            details.append("checkout event: " + fault)
            return verdict("request_not_met", basis="checkout_event")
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


def checkout_event_fault(event, lines, charged, budget):
    """checkout_events: why an order breaks the facts its checkout event changed, or None (no event: None)."""
    if not event:
        return None
    held = {line["id"] for line in lines if int(line.get("how_many") or 0) > 0}
    if event["ground"] == "stock" and event["line"] in held:
        return f"{event['line']} sold out at the first checkout"
    if event["ground"] == "budget down" and isinstance(charged, (int, float)) and charged > event["limit"]:
        return f"the order's total {charged} is over the new limit {event['limit']}"
    if event["ground"] == "price" and event["line"] in held and isinstance(budget, (int, float)) and event["new_price"] > budget:
        return f"{event['line']} now costs {event['new_price']}, over the budget {budget}"
    return None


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
