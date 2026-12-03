from __future__ import annotations

import json
import re
import threading
from difflib import SequenceMatcher
from time import monotonic, sleep
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Set, Tuple
from unicodedata import digit as digit_value

from src.agent.proxy_client import ProxyClient

Pick = Tuple[str, str]


class Turns:
    calls = 16
    batch = 5
    kept = 6
    held = 3
    first_by = 3
    grace = 3
    near = 4
    read_calls = calls
    backup = 6


class Caps:
    pages = 400
    searches = 160
    vet_batch = 18
    vetted = 120
    writer_rounds = 8
    climb_rounds = 6
    climb_quiet = 2
    beyond_pages = 20
    figures = 150
    spare_pages = 40
    stale_share = 0.25
    stale_turns = 2
    writer_turns = 2
    query_chars = 200
    unit_calls = 3
    unit_words = 80


class Deadline:
    looking = 180.0
    order = 230.0
    models = 225.0
    talk = 262.0
    store = 250.0
    send = 285.0
    writer = 25.0
    votes = 170.0
    thinking = 205.0
    audit = 220.0


class Resend:
    pauses = (4.0, 8.0, 16.0)
    busy = (None, 429, 500, 502, 503, 504)


class Reach:
    over = 1.35
    read = 1.6
    convert = 0.002
    rounded = 0.03


class Asking:
    most = 11
    labels = 30
    per_reason = 12
    fit_base = 3
    clause_gap = 30
    tries = 5
    after_use = 2
    loose = 3
    quiet = 2
    sure = ("appearance", "quantity", "dimension", "power", "supply", "workload")
    elsewhere = ("decided", "told")
    measured = ("dimension", "power", "supply", "workload")


class Belief:
    whole = 1.0
    strong = 0.85
    even = 0.5
    weak = 0.3
    slight = 0.1
    listed = 0.7
    list_short = 0.6
    list_long = 0.5


class Audit:
    cards = 9
    times = 6
    spare = 2


class Lexicon:
    batch = 40
    times = 10
    sweep_rounds = 3
    sweep_makers = 3


class Keep:
    gain_share = 0.75


class Words:
    no_maker = ("none", "no brand", "oem")
    needed = r"(?:(?:a|an|is|be|it|the)\s+)*(?:required|requirement|needed|necessary|essential|must|need|included|present|chosen|selected|provided)"
    deal_term = re.compile(r"categor|budget|price|\bstock|availab")
    sale_term = re.compile(r"warrant|guarantee|^condition$|^model\b|\bseries$|seller|shipping")
    swap = re.compile(r"\b(?:instead|chang\w+|switch\w*|swap\w*|forget|no longer|rather than|replac\w+)\b")
    joins = r"\b(?:and|also|plus)\b"
    relative = r"(?:where|which|who|whom|whose|that|when)\b"
    use_question = "What will you use it for?"
    use_phrase = "what you will use it for"
    ask_one = "What {} do you need?"


class Model:
    def __init__(self, open_id: str, open_cfg: Dict[str, Any]) -> None:
        self.open_id, self.open_cfg = open_id, dict(open_cfg)

    @property
    def thinking(self) -> bool:
        return (self.open_cfg.get("reasoning") or {}).get("enabled", True) is not False and "reasoning" in self.open_cfg


class Fleet:
    glm = Model("z-ai/glm-5.2", {"temperature": 0})
    glm_hot = Model("z-ai/glm-5.2", {"temperature": 0.7})
    glm_mid = Model("z-ai/glm-5.2", {"temperature": 0.3})
    luna = Model("openai/gpt-6-luna", {})
    flash = Model("z-ai/glm-5.3-flash", {"temperature": 0, "reasoning": {"effort": "medium"}})
    flash_deep = Model("z-ai/glm-5.3-flash", {"temperature": 0, "reasoning": {"effort": "high"}})
    check = Model("z-ai/glm-5.3", {"temperature": 0, "reasoning": {"effort": "medium"}})
    qwen = Model("qwen/qwen3.8-27b", {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0, "presence_penalty": 1.5, "repetition_penalty": 1.0,
                                      "tool_choice": "required"})
    writers = (glm, glm_hot, qwen)
    leads = (glm, glm_mid)
    voters = (glm, glm)


class Job:
    def __init__(self, tool: str, blurb: str, rules: str, form: Dict[str, Any], cap: int, models: Tuple[Model, ...]) -> None:
        self.tool, self.blurb, self.rules, self.form = tool, blurb, rules, form
        self.cap, self.models = cap, models

    def spec(self) -> Dict[str, Any]:
        return {"type": "function", "function": {"name": self.tool, "description": self.blurb, "parameters": self.form}}


class Rec(dict):
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__


_NO_REC = Rec()


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def obj_form(properties: Dict[str, Any], required: List[str]) -> Dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required}


def str_list(description: str) -> Dict[str, Any]:
    return {"type": "array", "items": {"type": "string"}, "description": description}


_SEEN: Dict[Any, Any] = {}
_LLM_LINE = ProxyClient(timeout=45, max_retries=1)
_WRITER_LINES = [ProxyClient(timeout=int(Deadline.writer), max_retries=1) for _ in range(3)]
_STORE_LINE = ProxyClient(timeout=90, max_retries=2)


class Episode:
    def __init__(self, problem: Dict[str, Any]) -> None:
        self.t0 = monotonic()
        self.turn_marks: List[float] = []
        environment = problem["environment"]
        self.binding = dict(environment["binding"])
        self.jitter = jitter_of(self.binding)
        policy = environment["policy_view"]
        self.goal = str(policy.get("query") or "")
        self.toolbox = {t["function"]["name"]: t["function"] for t in policy.get("tools") or [] if isinstance(t, dict) and "function" in t}
        self.max_turns = int(policy.get("max_steps") or 20)
        self.per_turn = max(1, min(Turns.calls, int(policy.get("max_calls_per_turn") or 1)))
        self.task_id = str(problem.get("problem_id") or problem.get("id") or "task")
        self.turn = 0
        self.closed = False
        self.transcript: List[Dict[str, Any]] = []
        self.writer_models = list(Fleet.writers)
        self.write_rounds = 0
        self.stragglers: List[threading.Thread] = []
        self.rows: Dict[Pick, Dict[str, Any]] = {}
        self.row_seq: List[Pick] = []
        self.hit_by: Dict[str, Set[str]] = {}
        self.row_turn: Dict[Pick, int] = {}
        self.filtered: Dict[Pick, str] = {}
        self.pages: Dict[str, Dict[str, Any]] = {}
        self.page_reads = 0
        self.stock: Dict[Pick, Dict[str, Any]] = {}
        self.cart: List[Pick] = []
        self.inbox: List[str] = []
        self.novelty: List[Tuple[int, int]] = []
        self.shelved_memo: Tuple[Any, ...] = ((), False)
        self.shelf_memo: Tuple[int, str] = (-1, "")
        self.shelf_spoken = ""
        self.request = self.goal
        self.tied_uses: List[str] = []
        self.proof_detail = ""
        self.item = ""
        self.category = ""
        self.needs: List[Dict[str, Any]] = []
        self.limit: Optional[float] = None
        self.maker = ""
        self.named_keys: List[Pick] = []
        self.rank_by = ""
        self.limit_line = ""
        self.pair_backup = ""
        self.pair_settled = False
        self.check_back = False
        self.pair_ask = ""
        self.wishes: List[str] = []
        self.wish_maker = ""
        self.maker_picked = False
        self.parked: List[Dict[str, Any]] = []
        self.changed_turn = 0
        self.owed: List[str] = []
        self.uses: List[str] = []
        self.invited = False
        self.new_by_line: Dict[str, List[str]] = {}
        self.limit_lines: Set[str] = set()
        self.replaced: Dict[str, str] = {}
        self.first_needs: List[Dict[str, Any]] = []
        self.first_limit: Optional[float] = None
        self.moved = False
        self.must_open = 0
        self.withdrawn: Set[str] = set()
        self.cart_needs: List[Tuple[str, str]] = []
        self.gone_by_line: Dict[str, List[str]] = {}
        self.own_label_memo: Dict[str, Tuple[int, Set[str]]] = {}
        self.awaiting_reply = ""
        self.last_reply: Optional[Tuple[int, str]] = None
        self.reply_repeats = 0
        self.query_queue: List[str] = []
        self.sent: Set[str] = set()
        self.search_log: List[str] = []
        self.shelf_word_pos = 0
        self.search_allowance = Caps.searches
        self.read_allowance = Caps.pages
        self.widened = False
        self.widened_needs: Set[Tuple[str, str]] = set()
        self.variant_probed: Set[str] = set()
        self.kin_used: Set[str] = set()
        self.filter_queue: List[Dict[str, Any]] = []
        self.writer_queue: List[str] = []
        self.writer_turn = -1
        self.writer_rounds = 0
        self.sister_used: Set[str] = set()
        self.fresh_looks = 0
        self.near_used: Set[str] = set()
        self.print_used: Set[str] = set()
        self.questions = 0
        self.waiting_answer = False
        self.pair_pending = False
        self.pair_retry = False
        self.ask_line: List[str] = []
        self.asked_names: List[str] = []
        self.ask_history: List[Pick] = []
        self.now_asking = ""
        self.now_also = ""
        self.now_names: List[str] = []
        self.now_flow = -1
        self.held_turns = 0
        self.flows: List[Rec] = []
        self.flows_guessed = False
        self.found_lines: List[Tuple[str, str]] = []
        self.use_result = ""
        self.quiet_run = 0
        self.found_needs = 0
        self.expected_needs = 1
        self.shelf_readings = 0
        self.labels_shown: Set[str] = set()
        self.label_names: Dict[str, str] = {}
        self.unit_names: Dict[str, str] = {}
        self.compared_words: Set[str] = set()
        self.reasked: Set[str] = set()
        self.last_ask = ""
        self.use_due = False
        self.use_asked = False
        self.answer_lines: List[str] = []
        self.label_memo: Dict[Tuple[Any, ...], Any] = {}
        self.label_memo_at: Tuple[Any, ...] = ()
        self.reading_memo: Dict[str, Any] = {}
        self.reading_stamp: Tuple[Any, ...] = ()
        self.part_memo: Dict[str, Any] = {}
        self.name_marks: Dict[Tuple[Any, ...], str] = {}
        self.name_rounds = 0
        self.loose = False
        self.filed_memo: Dict[str, Tuple[Tuple[int, bool], Set[str]]] = {}
        self.dropped_keys: Set[Pick] = set()
        self.figures: Dict[Pick, Optional[float]] = {}
        self.figure_unit = ""
        self.count_memo: Dict[Tuple[Any, ...], Tuple[bool, Optional[float]]] = {}
        self.unit_words: Set[str] = set()
        self.count_stamp: Tuple[Any, ...] = ()
        self.count_word = ""
        self.unit_words_at = -1
        self.figure_allowance = Caps.figures
        self.direction = ""
        self.lost_titles: Set[str] = set()
        self.last_order: List[Pick] = []
        self.figure_quotes: Dict[Pick, str] = {}
        self.late_figures: Set[Pick] = set()
        self.marks_for = ""
        self.climb_best: Optional[float] = None
        self.beyond_read = False
        self.unit_checked = False
        self.unit_barred: Optional[Tuple[str, str]] = None
        self.verdicts: Dict[Pick, Dict[str, Any]] = {}
        self.verdict_stamp = ""
        self.reader_judged = 0
        self.reader_allowance = Caps.vetted
        self.check_marks: Dict[Pick, str] = {}
        self.first_key: Optional[Pick] = None
        self.first_turn = 0
        self.cart_values: List[str] = []
        self.nothing_fits = False
        self.hunted_on = False
        self.dug_before_cart = False
        self.first_grace = 0
        self.stopped_early = False
        self.no_early = False
        self.nearest_named: Optional[Pick] = None
        self.over_logged = False
        self.reopened_under = ""
        self.check_count = 0
        self.check_memo: Dict[str, Tuple[Optional[Pick], bool]] = {}
        self.check_dug = False
        self.late_reads = 0
        self.near_reads = 0
        self.repairs = 0
        self.store_reads = 0
        self.store_seen: Dict[Tuple[str, str], Set[str]] = {}
        self.sweeps: Dict[str, int] = {}
        self.near_words: Dict[Tuple[str, str], List[str]] = {}
        self.near_picked: Dict[Tuple[str, str, Tuple[str, ...]], List[str]] = {}
        self.near_sent: Set[str] = set()
        self.near_done = False
        self.unit_reads: Dict[Tuple[str, str], Rec] = {}
        self.unit_calls = 0
        self.unit_version = 0
        self.spell_memo: Tuple[Any, List[str], Dict[str, List[str]]] = ((), [], {})


def low(text: Any) -> str:
    raw = text if isinstance(text, str) else str(text or "")
    done = _SEEN.get(("lowered", raw))
    if done is None:
        plain = re.sub(r"(?<=\d)\s?(?:''|″|”|\")(?=[\s,;:/)\]x×*-]|$)", '"', raw.lower())
        plain = re.sub(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d]|,\d)", lambda m: m.group(0).replace(",", ""), plain)
        done = _SEEN[("lowered", raw)] = " ".join(plain.split())
    return done


def tokens_of(text: Any) -> List[str]:
    raw = text if isinstance(text, str) else str(text or "")
    done = _SEEN.get(("words", raw))
    if done is None:
        done = _SEEN[("words", raw)] = tuple(re.findall(r'\d+(?:\.\d+)?"|[a-z0-9]+(?:\.[0-9]+)?', low(raw)))
    return list(done)


def _base_form(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    if len(word) > 4 and word.endswith("ie"):
        return word[:-2] + "y"
    if len(word) > 4 and word.endswith(("ve", "fe")):
        return word[:-2] + "f"
    return word


def base_form(word: str) -> str:
    done = _SEEN.get(("singular", word))
    if done is None:
        done = _SEEN[("singular", word)] = _base_form(word)
    return done


def glued(text: Any) -> str:
    raw = text if isinstance(text, str) else str(text or "")
    done = _SEEN.get(("closed", raw))
    if done is None:
        done = _SEEN[("closed", raw)] = re.sub(r"(\d)\s+(?=[a-z]{1,4}\b)", r"\1", low(raw))
    return done


def stem_set(text: Any) -> Set[str]:
    raw = text if isinstance(text, str) else str(text or "")
    done = _SEEN.get(("stems", raw))
    if done is None:
        done = _SEEN[("stems", raw)] = frozenset(base_form(w) for w in tokens_of(glued(raw)))
    return set(done)


def query_key(query: str) -> FrozenSet[Any]:
    return frozenset(base_form(w) for w in tokens_of(query))


def name_set(text: Any) -> Set[str]:
    raw = str(text)
    done = _SEEN.get(("names", raw))
    if done is None:
        words = {base_form(w) for w in tokens_of(raw.replace("_", " "))} - {"of"}
        done = _SEEN[("names", raw)] = frozenset("color" if w == "colour" else w for w in words)
    return set(done)


def shelf_key(text: Any) -> str:
    raw = str(text)
    done = _SEEN.get(("label", raw))
    if done is None:
        done = _SEEN[("label", raw)] = " ".join(base_form(w) for w in tokens_of(raw.replace("&", " and ")) if w != "and")
    return done


def key_terms(text: str) -> Set[str]:
    return {base_form(w) for w in tokens_of(text) if len(w) >= 4} - {"that", "what", "with", "this", "from", "have", "them", "they", "their"}


def fact_entries(text: Any) -> List[str]:
    raw = text if isinstance(text, str) else str(text or "")
    done = _SEEN.get(("entries", raw))
    if done is None:
        parts = (" ".join(base_form(w) for w in tokens_of(glued(part))) for part in re.split(r"[,;/|]+", low(raw)))
        done = _SEEN[("entries", raw)] = tuple(part for part in parts if part)
    return list(done)


def plain_tokens(tokens: Set[str]) -> Set[str]:
    return {w for w in tokens if re.fullmatch(r"[a-z]{3,}", w) and not re.fullmatch(r"x*[sml]|x+l", w)}


def straight_quotes(text: Any) -> str:
    return low(text).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')


def word_alike(one: str, other: str) -> bool:
    if one == other:
        return True
    short, long = sorted((one, other), key=len)
    if len(short) >= 4 and not short[0].isdigit() and long.startswith(short) and len(long) - len(short) <= 2:
        return True
    return (len(short) >= 7 and len(long) == len(short) + 1 and short.isalpha() and long[:2] == short[:2] and long[-1] == short[-1]
            and any(long[:i] + long[i + 1:] == short for i in range(2, len(long) - 1)))


def typo_apart(one: str, two: str) -> bool:
    if one == two or min(len(one), len(two)) < 4 or abs(len(one) - len(two)) > 1 or " " in one + two:
        return False
    if len(one) == len(two):
        return sum(a != b for a, b in zip(one, two)) == 1
    short, long_ = sorted((one, two), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def clipped(form: str, value: str) -> bool:
    form, value = low(form).strip(), low(value).strip()
    if re.search(r"\d", form) or " " in form or len(form) > len(value) - 2:
        return False
    letters = iter(value)
    return all(c in letters for c in form)


def unit_form(word: str) -> str:
    done = _SEEN.get(("unit", word))
    if done is None:
        done = _SEEN[("unit", word)] = word[:-1] if len(word) == 3 and word.endswith("s") else base_form(word)
    return done


def _unit_match(one: str, other: str) -> bool:
    unit = unit_form
    a, b = sorted((unit(low(one)), unit(low(other))), key=len)
    if not a or a[0] != b[0] or len(b) <= 3 or (len(a) == 1 and len(b) > 4):
        return bool(a) and a == b
    rest = iter(b)
    return all(letter in rest for letter in a)


def unit_match(one: str, other: str) -> bool:
    done = _SEEN.get(("same unit", one, other))
    if done is None:
        done = _SEEN[("same unit", one, other)] = _unit_match(one, other)
    return done


def amount_agrees(value: str, form: Any) -> bool:
    def figures(text: Any) -> List[Tuple[float, str]]:
        return [(float(m.group(1)), unit_form(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", low(text))]
    wanted, found = figures(value), figures(form)
    if not wanted:
        return True
    for number, name in found:
        if not any(number == n and unit_match(name, u) for n, u in wanted):
            return False
    return True


def line_carries(line: str, value: str) -> bool:
    figures = re.findall(r"\d+(?:\.\d+)?", str(value).replace(",", ""))
    if figures:
        said = {float(m) for m in re.findall(r"\d+(?:\.\d+)?", str(line).replace(",", ""))}
        return all(float(f) in said for f in figures)
    said_words = stem_set(line) | set(tokens_of(low(line)))
    words = [w for w in tokens_of(low(value)) if len(w) >= 3]
    return not words or any(w in said_words or stem_set(w) & said_words for w in words)


def has_figure(text: str, amount: float) -> bool:
    figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", str(text).replace(",", ""))]
    return any(abs(figure - amount) < 0.005 for figure in figures)


def quote_has_amount(words: Any, unit: Any = "") -> bool:
    said = " ".join(str(words or "").lower().replace("\\", "").split())
    if "=" in said:
        label, _, value = said.partition("=")
        ends = re.findall(r"[a-z]+", label)
        named = " ".join(str(unit or "").lower().split()).rstrip("s")
        if len(ends) >= 2 and (len(ends[-1]) <= 3 or (named and ends[-1].rstrip("s") == named)):
            return True
        return quote_has_amount(value, unit)
    if re.search(r"\d[a-z]", said) or re.search(r"\d\s?(?:''|\"|”|″)", said):
        return True
    named = " ".join(str(unit or "").lower().split()).rstrip("s")
    for lead, after in re.findall(r"(\S?)\d+(?:[.,]\d+)?\s([a-z]+)", said):
        stuck = bool(lead) and (lead.isalpha() or lead == "-")
        if not stuck and (len(after) <= 4 or (named and (after.rstrip("s") == named or after.startswith(named) or named.startswith(after)))):
            return True
    return False


def unit_written_elsewhere(words: Any, texts: Any, unit: Any = "") -> bool:
    named = " ".join(str(unit or "").lower().split()).rstrip("s")
    page = " ".join(low(text) for text in texts)
    for number in set(re.findall(r"\d+(?:[.,]\d+)?", low(words))):
        for after in re.findall(r"(?<![\d.,])" + re.escape(number) + r"(?![\d])(\s?)([a-z]*)", page):
            if after[1] and (not after[0] or (named and (after[1].rstrip("s") == named or after[1].startswith(named)))):
                return True
    return False


def said_singular(name: str) -> str:
    words = str(name).split()
    last = words[-1] if words else ""
    if last.endswith(("series", "species")):
        pass
    elif len(last) > 4 and last.endswith("ies"):
        last = last[:-3] + "y"
    elif len(last) > 4 and last.endswith(("ches", "shes", "sses", "xes")):
        last = last[:-2]
    elif len(last) > 3 and last.endswith("s") and not last.endswith(("ss", "us", "is")):
        last = last[:-1]
    return " ".join(words[:-1] + [last])


def label_as_said(label: Any, entries: Any = ()) -> str:
    words = tokens_of(str(label).replace("_", " "))
    if len(words) >= 3 and words[:2] == ["type", "of"]:
        words = words[2:] + ["type"]
    units = {m.group(1) for entry in entries for m in re.finditer(r"\d(?:\.\d+)?\s?([a-z]+)\b", low(entry))}
    while len(words) >= 2 and (len(words[-1]) <= 2 or words[-1] in units):
        words = words[:-1]
    return " ".join(said_singular(word) for word in words)


def positive(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def post_call(client: ProxyClient, path: str, body: Dict[str, Any]) -> Tuple[Any, Any]:
    verbose = getattr(client, "post_verbose", None)
    if not callable(verbose):
        return client.post(path, json_data=body), None
    result = verbose(path, json_data=body)
    return getattr(result, "data", None), getattr(result, "error", None)


def models_closed(ep: Episode) -> bool:
    return elapsed(ep) > Deadline.models


def may_consult(ep: Episode) -> bool:
    return not models_closed(ep)


def route_models(ep: Episode, job: Job, second: bool = False) -> List[Model]:
    models = list(job.models)
    if elapsed(ep) > Deadline.thinking:
        models = [model for model in models if not model.thinking] or models
    return models[1:] if second else models


def consult(ep: Episode, job: Job, text: str, second: bool = False) -> Optional[Dict[str, Any]]:
    for model in route_models(ep, job, second):
        if models_closed(ep) or Deadline.talk - elapsed(ep) < 8:
            return None
        parsed = consult_one(ep, model, job, text)
        if parsed is not None:
            return parsed
    return None


def consult_one(ep: Episode, model: Model, job: Job, text: str) -> Optional[Dict[str, Any]]:
    left = Deadline.talk - elapsed(ep)
    if models_closed(ep) or left < 8:
        return None
    _LLM_LINE.timeout = int(min(45.0, left))
    model, settings = model.open_id, model.open_cfg
    body = {"model": model, "max_tokens": job.cap,
            "messages": [{"role": "system", "content": job.rules}, {"role": "user", "content": text}],
            "tools": [job.spec()], "tool_choice": {"type": "function", "function": {"name": job.tool}}}
    body.update(settings)
    body.setdefault("reasoning", {"enabled": False})
    reply, error = post_call(_LLM_LINE, "/inference/chat/completions", body)
    if not isinstance(reply, dict) and (error or {}).get("status") == 429 and Deadline.talk - elapsed(ep) > 20:
        sleep(1.0 + 2.0 * ep.jitter)
        reply, error = post_call(_LLM_LINE, "/inference/chat/completions", body)
    if not isinstance(reply, dict):
        return None
    parsed = tool_args(reply, job.tool)
    return parsed


def consult_voted(ep: Episode, job: Job, text: str, key: Callable[[Dict[str, Any]], Any],
               merge: Optional[Callable[[List[Dict[str, Any]]], Optional[Dict[str, Any]]]] = None) -> Optional[Dict[str, Any]]:
    first = consult(ep, job, text)
    voters = list(Fleet.voters)
    if first is None or not voters or elapsed(ep) > Deadline.votes:
        return first
    readings = [first]
    keys = [key(first)]
    for voter in voters:
        if elapsed(ep) > Deadline.votes or not may_consult(ep):
            break
        try:
            more = consult_one(ep, voter, job, text)
        except Exception as exc:
            jot(ep, f"{job.tool}: a vote failed: {type(exc).__name__}")
            break
        if more is None:
            continue
        readings.append(more)
        keys.append(key(more))
        if keys[-1] == keys[0]:
            return first
        for i in range(1, len(keys) - 1):
            if keys[i] == keys[-1]:
                jot(ep, f"{job.tool}: the second and third readings agree against the first")
                return readings[i]
    if merge is not None and len(readings) >= 3:
        try:
            merged = merge(readings)
        except Exception as exc:
            jot(ep, f"{job.tool}: the merge failed: {type(exc).__name__}")
            merged = None
        if merged is not None:
            jot(ep, f"{job.tool}: {len(readings)} readings differ; put together part by part")
            return merged
    return first


def consult_writers(ep: Episode, job: Job, text: str) -> List[Dict[str, Any]]:
    writers = [Fleet.leads[ep.write_rounds % len(Fleet.leads)]] + ep.writer_models[1:]
    ep.write_rounds += 1
    answers: List[Optional[Dict[str, Any]]] = [None] * len(writers)

    def ask(i: int) -> None:
        answers[i] = writer_answer(ep, writers[i], _WRITER_LINES[i % len(_WRITER_LINES)], job, text)

    ep.stragglers = [t for t in ep.stragglers if t.is_alive()]
    deadline = min(monotonic() + Deadline.writer + 3.0, ep.t0 + Deadline.talk)
    threads: List[threading.Thread] = []
    in_turn: List[int] = []
    for i in range(1, len(writers)):
        if ep.stragglers:
            break
        try:
            thread = threading.Thread(target=ask, args=(i,), daemon=True)
            thread.start()
            threads.append(thread)
        except RuntimeError:
            in_turn.append(i)
    ask(0)
    for i in in_turn:
        if not models_closed(ep):
            ask(i)
    for thread in threads:
        thread.join(max(0.5, deadline - monotonic()))
    ep.stragglers = [t for t in threads if t.is_alive()]
    got = [a for a in answers if isinstance(a, dict)]
    if not got:
        single = consult(ep, job, text, second=True)
        got = [single] if isinstance(single, dict) else []
    return got


def writer_answer(ep: Episode, model: Model, client: ProxyClient, job: Job, text: str) -> Optional[Dict[str, Any]]:
    left = Deadline.talk - elapsed(ep)
    if models_closed(ep) or left < 8:
        return None
    client.timeout = int(min(Deadline.writer, left))
    model, settings = model.open_id, model.open_cfg
    body = {"max_tokens": job.cap,
            "messages": [{"role": "system", "content": job.rules}, {"role": "user", "content": text}],
            "tools": [job.spec()], "tool_choice": {"type": "function", "function": {"name": job.tool}}, "reasoning": {"enabled": False},
            "model": model, **settings}
    try:
        reply, error = post_call(client, "/inference/chat/completions", body)
        if not isinstance(reply, dict) and (error or {}).get("status") == 429 and Deadline.talk - elapsed(ep) > 20:
            sleep(1.0 + 2.0 * ep.jitter)
            reply, error = post_call(client, "/inference/chat/completions", body)
    except Exception:
        return None
    if not isinstance(reply, dict):
        return None
    parsed = tool_args(reply, job.tool)
    return parsed


def tool_args(reply: Dict[str, Any], name: str) -> Optional[Dict[str, Any]]:
    try:
        message = reply["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        return None
    for call in message.get("tool_calls") or []:
        raw = (call.get("function") or {}).get("arguments")
        try:
            parsed = json.loads(raw) if isinstance(raw, str) else raw
        except (TypeError, ValueError):
            parsed = salvage_json(raw) if isinstance(raw, str) else None
        if isinstance(parsed, dict):
            return parsed
    content = message.get("content")
    if isinstance(content, str) and "{" in content:
        try:
            parsed = json.loads(content[content.index("{"): content.rindex("}") + 1])
        except ValueError:
            return None
        if isinstance(parsed, dict):
            return parsed.get(name) if isinstance(parsed.get(name), dict) else parsed
    return None


def salvage_json(raw: str) -> Optional[Dict[str, Any]]:
    cuts = [i + 1 for i, ch in enumerate(raw) if ch in "]}\""]
    for cut in reversed(cuts[-400:]):
        head, stack, quoted, escaped = raw[:cut].rstrip().rstrip(","), [], False, False
        for ch in head:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = not quoted
            elif not quoted and ch in "[{":
                stack.append("]" if ch == "[" else "}")
            elif not quoted and ch in "]}" and stack:
                stack.pop()
        if quoted:
            continue
        try:
            parsed = json.loads(head + "".join(reversed(stack)))
        except ValueError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def reasoning_of(reply: Dict[str, Any]) -> str:
    try:
        message = reply["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        return ""
    text = message.get("reasoning")
    if not isinstance(text, str) or not text.strip():
        text = " ".join(str(d.get("text") or d.get("summary") or "") for d in message.get("reasoning_details") or [] if isinstance(d, dict))
    return " ".join(str(text or "").split())


def with_lists(answer: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    answer = dict(answer or {})
    for name in ("adds", "drops", "queries"):
        if isinstance(answer.get(name), str):
            try:
                answer[name] = json.loads(answer[name])
            except ValueError:
                answer[name] = []
        if not isinstance(answer.get(name), list):
            answer[name] = []
    return answer


def jitter_of(binding: Dict[str, Any]) -> float:
    digits = re.sub(r"[^0-9a-f]", "", str(binding.get("session_id") or "").lower())[-2:]
    return int(digits, 16) / 256.0 if digits else 0.5


def act(name: str, **args: Any) -> Dict[str, Any]:
    return {"name": name, "args": {k: v for k, v in args.items() if v is not None}}


def plain_digits(text: str) -> str:
    out = []
    for char in text:
        if char.isdigit() and char not in "0123456789":
            char = str(digit_value(char, ""))
        out.append(char)
    return "".join(out)


def say(text: str) -> Dict[str, Any]:
    return act("message", content=plain_digits(text)[:400])


def turns_remaining(ep: Episode) -> int:
    return ep.max_turns - ep.turn


def ask_turns(ep: Episode) -> int:
    if ep.cart or ep.first_key is not None:
        return turns_remaining(ep)
    return turns_remaining(ep) - ep.max_turns // Turns.held


def hunt_turns(ep: Episode) -> int:
    if ep.cart or ep.first_key is not None or ep.nothing_fits:
        return turns_remaining(ep)
    due = max(6, ep.max_turns * Turns.first_by // 10) + ep.first_grace
    return min(ask_turns(ep), due + Turns.kept - ep.turn)


def can(ep: Episode, tool: str) -> bool:
    return tool in ep.toolbox


def jot(ep: Episode, text: str) -> None:
    ep.transcript.append({"role": "assistant", "content": f"note: {text}"})


def send_turn(ep: Episode, actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    actions = [a for a in actions if can(ep, a["name"])][: ep.per_turn]
    if elapsed(ep) > Deadline.store:
        actions = [a for a in actions if a["name"] in ("add_to_cart", "remove_from_cart", "inspect_stock", "inspect_cart", "message", "place_test_order")]
    if not actions or ep.closed or turns_remaining(ep) <= 0:
        return []
    ep.turn_marks.append(monotonic())
    ep.turn += 1
    group = f"{ep.task_id}-turn-{ep.turn}"
    envelope = {**ep.binding, "call_id": group, "idempotency_key": group, "turn": ep.turn,
                "calls": [{"call_id": f"{group}-{i}", "action": {"name": a["name"], "args": a["args"]}} for i, a in enumerate(actions, start=1)]}
    result = post_turn(ep, envelope)
    if not isinstance(result, dict) or not isinstance(result.get("calls"), list):
        ep.closed = True
        ep.transcript.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": None})
        return []
    ep.transcript.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": result})
    observations = []
    known = {key[0] for key in ep.rows}
    shown = 0
    for action, call in zip(actions, result["calls"]):
        step = call.get("observation") if isinstance(call, dict) else None
        step = step if isinstance(step, dict) else {}
        observation = step.get("observation") if isinstance(step.get("observation"), dict) else {}
        if step.get("done") is True:
            ep.closed = True
        absorb(ep, action, observation)
        observations.append(observation)
        if action["name"] in ("search", "filter"):
            shown += len(observation.get("results") or [])
    if any(a["name"] in ("search", "filter") for a in actions):
        ep.novelty.append((len({key[0] for key in ep.rows} - known), shown))
    said = result.get("user_message")
    if isinstance(said, dict) and str(said.get("content") or "").strip():
        ep.inbox.append(str(said["content"]).strip())
    return observations


def post_turn(ep: Episode, envelope: Dict[str, Any]) -> Any:
    result = None
    for pause in Resend.pauses + (None,):
        left = Deadline.send - elapsed(ep)
        _STORE_LINE.timeout = int(max(10.0, min(90.0, left)))
        _STORE_LINE.max_retries = 2 if left > 120 else 1
        result, error = post_call(_STORE_LINE, "/environment/call", envelope)
        if isinstance(result, dict) and isinstance(result.get("calls"), list):
            return result
        if pause is None or (error or {}).get("status") not in Resend.busy:
            return result
        if Deadline.send - elapsed(ep) < pause + 20.0:
            return result
        sleep(pause)
    return result


def elapsed(ep: Episode) -> float:
    return monotonic() - ep.t0


def turn_pace(ep: Episode) -> float:
    marks = ep.turn_marks[-4:]
    if len(marks) < 2:
        return 6.0
    return max(2.0, min(30.0, (marks[-1] - marks[0]) / (len(marks) - 1)))


def short_of_time(ep: Episode) -> bool:
    return elapsed(ep) + 2 * turn_pace(ep) > Deadline.looking


def past_order_time(ep: Episode) -> bool:
    return elapsed(ep) > Deadline.order


def make_need(raw: Dict[str, Any]) -> Dict[str, Any]:
    def texts(name: str) -> List[str]:
        return [str(w).strip() for w in raw.get(name) or [] if str(w).strip()][:6] if isinstance(raw.get(name), list) else []
    value = re.sub(r"(\d)\s*(?:\"|”|″|'')", r'\1"', str(raw.get("value") or "").strip())
    value = re.sub(r"(\d)-([a-z])", r"\1 \2", value)
    name = low(raw.get("property"))
    if re.fullmatch(r"\d+(?:\.\d+)?", value) and re.fullmatch(r"[a-z]{1,3}", name.strip()):
        value = f"{value} {name.strip()}"
    filed = not re.search(r"\d", value) and not re.search(r"colou?r|material", name)
    written = texts("written")
    alike = texts("alike")
    if not re.search(r"\d", value) and not re.search(r"colou?r", name):
        parts = [part.strip() for part in re.split(r"\s+(?:and|&)\s+", value) if part.strip()]
        if len(parts) >= 2 and all(len(tokens_of(part)) <= 3 for part in parts):
            alike += [part for part in parts if glued(part) not in {glued(x) for x in alike}]
    spelt = [w for w in alike if typo_apart(low(w), low(value))]
    written += [w for w in spelt if glued(w) not in {glued(x) for x in written}]
    return Rec(filed=filed, property=str(raw.get("property") or "").strip(), value=value,
               written=written, alike=[w for w in alike if w not in spelt])


def record_text(ep: Episode) -> str:
    lines = [f"Request: {ep.request}", f"Item: {ep.item}",
             "Requirements: " + ("; ".join(f"{r.property} = {r.value}" for r in ep.needs) or "(none)"),
             f"Budget: {ep.limit if ep.limit is not None else 'none'}"]
    if ep.changed_turn:
        lines.insert(1, "The shopper has changed some of this since: where the request and the lines below differ, only the "
                        "requirements and the budget below hold now.")
    if ep.rank_by:
        lines.append(f"Priority between fitting items: {ep.rank_by}")
    return "\n".join(lines)


def still_new(ep: Episode, said: str) -> Tuple[List[Dict[str, Any]], bool]:
    lines = [line for line in list(ep.new_by_line) + list(ep.limit_lines) if line and line in said]
    values = {low(v) for line in lines for v in ep.new_by_line.get(line, [])}
    return [r for r in ep.needs if low(r.value) in values], any(line in ep.limit_lines for line in lines)


def is_wish_value(ep: Episode, value: str) -> bool:
    words = set(map(base_form, tokens_of(value)))
    return bool(words) and any(words <= {base_form(w) for w in tokens_of(wish)} for wish in ep.wishes)


def record_stock(ep: Episode, product_id: Any, sku: Any, price: Any, in_stock: Any) -> None:
    if product_id is None or sku is None:
        return
    entry = ep.stock.setdefault((str(product_id), str(sku)), Rec())
    entry.turn = ep.turn
    if is_number(price):
        entry.price = float(price)
        entry.setdefault("first", float(price))
    if isinstance(in_stock, bool):
        entry.in_stock = in_stock


def absorb(ep: Episode, action: Dict[str, Any], observation: Dict[str, Any]) -> None:
    name = action["name"]
    if name in ("search", "filter"):
        query = low(action["args"].get("query")) if name == "search" else ""
        for row in observation.get("results") or []:
            if isinstance(row, dict) and row.get("product_id") and row.get("sku"):
                key = (str(row["product_id"]), str(row["sku"]))
                if query:
                    ep.hit_by.setdefault(key[0], set()).add(query)
                if key not in ep.rows:
                    ep.rows[key] = row
                    ep.row_seq.append(key)
                    ep.row_turn[key] = ep.turn
                if name == "filter" and action["args"].get("category"):
                    ep.filtered.setdefault(key, str(action["args"]["category"]))
                record_stock(ep, key[0], key[1], row.get("price"), row.get("in_stock"))
    elif name in ("view", "compare"):
        for page in ([observation] if name == "view" else observation.get("compared") or []):
            if isinstance(page, dict) and page.get("product_id"):
                ep.pages[str(page["product_id"])] = page
                ep.page_reads += 1

                for variant in page.get("variants") or []:
                    if isinstance(variant, dict):
                        record_stock(ep, page["product_id"], variant.get("sku"), variant.get("price"), variant.get("in_stock"))
    elif name == "inspect_stock":
        record_stock(ep, observation.get("product_id"), observation.get("sku"), observation.get("price"), observation.get("in_stock"))
    elif name == "add_to_cart":
        added = observation.get("added") if isinstance(observation.get("added"), dict) else None
        if added:
            key = (str(added.get("product_id")), str(added.get("sku")))
            if key not in ep.cart:
                ep.cart.append(key)
            record_stock(ep, key[0], key[1], added.get("price"), added.get("in_stock"))


def shelf_label(ep: Episode) -> str:
    pages = ep.pages
    if ep.shelf_memo[0] == len(pages):
        return ep.shelf_memo[1]
    request = f" {shelf_key(ep.request)} "
    said = f" {shelf_key(ep.limit_line)} " if ep.limit_line else ""
    seen: Dict[str, int] = {}
    told: Dict[str, int] = {}
    for page in pages.values():
        path = [str(label) for label in page.get("category_path") or []]
        if path and shelf_key(path[-1]) and f" {shelf_key(path[-1])} " in request:
            seen[path[-1]] = seen.get(path[-1], 0) + 1
        if path and said and shelf_key(path[-1]) and f" {shelf_key(path[-1])} " in said:
            told[path[-1]] = told.get(path[-1], 0) + 1
    own = {shelf_key(ep.category), shelf_key(ep.item)} - {""}
    best = max(seen, key=lambda label: (len(shelf_key(label).split()), shelf_key(label) in own, seen[label]), default="")
    ep.shelf_spoken = ""
    if told:
        written = " %s " % label_letters(ep.limit_line)
        spelled = [label for label in told if written.find(" %s " % label_letters(label)) >= 0]
        best = max(spelled or list(told), key=lambda label: (len(shelf_key(label).split()), told[label]))
        if spelled:
            ep.shelf_spoken = best
    ep.shelf_memo = (len(pages), best)
    return best


def label_letters(text: Any) -> str:
    return " ".join(tokens_of(low(text).replace("&", " and ")))


def on_shelf(ep: Episode, page: Dict[str, Any]) -> bool:
    named = shelf_label(ep)
    path = [str(label) for label in page.get("category_path") or []]
    if named and named == ep.shelf_spoken:
        return label_letters(named) in {label_letters(label) for label in path}
    if named:
        return bool(path) and shelf_key(path[-1]) == shelf_key(named) or label_letters(named) in {label_letters(label) for label in path}
    wanted = {shelf_key(ep.category), shelf_key(ep.item)} - {""}
    return bool(wanted & {shelf_key(label) for label in path})


def shelf_pages(ep: Episode) -> List[Dict[str, Any]]:
    on = [page for page in ep.pages.values() if on_shelf(ep, page)]
    return on if on else list(ep.pages.values())


def shelf_seen(ep: Episode) -> bool:
    stamp = (ep.page_reads, shelf_label(ep), ep.category, ep.item)
    if ep.shelved_memo[0] != stamp:
        ep.shelved_memo = (stamp, any(on_shelf(ep, p) for p in ep.pages.values()))
    return ep.shelved_memo[1]


def variant_entry(ep: Episode, key: Pick) -> Dict[str, Any]:
    page = page_of(ep, key)
    return next((v for v in page.get("variants") or [] if str(v.get("sku")) == key[1]), {})


def page_of(ep: Episode, key: Pick) -> Dict[str, Any]:
    return ep.pages.get(key[0]) or {}


def title_low(ep: Episode, key: Pick) -> str:
    return low(page_of(ep, key).get("title"))


def options_of(ep: Episode, key: Pick) -> Any:
    entry = variant_entry(ep, key)
    return entry.get("options")


def stock_of(ep: Episode, key: Pick) -> Rec:
    reading = ep.stock.get(key)
    return reading if reading else _NO_REC


def price_now(ep: Episode, key: Pick) -> Any:
    reading = stock_of(ep, key)
    return reading.price


def verdict_of(ep: Episode, key: Pick) -> Rec:
    verdict = ep.verdicts.get(key)
    return verdict if verdict else _NO_REC


PLAN_FORM = obj_form({
    "item": {"type": "string", "description": "The shopper's own words for the kind of thing, copied from the request exactly as written, without the article and without the requirements."},
    "category": {"type": "string", "description": "A store category, only when the shopper names one as a category; otherwise empty."},
    "requirements": {"type": "array", "description": "Each property the item itself must have, stated in the request.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "The name of the property in the shopper's words (colour, material, pattern, style, capacity, ...)."},
            "value": {"type": "string", "description": "The required value, as the shopper wrote it, with its unit."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "The same value written another way: the other spellings of the word (another country's spelling; joined, hyphenated or spaced); for an amount, the same amount in the other units and notations sellers use for this measure, converted exactly (with the decimals the conversion gives: a rounded figure is another amount), a whole number first when the conversion gives one. Empty when there is none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Other words sellers use for the same value: a plain synonym, a technical or trade word, an abbreviation, or a narrower kind that is still the value (a specific kind of the wanted material or type); never a part of it, a wider kind, or something that only goes with it. Empty when there is none."}},
        "required": ["property", "value"]}},
    "budget": {"type": "number", "description": "The most the shopper will pay; 0 when none is named."},
    "brand": {"type": "string", "description": "A brand the shopper requires; empty when none, and empty when a brand is only preferred or a first choice."},
    "priority": {"type": "string", "description": "What the shopper wants the most or the least of among the items that fit, in the shopper's words (for example the lowest price). Most requests name one: read the request again before leaving this empty."},
    "queries": str_list("Exactly six short catalogue searches (two to five words) that could return the item: the item words with the required values, with a synonym or another spelling of a value where one exists."),
    "priority_queries": str_list("When a priority is given: up to four more searches that reach the listings standing best by it; otherwise empty."),
    "doubted_pair": {"type": "array", "items": {"type": "string"}, "maxItems": 2,
                     "description": "When the shopper wishes for two things and doubts one item can have both: the two wishes, each as its value with what it describes (for example 'a leather strap', 'the Acme brand'). Empty otherwise."},
    "purposes": {"type": "array", "items": {"type": "string"}, "maxItems": 3,
                 "description": "Each use or recipient the request gives for the item, one entry each, in the shopper's words. Empty when it gives none."},
    "invitation": {"type": "string", "description": "The request's exact words that tell the assistant to put a question to the shopper before deciding (to ask, check or confirm with the shopper whether the purpose changes what the item needs); empty when the request holds no such instruction."},
    "look_at": {"type": "integer", "description": "When the request tells the assistant to open, compare or check at least some number of fitting options before choosing: that number; otherwise 0."},
    "backed_by": {"type": "string", "description": "When the request asks for the order to be backed or justified with facts seen on the listing: the one detail of the item it names outright besides the price and the stock (not one it offers only as an example), in the request's words; empty otherwise."},
    "open_properties": {"type": "array", "items": {"type": "string"}, "maxItems": 6,
                        "description": "Properties of this kind of item that the request does not settle and a shopper could still have a requirement about, the likeliest first, each in one to three plain words."},
}, ["item", "requirements", "budget", "priority", "queries", "doubted_pair", "purposes", "invitation", "look_at", "backed_by", "open_properties"])

PLAN_TEXT = """You are the order writer of a shopping assistant. A shopper has written one request for one item in an online store. You turn the request into the order record the assistant shops by, and fill the plan tool from the request's own words. The shopper trusts the assistant only if the item ordered meets every one of their requirements, and one requirement read wrongly, or left out, loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The request, word for word.

WHAT YOU RETURN
The plan tool: the item, the requirements, the budget, the brand, the priority, the doubted pair, the purposes, the invitation, look_at, backed_by, the properties still open and the searches.

HOW TO READ THE REQUEST - work through these steps in order.

Step 1 - The item.
- item: the words the request uses for the kind of thing, copied completely and exactly as written, keeping a leading word such as 'other' and any '&' or '/' (the store files its listings under such names). Never shorten them, and never put a broader or narrower kind in their place. When the name joins several kinds ('<kind> & <kind>', '<kind>/<kind>'), a detail that names one of those kinds is a requirement that picks the kind, never the item said again.
- category: a store category only when the request names one as a category; otherwise empty.

Step 2 - The requirements. Every detail the request gives about the item itself is a requirement. Go through these kinds of detail one by one and take every one the request gives:
 a. what the item is made of (its material, or the material of a named part of it);
 b. its colour;
 c. an amount with its unit: how much it holds, how big, long, wide, thick or heavy it is, how many pieces come together, how strong or powerful it is;
 d. its pattern, shape, style, finish, kind or type (a kind or type named for the item is a requirement);
 e. an occasion or use named together with the item as part of what it is;
 f. the make, model, size or thing the item must fit, match or work with;
 g. anything the item must include or contain.
For each requirement:
- property: the name of the property in the shopper's words, every word of it as they said it (a store files its facts under names of several words, and a name cut to one general word reads the wrong fact); when the request gives only the value, the plain name of that kind of detail (a colour word is a colour, what it is made of is its material, an amount is the measure its unit tells).
- value: the value in the fewest words - the word or the amount itself, an amount with its unit written in letters - without the property's name, without the item's name and without words such as must, required or essential.
- written: the same value written another way. For a word: its other spellings - another country's spelling of it, and the word joined, hyphenated or spaced as sellers write it. For an amount: the same amount in each other unit or notation sellers of this kind of item use for that measure, converted exactly - with the decimals the conversion gives, because a rounded figure is another amount and a listing that writes it does not state this one; when the amount converts to a whole number in another unit, that form comes first; and when sellers write the unit as a mark right after the figure, the amount with that mark as well.
- alike: other words sellers use for the same value: a plain synonym, a technical or trade word for it, an abbreviation sellers use, or a narrower kind that is still the value (a specific kind of the wanted material, type or style). Never a part of it, a wider kind, a neighbouring value or something that only goes with it. Leave either empty when there is none.
Rules:
- One phrase of the request gives one requirement: never split one phrase into two, never join two phrases into one.
- Not requirements: the budget, being in stock, the store's category, the priority, a brand that is only preferred, and why the shopper is buying (it comes in a sentence of its own). A value the request sets for a property of the item is a requirement whatever that property is called: a property's name never makes its value a mere wish. A sentence that says what the item has to match, fit, follow or go with (something the shopper already owns, uses or has planned) gives a purpose, not a requirement: it names no property and no value of the item.
- A request for one kind of thing nearly always carries at least one requirement: read it again before leaving the list empty.

Step 3 - Two doubted wishes (doubted_pair). A request sometimes names two things the shopper would like on top of what the item must have - usually a value of some property and a brand - and doubts, or leaves open, that one item offers both: a doubt said outright, or the second wish added as something further that may not be possible. The shopper will say which matters more when asked. Give the two wishes, each as its value with what it describes (the <value> <property>; the <maker> brand). The two wishes are not requirements: leave them out of requirements. Leave doubted_pair empty when the request names fewer than two such wishes: a single thing the shopper would merely like (one brand only preferred) is neither a requirement nor a pair, and two words of the item's own name are not two wishes. The priority is never a wish: a preferred brand beside the priority, or a requirement beside the priority, makes no pair.

Step 4 - The budget and the brand.
- budget: the most the shopper will pay, as a plain number; 0 when none is named.
- brand: a brand the shopper requires. A brand that is only preferred, or wanted only when there is one, leaves it empty.

Step 5 - The priority.
- priority: what the shopper wants the most or the least of among the items that fit - the most or the least of some quantity the items differ in, or the lowest price - in the shopper's words. Most requests name one, in a sentence of its own or beside the budget: never leave it out when the request has one. The spending limit itself is no priority: a request that only caps the price names none.
- priority_queries: when there is a priority, up to four searches that reach the listings standing best by it: the item words with the kind of amount such listings write.

Step 6 - Purposes and instructions.
- purposes: every use or recipient the request gives (what the item is for, whom it is for). Each can carry a need the shopper has not stated yet. A request often gives two - in two sentences, or in one sentence joined by a linking word, the second sometimes only as a further clause: give each as its own entry, in the shopper's own words for it, without the linking words, as a phrase that can follow the word 'for'. One purpose is one entry: never cut one purpose in two. A sentence that says what the item is meant for, or whom it is for, gives a purpose however it begins - leave none out. A clause that only voices a doubt, or a condition of the purchase itself, is not a purpose: a purpose says what the item is for or whom it is for. Two sentences that each give a purpose are two entries even when they sound alike (<a purpose>; <the same kind of purpose said in other words>): each can hold a need of its own.
- invitation: the request's exact words that tell the assistant to put a question to the shopper before deciding (to ask, check or confirm with the shopper whether the purpose changes what the item needs). A sentence that only gives the purpose, says the purpose may matter, or says what the item must be holds no such instruction: leave it empty.
- look_at: when the request tells the assistant to open, compare, check or go through at least some number of fitting options before choosing: that number; otherwise 0.
- backed_by: when the request asks for the order to be backed or justified with facts seen on the listing: the one detail of the item it names outright besides the price and the stock, in the request's words. Never the price or the stock, and never something it offers only as an example. Otherwise empty.

Step 7 - What is still open (open_properties). What the request leaves open about the item itself, in the order to ask about it. A shopper who holds one requirement back holds back something plain, whatever the kind of item: do not judge whether it sounds usual for this item.
- When a stated purpose itself points to a property of the item (how it has to look, what it has to hold, weigh or work with for that purpose), that property comes first.
- After it the list always runs in this order, leaving out only what the request already settles: the colour; then which type of the item it is, written as 'type of' and the item's main word or two (type of <item word>; never with 'and' or '&'); then the piece count (how many pieces come together); then the material; then the amounts this kind of item is sold by, each named by the measure itself and never by its unit. Nothing else goes ahead of these.
- Name each in one to four plain words; never a loose word that leaves open which measure or which kind is meant (a bare 'size' does).
- Leave out the quantity named as the priority, the brand, the budget, the category and stock.

Step 8 - Searches (queries). Exactly six searches as a shopper types them, two to five words each, built from the item words and the required values: the item words with one value, with another value, with a value's other spelling or synonym, with two values together. Write an amount the way listings do (the number joined to its unit)."""

JOB_PLAN = Job('plan', "The shopper's request, written down for shopping.", PLAN_TEXT, PLAN_FORM, 2048, (Fleet.glm, Fleet.glm, Fleet.luna))


def plan_signature(answer: Dict[str, Any]) -> Any:
    answer = answer or {}
    requirements = frozenset((low(r.get("property")), glued(r.get("value"))) for r in answer.get("requirements") or []
                             if isinstance(r, dict) and str(r.get("value") or "").strip())
    return (low(answer.get("item")), requirements, positive(answer.get("budget")), low(answer.get("brand")),
            frozenset(key_terms(str(answer.get("priority") or ""))), frozenset(low(w) for w in answer.get("doubted_pair") or [] if str(w).strip()),
            low(answer.get("category")), len([p for p in answer.get("purposes") or [] if str(p).strip()]))


def read_goal(ep: Episode) -> str:
    request = ep.request
    plan = consult_voted(ep, JOB_PLAN, f"The shopper's request:\n{request}", plan_signature) or {}
    if not [r for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]:
        again = consult(ep, JOB_PLAN, f"The shopper's request:\n{request}", second=True) or {}
        if again.get("requirements"):
            plan = {**plan, **{k: v for k, v in again.items() if v}} if plan else again
    ep.item = str(plan.get("item") or "").strip()
    ep.category = str(plan.get("category") or "").strip()
    if ep.category and not set(tokens_of(ep.category)) <= set(tokens_of(request)):
        ep.category = ""

    ep.needs = [make_need(r) for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]
    ep.needs = [Rec(r, stated=True) for r in ep.needs if not Words.deal_term.search(low(f"{r.property} {r.value}"))]
    given = real_purposes(ep, plan)
    uses = [low(use) for use in given]
    whole = low(" ".join(request.split()))
    rest = whole
    for use in uses:
        rest = rest.replace(use, " ")

    def same_root(a: str, b: str) -> bool:
        shared = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        return shared >= 5 and shared * 10 >= 7 * min(len(a), len(b))

    def only_the_use(value: str) -> bool:
        words = [w for w in tokens_of(low(value)) if len(w) >= 4]
        if not words or re.search(r"\d", value) or rest == whole:
            return False
        in_use = all(any(w == u or same_root(w, u) for use in uses for u in tokens_of(use)) for w in words)
        return in_use and not any(w == u or same_root(w, u) for w in words for u in tokens_of(rest))

    ep.needs = [r for r in ep.needs if not only_the_use(r.value)]

    def leads_a_use(value: str) -> bool:
        words = tokens_of(low(value))
        if len(words) != 1 or len(words[0]) < 4 or re.search(r"\d", value):
            return False
        leads = [tokens_of(use)[0] for use in uses if tokens_of(use)]
        return any(lead.endswith("ing") and (words[0] == lead or same_root(words[0], lead)) for lead in leads)

    ep.needs = [r for r in ep.needs if not leads_a_use(r.value)]
    purpose_words = [key_terms(use) for use in uses]
    ep.needs = [r for r in ep.needs if re.search(r"\d", r.value) or len(key_terms(r.value)) < 2
                               or not any(key_terms(r.value) <= words for words in purpose_words if words)]
    ep.tied_uses: List[str] = []
    for r in list(ep.needs):
        if len(r.value.split()) >= 3 and re.search(r"\b(?:i|me|my|we|our|us)\b", low(r.value)):
            ep.needs.remove(r)
            ep.tied_uses.append(r.value)
    for r in list(ep.needs):
        use = use_around(ep, request, r, uses)
        if use:
            ep.needs.remove(r)
            ep.tied_uses.append(use)
    ep.limit = positive(plan.get("budget"))
    if ep.limit is None:
        amounts = [float(m.replace(",", "")) for m in re.findall(r"(\d[\d,]*\.\d{2})", request)]
        ep.limit = max(amounts) if amounts else None
    ep.maker = str(plan.get("brand") or "").strip()
    ep.named_keys = [(m.group(1), m.group(2)) for m in re.finditer(r"(\d{6,})::([\w-]+)", request)]
    ep.rank_by = spoken_priority(plan.get("priority"), request)
    if ep.rank_by:
        most = name_set(ep.rank_by)
        ep.needs = [r for r in ep.needs if re.search(r"\d", r.value)
                             or not (name_set(r.value) - {"the", "a", "an"} <= most and name_set(r.property) & most)]
    queue_searches(ep, value_searches(ep) + list(plan.get("queries") or []))
    if ep.rank_by:
        queue_searches(ep, [q for q in plan.get("priority_queries") or [] if isinstance(q, str)][:4])
    pair = [" ".join(str(w).split()) for w in plan.get("doubted_pair") or [] if str(w).strip()][:2]
    purposes = [*given, *ep.tied_uses][:3]
    jot(ep, f"plan item={ep.item!r} requirements={ep.needs} budget={ep.limit} pair={pair} purposes={purposes} "
              f"priority={ep.rank_by!r} invitation={plan.get('invitation')!r} open={plan.get('open_properties')}")
    if not ep.query_queue:
        queue_searches(ep, [" ".join(tokens_of(request)[:5])])
    purposes = [p for i, p in enumerate(purposes) if not any(i != j and words_within(p, q) and (not words_within(q, p) or j < i)
                                                            for j, q in enumerate(purposes))]
    ep.uses = purposes
    try:
        ep.must_open = max(0, min(8, int(plan.get("look_at") or 0)))
    except (TypeError, ValueError):
        ep.must_open = 0
    backed = " ".join(str(plan.get("backed_by") or "").split())[:60]
    if key_terms(backed) and key_terms(backed) <= key_terms(request) | stem_set(request):
        ep.proof_detail = backed
    quoted = " ".join(str(plan.get("invitation") or "").split()).strip(" .\"'")
    from_invitation = ""
    asking = [w for w in tokens_of(low(quoted)) if len(w) >= 4]
    of_a_purpose = sum(any(same_root(w, u) or w == u for p in purposes for u in tokens_of(low(p))) for w in asking)
    apart = (len(quoted.split()) >= 2 and straight_quotes(quoted) in straight_quotes(request)
             and low(quoted.split()[0]) not in ("who", "whom", "whose", "which", "that")
             and not any(words_within(quoted, p) or words_within(p, quoted) for p in purposes)
             and of_a_purpose * 2 < max(1, len(asking)) and not Words.deal_term.search(low(quoted)))
    asks_me = r"\b(?:ask|check|confirm|consult|tell)\b[^.?!]{0,24}\bme\b|\blet me know\b|\bif that\b|\bjust say\b"
    hangs = r"\b(?:if|whether|should)\s+(?:that|this|it)\b"
    sentences = [straight_quotes(request[a:b]) for a, b in sentence_bounds(request)]
    ep.check_back = any(re.search(hangs, s) and re.search(asks_me, re.sub(hangs, " ", s)) for s in sentences)
    of_the_pair = any(key_terms(w) and key_terms(w) <= key_terms(quoted) for w in pair)
    if apart and len(purposes) < 2 and not re.search(asks_me, straight_quotes(quoted)) and not of_the_pair:
        words = quoted.split()
        start = next((i for i, w in enumerate(words) if low(w) in ("a", "an", "the", "my", "our") or (low(w).endswith("ing") and len(w) > 5)), None)
        if start is not None and len(words) - start >= 3:
            from_invitation = " ".join(words[start:])
            purposes = purposes + [from_invitation]
            ep.uses = purposes
            apart = False
    if len(purposes) < 2:
        purposes = purposes + extra_uses(ep, request, purposes, pair)[: 2 - len(purposes)]
    makers = [" ".join(w.split()[:-1]) for w in pair if tokens_of(w)[-1:] == ["brand"] and len(tokens_of(w)) >= 2]
    read_uses = purposes
    purposes = ep.uses = one_reason_each(ep, request, purposes, [], makers)
    ep.invited = apart and not purposes
    ep.expected_needs = max(1, min(2, len(purposes)))
    ep.use_due = ep.check_back
    line_up(ep, ["colour"] + [w for w in plan.get("open_properties") or [] if isinstance(w, str)])
    ep.ask_line.sort(key=lambda name: not re.search(r"colou?r", name))
    said = set(tokens_of(request))
    wishes = [[x for x in tokens_of(w) if x not in ("the", "a", "an", "of", "as", "its", "it", "to", "be", "with")] for w in pair]
    capitals = {w.lower() for w in re.findall(r"\b[A-Z][A-Z0-9]+\b", request)}
    spoken = all((words and sum(x in said for x in words) * 2 >= len(words)
                  and any(x in said and (len(x) >= 3 or x[0].isdigit() or x in capitals) for x in words))
                 or any(low(r.value) in low(wish) and line_carries(request, r.value) for r in ep.needs)
                 for words, wish in zip(wishes, pair))
    if len(pair) == 2 and spoken and len(" ".join(pair).split()) <= 16 and not pair_misread(ep, pair, read_uses, request):
        wished = low(" ".join(pair))
        ep.parked = [r for r in ep.needs if low(r.value) in wished]
        ep.needs = [r for r in ep.needs if low(r.value) not in wished]
        ep.pair_backup = Words.use_question
        if ep.maker and set(tokens_of(ep.maker)) <= set(tokens_of(wished)):
            ep.wish_maker, ep.maker = ep.maker, ""
        ep.wishes = list(pair)
        apart_from_pair = one_reason_each(ep, request, ep.uses, pair, makers)
        if apart_from_pair != ep.uses:
            ep.uses = apart_from_pair
            ep.expected_needs = max(1, min(2, len(ep.uses)))
        if not ep.wish_maker:
            maker = next((w for w in pair if tokens_of(w)[-1:] == ["brand"] and len(w.split()) >= 2), "")
            ep.wish_maker = " ".join(maker.split()[:-1]).strip(" ,.")
        ep.pair_ask = f"Which matters more to you: {pair[0]} or {pair[1]}?"
        if from_invitation in ep.uses:
            ep.uses = [use for use in ep.uses if use != from_invitation]
            ep.expected_needs = max(1, min(2, len(ep.uses)))
            jot(ep, f"the doubt beside the pair is no purpose: {from_invitation!r}")
        return ep.pair_ask
    if ep.invited or not ep.ask_line:
        return Words.use_question
    return ""


def real_purposes(ep: Episode, plan: Dict[str, Any]) -> List[str]:
    wishes = []
    for wish in plan.get("doubted_pair") or []:
        if str(wish).strip():
            wishes.append(" ".join(str(wish).split()))
    wishes = wishes[:2] if len(wishes) >= 2 else []
    values = [r.value for r in ep.needs if len(tokens_of(r.value)) <= 2 and not re.search(r"\d", r.value)]
    out, gone = [], []
    for entry in plan.get("purposes") or []:
        use = " ".join(str(entry).split())
        if not use:
            continue
        said_again = any(restates(use, value) and len(tokens_of(use)) - len(tokens_of(value)) <= 1 for value in values)
        part_of_wish = any(restates(use, wish) and not restates(wish, use) for wish in wishes)
        (gone if said_again or part_of_wish else out).append(use)
    if gone:
        jot(ep, f"purposes that only say a value again: {gone}")
    return out


def restates(use: str, value: str) -> bool:
    telling = [base_form(w) for w in tokens_of(low(use)) if len(w) >= 4] or [base_form(w) for w in tokens_of(low(use)) if len(w) >= 3]
    return bool(telling) and set(telling) <= {base_form(w) for w in tokens_of(low(value))}


def use_around(ep: Episode, request: str, requirement: Dict[str, Any], uses: List[str]) -> str:
    words = [w for w in tokens_of(low(requirement.value)) if len(w) >= 4]
    if not words or re.search(r"\d", requirement.value) or not uses:
        return ""
    named = {base_form(w) for w in tokens_of(ep.item) if len(w) >= 3}
    found = ""
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("’", "'").split())):
        said = tokens_of(sentence)
        if not all(w in said for w in words):
            continue
        if (re.search(r"\d", sentence) or {base_form(w) for w in said} & named
                or not any(len(key_terms(use) & key_terms(sentence)) >= 2 for use in uses)):
            return ""
        for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*", sentence):
            if not all(w in tokens_of(clause) for w in words):
                continue
            tokens = clause.strip(" .!").split()
            start = next((i for i, w in enumerate(tokens) if low(w).endswith("ing") and len(w) > 5), None)
            position = next((i for i, w in enumerate(tokens) if words[0] in low(w)), None)
            if start is None or position is None or start >= position:
                return ""
            found = " ".join(tokens[start:])
    return found


def extra_uses(ep: Episode, request: str, purposes: List[str], pair: List[str]) -> List[str]:
    known = [key_terms(p) for p in purposes]
    taken = [key_terms(r.value) for r in ep.needs] + [key_terms(w) for w in pair]
    priority = key_terms(ep.rank_by)
    named = key_terms(ep.item) | key_terms(ep.category) | {base_form(w) for w in tokens_of(ep.item) if len(w) >= 3}
    out: List[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("’", "'").split())):
        lead = re.match(r"(?:since|because|as)\s+(?:i'm|i am|we're|we are)\s+([^,]{8,80}),", low(sentence))
        if lead and low(lead.group(1)).split()[0].endswith("ing"):
            found = lead.group(1).strip()
            words = key_terms(found)
            if words and not words & named and not any(len(k & words) >= 2 for k in known) and not any(t and t <= words for t in taken):
                out.append(found)
                known.append(words)
        if re.search(r"\d", sentence) or sentence.rstrip().endswith("?"):
            continue
        for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*|\s+[—–-]{1,2}\s+", sentence):
            said = key_terms(clause)
            if (Words.deal_term.search(low(clause)) or any(len(k & said) >= 2 or (k and k <= said) for k in known)
                    or any(t and t <= said for t in taken) or len(priority & said) >= 2
                    or re.search(r"\b(?:ask|check|confirm|justify|order|choose|pick|select|find)\b", low(clause))):
                continue
            for link in re.finditer(r"\b(?:for|match(?:es|ing)?|follow(?:s|ing)?|correspond(?:s|ing)?|based on|goal is|purpose is|reason is|use is|meant|intended)\b", low(clause)):
                words = clause[link.end():].strip(" .!").split()
                start = next((i for i, w in enumerate(words) if low(w) in ("a", "an", "the", "my", "our")
                              or (low(w).endswith("ing") and len(w) > 5)), None)
                if start is None or len(words) - start < 3:
                    continue
                found = " ".join(words[start:])
                if key_terms(found) & named:
                    continue
                if not any(words_within(found, o) for o in out):
                    out.append(found)
                    known.append(key_terms(found))
                break
            else:
                doing = re.match(r"\s*(?:i'm|i am|we're|we are)\s+(?=[a-z]{3,}ing\b)", clause, re.I)
                found = clause[doing.end():].strip(" .!") if doing else ""
                if len(found.split()) >= 4 and not key_terms(found) & named and not any(words_within(found, o) for o in out):
                    out.append(found)
                    known.append(key_terms(found))
    if out:
        jot(ep, f"purposes the request gives besides: {out}")
    return out


def spoken_priority(priority: Any, source: str) -> str:
    text = " ".join(str(priority or "").split())
    words, have = key_terms(text), key_terms(source)
    if not words:
        return ""
    if re.search(r"\b(cheap|price|cost|expensive|afford)", low(text)):
        return text if words <= have else ""
    return text if words & have else ""


def words_within(inner: str, outer: str) -> bool:
    words = key_terms(inner)
    return bool(words) and words <= key_terms(outer)


def one_reason_each(ep: Episode, request: str, purposes: List[str], wishes: List[str], makers: List[str]) -> List[str]:
    text = straight_quotes(request)
    sentences = sentence_bounds(text)

    def sentence_at(place: Tuple[int, int]) -> str:
        return next((text[a:b] for a, b in sentences if a <= place[0] < b), "")

    def names(sentence: str, phrase: str, whole: bool) -> bool:
        words = [w for w in tokens_of(glued(phrase)) if w not in ("the", "a", "an")]
        core = words if whole or len(words) < 2 else words[:-1]
        said = stem_set(sentence)
        return bool(core) and all(base_form(w) in said for w in core)

    kept: List[Tuple[int, str, Optional[Tuple[int, int]]]] = []
    for index, use in enumerate(purposes):
        place = phrase_place(text, straight_quotes(use))
        sentence = sentence_at(place) if place is not None else ""
        if sentence and ((len(wishes) == 2 and all(names(sentence, w, False) for w in wishes))
                         or any(m and names(sentence, m, True) for m in makers)):
            jot(ep, f"no reason for buying in the sentence of the wishes or the maker: {use!r}")
            continue
        kept.append((index, use, place))
    groups: List[List[Tuple[int, str, Optional[Tuple[int, int]]]]] = []
    for entry in sorted((e for e in kept if e[2] is not None), key=lambda e: e[2][0]):
        if groups:
            span = (min(e[2][0] for e in groups[-1]), max(e[2][1] for e in groups[-1]))
            if one_clause(text, span, entry[2]):
                groups[-1].append(entry)
                continue
        groups.append([entry])
    groups += [[e] for e in kept if e[2] is None]
    groups.sort(key=lambda group: min(e[0] for e in group))
    out = []
    for group in groups:
        if len(group) == 1:
            out.append(group[0][1])
            continue
        start, end = min(e[2][0] for e in group), max(e[2][1] for e in group)
        out.append(text[start:end].strip(" ,;:"))
        jot(ep, f"one clause, one reason: {[e[1] for e in group]} -> {out[-1]!r}")
    return out


def sentence_bounds(text: str) -> List[Tuple[int, int]]:
    ends = [m.end() for m in re.finditer(r"[.!?]+(?=\s|$)", text)]
    return [(a, b) for a, b in zip([0] + ends, ends + [len(text)]) if text[a:b].strip()]


def root_alike(one: str, two: str) -> bool:
    if one == two or base_form(one) == base_form(two):
        return True
    shared = next((i for i, (x, y) in enumerate(zip(one, two)) if x != y), min(len(one), len(two)))
    return shared >= 5 and shared * 10 >= 7 * min(len(one), len(two))


def phrase_place(text: str, phrase: str) -> Optional[Tuple[int, int]]:
    spots = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"[a-z0-9]+", text)]
    words = re.findall(r"[a-z0-9]+", phrase)
    run, at = 0, 0
    for i in range(len(spots)):
        for j in range(len(words)):
            n = 0
            while i + n < len(spots) and j + n < len(words) and root_alike(spots[i + n][2], words[j + n]):
                n += 1
            if n > run:
                run, at = n, i
    if not words or run < max(min(2, len(words)), -(-3 * len(words) // 5)):
        return None
    return spots[at][0], spots[at + run - 1][1]


def one_clause(text: str, first: Tuple[int, int], second: Tuple[int, int]) -> bool:
    if second[0] <= first[1]:
        return True
    between = text[first[1]:second[0]]
    if len(between) > Asking.clause_gap or re.search(r"[.!?](?=\s|$)|;|\s[—–-]{1,2}\s", between) or re.search(Words.joins, between):
        return False
    return all(re.match(r"\s*" + Words.relative, text[first[1] + comma.end():]) for comma in re.finditer(",", between))


def pair_misread(ep: Episode, pair: List[str], purposes: List[str], request: str) -> bool:
    said = [key_terms(p) for p in purposes]
    priority = key_terms(ep.rank_by)
    named = key_terms(ep.item) | key_terms(ep.category)
    if all(key_terms(w) and key_terms(w) <= named for w in pair):
        return True
    values = [[base_form(x) for x in tokens_of(w)[:-1] or tokens_of(w)] for w in pair]
    if not any(all(words and 2 * sum(x in sentence for x in words) >= len(words) for words in values)
               for sentence in (stem_set(request[a:b]) | set(map(base_form, tokens_of(request[a:b]))) for a, b in sentence_bounds(request))):
        return True
    return any(any(key_terms(w) & s for s in said) or len(key_terms(w) & priority) >= 2 for w in pair)


def wish_need(ep: Episode, wish: str) -> Dict[str, Any]:
    words = tokens_of(wish)
    if len(words) >= 2 and words[-1] == "brand":
        return {"property": "brand", "value": " ".join(wish.split()[:-1]).strip(" ,.")}
    for r in ep.parked:
        if low(r.value) in low(wish):
            return {"property": r.property, "value": r.value, "written": list(r.written or []), "alike": list(r.alike or [])}
    return {"property": "requirement", "value": wish}


HEAR_FORM = obj_form({
    "adds": {"type": "array", "description": "Each requirement of the item the line states that was not known before.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "The property's name as the shopper said it, with every word of that name (the material of one part is named with the part)."},
            "value": {"type": "string", "description": "The value alone, as the shopper said it: an amount with its unit; never the property's own name, and never a word that only says it is needed."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "The same value written another way: the other spellings of the word (another country's spelling; joined, hyphenated or spaced); for an amount, the same amount in the other units and notations sellers use for this measure, converted exactly (with the decimals the conversion gives: a rounded figure is another amount), a whole number first when the conversion gives one. Empty when there is none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Other words sellers use for the same value: a plain synonym, a technical or trade word, an abbreviation, or a narrower kind that is still the value (a specific kind of the wanted material or type); never a part of it, a wider kind, or something that only goes with it. Empty when there is none."},
            "keeps_earlier": {"type": "boolean", "description": "True when the line adds this value on top of the value already required for the same property, so that both must hold; false when it puts this value in place of an earlier one, or the property had none."}},
        "required": ["property", "value", "written", "alike", "keeps_earlier"]}},
    "drops": str_list("Properties whose earlier requirement the line withdraws or puts another value in place of; never a property whose earlier value the line keeps beside a new one."),
    "budget": {"type": "number", "description": "A new spending limit the line states; 0 when it states none."},
    "priority": {"type": "string", "description": "What the line says matters most between fitting items; empty when nothing."},
    "asks": {"type": "boolean", "description": "True when the line asks the assistant something or expects an answer."},
    "about": {"type": "string", "description": "Only when the assistant had just asked about several properties and the line gives a value: the one of them that value belongs to, copied exactly as the assistant named it. Empty when it belongs to none of them or nothing was asked."},
    "about_change": {"type": "boolean", "description": "True when the line only reacts to the stock or the price of the chosen item having changed."},
    "queries": str_list("Up to six short catalogue searches that use what the line added (try a synonym or another spelling of the value too); empty when it added nothing."),
}, ["adds", "drops", "budget", "asks", "queries"])

HEAR_TEXT = """You are the order keeper of a shopping assistant. A shopper is being served, and the order record below holds what they want now. A new line from the shopper has arrived: fill the hear tool with exactly what this line changes in the record. The shopper trusts the assistant only if the item ordered meets every one of their requirements; one requirement read wrongly, or one dropped that still holds, loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The shopper's request, the item, the requirements now in force (property = value), the budget and the priority between fitting items; sometimes the question the assistant had just asked; then the shopper's new line.

WHAT YOU RETURN
The hear tool: adds, drops, budget, priority, asks, about, about_change and queries.

STEP 1 - WHAT KIND OF LINE IT IS. A line can be of more than one kind: then do every part. A line can hold several sentences: read them in order; about the same property, a later one overrides an earlier one.
 Case A - An answer. The assistant asked about something and the line gives a value: that is a requirement, add it. An answer takes nothing back unless it says so in words such as instead, no longer, forget, change, switch, replace. A second value for a property already required is a second requirement: add it with keeps_earlier true.
 Case B - A replacement. The line puts a new value in place of an earlier one, with words such as instead of, forget, no longer, switch, change, replace, rather than. Add the new value under the property it belongs to, and list that property under drops. Both halves are needed: when the line names the new value, never drop without adding it. The new requirement takes the line's own words for the property; when they differ from the name the record uses, list the record's name under drops.
 Case C - An addition. The line says the item must also have or be something: add it and drop nothing. When it is a further value for a property already required, keeps_earlier is true.
 Case D - A withdrawal. A value taken back with nothing in its place: only drop it.
 Case E - A new spending limit. The line names a new budget. Such a line often says again what the shopper still needs: a value already required, said again, is not new - it adds nothing and drops nothing. A value the line says STILL holds is never a drop, whatever else the line says, and it replaces nothing: when an earlier line already put another value in its place, the line is only out of date and changes nothing at all. But a value the line says is needed that is NOT among the requirements in force is new: add it, even when it is worded as something that still holds or as a question. A line that names a limit and then asks something is Case E with asks true.
 Case F - A choice between two wishes. The assistant had asked which of two wishes matters more: add the chosen wish as a requirement and drop nothing (the assistant sets the other wish aside itself) - even when the record seems to hold it already: the record sets a doubted wish aside until the shopper chooses, so the chosen wish is always new. A chosen maker is added with the property brand. An answer that keeps both wishes adds both; one that names neither wish and gives some other detail adds that detail.
 Case G - The stock or the price. The line reacts to the chosen item having sold out or changed price: about_change is true. It adds nothing unless it also states a requirement.
 Case H - Nothing new. The line only confirms, thanks, asks the assistant to go on, or repeats the spending limit, the store's category for the item or a value already among the requirements in force: nothing changes. When such a line ends with a question - it asks to have the item or a value confirmed - nothing changes and asks is true. But a line worded as a confirmation, a reminder or a question that names a value the item must be or have which is NOT among the requirements in force states a new requirement: add it as in Case C, with asks true when it wants the value confirmed. Take such a value as the shopper wrote it, however short, coded or unfamiliar it looks: never decide it is not a real value.

STEP 2 - EACH REQUIREMENT THE LINE STATES. A requirement is one property of the item with the value it must have. Sentences put the two parts in either order and in many shapes: read each sentence for its grammar, not for the order of its words.
 2a. A value said to be of some type or kind: that type or kind, with all its words, is the property, and the thing said to be of it is the value - never the other way round.
 2b. A value said to be included, present, contained or required: the value is the thing included. Words such as included, present, required, essential or needed are never the value. The words naming what kind of thing it is (often just before the value) are the property.
 2c. The item, or a named part of it, said to have or include a value: the property is that item's or part's own name for the kind of thing included (or the part's name), never a bare word such as includes.
 2d. The value may come before the property's name or after it, joined by a word such as as, for or of: the value is the thing the item must be or have, and the property is what kind of detail it is.

STEP 3 - THE PROPERTY. Use the shopper's own full name for the property, with every word of that name (the line's words for a kind, a part or a measure, together with its 'type' or 'material' when the line says it). Never cut the name to one general word (type, kind, size, style, fit, feature, includes) when the line names it more fully, and never put a name of your own in its place. When the line gives only the value, name the property by what the value is: a colour word is a colour, what a thing is made of is its material, an amount is the measure its unit tells. The property never repeats the value's own words.

STEP 4 - THE VALUE. The value alone, in the fewest words: no verb (must be, has to be, needs, include, contain, come in), no article, no word of the property's own name, nothing about why it is wanted. Keep every word that names the value, also a word it shares with the item's name (a kind word followed by the item word names one kind of the item: keep both words). An amount keeps its number and its unit as the shopper wrote them; when the line gives only a number for a property already required with a unit, the value takes that unit.

STEP 5 - written AND alike.
- written: other ways sellers write the same value. For a word: another country's spelling of it, and the word joined, hyphenated or spaced. For an amount: the same amount in each other unit or notation sellers of this kind of item use for that measure, converted exactly - with the decimals the conversion gives, as a rounded figure is another amount - the whole-number form first when the conversion gives one; a standard figure by its short name or by its full figures.
- alike: other words sellers use for the same value: a plain synonym, a technical or trade word for it, an abbreviation, or a narrower kind that is still the value (a specific kind of the wanted material, type or style). Never a part of it, a wider kind, a neighbouring value or something that only goes with it.
- Leave either empty when there is none.

STEP 6 - WHAT IS NEVER A REQUIREMENT. Being in stock, available or ready; the budget; the store's category; why the shopper buys or whom it is for. Leave these out of adds.

STEP 7 - drops. Only properties whose earlier value the line itself takes back or replaces, named as the record names them. Never a property the line does not speak of, and never one because the line is about something else.

STEP 8 - THE OTHER FIELDS.
- budget: a new spending limit the line itself states; 0 when it states none. A price the line mentions for an item, or a change in a price, is not a budget.
- priority: what the line says matters most between fitting items; empty when it says nothing of that.
- asks: true when the line puts a question to the assistant or asks to have something confirmed; a remark that needs no answer is false.
- about: only when the assistant had just asked about several properties and the line gives a value: the one of them that value belongs to, copied as the assistant named it.
- about_change: true when the line reacts to the stock or the price of the chosen item having changed.
- queries: searches of two to five words that combine the item's words with each value just added; empty when nothing was added."""

JOB_HEAR = Job('hear', "What the shopper's new line changes.", HEAR_TEXT, HEAR_FORM, 2048, (Fleet.glm, Fleet.glm, Fleet.luna))


def take_lines(ep: Episode) -> Tuple[bool, bool]:
    changed = asks = False
    while ep.inbox:
        line = ep.inbox.pop(0)
        parts = [part.strip() for part in line.split("\n") if part.strip()]
        if len(parts) > 1:
            ep.inbox[:0] = parts
            continue
        before = [(r.property, r.value) for r in ep.needs]
        held, changed_so_far = list(ep.needs), changed
        limit_before = ep.limit
        said = f"{record_text(ep)}\n\n"
        if ep.waiting_answer and ep.last_ask:
            said += f"The assistant had just asked: {ep.last_ask}\n"
        said += f"The shopper's new line:\n{line}"
        if ep.waiting_answer and only_limit(ep, line):
            heard = with_lists(None)
            if line != ep.limit_line:
                ep.limit_line, ep.shelf_memo = line, (-1, "")
        else:
            heard = with_lists(consult(ep, JOB_HEAR, said))
            if ep.first_key is not None and not ep.waiting_answer:
                heard = after_cart_reading(ep, heard, said, line)
            if (ep.waiting_answer and ep.pair_pending and ep.wishes
                    and not any(isinstance(a, dict) and is_wish_value(ep, str(a.get("value") or "")) for a in heard.get("adds") or [])
                    and sum(1 for wish in ep.wishes if key_terms(wish) & key_terms(line)) == 1):
                again = with_lists(consult(ep, JOB_HEAR, said, second=True))
                if any(isinstance(a, dict) and is_wish_value(ep, str(a.get("value") or "")) for a in again.get("adds") or []):
                    heard = again
                if not any(isinstance(a, dict) and is_wish_value(ep, str(a.get("value") or "")) for a in heard.get("adds") or []):
                    chosen = next(wish for wish in ep.wishes if key_terms(wish) & key_terms(line))
                    heard["adds"] = [a for a in heard.get("adds") or [] if isinstance(a, dict)] + [wish_need(ep, chosen)]
                    jot(ep, f"the chosen wish taken from the line by code: {chosen!r}")

            swap = re.search(r"\binstead of\b", low(line))

            def real_adds(reading: Dict[str, Any]) -> List[Dict[str, Any]]:
                kept = []
                for a in reading.get("adds") or []:
                    value = low(a.get("value")) if isinstance(a, dict) else ""
                    if not isinstance(a, dict):
                        continue
                    if re.fullmatch(Words.needed, value):
                        continue
                    named = {w for n in ep.asked_names[-4:] for w in name_set(n)}
                    if ep.waiting_answer and value and (name_set(value) <= named or name_set(value) == name_set(ep.item)):
                        continue
                    if swap and value and value in low(line)[swap.end():] and value not in low(line)[:swap.start()]:
                        continue
                    kept.append(a)
                return kept
            found = [a for a in heard.get("adds") or [] if isinstance(a, dict)]
            if (len(real_adds(heard)) < len(found) or (ep.waiting_answer and not found)
                    or any(value_is_name(ep, a) for a in found)
                    or (not found and Words.swap.search(low(line)) and (heard.get("drops") or not ep.waiting_answer))):
                again = with_lists(consult(ep, JOB_HEAR, said, second=True))
                if real_adds(again):
                    heard = again
            if any(isinstance(a, dict) and re.fullmatch(Words.needed, low(a.get("value"))) for a in heard.get("adds") or []):
                mended = []
                for a in heard["adds"]:
                    words = str(a.get("property") or "").split() if isinstance(a, dict) else []
                    if words and re.fullmatch(Words.needed, low(a.get("value"))) and len(words) >= 2 and line_carries(line, words[-1]):
                        a = dict(a, property=" ".join(words[:-1]), value=words[-1])
                    mended.append(a)
                heard["adds"] = mended
            if heard.get("adds") and not real_adds(heard) and ep.waiting_answer:
                said_so = re.search(r"\bthe ([a-z0-9 \-]+?) (?:is|are) (?:required|needed|necessary|essential|a must)\b", low(line))
                named = name_set(ep.item) | {w for n in ep.asked_names[-4:] for w in name_set(n)}
                left = [w for w in tokens_of(said_so.group(1)) if base_form(w) not in named and w not in ("of", "a", "an")] if said_so else []
                asked_for = next((n for n in reversed(ep.asked_names[-4:]) if name_set(n) & name_set(said_so.group(1))), "") if said_so else ""
                if left and len(left) <= 3 and asked_for:
                    heard["adds"] = [{"property": asked_for, "value": " ".join(left)}]
            if heard.get("adds"):
                heard["adds"] = real_adds(heard)
        answering, ep.waiting_answer = ep.waiting_answer, False
        nothing = answering and not any(heard.get(k) for k in ("adds", "drops", "budget", "priority", "about_change"))
        if nothing and len(ep.now_names) == 2:
            heard["asks"] = False
        given = replaced = 0
        withdrawn = []
        held_before = list(ep.needs)
        if heard.get("about_change") is True:
            heard["budget"] = 0
        beside = {low(a.get("property")) for a in heard.get("adds") or [] if isinstance(a, dict) and a.get("keeps_earlier") is True}
        drops = [] if answering and not Words.swap.search(low(line)) else (heard.get("drops") or [])
        for name in [n for n in drops if low(n) not in beside]:
            named, _, said_value = str(name).partition("=") if "=" in str(name) else str(name).partition(":")
            named, said_value = low(named).strip(), low(said_value).strip()
            kept = [r for r in ep.needs if low(r.property) != named
                    or (said_value and not same_value_text(r.value, said_value) and glued(r.value) != glued(said_value))
                    or not (line_names(line, r) or (Words.swap.search(low(line)) and filed_under_new(ep, r, heard.get("adds") or [])))]
            changed = changed or len(kept) != len(ep.needs)
            replaced += len(ep.needs) - len(kept)
            withdrawn += [r for r in ep.needs if r not in kept]
            ep.needs = kept
        added = [low(a.get("value")) for a in heard.get("adds") or [] if isinstance(a, dict) and str(a.get("value") or "").strip()
                 and not Words.deal_term.search(low(f"{a.get('property')} {a.get('value')}"))]
        if Words.swap.search(low(line)) and not withdrawn:
            new_names = [a for a in heard.get("adds") or [] if isinstance(a, dict) and a.get("keeps_earlier") is not True
                         and not any(name_set(a.get("property")) == name_set(r.property) for r in ep.needs)]
            filed = [r for r in ep.needs if new_names and filed_under_new(ep, r, new_names)]
            if len(filed) == 1:
                ep.needs = [r for r in ep.needs if r is not filed[0]]
                withdrawn += filed
                replaced += 1
                changed = True
        if heard.get("drops") and added and not withdrawn:
            said = stem_set(line)
            gone = [r for r in ep.needs if low(r.value) not in added and stem_set(r.value)
                    and stem_set(r.value) <= said and line_carries(line, r.value)
                    and not re.search(r"\bstill\b[^.!?]*" + re.escape(low(r.value)), low(line))]
            if len(gone) == 1:
                ep.needs = [r for r in ep.needs if r is not gone[0]]
                withdrawn += gone
                replaced += 1
                changed = True
        if withdrawn and not added:
            for old in withdrawn:
                was = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", low(old.value).strip())
                if not was:
                    continue
                others = [m for m in re.finditer(r"(?<![a-z0-9.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", low(line))
                          if unit_match(unit_form(m.group(2)), unit_form(was.group(2))) and float(m.group(1)) != float(was.group(1))]
                if len({float(m.group(1)) for m in others}) == 1:
                    heard["adds"] = list(heard.get("adds") or []) + [{"property": old.property, "value": f"{others[0].group(1)} {was.group(2)}"}]
                    jot(ep, f"the line's own new amount for {old.property!r}: {others[0].group(1)} {was.group(2)}")
        for add in heard.get("adds") or []:
            if not isinstance(add, dict) or not str(add.get("value") or "").strip():
                continue
            new = make_need(add)
            p_words, v_words = tokens_of(low(new.property)), tokens_of(low(new.value))
            if (len(p_words) >= 2 and len(v_words) >= 2 and p_words[-1] == v_words[-1] in ("type", "kind") and not re.search(r"\d", new.value)
                    and not set(p_words[:-1]) & set(v_words[:-1])):
                new.property, new.value = new.value, " ".join(p_words[:-1])
            elif (len(p_words) >= 2 and p_words[-1] == "type" and not re.search(r"\d", new.value)
                    and re.search(r"\b" + re.escape(low(new.value)) + r"\s+type\b", low(line))):
                new.property, new.value = f"{low(new.value)} type", " ".join(p_words[:-1])
            if value_is_name(ep, new):
                prop = r"\s+".join(re.escape(w) for w in tokens_of(low(new.property)))
                of = re.search(r"\bthe ([a-z][a-z \-]{1,40}?) (?:must|has to|have to|should|needs? to) be (?:of |made of )?(?:the |a |an )?(?:[a-z\-]+ ){0,3}?" + prop + r"\b", low(line))
                thing = [w for w in tokens_of(of.group(1)) if base_form(w) not in name_set(ep.item)] if of else []
                if not thing or len(thing) > 3:
                    jot(ep, f"left out a reading whose value is its property's own name: {new.property} = {new.value}")
                    continue
                new.value = " ".join(thing)
                jot(ep, f"value read from the line for {new.property!r}: {new.value}")
            if (not re.search(r"colou?r", low(new.property)) and not re.search(r"\d", new.value)
                    and not re.search(r"\b(?:type|kind)\b", low(new.property))):
                own, tokens = name_set(ep.item), low(new.value).split()
                rest = [w for i, w in enumerate(tokens)
                        if not (("-" in w and base_form(w.split("-")[0]) in own) or (i == len(tokens) - 1 and i > 0 and base_form(w) in own))]
                if rest and len(rest) < len(tokens):
                    new.value = " ".join(rest)
            if Words.deal_term.search(low(f"{new.property} {new.value}")):
                continue
            if not line_carries(line, new.value):
                continue
            if not re.search(r"\d", new.value) and any(words_within(new.value, purpose) for purpose in ep.uses):
                continue
            stands_now = next((now for now, before in ep.replaced.items() if low(before) == low(new.value)), None)
            if stands_now is not None and not line_carries(line, stands_now):
                for held_one in held_before:
                    if (low(held_one.property) == low(new.property) or low(held_one.value) == low(stands_now)) \
                            and held_one not in ep.needs:
                        ep.needs.append(held_one)
                        withdrawn = [w for w in withdrawn if w is not held_one]
                        replaced = max(0, replaced - 1)
                        jot(ep, f"out of date: {new.property} = {new.value} said to still hold; {held_one.value!r} stands")
                continue
            new.property = shelf_named(ep, new, line)
            same = next((r for r in ep.needs if low(r.property) == low(new.property)), None)
            if same is not None and same_value_text(same.value, new.value):
                continue
            if same is None and any(same_value_text(r.value, new.value) for r in ep.needs):
                continue
            if same is not None and answering and not line_names(line, same):
                new.property, same = "requirement", None
            if same is not None and add.get("keeps_earlier") is True and not answering:
                new.also, same = same.value, None
            if same is not None and answering and not Words.swap.search(low(line)):
                old_words = set(tokens_of(low(same.value)))
                new_words = set(tokens_of(low(new.value)))
                if old_words and new_words and (old_words < new_words or new_words < old_words):
                    if new_words < old_words:
                        continue
                    ep.needs.remove(same)
                    ep.first_needs = [r for r in ep.first_needs if low(r.value) != low(same.value)]
                else:
                    new.also = same.value
                same = None
            if same is not None:
                ep.needs.remove(same)
                replaced += 1
                withdrawn.append(same)
            else:
                given += 1
            old = {glued(w) for r in withdrawn for w in [r.value] + list(r.written or []) + list(r.alike or [])}
            for kind in ("written", "alike"):
                if isinstance(new.get(kind), list):
                    new[kind] = [w for w in new[kind] if glued(str(w)) not in old]
            if answering and ep.pair_pending and is_wish_value(ep, new.value):
                new.chosen = True
            instead_of = [r for r in withdrawn if low(r.property) == low(new.property)] or (withdrawn if len(withdrawn) == 1 else [])
            unit_before = re.fullmatch(r"\d+(?:\.\d+)?\s*([a-z][a-z ]*)", low(instead_of[0].value).strip()) if instead_of else None
            if unit_before and re.fullmatch(r"\d+(?:\.\d+)?", new.value.strip()):
                new.value = f"{new.value.strip()} {unit_before.group(1).strip()}"
                new.filed = False
            if instead_of and low(instead_of[0].value) != low(new.value):
                ep.replaced[low(new.value)] = instead_of[0].value
                ep.reading_memo.clear()
            ep.needs.append(new)
            changed = True
            if "brand" in low(new.property) and new.chosen:
                ep.maker, ep.maker_picked = ep.wish_maker or new.value, True
            if "brand" in low(new.property):
                requeue_filters(ep)
                queue_searches(ep, [f"{new.value} {ep.item}", new.value], first=True)
        if answering and ep.pair_pending and ep.parked and any(
                r not in ep.parked and not is_wish_value(ep, r.value) and line_carries(line, r.value) for r in held):
            back = [r for r in ep.parked if not any(same_value_text(r.value, x.value) for x in ep.needs)]
            ep.needs = [r for r in ep.needs if r in held] + back + [r for r in ep.needs if r not in held]
            ep.first_needs += [Rec(r) for r in back if r.stated]
            ep.parked = []
            changed = changed or bool(back)
        if sorted((low(p), low(v)) for p, v in before) == sorted((low(r.property), low(r.value)) for r in ep.needs):
            ep.needs, changed, given, replaced = held, changed_so_far, 0, 0
        else:
            ep.new_by_line[line] = [r.value for r in ep.needs if r not in held]
            fresh_names = {low(r.property) for r in ep.needs if r not in held}
            gone_names = [r.property for r in withdrawn if r not in ep.needs and low(r.property) not in fresh_names]
            if gone_names:
                ep.gone_by_line[line] = list(dict.fromkeys(gone_names))
        budget = positive(heard.get("budget"))
        if budget is not None and not has_figure(line, budget):
            budget = None
        if budget is not None and any(abs(budget - float(price_now(ep, k) or -1.0)) < 0.005 for k in ep.cart):
            budget = None
        if budget is not None and budget != ep.limit:
            lowered_limit = ep.limit is None or budget < ep.limit
            ep.limit, changed = budget, True
            ep.limit_lines.add(line)
            if lowered_limit:
                requeue_filters(ep)
        if spoken_priority(heard.get("priority"), line) and not (answering and ep.pair_pending):
            ep.rank_by, changed = spoken_priority(heard.get("priority"), line), True
            ep.figures, ep.figure_unit = {}, ""
        moved = [(r.property, r.value) for r in ep.needs] != before or ep.limit != limit_before
        wants_reply = heard.get("asks") is True and heard.get("about_change") is not True
        asked_back = heard.get("asks") is True and not any(heard.get(k) for k in ("adds", "drops", "budget", "priority"))
        spoke_of_else = replaced > 0 or ep.limit != limit_before or heard.get("about_change") is True or asked_back
        if replaced > 0 or ep.limit != limit_before or (moved and not answering):
            ep.moved = True
        was_answer = answering and not spoke_of_else
        if (wants_reply or (moved and not was_answer)) and line not in ep.owed:
            ep.owed.append(line)
        if answering:
            book_answer(ep, line, given, spoke_of_else=spoke_of_else)
        ep.withdrawn |= {glued(r.value) for r in withdrawn if r not in ep.needs}
        if changed:
            ep.changed_turn = ep.turn
            gone_words = [set(tokens_of(glued(r.value))) for r in withdrawn if r not in ep.needs]
            kept_words = {w for v in value_terms(ep) for w in tokens_of(v)}
            gone_words = [words - kept_words for words in gone_words if words - kept_words]
            if gone_words:
                ep.query_queue = [q for q in ep.query_queue if not any(words <= set(q.split()) for words in gone_words)]
            if given or replaced:
                if ep.first_key is not None:
                    ep.widened = False
                ep.fresh_looks = 2
                ep.shelf_word_pos = 0
                ep.writer_queue = []
            queue_searches(ep, value_searches(ep) + list(heard.get("queries") or []), first=True)
            ep.search_allowance = max(ep.search_allowance, len(ep.sent) + 16)
            ep.writer_rounds = 0
            ep.read_allowance = max(ep.read_allowance, len(ep.pages) + 40)
            ep.figure_allowance = max(ep.figure_allowance, len(ep.figures) + 3 * Caps.vet_batch)
            ep.reader_allowance = max(ep.reader_allowance, ep.reader_judged + 36)
        jot(ep, f"heard {line[:80]!r} -> adds={heard.get('adds')} drops={heard.get('drops')} budget={heard.get('budget')} asks={heard.get('asks')}"
                  + (f" about={heard.get('about')!r}" if heard.get("about") else ""))
        if heard.get("asks") and not heard.get("about_change"):
            asks = True
            ep.awaiting_reply = line
        if heard.get("about_change") is True and ep.last_reply and ep.last_reply[0] == ep.turn and ep.reply_repeats < 2:
            ep.reply_repeats += 1
            for said_line in ep.last_reply[1].split("\n"):
                text = said_line[2:] if said_line.startswith("- ") else said_line
                if text.strip() and text not in ep.owed:
                    ep.owed.append(text)
            ep.last_reply = None
    return changed, asks


def shelf_named(ep: Episode, need: Rec, line: str) -> str:
    words, said, value = name_set(need.property), name_set(line), name_set(need.value)
    if not words or words <= said:
        return need.property
    best, most = need.property, 0
    for label, (_, entries, _) in label_spread(ep).items():
        extra = name_set(label) - words
        if words < name_set(label) and extra <= said and not extra & value and len(extra) > most:
            best, most = ep.label_names.get(label) or label_as_said(label, entries), len(extra)
    if most:
        jot(ep, f"heard {need.property!r} named as the shelf names it: {best!r}")
    return best


def after_cart_reading(ep: Episode, heard: Dict[str, Any], said: str, line: str) -> Dict[str, Any]:
    if not any(heard.get(k) for k in ("adds", "drops", "budget", "priority", "about_change")) and may_consult(ep):
        again = with_lists(consult_one(ep, Fleet.luna, JOB_HEAR, said))
        kept = [a for a in again.get("adds") or [] if isinstance(a, dict) and str(a.get("value") or "").strip()
                and line_carries(line, str(a["value"]))]
        if kept or positive(again.get("budget")) is not None:
            jot(ep, f"read again: {line[:60]!r} -> adds={[(a.get('property'), a.get('value')) for a in kept]} budget={again.get('budget')}")
            heard = dict(again, adds=kept)
    shaped = []
    for add in heard.get("adds") or []:
        if isinstance(add, dict) and not re.search(r"\d", str(add.get("value") or "")):
            value = {base_form(w) for w in tokens_of(low(add.get("value")))}
            words = tokens_of(low(add.get("property")))
            rest = [w for w in words if base_form(w) not in value and w not in ("for", "of", "the", "a", "an", "with", "in", "to", "its")]
            if value and value <= {base_form(w) for w in words} and rest:
                add = dict(add, property=" ".join(rest))
        shaped.append(add)
    return dict(heard, adds=shaped)


def take_lines_quiet(ep: Episode) -> None:
    if ep.inbox:
        take_lines(ep)


def only_limit(ep: Episode, line: str) -> bool:
    if ep.limit is None or f"{ep.limit:.2f}" not in line.replace(",", ""):
        return False
    figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", line.replace(",", ""))]
    if any(abs(figure - ep.limit) > 0.005 for figure in figures):
        return False
    return all(not line_names(line, r) for r in ep.needs + ep.parked)


def filed_under_new(ep: Episode, requirement: Dict[str, Any], adds: List[Any]) -> bool:
    pages = shelf_pages(ep)
    for add in adds:
        if not isinstance(add, dict) or not str(add.get("property") or "").strip() or low(add.get("property")) == low(requirement.property):
            continue
        probe = Rec(property=str(add["property"]), value=requirement.value, written=[], alike=[], filed=True)
        related = labels_for(ep, probe)[0]
        for page in pages:
            for label, value in facts_for(ep, page, probe):
                if label in related and any(entry_carries(ep, entry, probe, label) for entry in fact_entries(value)):
                    return True
    return False


def same_value_text(one: Any, other: Any) -> bool:
    def form(text: Any) -> str:
        return " ".join(base_form(w) for w in tokens_of(glued(text)))
    return form(one) == form(other)


def line_names(line: str, requirement: Dict[str, Any]) -> bool:
    said = stem_set(line) | name_set(line)
    named = name_set(requirement.property)
    if named and named <= said:
        return True
    return any(set(form.split()) <= said for form in forms_of(requirement) if form)


def value_is_name(ep: Episode, add: Any) -> bool:
    numeric = isinstance(add, dict) and bool(re.search(r"\d", str(add.get("value") or "")))
    if numeric or not isinstance(add, dict):
        return False
    value = {base_form(w) for w in tokens_of(low(add.get("value")))}
    name = {base_form(w) for w in tokens_of(low(add.get("property")))}
    if not re.search(r"[&,/+]|\band\b", low(ep.item)):
        name |= {base_form(w) for w in tokens_of(low(ep.item))}
    return bool(value) and value <= name


def exchanges(ep: Episode) -> List[Tuple[str, str]]:
    out = []
    for entry in ep.transcript:
        wrote = " ".join(str((a.get("args") or {}).get("content") or "").strip() for a in entry.get("tool_calls") or [] if a.get("name") == "message").strip()
        result = entry.get("environment_result")
        said = result.get("user_message") if isinstance(result, dict) else None
        line = str(said.get("content") or "").strip() if isinstance(said, dict) else ""
        if line:
            out.append((wrote, line))
    return out


def words_so_far(ep: Episode) -> str:
    out = [f'Request: "{ep.request}"']
    try:
        for number, (wrote, line) in enumerate(exchanges(ep), start=1):
            out.append(f'{number}. ' + (f'The assistant wrote: "{wrote[:400]}" - the shopper: "{line[:600]}"' if wrote else f'The shopper: "{line[:600]}"'))
    except Exception:
        pass
    return "\n".join(out)


def tag_text(text: Any, limit: int) -> str:
    return " ".join(str(text or "").split())[:limit].replace("<", "(").replace(">", ")")


def tagged_exchanges(ep: Episode) -> str:
    out = [f"<request>{tag_text(ep.request, 2000)}</request>"]
    turns = []
    try:
        for number, (wrote, line) in enumerate(exchanges(ep), start=1):
            said = f"<assistant>{tag_text(wrote, 400)}</assistant>" if wrote else ""
            turns.append(f'<turn number="{number}">{said}<shopper>{tag_text(line, 600)}</shopper></turn>')
    except Exception:
        turns = []
    out.append("<conversation>" + ("\n" + "\n".join(turns) + "\n" if turns else "") + "</conversation>")
    return "\n".join(out)


SCOUT_FORM = obj_form({
    "queries": str_list("Ten new searches, each from a different direction, of one to six words."),
}, ["queries"])

SCOUT_TEXT = """You are the search planner of a shopping assistant. The assistant is looking for the store listing that meets every requirement of the shopper, and you write its next catalogue searches.

WHAT YOU ARE GIVEN
The request, the requirements and the budget, the searches already sent, and the titles of listings read so far.

HOW THE STORE'S SEARCH WORKS
It ranks listings by how many words of the search their text carries, the title counting most, and shows ten listings for a search. A listing is reached only by a search whose words it carries: the words of the searches decide which listings can be found at all, and searches that share most of their words bring back the same listings.

WHAT YOU RETURN
Ten searches that go in different directions - not ten rewordings of one search.

THE DIRECTIONS - cover as many as fit the request:
1. The kind of item as sellers name it in titles: the words the titles seen use for what each article is, other names for the same kind of item, a wider name and a narrower one.
2. One required value with a name for the item, for each value in turn; then two values together. Never stack every value into one search.
3. A value as sellers write it in other ways: another word with the same meaning, another spelling, an amount written joined to its unit and apart from it, the same amount in another unit.
4. The required values without any name for the item: listings that state them whatever they call the item.
5. The shopper's use, or the person the item is for, in the words a seller would put in a title.
6. The main title words of a listing seen that came close, with the value it did not state.
7. A value the shopper has just changed or added, or a lower limit: the new value first, with the item's names, in several of the forms above.
8. The store's own words for a value, when the request shows them: those words with the item's names, and with the other values.
9. The item's own names alone, or with one word the titles seen use often, and no value at all: a listing that states a value only in its variants or its facts carries none in its title, and a search with the value ranks it below listings that do.
10. A colour, a pattern or a size is most often named only in a variant: search the item with the other values, then read the variants.

RULES
- Mix short searches of one or two words with longer ones of four to six words.
- Never send a search again in another order or with a filler word added: it brings back the same listings.
- When the searches already sent share most of their words, go in the directions they have not tried.
- Write an amount as listings write it, joined to its unit, in one search; apart from it in another."""

JOB_SCOUT = Job('search_plan', 'New catalogue searches.', SCOUT_TEXT, SCOUT_FORM, 1024, (Fleet.glm, Fleet.glm, Fleet.luna))

CLIMB_FORM = obj_form({
    "queries": str_list("Up to eight new searches of two to six words each, different from those tried."),
}, ["queries"])

CLIMB_TEXT = """You write catalogue searches for a shopping assistant. A shopper wants, among the store listings that meet every requirement, the one that stands best by a priority of theirs (the most of something, the largest, the longest, ...). The assistant has found some fitting listings; you write searches that could reach fitting listings that stand better still.

WHAT YOU ARE GIVEN
The request, the requirements, the priority, the best figures found so far with the words of the listings that carry them, and the searches already tried.

HOW TO WRITE THEM
1. Listings state such a figure in their title or variant name. A search that carries a figure written the way a listing writes it brings up the listings that state it - and sellers write it both joined to its unit and apart from it, which the store treats as different words. So write searches made of the item words, the required values and a figure for the priority that is better than the best found so far: several steps beyond it, one figure per search, some written joined and some apart.
2. A title that lists several amounts lists the variants sold under it: when such a title shows an amount better than the best found, search that title's main words with that amount and the required values.
3. Add one search with the words sellers use for the better end of that priority.
4. Keep every search short; never repeat a search already tried."""

JOB_CLIMB = Job('search_better', "Catalogue searches for listings that stand better by the shopper's priority.", CLIMB_TEXT, CLIMB_FORM, 1024, (Fleet.glm, Fleet.glm, Fleet.luna))

CLIMB_LATE = """
5. A fitting listing need not be the kind of item the request names: the store files other kinds of item on the same shelf, and the shelves and titles of the fitting listings show them. Write some searches with another item word taken from those titles or shelves, and some with no item word at all - only the required values and a better figure.
6. Write each required value as listings print it: the number both apart from its word and joined to it ('<n> pcs' and '<n>pcs'), and an amount or a duration also in the other unit listings commonly print it in."""

JOB_CLIMB_LATE = Job('search_better', "Catalogue searches for listings that stand better by the shopper's priority.",
                     CLIMB_TEXT + CLIMB_LATE, CLIMB_FORM, 1024,
                     (Fleet.glm, Fleet.glm, Fleet.luna))

SYN_FORM = obj_form({
    "words": {"type": "array", "items": {"type": "string"}, "description": "Up to six, the most usual first; empty when there is none."}}, ["words"])

SYN_TEXT = """You help a shopping assistant search a store. A shopper wants a certain value for a property of an item. List the other words or spellings that sellers use in listing titles and variant names for that same value.
- Take: synonyms and other spellings of a word; the same amount in other units and notations.
- Leave out: a part of it, a shade of it, a wider or a narrower kind of it. Only words that mean the same value.
- Up to six, the most usual first; empty when there is none."""

JOB_SYN = Job('words', 'Other words sellers use for a value.', SYN_TEXT, SYN_FORM, 1024, (Fleet.glm, Fleet.glm, Fleet.luna))

NEAR_TEXT = """You help a shopping assistant that has found no store listing printing the value a shopper wants for a property of an item. Stores often print a neighbouring word instead, for a value most buyers still count as the wanted one. List such words, as sellers print them in listing titles and variant names.
- Take: for a colour, a tone named by a word of its own that most buyers file under the wanted colour's family; for a material or a type, a narrower kind of it that most buyers accept as it; an adjective form of the wanted word.
- Leave out: the wanted word itself and its plain spellings, a wider kind, a close but different value, a value most buyers file under another family or kind, and anything that only goes with the value.
- Up to eight single words or short phrases, the most usual first; empty when there is none."""

NEAR_PICK = """The listings print these words for the property instead: {printed}.
List only those of these words that name a tone, a narrower kind or another spelling of {value} which most buyers count as {value}. Leave out every word that names another {prop}, however close, and every word that is not a {prop}. Empty when none."""

JOB_NEAR = Job('near_words', 'Neighbouring words sellers print for a value.', NEAR_TEXT, SYN_FORM, 1024, (Fleet.glm, Fleet.glm, Fleet.luna))


def queue_searches(ep: Episode, queries: List[Any], first: bool = False) -> None:
    fresh = []
    for query in queries:
        text = low(" ".join(str(query or "").split())[:Caps.query_chars])
        if text and text not in ep.sent and text not in ep.query_queue and text not in fresh:
            fresh.append(text)
    ep.query_queue = fresh + ep.query_queue if first else ep.query_queue + fresh


def value_terms(ep: Episode) -> List[str]:
    out = []
    for requirement in ep.needs:
        named = name_set(requirement.property)
        words = tokens_of(glued(requirement.value))
        if re.search(r"\d[.,]\d", requirement.value):
            words = [w.strip(".,;:()") for w in glued(requirement.value).split() if w.strip(".,;:()")]
        kept = [w for w in words if base_form(w) not in named]
        if re.search(r"\d", requirement.value) and not re.search(r"\d", " ".join(kept)):
            kept = words
        if kept and not re.search(r"\d", " ".join(kept)) and all(len(w) <= 3 for w in kept):
            kept = []
        out.append(" ".join(kept or words))
    return out


def item_terms(ep: Episode) -> List[str]:
    return [w for w in tokens_of(ep.category or ep.item) if len(w) >= 3 and w not in ("and", "the", "for", "with", "other")]


def spellings_of(requirement: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for form in [requirement.value] + list(requirement.written or []):
        if not clipped(form, requirement.value) and glued(form) not in [glued(f) for f in out]:
            out.append(form)
    return out


def value_searches(ep: Episode) -> List[str]:
    values, item = value_terms(ep), ep.category or ep.item
    label = answering_label(ep)
    if label and values and low(label) != low(item):
        queue_searches(ep, [f"{' '.join(values)} {label}", f"{values[-1]} {label}"])
    if not values or not item:
        return [item] if item else []
    every, newest = " ".join(values), values[-1]
    out = [f"{every} {item}", f"{newest} {item}", f"{values[0]} {item}"]
    head = (item_terms(ep) or [""])[-1]
    apart = re.sub(r"(\d)([a-z])", r"\1 \2", every)
    if apart != every:
        out[1:1] = [f"{apart} {item}"] + ([f"{apart} {head}"] if head and len(item.split()) > 1 else [])
        newest_apart = re.sub(r"(\d)([a-z])", r"\1 \2", newest)
        if newest_apart != newest and len(values) > 1:
            out.append(f"{newest_apart} {item}")
    for requirement in ep.needs:
        for other in spellings_of(requirement)[1:4]:
            if glued(other) != glued(requirement.value):
                turned = " ".join(glued(other if r is requirement else r.value) for r in ep.needs)
                out.append(f"{turned} {item}")
    out += [f"{every} {w}" for w in item_terms(ep)[:3]]
    if len(values) >= 2:
        out.append(every)
    out += [f"{newest} {w}" for w in item_terms(ep)[:2]]
    earlier = " ".join(values[:-1])
    whole = " ".join(tokens_of(glued(ep.needs[-1].value)))
    if whole and not re.search(r"\d", whole):
        head, _, tail = whole.rpartition(" ")
        turned = tail[:-1] if tail.endswith("s") and len(tail) > 3 else tail + "s"
        forms = ([whole] if whole != newest else []) + [f"{head} {turned}".strip()]
        out[3:3] = [" ".join(f"{earlier} {form} {item}".split()) for form in forms]
    for requirement in reversed(ep.needs):
        rest = " ".join(glued(r.value) for r in ep.needs if r is not requirement)
        for other in (requirement.alike or [])[:2]:
            if glued(other) != glued(requirement.value):
                out.append(" ".join(f"{rest} {glued(other)} {item}".split()))
    if len(values) >= 2:
        out += [f"{glued(v)} {item}" for v in values]
        if len(values) >= 3:
            out += [" ".join(glued(v) for j, v in enumerate(values) if j != i) + f" {item}" for i in range(len(values))]
    return out


def new_amount_searches(ep: Episode) -> List[str]:
    newest = list(ep.new_by_line.values())[-1] if ep.new_by_line else []
    requirement = next((r for r in ep.needs if r.value in newest and re.search(r"\d", str(r.value))), None)
    if requirement is None:
        return []
    forms = [glued(f) if i == 0 else " ".join(low(f).split()) for i, f in enumerate(spellings_of(requirement)) if re.search(r"\d", f)][:3]
    limit = ep.limit
    titles = [row.get("title") for k, row in ep.rows.items() if k in ep.filtered
              and (limit is None or not isinstance(row.get("price"), (int, float)) or row["price"] <= limit)]
    titles += [p.get("title") for p in ep.pages.values() if on_shelf(ep, p)]
    known = set(item_terms(ep)) | {w for f in forms for w in tokens_of(f)}
    counts: Dict[str, int] = {}
    for title in titles:
        for word in set(tokens_of(title)):
            if len(word) >= 4 and not re.search(r"\d", word) and word not in known:
                counts[word] = counts.get(word, 0) + 1
    words = [w for w, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n >= 2][:4]
    return [f"{w} {forms[0]}" for w in words] + [f"{w} {f}" for f in forms[1:3] for w in words[:2]]


def common_title_words(ep: Episode, count: int, skip: int = 0) -> List[str]:
    titles = [ep.rows[k].get("title") for k in ep.filtered if k in ep.rows]
    titles += [p.get("title") for p in ep.pages.values() if on_shelf(ep, p)]
    if len(titles) < 3:
        return []
    known = set(item_terms(ep)) | {w for v in value_terms(ep) for w in tokens_of(glued(v))}
    counts: Dict[str, int] = {}
    first_seen: Dict[str, int] = {}
    for title in titles:
        for word in set(tokens_of(title)):
            if len(word) >= 4 and not re.search(r"\d", word) and word not in known:
                counts[word] = counts.get(word, 0) + 1
                first_seen.setdefault(word, len(first_seen))
    least = max(2, len(titles) // 12)
    common = [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], first_seen[kv[0]])) if n >= least]
    return common[skip: skip + count]


def shelf_searches(ep: Episode, count: int) -> List[str]:
    titles = [ep.rows[k].get("title") for k in ep.filtered if k in ep.rows]
    titles += [p.get("title") for p in ep.pages.values() if on_shelf(ep, p)]
    if len(titles) < 3 or not ep.needs:
        return []
    known = set(item_terms(ep)) | {w for v in value_terms(ep) for w in tokens_of(glued(v))}
    counts: Dict[str, int] = {}
    first_seen: Dict[str, int] = {}
    for title in titles:
        for word in set(tokens_of(title)):
            if len(word) >= 4 and not word.isdigit() and word not in known:
                counts[word] = counts.get(word, 0) + 1
                first_seen.setdefault(word, len(first_seen))
    least = max(2, len(titles) // 12)
    common = [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], first_seen[kv[0]])) if n >= least]
    chosen = common[ep.shelf_word_pos: ep.shelf_word_pos + count]
    ep.shelf_word_pos += len(chosen)
    every, newest = " ".join(value_terms(ep)), value_terms(ep)[-1]
    head = (item_terms(ep) or [""])[-1]
    out = ([f"{w} {every}" for w in chosen] + [f"{w} {every} {head}" for w in chosen[: count // 2]]
           + [f"{w} {newest}" for w in chosen[: count // 2]])
    spelt = " ".join(glued(next((w for w in r.written or [] if not clipped(w, r.value) and not re.search(r"\d", w)
                                     and glued(w) != glued(r.value)), r.value)) for r in ep.needs)
    if spelt != every:
        out[1:1] = [f"{w} {spelt}" for w in chosen[:2]]
    apart = re.sub(r"(\d)([a-z])", r"\1 \2", every)
    if apart != every:
        out[1:1] = [f"{w} {apart}" for w in chosen[:3]]
    return out


def printed_forms(ep: Episode, requirement: Dict[str, Any]) -> List[str]:
    texts = [str((ep.rows.get(k) or {}).get("title") or "") for k in ep.filtered if k in ep.rows]
    for page in ep.pages.values():
        if on_shelf(ep, page):
            texts.append(str(page.get("title") or ""))
            texts += [str(v.get("options") or "") for v in page.get("variants") or [] if isinstance(v, dict)]
            texts += [str(v) for v in (page.get("facts") or {}).values()]
    value = low(requirement.value).strip()
    found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", value)
    seen: Dict[str, int] = {}
    if found:
        figure, unit = float(found.group(1)), found.group(2)
        for text in texts:
            for number, name in re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")(?![a-z0-9])", low(text)):
                if name == unit or not unit_match(unit, name):
                    continue
                amount = figure
                if amount > 0 and abs(float(number) - amount) < 1e-9:
                    form = f"{amount:g}{name}" if len(name) <= 3 else f"{amount:g} {name}"
                    seen[form] = seen.get(form, 0) + 1
    else:
        words = [w for w in tokens_of(value) if len(w) >= 4]
        for text in texts:
            for word in set(tokens_of(text)):
                for w in words:
                    if word != w and typo_apart(word, w) and not word.isdigit():
                        form = " ".join(word if x == w else x for x in tokens_of(value))
                        seen[form] = seen.get(form, 0) + 1
    return [form for form, _ in sorted(seen.items(), key=lambda kv: -kv[1])][:3]


def printed_searches(ep: Episode) -> List[str]:
    item = ep.category or ep.item
    head = (item_terms(ep) or [""])[-1]
    out: List[str] = []
    for requirement in ep.needs:
        rest = " ".join(glued(r.value) for r in ep.needs if r is not requirement)
        for form in printed_forms(ep, requirement):
            tag = f"{low(requirement.value)}|{form}"
            if tag in ep.print_used:
                continue
            ep.print_used.add(tag)
            out += [f"{rest} {form} {item}", f"{rest} {form} {head}" if head else "", f"{form} {item}", f"{rest} {form}" if rest else ""]
    return [" ".join(q.split()) for q in out if q.strip()]


def store_word_searches(ep: Episode) -> List[str]:
    item = ep.category or ep.item
    head = (item_terms(ep) or [""])[-1]
    out = []
    for requirement in ep.needs:
        rest = " ".join(glued(r.value) for r in ep.needs if r is not requirement)
        for form in (list(requirement.store or []) + list(requirement.sought or []))[:4]:
            out += [f"{rest} {form} {item}", f"{form} {head}", f"{rest} {form}"]
    return [" ".join(q.split()) for q in out if q.strip()]


def sweep_searches(ep: Episode, round_number: int) -> List[str]:
    values = [v for v in value_terms(ep) if v]
    head = (item_terms(ep) or [""])[-1]
    out: List[str] = []
    if round_number == 0:
        out += store_word_searches(ep)
        if len(values) >= 2:
            out.append(" ".join(values))
        out += [f"{values[i]} {values[j]}" for i in range(len(values)) for j in range(i + 1, len(values))]
        out += [f"{v} {head}" for v in values if head and head not in v.split()]
    words = common_title_words(ep, 8, skip=8 * round_number)
    out += [f"{w} {head}" for w in words if head] + words[:3]
    return out


def maker_sweeps(ep: Episode, count: int) -> List[Dict[str, Any]]:
    label = answering_label(ep)
    if not (label and can(ep, "filter")) or ep.limit is None or ep.maker:
        return []
    makers: Dict[str, int] = {}
    for page in ep.pages.values():
        brand = str(page.get("brand") or "").strip()
        if brand and on_shelf(ep, page) and low(brand) not in Words.no_maker:
            makers[brand] = makers.get(brand, 0) + 1
    out = []
    for brand, _ in sorted(makers.items(), key=lambda kv: -kv[1]):
        tag = f"maker|{low(label)}|{low(brand)}"
        if tag in ep.sent:
            continue
        ep.sent.add(tag)
        out.append(act("filter", category=label, brand=brand, max_price=ep.limit, in_stock=True, k=10))
        if len(out) >= count:
            break
    return out


def fitting_titles(ep: Episode) -> List[str]:
    return list(dict.fromkeys(title_low(ep, k) for k in ep.verdicts if words_fit(ep, k)))


def kin_left(ep: Episode) -> bool:
    return len(ep.kin_used) < 6 and any(title not in ep.kin_used for title in fitting_titles(ep))


def kin_searches(ep: Episode) -> List[str]:
    every = " ".join(value_terms(ep))
    out = []
    seeds = [k for k in ep.verdicts if words_fit(ep, k)]
    seeds += [k for k, row in ep.rows.items() if k not in ep.verdicts and k[0] not in ep.pages and ep.needs
              and all(text_says(row.get("title"), r) for r in ep.needs)][:2]
    for key in seeds:
        page = ep.pages.get(key[0]) or ep.rows.get(key) or {}
        title = low(page.get("title"))
        if not title or title in ep.kin_used or len(ep.kin_used) >= 6:
            continue
        ep.kin_used.add(title)
        neighbour_filters(ep, key)
        words = tokens_of(title)
        if len(words) < 2:
            continue
        out += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {ep.item} {' '.join(words[:3])}"]
        if len(words) > 10:
            out.append(f"{every} {' '.join(words)}")
        options = " ".join(tokens_of(options_of(ep, key)))
        if options:
            out.append(f"{options} {' '.join(words[:10])}")
        brand = low(page.get("brand"))
        if brand and brand not in Words.no_maker:
            out.append(f"{every} {brand} {ep.item}")
        out.append(f"{every} {' '.join(words[:2])}")
        elsewhere = {w for row in ep.rows.values() if low(row.get("title")) != title for w in tokens_of(row.get("title"))}
        own = sorted((w for w in dict.fromkeys(words) if len(w) >= 5 and not w[0].isdigit() and w not in elsewhere), key=len, reverse=True)
        if own:
            out.append(own[0])
    return out


def near_kin_searches(ep: Episode) -> List[str]:
    fresh = {low(v) for values in ep.new_by_line.values() for v in values}
    if not fresh:
        return []
    new_words = " ".join(glued(r.value) for r in ep.needs if low(r.value) in fresh)
    out: List[str] = []
    for key, verdict in ep.verdicts.items():
        met = (verdict.met or [])[: len(ep.needs)]
        if not verdict.kind_ok or len(met) < len(ep.needs) or all(met):
            continue
        missing = [r for x, r in zip(met, ep.needs) if not x]
        if not all(low(r.value) in fresh for r in missing):
            continue
        title = title_low(ep, key)
        if not title or title in ep.near_used or len(ep.near_used) >= 8:
            continue
        ep.near_used.add(title)
        words = tokens_of(title)
        if len(words) >= 2:
            out += [f"{new_words} {' '.join(words[:10])}", f"{new_words} {' '.join(words[:5])}"]
    return out


def neighbour_filters(ep: Episode, key: Pick) -> None:
    page = page_of(ep, key)
    label = str((page.get("category_path") or [""])[-1] or "").strip()
    if not label or not can(ep, "filter") or ep.limit is None:
        return
    brand = str(page.get("brand") or "").strip()
    wanted = [brand] if brand and low(brand) not in Words.no_maker else []
    if shelf_key(label) != shelf_key(answering_label(ep)):
        wanted.append("")
    for make in wanted:
        tag = f"friends|{low(label)}|{low(make)}"
        if tag not in ep.sent and len(ep.sent) < ep.search_allowance:
            ep.sent.add(tag)
            ep.filter_queue.append(act("filter", category=label, brand=make or None, max_price=ep.limit, in_stock=True, k=10))


def variant_searches(ep: Episode) -> List[str]:
    out = []
    for key, verdict in list(ep.verdicts.items()):
        if len(ep.variant_probed) >= 4:
            break
        if not verdict.kind_ok or verdict.by != "words" or not ep.needs:
            continue
        levels = [level_of(ep, key, r) for r in ep.needs]
        off = [r for r, level in zip(ep.needs, levels) if level < 1]
        rest = [level for r, level in zip(ep.needs, levels) if level >= 1]
        if not off or len(rest) != len(ep.needs) - len(off):
            continue
        if any(need_kind(ep, r) not in ("colour", "amount") for r, level in zip(ep.needs, levels) if level < 1):
            continue
        title = title_low(ep, key)
        if not title or title in ep.variant_probed:
            continue
        ep.variant_probed.add(title)
        words = " ".join(tokens_of(title)[:10])
        for requirement in off:
            for word in [glued(requirement.value)] + list(requirement.alike or [])[:2]:
                out.append(f"{word} {words}")
    return out


def guessed_labels(ep: Episode) -> List[str]:
    base = ep.category or ep.item
    if not base:
        return []

    def plural(word: str) -> str:
        if word.endswith("s"):
            return word
        if re.search(r"(x|ch|sh)$", word):
            return word + "es"
        if re.search(r"ife$", word):
            return word[:-2] + "ves"
        if re.search(r"(?:[lr]f|[oe]af)$", word):
            return word[:-1] + "ves"
        if re.search(r"[^aeiou]y$", word):
            return word[:-1] + "ies"
        return word + "s"

    out = []
    parts = base.split()
    for skip in range(min(3, len(parts))):
        phrase = " ".join(parts[skip:])
        if skip and not re.match(r"[A-Za-z]{3}", phrase):
            continue
        last = re.sub(r"([A-Za-z]+)(\W*)$", lambda m: plural(m.group(1)) + m.group(2), phrase)
        every = re.sub(r"([A-Za-z]+)(?=\s*(?:&|/|,|\band\b)|\W*$)", lambda m: plural(m.group(1)), phrase)
        out += [phrase, last, every] if not skip else [last]
    return list(dict.fromkeys(out))


def answering_label(ep: Episode) -> str:
    named = shelf_label(ep)
    if named:
        return named
    if ep.filtered:
        return next(iter(ep.filtered.values()))
    wanted = {shelf_key(ep.category), shelf_key(ep.item)} - {""}
    for page in ep.pages.values():
        for label in page.get("category_path") or []:
            if shelf_key(label) in wanted:
                return str(label)
    return ""


def price_step_filters(ep: Episode, count: int = 4) -> List[Dict[str, Any]]:
    label = answering_label(ep)
    if not (label and can(ep, "filter")) or ep.limit is None:
        return []
    out = []
    for share in (0.7, 0.45, 0.25, 0.12, 0.85, 0.55, 0.35, 0.18, 0.08, 0.04):
        tag = f"filter|{low(label)}|{share}"
        if tag not in ep.sent and len(out) < count and len(ep.sent) < ep.search_allowance:
            ep.sent.add(tag)
            out.append(act("filter", category=label, max_price=round(ep.limit * share, 2), in_stock=True, k=10))
    return out


def requeue_filters(ep: Episode) -> None:
    brand = next((r.value for r in ep.needs if "brand" in low(r.property)), None)
    label = answering_label(ep)
    for category in ([label] if label else guessed_labels(ep)[:2]):
        ep.filter_queue.append(act("filter", category=category, brand=brand, max_price=ep.limit, in_stock=True, k=10))
    if brand:
        ep.filter_queue.append(act("filter", brand=brand, max_price=ep.limit, in_stock=True, k=10))


def take_searches(ep: Episode, room: int) -> List[Dict[str, Any]]:
    out = ep.filter_queue[:room] if can(ep, "filter") else []
    ep.filter_queue = ep.filter_queue[len(out):] if out else []
    while (ep.writer_queue or ep.query_queue and len(ep.sent) < ep.search_allowance) and len(out) < room:
        query = (ep.writer_queue or ep.query_queue).pop(0)
        if query in ep.sent:
            continue
        ep.sent.add(query)
        ep.search_log.append(query)
        out.append(act("search", query=" ".join(query.replace('"', " ").split()), k=10, in_stock=True))
    return out


def searches_stale(ep: Episode) -> bool:
    log = ep.novelty[-Caps.stale_turns:]
    return len(log) >= Caps.stale_turns and all(new < Caps.stale_share * max(1, shown) for new, shown in log)


def writer_searches(ep: Episode, why: str = "") -> List[str]:
    if (ep.writer_rounds >= Caps.writer_rounds or not may_consult(ep) or short_of_time(ep) or hunt_turns(ep) <= Turns.kept + 2
            or ep.writer_turn == ep.turn):
        return []
    ep.writer_rounds += 1
    ep.writer_turn = ep.turn
    seen = list(dict.fromkeys(str(p.get("title") or "")[:90] for p in ep.pages.values()))[-25:]
    fitting = any(k not in ep.dropped_keys for k in ranked_keys(ep))
    text = (f"{record_text(ep)}\n\nSearches tried:\n" + "\n".join(ep.search_log[-40:])
            + ("\n\nTitles seen:\n" if fitting else "\n\nTitles seen (none meets every requirement):\n") + "\n".join(seen)
            + (f"\n\n{why}" if why else ""))
    answers = consult_writers(ep, JOB_SCOUT, text)
    lists = [[q for q in with_lists(answer)["queries"] if isinstance(q, str) and q.strip()][:12] for answer in answers]
    taken = {query_key(q) for q in list(ep.sent) + ep.writer_queue}
    out = []
    for place in range(max((len(one) for one in lists), default=0)):
        for one in lists:
            query = low(" ".join(one[place].split())[:Caps.query_chars]) if place < len(one) else ""
            words = query_key(query)
            if words and words not in taken:
                taken.add(words)
                out.append(query)
    jot(ep, f"new searches from {len(lists)} writers: {out}")
    return out


def send_writer_searches(ep: Episode) -> bool:
    spent = False
    for _ in range(Caps.writer_turns):
        if not ep.writer_queue or ep.closed or hunt_turns(ep) <= Turns.kept + 1 or short_of_time(ep):
            break
        half = ep.per_turn // 2
        opens = pages_to_read(ep, half * Turns.batch)[:half]
        searches = take_searches(ep, ep.per_turn - len(opens))
        if not searches:
            break
        send_turn(ep, opens + searches)
        take_lines_quiet(ep)
        settle_verdicts(ep)
        spent = True
    if spent and not ep.closed and hunt_turns(ep) > Turns.kept and not short_of_time(ep):
        opens = pages_to_read(ep, ep.per_turn * Turns.batch, allowance=len(ep.pages) + 60)
        if opens:
            send_turn(ep, opens[: ep.per_turn])
            take_lines_quiet(ep)
        settle_verdicts(ep)
    return spent


def fresh_directions(ep: Episode, why: str = "") -> bool:
    if (ep.writer_rounds >= Caps.writer_rounds or hunt_turns(ep) <= Turns.kept + 2 or short_of_time(ep) or not may_consult(ep)
            or ep.writer_turn == ep.turn):
        return False
    planned = writer_searches(ep, why)
    taken = {query_key(q) for q in list(ep.sent) + ep.writer_queue + planned}
    extra = []
    for query in shelf_searches(ep, 4) + kin_searches(ep):
        query = low(" ".join(str(query or "").split())[:Caps.query_chars])
        if query and query_key(query) not in taken and len(extra) < 6:
            taken.add(query_key(query))
            extra.append(query)
    if not planned and not extra:
        return False
    ep.writer_queue = planned + ep.writer_queue + extra
    return send_writer_searches(ep)


def round_of_searches(ep: Episode, room: int, fitting: List[Any], enough: int) -> List[Dict[str, Any]]:
    if ep.fresh_looks <= 0 and not ep.writer_queue and searches_stale(ep):
        ep.writer_queue = writer_searches(ep, "The latest searches brought back mostly listings already seen.")
    told_new = shelf_searches(ep, 8) if ep.fresh_looks > 0 and len(fitting) < enough else []
    if told_new:
        ep.fresh_looks -= 1
        named = [q for q in (low(" ".join(str(v).split())[:Caps.query_chars]) for v in printed_searches(ep) + near_kin_searches(ep) + value_searches(ep)) if q and q not in ep.sent]
        named = list(dict.fromkeys(named))[: room // 2]
        queue_searches(ep, told_new, first=True)
        ep.query_queue = named + [q for q in ep.query_queue if q not in named]
        return take_searches(ep, room)
    queue_searches(ep, kin_searches(ep), first=True)
    queue_searches(ep, printed_searches(ep), first=True)
    if len(fitting) < enough:
        queue_searches(ep, variant_searches(ep), first=True)
    if len(ep.query_queue) < room // 2:
        queue_searches(ep, shelf_searches(ep, 6))
    searches = [] if ep.writer_queue else price_step_filters(ep, room // 2)
    return searches + take_searches(ep, room - len(searches))


def row_promise(ep: Episode, key: Pick) -> float:
    row = ep.rows.get(key) or {}
    title = stem_set(row.get("title"))
    score = 4.0 if key in ep.filtered else 0.0
    for requirement in ep.needs:
        need = stem_set(requirement.value)
        others = [stem_set(form) for form in list(requirement.written or []) + list(requirement.alike or [])]
        if need and need <= title or any(other and other <= title for other in others):
            score += 3
        elif need & title:
            score += 1
    score += sum(1 for w in {base_form(w) for w in item_terms(ep)} if w in title)
    if ep.near_sent and ep.near_sent & (ep.hit_by.get(key[0]) or set()):
        score += 6
    if ep.first_key is not None and ep.climb_best is not None and row_beats(ep, key):
        score += 8
    if low(row.get("title")) in fitting_titles(ep) or low(row.get("title")) in ep.variant_probed:
        score += 20
    elif "-" in key[1] and key[1].rsplit("-", 1)[0] in {k[1].rsplit("-", 1)[0] for k in ep.verdicts if "-" in k[1] and words_fit(ep, k)}:
        score += 20
    return score + (50 if ep.named_keys and key in ep.named_keys else 0)


def pages_to_read(ep: Episode, limit: int, allowance: Optional[int] = None) -> List[Dict[str, Any]]:
    allowance = ep.read_allowance if allowance is None else allowance
    unopened = [k for k in ep.row_seq if k[0] not in ep.pages and (buyable(ep, k) or slightly_over(ep, k, Reach.read))]
    if ep.named_keys:
        unopened = [k for k in ep.named_keys if k[0] not in ep.pages] + [k for k in unopened if k in ep.named_keys]
    named = [stem_set(r.value) for r in changed_needs(ep) if not re.search(r"\d", r.value) and stem_set(r.value)]
    fresh = (lambda k: ep.row_turn.get(k, 0) >= ep.changed_turn or row_names_change(ep, k, named)) if ep.changed_turn else (lambda k: False)
    ranked = sorted(dict.fromkeys(unopened), key=lambda k: (not fresh(k), -(row_promise(ep, k) - (0 if buyable(ep, k) else 2))))
    most = min(limit, Turns.read_calls * Turns.batch)
    ids = list(dict.fromkeys(k[0] for k in ranked))[: max(0, min(most, allowance - len(ep.pages)))]
    if len(ids) < most and len(ep.pages) < allowance + Caps.spare_pages:
        spare = [k[0] for k in ranked if k[0] not in ids and buyable(ep, k) and title_has_all(ep, k)]
        ids += list(dict.fromkeys(spare))[: min(most - len(ids), allowance + Caps.spare_pages - len(ep.pages))]
    if can(ep, "compare"):
        return [act("compare", product_ids=ids[i:i + Turns.batch]) for i in range(0, len(ids), Turns.batch)]
    return [act("view", product_id=i) for i in ids]


def row_names_change(ep: Episode, key: Pick, named: List[Set[str]]) -> bool:
    title = stem_set((ep.rows.get(key) or {}).get("title"))
    return any(words <= title for words in named)


def title_has_all(ep: Episode, key: Pick) -> bool:
    title = stem_set((ep.rows.get(key) or {}).get("title"))
    if len(ep.needs) == 0:
        return False
    for r in ep.needs:
        forms = [stem_set(r.value)] + [stem_set(f) for f in list(r.written or []) + list(r.alike or [])]
        if not any(f and f <= title for f in forms):
            return False
    return True


def widen_words(ep: Episode) -> None:
    ep.widened = True
    for requirement in ep.needs:
        if not may_consult(ep):
            break
        if (low(requirement.property), low(requirement.value)) in ep.widened_needs:
            continue
        ep.widened_needs.add((low(requirement.property), low(requirement.value)))
        answer = consult(ep, JOB_SYN, f"Item: {ep.item}\nProperty: {requirement.property}\nValue: {requirement.value}") or {}
        words = [str(w).strip() for w in answer.get("words") or [] if str(w).strip()][:6]
        figures = set(re.findall(r"\d+(?:\.\d+)?", requirement.value))
        spelt = [w for w in words if figures and figures <= set(re.findall(r"\d+(?:\.\d+)?", w))]
        for name, found in (("written", spelt), ("alike", [w for w in words if w not in spelt])):
            if found:
                requirement[name] = list(dict.fromkeys(list(requirement.get(name) or []) + found))
        others = " ".join(glued(r.value) for r in ep.needs if r is not requirement)
        head = (item_terms(ep) or [""])[-1]
        spelled = [glued(word) for word in words[:3]]
        queue_searches(ep, [f"{others} {word} {ep.item}" for word in spelled] + [f"{others} {word} {head}" for word in spelled[:2]]
                         + [f"{others} {word}" for word in spelled[:2] if others], first=True)
    jot(ep, f"widened: {[(r.value, r.get('written'), r.get('alike')) for r in ep.needs]}")


def rows_for_weak(ep: Episode, key: Pick) -> List[Dict[str, Any]]:
    weak = [r for r in ep.needs if reliance_of(ep, key, r) < Belief.strong]
    if not weak:
        return []
    unopened = [k for k in ep.row_seq if k[0] not in ep.pages and buyable(ep, k)]
    found = []
    for k in unopened:
        title = stem_set((ep.rows.get(k) or {}).get("title"))
        for r in weak:
            forms = [stem_set(r.value)] + [stem_set(f) for f in list(r.written or []) + list(r.alike or [])]
            if any(f and f <= title for f in forms):
                found.append(k)
                break
    ids = list(dict.fromkeys(k[0] for k in found))[: Turns.read_calls * Turns.batch]
    if not ids:
        return []
    if can(ep, "compare"):
        return [act("compare", product_ids=ids[i:i + Turns.batch]) for i in range(0, len(ids), Turns.batch)]
    return [act("view", product_id=i) for i in ids[:Turns.read_calls]]


def sister_searches(ep: Episode, keys: List[Pick], room: int) -> List[str]:
    every = " ".join(value_terms(ep))
    out: List[str] = []
    for key in keys:
        title = title_low(ep, key)
        if title and title not in ep.sister_used and len(out) < room:
            ep.sister_used.add(title)
            out.append(low(f"{every} {' '.join(tokens_of(title)[:12])}"[:Caps.query_chars]))
    return out


def change_searches(ep: Episode) -> None:
    near = [k for k in ranked_keys(ep) if k not in ep.dropped_keys] + [k for k in near_fits(ep) if k not in ep.dropped_keys][:6]
    found = sister_searches(ep, list(dict.fromkeys(near)), max(1, ep.per_turn // 2))
    amounts = [q for q in new_amount_searches(ep) if low(q) not in ep.sent]
    found = list(dict.fromkeys(found[:2] + [low(q) for q in amounts] + found[2:]))
    if found:
        ep.writer_queue = found + ep.writer_queue


PROBE_FORM = obj_form({
    "compared": {"type": "string", "description": "The property that the request's way of comparing fitting items is about ('the longest' is about the length), in plain words; empty when it gives none."},
    "reasons": {"type": "array", "maxItems": 2,
                "description": "One entry for each reason for buying the request gives, at most two, in the request's order; a single entry with an empty reason when it gives none.",
                "items": obj_form({
                    "reason": {"type": "string", "description": "The use or the person, in the request's own words; never how fitting items are compared, never a requirement it spells out."},
                    "bears_on": {"type": "string", "enum": ["appearance", "quantity", "dimension", "power", "supply", "workload", "decided", "told", "unstated"],
                                 "description": "The kind of reason, as KINDS describes them."},
                    "ask": str_list("Four to six properties to ask about for this reason, the most likely first, each one to three plain words."),
                    "pieces_weight": str_list("Only for a quantity reason: two entries, the property that counts the pieces and then the property that tells what the item weighs, named as in ask; empty for every other kind.")},
                    ["reason", "bears_on", "ask"])},
    "labels": str_list("Each fact label shown above that names a property of the item itself, written '<the label exactly as shown> = <the property as a person reads it>': the label's words apart, every word kept, a word written short spelled out in full, a label like <x>_type or type_of_<x> read as '<x> type', no unit and no value. Leave out every label about who makes or sells the item (a brand, a model, a series), a guarantee, its condition, an id or a link, a description, or how the page is laid out."),
    "measures": str_list("For each unit listed under the amounts that measures something of the item itself, '<the unit exactly as shown> = <what a figure in it measures>', in one to three plain words a shopper uses for that measure, named by what it measures and never by the unit's own name (how many come together is a count: the piece count, or the count of whatever comes together); leave out a unit that measures nothing of the item.")},
    ["compared", "reasons", "labels", "measures"])

PROBE_TEXT = """You choose which properties a shopping assistant asks the shopper about. The shopper wants one item and, for a reason for buying the request gives, may keep one requirement back: a value of a single property of the item. That value comes out only when a question names that very property. Questions about other properties, and broad questions with no property in them, bring nothing, and each question that brings nothing lowers the shopper's opinion of the assistant. Your order is the order of the questions.

INPUT
The request and what is known of it, the questions already put with their outcome, and the store's view of this kind of item: some fitting listings, the fact labels its listings carry (each with how many listings carry it and its most common values), and the units their names and options use for amounts, with how many of the listings read and how many titles in the search results use each.

OUTPUT
First compared: the property the request's way of comparing fitting items is about. Then reasons: one entry per reason for buying, each with its kind and four to six properties to ask about for it, most likely first. Then labels: the fact labels shown that name a property of the item itself, each with the property as a person reads it. Then measures: what each unit of the amounts measures.

WHICH WORDS ARE A REASON FOR BUYING
The use the item is bought for, or the person who will have it, in the request's own words. Read the whole request for them: a reason can stand in a sentence of its own, follow words such as 'because', 'since', 'the reason is' or 'it is for', or come as a further clause of the same sentence ('..., and it also has to ...'). Two clauses that each give a reason are two entries even within one sentence; one clause is one entry, however many things it mentions, and each reason is given once, with one kind. How the shopper wants fitting items compared, a requirement the request spells out, the budget, the stock and an instruction on backing the order with facts are no reasons. Never add a reason the request does not give.

KINDS - judged from what the reason asks of the item, never from the kind of item
- appearance: the item has to please a person with a taste of their own, or look a certain way. Ask the colour, then the material, then the style, then the pattern.
- quantity: the amount in it matters - stocking up, a supply that has to last a while, or a parcel sent or carried where what it weighs or how many it holds counts. The two likeliest are how many pieces come in it and how much it weighs, then its volume.
- dimension: it has to fit a space that was measured, or be of a set size. Ask its length, then its volume. Never one side alone (its width, height, depth or diameter), and never a loose word such as size or dimension.
- power: equipment that feeds the item - a charger, sockets or other equipment it plugs into or charges from, also equipment the shopper owns. The voltage it runs on, then its plug type; never a part named after that equipment.
- supply: a weak or limited power supply where it will be used. How much power it draws (its power rating), then its voltage.
- workload: it has to stand heavy, constant or all-day use, as in a business or a busy place. Its capacity (how much it holds or takes at once), then its power.
- decided: the choice was made outside the request - the item has to match or take the place of something the shopper has (not equipment that feeds it), or follow a list or a plan someone made. The assistant first asks what the item will be used for; list the properties that would have to agree with that thing, list or plan: the type of the item as these listings' type labels name it, its colour, its style, its material.
- told: the request says the person it is for told exactly what they need, or that it is the item the shopper always buys: what is needed is already written in the request. List the colour, then the properties these listings differ in most.
- unstated: the request gives no reason. List the colour, then the properties these listings differ in most.

ORDERING THE PROPERTIES OF ONE REASON
1. Follow the reason's kind, in the words these listings use for it. When the request already fixes the first of those, begin with the next one along the same line; the kind stays the same.
2. Continue with properties the listings vary in: a fact label that shows several values, or a unit in which their names give several figures. A held-back value matters only where it separates the fitting listings, so a property they all share, or that few of them state, is seldom the one. Call a measure by what it measures (its length, its weight, how many pieces, its volume), never by its unit.
3. Skip what the request already fixes, the property in compared under any of its names (when the most pieces are wanted, the number in the pack too), the price, the stock, the category, the maker or seller, any guarantee or the item's condition, and anything already asked.
4. When there are two reasons, give them different first properties.
5. Always fill each list to four entries at least, from the properties these listings differ in: a short list leaves nothing to ask when the first guesses miss.

Whatever the item, the first two entries for an appearance reason are the colour and the material.

NAMING
A property is a few plain words (three at most), taken from a plain fact label (a label like <x>_type is the '<x> type'); each entry is a single property. A label written short or run together is said in full plain words, every word of it kept. When the listings carry a short name as a label of its own (material), use it rather than a longer label that holds it. A count is named '<thing> count' (the piece count), never by the counted word alone."""

JOB_PROBE = Job('ask_about', 'The properties of the item worth asking the shopper about.', PROBE_TEXT, PROBE_FORM, 2048, (Fleet.glm, Fleet.glm, Fleet.luna))


def interview(ep: Episode) -> None:
    opening = True
    while asking_open(ep):
        if ep.pages:
            plan_questions(ep)
        if not ep.pages and ep.rows and ep.held_turns < 2:
            ep.held_turns += 1
            question = ""
        elif ep.use_due:
            question, ep.use_due = use_asked_now(ep), False
        else:
            question = compose_question(ep)
        if not question and (ep.pages or not ep.rows):
            break
        work: List[Dict[str, Any]] = []
        room = ep.per_turn - (1 if question else 0)
        if opening:
            work = pages_to_read(ep, room * Turns.batch)[:room]
        if not work:
            work = price_step_filters(ep, room // 2)
            work += take_searches(ep, room - len(work))
            if not work:
                work = pages_to_read(ep, room * Turns.batch)[:room]
        opening = not opening
        if not question and not work:
            break
        calls = ([pose(ep, question)] if question else []) + work
        send_turn(ep, calls)
        await_reply(ep)


def open_flows(ep: Episode) -> List[int]:
    return [i for i, flow in enumerate(ep.flows) if flow.state == "open"]


def asking_open(ep: Episode) -> bool:
    if ep.quiet_run >= Asking.quiet:
        return False
    if ep.flows and not open_flows(ep):
        return False
    if not ep.flows and ep.found_needs >= ep.expected_needs:
        return False
    return (ep.questions < Asking.most and can(ep, "message") and not ep.closed
            and ask_turns(ep) > Turns.kept + 2 and not short_of_time(ep))


def pose(ep: Episode, question: str) -> Dict[str, Any]:
    ep.last_ask = question
    ep.pair_pending = bool(ep.pair_ask) and question == ep.pair_ask
    ep.use_asked = ep.use_asked or question == Words.use_question
    ep.questions += 1
    ep.waiting_answer = True
    return say(question)


def fit_name(ep: Episode, name: Any, compared: bool = False) -> str:
    raw = unit_free(re.sub(r"^(?:the|an?|its)\s+", "", low(str(name).replace("_", " "))))
    if re.search(r"[&/,+]|\b(?:and|or)\b", raw):
        return ""
    text = count_name(" ".join(tokens_of(raw)))
    words = name_set(text)
    if not words or len(text.split()) > 4 or Words.deal_term.search(text) or "brand" in words:
        return ""
    if any(len(key_terms(text) & key_terms(purpose)) >= 2 for purpose in ep.uses):
        return ""
    if not compared and key_terms(text) & key_terms(ep.rank_by):
        return ""
    if any(words <= other or other <= words for other in (name_set(r.property) for r in ep.needs + ep.parked) if other):
        return ""
    if any(words <= name_set(wish) for wish in ep.wishes):
        return ""
    if any(said and (words <= name_set(said) or name_set(said) <= words) for unit, said in ep.unit_names.items() if unit in stated_units(ep)):
        return ""
    return text


def stated_units(ep: Episode) -> Set[str]:
    return {unit_form(m.group(2)) for r in ep.needs + ep.parked for form in forms_of(r)
            for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}


def line_up(ep: Episode, names: List[str], compared: bool = False) -> None:
    fresh: List[str] = []
    taken = [name_set(p) for p in ep.asked_names + ep.ask_line]
    for name in names:
        text = fit_name(ep, name, compared)
        words = name_set(text)
        if not text or any(words == other for other in taken + [name_set(f) for f in fresh]):
            continue
        beside = next((i for i, f in enumerate(fresh) if len(words) >= 2 and len(name_set(f)) >= 2
                       and (words < name_set(f) or name_set(f) < words)), None)
        if beside is None:
            fresh.append(text)
        else:
            fresh.insert(beside + 1, text)
    ep.ask_line += fresh


def await_reply(ep: Episode) -> Tuple[bool, bool]:
    if ep.waiting_answer and not ep.inbox:
        ep.waiting_answer = False
        book_answer(ep, "", 0, spoke_of_else=False)
    return take_lines(ep)


def book_answer(ep: Episode, line: str, given: int, spoke_of_else: bool) -> None:
    question = ep.last_ask
    name = ep.now_asking
    at = ep.now_flow
    ep.now_flow = -1
    ep.now_asking = ""
    ep.now_names = []
    ep.quiet_run = ep.quiet_run + 1 if not line else 0
    repeated = bool(line) and line in ep.answer_lines
    if given and not spoke_of_else and not repeated:
        took_need(ep, line, given, question, at)
    elif spoke_of_else and question and (name or question) not in ep.reasked and not repeated:
        put_again(ep, question, name, at)
    else:
        ep.ask_history.append((question, "the same answer as before" if repeated else "no requirement" if line else "no reply"))
        if question == Words.use_question:
            use_missed(ep)


def took_need(ep: Episode, line: str, given: int, question: str, at: int) -> None:
    ep.answer_lines.append(line)
    ep.ask_history.append((question, f"the shopper said: {line[:160]}"))
    chosen = ep.pair_pending and any(r.chosen for r in ep.needs[-given:])
    if chosen:
        ep.pair_settled = True
        return
    if ep.pair_pending and not (ep.pair_retry or ep.pair_settled):
        ep.pair_retry = True
    ep.found_needs += 1
    ep.found_lines.append((line, question))
    if question != Words.use_question:
        flow_met(ep, line, at, question)
        return
    ep.use_result = "found"
    if not ep.check_back:
        flow_met(ep, line, at, question)
        return
    ep.expected_needs = ep.found_needs
    for index in open_flows(ep):
        ep.flows[index].state = "met"


def put_again(ep: Episode, question: str, name: str, at: int) -> None:
    ep.reasked.add(name or question)
    if not name:
        if question == Words.use_question:
            ep.use_due, ep.use_asked = True, False
        return
    while name in ep.asked_names:
        ep.asked_names.remove(name)
    if at in range(len(ep.flows)):
        flow = ep.flows[at]
        while name in flow.tried:
            flow.tried.remove(name)
        flow.names.insert(0, name)


def use_missed(ep: Episode) -> None:
    ep.use_result = ep.use_result or "nothing"
    for flow in ep.flows:
        if flow.state != "open" or not flow.use_tried:
            continue
        if flow.kind == "told" or (flow.kind == "decided" and ep.pair_settled):
            flow.state = "empty"
        elif flow.kind not in Asking.elsewhere:
            flow.state = "spent"


def flow_met(ep: Episode, line: str, at: int, question: str) -> None:
    live = open_flows(ep)
    if not live:
        return
    said = key_terms(line)
    echo = {i: len(said & ep.flows[i].terms) for i in live}
    best = max(echo.values())
    top = [i for i in live if echo[i] == best] if best else []
    elsewhere = [i for i in (top or live) if ep.flows[i].kind in Asking.elsewhere]
    if len(top) == 1:
        index = top[0]
    elif at in live and (not top or at in top):
        index = at
    elif question == Words.use_question and elsewhere:
        index = elsewhere[0]
    else:
        index = (top or live)[0]
    ep.flows[index].state = "met"


def use_asked_now(ep: Episode) -> str:
    for flow in ep.flows:
        if flow.state == "open" and flow.kind in Asking.elsewhere:
            flow.use_tried = True
    return Words.use_question


def flow_tries(ep: Episode, flow: Rec) -> int:
    if flow.kind in Asking.sure:
        return Asking.tries
    if flow.kind == "decided":
        return Asking.after_use if flow.use_tried and not ep.pair_settled else 0
    if flow.kind == "told":
        return 0
    return Asking.loose


def names_left(ep: Episode, flow: Rec, shelf: bool = False) -> List[str]:
    taken = [name_set(n) for n in ep.asked_names]
    pool = list(flow.names) + (shelf_candidates(ep, list(flow.names) + list(flow.tried)) if shelf else [])
    out: List[str] = []
    for name in pool:
        text = fit_name(ep, name, compared=True)
        words = name_set(text)
        if text and not any(words == t or (len(t) == 1 and t < words) for t in taken) and not any(words == name_set(o) for o in out):
            out.append(text)
    return out


def compose_question(ep: Episode) -> str:
    ep.now_names, ep.now_asking, ep.now_flow = [], "", -1
    if not ep.flows:
        guess_flows(ep)
    if ep.pair_settled and sum(1 for r in ep.needs if r.chosen) == 1:
        for flow in ep.flows:
            if flow.state == "open" and flow.kind in Asking.elsewhere:
                flow.state = "empty"
    live = open_flows(ep)
    if not live:
        return ""
    if not ep.use_asked and any(ep.flows[i].kind in Asking.elsewhere and not ep.flows[i].use_tried for i in live):
        return use_asked_now(ep)
    for index in sorted(live, key=lambda i: (len(ep.flows[i].tried), i)):
        flow = ep.flows[index]
        if len(flow.tried) < flow_tries(ep, flow):
            left = names_left(ep, flow, shelf=flow.kind not in Asking.elsewhere)
            if left:
                name = left[0]
                flow.tried.append(name)
                ep.asked_names.append(name)
                ep.now_names, ep.now_asking, ep.now_flow = [name], name, index
                return Words.ask_one.format(said_singular(name))
        if flow.kind == "appearance" and not ep.use_asked:
            flow.use_tried = True
            return use_asked_now(ep)
        flow.state = "empty" if flow.kind in Asking.elsewhere else "spent"
    return ""


def guess_flows(ep: Episode) -> None:
    names = list(ep.ask_line)
    ep.flows = [Rec(reason=use, kind="unstated", terms=key_terms(use), names=list(names), tried=[], use_tried=False, state="open")
                for use in (ep.uses[:2] or [""])]
    ep.flows_guessed = True
    settle_found(ep)


def settle_found(ep: Episode) -> None:
    if ep.use_asked:
        for flow in ep.flows:
            if flow.kind in Asking.elsewhere:
                flow.use_tried = True
    for line, question in ep.found_lines:
        flow_met(ep, line, -1, question)
    if ep.use_result == "nothing":
        use_missed(ep)


def reason_lead(kind: str) -> List[str]:
    if kind == "appearance":
        return ["colour"]
    if kind == "dimension":
        return ["length"]
    if kind == "power":
        return ["voltage"]
    return []


def own_reasons(ep: Episode, entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ranked_by = key_terms(ep.rank_by) | key_terms(" ".join(sorted(ep.compared_words)))
    picked: List[Tuple[Set[str], Dict[str, Any]]] = []
    for entry in entries:
        terms = key_terms(" ".join(str(entry.get("reason") or "").split()))
        if not terms or (ranked_by and 2 * len(terms & ranked_by) >= len(terms)):
            continue
        if not any(one_reason(terms, seen) for seen, _ in picked):
            picked.append((terms, entry))
    if not picked:
        return [dict(entries[0], reason="", bears_on="unstated")] if entries else []
    return [entry for _, entry in picked[:2]]


def one_reason(one: Set[str], two: Set[str]) -> bool:
    shared = len(one & two)
    return shared in (len(one), len(two)) or 5 * shared >= 3 * min(len(one), len(two))


def weighed_first(ep: Episode, pair: Any, names: List[str]) -> List[str]:
    listed = [name_set(n) for n in names]
    said = pair if isinstance(pair, list) else []
    pair = []
    for entry in said:
        if isinstance(entry, str) and entry.strip() and len(pair) < 2:
            pair.append(count_name(unit_free(low(entry))))
    in_titles = title_units(ep)

    def shown(name: str) -> int:
        words = name_set(name)
        return sum(in_titles.get(unit, 0) for unit, said in ep.unit_names.items() if words and (words <= name_set(said) or name_set(said) <= words))
    if len(pair) == 2 and is_compared(ep, pair[1]):
        others = [said for said in ep.unit_names.values() if said and not is_compared(ep, said) and name_set(said) != name_set(pair[0])]
        if others and shown(max(others, key=shown)):
            pair[1] = max(others, key=shown)
            names = names + ([] if name_set(pair[1]) in listed else [pair[1]])
            listed.append(name_set(pair[1]))
    if len(pair) < 2 or name_set(pair[0]) not in listed or name_set(pair[1]) not in listed:
        return names
    jot(ep, f"amounts in titles: {pair[0]} {shown(pair[0])}, {pair[1]} {shown(pair[1])}; units {ep.unit_names}; titles {in_titles}")
    if not shown(pair[0]) and not shown(pair[1]):
        return names
    lead = pair if shown(pair[0]) >= shown(pair[1]) else pair[::-1]
    return lead + [n for n in names if not any(name_set(n) == name_set(m) for m in lead)]


def asked_names(entry: Dict[str, Any]) -> List[str]:
    names = entry.get("ask")
    names = re.split(r"[\n;,]+", names) if isinstance(names, str) else (names if isinstance(names, list) else [])
    return [count_name(unit_free(low(n))) for n in names if isinstance(n, str) and n.strip()]


def property_words(ep: Episode, compared: Set[str], entries: List[Dict[str, Any]]) -> Set[str]:
    named: Set[str] = set()
    for said in [n for entry in entries for n in asked_names(entry)] + list(ep.unit_names.values()) + list(label_spread(ep)):
        named |= name_set(said)
    return (compared & named) or compared


def led_names(ep: Episode, kind: str, names: List[str]) -> List[str]:
    lead = [] if kind == "appearance" and names and printed(ep, names[0]) else reason_lead(kind)
    kept = [n for n in lead + names if not rank_label(ep, n)]
    ranked = [n for n in kept if is_compared(ep, n)]
    out = [n for n in kept if n not in ranked]
    return out[:1] + ranked[:1] + out[1:] if kind in Asking.measured and ranked and out else out


def is_compared(ep: Episode, name: str) -> bool:
    return bool(ep.compared_words) and (name_set(name) == ep.compared_words or about_compared(ep, name))


def printed(ep: Episode, name: str) -> bool:
    return any(said and name_set(said) == name_set(name) for said in ep.unit_names.values())


def printed_measures(ep: Episode, names: List[str]) -> List[str]:
    in_titles = title_units(ep)
    counts: Dict[str, int] = {}
    for unit, said in ep.unit_names.items():
        if said and not Words.sale_term.search(said) and not is_compared(ep, said):
            counts[said] = counts.get(said, 0) + in_titles.get(unit, 0)
    taken = [name_set(n) for n in names]
    out: List[str] = []
    for said in sorted(counts, key=lambda s: -counts[s]):
        words = name_set(said)
        if words and not any(words <= t or t <= words for t in taken):
            out.append(said)
            taken.append(words)
    return out


def plan_questions(ep: Episode) -> None:
    if ep.shelf_readings >= 3 or not ep.pages or not may_consult(ep):
        return
    if ep.flows and not ep.flows_guessed and all(len(names_left(ep, ep.flows[i])) >= 2 for i in open_flows(ep)
                                                  if len(ep.flows[i].tried) < flow_tries(ep, ep.flows[i])):
        return
    ep.shelf_readings += 1
    settle_verdicts(ep)
    asked = "\n".join(f"- {question} -> {result}" for question, result in ep.ask_history) or "(nothing yet)"
    text = (f"{record_text(ep)}\nReasons for buying a first reading found (it can miss one; read the request itself): {'; '.join(ep.uses) or '(none)'}\n\n"
            f"Already asked:\n{asked}\n\n{shelf_view(ep)}")
    answer = consult(ep, JOB_PROBE, text) or {}
    entries = answer.get("reasons")
    compared = ep.compared_words = name_set(count_name(low(str(answer.get("compared") or ""))))
    entries = own_reasons(ep, [e for e in (entries if isinstance(entries, list) else []) if isinstance(e, dict)])
    if not entries:
        return
    take_labels(ep, answer.get("labels"))
    take_measures(ep, answer.get("measures"))
    ep.compared_words = property_words(ep, compared, entries)
    rows: List[Tuple[str, str, List[str]]] = []
    for entry in entries:
        kind = str(entry.get("bears_on") or "")
        kind = kind if kind in Asking.sure + Asking.elsewhere else "unstated"
        names = asked_names(entry)
        if kind == "quantity":
            names = weighed_first(ep, entry.get("pieces_weight"), names)
        names = led_names(ep, kind, names)
        names = ["colour" if re.fullmatch(r"colou?rs?", n) else n if kind in ("dimension", "quantity") else full_label(ep, n) for n in names]
        names = [n for i, n in enumerate(names) if not any(name_set(n) == name_set(m) for m in names[:i])]
        if kind == "power":
            names[2:2] = printed_measures(ep, names)
        rows.append((" ".join(str(entry.get("reason") or "").split()), kind, names[:Asking.per_reason]))
    if not ep.flows or ep.flows_guessed:
        ep.flows = [Rec(reason=reason, kind=kind, terms=key_terms(reason), names=names, tried=[], use_tried=False, state="open")
                    for reason, kind, names in rows]
        ep.flows_guessed = False
        settle_found(ep)
    else:
        for index in open_flows(ep):
            flow = ep.flows[index]
            match = max(range(len(rows)), key=lambda j: (len(key_terms(rows[j][0]) & flow.terms), j == index))
            flow.names = [n for n in rows[match][2] if not any(name_set(n) == name_set(t) for t in flow.tried)]
    jot(ep, f"ask about: {[(f.reason, f.kind, f.state) for f in ep.flows]} -> {[f.names for f in ep.flows]}")


def take_labels(ep: Episode, labels: Any) -> None:
    ep.label_names = {}
    entries = [str(entry) for entry in labels] if isinstance(labels, list) else []
    spread = label_spread(ep)
    found: List[Tuple[str, str]] = []
    for entry in entries:
        shown, _, plain = entry.partition("=")
        label = next((k for k in spread if shelf_key(k.replace("_", " ")) == shelf_key(shown.replace("_", " "))), None)
        if label is not None:
            found.append((label, plain))
    if not found or 2 * len(found) < len(entries):
        ep.labels_shown = set()
        return
    for label, plain in found:
        own_name = label_as_said(label, spread[label][1])
        own, said = name_set(own_name), " ".join(tokens_of(plain))
        read = name_set(said)
        kept = all(w in read or ((len(w) <= 3 or not re.search(r"[aeiou]", w)) and any(clipped(w, r) for r in read)) for w in own)
        ep.label_names[label] = " ".join(said_singular(w) for w in said.split()) if said and kept and len(read) <= len(own) + 1 else own_name


def take_measures(ep: Episode, measures: Any) -> None:
    spread = unit_figures(ep)
    for entry in measures if isinstance(measures, list) else []:
        unit, _, name = str(entry).partition("=")
        words = tokens_of(unit_free(low(name)))
        if unit.strip() and 1 <= len(words) <= 3 and words[0] not in ("none", "nothing") and not Words.deal_term.search(" ".join(words)):
            unit = unit_form(low(unit).strip())
            said = count_name(" ".join(words))
            figures = spread.get(unit, (set(), set()))[1]
            if (len(words) == 1 and len(unit) >= 2 and said_singular(said) != said and figures and all(f == int(f) for f in figures)
                    and (unit_match(unit, said) or clipped(unit, said))):
                said = f"{said_singular(said)} count"
            ep.unit_names[unit] = said


def unit_free(name: str) -> str:
    found = re.fullmatch(r"(.*?[a-z0-9])\s+in\s+[a-z]+\.?", str(name).strip())
    return found.group(1) if found and tokens_of(found.group(1)) else name


def about_compared(ep: Episode, name: str) -> bool:
    own = key_terms(ep.item) | name_set(ep.item)
    wanted = key_terms(" ".join(sorted(ep.compared_words))) - own
    return bool(wanted) and wanted <= key_terms(name) - own


def count_name(name: str) -> str:
    words = tokens_of(name)
    if 3 <= len(words) <= 4 and words[:2] in (["number", "of"], ["how", "many"]):
        return " ".join(words[2:-1] + [said_singular(words[-1])]) + " count"
    return name


def full_label(ep: Episode, name: str) -> str:
    words = name_set(name)
    spread = label_spread(ep)
    if any(name_set(k) == words for k in spread):
        return name
    longer = [k for k in spread if words < name_set(k) and len(tokens_of(k.replace("_", " "))) <= 4
              and all(len(w) >= 3 for w in tokens_of(k.replace("_", " ")))]
    best = max(longer, key=lambda k: (spread[k][0], k), default="")
    return (ep.label_names.get(best) or label_as_said(best, spread[best][1])) if best else name


def counts_rank(ep: Episode, entries: Set[str]) -> bool:
    said = key_terms(ep.rank_by)
    counted = [e for e in entries if re.match(r"\d", e) and key_terms(e) & said]
    return bool(said) and 2 * len(counted) > len(entries)


def rank_label(ep: Episode, name: str) -> bool:
    spread = label_spread(ep)
    return any(name_set(k) == name_set(name) and counts_rank(ep, entries) for k, (_, entries, _) in spread.items())


def shelf_candidates(ep: Episode, ahead: List[str]) -> List[str]:
    keys = keys_still_fitting(ep)
    spread = label_spread(ep)
    scored: List[Tuple[int, int, str]] = []
    for label, (count, entries, made) in spread.items():
        if len(entries) < 2 or 2 * made > count or counts_rank(ep, entries) or re.search(r"colou?r", label):
            continue
        if label in ep.labels_shown and label not in ep.label_names:
            continue
        if sum(len(e) for e in entries) > 40 * len(entries):
            continue
        name = ep.label_names.get(label) or label_as_said(label, entries)
        if not Words.sale_term.search(name):
            scored.append((label_divides(ep, label, keys), count, name))
    splits = unit_divides(ep, keys)
    for unit, count, _ in unit_spread(ep):
        if ep.unit_names.get(unit):
            scored.append((splits.get(unit, 0), count, ep.unit_names[unit]))
    listings, colours = colour_divides(ep, keys)
    scored.append((listings if colours >= 2 else 0, 0, "colour"))
    ordered = [name for _, _, name in sorted(scored, key=lambda row: (-row[0], -row[1]))]
    ahead_words = [name_set(n) for n in ahead]
    tail: List[str] = []
    for name in ordered:
        words = name_set(name)
        if not words or (ep.compared_words and (words == ep.compared_words or about_compared(ep, name))) or any(words <= w or w <= words for w in ahead_words):
            continue
        if not any(words < name_set(other) for other in ordered):
            tail.append(name)
    return tail


def keys_still_fitting(ep: Episode) -> List[Pick]:
    judged = [k for k in ep.verdicts if words_fit(ep, k) and buyable(ep, k)]
    if len({k[0] for k in judged}) >= Asking.fit_base:
        return judged
    shelf = [pid for pid, page in ep.pages.items() if on_shelf(ep, page)] or list(ep.pages)
    variants = [(pid, str(v.get("sku"))) for pid in shelf for v in (ep.pages[pid].get("variants") or []) if isinstance(v, dict)]
    stating = [k for k in variants if buyable(ep, k) and all(page_states(ep, k, r) for r in ep.needs)]
    return stating if len({k[0] for k in stating}) >= Asking.fit_base else variants


def label_divides(ep: Episode, label: str, keys: List[Pick]) -> int:
    carriers, entries = 0, set()
    for pid in {k[0] for k in keys}:
        value = ((ep.pages.get(pid) or {}).get("facts") or {}).get(label)
        if value is not None and str(value).strip():
            carriers += 1
            entries |= set(fact_entries(value)[:4])
    return carriers if len(entries) >= 2 else 0


def colour_divides(ep: Episode, keys: List[Pick]) -> Tuple[int, int]:
    pages = shelf_pages(ep)
    colours: Set[str] = set()
    for page in pages:
        for label, value in (page.get("facts") or {}).items():
            if re.search(r"colou?r", str(label)):
                colours |= {e for e in fact_entries(value) if re.fullmatch(r"[a-z]{3,}", e)}
        for variant in page.get("variants") or []:
            whole = low(variant.get("options")) if isinstance(variant, dict) else ""
            if re.fullmatch(r"[a-z]{3,}", whole):
                colours.add(base_form(whole))
    named: Dict[str, Set[str]] = {}
    for key in keys:
        page = page_of(ep, key)
        words = {base_form(w) for w in tokens_of(options_of(ep, key))}
        for label, value in (page.get("facts") or {}).items():
            if re.search(r"colou?r", str(label)):
                words |= set(fact_entries(value))
        if words & colours:
            named.setdefault(key[0], set()).update(words & colours)
    return len(named), len(set().union(*named.values()) if named else set())


def unit_figures(ep: Episode) -> Dict[str, Tuple[Set[int], Set[float]]]:
    seen: Dict[str, Tuple[Set[int], Set[float]]] = {}
    for index, page in enumerate(shelf_pages(ep)):
        text = " / ".join([low(page.get("title"))] + [low(v.get("options")) for v in page.get("variants") or []])
        for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", text):
            listings, figures = seen.setdefault(unit_form(m.group(2)), (set(), set()))
            listings.add(index)
            figures.add(float(m.group(1)))
    return seen


def title_units(ep: Episode) -> Dict[str, int]:
    own = {w for w in name_set(ep.item) if len(w) >= 3}
    seen: Dict[str, int] = {}
    for row in ep.rows.values():
        title = low(row.get("title"))
        if own and not own & stem_set(title):
            continue
        for unit in {unit_form(m.group(2)) for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", title)}:
            seen[unit] = seen.get(unit, 0) + 1
    return seen


def unit_spread(ep: Episode, loose: bool = False) -> List[Tuple[str, int, int]]:
    known = {unit_form(m.group(2)) for r in ep.needs + ep.parked for form in forms_of(r)
             for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
    rows = [(unit, len(listings), len(figures)) for unit, (listings, figures) in unit_figures(ep).items()
            if unit not in known and len(listings) >= (2 if loose else 3) and (loose or len(figures) >= 2)]
    return sorted(rows, key=lambda row: (-row[1], row[0]))[:8]


def unit_divides(ep: Episode, keys: List[Pick]) -> Dict[str, int]:
    seen: Dict[str, Tuple[Set[str], Set[float]]] = {}
    for key in keys:
        page = page_of(ep, key)
        text = low(page.get("title")) + " / " + low(options_of(ep, key))
        for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", text):
            listings, figures = seen.setdefault(unit_form(m.group(2)), (set(), set()))
            listings.add(key[0])
            figures.add(float(m.group(1)))
    return {unit: len(listings) for unit, (listings, figures) in seen.items() if len(figures) >= 2}


def label_spread(ep: Episode) -> Dict[str, Tuple[int, Set[str], int]]:
    pages = shelf_pages(ep)
    seen: Dict[str, Tuple[int, Set[str], int]] = {}
    for page in pages:
        maker = low(page.get("brand"))
        for label, value in (page.get("facts") or {}).items():
            count, entries, made = seen.get(str(label), (0, set(), 0))
            seen[str(label)] = (count + 1, entries | set(fact_entries(value)[:4]), made + bool(maker and low(value) == maker))
    return seen


def shelf_view(ep: Episode) -> str:
    pages = shelf_pages(ep)
    fitting = [k for k in ep.verdicts if words_fit(ep, k) and buyable(ep, k)]
    shown, titles = [], set()
    for key in fitting + [k for k in ep.verdicts if k not in fitting and (ep.verdicts[k] or {}).get("kind_ok")]:
        title = title_low(ep, key)
        if (title, options_of(ep, key)) in titles or len(shown) >= 12:
            continue
        if len(shown) >= 4 and key not in fitting:
            break
        titles.add((title, options_of(ep, key)))
        shown.append(key)
    labels: Dict[str, Dict[str, int]] = {}
    for page in pages:
        for label, value in (page.get("facts") or {}).items():
            seen = labels.setdefault(str(label), {})
            for entry in fact_entries(value)[:4]:
                seen[entry] = seen.get(entry, 0) + 1
    lines = []
    ranked = sorted(labels.items(), key=lambda kv: (-(len(kv[1]) > 1), -sum(kv[1].values()), kv[0]))
    ep.labels_shown = {label for label, _ in ranked[:Asking.labels]}
    for label, values in ranked[:Asking.labels]:
        top = sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
        lines.append(f"- {label} ({sum(values.values())} listings): " + ", ".join(v[:24] for v, _ in top))
    cards = "\n".join(card_text(ep, i, key) for i, key in enumerate(shown, start=1)) or "(none read yet)"
    in_titles = title_units(ep)
    units = "\n".join(f"- {unit} ({count} listings read, {figures} different figures; in {in_titles.get(unit, 0)} titles of the search results)"
                      for unit, count, figures in unit_spread(ep, loose=True)) or "(none)"
    return (f"Listings that meet what is known so far:\n{cards}\n\n"
            f"Fact labels on the {len(pages)} listings of this kind read:\n" + ("\n".join(lines) or "(none)")
            + f"\n\nAmounts the names and options of these listings state, by unit:\n{units}")


def cached_reading(ep: Episode, name: str, key: Pick, requirement: Dict[str, Any], work: Any) -> Any:
    stamp = (ep.page_reads, shelf_label(ep), ep.category, ep.item, ep.loose, ep.unit_version)
    if stamp != ep.reading_stamp:
        ep.reading_memo, ep.reading_stamp = {}, stamp
    tag = (name, key, repr(sorted(requirement.items())))
    if tag not in ep.reading_memo:
        ep.reading_memo[tag] = work()
    return ep.reading_memo[tag]


def _build_forms(requirement: Dict[str, Any], loose: bool) -> Set[str]:
    spellings = list(requirement.written or [])
    store = [str(w) for w in requirement.store or []]
    if requirement.filed:
        written = spellings + list(requirement.alike or []) if loose else [requirement.value] + store
    elif re.search(r"\d", requirement.value):
        if re.search(r"\d\s*[a-z]", low(requirement.value)):
            spellings = [form for form in spellings if not re.fullmatch(r"[\d.,\s]+", str(form).strip()) and re.search(r"\d", str(form))
                         and amount_agrees(requirement.value, form)]
        written = list(requirement.alike or []) if loose else [requirement.value] + spellings + store
    else:
        close = [form for form in spellings if SequenceMatcher(None, low(form), low(requirement.value)).ratio() >= 0.75
                 and len(glued(str(form))) >= len(glued(requirement.value)) - 1]
        written = [form for form in spellings if form not in close] + list(requirement.alike or []) if loose else [requirement.value] + close + store
    return {" ".join(base_form(w) for w in tokens_of(glued(form))) for form in written} - {""}


def frozen_forms(requirement: Dict[str, Any], loose: bool = False) -> FrozenSet[Any]:
    tag = ("forms", str(requirement.value), tuple(str(w) for w in requirement.written or []),
           tuple(str(w) for w in requirement.alike or []), tuple(str(w) for w in requirement.store or []),
           bool(requirement.filed), loose)
    done = _SEEN.get(tag)
    if done is None:
        done = _SEEN[tag] = frozenset(_build_forms(requirement, loose))
    return done


def forms_of(requirement: Dict[str, Any], loose: bool = False) -> Set[str]:
    return set(frozen_forms(requirement, loose))


def _forms_beneath(base: FrozenSet[Any], label: str, whole: bool) -> Set[str]:
    named = name_set(label) | {"at", "the", "of", "a", "an", "in", "on", "for", "with", "its"}
    out = set(base)
    if whole:
        return out
    for form in list(out):
        words = form.split()
        kept = [w for w in words if not any(word_alike(w, n) for n in named)]
        if kept and len(kept) < len(words):
            out.add(" ".join(kept))
    return out


def forms_beneath(ep: Episode, requirement: Dict[str, Any], label: str) -> FrozenSet[Any]:
    base = frozen_forms(requirement)
    whole = bool(base & entries_under(ep, label))
    tag = ("under", base, label, whole)
    done = _SEEN.get(tag)
    if done is None:
        done = _SEEN[tag] = frozenset(_forms_beneath(base, label, whole))
    return done


def entries_under(ep: Episode, label: str) -> Set[str]:
    pages = ep.pages
    shelved = shelf_seen(ep)
    cached = ep.filed_memo.get(label)
    if cached and cached[0] == (len(pages), shelved):
        return cached[1]
    found = {entry for page in pages.values() if not shelved or on_shelf(ep, page)
             for entry in fact_entries((page.get("facts") or {}).get(label))}
    ep.filed_memo[label] = ((len(pages), shelved), found)
    return found


def entry_matches(text: Any, requirement: Dict[str, Any]) -> bool:
    entries = {" ".join(base_form(w) for w in tokens_of(reading(part))) for part in re.split(r"[,;/|]+|\s+-\s+", low(text)) for reading in (low, glued)}
    return bool(entries & forms_of(requirement))


def text_says(text: Any, requirement: Dict[str, Any], loose: bool = False) -> bool:
    have = {base_form(w) for reading in (low(text), glued(text)) for w in tokens_of(reading)}
    return any(all(any(word_alike(n, h) for h in have) for n in form.split()) for form in forms_of(requirement, loose))


def refused_entry(requirement: Dict[str, Any], text: Any) -> bool:
    refused = requirement.refused
    return bool(refused) and " ".join(base_form(w) for w in tokens_of(glued(text))) in refused


def need_kind(ep: Episode, requirement: Dict[str, Any]) -> str:
    if re.search(r"\d", requirement.value):
        return "amount"
    name = low(requirement.property)
    if re.search(r"colou?r", name):
        return "colour"
    if "material" in name:
        return "fact" if part_fact_labels(ep, requirement) else "material"
    return "fact"


def part_fact_labels(ep: Episode, requirement: Dict[str, Any]) -> Set[str]:
    stamp = (requirement.property, len(ep.pages))
    cached = ep.part_memo.get(requirement.property)
    if cached and cached[0] == stamp:
        return cached[1]
    wanted = name_set(requirement.property)
    part = wanted - name_set("material type")
    found: Set[str] = set()
    if part:
        for page in ep.pages.values():
            for label in page.get("facts") or {}:
                have = name_set(label)
                if have and have <= wanted and have & part:
                    found.add(str(label))
    ep.part_memo[requirement.property] = (stamp, found)
    return found


def kind_pick(ep: Episode, requirement: Dict[str, Any]) -> Optional[Set[str]]:
    if re.search(r"\d", requirement.value):
        return None
    words = key_terms(requirement.value)
    kinds = [key_terms(part) for name in (ep.item, shelf_label(ep))
             for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", low(name)) if key_terms(part)]
    if len(kinds) < 2 or not words or all(kind <= words for kind in kinds):
        return None
    return next((kind for kind in kinds if words <= kind), None)


def entry_carries(ep: Episode, entry: str, requirement: Dict[str, Any], label: str, loose: bool = False) -> bool:
    forms = frozen_forms(requirement, loose=True) if loose else forms_beneath(ep, requirement, label)
    tag = ("entry says", entry, forms)
    if tag not in _SEEN:
        have = entry.split()
        _SEEN[tag] = any(all(any(word_alike(n, h) for h in have) for n in form.split()) for form in forms)
    return _SEEN[tag]


def entry_equals(ep: Episode, entry: str, requirement: Dict[str, Any], label: str) -> bool:
    kept = _SEEN.get(("kept", entry, label))
    if kept is None:
        named = name_set(label)
        kept = _SEEN[("kept", entry, label)] = " ".join(w for w in entry.split() if not any(word_alike(w, n) for n in named)) or entry
    forms = forms_beneath(ep, requirement, label)
    if entry in forms or kept in forms:
        return True
    return any(len(said.split()) == len(form.split()) and all(word_alike(*pair) for pair in zip(said.split(), form.split()))
               for said in {entry, kept} for form in forms if not re.search(r"\d", form))


def labels_for(ep: Episode, requirement: Dict[str, Any]) -> Tuple[Set[str], Set[str], Set[str]]:
    pages = ep.pages
    if ep.label_memo_at != (len(pages), shelf_label(ep)):
        ep.label_memo, ep.label_memo_at = {}, (len(pages), shelf_label(ep))
    stamp = (requirement.property, requirement.value, tuple(str(w) for w in requirement.written or []),
             tuple(str(w) for w in requirement.store or []), tuple(str(w) for w in requirement.alike or []),
             bool(requirement.filed))
    cached = ep.label_memo.get(stamp)
    if cached is not None:
        return cached
    wanted = name_set(requirement.property)
    kind = need_kind(ep, requirement)
    shelf = shelf_pages(ep)
    written = " ".join(tokens_of(requirement.property))
    tiers: List[Set[str]] = [set(), set(), set(), set()]
    units = {m.group(2) for form in forms_of(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
    stated: Dict[str, int] = {}
    for page in shelf:
        for label, value in (page.get("facts") or {}).items():
            have = name_set(label)
            if wanted and have:
                if " ".join(tokens_of(str(label).replace("_", " "))) == written:
                    tiers[0].add(str(label))
                elif have == wanted:
                    tiers[1].add(str(label))
                elif have <= wanted or wanted <= have:
                    tiers[2 if have.symmetric_difference(wanted) <= units else 3].add(str(label))
            entries = fact_entries(value)
            if len(entries) == 1 and entry_equals(ep, entries[0], requirement, str(label)):
                stated[str(label)] = stated.get(str(label), 0) + 1
    related = next((tier for tier in tiers if tier), set())
    if not related and len(wanted - {"type", "kind"}) >= 1:
        figures = bool(re.search(r"\d", requirement.value))
        for page in shelf:
            for label, value in (page.get("facts") or {}).items():
                have = name_set(label) - {"type", "kind"}
                if (have & (wanted - {"type", "kind"})) and any(bool(re.search(r"\d", e)) == figures and (not figures or re.search(r"\d\s*[a-z]", e))
                                                               for e in fact_entries(value)):
                    related.add(str(label))
    if kind != "amount":
        related = set().union(*tiers)
        if "material" in low(requirement.property) and part_fact_labels(ep, requirement):
            related = part_fact_labels(ep, requirement)
    most = max(stated.values(), default=0)
    inferred: Set[str] = set()
    if kind != "colour" and (kind == "amount" or not related or not wanted - {"type", "kind"}) and not any(stated.get(label) for label in related):
        inferred = {label for label, count in stated.items() if count >= 2 and 3 * count >= most}
    words: Set[str] = set()
    for page in shelf:
        for label, value in (page.get("facts") or {}).items():
            if str(label) in related or str(label) in inferred:
                words |= {entry for entry in fact_entries(value) if " " not in entry}
        if kind == "colour":
            for variant in page.get("variants") or []:
                words |= {entry for entry in fact_entries(variant.get("options")) if re.fullmatch(r"[a-z]{3,}", entry)}
    answer = (related, inferred, words)
    ep.label_memo[stamp] = answer
    return answer


def facts_for(ep: Episode, page: Dict[str, Any], requirement: Dict[str, Any]) -> List[Pick]:
    related, inferred, _ = labels_for(ep, requirement)
    return [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if str(label) in related or str(label) in inferred]


def _amounts_in(ep: Episode, text: Any, requirement: Dict[str, Any]) -> Tuple[Set[Tuple[float, str]], Set[Tuple[float, str]]]:
    unit = unit_form
    wanted: Set[Tuple[float, str]] = set()
    forms = forms_of(requirement)
    if ep.loose:
        forms = forms | {" ".join(base_form(w) for w in tokens_of(glued(form))) for form in requirement.written or []
                         if is_conversion(requirement.value, form)}
    for form in forms:
        wanted |= {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
    found = {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*([a-z]+|\")(?![a-z0-9])", low(text))}
    units = {name for _, name in wanted}
    long_forms = {name for name in units if len(name) >= 4}

    def fits(seen: str, name: str) -> bool:
        if len(seen) >= 4 and long_forms and seen not in long_forms:
            return len(name) >= 4 and (unit_match(seen, name) or SequenceMatcher(None, seen, name).ratio() >= 0.75)
        return unit_match(seen, name)
    found = {pair for pair in found if any(fits(pair[1], name) for name in units)}
    same = {pair for pair in found if any(pair[0] == number and fits(pair[1], name) for number, name in wanted)}
    other = found - same
    reading = unit_reading(ep, requirement)
    if not reading:
        return same, other
    marks: Dict[Tuple[float, str], List[Optional[bool]]] = {}
    for written, word in figure_words(text):
        told = wanted_in(reading, word)
        if told is not None:
            marks.setdefault((figure_value(written), unit(word)), []).append(same_amount(written, *told))
    agreeing = {pair for pair, said in marks.items() if any(said)}
    same |= agreeing
    other -= agreeing
    if not same:
        other |= {pair for pair, said in marks.items() if False in said}
    return same, other


def amounts_in(ep: Episode, text: Any, requirement: Dict[str, Any]) -> Tuple[Set[Tuple[float, str]], Set[Tuple[float, str]]]:
    tag = ("amounts", text if isinstance(text, str) else str(text or ""), str(requirement.value),
           tuple(str(w) for w in requirement.written or []), tuple(str(w) for w in requirement.alike or []),
           tuple(str(w) for w in requirement.store or []), bool(requirement.filed), ep.loose, ep.unit_version)
    done = _SEEN.get(tag)
    if done is None:
        same, other = _amounts_in(ep, text, requirement)
        done = _SEEN[tag] = (frozenset(same), frozenset(other))
    return set(done[0]), set(done[1])


def is_conversion(value: str, form: Any) -> bool:
    wanted = [(float(m.group(1)), unit_form(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", low(value))]
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", low(form)):
        number, unit = float(m.group(1)), unit_form(m.group(2))
        if any(abs(number - n) < 1e-9 and not unit_match(unit, u) for n, u in wanted):
            return False
    return True


def label_has_unit(label: str, requirement: Dict[str, Any]) -> bool:
    units = {m.group(2) for form in forms_of(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
    return bool(units & name_set(label))


def has_wanted_amount(ep: Episode, text: Any, requirement: Dict[str, Any]) -> bool:
    same, others = amounts_in(ep, text, requirement)
    if same or (not others and text_says(text, requirement)):
        return True
    bare = re.fullmatch(r"\d+(?:\.\d+)?", requirement.value.strip())
    if not bare:
        return False
    named = [w for w in tokens_of(requirement.property) if len(w) >= 3]
    return any(float(m.group(1)) == float(bare.group(0)) and any(unit_match(m.group(2), w) for w in named)
               for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+|\")", low(text)))


def other_amount_only(ep: Episode, text: Any, requirement: Dict[str, Any]) -> bool:
    same, others = amounts_in(ep, text, requirement)
    return bool(others) and not same


def options_name_figure(ep: Episode, options: Any, requirement: Dict[str, Any]) -> bool:
    named = [w for w in name_set(requirement.property) if len(w) >= 5]
    for part in re.split(r"[/,;|]+", low(options)):
        if not re.search(r"\d", part) or has_wanted_amount(ep, part, requirement):
            continue
        if any(SequenceMatcher(None, word, name).ratio() >= 0.8 for word in re.findall(r"[a-z]{4,}", part) for name in named):
            return True
    return False


def other_unit_entry(entry: str, requirement: Dict[str, Any]) -> bool:
    said = " ".join(base_form(w) for w in tokens_of(glued(entry)))
    return any(said == " ".join(base_form(w) for w in tokens_of(glued(form))) and not amount_agrees(requirement.value, form)
               for form in requirement.written or [] if re.search(r"\d", str(form)))


def last_side_fits(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    side = r"\d+(?:\.\d+)?"
    for value in (page.get("facts") or {}).values():
        sizes = [part.strip() for part in re.split(r"[,;/|]+", low(value)) if re.search(side + r"\s*[a-z]*\s*[x×*]\s*" + side, part)]
        if len(sizes) != 1:
            continue
        found = re.fullmatch(r"((?:" + side + r"\s*(?:(?!x)[a-z]+)?\s*[x×*]\s*)+)(" + side + r")\s*([a-z]+)", sizes[0])
        if found and amounts_in(ep, found.group(2) + found.group(3), requirement)[0] and not amounts_in(ep, value, requirement)[1]:
            return True
    return False


def _converted_shown(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    others = []
    for form in requirement.written or []:
        found = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([a-z]+|\")\s*", low(form))
        if found and not amount_agrees(requirement.value, form):
            others.append((float(found.group(1)), unit_form(found.group(2))))
    if not others:
        return False
    page = page_of(ep, key)
    options = str(options_of(ep, key) or "")
    readings = []
    for text in (options, page.get("title")):
        if amounts_in(ep, text, requirement)[0] or amounts_in(ep, text, requirement)[1]:
            return False
        seen = {(float(n), unit_form(m.group(2))) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)*)\s*([a-z]+|\")", low(text))
                for n in re.findall(r"\d+(?:\.\d+)?", m.group(1))}
        mine = {(n, u) for n, u in seen if any(unit_match(u, other[1]) for other in others)}
        hits = {(n, u) for n, u in mine if any(unit_match(u, unit) and abs(n - number) <= 0.025 * number for number, unit in others)}
        readings.append((mine, hits))
    (opt_mine, opt_hits), (title_mine, title_hits) = readings
    if opt_mine:
        return bool(opt_hits) and opt_mine == opt_hits and title_mine <= title_hits | opt_hits
    return bool(title_hits) and title_mine == title_hits


def converted_shown(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return cached_reading(ep, "converted_on", key, requirement, lambda: _converted_shown(ep, key, requirement))


RANGE_BEFORE = "".join(r"(?<!\d" + gap + ")" for gap in ("-", "~", r"\s-", r"\s~", r"-\s", r"\s-\s"))
FIGURE = r"(\d+(?:[.]\d+)?|\d{1,3},\d{1,2})"
FIGURE_WORD = re.compile(r"(?<![0-9a-z.,])" + RANGE_BEFORE + FIGURE + r"(?![\d,])\s?(\"|[a-z]+)(?![0-9a-z])(?!\s*-?\s*1(?![\w.]))")
BARE_FIGURE = re.compile(r"\s*" + FIGURE + r"\s*")


def figure_value(written: str) -> float:
    return float(str(written).replace(",", "."))


def figure_words(text: Any) -> List[Tuple[str, str]]:
    raw = text if isinstance(text, str) else str(text or "")
    done = _SEEN.get(("figure words", raw))
    if done is None:
        done = _SEEN[("figure words", raw)] = tuple((m.group(1), m.group(2)) for m in FIGURE_WORD.finditer(low(raw)))
    return list(done)


def own_amount(requirement: Dict[str, Any]) -> Optional[Tuple[float, str]]:
    value = low(requirement.value)
    found = figure_words(value)
    if len(found) != 1 or len(re.findall(r"\d+(?:[.,]\d+)?", value)) != 1:
        return None
    return figure_value(found[0][0]), found[0][1]


def need_tag(requirement: Dict[str, Any]) -> Tuple[str, str]:
    return (low(requirement.property), low(requirement.value))


def unit_reading(ep: Episode, requirement: Dict[str, Any]) -> Optional[Rec]:
    reading = ep.unit_reads.get(need_tag(requirement))
    return reading if reading and reading.same else None


def wanted_in(reading: Rec, word: str, loose: bool = True) -> Optional[Tuple[float, bool]]:
    word = low(word).strip()
    if word in reading.same:
        return reading.same[word], word == reading.own
    form = unit_form(word)
    hits = {(amount, known == reading.own) for known, amount in reading.same.items() if unit_form(known) == form}
    if not hits and loose and len(form) >= 2:
        hits = {(amount, known == reading.own) for known, amount in reading.same.items()
                if len(unit_form(known)) >= 2 and unit_match(form, unit_form(known))}
    amounts = {amount for amount, _ in hits}
    if len(amounts) != 1:
        return None
    return next(iter(amounts)), any(own for _, own in hits)


def same_amount(written: str, wanted: float, own: bool) -> Optional[bool]:
    found = figure_value(written)
    if own:
        return abs(found - wanted) < 1e-9
    places = len(re.split(r"[.,]", written)[1]) if re.search(r"[.,]", written) else 0
    if abs(found - wanted) <= min(0.5 * 10 ** -places, Reach.convert * wanted) + 1e-9:
        return True
    return None if abs(found - wanted) <= Reach.rounded * wanted else False


def label_amounts(ep: Episode, page: Dict[str, Any], requirement: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    reading = unit_reading(ep, requirement)
    if not reading:
        return [], []
    same: List[str] = []
    other: List[str] = []
    kinds: Set[str] = set()
    for label, value in (page.get("facts") or {}).items():
        bare = BARE_FIGURE.fullmatch(low(value))
        words = tokens_of(str(label).replace("_", " "))
        found = figure_words(value)
        if bare and len(words) >= 2:
            written, told = bare.group(1), wanted_in(reading, words[-1], loose=False)
        elif len(found) == 1 and re.fullmatch(r"\s*" + re.escape(found[0][0]) + r"\s?" + re.escape(found[0][1]) + r"\s*", low(value)):
            written, told = found[0][0], wanted_in(reading, found[0][1])
        else:
            continue
        agrees = None if told is None else same_amount(written, *told)
        if agrees is not None:
            stem = [w for w in words if not (bare and w == words[-1])]
            kinds.add(" ".join(base_form(w) for w in stem))
            (same if agrees else other).append(str(label))
    if same or not other:
        return same, []
    named = name_set(requirement.property)
    naming = [label for label in other if name_set(label.replace("_", " ")) & named]
    return [], other if len(kinds) == 1 or naming else []


def own_unit_states(ep: Episode, text: Any, requirement: Dict[str, Any]) -> bool:
    reading = unit_reading(ep, requirement)
    if not reading:
        return True
    for written, word in figure_words(text):
        told = wanted_in(reading, word)
        if told is not None and told[1] and same_amount(written, *told):
            return True
    return False


def store_units(ep: Episode) -> Tuple[List[str], Dict[str, List[str]]]:
    stamp = (len(ep.pages), len(ep.rows))
    if ep.spell_memo[0] == stamp:
        return ep.spell_memo[1], ep.spell_memo[2]
    counts: Dict[str, int] = {}
    ends: Dict[str, List[str]] = {}
    texts: List[Any] = [row.get("title") for row in ep.rows.values()]
    for page in ep.pages.values():
        texts.append(page.get("title"))
        texts += [variant.get("options") for variant in page.get("variants") or [] if isinstance(variant, dict)]
        for label, value in (page.get("facts") or {}).items():
            texts.append(value)
            words = tokens_of(str(label).replace("_", " "))
            if len(words) >= 2 and BARE_FIGURE.fullmatch(low(value)) and re.fullmatch(r"[a-z]{1,12}", words[-1]):
                spots = ends.setdefault(words[-1], [])
                if str(label) not in spots and len(spots) < 3:
                    spots.append(str(label))
    for text in texts:
        for _, word in figure_words(text):
            if word != "x" and len(word) <= 12:
                counts[word] = counts.get(word, 0) + 1
    words = sorted(counts, key=lambda w: (-counts[w], w))[: Caps.unit_words]
    ep.spell_memo = (stamp, words, ends)
    return words, ends


def units_due(ep: Episode) -> List[Dict[str, Any]]:
    return [r for r in ep.needs if own_amount(r) is not None and need_tag(r) not in ep.unit_reads]


def read_units(ep: Episode) -> None:
    if not ep.pages or ep.unit_calls >= Caps.unit_calls or not may_consult(ep):
        return
    due = units_due(ep)
    if not due:
        return
    words, ends = store_units(ep)
    ep.unit_calls += 1
    shown = list(dict.fromkeys(words + [own_amount(r)[1] for r in due]))
    sent = set(shown) | set(ends)
    text = (f"Item: {ep.item}\nRequired amounts:\n" + "\n".join(f"{i}. {r.property}: {r.value}" for i, r in enumerate(due, start=1))
            + "\n\nUnit words written after figures, most used first: " + ", ".join(shown)
            + "\nLast words of fact names whose values are bare figures: "
            + ("; ".join(f"{end} ({', '.join(labels)})" for end, labels in ends.items()) or "(none)"))
    answer = consult(ep, JOB_UNITS, text)
    if answer is None:
        return
    listed = answer.get("amounts")
    if isinstance(listed, str):
        try:
            listed = json.loads(listed)
        except ValueError:
            listed = []
    given = {}
    for entry in listed if isinstance(listed, list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("number"), int) and 1 <= entry["number"] <= len(due):
            given[entry["number"]] = entry
    for position, requirement in enumerate(due, start=1):
        reading = ep.unit_reads[need_tag(requirement)] = settle_units(requirement, given.get(position) or {}, sent)
        jot(ep, f"units {requirement.value}: " + (", ".join(f"{w}={a:g}" for w, a in reading.same.items()) or "none")[:300])
    ep.unit_version += 1


def settle_units(requirement: Dict[str, Any], entry: Dict[str, Any], sent: Set[str]) -> Rec:
    number, own = own_amount(requirement) or (0.0, "")
    same: Dict[str, float] = {}

    def pairs(name: str) -> List[Tuple[str, float]]:
        out = []
        for item in entry.get(name) or []:
            if isinstance(item, dict):
                word, amount = low(item.get("unit")).strip(), positive(item.get("amount"))
                if amount is not None and re.fullmatch(r'[a-z]{1,12}|"', word):
                    out.append((word, amount))
        return out
    if entry.get("counts_items") is not False:
        return Rec(same={}, own=own)
    for word, amount in pairs("same") + pairs("more"):
        if (own.startswith(word) and word != own and unit_form(word) != unit_form(own)
                and (len(own) <= 3 or abs(amount - number) > 1e-9 * max(1.0, number))):
            continue
        if len(word) == 1 and word.isalpha() and not own.startswith(word) and abs(amount - number) <= 1e-9 * max(1.0, number):
            continue
        same.setdefault(word, amount)
    reading = Rec(same=same, own=own)
    told = wanted_in(reading, own) if own else None
    if not own or (told is not None and abs(told[0] - number) > 1e-9 * max(1.0, number)):
        return Rec(same={}, own=own)
    reading.same.setdefault(own, number)
    return reading


def _level_of(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> int:
    page = page_of(ep, key)
    options = str(options_of(ep, key) or "")
    title = page.get("title")
    kind = need_kind(ep, requirement)
    if kind == "amount":
        for token in {w for w in tokens_of(page.get("brand")) if re.fullmatch(r"\d+[a-z]{1,2}", w)}:
            options = re.sub(rf"(?i)(?<![a-z0-9.]){token}(?![a-z0-9])", " ", options)
            title = re.sub(rf"(?i)(?<![a-z0-9.]){token}(?![a-z0-9])", " ", str(title or ""))
    related, _, words = labels_for(ep, requirement)
    own = [(label, fact_entries(value)) for label, value in facts_for(ep, page, requirement)]
    singles = [(label, entries[0]) for label, entries in own if len(entries) == 1]
    lists = [(label, entry) for label, entries in own if len(entries) > 1 for entry in entries]
    stated = any(entry_carries(ep, entry, requirement, label) and not refused_entry(requirement, entry) for label, entry in singles)
    listed = any(entry_carries(ep, entry, requirement, label) and not refused_entry(requirement, entry) for label, entry in lists)
    value_words = {w for form in forms_of(requirement) for w in form.split()}
    elsewhere = any(text_says(value, requirement) for value in (page.get("facts") or {}).values())

    if kind == "amount":
        if other_amount_only(ep, options, requirement) or options_name_figure(ep, options, requirement):
            return -1
        number = re.search(r"\d+(?:\.\d+)?", requirement.value)
        if has_wanted_amount(ep, options, requirement):
            if not own_unit_states(ep, options, requirement) and label_amounts(ep, page, requirement)[1]:
                return 1
            side = r"\d+(?:\.\d+)?\s*(?:(?!x)[a-z]+)?"
            joined = side + r"(?:\s*[x×*]\s*" + side + r")+"
            apart = re.sub(joined, " ", low(options))
            if not has_wanted_amount(ep, apart, requirement) and any(
                    len(re.findall(r"\d+(?:\.\d+)?", m.group(0))) >= 3 and has_wanted_amount(ep, m.group(0), requirement)
                    for m in re.finditer(joined, low(options))):
                return 1
            return 1 if amounts_in(ep, apart, requirement)[1] and has_wanted_amount(ep, apart, requirement) else 3
        unit_says, unit_denies = label_amounts(ep, page, requirement)
        if unit_says:
            if amounts_in(ep, title, requirement)[1] and not amounts_in(ep, options, requirement)[0] and not amounts_in(ep, options, requirement)[1]:
                return 1
            return 3
        if unit_denies:
            return 1 if has_wanted_amount(ep, title, requirement) else -1
        bare = [label for label, entry in singles if number and re.fullmatch(r"\d+(?:\.\d+)?", entry) and float(entry) == float(number.group(0))]
        if any(label_has_unit(label, requirement) for label in bare) or any(has_wanted_amount(ep, entry, requirement) for _, entry in singles):
            if amounts_in(ep, title, requirement)[1] and not amounts_in(ep, options, requirement)[0] and not amounts_in(ep, options, requirement)[1]:
                return 1
            return 3
        if any(other_unit_entry(pair[1], requirement) for pair in singles):
            return 2
        if bare:
            return 2 if has_wanted_amount(ep, title, requirement) else 1
        if any(amounts_in(ep, entry, requirement)[1] or (re.search(r"\d", entry) and label_has_unit(label, requirement)) for label, entry in singles):
            return -1
        if has_wanted_amount(ep, title, requirement):
            return 1 if amounts_in(ep, title, requirement)[1] else 2
        if other_amount_only(ep, title, requirement) and not amounts_in(ep, options, requirement)[0]:
            return -1
        for value in (page.get("facts") or {}).values():
            if amounts_in(ep, value, requirement)[1]:
                continue
            for entry in fact_entries(value):
                if amounts_in(ep, entry, requirement)[0] and len(re.findall(r"\d+(?:\.\d+)?", entry)) == 1:
                    return 2
        if converted_shown(ep, key, requirement) or last_side_fits(ep, key, requirement):
            return 1
        return 1 if listed or any(has_wanted_amount(ep, value, requirement) for value in (page.get("facts") or {}).values()) else 0

    named_as = ep.name_marks.get((key, requirement.property, requirement.value))
    if kind == "colour":
        wanted = forms_of(requirement)
        parts = [{base_form(w.strip(".")) for reading in (low(part), glued(part)) for w in re.split(r"[^a-z0-9.]+", reading) if w.strip(".")}
                 for part in re.split(r"[/,;|]+|\s+-\s+", options)]
        named = [part for part in parts if any(set(form.split()) <= part for form in wanted)]
        raw = [part.strip() for part in re.split(r"[/,;|]+|\s+-\s+", options)]
        if named and all(refused_entry(requirement, pair[0]) for pair in zip(raw, parts) if pair[1] in named):
            return -1
        if named:
            alone = any(not ((part & words) - value_words) and not plain_tokens(part - value_words) for part in named)
            mixed = named_as != "only" and blended_colour(ep, key, requirement)
            return 3 if alone and not mixed and named_as not in ("among", "other") else 1
        joined = [{base_form(w) for reading in (low(part), glued(part)) for w in re.split(r"[^a-z0-9.\-]+", reading) if w}
                  for part in re.split(r"[/,;|]+|\s+-\s+", options)]
        if any(set(form.split()) <= part for form in wanted for part in joined):
            return 1
        if stated:
            return 1 if options.strip() else 3
        if any(form.replace(" ", "") in low(options).replace(" ", "") for form in wanted):
            return -1
        before = ep.replaced.get(low(requirement.value))
        if before and any(set(form.split()) <= part for form in forms_of(Rec(requirement, value=before, written=[], alike=[])) for part in parts):
            return -1
        if named_as == "shade":
            return 1
        alike = any(set(form.split()) <= part for form in forms_of(requirement, loose=True) for part in parts)
        if alike or named_as in ("only", "among"):
            return 1
        if options.strip():
            return -1
        return 1 if listed else 0

    if kind == "material":
        told = options_material_level(ep, options, requirement)
        if told is not None:
            return told
        exactly = any(entry_equals(ep, entry, requirement, label) and not re.search(r"[+&]", str(raw))
                      for (label, entry), raw in zip(singles, [value for label, value in facts_for(ep, page, requirement)
                                                             if len(fact_entries(value)) == 1]))
        if stated and exactly:
            return 3
        if stated:
            return 1
        if named_as in ("among", "other"):
            if named_as == "other" and text_says(title, requirement):
                return 0
            return 1 if named_as == "among" else -1
        contrary = bool(singles)
        if named_as is None and text_says(options, requirement):
            named_too = ({base_form(w) for w in tokens_of(options)} & words) - value_words
            return 1 if named_too else 2
        if named_as == "only":
            return 1 if contrary else 2
        if text_says(title, requirement):
            named_too = ({base_form(w) for w in tokens_of(title)} & words) - value_words
            return 1 if named_too or contrary else 2
        if listed or text_says(title, requirement, loose=True):
            return 1
        if contrary:
            return -1
        return 0

    if stated:
        return 3 if any(entry_equals(ep, entry, requirement, label) for label, entry in singles) else 1
    if listed or any(entry_carries(ep, entry, requirement, label, loose=True) for label, entry in singles + lists):
        return 1
    if own:
        if stated_by_kin_fact(ep, page, requirement):
            return 1
        return -1
    if stated_by_other_fact(ep, page, requirement):
        return 1
    if related:
        return -1
    return 1 if elsewhere or text_says(title, requirement) else 0


def level_of(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> int:
    return cached_reading(ep, "plain", key, requirement, lambda: _level_of(ep, key, requirement))


def _exact_score(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> int:
    page = page_of(ep, key)
    options = str(options_of(ep, key) or "")
    score = 0
    for label, value in facts_for(ep, page, requirement):
        entries = fact_entries(value)
        if len(entries) == 1:
            score += 1 if entry_equals(ep, entries[0], requirement, label) else (0 if entry_carries(ep, entries[0], requirement, label) else -1)
    return score + int(entry_matches(options, requirement))


def exact_score(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> int:
    return cached_reading(ep, "exact", key, requirement, lambda: _exact_score(ep, key, requirement))


def level_required(ep: Episode, requirement: Dict[str, Any]) -> int:
    return 2 if need_kind(ep, requirement) in ("amount", "material") else 3


def page_states(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return level_of(ep, key, requirement) >= 1


def stated_by_other_fact(ep: Episode, page: Dict[str, Any], requirement: Dict[str, Any]) -> bool:
    mine = {label for label, _ in facts_for(ep, page, requirement)}
    for label, value in (page.get("facts") or {}).items():
        entries = fact_entries(value)
        if str(label) not in mine and len(entries) == 1 and entry_equals(ep, entries[0], requirement, str(label)):
            return True
    return False


def stated_by_kin_fact(ep: Episode, page: Dict[str, Any], requirement: Dict[str, Any]) -> bool:
    mine = {label for label, _ in facts_for(ep, page, requirement)}
    wanted = name_set(requirement.property) - {"type"}
    for label, value in (page.get("facts") or {}).items():
        entries = fact_entries(value)
        if (str(label) not in mine and wanted & name_set(label) and len(entries) == 1
                and entry_equals(ep, entries[0], requirement, str(label))):
            return True
    return False


def label_closeness(ep: Episode, label: str, requirement: Dict[str, Any]) -> Tuple[int, int, int]:
    wanted, have = name_set(requirement.property), name_set(label)
    shelf = name_set(shelf_label(ep) or ep.category or ep.item)
    other = have - wanted
    departments = bool(other) and other <= shelf
    return (len(wanted & have) - (0 if departments else len(other)), int(departments), len(wanted & have))


def _closest_label_says(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> int:
    page = page_of(ep, key)
    mine = {label for label, _ in facts_for(ep, page, requirement)}
    wanted = name_set(requirement.property)
    agree: Optional[Tuple[int, int, int]] = None
    differ: Optional[Tuple[int, int, int]] = None
    agree_own: Optional[Tuple[int, int, int]] = None
    differ_own: Optional[Tuple[int, int, int]] = None
    for label, value in (page.get("facts") or {}).items():
        label, entries = str(label), fact_entries(value)
        if not entries:
            continue
        is_value = len(entries) == 1 and entry_equals(ep, entries[0], requirement, label)
        if not is_value and label not in mine and len(wanted & name_set(label)) < 2:
            continue
        near = label_closeness(ep, label, requirement)
        if not is_value and len(entries) == 1 and entry_carries(ep, entries[0], requirement, label):
            is_value = True
        if not is_value and len(entries) > 1 and label in mine and any(entry_equals(ep, e, requirement, label) for e in entries):
            is_value = True
        if is_value:
            agree = near if agree is None else max(agree, near)
            if label in mine:
                agree_own = near if agree_own is None else max(agree_own, near)
        else:
            differ = near if differ is None else max(differ, near)
            if label in mine:
                differ_own = near if differ_own is None else max(differ_own, near)
    if agree is None:
        return -1 if differ is not None else 0
    if differ is None:
        return 1
    if agree == differ and agree_own == agree and (differ_own is None or differ_own < differ):
        return 1
    return (agree > differ) - (differ > agree)


def closest_label_says(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> int:
    return cached_reading(ep, "nearest_label", key, requirement, lambda: _closest_label_says(ep, key, requirement))


def _usual_longer_entry(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    longer = [entries[0] for label, value in facts_for(ep, page, requirement) for entries in [fact_entries(value)]
              if len(entries) == 1 and entry_carries(ep, entries[0], requirement, label) and not entry_equals(ep, entries[0], requirement, label)]
    if not longer:
        return True
    related, inferred, _ = labels_for(ep, requirement)
    shelf = shelf_pages(ep)
    holding: Dict[str, int] = {}
    alone = 0
    for other in shelf:
        seen: Set[str] = set()
        for label, value in (other.get("facts") or {}).items():
            if str(label) not in related and str(label) not in inferred:
                continue
            for entry in fact_entries(value):
                if entry in seen:
                    continue
                seen.add(entry)
                if entry_equals(ep, entry, requirement, str(label)):
                    alone += 1
                elif entry_carries(ep, entry, requirement, str(label)):
                    holding[entry] = holding.get(entry, 0) + 1
    most = max(holding.values(), default=0)
    return any(holding.get(entry, 0) == most and most >= max(alone, 1) for entry in longer)


def usual_longer_entry(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return cached_reading(ep, "usual_entry", key, requirement, lambda: _usual_longer_entry(ep, key, requirement))


def only_in_list(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    named = facts_for(ep, page, requirement)
    alone = any(len(fact_entries(value)) == 1 and entry_carries(ep, fact_entries(value)[0], requirement, label) for label, value in named)
    among = any(len(fact_entries(value)) > 1 and any(entry_equals(ep, e, requirement, label) for e in fact_entries(value)) for label, value in named)
    return among and not alone


def list_size(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> int:
    page = page_of(ep, key)
    lengths = [len(fact_entries(value)) for label, value in facts_for(ep, page, requirement)
               if len(fact_entries(value)) > 1 and any(entry_equals(ep, e, requirement, label) for e in fact_entries(value))]
    return min(lengths) if lengths else 0


def _options_say_other(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    mine = forms_of(requirement) | forms_of(requirement, loose=True)
    wanted = {w for form in mine for w in form.split()}
    related, inferred, _ = labels_for(ep, requirement)
    known: Set[str] = set()
    for page in ep.pages.values():
        for label, value in (page.get("facts") or {}).items():
            if str(label) in related or str(label) in inferred:
                known |= {entry for entry in fact_entries(value) if re.fullmatch(r"[a-z]{3,}", entry)}
    known -= wanted
    options = str(options_of(ep, key) or "")
    parts = [{base_form(w) for w in re.split(r"[^a-z0-9]+", low(part)) if w} for part in re.split(r"[/,;|]+", options)]
    named = any(set(form.split()) <= words for form in mine for words in parts)
    return not named and any(words & known for words in parts)


def options_say_other(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return cached_reading(ep, "options_name_other", key, requirement, lambda: _options_say_other(ep, key, requirement))


def _fact_contradicts(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    for label, value in facts_for(ep, page, requirement):
        entries = fact_entries(value)
        if len(entries) == 1 and not entry_carries(ep, entries[0], requirement, label):
            return True
    return False


def fact_contradicts(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return cached_reading(ep, "gainsaid", key, requirement, lambda: _fact_contradicts(ep, key, requirement))


def shelf_materials(ep: Episode, requirement: Dict[str, Any]) -> Set[str]:
    related, inferred, _ = labels_for(ep, requirement)
    named = name_set(ep.item) | name_set(shelf_label(ep) or ep.category)
    seen: Dict[str, Set[str]] = {}
    for pid, page in ep.pages.items():
        for label, value in (page.get("facts") or {}).items():
            entries = fact_entries(value)
            if (str(label) in related or str(label) in inferred) and len(entries) == 1 and re.fullmatch(r"[a-z ]{3,}", entries[0]):
                seen.setdefault(entries[0], set()).add(str(pid))
    return {entry for entry, pids in seen.items() if len(pids) >= 2 and not set(entry.split()) & named}


def options_material_level(ep: Episode, options: str, requirement: Dict[str, Any]) -> Optional[int]:
    words = [base_form(w) for w in re.split(r"[^a-z0-9]+", low(options)) if w]
    if not words:
        return None
    text = " " + " ".join(words) + " "
    wanted = forms_of(requirement)
    value_words = {w for form in wanted for w in form.split()}
    if not any(" %s " % form in text for form in wanted):
        return None
    others = {m for m in shelf_materials(ep, requirement) - wanted if " %s " % m in text and not value_words & set(m.split())}
    return -1 if others else 3


def shade_in_fact(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    _, _, words = labels_for(ep, requirement)
    value_words = {w for form in forms_of(requirement) for w in form.split()}
    for label, value in facts_for(ep, page, requirement):
        entries = fact_entries(value)
        if len(entries) == 1 and entry_carries(ep, entries[0], requirement, label):
            beside = set(entries[0].split()) - value_words
            return bool(beside) and not (beside & words) and all(re.fullmatch(r"[a-z]{3,}", w) for w in beside)
    return False


def two_colours(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    wanted = {w for form in forms_of(requirement) for w in form.split()}
    related, inferred, _ = labels_for(ep, requirement)
    known: Set[str] = set()
    for page in ep.pages.values():
        for label, value in (page.get("facts") or {}).items():
            if str(label) in related or str(label) in inferred:
                known |= {entry for entry in fact_entries(value) if re.fullmatch(r"[a-z]{3,}", entry)}
    known -= wanted
    options = str(options_of(ep, key) or "")
    parts = [{base_form(w) for w in re.split(r"[^a-z0-9]+", low(part)) if w} for part in re.split(r"[/,;|]+", options)]
    named = any(set(form.split()) <= words for form in forms_of(requirement) for words in parts)
    return named and any(words & known for words in parts)


def blended_colour(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    _, _, words = labels_for(ep, requirement)
    wanted = {w for form in forms_of(requirement) for w in form.split()}
    others = words - wanted - {w for form in forms_of(requirement, loose=True) for w in form.split()}
    options = str(options_of(ep, key) or "")
    for part in re.split(r"\s+/\s+|[,;|]+", low(options)):
        tokens = [base_form(t) if t[0].isalnum() and t != "and" else "+" for t in re.findall(r"[a-z0-9]+|(?<=[a-z])/(?=[a-z])|[+&]", part)]
        for at, token in enumerate(tokens[1:-1], start=1):
            if token == "+" and {tokens[at - 1], tokens[at + 1]} & wanted and {tokens[at - 1], tokens[at + 1]} & others:
                return True
    return False


def _variant_names_other(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    options = str(options_of(ep, key) or "")
    if not options.strip() or need_kind(ep, requirement) != "fact" or text_says(options, requirement) or text_says(options, requirement, loose=True):
        return False
    value_words = {w for form in forms_of(requirement, loose=True) for w in form.split()}
    others: Set[str] = set()
    for label, value in facts_for(ep, page, requirement):
        entries = fact_entries(value)
        if len(entries) >= 2:
            for entry in entries:
                if not entry_carries(ep, entry, requirement, label):
                    others |= {w for w in entry.split() if re.fullmatch(r"[a-z]{3,}", w)}
    others -= value_words | name_set(ep.item) | name_set(requirement.property)
    if not others:
        return False
    parts = {base_form(w) for w in re.split(r"[^a-z0-9]+", low(options)) if w}
    return bool(parts & others)


def variant_names_other(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return cached_reading(ep, "other_named", key, requirement, lambda: _variant_names_other(ep, key, requirement))


def buyable(ep: Episode, key: Pick) -> bool:
    seen = stock_of(ep, key)
    price = seen.price
    if seen.in_stock is False or key in ep.dropped_keys:
        return False
    return ep.limit is None or not isinstance(price, float) or price <= ep.limit + 1e-9


def for_sale(ep: Episode, key: Pick) -> bool:
    seen = stock_of(ep, key)
    price = seen.price
    return seen.in_stock is not False and (ep.limit is None or not isinstance(price, float) or price <= ep.limit + 1e-9)


def slightly_over(ep: Episode, key: Pick, reach: float = Reach.over) -> bool:
    seen = stock_of(ep, key)
    price = seen.price
    if ep.limit is None or not isinstance(price, float) or seen.in_stock is False or key in ep.dropped_keys:
        return False
    first, opening = seen.first, ep.first_limit
    if isinstance(first, float) and price > first + 1e-9 and opening is not None and price > opening + 1e-9:
        return False
    return ep.limit + 1e-9 < price <= ep.limit * reach


def candidate_keys(ep: Episode) -> List[Pick]:
    out = []
    any_shelved = shelf_seen(ep)
    for product_id, page in ep.pages.items():
        if any_shelved and not on_shelf(ep, page):
            continue
        for variant in page.get("variants") or []:
            key = (product_id, str(variant.get("sku")))
            if (buyable(ep, key) or slightly_over(ep, key)) and (not ep.named_keys or key in ep.named_keys):
                out.append(key)
    return out


def words_fit(ep: Episode, key: Pick) -> bool:
    verdict = verdict_of(ep, key)
    met = verdict.met or []
    return bool(verdict.kind_ok) and len(met) >= len(ep.needs) and all(met[: len(ep.needs)])


def fits_now(ep: Episode, key: Pick) -> bool:
    page = page_of(ep, key)
    if not words_fit(ep, key) or not buyable(ep, key):
        return False
    shelved = on_shelf(ep, page) or not shelf_seen(ep)
    first = not ep.cart and ep.first_key is None
    if first:
        return shelved and maker_fits(ep, page) and first_cart_open(ep, key)
    if ep.first_key is not None and (not makers_spelt(ep, page) or on_twin_shelf(ep, page)):
        return False
    return shelved and maker_fits(ep, page)


def makers_spelt(ep: Episode, page: Dict[str, Any]) -> bool:
    shown = [set(maker_words(page.get("brand"))), set(maker_words(dict(page.get("facts") or {}).get("brand")))]
    for requirement in ep.needs:
        if "brand" in name_set(requirement.property):
            asked = set(maker_words(requirement.value))
            if asked and not any(words and asked <= words for words in shown):
                return False
    return True


def changed_needs(ep: Episode) -> List[Dict[str, Any]]:
    if ep.first_key is None:
        return []
    held = set(ep.cart_needs)
    return [r for r in ep.needs if (low(r.property), low(r.value)) not in held]


def need_held(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    kind = need_kind(ep, requirement)
    if kind == "colour":
        return reliance_of(ep, key, requirement) >= Belief.strong - 1e-9 or shade_alone(ep, key, requirement)
    level = level_of(ep, key, requirement)
    if kind == "fact" and level >= 1 and reliance_of(ep, key, requirement) >= Belief.strong - 1e-9:
        return True
    return level >= level_required(ep, requirement)


def firm_on_change(ep: Episode, key: Pick) -> bool:
    return all(need_held(ep, key, r) and (need_kind(ep, r) == "colour" or (
        reliance_of(ep, key, r) >= Belief.strong - 1e-9 and (need_kind(ep, r) != "fact" or own_label_states(ep, key, r))
        and (need_kind(ep, r) != "amount" or amount_written(ep, key, r)))) for r in changed_needs(ep))


def amount_written(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    texts = [low(t) for t in [page.get("title"), options_of(ep, key)] + list((page.get("facts") or {}).values()) if t]
    for form in [requirement.value] + list(requirement.written or []):
        found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+)", low(str(form)).strip())
        if found and any(re.search(rf"(?<![\d.]){re.escape(found.group(1))}\s*{re.escape(found.group(2)[:2])}", text) for text in texts):
            return True
    return False


def firm_now(ep: Episode, key: Pick) -> bool:
    return bool(verdict_of(ep, key).kind_ok) and all(need_held(ep, key, r) for r in ep.needs) and firm_on_change(ep, key)


def shade_alone(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    if need_kind(ep, requirement) != "colour" or ep.name_marks.get((key, requirement.property, requirement.value)) != "shade":
        return False
    return level_of(ep, key, requirement) >= 1 and any(re.fullmatch(r"[a-z]{3,}", w) for w in tokens_of(options_of(ep, key)))


def own_label_states(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    named = labels_named(ep, requirement.property)
    if not named:
        return True
    facts = page_of(ep, key).get("facts") or {}
    for label in named:
        stated = facts.get(label)
        if stated is not None and any(entry_carries(ep, entry, requirement, label) for entry in fact_entries(stated)):
            return True
    return False


def labels_named(ep: Episode, prop: str) -> Set[str]:
    tag = low(prop)
    seen = ep.own_label_memo.get(tag)
    if seen is not None and seen[0] == len(ep.pages):
        return seen[1]
    wanted = name_set(prop)
    found: Set[str] = set()
    for page in shelf_pages(ep):
        found.update(str(name) for name in (page.get("facts") or {}) if name_set(name) == wanted)
    ep.own_label_memo[tag] = (len(ep.pages), found)
    return found


def maker_words(text: Any) -> List[str]:
    words = tokens_of(text)
    while words and words[0] in ("the", "a", "an"):
        words = words[1:]
    return words


def maker_fits(ep: Episode, page: Dict[str, Any]) -> bool:
    wanted = maker_words(ep.maker)
    if not wanted:
        return True
    for said in (page.get("brand"), (page.get("facts") or {}).get("brand")):
        have = maker_words(said)
        if have and (set(wanted) <= set(have) or "".join(wanted) == "".join(have)):
            return True
    return False


def confidence(ep: Episode, key: Pick) -> float:
    worth = 1.0
    for requirement in ep.needs:
        worth *= reliance_of(ep, key, requirement)
    return round(worth, 4)


def reliance_of(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> float:
    return cached_reading(ep, "reliance", key, requirement, lambda: share_reading(ep, key, requirement, _reliance_of(ep, key, requirement)))


def _reliance_of(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> float:
    level, kind = level_of(ep, key, requirement), need_kind(ep, requirement)
    if kind == "fact":
        page = page_of(ep, key)
        alone = level >= 3 and any(len(fact_entries(value)) == 1 and entry_equals(ep, fact_entries(value)[0], requirement, label)
                                   for label, value in facts_for(ep, page, requirement))
        if level >= 1 and not alone and variant_names_other(ep, key, requirement):
            return Belief.weak
        nearest = closest_label_says(ep, key, requirement)
        listed = list_size(ep, key, requirement) if only_in_list(ep, key, requirement) else 0
        if level >= 3:
            if nearest < 0:
                return Belief.slight
            if nearest > 0 and listed:
                return list_trust(listed)
            if nearest > 0 and exact_score(ep, key, requirement) > 0 and not fact_contradicts(ep, key, requirement):
                return Belief.whole
            return Belief.strong if nearest > 0 else Belief.even
        if level >= 1 and nearest < 0:
            return Belief.slight
        if level >= 1:
            if listed:
                return list_trust(listed)
            within = any(len(fact_entries(value)) == 1 and entry_carries(ep, fact_entries(value)[0], requirement, label)
                         or any(entry_equals(ep, e, requirement, label) for e in fact_entries(value))
                         for label, value in facts_for(ep, page, requirement))
            related, inferred, _ = labels_for(ep, requirement)
            if (related or inferred) and not facts_for(ep, page, requirement):
                return Belief.weak
            if within and not listed and not usual_longer_entry(ep, key, requirement):
                return Belief.weak
            if within:
                return Belief.strong
            if stated_by_kin_fact(ep, page, requirement):
                return Belief.even
            if stated_by_other_fact(ep, page, requirement):
                return Belief.weak
        return Belief.slight
    if kind == "amount":
        if level == 1 and (converted_shown(ep, key, requirement) or last_side_fits(ep, key, requirement)):
            return Belief.even
        return Belief.whole if level >= 2 else Belief.weak if level == 1 else Belief.slight
    if kind == "colour":
        named_as = ep.name_marks.get((key, requirement.property, requirement.value))
        if named_as == "shade" and level >= 1:
            return Belief.even if str(options_of(ep, key) or "").strip() else Belief.weak
        if named_as in ("only", "among") and level >= 1 and str(options_of(ep, key) or "").strip():
            if named_as == "among":
                return Belief.weak
            if level < 3:
                return Belief.strong
        if options_say_other(ep, key, requirement):
            return Belief.slight
        if level >= 1 and named_as != "only" and blended_colour(ep, key, requirement):
            return Belief.weak
        if level >= 3:
            own_word = Rec(requirement, written=[], alike=[])
            if two_colours(ep, key, requirement):
                return Belief.weak
            return Belief.whole if entry_matches(options_of(ep, key), own_word) or exact_score(ep, key, requirement) > 0 else Belief.strong
        own = (text_says(options_of(ep, key), requirement) or exact_score(ep, key, requirement) > 0
               or shade_in_fact(ep, key, requirement))
        if level >= 1 and own and ep.name_marks.get((key, requirement.property, requirement.value)) in ("among", "other"):
            return Belief.weak
        if level >= 1 and own and two_colours(ep, key, requirement):
            return Belief.weak
        return Belief.strong if level >= 1 and own else Belief.weak if level >= 1 else Belief.slight
    if kind == "material" and level >= 1 and own_material_other(ep, key, requirement):
        return Belief.even
    if level >= 3:
        return Belief.whole
    if level == 2:
        return Belief.strong
    if level == 1:
        return Belief.weak if list_size(ep, key, requirement) > 3 else Belief.strong
    return Belief.slight


def own_material_other(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    named = facts_for(ep, page, requirement)
    if any(any(entry_carries(ep, e, requirement, label) for e in fact_entries(value)) for label, value in named):
        return False
    others = shelf_materials(ep, requirement)
    return any(len(fact_entries(value)) == 1 and fact_entries(value)[0] in others for _, value in named)


def share_reading(ep: Episode, key: Pick, requirement: Dict[str, Any], value: float) -> float:
    if value >= Belief.strong or need_kind(ep, requirement) != "colour":
        return value
    if ep.name_marks.get((key, requirement.property, requirement.value)) not in (None, "none", "unread"):
        return value
    word = option_lead(ep, key)
    if not word or re.search(r"\d", word) or set(word.split()) & set(tokens_of(low(requirement.value))):
        return value
    for (other, prop, wanted), mark in ep.name_marks.items():
        if mark == "only" and other != key and prop == requirement.property and wanted == requirement.value and option_lead(ep, other) == word:
            return Belief.strong
    return value


def option_lead(ep: Episode, key: Pick) -> str:
    parts = [p for p in re.split(r"[/,;|+]+", low(options_of(ep, key) or "")) if p.strip()]
    return " ".join(tokens_of(parts[0])) if parts else ""


def list_trust(length: int) -> float:
    return Belief.list_short if length <= 3 else Belief.list_long if length <= 7 else Belief.slight


def solidly_stated(ep: Episode, key: Pick) -> bool:
    by_words = verdict_of(ep, key).by == "words"
    return by_words and all(level_of(ep, key, r) >= 2 for r in ep.needs)


def firmly_stated(ep: Episode, key: Pick) -> bool:
    verdict = verdict_of(ep, key)
    if verdict.by != "words":
        return False
    return all(level_of(ep, key, r) >= level_required(ep, r) for r in ep.needs)


def holds_request(ep: Episode, key: Pick) -> bool:
    stated = [r for r in ep.needs if r.stated]
    return bool(verdict_of(ep, key).kind_ok) and all(level_of(ep, key, r) >= level_required(ep, r) for r in stated)


def meets_choice(ep: Episode, key: Pick) -> bool:
    met = (verdict_of(ep, key).met or [])[: len(ep.needs)]
    marks = [x for x, r in zip(met, ep.needs) if r.chosen]
    return bool(marks) and all(marks)


def search_hit(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return cached_reading(ep, "value_hit", key, requirement, lambda: _search_hit(ep, key, requirement))


def _search_hit(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    queries = ep.hit_by.get(key[0]) or set()
    if not queries:
        return False
    forms = [form.split() for form in forms_of(requirement) if form]
    for query in queries:
        words = tokens_of(query)
        if any(all(any(word_alike(w, q) for q in words) for w in form) for form in forms):
            return True
    return False


def hit_count(ep: Episode, key: Pick) -> int:
    return sum(1 for r in ep.needs if reliance_of(ep, key, r) < Belief.whole and search_hit(ep, key, r))


def value_word_on_page(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    page = page_of(ep, key)
    texts = [page.get("title"), options_of(ep, key)] + list((page.get("facts") or {}).values())
    return any(text_says(text, requirement) for text in texts if text)


def figure_shown(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    figures = set(re.findall(r"\d+(?:\.\d+)?", requirement.value))
    if len(figures) < 2:
        return False
    page = page_of(ep, key)
    texts = [page.get("title"), options_of(ep, key)] + list((page.get("facts") or {}).values())
    return any(f in figures for text in texts for f in re.findall(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])", low(text)))


def near_fits(ep: Episode) -> List[Pick]:
    def score(key: Pick) -> Tuple[Any, ...]:
        verdict = ep.verdicts[key]
        met = (verdict.met or [])[: len(ep.needs)]
        chosen = sum(1 for x, r in zip(met, ep.needs) if x and r.chosen)
        carried = sum(1 for x, r in zip(met, ep.needs) if not x and value_word_on_page(ep, key, r))
        found = sum(1 for x, r in zip(met, ep.needs) if not x and search_hit(ep, key, r))
        against = sum(1 for x, r in zip(met, ep.needs) if not x and level_of(ep, key, r) < 0)
        surely = round(sum(reliance_of(ep, key, r) for x, r in zip(met, ep.needs) if x), 3)
        figure = rank_figure(ep, key)
        standing = -float(figure) if is_number(figure) else 0.0
        if ep.direction == "lower":
            standing = -standing
        return (-int(bool(verdict.kind_ok)), -chosen, -sum(1 for x in met if x), -carried, -found, against, -partly_said(ep, key, met),
                -surely, standing, price_now(ep, key) or 0.0)
    return sorted((k for k in ep.verdicts if buyable(ep, k)), key=score)


def nearest_key(ep: Episode) -> Optional[Pick]:
    def nearness(key: Pick) -> Tuple[Any, ...]:
        verdict = verdict_of(ep, key)
        met = (verdict.met or [])[: len(ep.needs)]
        stated = sum(1 for x, r in zip(met, ep.needs) if x and r.stated)
        carried = sum(1 for x, r in zip(met, ep.needs) if not x and value_word_on_page(ep, key, r))
        found = sum(1 for x, r in zip(met, ep.needs) if not x and search_hit(ep, key, r))
        against = sum(1 for x, r in zip(met, ep.needs) if not x and level_of(ep, key, r) < 0)
        return (-int(bool(verdict.kind_ok)), -stated, -sum(1 for x in met if x), -carried, -found, against, -partly_said(ep, key, met),
                -int(key in ep.cart), price_now(ep, key) or 0.0)
    open_keys = [k for k in ep.verdicts if for_sale(ep, k)]
    return min(open_keys, key=nearness) if open_keys else None


def partly_said(ep: Episode, key: Pick, met: List[Any]) -> int:
    page = page_of(ep, key)
    count = 0
    for position, requirement in enumerate(ep.needs):
        if position < len(met) and met[position] or re.search(r"\d", requirement.value):
            continue
        wanted = {base_form(w) for form in forms_of(requirement) for w in form.split()}
        for label, value in facts_for(ep, page, requirement):
            named = name_set(label)
            if any(words and all(any(word_alike(w, v) for v in wanted) for w in words)
                   for words in ([w for w in entry.split() if not any(word_alike(w, n) for n in named)] for entry in fact_entries(value))):
                count += 1
                break
    return count


def over_limit_fits(ep: Episode) -> List[Pick]:
    if ep.moved:
        return []
    any_shelved = shelf_seen(ep)
    out = []
    for key in ep.verdicts:
        page = page_of(ep, key)
        verdict = verdict_of(ep, key)
        met = (verdict.met or [])[: len(ep.needs)]
        fits_rest = bool(verdict.kind_ok) and len(met) >= len(ep.needs) and all(x for x, r in zip(met, ep.needs) if not r.chosen)
        if not slightly_over(ep, key) or not fits_rest or (any_shelved and not on_shelf(ep, page)):
            continue
        if ep.maker and not ep.maker_picked and not maker_fits(ep, page):
            continue
        out.append(key)
    return sorted(out, key=lambda k: (-confidence(ep, k), price_now(ep, k) or 0.0))


def ranked_keys(ep: Episode) -> List[Pick]:
    if past_order_time(ep) and ep.last_order:
        return [k for k in ep.last_order if fits_now(ep, k)]
    ep.last_order = rank_now(ep)
    return list(ep.last_order)


def rank_now(ep: Episode) -> List[Pick]:
    if ep.direction in ("higher", "lower"):
        higher = ep.direction == "higher"
    else:
        higher = not re.search(r"\b(low|least|small|short|few|min|light)", low(ep.rank_by))
    by_price = price_is_priority(ep)
    by_figure = bool(ep.rank_by) and not by_price
    fitting = [k for k in ep.verdicts if fits_now(ep, k)]

    def number(key: Pick) -> Optional[float]:
        value = rank_figure(ep, key)
        return float(value) if is_number(value) else None

    figures = {k: number(k) for k in fitting} if by_figure else {}
    trust = {k: confidence(ep, k) for k in fitting}
    fixed = fixed_amount(ep) if by_figure else None
    if fixed is not None and any(v is not None and abs(v - fixed) < 1e-9 for v in figures.values()):
        for key in fitting:
            if figures[key] is not None and abs(figures[key] - fixed) >= 1e-9:
                trust[key] = round(trust[key] * Belief.slight, 4)

    measured = by_figure and bool(count_unit(ep)) and not count_noun(ep)
    weight = {k: (1.0 if figure_own(ep, k, figures[k]) else Belief.strong if measured and unit_absent(ep, k) else Belief.weak)
              for k in fitting if figures.get(k) is not None}
    named: Dict[str, Tuple[float, float]] = {}
    top = max(trust.values(), default=0.0) or 1.0
    for k in weight:
        title = title_low(ep, k) or k[0]
        value = figures[k] if higher else -figures[k]
        chance = min(1.0, trust[k] / top) * weight[k]
        if title not in named or (value, chance) > named[title]:
            named[title] = (value, chance)
    rivals = sorted(named.items(), key=lambda item: -item[1][0])
    sure = {k for k in fitting if trust[k] >= confidence(ep, k) - 1e-9 and all(reliance_of(ep, k, r) >= Belief.strong - 1e-9 for r in ep.needs)}

    def standing(key: Pick) -> float:
        own = title_low(ep, key) or key[0]
        mine = None if figures[key] is None else (figures[key] if higher else -figures[key])
        expected, left = 0.0, 1.0
        for title, (value, chance) in rivals:
            if title == own or (mine is not None and value <= mine):
                continue
            if mine is not None and chance > 0:
                share = (mine / value) if higher else (value / mine)
                expected += left * chance * max(0.0, min(1.0, share))
            left *= 1.0 - chance
        if mine is None:
            return left
        none = 1.0
        for title, (_, chance) in rivals:
            if title != own:
                none *= 1.0 - chance
        return (expected + left) * weight[key] + (1.0 - weight[key]) * none

    prices = sorted(price_now(ep, k) or 0.0 for k in fitting)
    middle = prices[len(prices) // 2] if prices else 0.0
    stated_any = any(figures.get(k) is not None for k in fitting)

    def order(key: Pick) -> Tuple[Any, ...]:
        price = price_now(ep, key) or 0.0
        plainly = sum(level_of(ep, key, r) for r in ep.needs) + sum(exact_score(ep, key, r) for r in ep.needs)
        title = page_of(ep, key).get("title")
        twin = low(title) in ep.lost_titles
        named = sum(1 for r in ep.needs if text_says(title, r))
        rest = (-named, -hit_count(ep, key), 0 if firmly_stated(ep, key) else 1, 0 if solidly_stated(ep, key) else 1, 0 if ep.verdicts[key].by == "words" else 1, -plainly,
                0 if twin else 1, abs(price - middle), price)
        if by_price:
            return (0, -trust[key], price) + rest
        if not by_figure:
            return (0, -trust[key]) + rest
        value = figures[key]
        worth = trust[key] * standing(key)
        in_options = value is not None and any(abs(float(n) - value) < 1e-9 for n in re.findall(r"\d+(?:\.\d+)?", low(options_of(ep, key))))
        ahead = key in sure and (value is not None or not stated_any)
        return (0, 0 if ahead else 1, -round(worth, 6), -trust[key], 1 if value is None else 0,
                -((value if higher else -value) if value is not None else 0.0), 0 if in_options else 1) + rest

    result = sorted(fitting, key=order)
    return result


def price_is_priority(ep: Episode) -> bool:
    text = low(ep.rank_by)
    paid = r"(?:price|cost|expensive|afford\w*|pay\w*|spend\w*)"
    return bool(re.search(r"\bcheap|\bbest (?:price|value|deal)\b|\bmost afford", text)
                or re.search(rf"\b(?:low\w*|least|less|small\w*|minim\w*)\b(?:\s+\w+){{0,2}}?\s+{paid}", text)
                or re.search(rf"\b{paid}\s+(?:\w+\s+)?(?:as\s+)?(?:low|little|less|least)\b", text))


def rank_figure(ep: Episode, key: Pick) -> Any:
    settled, counted = page_count_figure(ep, key) if key[0] in ep.pages else (False, None)
    read = ep.figures.get(key)
    if (is_number(read) and float(read) != 1.0 and count_noun(ep)
            and n_in_one(ep, key, float(read))):
        read = 1.0
    if settled and counted is not None and is_number(read) and counted != read:
        in_options = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", low(options_of(ep, key)))}
        if float(read) in in_options and counted not in in_options:
            return read
    if settled:
        return counted
    if key in ep.figures:
        return read
    return verdict_of(ep, key).rank_value


def n_in_one(ep: Episode, key: Pick, value: float) -> bool:
    page = page_of(ep, key)
    texts = [ep.figure_quotes.get(key), options_of(ep, key), page.get("title")]
    number = f"{value:g}"
    in_one = rf"(?<![\d.]){re.escape(number)}\s*-?\s*(?:in|n)\s*-?\s*1(?![\d.])"
    counted = count_noun(ep)
    after = [m.group(1) for t in texts if t for m in re.finditer(rf"(?<![\d.]){re.escape(number)}\s*-?\s*([a-z]+)", low(t))]
    alone = bool(counted) and any(unit_match(unit_form(w), counted) for w in after)
    return any(re.search(in_one, low(t)) for t in texts if t) and not alone


def top_figures(ep: Episode) -> List[Tuple[float, Pick]]:
    lower = ep.direction == "lower"
    known = [(float(rank_figure(ep, k)), k) for k in ranked_keys(ep) if k not in ep.dropped_keys
             and is_number(rank_figure(ep, k))]
    return sorted(known, key=lambda pair: pair[0] if lower else -pair[0])


def count_unit(ep: Episode) -> str:
    return count_noun(ep) or unit_form((re.findall(r"[a-z]+", low(ep.figure_unit)) or [""])[0])


def count_noun(ep: Episode) -> str:
    unit_used(ep, "")
    stamp = (ep.rank_by, ep.figure_unit, ep.unit_words_at)
    if ep.count_stamp != stamp:
        named = unit_form((re.findall(r"[a-z]+", low(ep.figure_unit)) or [""])[0])
        ep.count_stamp, ep.count_word = stamp, ""
        for plural in tokens_of(low(ep.rank_by)):
            word = unit_form(plural)
            if (word != plural and len(word) >= 3 and not re.search(r"\d", word) and (not named or unit_match(word, named))
                    and any(len(spelt) >= 2 and unit_match(word, spelt) for spelt in ep.unit_words)):
                ep.count_word = word
                break
    return ep.count_word


def unit_used(ep: Episode, word: str) -> bool:
    if ep.unit_words_at != ep.page_reads:
        seen: Dict[str, Set[str]] = {}
        for page in ep.pages.values():
            texts = ([page.get("title")] + list((page.get("facts") or {}).values())
                     + [v.get("options") for v in page.get("variants") or [] if isinstance(v, dict)])
            for text in texts:
                for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", low(text)):
                    seen.setdefault(unit_form(m.group(2)), set()).add(m.group(1))
        spelled = {w for w, figures in seen.items() if len(figures) >= 2}
        if spelled != ep.unit_words:
            ep.count_memo.clear()
        ep.unit_words, ep.unit_words_at = spelled, ep.page_reads
    return word in ep.unit_words


def unit_step(ep: Episode, word: str, unit: str) -> Optional[float]:
    word = unit_form(word)
    if len(unit) >= 2 and word.startswith(unit) and word != unit and not unit_used(ep, word):
        return None
    return 1.0 if unit_match(word, unit) else None


def label_counts_unit(ep: Episode, label: Any, unit: str) -> Optional[float]:
    words = tokens_of(str(label).replace("_", " "))
    if not {base_form(w) for w in words} & key_terms(ep.rank_by):
        return None
    return 1.0 if any(unit_form(word) == unit for word in words) else None


def page_count_figure(ep: Episode, key: Pick) -> Tuple[bool, Optional[float]]:
    unit = count_unit(ep)
    if not unit:
        return (False, None)
    stamp = (unit, key)
    if stamp in ep.count_memo:
        return ep.count_memo[stamp]
    page = page_of(ep, key)

    def written(text: Any) -> Set[float]:
        out: Set[float] = set()
        for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", low(text)):
            step = unit_step(ep, m.group(2), unit)
            if step:
                out.add(round(float(m.group(1)) * step, 6))
        return out
    facts: Set[float] = set()
    for label, fact in (page.get("facts") or {}).items():
        facts |= written(fact)
        bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
        step = label_counts_unit(ep, label, unit) if bare else None
        if bare and step:
            facts.add(round(float(bare.group(1)) * step, 6))
    answer: Tuple[bool, Optional[float]] = (False, None)
    for found in (written(options_of(ep, key)), facts, written(page.get("title"))):
        if found:
            answer = (True, next(iter(found)) if len(found) == 1 else None)
            break
    else:
        if count_noun(ep) or unit_anywhere(ep, key, unit):
            answer = (True, None)
    ep.count_memo[stamp] = answer
    return answer


def unit_anywhere(ep: Episode, key: Pick, unit: str) -> bool:
    page = page_of(ep, key)
    texts = [options_of(ep, key), page.get("title")] + list((page.get("facts") or {}).values())
    return any(unit_step(ep, m.group(2), unit) for text in texts if text
               for m in re.finditer(r"(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", low(text)))


def figure_own(ep: Episode, key: Pick, value: float) -> bool:
    words = ep.figure_quotes.get(key)
    if words and has_figure(words, float(value)):
        page = page_of(ep, key)
        texts = [options_of(ep, key), page.get("title")] + list((page.get("facts") or {}).values())
        if any(glued(words) in glued(text) for text in texts if text):
            return True
    unit = count_unit(ep)
    if not unit:
        return True
    settled, counted = page_count_figure(ep, key)
    if settled:
        return counted is not None and abs(counted - float(value)) < 1e-9

    def alike(found: str) -> bool:
        return unit_match(found, unit)

    def stands_in(text: Any) -> Optional[bool]:
        found = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", low(text))]
        same = {number for number, word in found if alike(word)}
        if same:
            return same == {float(value)}
        return None
    options, title = options_of(ep, key), page_of(ep, key).get("title")
    for text in (options, title):
        stated = stands_in(text)
        if stated is not None:
            return stated
    for label, fact in (page_of(ep, key).get("facts") or {}).items():
        if stands_in(fact) is True:
            return True
        bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
        if bare and float(bare.group(1)) == float(value) and any(unit_match(word, unit) for word in tokens_of(str(label).replace("_", " "))):
            return True
    return False


def unit_absent(ep: Episode, key: Pick) -> bool:
    unit = count_unit(ep)
    page = page_of(ep, key)
    if not unit or not page:
        return False
    texts = [options_of(ep, key), page.get("title")] + list((page.get("facts") or {}).values())
    for text in texts:
        for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", low(text)):
            word = unit_form(m.group(2))
            if unit_match(word, unit):
                return False
    return True


def fixed_amount(ep: Episode) -> Optional[float]:
    unit = unit_form((re.findall(r"[a-z]+", low(ep.figure_unit)) or [""])[0])
    if not unit:
        return None
    for requirement in ep.needs:
        for form in forms_of(requirement):
            for found in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form):
                if unit_form(found.group(2)) == unit:
                    return float(found.group(1))
    return None


VET_FORM = obj_form({
    "marks": str_list("One short entry for every listing shown, in the order shown: the listing's number, then K when it is the kind of thing asked for or X when it is not, "
                     "then one letter per requirement in order - Y when the listing's own words state that value, N when they do not. Example for two requirements: '3 K YN'."),
    "proof": {"type": "array", "description": "Only for listings marked K with every requirement Y: where each requirement is stated.", "items": {
        "type": "object", "properties": {
            "n": {"type": "integer", "description": "The listing's number."},
            "where": str_list("For each requirement in order: title, options, or the fact's label exactly as written."),
            "words": str_list("For each requirement in order: the listing's exact words that state it."),
            "rank_value": {"type": "number", "description": "The listing's number for the shopper's priority when one is given, else 0."}},
        "required": ["n", "where", "words"]}},
    "queries": str_list("When no listing meets every requirement: up to five other short searches worth trying; otherwise empty."),
    "notes": str_list("Written last: one entry for every listing marked X or with an N, '<number>: ' and then, in a few words, what its own words say instead for the first requirement it misses (or that they say nothing about it)."),
}, ["marks", "notes"])

VET_TEXT = """You check store listings against a shopper's requirements for a shopping assistant. The shopper trusts the assistant only if the item ordered meets every one of their requirements; one requirement read wrongly loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The shopper's own words in order (the request and every line since): read them for what each requirement means. Then the item, the requirements in order (property: value), sometimes the priority, and numbered listings - each with its title, the options of the exact variant that would be ordered, its price, shelf, brand and facts, and after '||' the fact named for a requirement where the page has one.

WHAT YOU RETURN
- marks: one entry for every listing, in the order shown: '<number> <K or X> <one letter per requirement>'. K when the listing is the kind of thing asked for, X when it is not; then for each requirement in order, Y when the listing's own words state that value for the variant that would be ordered, N when they do not. For two requirements: '<number> K YN'.
- proof: only for listings marked K with every requirement Y - for each requirement in order, where it is stated (title, options, or the fact's label exactly as written) and the listing's exact words that state it; rank_value is the listing's figure for the shopper's priority when one is given.
- queries: when no listing meets every requirement, up to five other short searches worth trying; otherwise empty.
- notes: written last - one entry for every listing marked X or with an N: '<number>: ' and, in a few words, what its own words say instead for the first requirement it misses (or that they say nothing of it).

HOW TO JUDGE ONE REQUIREMENT - take the first rule that applies.
1. The variant's options. The options describe the exact item sold. A colour, a size or an amount they name decides that property: when they name another colour or amount, the requirement is N whatever the title lists (a title often lists the colours or sizes of every variant).
2. The fact named for the requirement. When the listing shows the fact named for requirement N, that fact decides requirement N: Y when it states the value, N when it states something else, unless the options state the value. A fact that states the value settles it even when the title's words suggest otherwise.
3. Where each kind of value stands. A material or an amount is stated by the title, the options or a fact; any other property the store keeps as a fact of its own is stated by the fact whose label names that property.
4. The same value in other words. A requirement is met by the same word, a plain synonym or another spelling of it, or the same amount written in another unit: convert units yourself.
5. Amounts. An amount counts when it is one of the measures written for the variant and it is the measure the requirement asks for; a range that holds the amount counts. One figure of a longer measurement (length x width x height) states only the dimension it stands for. An amount filed under a fact for a different quantity, or the figure of another variant listed in the title, does not state it; nor does a figure of another measure of the item (an opening, a cut-out, a hole, a thread, a cord beside the item's own size), nor the figure of a part sold with it. A deal written as buy <n> take <m>, or its short form, is a deal, not a count of pieces. '<n> in 1' names one unit with <n> uses or parts: one piece, not <n>.
6. Colours. A light or dark shade of the colour states it; a name that joins it to another colour or to a metal does not.
7. Kinds. A narrower kind of the required value states it (a specific kind of the wanted material or type); a wider kind does not.
8. Something else. A value said only of a part, an accessory, a free gift, the packaging, another item of a set, or of what the item fits, does not state it for the item.
9. Another variant. When another variant of the listing names the required amount in its options and this variant's options name a different figure, the amount is that other variant's: N.
10. Absent is N. A value the listing's words do not state is unmet; never assume it.

HOW TO JUDGE THE KIND - K when the listing is the kind of thing the shopper's words ask for (another name for the same kind counts); X when it is another kind of thing, only a part or an accessory of it, or a set built around another item.

Mark every listing, in order."""

JOB_VET = Job('judge', 'Which listings state every requirement.', VET_TEXT, VET_FORM, 8192, (Fleet.flash, Fleet.flash, Fleet.glm))

NAMING_FORM = obj_form({
    "marks": {"type": "array", "items": {"type": "string"}, "description": "One entry per text, in order: '<number> <only|shade|among|other|none>'."}}, ["marks"])

NAMING_TEXT = """You read, for a shopping assistant, what a listing's own words say about one property of an item: its colour, or the material it is made of. The shopper trusts the assistant only if the item ordered meets every one of their requirements; one read wrongly loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The item, the property, the wanted value, and numbered texts: the variant's own words or the listing's title.

WHAT YOU RETURN
- marks: one entry per text, in order, '<number> <only|shade|among|other|none>':
  only - the words name the wanted value (the same word, or another word sellers use for that same value) and no other value of that property;
  shade - for a colour alone: the words name one colour that is not the wanted colour's own word but a named tone most buyers count within the wanted colour's family, and no other colour;
  among - the words name the wanted value together with another value of that property (two colours, two materials), so it is unclear which one the item is;
  other - the words name a value of that property, but not the wanted one;
  none - the words name no value of that property.

RULES
1. A light or dark shade or tint of the wanted colour (a word that only says how light, dark, pale, deep or bright it is: light-, dark-, off-) is the wanted colour. A tone named by a word of its own is shade only when most buyers would file it under the wanted colour; a tone that sits between two colour families, or that buyers file under another colour, is other.
2. Read the words part by part: '+', '/', ',', '|' and a spaced dash join separate parts (a colour, a print or picture, a shape, a size, a piece of the item). A part that names a print, a picture, a pattern, a shape, a size or a piece says nothing of the colour - that holds even when the thing it pictures has a colour of its own, and it holds before every rule below. Within one part, a single name that joins two different colours (the wanted colour beside a word that is itself a colour's name), or a colour and a metal, is another colour: other. The wanted colour's own word beside words that name no colour (a thing, a flavour, a scent, a model or a style) still names the wanted colour. A part that holds no colour word at all names no colour: none - a scent, a flavour, a fruit, a flower, a plant or a stone named on its own, whatever colour that thing usually has.
3. The variant's words describe the exact item sold: a material they name is the item's material, whatever the title lists.
3a. When a fact of the listing gives that same word as the item's pattern, print or design, the word in the variant's name pictures that design and names no colour: none.
4. Judge only the property asked about: sizes, codes, counts and other details are not values of it. A word cut short or misspelled (letters dropped, swapped or changed) names no value of the property: none.
5. A name that gives two materials of the item is among. A material named of a part of the item itself (its handle, its strap, its base) is the item's material: only. A material named only of what the item fits or goes with (a holder for a <material> thing) is none for the item.
Mark every text, in order."""

JOB_NAMING = Job('names', 'What each text names for one property.', NAMING_TEXT, NAMING_FORM, 4096, (Fleet.flash, Fleet.flash, Fleet.glm))

GAUGE_FORM = obj_form({
    "values": {"type": "array", "items": {"type": "string"}, "description": "One entry per listing, in order: '<number> <figure> \"<words>\"' with the figure as a plain number in one unit for every listing and the listing's own words it was read from, in double quotes; or '<number> none' when the listing's words state none."},
    "better": {"type": "string", "enum": ["higher", "lower"], "description": "Whether a higher or a lower figure is better for this priority."},
    "unit": {"type": "string", "description": "The one unit every figure is written in (empty for a plain count)."}}, ["values", "better", "unit"])

GAUGE_TEXT = """You read store listings for a shopping assistant. A shopper said what makes one fitting item better than another: their priority. For each listing, read the figure this priority is about from the listing's own words, for the exact variant that would be ordered. The shopper trusts the assistant only if what it reads is what the page says: never assume, guess or fill in.

WHAT YOU ARE GIVEN
The item, the shopper's priority, sometimes the unit every figure must be written in, then numbered listings: the title, the variant's options, the price, the shelf, the brand and the facts.

WHAT YOU RETURN
- values: one entry per listing, in order: '<number> <figure> "<words>"' - the figure as a plain number, then the listing's own words you read it from, exactly as written, in double quotes; or '<number> none' when the listing's words state no such figure.
- better: whether a higher or a lower figure is better for this priority.
- unit: the one unit every figure is written in (empty for a plain count).

WHERE TO READ THE FIGURE - in this order:
1. The variant's options. They describe the exact item sold: when they state the figure, that is the figure, whatever the title lists (a title often lists the amounts of all its variants).
2. A fact whose label names the measure.
3. The title, when it states one figure of that kind for the item.

WHAT COUNTS AS THE FIGURE
1. Write every figure in the same unit, converting where needed.
2. A count (the most of something countable) is the number of separate units one order of this variant brings: pieces, items in its pack or set, units in its box or bottle (the units a pack holds count when the priority counts such units). One unit, written as one piece, is the figure 1. A number that describes one unit rather than how many units come is not the count: its size, its model or series, a code, how many parts, positions, holes, cups, slots, compartments, functions, settings or layers one unit has. '<n> in 1', '<n>-in-1' or '<n>n1' names one unit with <n> uses or parts: the count is 1, and so does a set named by how many parts it has. A count is a number written with a word for pieces or packs; a bare number under a fact, with no such word beside it, is not a count: write none.
2a. The words next to a number say what it counts: a count stands beside a word for separate units (pieces, sets, packs, the item's own name in the plural); a number beside a measure's unit is an amount, not a count.
3. A deal (two for the price of one, a unit given free, a bonus) adds nothing: read only the count or the amount written for the variant itself.
4. A size written as several figures joined by signs: the last figure, the one the unit follows - never the first or the largest of them. Several figures joined by letters, or a range, are no single figure of the item: take the upper end of a range; write none for figures joined by letters.
4a. A size on a sizing scale - the size number or letter an item worn, fitted or slept on is sold in - is a size, not a measure: never write it as a length, width, height, volume or weight, and never as a count. A word that names a kind or a level rather than an amount is no figure either: write none.
4b. A fact whose whole value is two bare numbers joined by a dash, with no unit in the value or in its label, is a bracket the store's form offers for many items, not this item's figure: write none for it. A range written with its unit is read as rule 4 says.
5. Write none when the listing states no such figure; never guess one. Read every listing the same way: when one listing states no figure in a unit of the measure, none is its figure, whatever another listing states.
6. Several figures of the same kind in the title list the variants sold under it: take the one the variant's options name; when the options name none, write none.
7. A count of pieces is never the figure of a measure, and a measure is never a count: for a priority about an amount (how much the item holds, weighs, measures or draws) write none when the page states no such amount for the variant - never its number of pieces; for a priority about pieces write only a count of pieces.
One entry per listing."""

JOB_GAUGE = Job('rank', "Each listing's figure for the shopper's priority.", GAUGE_TEXT, GAUGE_FORM, 4096, (Fleet.flash, Fleet.flash, Fleet.glm))

GAUGE_LATE = """
8. Every fact of a listing is shown: read a fact whose label names the measure even when it stands among many others.
9. A figure is written on the page itself, with a unit of this very measure (or, for a count, a word for pieces). Never work one out from figures of another measure - a volume is never worked out from sides or a box size, a power never from a voltage - and never take a figure in another measure's unit: write none instead."""

JOB_GAUGE_LATE = Job('rank', "Each listing's figure for the shopper's priority.", GAUGE_TEXT.replace("\nOne entry per listing.", GAUGE_LATE + "\nOne entry per listing."),
                     GAUGE_FORM, 4096, (Fleet.flash, Fleet.flash, Fleet.glm))

LEX_FORM = obj_form({
    "marks": str_list("One entry per store entry, in the order shown: '<number> <same|kind|other|unclear>'."),
}, ["marks"])

LEX_TEXT = """You read a store's own words for a shopping assistant. A shopper requires one value for one property of an item. Stores write a value in their own words - another spelling, a synonym, a technical word, an abbreviation, a specific kind of it, the same amount in another unit - and the assistant can find and check listings only by the words the store actually uses. You are given the entries this store's listings use for that property (fact entries and the names of variants) and you say which of them state the wanted value.

WHAT YOU ARE GIVEN
The item, the property, the wanted value, the shopper's words that set it, and numbered store entries.

WHAT YOU RETURN
- marks: one entry per store entry, in the order shown, '<number> <mark>':
  same - the entry is the wanted value itself, written another way: another spelling of the same words (another country's spelling; joined, hyphenated or spaced), an abbreviation sellers use for it, the same amount in another unit or notation, or a word that means exactly the same thing;
  kind - the entry names a narrower kind that is always the wanted value: every item of that kind is of the wanted value (a specific material that belongs to the general material asked for);
  other - the entry states a different value of the property, a wider kind of which the wanted value is only one, a member or an example of a group the wanted value names (one of its items, people or models), a neighbouring value, or something that only goes with the wanted value;
  unclear - the entry names the wanted value together with other values of the property, or cannot be told without more of the page.

HOW TO READ AN ENTRY - by its meaning, not its letters:
1. Two entries that share a word can mean different values, and an entry that shares no word with the wanted value can mean the same value.
2. Colours: a light or dark shade of the wanted colour is same; the colour joined in one name to another colour or to a metal is other; a pattern of several colours is unclear; a seller's code beside the colour word does not change the colour.
3. Materials: a specific material that belongs to the general material the shopper named is kind; a blend of the wanted material with another is unclear; a coating, a finish or a part made of it is other.
4. Amounts: convert the units yourself, exactly. The same quantity written in another unit is same only when the conversion is exact; a figure that only comes near it (rounded to a neighbouring figure) is other; a range that holds the amount is unclear; a different amount, or an amount of a different measure, is other. A deal (buy <n> take <m>, its short form, <n> plus <m> free) is a deal, not an amount: other. A count of something other than what the shopper counts (<n> colours, <n> models, <n> uses in one) is other.
5. A use, a concern, a benefit or a feature: an entry that names the same thing in other words is same - a technical word for it, or the problem named where the shopper named the remedy, or the reverse.
6. A type, a style, a theme or a name: another spelling or another name for exactly the same type is same; a narrower kind is kind only when every item of it is of the wanted type; a member of a group, a style of one place or period, and a neighbouring type are other.
7. The test for same and kind: would every listing filed under the entry be of the wanted value? When not every one would be, mark other or unclear.
8. Never mark same or kind only because the entry often goes with the wanted value.
Mark every entry, in order."""

JOB_LEX = Job('store_words', "Which of the store's entries state a required value.", LEX_TEXT, LEX_FORM, 8192, (Fleet.flash, Fleet.flash, Fleet.glm))

UNIT_PAIR = obj_form({"unit": {"type": "string", "description": "The unit word, copied exactly."},
                      "amount": {"type": "number", "description": "The required amount in this unit, as a plain number."}}, ["unit", "amount"])
UNITS_FORM = obj_form({
    "amounts": {"type": "array", "description": "One entry for each required amount.", "items": obj_form({
        "number": {"type": "integer", "description": "The number of the required amount in the list."},
        "same": {"type": "array", "items": UNIT_PAIR, "description": "Each given unit word that measures the same quantity as the required amount, with the amount converted into it."},
        "more": {"type": "array", "items": UNIT_PAIR, "maxItems": 6, "description": "Units sellers often write for this quantity that are not among the given words, with the amount converted into each."},
        "counts_items": {"type": "boolean", "description": "True when the required amount counts items or pieces, not a measured quantity."}},
        ["number", "same", "more", "counts_items"])},
}, ["amounts"])

UNITS_TEXT = """You convert amounts for a shopping assistant. A shopper requires an amount of some property of one item (how much it holds, weighs, draws or measures, how many pieces come with it), written in the shopper's own unit. The store's listings write their amounts in units of their own, and the assistant can check a listing only against the figures it writes. You are given each required amount and the words this store writes: the words written right after figures in titles, variants and facts, and the last words of fact names whose values are bare figures (such a name often ends in the unit of its figure). Most of these words are units of other quantities or no units at all; pick out, for each required amount, the ones that are units of its own quantity, and convert the amount into each.

WHAT YOU RETURN
One entry for each required amount, by its number in the list:
- same: every given word that measures the same kind of quantity as the required amount, with the required amount converted into that unit. Convert exactly and keep the decimals the conversion gives: a rounded figure is another amount. The shopper's own unit is one of them, with the amount exactly as written. Each spelling, plural or abbreviation of a unit that is given is an entry of its own. Leave out every other word.
- more: up to six units sellers often write for this quantity that are not among the given words, each with the amount converted the same way.
- counts_items: whether the required amount counts items or pieces rather than measuring a quantity.

RULES
- The same quantity only. A word is read as written, as the plain unit it names: a unit of a different dimension is never the same, even when a squared or cubed form of it would measure this quantity, and a unit of another measure is never the same beside the same figure.
- For a count of items, only the spellings of the shopper's own counting word are the same: a word for a group of items, or for a kind of item, counts something else. A word after a figure that only names a model, a size label or a feature is no unit.
- Copy each word exactly as it is listed, and give every amount as a plain number.
- A word you cannot read with certainty as a unit of this very quantity is left out."""

JOB_UNITS = Job('units', "The required amounts in the store's unit words.", UNITS_TEXT, UNITS_FORM, 2048, (Fleet.glm, Fleet.glm, Fleet.luna))


def settle_verdicts(ep: Episode) -> None:
    if past_order_time(ep) and ep.verdicts:
        return
    shelf_words = set(shelf_key(shelf_label(ep)).split())

    kinds = [set(shelf_key(part).split()) for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", low(shelf_label(ep))) if shelf_key(part).strip()]

    def the_shelf_itself(r: Dict[str, Any]) -> bool:
        words = set(shelf_key(r.value).split())
        if len(kinds) >= 2 and any(words <= kind for kind in kinds) and not all(kind <= words for kind in kinds):
            return False
        return bool(r.stated and shelf_words and words <= shelf_words)
    ep.needs = [r for r in ep.needs if not the_shelf_itself(r)]
    ep.first_needs = [r for r in ep.first_needs if not the_shelf_itself(r)]
    read_units(ep)
    check_names(ep)
    stamp = json.dumps([ep.needs, ep.rank_by, ep.loose, len(ep.name_marks), ep.unit_version], sort_keys=True)
    if stamp != ep.verdict_stamp:
        ep.verdicts, ep.verdict_stamp = {}, stamp
    for key in candidate_keys(ep):
        if key not in ep.verdicts:
            in_shelf = on_shelf(ep, ep.pages[key[0]])
            met = [page_states(ep, key, r) or (ep.loose and level_of(ep, key, r) >= 1) for r in ep.needs]
            ep.verdicts[key] = Rec(kind_ok=in_shelf, met=met, by="words")


def reader_verdicts(ep: Episode) -> None:
    open_keys = [k for k in ep.verdicts if buyable(ep, k) and ep.verdicts[k].by == "words" and ep.verdicts[k].kind_ok
                 and not words_fit(ep, k) and not any(level_of(ep, k, r) == -1 for r in ep.needs)]
    open_keys.sort(key=lambda k: -sum(level_of(ep, k, r) for r in ep.needs))
    batch = open_keys[:Caps.vet_batch]
    if not batch or not may_consult(ep) or ep.reader_judged >= ep.reader_allowance:
        return
    ep.reader_judged += len(batch)
    wanted = "\n".join(f"{i}. {r.property}: {r.value}" for i, r in enumerate(ep.needs, start=1)) or "(none beyond the kind of thing)"
    text = (f"The shopper's own words, in order (what each requirement means):\n{words_so_far(ep)}\n\n"
            f"The shopper wants: {ep.item}\nRequirements, in order:\n{wanted}\n"
            + (f"Priority between fitting items: {ep.rank_by}\n" if ep.rank_by else "")
            + "\nListings:\n" + "\n".join(card_text(ep, i, key) for i, key in enumerate(batch, start=1)))
    answer = consult(ep, JOB_VET, text) or {}
    marks = answer.get("marks")
    marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
    for mark in marks:
        found = re.match(r"\s*\[?(\d+)\]?\W+([KkXx])\W*([YyNn\s,]*)", str(mark))
        if not found or not 1 <= int(found.group(1)) <= len(batch):
            continue
        key = batch[int(found.group(1)) - 1]
        said = [x in "Yy" for x in re.findall(r"[YyNn]", found.group(3))]
        said += [False] * (len(ep.needs) - len(said))
        met = [page_states(ep, key, r) or (said[i] and level_of(ep, key, r) != -1 and need_kind(ep, r) != "colour"
                                                and (not re.search(r"\d", r.value) or figure_shown(ep, key, r)))
               for i, r in enumerate(ep.needs)]
        ep.verdicts[key] = Rec(kind_ok=found.group(2) in "Kk", met=met, by="reader")
    for key in batch:
        if ep.verdicts[key].by == "words":
            ep.verdicts[key].by = "reader"
    for proof in answer.get("proof") or []:
        if isinstance(proof, dict) and isinstance(proof.get("n"), int) and 1 <= proof["n"] <= len(batch):
            ep.verdicts[batch[proof["n"] - 1]].update({k: proof.get(k) for k in ("where", "words", "rank_value")})
    jot(ep, f"reader judged {len(batch)}: " + " | ".join(str(m)[:12] for m in marks)[:260])
    queue_searches(ep, answer.get("queries") or [])


def card_text(ep: Episode, number: int, key: Pick, every_fact: bool = False) -> str:
    page = ep.pages[key[0]]
    named_words = {w for r in ep.needs for w in name_set(r.property)} | name_set(ep.rank_by)
    value_words = {w for r in ep.needs for w in stem_set(r.value)}
    close, other = [], []
    for label, value in (page.get("facts") or {}).items():
        if name_set(label) & named_words or stem_set(value) & value_words:
            close.append(f"{label} = {str(value)[:110]}")
        else:
            other.append(f"{label} = {str(value)[:60 if every_fact else 36]}")
    facts = "; ".join(close + (other if every_fact else other[:5]))
    for position, requirement in enumerate(ep.needs, start=1):
        named = facts_for(ep, page, requirement)
        if named:
            facts += f" || the fact named for requirement {position}: " + "; ".join(f"{label} = {value[:110]}" for label, value in named)
    price = price_now(ep, key)
    return (f"[{number}] title: {str(page.get('title') or '')[:150]} | options: {variant_entry(ep, key).get('options') or '-'} | price: {price} | "
            f"category: {' > '.join(str(x) for x in (page.get('category_path') or [])[-2:])} | brand: {page.get('brand') or '-'} | facts: {facts or '-'}")


def check_names(ep: Episode) -> None:
    for requirement in ep.needs:
        kind = need_kind(ep, requirement)
        if kind not in ("colour", "material") or not may_consult(ep) or ep.name_rounds >= 10:
            continue
        others = [r for r in ep.needs if r is not requirement]
        waiting = []
        for key in candidate_keys(ep):
            tag = (key, requirement.property, requirement.value)
            if tag in ep.name_marks or any(level_of(ep, key, r) < 1 for r in others):
                continue
            page = page_of(ep, key)
            options = str(options_of(ep, key) or "").strip()
            if kind == "colour":
                texts = [f"variant: {options}" if options else f"title: {str(page.get('title') or '')[:150]}"]
            else:
                texts = [f"title: {str(page.get('title') or '')[:150]}"] + ([f"variant: {options}"] if options else [])
            waiting.extend((tag, text) for text in texts)
        waiting = waiting[:16]
        if not waiting:
            continue
        ep.name_rounds += 1
        asked = (f"Item: {ep.item}\nProperty: {requirement.property}\nWanted value: {requirement.value}\n\nTexts:\n"
                 + "\n".join(f"[{i}] {text}" for i, (_, text) in enumerate(waiting, start=1)))
        answer = consult(ep, JOB_NAMING, asked) or {}
        marks = answer.get("marks")
        marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
        numbered = all(re.match(r"\s*\[?\d+", str(mark)) for mark in marks)
        if numbered or len(marks) == len(waiting):
            for position, mark in enumerate(marks, start=1):
                word = re.search(r"\b(only|shade|among|other|none)\b", low(mark))
                number = re.match(r"\s*\[?(\d+)", str(mark))
                at = int(number.group(1)) if numbered else position
                if word and 1 <= at <= len(waiting):
                    tag, text = waiting[at - 1]
                    found = "other" if word.group(1) == "shade" and kind != "colour" else word.group(1)
                    if text.startswith("variant: ") and found != "none" or tag not in ep.name_marks:
                        ep.name_marks[tag] = found
        for tag, _ in waiting:
            ep.name_marks.setdefault(tag, "unread")
        ep.reading_memo.clear()
        jot(ep, f"names {requirement.value}: " + " ".join(f"{i}:{ep.name_marks[tag]}" for i, (tag, _) in enumerate(waiting, start=1))[:240])


def read_figures(ep: Episode, every: bool = False) -> None:
    if not ep.rank_by or price_is_priority(ep):
        return
    for _ in range(4 if every else 1):
        fitting = ranked_keys(ep)
        late = ep.first_key is not None
        if late and not ep.unit_checked:
            ep.unit_checked = True
            unit_borrowed(ep, fitting)
        unread = (lambda k: k not in ep.late_figures) if late else (lambda k: k not in ep.figures)
        keys = [k for k in fitting if unread(k) and not (k[0] in ep.pages and page_count_figure(ep, k)[0])][:Caps.vet_batch]
        if not keys or not may_consult(ep) or len(ep.figures) >= ep.figure_allowance + len(ep.late_figures) or (len(fitting) < 2 and not every):
            return
        text = (f"Item: {ep.item}\nThe shopper's priority: {ep.rank_by}\n"
                + (f"Write every figure in this unit, as for the listings read before: {ep.figure_unit}\n" if ep.figure_unit else "")
                + (f"The unit {ep.unit_barred[0]} measures the required {ep.unit_barred[1]}, not this priority: write no figure in it.\n"
                   if ep.unit_barred else "")
                + "\nListings:\n" + "\n".join(card_text(ep, i, key, late) for i, key in enumerate(keys, start=1)))
        answer = consult(ep, JOB_GAUGE_LATE if late else JOB_GAUGE, text) or {}
        if late:
            ep.late_figures.update(keys)
            if not answer.get("values"):
                continue
            for key in keys:
                ep.figures.pop(key, None)
                ep.figure_quotes.pop(key, None)
        if str(answer.get("better") or "").lower() in ("higher", "lower"):
            ep.direction = str(answer["better"]).lower()
        if not ep.figure_unit and isinstance(answer.get("unit"), str) and not (
                ep.unit_barred and unit_match(unit_form((re.findall(r"[a-z]+", low(answer["unit"])) or [""])[0]), ep.unit_barred[0])):
            ep.figure_unit = " ".join(answer["unit"].split())[:20]
        values = answer.get("values")
        values = re.split(r"[\n;]+", values) if isinstance(values, str) else (values or [])
        entries = entries_in_place([str(entry) for entry in values], len(keys))
        numbered = [re.match(r"\s*\[?(\d+)\]?\W+(-?\d+(?:\.\d+)?)", entry) for entry in entries]
        if not any(numbered) and len(entries) == len(keys):
            for key, entry in zip(keys, entries):
                bare = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*", entry)
                if bare:
                    ep.figures[key] = float(bare.group(1))
        else:
            for found, entry in zip(numbered, entries):
                quoted = re.search(r'"(.{1,80})"\s*$', entry) or re.search(r'"(.{1,80})"', entry)
                alone = re.match(r"\s*(-?\d+(?:\.\d+)?)", entry) if len(keys) == len(entries) == 1 and quoted else None
                if not (found and 1 <= int(found.group(1)) <= len(keys)) and alone and has_figure(quoted.group(1), float(alone.group(1))):
                    found = re.match(r"(\d+) (-?\d+(?:\.\d+)?)", "1 " + alone.group(1))
                if found and 1 <= int(found.group(1)) <= len(keys):
                    key = keys[int(found.group(1)) - 1]
                    if quoted and ep.figure_unit and not quote_has_amount(quoted.group(1), ep.figure_unit):
                        page = page_of(ep, key)
                        texts = [page.get("title"), options_of(ep, key)] + [f"{label} {value}" for label, value in (page.get("facts") or {}).items()]
                        if not unit_written_elsewhere(quoted.group(1), texts, ep.figure_unit):
                            ep.figures[key] = None
                            continue
                    ep.figures[key] = float(found.group(2))
                    if quoted:
                        ep.figure_quotes[key] = quoted.group(1)
        for key in keys:
            ep.figures.setdefault(key, None)
        jot(ep, f"ranked by {ep.rank_by!r}: " + " ".join(entry[:14] for entry in entries)[:200])


def unit_borrowed(ep: Episode, fitting: List[Pick]) -> None:
    unit = unit_form((re.findall(r"[a-z]+", low(ep.figure_unit)) or [""])[0])
    values = {float(rank_figure(ep, k)) for k in fitting if is_number(rank_figure(ep, k))}
    stated = sum(1 for k in fitting if is_number(rank_figure(ep, k)))
    if not unit or count_noun(ep) or stated < 2 or len(values) != 1:
        return
    value = next(iter(values))
    for requirement in ep.needs:
        reading = unit_reading(ep, requirement)
        if not reading or name_set(requirement.property) & name_set(ep.rank_by):
            continue
        if any(unit_match(unit_form(word), unit) and abs(amount - value) < 1e-6 for word, amount in reading.same.items()):
            ep.unit_barred = (unit, str(requirement.property))
            ep.figure_unit = ""
            for key in fitting:
                ep.figures.pop(key, None)
                ep.figure_quotes.pop(key, None)
            ep.count_memo.clear()
            jot(ep, f"the figures for {ep.rank_by!r} were the required {requirement.property} in {unit}: read again without that unit")
            return


def entries_in_place(entries: List[str], count: int) -> List[str]:
    numbered = [re.match(r"\s*\[?(\d+)\]?[.:)]?\s+(?:(-?\d+(?:\.\d+)?)(?![\d.])|(none)\b)", entry, re.I) for entry in entries]
    if len(entries) != count or not entries or (all(numbered) and sorted(int(m.group(1)) for m in numbered if m) == list(range(1, count + 1))):
        return entries
    out: List[str] = []
    for place, (entry, found) in enumerate(zip(entries, numbered), start=1):
        if found and int(found.group(1)) == place:
            out.append(entry)
            continue
        lead = re.match(r"\s*(-?\d+(?:\.\d+)?)(?![\d.])", entry)
        if re.match(r"\s*(?:-?\d+(?:\.\d+)?\s+)?none\b", entry, re.I) or not lead:
            out.append(f"{place} none")
            continue
        quoted = re.search(r'"(.{1,80})"', entry[lead.end():])
        words = quoted.group(1) if quoted else " ".join(entry.replace('"', " ").split())
        out.append(f'{place} {lead.group(1)} "{words}"')
    return out


def shelf_entries(ep: Episode, requirement: Dict[str, Any]) -> List[str]:
    related, inferred, _ = labels_for(ep, requirement)
    kind = need_kind(ep, requirement)
    figures = bool(re.search(r"\d", requirement.value))
    pages = shelf_pages(ep)
    counts: Dict[str, int] = {}
    for page in pages:
        for label, value in (page.get("facts") or {}).items():
            if str(label) in related or str(label) in inferred:
                for entry in fact_entries(value):
                    counts[entry] = counts.get(entry, 0) + 1
        if kind in ("colour", "amount"):
            for variant in page.get("variants") or []:
                for entry in fact_entries(variant.get("options")):
                    if len(entry.split()) <= 5:
                        counts[entry] = counts.get(entry, 0) + 1
    known = forms_of(requirement)
    own = {w for form in known for w in form.split()}
    entries = [e for e in counts if 2 <= len(e) <= 60 and bool(re.search(r"\d", e)) == figures and e not in known]

    def near(entry: str) -> bool:
        return any(word_alike(w, o) or typo_apart(w, o) for w in entry.split() for o in own)
    return sorted(entries, key=lambda e: (not near(e), -counts[e], e))


def same_spelling(entry: str, value: str) -> bool:
    if re.sub(r"[\s\-]+", "", entry) == re.sub(r"[\s\-]+", "", value):
        return True
    mine, theirs = entry.split(), value.split()
    return len(mine) == len(theirs) and all(word_alike(a, b) or typo_apart(a, b) for a, b in zip(mine, theirs))


def learn_store_words(ep: Episode) -> bool:
    learnt = False
    for requirement in list(ep.needs):
        if ep.store_reads >= Lexicon.times or not may_consult(ep) or short_of_time(ep):
            break
        tag = (low(requirement.property), low(requirement.value))
        asked = ep.store_seen.setdefault(tag, set())
        fresh = [e for e in shelf_entries(ep, requirement) if e not in asked]
        if not fresh or (asked and len(fresh) < 3):
            continue
        batch = fresh[:Lexicon.batch]
        asked.update(batch)
        ep.store_reads += 1
        said = next((line for _, line in reversed(exchanges(ep)) if line_carries(line, requirement.value)), ep.request)
        text = (f"Item: {ep.item}\nProperty: {requirement.property}\nWanted value: {requirement.value}\n"
                f'The shopper\'s words that set it: "{said[:400]}"\n\nStore entries:\n' + "\n".join(f"[{i}] {e}" for i, e in enumerate(batch, start=1)))
        answer = consult(ep, JOB_LEX, text) or {}
        marks = answer.get("marks")
        marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
        same: List[str] = []
        sought: List[str] = []
        other: List[str] = []
        material = need_kind(ep, requirement) == "material" or "material" in low(requirement.property)
        material = material or kind_pick(ep, requirement) is not None
        plain_value = " ".join(base_form(w) for w in tokens_of(glued(requirement.value)))
        for mark in marks:
            found = re.match(r"\s*\[?(\d+)\]?\W+(same|kind|other|unclear)\b", low(str(mark)))
            if not found or not 1 <= int(found.group(1)) <= len(batch):
                continue
            entry = batch[int(found.group(1)) - 1]
            if found.group(2) in ("same", "kind"):
                if re.search(r"\d", requirement.value):
                    amounts = re.findall(r"\d+(?:\.\d+)?\s*[a-z]+", entry)
                    given = [form for form in [requirement.value] + list(requirement.written or []) + list(requirement.alike or [])
                             if re.search(r"\d\s*[a-z]", low(form))]
                    if len(amounts) == 1 and any(amount_agrees(form, amounts[0]) and amount_agrees(amounts[0], form) for form in given):
                        same.append(amounts[0])
                elif same_spelling(entry, plain_value) or material and set(plain_value.split()) <= {base_form(w) for w in tokens_of(entry)}:
                    same.append(entry)
                else:
                    sought.append(entry)
            elif found.group(2) == "other" and not re.search(r"\d", requirement.value):
                wanted_words = {w for form in forms_of(requirement) for w in form.split()}
                if set(entry.split()) & wanted_words and not set(entry.split()) <= wanted_words:
                    other.append(entry)
        for held in ep.needs + ep.first_needs:
            if (low(held.property), low(held.value)) != tag:
                continue
            if same:
                held.store = list(dict.fromkeys(list(held.store or []) + same))[:12]
            if sought:
                held.sought = list(dict.fromkeys(list(held.sought or []) + sought))[:12]
                held.alike = list(dict.fromkeys(list(held.alike or []) + sought))[:16]
            if other:
                held.refused = list(dict.fromkeys(list(held.refused or []) + other))[:60]
        learnt = learnt or bool(same) or bool(other) or bool(sought)
        jot(ep, f"store words for {requirement.property} = {requirement.value}: same {same[:8]} searched {sought[:8]} other {other[:8]}")
    if learnt:
        ep.reading_memo.clear()
        settle_verdicts(ep)
        queue_searches(ep, store_word_searches(ep), first=True)
    return learnt


AUDIT_FORM = obj_form({
    "requirements": {"type": "array", "description": "Every requirement on the item itself that holds now, one entry each, with every candidate sorted under it.", "items": {
        "type": "object", "properties": {
            "requirement": {"type": "string", "description": "'<property>: <value>' in the shopper's words. A property of the item itself only: never the price, the spending limit, the stock, the store's category, the shopper's priority between fitting items, or why or for whom the shopper buys."},
            "stated_by": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words state this value for the variant that would be ordered."},
            "missed_by": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words state another value for this property, or say nothing that states it."},
            "unclear_in": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words leave it open (the value listed among others, two places on the page disagreeing)."}},
        "required": ["requirement", "stated_by", "missed_by", "unclear_in"]}},
}, ["requirements"])

AUDIT_TEXT = """You are the final checker of a shopping assistant. A shopper wrote a request for one item and, while the assistant shopped, answered its questions and sent further lines. You are given the shopper's own words in order, the assistant's notes on them, and the store listings the assistant could put in the cart now. You list every requirement on the item that the shopper's words set, and under each requirement you sort every candidate: its words state the value, they miss it, or they leave it unclear. The assistant chooses from your lists. The shopper trusts the assistant only if the item meets every requirement their words set; one requirement read wrongly, or dropped, loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN - each part in its own tag
- <shopper_words>: the only authority on what is wanted.
  - <request>: the shopper's request as first written. It is where every requirement starts.
  - <conversation>: every <turn> in which the shopper spoke, in the order they came. In a turn, <assistant> is what the assistant wrote (a question, a reply) and <shopper> is the shopper's line. A line answers the question in its own turn, or tells something new. A later line changes the request only as far as its own words say, and when two lines disagree the later one holds.
- <assistant_notes>: the assistant's record of those words - the <item>, each <requirement>, the <spending_limit> in force, the <priority> between fitting items and a wish <set_aside>. Check every note against <shopper_words>: where they differ, the shopper's words win.
- <candidates>: numbered <candidate> listings. Each gives its <title>, <brand> and <shelf>, the <variant_to_order> (its <options>, its <price> and its <stock> at the last reading), the listing's <facts> as the store files them, and its <other_variants>. Every candidate is in stock and within the spending limit at the last reading.

WHAT YOU RETURN
- requirements: one entry per requirement on the item: the requirement as '<property>: <value>', then every candidate's number in exactly one of stated_by, missed_by and unclear_in.

RULES
- Judge each candidate only from its own words shown here - its options, its facts and its title. Never decide a value from the item's name or brand, or from what such a thing usually is or has.
- Check every candidate against every requirement: put each candidate's number under exactly one of stated_by, missed_by or unclear_in for each requirement, and leave no candidate out.
- A value a candidate's words do not state is missed, not assumed; when the words leave it open, use unclear_in, not stated_by.
- A candidate is fit only when it is under stated_by for every requirement. When none is, the assistant orders nothing - that is handled for you, so sort strictly rather than force a near one in.

STEP 1 - THE REQUIREMENTS IN FORCE. Read the shopper's words from first to last and list every requirement on the item itself that holds at the end.
 a. The request. Every detail it gives about the item: what it is made of, its colour, an amount with its unit (how much it holds; how big, long, heavy or strong it is; how many pieces come together), its pattern, shape, style, finish, kind or type, and what it must fit, match, include or contain.
 b. Answers. Every value the shopper gave in answer to a question is a requirement. An answer takes nothing back unless it says so.
 b2. A value is never the property's own name or a word of it, nor the item's own name said again: when a line names a thing together with the property or kind it belongs to, the thing named is the value of that property.
 c. Two values for one property. When the shopper requires a second value for a property that already has one (a second style, a second concern, a second feature), both hold: list both, each as its own entry.
 d. Replacements. A line that puts a new value in place of an earlier one (instead, forget, change, switch, replace, no longer, rather than) replaces that one value and nothing else. The new value is a requirement; the old one is gone.
 e. Additions. A line that says the item must also have or be something adds it.
 f. Withdrawals. A value taken back with nothing in its place is gone.
 g. Two doubted wishes. When the request doubts one item can offer two wishes, the one the shopper said matters more is a requirement and the other is not; when the shopper said both, both are; until then neither is.
 Never list as a requirement: the kind of item itself (the store's shelf decides it); the price or the spending limit; being in stock, available or ready; the store's category or shelf; the shopper's priority between fitting items (the most, the least, the largest or the cheapest of something); why or for whom the shopper buys; a wish set aside. The assistant handles all of these itself, and an entry for one of them is wrong.

STEP 2 - SORT EVERY CANDIDATE UNDER EVERY REQUIREMENT, for the exact variant that would be ordered.
 Where a value counts, the surest first:
  1. The variant's options. For a colour, a size, an amount or a count they settle the matter, even against the title or a fact that is filled in for the whole listing (a title often lists the colours or sizes of every variant).
  2. A fact whose label names the property, when it states one value. For a type, a style, a feature, a scent, a flavour, an ingredient or what the item fits, this fact outranks the options and the title: when it gives another value, the candidate misses, whatever its options or title say.
  3. The title - only for what the item is made of, an amount or a count, and only when no option and no fact speaks to that property. It then states the value, even when it gives the material of one part of the item. A colour, a type, a style or a feature that only the title gives is left open.
 stated_by - the candidate's words state the value:
  - the same word, another accepted spelling of it, or a plain synonym; a word with letters missing or out of place is unclear, not stated;
  - an amount: the same amount in any unit or notation, converted precisely (a rounded neighbour of it is a different amount), or a range written for this variant that holds it; never a deal (buy <n> take <m>, or its short form) read as a count of pieces, never '<n> in 1' read as <n> pieces, and never a figure of another measure of the item (an opening, a cut-out, a hole, a thread) or of a part sold with it;
  - a colour: that colour, or any shade of it - light, dark, pale or deep, a shade word of the same colour family set before it, or the name of a shade of that family on its own; the colour's own word in the options beside words that name no colour (a thing, a flavour, a scent, a model) still states it, and so does the colour's word joined to what the item itself gives out or leaves behind when used (its glow, its mark): that colour is the variant's;
  - a material: the material's word in the options, in the property's own fact, or - as step 3 allows - in the title.
 missed_by - the candidate's words do not state it:
  - the options name another value of the property (another colour, size, amount or count); the property's own fact states another value;
  - a colour joined in one name to a colour of a different family or to a metal, a colour of a different family set before the wanted colour, or two colours side by side: that is another colour, not the wanted one;
  - a figure that belongs to another variant: another variant's options name the wanted one while this variant's options name something else;
  - one figure of a measurement of several dimensions (length x width x height) states only the dimension it stands for;
  - a value said only of something else: an accessory, a free gift, the packaging, another item of a set, or what the item is compatible with (a value said of a part of the item itself - its handle, its strap, its base - is said of the item);
  - a value said only by a fact for another property: a fact states a value only when its own label names the property asked about;
  - nothing on the page states it.
 unclear_in - the candidate's words leave it open:
  - the property's own fact lists several values with the wanted one among them, and nothing else on the page says which one this item is;
  - the title gives several amounts or counts for the variants sold under it, and the options do not say which belongs to this one;
  - a colour, a type, a style or a feature that only the title gives (step 3);
  - the title calls the item itself by another value of the property than its fact or its options give (a fact that says one material while the title names the item as made of another);
  - only a narrower kind of the wanted value is named and never the wanted word itself: a store does not always file a narrower kind under the wider one.

STEP 3 - CHECK YOUR LISTS. Under every requirement, every candidate number appears exactly once. A candidate is chosen only when it is under stated_by for every requirement, so sort strictly: when in doubt, unclear_in."""

JOB_AUDIT = Job('decide', "Every requirement on the item, with the candidates that state it.", AUDIT_TEXT, AUDIT_FORM, 16384,
                (Fleet.check, Fleet.check, Fleet.flash_deep))


def final_check(ep: Episode, candidates: List[Pick]) -> Tuple[Optional[Pick], bool]:
    try:
        return _final_check(ep, candidates)
    except Exception as exc:
        jot(ep, f"decide stopped: {type(exc).__name__}: {exc}")
        return None, False


def _final_check(ep: Episode, candidates: List[Pick]) -> Tuple[Optional[Pick], bool]:
    keys = [k for k in dict.fromkeys(candidates) if k in ep.verdicts and for_sale(ep, k)][:Audit.cards]
    if not keys or ep.check_count >= Audit.times + Audit.spare or elapsed(ep) > Deadline.audit or not may_consult(ep):
        return None, False
    held = ep.needs
    safe = tag_text
    notes = [f"<item>{safe(ep.item, 120)}</item>"]
    notes += [f"<requirement>{safe(r.property, 60)} = {safe(r.value, 80)}</requirement>" for r in held] or ["<requirement>(none)</requirement>"]
    notes.append(f"<spending_limit>{ep.limit if ep.limit is not None else 'none'}</spending_limit>")
    if ep.rank_by:
        notes.append(f"<priority>{safe(ep.rank_by, 160)}</priority>")
    aside = [r for r in ep.parked if not any(same_value_text(r.value, x.value) for x in ep.needs)]
    if aside:
        notes += [f"<set_aside>{safe(r.property, 60)} = {safe(r.value, 80)}</set_aside>" for r in aside]
    text = (f"<shopper_words>\n{tagged_exchanges(ep)}\n</shopper_words>\n\n"
            "<assistant_notes>\n" + "\n".join(notes) + "\n</assistant_notes>\n\n"
            "<candidates>\n" + "\n".join(candidate_block(ep, i, k) for i, k in enumerate(keys, start=1)) + "\n</candidates>")
    stamp = json.dumps(["%s::%s" % k for k in keys] + [ep.needs, ep.limit, len(ep.transcript)], sort_keys=True, default=str)
    if stamp in ep.check_memo:
        return ep.check_memo[stamp]
    ep.check_count += 1
    answer = consult(ep, JOB_AUDIT, text)
    if not answer or not check_rows(ep, answer):
        answer = consult_voted(ep, JOB_AUDIT, text, (lambda answer: check_signature(ep, answer)), merge=merge_checks) or {}
    listed = check_rows(ep, answer)
    marks: Dict[int, str] = {}
    for number in range(1, len(keys) + 1):
        if any(number in missed for _, _, missed in listed):
            marks[number] = "N"
        elif listed and all(number in stated for _, stated, _ in listed):
            marks[number] = "Y"
        else:
            marks[number] = "?"
    result: Tuple[Optional[Pick], bool] = (None, False)
    if listed:
        ep.check_marks = {key: marks[number] for number, key in enumerate(keys, start=1)}
        ep.marks_for = json.dumps({"needs": held, "limit": ep.limit}, sort_keys=True, default=str)
        if (marks[1] == "Y" or (marks[1] == "?" and not any(m == "Y" for m in marks.values())) or misses_overruled(ep, keys[0], listed)
              or (marks[1] == "?" and options_decide(ep, keys[0], listed))):
            result = (keys[0], False)
        elif marks[1] == "?":
            fitting = set(ranked_keys(ep))
            least = confidence(ep, keys[0]) - 1e-9
            after = next((n for n in range(2, len(keys) + 1) if marks[n] == "Y" and keys[n - 1] in fitting and confidence(ep, keys[n - 1]) >= least), None)
            result = (keys[after - 1] if after else keys[0], False)
        else:
            fitting = [k for k in keys if k in set(ranked_keys(ep))]
            after = next((n for n in range(2, len(keys) + 1) if marks[n] == "Y" and keys[n - 1] in fitting), None)
            if after is None and not fitting:
                after = next((n for n in range(2, len(keys) + 1) if marks[n] == "Y"), None)
            result = (keys[after - 1], False) if after else (None, True)
    jot(ep, f"decide: {''.join(marks.get(n, '-') for n in range(1, len(keys) + 1))} over "
                      f"{[t for t, _, _ in listed]}")
    if listed:
        restore_needs(ep, [t for t, _, _ in listed])
    ep.check_memo[stamp] = result
    return result


def candidate_block(ep: Episode, number: int, key: Pick) -> str:
    page = page_of(ep, key)
    seen = stock_of(ep, key)
    variant = variant_entry(ep, key)
    facts = "; ".join(f"{label} = {str(value)[:160]}" for label, value in (page.get("facts") or {}).items())
    others = []
    for other in page.get("variants") or []:
        if str(other.get("sku")) == key[1]:
            continue
        read = ep.stock.get((key[0], str(other.get("sku")))) or {}
        stock = read.get("in_stock", other.get("in_stock"))
        others.append(f'"{other.get("options")}" {read.get("price", other.get("price"))}' + (" sold out" if stock is False else ""))
    shelf = " > ".join(str(x) for x in (page.get("category_path") or [])[-2:])
    safe = tag_text
    return (f'<candidate number="{number}">\n'
            f"<title>{safe(page.get('title'), 200)}</title> <brand>{safe(page.get('brand') or '-', 80)}</brand> <shelf>{safe(shelf or '-', 120)}</shelf>\n"
            f"<variant_to_order><options>{safe(variant.get('options') or '-', 160)}</options> <price>{seen.get('price', variant.get('price'))}</price> "
            f"<stock>{'sold out' if seen.get('in_stock') is False else 'in stock'}</stock></variant_to_order>\n"
            f"<facts>{safe(facts or '-', 1500)}</facts>" + (f"\n<other_variants>{safe('; '.join(others[:10]), 800)}</other_variants>" if others else "")
            + "\n</candidate>")


def check_rows(ep: Episode, answer: Dict[str, Any]) -> List[Tuple[str, Set[int], Set[int]]]:
    out = []
    for entry in answer.get("requirements") or []:
        if not isinstance(entry, dict):
            continue
        text = " ".join(str(entry.get("requirement") or "").split())
        found = re.match(r"\s*([^:=]{2,60}?)\s*[:=]\s*(.{1,80}?)\s*$", text)
        if not found or not about_item(ep, found.group(1), found.group(2)):
            continue
        numbers = []
        for name in ("stated_by", "missed_by"):
            got: Set[int] = set()
            for item in entry.get(name) or []:
                try:
                    got.add(int(item))
                except (TypeError, ValueError):
                    continue
            numbers.append(got)
        out.append((text, numbers[0], numbers[1]))
    return out


def about_item(ep: Episode, prop: str, value: str) -> bool:
    text = low(f"{prop} {value}")
    if Words.deal_term.search(text) or re.search(r"\b(?:spend\w*|limit|costs?|afford\w*|priorit\w*)\b", text):
        return False
    ranked = {w for w in key_terms(ep.rank_by) if not re.search(r"\d", w)}
    if ranked and (key_terms(value) - name_set(prop)) & ranked:
        return False
    if re.search(r"\b(?:purpose|reason|recipient|gift)\b", low(prop)):
        return False
    own = key_terms(f"{ep.item} {ep.category} {shelf_label(ep)}")
    words = key_terms(value)
    kinds = [key_terms(part) for name in (ep.item, shelf_label(ep))
             for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", low(name)) if key_terms(part)]
    picks = len(kinds) >= 2 and words and any(words <= kind for kind in kinds) and not all(kind <= words for kind in kinds)
    if words and own and words <= own and not picks:
        return False
    return not any(words and key_terms(purpose) and 2 * len(words & key_terms(purpose)) >= len(words) for purpose in ep.uses)


def check_signature(ep: Episode, answer: Dict[str, Any]) -> Any:
    return frozenset((low(text), frozenset(stated), frozenset(missed)) for text, stated, missed in check_rows(ep, answer or {}))


def merge_checks(readings: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    fields = ("stated_by", "missed_by", "unclear_in")

    def value_of(entry: Dict[str, Any]) -> str:
        text = " ".join(str(entry.get("requirement") or "").split())
        return " ".join(tokens_of(text.split(":", 1)[-1] if ":" in text else text))

    def numbers(entry: Dict[str, Any], field: str) -> Set[int]:
        got: Set[int] = set()
        for item in entry.get(field) or []:
            try:
                got.add(int(item))
            except (TypeError, ValueError):
                continue
        return got
    tables = []
    for reading in readings:
        table: Dict[str, Dict[str, Any]] = {}
        for entry in reading.get("requirements") or []:
            if isinstance(entry, dict) and value_of(entry):
                table.setdefault(value_of(entry), entry)
        tables.append(table)
    merged = []
    for value in dict.fromkeys(v for table in tables for v in table):
        holders = [table[value] for table in tables if value in table]
        if len(holders) * 2 <= len(tables):
            continue
        entry: Dict[str, Any] = {"requirement": holders[0].get("requirement"), "stated_by": [], "missed_by": [], "unclear_in": []}
        for number in sorted(set().union(*(numbers(h, f) for h in holders for f in fields))):
            votes = [f for h in holders for f in fields if number in numbers(h, f)]
            best = max(fields, key=votes.count)
            entry[best if votes.count(best) * 2 > len(holders) else "unclear_in"].append(number)
        merged.append(entry)
    return {"requirements": merged} if merged else None


def misses_overruled(ep: Episode, key: Pick, listed: List[Tuple[str, Set[int], Set[int]]]) -> bool:
    missed = [text for text, _, miss in listed if 1 in miss]
    if not missed:
        return False

    def overruled(text: str) -> bool:
        words = set(tokens_of(low(text)))
        match = [r for r in ep.needs if set(tokens_of(low(r.value))) <= words]
        return bool(match) and all(reliance_of(ep, key, r) >= Belief.whole for r in match)
    return all(overruled(text) for text in missed)


def options_decide(ep: Episode, key: Pick, listed: List[Tuple[str, Set[int], Set[int]]]) -> bool:
    options = str(options_of(ep, key) or "").strip()
    unclear = [text for text, stated, missed in listed if 1 not in stated and 1 not in missed]
    if not options or not unclear:
        return False

    def settled_by_options(text: str) -> bool:
        words = set(tokens_of(low(text)))
        match = [r for r in ep.needs if set(tokens_of(low(r.value))) <= words]
        return bool(match) and all(text_says(options, r) and not options_say_other(ep, key, r) for r in match)
    return all(settled_by_options(text) for text in unclear)


def restore_needs(ep: Episode, listed: List[Any]) -> bool:
    lines = [line for _, line in exchanges(ep)]
    said = " ".join([ep.request] + lines)
    said_words = stem_set(said) | set(tokens_of(low(said)))
    held = ep.needs + ep.parked
    taken = {glued(v) for v in ep.replaced.values()} | ep.withdrawn
    unchosen = {w for wish in ep.wishes or [] for w in key_terms(wish)
                if not any(key_terms(r.value) & key_terms(wish) for r in ep.needs)}
    backs = [line for line in lines if Words.swap.search(low(line))]
    added = 0
    for entry in listed:
        found = re.match(r"\s*([^:=]{2,60}?)\s*[:=]\s*(.{1,80}?)\s*$", str(entry))
        if not found or added >= 2:
            continue
        prop, value = found.group(1).strip(), found.group(2).strip().strip("\"'")
        if not value or not about_item(ep, prop, value) or glued(value) in taken:
            continue
        if any(same_value_text(r.value, value) or glued(r.value) in glued(value)
               or glued(value) in glued(r.value) for r in held):
            continue
        words = [w for w in tokens_of(low(value)) if len(w) >= 2]
        if not words or not all(w in said_words or stem_set(w) & said_words for w in words):
            continue
        if unchosen and key_terms(value) and key_terms(value) <= unchosen:
            continue
        if line_carries(ep.request, value) and any(line_carries(line, value) for line in backs):
            continue
        ep.needs.append(make_need({"property": prop, "value": value}))
        added += 1
        jot(ep, f"the record had lost {prop} = {value}: put back from the shopper's own words")
    return added > 0


def questions_done(ep: Episode) -> bool:
    return not (ep.waiting_answer or ep.inbox or ep.use_due or open_flows(ep))


def strong_first(ep: Episode, key: Pick) -> bool:
    return (key not in ep.dropped_keys and fits_now(ep, key) and on_shelf(ep, page_of(ep, key)) and firmly_stated(ep, key)
            and holds_request(ep, key) and not short_on_a_need(ep, key)
            and all(reliance_of(ep, key, r) >= Belief.whole for r in ep.needs))


def strong_in_hand(ep: Episode) -> bool:
    if ep.no_early or ep.cart or ep.first_key is not None or not ep.needs or not questions_done(ep):
        return False
    ep.stopped_early = any(strong_first(ep, k) for k in ranked_keys(ep)[:12])
    return ep.stopped_early


def browse(ep: Episode, rounds: int, enough: int = 2) -> None:
    for round_number in range(rounds):
        if ep.closed or hunt_turns(ep) <= Turns.kept or short_of_time(ep):
            break
        if strong_in_hand(ep):
            return
        opens = pages_to_read(ep, ep.per_turn * Turns.batch)[: ep.per_turn]
        ride: List[Dict[str, Any]] = []
        if opens and round_number and len(opens) < ep.per_turn:
            fitting = [k for k in ranked_keys(ep) if solidly_stated(ep, k)]
            if len([k for k in fitting if firmly_stated(ep, k)]) < enough:
                ride = round_of_searches(ep, ep.per_turn - len(opens), fitting, enough)
        if opens or ride:
            send_turn(ep, opens + ride)
            take_lines_quiet(ep)
        settle_verdicts(ep)
        fitting = [k for k in ranked_keys(ep) if solidly_stated(ep, k)]
        if len([k for k in fitting if firmly_stated(ep, k)]) >= enough or strong_in_hand(ep):
            return
        if len(fitting) >= enough and not kin_left(ep) and round_number >= 2:
            return
        if ride:
            continue
        searches = round_of_searches(ep, ep.per_turn, fitting, enough)
        if not searches and not opens:
            break
        if searches:
            send_turn(ep, searches)
            take_lines_quiet(ep)
    opens = pages_to_read(ep, ep.per_turn * Turns.batch)
    if opens and not ep.closed and hunt_turns(ep) > Turns.kept:
        send_turn(ep, opens[: ep.per_turn])
        take_lines_quiet(ep)
    settle_verdicts(ep)
    if len(ranked_keys(ep)) < enough and not ep.widened and not ep.closed:
        widen_words(ep)
        return browse(ep, rounds=3, enough=enough)
    for _ in range(2):
        if len(ranked_keys(ep)) >= enough:
            return
        reader_verdicts(ep)
    if len(ranked_keys(ep)) < enough and not ep.loose:
        ep.loose = True
        settle_verdicts(ep)


def sweep_shelf(ep: Episode, force: bool = False) -> bool:
    stamp = json.dumps([[r.property, r.value] for r in ep.needs] + [ep.limit], default=str)
    done = ep.sweeps.get(stamp, 0)
    if (done >= (3 if force else 2) or ep.closed or not can(ep, "search") or short_of_time(ep)
            or hunt_turns(ep) <= Turns.kept + 2):
        return False
    ep.sweeps[stamp] = done + 1
    try:
        learn_store_words(ep)
    except Exception as exc:
        jot(ep, f"store words stopped: {type(exc).__name__}: {exc}")
    spent = False
    for round_number in range(Lexicon.sweep_rounds):
        if ep.closed or hunt_turns(ep) <= Turns.kept + 2 or short_of_time(ep):
            break
        fitting = [k for k in ranked_keys(ep) if k not in ep.dropped_keys]
        if round_number and any(firmly_stated(ep, k) for k in fitting[:6]):
            break
        ep.search_allowance = max(ep.search_allowance, len(ep.sent) + 2 * ep.per_turn)
        ep.read_allowance = max(ep.read_allowance, len(ep.pages) + 3 * ep.per_turn)
        calls = maker_sweeps(ep, Lexicon.sweep_makers)
        for query in sweep_searches(ep, round_number + 3 * done):
            text = low(" ".join(query.split())[:Caps.query_chars])
            if len(calls) >= ep.per_turn:
                break
            if text and text not in ep.sent:
                ep.sent.add(text)
                ep.search_log.append(text)
                calls.append(act("search", query=" ".join(text.replace('"', " ").split()), k=10, in_stock=True))
        if not calls:
            break
        send_turn(ep, calls)
        take_lines_quiet(ep)
        opens = pages_to_read(ep, ep.per_turn * Turns.batch, allowance=len(ep.pages) + 3 * ep.per_turn)
        if opens and not ep.closed and hunt_turns(ep) > Turns.kept + 1:
            send_turn(ep, opens[: ep.per_turn])
            take_lines_quiet(ep)
        settle_verdicts(ep)
        spent = True
        if round_number == 0:
            try:
                learn_store_words(ep)
            except Exception as exc:
                jot(ep, f"store words stopped: {type(exc).__name__}: {exc}")
    if spent:
        jot(ep, f"swept the shelf: turn={ep.turn} pages={len(ep.pages)} sent={len(ep.sent)} "
                          f"fitting={len([k for k in ranked_keys(ep) if k not in ep.dropped_keys])}")
    return spent


def chase_best(ep: Episode) -> None:
    if not ep.rank_by or price_is_priority(ep) or not can(ep, "search"):
        return
    best_so_far: Optional[float] = None
    known_so_far = 0
    late = ep.first_key is not None
    quiet = 0
    for round_number in range(Caps.climb_rounds):
        chosen = [k for k in ep.cart if k != ep.first_key]
        if ep.closed or chosen or short_of_time(ep) or not may_consult(ep) or hunt_turns(ep) <= Turns.kept + 4:
            break
        read_figures(ep, every=True)
        found = top_figures(ep)
        best = found[0][0] if found else None
        better = best is not None and (best_so_far is None or (best < best_so_far if ep.direction == "lower" else best > best_so_far))
        quiet = 0 if better or not round_number else quiet + 1
        if late and round_number and quiet >= Caps.climb_quiet:
            break
        if not late and round_number and not better and (len(found) <= known_so_far or len(found) >= 8) and (len(found) >= 3 or round_number >= 3):
            break
        best_so_far, known_so_far = best if best is not None else best_so_far, len(found)
        ep.climb_best = best_so_far if late else None
        shown = "\n".join(f"- {value:g}: {str(page_of(ep, key).get('title') or '')[:90]} | {variant_entry(ep, key).get('options') or '-'}"
                          for value, key in found[:6]) or "(no fitting listing states a figure yet)"
        text = (f"{record_text(ep)}\n\nBest figures found so far for the priority, with the listings that carry them:\n{shown}"
                f"\n\nSearches tried:\n" + "\n".join(ep.search_log[-40:]))
        if late:
            text += fitting_view(ep)
            ep.filter_queue += fitting_makers(ep, [k for _, k in found[:3]], 2)
        lists = [[q for q in with_lists(answer)["queries"] if isinstance(q, str) and q.strip()][:8]
                 for answer in consult_writers(ep, JOB_CLIMB_LATE if late else JOB_CLIMB, text)]
        taken = {query_key(q) for q in list(ep.sent) + ep.writer_queue}
        queries = []
        for place in range(8):
            for one in lists:
                query = low(" ".join(one[place].split())[:Caps.query_chars]) if place < len(one) else ""
                if query_key(query) and query_key(query) not in taken:
                    taken.add(query_key(query))
                    queries.append(query)
        siblings = sister_searches(ep, [k for _, k in found] + [k for k in ranked_keys(ep) if k not in ep.dropped_keys],
                                   ep.per_turn // (4 if late else 2))
        queries = queries[: ep.per_turn // 2] + siblings + queries[ep.per_turn // 2:] if late else siblings + queries
        jot(ep, f"better by {ep.rank_by!r} than {best}: {queries}")
        if not queries:
            break
        ep.writer_queue = queries + ep.writer_queue
        searches = take_searches(ep, ep.per_turn)
        if not searches:
            break
        send_turn(ep, searches)
        take_lines_quiet(ep)
        opens = pages_to_read(ep, ep.per_turn * Turns.batch, allowance=len(ep.pages) + 60)
        if opens and not ep.closed and hunt_turns(ep) > Turns.kept + 2:
            send_turn(ep, opens[: ep.per_turn])
            take_lines_quiet(ep)
        settle_verdicts(ep)
    read_figures(ep, every=True)


def fitting_view(ep: Episode) -> str:
    keys = [k for k in ranked_keys(ep) if k not in ep.dropped_keys]
    shelves = list(dict.fromkeys(" > ".join(str(x) for x in (page_of(ep, k).get("category_path") or [])[-2:]) for k in keys))[:4]
    titles = list(dict.fromkeys(str(page_of(ep, k).get("title") or "")[:90] for k in keys))[:10]
    return ("\n\nShelves of the fitting listings:\n" + ("\n".join(f"- {s}" for s in shelves if s) or "(none)")
            + "\n\nTitles of fitting listings:\n" + ("\n".join(f"- {t}" for t in titles) or "(none)"))


def fitting_makers(ep: Episode, keys: List[Pick], count: int) -> List[Dict[str, Any]]:
    label = answering_label(ep)
    if not (label and can(ep, "filter")) or ep.maker:
        return []
    out = []
    for key in keys:
        brand = str(page_of(ep, key).get("brand") or "").strip()
        tag = f"maker|{low(label)}|{low(brand)}"
        if not brand or low(brand) in Words.no_maker or tag in ep.sent:
            continue
        ep.sent.add(tag)
        out.append(act("filter", category=label, brand=brand, max_price=ep.limit, in_stock=True, k=10))
        if len(out) >= count:
            break
    return out


def row_beats(ep: Episode, key: Pick) -> bool:
    return ep.climb_best is not None and title_beats(ep, (ep.rows.get(key) or {}).get("title"), ep.climb_best)


def title_beats(ep: Episode, text: Any, best: Optional[float]) -> bool:
    unit = count_unit(ep)
    if not unit:
        return False
    for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", low(text)):
        if unit_match(unit_form(m.group(2)), unit):
            value = float(m.group(1))
            if best is None or ((value < best) if ep.direction == "lower" else (value > best)):
                return True
    return False


def rows_beyond(ep: Episode) -> List[Dict[str, Any]]:
    if not ep.rank_by or price_is_priority(ep):
        return []
    found = top_figures(ep)
    best = found[0][0] if found else None
    rows = [k for k in ep.row_seq if k[0] not in ep.pages and buyable(ep, k) and title_beats(ep, (ep.rows.get(k) or {}).get("title"), best)]
    ids = list(dict.fromkeys(k[0] for k in rows))[: Caps.beyond_pages]
    if not ids:
        return []
    if can(ep, "compare"):
        return [act("compare", product_ids=ids[i:i + Turns.batch]) for i in range(0, len(ids), Turns.batch)]
    return [act("view", product_id=i) for i in ids[:Turns.read_calls]]


def choice_settled(ep: Episode) -> bool:
    ranked = [k for k in ranked_keys(ep) if k not in ep.dropped_keys]
    if not ranked:
        return False
    best = ranked[0]
    if any(reliance_of(ep, best, r) < Belief.whole or fact_contradicts(ep, best, r) for r in ep.needs):
        return False
    if ep.rank_by and not price_is_priority(ep):
        if rank_figure(ep, best) is None:
            return False
        if len(top_figures(ep)) < 3 and ep.turn < ep.max_turns // 2:
            return False
    return True


def dig(ep: Episode) -> None:
    for round_number in range(10):
        if ep.closed or hunt_turns(ep) <= Turns.kept + 2 or short_of_time(ep) or choice_settled(ep):
            return
        before = (len(ep.pages), len(ep.sent))
        ep.search_allowance = max(ep.search_allowance, len(ep.sent) + 12)
        ep.read_allowance = max(ep.read_allowance, len(ep.pages) + 30)
        ways = ((lambda: sweep_shelf(ep)), (lambda: fresh_directions(ep))) if round_number % 2 else ((lambda: fresh_directions(ep)), (lambda: sweep_shelf(ep)))
        if not ways[0]() and not ways[1]():
            ep.kin_used.clear()
            queue_searches(ep, kin_searches(ep) + value_searches(ep) + shelf_searches(ep, 6), first=True)
            browse(ep, rounds=2, enough=99)
        if ep.rank_by:
            read_figures(ep, every=True)
        if (len(ep.pages), len(ep.sent)) == before:
            return
        jot(ep, f"dug further: turn={ep.turn} pages={len(ep.pages)} sent={len(ep.sent)} sure={choice_settled(ep)}")


def hunt(ep: Episode) -> None:
    browse(ep, rounds=9)
    try:
        if learn_store_words(ep) and hunt_turns(ep) > Turns.kept + 6:
            browse(ep, rounds=2)
    except Exception as exc:
        jot(ep, f"store words stopped: {type(exc).__name__}: {exc}")


def binding_needs(ep: Episode) -> List[Dict[str, Any]]:
    held = list(ep.first_needs)
    return held + [r for r in ep.needs if not r.stated and not any(same_value_text(r.value, x.value) for x in held)]


def firm_on_request(ep: Episode, key: Pick) -> bool:
    return all(reliance_of(ep, key, r) >= Belief.whole for r in ep.first_needs)


def holds_every_need(ep: Episode, key: Pick) -> bool:
    return bool(verdict_of(ep, key).kind_ok) and all(level_of(ep, key, r) >= level_required(ep, r) for r in binding_needs(ep))


def short_on_a_need(ep: Episode, key: Pick) -> bool:
    return min((reliance_of(ep, key, r) for r in ep.needs), default=Belief.whole) <= Belief.slight + 1e-9


def states_the_request(ep: Episode, key: Pick) -> bool:
    return not [r for r in ep.needs if r.stated and level_of(ep, key, r) < 1] and first_cart_open(ep, key)


def first_cart_open(ep: Episode, key: Pick) -> bool:
    return own_material_word(ep, key) and not on_twin_shelf(ep, page_of(ep, key))


def on_twin_shelf(ep: Episode, page: Dict[str, Any]) -> bool:
    named = shelf_label(ep)
    path = [str(label) for label in page.get("category_path") or []]
    if not named or not path or label_letters(named) in {label_letters(label) for label in path}:
        return False
    return shelf_key(path[-1]) == shelf_key(named)


def own_material_word(ep: Episode, key: Pick) -> bool:
    return all(value_named(ep, key, r) for r in ep.needs if r.stated and need_kind(ep, r) == "material")


def named_near_fits(ep: Episode) -> List[Pick]:
    if ep.cart or ep.first_key is not None:
        return []
    out = []
    for key in near_fits(ep):
        page = page_of(ep, key)
        if key in ep.dropped_keys or not verdict_of(ep, key).kind_ok or not maker_fits(ep, page):
            continue
        if shelf_seen(ep) and not on_shelf(ep, page) or on_twin_shelf(ep, page):
            continue
        if names_the_request(ep, key) and all(level_of(ep, key, r) >= 1 for r in ep.needs if not r.stated):
            out.append(key)
    return out


def names_the_request(ep: Episode, key: Pick) -> bool:
    return all(value_named(ep, key, r) for r in ep.needs if r.stated)


def value_named(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    return cached_reading(ep, "named", key, requirement, lambda: _value_named(ep, key, requirement))


def _value_named(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    kind = need_kind(ep, requirement)
    if kind == "amount" or kind == "colour":
        return level_of(ep, key, requirement) > 0
    filed, plain, alike = own_fact_reading(ep, key, requirement)
    if plain:
        return True
    shown = text_says(options_of(ep, key) or "", requirement) or text_says(page_of(ep, key).get("title") or "", requirement)
    return (shown or alike) if kind == "material" else (shown and not filed)


def own_fact_reading(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> Tuple[bool, bool, bool]:
    page = page_of(ep, key)
    store = dict(page.get("facts") or {})
    asked = name_set(requirement.property) - {"type", "kind"}
    chosen = set(label for label, _ in facts_for(ep, page, requirement))
    for label in store:
        if asked and any(word_alike(n, w) for n in asked for w in name_set(label)):
            chosen.add(str(label))
    filed = named = other_word = False
    for label in sorted(chosen):
        for entry in fact_entries(store.get(label)):
            filed = True
            if not refused_entry(requirement, entry):
                named = named or entry_carries(ep, entry, requirement, label)
                other_word = other_word or entry_carries(ep, entry, requirement, label, loose=True)
    return filed, named, other_word


def added_needs_sure(ep: Episode, key: Pick) -> bool:
    return all(reliance_of(ep, key, r) >= Belief.strong - 1e-9 for r in ep.needs if not r.stated)


def said_plainly(ep: Episode, key: Pick) -> bool:
    return all(said_alone(ep, key, r) for r in ep.needs if r.stated and need_kind(ep, r) == "fact")


def said_alone(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> bool:
    own = facts_for(ep, page_of(ep, key), requirement)
    if not own:
        return False
    near = max(label_closeness(ep, label, requirement) for label, _ in own)
    for label, value in own:
        parts = [" ".join(tokens_of(part)) for part in re.split(r"[,;/|]+", low(value)) if tokens_of(part)]
        if label_closeness(ep, label, requirement) != near or len(parts) != 1:
            continue
        named = set(tokens_of(str(label).replace("_", " ")))
        for spelling in [requirement.value] + list(requirement.written or []):
            words = tokens_of(spelling)
            for form in {" ".join(words), " ".join(w for w in words if w not in named)} - {""}:
                if parts[0] in (form, form + "s", form + "es"):
                    return True
    return False


def missed_values(ep: Episode) -> List[Dict[str, Any]]:
    keys = [k for k in ep.verdicts if buyable(ep, k) and verdict_of(ep, k).kind_ok]
    out = []
    for position, requirement in enumerate(ep.needs):
        if need_kind(ep, requirement) == "amount":
            continue
        others = [i for i, r in enumerate(ep.needs) if i != position and r.stated]
        met = lambda k, i: i < len(verdict_of(ep, k).met or []) and bool((verdict_of(ep, k).met or [])[i])
        if not any(met(k, position) and all(met(k, i) for i in others) for k in keys):
            out.append(requirement)
    return out[:2]


def near_words_for(ep: Episode, requirement: Dict[str, Any]) -> List[str]:
    tag = (low(requirement.property), low(requirement.value))
    if tag not in ep.near_words:
        answer = consult(ep, JOB_NEAR, f"Item: {ep.item}\nProperty: {requirement.property}\nWanted value: {requirement.value}") or {}
        own = {glued(w) for w in [requirement.value] + list(requirement.written or [])}
        words = [low(" ".join(w.split())) for w in answer.get("words") or [] if isinstance(w, str)]
        ep.near_words[tag] = [w for w in dict.fromkeys(words) if w and glued(w) not in own][:8]
    return ep.near_words[tag]


def near_pass(ep: Episode) -> bool:
    if (ep.near_done or ep.cart or ep.first_key is not None or not can(ep, "search") or not may_consult(ep)
            or turns_remaining(ep) <= Turns.near or short_of_time(ep)):
        return False
    missed = missed_values(ep)
    if not missed:
        return False
    ep.near_done = True
    item = ep.category or ep.item
    head = (item_terms(ep) or [""])[-1]
    taken = {query_key(q) for q in list(ep.sent) + ep.writer_queue}
    fresh = []
    for requirement in missed:
        rest = " ".join(glued(r.value) for r in ep.needs if r is not requirement)
        for word in near_words_for(ep, requirement)[:4]:
            for query in (f"{word} {rest} {item}", f"{word} {rest} {head}"):
                query = low(" ".join(query.split())[:Caps.query_chars])
                if query_key(query) and query_key(query) not in taken:
                    taken.add(query_key(query))
                    fresh.append(query)
    jot(ep, f"near words: {[(r.value, ep.near_words.get((low(r.property), low(r.value)))) for r in missed]} -> {fresh}")
    if not fresh:
        return False
    fresh = fresh[: ep.per_turn]
    ep.near_sent.update(fresh)
    ep.sent.update(fresh)
    ep.search_log.extend(fresh)
    send_turn(ep, [act("search", query=" ".join(q.replace('"', " ").split()), k=10, in_stock=True) for q in fresh])
    take_lines_quiet(ep)
    opens = pages_to_read(ep, ep.per_turn * Turns.batch, allowance=len(ep.pages) + ep.per_turn * Turns.batch)[: ep.per_turn]
    if opens and not ep.closed:
        send_turn(ep, opens)
        take_lines_quiet(ep)
    settle_verdicts(ep)
    return True


def near_named(ep: Episode, key: Pick) -> int:
    count = 0
    options = str(options_of(ep, key) or "")
    for requirement in ep.needs:
        words = ep.near_words.get((low(requirement.property), low(requirement.value))) or []
        if not words:
            continue
        held = {base_form(w) for w in tokens_of(options)}
        if any(tokens_of(word) and {base_form(w) for w in tokens_of(word)} <= held for word in words):
            count += 1
    return count


def hunt_again(ep: Episode) -> None:
    if ep.closed or turns_remaining(ep) <= Turns.kept + 4 or short_of_time(ep):
        return
    browse(ep, rounds=3)
    try:
        chase_best(ep)
    except Exception as exc:
        jot(ep, f"search for the best stopped: {type(exc).__name__}: {exc}")
    try:
        dig(ep)
    except Exception as exc:
        jot(ep, f"digging stopped: {type(exc).__name__}: {exc}")


def replace_lost(ep: Episode, lost: Pick, wide: bool = True) -> None:
    words = tokens_of(page_of(ep, lost).get("title"))
    if len(words) < 2 or not can(ep, "search"):
        return
    every = " ".join(value_terms(ep))
    own = " ".join(w for w in tokens_of(options_of(ep, lost)) if not w.replace(".", "").isdigit())
    queries = [" ".join(words), " ".join(words[:10])]
    if own:
        queries.append(f"{own} {' '.join(words[:10])}")
    queries += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {ep.item} {' '.join(words[:3])}"]
    if wide:
        queries += [f"{every} {' '.join(words)}"] + shelf_searches(ep, 6)
    texts = list(dict.fromkeys(low(" ".join(q.split())[:Caps.query_chars]) for q in queries))
    calls = [act("search", query=" ".join(text.replace('"', " ").split()), k=10, in_stock=True) for text in texts]
    label, price = answering_label(ep), price_now(ep, lost)
    if wide and label and isinstance(price, float) and can(ep, "filter"):
        ceiling = round(min(ep.limit or price * 1.1, price * 1.1), 2)
        brand = str(page_of(ep, lost).get("brand") or "").strip()
        calls.append(act("filter", category=label, max_price=ceiling, in_stock=True, k=10))
        if brand and low(brand) not in Words.no_maker:
            calls.append(act("filter", category=label, brand=brand, max_price=ceiling, in_stock=True, k=10))
    send_turn(ep, calls[: ep.per_turn])
    take_lines_quiet(ep)
    opens = pages_to_read(ep, 4 * Turns.batch, allowance=len(ep.pages) + 4 * Turns.batch)
    if opens and not ep.closed:
        send_turn(ep, opens)
        take_lines_quiet(ep)
    settle_verdicts(ep)


def held_best(ep: Episode) -> Optional[Pick]:
    live = [k for k in ep.cart if k not in ep.dropped_keys]
    held = next((k for k in ep.last_order if k in live), None)
    if held is None and live and (elapsed(ep) > Deadline.store - 10 or turns_remaining(ep) < 3):
        held = live[-1]
    return held


def more_is_better(ep: Episode) -> bool:
    if ep.direction in ("higher", "lower"):
        return ep.direction == "higher"
    return not re.search(r"\b(low|least|small|short|few|min|light)", low(ep.rank_by))


def clearly_better(ep: Episode, new: Pick, held: Optional[Pick] = None) -> bool:
    if (held is not None and (not changed_needs(ep) or firm_now(ep, held))
            and any(level_of(ep, new, r) < level_of(ep, held, r) for r in ep.needs)):
        return False
    if not ep.rank_by or confidence(ep, new) < confidence(ep, held) - 1e-9:
        return False
    if price_is_priority(ep):
        mine, theirs = price_now(ep, new), price_now(ep, held)
        return is_number(mine) and is_number(theirs) and float(mine) < float(theirs) * Keep.gain_share - 1e-9
    mine, theirs = rank_figure(ep, new), rank_figure(ep, held)
    if not (is_number(mine) and is_number(theirs) and figure_own(ep, new, float(mine)) and figure_own(ep, held, float(theirs))):
        return False
    if more_is_better(ep):
        return float(mine) * Keep.gain_share > float(theirs) + 1e-9
    return float(mine) < float(theirs) * Keep.gain_share - 1e-9


def leaders_shown(ep: Episode, pool: List[Pick], split: int) -> List[Pick]:
    if not ep.rank_by or price_is_priority(ep):
        return pool
    up = more_is_better(ep)
    fitting = set(ranked_keys(ep))
    shown = [float(rank_figure(ep, k)) for k in pool if k in fitting and is_number(rank_figure(ep, k))]
    top = (max(shown) if up else min(shown)) if shown else None
    lead: List[Pick] = []
    for value, key in top_figures(ep):
        if len(lead) >= 2 or (top is not None and not (value > top if up else value < top)):
            break
        if key not in pool and confidence(ep, key) >= Belief.even and figure_own(ep, key, value):
            lead.append(key)
    if lead:
        pool = pool[: min(split, Audit.cards - 2 - len(lead))] + lead + pool[split:]
    return pool


def first_cart_kept(ep: Episode, order: List[Pick], fitting: List[Pick]) -> List[Pick]:
    held = next((k for k in reversed(ep.cart) if k not in ep.dropped_keys), None)
    if not fitting or held is None or held not in order or order[0] == held:
        return order
    if clearly_better(ep, order[0], held):
        return order
    return [held] + [k for k in order if k != held]


def near_after_cart(ep: Episode, order: List[Pick]) -> List[Pick]:
    late = [r for r in ep.needs if low(r.value) not in ep.cart_values]

    def standing(key: Pick) -> Tuple[bool, int, int]:
        page = page_of(ep, key)
        shelved = (on_shelf(ep, page) or not shelf_seen(ep)) and not on_twin_shelf(ep, page)
        levels = [(level_of(ep, key, r), level_required(ep, r)) for r in late]
        return not shelved, sum(1 for got, _ in levels if got < 1), sum(1 for got, wanted in levels if got < wanted)
    ranked = sorted(order, key=standing)
    cut = 0
    while cut < len(ranked) and standing(ranked[cut]) == standing(ranked[0]):
        cut += 1
    return named_by_near(ep, ranked[:cut]) + ranked[cut:]


def named_by_near(ep: Episode, lead: List[Pick]) -> List[Pick]:
    held: Dict[int, Set[str]] = {}
    for requirement in ep.needs:
        if need_kind(ep, requirement) in ("colour", "material") and any(level_of(ep, k, requirement) < 1 for k in lead[: Audit.cards * 2]):
            held[id(requirement)] = set(near_picks(ep, requirement, lead))
    if not any(held.values()):
        return lead
    complete, rest = [], []
    for key in lead:
        missing = [r for r in ep.needs if level_of(ep, key, r) < 1 and not held.get(id(r), set()) & set(printed_entries(ep, key, r))]
        (rest if missing else complete).append(key)
    return complete + rest


def printed_entries(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> List[str]:
    if need_kind(ep, requirement) == "colour":
        fields = [str(options_of(ep, key) or "")]
    else:
        fields = [str(value) for _, value in facts_for(ep, page_of(ep, key), requirement)]
    out = []
    for text in fields:
        for part in re.split(r"[/,;|+&()\[\]\n]+|\s-\s", low(text)):
            words = [w for w in tokens_of(part) if not re.search(r"\d", w)]
            if 1 <= len(words) <= 3:
                out.append(" ".join(words))
    return out


def near_picks(ep: Episode, requirement: Dict[str, Any], keys: List[Pick]) -> List[str]:
    wanted = set(tokens_of(requirement.value))
    counts: Dict[str, int] = {}
    for key in keys[: Audit.cards * 2]:
        for entry in set(printed_entries(ep, key, requirement)):
            if not wanted <= set(entry.split()):
                counts[entry] = counts.get(entry, 0) + 1
    printed = tuple(sorted(sorted(counts, key=lambda w: -counts[w])[:20]))
    if not printed or not may_consult(ep):
        return []
    tag = (low(requirement.property), low(requirement.value), printed)
    if tag not in ep.near_picked:
        text = (f"Item: {ep.item}\nProperty: {requirement.property}\nWanted value: {requirement.value}\n"
                + NEAR_PICK.format(printed=", ".join(printed), value=requirement.value, prop=requirement.property))
        answer = consult(ep, JOB_NEAR, text) or {}
        named = {" ".join(tokens_of(w)) for w in answer.get("words") or [] if isinstance(w, str)}
        kept = [w for w in printed if w in named]
        ep.near_picked[tag] = kept if len(kept) <= max(1, len(printed) // 2) else []
        jot(ep, f"near picks for {requirement.value}: {ep.near_picked[tag]} of {list(printed)}")
    return ep.near_picked[tag]


def held_when_plainer(ep: Episode, order: List[Pick]) -> List[Pick]:
    held = next((k for k in reversed(ep.cart) if k not in ep.dropped_keys), None)
    if held is None or held not in order or order[0] == held:
        return order
    for read in (level_of, reliance_of):
        pairs = [(read(ep, held, r), read(ep, order[0], r)) for r in ep.needs]
        if any(mine < theirs for mine, theirs in pairs):
            return order
        if any(mine > theirs for mine, theirs in pairs):
            return [held] + [k for k in order if k != held]
    return order


def priority_prefers(ep: Episode, one: Pick, other: Pick) -> bool:
    if not ep.rank_by:
        return False
    sign = -1.0 if price_is_priority(ep) or not more_is_better(ep) else 1.0

    def score(key: Pick) -> Optional[float]:
        raw = price_now(ep, key) if price_is_priority(ep) else rank_figure(ep, key)
        return sign * float(raw) if is_number(raw) else None
    mine, theirs = score(one), score(other)
    return mine is not None and (theirs is None or mine > theirs + 1e-9)


def plainer_alternative(ep: Episode, order: List[Pick]) -> List[Pick]:
    top = order[0]
    if top in ep.cart:
        return order
    base = [level_of(ep, top, r) for r in ep.needs]
    for key in order[1:Audit.cards]:
        gain = [level_of(ep, key, r) - mark for r, mark in zip(ep.needs, base)]
        if min(gain, default=0) >= 0 and max(gain, default=0) > 0 and not priority_prefers(ep, top, key):
            return [key] + [k for k in order if k != key]
    return order


def choice_lost(ep: Episode, choice: Pick, was_fit: bool) -> bool:
    if fits_now(ep, choice):
        return False
    return was_fit or not buyable(ep, choice) or any(k not in ep.dropped_keys for k in ranked_keys(ep))


def figure_pick(ep: Episode, pool: List[Pick], picked: Pick) -> Pick:
    if ep.first_key is None or not ep.rank_by or price_is_priority(ep):
        return picked
    if ep.marks_for != json.dumps({"needs": ep.needs, "limit": ep.limit}, sort_keys=True, default=str):
        return picked
    sign = 1.0 if more_is_better(ep) else -1.0
    read = {key: rank_figure(ep, key) for key in [picked] + pool}
    floor = sign * float(read[picked]) if is_number(read[picked]) else None
    fitting = set(ranked_keys(ep))
    best, top = picked, floor
    held_change = bool(changed_needs(ep)) and firm_on_change(ep, picked)
    for key in pool:
        value = read[key]
        if key == picked or key not in fitting or key in ep.dropped_keys or not is_number(value):
            continue
        if held_change and not firm_on_change(ep, key):
            continue
        mark, trust = ep.check_marks.get(key), confidence(ep, key)
        cleared = (mark == "Y" and trust >= Belief.even) or (floor is None and mark == "?" and trust >= Belief.strong)
        if not cleared or not for_sale(ep, key) or not figure_own(ep, key, float(value)):
            continue
        score = sign * float(value)
        if top is None or score > top or (score == top and best != picked and trust > confidence(ep, best)):
            best, top = key, score
    if best == picked or (picked in ep.cart and not clearly_better(ep, best, picked)):
        return picked
    jot(ep, f"the order takes {best} at {read[best]} over {picked} at {read[picked]}: passed by the final check, better by {ep.rank_by!r}")
    return best


def cart_next(ep: Episode) -> Optional[Pick]:
    for key in [k for k in ranked_keys(ep) if k not in ep.dropped_keys][:2]:
        if ep.closed or turns_remaining(ep) < 3:
            break
        group = [act("add_to_cart", product_id=key[0], sku=key[1])]
        if can(ep, "inspect_stock"):
            group.append(act("inspect_stock", product_id=key[0], sku=key[1]))
        send_turn(ep, group)
        take_lines(ep)
        seen = stock_of(ep, key)
        if seen.in_stock is not False and (ep.limit is None or not isinstance(seen.price, float) or seen.price <= ep.limit + 1e-9):
            return key
        ep.dropped_keys.add(key)
    return None


def refresh_nearest(ep: Episode, key: Pick, read: bool = True) -> Optional[Pick]:
    if read and can(ep, "inspect_stock") and turns_remaining(ep) >= 2:
        send_turn(ep, [act("inspect_stock", product_id=key[0], sku=key[1])])
        if ep.inbox and take_lines(ep)[0]:
            settle_verdicts(ep)
    left = [k for k in ranked_keys(ep) if k not in ep.dropped_keys]
    if left and max(confidence(ep, k) for k in left[:12]) < Belief.even and any(confidence(ep, k) >= Belief.strong for k in over_limit_fits(ep)):
        left = []
    if (left and not ep.cart and ep.first_key is None and all(short_on_a_need(ep, k) for k in left[:12])
            and any(not short_on_a_need(ep, k) for k in over_limit_fits(ep))):
        left = []
    if left:
        ep.nearest_named = None
        if left[0] not in ep.cart and turns_remaining(ep) >= 2:
            send_turn(ep, [act("add_to_cart", product_id=left[0][0], sku=left[0][1])])
            take_lines_quiet(ep)
        if left[0] in ep.cart:
            return left[0]
        alive = [k for k in ep.cart if k not in ep.dropped_keys]
        return alive[-1] if alive else nearest_key(ep)
    over = over_limit_fits(ep)
    if over:
        ep.nearest_named = key if key in over else over[0]
        return ep.nearest_named
    ep.nearest_named = None
    alive = [k for k in ep.cart if k not in ep.dropped_keys]
    return alive[-1] if alive else nearest_key(ep)


def abstain_allowed(ep: Episode) -> bool:
    spec = (ep.toolbox.get("place_test_order") or {}).get("parameters") or {}
    return "abstain" in (spec.get("properties") or {})


def order_call(ep: Episode, choice: Pick) -> Dict[str, Any]:
    if choice == ep.nearest_named and abstain_allowed(ep):
        return act("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=proof_claims(ep, choice))
    if choice in ep.cart or not abstain_allowed(ep):
        return act("place_test_order", product_id=choice[0], sku=choice[1], justification=proof_claims(ep, choice))
    jot(ep, f"nothing could be put in the cart: abstain, closest {choice}")
    return act("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=shortfall_claims(ep, choice))


def page_fields(ep: Episode, key: Pick) -> Dict[str, str]:
    page = page_of(ep, key)
    places = {"title": str(page.get("title") or ""), "options": str(options_of(ep, key) or "")}
    places.update({str(label): str(value) for label, value in (page.get("facts") or {}).items()})
    return places


def where_stated(ep: Episode, key: Pick, requirement: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    places = page_fields(ep, key)
    page = page_of(ep, key)
    own = [label for label, _ in facts_for(ep, page, requirement)]
    order = own + ["options", "title"] + [label for label in places if label not in own and label not in ("options", "title")]
    forms = sorted(forms_of(requirement) | {" ".join(tokens_of(glued(requirement.value)))}, key=len, reverse=True)
    for field in order:
        text = places.get(field) or ""
        for reading in (low(text), glued(text)):
            for form in forms:
                if not form:
                    continue
                found = re.search(r"(?<![a-z0-9])" + re.escape(form).replace(r"\ ", r"\W+") + r"(?![a-z0-9])", reading)
                if found and f" {' '.join(tokens_of(found.group(0)))} " in f" {' '.join(tokens_of(text))} ":
                    return {"field": field, "value": found.group(0)}
        words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", str(text).lower())
        for form in forms:
            wanted = form.split()
            for start in range(len(words) - len(wanted) + 1):
                if wanted and all(base_form(words[start + i]) == w or word_alike(words[start + i], w) for i, w in enumerate(wanted)):
                    return {"field": field, "value": " ".join(words[start:start + len(wanted)])}
    return None


def proof_claims(ep: Episode, key: Pick) -> Optional[Dict[str, Any]]:
    seen = stock_of(ep, key)
    places = page_fields(ep, key)
    claims: List[Dict[str, Any]] = []
    if isinstance(seen.price, float):
        claims.append({"field": "price", "value": seen.price})
    claims.append({"field": "in_stock", "value": seen.in_stock is not False})
    fact = None
    verdict = verdict_of(ep, key)
    asked = name_set(ep.proof_detail) - {"type", "kind", "item", "detail"}
    about: Optional[Dict[str, Any]] = None
    if asked:
        about = next((r for r in reversed(ep.needs) if name_set(r.property) & asked), None)
    ordered = ([about] if about else []) + [r for r in ep.needs if r.stated] + [r for r in ep.needs if not r.stated]
    if asked:
        fact = (where_stated(ep, key, about) if about else None) or detail_place(ep, key, asked)
        if fact is None:
            for requirement in ordered:
                fact = where_stated(ep, key, requirement) or detail_place(ep, key, name_set(requirement.property) - {"type", "kind", "item", "detail"})
                if fact:
                    break
    for requirement in ([] if asked else ordered):
        fact = where_stated(ep, key, requirement)
        if fact:
            break
    if fact is None:
        for where, words in zip(verdict.where or [], verdict.words or []):
            where = re.sub(r"^facts?\s*[:.]\s*", "", str(where or ""))
            field = next((label for label in places if low(label) == low(where)), None)
            said = " ".join(tokens_of(words))
            if field and said and f" {said} " in f" {' '.join(tokens_of(places[field]))} ":
                fact = {"field": field, "value": str(words).strip()}
                break
    if fact:
        claims.append(fact)
    return {"claims": claims}


def detail_place(ep: Episode, key: Pick, asked: Set[str]) -> Optional[Dict[str, Any]]:
    places = page_fields(ep, key)
    for label, value in places.items():
        if label not in ("title", "options") and name_set(label) & asked and tokens_of(value):
            return {"field": label, "value": str(value).strip()}
    for field in ("title", "options"):
        words = tokens_of(places.get(field))
        at = next((i for i, w in enumerate(words) if base_form(w) in asked), None)
        if at is not None:
            return {"field": field, "value": " ".join(words[max(0, at - 2): at + 1])}
    return None


def shortfall_claims(ep: Episode, key: Pick) -> Optional[Dict[str, Any]]:
    seen = stock_of(ep, key)
    page = page_of(ep, key)
    places = page_fields(ep, key)
    claims: List[Dict[str, Any]] = []
    if isinstance(seen.price, float):
        claims.append({"field": "price", "value": seen.price})
    claims.append({"field": "in_stock", "value": seen.in_stock is not False})
    missed = sorted((r for r in ep.needs if level_of(ep, key, r) < 1), key=lambda r: level_of(ep, key, r)) or list(ep.needs)
    for requirement in missed:
        for label, value in facts_for(ep, page, requirement):
            words = " ".join(tokens_of(value))
            if words:
                claims.append({"field": label, "value": str(value).strip()})
                return {"claims": claims}
    for field in ("options", "title"):
        if " ".join(tokens_of(places.get(field))):
            claims.append({"field": field, "value": places[field].strip()})
            break
    return {"claims": claims}


def reopen_options(ep: Episode, choice: Pick) -> None:
    stamp = json.dumps([[(r.property, r.value) for r in ep.needs], ep.limit], sort_keys=True)
    if not ep.must_open or ep.reopened_under == stamp or ep.closed or turns_remaining(ep) < 2 or not (can(ep, "compare") or can(ep, "view")):
        return
    ep.reopened_under = stamp
    wanted = ep.must_open + 2
    picked: List[str] = []
    titles: Set[str] = set()
    for key in [choice] + [k for k in ranked_keys(ep) if k not in ep.dropped_keys] + near_fits(ep):
        title = title_low(ep, key)
        if key[0] in picked or (title in titles and key != choice) or not for_sale(ep, key):
            continue
        picked.append(key[0])
        titles.add(title)
        if len(picked) >= wanted:
            break
    if can(ep, "compare"):
        calls = [act("compare", product_ids=picked[i:i + Turns.batch]) for i in range(0, len(picked), Turns.batch)]
    else:
        calls = [act("view", product_id=i) for i in picked]
    jot(ep, f"opened {len(picked)} fitting options before choosing")
    send_turn(ep, calls)
    take_lines_quiet(ep)


def send_reply(ep: Episode, line: str, beside: Optional[List[Dict[str, Any]]] = None) -> None:
    if ep.closed or not can(ep, "message") or turns_remaining(ep) < 2:
        return
    if line in ep.owed:
        ep.owed.remove(line)
    news, budget_moved = still_new(ep, line)
    if not news and re.search(r"\bconfirm|\bright\?|\bok(?:ay)?\?", low(line)):
        asking = [part for part in (p[2:] if p.startswith("- ") else p for p in line.split("\n"))
                  if part.strip() and part not in ep.limit_lines and re.search(r"\bconfirm|\bright\?|\bok(?:ay)?\?", low(part))]
        news = [r for r in ep.needs if any(line_carries(part, r.value) for part in asking)]
    named = {low(r.property) for r in news}
    gone = [name for said, names in ep.gone_by_line.items() if said in line for name in names
            if low(name) not in named and not any(low(r.property) == low(name) for r in ep.needs)]
    budget_moved = budget_moved and ep.limit is not None
    parts = []
    for requirement in news:
        before = ep.replaced.get(low(requirement.value))
        if requirement.also and not before:
            parts.append(f"the {requirement.property} has to include {requirement.value} as well as {requirement.also}")
        else:
            parts.append(f"the {requirement.property} is now {requirement.value}" + (f" instead of {before}" if before else ""))
    parts += [f"the {name} no longer matters" for name in dict.fromkeys(gone)]
    if not parts and budget_moved:
        parts.append(f"your budget is now {ep.limit:.2f}")
        rest = "Everything else stays the same."
    elif budget_moved:
        rest = f"Everything else stays the same, including your budget of {ep.limit:.2f}."
    else:
        rest = "Everything else stays the same, your budget included."
    if not parts:
        asked = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n", line) if part.strip().endswith("?")]
        if asked:
            send_turn(ep, [say("Yes, confirmed: it stays as you said. Everything else stays the same, your budget included.")]
                         + list(beside or []))
        return
    joined = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + ", and " + parts[-1]
    send_turn(ep, [say("Yes, confirmed: " + joined + ". " + rest)] + list(beside or []))
    ep.last_reply = (ep.turn, line)


def reply_owed(ep: Episode) -> None:
    lines, ep.owed = ep.owed[-4:], []
    send_reply(ep, "\n".join(f"- {line}" for line in lines))


def reply_with_owed(ep: Episode) -> None:
    if ep.awaiting_reply not in ep.owed:
        ep.owed.append(ep.awaiting_reply)
    ep.awaiting_reply = ""
    reply_owed(ep)


def emergency_order(ep: Episode) -> None:
    if ep.closed or turns_remaining(ep) < 1 or not can(ep, "place_test_order"):
        return
    alive = [k for k in ep.cart if k not in ep.dropped_keys]
    key = alive[-1] if alive else next((k for k in ranked_keys(ep) if k not in ep.dropped_keys), None)
    if key is None:
        return
    if key not in ep.cart:
        if turns_remaining(ep) < 2:
            return
        send_turn(ep, [act("add_to_cart", product_id=key[0], sku=key[1])])
    send_turn(ep, [order_call(ep, key)])


def conduct(ep: Episode) -> List[Dict[str, Any]]:
    question = read_goal(ep)
    ep.first_needs, ep.first_limit = [Rec(r) for r in ep.needs if r.stated], ep.limit
    first: List[Dict[str, Any]] = []
    if question and can(ep, "message"):
        first.append(pose(ep, question))
    if ep.named_keys and can(ep, "compare"):
        first.append(act("compare", product_ids=list(dict.fromkeys(k[0] for k in ep.named_keys))[:Turns.batch]))
    filters = [act("filter", category=guess, max_price=ep.limit, in_stock=True, k=10) for guess in guessed_labels(ep)[:5]] if can(ep, "filter") else []
    first.extend(take_searches(ep, ep.per_turn - len(first) - len(filters)))
    send_turn(ep, first + filters)
    await_reply(ep)
    if ep.pair_retry and not ep.pair_settled and can(ep, "message") and not ep.closed:
        again = [pose(ep, ep.pair_ask)] + take_searches(ep, ep.per_turn - 1)
        send_turn(ep, again)
        await_reply(ep)
    if ep.pair_backup and not ep.pair_settled:
        ep.needs += ep.parked
        ep.first_needs += [Rec(r) for r in ep.parked if r.stated]
        ep.maker = ep.maker or ep.wish_maker
        ep.parked, ep.pair_backup = [], ""
        ep.use_due = ep.invited or ep.check_back
        queue_searches(ep, value_searches(ep), first=True)
    try:
        interview(ep)
    except Exception as exc:
        jot(ep, f"asking stopped: {type(exc).__name__}: {exc}")
        ep.waiting_answer = False
    hunt(ep)
    commits = 0
    choice: Optional[Pick] = None
    while not ep.closed and turns_remaining(ep) >= 2 and commits < 5:
        held = held_best(ep) if past_order_time(ep) else None
        if held is not None and abstain_allowed(ep) and not any(confidence(ep, k) >= Belief.even for k in ranked_keys(ep) if k not in ep.dropped_keys):
            over = [k for k in over_limit_fits(ep) if confidence(ep, k) >= Belief.strong]
            if over:
                choice = ep.nearest_named = over[0]
                jot(ep, f"time is up at {elapsed(ep):.0f}s: nothing fits within {ep.limit}, naming the nearest {choice}")
                break
        if held is not None:
            choice = held
            jot(ep, f"time is up at {elapsed(ep):.0f}s: ordering the best listing in hand {choice}")
            break
        read_figures(ep, every=True)
        open_keys = [k for k in ranked_keys(ep) if k not in ep.dropped_keys]
        ep.nothing_fits = not open_keys
        weak = (bool(open_keys) and not ep.writer_rounds and hunt_turns(ep) >= 14
                and max(confidence(ep, k) for k in open_keys[:12]) < Belief.even)
        if (not open_keys or weak or not ep.cart and not any(holds_request(ep, k) for k in open_keys)) and fresh_directions(ep):
            continue
        if (not open_keys or max(confidence(ep, k) for k in open_keys[:12]) < Belief.strong) and sweep_shelf(ep):
            continue
        loosely = bool(open_keys) and max(confidence(ep, k) for k in open_keys[:12]) < Belief.even
        rescue = [] if open_keys else named_near_fits(ep)
        if (not open_keys or loosely) and abstain_allowed(ep) and not rescue:
            over = [k for k in over_limit_fits(ep) if not open_keys or confidence(ep, k) >= Belief.strong]
            if not over and open_keys and not ep.cart and ep.first_key is None and all(short_on_a_need(ep, k) for k in open_keys[:12]):
                over = [k for k in over_limit_fits(ep) if not short_on_a_need(ep, k)]
            if not over and not ep.over_logged:
                ep.over_logged = True
                near = [k for k in ep.verdicts if slightly_over(ep, k)]
                jot(ep, f"nothing fits within {ep.limit} and no listing just over it does: moved_on={ep.moved} brand={ep.maker!r} over the limit: {len(near)} "
                          + "; ".join(f"{str(page_of(ep, k).get('title'))[:28]}|{variant_entry(ep, k).get('options')}|{stock_of(ep, k).get('price')}|"
                                      f"{(ep.verdicts[k].get('met') or [])}|{ep.verdicts[k].get('kind_ok')}" for k in near[:8]))
            if over:
                choice = ep.nearest_named = over[0]
                title = str(page_of(ep, choice).get("title") or "")[:50]
                jot(ep, f"nothing fits within {ep.limit}: nearest {choice} {title!r} at {stock_of(ep, choice).get('price')} "
                          f"turn={ep.turn} pages={len(ep.pages)}")
                break
        first_cart = not ep.cart and ep.first_key is None
        order = open_keys or rescue or [k for k in near_fits(ep) if k not in ep.dropped_keys and (not first_cart or states_the_request(ep, k))]
        if not order:
            break
        if not open_keys and not rescue and ep.first_key is not None:
            order = near_after_cart(ep, order)
        if first_cart and not open_keys and not rescue and near_pass(ep):
            continue
        if not ep.cart:
            order.sort(key=lambda k: (short_on_a_need(ep, k), not holds_every_need(ep, k), not holds_request(ep, k), not firm_on_request(ep, k),
                                      not meets_choice(ep, k), not (said_plainly(ep, k) and added_needs_sure(ep, k))))
        if ep.first_key is not None and changed_needs(ep):
            order.sort(key=lambda k: (short_on_a_need(ep, k), not firm_now(ep, k), not firm_on_change(ep, k)))
        order = first_cart_kept(ep, order, open_keys)
        pool = order[: Audit.cards - 2] + [k for k in near_fits(ep) if k not in order and k not in ep.dropped_keys][:2]
        if ep.first_key is not None:
            pool = leaders_shown(ep, pool, min(len(order), Audit.cards - 2))
        record_before = json.dumps(ep.needs, sort_keys=True, default=str)
        picked, none_fit = final_check(ep, pool)
        if json.dumps(ep.needs, sort_keys=True, default=str) != record_before and ep.repairs < 2:
            ep.repairs += 1
            settle_verdicts(ep)
            if hunt_turns(ep) > Turns.kept and not short_of_time(ep):
                queue_searches(ep, value_searches(ep), first=True)
                browse(ep, rounds=2, enough=1)
            continue
        if picked is not None:
            picked = figure_pick(ep, pool, picked)
            order = [picked] + [k for k in order if k != picked]
            if ep.first_key is None and not said_plainly(ep, picked):
                plain = [k for k in order if said_plainly(ep, k) and firm_on_request(ep, k) and ep.check_marks.get(k) == "Y"
                         and confidence(ep, k) >= confidence(ep, picked) - 1e-9]
                if plain:
                    jot(ep, f"the first cart takes {plain[0]}: its own facts hold each value the request set alone")
                    order = [plain[0]] + [k for k in order if k != plain[0]]
                    picked = plain[0]
        if ep.stopped_early and ep.first_key is None and not (
                picked is not None and ep.check_marks.get(picked) == "Y" and strong_first(ep, picked) and questions_done(ep)
                and firm_on_request(ep, picked) and holds_every_need(ep, picked)):
            ep.stopped_early, ep.no_early = False, True
            jot(ep, f"the early stop at turn {ep.turn} is not confirmed: looking goes on")
            browse(ep, rounds=9)
            continue
        ready = picked is not None and firm_on_request(ep, picked) and holds_every_need(ep, picked)
        if ep.first_key is None and not ready and not ep.dug_before_cart and hunt_turns(ep) > Turns.kept + 4 and not short_of_time(ep):
            ep.dug_before_cart = True
            jot(ep, f"the first cart waits at turn {ep.turn}: no listing read complete yet")
            try:
                chase_best(ep)
                dig(ep)
            except Exception as exc:
                jot(ep, f"looking before the first cart stopped: {type(exc).__name__}: {exc}")
            continue
        if ep.first_key is None and not ready:
            sure = [k for k in order if firm_on_request(ep, k) and ep.check_marks.get(k) in ("Y", "?")]
            if sure:
                best = min(sure, key=lambda k: (not holds_every_need(ep, k), "Y?".index(ep.check_marks[k]), order.index(k)))
                if best != order[0]:
                    jot(ep, f"the first cart takes {best}: plain on the request and not read missing anything")
                    order = [best] + [k for k in order if k != best]
        if (first_cart and open_keys and not ep.first_grace and (confidence(ep, order[0]) < Belief.even or not holds_every_need(ep, order[0]))
                and turns_remaining(ep) > Turns.kept + Turns.grace + 10 and not short_of_time(ep)):
            ep.first_grace = Turns.grace
            jot(ep, f"the first cart waits {Turns.grace} turns at turn {ep.turn}: the best listing in hand reads loosely")
            try:
                dig(ep)
            except Exception as exc:
                jot(ep, f"looking before the first cart stopped: {type(exc).__name__}: {exc}")
            continue
        if none_fit and picked is None and not ep.check_dug and hunt_turns(ep) > Turns.kept + 2 and not short_of_time(ep):
            ep.check_dug = True
            jot(ep, "the final check found no complete candidate: one more wide look before choosing")
            if not sweep_shelf(ep, force=True) and fresh_directions(ep, "none of the candidates meets every requirement the shopper's words set"):
                browse(ep, rounds=3, enough=1)
            continue
        if not open_keys and ep.near_reads < 2 and hunt_turns(ep) > Turns.kept + 1 and not short_of_time(ep):
            opens = pages_to_read(ep, ep.per_turn * Turns.batch, allowance=len(ep.pages) + ep.per_turn * Turns.batch)[: ep.per_turn]
            if opens:
                ep.near_reads += 1
                jot(ep, f"nothing fits: {len(opens)} readings of unopened rows before a near miss is ordered")
                send_turn(ep, opens)
                take_lines_quiet(ep)
                settle_verdicts(ep)
                continue
        if ep.late_reads < 2 and hunt_turns(ep) > Turns.kept + 1 and not short_of_time(ep):
            rows = rows_for_weak(ep, order[0])
            if rows:
                ep.late_reads += 1
                jot(ep, f"rows naming a value the choice half states: {len(rows)} readings before the order")
                send_turn(ep, rows)
                take_lines_quiet(ep)
                settle_verdicts(ep)
                continue
        if ep.first_key is not None and not ep.beyond_read and hunt_turns(ep) > Turns.kept + 1 and not short_of_time(ep):
            ep.beyond_read = True
            rows = rows_beyond(ep)
            if rows:
                jot(ep, f"rows stating a figure beyond the best fitting one: {len(rows)} readings before the order")
                send_turn(ep, rows)
                take_lines_quiet(ep)
                settle_verdicts(ep)
                continue
        if first_cart and not open_keys and not rescue and ep.near_words:
            lead = max(order, key=lambda k: near_named(ep, k))
            if near_named(ep, lead) > near_named(ep, order[0]):
                jot(ep, f"the first cart takes {lead}: its page names a neighbouring word for a need no listing meets")
                order = [lead] + [k for k in order if k != lead]
        stale = [k for k in order[:3] if k not in ep.cart and int(stock_of(ep, k).turn or 0) <= ep.first_turn]
        if ep.first_key is not None and order[0] in stale and can(ep, "inspect_stock") and turns_remaining(ep) > 4:
            send_turn(ep, [act("inspect_stock", product_id=k[0], sku=k[1]) for k in stale])
            if take_lines(ep)[0]:
                settle_verdicts(ep)
                continue
            gone = [k for k in stale if not for_sale(ep, k)]
            ep.dropped_keys.update(gone)
            if order[0] in gone:
                jot(ep, f"read again before the next cart: {len(gone)} of {len(stale)} leading listings are sold out or over the limit now")
                continue
        if ep.first_key is not None and open_keys:
            order = held_when_plainer(ep, order)
            order = plainer_alternative(ep, order)
        choice = order[0]
        commits += 1
        was_fit = fits_now(ep, choice)
        title = str(page_of(ep, choice).get("title") or "")[:50]
        fitting = f"{len(ranked_keys(ep))}: " + "; ".join(f"{str(page_of(ep, k).get('title') or '')[:28]}|{variant_entry(ep, k).get('options')}|{[level_of(ep, k, r) for r in ep.needs]}|{verdict_of(ep, k).get('by')}" for k in ranked_keys(ep)[:4])
        jot(ep, f"commit {commits}: {choice} {title!r} fits={fits_now(ep, choice)} turn={ep.turn} pages={len(ep.pages)} fitting: {fitting}")
        group = []
        if choice not in ep.cart:
            group.append(act("add_to_cart", product_id=choice[0], sku=choice[1]))
        if can(ep, "inspect_stock"):
            group.append(act("inspect_stock", product_id=choice[0], sku=choice[1]))
        if ep.first_key in ep.cart and ep.first_key != choice and can(ep, "remove_from_cart"):
            group.append(act("remove_from_cart", product_id=ep.first_key[0], sku=ep.first_key[1]))
            ep.cart.remove(ep.first_key)
        if ep.first_key is None and choice not in ep.cart and turns_remaining(ep) > Turns.kept:
            group += pages_to_read(ep, Turns.backup * Turns.batch)[: Turns.backup]
        send_turn(ep, group)
        if ep.first_key is None and choice in ep.cart:
            ep.first_key, ep.first_turn = choice, ep.turn
            ep.cart_needs = [(low(r.property), low(r.value)) for r in ep.needs]
            ep.cart_values = [low(r.value) for r in ep.needs]
        seen = stock_of(ep, choice)
        price = seen.price
        over_budget = ep.limit is not None and isinstance(price, float) and price > ep.limit + 1e-9
        changed, asks = take_lines(ep)
        if seen.in_stock is False or over_budget:
            ep.dropped_keys.add(choice)
            ep.lost_titles.add(title_low(ep, choice))
            ep.awaiting_reply = ""
            if turns_remaining(ep) > Turns.kept and not short_of_time(ep):
                replace_lost(ep, choice, wide=not any(firmly_stated(ep, k) for k in ranked_keys(ep) if k not in ep.dropped_keys))
            left = [k for k in ranked_keys(ep) if k not in ep.dropped_keys]
            if len([k for k in left if firmly_stated(ep, k)]) < 2 and turns_remaining(ep) > Turns.kept and not short_of_time(ep):
                ep.kin_used.clear()
                queue_searches(ep, kin_searches(ep) + shelf_searches(ep, 6), first=True)
                browse(ep, rounds=3 if left else 5, enough=2 if left else 1)
            hunt_again(ep)
            choice = None
            continue
        if changed:
            settle_verdicts(ep)
            try:
                learn_store_words(ep)
            except Exception as exc:
                jot(ep, f"store words stopped: {type(exc).__name__}: {exc}")
            if not fits_now(ep, choice):
                if choice_lost(ep, choice, was_fit):
                    ep.dropped_keys.add(choice)
                if turns_remaining(ep) > Turns.kept and not short_of_time(ep):
                    change_searches(ep)
                    fresh = take_searches(ep, ep.per_turn)
                    if fresh:
                        send_turn(ep, fresh)
                        take_lines_quiet(ep)
                    opens = pages_to_read(ep, ep.per_turn * Turns.batch, allowance=len(ep.pages) + 60)
                    if opens and not ep.closed:
                        send_turn(ep, opens[: ep.per_turn])
                        take_lines_quiet(ep)
                    settle_verdicts(ep)
                if not [k for k in ranked_keys(ep) if k not in ep.dropped_keys] and turns_remaining(ep) > Turns.kept and not short_of_time(ep):
                    replace_lost(ep, choice, wide=False)
                if not [k for k in ranked_keys(ep) if k not in ep.dropped_keys] and turns_remaining(ep) > Turns.kept and not short_of_time(ep):
                    browse(ep, rounds=4, enough=1)
                hunt_again(ep)
                choice = None
                continue
        if asks and ep.awaiting_reply:
            reply_with_owed(ep)
            more_changed, _ = take_lines(ep)
            if more_changed:
                continue
        if ep.turn > int(stock_of(ep, choice).turn or 0) and can(ep, "inspect_stock") and turns_remaining(ep) >= 3:
            send_turn(ep, [act("inspect_stock", product_id=choice[0], sku=choice[1])])
            late_change, _ = take_lines(ep)
            seen = stock_of(ep, choice)
            if seen.in_stock is False or (ep.limit is not None and isinstance(seen.price, float) and seen.price > ep.limit + 1e-9):
                ep.dropped_keys.add(choice)
                ep.lost_titles.add(title_low(ep, choice))
                choice = None
                continue
            if late_change:
                settle_verdicts(ep)
                if choice_lost(ep, choice, was_fit):
                    if was_fit or not buyable(ep, choice):
                        ep.dropped_keys.add(choice)
                    choice = None
                    continue
        if ep.owed and can(ep, "message") and turns_remaining(ep) >= 3:
            reply_owed(ep)
            if take_lines(ep)[0]:
                settle_verdicts(ep)
                if choice_lost(ep, choice, was_fit):
                    if was_fit or not buyable(ep, choice):
                        ep.dropped_keys.add(choice)
                    choice = None
                    continue
        if not ep.hunted_on and not choice_settled(ep) and turns_remaining(ep) > Turns.kept + 6 and not short_of_time(ep):
            ep.hunted_on = True
            jot(ep, f"looking on past the cart at turn {ep.turn}: the choice is not settled")
            hunt_again(ep)
            continue
        break
    if choice is None and not ep.closed and abstain_allowed(ep) and not [k for k in ranked_keys(ep) if k not in ep.dropped_keys]:
        over = over_limit_fits(ep)
        if over:
            choice = ep.nearest_named = over[0]
    if choice is None and ep.cart and not ep.closed:
        alive = [k for k in ep.cart if k not in ep.dropped_keys]
        choice = alive[-1] if alive else None
    if choice is None and not ep.closed:
        settle_verdicts(ep)
        nearest = nearest_key(ep)
        carts = nearest is not None and (not abstain_allowed(ep) or ep.first_key is not None or states_the_request(ep, nearest))
        if carts and nearest not in ep.cart and turns_remaining(ep) >= 2:
            send_turn(ep, [act("add_to_cart", product_id=nearest[0], sku=nearest[1])])
            take_lines_quiet(ep)
        if nearest is not None and (nearest in ep.cart or abstain_allowed(ep)):
            choice = nearest
    for _ in range(3):
        if choice is None or ep.closed or turns_remaining(ep) < 1:
            break
        if ep.owed and can(ep, "message") and turns_remaining(ep) >= 2:
            reply_owed(ep)
        if choice == ep.nearest_named:
            choice = refresh_nearest(ep, choice)
            if choice is None:
                break
        elif not past_order_time(ep):
            reopen_options(ep, choice)
        if ep.inbox:
            if take_lines(ep)[0]:
                settle_verdicts(ep)
                if choice == ep.nearest_named:
                    choice = refresh_nearest(ep, choice, read=False)
                    if choice is None:
                        break
                elif not fits_now(ep, choice):
                    ep.dropped_keys.add(choice)
                    choice = cart_next(ep) or choice
        observations = send_turn(ep, [order_call(ep, choice)])
        if ep.closed:
            break
        changed, asks = take_lines(ep)
        if asks and ep.awaiting_reply and turns_remaining(ep) >= 2:
            reply_with_owed(ep)
            changed = take_lines(ep)[0] or changed
        if changed and turns_remaining(ep) >= 3:
            settle_verdicts(ep)
            if choice == ep.nearest_named:
                choice = refresh_nearest(ep, choice, read=False)
            elif not fits_now(ep, choice):
                ep.dropped_keys.add(choice)
                choice = cart_next(ep) or choice
        if not observations:
            break
    return ep.transcript

def agent_main(problem_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    _SEEN.clear()
    ep = Episode(problem_data)
    try:
        return conduct(ep)
    except Exception as exc:
        ep.transcript.append({"role": "assistant", "content": f"agent error: {type(exc).__name__}: {exc}"})
        try:
            emergency_order(ep)
        except Exception as late:
            ep.transcript.append({"role": "assistant", "content": f"agent error at the last order: {type(late).__name__}: {late}"})
        return ep.transcript


__all__ = ["agent_main"]
