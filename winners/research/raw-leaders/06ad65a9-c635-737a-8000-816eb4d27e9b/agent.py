from __future__ import annotations

import json
import re
import threading
import unicodedata
from difflib import SequenceMatcher
from time import monotonic, sleep
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Set, Tuple

from src.agent.proxy_client import ProxyClient

Key = Tuple[str, str]


SEARCH = "search"
FILTER = "filter"
VIEW = "view"
COMPARE = "compare"
STOCK = "inspect_stock"
CART = "inspect_cart"
ADD = "add_to_cart"
REMOVE = "remove_from_cart"
MESSAGE = "message"
ORDER = "place_test_order"
CLOSING_TOOLS = (ADD, REMOVE, STOCK, CART, MESSAGE, ORDER)

VOTE_STOP = 170.0
LOOK_STOP = 180.0
FINAL_STOP = 220.0
MODEL_STOP = 225.0
ORDER_STOP = 230.0
STORE_STOP = 250.0
TALK_STOP = 262.0
SEND_STOP = 285.0
WRITER_WAIT = 25.0
RESEND_PAUSES = (4.0, 8.0, 16.0)
BUSY_CODES = (None, 429, 500, 502, 503, 504)
SEND_GAP = 2.0
BUSY_WAIT = 3.0
BUSY_TRIES = 3
STORE_TRIES = 5
GAP_WIDEN = 1.5
GAP_CAP = 6.0
CLEAN_RUN = 20
WRITERS_AT_ONCE = 2
CALLS_CAP = 16
TURNS_KEPT = 6
FIRST_CART_HELD_SHARE = 3

COMPARE_SIZE = 5
READ_CALLS = CALLS_CAP
PAGE_CAP = 400
PAGE_SPARE = 40
SEARCH_CAP = 160
QUERY_CHARS = 200
SEARCH_ROUNDS = 8
PLAN_TURNS = 2
STALE_SHARE = 0.25
STALE_TURNS = 2
BEYOND_READ_CAP = 20
OVER_OPENED = 1.6
SWEEP_ROUNDS = 3
SWEEP_MAKERS = 3
LOST_MAKERS = 6

NEEDED_WORDS = r"(?:(?:a|an|is|be|it|the)\s+)*(?:required|requirement|needed|necessary|essential|must|need|included|present|chosen|selected|provided)"
PURCHASE_TERMS = re.compile(r"categor|budget|price|\bstock|availab")
SALE_TERMS = re.compile(r"warrant|guarantee|^condition$|^model\b|\bseries$|seller|shipping")
CHANGE_WORD = re.compile(r"\b(?:instead|chang\w+|switch\w*|swap\w*|forget|no longer|rather than|replac\w+)\b")
JOINING_WORDS = r"\b(?:and|also|plus)\b"
RELATIVE_WORDS = r"(?:where|which|who|whom|whose|that|when)\b"
CLAUSE_GAP = 30
PLACEHOLDER_MAKERS = ("none", "no brand", "oem")

ASK_CAP = 11
ASK_PROPERTY_CAP = 12
ASK_SHELF_LABELS = 30
FIT_BASE = 3
SURE_REASONS = ("appearance", "quantity", "dimension", "power", "supply", "workload")
SURE_TRIES = 5
MEASURED_REASONS = ("dimension", "power", "supply", "workload")
ELSEWHERE_REASONS = ("decided", "told")
AFTER_USE_TRIES = 2
LOOSE_TRIES = 3
QUIET_STOP_ROUNDS = 2
ASK_PROPERTY = "What {} do you need?"
ASK_USE = "What will you use it for?"

FIRST_CART_TENTHS = 3
FIRST_CART_GRACE_TURNS = 3
NEAR_TURNS = 4
BACKUP_READS = 6
CART_KEEP = 0.75

FIRM = 1.0
SURE = 0.85
LIKELY = 0.5
UNSURE = 0.3
FAINT = 0.1
LISTED_SHORT = 0.6
LISTED_LONG = 0.5
OVER_NAMED = 1.35
FACT_ONLY_FIGURE = 0.6
CONVERT_SHARE = 0.002
ROUNDED_SHARE = 0.03
BETTER_ROUNDS = 6
BETTER_QUIET_ROUNDS = 2
FIGURE_CAP = 150
FINAL_CARDS = 9
FINAL_CAP = 6
FINAL_SPARE = 2
STORE_ENTRY_CAP = 40
STORE_WORDS_CAP = 10
RANGE_LEAD = r"(?<!\d-)(?<!\d~)(?<!\d\s-)(?<!\d\s~)(?<!\d-\s)(?<!\d\s-\s)"
FIGURE_PATTERN = r"(\d+(?:[.]\d+)?|\d{1,3},\d{1,2})"
FIGURE_WITH_UNIT = re.compile(r"(?<![0-9a-z.,])%s%s(?![\d,])\s?(\"|[a-z]+)(?![0-9a-z])(?!\s*-?\s*1(?![\w.]))" % (RANGE_LEAD, FIGURE_PATTERN))
FIGURE_ALONE = re.compile(r"\s*%s\s*" % FIGURE_PATTERN)

CHECK_CARDS = 18
CHECK_CAP = 120
UNITS_CAP = 3
UNIT_WORDS_SIZE = 80


class Engine:
    def __init__(self, model: str, settings: Dict[str, Any]) -> None:
        self.model, self.settings = model, dict(settings)


GLM = Engine("z-ai/glm-5.2", {"temperature": 0})
GLM_HOT = Engine("z-ai/glm-5.2", {"temperature": 0.7})
GLM_MID = Engine("z-ai/glm-5.2", {"temperature": 0.3})
LUNA = Engine("openai/gpt-6-luna", {})
GLM_FLASH = Engine("z-ai/glm-5.3-flash", {"temperature": 0, "reasoning": {"effort": "low"}})
GLM_DEEP = Engine("z-ai/glm-5.3-flash", {"temperature": 0, "reasoning": {"effort": "high"}})
GLM_CHECK = Engine("z-ai/glm-5.3", {"temperature": 0, "reasoning": {"effort": "low"}})
QWEN = Engine("qwen/qwen3.8-27b", {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0, "presence_penalty": 1.5, "repetition_penalty": 1.0,
                                   "tool_choice": "required"})
WRITERS = (GLM, GLM_HOT, QWEN)
FIRST_WRITERS = (GLM, GLM_MID)
VOTERS = (GLM, GLM)


class Text:
    memo: Dict[Any, Any] = {}

    @staticmethod
    def numeric(value: Any) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @staticmethod
    def shows_amount(words: Any, unit: Any = "") -> bool:
        said = " ".join(str(words or "").lower().replace("\\", "").split())
        if "=" in said:
            label, _, value = said.partition("=")
            ends = re.findall(r"[a-z]+", label)
            named = " ".join(str(unit or "").lower().split()).rstrip("s")
            if len(ends) >= 2 and (len(ends[-1]) <= 3 or (named and ends[-1].rstrip("s") == named)):
                return True
            return Text.shows_amount(value, unit)
        if re.search(r"\d[a-z]", said) or re.search(r"\d\s?(?:''|\"|”|″)", said):
            return True
        named = " ".join(str(unit or "").lower().split()).rstrip("s")
        for lead, after in re.findall(r"(\S?)\d+(?:[.,]\d+)?\s([a-z]+)", said):
            stuck = bool(lead) and (lead.isalpha() or lead == "-")
            if not stuck and (len(after) <= 4 or (named and (after.rstrip("s") == named or after.startswith(named) or named.startswith(after)))):
                return True
        return False

    @staticmethod
    def unit_elsewhere(words: Any, texts: Any, unit: Any = "") -> bool:
        named = " ".join(str(unit or "").lower().split()).rstrip("s")
        page = " ".join(Text.lowered(text) for text in texts)
        for number in set(re.findall(r"\d+(?:[.,]\d+)?", Text.lowered(words))):
            for after in re.findall(r"(?<![\d.,])" + re.escape(number) + r"(?![\d])(\s?)([a-z]*)", page):
                if after[1] and (not after[0] or (named and (after[1].rstrip("s") == named or after[1].startswith(named)))):
                    return True
        return False

    @staticmethod
    def lowered(text: Any) -> str:
        raw = text if isinstance(text, str) else str(text or "")
        done = Text.memo.get(("lowered", raw))
        if done is None:
            plain = re.sub(r"(?<=\d)\s?(?:''|″|”|\")(?=[\s,;:/)\]x×*-]|$)", '"', raw.lower())
            plain = re.sub(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d]|,\d)", lambda m: m.group(0).replace(",", ""), plain)
            done = Text.memo[("lowered", raw)] = " ".join(plain.split())
        return done

    @staticmethod
    def word_list(text: Any) -> List[str]:
        raw = text if isinstance(text, str) else str(text or "")
        done = Text.memo.get(("words", raw))
        if done is None:
            done = Text.memo[("words", raw)] = tuple(re.findall(r'\d+(?:\.\d+)?"|[a-z0-9]+(?:\.[0-9]+)?', Text.lowered(raw)))
        return list(done)

    @staticmethod
    def singular(word: str) -> str:
        done = Text.memo.get(("singular", word))
        if done is None:
            done = Text.memo[("singular", word)] = Text._singular(word)
        return done

    @staticmethod
    def _singular(word: str) -> str:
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

    @staticmethod
    def closed_up(text: Any) -> str:
        raw = text if isinstance(text, str) else str(text or "")
        done = Text.memo.get(("closed", raw))
        if done is None:
            done = Text.memo[("closed", raw)] = re.sub(r"(\d)\s+(?=[a-z]{1,4}\b)", r"\1", Text.lowered(raw))
        return done

    @staticmethod
    def same_word(one: str, other: str) -> bool:
        if one == other:
            return True
        short, long = sorted((one, other), key=len)
        if len(short) >= 4 and not short[0].isdigit() and long.startswith(short) and len(long) - len(short) <= 2:
            return True
        return (len(short) >= 7 and len(long) == len(short) + 1 and short.isalpha() and long[:2] == short[:2] and long[-1] == short[-1]
                and any(long[:i] + long[i + 1:] == short for i in range(2, len(long) - 1)))

    @staticmethod
    def stems(text: Any) -> Set[str]:
        raw = text if isinstance(text, str) else str(text or "")
        done = Text.memo.get(("stems", raw))
        if done is None:
            done = Text.memo[("stems", raw)] = frozenset(Text.singular(w) for w in Text.word_list(Text.closed_up(raw)))
        return set(done)

    @staticmethod
    def label_key(text: Any) -> str:
        raw = str(text)
        done = Text.memo.get(("label", raw))
        if done is None:
            done = Text.memo[("label", raw)] = " ".join(Text.singular(w) for w in Text.word_list(raw.replace("&", " and ")) if w != "and")
        return done

    @staticmethod
    def label_spelling(text: Any) -> str:
        return " ".join(Text.word_list(Text.lowered(text).replace("&", " and ")))

    @staticmethod
    def money(value: Any) -> Optional[float]:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if number > 0 else None

    @staticmethod
    def content_words(text: str) -> Set[str]:
        return {Text.singular(w) for w in Text.word_list(text) if len(w) >= 4} - {"that", "what", "with", "this", "from", "have", "them", "they", "their"}

    @staticmethod
    def plain_quotes(text: Any) -> str:
        return Text.lowered(text).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')

    @staticmethod
    def one_letter_apart(one: str, two: str) -> bool:
        if one == two or min(len(one), len(two)) < 4 or abs(len(one) - len(two)) > 1 or " " in one + two:
            return False
        if len(one) == len(two):
            return sum(a != b for a, b in zip(one, two)) == 1
        short, long_ = sorted((one, two), key=len)
        return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))

    @staticmethod
    def shortened(form: str, value: str) -> bool:
        form, value = Text.lowered(form).strip(), Text.lowered(value).strip()
        if re.search(r"\d", form) or " " in form or len(form) > len(value) - 2:
            return False
        letters = iter(value)
        return all(c in letters for c in form)

    @staticmethod
    def word_set(query: str) -> FrozenSet[Any]:
        return frozenset(Text.singular(w) for w in Text.word_list(query))

    @staticmethod
    def name_words(text: Any) -> Set[str]:
        raw = str(text)
        done = Text.memo.get(("names", raw))
        if done is None:
            words = {Text.singular(w) for w in Text.word_list(raw.replace("_", " "))} - {"of"}
            done = Text.memo[("names", raw)] = frozenset("color" if w == "colour" else w for w in words)
        return set(done)

    @staticmethod
    def entries(text: Any) -> List[str]:
        raw = text if isinstance(text, str) else str(text or "")
        done = Text.memo.get(("entries", raw))
        if done is None:
            parts = (" ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(part))) for part in re.split(r"[,;/|]+", Text.lowered(raw)))
            done = Text.memo[("entries", raw)] = tuple(part for part in parts if part)
        return list(done)

    @staticmethod
    def other_words(tokens: Set[str]) -> Set[str]:
        return {w for w in tokens if re.fullmatch(r"[a-z]{3,}", w) and not re.fullmatch(r"x*[sml]|x+l", w)}

    @staticmethod
    def same_unit(one: str, other: str) -> bool:
        done = Text.memo.get(("same unit", one, other))
        if done is None:
            done = Text.memo[("same unit", one, other)] = Text._same_unit(one, other)
        return done

    @staticmethod
    def _same_unit(one: str, other: str) -> bool:
        unit = Text.unit_word
        a, b = sorted((unit(Text.lowered(one)), unit(Text.lowered(other))), key=len)
        if not a or a[0] != b[0] or len(b) <= 3 or (len(a) == 1 and len(b) > 4):
            return bool(a) and a == b
        rest = iter(b)
        return all(letter in rest for letter in a)

    @staticmethod
    def unit_word(word: str) -> str:
        done = Text.memo.get(("unit", word))
        if done is None:
            done = Text.memo[("unit", word)] = word[:-1] if len(word) == 3 and word.endswith("s") else Text.singular(word)
        return done

    @staticmethod
    def says_value(line: str, value: str) -> bool:
        figures = re.findall(r"\d+(?:\.\d+)?", str(value).replace(",", ""))
        if figures:
            said = {float(m) for m in re.findall(r"\d+(?:\.\d+)?", str(line).replace(",", ""))}
            return all(float(f) in said for f in figures)
        said_words = Text.stems(line) | set(Text.word_list(Text.lowered(line)))
        words = [w for w in Text.word_list(Text.lowered(value)) if len(w) >= 3]
        return not words or any(w in said_words or Text.stems(w) & said_words for w in words)

    @staticmethod
    def says_amount(text: str, amount: float) -> bool:
        figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", str(text).replace(",", ""))]
        return any(abs(figure - amount) < 0.005 for figure in figures)

    @staticmethod
    def spoken(name: str) -> str:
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

    @staticmethod
    def label_name(label: Any, entries: Any = ()) -> str:
        words = Text.word_list(str(label).replace("_", " "))
        if len(words) >= 3 and words[:2] == ["type", "of"]:
            words = words[2:] + ["type"]
        units = {m.group(1) for entry in entries for m in re.finditer(r"\d(?:\.\d+)?\s?([a-z]+)\b", Text.lowered(entry))}
        while len(words) >= 2 and (len(words[-1]) <= 2 or words[-1] in units):
            words = words[:-1]
        return " ".join(Text.spoken(word) for word in words)

    @staticmethod
    def same_amount(value: str, form: Any) -> bool:
        def figures(text: Any) -> List[Tuple[float, str]]:
            return [(float(m.group(1)), Text.unit_word(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", Text.lowered(text))]
        wanted, found = figures(value), figures(form)
        if not wanted:
            return True
        for number, name in found:
            if not any(number == n and Text.same_unit(name, u) for n, u in wanted):
                return False
        return True

    @staticmethod
    def count_name(name: str) -> str:
        words = Text.word_list(name)
        if len(words) not in (3, 4) or words[:2] not in (["number", "of"], ["how", "many"]):
            return name
        return " ".join(words[2:-1] + [Text.spoken(words[-1])]) + " count"


class Clock:
    def __init__(self, spread: float) -> None:
        self.started = monotonic()
        self.marks: List[float] = []
        self.spread = spread
        self.gap = SEND_GAP
        self.last_start: Optional[float] = None
        self.clean_run = 0
        self.talking = 0
        self.lock = threading.Condition()

    def now(self) -> float:
        return monotonic() - self.started

    def pace(self) -> float:
        marks = self.marks[-4:]
        if len(marks) < 2:
            return 6.0
        return max(2.0, min(30.0, (marks[-1] - marks[0]) / (len(marks) - 1)))

    def late(self) -> bool:
        return self.now() + 2 * self.pace() > LOOK_STOP

    def overdue(self) -> bool:
        return self.now() > ORDER_STOP

    def space(self, store: bool = False) -> None:
        with self.lock:
            while store and self.talking and self.now() < TALK_STOP:
                self.lock.wait(TALK_STOP - self.now())
            at = monotonic()
            start = at if self.last_start is None else max(at, self.last_start + self.gap)
            if store and self.gap > SEND_GAP:
                start += self.gap
            self.last_start = start
            if not store:
                self.talking += 1
        if start > at:
            sleep(start - at)

    def talked(self) -> None:
        with self.lock:
            self.talking -= 1
            self.lock.notify_all()

    def clean(self) -> None:
        with self.lock:
            self.clean_run += 1
            if self.clean_run >= CLEAN_RUN:
                self.gap = SEND_GAP

    def rate_pause(self, k: int) -> float:
        return BUSY_WAIT * 2 ** k * (1 + self.spread)

    def refused(self) -> None:
        with self.lock:
            self.gap = min(GAP_CAP, self.gap * GAP_WIDEN)
            self.clean_run = 0

    def back_off(self, k: int) -> None:
        self.refused()
        sleep(self.rate_pause(k))


def posted(client: ProxyClient, path: str, body: Dict[str, Any]) -> Tuple[Any, Any]:
    verbose = getattr(client, "post_verbose", None)
    if not callable(verbose):
        return client.post(path, json_data=body), None
    result = verbose(path, json_data=body)
    return getattr(result, "data", None), getattr(result, "error", None)


class Schema:
    @staticmethod
    def fields(properties: Dict[str, Any], required: List[str]) -> Dict[str, Any]:
        return {"type": "object", "properties": properties, "required": required}

    @staticmethod
    def strings(description: str) -> Dict[str, Any]:
        return {"type": "array", "items": {"type": "string"}, "description": description}


class ModelSeat:
    def __init__(self, name: str, purpose: str, instructions: str, schema: Dict[str, Any], max_tokens: int, engines: Tuple[Engine, ...]) -> None:
        self.name, self.purpose, self.instructions, self.schema = name, purpose, instructions, schema
        self.max_tokens, self.engines = max_tokens, engines

    def tool(self) -> Dict[str, Any]:
        return {"type": "function", "function": {"name": self.name, "description": self.purpose, "parameters": self.schema}}


class Part:
    def wire(self, clock: Clock, session: StoreSession, catalog: Catalog, desk: ModelDesk, order: Order, reader: Reader, planner: SearchPlanner,
             interviewer: Interviewer, matcher: Matcher, sieve: Sieve, judge: Judge, episode: Episode) -> None:
        self.clock, self.session, self.catalog, self.desk, self.order, self.reader = clock, session, catalog, desk, order, reader
        self.planner, self.interviewer, self.matcher, self.sieve, self.judge, self.episode = planner, interviewer, matcher, sieve, judge, episode


class ModelDesk(Part):
    client = ProxyClient(timeout=45, max_retries=1)
    writer_clients = [ProxyClient(timeout=int(WRITER_WAIT), max_retries=1) for _ in WRITERS]

    def __init__(self) -> None:
        self.writers = list(WRITERS)
        self.rounds = 0
        self.stragglers: List[threading.Thread] = []
        self.rate_refused = False
        self.writer_slot = threading.Semaphore(WRITERS_AT_ONCE - 1)

    def out_of_time(self) -> bool:
        return self.clock.now() > MODEL_STOP

    def can_think(self) -> bool:
        return not self.out_of_time()

    def ask(self, seat: ModelSeat, text: str, second: bool = False) -> Optional[Dict[str, Any]]:
        for engine in seat.engines[1:] if second else seat.engines:
            if self.out_of_time() or TALK_STOP - self.clock.now() < 8:
                return None
            parsed = self.ask_engine(engine, seat, text)
            if parsed is not None:
                return parsed
            if self.rate_refused:
                return None
        return None

    def stick(self, body: Dict[str, Any]) -> None:
        key = str(self.session.binding.get("session_id") or "")
        if key:
            body["session_id"] = key

    def ask_engine(self, engine: Engine, seat: ModelSeat, text: str) -> Optional[Dict[str, Any]]:
        self.rate_refused = False
        if self.out_of_time() or TALK_STOP - self.clock.now() < 8:
            return None
        body = {"model": engine.model, "max_tokens": seat.max_tokens, "messages": self.messages(seat, text),
                "tools": [seat.tool()], "tool_choice": {"type": "function", "function": {"name": seat.name}}}
        body.update(engine.settings)
        body.setdefault("reasoning", {"enabled": False})
        self.stick(body)
        reply, _, self.rate_refused = self.reply_to(ModelDesk.client, body, 45.0)
        if not isinstance(reply, dict):
            return None
        parsed = self.answer_in(reply, seat.name)
        return parsed

    @staticmethod
    def messages(seat: ModelSeat, text: str) -> List[Dict[str, Any]]:
        return [{"role": "system", "content": seat.instructions}, {"role": "user", "content": text}]

    def reply_to(self, client: ProxyClient, body: Dict[str, Any], longest: float) -> Tuple[Any, Any, bool]:
        refusals = 0
        while True:
            self.clock.space()
            try:
                client.timeout = int(max(1.0, min(longest, TALK_STOP - self.clock.now())))
                reply, error = posted(client, "/inference/chat/completions", body)
            finally:
                self.clock.talked()
            if isinstance(reply, dict) or (error or {}).get("status") != 429:
                self.clock.clean()
                return reply, error, False
            if refusals >= BUSY_TRIES or TALK_STOP - self.clock.now() <= self.clock.rate_pause(refusals) + 20:
                self.clock.refused()
                return reply, error, True
            self.clock.back_off(refusals)
            refusals += 1

    def ask_agreed(self, seat: ModelSeat, text: str, key: Callable[[Dict[str, Any]], Any],
                   merge: Optional[Callable[[List[Dict[str, Any]]], Optional[Dict[str, Any]]]] = None) -> Optional[Dict[str, Any]]:
        first = self.ask(seat, text)
        if first is None or not VOTERS or self.clock.now() > VOTE_STOP:
            return first
        readings = [first]
        marks = [key(first)]
        for voter in VOTERS:
            if self.clock.now() > VOTE_STOP or not self.can_think():
                break
            try:
                more = self.ask_engine(voter, seat, text)
            except Exception as exc:
                self.session.note(f"{seat.name}: a vote failed: {type(exc).__name__}")
                break
            if more is None and self.rate_refused:
                break
            if more is None:
                continue
            readings.append(more)
            marks.append(key(more))
            if marks[-1] == marks[0]:
                return first
            twin = next((i for i in range(1, len(marks) - 1) if marks[i] == marks[-1]), None)
            if twin is not None:
                self.session.note(f"{seat.name}: two later readings agree against the first")
                return readings[twin]
        if merge is None or len(readings) < 3:
            return first
        try:
            merged = merge(readings)
        except Exception as exc:
            self.session.note(f"{seat.name}: putting the readings together failed: {type(exc).__name__}")
            merged = None
        if merged is None:
            return first
        self.session.note(f"{seat.name}: all {len(readings)} readings differ; taken field by field")
        return merged

    def ask_all(self, seat: ModelSeat, text: str) -> List[Dict[str, Any]]:
        writers = [FIRST_WRITERS[self.rounds % len(FIRST_WRITERS)]] + self.writers[1:]
        self.rounds += 1
        answers: List[Optional[Dict[str, Any]]] = [None] * len(writers)
        self.stragglers = [thread for thread in self.stragglers if thread.is_alive()]
        until = min(self.clock.now() + WRITER_WAIT + 3.0, TALK_STOP)

        def helper(i: int) -> None:
            if not self.writer_slot.acquire(timeout=max(0.0, until - self.clock.now())):
                return
            try:
                answers[i] = self.write(writers[i], ModelDesk.writer_clients[i], seat, text)
            finally:
                self.writer_slot.release()

        threads: List[threading.Thread] = []
        unthreaded: List[int] = []
        helpers = [] if self.stragglers else list(range(1, len(writers)))
        for i in helpers:
            try:
                thread = threading.Thread(target=helper, args=(i,), daemon=True)
                thread.start()
                threads.append(thread)
            except RuntimeError:
                unthreaded.append(i)
        answers[0] = self.write(writers[0], ModelDesk.writer_clients[0], seat, text)
        for i in unthreaded:
            if self.can_think():
                answers[i] = self.write(writers[i], ModelDesk.writer_clients[i], seat, text)
        for thread in threads:
            thread.join(max(0.5, until - self.clock.now()))
        self.stragglers = [thread for thread in threads if thread.is_alive()]
        got = [answer for answer in answers if isinstance(answer, dict)]
        if got:
            return got
        single = self.ask(seat, text, second=True)
        return [single] if isinstance(single, dict) else []

    def write(self, engine: Engine, client: ProxyClient, seat: ModelSeat, text: str) -> Optional[Dict[str, Any]]:
        if self.out_of_time() or TALK_STOP - self.clock.now() < 8:
            return None
        body = {"max_tokens": seat.max_tokens, "messages": self.messages(seat, text), "tools": [seat.tool()],
                "tool_choice": {"type": "function", "function": {"name": seat.name}}, "reasoning": {"enabled": False},
                "model": engine.model, **engine.settings}
        self.stick(body)
        try:
            reply, _, _ = self.reply_to(client, body, WRITER_WAIT)
        except Exception:
            return None
        if not isinstance(reply, dict):
            return None
        parsed = self.answer_in(reply, seat.name)
        return parsed

    @staticmethod
    def closed_prefix(raw: str) -> Optional[Dict[str, Any]]:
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

    @staticmethod
    def answer_in(reply: Dict[str, Any], name: str) -> Optional[Dict[str, Any]]:
        try:
            message = reply["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            return None
        for call in message.get("tool_calls") or []:
            raw = (call.get("function") or {}).get("arguments")
            try:
                parsed = json.loads(raw) if isinstance(raw, str) else raw
            except (TypeError, ValueError):
                parsed = ModelDesk.closed_prefix(raw) if isinstance(raw, str) else None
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

    @staticmethod
    def listed_fields(answer: Optional[Dict[str, Any]]) -> Dict[str, Any]:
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


class StoreSession(Part):
    client = ProxyClient(timeout=90, max_retries=1)

    def __init__(self, problem: Dict[str, Any]) -> None:
        environment = problem["environment"]
        self.binding = dict(environment["binding"])
        policy = environment["policy_view"]
        self.query = str(policy.get("query") or "")
        self.tools = {t["function"]["name"]: t["function"] for t in policy.get("tools") or [] if isinstance(t, dict) and "function" in t}
        self.turn_limit = int(policy.get("max_steps") or 20)
        self.group_size = max(1, min(CALLS_CAP, int(policy.get("max_calls_per_turn") or 1)))
        self.task = str(problem.get("problem_id") or problem.get("id") or "task")
        self.turn = 0
        self.over = False
        self.dialogue: List[Dict[str, Any]] = []

    @staticmethod
    def spread_of(binding: Dict[str, Any]) -> float:
        digits = re.sub(r"[^0-9a-f]", "", str(binding.get("session_id") or "").lower())[-2:]
        return int(digits, 16) / 256.0 if digits else 0.5

    @staticmethod
    def call(name: str, **args: Any) -> Dict[str, Any]:
        return {"name": name, "args": {k: v for k, v in args.items() if v is not None}}

    @staticmethod
    def plain_digits(text: Any) -> str:
        out = str(text or "")
        if all(c.isascii() or not c.isdigit() for c in out):
            return out
        return "".join(str(unicodedata.digit(c, "")) if c.isdigit() and not c.isascii() else c for c in out)

    @staticmethod
    def message(text: str) -> Dict[str, Any]:
        return StoreSession.call(MESSAGE, content=StoreSession.plain_digits(text)[:400])

    def turns_left(self) -> int:
        return self.turn_limit - self.turn

    def asking_room(self) -> int:
        held = 0 if self.catalog.cart or self.episode.stand_in is not None else self.turn_limit // FIRST_CART_HELD_SHARE
        return self.turns_left() - held

    def looking_room(self) -> int:
        episode = self.episode
        if not self.catalog.cart and episode.stand_in is None and not episode.nothing_fits:
            first_cart_by = max(6, self.turn_limit * FIRST_CART_TENTHS // 10) + episode.first_grace
            return min(self.asking_room(), first_cart_by + TURNS_KEPT - self.turn)
        return self.turns_left()

    def has(self, tool: str) -> bool:
        return tool in self.tools

    def note(self, text: str) -> None:
        self.dialogue.append({"role": "assistant", "content": f"note: {text}"})

    def send(self, actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        actions = [a for a in actions if self.has(a["name"])][: self.group_size]
        if self.clock.now() > STORE_STOP:
            actions = [a for a in actions if a["name"] in CLOSING_TOOLS]
        if not actions or self.over or self.turns_left() <= 0:
            return []
        self.clock.marks.append(monotonic())
        self.turn += 1
        group = f"{self.task}-turn-{self.turn}"
        envelope = {**self.binding, "call_id": group, "idempotency_key": group, "turn": self.turn,
                    "calls": [{"call_id": f"{group}-{i}", "action": {"name": a["name"], "args": a["args"]}} for i, a in enumerate(actions, start=1)]}
        result = self.post(envelope)
        taken = isinstance(result, dict) and isinstance(result.get("calls"), list)
        self.dialogue.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": result if taken else None})
        if not taken:
            self.over = True
            return []
        catalog = self.catalog
        observations = []
        known = {key[0] for key in catalog.rows}
        shown = 0
        for action, call in zip(actions, result["calls"]):
            step = call.get("observation") if isinstance(call, dict) else None
            step = step if isinstance(step, dict) else {}
            observation = step.get("observation") if isinstance(step.get("observation"), dict) else {}
            if step.get("done") is True:
                self.over = True
            catalog.learn(action, observation)
            observations.append(observation)
            if action["name"] in (SEARCH, FILTER):
                shown += len(observation.get("results") or [])
        if any(a["name"] in (SEARCH, FILTER) for a in actions):
            catalog.fresh_log.append((len({key[0] for key in catalog.rows} - known), shown))
        said = result.get("user_message")
        if isinstance(said, dict) and str(said.get("content") or "").strip():
            catalog.heard.append(str(said["content"]).strip())
        return observations

    def post(self, envelope: Dict[str, Any]) -> Any:
        pauses = list(RESEND_PAUSES)
        refusals = 0
        while True:
            self.clock.space(store=True)
            StoreSession.client.timeout = int(max(10.0, min(90.0, SEND_STOP - self.clock.now())))
            result, error = posted(StoreSession.client, "/environment/call", envelope)
            if isinstance(result, dict) and isinstance(result.get("calls"), list):
                self.clock.clean()
                return result
            status = (error or {}).get("status")
            if status == 429:
                if refusals >= STORE_TRIES or SEND_STOP - self.clock.now() < self.clock.rate_pause(refusals) + 20.0:
                    self.clock.refused()
                    return result
                self.clock.back_off(refusals)
                refusals += 1
                continue
            self.clock.clean()
            if not pauses or status not in BUSY_CODES or SEND_STOP - self.clock.now() < pauses[0] + 20.0:
                return result
            sleep(pauses.pop(0))


class Catalog(Part):
    def __init__(self) -> None:
        self.rows: Dict[Key, Dict[str, Any]] = {}
        self.row_order: List[Key] = []
        self.found_by: Dict[str, Set[str]] = {}
        self.shown_at: Dict[Key, int] = {}
        self.shelf: Dict[Key, str] = {}
        self.pages: Dict[str, Dict[str, Any]] = {}
        self.page_writes = 0
        self.stock: Dict[Key, Dict[str, Any]] = {}
        self.cart: List[Key] = []
        self.heard: List[str] = []
        self.fresh_log: List[Tuple[int, int]] = []
        self.shelved_cache: Tuple[Any, ...] = ((), False)
        self.shelf_cache: Tuple[int, str] = (-1, "")
        self.shelf_spoken = ""

    def note_stock(self, product_id: Any, sku: Any, price: Any, in_stock: Any) -> None:
        if product_id is None or sku is None:
            return
        entry = self.stock.setdefault((str(product_id), str(sku)), {})
        entry["turn"] = self.session.turn
        if Text.numeric(price):
            entry["price"] = float(price)
            entry.setdefault("first", float(price))
        if isinstance(in_stock, bool):
            entry["in_stock"] = in_stock

    def learn(self, action: Dict[str, Any], observation: Dict[str, Any]) -> None:
        name = action["name"]
        if name in (SEARCH, FILTER):
            query = Text.lowered(action["args"].get("query")) if name == SEARCH else ""
            for row in observation.get("results") or []:
                if isinstance(row, dict) and row.get("product_id") and row.get("sku"):
                    key = (str(row["product_id"]), str(row["sku"]))
                    if query:
                        self.found_by.setdefault(key[0], set()).add(query)
                    if key not in self.rows:
                        self.rows[key] = row
                        self.row_order.append(key)
                        self.shown_at[key] = self.session.turn
                    if name == FILTER and action["args"].get("category"):
                        self.shelf.setdefault(key, str(action["args"]["category"]))
                    self.note_stock(key[0], key[1], row.get("price"), row.get("in_stock"))
        elif name in (VIEW, COMPARE):
            for page in ([observation] if name == VIEW else observation.get("compared") or []):
                if isinstance(page, dict) and page.get("product_id"):
                    self.pages[str(page["product_id"])] = page
                    self.page_writes += 1
                    for variant in page.get("variants") or []:
                        if isinstance(variant, dict):
                            self.note_stock(page["product_id"], variant.get("sku"), variant.get("price"), variant.get("in_stock"))
        elif name == STOCK:
            self.note_stock(observation.get("product_id"), observation.get("sku"), observation.get("price"), observation.get("in_stock"))
        elif name == ADD:
            added = observation.get("added") if isinstance(observation.get("added"), dict) else None
            if added:
                key = (str(added.get("product_id")), str(added.get("sku")))
                if key not in self.cart:
                    self.cart.append(key)
                self.note_stock(key[0], key[1], added.get("price"), added.get("in_stock"))

    def named_shelf(self) -> str:
        pages = self.pages
        if self.shelf_cache[0] == len(pages):
            return self.shelf_cache[1]
        order = self.order
        request = f" {Text.label_key(order.request)} "
        line = f" {Text.label_key(order.limit_line)} " if order.limit_line else ""
        ends = []
        for page in pages.values():
            path = [str(label) for label in page.get("category_path") or []]
            if path and Text.label_key(path[-1]):
                ends.append(path[-1])
        in_request = [label for label in ends if f" {Text.label_key(label)} " in request]
        in_line = [label for label in ends if line and f" {Text.label_key(label)} " in line]
        seen = {label: in_request.count(label) for label in in_request}
        told = {label: in_line.count(label) for label in in_line}
        own = {Text.label_key(order.category), Text.label_key(order.item)} - {""}
        best = max(seen, key=lambda label: (len(Text.label_key(label).split()), Text.label_key(label) in own, seen[label]), default="")
        self.shelf_spoken = ""
        if told:
            written = " %s " % Text.label_spelling(order.limit_line)
            spelled = [label for label in told if " %s " % Text.label_spelling(label) in written]
            best = max(spelled or list(told), key=lambda label: (len(Text.label_key(label).split()), told[label]))
            if spelled:
                self.shelf_spoken = best
        self.shelf_cache = (len(pages), best)
        return best

    def in_category(self, page: Dict[str, Any]) -> bool:
        named = self.named_shelf()
        path = [str(label) for label in page.get("category_path") or []]
        if not named:
            wanted = {Text.label_key(self.order.category), Text.label_key(self.order.item)} - {""}
            return bool(wanted & {Text.label_key(label) for label in path})
        if Text.label_spelling(named) in {Text.label_spelling(label) for label in path}:
            return True
        return named != self.shelf_spoken and bool(path) and Text.label_key(path[-1]) == Text.label_key(named)

    def shelved_pages(self) -> List[Dict[str, Any]]:
        pages = list(self.pages.values())
        return [page for page in pages if self.in_category(page)] or pages

    def any_shelved(self) -> bool:
        stamp = (self.page_writes, self.named_shelf(), self.order.category, self.order.item)
        if self.shelved_cache[0] != stamp:
            self.shelved_cache = (stamp, any(self.in_category(p) for p in self.pages.values()))
        return self.shelved_cache[1]

    def page(self, key: Key) -> Dict[str, Any]:
        return self.pages.get(key[0]) or {}

    def variant_of(self, key: Key) -> Dict[str, Any]:
        return next((v for v in self.page(key).get("variants") or [] if str(v.get("sku")) == key[1]), {})

    def title(self, key: Key) -> str:
        return Text.lowered(self.page(key).get("title"))

    def options(self, key: Key) -> Any:
        return self.variant_of(key).get("options")

    def seen(self, key: Key) -> Dict[str, Any]:
        return self.stock.get(key) or {}

    def price(self, key: Key) -> Any:
        return self.seen(key).get("price")


class Order(Part):
    def __init__(self, request: str) -> None:
        self.request = request
        self.tied_uses: List[str] = []
        self.proof_detail = ""
        self.item = ""
        self.category = ""
        self.requirements: List[Dict[str, Any]] = []
        self.budget: Optional[float] = None
        self.brand = ""
        self.listed: List[Key] = []
        self.priority = ""
        self.limit_line = ""
        self.pair_fallback = ""
        self.pair_chosen = False
        self.told_to_ask = False
        self.pair_question = ""
        self.wishes: List[str] = []
        self.pair_brand = ""
        self.brand_picked = False
        self.leaning_brand = ""
        self.set_aside: List[Dict[str, Any]] = []
        self.changed_at = 0
        self.unanswered: List[str] = []
        self.purposes: List[str] = []
        self.invited = False
        self.new_by_line: Dict[str, List[str]] = {}
        self.budget_lines: Set[str] = set()
        self.replaced: Dict[str, str] = {}
        self.opening: List[Dict[str, Any]] = []
        self.opening_budget: Optional[float] = None
        self.moved_on = False
        self.must_open = 0
        self.took_back: Set[str] = set()
        self.cart_needs = []
        self.gone_by_line = {}
        self.cart_values: List[str] = []

    @staticmethod
    def requirement(raw: Dict[str, Any]) -> Dict[str, Any]:
        def texts(name: str) -> List[str]:
            given = raw.get(name)
            if not isinstance(given, list):
                return []
            return [word for word in (str(w).strip() for w in given) if word][:6]
        value = re.sub(r"(\d)\s*(?:\"|”|″|'')", r'\1"', str(raw.get("value") or "").strip())
        value = re.sub(r"(\d)-([a-z])", r"\1 \2", value)
        name = Text.lowered(raw.get("property"))
        if re.fullmatch(r"\d+(?:\.\d+)?", value) and re.fullmatch(r"[a-z]{1,3}", name.strip()):
            value = f"{value} {name.strip()}"
        worded = not re.search(r"\d", value)
        written, alike = texts("written"), texts("alike")
        if worded and not re.search(r"colou?r", name):
            parts = [part.strip() for part in re.split(r"\s+(?:and|&)\s+", value) if part.strip()]
            if len(parts) >= 2 and all(len(Text.word_list(part)) <= 3 for part in parts):
                known = {Text.closed_up(x) for x in alike}
                alike += [part for part in parts if Text.closed_up(part) not in known]
        spelt = [w for w in alike if Text.one_letter_apart(Text.lowered(w), Text.lowered(value))]
        known = {Text.closed_up(x) for x in written}
        written += [w for w in spelt if Text.closed_up(w) not in known]
        return {"filed": worded and not re.search(r"colou?r|material", name), "property": str(raw.get("property") or "").strip(),
                "value": value, "written": written, "alike": [w for w in alike if w not in spelt]}

    def state_text(self) -> str:
        lines = [f"Request: {self.request}", f"Item: {self.item}",
                 "Requirements: " + ("; ".join(f"{r['property']} = {r['value']}" for r in self.requirements) or "(none)"),
                 f"Budget: {self.budget if self.budget is not None else 'none'}"]
        if self.changed_at:
            lines.insert(1, "The shopper has changed some of this since: where the request and the lines below differ, only the "
                            "requirements and the budget below hold now.")
        if self.priority:
            lines.append(f"Priority between fitting items: {self.priority}")
        return "\n".join(lines)

    def holds_now(self, said: str) -> Tuple[List[Dict[str, Any]], bool]:
        lines = [line for line in list(self.new_by_line) + list(self.budget_lines) if line and line in said]
        values = {Text.lowered(v) for line in lines for v in self.new_by_line.get(line, [])}
        return [r for r in self.requirements if Text.lowered(r["value"]) in values], any(line in self.budget_lines for line in lines)

    def is_wish(self, value: str) -> bool:
        words = {Text.singular(w) for w in Text.word_list(value)}
        return bool(words) and any(words <= {Text.singular(w) for w in Text.word_list(wish)} for wish in self.wishes)


ASK_PAIR = "Which matters more to you: {} or {}?"
ORDER_FIELDS = Schema.fields({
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
    "queries": Schema.strings("Exactly six short catalogue searches (two to five words) that could return the item: the item words with the required values, with a synonym or another spelling of a value where one exists."),
    "priority_queries": Schema.strings("When a priority is given: up to four more searches that reach the listings standing best by it; otherwise empty."),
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

BRIEF_ORDER = """You are the order writer of a shopping assistant. A shopper has written one request for one item in an online store. You turn the request into the order record the assistant shops by, and fill the plan tool from the request's own words. The shopper trusts the assistant only if the item ordered meets every one of their requirements, and one requirement read wrongly, or left out, loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The request, word for word.

WHAT YOU RETURN
A filled plan tool, holding the item, the requirements, the budget, the brand, the priority, the doubted pair, the purposes, the invitation, look_at, backed_by, the properties still open and the searches.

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

SEAT_ORDER = ModelSeat('plan', "The shopper's request, written down for shopping.", BRIEF_ORDER, ORDER_FIELDS, 2048, (GLM, GLM, LUNA))

MESSAGE_FIELDS = Schema.fields({
    "adds": {"type": "array", "description": "Each requirement of the item the line states that was not known before.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "The property's name as the shopper said it, with every word of that name (the material of one part is named with the part)."},
            "value": {"type": "string", "description": "The value alone, as the shopper said it: an amount with its unit; never the property's own name, and never a word that only says it is needed."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "The same value written another way: the other spellings of the word (another country's spelling; joined, hyphenated or spaced); for an amount, the same amount in the other units and notations sellers use for this measure, converted exactly (with the decimals the conversion gives: a rounded figure is another amount), a whole number first when the conversion gives one. Empty when there is none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Other words sellers use for the same value: a plain synonym, a technical or trade word, an abbreviation, or a narrower kind that is still the value (a specific kind of the wanted material or type); never a part of it, a wider kind, or something that only goes with it. Empty when there is none."},
            "keeps_earlier": {"type": "boolean", "description": "True when the line adds this value on top of the value already required for the same property, so that both must hold; false when it puts this value in place of an earlier one, or the property had none."}},
        "required": ["property", "value", "written", "alike", "keeps_earlier"]}},
    "drops": Schema.strings("Properties whose earlier requirement the line withdraws or puts another value in place of; never a property whose earlier value the line keeps beside a new one."),
    "budget": {"type": "number", "description": "A new spending limit the line states; 0 when it states none."},
    "priority": {"type": "string", "description": "What the line says matters most between fitting items; empty when nothing."},
    "asks": {"type": "boolean", "description": "True when the line asks the assistant something or expects an answer."},
    "about": {"type": "string", "description": "Only when the assistant had just asked about several properties and the line gives a value: the one of them that value belongs to, copied exactly as the assistant named it. Empty when it belongs to none of them or nothing was asked."},
    "about_change": {"type": "boolean", "description": "True when the line only reacts to the stock or the price of the chosen item having changed."},
    "queries": Schema.strings("Up to six short catalogue searches that use what the line added (try a synonym or another spelling of the value too); empty when it added nothing."),
}, ["adds", "drops", "budget", "asks", "queries"])

BRIEF_MESSAGE = """You keep the order record for a shopping assistant while a shopper is being served. The record below lists what the shopper wants at this moment, and the shopper has just sent a new line. Work out how this line edits the record and report exactly that edit in the hear tool. The order succeeds only when the item meets every requirement the shopper holds: a requirement misread, or one taken off the list while the shopper still holds it, makes the order fail. Go only by what the words actually say, and add nothing they leave unsaid: no assumptions, guesses or filled-in gaps.

INPUT
The shopper's request; the item; the requirements in force, as property = value; the budget; the priority between fitting items; at times the question the assistant has just put; last, the new line.

OUTPUT
The hear tool. Its fields describe the edit: adds (requirements to put on the list) and drops (properties to take off it), then budget, priority, asks, about, about_change and queries.

PART 1 - THE EDIT. Treat the line as edits to the list in force. Take its sentences one after another; where two sentences speak of the same property, the later one wins. One line can carry several edits: make every one of them. For each value the line gives, first look it up on the list in force, then choose its edit:
 ADD - the line gives a value that is missing from the list: put it in adds and drop nothing.
  - An answer: the assistant asked, and the line supplies a value. That value is a requirement to add. An answer takes nothing off the list unless it uses taking-back words such as instead, no longer, forget, change, switch, replace.
  - An addition: the item must also have or be something more.
  - When the property already has a required value and the line wants this value as well (a second or further value), set keeps_earlier true: both values then hold.
 REPLACE - the line puts a new value where an earlier one stood, with words such as instead of, forget, no longer, switch, change, replace, rather than. Make both halves together: the new value goes in adds under the property it belongs to, and that property goes in drops. Whenever the line names the new value, a drop comes with its add. The added requirement takes the line's own words for the property; when the record calls that property by another name, drops carries the record's name.
 REMOVE - a value is taken back and nothing takes its place: drops only.
 NO EDIT - the line only confirms, thanks, tells the assistant to carry on, or repeats what is already known (the budget limit, the item's category in the store, or a value the list in force already holds). Then adds and drops stay empty. When such a line closes with a question that asks to have the item or a value confirmed, set asks true; the list still stays unchanged.

PART 2 - LINES THAT LOOK LIKE ONE EDIT BUT ARE ANOTHER. Check each against the list in force.
 - A new spending limit: the line names a new budget, and it often says again what the shopper still needs. A value the list already holds, said again, is NO EDIT. A value the line says STILL holds is kept: it goes into no drops and replaces nothing, whatever else the line says. If an earlier line has already put another value in its place, the line is simply out of date and edits nothing at all. A line that names a limit and then asks something also sets asks true.
 - A value the line presents as needed that is NOT on the list in force is new, even when it is phrased as something that still holds, as a reminder, as a question or as a request to confirm: ADD it as an addition, and set asks true when the line wants that value confirmed. Copy it exactly as the shopper typed it and treat it as a real value even when it is brief, a code, or a term you do not recognise.
 - A choice between two wishes: the assistant had asked which of two wishes matters more. ADD the chosen wish as a requirement and drop nothing (the assistant puts the other wish aside itself). This holds even when the record seems to list that wish already: a doubted wish stays aside until the shopper chooses, so the chosen one is always new. A chosen maker goes in under the property brand. An answer that keeps both wishes adds both; an answer that names neither and gives some other detail adds that detail.
 - Stock or price: the line reacts to the chosen item selling out or changing price. Set about_change true; it adds nothing unless it also states a requirement.

PART 3 - SPLITTING A REQUIREMENT. A requirement pairs one property of the item with the value it must have. Sentences give the two parts in either order and in many shapes, so go by the grammar of each sentence rather than the order of its words:
 - Something said to be of a certain type or kind: the type or kind, with all its words, is the property, and the thing said to be of it is the value (in that direction only).
 - Something said to be included, present, contained or required: the value is that thing itself. Words such as included, present, required, essential or needed stay out of the value. The words that say what kind of thing it is (often right before it) form the property.
 - The item, or a named part of it, said to have or include a value: the property is the item's or the part's own name for the kind of thing included (or the part's name) rather than a bare word such as includes.
 - The value standing before or after the property's name, linked by a word such as as, for or of: the value is what the item must be or have, and the property says what kind of detail it is.

PART 4 - THE PROPERTY. Use the shopper's full name for the property and keep every word of it: the line's words for a kind, a part or a measure, together with its 'type' or 'material' when the line says so. Where the line names the property more fully, keep that fuller name rather than one general word (type, kind, size, style, fit, feature, includes), and keep the line's name rather than one you make up. When the line gives only the value, name the property by what the value is: a colour word is a colour, what a thing is made of is its material, an amount is the measure its unit tells. The property leaves out the value's own words.

PART 5 - THE VALUE. The value alone, in as few words as possible: leave out verbs (must be, has to be, needs, include, contain, come in), articles, any word of the property's own name, and any reason for wanting it. Keep every word that names the value, even a word it shares with the item's name (a kind word followed by the item word names one kind of the item: keep both words). An amount keeps its number and its unit as the shopper wrote them; when the line gives only a number for a property already required with a unit, give the value that unit.

PART 6 - written AND alike.
- written: the same value as sellers also write it. For a word: its spelling in another country, and the word joined, hyphenated or spaced. For an amount: the same amount in every other unit or notation that sellers of this kind of item use for that measure, converted exactly and keeping the decimals the conversion gives (a rounded figure is a different amount); when the conversion gives a whole number, that form comes first; a standard figure also by its short name or by its full figures.
- alike: other words sellers use for that same value: a plain synonym, a technical or trade word, an abbreviation, or a narrower kind that is still the value (a specific kind of the wanted material, type or style). Only the value itself qualifies: a part of it, a wider kind, a neighbouring value or something that merely goes with it does not.
- Leave either list empty when there is nothing for it.

PART 7 - OUTSIDE adds. Being in stock, available or ready; the budget; the store's category; why the shopper is buying or whom the item is for. These stay out of adds.

PART 8 - drops. List only the properties whose earlier value the line itself takes back or replaces, named the way the record names them. A property stays on the list when the line does not speak of it, or when the line is about something else.

PART 9 - THE REMAINING FIELDS.
- budget: a new spending limit that the line itself states; 0 when it states none. A price the line mentions for an item, or a change in some price, is not a budget.
- priority: what the line says matters most between fitting items; empty when it says nothing about that.
- asks: true when the line puts a question to the assistant or asks to have something confirmed; false for a remark that needs no answer.
- about: only when the assistant had just asked about several properties and the line gives a value: the one of them that value belongs to, copied as the assistant named it.
- about_change: true when the line reacts to the stock or the price of the chosen item having changed.
- queries: searches of two to five words that put the item's words together with each value just added; empty when nothing was added."""

SEAT_MESSAGE = ModelSeat('hear', "What the shopper's new line changes.", BRIEF_MESSAGE, MESSAGE_FIELDS, 2048, (GLM, GLM, LUNA))


class Reader(Part):
    def __init__(self) -> None:
        self.pending_line = ""
        self.reply_sent: Optional[Tuple[int, str]] = None
        self.reply_repeats = 0

    @staticmethod
    def plan_key(answer: Dict[str, Any]) -> Any:
        answer = answer or {}
        requirements = frozenset((Text.lowered(r.get("property")), Text.closed_up(r.get("value"))) for r in answer.get("requirements") or []
                                 if isinstance(r, dict) and str(r.get("value") or "").strip())
        return (Text.lowered(answer.get("item")), requirements, Text.money(answer.get("budget")), Text.lowered(answer.get("brand")),
                frozenset(Text.content_words(str(answer.get("priority") or ""))), frozenset(Text.lowered(w) for w in answer.get("doubted_pair") or [] if str(w).strip()),
                Text.lowered(answer.get("category")), len([p for p in answer.get("purposes") or [] if str(p).strip()]))

    def read_request(self) -> str:
        request = self.order.request
        text = f"The shopper's request:\n{request}"
        plan = self.desk.ask_agreed(SEAT_ORDER, text, Reader.plan_key) or {}
        if not [r for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]:
            again = self.desk.ask(SEAT_ORDER, text, second=True) or {}
            if again.get("requirements"):
                plan = {**plan, **{k: v for k, v in again.items() if v}} if plan else again
        self.order.item = str(plan.get("item") or "").strip()
        self.order.category = str(plan.get("category") or "").strip()
        if self.order.category and not set(Text.word_list(self.order.category)) <= set(Text.word_list(request)):
            self.order.category = ""
        read = [Order.requirement(r) for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]
        self.order.requirements = [dict(r, stated=True) for r in read if not PURCHASE_TERMS.search(Text.lowered(f"{r['property']} {r['value']}"))]
        given = self.buying_reasons(plan)
        uses = [Text.lowered(use) for use in given]
        self.set_uses_apart(request, uses)
        self.order.budget = Text.money(plan.get("budget"))
        if self.order.budget is None:
            amounts = [float(m.replace(",", "")) for m in re.findall(r"(\d[\d,]*\.\d{2})", request)]
            self.order.budget = max(amounts) if amounts else None
        if self.order.budget is not None:
            self.order.requirements = [r for r in self.order.requirements if not Text.says_amount(r["value"], self.order.budget)]
        self.order.brand = str(plan.get("brand") or "").strip()
        self.order.listed = [(m.group(1), m.group(2)) for m in re.finditer(r"(\d{6,})::([\w-]+)", request)]
        self.order.priority = Reader.grounded_priority(plan.get("priority"), request)
        if self.order.priority:
            most = Text.name_words(self.order.priority)
            self.order.requirements = [r for r in self.order.requirements if re.search(r"\d", r["value"])
                                       or not (Text.name_words(r["value"]) - {"the", "a", "an"} <= most and Text.name_words(r["property"]) & most)]
        self.planner.add_queries(self.planner.value_queries() + list(plan.get("queries") or []))
        if self.order.priority:
            self.planner.add_queries([q for q in plan.get("priority_queries") or [] if isinstance(q, str)][:4])
        pair = [" ".join(str(w).split()) for w in plan.get("doubted_pair") or [] if str(w).strip()][:2]
        purposes = (given + self.order.tied_uses)[:3]
        self.session.note(f"plan item={self.order.item!r} requirements={self.order.requirements} budget={self.order.budget} pair={pair} "
                          f"purposes={purposes} priority={self.order.priority!r} invitation={plan.get('invitation')!r} "
                          f"open={plan.get('open_properties')}")
        if not self.planner.queries:
            self.planner.add_queries([" ".join(Text.word_list(request)[:5])])
        purposes = [p for i, p in enumerate(purposes) if not any(i != j and self.within(p, q) and (not self.within(q, p) or j < i)
                                                                for j, q in enumerate(purposes))]
        self.order.purposes = purposes
        try:
            self.order.must_open = max(0, min(8, int(plan.get("look_at") or 0)))
        except (TypeError, ValueError):
            self.order.must_open = 0
        backed = " ".join(str(plan.get("backed_by") or "").split())[:60]
        if Text.content_words(backed) and Text.content_words(backed) <= Text.content_words(request) | Text.stems(request):
            self.order.proof_detail = backed

        asks_me = r"\b(?:ask|check|confirm|consult|tell)\b[^.?!]{0,24}\bme\b|\blet me know\b|\bif that\b|\bjust say\b"
        hangs = r"\b(?:if|whether|should)\s+(?:that|this|it)\b"
        self.order.told_to_ask = False
        for a, b in Reader.sentence_spans(request):
            pieces = re.split(hangs, Text.plain_quotes(request[a:b]))
            if len(pieces) > 1 and re.search(asks_me, " ".join(pieces)):
                self.order.told_to_ask = True
                break
        quoted = " ".join(str(plan.get("invitation") or "").split()).strip(" .\"'")
        asking = [w for w in Text.word_list(Text.lowered(quoted)) if len(w) >= 4]
        purpose_words = [u for p in purposes for u in Text.word_list(Text.lowered(p))]
        of_a_purpose = sum(any(Reader.same_start(w, u) or w == u for u in purpose_words) for w in asking)
        apart = (not PURCHASE_TERMS.search(Text.lowered(quoted)) and of_a_purpose * 2 < max(1, len(asking))
                 and len(quoted.split()) >= 2 and Text.plain_quotes(quoted) in Text.plain_quotes(request)
                 and Text.lowered(quoted.split()[0]) not in ("who", "whom", "whose", "which", "that")
                 and not any(self.within(quoted, p) or self.within(p, quoted) for p in purposes))
        from_invitation = ""
        if (apart and len(purposes) < 2 and not re.search(asks_me, Text.plain_quotes(quoted))
                and not any(Text.content_words(w) and Text.content_words(w) <= Text.content_words(quoted) for w in pair)):
            from_invitation = Reader.use_from(quoted.split())
            if from_invitation:
                purposes = purposes + [from_invitation]
                self.order.purposes = purposes
                apart = False
        if len(purposes) < 2:
            purposes = purposes + self.purposes_missed(request, purposes, pair)[: 2 - len(purposes)]
        makers = [" ".join(w.split()[:-1]) for w in pair if Text.word_list(w)[-1:] == ["brand"] and len(Text.word_list(w)) >= 2]
        read_uses = purposes
        purposes = self.order.purposes = self.reasons_apart(request, purposes, [], makers)
        self.order.invited = apart and not purposes
        self.interviewer.needs_expected = max(1, min(2, len(purposes)))
        self.interviewer.plain_pending = self.order.told_to_ask
        self.interviewer.queue_properties(["colour"] + [w for w in plan.get("open_properties") or [] if isinstance(w, str)])
        self.interviewer.to_ask.sort(key=lambda name: not re.search(r"colou?r", name))
        if len(pair) == 2 and self.pair_spoken(pair, request) and len(" ".join(pair).split()) <= 16 and not self.mistaken_pair(pair, read_uses, request):
            return self.set_pair_aside(pair, request, makers, from_invitation)
        self.lean_to_maker(makers, request)
        if self.order.invited or not self.interviewer.to_ask:
            return ASK_USE
        return ""

    def lean_to_maker(self, makers: List[str], request: str) -> None:
        maker = Sieve.maker_words(makers[0]) if len(makers) == 1 and not self.order.brand else []
        if maker and set(maker) <= set(Text.word_list(request)):
            self.order.leaning_brand = " ".join(maker)
            self.session.note(f"the request leans to the maker {self.order.leaning_brand!r}")

    def set_pair_aside(self, pair: List[str], request: str, makers: List[str], from_invitation: str) -> str:
        wished = Text.lowered(" ".join(pair))
        self.order.set_aside = [r for r in self.order.requirements if Text.lowered(r["value"]) in wished]
        self.order.requirements = [r for r in self.order.requirements if Text.lowered(r["value"]) not in wished]
        self.order.pair_fallback = ASK_USE
        if self.order.brand and set(Text.word_list(self.order.brand)) <= set(Text.word_list(wished)):
            self.order.pair_brand, self.order.brand = self.order.brand, ""
        self.order.wishes = list(pair)
        reasons = self.reasons_apart(request, self.order.purposes, pair, makers)
        if reasons != self.order.purposes:
            self.order.purposes = reasons
            self.interviewer.needs_expected = max(1, min(2, len(reasons)))
        if not self.order.pair_brand:
            maker = next((w for w in pair if Text.word_list(w)[-1:] == ["brand"] and len(w.split()) >= 2), "")
            self.order.pair_brand = " ".join(maker.split()[:-1]).strip(" ,.")
        self.order.pair_question = ASK_PAIR.format(*pair)
        if from_invitation in self.order.purposes:
            self.order.purposes = [use for use in self.order.purposes if use != from_invitation]
            self.interviewer.needs_expected = max(1, min(2, len(self.order.purposes)))
            self.session.note(f"the doubt beside the pair is no purpose: {from_invitation!r}")
        return self.order.pair_question

    def pair_spoken(self, pair: List[str], request: str) -> bool:
        said = set(Text.word_list(request))
        capitals = {w.lower() for w in re.findall(r"\b[A-Z][A-Z0-9]+\b", request)}

        def stands_in(wish: str) -> bool:
            words = [x for x in Text.word_list(wish) if x not in ("the", "a", "an", "of", "as", "its", "it", "to", "be", "with")]
            heard = [x for x in words if x in said]
            return bool(words) and len(heard) * 2 >= len(words) and any(len(x) >= 3 or x[0].isdigit() or x in capitals for x in heard)

        def holds_a_value(wish: str) -> bool:
            return any(Text.lowered(r["value"]) in Text.lowered(wish) and Text.says_value(request, r["value"]) for r in self.order.requirements)
        return all(stands_in(wish) or holds_a_value(wish) for wish in pair)

    def set_uses_apart(self, request: str, uses: List[str]) -> None:
        whole = Text.lowered(" ".join(request.split()))
        rest = whole
        for use in uses:
            rest = rest.replace(use, " ")
        use_words = [u for use in uses for u in Text.word_list(use)]
        rest_words = Text.word_list(rest)
        leads = [Text.word_list(use)[0] for use in uses if Text.word_list(use)]
        purpose_words = [Text.content_words(use) for use in uses]

        def akin(word: str, others: List[str]) -> bool:
            return any(word == other or Reader.same_start(word, other) for other in others)

        def only_the_use(value: str) -> bool:
            words = [w for w in Text.word_list(Text.lowered(value)) if len(w) >= 4]
            if not words or re.search(r"\d", value) or rest == whole:
                return False
            return all(akin(w, use_words) for w in words) and not any(akin(w, rest_words) for w in words)

        def leads_a_use(value: str) -> bool:
            words = Text.word_list(Text.lowered(value))
            if len(words) != 1 or len(words[0]) < 4 or re.search(r"\d", value):
                return False
            return any(lead.endswith("ing") and (words[0] == lead or Reader.same_start(words[0], lead)) for lead in leads)

        def in_a_purpose(value: str) -> bool:
            terms = Text.content_words(value)
            return not re.search(r"\d", value) and len(terms) >= 2 and any(terms <= words for words in purpose_words if words)
        self.order.requirements = [r for r in self.order.requirements
                                   if not (only_the_use(r["value"]) or leads_a_use(r["value"]) or in_a_purpose(r["value"]))]
        self.order.tied_uses = []
        for r in list(self.order.requirements):
            if len(r["value"].split()) >= 3 and re.search(r"\b(?:i|me|my|we|our|us)\b", Text.lowered(r["value"])):
                self.order.requirements.remove(r)
                self.order.tied_uses.append(r["value"])
        for r in list(self.order.requirements):
            use = self.beside_a_purpose(request, r, uses)
            if use:
                self.order.requirements.remove(r)
                self.order.tied_uses.append(use)

    @staticmethod
    def same_start(one: str, two: str) -> bool:
        shared = next((i for i, (x, y) in enumerate(zip(one, two)) if x != y), min(len(one), len(two)))
        return shared >= 5 and shared * 10 >= 7 * min(len(one), len(two))

    @staticmethod
    def use_from(words: List[str]) -> str:
        start = next((i for i, w in enumerate(words) if Text.lowered(w) in ("a", "an", "the", "my", "our")
                      or (Text.lowered(w).endswith("ing") and len(w) > 5)), len(words))
        return " ".join(words[start:]) if len(words) - start >= 3 else ""

    @staticmethod
    def request_sentences(request: Any) -> List[str]:
        return re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("’", "'").split()))

    def buying_reasons(self, plan: Dict[str, Any]) -> List[str]:
        wishes = [" ".join(str(w).split()) for w in plan.get("doubted_pair") or [] if str(w).strip()]
        wishes = wishes[:2] if len(wishes) >= 2 else []
        values = [r["value"] for r in self.order.requirements if len(Text.word_list(r["value"])) <= 2 and not re.search(r"\d", r["value"])]
        kept: List[str] = []
        gone: List[str] = []
        for use in (" ".join(str(entry).split()) for entry in plan.get("purposes") or []):
            if not use:
                continue
            value_again = any(Reader.says_again(use, v) and len(Text.word_list(use)) - len(Text.word_list(v)) <= 1 for v in values)
            wish_part = any(Reader.says_again(use, w) and not Reader.says_again(w, use) for w in wishes)
            (gone if value_again or wish_part else kept).append(use)
        if gone:
            self.session.note(f"purposes that only say a value again: {gone}")
        return kept

    @staticmethod
    def says_again(use: str, value: str) -> bool:
        words = Text.word_list(Text.lowered(use))
        telling = [Text.singular(w) for w in words if len(w) >= 4] or [Text.singular(w) for w in words if len(w) >= 3]
        return bool(telling) and set(telling) <= {Text.singular(w) for w in Text.word_list(Text.lowered(value))}

    def beside_a_purpose(self, request: str, requirement: Dict[str, Any], uses: List[str]) -> str:
        words = [w for w in Text.word_list(Text.lowered(requirement["value"])) if len(w) >= 4]
        if not words or re.search(r"\d", requirement["value"]) or not uses:
            return ""
        named = {Text.singular(w) for w in Text.word_list(self.order.item) if len(w) >= 3}
        found = ""
        for sentence in Reader.request_sentences(request):
            said = Text.word_list(sentence)
            if not all(w in said for w in words):
                continue
            if (re.search(r"\d", sentence) or {Text.singular(w) for w in said} & named
                    or not any(len(Text.content_words(use) & Text.content_words(sentence)) >= 2 for use in uses)):
                return ""
            for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*", sentence):
                if not all(w in Text.word_list(clause) for w in words):
                    continue
                tokens = clause.strip(" .!").split()
                start = next((i for i, w in enumerate(tokens) if Text.lowered(w).endswith("ing") and len(w) > 5), None)
                position = next((i for i, w in enumerate(tokens) if words[0] in Text.lowered(w)), None)
                if start is None or position is None or start >= position:
                    return ""
                found = " ".join(tokens[start:])
        return found

    def purposes_missed(self, request: str, purposes: List[str], pair: List[str]) -> List[str]:
        known = [Text.content_words(p) for p in purposes]
        taken = [Text.content_words(r["value"]) for r in self.order.requirements] + [Text.content_words(w) for w in pair]
        priority = Text.content_words(self.order.priority)
        named = (Text.content_words(self.order.item) | Text.content_words(self.order.category)
                 | {Text.singular(w) for w in Text.word_list(self.order.item) if len(w) >= 3})
        found: List[str] = []

        def keep(use: str) -> None:
            found.append(use)
            known.append(Text.content_words(use))
        for sentence in Reader.request_sentences(request):
            lead = re.match(r"(?:since|because|as)\s+(?:i'm|i am|we're|we are)\s+([^,]{8,80}),", Text.lowered(sentence))
            if lead and Text.lowered(lead.group(1)).split()[0].endswith("ing"):
                use = lead.group(1).strip()
                terms = Text.content_words(use)
                if terms and not terms & named and not any(len(k & terms) >= 2 for k in known) and not any(t and t <= terms for t in taken):
                    keep(use)
            if re.search(r"\d", sentence) or sentence.rstrip().endswith("?"):
                continue
            for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*|\s+[—–-]{1,2}\s+", sentence):
                said = Text.content_words(clause)
                if (PURCHASE_TERMS.search(Text.lowered(clause)) or any(len(k & said) >= 2 or (k and k <= said) for k in known)
                        or any(t and t <= said for t in taken) or len(priority & said) >= 2
                        or re.search(r"\b(?:ask|check|confirm|justify|order|choose|pick|select|find)\b", Text.lowered(clause))):
                    continue
                use = Reader.linked_use(clause, named)
                if use is None:
                    doing = re.match(r"\s*(?:i'm|i am|we're|we are)\s+(?=[a-z]{3,}ing\b)", clause, re.I)
                    use = clause[doing.end():].strip(" .!") if doing else ""
                    if len(use.split()) < 4 or Text.content_words(use) & named:
                        continue
                if not any(Reader.within(use, other) for other in found):
                    keep(use)
        if found:
            self.session.note(f"purposes the request gives besides: {found}")
        return found

    @staticmethod
    def linked_use(clause: str, named: Set[str]) -> Optional[str]:
        for link in re.finditer(r"\b(?:for|match(?:es|ing)?|follow(?:s|ing)?|correspond(?:s|ing)?|based on|goal is|purpose is|reason is"
                                r"|use is|meant|intended)\b", Text.lowered(clause)):
            use = Reader.use_from(clause[link.end():].strip(" .!").split())
            if use and not Text.content_words(use) & named:
                return use
        return None

    @staticmethod
    def grounded_priority(priority: Any, source: str) -> str:
        text = " ".join(str(priority or "").split())
        words, have = Text.content_words(text), Text.content_words(source)
        if not words:
            return ""
        if re.search(r"\b(cheap|price|cost|expensive|afford)", Text.lowered(text)):
            return text if words <= have else ""
        return text if words & have else ""

    @staticmethod
    def within(inner: str, outer: str) -> bool:
        words = Text.content_words(inner)
        return bool(words) and words <= Text.content_words(outer)

    def reasons_apart(self, request: str, purposes: List[str], wishes: List[str], makers: List[str]) -> List[str]:
        text = Text.plain_quotes(request)
        sentences = Reader.sentence_spans(text)

        def sentence_of(place: Tuple[int, int]) -> str:
            return next((text[a:b] for a, b in sentences if a <= place[0] < b), "")

        def names_in(sentence: str, phrase: str, whole: bool) -> bool:
            words = [w for w in Text.word_list(Text.closed_up(phrase)) if w not in ("the", "a", "an")]
            core = words if whole or len(words) < 2 else words[:-1]
            said = Text.stems(sentence)
            return bool(core) and all(Text.singular(w) in said for w in core)

        placed: List[Tuple[int, str, Optional[Tuple[int, int]]]] = []
        for index, use in enumerate(purposes):
            place = Reader.phrase_span(text, Text.plain_quotes(use))
            sentence = sentence_of(place) if place is not None else ""
            if sentence and ((len(wishes) == 2 and all(names_in(sentence, w, False) for w in wishes))
                             or any(m and names_in(sentence, m, True) for m in makers)):
                self.session.note(f"dropped purpose {use!r}: its sentence states the wishes or names the maker")
                continue
            placed.append((index, use, place))
        groups: List[List[Tuple[int, str, Optional[Tuple[int, int]]]]] = []
        for entry in sorted((e for e in placed if e[2] is not None), key=lambda e: e[2][0]):
            span = (min(e[2][0] for e in groups[-1]), max(e[2][1] for e in groups[-1])) if groups else None
            if span is not None and Reader.in_one_clause(text, span, entry[2]):
                groups[-1].append(entry)
            else:
                groups.append([entry])
        groups += [[e] for e in placed if e[2] is None]
        groups.sort(key=lambda group: min(e[0] for e in group))
        reasons: List[str] = []
        for group in groups:
            if len(group) == 1:
                reasons.append(group[0][1])
                continue
            reasons.append(text[min(e[2][0] for e in group):max(e[2][1] for e in group)].strip(" ,;:"))
            self.session.note(f"one clause, one reason: {[e[1] for e in group]} -> {reasons[-1]!r}")
        return reasons

    @staticmethod
    def sentence_spans(text: str) -> List[Tuple[int, int]]:
        ends = [m.end() for m in re.finditer(r"[.!?]+(?=\s|$)", text)]
        return [(a, b) for a, b in zip([0] + ends, ends + [len(text)]) if text[a:b].strip()]

    @staticmethod
    def share_a_root(one: str, two: str) -> bool:
        return one == two or Text.singular(one) == Text.singular(two) or Reader.same_start(one, two)

    @staticmethod
    def phrase_span(text: str, phrase: str) -> Optional[Tuple[int, int]]:
        spots = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"[a-z0-9]+", text)]
        words = re.findall(r"[a-z0-9]+", phrase)

        def run_at(i: int, j: int) -> int:
            room = min(len(spots) - i, len(words) - j)
            return next((n for n in range(room) if not Reader.share_a_root(spots[i + n][2], words[j + n])), room)
        run, at = max(((run_at(i, j), i) for i in range(len(spots)) for j in range(len(words))), key=lambda found: found[0], default=(0, 0))
        if not words or run < max(min(2, len(words)), -(-3 * len(words) // 5)):
            return None
        return spots[at][0], spots[at + run - 1][1]

    @staticmethod
    def in_one_clause(text: str, first: Tuple[int, int], second: Tuple[int, int]) -> bool:
        if second[0] <= first[1]:
            return True
        between = text[first[1]:second[0]]
        if len(between) > CLAUSE_GAP or re.search(r"[.!?](?=\s|$)|;|\s[—–-]{1,2}\s", between) or re.search(JOINING_WORDS, between):
            return False
        commas = [first[1] + i + 1 for i, mark in enumerate(between) if mark == ","]
        return all(re.match(r"\s*" + RELATIVE_WORDS, text[at:]) for at in commas)

    def mistaken_pair(self, pair: List[str], purposes: List[str], request: str) -> bool:
        wish_words = [Text.content_words(w) for w in pair]
        named = Text.content_words(self.order.item) | Text.content_words(self.order.category)
        if all(words and words <= named for words in wish_words):
            return True
        cores = [[Text.singular(x) for x in (words[:-1] if len(words) > 1 else words)] for words in map(Text.word_list, pair)]
        heard = [Text.stems(part) | {Text.singular(x) for x in Text.word_list(part)}
                 for part in (request[a:b] for a, b in Reader.sentence_spans(request))]
        if not any(all(core and 2 * len([x for x in core if x in said]) >= len(core) for core in cores) for said in heard):
            return True
        priority = Text.content_words(self.order.priority)
        return any(len(words & priority) >= 2 or any(words & Text.content_words(p) for p in purposes) for words in wish_words)

    def wish_add(self, wish: str) -> Dict[str, Any]:
        words = Text.word_list(wish)
        if len(words) >= 2 and words[-1] == "brand":
            return {"property": "brand", "value": " ".join(wish.split()[:-1]).strip(" ,.")}
        for r in self.order.set_aside:
            if Text.lowered(r["value"]) in Text.lowered(wish):
                return {"property": r["property"], "value": r["value"], "written": list(r.get("written") or []), "alike": list(r.get("alike") or [])}
        return {"property": "requirement", "value": wish}

    def hear(self) -> Tuple[bool, bool]:
        changed = asks = False
        while self.catalog.heard:
            line = self.catalog.heard.pop(0)
            parts = [part.strip() for part in line.split("\n") if part.strip()]
            if len(parts) > 1:
                self.catalog.heard[:0] = parts
                continue
            changed, wants = self.take_line(line, changed)
            asks = asks or wants
        return changed, asks

    def hear_quietly(self) -> None:
        if self.catalog.heard:
            self.hear()

    def reading(self, line: str, said: str) -> Dict[str, Any]:
        waiting = self.interviewer.awaiting_answer
        if waiting and self.restates_budget(line):
            if line != self.order.limit_line:
                self.order.limit_line, self.catalog.shelf_cache = line, (-1, "")
            return self.desk.listed_fields(None)
        heard = self.desk.listed_fields(self.desk.ask(SEAT_MESSAGE, said))
        if self.episode.stand_in is not None and not waiting:
            if not any(heard.get(k) for k in ("adds", "drops", "budget", "priority", "about_change")):
                heard = self.second_reading(said, line) or heard
            heard = dict(heard, adds=[Reader.name_without_value(add) for add in heard.get("adds") or []])
        if (waiting and self.interviewer.pair_pending and self.order.wishes and not self.takes_wish(heard)
                and sum(1 for wish in self.order.wishes if Text.content_words(wish) & Text.content_words(line)) == 1):
            again = self.desk.listed_fields(self.desk.ask(SEAT_MESSAGE, said, second=True))
            if self.takes_wish(again):
                heard = again
            if not self.takes_wish(heard):
                chosen = next(wish for wish in self.order.wishes if Text.content_words(wish) & Text.content_words(line))
                heard["adds"] = [a for a in heard.get("adds") or [] if isinstance(a, dict)] + [self.wish_add(chosen)]
                self.session.note(f"the chosen wish taken from the line by code: {chosen!r}")

        swap = re.search(r"\binstead of\b", Text.lowered(line))

        def real_adds(reading: Dict[str, Any]) -> List[Dict[str, Any]]:
            kept = []
            for a in reading.get("adds") or []:
                if not isinstance(a, dict):
                    continue
                value = Text.lowered(a.get("value"))
                if re.fullmatch(NEEDED_WORDS, value):
                    continue
                named = {w for n in self.interviewer.asked[-4:] for w in Text.name_words(n)}
                if waiting and value and (Text.name_words(value) <= named or Text.name_words(value) == Text.name_words(self.order.item)):
                    continue
                if swap and value and value in Text.lowered(line)[swap.end():] and value not in Text.lowered(line)[:swap.start()]:
                    continue
                kept.append(a)
            return kept
        found = [a for a in heard.get("adds") or [] if isinstance(a, dict)]
        change_said = CHANGE_WORD.search(Text.lowered(line))
        if (len(real_adds(heard)) < len(found) or (waiting and not found) or any(self.own_name(a) for a in found)
                or (not found and change_said and (heard.get("drops") or not waiting))):
            again = self.desk.listed_fields(self.desk.ask(SEAT_MESSAGE, said, second=True))
            if real_adds(again):
                heard = again
        if any(isinstance(a, dict) and re.fullmatch(NEEDED_WORDS, Text.lowered(a.get("value"))) for a in heard.get("adds") or []):
            mended = []
            for a in heard["adds"]:
                words = str(a.get("property") or "").split() if isinstance(a, dict) else []
                if words and re.fullmatch(NEEDED_WORDS, Text.lowered(a.get("value"))) and len(words) >= 2 and Text.says_value(line, words[-1]):
                    a = dict(a, property=" ".join(words[:-1]), value=words[-1])
                mended.append(a)
            heard["adds"] = mended
        if heard.get("adds") and not real_adds(heard) and waiting:
            said_so = re.search(r"\bthe ([a-z0-9 \-]+?) (?:is|are) (?:required|needed|necessary|essential|a must)\b", Text.lowered(line))
            named = Text.name_words(self.order.item) | {w for n in self.interviewer.asked[-4:] for w in Text.name_words(n)}
            left = [w for w in Text.word_list(said_so.group(1)) if Text.singular(w) not in named and w not in ("of", "a", "an")] if said_so else []
            asked_for = next((n for n in reversed(self.interviewer.asked[-4:]) if Text.name_words(n) & Text.name_words(said_so.group(1))), "") if said_so else ""
            if left and len(left) <= 3 and asked_for:
                heard["adds"] = [{"property": asked_for, "value": " ".join(left)}]
        if heard.get("adds"):
            heard["adds"] = real_adds(heard)
        return heard

    def takes_wish(self, reading: Dict[str, Any]) -> bool:
        return any(isinstance(a, dict) and self.order.is_wish(str(a.get("value") or "")) for a in reading.get("adds") or [])

    def second_reading(self, said: str, line: str) -> Optional[Dict[str, Any]]:
        if not self.desk.can_think():
            return None
        other = self.desk.listed_fields(self.desk.ask_engine(LUNA, SEAT_MESSAGE, said))
        stated = []
        for add in other.get("adds") or []:
            value = str(add.get("value") or "") if isinstance(add, dict) else ""
            if value.strip() and Text.says_value(line, value):
                stated.append(add)
        if not stated and Text.money(other.get("budget")) is None:
            return None
        self.session.note(f"read once more after the first cart: {line[:60]!r} -> "
                          f"adds={[(a.get('property'), a.get('value')) for a in stated]} budget={other.get('budget')}")
        return dict(other, adds=stated)

    @staticmethod
    def name_without_value(add: Any) -> Any:
        if not isinstance(add, dict) or re.search(r"\d", str(add.get("value") or "")):
            return add
        value = {Text.singular(w) for w in Text.word_list(Text.lowered(add.get("value")))}
        named = [(w, Text.singular(w)) for w in Text.word_list(Text.lowered(add.get("property")))]
        rest = [w for w, one in named if one not in value and w not in ("for", "of", "the", "a", "an", "with", "in", "to", "its")]
        if rest and value and value <= {one for _, one in named}:
            return dict(add, property=" ".join(rest))
        return add

    def take_line(self, line: str, changed: bool) -> Tuple[bool, bool]:
        before = [(r["property"], r["value"]) for r in self.order.requirements]
        held, changed_so_far = list(self.order.requirements), changed
        limit_before = self.order.budget
        said = f"{self.order.state_text()}\n\n"
        if self.interviewer.awaiting_answer and self.interviewer.last_ask:
            said += f"The assistant had just asked: {self.interviewer.last_ask}\n"
        said += f"The shopper's new line:\n{line}"
        heard = self.reading(line, said)
        answering, self.interviewer.awaiting_answer = self.interviewer.awaiting_answer, False
        if answering and len(self.interviewer.now_names) == 2 and not any(heard.get(k) for k in ("adds", "drops", "budget", "priority", "about_change")):
            heard["asks"] = False
        heard, makers = self.file_makers(heard, line, answering)
        given = replaced = 0
        withdrawn: List[Dict[str, Any]] = []
        if heard.get("about_change") is True:
            heard["budget"] = 0
        change_said = bool(CHANGE_WORD.search(Text.lowered(line)))
        beside = {Text.lowered(a.get("property")) for a in heard.get("adds") or [] if isinstance(a, dict) and a.get("keeps_earlier") is True}
        drops = [] if answering and not change_said else (heard.get("drops") or [])
        for name in [n for n in drops if Text.lowered(n) not in beside]:
            named, _, said_value = str(name).partition("=") if "=" in str(name) else str(name).partition(":")
            named, said_value = Text.lowered(named).strip(), Text.lowered(said_value).strip()
            kept = [r for r in self.order.requirements if Text.lowered(r["property"]) != named
                    or (said_value and not self.same_value(r["value"], said_value) and Text.closed_up(r["value"]) != Text.closed_up(said_value))
                    or not (self.mentions(line, r) or (change_said and self.kept_under(r, heard.get("adds") or [])))]
            changed = changed or len(kept) != len(self.order.requirements)
            replaced += len(self.order.requirements) - len(kept)
            withdrawn += [r for r in self.order.requirements if r not in kept]
            self.order.requirements = kept
        added = [Text.lowered(a.get("value")) for a in heard.get("adds") or [] if isinstance(a, dict) and str(a.get("value") or "").strip()
                 and not PURCHASE_TERMS.search(Text.lowered(f"{a.get('property')} {a.get('value')}"))]
        if change_said and not withdrawn:
            new_names = [a for a in heard.get("adds") or [] if isinstance(a, dict) and a.get("keeps_earlier") is not True and a not in makers
                         and not any(Text.name_words(a.get("property")) == Text.name_words(r["property"]) for r in self.order.requirements)]
            filed = [r for r in self.order.requirements if new_names and self.kept_under(r, new_names)]
            if len(filed) == 1:
                self.order.requirements = [r for r in self.order.requirements if r is not filed[0]]
                withdrawn += filed
                replaced += 1
                changed = True
        if heard.get("drops") and added and not withdrawn:
            stems = Text.stems(line)
            gone = [r for r in self.order.requirements if not any(self.same_value(r["value"], a) for a in added) and Text.stems(r["value"])
                    and Text.stems(r["value"]) <= stems and Text.says_value(line, r["value"])
                    and not re.search(r"\bstill\b[^.!?]*" + re.escape(Text.closed_up(r["value"])), Text.closed_up(line))]
            if len(gone) == 1:
                self.order.requirements = [r for r in self.order.requirements if r is not gone[0]]
                withdrawn += gone
                replaced += 1
                changed = True
        if withdrawn and not added:
            for old in withdrawn:
                was = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", Text.lowered(old["value"]).strip())
                if not was:
                    continue
                others = [m for m in re.finditer(r"(?<![a-z0-9.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(line))
                          if Text.same_unit(Text.unit_word(m.group(2)), Text.unit_word(was.group(2))) and float(m.group(1)) != float(was.group(1))]
                if len({float(m.group(1)) for m in others}) == 1:
                    heard["adds"] = list(heard.get("adds") or []) + [{"property": old["property"], "value": f"{others[0].group(1)} {was.group(2)}"}]
                    self.session.note(f"the line's own new amount for {old['property']!r}: {others[0].group(1)} {was.group(2)}")
        for add in heard.get("adds") or []:
            if not isinstance(add, dict) or not str(add.get("value") or "").strip():
                continue
            new = Order.requirement(add)
            if not self.fit_to_line(new, line):
                continue
            stands_now = next((now for now, earlier in self.order.replaced.items() if self.same_value(earlier, new["value"])), None)
            if stands_now is not None and not Text.says_value(line, stands_now):
                for held_one in held:
                    if (Text.lowered(held_one["property"]) == Text.lowered(new["property"]) or self.same_value(held_one["value"], stands_now)) \
                            and held_one not in self.order.requirements:
                        self.order.requirements.append(held_one)
                        withdrawn = [w for w in withdrawn if w is not held_one]
                        replaced = max(0, replaced - 1)
                        self.session.note(f"out of date: {new['property']} = {new['value']} said to still hold; {held_one['value']!r} stands")
                continue
            new["property"] = self.shelf_label_for(new, line)
            same = next((r for r in self.order.requirements if Text.lowered(r["property"]) == Text.lowered(new["property"])), None)
            if same is not None and self.same_value(same["value"], new["value"]):
                continue
            if same is None and any(self.same_value(r["value"], new["value"]) for r in self.order.requirements):
                continue
            if same is not None and answering and not self.mentions(line, same):
                new["property"], same = "requirement", None
            if same is not None and add.get("keeps_earlier") is True and not answering:
                new["also"], same = same["value"], None
            if same is not None and answering and not change_said:
                old_words = set(Text.word_list(Text.lowered(same["value"])))
                new_words = set(Text.word_list(Text.lowered(new["value"])))
                if old_words and new_words and (old_words < new_words or new_words < old_words):
                    if new_words < old_words:
                        continue
                    self.order.requirements.remove(same)
                    self.order.opening = [r for r in self.order.opening if Text.lowered(r["value"]) != Text.lowered(same["value"])]
                else:
                    new["also"] = same["value"]
                same = None
            if same is not None:
                self.order.requirements.remove(same)
                replaced += 1
                withdrawn.append(same)
            else:
                given += 1
            old = {Text.closed_up(w) for r in withdrawn for w in [r["value"]] + list(r.get("written") or []) + list(r.get("alike") or [])}
            for kind in ("written", "alike"):
                if isinstance(new.get(kind), list):
                    new[kind] = [w for w in new[kind] if Text.closed_up(str(w)) not in old]
            if answering and self.interviewer.pair_pending and self.order.is_wish(new["value"]):
                new["chosen"] = True
            instead_of = [r for r in withdrawn if Text.lowered(r["property"]) == Text.lowered(new["property"])] or (withdrawn if len(withdrawn) == 1 else [])
            unit_before = re.fullmatch(r"\d+(?:\.\d+)?\s*([a-z][a-z ]*)", Text.lowered(instead_of[0]["value"]).strip()) if instead_of else None
            if unit_before and re.fullmatch(r"\d+(?:\.\d+)?", new["value"].strip()):
                new["value"] = f"{new['value'].strip()} {unit_before.group(1).strip()}"
                new["filed"] = False
            if instead_of and not self.same_value(instead_of[0]["value"], new["value"]):
                self.order.replaced[Text.lowered(new["value"])] = instead_of[0]["value"]
                self.matcher.read_cache.clear()
            self.order.requirements.append(new)
            changed = True
            if "brand" in Text.lowered(new["property"]):
                if new.get("chosen"):
                    self.order.brand, self.order.brand_picked = self.order.pair_brand or new["value"], True
                self.planner.queue_filters()
                self.planner.add_queries([f"{new['value']} {self.order.item}", new["value"]], first=True)
        if answering and self.interviewer.pair_pending and self.order.set_aside and any(
                r not in self.order.set_aside and not self.order.is_wish(r["value"]) and Text.says_value(line, r["value"]) for r in held):
            back = [r for r in self.order.set_aside if not any(self.same_value(r["value"], x["value"]) for x in self.order.requirements)]
            self.order.requirements = [r for r in self.order.requirements if r in held] + back + [r for r in self.order.requirements if r not in held]
            self.order.opening += [dict(r) for r in back if r.get("stated")]
            self.order.set_aside = []
            changed = changed or bool(back)
        now = [(r["property"], r["value"]) for r in self.order.requirements]
        if len(now) == len(before) and all(any(Text.lowered(p) == Text.lowered(q) and self.same_value(v, w) for q, w in now) for p, v in before):
            self.order.requirements, changed, given, replaced = held, changed_so_far, 0, 0
        else:
            self.order.new_by_line[line] = [r["value"] for r in self.order.requirements if r not in held]
            self.note_gone(line, withdrawn, held)
        budget = Text.money(heard.get("budget"))
        if budget is not None and (not Text.says_amount(line, budget)
                                   or any(abs(budget - float(self.catalog.price(k) or -1.0)) < 0.005 for k in self.catalog.cart)):
            budget = None
        if budget is not None and budget != self.order.budget:
            lowered_limit = self.order.budget is None or budget < self.order.budget
            self.order.budget, changed = budget, True
            self.order.budget_lines.add(line)
            if lowered_limit:
                self.planner.queue_filters()
        priority = Reader.grounded_priority(heard.get("priority"), line)
        if priority and not (answering and self.interviewer.pair_pending):
            self.order.priority, changed = priority, True
            self.sieve.figures, self.sieve.figure_unit = {}, ""
        self.owe_reply(line, heard, answering, given, replaced, before, limit_before)
        self.order.took_back |= {Text.closed_up(r["value"]) for r in withdrawn if r not in self.order.requirements}
        if changed:
            self.look_again(heard, withdrawn, given or replaced)
        self.session.note(f"heard {line[:80]!r} -> adds={heard.get('adds')} drops={heard.get('drops')} budget={heard.get('budget')} asks={heard.get('asks')}"
                          + (f" about={heard.get('about')!r}" if heard.get("about") else ""))
        wants = bool(heard.get("asks") and not heard.get("about_change"))
        if wants:
            self.pending_line = line
        if heard.get("about_change") is True and self.reply_sent and self.reply_sent[0] == self.session.turn and self.reply_repeats < 2:
            self.reply_repeats += 1
            for said_line in self.reply_sent[1].split("\n"):
                text = said_line[2:] if said_line.startswith("- ") else said_line
                if text.strip() and text not in self.order.unanswered:
                    self.order.unanswered.append(text)
            self.reply_sent = None
        return changed, wants

    def file_makers(self, heard: Dict[str, Any], line: str, answering: bool) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        asked = {w for n in self.interviewer.asked[-4:] for w in Text.name_words(n)} if answering else set()
        adds, makers, moved = [], [], set()
        for add in heard.get("adds") or []:
            named = Text.name_words(add.get("property")) if isinstance(add, dict) else set()
            if named and "brand" not in named and not named <= Text.name_words(line) and not named & asked:
                maker = self.seen_maker(add.get("value"))
                if maker:
                    moved.add(Text.lowered(add.get("property")))
                    add = dict(add, property="brand")
                    makers.append(add)
            adds.append(add)
        if not makers:
            return heard, makers
        filed = {Text.lowered(a.get("property")) for a in adds if isinstance(a, dict)}
        drops = []
        for name in heard.get("drops") or []:
            named = Text.lowered(re.split(r"[=:]", str(name))[0]).strip()
            if named in moved and named not in filed and not any(
                    Text.lowered(r["property"]) == named and Text.says_value(line, r["value"]) for r in self.order.requirements):
                continue
            drops.append(name)
        self.session.note(f"heard as a brand seen on the listings: {[a['value'] for a in makers]}; drops kept: {drops}")
        return dict(heard, adds=adds, drops=drops), makers

    def seen_maker(self, value: Any) -> str:
        wanted = "".join(Text.lowered(value).split())
        if not wanted or re.search(r"\d", wanted):
            return ""
        for found in list(self.catalog.pages.values()) + list(self.catalog.rows.values()):
            brand = str(found.get("brand") or "").strip()
            if brand and "".join(Text.lowered(brand).split()) == wanted and Text.lowered(brand) not in PLACEHOLDER_MAKERS:
                return brand
        return ""

    def fit_to_line(self, new: Dict[str, Any], line: str) -> bool:
        p_words, v_words = Text.word_list(Text.lowered(new["property"])), Text.word_list(Text.lowered(new["value"]))
        worded = not re.search(r"\d", new["value"])
        if (worded and len(p_words) >= 2 and len(v_words) >= 2 and p_words[-1] == v_words[-1] in ("type", "kind")
                and not set(p_words[:-1]) & set(v_words[:-1])):
            new["property"], new["value"] = new["value"], " ".join(p_words[:-1])
        elif (worded and len(p_words) >= 2 and p_words[-1] == "type"
                and re.search(r"\b" + re.escape(Text.lowered(new["value"])) + r"\s+type\b", Text.lowered(line))):
            new["property"], new["value"] = f"{Text.lowered(new['value'])} type", " ".join(p_words[:-1])
        if self.own_name(new):
            prop = r"\s+".join(re.escape(w) for w in Text.word_list(Text.lowered(new["property"])))
            of = re.search(r"\bthe ([a-z][a-z \-]{1,40}?) (?:must|has to|have to|should|needs? to) be (?:of |made of )?(?:the |a |an )?(?:[a-z\-]+ ){0,3}?" + prop + r"\b", Text.lowered(line))
            thing = [w for w in Text.word_list(of.group(1)) if Text.singular(w) not in Text.name_words(self.order.item)] if of else []
            if not thing or len(thing) > 3:
                self.session.note(f"left out a reading whose value is its property's own name: {new['property']} = {new['value']}")
                return False
            new["value"] = " ".join(thing)
            self.session.note(f"value read from the line for {new['property']!r}: {new['value']}")
        if (not re.search(r"colou?r", Text.lowered(new["property"])) and not re.search(r"\d", new["value"])
                and not re.search(r"\b(?:type|kind)\b", Text.lowered(new["property"]))):
            own, tokens = Text.name_words(self.order.item), Text.lowered(new["value"]).split()
            rest = [w for i, w in enumerate(tokens)
                    if not (("-" in w and Text.singular(w.split("-")[0]) in own) or (i == len(tokens) - 1 and i > 0 and Text.singular(w) in own))]
            if rest and len(rest) < len(tokens):
                new["value"] = " ".join(rest)
        if PURCHASE_TERMS.search(Text.lowered(f"{new['property']} {new['value']}")):
            return False
        if not Text.says_value(line, new["value"]):
            return False
        return bool(re.search(r"\d", new["value"])) or not any(self.within(new["value"], purpose) for purpose in self.order.purposes)

    def shelf_label_for(self, requirement: Dict[str, Any], line: str) -> str:
        named, said = Text.name_words(requirement["property"]), Text.name_words(line)
        value = Text.name_words(requirement["value"])
        if not named or named <= said:
            return requirement["property"]
        fitting = []
        for label, (_, entries, _) in self.interviewer.shelf_labels().items():
            words = Text.name_words(label)
            if named < words and words - named <= said and not (words - named) & value:
                fitting.append((len(words - named), label, entries))
        if not fitting:
            return requirement["property"]
        _, label, entries = max(fitting, key=lambda fit: fit[0])
        spoken = self.interviewer.label_names.get(label) or Text.label_name(label, entries)
        self.session.note(f"heard {requirement['property']!r} named as the shelf names it: {spoken!r}")
        return spoken

    def note_gone(self, line: str, withdrawn: List[Dict[str, Any]], held: List[Dict[str, Any]]) -> None:
        fresh = {Text.lowered(r["property"]) for r in self.order.requirements if r not in held}
        gone: List[str] = []
        for r in withdrawn:
            if r["property"] not in gone and Text.lowered(r["property"]) not in fresh and r not in self.order.requirements:
                gone.append(r["property"])
        if gone:
            self.order.gone_by_line[line] = gone

    def owe_reply(self, line: str, heard: Dict[str, Any], answering: bool, given: int, replaced: int,
                  before: List[Tuple[str, str]], limit_before: Optional[float]) -> None:
        moved = [(r["property"], r["value"]) for r in self.order.requirements] != before or self.order.budget != limit_before
        wants_reply = heard.get("asks") is True and heard.get("about_change") is not True
        asked_back = heard.get("asks") is True and not any(heard.get(k) for k in ("adds", "drops", "budget", "priority"))
        spoke_of_else = replaced > 0 or self.order.budget != limit_before or heard.get("about_change") is True or asked_back
        if replaced > 0 or self.order.budget != limit_before or (moved and not answering):
            self.order.moved_on = True
        if (wants_reply or (moved and not (answering and not spoke_of_else))) and line not in self.order.unanswered:
            self.order.unanswered.append(line)
        if answering:
            self.interviewer.answered(line, given, spoke_of_else=spoke_of_else)

    def look_again(self, heard: Dict[str, Any], withdrawn: List[Dict[str, Any]], brought: int) -> None:
        self.order.changed_at = self.session.turn
        kept_words = {w for v in self.planner.values() for w in Text.word_list(v)}
        gone_words = [left for left in (set(Text.word_list(Text.closed_up(r["value"]))) - kept_words
                                        for r in withdrawn if r not in self.order.requirements) if left]
        if gone_words:
            self.planner.queries = [q for q in self.planner.queries if not any(words <= set(q.split()) for words in gone_words)]
        if brought:
            if self.episode.stand_in is not None:
                self.planner.widened = False
            self.planner.fresh_looks = 2
            self.planner.shelf_word_at = 0
            self.planner.planned = []
        self.planner.add_queries(self.planner.value_queries() + list(heard.get("queries") or []), first=True)
        self.planner.search_room = max(self.planner.search_room, len(self.planner.sent) + 16)
        self.planner.search_asks = 0
        self.planner.open_room = max(self.planner.open_room, len(self.catalog.pages) + 40)
        self.judge.figure_room = max(self.judge.figure_room, len(self.sieve.figures) + 3 * CHECK_CARDS)
        self.judge.judge_room = max(self.judge.judge_room, self.judge.judged_count + 36)

    def restates_budget(self, line: str) -> bool:
        if self.order.budget is None or f"{self.order.budget:.2f}" not in line.replace(",", ""):
            return False
        figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", line.replace(",", ""))]
        if any(abs(figure - self.order.budget) > 0.005 for figure in figures):
            return False
        return not any(self.mentions(line, r) for r in self.order.requirements + self.order.set_aside)

    def kept_under(self, requirement: Dict[str, Any], adds: List[Any]) -> bool:
        pages = self.catalog.shelved_pages()
        for add in adds:
            if not isinstance(add, dict) or not str(add.get("property") or "").strip() or Text.lowered(add.get("property")) == Text.lowered(requirement["property"]):
                continue
            probe = {"property": str(add["property"]), "value": requirement["value"], "written": [], "alike": [], "filed": True}
            related = self.matcher.own_labels(probe)[0]
            for page in pages:
                for label, value in self.matcher.named_facts(page, probe):
                    if label in related and any(self.matcher.entry_says(entry, probe, label) for entry in Text.entries(value)):
                        return True
        return False

    @staticmethod
    def same_value(one: Any, other: Any) -> bool:
        def form(text: Any) -> str:
            return " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(text)))
        return form(one) == form(other)

    @staticmethod
    def mentions(line: str, requirement: Dict[str, Any]) -> bool:
        said = Text.stems(line) | Text.name_words(line)
        named = Text.name_words(requirement["property"])
        if named and named <= said:
            return True
        return any(set(form.split()) <= said for form in Matcher.forms(requirement) if form)

    def own_name(self, add: Any) -> bool:
        if not isinstance(add, dict) or re.search(r"\d", str(add.get("value") or "")):
            return False
        value = {Text.singular(w) for w in Text.word_list(Text.lowered(add.get("value")))}
        name = {Text.singular(w) for w in Text.word_list(Text.lowered(add.get("property")))}
        if not re.search(r"[&,/+]|\band\b", Text.lowered(self.order.item)):
            name |= {Text.singular(w) for w in Text.word_list(Text.lowered(self.order.item))}
        return bool(value) and value <= name

    def shopper_lines(self) -> List[Tuple[str, str]]:
        out = []
        for entry in self.session.dialogue:
            wrote = " ".join(str((call.get("args") or {}).get("content") or "").strip()
                             for call in entry.get("tool_calls") or [] if call.get("name") == MESSAGE).strip()
            result = entry.get("environment_result")
            reply = result.get("user_message") if isinstance(result, dict) else None
            line = str(reply.get("content") or "").strip() if isinstance(reply, dict) else ""
            if line:
                out.append((wrote, line))
        return out

    def shopper_words(self) -> str:
        out = [f'Request: "{self.order.request}"']
        try:
            exchanges = self.shopper_lines()
        except Exception:
            exchanges = []
        for number, (wrote, line) in enumerate(exchanges, start=1):
            said = f'The assistant wrote: "{wrote[:400]}" - the shopper: "{line[:600]}"' if wrote else f'The shopper: "{line[:600]}"'
            out.append(f"{number}. {said}")
        return "\n".join(out)

    @staticmethod
    def tag_safe(text: Any, limit: int) -> str:
        return " ".join(str(text or "").split())[:limit].replace("<", "(").replace(">", ")")

    def tagged_words(self) -> str:
        try:
            turns = [f'<turn number="{number}">' + (f"<assistant>{Reader.tag_safe(wrote, 400)}</assistant>" if wrote else "")
                     + f"<shopper>{Reader.tag_safe(line, 600)}</shopper></turn>"
                     for number, (wrote, line) in enumerate(self.shopper_lines(), start=1)]
        except Exception:
            turns = []
        talk = "\n" + "\n".join(turns) + "\n" if turns else ""
        return f"<request>{Reader.tag_safe(self.order.request, 2000)}</request>\n<conversation>{talk}</conversation>"


SEARCHES_FIELDS = Schema.fields({
    "queries": Schema.strings("Ten new searches, each from a different direction, of one to six words."),
}, ["queries"])

BRIEF_SEARCHES = """You are the search planner of a shopping assistant. The assistant is looking for the store listing that meets every requirement of the shopper, and you write its next catalogue searches.

WHAT YOU ARE GIVEN
The request, the requirements and the budget, the searches already sent, and the titles of listings read so far.

HOW THE STORE'S SEARCH WORKS
It ranks listings by how many words of the search their text carries, the title counting most, and shows ten listings for a search. A listing is reached only by a search whose words it carries: the words of the searches decide which listings can be found at all, and searches that share most of their words bring back the same listings.

WHAT YOU RETURN
Ten searches that go in different directions - not ten rewordings of a single search.

THE DIRECTIONS - use as many as fit the request:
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

SEAT_SEARCHES = ModelSeat('search_plan', 'New catalogue searches.', BRIEF_SEARCHES, SEARCHES_FIELDS, 1024, (GLM, GLM, LUNA))

BETTER_FIELDS = Schema.fields({
    "queries": Schema.strings("Up to eight new searches of two to six words each, different from those tried."),
}, ["queries"])

BRIEF_BETTER = """You write catalogue searches for a shopping assistant. A shopper wants, among the store listings that meet every requirement, the one that stands best by a priority of theirs (the most of something, the largest, the longest, ...). The assistant has found some fitting listings; you write searches that could reach fitting listings that stand better still.

WHAT YOU ARE GIVEN
The request, the requirements, the priority, the best figures found so far with the words of the listings that carry them, and the searches already tried.

HOW TO WRITE THEM
1. Listings state such a figure in their title or variant name. A search that carries a figure written the way a listing writes it brings up the listings that state it - and sellers write it both joined to its unit and apart from it, which the store treats as different words. So write searches made of the item words, the required values and a figure for the priority that is better than the best found so far: several steps beyond it, one figure per search, some written joined and some apart.
2. A title that lists several amounts lists the variants sold under it: when such a title shows an amount better than the best found, search that title's main words with that amount and the required values.
3. Add one search with the words sellers use for the better end of that priority.
4. Keep every search short; never repeat a search already tried."""

SEAT_BETTER = ModelSeat('search_better', "Catalogue searches for listings that stand better by the shopper's priority.", BRIEF_BETTER, BETTER_FIELDS, 1024, (GLM, GLM, LUNA))

BETTER_LATE_RULES = """
5. Other kinds of item. What fits may be sold as another kind of item than the one the request asks for: on one shelf the store keeps several kinds, and the fitting listings' own shelves and titles name them. Send some searches with such a name in place of the item word, and a few that leave the item word out, made of just the wanted values and a figure past the best.
6. Figures as listings print them. Write a count both spaced from its word and run together ('<n> pcs', '<n>pcs'); for an amount or a length of time, add the other unit sellers often give it in."""

SEAT_BETTER_LATE = ModelSeat('search_better', "Catalogue searches for listings that stand better by the shopper's priority.", BRIEF_BETTER + BETTER_LATE_RULES,
                             BETTER_FIELDS, 1024, (GLM, GLM, LUNA))

WORDS_FIELDS = Schema.fields({
    "words": {"type": "array", "items": {"type": "string"}, "description": "Up to six, the most usual first; empty when there is none."}}, ["words"])

BRIEF_WORDS = """You help a shopping assistant search a store. A shopper wants a certain value for a property of an item. List the other words or spellings that sellers use in listing titles and variant names for that same value.
- Take: synonyms and other spellings of a word; the same amount in other units and notations.
- Leave out: a part of it, a shade of it, a wider or a narrower kind of it. Only words that mean the same value.
- Up to six, the most usual first; empty when there is none."""

SEAT_WORDS = ModelSeat('words', 'Other words sellers use for a value.', BRIEF_WORDS, WORDS_FIELDS, 1024, (GLM, GLM, LUNA))

BRIEF_NEAR = """You suggest search words for a shopping assistant. A shopper wants an item with a given value of one property, and none of the listings the store has shown prints that value. Sellers often print a nearby word in its place, naming a value that most buyers would still take for the one wanted. List those words in the form sellers put in listing titles and variant names.
- Include: a colour's tone that has a name of its own and that most buyers put in the wanted colour's family; a narrower kind of a material, or of a type, that most buyers take as that material or type; the wanted word made into an adjective.
- Leave out: the very word wanted and its plain other spellings; a broader kind; a value that is close yet different; a value most buyers put in another family or kind; anything that merely goes along with the value.
- No more than eight entries, each one word or a short phrase, the commonest first; empty when there is none."""

NEAR_PICK_ASK = """Words the listings print for this property in its place: {printed}.
Keep only the words among these that are a tone of {value}, a narrower kind of {value} or another spelling of it, and that most buyers would accept as {value}. Drop each word that is a different {prop}, even a close one, and each word that is no {prop} at all. An empty list when no word qualifies."""

SEAT_NEAR = ModelSeat('near_words', 'Close words a store prints in place of a value.', BRIEF_NEAR, WORDS_FIELDS, 1024, (GLM, GLM, LUNA))


class SearchPlanner(Part):
    def __init__(self) -> None:
        self.queries: List[str] = []
        self.sent: Set[str] = set()
        self.searched: List[str] = []
        self.shelf_word_at = 0
        self.search_room = SEARCH_CAP
        self.open_room = PAGE_CAP
        self.widened = False
        self.widened_needs: Set[Tuple[str, str]] = set()
        self.variant_probed: Set[str] = set()
        self.kin_done: Set[str] = set()
        self.filters: List[Dict[str, Any]] = []
        self.planned: List[str] = []
        self.planned_turn = -1
        self.search_asks = 0
        self.sisters_done: Set[str] = set()
        self.fresh_looks = 0
        self.near_titles_done: Set[str] = set()
        self.printed_done: Set[str] = set()

    def add_queries(self, queries: List[Any], first: bool = False) -> None:
        fresh = []
        for query in queries:
            text = Text.lowered(" ".join(str(query or "").split())[:QUERY_CHARS])
            if text and text not in self.sent and text not in self.queries and text not in fresh:
                fresh.append(text)
        self.queries = fresh + self.queries if first else self.queries + fresh

    def values(self) -> List[str]:
        out = []
        for requirement in self.order.requirements:
            named = Text.name_words(requirement["property"])
            words = Text.word_list(Text.closed_up(requirement["value"]))
            if re.search(r"\d[.,]\d", requirement["value"]):
                words = [w.strip(".,;:()") for w in Text.closed_up(requirement["value"]).split() if w.strip(".,;:()")]
            kept = [w for w in words if Text.singular(w) not in named]
            if re.search(r"\d", requirement["value"]) and not re.search(r"\d", " ".join(kept)):
                kept = words
            if kept and not re.search(r"\d", " ".join(kept)) and all(len(w) <= 3 for w in kept):
                kept = []
            out.append(" ".join(kept or words))
        return out

    def item_words(self) -> List[str]:
        return [w for w in Text.word_list(self.order.category or self.order.item) if len(w) >= 3 and w not in ("and", "the", "for", "with", "other")]

    def value_queries(self) -> List[str]:
        values, item = self.values(), self.order.category or self.order.item
        label = self.store_label()
        if label and values and Text.lowered(label) != Text.lowered(item):
            self.add_queries([f"{' '.join(values)} {label}", f"{values[-1]} {label}"])
        if not values or not item:
            return [item] if item else []
        every, newest = " ".join(values), values[-1]
        out = [f"{every} {item}", f"{newest} {item}", f"{values[0]} {item}"]
        head = (self.item_words() or [""])[-1]
        apart = re.sub(r"(\d)([a-z])", r"\1 \2", every)
        if apart != every:
            out[1:1] = [f"{apart} {item}"] + ([f"{apart} {head}"] if head and len(item.split()) > 1 else [])
            newest_apart = re.sub(r"(\d)([a-z])", r"\1 \2", newest)
            if newest_apart != newest and len(values) > 1:
                out.append(f"{newest_apart} {item}")
        for requirement in self.order.requirements:
            for other in self.spellings(requirement)[1:4]:
                if Text.closed_up(other) != Text.closed_up(requirement["value"]):
                    turned = " ".join(Text.closed_up(other if r is requirement else r["value"]) for r in self.order.requirements)
                    out.append(f"{turned} {item}")
        out += [f"{every} {w}" for w in self.item_words()[:3]]
        if len(values) >= 2:
            out.append(every)
        out += [f"{newest} {w}" for w in self.item_words()[:2]]
        earlier = " ".join(values[:-1])
        whole = " ".join(Text.word_list(Text.closed_up(self.order.requirements[-1]["value"])))
        if whole and not re.search(r"\d", whole):
            head, _, tail = whole.rpartition(" ")
            turned = tail[:-1] if tail.endswith("s") and len(tail) > 3 else tail + "s"
            forms = ([whole] if whole != newest else []) + [f"{head} {turned}".strip()]
            out[3:3] = [" ".join(f"{earlier} {form} {item}".split()) for form in forms]
        for requirement in reversed(self.order.requirements):
            rest = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if r is not requirement)
            for other in (requirement.get("alike") or [])[:2]:
                if Text.closed_up(other) != Text.closed_up(requirement["value"]):
                    out.append(" ".join(f"{rest} {Text.closed_up(other)} {item}".split()))
        if len(values) >= 2:
            out += [f"{Text.closed_up(v)} {item}" for v in values]
            if len(values) >= 3:
                out += [" ".join(Text.closed_up(v) for j, v in enumerate(values) if j != i) + f" {item}" for i in range(len(values))]
        return out

    @staticmethod
    def spaced_then_joined(form: str) -> List[str]:
        joined = Text.closed_up(form)
        return list(dict.fromkeys([re.sub(r"(\d)([a-z])", r"\1 \2", joined), joined]))

    @staticmethod
    def spellings(requirement: Dict[str, Any]) -> List[str]:
        out: List[str] = []
        for form in [requirement["value"]] + list(requirement.get("written") or []):
            if not Text.shortened(form, requirement["value"]) and Text.closed_up(form) not in [Text.closed_up(f) for f in out]:
                out.append(form)
        return out

    def new_amount_queries(self) -> List[str]:
        newest = list(self.order.new_by_line.values())[-1] if self.order.new_by_line else []
        requirement = next((r for r in self.order.requirements if r["value"] in newest and re.search(r"\d", str(r["value"]))), None)
        if requirement is None:
            return []
        forms = [Text.closed_up(f) if i == 0 else " ".join(Text.lowered(f).split()) for i, f in enumerate(self.spellings(requirement)) if re.search(r"\d", f)][:3]
        limit = self.order.budget
        titles = [row.get("title") for k, row in self.catalog.rows.items() if k in self.catalog.shelf
                  and (limit is None or not isinstance(row.get("price"), (int, float)) or row["price"] <= limit)]
        titles += [p.get("title") for p in self.catalog.pages.values() if self.catalog.in_category(p)]
        known = set(self.item_words()) | {w for f in forms for w in Text.word_list(f)}
        counts: Dict[str, int] = {}
        for title in titles:
            for word in dict.fromkeys(Text.word_list(title)):
                if len(word) >= 4 and not re.search(r"\d", word) and word not in known:
                    counts[word] = counts.get(word, 0) + 1
        words = [w for w, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n >= 2][:4]
        return [f"{w} {forms[0]}" for w in words] + [f"{w} {f}" for f in forms[1:3] for w in words[:2]]

    def shelf_queries(self, count: int) -> List[str]:
        titles = [self.catalog.rows[k].get("title") for k in self.catalog.shelf if k in self.catalog.rows]
        titles += [p.get("title") for p in self.catalog.pages.values() if self.catalog.in_category(p)]
        if len(titles) < 3 or not self.order.requirements:
            return []
        known = set(self.item_words()) | {w for v in self.values() for w in Text.word_list(Text.closed_up(v))}
        counts: Dict[str, int] = {}
        first_seen: Dict[str, int] = {}
        for title in titles:
            for word in dict.fromkeys(Text.word_list(title)):
                if len(word) >= 4 and not word.isdigit() and word not in known:
                    counts[word] = counts.get(word, 0) + 1
                    first_seen.setdefault(word, len(first_seen))
        least = max(2, len(titles) // 12)
        common = [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], first_seen[kv[0]])) if n >= least]
        chosen = common[self.shelf_word_at: self.shelf_word_at + count]
        self.shelf_word_at += len(chosen)
        every, newest = " ".join(self.values()), self.values()[-1]
        head = (self.item_words() or [""])[-1]
        out = ([f"{w} {every}" for w in chosen] + [f"{w} {every} {head}" for w in chosen[: count // 2]]
               + [f"{w} {newest}" for w in chosen[: count // 2]])
        spelt = " ".join(Text.closed_up(next((w for w in r.get("written") or [] if not Text.shortened(w, r["value"]) and not re.search(r"\d", w)
                                         and Text.closed_up(w) != Text.closed_up(r["value"])), r["value"])) for r in self.order.requirements)
        if spelt != every:
            out[1:1] = [f"{w} {spelt}" for w in chosen[:2]]
        apart = re.sub(r"(\d)([a-z])", r"\1 \2", every)
        if apart != every:
            out[1:1] = [f"{w} {apart}" for w in chosen[:3]]
        return out

    def store_forms(self, requirement: Dict[str, Any]) -> List[str]:
        texts = [str((self.catalog.rows.get(k) or {}).get("title") or "") for k in self.catalog.shelf if k in self.catalog.rows]
        for page in self.catalog.pages.values():
            if self.catalog.in_category(page):
                texts.append(str(page.get("title") or ""))
                texts += [str(v.get("options") or "") for v in page.get("variants") or [] if isinstance(v, dict)]
                texts += [str(v) for v in (page.get("facts") or {}).values()]
        value = Text.lowered(requirement["value"]).strip()
        found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", value)
        seen: Dict[str, int] = {}
        if found:
            figure, unit = float(found.group(1)), found.group(2)
            for text in texts:
                for number, name in re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")(?![a-z0-9])", Text.lowered(text)):
                    if name == unit or not Text.same_unit(unit, name):
                        continue
                    amount = figure
                    if amount > 0 and abs(float(number) - amount) < 1e-9:
                        form = f"{amount:g}{name}" if len(name) <= 3 else f"{amount:g} {name}"
                        seen[form] = seen.get(form, 0) + 1
        else:
            words = [w for w in Text.word_list(value) if len(w) >= 4]
            for text in texts:
                for word in dict.fromkeys(Text.word_list(text)):
                    for w in words:
                        if word != w and Text.one_letter_apart(word, w) and not word.isdigit():
                            form = " ".join(word if x == w else x for x in Text.word_list(value))
                            seen[form] = seen.get(form, 0) + 1
        return [form for form, _ in sorted(seen.items(), key=lambda kv: -kv[1])][:3]

    def printed_queries(self) -> List[str]:
        item = self.order.category or self.order.item
        head = (self.item_words() or [""])[-1]
        out: List[str] = []
        for requirement in self.order.requirements:
            rest = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if r is not requirement)
            for form in self.store_forms(requirement):
                tag = f"{Text.lowered(requirement['value'])}|{form}"
                if tag in self.printed_done:
                    continue
                self.printed_done.add(tag)
                out += [f"{rest} {form} {item}", f"{rest} {form} {head}" if head else "", f"{form} {item}", f"{rest} {form}" if rest else ""]
        return [" ".join(q.split()) for q in out if q.strip()]

    def spelt_forms(self, requirement: Dict[str, Any], printed: Set[str]) -> List[str]:
        mine = Text.closed_up(requirement["value"])
        out: List[str] = []
        if re.search(r"\d", requirement["value"]):
            out.append(re.sub(r"(\d)([a-z])", r"\1 \2", mine))
            for form in list(requirement.get("store") or []) + self.spellings(requirement)[1:]:
                found = re.fullmatch(r"(\d+(?:\.\d{1,2})?)\s*([a-z]+)", Text.lowered(form).strip())
                if found:
                    figure, unit = found.groups()
                    out.append(f"{figure}{unit}" if len(unit) <= 3 else f"{figure} {unit}")
        else:
            for form in list(requirement.get("store") or []) + list(requirement.get("written") or []) + list(requirement.get("alike") or []):
                words = Text.word_list(form)
                if words and all(w in printed for w in words):
                    out.append(" ".join(words))
        return [f for f in dict.fromkeys(out) if f and f != mine][:3]

    def spelling_queries(self) -> List[str]:
        requirements = self.order.requirements
        if not requirements:
            return []
        texts = [str(row.get("title") or "") for k, row in self.catalog.rows.items() if k in self.catalog.shelf]
        for page in self.catalog.pages.values():
            if self.catalog.in_category(page):
                texts.append(str(page.get("title") or ""))
                texts += [str(v.get("options") or "") for v in page.get("variants") or [] if isinstance(v, dict)]
                texts += [str(v) for v in (page.get("facts") or {}).values()]
        printed = {w for text in texts for w in Text.word_list(text)}
        base = [Text.closed_up(r["value"]) for r in requirements]
        forms = [self.spelt_forms(r, printed) for r in requirements]
        out: List[str] = []
        whole = " ".join(own[0] if own else mine for own, mine in zip(forms, base))
        if whole != " ".join(base):
            out += [f"{word} {whole}" for word in self.shelf_words(2)]
        head = (self.item_words() or [""])[-1]
        for place in range(3):
            for at, own in enumerate(forms):
                if place < len(own):
                    out += [" ".join(base[:at] + [form] + base[at + 1:] + [head]) for form in self.spaced_then_joined(own[place])]
        taken = {Text.word_set(q) for q in self.sent}
        kept = []
        for query in dict.fromkeys(Text.lowered(" ".join(q.split())[:QUERY_CHARS]) for q in out):
            if query and Text.word_set(query) not in taken:
                taken.add(Text.word_set(query))
                kept.append(query)
        return kept

    def store_queries(self) -> List[str]:
        item = self.order.category or self.order.item
        head = (self.item_words() or [""])[-1]
        out = []
        for requirement in self.order.requirements:
            rest = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if r is not requirement)
            for form in (list(requirement.get("store") or []) + list(requirement.get("sought") or []))[:4]:
                out += [f"{rest} {form} {item}", f"{form} {head}", f"{rest} {form}"]
        return [" ".join(q.split()) for q in out if q.strip()]

    def shelf_words(self, count: int, skip: int = 0) -> List[str]:
        titles = [self.catalog.rows[k].get("title") for k in self.catalog.shelf if k in self.catalog.rows]
        titles += [p.get("title") for p in self.catalog.pages.values() if self.catalog.in_category(p)]
        if len(titles) < 3:
            return []
        known = set(self.item_words()) | {w for v in self.values() for w in Text.word_list(Text.closed_up(v))}
        counts: Dict[str, int] = {}
        first_seen: Dict[str, int] = {}
        for title in titles:
            for word in dict.fromkeys(Text.word_list(title)):
                if len(word) >= 4 and not re.search(r"\d", word) and word not in known:
                    counts[word] = counts.get(word, 0) + 1
                    first_seen.setdefault(word, len(first_seen))
        least = max(2, len(titles) // 12)
        common = [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], first_seen[kv[0]])) if n >= least]
        return common[skip: skip + count]

    def sweep_queries(self, round_number: int) -> List[str]:
        values = [v for v in self.values() if v]
        head = (self.item_words() or [""])[-1]
        out: List[str] = []
        if round_number == 0:
            out += self.store_queries()
            if len(values) >= 2:
                out.append(" ".join(values))
            out += [f"{values[i]} {values[j]}" for i in range(len(values)) for j in range(i + 1, len(values))]
            out += [f"{v} {head}" for v in values if head and head not in v.split()]
        words = self.shelf_words(8, skip=8 * round_number)
        out += [f"{w} {head}" for w in words if head] + words[:3]
        return out

    def maker_filters(self, count: int) -> List[Dict[str, Any]]:
        label = self.store_label()
        if not label or not self.session.has(FILTER) or self.order.budget is None or self.order.brand:
            return []
        makers: Dict[str, int] = {}
        for page in self.catalog.pages.values():
            brand = str(page.get("brand") or "").strip()
            if brand and self.catalog.in_category(page) and Text.lowered(brand) not in PLACEHOLDER_MAKERS:
                makers[brand] = makers.get(brand, 0) + 1
        out = []
        for brand, _ in sorted(makers.items(), key=lambda kv: -kv[1]):
            tag = f"maker|{Text.lowered(label)}|{Text.lowered(brand)}"
            if tag in self.sent:
                continue
            self.sent.add(tag)
            out.append(StoreSession.call(FILTER, category=label, brand=brand, max_price=self.order.budget, in_stock=True, k=10))
            if len(out) >= count:
                break
        return out

    def kin_titles(self) -> List[str]:
        return list(dict.fromkeys(self.catalog.title(k) for k in self.judge.verdicts if self.sieve.fits_words(k)))

    def kin_pending(self) -> bool:
        return len(self.kin_done) < 6 and any(title not in self.kin_done for title in self.kin_titles())

    def kin_queries(self) -> List[str]:
        every = " ".join(self.values())
        out = []
        seeds = [k for k in self.judge.verdicts if self.sieve.fits_words(k)]
        seeds += [k for k, row in self.catalog.rows.items() if k not in self.judge.verdicts and k[0] not in self.catalog.pages and self.order.requirements
                  and all(self.matcher.says(row.get("title"), r) for r in self.order.requirements)][:2]
        for key in seeds:
            page = self.catalog.pages.get(key[0]) or self.catalog.rows.get(key) or {}
            title = Text.lowered(page.get("title"))
            if not title or title in self.kin_done or len(self.kin_done) >= 6:
                continue
            self.kin_done.add(title)
            self.friend_filters(key)
            words = Text.word_list(title)
            if len(words) < 2:
                continue
            out += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {self.order.item} {' '.join(words[:3])}"]
            if len(words) > 10:
                out.append(f"{every} {' '.join(words)}")
            options = " ".join(Text.word_list(self.catalog.options(key)))
            if options:
                out.append(f"{options} {' '.join(words[:10])}")
            brand = Text.lowered(page.get("brand"))
            if brand and brand not in PLACEHOLDER_MAKERS:
                out.append(f"{every} {brand} {self.order.item}")
            out.append(f"{every} {' '.join(words[:2])}")
            elsewhere = {w for row in self.catalog.rows.values() if Text.lowered(row.get("title")) != title for w in Text.word_list(row.get("title"))}
            own = sorted((w for w in dict.fromkeys(words) if len(w) >= 5 and not w[0].isdigit() and w not in elsewhere), key=len, reverse=True)
            if own:
                out.append(own[0])
        return out

    def near_kin_queries(self) -> List[str]:
        fresh = {Text.lowered(v) for values in self.order.new_by_line.values() for v in values}
        if not fresh:
            return []
        new_words = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if Text.lowered(r["value"]) in fresh)
        out: List[str] = []
        for key, verdict in self.judge.verdicts.items():
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            if not verdict.get("kind_ok") or len(met) < len(self.order.requirements) or all(met):
                continue
            missing = [r for x, r in zip(met, self.order.requirements) if not x]
            if not all(Text.lowered(r["value"]) in fresh for r in missing):
                continue
            title = self.catalog.title(key)
            if not title or title in self.near_titles_done or len(self.near_titles_done) >= 8:
                continue
            self.near_titles_done.add(title)
            words = Text.word_list(title)
            if len(words) >= 2:
                out += [f"{new_words} {' '.join(words[:10])}", f"{new_words} {' '.join(words[:5])}"]
        return out

    def friend_filters(self, key: Key) -> None:
        page = self.catalog.page(key)
        label = str((page.get("category_path") or [""])[-1] or "").strip()
        if not label or not self.session.has(FILTER) or self.order.budget is None:
            return
        brand = str(page.get("brand") or "").strip()
        wanted = [brand] if brand and Text.lowered(brand) not in PLACEHOLDER_MAKERS else []
        if Text.label_key(label) != Text.label_key(self.store_label()):
            wanted.append("")
        for make in wanted:
            tag = f"friends|{Text.lowered(label)}|{Text.lowered(make)}"
            if tag not in self.sent and len(self.sent) < self.search_room:
                self.sent.add(tag)
                self.filters.append(StoreSession.call(FILTER, category=label, brand=make or None, max_price=self.order.budget, in_stock=True, k=10))

    def variant_queries(self) -> List[str]:
        out = []
        for key, verdict in list(self.judge.verdicts.items()):
            if len(self.variant_probed) >= 4:
                break
            if not verdict.get("kind_ok") or verdict.get("by") != "words" or not self.order.requirements:
                continue
            levels = [self.matcher.plain(key, r) for r in self.order.requirements]
            off = [r for r, level in zip(self.order.requirements, levels) if level < 1]
            rest = [level for r, level in zip(self.order.requirements, levels) if level >= 1]
            if not off or len(rest) != len(self.order.requirements) - len(off):
                continue
            if any(self.matcher.kind(r) not in ("colour", "amount") for r, level in zip(self.order.requirements, levels) if level < 1):
                continue
            title = self.catalog.title(key)
            if not title or title in self.variant_probed:
                continue
            self.variant_probed.add(title)
            words = " ".join(Text.word_list(title)[:10])
            for requirement in off:
                for word in [Text.closed_up(requirement["value"])] + list(requirement.get("alike") or [])[:2]:
                    out.append(f"{word} {words}")
        return out

    def label_guesses(self) -> List[str]:
        base = self.order.category or self.order.item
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

    def store_label(self) -> str:
        named = self.catalog.named_shelf()
        if named:
            return named
        if self.catalog.shelf:
            return next(iter(self.catalog.shelf.values()))
        wanted = {Text.label_key(self.order.category), Text.label_key(self.order.item)} - {""}
        for page in self.catalog.pages.values():
            for label in page.get("category_path") or []:
                if Text.label_key(label) in wanted:
                    return str(label)
        return ""

    def shelf_filters(self, count: int = 4) -> List[Dict[str, Any]]:
        label = self.store_label()
        if not label or not self.session.has(FILTER) or self.order.budget is None:
            return []
        out = []
        for share in (0.7, 0.45, 0.25, 0.12, 0.85, 0.55, 0.35, 0.18, 0.08, 0.04):
            tag = f"filter|{Text.lowered(label)}|{share}"
            if tag not in self.sent and len(out) < count and len(self.sent) < self.search_room:
                self.sent.add(tag)
                out.append(StoreSession.call(FILTER, category=label, max_price=round(self.order.budget * share, 2), in_stock=True, k=10))
        return out

    def queue_filters(self) -> None:
        brand = next((r["value"] for r in self.order.requirements if "brand" in Text.lowered(r["property"])), None)
        label = self.store_label()
        for category in ([label] if label else self.label_guesses()[:2]):
            self.filters.append(StoreSession.call(FILTER, category=category, brand=brand, max_price=self.order.budget, in_stock=True, k=10))
        if brand:
            self.filters.append(StoreSession.call(FILTER, brand=brand, max_price=self.order.budget, in_stock=True, k=10))

    def next_searches(self, room: int) -> List[Dict[str, Any]]:
        out = self.filters[:room] if self.session.has(FILTER) else []
        self.filters = self.filters[len(out):] if out else []
        while (self.planned or self.queries and len(self.sent) < self.search_room) and len(out) < room:
            query = (self.planned or self.queries).pop(0)
            if query in self.sent:
                continue
            self.sent.add(query)
            self.searched.append(query)
            out.append(StoreSession.call(SEARCH, query=" ".join(query.replace('"', " ").split()), k=10, in_stock=True))
        return out

    def stale(self) -> bool:
        log = self.catalog.fresh_log[-STALE_TURNS:]
        return len(log) >= STALE_TURNS and all(new < STALE_SHARE * max(1, shown) for new, shown in log)

    def plan_searches(self, why: str = "") -> List[str]:
        if (self.search_asks >= SEARCH_ROUNDS or not self.desk.can_think() or self.clock.late() or self.session.looking_room() <= TURNS_KEPT + 2
                or self.planned_turn == self.session.turn):
            return []
        self.search_asks += 1
        self.planned_turn = self.session.turn
        seen = list(dict.fromkeys(str(p.get("title") or "")[:90] for p in self.catalog.pages.values()))[-25:]
        fitting = any(k not in self.sieve.gone for k in self.sieve.ranked())
        text = (f"{self.order.state_text()}\n\nSearches tried:\n" + "\n".join(self.searched[-40:])
                + ("\n\nTitles seen:\n" if fitting else "\n\nTitles seen (none meets every requirement):\n") + "\n".join(seen)
                + (f"\n\n{why}" if why else ""))
        answers = self.desk.ask_all(SEAT_SEARCHES, text)
        lists = [[q for q in self.desk.listed_fields(answer)["queries"] if isinstance(q, str) and q.strip()][:12] for answer in answers]
        taken = {Text.word_set(q) for q in list(self.sent) + self.planned}
        out = []
        for place in range(max((len(one) for one in lists), default=0)):
            for one in lists:
                query = Text.lowered(" ".join(one[place].split())[:QUERY_CHARS]) if place < len(one) else ""
                words = Text.word_set(query)
                if words and words not in taken:
                    taken.add(words)
                    out.append(query)
        self.session.note(f"new searches from {len(lists)} writers: {out}")
        return out

    def send_planned(self) -> bool:
        spent = False
        for _ in range(PLAN_TURNS):
            if not self.planned or self.session.over or self.session.looking_room() <= TURNS_KEPT + 1 or self.clock.late():
                break
            half = self.session.group_size // 2
            opens = self.to_open(half * COMPARE_SIZE)[:half]
            searches = self.next_searches(self.session.group_size - len(opens))
            if not searches:
                break
            self.session.send(opens + searches)
            self.reader.hear_quietly()
            self.judge.settle()
            spent = True
        if spent and not self.session.over and self.session.looking_room() > TURNS_KEPT and not self.clock.late():
            opens = self.to_open(self.session.group_size * COMPARE_SIZE, allowance=len(self.catalog.pages) + 60)
            if opens:
                self.session.send(opens[: self.session.group_size])
                self.reader.hear_quietly()
            self.judge.settle()
        return spent

    def rethink_searches(self, why: str = "") -> bool:
        if (self.search_asks >= SEARCH_ROUNDS or self.session.looking_room() <= TURNS_KEPT + 2 or self.clock.late() or not self.desk.can_think()
                or self.planned_turn == self.session.turn):
            return False
        planned = self.plan_searches(why)
        taken = {Text.word_set(q) for q in list(self.sent) + self.planned + planned}
        extra = []
        for query in self.shelf_queries(4) + self.kin_queries():
            query = Text.lowered(" ".join(str(query or "").split())[:QUERY_CHARS])
            if query and Text.word_set(query) not in taken and len(extra) < 6:
                taken.add(Text.word_set(query))
                extra.append(query)
        if not planned and not extra:
            return False
        self.planned = planned + self.planned + extra
        return self.send_planned()

    def round_searches(self, room: int, fitting: List[Any], enough: int) -> List[Dict[str, Any]]:
        if self.fresh_looks <= 0 and not self.planned and self.stale():
            self.planned = self.plan_searches("The latest searches brought back mostly listings already seen.")
        told_new = self.shelf_queries(8) if self.fresh_looks > 0 and len(fitting) < enough else []
        if told_new:
            self.fresh_looks -= 1
            named = [q for q in (Text.lowered(" ".join(str(v).split())[:QUERY_CHARS]) for v in self.printed_queries() + self.near_kin_queries() + self.value_queries()) if q and q not in self.sent]
            named = list(dict.fromkeys(named))[: room // 2]
            self.add_queries(told_new, first=True)
            self.queries = named + [q for q in self.queries if q not in named]
            return self.next_searches(room)
        self.add_queries(self.kin_queries(), first=True)
        self.add_queries(self.printed_queries(), first=True)
        if len(fitting) < enough:
            self.add_queries(self.variant_queries(), first=True)
        if len(self.queries) < room // 2:
            self.add_queries(self.shelf_queries(6))
        searches = [] if self.planned else self.shelf_filters(room // 2)
        return searches + self.next_searches(room - len(searches))

    @staticmethod
    def titled(title: Set[str], requirement: Dict[str, Any]) -> bool:
        forms = [requirement["value"]] + list(requirement.get("written") or []) + list(requirement.get("alike") or [])
        return any(words and words <= title for words in map(Text.stems, forms))

    def kin_marks(self) -> Tuple[Set[str], Set[str]]:
        fitting = [k for k in self.judge.verdicts if self.sieve.fits_words(k)]
        titles = {self.catalog.title(k) for k in fitting} | self.variant_probed
        return titles, {k[1].rsplit("-", 1)[0] for k in fitting if "-" in k[1]}

    def near_found(self, key: Key) -> bool:
        tried = self.episode.near_sent
        return bool(tried) and not tried.isdisjoint(self.catalog.found_by.get(key[0]) or ())

    def past_best(self, key: Key) -> bool:
        return self.episode.stand_in is not None and self.episode.climb_best is not None and self.episode.row_beyond_best(key)

    def row_score(self, key: Key, kin: Tuple[Set[str], Set[str]]) -> float:
        row = self.catalog.rows.get(key) or {}
        title = Text.stems(row.get("title"))
        score = 4.0 if key in self.catalog.shelf else 0.0
        for requirement in self.order.requirements:
            if self.titled(title, requirement):
                score += 3
            elif Text.stems(requirement["value"]) & title:
                score += 1
        score += len({Text.singular(w) for w in self.item_words()} & title)
        if self.near_found(key):
            score += 6
        if self.past_best(key):
            score += 8
        titles, skus = kin
        if Text.lowered(row.get("title")) in titles or ("-" in key[1] and key[1].rsplit("-", 1)[0] in skus):
            score += 20
        return score + (50 if self.order.listed and key in self.order.listed else 0)

    def names_the_change(self, key: Key, named: List[Set[str]]) -> bool:
        title = Text.stems((self.catalog.rows.get(key) or {}).get("title"))
        return next((True for words in named if words.issubset(title)), False)

    def to_open(self, limit: int, allowance: Optional[int] = None) -> List[Dict[str, Any]]:
        room = self.open_room if allowance is None else allowance
        pages = self.catalog.pages
        reach = [k for k in self.catalog.row_order if k[0] not in pages and (self.sieve.affordable(k) or self.sieve.just_over(k, OVER_OPENED))]
        if self.order.listed:
            reach = [k for k in self.order.listed if k[0] not in pages] + [k for k in reach if k in self.order.listed]
        since = self.order.changed_at
        named = [words for words in (Text.stems(r["value"]) for r in self.sieve.needs_changed() if not re.search(r"\d", r["value"])) if words] if since else []
        kin = self.kin_marks()

        def lead(key: Key) -> Tuple[bool, float]:
            fresh = bool(since) and (self.catalog.shown_at.get(key, 0) >= since or self.names_the_change(key, named))
            return not fresh, (0 if self.sieve.affordable(key) else 2) - self.row_score(key, kin)

        ranked = sorted(dict.fromkeys(reach), key=lead)
        most = min(limit, READ_CALLS * COMPARE_SIZE)
        ids = list(dict.fromkeys(k[0] for k in ranked))[: max(0, min(most, room - len(pages)))]
        if len(ids) < most and len(pages) < room + PAGE_SPARE:
            spare = [k[0] for k in ranked if k[0] not in ids and self.sieve.affordable(k) and self.carries_all(k)]
            ids += list(dict.fromkeys(spare))[: min(most - len(ids), room + PAGE_SPARE - len(pages))]
        return self.reads(ids)

    def carries_all(self, key: Key) -> bool:
        if not self.order.requirements:
            return False
        title = Text.stems((self.catalog.rows.get(key) or {}).get("title"))
        return all(self.titled(title, r) for r in self.order.requirements)

    def reads(self, ids: List[str], view_cap: Optional[int] = None) -> List[Dict[str, Any]]:
        if self.session.has(COMPARE):
            return [StoreSession.call(COMPARE, product_ids=ids[i:i + COMPARE_SIZE]) for i in range(0, len(ids), COMPARE_SIZE)]
        return [StoreSession.call(VIEW, product_id=i) for i in ids[:view_cap]]

    def rows_for(self, key: Key) -> List[Dict[str, Any]]:
        weak = [r for r in self.order.requirements if self.sieve.reliance(key, r) < SURE]
        if not weak:
            return []
        found = [k for k in self.catalog.row_order if k[0] not in self.catalog.pages and self.sieve.affordable(k)
                 and any(self.titled(Text.stems((self.catalog.rows.get(k) or {}).get("title")), r) for r in weak)]
        ids = list(dict.fromkeys(k[0] for k in found))[: READ_CALLS * COMPARE_SIZE]
        return self.reads(ids, READ_CALLS) if ids else []

    def widen(self) -> None:
        self.widened = True
        for requirement in self.order.requirements:
            if not self.desk.can_think():
                break
            self.widen_value(requirement)
        self.session.note(f"widened: {[(r['value'], r.get('written'), r.get('alike')) for r in self.order.requirements]}")

    def widen_value(self, requirement: Dict[str, Any]) -> None:
        asked = (Text.lowered(requirement["property"]), Text.lowered(requirement["value"]))
        if asked in self.widened_needs:
            return
        self.widened_needs.add(asked)
        answer = self.desk.ask(SEAT_WORDS, f"Item: {self.order.item}\nProperty: {requirement['property']}\nValue: {requirement['value']}") or {}
        words = [str(w).strip() for w in answer.get("words") or [] if str(w).strip()][:6]
        figures = set(re.findall(r"\d+(?:\.\d+)?", requirement["value"]))
        spelt = [w for w in words if figures and figures <= set(re.findall(r"\d+(?:\.\d+)?", w))]
        for name, found in (("written", spelt), ("alike", [w for w in words if w not in spelt])):
            if found:
                requirement[name] = list(dict.fromkeys(list(requirement.get(name) or []) + found))
        others = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if r is not requirement)
        head = (self.item_words() or [""])[-1]
        spelled = [Text.closed_up(word) for word in words[:3]]
        self.add_queries([f"{others} {word} {self.order.item}" for word in spelled] + [f"{others} {word} {head}" for word in spelled[:2]]
                         + [f"{others} {word}" for word in spelled[:2] if others], first=True)

    def sibling_searches(self, keys: List[Key], room: int, whole: bool = False) -> List[str]:
        every = " ".join(self.values())
        out: List[str] = []
        for key in keys:
            title = self.catalog.title(key)
            if whole and title and len(out) < room:
                query = Text.lowered(f"{every} {' '.join(Text.word_list(title))}"[:QUERY_CHARS])
                if query not in self.sent and query not in out:
                    self.sisters_done.add(title)
                    self.sent.add(query)
                    self.searched.append(query)
                    out.append(query)
                continue
            if not title or title in self.sisters_done or len(out) >= room:
                continue
            self.sisters_done.add(title)
            out.append(Text.lowered(f"{every} {' '.join(Text.word_list(title)[:12])}"[:QUERY_CHARS]))
        return out

    def option_miss(self, key: Key, requirement: Dict[str, Any]) -> bool:
        matcher = self.matcher
        options = str(self.catalog.options(key) or "")
        if matcher.kind(requirement) == "amount":
            same, others = matcher.amounts(self.catalog.title(key), requirement)
            return len(same | others) >= 2 or (bool(options.strip()) and (matcher.other_amount(options, requirement)
                                                                          or matcher.named_otherwise(options, requirement)))
        if not options.strip() or matcher.plain(key, requirement) >= 1:
            return False
        return (matcher.options_name_other(key, requirement) or matcher.options_material(options, requirement) == -1
                or matcher.named_as.get((key, requirement["property"], requirement["value"])) == "other")

    def option_sisters(self) -> List[Key]:
        out = []
        for key in self.sieve.near_misses():
            verdict = self.judge.verdict(key)
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            if not verdict.get("kind_ok") or len(met) < len(self.order.requirements) or all(met):
                continue
            missed = [r for x, r in zip(met, self.order.requirements) if not x]
            named = [self.option_miss(key, r) for r in missed]
            if any(named) and all(n or (not self.matcher.gainsaid(key, r) and (self.matcher.kind(r) != "fact" or self.matcher.plain(key, r) >= 0))
                                  for n, r in zip(named, missed)):
                out.append(key)
        return out

    def after_change_searches(self) -> None:
        near = ([k for k in self.sieve.ranked() if k not in self.sieve.gone]
                + [k for k in self.sieve.near_misses() if k not in self.sieve.gone][:6])
        found = self.sibling_searches(list(dict.fromkeys(near)), max(1, self.session.group_size // 2))
        amounts = [Text.lowered(q) for q in self.new_amount_queries() if Text.lowered(q) not in self.sent]
        found = list(dict.fromkeys(found[:2] + amounts + found[2:]))
        if found:
            self.planned = found + self.planned


QUESTIONS_FIELDS = Schema.fields({
    "compared": {"type": "string", "description": "The property that the request's way of comparing fitting items is about ('the longest' is about the length), in plain words; empty when it gives none."},
    "reasons": {"type": "array", "maxItems": 2,
                "description": "One entry for each reason for buying the request gives, at most two, in the request's order; a single entry with an empty reason when it gives none.",
                "items": Schema.fields({
                    "reason": {"type": "string", "description": "The use or the person, in the request's own words; never how fitting items are compared, never a requirement it spells out."},
                    "bears_on": {"type": "string", "enum": ["appearance", "quantity", "dimension", "power", "supply", "workload", "decided", "told", "unstated"],
                                 "description": "Which of the KINDS the reason is."},
                    "ask": Schema.strings("Four to six properties to ask about for this reason, the most likely first, each one to three plain words."),
                    "pieces_weight": Schema.strings("For a quantity reason only: two entries, first the property that gives the number of pieces, then the property that gives the weight, each named as it is in ask; empty for any other kind.")},
                    ["reason", "bears_on", "ask"])},
    "labels": Schema.strings("Each fact label shown above that names a property of the item itself, written '<the label exactly as shown> = <the property as a person reads it>': the label's words apart, every word kept, a word written short spelled out in full, a label like <x>_type or type_of_<x> read as '<x> type', no unit and no value. Leave out every label about who makes or sells the item (a brand, a model, a series), a guarantee, its condition, an id or a link, a description, or how the page is laid out."),
    "measures": Schema.strings("One entry per unit under the amounts that measures something about the item itself, in the form '<the unit exactly as shown> = <what a figure in it measures>'. The right side is one to three plain words a shopper would use, saying what is measured rather than repeating the unit's name; a unit for a number of things sold together measures a count, written as the piece count or as the count of the things grouped. A unit that measures nothing about the item gets no entry.")},
    ["compared", "reasons", "labels", "measures"])

BRIEF_QUESTIONS = """You pick the properties of the item that a shopping assistant will ask the shopper about, and their order: the assistant asks them in the order you list them.

WHAT A QUESTION CAN WIN
- The shopper wants one item and may hold back one requirement linked to one of the reasons for buying the request gives. That requirement is the value of a single property of the item.
- The shopper gives that value only to a question that names that exact property. A question about any other property, or a broad question naming no property, gets nothing back, and each empty question costs the assistant some of the shopper's regard.
- A kept-back value counts only where it tells the fitting listings apart. A property that all of them share, or that few of them state, is seldom the one.

INPUT
The request and what is known of it; the questions already put, each with its outcome; and the store's view of this kind of item: some fitting listings, the fact labels its listings carry (each with how many listings carry it and its most common values), and the units their names and options use for amounts (per unit, how many listings read use it and how many search result titles do).

OUTPUT, field by field
- compared: the property that the request's way of comparing fitting items is about.
- reasons: an entry for each reason for buying, with the kind it is and four to six properties to ask about for it, the likeliest first.
- labels: each fact label shown that names a property of the item itself, paired with that property as a person reads it.
- measures: for each unit of the amounts, what it measures.

FINDING THE REASONS FOR BUYING
- A reason is the use the item is bought for, or the person who will have it, kept in the request's own words. Take only the reasons the request states.
- Read the whole request. A reason may fill a sentence by itself, appear after a word like 'since', 'because', 'it is for' or 'the reason is', or ride on an extra clause tacked onto a sentence ('..., and it must also ...').
- Count by clause: two clauses with a reason each give two entries, even inside one sentence; a single clause gives a single entry no matter how many things it names. Each reason appears once and under one kind.
- These belong elsewhere and are no reason: the budget, the stock, any requirement the request spells out, an instruction to back the order with facts, and the way the shopper wants fitting items compared.

KINDS - decide from what the reason needs the item to be or do; the type of item plays no part
- appearance: the look of the item matters, or it has to suit a person's own taste. Ask the colour, then the material, the style, and last the pattern.
- quantity: what counts is how much it holds - building up a stock, a supply meant to last, or a package to ship or carry where its weight or the number it holds matters. Likeliest are the number of pieces in it and its weight, and after them its volume.
- dimension: the item has to fit a measured space or come in a set size. Ask the length first, then the volume; leave aside any lone side (height, width, diameter or depth) and loose words like size or dimension.
- power: the equipment that powers the item - a charger, the sockets, anything it plugs into or draws its charge from, the shopper's own such equipment included. Ask the voltage it takes, then the type of plug; any part called by that equipment's name stays off the list.
- supply: the place where it is used has only weak or limited power. Ask the power rating (the power it draws) first, then the voltage.
- workload: the item has to stand hard, non-stop or day-long use, for example in a business or any busy place. Ask its capacity (what it holds or handles at one time), then its power.
- decided: what to buy was settled outside the request, so the item is meant to match or replace something the shopper owns (apart from equipment that powers it), or to keep to a list or a plan drawn up by another person. Before anything else the assistant asks the shopper what the item is for; then name what must line up with the owned thing, the list or the plan: the item's type, named the way these listings' type labels name it, then its colour, style and material.
- told: the request reports that the person the item is for has already said or written down which item or which values to get, or that the shopper buys this very item again and again: the values needed already stand in the request. A taste the request only describes, without the values that would please it, is appearance, not told. Ask the colour first, then the properties on which these listings differ most.
- unstated: nothing in the request says why the item is bought. Ask the colour first, then the properties on which these listings differ most from one another.

BUILDING THE LIST FOR ONE REASON
1. Start from the kind's own order, in the words these listings use. When the request already fixes the first property of that order, start from the next one in that same order; the reason keeps its kind.
2. Go on with properties the listings vary in: a fact label showing several values, or a unit in which their names give several figures.
3. Leave out what the request already fixes, the property in compared under any name it goes by (when the most pieces are wanted, the number in the pack as well), the price, the stock, the category, the maker or seller, any guarantee or the item's condition, and whatever was asked already.
4. With two reasons, give each a different first property.
5. Bring every list to at least four entries, taking properties these listings differ in, so that something is left to ask when the first guesses miss.

Every appearance list, whatever the item, opens with the colour and then the material.

NAMING
- An entry holds one property, in plain words (three at most) drawn from a plain fact label; a label like <x>_type reads as '<x> type'.
- Write a label that is abbreviated or run together out in full plain words, dropping none of them.
- If the listings also have the short name as a separate label (material), prefer that one over a longer label that contains it.
- Name a measure by what it measures (its length, its weight, how many pieces, its volume) and leave its unit out.
- Write a count as '<thing> count', as in piece count, rather than as the counted word alone."""

SEAT_QUESTIONS = ModelSeat('ask_about', 'The properties of the item worth asking the shopper about.', BRIEF_QUESTIONS, QUESTIONS_FIELDS, 2048, (GLM, GLM, LUNA))


class Interviewer(Part):
    def __init__(self) -> None:
        self.questions = 0
        self.last_ask = ""
        self.awaiting_answer = False
        self.now_asking = ""
        self.now_names: List[str] = []
        self.now_reason = -1
        self.quiet_run = 0
        self.last_reply: Tuple[str, bool] = ("", False)
        self.held_turns = 0
        self.pair_pending = False
        self.pair_again = False
        self.use_asked = False
        self.plain_pending = False
        self.use_result = ""
        self.reasons: List[Dict[str, Any]] = []
        self.reasons_guessed = False
        self.to_ask: List[str] = []
        self.asked: List[str] = []
        self.reasked: Set[str] = set()
        self.history: List[Tuple[str, str]] = []
        self.answer_lines: List[str] = []
        self.found_lines: List[Tuple[str, str]] = []
        self.needs_found = 0
        self.needs_expected = 1
        self.shelf_readings = 0
        self.labels_shown: Set[str] = set()
        self.label_names: Dict[str, str] = {}
        self.unit_names: Dict[str, str] = {}
        self.compared_words: Set[str] = set()

    def queue_properties(self, names: List[str], compared: bool = False) -> None:
        fresh: List[str] = []
        taken = [Text.name_words(p) for p in self.asked + self.to_ask]
        for name in names:
            text = self.question_name(name, compared)
            words = Text.name_words(text)
            if not text or words in taken or any(words == Text.name_words(f) for f in fresh):
                continue
            beside = next((i for i, f in enumerate(fresh) if len(words) >= 2 and len(Text.name_words(f)) >= 2
                           and (words < Text.name_words(f) or Text.name_words(f) < words)), None)
            fresh.insert(len(fresh) if beside is None else beside + 1, text)
        self.to_ask += fresh

    def question_name(self, name: Any, compared: bool = False) -> str:
        raw = self.without_unit(re.sub(r"^(?:the|an?|its)\s+", "", Text.lowered(str(name).replace("_", " "))))
        text = "" if re.search(r"[&/,+]|\b(?:and|or)\b", raw) else Text.count_name(" ".join(Text.word_list(raw)))
        words = Text.name_words(text)
        if len(text.split()) > 4 or not words or "brand" in words or PURCHASE_TERMS.search(text):
            return ""
        own = Text.content_words(text)
        if any(len(own & Text.content_words(purpose)) >= 2 for purpose in self.order.purposes) or (
                not compared and own & Text.content_words(self.order.priority)):
            return ""
        fixed = [Text.name_words(r.get("property")) for r in self.order.requirements + self.order.set_aside]
        units = self.units_stated()
        stated = [said for unit, said in self.unit_names.items() if said and unit in units]
        if (any(other and (words <= other or other <= words) for other in fixed)
                or any(words <= Text.name_words(wish) for wish in self.order.wishes)
                or any(words <= Text.name_words(said) or Text.name_words(said) <= words for said in stated)):
            return ""
        return text

    @staticmethod
    def without_unit(name: str) -> str:
        found = re.fullmatch(r"(.*?[a-z0-9])\s+in\s+[a-z]+\.?", str(name).strip())
        return found.group(1) if found and Text.word_list(found.group(1)) else name

    def units_stated(self) -> Set[str]:
        forms = [form for r in self.order.requirements + self.order.set_aside for form in Matcher.forms(r)]
        return {Text.unit_word(m.group(2)) for form in forms for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}

    def open_reasons(self) -> List[int]:
        return [i for i in range(len(self.reasons)) if self.reasons[i]["state"] == "open"]

    def settled_elsewhere(self) -> List[Dict[str, Any]]:
        return [self.reasons[i] for i in self.open_reasons() if self.reasons[i]["kind"] in ELSEWHERE_REASONS]

    def tries_for(self, reason: Dict[str, Any]) -> int:
        if reason["kind"] in SURE_REASONS:
            return SURE_TRIES
        if reason["kind"] not in ELSEWHERE_REASONS:
            return LOOSE_TRIES
        return AFTER_USE_TRIES if reason["kind"] == "decided" and reason["use_tried"] and not self.order.pair_chosen else 0

    def unasked_names(self, reason: Dict[str, Any], shelf: bool = False) -> List[str]:
        left: List[str] = []
        pool = reason["names"] + (self.label_tail(reason["names"] + reason["tried"]) if shelf else [])
        taken = [Text.name_words(n) for n in self.asked]
        single = [t for t in taken if len(t) == 1]
        for text in (self.question_name(n, compared=True) for n in pool):
            words = Text.name_words(text)
            if text and words not in taken and not any(t < words for t in single) and all(words != Text.name_words(o) for o in left):
                left.append(text)
        return left

    def next_question(self) -> str:
        self.now_names, self.now_asking, self.now_reason = [], "", -1
        if not self.reasons:
            self.guess_reasons()
        if self.order.pair_chosen and sum(1 for r in self.order.requirements if r.get("chosen")) == 1:
            for reason in self.settled_elsewhere():
                reason["state"] = "empty"
        if not self.use_asked and any(not reason["use_tried"] for reason in self.settled_elsewhere()):
            return self.ask_use()
        for index in sorted(self.open_reasons(), key=lambda i: (len(self.reasons[i]["tried"]), i)):
            reason = self.reasons[index]
            budget = self.tries_for(reason) - len(reason["tried"])
            left = self.unasked_names(reason, shelf=reason["kind"] not in ELSEWHERE_REASONS) if budget > 0 else []
            if left:
                reason["tried"].append(left[0])
                self.asked.append(left[0])
                self.now_names, self.now_asking, self.now_reason = left[:1], left[0], index
                return ASK_PROPERTY.format(Text.spoken(left[0]))
            if reason["kind"] == "appearance" and not self.use_asked:
                reason["use_tried"] = True
                return self.ask_use()
            reason["state"] = "empty" if reason["kind"] in ELSEWHERE_REASONS else "spent"
        return ""

    def ask_use(self) -> str:
        for reason in self.settled_elsewhere():
            reason["use_tried"] = True
        return ASK_USE

    def guess_reasons(self) -> None:
        self.reasons = [self.new_reason(use, "unstated", list(self.to_ask)) for use in (self.order.purposes[:2] or [""])]
        self.reasons_guessed = True
        self.carry_found()

    @staticmethod
    def new_reason(said: str, kind: str, names: List[str]) -> Dict[str, Any]:
        return {"said": said, "kind": kind, "terms": Text.content_words(said), "names": names, "tried": [], "use_tried": False,
                "state": "open"}

    def carry_found(self) -> None:
        if self.use_asked:
            for reason in self.reasons:
                if reason["kind"] in ELSEWHERE_REASONS:
                    reason["use_tried"] = True
        for line, question in self.found_lines:
            self.close_met(line, -1, question)
        if self.use_result == "nothing":
            self.close_after_use()

    def put(self, question: str) -> Dict[str, Any]:
        self.last_ask = question
        self.pair_pending = bool(self.order.pair_question) and question == self.order.pair_question
        self.use_asked = self.use_asked or question == ASK_USE
        self.questions += 1
        self.awaiting_answer = True
        return StoreSession.message(question)

    def listen(self) -> Tuple[bool, bool]:
        if self.awaiting_answer and not self.catalog.heard:
            self.awaiting_answer = False
            self.answered("", 0, spoke_of_else=False)
        return self.reader.hear()

    def wants_to_ask(self) -> bool:
        if self.quiet_run >= QUIET_STOP_ROUNDS or (not self.open_reasons() if self.reasons else self.needs_found >= self.needs_expected):
            return False
        return (self.questions < ASK_CAP and self.session.has(MESSAGE) and not self.session.over
                and self.session.asking_room() > TURNS_KEPT + 2 and not self.clock.late())

    def shelf_properties(self) -> str:
        pages = self.catalog.shelved_pages()
        fitting = [k for k in self.judge.verdicts if self.sieve.fits_words(k) and self.sieve.affordable(k)]
        shown, titles = [], set()
        for key in fitting + [k for k in self.judge.verdicts if k not in fitting and (self.judge.verdicts[k] or {}).get("kind_ok")]:
            sold_as = (self.catalog.title(key), self.catalog.options(key))
            if sold_as in titles or len(shown) >= 12:
                continue
            if len(shown) >= 4 and key not in fitting:
                break
            titles.add(sold_as)
            shown.append(key)
        labels: Dict[str, Dict[str, int]] = {}
        for page in pages:
            for label, value in (page.get("facts") or {}).items():
                seen = labels.setdefault(str(label), {})
                for entry in Text.entries(value)[:4]:
                    seen[entry] = seen.get(entry, 0) + 1
        ranked = sorted(labels.items(), key=lambda kv: (-(len(kv[1]) > 1), -sum(kv[1].values()), kv[0]))[:ASK_SHELF_LABELS]
        self.labels_shown = {label for label, _ in ranked}
        lines = [f"- {label} ({sum(values.values())} listings): " + ", ".join(v[:24] for v, _ in sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))[:5])
                 for label, values in ranked]
        cards = "\n".join(self.judge.card(i, key) for i, key in enumerate(shown, start=1)) or "(none read yet)"
        in_titles = self.units_in_titles()
        units = "\n".join(f"- {unit} ({count} listings read, {figures} different figures; in {in_titles.get(unit, 0)} titles of the search results)"
                          for unit, count, figures in self.shelf_units(loose=True)) or "(none)"
        return (f"Listings that meet what is known so far:\n{cards}\n\n"
                f"Fact labels on the {len(pages)} listings of this kind read:\n" + ("\n".join(lines) or "(none)")
                + f"\n\nAmounts the names and options of these listings state, by unit:\n{units}")

    def shelf_amounts(self) -> Dict[str, Tuple[Set[int], Set[float]]]:
        seen: Dict[str, Tuple[Set[int], Set[float]]] = {}
        for index, page in enumerate(self.catalog.shelved_pages()):
            text = " / ".join([Text.lowered(page.get("title"))] + [Text.lowered(v.get("options")) for v in page.get("variants") or []])
            for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", text):
                listings, figures = seen.setdefault(Text.unit_word(m.group(2)), (set(), set()))
                listings.add(index)
                figures.add(float(m.group(1)))
        return seen

    def units_in_titles(self) -> Dict[str, int]:
        titles = [Text.lowered(row.get("title")) for row in self.catalog.rows.values()]
        own = {w for w in Text.name_words(self.order.item) if len(w) >= 3}
        stated = [{Text.unit_word(m.group(2)) for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", title)}
                  for title in titles if not own or own & Text.stems(title)]
        return {unit: sum(unit in units for units in stated) for units in stated for unit in units}

    def shelf_units(self, loose: bool = False) -> List[Tuple[str, int, int]]:
        known = self.units_stated()
        least = 2 if loose else 3
        rows = [(unit, len(listings), len(figures)) for unit, (listings, figures) in self.shelf_amounts().items()
                if unit not in known and len(listings) >= least and (loose or len(figures) >= 2)]
        return sorted(rows, key=lambda row: (-row[1], row[0]))[:8]

    def shelf_labels(self) -> Dict[str, Tuple[int, Set[str], int]]:
        seen: Dict[str, Tuple[int, Set[str], int]] = {}
        for page in self.catalog.shelved_pages():
            maker = Text.lowered(page.get("brand"))
            for label, value in (page.get("facts") or {}).items():
                count, entries, made = seen.get(str(label), (0, set(), 0))
                seen[str(label)] = (count + 1, entries | set(Text.entries(value)[:4]), made + bool(maker and Text.lowered(value) == maker))
        return seen

    def fitting_keys(self) -> List[Key]:
        judged = [k for k in self.judge.verdicts if self.sieve.fits_words(k) and self.sieve.affordable(k)]
        if len({k[0] for k in judged}) >= FIT_BASE:
            return judged
        shelf = [pid for pid, page in self.catalog.pages.items() if self.catalog.in_category(page)] or list(self.catalog.pages)
        variants = [(pid, str(v.get("sku"))) for pid in shelf for v in (self.catalog.pages[pid].get("variants") or []) if isinstance(v, dict)]
        stating = [k for k in variants if self.sieve.affordable(k) and all(self.matcher.settled(k, r) for r in self.order.requirements)]
        return stating if len({k[0] for k in stating}) >= FIT_BASE else variants

    def label_split(self, label: str, keys: List[Key]) -> int:
        carriers, entries = 0, set()
        for pid in {k[0] for k in keys}:
            value = ((self.catalog.pages.get(pid) or {}).get("facts") or {}).get(label)
            if value is not None and str(value).strip():
                carriers += 1
                entries |= set(Text.entries(value)[:4])
        return carriers if len(entries) >= 2 else 0

    def colour_split(self, keys: List[Key]) -> Tuple[int, int]:
        colours: Set[str] = set()
        for page in self.catalog.shelved_pages():
            for label, value in (page.get("facts") or {}).items():
                if re.search(r"colou?r", str(label)):
                    colours |= {e for e in Text.entries(value) if re.fullmatch(r"[a-z]{3,}", e)}
            for variant in page.get("variants") or []:
                whole = Text.lowered(variant.get("options")) if isinstance(variant, dict) else ""
                if re.fullmatch(r"[a-z]{3,}", whole):
                    colours.add(Text.singular(whole))
        named: Dict[str, Set[str]] = {}
        for key in keys:
            words = {Text.singular(w) for w in Text.word_list(self.catalog.options(key))}
            for label, value in (self.catalog.page(key).get("facts") or {}).items():
                if re.search(r"colou?r", str(label)):
                    words |= set(Text.entries(value))
            if words & colours:
                named.setdefault(key[0], set()).update(words & colours)
        return len(named), len(set().union(*named.values()) if named else set())

    def unit_split(self, keys: List[Key]) -> Dict[str, int]:
        seen: Dict[str, Tuple[Set[str], Set[float]]] = {}
        for key in keys:
            text = self.catalog.title(key) + " / " + Text.lowered(self.catalog.options(key))
            for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", text):
                listings, figures = seen.setdefault(Text.unit_word(m.group(2)), (set(), set()))
                listings.add(key[0])
                figures.add(float(m.group(1)))
        return {unit: len(listings) for unit, (listings, figures) in seen.items() if len(figures) >= 2}

    def label_tail(self, ahead: List[str]) -> List[str]:
        keys = self.fitting_keys()
        spread = self.shelf_labels()
        scored: List[Tuple[int, int, str]] = []
        for label, (count, entries, made) in spread.items():
            if len(entries) < 2 or 2 * made > count or self.counts_priority(entries) or re.search(r"colou?r", label):
                continue
            if label in self.labels_shown and label not in self.label_names:
                continue
            if sum(len(e) for e in entries) > 40 * len(entries):
                continue
            name = self.label_names.get(label) or Text.label_name(label, entries)
            if not SALE_TERMS.search(name):
                scored.append((self.label_split(label, keys), count, name))
        splits = self.unit_split(keys)
        scored += [(splits.get(unit, 0), count, self.unit_names[unit]) for unit, count, _ in self.shelf_units() if self.unit_names.get(unit)]
        listings, colours = self.colour_split(keys)
        scored.append((listings if colours >= 2 else 0, 0, "colour"))
        ordered = [name for _, _, name in sorted(scored, key=lambda row: (-row[0], -row[1]))]
        ahead_words = [Text.name_words(n) for n in ahead]
        tail: List[str] = []
        for name in ordered:
            words = Text.name_words(name)
            if not words or self.compared_by_priority(name) or any(words <= w or w <= words for w in ahead_words):
                continue
            if not any(words < Text.name_words(other) for other in ordered):
                tail.append(name)
        return tail

    def read_labels(self, labels: Any) -> None:
        self.label_names = {}
        entries = [str(entry) for entry in labels] if isinstance(labels, list) else []
        spread = self.shelf_labels()
        found: List[Tuple[str, str]] = []
        for entry in entries:
            shown, _, plain = entry.partition("=")
            label = next((k for k in spread if Text.label_key(k.replace("_", " ")) == Text.label_key(shown.replace("_", " "))), None)
            if label is not None:
                found.append((label, plain))
        if not found or 2 * len(found) < len(entries):
            self.labels_shown = set()
            return
        for label, plain in found:
            own_name = Text.label_name(label, spread[label][1])
            own, said = Text.name_words(own_name), " ".join(Text.word_list(plain))
            read = Text.name_words(said)
            kept = all(w in read or ((len(w) <= 3 or not re.search(r"[aeiou]", w)) and any(Text.shortened(w, r) for r in read)) for w in own)
            self.label_names[label] = " ".join(Text.spoken(w) for w in said.split()) if said and kept and len(read) <= len(own) + 1 else own_name

    def read_measures(self, measures: Any) -> None:
        spread = self.shelf_amounts()
        for entry in measures if isinstance(measures, list) else []:
            unit, _, name = str(entry).partition("=")
            words = Text.word_list(self.without_unit(Text.lowered(name)))
            if not unit.strip() or not 1 <= len(words) <= 3 or words[0] in ("none", "nothing") or PURCHASE_TERMS.search(" ".join(words)):
                continue
            unit = Text.unit_word(Text.lowered(unit).strip())
            said = Text.count_name(" ".join(words))
            figures = spread.get(unit, (set(), set()))[1]
            if (len(words) == 1 and len(unit) >= 2 and Text.spoken(said) != said and figures and all(f == int(f) for f in figures)
                    and (Text.same_unit(unit, said) or Text.shortened(unit, said))):
                said = Text.spoken(said) + " count"
            self.unit_names[unit] = said

    def about_priority(self, name: str) -> bool:
        own = Text.content_words(self.order.item) | Text.name_words(self.order.item)
        wanted = Text.content_words(" ".join(sorted(self.compared_words))) - own
        return bool(wanted) and wanted <= Text.content_words(name) - own

    def compared_by_priority(self, name: str) -> bool:
        return bool(self.compared_words) and (Text.name_words(name) == self.compared_words or self.about_priority(name))

    def measured_on_shelf(self, name: str) -> bool:
        words = Text.name_words(name)
        return any(Text.name_words(said) == words for said in self.unit_names.values() if said)

    def counts_priority(self, entries: Set[str]) -> bool:
        said = Text.content_words(self.order.priority)
        counted = [e for e in entries if re.match(r"\d", e) and Text.content_words(e) & said]
        return bool(said) and 2 * len(counted) > len(entries)

    def counted_label(self, name: str) -> bool:
        spread = self.shelf_labels()
        return any(Text.name_words(k) == Text.name_words(name) and self.counts_priority(entries) for k, (_, entries, _) in spread.items())

    def in_full(self, name: str) -> str:
        words = Text.name_words(name)
        spread = self.shelf_labels()
        if any(Text.name_words(k) == words for k in spread):
            return name
        longer = [k for k in spread if words < Text.name_words(k) and len(Text.word_list(k.replace("_", " "))) <= 4
                  and all(len(w) >= 3 for w in Text.word_list(k.replace("_", " ")))]
        best = max(longer, key=lambda k: (spread[k][0], k), default="")
        return (self.label_names.get(best) or Text.label_name(best, spread[best][1])) if best else name

    @staticmethod
    def lead_names(kind: str) -> List[str]:
        return (["colour"] if kind == "appearance" else ["length"] if kind == "dimension" else ["voltage"] if kind == "power"
                else ["power"] if kind == "workload" else [])

    def ordered_names(self, kind: str, names: List[str]) -> List[str]:
        lead = self.lead_names(kind)
        if kind == "appearance" and names and self.measured_on_shelf(names[0]):
            lead = []
        rest: List[str] = []
        compared: List[str] = []
        for name in lead + names:
            if not self.counted_label(name):
                (compared if self.compared_by_priority(name) else rest).append(name)
        if kind == "workload" and lead and compared and Text.name_words(compared[0]) == Text.name_words(lead[0]):
            rest.insert(0, compared[0])
        elif kind in MEASURED_REASONS and rest and compared:
            rest.insert(1, compared[0])
        return rest

    def amount_lead(self, pair: Any, names: List[str]) -> List[str]:
        listed = [Text.name_words(n) for n in names]
        pair = [Text.count_name(self.without_unit(Text.lowered(e))) for e in (pair if isinstance(pair, list) else [])
                if isinstance(e, str) and e.strip()][:2]
        in_titles = self.units_in_titles()

        def shown(name: str) -> int:
            return self.titles_stating(name, in_titles)
        if len(pair) == 2 and self.compared_by_priority(pair[1]):
            stand_in = max((said for said in self.unit_names.values() if said and not self.compared_by_priority(said)
                            and Text.name_words(said) != Text.name_words(pair[0])), key=shown, default="")
            if stand_in and shown(stand_in):
                pair[1] = stand_in
                if Text.name_words(stand_in) not in listed:
                    names = names + [stand_in]
                listed.append(Text.name_words(stand_in))
        if len(pair) < 2 or any(Text.name_words(p) not in listed for p in pair):
            return names
        counts = [shown(p) for p in pair]
        self.session.note(f"piece count or weight first: {pair[0]} in {counts[0]} titles, {pair[1]} in {counts[1]}; "
                          f"units {self.unit_names}; titles {in_titles}")
        return pair + [n for n in names if all(Text.name_words(n) != Text.name_words(m) for m in pair)]

    def titles_stating(self, name: str, in_titles: Dict[str, int]) -> int:
        words = Text.name_words(name)
        near = [unit for unit, said in self.unit_names.items() if Text.name_words(said) <= words or words <= Text.name_words(said)]
        return sum(in_titles.get(unit, 0) for unit in near) if words else 0

    def size_lead(self, line: List[str]) -> List[str]:
        in_titles = self.units_in_titles()
        length, volume = (self.titles_stating(name, in_titles) for name in ("length", "volume"))
        if volume <= length or self.compared_by_priority("volume") or self.counted_label("volume"):
            return line
        self.session.note(f"volume first: in {volume} titles, length in {length}")
        return ["volume"] + [name for name in line if Text.name_words(name) != {"volume"}]

    def shelf_measures(self, names: List[str]) -> List[str]:
        in_titles = self.units_in_titles()
        measures = [said for said in self.unit_names.values() if said and not SALE_TERMS.search(said) and not self.compared_by_priority(said)]
        printed = {said: sum(in_titles.get(unit, 0) for unit, other in self.unit_names.items() if other == said) for said in measures}
        ranked = sorted(printed, key=printed.get, reverse=True)
        out: List[str] = []
        for said in ranked:
            words = Text.name_words(said)
            nested = [w for w in map(Text.name_words, names + out) if words <= w or w <= words]
            if words and not nested:
                out.append(said)
        return out

    @staticmethod
    def entry_names(entry: Dict[str, Any]) -> List[str]:
        if isinstance(entry.get("ask"), str):
            names = re.split(r"[\n;,]+", entry["ask"])
        else:
            names = entry.get("ask") if isinstance(entry.get("ask"), list) else []
        return [Text.count_name(Interviewer.without_unit(Text.lowered(n))) for n in names if isinstance(n, str) and n.strip()]

    def compared_words_in(self, compared: Set[str], entries: List[Dict[str, Any]]) -> Set[str]:
        said = [n for entry in entries for n in self.entry_names(entry)] + list(self.unit_names.values()) + list(self.shelf_labels())
        named = set().union(*(Text.name_words(s) for s in said))
        return (compared & named) or compared

    @staticmethod
    def same_reason(one: Set[str], two: Set[str]) -> bool:
        return 5 * len(one & two) >= 3 * min(len(one), len(two))

    def reasons_said(self, entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        ranked_by = Text.content_words(self.order.priority) | Text.content_words(" ".join(sorted(self.compared_words)))
        kept: List[Dict[str, Any]] = []
        kept_terms: List[Set[str]] = []
        for entry in entries:
            terms = Text.content_words(self.reason_of(entry))
            comparing = bool(ranked_by) and len(terms & ranked_by) * 2 >= len(terms)
            if terms and not comparing and not any(self.same_reason(terms, other) for other in kept_terms):
                kept.append(entry)
                kept_terms.append(terms)
        if kept or not entries:
            return kept[:2]
        none_given = dict(entries[0])
        none_given.update(reason="", bears_on="unstated")
        return [none_given]

    def reasons_agreed(self, entries: List[Dict[str, Any]], other: Any) -> List[Dict[str, Any]]:
        others = [Text.content_words(self.reason_of(e)) for e in other if isinstance(e, dict)] if isinstance(other, list) else []
        twins = [e for e in other if isinstance(e, dict)] if isinstance(other, list) else []
        purposes = [Text.content_words(p) for p in self.order.purposes]
        kept: List[Dict[str, Any]] = []
        for entry in entries:
            terms = Text.content_words(self.reason_of(entry))
            if not terms:
                kept.append(entry)
                continue
            twin = next((t for t, words in zip(twins, others) if words and self.same_reason(terms, words)), None)
            if twin is not None:
                line = dict(entry, ask=self.mean_order(self.entry_names(entry), self.entry_names(twin)))
                if str(entry.get("bears_on") or "") in ELSEWHERE_REASONS and str(twin.get("bears_on") or "") in SURE_REASONS:
                    line.update(bears_on=twin["bears_on"], pieces_weight=twin.get("pieces_weight"))
                kept.append(line)
            elif any(words and self.same_reason(terms, words) for words in purposes):
                kept.append(entry)
        return kept or entries[:1]

    def purpose_lines(self, entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        purposes = [Text.content_words(p) for p in self.order.purposes]

        def a_purpose(entry: Dict[str, Any]) -> bool:
            terms = Text.content_words(self.reason_of(entry))
            return bool(terms) and any(words and self.same_reason(terms, words) for words in purposes)
        return [entry for entry in entries if a_purpose(entry)] or entries[:1]

    @staticmethod
    def mean_order(one: List[str], two: List[str]) -> List[str]:
        tags = [[frozenset(Text.name_words(n)) for n in names] for names in (one, two)]
        union = list(dict.fromkeys(tags[0] + tags[1]))
        name_of: Dict[FrozenSet[str], str] = {}
        for tag, name in zip(tags[0] + tags[1], one + two):
            name_of.setdefault(tag, name)

        def places(tag: FrozenSet[str]) -> Tuple[int, int]:
            return (sum(row.index(tag) if tag in row else len(row) for row in tags), union.index(tag))
        return [name_of[tag] for tag in sorted(union, key=places)]

    @staticmethod
    def reason_of(entry: Dict[str, Any]) -> str:
        return re.sub(r"\s+", " ", str(entry.get("reason") or "")).strip()

    def reason_row(self, entry: Dict[str, Any]) -> Tuple[str, str, List[str]]:
        kind = str(entry.get("bears_on") or "")
        if kind not in SURE_REASONS + ELSEWHERE_REASONS:
            kind = "unstated"
        names = self.entry_names(entry)
        if kind == "quantity":
            names = self.amount_lead(entry.get("pieces_weight"), names)
        plain = kind in ("dimension", "quantity")
        line: List[str] = []
        for name in self.ordered_names(kind, names):
            name = "colour" if re.fullmatch(r"colou?rs?", name) else name if plain else self.in_full(name)
            if all(Text.name_words(name) != Text.name_words(other) for other in line):
                line.append(name)
        if kind == "dimension":
            line = self.size_lead(line)
        if kind == "power":
            line = line[:2] + self.shelf_measures(line) + line[2:]
        return self.reason_of(entry), kind, line[:ASK_PROPERTY_CAP]

    def questions_text(self) -> str:
        asked = "\n".join(f"- {question} -> {result}" for question, result in self.history) or "(nothing yet)"
        found = "; ".join(self.order.purposes) or "(none)"
        return (f"{self.order.state_text()}\n"
                f"Reasons for buying that a first pass over the request found (one may be missing, so read the request too): {found}\n\n"
                f"Already asked:\n{asked}\n\n{self.shelf_properties()}")

    def read_shelf(self) -> None:
        if self.shelf_readings >= 3 or not self.catalog.pages or not self.desk.can_think():
            return
        budgeted = [r for r in self.reasons if r["state"] == "open" and len(r["tried"]) < self.tries_for(r)]
        if self.reasons and not self.reasons_guessed and not any(len(self.unasked_names(r)) < 2 for r in budgeted):
            return
        self.shelf_readings += 1
        self.judge.settle()
        text = self.questions_text()
        answer = self.desk.ask(SEAT_QUESTIONS, text) or {}
        again = (self.desk.ask(SEAT_QUESTIONS, text) or {}) if answer and self.clock.now() <= VOTE_STOP else {}
        compared = self.compared_words = Text.name_words(Text.count_name(Text.lowered(str(answer.get("compared") or ""))))
        given = answer.get("reasons")
        entries = self.reasons_said([e for e in given if isinstance(e, dict)] if isinstance(given, list) else [])
        if again:
            entries = self.reasons_agreed(entries, again.get("reasons"))
        if self.order.purposes and entries:
            entries = self.purpose_lines(entries)
        if not entries:
            return
        self.read_labels(answer.get("labels"))
        self.read_measures(answer.get("measures"))
        self.compared_words = self.compared_words_in(compared, entries)
        rows = [self.reason_row(entry) for entry in entries]
        if self.reasons and not self.reasons_guessed:
            row_terms = [Text.content_words(said) for said, _, _ in rows]
            for index in self.open_reasons():
                terms, tried = self.reasons[index]["terms"], [Text.name_words(t) for t in self.reasons[index]["tried"]]
                nearest = sorted(enumerate(row_terms), key=lambda row: (-len(row[1] & terms), row[0] != index))[0][0]
                self.reasons[index]["names"] = [n for n in rows[nearest][2] if Text.name_words(n) not in tried]
        else:
            self.reasons = [self.new_reason(said, kind, names) for said, kind, names in rows]
            self.reasons_guessed = False
            self.carry_found()
        self.session.note(f"ask about: {[(r['said'], r['kind'], r['state']) for r in self.reasons]} -> {[r['names'] for r in self.reasons]}")

    def find_out(self) -> None:
        reading = True
        while self.wants_to_ask():
            if self.catalog.pages:
                self.read_shelf()
            if not self.catalog.pages and self.catalog.rows and self.held_turns < 2:
                self.held_turns += 1
                question = ""
            elif self.plain_pending:
                question, self.plain_pending = self.ask_use(), False
            else:
                question = self.next_question()
            if not question and (self.catalog.pages or not self.catalog.rows):
                break
            work = self.side_work(self.session.group_size - (1 if question else 0), reading)
            reading = not reading
            if not question and not work:
                break
            self.session.send(([self.put(question)] if question else []) + work)
            self.listen()

    def side_work(self, room: int, reading: bool) -> List[Dict[str, Any]]:
        work = self.planner.to_open(room * COMPARE_SIZE)[:room] if reading else []
        if not work:
            work = self.planner.shelf_filters(room // 2)
            work += self.planner.next_searches(room - len(work))
        return work or self.planner.to_open(room * COMPARE_SIZE)[:room]

    def answered(self, line: str, given: int, spoke_of_else: bool) -> None:
        question, name, at = self.last_ask, self.now_asking, self.now_reason
        self.now_reason, self.now_asking, self.now_names = -1, "", []
        repeated = bool(line) and line in self.answer_lines
        self.count_quiet(line, nothing=bool(line) and not spoke_of_else and (repeated or not given))
        if not repeated and given and not spoke_of_else:
            self.note_found(line, given, question, at)
            return
        if not repeated and spoke_of_else and question and (name or question) not in self.reasked:
            self.ask_again(question, name, at)
            return
        outcome = "no reply" if not line else "the same answer as before" if repeated else "no requirement"
        self.history.append((question, outcome))
        if question == ASK_USE:
            self.close_after_use()

    def count_quiet(self, line: str, nothing: bool) -> None:
        before, gave_nothing = self.last_reply
        self.last_reply = (line, nothing)
        found_all = self.needs_found >= max(1, len(self.order.purposes))
        quiet = not line or (nothing and found_all and bool(before) and (line == before or gave_nothing))
        self.quiet_run = self.quiet_run + 1 if quiet else 0

    def note_found(self, line: str, given: int, question: str, at: int) -> None:
        self.history.append((question, f"the shopper said: {line[:160]}"))
        self.answer_lines.append(line)
        if self.pair_pending and not self.order.pair_chosen:
            self.mark_pick(line, given)
        if self.pair_pending and any(r.get("chosen") for r in self.order.requirements[-given:]):
            self.order.pair_chosen = True
            return
        if self.pair_pending and not (self.pair_again or self.order.pair_chosen):
            self.pair_again = True
        self.needs_found += 1
        self.found_lines.append((line, question))
        if question == ASK_USE:
            self.use_result = "found"
        if question == ASK_USE and self.order.told_to_ask:
            self.needs_expected = self.needs_found
            for index in self.open_reasons():
                self.reasons[index]["state"] = "met"
        else:
            self.close_met(line, at, question)

    def mark_pick(self, line: str, given: int) -> None:
        named = [wish for wish in self.order.wishes if Text.content_words(wish) & Text.content_words(line)]
        new = self.order.requirements[-given:] if given else []
        if len(named) != 1 or not new or any(r.get("chosen") for r in new):
            return
        wish, closed = named[0], Text.closed_up(named[0]).replace(" ", "")
        picked = [r for r in new if Text.content_words(r["value"]) & Text.content_words(wish)
                  or (Text.closed_up(r["value"]).replace(" ", "") and Text.closed_up(r["value"]).replace(" ", "") in closed)]
        for r in picked:
            r["chosen"] = True
            if "brand" in Text.lowered(r["property"]):
                self.order.brand, self.order.brand_picked = self.order.pair_brand or r["value"], True
        if picked:
            self.session.note(f"the answer to the pair picks {wish!r}: {[r['value'] for r in picked]}")

    def ask_again(self, question: str, name: str, at: int) -> None:
        self.reasked.add(name or question)
        if name:
            self.asked[:] = [p for p in self.asked if p != name]
            if 0 <= at < len(self.reasons):
                self.reasons[at]["tried"][:] = [p for p in self.reasons[at]["tried"] if p != name]
                self.reasons[at]["names"].insert(0, name)
        elif question == ASK_USE:
            self.plain_pending, self.use_asked = True, False

    def close_after_use(self) -> None:
        self.use_result = self.use_result or "nothing"
        for reason in self.reasons:
            if reason["state"] != "open" or not reason["use_tried"]:
                continue
            if reason["kind"] not in ELSEWHERE_REASONS:
                reason["state"] = "spent"
            elif reason["kind"] == "told" or self.order.pair_chosen or not self.tries_for(reason):
                reason["state"] = "empty"

    def close_met(self, line: str, at: int, question: str) -> None:
        live = self.open_reasons()
        if not live:
            return
        said = Text.content_words(line)
        echo = [len(said & self.reasons[i]["terms"]) for i in live]
        best = max(echo)
        pool = [i for i, shared in zip(live, echo) if shared == best] if best else live
        if at not in pool:
            at = next((i for i in pool if question == ASK_USE and self.reasons[i]["kind"] in ELSEWHERE_REASONS), pool[0])
        self.reasons[at]["state"] = "met"


UNIT_PAIR_FIELDS = Schema.fields({
    "unit": {"type": "string", "description": "The unit word, exactly as listed."},
    "amount": {"type": "number", "description": "The required amount in that unit, written as a bare number."}}, ["unit", "amount"])

UNITS_FIELDS = Schema.fields({
    "amounts": {"type": "array", "description": "One entry per required amount.", "items": Schema.fields({
        "number": {"type": "integer", "description": "The required amount's number in the list."},
        "same": {"type": "array", "description": "Every listed word that is a unit for the kind of measure the required amount is, each with the amount worked out in that unit.",
                 "items": UNIT_PAIR_FIELDS},
        "more": {"type": "array", "description": "At most six further units that sellers commonly print for this measure and the list lacks, each with the amount worked out in it.",
                 "items": UNIT_PAIR_FIELDS, "maxItems": 6},
        "counts_items": {"type": "boolean", "description": "Whether the amount is a number of items or pieces instead of a measured quantity."}},
        ["number", "same", "more", "counts_items"])}}, ["amounts"])

BRIEF_UNITS = """You restate a shopper's amounts in a store's own units for a shopping assistant. A shopper wants one item with a set amount of one of its properties - its capacity or weight, the power it draws, a length or another measure of it, or how many pieces it comes with - and gives that amount in a unit of their choosing. The store's listings print every amount in units the store has chosen, and the assistant can hold a listing up only against the figures printed on it.

WHAT YOU ARE GIVEN
The item, the numbered required amounts, and two lists of the store's own words: every word that follows a figure in a title, a variant's name or a fact; and the closing word of each fact label whose value is a figure alone (such a label often ends in its figure's unit). Most of these words belong to other measures or are no unit at all. For each required amount, pick the words that are its own measure's units, and work the amount out in each.

WHAT YOU RETURN
- amounts: one entry per required amount, under its number:
  same - each listed word that is a unit for the kind of measure the required amount is, with the amount worked out in that unit. Do the conversion exactly and keep every decimal it gives: a figure rounded off is a different amount. List the shopper's own unit here too, with the amount just as the shopper gave it. Each spelling, plural or short form of a unit in the list is an entry by itself. No other word goes in.
  more - at most six further units that sellers commonly print for this measure and the list lacks, each with the amount worked out in it likewise.
  counts_items - true when the amount is a number of items or pieces, false when it is a measured quantity.

RULES
1. One measure only. Take each word at face value, as the simple unit it stands for: a unit of another dimension never counts, not even where its square or cube would give this quantity; nor does a unit of some other measure count just because the figure beside it is the required one.
2. A number of items. Only the shopper's own word for what is counted, in any spelling, counts: a word for several items taken together, or for one sort of item, counts a different thing. Where the word after a figure names only a model, a feature or a size label, it is no unit.
3. Copying. Write each word exactly as the list gives it, and give each amount as a bare number.
4. Doubt. Leave out any word you cannot be certain is a unit of exactly this measure.
One entry per required amount."""

SEAT_UNITS = ModelSeat('units', "Each required amount in the store's own units.", BRIEF_UNITS, UNITS_FIELDS, 2048, (GLM, GLM, LUNA))


class Matcher(Part):
    def __init__(self) -> None:
        self.lenient = False
        self.named_as: Dict[Tuple[Any, ...], str] = {}
        self.read_cache: Dict[Any, Any] = {}
        self.read_stamp: Tuple[Any, ...] = ()
        self.label_cache: Dict[Tuple[Any, ...], Any] = {}
        self.label_cache_at: Tuple[Any, ...] = ()
        self.part_cache: Dict[str, Any] = {}
        self.filed_cache: Dict[str, Tuple[Tuple[int, bool], Set[str]]] = {}
        self.unit_reads: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.unit_words_cache = ((), [], [])
        self.unit_version = 0
        self.unit_calls = 0

    def remembered(self, name: str, key: Key, requirement: Dict[str, Any], work: Any) -> Any:
        stamp = self.reading_stamp()
        if self.read_stamp != stamp:
            self.read_cache.clear()
            self.read_stamp = stamp
        tag = (name, key, repr(sorted(requirement.items())))
        if tag not in self.read_cache:
            self.read_cache[tag] = work()
        return self.read_cache[tag]

    def reading_stamp(self) -> Tuple[Any, ...]:
        return (self.catalog.page_writes, self.catalog.named_shelf(), self.order.category, self.order.item, self.lenient, self.unit_version)

    @staticmethod
    def spelt(requirement: Dict[str, Any]) -> Tuple[Any, ...]:
        spellings = tuple(tuple(str(w) for w in requirement.get(field) or []) for field in ("written", "alike", "store"))
        return (str(requirement["value"]),) + spellings + (bool(requirement.get("filed")),)

    @staticmethod
    def forms(requirement: Dict[str, Any], loose: bool = False) -> Set[str]:
        return set(Matcher.kept_forms(requirement, loose))

    @staticmethod
    def kept_forms(requirement: Dict[str, Any], loose: bool = False) -> FrozenSet[Any]:
        tag = ("forms",) + Matcher.spelt(requirement) + (loose,)
        done = Text.memo.get(tag)
        if done is None:
            done = Text.memo[tag] = frozenset(Matcher._forms(requirement, loose))
        return done

    @staticmethod
    def _forms(requirement: Dict[str, Any], loose: bool) -> Set[str]:
        spellings = list(requirement.get("written") or [])
        store = [str(w) for w in requirement.get("store") or []]
        if requirement.get("filed"):
            written = spellings + list(requirement.get("alike") or []) if loose else [requirement["value"]] + store
        elif re.search(r"\d", requirement["value"]):
            if re.search(r"\d\s*[a-z]", Text.lowered(requirement["value"])):
                spellings = [form for form in spellings if not re.fullmatch(r"[\d.,\s]+", str(form).strip()) and re.search(r"\d", str(form))
                             and Text.same_amount(requirement["value"], form)]
            written = list(requirement.get("alike") or []) if loose else [requirement["value"]] + spellings + store
        else:
            close = [form for form in spellings if SequenceMatcher(None, Text.lowered(form), Text.lowered(requirement["value"])).ratio() >= 0.75
                     and len(Text.closed_up(str(form))) >= len(Text.closed_up(requirement["value"])) - 1]
            written = [form for form in spellings if form not in close] + list(requirement.get("alike") or []) if loose else [requirement["value"]] + close + store
        return {" ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(form))) for form in written} - {""}

    def forms_under(self, requirement: Dict[str, Any], label: str) -> FrozenSet[Any]:
        base = self.kept_forms(requirement)
        whole = bool(base & self.filed_under(label))
        tag = ("under", base, label, whole)
        done = Text.memo.get(tag)
        if done is None:
            done = Text.memo[tag] = frozenset(self._forms_under(base, label, whole))
        return done

    def _forms_under(self, base: FrozenSet[Any], label: str, whole: bool) -> Set[str]:
        named = Text.name_words(label) | {"at", "the", "of", "a", "an", "in", "on", "for", "with", "its"}
        out = set(base)
        if whole:
            return out
        for form in list(out):
            words = form.split()
            kept = [w for w in words if not any(Text.same_word(w, n) for n in named)]
            if kept and len(kept) < len(words):
                out.add(" ".join(kept))
        return out

    def filed_under(self, label: str) -> Set[str]:
        pages = self.catalog.pages
        shelved = self.catalog.any_shelved()
        cached = self.filed_cache.get(label)
        if cached and cached[0] == (len(pages), shelved):
            return cached[1]
        found = {entry for page in pages.values() if not shelved or self.catalog.in_category(page)
                 for entry in Text.entries((page.get("facts") or {}).get(label))}
        self.filed_cache[label] = ((len(pages), shelved), found)
        return found

    @staticmethod
    def states(text: Any, requirement: Dict[str, Any]) -> bool:
        entries = {" ".join(Text.singular(w) for w in Text.word_list(reading(part))) for part in re.split(r"[,;/|]+|\s+-\s+", Text.lowered(text)) for reading in (Text.lowered, Text.closed_up)}
        return bool(entries & Matcher.forms(requirement))

    def picks_kind(self, requirement: Dict[str, Any]) -> Optional[Set[str]]:
        if re.search(r"\d", requirement["value"]):
            return None
        words = Text.content_words(requirement["value"])
        kinds = [Text.content_words(part) for name in (self.order.item, self.catalog.named_shelf())
                 for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", Text.lowered(name)) if Text.content_words(part)]
        if len(kinds) < 2 or not words or all(kind <= words for kind in kinds):
            return None
        return next((kind for kind in kinds if words <= kind), None)

    def kind(self, requirement: Dict[str, Any]) -> str:
        if re.search(r"\d", requirement["value"]):
            return "amount"
        name = Text.lowered(requirement["property"])
        if re.search(r"colou?r", name):
            return "colour"
        if "material" in name:
            return "fact" if self.part_labels(requirement) else "material"
        return "fact"

    def part_labels(self, requirement: Dict[str, Any]) -> Set[str]:
        stamp = (requirement["property"], len(self.catalog.pages))
        cached = self.part_cache.get(requirement["property"])
        if cached and cached[0] == stamp:
            return cached[1]
        wanted = Text.name_words(requirement["property"])
        part = wanted - Text.name_words("material type")
        found: Set[str] = set()
        if part:
            for page in self.catalog.pages.values():
                for label in page.get("facts") or {}:
                    have = Text.name_words(label)
                    if have and have <= wanted and have & part:
                        found.add(str(label))
        self.part_cache[requirement["property"]] = (stamp, found)
        return found

    def entry_says(self, entry: str, requirement: Dict[str, Any], label: str, loose: bool = False) -> bool:
        forms = self.kept_forms(requirement, loose=True) if loose else self.forms_under(requirement, label)
        tag = ("entry says", entry, forms)
        if tag not in Text.memo:
            have = entry.split()
            Text.memo[tag] = any(all(any(Text.same_word(n, h) for h in have) for n in form.split()) for form in forms)
        return Text.memo[tag]

    def entry_is(self, entry: str, requirement: Dict[str, Any], label: str) -> bool:
        kept = Text.memo.get(("kept", entry, label))
        if kept is None:
            named = Text.name_words(label)
            kept = Text.memo[("kept", entry, label)] = " ".join(w for w in entry.split() if not any(Text.same_word(w, n) for n in named)) or entry
        forms = self.forms_under(requirement, label)
        if entry in forms or kept in forms:
            return True
        return any(len(said.split()) == len(form.split()) and all(Text.same_word(a, b) for a, b in zip(said.split(), form.split()))
                   for said in {entry, kept} for form in forms if not re.search(r"\d", form))

    def own_labels(self, requirement: Dict[str, Any]) -> Tuple[Set[str], Set[str], Set[str]]:
        pages = self.catalog.pages
        if self.label_cache_at != (len(pages), self.catalog.named_shelf()):
            self.label_cache, self.label_cache_at = {}, (len(pages), self.catalog.named_shelf())
        stamp = (requirement["property"], requirement["value"], tuple(str(w) for w in requirement.get("written") or []),
                 tuple(str(w) for w in requirement.get("store") or []), tuple(str(w) for w in requirement.get("alike") or []),
                 bool(requirement.get("filed")))
        cached = self.label_cache.get(stamp)
        if cached is not None:
            return cached
        wanted = Text.name_words(requirement["property"])
        kind = self.kind(requirement)
        shelf = self.catalog.shelved_pages()
        written = " ".join(Text.word_list(requirement["property"]))
        tiers: List[Set[str]] = [set(), set(), set(), set()]
        units = {m.group(2) for form in self.forms(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
        stated: Dict[str, int] = {}
        for page in shelf:
            for label, value in (page.get("facts") or {}).items():
                have = Text.name_words(label)
                if wanted and have:
                    if " ".join(Text.word_list(str(label).replace("_", " "))) == written:
                        tiers[0].add(str(label))
                    elif have == wanted:
                        tiers[1].add(str(label))
                    elif have <= wanted or wanted <= have:
                        tiers[2 if have.symmetric_difference(wanted) <= units else 3].add(str(label))
                entries = Text.entries(value)
                if len(entries) == 1 and self.entry_is(entries[0], requirement, str(label)):
                    stated[str(label)] = stated.get(str(label), 0) + 1
        related = next((tier for tier in tiers if tier), set())
        if not related and len(wanted - {"type", "kind"}) >= 1:
            figures = bool(re.search(r"\d", requirement["value"]))
            for page in shelf:
                for label, value in (page.get("facts") or {}).items():
                    have = Text.name_words(label) - {"type", "kind"}
                    if (have & (wanted - {"type", "kind"})) and any(bool(re.search(r"\d", e)) == figures and (not figures or re.search(r"\d\s*[a-z]", e))
                                                                   for e in Text.entries(value)):
                        related.add(str(label))
        if kind != "amount":
            related = set().union(*tiers)
            if "material" in Text.lowered(requirement["property"]) and self.part_labels(requirement):
                related = self.part_labels(requirement)
        most = max(stated.values(), default=0)
        inferred: Set[str] = set()
        if kind != "colour" and (kind == "amount" or not related or not wanted - {"type", "kind"}) and not any(stated.get(label) for label in related):
            inferred = {label for label, count in stated.items() if count >= 2 and 3 * count >= most}
        words: Set[str] = set()
        for page in shelf:
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    words |= {entry for entry in Text.entries(value) if " " not in entry}
            if kind == "colour":
                for variant in page.get("variants") or []:
                    words |= {entry for entry in Text.entries(variant.get("options")) if re.fullmatch(r"[a-z]{3,}", entry)}
        answer = (related, inferred, words)
        self.label_cache[stamp] = answer
        return answer

    def named_facts(self, page: Dict[str, Any], requirement: Dict[str, Any]) -> List[Key]:
        related, inferred, _ = self.own_labels(requirement)
        return [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if str(label) in related or str(label) in inferred]

    @staticmethod
    def refused(requirement: Dict[str, Any], text: Any) -> bool:
        refused = requirement.get("refused")
        return bool(refused) and " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(text))) in refused

    @staticmethod
    def says(text: Any, requirement: Dict[str, Any], loose: bool = False) -> bool:
        have = {Text.singular(w) for reading in (Text.lowered(text), Text.closed_up(text)) for w in Text.word_list(reading)}
        return any(all(any(Text.same_word(n, h) for h in have) for n in form.split()) for form in Matcher.forms(requirement, loose))

    def amounts(self, text: Any, requirement: Dict[str, Any]) -> Tuple[Set[Tuple[float, str]], Set[Tuple[float, str]]]:
        tag = ("amounts", text if isinstance(text, str) else str(text or "")) + self.spelt(requirement) + (self.lenient, self.unit_version)
        if tag not in Text.memo:
            Text.memo[tag] = tuple(frozenset(found) for found in self._amounts(text, requirement))
        same, other = Text.memo[tag]
        return set(same), set(other)

    def _amounts(self, text: Any, requirement: Dict[str, Any]) -> Tuple[Set[Tuple[float, str]], Set[Tuple[float, str]]]:
        unit = Text.unit_word
        forms = self.forms(requirement)
        if self.lenient:
            forms |= {" ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(form))) for form in requirement.get("written") or []
                      if self.converts(requirement["value"], form)}
        wanted: Set[Tuple[float, str]] = set()
        for form in forms:
            wanted |= {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
        found = {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*([a-z]+|\")(?![a-z0-9])", Text.lowered(text))}
        units = {name for _, name in wanted}
        long_forms = {name for name in units if len(name) >= 4}

        def fits(seen: str, name: str) -> bool:
            if len(seen) >= 4 and long_forms and seen not in long_forms:
                return len(name) >= 4 and (Text.same_unit(seen, name) or SequenceMatcher(None, seen, name).ratio() >= 0.75)
            return Text.same_unit(seen, name)
        found = {pair for pair in found if any(fits(pair[1], name) for name in units)}
        same = {pair for pair in found if any(pair[0] == number and fits(pair[1], name) for number, name in wanted)}
        agreeing, refuting = self.unit_amounts(text, requirement)
        same |= agreeing
        return same, found - same if same else found | refuting

    @staticmethod
    def converts(value: str, form: Any) -> bool:
        pattern = r"(\d+(?:\.\d+)?)\s*([a-z]+|\")"
        wanted = [(float(m.group(1)), Text.unit_word(m.group(2))) for m in re.finditer(pattern, Text.lowered(value))]
        return not any(abs(float(m.group(1)) - number) < 1e-9 and not Text.same_unit(Text.unit_word(m.group(2)), name)
                       for m in re.finditer(pattern, Text.lowered(form)) for number, name in wanted)

    @staticmethod
    def unit_in_label(label: str, requirement: Dict[str, Any]) -> bool:
        units = {m.group(2) for form in Matcher.forms(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
        return bool(units & Text.name_words(label))

    def named_otherwise(self, options: Any, requirement: Dict[str, Any]) -> bool:
        named = [w for w in Text.name_words(requirement["property"]) if len(w) >= 5]
        for part in re.split(r"[/,;|]+", Text.lowered(options)):
            if not re.search(r"\d", part) or self.has_amount(part, requirement):
                continue
            if any(SequenceMatcher(None, word, name).ratio() >= 0.8 for word in re.findall(r"[a-z]{4,}", part) for name in named):
                return True
        return False

    def has_amount(self, text: Any, requirement: Dict[str, Any]) -> bool:
        same, others = self.amounts(text, requirement)
        if same or (not others and self.says(text, requirement)):
            return True
        bare = re.fullmatch(r"\d+(?:\.\d+)?", requirement["value"].strip())
        if not bare:
            return False
        named = [w for w in Text.word_list(requirement["property"]) if len(w) >= 3]
        return any(float(m.group(1)) == float(bare.group(0)) and any(Text.same_unit(m.group(2), w) for w in named)
                   for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+|\")", Text.lowered(text)))

    @staticmethod
    def written_otherwise(entry: str, requirement: Dict[str, Any]) -> bool:
        said = " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(entry)))
        return any(said == " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(form))) and not Text.same_amount(requirement["value"], form)
                   for form in requirement.get("written") or [] if re.search(r"\d", str(form)))

    def last_side(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.page(key)
        side = r"\d+(?:\.\d+)?"
        for value in (page.get("facts") or {}).values():
            sizes = [part.strip() for part in re.split(r"[,;/|]+", Text.lowered(value)) if re.search(side + r"\s*[a-z]*\s*[x×*]\s*" + side, part)]
            if len(sizes) != 1:
                continue
            found = re.fullmatch(r"((?:" + side + r"\s*(?:(?!x)[a-z]+)?\s*[x×*]\s*)+)(" + side + r")\s*([a-z]+)", sizes[0])
            if found and self.amounts(found.group(2) + found.group(3), requirement)[0] and not self.amounts(value, requirement)[1]:
                return True
        return False

    def converted_on(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.remembered("converted_on", key, requirement, lambda: self._converted_on(key, requirement))

    def _converted_on(self, key: Key, requirement: Dict[str, Any]) -> bool:
        others = []
        for form in requirement.get("written") or []:
            found = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([a-z]+|\")\s*", Text.lowered(form))
            if found and not Text.same_amount(requirement["value"], form):
                others.append((float(found.group(1)), Text.unit_word(found.group(2))))
        if not others:
            return False
        page = self.catalog.page(key)
        options = str(self.catalog.options(key) or "")
        readings = []
        for text in (options, page.get("title")):
            if self.amounts(text, requirement)[0] or self.amounts(text, requirement)[1]:
                return False
            seen = {(float(n), Text.unit_word(m.group(2))) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)*)\s*([a-z]+|\")", Text.lowered(text))
                    for n in re.findall(r"\d+(?:\.\d+)?", m.group(1))}
            mine = {(n, u) for n, u in seen if any(Text.same_unit(u, unit) for _, unit in others)}
            hits = {(n, u) for n, u in mine if any(Text.same_unit(u, unit) and abs(n - number) <= 0.025 * number for number, unit in others)}
            readings.append((mine, hits))
        (opt_mine, opt_hits), (title_mine, title_hits) = readings
        if opt_mine:
            return bool(opt_hits) and opt_mine == opt_hits and title_mine <= title_hits | opt_hits
        return bool(title_hits) and title_mine == title_hits

    def other_amount(self, text: Any, requirement: Dict[str, Any]) -> bool:
        same, others = self.amounts(text, requirement)
        return bool(others) and not same

    def figure_of(self, written: str) -> float:
        figure = str(written).replace(",", ".")
        return float(figure)

    @staticmethod
    def figures_in(text: Any) -> List[Tuple[str, str]]:
        tag = ("figure words", text if isinstance(text, str) else str(text or ""))
        if tag not in Text.memo:
            Text.memo[tag] = tuple(FIGURE_WITH_UNIT.findall(Text.lowered(tag[1])))
        return list(Text.memo[tag])

    def wanted_amount(self, requirement: Dict[str, Any]) -> Optional[Tuple[str, float]]:
        value = Text.lowered(requirement["value"])
        figures = re.findall(r"\d+(?:[.,]\d+)?", value)
        written = self.figures_in(value)
        if len(figures) == len(written) == 1:
            figure, word = written[0]
            return word, self.figure_of(figure)
        return None

    def requirement_key(self, requirement: Dict[str, Any]) -> Tuple[str, ...]:
        return tuple(Text.lowered(requirement[field]) for field in ("property", "value"))

    def units_read(self, requirement: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        reading = self.unit_reads.get(self.requirement_key(requirement)) or {}
        return reading if reading.get("same") else None

    def amount_in_unit(self, reading: Dict[str, Any], word: str, loose: bool = True) -> Optional[Tuple[bool, float]]:
        same, own = reading["same"], reading["own"]
        word = Text.lowered(word)
        if word in same:
            return word == own, same[word]
        form = Text.unit_word(word)
        known = [w for w in same if Text.unit_word(w) == form]
        if loose and not known and len(form) > 1:
            known = [w for w in same if len(Text.unit_word(w)) > 1 and Text.same_unit(form, Text.unit_word(w))]
        amounts = {same[w] for w in known}
        return (own in known, amounts.pop()) if len(amounts) == 1 else None

    def same_figure(self, written: str, own: bool, wanted: float) -> Optional[bool]:
        gap = abs(self.figure_of(written) - wanted)
        if own:
            return gap < 1e-9
        decimals = re.split(r"[.,]", written)
        step = 0.5 * 10 ** -(len(decimals[1]) if len(decimals) > 1 else 0)
        if gap <= min(step, CONVERT_SHARE * wanted) + 1e-9:
            return True
        return None if gap <= ROUNDED_SHARE * wanted else False

    def unit_amounts(self, text: Any, requirement: Dict[str, Any]) -> Tuple[Set[Tuple[float, str]], Set[Tuple[float, str]]]:
        reading = self.units_read(requirement)
        if not reading:
            return set(), set()
        read = [(figure, word, self.amount_in_unit(reading, word)) for figure, word in self.figures_in(text)]
        marks = [((self.figure_of(figure), Text.unit_word(word)), self.same_figure(figure, *told)) for figure, word, told in read if told is not None]
        return {pair for pair, mark in marks if mark is True}, {pair for pair, mark in marks if mark is False}

    def filed_amounts(self, page: Dict[str, Any], requirement: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        reading = self.units_read(requirement)
        read = [(str(label), self.fact_amount(reading, str(label), value)) for label, value in (page.get("facts") or {}).items()] if reading else []
        read = [(label, found) for label, found in read if found]
        same = [label for label, (_, agrees) in read if agrees]
        if not read or same:
            return same, []
        named = Text.name_words(requirement["property"])
        if len({measure for _, (measure, _) in read}) == 1 or any(named & Text.name_words(label.replace("_", " ")) for label, _ in read):
            return [], [label for label, _ in read]
        return [], []

    def fact_amount(self, reading: Dict[str, Any], label: str, value: Any) -> Optional[Tuple[str, bool]]:
        words = Text.word_list(label.replace("_", " "))
        lone = FIGURE_ALONE.fullmatch(Text.lowered(value))
        if lone and len(words) > 1:
            figure = lone.group(1)
            told = self.amount_in_unit(reading, words[-1], loose=False)
            words = [w for w in words if w != words[-1]]
        else:
            written = self.figures_in(value)
            if len(written) != 1 or not re.fullmatch(r"\s*%s\s?%s\s*" % tuple(map(re.escape, written[0])), Text.lowered(value)):
                return None
            figure, word = written[0]
            told = self.amount_in_unit(reading, word)
        agrees = self.same_figure(figure, *told) if told else None
        return None if agrees is None else (" ".join(Text.singular(w) for w in words), agrees)

    def states_in_units(self, text: Any, requirement: Dict[str, Any]) -> bool:
        reading = self.units_read(requirement)
        if not reading:
            return True
        told = [(figure, self.amount_in_unit(reading, word)) for figure, word in self.figures_in(text)]
        return any(self.same_figure(figure, *amount) for figure, amount in told if amount and amount[0])

    def shelf_unit_words(self) -> Tuple[List[str], List[Tuple[str, List[str]]]]:
        stamp = (len(self.catalog.pages), len(self.catalog.rows))
        if self.unit_words_cache[0] != stamp:
            self.unit_words_cache = (stamp, self.printed_units(), self.label_units())
        return self.unit_words_cache[1], self.unit_words_cache[2]

    def printed_units(self) -> List[str]:
        counts: Dict[str, int] = {}
        for word in (w for text in self.shelf_texts() for _, w in self.figures_in(text)):
            if word != "x" and len(word) < 13:
                counts[word] = counts.get(word, 0) + 1
        return [word for word, _ in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))][:UNIT_WORDS_SIZE]

    def label_units(self) -> List[Tuple[str, List[str]]]:
        spots = [(words[-1], str(label)) for page in self.catalog.pages.values() for label, value in (page.get("facts") or {}).items()
                 for words in [Text.word_list(str(label).replace("_", " "))]
                 if len(words) > 1 and re.fullmatch(r"[a-z]{1,12}", words[-1]) and FIGURE_ALONE.fullmatch(Text.lowered(value))]
        ends: Dict[str, List[str]] = {}
        for end, label in spots:
            kept = ends.get(end, [])
            if len(kept) < 3 and label not in kept:
                ends[end] = kept + [label]
        return list(ends.items())

    def shelf_texts(self) -> List[Any]:
        pages = list(self.catalog.pages.values())
        texts = [row.get("title") for row in self.catalog.rows.values()] + [page.get("title") for page in pages]
        for page in pages:
            variants = page.get("variants") or []
            texts += [variant.get("options") for variant in variants if isinstance(variant, dict)]
            texts += list((page.get("facts") or {}).values())
        return texts

    def unread_amounts(self) -> List[Dict[str, Any]]:
        read = set(self.unit_reads)
        return [r for r in self.order.requirements if self.wanted_amount(r) and self.requirement_key(r) not in read]

    def unit_check(self) -> None:
        due = self.unread_amounts() if self.catalog.pages and self.unit_calls < UNITS_CAP and self.desk.can_think() else []
        if not due:
            return
        self.unit_calls += 1
        answer = self.desk.ask(SEAT_UNITS, self.unit_text(due))
        if answer is None:
            return
        entries = self.unit_answers(answer.get("amounts"), len(due))
        for number, requirement in enumerate(due, start=1):
            reading = self.unit_reading_of(requirement, entries.get(number) or {})
            self.unit_reads[self.requirement_key(requirement)] = reading
            said = ", ".join(f"{w}={a:g}" for w, a in reading["same"].items()) or "none"
            self.session.note(f"units of {requirement['value']}: {said[:300]}")
        self.unit_version += 1

    def unit_text(self, due: List[Dict[str, Any]]) -> str:
        words, ends = self.shelf_unit_words()
        own = [self.wanted_amount(r)[0] for r in due]
        shown = ", ".join(dict.fromkeys(words + own))
        labels = "; ".join(f"{end} ({', '.join(spots)})" for end, spots in ends) or "(none)"
        lines = [f"Item: {self.order.item}", "Required amounts:"] + [f"{n}. {r['property']}: {r['value']}" for n, r in enumerate(due, start=1)]
        return "\n".join(lines) + f"\n\nWords the store prints right after figures, most printed first: {shown}\nClosing words of fact labels whose values are figures alone: {labels}"

    @staticmethod
    def unit_answers(listed: Any, count: int) -> Dict[int, Dict[str, Any]]:
        try:
            entries = json.loads(listed) if isinstance(listed, str) else listed
        except ValueError:
            entries = []
        if not isinstance(entries, list):
            return {}
        return {e["number"]: e for e in entries if isinstance(e, dict) and isinstance(e.get("number"), int) and 1 <= e["number"] <= count}

    @staticmethod
    def foreign_unit(word: str, own: str, at_figure: bool) -> bool:
        if word.isalpha() and len(word) == 1 and at_figure and not own.startswith(word):
            return True
        return word != own and own.startswith(word) and Text.unit_word(word) != Text.unit_word(own) and (len(own) <= 3 or not at_figure)

    def unit_reading_of(self, requirement: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
        own, number = self.wanted_amount(requirement) or ("", 0.0)
        if not own or entry.get("counts_items") is not False:
            return {"same": {}, "own": own}
        near = 1e-9 * max(1.0, number)
        listed = [item for item in [*(entry.get("same") or []), *(entry.get("more") or [])] if isinstance(item, dict)]
        kept: Dict[str, float] = {}
        for word, amount in ((Text.lowered(item.get("unit")), Text.money(item.get("amount"))) for item in listed):
            if re.fullmatch(r'[a-z]{1,12}|"', word) and amount is not None and word not in kept and not self.foreign_unit(word, own, abs(amount - number) <= near):
                kept[word] = amount
        told = self.amount_in_unit({"same": kept, "own": own}, own)
        if told is None or abs(told[1] - number) <= near:
            kept.setdefault(own, number)
            return {"same": kept, "own": own}
        return {"same": {}, "own": own}

    def plain(self, key: Key, requirement: Dict[str, Any]) -> int:
        return self.remembered("plain", key, requirement, lambda: self._plain(key, requirement))

    def _plain(self, key: Key, requirement: Dict[str, Any]) -> int:
        page = self.catalog.page(key)
        options = str(self.catalog.options(key) or "")
        title = page.get("title")
        kind = self.kind(requirement)
        if kind == "amount":
            for token in {w for w in Text.word_list(page.get("brand")) if re.fullmatch(r"\d+[a-z]{1,2}", w)}:
                options = re.sub(rf"(?i)(?<![a-z0-9.]){token}(?![a-z0-9])", " ", options)
                title = re.sub(rf"(?i)(?<![a-z0-9.]){token}(?![a-z0-9])", " ", str(title or ""))
        related, _, words = self.own_labels(requirement)
        own = [(label, Text.entries(value)) for label, value in self.named_facts(page, requirement)]
        singles = [(label, entries[0]) for label, entries in own if len(entries) == 1]
        lists = [(label, entry) for label, entries in own if len(entries) > 1 for entry in entries]
        stated = any(self.entry_says(entry, requirement, label) and not self.refused(requirement, entry) for label, entry in singles)
        listed = any(self.entry_says(entry, requirement, label) and not self.refused(requirement, entry) for label, entry in lists)
        value_words = {w for form in self.forms(requirement) for w in form.split()}
        elsewhere = any(self.says(value, requirement) for value in (page.get("facts") or {}).values())

        if kind == "amount":
            if self.other_amount(options, requirement) or self.named_otherwise(options, requirement):
                return -1
            number = re.search(r"\d+(?:\.\d+)?", requirement["value"])
            bare = [label for label, entry in singles if number and re.fullmatch(r"\d+(?:\.\d+)?", entry) and float(entry) == float(number.group(0))]
            if self.has_amount(options, requirement):
                return self.plain_in_options(page, options, requirement)
            by_unit, against_unit = self.filed_amounts(page, requirement)
            if against_unit:
                return 1 if self.has_amount(title, requirement) else -1
            if not by_unit and not any(self.unit_in_label(label, requirement) for label in bare) and self.sides_only(page, requirement):
                return 1
            if by_unit or any(self.unit_in_label(label, requirement) for label in bare) or any(self.has_amount(entry, requirement) for _, entry in singles):
                return 1 if self.name_lists_others(title, options, requirement) else 3
            if any(self.written_otherwise(entry, requirement) for _, entry in singles):
                return 2
            if bare:
                return 2 if self.has_amount(title, requirement) else 1
            if any(self.amounts(entry, requirement)[1] or (re.search(r"\d", entry) and self.unit_in_label(label, requirement)) for label, entry in singles):
                return -1
            if self.has_amount(title, requirement):
                return 1 if self.amounts(title, requirement)[1] else 2
            if self.other_amount(title, requirement) and not self.amounts(options, requirement)[0]:
                return -1
            for value in (page.get("facts") or {}).values():
                if self.amounts(value, requirement)[1]:
                    continue
                for entry in Text.entries(value):
                    if self.amounts(entry, requirement)[0] and len(re.findall(r"\d+(?:\.\d+)?", entry)) == 1:
                        return 2
            if self.converted_on(key, requirement) or self.last_side(key, requirement):
                return 1
            return 1 if listed or any(self.has_amount(value, requirement) for value in (page.get("facts") or {}).values()) else 0

        named_as = self.named_as.get((key, requirement["property"], requirement["value"]))
        if kind == "colour":
            wanted = self.forms(requirement)
            parts = [{Text.singular(w.strip(".")) for reading in (Text.lowered(part), Text.closed_up(part)) for w in re.split(r"[^a-z0-9.]+", reading) if w.strip(".")}
                     for part in re.split(r"[/,;|]+|\s+-\s+", options)]
            named = [part for part in parts if any(set(form.split()) <= part for form in wanted)]
            raw = [part.strip() for part in re.split(r"[/,;|]+|\s+-\s+", options)]
            if named and all(self.refused(requirement, text) for text, part in zip(raw, parts) if part in named):
                return -1
            if named:
                alone = any(not ((part & words) - value_words) and not Text.other_words(part - value_words) for part in named)
                mixed = named_as != "only" and self.mixed_colour(key, requirement)
                return 3 if alone and not mixed and named_as not in ("among", "other") else 1
            joined = [{Text.singular(w) for reading in (Text.lowered(part), Text.closed_up(part)) for w in re.split(r"[^a-z0-9.\-]+", reading) if w}
                      for part in re.split(r"[/,;|]+|\s+-\s+", options)]
            if any(set(form.split()) <= part for form in wanted for part in joined):
                return 1
            if stated:
                return 1 if options.strip() else 3
            if self.own_alike(singles, requirement):
                return 1
            if any(form.replace(" ", "") in Text.lowered(options).replace(" ", "") for form in wanted):
                return -1
            before = self.order.replaced.get(Text.lowered(requirement["value"]))
            if before and any(set(form.split()) <= part for form in self.forms(dict(requirement, value=before, written=[], alike=[])) for part in parts):
                return -1
            alike = any(set(form.split()) <= part for form in self.forms(requirement, loose=True) for part in parts)
            if alike or named_as in ("only", "among", "shade"):
                return 1
            if options.strip():
                return -1
            return 1 if listed else 0

        if kind == "material":
            told = self.options_material(options, requirement)
            if told is not None:
                return told
            exactly = any(self.entry_is(entry, requirement, label) and not re.search(r"[+&]", str(raw))
                          for (label, entry), raw in zip(singles, [value for label, value in self.named_facts(page, requirement)
                                                                 if len(Text.entries(value)) == 1]))
            if stated and exactly:
                return 3
            if stated:
                return 1
            if named_as in ("among", "other"):
                if named_as == "other" and self.says(title, requirement):
                    return 0
                return 1 if named_as == "among" else -1
            contrary = bool(singles)
            if named_as is None and self.says(options, requirement):
                named_too = ({Text.singular(w) for w in Text.word_list(options)} & words) - value_words
                return 1 if named_too else 2
            if named_as == "only":
                return 1 if contrary else 2
            if self.says(title, requirement):
                named_too = ({Text.singular(w) for w in Text.word_list(title)} & words) - value_words
                return 1 if named_too or contrary else 2
            if listed or self.says(title, requirement, loose=True):
                return 1
            if self.own_alike(singles, requirement):
                return 1
            if contrary:
                return -1
            return 0

        if stated:
            return 3 if any(self.entry_is(entry, requirement, label) for label, entry in singles) else 1
        if listed or any(self.entry_says(entry, requirement, label, loose=True) for label, entry in singles + lists):
            return 1
        if own:
            if self.filed_alike(page, requirement):
                return 1
            return -1
        if self.filed_elsewhere(page, requirement):
            return 1
        if related:
            return -1
        return 1 if elsewhere or self.says(title, requirement) else 0

    def own_alike(self, singles: List[Tuple[str, str]], requirement: Dict[str, Any]) -> bool:
        return any(self.entry_says(entry, requirement, label, loose=True) and not self.refused(requirement, entry) for label, entry in singles)

    def plain_in_options(self, page: Dict[str, Any], options: str, requirement: Dict[str, Any]) -> int:
        same, others = self.amounts(options, requirement)
        if same and not others and not self.unit_amounts(options, requirement)[1] and not self.states_in_units(options, requirement):
            return 3
        if self.filed_amounts(page, requirement)[1] and not self.states_in_units(options, requirement):
            return 1
        sizes = r"%s(?:\s*[x×*]\s*%s)+" % ((r"\d+(?:\.\d+)?\s*(?:(?!x)[a-z]+)?",) * 2)
        written = Text.lowered(options)
        apart = re.sub(sizes, " ", written)
        if self.has_amount(apart, requirement):
            return 1 if self.amounts(apart, requirement)[1] else 3
        three = [size for size in re.findall(sizes, written) if len(re.findall(r"\d+(?:\.\d+)?", size)) > 2]
        return 1 if any(self.has_amount(size, requirement) for size in three) else 3

    def sides_only(self, page: Dict[str, Any], requirement: Dict[str, Any]) -> bool:
        if len(re.findall(r"\d+(?:\.\d+)?", requirement["value"])) != 1:
            return False
        sizes = r"%s(?:\s*[x×*]\s*%s)+" % ((r"\d+(?:\.\d+)?\s*(?:(?!x)[a-z]+)?",) * 2)
        giving = [Text.lowered(value) for _, value in self.named_facts(page, requirement)
                  if len(Text.entries(value)) == 1 and self.has_amount(Text.entries(value)[0], requirement)]
        return bool(giving) and all(
            not self.has_amount(re.sub(sizes, " ", written), requirement)
            and any(len(re.findall(r"\d+(?:\.\d+)?", size)) > 2 and self.has_amount(size, requirement) for size in re.findall(sizes, written))
            for written in giving)

    def name_lists_others(self, title: Any, options: str, requirement: Dict[str, Any]) -> bool:
        return bool(self.amounts(title, requirement)[1]) and not any(self.amounts(options, requirement))

    def exact(self, key: Key, requirement: Dict[str, Any]) -> int:
        return self.remembered("exact", key, requirement, lambda: self._exact(key, requirement))

    def _exact(self, key: Key, requirement: Dict[str, Any]) -> int:
        page = self.catalog.page(key)
        score = 0
        for label, value in self.named_facts(page, requirement):
            entries = Text.entries(value)
            if len(entries) == 1:
                score += 1 if self.entry_is(entries[0], requirement, label) else (0 if self.entry_says(entries[0], requirement, label) else -1)
        return score + int(self.states(str(self.catalog.options(key) or ""), requirement))

    def filed_elsewhere(self, page: Dict[str, Any], requirement: Dict[str, Any]) -> bool:
        mine = {label for label, _ in self.named_facts(page, requirement)}
        for label, value in (page.get("facts") or {}).items():
            entries = Text.entries(value)
            if str(label) not in mine and len(entries) == 1 and self.entry_is(entries[0], requirement, str(label)):
                return True
        return False

    def filed_alike(self, page: Dict[str, Any], requirement: Dict[str, Any]) -> bool:
        mine = {label for label, _ in self.named_facts(page, requirement)}
        wanted = Text.name_words(requirement["property"]) - {"type"}
        for label, value in (page.get("facts") or {}).items():
            entries = Text.entries(value)
            if (str(label) not in mine and wanted & Text.name_words(label) and len(entries) == 1
                    and self.entry_is(entries[0], requirement, str(label))):
                return True
        return False

    def label_nearness(self, label: str, requirement: Dict[str, Any]) -> Tuple[int, int, int]:
        wanted, have = Text.name_words(requirement["property"]), Text.name_words(label)
        shelf = Text.name_words(self.catalog.named_shelf() or self.order.category or self.order.item)
        other = have - wanted
        departments = bool(other) and other <= shelf
        return (len(wanted & have) - (0 if departments else len(other)), int(departments), len(wanted & have))

    def nearest_label(self, key: Key, requirement: Dict[str, Any]) -> int:
        return self.remembered("nearest_label", key, requirement, lambda: self._nearest_label(key, requirement))

    def _nearest_label(self, key: Key, requirement: Dict[str, Any]) -> int:
        page = self.catalog.page(key)
        mine = {label for label, _ in self.named_facts(page, requirement)}
        wanted = Text.name_words(requirement["property"])
        agree: Optional[Tuple[int, int, int]] = None
        differ: Optional[Tuple[int, int, int]] = None
        agree_own: Optional[Tuple[int, int, int]] = None
        differ_own: Optional[Tuple[int, int, int]] = None
        for label, value in (page.get("facts") or {}).items():
            label, entries = str(label), Text.entries(value)
            if not entries:
                continue
            is_value = len(entries) == 1 and self.entry_is(entries[0], requirement, label)
            if not is_value and label not in mine and len(wanted & Text.name_words(label)) < 2:
                continue
            near = self.label_nearness(label, requirement)
            if not is_value and len(entries) == 1 and self.entry_says(entries[0], requirement, label):
                is_value = True
            if not is_value and len(entries) > 1 and label in mine and any(self.entry_is(e, requirement, label) for e in entries):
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

    def usual_entry(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.remembered("usual_entry", key, requirement, lambda: self._usual_entry(key, requirement))

    def _usual_entry(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.page(key)
        longer = [entries[0] for label, value in self.named_facts(page, requirement) for entries in [Text.entries(value)]
                  if len(entries) == 1 and self.entry_says(entries[0], requirement, label) and not self.entry_is(entries[0], requirement, label)]
        if not longer:
            return True
        related, inferred, _ = self.own_labels(requirement)
        holding: Dict[str, int] = {}
        alone = 0
        for other in self.catalog.shelved_pages():
            seen: Set[str] = set()
            for label, value in (other.get("facts") or {}).items():
                if str(label) not in related and str(label) not in inferred:
                    continue
                for entry in Text.entries(value):
                    if entry in seen:
                        continue
                    seen.add(entry)
                    if self.entry_is(entry, requirement, str(label)):
                        alone += 1
                    elif self.entry_says(entry, requirement, str(label)):
                        holding[entry] = holding.get(entry, 0) + 1
        most = max(holding.values(), default=0)
        return any(holding.get(entry, 0) == most and most >= max(alone, 1) for entry in longer)

    def listed_among(self, key: Key, requirement: Dict[str, Any]) -> bool:
        named = self.named_facts(self.catalog.page(key), requirement)
        alone = any(len(Text.entries(value)) == 1 and self.entry_says(Text.entries(value)[0], requirement, label) for label, value in named)
        among = any(len(Text.entries(value)) > 1 and any(self.entry_is(e, requirement, label) for e in Text.entries(value)) for label, value in named)
        return among and not alone

    def list_length(self, key: Key, requirement: Dict[str, Any]) -> int:
        lengths = [len(Text.entries(value)) for label, value in self.named_facts(self.catalog.page(key), requirement)
                   if len(Text.entries(value)) > 1 and any(self.entry_is(e, requirement, label) for e in Text.entries(value))]
        return min(lengths) if lengths else 0

    def options_name_other(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.remembered("options_name_other", key, requirement, lambda: self._options_name_other(key, requirement))

    def _options_name_other(self, key: Key, requirement: Dict[str, Any]) -> bool:
        mine = self.forms(requirement) | self.forms(requirement, loose=True)
        wanted = {w for form in mine for w in form.split()}
        related, inferred, _ = self.own_labels(requirement)
        known: Set[str] = set()
        for page in self.catalog.pages.values():
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    known |= {entry for entry in Text.entries(value) if re.fullmatch(r"[a-z]{3,}", entry)}
        known -= wanted
        options = str(self.catalog.options(key) or "")
        parts = [{Text.singular(w) for w in re.split(r"[^a-z0-9]+", Text.lowered(part)) if w} for part in re.split(r"[/,;|]+", options)]
        named = any(set(form.split()) <= words for form in mine for words in parts)
        return not named and any(words & known for words in parts)

    def gainsaid(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.remembered("gainsaid", key, requirement, lambda: self._gainsaid(key, requirement))

    def _gainsaid(self, key: Key, requirement: Dict[str, Any]) -> bool:
        for label, value in self.named_facts(self.catalog.page(key), requirement):
            entries = Text.entries(value)
            if len(entries) == 1 and not self.entry_says(entries[0], requirement, label):
                return True
        return False

    def filed_materials(self, requirement: Dict[str, Any]) -> Set[str]:
        related, inferred, _ = self.own_labels(requirement)
        named = Text.name_words(self.order.item) | Text.name_words(self.catalog.named_shelf() or self.order.category)
        seen: Dict[str, Set[str]] = {}
        for pid, page in self.catalog.pages.items():
            for label, value in (page.get("facts") or {}).items():
                entries = Text.entries(value)
                if (str(label) in related or str(label) in inferred) and len(entries) == 1 and re.fullmatch(r"[a-z ]{3,}", entries[0]):
                    seen.setdefault(entries[0], set()).add(str(pid))
        return {entry for entry, pids in seen.items() if len(pids) >= 2 and not set(entry.split()) & named}

    def options_material(self, options: str, requirement: Dict[str, Any]) -> Optional[int]:
        words = [Text.singular(w) for w in re.split(r"[^a-z0-9]+", Text.lowered(options)) if w]
        if not words:
            return None
        text = " " + " ".join(words) + " "
        wanted = self.forms(requirement)
        value_words = {w for form in wanted for w in form.split()}
        if not any(" %s " % form in text for form in wanted):
            return None
        others = {m for m in self.filed_materials(requirement) - wanted if " %s " % m in text and not value_words & set(m.split())}
        return -1 if others else 3

    def level_needed(self, requirement: Dict[str, Any]) -> int:
        return 2 if self.kind(requirement) in ("amount", "material") else 3

    def settled(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.plain(key, requirement) >= 1

    def shade_filed(self, key: Key, requirement: Dict[str, Any]) -> bool:
        _, _, words = self.own_labels(requirement)
        value_words = {w for form in self.forms(requirement) for w in form.split()}
        for label, value in self.named_facts(self.catalog.page(key), requirement):
            entries = Text.entries(value)
            if len(entries) == 1 and self.entry_says(entries[0], requirement, label):
                beside = set(entries[0].split()) - value_words
                return bool(beside) and not (beside & words) and all(re.fullmatch(r"[a-z]{3,}", w) for w in beside)
        return False

    def second_colour(self, key: Key, requirement: Dict[str, Any]) -> bool:
        wanted = {w for form in self.forms(requirement) for w in form.split()}
        related, inferred, _ = self.own_labels(requirement)
        known: Set[str] = set()
        for page in self.catalog.pages.values():
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    known |= {entry for entry in Text.entries(value) if re.fullmatch(r"[a-z]{3,}", entry)}
        known -= wanted
        options = str(self.catalog.options(key) or "")
        parts = [{Text.singular(w) for w in re.split(r"[^a-z0-9]+", Text.lowered(part)) if w} for part in re.split(r"[/,;|]+", options)]
        named = any(set(form.split()) <= words for form in self.forms(requirement) for words in parts)
        return named and any(words & known for words in parts)

    def mixed_colour(self, key: Key, requirement: Dict[str, Any]) -> bool:
        _, _, words = self.own_labels(requirement)
        wanted = {w for form in self.forms(requirement) for w in form.split()}
        others = words - wanted - {w for form in self.forms(requirement, loose=True) for w in form.split()}
        options = str(self.catalog.options(key) or "")
        for part in re.split(r"\s+/\s+|[,;|]+", Text.lowered(options)):
            tokens = [Text.singular(t) if t[0].isalnum() and t != "and" else "+" for t in re.findall(r"[a-z0-9]+|(?<=[a-z])/(?=[a-z])|[+&]", part)]
            for at, token in enumerate(tokens[1:-1], start=1):
                if token == "+" and {tokens[at - 1], tokens[at + 1]} & wanted and {tokens[at - 1], tokens[at + 1]} & others:
                    return True
        return False

    def other_named(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.remembered("other_named", key, requirement, lambda: self._other_named(key, requirement))

    def _other_named(self, key: Key, requirement: Dict[str, Any]) -> bool:
        options = str(self.catalog.options(key) or "")
        if not options.strip() or self.kind(requirement) != "fact" or self.says(options, requirement) or self.says(options, requirement, loose=True):
            return False
        value_words = {w for form in self.forms(requirement, loose=True) for w in form.split()}
        others: Set[str] = set()
        for label, value in self.named_facts(self.catalog.page(key), requirement):
            entries = Text.entries(value)
            if len(entries) >= 2:
                for entry in entries:
                    if not self.entry_says(entry, requirement, label):
                        others |= {w for w in entry.split() if re.fullmatch(r"[a-z]{3,}", w)}
        others -= value_words | Text.name_words(self.order.item) | Text.name_words(requirement["property"])
        if not others:
            return False
        parts = {Text.singular(w) for w in re.split(r"[^a-z0-9]+", Text.lowered(options)) if w}
        return bool(parts & others)

    def refuted(self, key: Key, requirement: Dict[str, Any]) -> str:
        return self.remembered("refuted", key, requirement, lambda: self._refuted(key, requirement))

    def _refuted(self, key: Key, requirement: Dict[str, Any]) -> str:
        page = self.catalog.page(key)
        options = str(self.catalog.options(key) or "")
        title = str(page.get("title") or "")
        facts = page.get("facts") or {}
        kind = self.kind(requirement)
        if kind == "amount":
            if self.other_amount(options, requirement) or self.named_otherwise(options, requirement):
                return "options"
            if self.has_amount(options, requirement) or self.has_amount(title, requirement) or self.converted_on(key, requirement):
                return ""
            read = [self.amounts(value, requirement) for value in facts.values()]
            if (any(other for _, other in read) and not any(same for same, _ in read)
                    and not any(self.has_amount(value, requirement) for value in facts.values())):
                return "fact"
            return ""
        if kind == "colour":
            if self.options_name_other(key, requirement):
                return "options"
            if self.says(options, requirement) or self.says(options, requirement, loose=True):
                return ""
            if any(self.says(value, requirement) or self.says(value, requirement, loose=True) for value in facts.values()):
                return ""
            return "name" if self.says(title, requirement) or self.says(title, requirement, loose=True) else ""
        return ""

    def written_on(self, key: Key, requirement: Dict[str, Any]) -> int:
        page = self.catalog.page(key)
        texts = [str(self.catalog.options(key) or ""), str(page.get("title") or "")] + [str(v) for v in (page.get("facts") or {}).values()]
        if any(self.says(text, requirement) for text in texts):
            return 2
        return 1 if any(self.says(text, requirement, loose=True) for text in texts) else 0


class Sieve(Part):
    def __init__(self) -> None:
        self.gone: Set[Key] = set()
        self.figures: Dict[Key, Optional[float]] = {}
        self.figure_quotes: Dict[Key, str] = {}
        self.figure_unit = ""
        self.better = ""
        self.count_cache: Dict[Tuple[Any, ...], Tuple[bool, Optional[float]]] = {}
        self.unit_words: Set[str] = set()
        self.unit_words_at = -1
        self.count_stamp: Tuple[Any, ...] = ()
        self.count_word = ""
        self.own_label_cache: Dict[str, Tuple[int, Set[str]]] = {}
        self.lost_titles: Set[str] = set()
        self.last_ranked: List[Key] = []

    def affordable(self, key: Key) -> bool:
        seen = self.catalog.seen(key)
        price = seen.get("price")
        if seen.get("in_stock") is False or key in self.gone:
            return False
        return self.order.budget is None or not isinstance(price, float) or price <= self.order.budget + 1e-9

    def just_over(self, key: Key, reach: float = OVER_NAMED) -> bool:
        seen = self.catalog.seen(key)
        price = seen.get("price")
        if self.order.budget is None or not isinstance(price, float) or seen.get("in_stock") is False or key in self.gone:
            return False
        first, opening = seen.get("first"), self.order.opening_budget
        if isinstance(first, float) and price > first + 1e-9 and opening is not None and price > opening + 1e-9:
            return False
        return self.order.budget + 1e-9 < price <= self.order.budget * reach

    def only_over(self) -> List[Key]:
        if self.order.moved_on:
            return []
        any_shelved = self.catalog.any_shelved()
        out = []
        for key in self.judge.verdicts:
            page = self.catalog.page(key)
            verdict = self.judge.verdict(key)
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            fits_rest = bool(verdict.get("kind_ok")) and len(met) >= len(self.order.requirements) and all(x for x, r in zip(met, self.order.requirements) if not r.get("chosen"))
            if not self.just_over(key) or not fits_rest or (any_shelved and not self.catalog.in_category(page)):
                continue
            if self.order.brand and not self.order.brand_picked and not self.maker_fits(page):
                continue
            out.append(key)
        return sorted(out, key=lambda k: (-self.trust(k), self.catalog.price(k) or 0.0))

    def candidates(self) -> List[Key]:
        out = []
        any_shelved = self.catalog.any_shelved()
        for product_id, page in self.catalog.pages.items():
            if any_shelved and not self.catalog.in_category(page):
                continue
            for variant in page.get("variants") or []:
                key = (product_id, str(variant.get("sku")))
                if (self.affordable(key) or self.just_over(key)) and (not self.order.listed or key in self.order.listed):
                    out.append(key)
        return out

    def figure_on_page(self, key: Key, requirement: Dict[str, Any]) -> bool:
        figures = set(re.findall(r"\d+(?:\.\d+)?", requirement["value"]))
        if len(figures) < 2:
            return False
        page = self.catalog.page(key)
        texts = [page.get("title"), self.catalog.options(key)] + list((page.get("facts") or {}).values())
        return any(f in figures for text in texts for f in re.findall(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])", Text.lowered(text)))

    def fits_words(self, key: Key) -> bool:
        verdict = self.judge.verdict(key)
        met = verdict.get("met") or []
        return bool(verdict.get("kind_ok")) and len(met) >= len(self.order.requirements) and all(met[: len(self.order.requirements)])

    def fits(self, key: Key) -> bool:
        if not (self.fits_words(key) and self.affordable(key)):
            return False
        page = self.catalog.page(key)
        if not (self.catalog.in_category(page) or not self.catalog.any_shelved()) or not self.maker_fits(page):
            return False
        if self.episode.stand_in is not None:
            return self.maker_spelt(page) and not self.episode.on_twin_shelf(page)
        return bool(self.catalog.cart) or self.episode.first_cart_open(key)

    @staticmethod
    def maker_words(text: Any) -> List[str]:
        words = Text.word_list(text)
        start = next((i for i, w in enumerate(words) if w not in ("the", "a", "an")), len(words))
        return words[start:]

    def maker_fits(self, page: Dict[str, Any]) -> bool:
        wanted = self.maker_words(self.order.brand)
        if not wanted:
            return True
        facts = page.get("facts") or {}
        return any(have and (set(wanted) <= set(have) or "".join(have) == "".join(wanted))
                   for have in (self.maker_words(page.get("brand")), self.maker_words(facts.get("brand"))))

    def maker_spelt(self, page: Dict[str, Any]) -> bool:
        facts = dict(page.get("facts") or {})
        brands = [set(self.maker_words(said)) for said in (page.get("brand"), facts.get("brand"))]
        asked = [set(self.maker_words(r["value"])) for r in self.order.requirements if "brand" in Text.name_words(r["property"])]
        return all(any(have and wanted <= have for have in brands) for wanted in asked if wanted)

    def needs_changed(self) -> List[Dict[str, Any]]:
        if self.episode.stand_in is None:
            return []
        carted = set(self.order.cart_needs)
        return [r for r in self.order.requirements if (Text.lowered(r["property"]), Text.lowered(r["value"])) not in carted]

    def holds(self, key: Key, requirement: Dict[str, Any]) -> bool:
        kind = self.matcher.kind(requirement)
        if kind == "colour":
            return self.reliance(key, requirement) >= SURE - 1e-9 or self.shade_alone(key, requirement)
        level = self.matcher.plain(key, requirement)
        sure_fact = kind == "fact" and level >= 1 and self.reliance(key, requirement) >= SURE - 1e-9
        return sure_fact or level >= self.matcher.level_needed(requirement)

    def shade_alone(self, key: Key, requirement: Dict[str, Any]) -> bool:
        if self.matcher.kind(requirement) != "colour" or self.matcher.named_as.get((key, requirement["property"], requirement["value"])) != "shade":
            return False
        words = Text.word_list(self.catalog.options(key))
        return self.matcher.plain(key, requirement) >= 1 and any(re.fullmatch(r"[a-z]{3,}", w) for w in words)

    def firm_after_change(self, key: Key) -> bool:
        for requirement in self.needs_changed():
            if not self.holds(key, requirement):
                return False
            kind = self.matcher.kind(requirement)
            if kind == "colour":
                continue
            if self.reliance(key, requirement) < SURE - 1e-9:
                return False
            if kind == "fact" and not self.states_under_own_label(key, requirement):
                return False
            if kind == "amount" and not self.amount_written(key, requirement):
                return False
        return True

    def states_under_own_label(self, key: Key, requirement: Dict[str, Any]) -> bool:
        named = self.labels_named(requirement["property"])
        facts = self.catalog.page(key).get("facts") or {}
        return not named or any(self.matcher.entry_says(entry, requirement, label)
                                for label in named if facts.get(label) is not None for entry in Text.entries(facts[label]))

    def labels_named(self, prop: str) -> Set[str]:
        tag, stamp = Text.lowered(prop), len(self.catalog.pages)
        held = self.own_label_cache.get(tag)
        if held is None or held[0] != stamp:
            wanted = Text.name_words(prop)
            labels = {str(label) for page in self.catalog.shelved_pages() for label in (page.get("facts") or {}) if Text.name_words(label) == wanted}
            held = self.own_label_cache[tag] = (stamp, labels)
        return held[1]

    def amount_written(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.page(key)
        texts = [Text.lowered(t) for t in [page.get("title"), self.catalog.options(key), *(page.get("facts") or {}).values()] if t]
        for form in [requirement["value"], *(requirement.get("written") or [])]:
            m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+)", Text.lowered(str(form)).strip())
            if not m:
                continue
            written = re.compile(rf"(?<![\d.]){re.escape(m.group(1))}\s*{re.escape(m.group(2)[:2])}")
            if any(written.search(text) for text in texts):
                return True
        return False

    def firm_now(self, key: Key) -> bool:
        if not self.judge.verdict(key).get("kind_ok"):
            return False
        return all(self.holds(key, r) for r in self.order.requirements) and self.firm_after_change(key)

    def ranked(self) -> List[Key]:
        if self.clock.overdue() and self.last_ranked:
            return [k for k in self.last_ranked if self.fits(k)]
        self.last_ranked = self.ranking()
        return list(self.last_ranked)

    def ranking(self) -> List[Key]:
        if self.better in ("higher", "lower"):
            higher = self.better == "higher"
        else:
            higher = not re.search(r"\b(low|least|small|short|few|min|light)", Text.lowered(self.order.priority))
        by_price = self.priced_priority()
        by_figure = bool(self.order.priority) and not by_price
        fitting = [k for k in self.judge.verdicts if self.fits(k)]

        def number(key: Key) -> Optional[float]:
            value = self.figure(key)
            return float(value) if Text.numeric(value) else None

        figures = {k: number(k) for k in fitting} if by_figure else {}
        trust = {k: self.trust(k) for k in fitting}
        fixed = self.fixed_figure() if by_figure else None
        if fixed is not None and any(v is not None and abs(v - fixed) < 1e-9 for v in figures.values()):
            for key in fitting:
                if figures[key] is not None and abs(figures[key] - fixed) >= 1e-9:
                    trust[key] = round(trust[key] * FAINT, 4)

        measured = by_figure and bool(self.counted_unit()) and not self.counted_word()
        weight = {k: ((1.0 if self.figure_named(k, figures[k]) else FACT_ONLY_FIGURE) if self.figure_stated(k, figures[k])
                      else SURE if measured and self.unit_unwritten(k) else UNSURE)
                  for k in fitting if figures.get(k) is not None}
        named: Dict[str, Tuple[float, float]] = {}
        top = max(trust.values(), default=0.0) or 1.0
        for k in weight:
            title = self.catalog.title(k) or k[0]
            value = figures[k] if higher else -figures[k]
            chance = min(1.0, trust[k] / top) * weight[k]
            if title not in named or (value, chance) > named[title]:
                named[title] = (value, chance)
        rivals = sorted(named.items(), key=lambda item: -item[1][0])
        sure = {k for k in fitting if trust[k] >= self.trust(k) - 1e-9 and all(self.reliance(k, r) >= SURE - 1e-9 for r in self.order.requirements)}

        def standing(key: Key) -> float:
            own = self.catalog.title(key) or key[0]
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

        prices = sorted(self.catalog.price(k) or 0.0 for k in fitting)
        middle = prices[len(prices) // 2] if prices else 0.0
        stated_any = any(figures.get(k) is not None for k in fitting)

        def order(key: Key) -> Tuple[Any, ...]:
            tail = self.tie_order(key, middle)
            if by_price:
                return (0, -trust[key], self.catalog.price(key) or 0.0) + tail
            if not by_figure:
                return (0, -trust[key]) + tail
            value = figures[key]
            worth = trust[key] * standing(key)
            in_options = value is not None and any(abs(float(n) - value) < 1e-9 for n in re.findall(r"\d+(?:\.\d+)?", Text.lowered(self.catalog.options(key))))
            ahead = key in sure and (value is not None or not stated_any)
            return (0, 0 if ahead else 1, -round(worth, 6), -trust[key], 1 if value is None else 0,
                    -((value if higher else -value) if value is not None else 0.0), 0 if in_options else 1) + tail

        result = sorted(fitting, key=order)
        return result

    def tie_order(self, key: Key, middle: float) -> Tuple[Any, ...]:
        price = self.catalog.price(key) or 0.0
        title = self.catalog.page(key).get("title")
        named = sum(1 for r in self.order.requirements if self.matcher.says(title, r))
        plainly = sum(self.matcher.plain(key, r) + self.matcher.exact(key, r) for r in self.order.requirements)
        by_words = self.judge.verdicts[key].get("by") == "words"
        return (-named, -self.hits(key), 0 if self.firm(key) else 1, 0 if self.solid(key) else 1, 0 if by_words else 1, -plainly,
                0 if Text.lowered(title) in self.lost_titles else 1, abs(price - middle), price)

    def counted_unit(self) -> str:
        return self.counted_word() or Text.unit_word((re.findall(r"[a-z]+", Text.lowered(self.figure_unit)) or [""])[0])

    def counted_word(self) -> str:
        self.unit_spelled("")
        stamp = (self.order.priority, self.figure_unit, self.unit_words_at)
        if self.count_stamp != stamp:
            named = Text.unit_word((re.findall(r"[a-z]+", Text.lowered(self.figure_unit)) or [""])[0])
            self.count_stamp, self.count_word = stamp, ""
            for plural in Text.word_list(Text.lowered(self.order.priority)):
                word = Text.unit_word(plural)
                if (word != plural and len(word) >= 3 and not re.search(r"\d", word) and (not named or Text.same_unit(word, named))
                        and any(len(spelt) >= 2 and Text.same_unit(word, spelt) for spelt in self.unit_words)):
                    self.count_word = word
                    break
        return self.count_word

    def unit_after(self, word: str, unit: str) -> Optional[float]:
        word = Text.unit_word(word)
        if len(unit) >= 2 and word.startswith(unit) and word != unit and not self.unit_spelled(word):
            return None
        return 1.0 if Text.same_unit(word, unit) else None

    def unit_spelled(self, word: str) -> bool:
        if self.unit_words_at != self.catalog.page_writes:
            seen: Dict[str, Set[str]] = {}
            for page in self.catalog.pages.values():
                texts = ([page.get("title")] + list((page.get("facts") or {}).values())
                         + [v.get("options") for v in page.get("variants") or [] if isinstance(v, dict)])
                for text in texts:
                    for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)):
                        seen.setdefault(Text.unit_word(m.group(2)), set()).add(m.group(1))
            spelled = {w for w, figures in seen.items() if len(figures) >= 2}
            if spelled != self.unit_words:
                self.count_cache.clear()
            self.unit_words, self.unit_words_at = spelled, self.catalog.page_writes
        return word in self.unit_words

    def label_counts(self, label: Any, unit: str) -> Optional[float]:
        words = Text.word_list(str(label).replace("_", " "))
        if not {Text.singular(w) for w in words} & Text.content_words(self.order.priority):
            return None
        return 1.0 if any(Text.unit_word(word) == unit for word in words) else None

    def counted_figure(self, key: Key) -> Tuple[bool, Optional[float]]:
        unit = self.counted_unit()
        if not unit:
            return (False, None)
        stamp = (unit, key)
        if stamp in self.count_cache:
            return self.count_cache[stamp]
        page = self.catalog.page(key)

        def written(text: Any) -> Set[float]:
            out: Set[float] = set()
            for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)):
                step = self.unit_after(m.group(2), unit)
                if step:
                    out.add(round(float(m.group(1)) * step, 6))
            return out
        facts: Set[float] = set()
        for label, fact in (page.get("facts") or {}).items():
            facts |= written(fact)
            bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
            step = self.label_counts(label, unit) if bare else None
            if bare and step:
                facts.add(round(float(bare.group(1)) * step, 6))
        answer: Tuple[bool, Optional[float]] = (False, None)
        for found in (written(self.catalog.options(key)), facts, written(page.get("title"))):
            if found:
                answer = (True, next(iter(found)) if len(found) == 1 else None)
                break
        else:
            if self.counted_word() or self.unit_uncounted(key, unit):
                answer = (True, None)
        self.count_cache[stamp] = answer
        return answer

    def unit_uncounted(self, key: Key, unit: str) -> bool:
        page = self.catalog.page(key)
        texts = [self.catalog.options(key), page.get("title")] + list((page.get("facts") or {}).values())
        return any(self.unit_after(m.group(2), unit) for text in texts if text
                   for m in re.finditer(r"(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)))

    def figure_named(self, key: Key, value: float) -> bool:
        return Text.says_amount(f"{self.catalog.page(key).get('title') or ''} {self.catalog.options(key) or ''}", float(value))

    def figure_stated(self, key: Key, value: float) -> bool:
        words = self.figure_quotes.get(key)
        page = self.catalog.page(key)
        if words and Text.says_amount(words, float(value)):
            texts = [self.catalog.options(key), page.get("title")] + list((page.get("facts") or {}).values())
            if any(Text.closed_up(words) in Text.closed_up(text) for text in texts if text):
                return True
        unit = self.counted_unit()
        if not unit:
            return True
        settled, counted = self.counted_figure(key)
        if settled:
            return counted is not None and abs(counted - float(value)) < 1e-9

        def alike(found: str) -> bool:
            return Text.same_unit(found, unit)

        def stands_in(text: Any) -> Optional[bool]:
            found = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text))]
            same = {number for number, word in found if alike(word)}
            if same:
                return same == {float(value)}
            return None
        for text in (self.catalog.options(key), page.get("title")):
            stated = stands_in(text)
            if stated is not None:
                return stated
        for label, fact in (page.get("facts") or {}).items():
            if stands_in(fact) is True:
                return True
            bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
            if bare and float(bare.group(1)) == float(value) and any(Text.same_unit(word, unit) for word in Text.word_list(str(label).replace("_", " "))):
                return True
        return False

    def unit_unwritten(self, key: Key) -> bool:
        unit = self.counted_unit()
        page = self.catalog.page(key)
        if not unit or not page:
            return False
        texts = [self.catalog.options(key), page.get("title")] + list((page.get("facts") or {}).values())
        for text in texts:
            for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)):
                if Text.same_unit(Text.unit_word(m.group(2)), unit):
                    return False
        return True

    def fixed_figure(self) -> Optional[float]:
        unit = Text.unit_word((re.findall(r"[a-z]+", Text.lowered(self.figure_unit)) or [""])[0])
        if not unit:
            return None
        for requirement in self.order.requirements:
            for form in self.matcher.forms(requirement):
                for found in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form):
                    if Text.unit_word(found.group(2)) == unit:
                        return float(found.group(1))
        return None

    def trust(self, key: Key) -> float:
        worth = 1.0
        for requirement in self.order.requirements:
            worth *= self.reliance(key, requirement)
        return round(worth, 4)

    def reliance(self, key: Key, requirement: Dict[str, Any]) -> float:
        return self.matcher.remembered("reliance", key, requirement, lambda: self.read_alike(key, requirement, self._reliance(key, requirement)))

    def lead_words(self, key: Key) -> str:
        parts = [p for p in re.split(r"[/,;|+]+", Text.lowered(self.catalog.options(key) or "")) if p.strip()]
        return " ".join(Text.word_list(parts[0])) if parts else ""

    def read_alike(self, key: Key, requirement: Dict[str, Any], value: float) -> float:
        if value >= SURE or self.matcher.kind(requirement) != "colour":
            return value
        if self.matcher.named_as.get((key, requirement["property"], requirement["value"])) not in (None, "none", "unread"):
            return value
        word = self.lead_words(key)
        if not word or re.search(r"\d", word) or set(word.split()) & set(Text.word_list(Text.lowered(requirement["value"]))):
            return value
        for (other, prop, wanted), mark in self.matcher.named_as.items():
            if mark == "only" and other != key and prop == requirement["property"] and wanted == requirement["value"] and self.lead_words(other) == word:
                return SURE
        return value

    def _reliance(self, key: Key, requirement: Dict[str, Any]) -> float:
        level, kind = self.matcher.plain(key, requirement), self.matcher.kind(requirement)
        if kind == "fact":
            page = self.catalog.page(key)
            alone = level >= 3 and any(len(Text.entries(value)) == 1 and self.matcher.entry_is(Text.entries(value)[0], requirement, label)
                                       for label, value in self.matcher.named_facts(page, requirement))
            if level >= 1 and not alone and self.matcher.other_named(key, requirement):
                return UNSURE
            nearest = self.matcher.nearest_label(key, requirement)
            listed = self.matcher.list_length(key, requirement) if self.matcher.listed_among(key, requirement) else 0
            if nearest < 0 or level < 1:
                return FAINT
            if level >= 3:
                if nearest > 0 and listed:
                    return self.listed_fit(listed)
                if nearest > 0 and self.matcher.exact(key, requirement) > 0 and not self.matcher.gainsaid(key, requirement):
                    return FIRM
                return SURE if nearest > 0 else LIKELY
            if listed:
                return self.listed_fit(listed)
            facts = self.matcher.named_facts(page, requirement)
            within = any(len(Text.entries(value)) == 1 and self.matcher.entry_says(Text.entries(value)[0], requirement, label)
                         or any(self.matcher.entry_is(e, requirement, label) for e in Text.entries(value))
                         for label, value in facts)
            related, inferred, _ = self.matcher.own_labels(requirement)
            if (related or inferred) and not facts:
                return UNSURE
            if within:
                return SURE if self.matcher.usual_entry(key, requirement) else UNSURE
            if self.matcher.filed_alike(page, requirement):
                return LIKELY
            if self.matcher.filed_elsewhere(page, requirement):
                return UNSURE
            return FAINT
        if kind == "amount":
            if level == 1 and (self.matcher.converted_on(key, requirement) or self.matcher.last_side(key, requirement)):
                return LIKELY
            return FIRM if level >= 2 else UNSURE if level == 1 else FAINT
        if kind == "colour":
            return self.colour_reliance(key, requirement, level)
        if level < 1:
            return FAINT
        if self.material_otherwise(key, requirement):
            return LIKELY
        if level >= 2:
            return FIRM if level >= 3 else SURE
        return UNSURE if self.matcher.list_length(key, requirement) > 3 else SURE

    def colour_reliance(self, key: Key, requirement: Dict[str, Any], level: int) -> float:
        options = self.catalog.options(key)
        worded = bool(str(options or "").strip())
        named_as = self.matcher.named_as.get((key, requirement["property"], requirement["value"]))
        if named_as == "shade" and level >= 1:
            return LIKELY if worded else UNSURE
        if level >= 1 and worded and named_as in ("only", "among"):
            if named_as == "among":
                return UNSURE
            if level < 3:
                return SURE
        if self.matcher.options_name_other(key, requirement):
            return FAINT
        if level >= 1 and named_as != "only" and self.matcher.mixed_colour(key, requirement):
            return UNSURE
        if level >= 3:
            if self.matcher.second_colour(key, requirement):
                return UNSURE
            plain_word = dict(requirement, written=[], alike=[])
            return FIRM if Matcher.states(options, plain_word) or self.matcher.exact(key, requirement) > 0 else SURE
        own = Matcher.says(options, requirement) or self.matcher.exact(key, requirement) > 0 or self.matcher.shade_filed(key, requirement)
        if level < 1:
            return FAINT
        if not own:
            return UNSURE
        if named_as in ("among", "other") or self.matcher.second_colour(key, requirement):
            return UNSURE
        return SURE

    def material_otherwise(self, key: Key, requirement: Dict[str, Any]) -> bool:
        named = self.matcher.named_facts(self.catalog.page(key), requirement)
        if any(self.matcher.entry_says(entry, requirement, label) for label, value in named for entry in Text.entries(value)):
            return False
        others = self.matcher.filed_materials(requirement)
        return any(entries[0] in others for entries in (Text.entries(value) for _, value in named) if len(entries) == 1)

    @staticmethod
    def listed_fit(length: int) -> float:
        return LISTED_SHORT if length <= 3 else LISTED_LONG if length <= 7 else FAINT

    def keeps_request(self, key: Key) -> bool:
        stated = [r for r in self.order.requirements if r.get("stated")]
        return bool(self.judge.verdict(key).get("kind_ok")) and all(self.matcher.plain(key, r) >= self.matcher.level_needed(r) for r in stated)

    def meets_chosen(self, key: Key) -> bool:
        met = (self.judge.verdict(key).get("met") or [])[: len(self.order.requirements)]
        marks = [x for x, r in zip(met, self.order.requirements) if r.get("chosen")]
        return bool(marks) and all(marks)

    def priced_priority(self) -> bool:
        text = Text.lowered(self.order.priority)
        paid = r"(?:price|cost|expensive|afford\w*|pay\w*|spend\w*)"
        return bool(re.search(r"\bcheap|\bbest (?:price|value|deal)\b|\bmost afford", text)
                    or re.search(rf"\b(?:low\w*|least|less|small\w*|minim\w*)\b(?:\s+\w+){{0,2}}?\s+{paid}", text)
                    or re.search(rf"\b{paid}\s+(?:\w+\s+)?(?:as\s+)?(?:low|little|less|least)\b", text))

    def figure(self, key: Key) -> Any:
        settled, counted = self.counted_figure(key) if key[0] in self.catalog.pages else (False, None)
        read = self.figures.get(key)
        if Text.numeric(read) and float(read) != 1.0 and self.counted_word() and self.one_unit(key, float(read)):
            read = 1.0
        if settled and counted is not None and Text.numeric(read) and counted != read:
            in_options = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", Text.lowered(self.catalog.options(key)))}
            if float(read) in in_options and counted not in in_options:
                return read
        if settled:
            return counted
        if key in self.figures:
            return read
        return self.judge.verdict(key).get("rank_value")

    def one_unit(self, key: Key, value: float) -> bool:
        texts = [self.figure_quotes.get(key), self.catalog.options(key), self.catalog.page(key).get("title")]
        number = f"{value:g}"
        in_one = rf"(?<![\d.]){re.escape(number)}\s*-?\s*(?:in|n)\s*-?\s*1(?![\d.])"
        counted = self.counted_word()
        after = [m.group(1) for t in texts if t for m in re.finditer(rf"(?<![\d.]){re.escape(number)}\s*-?\s*([a-z]+)", Text.lowered(t))]
        alone = bool(counted) and any(Text.same_unit(Text.unit_word(w), counted) for w in after)
        return any(re.search(in_one, Text.lowered(t)) for t in texts if t) and not alone

    def best_figures(self) -> List[Tuple[float, Key]]:
        lower = self.better == "lower"
        known = [(float(self.figure(k)), k) for k in self.ranked() if k not in self.gone and Text.numeric(self.figure(k))]
        return sorted(known, key=lambda pair: pair[0] if lower else -pair[0])

    def solid(self, key: Key) -> bool:
        return self.judge.verdict(key).get("by") == "words" and all(self.matcher.plain(key, r) >= 2 for r in self.order.requirements)

    def firm(self, key: Key) -> bool:
        if self.judge.verdict(key).get("by") != "words":
            return False
        return all(self.matcher.plain(key, r) >= self.matcher.level_needed(r) for r in self.order.requirements)

    def on_sale(self, key: Key) -> bool:
        seen = self.catalog.seen(key)
        price = seen.get("price")
        return seen.get("in_stock") is not False and (self.order.budget is None or not isinstance(price, float) or price <= self.order.budget + 1e-9)

    def value_hit(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.matcher.remembered("value_hit", key, requirement, lambda: self._value_hit(key, requirement))

    def _value_hit(self, key: Key, requirement: Dict[str, Any]) -> bool:
        queries = self.catalog.found_by.get(key[0]) or set()
        if not queries:
            return False
        forms = [form.split() for form in self.matcher.forms(requirement) if form]
        for query in queries:
            words = Text.word_list(query)
            if any(all(any(Text.same_word(w, q) for q in words) for w in form) for form in forms):
                return True
        return False

    def hits(self, key: Key) -> int:
        return sum(1 for r in self.order.requirements if self.reliance(key, r) < FIRM and self.value_hit(key, r))

    def word_on_page(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.page(key)
        texts = [page.get("title"), self.catalog.options(key)] + list((page.get("facts") or {}).values())
        return any(self.matcher.says(text, requirement) for text in texts if text)

    def near_misses(self) -> List[Key]:
        def score(key: Key) -> Tuple[Any, ...]:
            verdict = self.judge.verdicts[key]
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            chosen = sum(1 for x, r in zip(met, self.order.requirements) if x and r.get("chosen"))
            carried = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.word_on_page(key, r))
            found = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.value_hit(key, r))
            against = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.matcher.plain(key, r) < 0)
            surely = round(sum(self.reliance(key, r) for x, r in zip(met, self.order.requirements) if x), 3)
            figure = self.figure(key)
            standing = -float(figure) if Text.numeric(figure) else 0.0
            if self.better == "lower":
                standing = -standing
            return (-int(bool(verdict.get("kind_ok"))), -chosen, -sum(1 for x in met if x), -carried, -found, against, -self.said_in_part(key, met),
                    -surely, standing, self.catalog.price(key) or 0.0)
        return sorted((k for k in self.judge.verdicts if self.affordable(k)), key=score)

    def closest(self) -> Optional[Key]:
        def nearness(key: Key) -> Tuple[Any, ...]:
            verdict = self.judge.verdict(key)
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            stated = sum(1 for x, r in zip(met, self.order.requirements) if x and r.get("stated"))
            carried = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.word_on_page(key, r))
            found = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.value_hit(key, r))
            against = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.matcher.plain(key, r) < 0)
            return (-int(bool(verdict.get("kind_ok"))), -stated, -sum(1 for x in met if x), -carried, -found, against, -self.said_in_part(key, met),
                    -int(key in self.catalog.cart), self.catalog.price(key) or 0.0)
        open_keys = [k for k in self.judge.verdicts if self.on_sale(k)]
        return min(open_keys, key=nearness) if open_keys else None

    def said_in_part(self, key: Key, met: List[Any]) -> int:
        page = self.catalog.page(key)
        count = 0
        for position, requirement in enumerate(self.order.requirements):
            if position < len(met) and met[position] or re.search(r"\d", requirement["value"]):
                continue
            wanted = {Text.singular(w) for form in self.matcher.forms(requirement) for w in form.split()}
            for label, value in self.matcher.named_facts(page, requirement):
                named = Text.name_words(label)
                if any(words and all(any(Text.same_word(w, v) for v in wanted) for w in words)
                       for words in ([w for w in entry.split() if not any(Text.same_word(w, n) for n in named)] for entry in Text.entries(value))):
                    count += 1
                    break
        return count


CHECK_FIELDS = Schema.fields({
    "marks": Schema.strings("One short entry for every listing shown, in the order shown: the listing's number, then K when it is the kind of thing asked for or X when it is not, "
                     "then one letter per requirement in order - Y when the listing's own words state that value, N when they do not. Example for two requirements: '3 K YN'."),
    "proof": {"type": "array", "description": "Only for listings marked K with every requirement Y: where each requirement is stated.", "items": {
        "type": "object", "properties": {
            "n": {"type": "integer", "description": "The listing's number."},
            "where": Schema.strings("For each requirement in order: title, options, or the fact's label exactly as written."),
            "words": Schema.strings("For each requirement in order: the listing's exact words that state it."),
            "rank_value": {"type": "number", "description": "The listing's number for the shopper's priority when one is given, else 0."}},
        "required": ["n", "where", "words"]}},
    "queries": Schema.strings("When no listing meets every requirement: up to five other short searches worth trying; otherwise empty."),
    "notes": Schema.strings("Written last: one entry for every listing marked X or with an N, '<number>: ' and then, in a few words, what its own words say instead for the first requirement it misses (or that they say nothing about it)."),
}, ["marks", "notes"])

BRIEF_CHECK = """You check store listings against a shopper's requirements for a shopping assistant. The shopper trusts the assistant only if the item ordered meets every one of their requirements; one requirement read wrongly loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The shopper's own words in order (the request and every line since): read them for what each requirement means. Then the item, the requirements in order (property: value), sometimes the priority, and numbered listings - each with its title, the options of the exact variant that would be ordered, its price, shelf, brand and facts, and after '||' the fact named for a requirement where the page has one.

YOUR ANSWER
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

SEAT_CHECK = ModelSeat('judge', 'Which listings state every requirement.', BRIEF_CHECK, CHECK_FIELDS, 8192, (GLM_FLASH, GLM_FLASH, GLM))

NAMES_FIELDS = Schema.fields({
    "marks": {"type": "array", "items": {"type": "string"}, "description": "For each text, in the order given, one entry '<number> <mark>', where the mark is one of only, shade, among, other or none."}}, ["marks"])

BRIEF_NAMES = """You work for a shopping assistant as the reader of a single property of an item - its colour, or the material it is made of - and you report what each given text itself states about that property. The assistant succeeds only when the ordered item meets all of the shopper's requirements, and a single misread costs the shopper's trust. So take from each text just what its words state; what they leave unsaid stays unsaid.

INPUT
The item, the property, the wanted value, and numbered texts. Each text is either the variant's own words or the listing's title.

OUTPUT
- marks: for each text, in the order given, one entry '<number> <mark>', where the mark is one of only, shade, among, other or none:
  only - the words name the wanted value (by that same word, or by another word sellers use for it), and they name no further value of the property;
  shade - for colours alone: the words name a single colour whose word differs from the wanted colour's own, yet whose tone most buyers place inside the wanted colour's family; no further colour is named;
  among - the words name the wanted value and, beside it, a second value of the property (two colours, two materials), so which of them the item is stays open;
  other - the words name a value of the property, and that value is a different one;
  none - you can point to no word in the text that names a value of the property.

BLOCK 1 - CUT INTO PARTS FIRST (this block comes before every block below)
- Parts are separated by '+', '/', ',', '|' and by a dash with a space on each side. A part may be a colour, a print or picture, a shape, a size, or a piece of the item.
- A part that is a print, a picture, a pattern, a shape, a size or a piece tells you nothing about the colour, even when the thing it shows has a colour of its own.
- When one of the listing's facts gives that same word as the item's pattern, print or design, the word in the variant's name shows that design and tells no colour: none.

BLOCK 2 - WORDS THAT NAME NO VALUE
- Weigh the asked property alone: sizes, codes, counts and every other detail are not values of it.
- A word cut short or misspelled (with letters missing, swapped or changed) names no value of the property: none.
- A part without any colour word names no colour: none. A scent, a flavour, a fruit, a flower, a plant or a stone standing alone counts as no colour, whatever colour that thing usually has.

BLOCK 3 - COLOUR TONES
- The wanted colour made lighter or darker - by a word that tells only how light, dark, pale, deep or bright it is, as light-, dark-, off- - is simply the wanted colour itself.
- A tone that carries a name of its own counts as shade only if most buyers would sort it with the wanted colour. But a tone on the border of two colour families, or one that buyers sort with a different colour, is other.
- Inside one part, a single name that joins two different colours (the wanted colour next to a word that is itself the name of a colour), or a colour joined with a metal, is a different colour: other.
- The wanted colour's own word next to words that name no colour (a thing, a flavour, a scent, a model or a style) still names the wanted colour.

BLOCK 4 - MATERIALS
- The variant's words describe the exact item sold: a material they name is the item's material, whatever the title lists.
- A name that gives two materials of the item is among.
- A material named for a part of the item itself (its handle, its strap, its base) is the item's material: only.
- A material named just for the thing the item fits or goes with (a holder for a <material> thing) is none for the item.

Every text gets one mark, in the order given."""

SEAT_NAMES = ModelSeat('names', 'What each text names for one property.', BRIEF_NAMES, NAMES_FIELDS, 4096, (GLM_FLASH, GLM_FLASH, GLM))

FIGURES_FIELDS = Schema.fields({
    "values": {"type": "array", "items": {"type": "string"}, "description": "One entry per listing, in order: '<number> <figure> \"<words>\"' with the figure as a plain number in one unit for every listing and the listing's own words it was read from, in double quotes; or '<number> none' when the listing's words state none."},
    "better": {"type": "string", "enum": ["higher", "lower"], "description": "Whether a higher or a lower figure is better for this priority."},
    "unit": {"type": "string", "description": "The one unit every figure is written in (empty for a plain count)."}}, ["values", "better", "unit"])

BRIEF_FIGURES = """You read store listings for a shopping assistant. A shopper said what makes one fitting item better than another: their priority. For each listing, read the figure this priority is about from the listing's own words, for the exact variant that would be ordered. The shopper trusts the assistant only if what it reads is what the page says: never assume, guess or fill in.

WHAT YOU ARE GIVEN
The item, the shopper's priority, sometimes the unit every figure must be written in, then numbered listings: the title, the variant's options, the price, the shelf, the brand and the facts.

YOUR ANSWER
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

SEAT_FIGURES = ModelSeat('rank', "Each listing's figure for the shopper's priority.", BRIEF_FIGURES, FIGURES_FIELDS, 4096, (GLM_FLASH, GLM_FLASH, GLM))

FIGURES_LATE_RULES = """
8. The whole list of facts. This time every fact of the listing is shown: read the fact labelled with the measure even when many other facts stand around it.
9. Only figures the page writes. A figure counts only when the page itself writes it next to a unit of the very measure asked about; a count stands next to a word for pieces. Nothing is computed from the figures of some other measure (no volume from the sides or the size of a box, no power from a voltage), and a figure next to the unit of a different measure is not taken: the entry is none."""

SEAT_FIGURES_LATE = ModelSeat('rank', "Each listing's figure for the shopper's priority.",
                              BRIEF_FIGURES.replace("\nOne entry per listing.", FIGURES_LATE_RULES + "\nOne entry per listing."),
                              FIGURES_FIELDS, 4096, (GLM_FLASH, GLM_FLASH, GLM))

FINAL_FIELDS = Schema.fields({
    "requirements": {"type": "array", "description": "Every requirement on the item itself that holds now, one entry each, with every candidate sorted under it.", "items": {
        "type": "object", "properties": {
            "requirement": {"type": "string", "description": "'<property>: <value>' in the shopper's words. A property of the item itself only: never the price, the spending limit, the stock, the store's category, the shopper's priority between fitting items, or why or for whom the shopper buys."},
            "stated_by": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words state this value for the variant that would be ordered."},
            "missed_by": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words state another value for this property, or say nothing that states it."},
            "unclear_in": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words leave it open (the value listed among others, two places on the page disagreeing)."}},
        "required": ["requirement", "stated_by", "missed_by", "unclear_in"]}},
}, ["requirements"])

BRIEF_FINAL = """Your job is the last review before a shopping assistant places an order. From the shopper's messages, write down every point the item has to meet; then, for each point, file every candidate listing by what its page shows. The assistant orders only a listing that shows every point, so a point that is left off or misread sends the wrong item to the shopper. Work from the written text alone: a value counts where the text shows it.

OUTPUT
requirements - one entry per point the shopper set for the item. Each entry holds requirement, written '<property>: <value>' in the shopper's wording, and three lists of candidate numbers: stated_by, missed_by and unclear_in. In every entry each candidate number goes into exactly one of the three lists, and every candidate is filed.

THE CORE TEST - for each entry and each candidate, on the variant that would ship (<variant_to_order>)
1. Find the place on that candidate's page that speaks to the property: an option, the fact labelled with the property, or the title. Read the words there.
2. File the number:
   - stated_by: those words give the wanted value for this variant;
   - missed_by: they give a different value, or no place on the page speaks to the property ("not on the page" is a finding, and it goes here);
   - unclear_in: they speak to the property but leave the value open.
3. Evidence is that candidate's own options, facts and title as shown here. What the item is called, its brand, and what such products usually are or have tell nothing about the value.
4. When the words leave the value open, the number goes to unclear_in rather than stated_by. A candidate is orderable only when it sits in stated_by under every entry; when none does, the assistant orders nothing, and that case is handled for you, so file strictly and let a close candidate fall short.

THE MESSAGE YOU RECEIVE (tagged parts)
<shopper_words> - the sole source of what the shopper wants.
  <request>: the shopper's first message. Every requirement begins here.
  <conversation>: each <turn> where the shopper spoke, oldest first. Inside a turn, <assistant> holds what the assistant wrote (a question or a reply) and <shopper> holds the shopper's message. A message either answers the question of its own turn or brings up something new. A later message alters the request only as far as its wording reaches, and where two messages conflict, the more recent one wins.
<assistant_notes> - the assistant's summary of those messages: the <item>, each <requirement>, the <spending_limit> now in force, the <priority> among fitting items, and any wish <set_aside>. Compare each note with <shopper_words>; where they disagree, go by <shopper_words>.
<candidates> - numbered <candidate> listings. Each carries a <title>, a <brand> and a <shelf>; the <variant_to_order> with its <options>, its <price> and its <stock> as last read; the <facts> the store keeps for the listing; and its <other_variants>. All of them were in stock and inside the spending limit when last read.

PART A - THE POINTS THAT HOLD NOW
Go through the shopper's messages from the first to the last, and keep every point about the item itself that still stands after the last one.
Collect:
 - From the request, each detail about the item: its material, its colour, an amount with its unit (what it holds; its size, length, weight or strength; the number of pieces sold together), its pattern, shape, style, finish, kind or type, and anything it has to fit, match, include or contain.
 - From answers, every value given in reply to a question. An answer removes an earlier value only when it says so.
 - From additions, any message saying the item must also have or be something.
Update the list:
 - Swap: a message that puts a new value where an old one was (instead, forget, change, switch, replace, no longer, rather than) removes that single old value and nothing more; the new value joins the list.
 - Withdrawal: a value taken back with no substitute leaves the list.
 - Second value: when the shopper asks for a further value of a property that already has one (another style, another concern, another feature), keep both, each as its own entry.
 - Two doubted wishes: when the request questions whether one item can give two wishes, keep the one the shopper ranked higher and leave out the other; once the shopper says both, keep both; until the shopper says which, keep neither.
The value is the thing named. The property's own name, a word of that name, and the item's name said again serve only as labels, never as values: when a message names a thing together with the property or kind it belongs to, the thing named is that property's value.
Leave to the assistant, outside this list (an entry for any of them is an error): the kind of item itself, which the shelf settles; the price and the spending limit; being in stock, available or ready; the store's category or shelf; the shopper's priority among fitting items (the most, the least, the largest or the cheapest of something); the reason for buying or who it is for; a wish set aside.

PART B - FILING EACH CANDIDATE
Which words decide, strongest first:
 Source 1 - the variant's own options. For colour, size, amount and count the options decide, even when the title or a fact written for the whole listing says otherwise (titles often list the colours or sizes of every variant).
 Source 2 - a fact whose label names the property, when it gives one value. When the property is type, style, feature, scent, flavour, ingredient, or the thing the item fits, this labelled fact ranks above options and title: when it gives a different value, the candidate goes to missed_by regardless of options and title.
 Source 3 - the title. It counts for material, amount and count alone, and only when neither options nor facts address the property; in that case the title's word puts the candidate in stated_by, even if the material it names belongs to just one component of the item. Colour, type, style and feature named by the title alone: unclear_in.
stated_by - the words show the value:
 - Wording: the identical word, a plain synonym, or the same word spelt another accepted way. Misspelt forms (letters dropped or swapped) go to unclear_in.
 - Amount: the same quantity expressed in whatever unit or notation, after an exact conversion (a nearby rounded figure is a different quantity), or a range written for this variant that contains it. A deal (buy <n> take <m>, or its short form) is an offer and gives no count of pieces; '<n> in 1' gives no count of <n> pieces; a figure for another measure of the item (an opening, a cut-out, a hole, a thread) or for a part sold with it gives none of the wanted amount.
 - Colour: the colour itself or a shade of it: the colour with deep, pale, dark or light in front; the colour preceded by a shade word from its own family; or a family member's shade name by itself. The colour's word still shows it when it sits in the options beside words that name no colour (a thing, a flavour, a scent, a model), and when it is joined to what the item itself gives off or leaves behind in use (its glow, its mark): that colour belongs to the variant.
 - Material: the options name the material, or the property's own fact does, or the title does when source 3 permits.
missed_by - the words show something else, or nothing:
 - the options give another value of the property (a different colour, size, count or amount), or the property's own fact gives another value;
 - the wanted colour is fused in one name with a metal or with a colour from another family, a colour from another family is placed before it, or two colours stand side by side: each of these is another colour;
 - the wanted figure belongs to a different variant: another variant's options give it while this variant's options give something else;
 - one figure from a measurement over several dimensions (length x width x height) shows only the dimension it stands for;
 - the value describes only something else: an accessory, a free gift, the packaging, another piece of a set, or what the item works with. A value given for a part of the item itself (its handle, its strap, its base) describes the item;
 - the value appears only in a fact about another property: a fact speaks only for the property its own label names;
 - no place on the page gives it.
unclear_in - the words leave it open:
 - the property's own fact lists several values with the wanted one among them, and nothing else on the page says which one this item is;
 - more than one amount or count appears in the title, one per variant it is sold in, while the options leave open which one is this variant's;
 - colour, type, style or feature is named by the title alone (source 3);
 - the title names the item itself with a different value of the property than its fact or its options give (a fact giving one material while the title says the item is of another);
 - the page names a more specific kind of the value asked for, and the asked-for word appears nowhere: a store may file a specific kind apart from the wider one.

LAST PASS
Under each entry, confirm that every candidate number appears exactly once. A candidate is chosen only when it sits in stated_by under every entry, so when unsure, file it under unclear_in."""

SEAT_FINAL = ModelSeat('decide', "Every requirement on the item, with the candidates that state it.", BRIEF_FINAL, FINAL_FIELDS, 16384,
                       (GLM_CHECK, GLM_CHECK, GLM_DEEP))

STORE_WORDS_FIELDS = Schema.fields({
    "marks": Schema.strings("One entry per store entry, in the order shown: '<number> <same|kind|other|unclear>'."),
}, ["marks"])

BRIEF_STORE_WORDS = """You read a store's own words for a shopping assistant. A shopper requires one value for one property of an item. Stores write a value in their own words - another spelling, a synonym, a technical word, an abbreviation, a specific kind of it, the same amount in another unit - and the assistant can find and check listings only by the words the store actually uses. You are given the entries this store's listings use for that property (fact entries and the names of variants) and you say which of them state the wanted value.

WHAT YOU ARE GIVEN
The item, the property, the wanted value, the shopper's words that set it, and numbered store entries.

YOUR ANSWER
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

SEAT_STORE_WORDS = ModelSeat('store_words', "Which of the store's entries state a required value.", BRIEF_STORE_WORDS, STORE_WORDS_FIELDS, 8192, (GLM_FLASH, GLM_FLASH, GLM))


class Judge(Part):
    def __init__(self) -> None:
        self.verdicts: Dict[Key, Dict[str, Any]] = {}
        self.judged_under = ""
        self.judged_count = 0
        self.judge_room = CHECK_CAP
        self.name_rounds = 0
        self.figure_room = FIGURE_CAP
        self.late_figures: Set[Key] = set()
        self.unit_checked = False
        self.unit_barred: Optional[Tuple[str, str]] = None
        self.reopened = ""
        self.store_reads = 0
        self.store_seen: Dict[Tuple[str, str], Set[str]] = {}
        self.decide_count = 0
        self.decided: Dict[str, Tuple[Optional[Key], bool]] = {}
        self.order_marks: Dict[Key, str] = {}
        self.marks_for = ""
        self.unmet: List[Dict[str, Any]] = []
        self.figure_reads: Dict[Key, Tuple[ModelSeat, str, Tuple[Key, ...]]] = {}
        self.figures_twice: Set[Key] = set()

    def verdict(self, key: Key) -> Dict[str, Any]:
        return self.verdicts.get(key) or {}

    def settle(self) -> None:
        if self.clock.overdue() and self.verdicts:
            return
        shelf = self.catalog.named_shelf()
        shelf_words = set(Text.label_key(shelf).split())
        kinds = [set(Text.label_key(part).split()) for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", Text.lowered(shelf)) if Text.label_key(part).strip()]

        def the_shelf_itself(r: Dict[str, Any]) -> bool:
            words = set(Text.label_key(r["value"]).split())
            if len(kinds) >= 2 and any(words <= kind for kind in kinds) and not all(kind <= words for kind in kinds):
                return False
            return bool(r.get("stated") and shelf_words and words <= shelf_words)
        self.order.requirements = [r for r in self.order.requirements if not the_shelf_itself(r)]
        self.order.opening = [r for r in self.order.opening if not the_shelf_itself(r)]
        self.matcher.unit_check()
        self.name_check()
        held = self.order.requirements
        stamp = json.dumps([held, self.order.priority, self.matcher.lenient, len(self.matcher.named_as), self.matcher.unit_version], sort_keys=True)
        if stamp != self.judged_under:
            self.verdicts, self.judged_under = {}, stamp
        for key in self.sieve.candidates():
            if key in self.verdicts:
                continue
            self.verdicts[key] = {"kind_ok": self.catalog.in_category(self.catalog.pages[key[0]]),
                                  "met": [self.matcher.settled(key, r) for r in held], "by": "words"}

    def ask_reader(self) -> None:
        held = self.order.requirements
        open_keys = [k for k in self.verdicts if self.sieve.affordable(k) and self.verdicts[k].get("by") == "words" and self.verdicts[k].get("kind_ok")
                     and not self.sieve.fits_words(k) and not any(self.matcher.plain(k, r) == -1 for r in held)]
        open_keys.sort(key=lambda k: -sum(self.matcher.plain(k, r) for r in held))
        batch = open_keys[:CHECK_CARDS]
        if not batch or not self.desk.can_think() or self.judged_count >= self.judge_room:
            return
        self.judged_count += len(batch)
        wanted = "\n".join(f"{i}. {r['property']}: {r['value']}" for i, r in enumerate(held, start=1)) or "(none beyond the kind of thing)"
        text = (f"The shopper's own words, in order (what each requirement means):\n{self.reader.shopper_words()}\n\n"
                f"The shopper wants: {self.order.item}\nRequirements, in order:\n{wanted}\n"
                + (f"Priority between fitting items: {self.order.priority}\n" if self.order.priority else "")
                + "\nListings:\n" + "\n".join(self.card(i, key) for i, key in enumerate(batch, start=1)))
        answer = self.desk.ask(SEAT_CHECK, text) or {}
        marks = answer.get("marks")
        marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
        for mark in marks:
            found = re.match(r"\s*\[?(\d+)\]?\W+([KkXx])\W*([YyNn\s,]*)", str(mark))
            if not found or not 1 <= int(found.group(1)) <= len(batch):
                continue
            key = batch[int(found.group(1)) - 1]
            said = [x in "Yy" for x in re.findall(r"[YyNn]", found.group(3))]
            said += [False] * (len(held) - len(said))
            met = [self.matcher.settled(key, r) or (said[i] and self.matcher.plain(key, r) != -1 and self.matcher.kind(r) != "colour"
                                                    and (not re.search(r"\d", r["value"]) or self.sieve.figure_on_page(key, r)))
                   for i, r in enumerate(held)]
            self.verdicts[key] = {"kind_ok": found.group(2) in "Kk", "met": met, "by": "reader"}
        for key in batch:
            if self.verdicts[key].get("by") == "words":
                self.verdicts[key]["by"] = "reader"
        for proof in answer.get("proof") or []:
            if isinstance(proof, dict) and isinstance(proof.get("n"), int) and 1 <= proof["n"] <= len(batch):
                self.verdicts[batch[proof["n"] - 1]].update({k: proof.get(k) for k in ("where", "words", "rank_value")})
        self.session.note(f"reader judged {len(batch)}: " + " | ".join(str(m)[:12] for m in marks)[:260])
        self.planner.add_queries(answer.get("queries") or [])

    def card(self, number: int, key: Key, every_fact: bool = False) -> str:
        page = self.catalog.pages[key[0]]
        held = self.order.requirements
        named_words = {w for r in held for w in Text.name_words(r["property"])} | Text.name_words(self.order.priority)
        value_words = {w for r in held for w in Text.stems(r["value"])}
        width, shown = (60, None) if every_fact else (36, 5)
        close, other = [], []
        for label, value in (page.get("facts") or {}).items():
            if Text.name_words(label) & named_words or Text.stems(value) & value_words:
                close.append(f"{label} = {str(value)[:110]}")
            else:
                other.append(f"{label} = {str(value)[:width]}")
        facts = "; ".join(close + other[:shown])
        for position, requirement in enumerate(held, start=1):
            named = self.matcher.named_facts(page, requirement)
            if named:
                facts += f" || the fact named for requirement {position}: " + "; ".join(f"{label} = {value[:110]}" for label, value in named)
        price = self.catalog.price(key)
        return (f"[{number}] title: {str(page.get('title') or '')[:150]} | options: {self.catalog.variant_of(key).get('options') or '-'} | price: {price} | "
                f"category: {' > '.join(str(x) for x in (page.get('category_path') or [])[-2:])} | brand: {page.get('brand') or '-'} | facts: {facts or '-'}")

    def name_check(self) -> None:
        for requirement in self.order.requirements:
            kind = self.matcher.kind(requirement)
            if kind not in ("colour", "material") or not self.desk.can_think() or self.name_rounds >= 10:
                continue
            others = [r for r in self.order.requirements if r is not requirement]
            waiting = []
            for key in self.sieve.candidates():
                tag = (key, requirement["property"], requirement["value"])
                if tag in self.matcher.named_as or any(self.matcher.plain(key, r) < 1 for r in others):
                    continue
                page = self.catalog.page(key)
                options = str(self.catalog.options(key) or "").strip()
                title = f"title: {str(page.get('title') or '')[:150]}"
                if kind == "colour":
                    texts = [f"variant: {options}" if options else title]
                else:
                    texts = [title] + ([f"variant: {options}"] if options else [])
                waiting.extend((tag, text) for text in texts)
            waiting = waiting[:16]
            if not waiting:
                continue
            self.name_rounds += 1
            asked = (f"Item: {self.order.item}\nProperty: {requirement['property']}\nWanted value: {requirement['value']}\n\nTexts:\n"
                     + "\n".join(f"[{i}] {text}" for i, (_, text) in enumerate(waiting, start=1)))
            answer = self.desk.ask(SEAT_NAMES, asked) or {}
            marks = answer.get("marks")
            marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
            numbered = all(re.match(r"\s*\[?\d+", str(mark)) for mark in marks)
            if numbered or len(marks) == len(waiting):
                for position, mark in enumerate(marks, start=1):
                    word = re.search(r"\b(only|shade|among|other|none)\b", Text.lowered(mark))
                    number = re.match(r"\s*\[?(\d+)", str(mark))
                    at = int(number.group(1)) if numbered else position
                    if word and 1 <= at <= len(waiting):
                        tag, text = waiting[at - 1]
                        found = "other" if word.group(1) == "shade" and kind != "colour" else word.group(1)
                        if text.startswith("variant: ") and found != "none" or tag not in self.matcher.named_as:
                            self.matcher.named_as[tag] = found
            for tag, _ in waiting:
                self.matcher.named_as.setdefault(tag, "unread")
            self.matcher.read_cache.clear()
            self.session.note(f"names {requirement['value']}: " + " ".join(f"{i}:{self.matcher.named_as[tag]}" for i, (tag, _) in enumerate(waiting, start=1))[:240])

    @staticmethod
    def unit_of(text: Any) -> str:
        return Text.unit_word((re.findall(r"[a-z]+", Text.lowered(text)) or [""])[0])

    def figures_text(self, keys: List[Key], late: bool) -> str:
        unit, barred = self.sieve.figure_unit, self.unit_barred
        return (f"Item: {self.order.item}\nThe shopper's priority: {self.order.priority}\n"
                + (f"Write every figure in this unit, as for the listings read before: {unit}\n" if unit else "")
                + (f"The unit {barred[0]} measures the required {barred[1]}, not this priority: write no figure in it.\n" if barred else "")
                + "\nListings:\n" + "\n".join(self.card(i, key, late) for i, key in enumerate(keys, start=1)))

    def rank_by_priority(self, every: bool = False, pick: bool = False) -> None:
        if not self.order.priority or self.sieve.priced_priority():
            return
        for _ in range(4 if every else 1):
            fitting = self.sieve.ranked()
            late = self.episode.stand_in is not None
            if late and not self.unit_checked:
                self.unit_checked = True
                self.bar_borrowed_unit(fitting)
                self.reopen_unit()
            done = self.late_figures if late else self.sieve.figures
            keys = [k for k in fitting if k not in done and not (k[0] in self.catalog.pages and self.sieve.counted_figure(k)[0])][:CHECK_CARDS]
            if (not keys or not self.desk.can_think() or len(self.sieve.figures) >= self.figure_room + len(self.late_figures)
                    or (len(fitting) < 2 and not every)):
                break
            seat, text = SEAT_FIGURES_LATE if late else SEAT_FIGURES, self.figures_text(keys, late)
            answer = self.desk.ask(seat, text) or {}
            if late and self.reopened:
                self.after_reopen(answer, fitting, keys)
            if late:
                self.late_figures.update(keys)
                if not answer.get("values"):
                    continue
                for key in keys:
                    self.sieve.figures.pop(key, None)
                    self.sieve.figure_quotes.pop(key, None)
            if str(answer.get("better") or "").lower() in ("higher", "lower"):
                self.sieve.better = str(answer["better"]).lower()
            unit = answer.get("unit")
            if not self.sieve.figure_unit and isinstance(unit, str) and not (self.unit_barred and Text.same_unit(self.unit_of(unit), self.unit_barred[0])):
                self.sieve.figure_unit = " ".join(unit.split())[:20]
            entries = self.take_figures(keys, answer.get("values"))
            self.figure_reads.update((key, (seat, text, tuple(keys))) for key in keys)
            self.figures_twice.difference_update(keys)
            self.session.note(f"ranked by {self.order.priority!r}: " + " ".join(entry[:14] for entry in entries)[:200])
        if pick:
            self.confirm_lead()

    def confirm_lead(self) -> None:
        lead = [k for k in self.sieve.ranked() if k not in self.sieve.gone][:2]
        once = [k for k in lead if k not in self.figures_twice and k in self.figure_reads and Text.numeric(self.sieve.figures.get(k))]
        if len(lead) < 2 or not once or not self.desk.can_think() or self.clock.now() > VOTE_STOP:
            return
        first = {k: self.sieve.figures[k] for k in once}
        self.sieve.figures.update(dict.fromkeys(once))
        try:
            unread = self.sieve.ranking()
        finally:
            self.sieve.figures.update(first)
        if lead[0] in unread and lead[1] in unread and unread.index(lead[0]) < unread.index(lead[1]):
            return
        self.figures_twice.update(once)
        again: Dict[Key, Any] = {}
        for seat, text, keys in dict.fromkeys(self.figure_reads[k] for k in once):
            answer = self.desk.ask(seat, text)
            if answer is None:
                continue
            kept = (dict(self.sieve.figures), dict(self.sieve.figure_quotes))
            try:
                for key in keys:
                    self.sieve.figures.pop(key, None)
                self.take_figures(list(keys), answer.get("values"))
                again.update((k, self.sieve.figures.get(k)) for k in once if k in keys)
            finally:
                for store, saved in zip((self.sieve.figures, self.sieve.figure_quotes), kept):
                    store.clear()
                    store.update(saved)
        for key, value in again.items():
            if not (Text.numeric(value) and abs(float(value) - float(first[key])) < 1e-9):
                self.sieve.figures[key] = None
        self.session.note(f"the leaders' figures read again: {[(first[k], again.get(k, '-')) for k in once]}")

    def take_figures(self, keys: List[Key], values: Any) -> List[str]:
        values = re.split(r"[\n;]+", values) if isinstance(values, str) else (values or [])
        entries = self.in_order([str(entry) for entry in values], len(keys))
        numbered = [re.match(r"\s*\[?(\d+)\]?\W+(-?\d+(?:\.\d+)?)", entry) for entry in entries]
        if not any(numbered) and len(entries) == len(keys):
            for key, entry in zip(keys, entries):
                bare = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*", entry)
                if bare:
                    self.sieve.figures[key] = float(bare.group(1))
        else:
            for found, entry in zip(numbered, entries):
                quoted = re.search(r'"(.{1,80})"\s*$', entry) or re.search(r'"(.{1,80})"', entry)
                alone = re.match(r"\s*(-?\d+(?:\.\d+)?)", entry) if len(keys) == len(entries) == 1 and quoted else None
                if not (found and 1 <= int(found.group(1)) <= len(keys)) and alone and Text.says_amount(quoted.group(1), float(alone.group(1))):
                    found = re.match(r"(\d+) (-?\d+(?:\.\d+)?)", "1 " + alone.group(1))
                if not (found and 1 <= int(found.group(1)) <= len(keys)):
                    continue
                key = keys[int(found.group(1)) - 1]
                words = quoted.group(1) if quoted else ""
                if words and (not self.unit_written(key, words) or self.other_unit(words, float(found.group(2)))):
                    self.sieve.figures[key] = None
                    continue
                self.sieve.figures[key] = float(found.group(2))
                if words:
                    self.sieve.figure_quotes[key] = words
        for key in keys:
            self.sieve.figures.setdefault(key, None)
        return entries

    def other_unit(self, words: str, figure: float) -> bool:
        named = Text.unit_word("".join(Text.lowered(self.sieve.figure_unit).split()))
        if not named:
            return False
        for number, letters in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)\s?([a-z]+)", Text.lowered(words)):
            if abs(float(number) - figure) < 1e-9 and len(letters) <= 4:
                letters = Text.unit_word(letters)
                return letters[0] != named[0] and letters[-1] == named[-1] and not Text.same_unit(letters, named)
        return False

    def unit_written(self, key: Key, words: str) -> bool:
        unit = self.sieve.figure_unit
        if not unit or Text.shows_amount(words, unit):
            return True
        page = self.catalog.page(key)
        texts = [page.get("title"), self.catalog.options(key)] + [f"{label} {value}" for label, value in (page.get("facts") or {}).items()]
        return Text.unit_elsewhere(words, texts, unit)

    def bar_borrowed_unit(self, fitting: List[Key]) -> None:
        unit = self.unit_of(self.sieve.figure_unit)
        stated = [float(f) for f in (self.sieve.figure(k) for k in fitting) if Text.numeric(f)]
        if not unit or self.sieve.counted_word() or len(stated) < 2 or len(set(stated)) != 1:
            return
        amount = stated[0]
        ranked_words = Text.name_words(self.order.priority)
        for requirement in self.order.requirements:
            reading = self.matcher.units_read(requirement)
            if not reading or Text.name_words(requirement["property"]) & ranked_words:
                continue
            if not any(Text.same_unit(Text.unit_word(word), unit) and abs(given - amount) < 1e-6 for word, given in reading["same"].items()):
                continue
            self.unit_barred = (unit, str(requirement["property"]))
            self.sieve.figure_unit = ""
            for key in fitting:
                self.sieve.figures.pop(key, None)
                self.sieve.figure_quotes.pop(key, None)
            self.sieve.count_cache.clear()
            self.session.note(f"the figures for {self.order.priority!r} were the required {requirement['property']} in {unit}: read again without that unit")
            return

    def reopen_unit(self) -> None:
        unit = self.unit_of(self.sieve.figure_unit)
        if not unit or self.unit_barred or not self.unit_counts(unit) or self.priority_counts(unit):
            return
        self.session.note(f"the unit {self.sieve.figure_unit!r} for {self.order.priority!r} counts things the priority does not: "
                          "read again with every fact shown")
        self.reopened, self.sieve.figure_unit = self.sieve.figure_unit, ""
        self.sieve.count_cache.clear()

    def after_reopen(self, answer: Dict[str, Any], fitting: List[Key], keys: List[Key]) -> None:
        old, self.reopened = self.reopened, ""
        unit = answer.get("unit")
        if not answer.get("values") or not isinstance(unit, str):
            self.sieve.figure_unit = old
            return
        if Text.same_unit(self.unit_of(unit), self.unit_of(old)):
            return
        for key in fitting:
            if key not in keys:
                self.sieve.figures.pop(key, None)
                self.sieve.figure_quotes.pop(key, None)

    def unit_counts(self, unit: str) -> bool:
        said = Text.word_list(self.interviewer.unit_names.get(unit) or "")
        return said[-1:] == ["count"] or Text.singular(unit) in Text.name_words(self.order.item)

    def priority_counts(self, unit: str) -> bool:
        said = {Text.unit_word(w) for w in Text.word_list(Text.lowered(self.order.priority))}
        return bool(self.sieve.counted_word()) or unit in said or "count" in self.interviewer.compared_words

    @staticmethod
    def in_order(entries: List[str], count: int) -> List[str]:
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

    def store_entries(self, requirement: Dict[str, Any]) -> List[str]:
        related, inferred, _ = self.matcher.own_labels(requirement)
        kind = self.matcher.kind(requirement)
        figures = bool(re.search(r"\d", requirement["value"]))
        counts: Dict[str, int] = {}
        for page in self.catalog.shelved_pages():
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    for entry in Text.entries(value):
                        counts[entry] = counts.get(entry, 0) + 1
            if kind in ("colour", "amount"):
                for variant in page.get("variants") or []:
                    for entry in Text.entries(variant.get("options")):
                        if len(entry.split()) <= 5:
                            counts[entry] = counts.get(entry, 0) + 1
        known = Matcher.forms(requirement)
        own = {w for form in known for w in form.split()}
        entries = [e for e in counts if 2 <= len(e) <= 60 and bool(re.search(r"\d", e)) == figures and e not in known]

        def near(entry: str) -> bool:
            return any(Text.same_word(w, o) or Text.one_letter_apart(w, o) for w in entry.split() for o in own)
        return sorted(entries, key=lambda e: (not near(e), -counts[e], e))

    @staticmethod
    def spelled_alike(entry: str, value: str) -> bool:
        if re.sub(r"[\s\-]+", "", entry) == re.sub(r"[\s\-]+", "", value):
            return True
        mine, theirs = entry.split(), value.split()
        return len(mine) == len(theirs) and all(Text.same_word(a, b) or Text.one_letter_apart(a, b) for a, b in zip(mine, theirs))

    def read_store_words(self) -> bool:
        learnt = False
        for requirement in list(self.order.requirements):
            if self.store_reads >= STORE_WORDS_CAP or not self.desk.can_think() or self.clock.late():
                break
            tag = (Text.lowered(requirement["property"]), Text.lowered(requirement["value"]))
            asked = self.store_seen.setdefault(tag, set())
            fresh = [e for e in self.store_entries(requirement) if e not in asked]
            if not fresh or (asked and len(fresh) < 3):
                continue
            batch = fresh[:STORE_ENTRY_CAP]
            asked.update(batch)
            self.store_reads += 1
            same, sought, other = self.store_marks(requirement, batch)
            for held in self.order.requirements + self.order.opening:
                if (Text.lowered(held["property"]), Text.lowered(held["value"])) == tag:
                    self.file_store_words(held, same, sought, other)
            learnt = learnt or bool(same or sought or other)
            self.session.note(f"store words for {requirement['property']} = {requirement['value']}: same {same[:8]} searched {sought[:8]} other {other[:8]}")
        if learnt:
            self.matcher.read_cache.clear()
            self.settle()
            self.planner.add_queries(self.planner.store_queries(), first=True)
        return learnt

    def store_marks(self, requirement: Dict[str, Any], batch: List[str]) -> Tuple[List[str], List[str], List[str]]:
        said = next((line for _, line in reversed(self.reader.shopper_lines()) if Text.says_value(line, requirement["value"])), self.order.request)
        text = (f"Item: {self.order.item}\nProperty: {requirement['property']}\nWanted value: {requirement['value']}\n"
                f'The shopper\'s words that set it: "{said[:400]}"\n\nStore entries:\n' + "\n".join(f"[{i}] {e}" for i, e in enumerate(batch, start=1)))
        answer = self.desk.ask(SEAT_STORE_WORDS, text) or {}
        marks = answer.get("marks")
        marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
        same: List[str] = []
        sought: List[str] = []
        other: List[str] = []
        figured = bool(re.search(r"\d", requirement["value"]))
        material = (self.matcher.kind(requirement) == "material" or "material" in Text.lowered(requirement["property"])
                    or self.matcher.picks_kind(requirement) is not None)
        plain_value = " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(requirement["value"])))
        for mark in marks:
            found = re.match(r"\s*\[?(\d+)\]?\W+(same|kind|other|unclear)\b", Text.lowered(str(mark)))
            if not found or not 1 <= int(found.group(1)) <= len(batch):
                continue
            entry, said_as = batch[int(found.group(1)) - 1], found.group(2)
            if said_as in ("same", "kind") and figured:
                amount = self.amount_entry(entry, requirement)
                if amount:
                    same.append(amount)
            elif said_as in ("same", "kind"):
                named = self.spelled_alike(entry, plain_value) or material and set(plain_value.split()) <= {Text.singular(w) for w in Text.word_list(entry)}
                (same if named else sought).append(entry)
            elif said_as == "other" and not figured and self.names_other(entry, requirement):
                other.append(entry)
        return same, sought, other

    @staticmethod
    def amount_entry(entry: str, requirement: Dict[str, Any]) -> str:
        amounts = re.findall(r"\d+(?:\.\d+)?\s*[a-z]+", entry)
        if len(amounts) != 1:
            return ""
        given = [form for form in [requirement["value"]] + list(requirement.get("written") or []) + list(requirement.get("alike") or [])
                 if re.search(r"\d\s*[a-z]", Text.lowered(form))]
        return amounts[0] if any(Text.same_amount(form, amounts[0]) and Text.same_amount(amounts[0], form) for form in given) else ""

    @staticmethod
    def names_other(entry: str, requirement: Dict[str, Any]) -> bool:
        wanted = {w for form in Matcher.forms(requirement) for w in form.split()}
        words = set(entry.split())
        return bool(words & wanted) and not words <= wanted

    @staticmethod
    def file_store_words(held: Dict[str, Any], same: List[str], sought: List[str], other: List[str]) -> None:
        for field, learnt, most in (("store", same, 12), ("sought", sought, 12), ("alike", sought, 16), ("refused", other, 60)):
            if learnt:
                held[field] = list(dict.fromkeys(list(held.get(field) or []) + learnt))[:most]

    def decide(self, candidates: List[Key]) -> Tuple[Optional[Key], bool]:
        try:
            return self._decide(candidates)
        except Exception as exc:
            self.session.note(f"decide stopped: {type(exc).__name__}: {exc}")
            return None, False

    def _decide(self, candidates: List[Key]) -> Tuple[Optional[Key], bool]:
        keys = [k for k in dict.fromkeys(candidates) if k in self.verdicts and self.sieve.on_sale(k)][:FINAL_CARDS]
        if not keys or self.decide_count >= FINAL_CAP + FINAL_SPARE or self.clock.now() > FINAL_STOP or not self.desk.can_think():
            return None, False
        held = self.order.requirements
        text = self.final_text(keys)
        stamp = json.dumps(["%s::%s" % k for k in keys] + [held, self.order.budget, len(self.session.dialogue)], sort_keys=True, default=str)
        if stamp in self.decided:
            return self.decided[stamp]
        self.decide_count += 1
        answer = self.desk.ask(SEAT_FINAL, text)
        if not answer or not self.checked_requirements(answer):
            answer = self.desk.ask_agreed(SEAT_FINAL, text, self.decide_key, merge=self.decide_merge) or {}
        listed = self.checked_requirements(answer)
        if self.episode.stand_in is not None:
            listed = self.page_refuted(keys, listed)
        marks = self.marks_from(len(keys), listed)
        result: Tuple[Optional[Key], bool] = (None, False)
        if listed:
            self.order_marks = {key: marks[number] for number, key in enumerate(keys, start=1)}
            self.marks_for = json.dumps({"needs": held, "limit": self.order.budget}, sort_keys=True, default=str)
            self.unmet = [r for text, stated, _ in listed if not stated for r in self.requirements_in(text)]
            result = self.checked_choice(keys, marks, listed)
        self.session.note(f"decide: {''.join(marks.get(n, '-') for n in range(1, len(keys) + 1))} over {[t for t, _, _ in listed]}")
        if listed:
            self.repair_record([t for t, _, _ in listed])
        self.decided[stamp] = result
        return result

    def final_text(self, keys: List[Key]) -> str:
        safe = Reader.tag_safe
        notes = [f"<item>{safe(self.order.item, 120)}</item>"]
        notes += [f"<requirement>{safe(r['property'], 60)} = {safe(r['value'], 80)}</requirement>" for r in self.order.requirements] or ["<requirement>(none)</requirement>"]
        notes.append(f"<spending_limit>{self.order.budget if self.order.budget is not None else 'none'}</spending_limit>")
        if self.order.priority:
            notes.append(f"<priority>{safe(self.order.priority, 160)}</priority>")
        notes += [f"<set_aside>{safe(r['property'], 60)} = {safe(r['value'], 80)}</set_aside>" for r in self.order.set_aside
                  if not any(Reader.same_value(r["value"], x["value"]) for x in self.order.requirements)]
        return (f"<shopper_words>\n{self.reader.tagged_words()}\n</shopper_words>\n\n"
                "<assistant_notes>\n" + "\n".join(notes) + "\n</assistant_notes>\n\n"
                "<candidates>\n" + "\n".join(self.listing_text(i, k) for i, k in enumerate(keys, start=1)) + "\n</candidates>")

    @staticmethod
    def marks_from(count: int, listed: List[Tuple[str, Set[int], Set[int]]]) -> Dict[int, str]:
        def mark(number: int) -> str:
            if any(number in missed for _, _, missed in listed):
                return "N"
            return "Y" if listed and all(number in stated for _, stated, _ in listed) else "?"
        return {number: mark(number) for number in range(1, count + 1)}

    def checked_choice(self, keys: List[Key], marks: Dict[int, str], listed: List[Tuple[str, Set[int], Set[int]]]) -> Tuple[Optional[Key], bool]:
        lead = marks[1]
        if (lead == "Y" or (lead == "?" and "Y" not in marks.values()) or self.firm_misses(keys[0], listed)
                or (lead == "?" and self.options_settle(keys[0], listed))):
            return keys[0], False
        ranked = set(self.sieve.ranked())
        complete = [key for number, key in enumerate(keys, start=1) if number > 1 and marks[number] == "Y"]
        if lead == "?":
            least = self.sieve.trust(keys[0]) - 1e-9
            return next((k for k in complete if k in ranked and self.sieve.trust(k) >= least), keys[0]), False
        fitting = [k for k in keys if k in ranked]
        after = next((k for k in complete if k in fitting), None) or (None if fitting else next(iter(complete), None))
        return (after, False) if after else (None, True)

    def listing_text(self, number: int, key: Key) -> str:
        page = self.catalog.page(key)
        seen = self.catalog.seen(key)
        variant = self.catalog.variant_of(key)
        facts = "; ".join(f"{label} = {str(value)[:160]}" for label, value in (page.get("facts") or {}).items())
        others = []
        for other in page.get("variants") or []:
            if str(other.get("sku")) == key[1]:
                continue
            read = self.catalog.stock.get((key[0], str(other.get("sku")))) or {}
            stock = read.get("in_stock", other.get("in_stock"))
            others.append(f'"{other.get("options")}" {read.get("price", other.get("price"))}' + (" sold out" if stock is False else ""))
        shelf = " > ".join(str(x) for x in (page.get("category_path") or [])[-2:])
        safe = Reader.tag_safe
        return (f'<candidate number="{number}">\n'
                f"<title>{safe(page.get('title'), 200)}</title> <brand>{safe(page.get('brand') or '-', 80)}</brand> <shelf>{safe(shelf or '-', 120)}</shelf>\n"
                f"<variant_to_order><options>{safe(variant.get('options') or '-', 160)}</options> <price>{seen.get('price', variant.get('price'))}</price> "
                f"<stock>{'sold out' if seen.get('in_stock') is False else 'in stock'}</stock></variant_to_order>\n"
                f"<facts>{safe(facts or '-', 1500)}</facts>" + (f"\n<other_variants>{safe('; '.join(others[:10]), 800)}</other_variants>" if others else "")
                + "\n</candidate>")

    @staticmethod
    def numbers_in(entry: Dict[str, Any], field: str) -> Set[int]:
        got: Set[int] = set()
        for item in entry.get(field) or []:
            try:
                got.add(int(item))
            except (TypeError, ValueError):
                continue
        return got

    def checked_requirements(self, answer: Dict[str, Any]) -> List[Tuple[str, Set[int], Set[int]]]:
        out = []
        for entry in answer.get("requirements") or []:
            if not isinstance(entry, dict):
                continue
            text = " ".join(str(entry.get("requirement") or "").split())
            found = re.match(r"\s*([^:=]{2,60}?)\s*[:=]\s*(.{1,80}?)\s*$", text)
            if found and self.of_the_item(found.group(1), found.group(2)):
                out.append((text, self.numbers_in(entry, "stated_by"), self.numbers_in(entry, "missed_by")))
        return out

    def of_the_item(self, prop: str, value: str) -> bool:
        text = Text.lowered(f"{prop} {value}")
        if PURCHASE_TERMS.search(text) or re.search(r"\b(?:spend\w*|limit|costs?|afford\w*|priorit\w*)\b", text):
            return False
        ranked = {w for w in Text.content_words(self.order.priority) if not re.search(r"\d", w)}
        if ranked and (Text.content_words(value) - Text.name_words(prop)) & ranked:
            return False
        if re.search(r"\b(?:purpose|reason|recipient|gift)\b", Text.lowered(prop)):
            return False
        own = Text.content_words(f"{self.order.item} {self.order.category} {self.catalog.named_shelf()}")
        words = Text.content_words(value)
        kinds = [Text.content_words(part) for name in (self.order.item, self.catalog.named_shelf())
                 for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", Text.lowered(name)) if Text.content_words(part)]
        picks = len(kinds) >= 2 and words and any(words <= kind for kind in kinds) and not all(kind <= words for kind in kinds)
        if words and own and words <= own and not picks:
            return False
        for purpose in self.order.purposes:
            own = Text.content_words(purpose)
            if words and own and 2 * len(words & own) >= len(words):
                return False
        return True

    def decide_key(self, answer: Optional[Dict[str, Any]]) -> Any:
        return frozenset((Text.lowered(text), frozenset(stated), frozenset(missed)) for text, stated, missed in self.checked_requirements(answer or {}))

    @staticmethod
    def decide_merge(readings: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        fields = ("stated_by", "missed_by", "unclear_in")

        def value_of(entry: Dict[str, Any]) -> str:
            text = " ".join(str(entry.get("requirement") or "").split())
            return " ".join(Text.word_list(text.split(":", 1)[-1] if ":" in text else text))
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
            for number in sorted(set().union(*(Judge.numbers_in(h, f) for h in holders for f in fields))):
                votes = [f for h in holders for f in fields if number in Judge.numbers_in(h, f)]
                best = max(fields, key=votes.count)
                entry[best if votes.count(best) * 2 > len(holders) else "unclear_in"].append(number)
            merged.append(entry)
        return {"requirements": merged} if merged else None

    def requirements_in(self, text: str) -> List[Dict[str, Any]]:
        words = set(Text.word_list(Text.lowered(text)))
        return [r for r in self.order.requirements if set(Text.word_list(Text.lowered(r["value"]))) <= words]

    def firm_misses(self, key: Key, listed: List[Tuple[str, Set[int], Set[int]]]) -> bool:
        missed = [text for text, _, miss in listed if 1 in miss]
        if not missed:
            return False

        def overruled(text: str) -> bool:
            match = self.requirements_in(text)
            return bool(match) and all(self.sieve.reliance(key, r) >= FIRM for r in match)
        return all(overruled(text) for text in missed)

    def options_settle(self, key: Key, listed: List[Tuple[str, Set[int], Set[int]]]) -> bool:
        options = str(self.catalog.options(key) or "").strip()
        unclear = [text for text, stated, missed in listed if 1 not in stated and 1 not in missed]
        if not options or not unclear:
            return False

        def settled_by_options(text: str) -> bool:
            match = self.requirements_in(text)
            return bool(match) and all(Matcher.says(options, r) and not self.matcher.options_name_other(key, r) for r in match)
        return all(settled_by_options(text) for text in unclear)

    def page_refuted(self, keys: List[Key], listed: List[Tuple[str, Set[int], Set[int]]]) -> List[Tuple[str, Set[int], Set[int]]]:
        out = []
        for text, stated, missed in listed:
            said = re.match(r"\s*[^:=]{2,60}?\s*[:=]\s*(.{1,80}?)\s*$", text)
            value = said.group(1).strip().strip("\"'") if said else ""
            match = [r for r in self.order.requirements
                     if value and (Reader.same_value(r["value"], value) or Text.closed_up(r["value"]) == Text.closed_up(value))]
            if not match:
                out.append((text, stated, missed))
                continue
            ruled = {number for number, key in enumerate(keys, start=1) if any(self.matcher.refuted(key, r) for r in match)}
            written = {number: min(self.matcher.written_on(key, r) for r in match) for number, key in enumerate(keys, start=1)}
            worded = all(self.matcher.kind(r) != "amount" for r in match)
            otherwise = worded and any(written[n] < 2 for n in stated - ruled) and any(written[n] == 2 for n in missed - ruled)
            if not ruled and not otherwise:
                out.append((text, stated, missed))
                continue
            if stated & ruled or otherwise:
                missed = {n for n in missed if n in ruled or written[n] == 0}
                stated = {n for n in stated if not worded or written[n] == 2}
            self.session.note(f"the pages weigh {text!r}: ruled out {sorted(ruled)}" + (", left open where the check read it otherwise" if stated & ruled or otherwise else ""))
            out.append((text, stated - ruled, missed | ruled))
        return out

    def repair_record(self, listed: List[Any]) -> bool:
        lines = [line for _, line in self.reader.shopper_lines()]
        said = " ".join([self.order.request] + lines)
        said_words = Text.stems(said) | set(Text.word_list(Text.lowered(said)))
        held = self.order.requirements + self.order.set_aside
        taken = {Text.closed_up(v) for v in self.order.replaced.values()} | self.order.took_back
        unchosen = {w for wish in self.order.wishes or [] for w in Text.content_words(wish)
                    if not any(Text.content_words(r["value"]) & Text.content_words(wish) for r in self.order.requirements)}
        backs = [line for line in lines if CHANGE_WORD.search(Text.lowered(line))]
        added = 0
        for entry in listed:
            found = re.match(r"\s*([^:=]{2,60}?)\s*[:=]\s*(.{1,80}?)\s*$", str(entry))
            if not found or added >= 2:
                continue
            prop, value = found.group(1).strip(), found.group(2).strip().strip("\"'")
            if not value or not self.of_the_item(prop, value) or Text.closed_up(value) in taken:
                continue
            if any(Reader.same_value(r["value"], value) or Text.closed_up(r["value"]) in Text.closed_up(value)
                   or Text.closed_up(value) in Text.closed_up(r["value"]) for r in held):
                continue
            words = [w for w in Text.word_list(Text.lowered(value)) if len(w) >= 2]
            if not words or not all(w in said_words or Text.stems(w) & said_words for w in words):
                continue
            if unchosen and Text.content_words(value) and Text.content_words(value) <= unchosen:
                continue
            if Text.says_value(self.order.request, value) and any(Text.says_value(line, value) for line in backs):
                continue
            self.order.requirements.append(Order.requirement({"property": prop, "value": value}))
            added += 1
            self.session.note(f"the record had lost {prop} = {value}: put back from the shopper's own words")
        return added > 0


class Episode(Part):
    def __init__(self, problem: Dict[str, Any]) -> None:
        clock = Clock(StoreSession.spread_of(problem["environment"]["binding"]))
        session = StoreSession(problem)
        catalog = Catalog()
        desk = ModelDesk()
        order = Order(session.query)
        reader, planner, interviewer = Reader(), SearchPlanner(), Interviewer()
        matcher, sieve, judge = Matcher(), Sieve(), Judge()
        self.swept: Dict[str, int] = {}
        self.stopped_early = False
        self.first_grace = 0
        self.no_early = False
        self.dug_before_cart = False
        self.near_done = False
        self.near_words: Dict[Tuple[str, str], List[str]] = {}
        self.near_sent: Set[str] = set()
        self.near_picked: Dict[Tuple[Any, ...], List[str]] = {}
        self.stand_in: Optional[Key] = None
        self.hunted_on = False
        self.stand_in_turn = 0
        self.climb_best: Optional[float] = None
        self.beyond_read = False
        self.nothing_fits = False
        self.repairs = 0
        self.decide_hunted = False
        self.unmet_sought = False
        self.near_opens = 0
        self.late_opens = 0
        self.over_noted = False
        self.named_nearest: Optional[Key] = None
        self.reopened_under = ""
        self.spelt_sought = ""
        self.sisters_sought = ""
        self.found_read = False
        self.writers_tried = False
        self.over_deferred = False
        for part in (session, catalog, desk, order, reader, planner, interviewer, matcher, sieve, judge, self):
            part.wire(clock, session, catalog, desk, order, reader, planner, interviewer, matcher, sieve, judge, self)

    def look(self, rounds: int, enough: int = 2) -> None:
        size = self.session.group_size
        for round_number in range(rounds):
            if self.session.over or self.session.looking_room() <= TURNS_KEPT or self.clock.late():
                break
            if self.first_by_code():
                return
            opens = self.planner.to_open(size * COMPARE_SIZE)[:size]
            ride: List[Dict[str, Any]] = []
            if opens and round_number and len(opens) < size:
                fitting = [k for k in self.sieve.ranked() if self.sieve.solid(k)]
                if sum(1 for k in fitting if self.sieve.firm(k)) < enough:
                    ride = self.planner.round_searches(size - len(opens), fitting, enough)
            if opens or ride:
                self.session.send(opens + ride)
                self.reader.hear_quietly()
            self.judge.settle()
            fitting = [k for k in self.sieve.ranked() if self.sieve.solid(k)]
            if sum(1 for k in fitting if self.sieve.firm(k)) >= enough or self.first_by_code():
                return
            if round_number >= 2 and len(fitting) >= enough and not self.planner.kin_pending():
                return
            if ride:
                continue
            searches = self.planner.round_searches(size, fitting, enough)
            if not (searches or opens):
                break
            if searches:
                self.session.send(searches)
                self.reader.hear_quietly()
        opens = self.planner.to_open(size * COMPARE_SIZE)
        if opens and not self.session.over and self.session.looking_room() > TURNS_KEPT:
            self.session.send(opens[:size])
            self.reader.hear_quietly()
        self.judge.settle()
        if len(self.sieve.ranked()) < enough and not self.planner.widened and not self.session.over:
            self.planner.widen()
            return self.look(rounds=3, enough=enough)
        for _ in range(2):
            if len(self.sieve.ranked()) >= enough:
                return
            self.judge.ask_reader()
        if len(self.sieve.ranked()) < enough and not self.matcher.lenient:
            self.matcher.lenient = True
            self.judge.settle()

    def sweep(self, force: bool = False) -> bool:
        stamp = json.dumps([[r["property"], r["value"]] for r in self.order.requirements] + [self.order.budget], default=str)
        done = self.swept.get(stamp, 0)
        if (done >= (3 if force else 2) or self.session.over or not self.session.has(SEARCH) or self.clock.late()
                or self.session.looking_room() <= TURNS_KEPT + 2):
            return False
        self.swept[stamp] = done + 1
        try:
            self.judge.read_store_words()
        except Exception as exc:
            self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")
        size = self.session.group_size
        spent = False
        for round_number in range(SWEEP_ROUNDS):
            if self.session.over or self.session.looking_room() <= TURNS_KEPT + 2 or self.clock.late():
                break
            fitting = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
            if round_number and any(self.sieve.firm(k) for k in fitting[:6]):
                break
            self.planner.search_room = max(self.planner.search_room, len(self.planner.sent) + 2 * size)
            self.planner.open_room = max(self.planner.open_room, len(self.catalog.pages) + 3 * size)
            calls = self.planner.maker_filters(SWEEP_MAKERS)
            for query in self.planner.sweep_queries(round_number + 3 * done):
                if len(calls) >= size:
                    break
                text = Text.lowered(" ".join(query.split())[:QUERY_CHARS])
                if not text or text in self.planner.sent:
                    continue
                self.planner.sent.add(text)
                self.planner.searched.append(text)
                calls.append(StoreSession.call(SEARCH, query=" ".join(text.replace('"', " ").split()), k=10, in_stock=True))
            if not calls:
                break
            self.session.send(calls)
            self.reader.hear_quietly()
            opens = self.planner.to_open(size * COMPARE_SIZE, allowance=len(self.catalog.pages) + 3 * size)
            if opens and not self.session.over and self.session.looking_room() > TURNS_KEPT + 1:
                self.session.send(opens[:size])
                self.reader.hear_quietly()
            self.judge.settle()
            spent = True
            if not round_number:
                try:
                    self.judge.read_store_words()
                except Exception as exc:
                    self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")
        if spent:
            self.session.note(f"swept the shelf: turn={self.session.turn} pages={len(self.catalog.pages)} sent={len(self.planner.sent)} "
                              f"fitting={len([k for k in self.sieve.ranked() if k not in self.sieve.gone])}")
        return spent

    def hunt_best(self) -> None:
        if not self.order.priority or self.sieve.priced_priority() or not self.session.has(SEARCH):
            return
        late = self.stand_in is not None
        seat = SEAT_BETTER_LATE if late else SEAT_BETTER
        size = self.session.group_size
        best_so_far: Optional[float] = None
        known_so_far = quiet = 0
        for round_number in range(BETTER_ROUNDS):
            if (self.session.over or any(k != self.stand_in for k in self.catalog.cart) or self.clock.late() or not self.desk.can_think()
                    or self.session.looking_room() <= TURNS_KEPT + 4):
                break
            self.judge.rank_by_priority(every=True)
            found = self.sieve.best_figures()
            best = found[0][0] if found else None
            lower = self.sieve.better == "lower"
            better = best is not None and (best_so_far is None or (best < best_so_far if lower else best > best_so_far))
            quiet = quiet + 1 if round_number and not better else 0
            if round_number and late and quiet >= BETTER_QUIET_ROUNDS:
                break
            if (round_number and not late and not better and (len(found) <= known_so_far or len(found) >= 8)
                    and (len(found) >= 3 or round_number >= 3)):
                break
            if best is not None:
                best_so_far = best
            known_so_far = len(found)
            if late:
                self.climb_best = best_so_far
            figures = [f"- {value:g}: {str(self.catalog.page(key).get('title') or '')[:90]} | {self.catalog.variant_of(key).get('options') or '-'}"
                       for value, key in found[:6]]
            text = (f"{self.order.state_text()}\n\nBest figures found so far for the priority, with the listings that carry them:\n"
                    + ("\n".join(figures) or "(no fitting listing states a figure yet)") + "\n\nSearches tried:\n" + "\n".join(self.planner.searched[-40:]))
            if late:
                text += self.fitting_card()
                self.planner.filters.extend(self.maker_filters_for([pair[1] for pair in found[:3]], 2))
            lists = [[q for q in ModelDesk.listed_fields(answer)["queries"] if isinstance(q, str) and q.strip()][:8]
                     for answer in self.desk.ask_all(seat, text)]
            taken = {Text.word_set(q) for q in list(self.planner.sent) + self.planner.planned}
            queries = []
            for query in (Text.lowered(" ".join(one[place].split())[:QUERY_CHARS]) for place in range(8) for one in lists if place < len(one)):
                words = Text.word_set(query)
                if words and words not in taken:
                    taken.add(words)
                    queries.append(query)
            siblings = self.planner.sibling_searches([k for _, k in found] + [k for k in self.sieve.ranked() if k not in self.sieve.gone],
                                                     size // (4 if late else 2))
            if late:
                queries[size // 2:size // 2] = siblings
            else:
                queries[:0] = siblings
            self.session.note(f"better by {self.order.priority!r} than {best}: {queries}")
            if not queries:
                break
            self.planner.planned = queries + self.planner.planned
            searches = self.planner.next_searches(size)
            if not searches:
                break
            self.session.send(searches)
            self.reader.hear_quietly()
            opens = self.planner.to_open(size * COMPARE_SIZE, allowance=len(self.catalog.pages) + 60)
            if opens and not self.session.over and self.session.looking_room() > TURNS_KEPT + 2:
                self.session.send(opens[:size])
                self.reader.hear_quietly()
            self.judge.settle()
        self.judge.rank_by_priority(every=True)

    def fitting_card(self) -> str:
        def block(head: str, lines: List[str]) -> str:
            return f"\n\n{head}:\n" + ("\n".join("- " + line for line in lines) or "(none)")

        shelves: List[str] = []
        titles: List[str] = []
        for key in self.sieve.ranked():
            if key in self.sieve.gone:
                continue
            page = self.catalog.page(key)
            shelf = " > ".join(map(str, (page.get("category_path") or [])[-2:]))
            title = str(page.get("title") or "")[:90]
            shelves += [] if shelf in shelves else [shelf]
            titles += [] if title in titles else [title]
        return block("Shelves of the fitting listings", [shelf for shelf in shelves[:4] if shelf]) + block("Titles of fitting listings", titles[:10])

    def maker_filters_for(self, keys: List[Key], count: int) -> List[Dict[str, Any]]:
        label = self.planner.store_label()
        if self.order.brand or not label or not self.session.has(FILTER):
            return []
        found: List[Dict[str, Any]] = []
        for brand in (self.maker_of(k) for k in keys):
            tag = f"maker|{Text.lowered(label)}|{Text.lowered(brand)}"
            if brand and Text.lowered(brand) not in PLACEHOLDER_MAKERS and tag not in self.planner.sent:
                self.planner.sent.add(tag)
                found.append(StoreSession.call(FILTER, category=label, brand=brand, max_price=self.order.budget, in_stock=True, k=10))
                if len(found) >= count:
                    break
        return found

    def maker_of(self, key: Key) -> str:
        brand = str(self.catalog.page(key).get("brand") or "").strip()
        if brand:
            return brand
        row = self.catalog.rows.get(key) or next((r for k, r in self.catalog.rows.items() if k[0] == key[0]), {})
        return str(row.get("brand") or "").strip()

    def shelf_maker_filters(self) -> List[Dict[str, Any]]:
        label = self.planner.store_label()
        if self.order.brand or not label or not self.session.has(FILTER):
            return []
        budget = self.order.budget
        counts: Dict[str, int] = {}
        named: Dict[str, str] = {}
        for key in self.catalog.shelf:
            row = self.catalog.rows.get(key) or {}
            brand = str(row.get("brand") or "").strip()
            price = self.catalog.price(key)
            if not brand or Text.lowered(brand) in PLACEHOLDER_MAKERS or (budget is not None and not (isinstance(price, float) and price <= budget + 1e-9)):
                continue
            counts[Text.lowered(brand)] = counts.get(Text.lowered(brand), 0) + 1
            named.setdefault(Text.lowered(brand), brand)
        found: List[Dict[str, Any]] = []
        for brand in sorted(counts, key=lambda b: -counts[b])[:min(LOST_MAKERS, self.session.group_size)]:
            tag = f"maker|{Text.lowered(label)}|{brand}"
            if tag not in self.planner.sent:
                self.planner.sent.add(tag)
                found.append(StoreSession.call(FILTER, category=label, brand=named[brand], max_price=budget, in_stock=True, k=10))
        return found

    def row_beyond_best(self, key: Key) -> bool:
        if self.climb_best is None:
            return False
        return self.beyond_best((self.catalog.rows.get(key) or {}).get("title"), self.climb_best)

    def beyond_best(self, text: Any, best: Optional[float]) -> bool:
        unit = self.sieve.counted_unit()
        if not unit:
            return False
        lower = self.sieve.better == "lower"
        figures = (float(m.group(1)) for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", Text.lowered(text))
                   if Text.same_unit(Text.unit_word(m.group(2)), unit))
        return any(best is None or (value < best if lower else value > best) for value in figures)

    def reads_beyond(self) -> List[Dict[str, Any]]:
        if not self.order.priority or self.sieve.priced_priority():
            return []
        found = self.sieve.best_figures()
        best = found[0][0] if found else None
        ids = list(dict.fromkeys(k[0] for k in self.catalog.row_order
                                 if k[0] not in self.catalog.pages and self.sieve.affordable(k)
                                 and self.beyond_best((self.catalog.rows.get(k) or {}).get("title"), best)))[:BEYOND_READ_CAP]
        if not ids:
            return []
        if not self.session.has(COMPARE):
            return [StoreSession.call(VIEW, product_id=i) for i in ids[:READ_CALLS]]
        return [StoreSession.call(COMPARE, product_ids=ids[start:start + COMPARE_SIZE]) for start in range(0, len(ids), COMPARE_SIZE)]

    def sure_choice(self) -> bool:
        best = next((k for k in self.sieve.ranked() if k not in self.sieve.gone), None)
        if best is None:
            return False
        if any(self.sieve.reliance(best, r) < FIRM or self.matcher.gainsaid(best, r) for r in self.order.requirements):
            return False
        if not self.order.priority or self.sieve.priced_priority():
            return True
        return self.sieve.figure(best) is not None and (len(self.sieve.best_figures()) >= 3 or self.session.turn >= self.session.turn_limit // 2)

    def dig_until_sure(self) -> None:
        for round_number in range(10):
            if self.session.over or self.session.looking_room() <= TURNS_KEPT + 2 or self.clock.late() or self.sure_choice():
                return
            before = (len(self.catalog.pages), len(self.planner.sent))
            self.planner.search_room = max(self.planner.search_room, len(self.planner.sent) + 12)
            self.planner.open_room = max(self.planner.open_room, len(self.catalog.pages) + 30)
            ways = (self.sweep, self.planner.rethink_searches) if round_number % 2 else (self.planner.rethink_searches, self.sweep)
            if not any(way() for way in ways):
                self.planner.kin_done.clear()
                self.planner.add_queries(self.planner.kin_queries() + self.planner.value_queries() + self.planner.shelf_queries(6), first=True)
                self.look(rounds=2, enough=99)
            if self.order.priority:
                self.judge.rank_by_priority(every=True)
            if before == (len(self.catalog.pages), len(self.planner.sent)):
                return
            self.session.note(f"dug further: turn={self.session.turn} pages={len(self.catalog.pages)} sent={len(self.planner.sent)} sure={self.sure_choice()}")

    def standing_after_change(self, key: Key) -> Tuple[bool, bool, bool]:
        return self.short_on_a_need(key), not self.sieve.firm_now(key), not self.sieve.firm_after_change(key)

    def settle_early(self, picked: Optional[Key]) -> bool:
        if not self.stopped_early or self.stand_in is not None:
            return False
        if (picked is not None and self.judge.order_marks.get(picked) == "Y" and self.firm_first(picked) and self.asking_done()
                and self.firm_on_request(picked) and self.holds_every_need(picked)):
            return False
        self.stopped_early, self.no_early = False, True
        self.session.note(f"the early stop at turn {self.session.turn} is not confirmed: looking goes on")
        self.look(rounds=9)
        return True

    def due_choice(self, order: List[Key]) -> List[Key]:
        marks = self.judge.order_marks
        sure = [k for k in order if self.firm_on_request(k) and marks.get(k) in ("Y", "?")]
        if not sure:
            return order
        best = min(sure, key=lambda k: (not self.holds_every_need(k), marks[k] == "?"))
        if best == order[0]:
            return order
        self.session.note(f"the first cart takes {best}: plain on the request and not read missing anything")
        return [best] + [k for k in order if k != best]

    def cart_due(self, order: List[Key], first_cart: bool, open_keys: List[Key]) -> bool:
        if not (first_cart and open_keys) or self.first_grace:
            return False
        if self.sieve.trust(order[0]) >= LIKELY and self.holds_every_need(order[0]):
            return False
        if self.session.turns_left() <= TURNS_KEPT + FIRST_CART_GRACE_TURNS + 10 or self.clock.late():
            return False
        self.first_grace = FIRST_CART_GRACE_TURNS
        self.session.note(f"the first cart waits {FIRST_CART_GRACE_TURNS} turns at turn {self.session.turn}: the best listing in hand reads loosely")
        try:
            self.dig_until_sure()
        except Exception as exc:
            self.session.note(f"looking before the first cart stopped: {type(exc).__name__}: {exc}")
        return True

    def read_rows(self, actions: List[Dict[str, Any]], why: str) -> None:
        self.session.note(why)
        self.session.send(actions)
        self.reader.hear_quietly()
        self.judge.settle()

    def lost_while_waiting(self, choice: Key, was_fit: bool) -> bool:
        if not self.choice_lost(choice, was_fit):
            return False
        if was_fit or not self.sieve.affordable(choice):
            self.sieve.gone.add(choice)
        return True

    def nothing_to_cart(self) -> bool:
        return (not [k for k in self.sieve.ranked() if k not in self.sieve.gone] and self.session.turns_left() > TURNS_KEPT
                and not self.clock.late())

    def record_stamp(self) -> str:
        return json.dumps([[r.get("property"), r.get("value")] for r in self.order.requirements], default=str)

    def weak_after_change(self, key: Key) -> bool:
        return self.stand_in is not None and self.order.changed_at >= self.stand_in_turn and self.sieve.trust(key) < SURE

    def read_most_found(self) -> bool:
        self.found_read = True
        found = self.catalog.found_by
        rows = [k for k in self.catalog.row_order if k[0] not in self.catalog.pages and self.sieve.affordable(k) and len(found.get(k[0]) or ()) >= 2]
        ids = sorted(dict.fromkeys(k[0] for k in rows), key=lambda pid: -len(found.get(pid) or ()))[: self.session.group_size * COMPARE_SIZE]
        if not ids:
            return False
        self.read_rows(self.planner.reads(ids)[: self.session.group_size],
                       f"after the first cart, nothing in hand reads complete: {len(ids)} rows the searches kept bringing up read before the order")
        return True

    def still_ordered(self, choice: Key) -> Optional[Key]:
        if choice == self.named_nearest:
            return self.nearest_now(choice, read=False)
        if self.sieve.fits(choice):
            return choice
        self.sieve.gone.add(choice)
        return self.recart() or choice

    def run(self) -> List[Dict[str, Any]]:
        question = self.reader.read_request()
        self.order.opening, self.order.opening_budget = [dict(r) for r in self.order.requirements if r.get("stated")], self.order.budget
        first: List[Dict[str, Any]] = []
        if question and self.session.has(MESSAGE):
            first.append(self.interviewer.put(question))
        if self.order.listed and self.session.has(COMPARE):
            first.append(StoreSession.call(COMPARE, product_ids=list(dict.fromkeys(k[0] for k in self.order.listed))[:COMPARE_SIZE]))
        filters = []
        if self.session.has(FILTER):
            filters = [StoreSession.call(FILTER, category=label, max_price=self.order.budget, in_stock=True, k=10) for label in self.planner.label_guesses()[:5]]
        first += self.planner.next_searches(self.session.group_size - len(first) - len(filters))
        self.session.send(first + filters)
        self.interviewer.listen()
        if self.interviewer.pair_again and not self.order.pair_chosen and self.session.has(MESSAGE) and not self.session.over:
            self.session.send([self.interviewer.put(self.order.pair_question)] + self.planner.next_searches(self.session.group_size - 1))
            self.interviewer.listen()
        if self.order.pair_fallback and not self.order.pair_chosen:
            self.order.requirements += self.order.set_aside
            self.order.opening += [dict(r) for r in self.order.set_aside if r.get("stated")]
            self.order.brand = self.order.brand or self.order.pair_brand
            self.order.set_aside, self.order.pair_fallback = [], ""
            self.interviewer.plain_pending = self.order.invited or self.order.told_to_ask
            self.planner.add_queries(self.planner.value_queries(), first=True)
        try:
            self.interviewer.find_out()
        except Exception as exc:
            self.session.note(f"asking stopped: {type(exc).__name__}: {exc}")
            self.interviewer.awaiting_answer = False
        self.look(rounds=9)
        try:
            if self.judge.read_store_words() and self.session.looking_room() > TURNS_KEPT + 6:
                self.look(rounds=2)
        except Exception as exc:
            self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")
        commits = 0
        choice: Optional[Key] = None
        while not self.session.over and self.session.turns_left() >= 2 and commits < 5:
            held = self.best_held() if self.clock.overdue() else None
            if held is not None:
                if self.can_abstain() and all(self.sieve.trust(k) < LIKELY for k in self.sieve.ranked() if k not in self.sieve.gone):
                    over = [k for k in self.sieve.only_over() if self.sieve.trust(k) >= SURE]
                    if over:
                        choice = self.named_nearest = over[0]
                        self.session.note(f"time is up at {self.clock.now():.0f}s: nothing fits within {self.order.budget}, naming the nearest {choice}")
                        break
                choice = held
                self.session.note(f"time is up at {self.clock.now():.0f}s: ordering the best listing in hand {choice}")
                break
            self.judge.rank_by_priority(every=True, pick=True)
            open_keys = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
            self.nothing_fits = not open_keys
            if self.seek_sisters(open_keys):
                continue
            weak = (bool(open_keys) and not self.planner.search_asks and self.session.looking_room() >= 14
                    and max(self.sieve.trust(k) for k in open_keys[:12]) < LIKELY)
            no_request = not self.catalog.cart and not any(self.sieve.keeps_request(k) for k in open_keys)
            if (weak or no_request or not open_keys) and self.planner.rethink_searches():
                continue
            if (not open_keys or max(self.sieve.trust(k) for k in open_keys[:12]) < SURE) and self.sweep():
                continue
            loosely = bool(open_keys) and max(self.sieve.trust(k) for k in open_keys[:12]) < LIKELY
            rescue = self.named_near_misses() if not open_keys else []
            if (loosely or not open_keys) and not rescue and self.can_abstain():
                over = [k for k in self.sieve.only_over() if not open_keys or self.sieve.trust(k) >= SURE]
                if (not over and open_keys and not self.catalog.cart and self.stand_in is None
                        and all(self.short_on_a_need(k) for k in open_keys[:12])):
                    over = [k for k in self.sieve.only_over() if not self.short_on_a_need(k)]
                if not over and not self.over_noted:
                    self.over_noted = True
                    near = [k for k in self.judge.verdicts if self.sieve.just_over(k)]
                    self.session.note(f"nothing fits within {self.order.budget} and no listing just over it does: moved_on={self.order.moved_on} brand={self.order.brand!r} over the limit: {len(near)} "
                                      + "; ".join(f"{str(self.catalog.page(k).get('title'))[:28]}|{self.catalog.variant_of(k).get('options')}|{self.catalog.seen(k).get('price')}|"
                                                  f"{(self.judge.verdicts[k].get('met') or [])}|{self.judge.verdicts[k].get('kind_ok')}" for k in near[:8]))
                if over and not self.over_deferred and not self.catalog.cart and self.session.looking_room() > TURNS_KEPT + 8:
                    self.over_deferred = True
                    if not self.writers_first():
                        self.look_once_more()
                    continue
                if over and not self.over_deferred and self.writers_first():
                    continue
                if over:
                    choice = self.named_nearest = over[0]
                    title = str(self.catalog.page(choice).get("title") or "")[:50]
                    self.session.note(f"nothing fits within {self.order.budget}: nearest {choice} {title!r} at {self.catalog.seen(choice).get('price')} "
                                      f"turn={self.session.turn} pages={len(self.catalog.pages)}")
                    break
            first_cart = self.stand_in is None and not self.catalog.cart
            order = open_keys or rescue or [k for k in self.sieve.near_misses() if k not in self.sieve.gone and (not first_cart or self.states_the_request(k))]
            if not order:
                if self.writers_first():
                    continue
                break
            if self.stand_in is not None and not (open_keys or rescue):
                order = self.near_after_cart(order)
            if first_cart and not (open_keys or rescue) and self.near_pass():
                continue
            if not self.catalog.cart:
                order.sort(key=self.first_cart_standing)
            if self.stand_in is not None and self.sieve.needs_changed():
                order.sort(key=self.standing_after_change)
            order = self.carted_first(order, open_keys)
            if self.stand_in is not None:
                order = self.unruled_first(order)
            pool = order[: FINAL_CARDS - 2] + [k for k in self.sieve.near_misses() if k not in order and k not in self.sieve.gone][:2]
            if self.stand_in is not None:
                pool = self.leaders_shown(pool, min(len(order), FINAL_CARDS - 2))
            record = json.dumps(self.order.requirements, sort_keys=True, default=str)
            picked, none_fit = self.judge.decide(pool)
            if self.repairs < 2 and json.dumps(self.order.requirements, sort_keys=True, default=str) != record:
                self.repairs += 1
                self.judge.settle()
                if self.session.looking_room() > TURNS_KEPT and not self.clock.late():
                    self.planner.add_queries(self.planner.value_queries(), first=True)
                    self.look(rounds=2, enough=1)
                continue
            if picked is not None:
                picked = self.better_by_figure(pool, picked)
                order = [picked] + [k for k in order if k != picked]
                if self.stand_in is None and not self.said_plainly(picked):
                    floor = self.sieve.trust(picked) - 1e-9
                    plain = next((k for k in order if self.said_plainly(k) and self.firm_on_request(k) and self.judge.order_marks.get(k) == "Y"
                                  and self.sieve.trust(k) >= floor), None)
                    if plain is not None:
                        self.session.note(f"the first cart takes {plain}: its own facts hold each value the request set alone")
                        order = [plain] + [k for k in order if k != plain]
                        picked = plain
            if self.settle_early(picked):
                continue
            ready = picked is not None and self.firm_on_request(picked) and self.holds_every_need(picked)
            if self.stand_in is None and not ready:
                if not self.dug_before_cart and self.session.looking_room() > TURNS_KEPT + 4 and not self.clock.late():
                    self.dug_before_cart = True
                    self.session.note(f"the first cart waits at turn {self.session.turn}: no listing read complete yet")
                    try:
                        self.hunt_best()
                        self.dig_until_sure()
                    except Exception as exc:
                        self.session.note(f"looking before the first cart stopped: {type(exc).__name__}: {exc}")
                    continue
                order = self.due_choice(order)
            if self.cart_due(order, first_cart, open_keys):
                continue
            room = self.session.looking_room()
            if none_fit and picked is None and not self.decide_hunted and room > TURNS_KEPT + 2 and not self.clock.late():
                self.decide_hunted = True
                self.session.note("no candidate passed the last review in full; sweeping the store once more ahead of the pick")
                if not self.sweep(force=True) and self.planner.rethink_searches("none of the candidates meets every requirement the shopper's words set"):
                    self.look(rounds=3, enough=1)
                continue
            if room > TURNS_KEPT + 1 and not self.clock.late():
                size = self.session.group_size
                after_cart = self.stand_in is not None
                if (after_cart and not open_keys and self.spelt_sought != self.record_stamp() and self.session.turns_left() >= 5
                        and self.session.has(SEARCH)):
                    self.spelt_sought = self.record_stamp()
                    found = [q for q in self.planner.spelling_queries() if q not in self.planner.sent][:size]
                    if found:
                        self.planner.sent.update(found)
                        self.planner.searched.extend(found)
                        self.session.note(f"nothing fits: the values searched in their other spellings: {found}")
                        self.session.send(self.search_calls(found))
                        self.reader.hear_quietly()
                        self.judge.settle()
                        continue
                if not open_keys and self.near_opens < (3 if after_cart and self.sisters_sought else 2):
                    opens = self.planner.to_open(size * COMPARE_SIZE, allowance=len(self.catalog.pages) + size * COMPARE_SIZE)[:size]
                    if opens:
                        self.near_opens += 1
                        self.read_rows(opens, f"nothing fits: {len(opens)} readings of unopened rows before a near miss is ordered")
                        continue
                if after_cart and not open_keys and self.sisters_sought != self.record_stamp() and self.session.turns_left() >= 4:
                    self.sisters_sought = self.record_stamp()
                    near = [k for k in self.sieve.near_misses() if k not in self.sieve.gone][:FINAL_CARDS]
                    found = self.planner.sibling_searches(near, size, whole=True)
                    if found:
                        self.session.note(f"nothing fits: the near misses' sisters searched before one is ordered: {found[:3]}")
                        self.session.send(self.search_calls(found))
                        self.reader.hear_quietly()
                        self.judge.settle()
                        continue
                if (after_cart and not self.found_read and self.session.turns_left() >= 4
                        and (not self.sieve.fits(order[0]) or (picked is None and none_fit) or self.weak_after_change(order[0]))
                        and self.read_most_found()):
                    continue
                rows = self.planner.rows_for(order[0]) if self.late_opens < 2 else []
                if rows:
                    self.late_opens += 1
                    self.read_rows(rows, f"rows naming a value the choice half states: {len(rows)} readings before the order")
                    continue
                if self.stand_in is not None and not self.beyond_read:
                    self.beyond_read = True
                    rows = self.reads_beyond()
                    if rows:
                        self.read_rows(rows, f"rows stating a figure beyond the best fitting one: {len(rows)} readings before the order")
                        continue
            if first_cart and self.near_words and not (open_keys or rescue):
                lead = max(order, key=self.near_named)
                if self.near_named(lead) > self.near_named(order[0]):
                    self.session.note(f"the first cart takes {lead}: a nearby word on its page stands in for a need that nothing in hand meets")
                    order = [lead] + [k for k in order if k != lead]
            if self.stand_in is not None:
                stale = [k for k in order[:3] if k not in self.catalog.cart and int(self.catalog.seen(k).get("turn") or 0) <= self.stand_in_turn]
                if order[0] in stale and self.session.has(STOCK) and self.session.turns_left() > 4:
                    self.session.send([StoreSession.call(STOCK, product_id=k[0], sku=k[1]) for k in stale])
                    if self.reader.hear()[0]:
                        self.judge.settle()
                        continue
                    gone = [k for k in stale if not self.sieve.on_sale(k)]
                    self.sieve.gone.update(gone)
                    if order[0] in gone:
                        self.session.note(f"read again before the next cart: {len(gone)} of {len(stale)} leading listings are sold out or over the limit now")
                        continue
                if open_keys:
                    order = self.plainer_alternative(self.held_when_plainer(order))
            if first_cart and open_keys:
                order = self.backed_first(order)
                if self.seek_unmet(order[0]):
                    continue
            choice = order[0]
            commits += 1
            was_fit = self.sieve.fits(choice)
            title = str(self.catalog.page(choice).get("title") or "")[:50]
            fitting = f"{len(self.sieve.ranked())}: " + "; ".join(f"{str(self.catalog.page(k).get('title') or '')[:28]}|{self.catalog.variant_of(k).get('options')}|{[self.matcher.plain(k, r) for r in self.order.requirements]}|{self.judge.verdict(k).get('by')}" for k in self.sieve.ranked()[:4])
            self.session.note(f"commit {commits}: {choice} {title!r} fits={self.sieve.fits(choice)} turn={self.session.turn} pages={len(self.catalog.pages)} fitting: {fitting}")
            group = []
            if choice not in self.catalog.cart:
                group.append(StoreSession.call(ADD, product_id=choice[0], sku=choice[1]))
            if self.session.has(STOCK):
                group.append(StoreSession.call(STOCK, product_id=choice[0], sku=choice[1]))
            if self.stand_in in self.catalog.cart and self.stand_in != choice and self.session.has(REMOVE):
                group.append(StoreSession.call(REMOVE, product_id=self.stand_in[0], sku=self.stand_in[1]))
                self.catalog.cart.remove(self.stand_in)
            if self.stand_in is None and choice not in self.catalog.cart and self.session.turns_left() > TURNS_KEPT:
                group += self.planner.to_open(BACKUP_READS * COMPARE_SIZE)[:BACKUP_READS]
            self.session.send(group)
            if self.stand_in is None and choice in self.catalog.cart:
                self.stand_in, self.stand_in_turn = choice, self.session.turn
                self.order.cart_needs = [(Text.lowered(r["property"]), Text.lowered(r["value"])) for r in self.order.requirements]
                self.order.cart_values = [Text.lowered(r["value"]) for r in self.order.requirements]
            seen = self.catalog.seen(choice)
            price = seen.get("price")
            over_budget = self.order.budget is not None and isinstance(price, float) and price > self.order.budget + 1e-9
            changed, asks = self.reader.hear()
            if over_budget or seen.get("in_stock") is False:
                self.sieve.gone.add(choice)
                self.sieve.lost_titles.add(self.catalog.title(choice))
                self.reader.pending_line = ""
                if self.session.turns_left() > TURNS_KEPT and not self.clock.late():
                    self.refill(choice, wide=not any(self.sieve.firm(k) for k in self.sieve.ranked() if k not in self.sieve.gone))
                left = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
                if sum(1 for k in left if self.sieve.firm(k)) < 2 and self.session.turns_left() > TURNS_KEPT and not self.clock.late():
                    self.planner.kin_done.clear()
                    self.planner.add_queries(self.planner.kin_queries() + self.planner.shelf_queries(6), first=True)
                    self.look(rounds=3 if left else 5, enough=2 if left else 1)
                self.hunt_after_cart()
                choice = None
                continue
            if changed:
                self.judge.settle()
                try:
                    self.judge.read_store_words()
                except Exception as exc:
                    self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")
                if not self.sieve.fits(choice):
                    if self.choice_lost(choice, was_fit):
                        self.sieve.gone.add(choice)
                    if self.session.turns_left() > TURNS_KEPT and not self.clock.late():
                        self.planner.after_change_searches()
                        fresh = self.planner.next_searches(self.session.group_size)
                        if fresh:
                            self.session.send(fresh)
                            self.reader.hear_quietly()
                        opens = self.planner.to_open(self.session.group_size * COMPARE_SIZE, allowance=len(self.catalog.pages) + 60)
                        if opens and not self.session.over:
                            self.session.send(opens[: self.session.group_size])
                            self.reader.hear_quietly()
                        self.judge.settle()
                    if self.nothing_to_cart():
                        self.refill(choice, wide=False)
                    if self.nothing_to_cart():
                        self.look(rounds=4, enough=1)
                    self.hunt_after_cart()
                    choice = None
                    continue
            if asks and self.reader.pending_line:
                self.answer_with_owed()
                if self.reader.hear()[0]:
                    continue
            if self.session.turn > int(self.catalog.seen(choice).get("turn") or 0) and self.session.has(STOCK) and self.session.turns_left() >= 3:
                self.session.send([StoreSession.call(STOCK, product_id=choice[0], sku=choice[1])])
                late_change = self.reader.hear()[0]
                seen = self.catalog.seen(choice)
                if seen.get("in_stock") is False or (self.order.budget is not None and isinstance(seen.get("price"), float) and seen["price"] > self.order.budget + 1e-9):
                    self.sieve.gone.add(choice)
                    self.sieve.lost_titles.add(self.catalog.title(choice))
                    choice = None
                    continue
                if late_change:
                    self.judge.settle()
                    if self.lost_while_waiting(choice, was_fit):
                        choice = None
                        continue
            if self.order.unanswered and self.session.has(MESSAGE) and self.session.turns_left() >= 3:
                self.reply_before_paying()
                if self.reader.hear()[0]:
                    self.judge.settle()
                    if self.lost_while_waiting(choice, was_fit):
                        choice = None
                        continue
            if not self.hunted_on and not self.sure_choice() and self.session.turns_left() > TURNS_KEPT + 6 and not self.clock.late():
                self.hunted_on = True
                self.session.note(f"looking on past the cart at turn {self.session.turn}: the choice is not settled")
                self.hunt_after_cart()
                continue
            break
        if choice is None and not self.session.over:
            if self.can_abstain() and not [k for k in self.sieve.ranked() if k not in self.sieve.gone]:
                over = self.sieve.only_over()
                if over:
                    choice = self.named_nearest = over[0]
            if choice is None and self.catalog.cart:
                choice = next((k for k in reversed(self.catalog.cart) if k not in self.sieve.gone), None)
        if choice is None and not self.session.over:
            self.judge.settle()
            nearest = self.sieve.closest()
            if (nearest is not None and nearest not in self.catalog.cart and self.session.turns_left() >= 2
                    and (self.stand_in is not None or not self.can_abstain() or self.states_the_request(nearest))):
                self.session.send([StoreSession.call(ADD, product_id=nearest[0], sku=nearest[1])])
                self.reader.hear_quietly()
            if nearest is not None and (nearest in self.catalog.cart or self.can_abstain()):
                choice = nearest
        for _ in range(3):
            if choice is None or self.session.over or self.session.turns_left() < 1:
                break
            if self.order.unanswered and self.session.has(MESSAGE) and self.session.turns_left() >= 2:
                self.reply_before_paying()
            if choice == self.named_nearest:
                choice = self.nearest_now(choice)
                if choice is None:
                    break
            elif not self.clock.overdue():
                self.look_again(choice)
            if self.catalog.heard and self.reader.hear()[0]:
                self.judge.settle()
                choice = self.still_ordered(choice)
                if choice is None:
                    break
            observations = self.session.send([self.final_action(choice)])
            if self.session.over:
                break
            changed, asks = self.reader.hear()
            if asks and self.reader.pending_line and self.session.turns_left() >= 2:
                self.answer_with_owed()
                changed = self.reader.hear()[0] or changed
            if changed and self.session.turns_left() >= 3:
                self.judge.settle()
                choice = self.still_ordered(choice)
            if not observations:
                break
        return self.session.dialogue

    def asking_done(self) -> bool:
        if self.interviewer.awaiting_answer or self.catalog.heard:
            return False
        return not (self.interviewer.plain_pending or self.interviewer.open_reasons())

    def known_now(self) -> List[Dict[str, Any]]:
        told = [r for r in self.order.requirements
                if not r.get("stated") and all(not Reader.same_value(r["value"], w["value"]) for w in self.order.opening)]
        return self.order.opening + told

    def firm_first(self, key: Key) -> bool:
        if key in self.sieve.gone or not self.sieve.fits(key) or not self.catalog.in_category(self.catalog.page(key)):
            return False
        if not (self.sieve.firm(key) and self.sieve.keeps_request(key)) or self.short_on_a_need(key):
            return False
        return min((self.sieve.reliance(key, r) for r in self.order.requirements), default=FIRM) >= FIRM

    def first_by_code(self) -> bool:
        if self.no_early or self.catalog.cart or self.stand_in is not None or not self.order.requirements:
            return False
        if not self.asking_done():
            return False
        self.stopped_early = any(self.firm_first(k) for k in self.sieve.ranked()[:12])
        return self.stopped_early

    def firm_on_request(self, key: Key) -> bool:
        return not any(self.sieve.reliance(key, r) < FIRM for r in self.order.opening)

    def holds_every_need(self, key: Key) -> bool:
        if not self.judge.verdict(key).get("kind_ok"):
            return False
        return not any(self.matcher.plain(key, r) < self.matcher.level_needed(r) for r in self.known_now())

    def short_on_a_need(self, key: Key) -> bool:
        weakest = min((self.sieve.reliance(key, r) for r in self.order.requirements), default=FIRM)
        return weakest <= FAINT + 1e-9

    def first_cart_standing(self, key: Key) -> Tuple[bool, bool, bool, bool, bool, bool, bool]:
        return (self.short_on_a_need(key), not self.holds_every_need(key), not self.sieve.keeps_request(key),
                not self.firm_on_request(key), not self.sieve.meets_chosen(key), not (self.said_plainly(key) and self.added_needs_sure(key)),
                not self.by_leaning_maker(key))

    def marks_current(self) -> bool:
        return self.judge.marks_for == json.dumps({"needs": self.order.requirements, "limit": self.order.budget}, default=str, sort_keys=True)

    def backed_first(self, order: List[Key]) -> List[Key]:
        if not order or not self.rests_on_title(order[0]) or not self.marks_current():
            return order
        backed = next((k for k in order[1:] if self.backed_throughout(k)), None)
        if backed is None:
            return order
        self.session.note(f"the first cart takes {backed}: its options or facts state every value, {order[0]} leans on its title or a faint reading")
        return self.put_first(order, backed)

    def rests_on_title(self, key: Key) -> bool:
        for requirement in self.order.requirements:
            if self.sieve.reliance(key, requirement) <= UNSURE + 1e-9:
                return True
            if (self.stated_at(key, requirement) or {}).get("field") == "title" and self.stated_at(key, requirement, title=False) is None:
                return True
        return False

    def backed_throughout(self, key: Key) -> bool:
        if key in self.sieve.gone or not self.sieve.fits(key) or not self.sieve.on_sale(key) or self.judge.order_marks.get(key) != "Y":
            return False
        if not self.holds_every_need(key):
            return False
        return all(self.sieve.reliance(key, r) > UNSURE + 1e-9 and self.stated_at(key, r, title=False) is not None for r in self.order.requirements)

    def seek_unmet(self, key: Key) -> bool:
        if self.unmet_sought or self.catalog.cart or self.stand_in is not None or not self.session.has(SEARCH):
            return False
        if self.session.turns_left() <= TURNS_KEPT + NEAR_TURNS or self.clock.late() or not self.marks_current():
            return False
        unmet = [r for r in self.judge.unmet if self.sieve.reliance(key, r) <= UNSURE + 1e-9]
        if not unmet:
            return False
        self.unmet_sought = True
        batch = self.unmet_queries(unmet)[: self.session.group_size]
        self.session.note(f"the first cart waits at turn {self.session.turn}: no candidate states {[r['value'] for r in unmet]}, searched {batch}")
        if not batch:
            return False
        self.search_then_read(batch)
        return True

    def unmet_queries(self, unmet: List[Dict[str, Any]]) -> List[str]:
        head = (self.planner.item_words() or [""])[-1] or self.order.category or self.order.item
        first_of: Dict[Any, str] = {}
        for requirement in unmet:
            others = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if r is not requirement)
            for word in [requirement["value"]] + list(requirement.get("written") or []) + list(requirement.get("alike") or []):
                query = Text.lowered(" ".join(f"{Text.closed_up(word)} {others} {head}".split())[:QUERY_CHARS])
                first_of.setdefault(Text.word_set(query), query)
        taken = {Text.word_set(q) for q in list(self.planner.sent) + self.planner.planned}
        return [query for words, query in first_of.items() if words and words not in taken]

    def by_leaning_maker(self, key: Key) -> bool:
        wanted = Sieve.maker_words(self.order.leaning_brand)
        if not wanted:
            return False
        page = self.catalog.page(key)
        facts = page.get("facts") or {}
        return any(have and (set(wanted) <= set(have) or "".join(have) == "".join(wanted))
                   for have in (Sieve.maker_words(page.get("brand")), Sieve.maker_words(facts.get("brand"))))

    def states_the_request(self, key: Key) -> bool:
        if any(r.get("stated") and self.matcher.plain(key, r) < 1 for r in self.order.requirements):
            return False
        return self.first_cart_open(key)

    def first_cart_open(self, key: Key) -> bool:
        if not self.own_material_word(key):
            return False
        return not self.on_twin_shelf(self.catalog.page(key))

    def on_twin_shelf(self, page: Dict[str, Any]) -> bool:
        named = self.catalog.named_shelf()
        path = list(map(str, page.get("category_path") or []))
        if not (named and path):
            return False
        if any(Text.label_spelling(label) == Text.label_spelling(named) for label in path):
            return False
        return Text.label_key(named) == Text.label_key(path[-1])

    def own_material_word(self, key: Key) -> bool:
        materials = [r for r in self.order.requirements if r.get("stated") and self.matcher.kind(r) == "material"]
        return all(self.value_named(key, r) for r in materials)

    def names_the_request(self, key: Key) -> bool:
        return not any(r.get("stated") and not self.value_named(key, r) for r in self.order.requirements)

    def value_named(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.matcher.remembered("named", key, requirement, lambda: self._value_named(key, requirement))

    def _value_named(self, key: Key, requirement: Dict[str, Any]) -> bool:
        kind = self.matcher.kind(requirement)
        if kind in ("amount", "colour"):
            return self.matcher.plain(key, requirement) > 0
        reading = self.own_fact_reading(key, requirement)
        if reading[1]:
            return True
        title = self.catalog.page(key).get("title")
        shown = self.matcher.says(self.catalog.options(key) or "", requirement) or self.matcher.says(title or "", requirement)
        if kind == "material":
            return shown or reading[2]
        return shown and not reading[0]

    def own_fact_reading(self, key: Key, requirement: Dict[str, Any]) -> Tuple[bool, bool, bool]:
        page = self.catalog.page(key)
        labels = {label for label, _ in self.matcher.named_facts(page, requirement)}
        asked = Text.name_words(requirement["property"]) - {"type", "kind"}
        facts = dict(self.catalog.page(key).get("facts") or {})
        for label in facts if asked else ():
            if any(Text.same_word(a, w) for w in Text.name_words(label) for a in asked):
                labels.add(str(label))
        listed = [(label, entry) for label in sorted(labels) for entry in Text.entries(facts.get(label))]
        open_entries = [(label, entry) for label, entry in listed if not self.matcher.refused(requirement, entry)]
        named = any(self.matcher.entry_says(entry, requirement, label) for label, entry in open_entries)
        other_word = any(self.matcher.entry_says(entry, requirement, label, loose=True) for label, entry in open_entries)
        return bool(listed), named, other_word

    def added_needs_sure(self, key: Key) -> bool:
        return not any(not r.get("stated") and self.sieve.reliance(key, r) < SURE - 1e-9 for r in self.order.requirements)

    def said_plainly(self, key: Key) -> bool:
        facts = [r for r in self.order.requirements if r.get("stated") and self.matcher.kind(r) == "fact"]
        return all(self.said_alone(key, r) for r in facts)

    def said_alone(self, key: Key, requirement: Dict[str, Any]) -> bool:
        own = self.matcher.named_facts(self.catalog.page(key), requirement)
        nearness = {i: self.matcher.label_nearness(label, requirement) for i, (label, _) in enumerate(own)}
        if not nearness:
            return False
        spellings = [requirement["value"]] + list(requirement.get("written") or [])
        closest = max(nearness.values())
        return any(self.holds_alone(value, label, spellings) for i, (label, value) in enumerate(own) if nearness[i] == closest)

    @staticmethod
    def holds_alone(value: Any, label: Any, spellings: List[Any]) -> bool:
        entries = [" ".join(words) for words in map(Text.word_list, re.split(r"[,;/|]+", Text.lowered(value))) if words]
        if len(entries) != 1:
            return False
        label_words = set(Text.word_list(str(label).replace("_", " ")))
        for spelling in spellings:
            whole = Text.word_list(spelling)
            bare = [w for w in whole if w not in label_words]
            for form in filter(None, (" ".join(whole), " ".join(bare))):
                if entries[0] in {form, form + "s", form + "es"}:
                    return True
        return False

    def named_near_misses(self) -> List[Key]:
        if self.catalog.cart or self.stand_in is not None:
            return []

        def standing(key: Key) -> bool:
            page = self.catalog.page(key)
            if key in self.sieve.gone or not self.judge.verdict(key).get("kind_ok") or not self.sieve.maker_fits(page):
                return False
            if (self.catalog.any_shelved() and not self.catalog.in_category(page)) or self.on_twin_shelf(page):
                return False
            if not self.names_the_request(key):
                return False
            return not any(not r.get("stated") and self.matcher.plain(key, r) < 1 for r in self.order.requirements)
        return [k for k in self.sieve.near_misses() if standing(k)]

    def missed_values(self) -> List[Dict[str, Any]]:
        held = [self.judge.verdict(k).get("met") or [] for k in self.judge.verdicts
                if self.sieve.affordable(k) and self.judge.verdict(k).get("kind_ok")]
        stated = {i for i, r in enumerate(self.order.requirements) if r.get("stated")}

        def met_somewhere(at: int) -> bool:
            wanted = stated | {at}
            return any(all(i < len(met) and met[i] for i in wanted) for met in held)
        worded = [(at, r) for at, r in enumerate(self.order.requirements) if self.matcher.kind(r) != "amount"]
        return [r for at, r in worded if not met_somewhere(at)][:2]

    def near_words_for(self, requirement: Dict[str, Any]) -> List[str]:
        tag = (Text.lowered(requirement["property"]), Text.lowered(requirement["value"]))
        if tag not in self.near_words:
            answer = self.desk.ask(SEAT_NEAR, self.near_text(requirement))
            said = {Text.closed_up(w) for w in [requirement["value"]] + list(requirement.get("written") or [])}
            fresh: List[str] = []
            for word in self.seat_words(answer):
                word = Text.lowered(" ".join(word.split()))
                if word and word not in fresh and Text.closed_up(word) not in said:
                    fresh.append(word)
            self.near_words[tag] = fresh[:8]
        return self.near_words[tag]

    def near_text(self, requirement: Dict[str, Any]) -> str:
        return f"Item: {self.order.item}\nProperty: {requirement['property']}\nWanted value: {requirement['value']}"

    @staticmethod
    def seat_words(answer: Optional[Dict[str, Any]]) -> List[str]:
        listed = (answer or {}).get("words") or []
        return [w for w in listed if isinstance(w, str)]

    def near_pass(self) -> bool:
        if self.near_done or self.catalog.cart or self.stand_in is not None or not self.session.has(SEARCH):
            return False
        if not self.desk.can_think() or self.session.turns_left() <= NEAR_TURNS or self.clock.late():
            return False
        missed = self.missed_values()
        if not missed:
            return False
        self.near_done = True
        fresh = self.near_queries(missed)
        tried = [(r["value"], self.near_words.get((Text.lowered(r["property"]), Text.lowered(r["value"])))) for r in missed]
        self.session.note(f"near words for the values no listing meets: {tried} -> {fresh}")
        batch = fresh[: self.session.group_size]
        if not batch:
            return False
        self.near_sent.update(batch)
        self.search_then_read(batch)
        return True

    def search_then_read(self, batch: List[str]) -> None:
        self.planner.sent.update(batch)
        self.planner.searched.extend(batch)
        self.session.send(self.search_calls(batch))
        self.reader.hear_quietly()
        reads = self.session.group_size * COMPARE_SIZE
        opens = self.planner.to_open(reads, allowance=len(self.catalog.pages) + reads)[: self.session.group_size]
        if opens and not self.session.over:
            self.session.send(opens)
            self.reader.hear_quietly()
        self.judge.settle()

    def near_queries(self, missed: List[Dict[str, Any]]) -> List[str]:
        item = self.order.category or self.order.item
        head = (self.planner.item_words() or [""])[-1]
        first_of: Dict[Any, str] = {}
        for requirement in missed:
            others = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if r is not requirement)
            for word in self.near_words_for(requirement)[:4]:
                for tail in (item, head):
                    query = Text.lowered(" ".join(f"{word} {others} {tail}".split())[:QUERY_CHARS])
                    first_of.setdefault(Text.word_set(query), query)
        taken = {Text.word_set(q) for q in list(self.planner.sent) + self.planner.planned}
        return [query for words, query in first_of.items() if words and words not in taken]

    @staticmethod
    def search_calls(queries: List[str]) -> List[Dict[str, Any]]:
        return [StoreSession.call(SEARCH, query=" ".join(q.replace('"', " ").split()), k=10, in_stock=True) for q in queries]

    def seek_sisters(self, open_keys: List[Key]) -> bool:
        if (self.session.over or not self.session.has(SEARCH) or self.clock.late() or self.session.looking_room() <= TURNS_KEPT + 1
                or (open_keys and max(self.sieve.trust(k) for k in open_keys[:12]) >= LIKELY)):
            return False
        planner, size = self.planner, self.session.group_size
        keys = [k for k in planner.option_sisters() if self.catalog.title(k) not in planner.sisters_done]
        found = [q for q in planner.sibling_searches(keys, size) if q not in planner.sent]
        if not found:
            return False
        keys = [k for k in keys if self.catalog.title(k) in planner.sisters_done]
        titles = {self.catalog.title(k) for k in keys} - {""}
        stems = {k[1].rsplit("-", 1)[0] for k in keys if "-" in k[1]}
        planner.sent.update(found)
        planner.searched.extend(found)
        self.session.note(f"read listings miss only on a variant's values: their sisters searched by title: {found[:3]}")
        self.session.send(self.search_calls(found))
        self.reader.hear_quietly()
        rows = [k for k in self.catalog.row_order if k[0] not in self.catalog.pages
                and (self.sieve.affordable(k) or self.sieve.just_over(k, OVER_OPENED))
                and (Text.lowered((self.catalog.rows.get(k) or {}).get("title")) in titles or ("-" in k[1] and k[1].rsplit("-", 1)[0] in stems))]
        ids = list(dict.fromkeys(k[0] for k in rows))[: size * COMPARE_SIZE]
        if ids and not self.session.over and self.session.looking_room() > TURNS_KEPT:
            self.read_rows(planner.reads(ids)[:size], f"{len(ids)} sisters of those listings read")
        else:
            self.judge.settle()
        return True

    def near_named(self, key: Key) -> int:
        offered = {Text.singular(w) for w in Text.word_list(str(self.catalog.options(key) or ""))}

        def named(word: str) -> bool:
            words = Text.word_list(word)
            return bool(words) and {Text.singular(w) for w in words} <= offered
        tags = [(Text.lowered(r["property"]), Text.lowered(r["value"])) for r in self.order.requirements]
        return sum(1 for tag in tags if any(named(w) for w in self.near_words.get(tag) or []))

    def near_after_cart(self, order: List[Key]) -> List[Key]:
        if not order:
            return []

        def standing(key: Key) -> Tuple[bool, int, int]:
            page = self.catalog.page(key)
            shelved = self.catalog.in_category(page) or not self.catalog.any_shelved()
            unsaid = weak = 0
            for requirement in self.order.requirements:
                if Text.lowered(requirement["value"]) in self.order.cart_values:
                    continue
                level = self.matcher.plain(key, requirement)
                unsaid += level < 1
                weak += level < self.matcher.level_needed(requirement)
            return not (shelved and not self.on_twin_shelf(page)), unsaid, weak
        marks = {key: standing(key) for key in order}
        ranked = sorted(order, key=marks.__getitem__)
        lead = [k for k in ranked if marks[k] == marks[ranked[0]]]
        return self.named_by_near(lead) + ranked[len(lead):]

    def named_by_near(self, lead: List[Key]) -> List[Key]:
        shown = lead[: FINAL_CARDS * 2]
        picks = {}
        for at, requirement in enumerate(self.order.requirements):
            worded = self.matcher.kind(requirement) in ("colour", "material")
            if worded and not all(self.matcher.plain(k, requirement) >= 1 for k in shown):
                picks[at] = set(self.near_picks(requirement, lead))
        if not any(picks.values()):
            return lead

        def complete(key: Key) -> bool:
            for at, requirement in enumerate(self.order.requirements):
                if self.matcher.plain(key, requirement) >= 1:
                    continue
                if not picks.get(at, set()).intersection(self.printed_entries(key, requirement)):
                    return False
            return True
        return sorted(lead, key=lambda k: not complete(k))

    def printed_entries(self, key: Key, requirement: Dict[str, Any]) -> List[str]:
        if self.matcher.kind(requirement) == "colour":
            fields = [self.catalog.options(key) or ""]
        else:
            fields = [value for _, value in self.matcher.named_facts(self.catalog.page(key), requirement)]
        found = []
        for field in fields:
            for piece in re.split(r"[/,;|+&()\[\]\n]+|\s-\s", Text.lowered(str(field))):
                words = [w for w in Text.word_list(piece) if re.search(r"\d", w) is None]
                if len(words) in (1, 2, 3):
                    found.append(" ".join(words))
        return found

    def near_picks(self, requirement: Dict[str, Any], keys: List[Key]) -> List[str]:
        wanted = set(Text.word_list(requirement["value"]))
        seen = [entry for key in keys[: FINAL_CARDS * 2] for entry in dict.fromkeys(self.printed_entries(key, requirement))
                if not wanted.issubset(entry.split())]
        tally = dict.fromkeys(seen, 0)
        for entry in seen:
            tally[entry] += 1
        common = sorted(tally, key=lambda e: (-tally[e], e))[:20]
        printed = tuple(sorted(common))
        if not printed or not self.desk.can_think():
            return []
        tag = (Text.lowered(requirement["property"]), Text.lowered(requirement["value"]), printed)
        if tag not in self.near_picked:
            self.near_picked[tag] = self.near_seat_picks(requirement, printed)
        return self.near_picked[tag]

    def near_seat_picks(self, requirement: Dict[str, Any], printed: Tuple[str, ...]) -> List[str]:
        prop, value = requirement["property"], requirement["value"]
        ask = NEAR_PICK_ASK.format(prop=prop, value=value, printed=", ".join(printed))
        answer = self.desk.ask(SEAT_NEAR, self.near_text(requirement) + "\n" + ask)
        said = {" ".join(Text.word_list(w)) for w in self.seat_words(answer)}
        kept = list(filter(said.__contains__, printed))
        too_many = len(kept) > max(1, len(printed) // 2)
        picked = [] if too_many else kept
        self.session.note(f"near picks for {value}: {picked} of {list(printed)}")
        return picked

    def hunt_after_cart(self) -> None:
        if self.session.over or self.session.turns_left() <= TURNS_KEPT + 4 or self.clock.late():
            return
        self.look(rounds=3)
        try:
            self.hunt_best()
        except Exception as exc:
            self.session.note(f"search for the best stopped: {type(exc).__name__}: {exc}")
        try:
            self.dig_until_sure()
        except Exception as exc:
            self.session.note(f"digging stopped: {type(exc).__name__}: {exc}")

    def refill(self, lost: Key, wide: bool = True) -> None:
        words = Text.word_list(self.catalog.page(lost).get("title"))
        if len(words) < 2 or not self.session.has(SEARCH):
            return
        every = " ".join(self.planner.values())
        own = " ".join(w for w in Text.word_list(self.catalog.options(lost)) if not w.replace(".", "").isdigit())
        queries = [" ".join(words), " ".join(words[:10])]
        if own:
            queries.append(f"{own} {' '.join(words[:10])}")
        queries += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {self.order.item} {' '.join(words[:3])}"]
        if wide:
            queries += [f"{every} {' '.join(words)}"] + self.planner.shelf_queries(6)
        texts = list(dict.fromkeys(Text.lowered(" ".join(q.split())[:QUERY_CHARS]) for q in queries))
        calls = self.search_calls(texts)
        label, price = self.planner.store_label(), self.catalog.price(lost)
        if wide and label and isinstance(price, float) and self.session.has(FILTER):
            ceiling = round(min(self.order.budget or price * 1.1, price * 1.1), 2)
            brand = self.maker_of(lost)
            calls.append(StoreSession.call(FILTER, category=label, max_price=ceiling, in_stock=True, k=10))
            if brand and Text.lowered(brand) not in PLACEHOLDER_MAKERS:
                calls.append(StoreSession.call(FILTER, category=label, brand=brand, max_price=ceiling, in_stock=True, k=10))
        self.session.send(calls[: self.session.group_size])
        self.reader.hear_quietly()
        makers = self.shelf_maker_filters() if self.session.turns_left() > TURNS_KEPT + 2 and not self.session.over else []
        if makers:
            self.session.note(f"refill: the shelf by its commonest makers: {[c['args'].get('brand') for c in makers]}")
            self.session.send(makers)
            self.reader.hear_quietly()
        opens = self.planner.to_open(4 * COMPARE_SIZE, allowance=len(self.catalog.pages) + 4 * COMPARE_SIZE)
        if opens and not self.session.over:
            self.session.send(opens)
            self.reader.hear_quietly()
        self.judge.settle()

    def newest_carted(self) -> Optional[Key]:
        return next((k for k in reversed(self.catalog.cart) if k not in self.sieve.gone), None)

    def best_held(self) -> Optional[Key]:
        live = [k for k in self.catalog.cart if k not in self.sieve.gone]
        held = next((k for k in self.sieve.last_ranked if k in live), None)
        if held is None and live and (self.clock.now() > STORE_STOP - 10 or self.session.turns_left() < 3):
            held = live[-1]
        return held

    def more_is_better(self) -> bool:
        if self.sieve.better in ("higher", "lower"):
            return self.sieve.better == "higher"
        return not re.search(r"\b(low|least|small|short|few|min|light)", Text.lowered(self.order.priority))

    def worth_switching(self, new: Key, held: Optional[Key] = None) -> bool:
        if held is not None and not self.same_kind(new, held):
            return False
        if (held is not None and self.sieve.needs_changed() and not self.sieve.firm_after_change(held) and self.sieve.firm_now(new)
                and self.sieve.trust(new) > self.sieve.trust(held) + 1e-9):
            return True
        if held is not None and (self.sieve.firm_now(held) or not self.sieve.needs_changed()):
            if any(self.matcher.plain(held, r) > self.matcher.plain(new, r) for r in self.order.requirements):
                return False
        if not self.order.priority or self.sieve.trust(new) < self.sieve.trust(held) - 1e-9:
            return False
        by_price = self.sieve.priced_priority()
        if by_price:
            offer, kept = self.catalog.price(new), self.catalog.price(held)
        else:
            offer, kept = self.sieve.figure(new), self.sieve.figure(held)
        if not (Text.numeric(offer) and Text.numeric(kept)):
            return False
        offer, kept = float(offer), float(kept)
        if by_price:
            return offer < kept * CART_KEEP - 1e-9
        if not (self.sieve.figure_stated(new, offer) and self.sieve.figure_stated(held, kept)):
            return False
        return offer * CART_KEEP > kept + 1e-9 if self.more_is_better() else offer < kept * CART_KEEP - 1e-9

    def names_the_item(self, key: Key) -> bool:
        heads = {Text.singular(words[-1]) for words in (Text.word_list(self.order.item), Text.word_list(self.catalog.named_shelf()))
                 if words and len(words[-1]) >= 3}
        said = Text.content_words(" ".join([self.order.item, self.catalog.named_shelf()] + [str(r["value"]) for r in self.order.requirements]))
        tokens = re.findall(r"[a-z0-9]+|[^\sa-z0-9]", Text.lowered(self.catalog.page(key).get("title")))
        for at, token in enumerate(tokens):
            stem = Text.singular(token)
            if not any(stem == head or (len(head) >= 4 and stem.endswith(head)) for head in heads):
                continue
            after = tokens[at + 1] if at + 1 < len(tokens) else ""
            if re.search(r"\d", after) or Text.content_words(after) <= said:
                return True
        return False

    def same_kind(self, new: Key, held: Key) -> bool:
        return held == new or self.names_the_item(new) or not self.names_the_item(held)

    def leaders_shown(self, pool: List[Key], split: int) -> List[Key]:
        if self.sieve.priced_priority() or not self.order.priority:
            return pool
        up = self.more_is_better()
        fitting = set(self.sieve.ranked())
        in_view = [float(f) for f in (self.sieve.figure(k) for k in pool if k in fitting) if Text.numeric(f)]
        top = (max if up else min)(in_view) if in_view else None
        ahead = []
        for value, key in self.sieve.best_figures():
            if top is not None and not (value > top if up else value < top):
                break
            ahead.append((key, value))
        lead = [key for key, value in ahead
                if key not in pool and self.sieve.trust(key) >= LIKELY and self.sieve.figure_stated(key, value)][:2]
        if not lead:
            return pool
        room = min(split, FINAL_CARDS - 2 - len(lead))
        return pool[:room] + lead + pool[split:]

    @staticmethod
    def put_first(order: List[Key], key: Key) -> List[Key]:
        rest = [k for k in order if k != key]
        rest.insert(0, key)
        return rest

    def carted_first(self, order: List[Key], fitting: List[Key]) -> List[Key]:
        held = self.newest_carted()
        if not fitting or held is None or held not in order or held == order[0]:
            return order
        return order if self.worth_switching(order[0], held) else self.put_first(order, held)

    def unruled_first(self, order: List[Key]) -> List[Key]:
        if not order:
            return order
        ruled = [r for r in self.order.requirements if self.matcher.refuted(order[0], r)]
        if not ruled:
            return order

        def writes(key: Key, requirement: Dict[str, Any]) -> bool:
            if self.matcher.kind(requirement) == "amount":
                return self.matcher.plain(key, requirement) >= 2
            return self.matcher.written_on(key, requirement) == 2
        better = next((k for k in order[1:] if all(writes(k, r) for r in ruled)
                       and not any(self.matcher.refuted(k, r) for r in self.order.requirements)), None)
        if better is None:
            return order
        self.session.note(f"the page of {order[0]} rules out {[(r['property'], r['value'], self.matcher.refuted(order[0], r)) for r in ruled]}: {better} goes first")
        return self.put_first(order, better)

    def held_when_plainer(self, order: List[Key]) -> List[Key]:
        held = self.newest_carted()
        if held is None or held not in order or held == order[0]:
            return order
        for measure in (self.matcher.plain, self.sieve.reliance):
            signs = {(measure(held, r) > measure(order[0], r)) - (measure(held, r) < measure(order[0], r)) for r in self.order.requirements}
            if -1 in signs:
                return order
            if 1 in signs:
                return self.put_first(order, held)
        return order

    def priority_prefers(self, one: Key, other: Key) -> bool:
        if not self.order.priority:
            return False
        by_price = self.sieve.priced_priority()
        upward = self.more_is_better() and not by_price

        def reading(key: Key) -> Optional[float]:
            raw = self.catalog.price(key) if by_price else self.sieve.figure(key)
            if not Text.numeric(raw):
                return None
            return float(raw) if upward else -float(raw)
        mine = reading(one)
        if mine is None:
            return False
        theirs = reading(other)
        return theirs is None or mine > theirs + 1e-9

    def plainer_alternative(self, order: List[Key]) -> List[Key]:
        if order[0] in self.catalog.cart:
            return order
        floor = [self.matcher.plain(order[0], r) for r in self.order.requirements]
        for key in order[1:FINAL_CARDS]:
            levels = [self.matcher.plain(key, r) for r in self.order.requirements]
            if levels == floor or any(a < b for a, b in zip(levels, floor)):
                continue
            if not self.priority_prefers(order[0], key):
                return self.put_first(order, key)
        return order

    def choice_lost(self, choice: Key, was_fit: bool) -> bool:
        if self.sieve.fits(choice):
            return False
        if was_fit or not self.sieve.affordable(choice):
            return True
        return any(k not in self.sieve.gone for k in self.sieve.ranked())

    def better_by_figure(self, pool: List[Key], picked: Key) -> Key:
        if self.stand_in is None or not self.order.priority or self.sieve.priced_priority():
            return picked
        under = json.dumps({"needs": self.order.requirements, "limit": self.order.budget}, default=str, sort_keys=True)
        if under != self.judge.marks_for:
            return picked
        up = self.more_is_better()
        figures = {key: self.sieve.figure(key) for key in [picked] + pool}

        def score(key: Key) -> Optional[float]:
            value = figures[key]
            if not Text.numeric(value):
                return None
            return float(value) if up else -float(value)

        def cleared(key: Key) -> bool:
            return self.judge.order_marks.get(key) == "Y" and self.sieve.trust(key) >= LIKELY

        def read_surely(key: Key) -> bool:
            return self.judge.order_marks.get(key) == "?" and self.sieve.trust(key) >= SURE
        floor = score(picked)
        fitting = set(self.sieve.ranked())
        rivals = [k for k in pool if k != picked and k in fitting and k not in self.sieve.gone and score(k) is not None
                  and self.same_kind(k, picked)]
        if bool(self.sieve.needs_changed()) and self.sieve.firm_after_change(picked):
            rivals = [k for k in rivals if self.sieve.firm_after_change(k)]
        contenders = rivals
        rivals = [k for k in rivals if cleared(k) and self.sieve.on_sale(k) and self.sieve.figure_stated(k, float(figures[k]))]
        if floor is not None:
            rivals = [k for k in rivals if score(k) > floor]
        elif not rivals:
            rivals = [k for k in contenders if read_surely(k) and self.sieve.on_sale(k) and self.sieve.figure_stated(k, float(figures[k]))]
        if not rivals:
            return picked
        best = max(rivals, key=lambda k: (score(k), self.sieve.trust(k)))
        if picked in self.catalog.cart and not self.worth_switching(best, picked):
            return picked
        self.session.note(f"the order takes {best} at {figures[best]} over {picked} at {figures[picked]}: "
                          f"the final check passed it, better by {self.order.priority!r}")
        return best

    def recart(self) -> Optional[Key]:
        for key in [k for k in self.sieve.ranked() if k not in self.sieve.gone][:2]:
            if self.session.over or self.session.turns_left() < 3:
                break
            group = [StoreSession.call(ADD, product_id=key[0], sku=key[1])]
            if self.session.has(STOCK):
                group.append(StoreSession.call(STOCK, product_id=key[0], sku=key[1]))
            self.session.send(group)
            self.reader.hear()
            seen = self.catalog.seen(key)
            price = seen.get("price")
            if seen.get("in_stock") is not False and (self.order.budget is None or not isinstance(price, float) or price <= self.order.budget + 1e-9):
                return key
            self.sieve.gone.add(key)
        return None

    def nearest_now(self, key: Key, read: bool = True) -> Optional[Key]:
        if read and self.session.has(STOCK) and self.session.turns_left() >= 2:
            self.session.send([StoreSession.call(STOCK, product_id=key[0], sku=key[1])])
            if self.catalog.heard and self.reader.hear()[0]:
                self.judge.settle()
        left = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
        if left and self.over_stands(left):
            left = []
        if not left:
            over = self.sieve.only_over()
            if over:
                self.named_nearest = key if key in over else over[0]
                return self.named_nearest
        self.named_nearest = None
        if left:
            first = left[0]
            if first not in self.catalog.cart and self.session.turns_left() >= 2:
                self.session.send([StoreSession.call(ADD, product_id=first[0], sku=first[1])])
                self.reader.hear_quietly()
            if first in self.catalog.cart:
                return first
        return self.newest_carted() or self.sieve.closest()

    def over_stands(self, left: List[Key]) -> bool:
        head = left[:12]
        if max(self.sieve.trust(k) for k in head) < LIKELY and any(self.sieve.trust(k) >= SURE for k in self.sieve.only_over()):
            return True
        if self.catalog.cart or self.stand_in is not None or not all(self.short_on_a_need(k) for k in head):
            return False
        return any(not self.short_on_a_need(k) for k in self.sieve.only_over())

    def writers_first(self) -> bool:
        if self.writers_tried or self.planner.search_asks or self.desk.rounds or self.session.turns_left() <= TURNS_KEPT + 2:
            return False
        self.writers_tried = True
        held, self.nothing_fits = self.nothing_fits, True
        try:
            spent = self.planner.rethink_searches()
        finally:
            self.nothing_fits = held
        if spent:
            self.session.note(f"before naming nothing at turn {self.session.turn}: the writers of searches asked first")
        return spent

    def look_once_more(self) -> None:
        planned = self.planner.plan_searches()
        if planned:
            self.planner.planned = planned + self.planner.planned
        self.session.note(f"before naming a listing over the limit at turn {self.session.turn}: one more pass of searching")
        self.look(rounds=3, enough=1)

    def can_abstain(self) -> bool:
        spec = (self.session.tools.get(ORDER) or {}).get("parameters") or {}
        return "abstain" in (spec.get("properties") or {})

    def final_action(self, choice: Key) -> Dict[str, Any]:
        if choice == self.named_nearest and self.can_abstain():
            return StoreSession.call(ORDER, product_id=choice[0], sku=choice[1], abstain=True, justification=self.claims(choice))
        if choice in self.catalog.cart or not self.can_abstain():
            return StoreSession.call(ORDER, product_id=choice[0], sku=choice[1], justification=self.claims(choice))
        self.session.note(f"nothing could be put in the cart: abstain, closest {choice}")
        return StoreSession.call(ORDER, product_id=choice[0], sku=choice[1], abstain=True, justification=self.shortfall(choice))

    def places(self, key: Key) -> Dict[str, str]:
        page = self.catalog.page(key)
        places = {"title": str(page.get("title") or ""), "options": str(self.catalog.options(key) or "")}
        places.update({str(label): str(value) for label, value in (page.get("facts") or {}).items()})
        return places

    def stated_at(self, key: Key, requirement: Dict[str, Any], title: bool = True) -> Optional[Dict[str, Any]]:
        places = self.places(key)
        own = [label for label, _ in self.matcher.named_facts(self.catalog.page(key), requirement)]
        order = own + ["options"] + (["title"] if title else []) + [label for label in places if label not in own and label not in ("options", "title")]
        forms = sorted(self.matcher.forms(requirement) | {" ".join(Text.word_list(Text.closed_up(requirement["value"])))}, key=len, reverse=True)
        for field in order:
            text = places.get(field) or ""
            for reading in (Text.lowered(text), Text.closed_up(text)):
                for form in forms:
                    if not form:
                        continue
                    found = re.search(r"(?<![a-z0-9])" + re.escape(form).replace(r"\ ", r"\W+") + r"(?![a-z0-9])", reading)
                    if found and f" {' '.join(Text.word_list(found.group(0)))} " in f" {' '.join(Text.word_list(text))} ":
                        return {"field": field, "value": found.group(0)}
            words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", str(text).lower())
            for form in forms:
                wanted = form.split()
                for start in range(len(words) - len(wanted) + 1):
                    if wanted and all(Text.singular(words[start + i]) == w or Text.same_word(words[start + i], w) for i, w in enumerate(wanted)):
                        return {"field": field, "value": " ".join(words[start:start + len(wanted)])}
        return None

    def claims(self, key: Key) -> Optional[Dict[str, Any]]:
        seen = self.catalog.seen(key)
        places = self.places(key)
        claims: List[Dict[str, Any]] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        fact = None
        verdict = self.judge.verdict(key)
        asked = Text.name_words(self.order.proof_detail) - {"type", "kind", "item", "detail"}
        about: Optional[Dict[str, Any]] = None
        if asked:
            about = next((r for r in reversed(self.order.requirements) if Text.name_words(r["property"]) & asked), None)
        ordered = ([about] if about else []) + [r for r in self.order.requirements if r.get("stated")] + [r for r in self.order.requirements if not r.get("stated")]
        if asked:
            fact = (self.stated_at(key, about) if about else None) or self.named_place(key, asked)
            if fact is None:
                for requirement in ordered:
                    fact = self.stated_at(key, requirement) or self.named_place(key, Text.name_words(requirement["property"]) - {"type", "kind", "item", "detail"})
                    if fact:
                        break
        for requirement in ([] if asked else ordered):
            fact = self.stated_at(key, requirement)
            if fact:
                break
        if fact is None:
            for where, words in zip(verdict.get("where") or [], verdict.get("words") or []):
                where = re.sub(r"^facts?\s*[:.]\s*", "", str(where or ""))
                field = next((label for label in places if Text.lowered(label) == Text.lowered(where)), None)
                said = " ".join(Text.word_list(words))
                if field and said and f" {said} " in f" {' '.join(Text.word_list(places[field]))} ":
                    fact = {"field": field, "value": str(words).strip()}
                    break
        if fact:
            claims.append(fact)
        return {"claims": claims}

    def named_place(self, key: Key, asked: Set[str]) -> Optional[Dict[str, Any]]:
        places = self.places(key)
        for label, value in places.items():
            if label not in ("title", "options") and Text.name_words(label) & asked and Text.word_list(value):
                return {"field": label, "value": str(value).strip()}
        for field in ("title", "options"):
            words = Text.word_list(places.get(field))
            at = next((i for i, w in enumerate(words) if Text.singular(w) in asked), None)
            if at is not None:
                return {"field": field, "value": " ".join(words[max(0, at - 2): at + 1])}
        return None

    def shortfall(self, key: Key) -> Optional[Dict[str, Any]]:
        seen = self.catalog.seen(key)
        page = self.catalog.page(key)
        places = self.places(key)
        claims: List[Dict[str, Any]] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        missed = sorted((r for r in self.order.requirements if self.matcher.plain(key, r) < 1), key=lambda r: self.matcher.plain(key, r)) or list(self.order.requirements)
        for requirement in missed:
            for label, value in self.matcher.named_facts(page, requirement):
                if " ".join(Text.word_list(value)):
                    claims.append({"field": label, "value": str(value).strip()})
                    return {"claims": claims}
        for field in ("options", "title"):
            if " ".join(Text.word_list(places.get(field))):
                claims.append({"field": field, "value": places[field].strip()})
                break
        return {"claims": claims}

    def look_again(self, choice: Key) -> None:
        stamp = json.dumps([[(r["property"], r["value"]) for r in self.order.requirements], self.order.budget], sort_keys=True)
        if (not self.order.must_open or self.reopened_under == stamp or self.session.over or self.session.turns_left() < 2
                or not (self.session.has(COMPARE) or self.session.has(VIEW))):
            return
        self.reopened_under = stamp
        wanted = self.order.must_open + 2
        picked: List[str] = []
        titles: Set[str] = set()
        for key in [choice] + [k for k in self.sieve.ranked() if k not in self.sieve.gone] + self.sieve.near_misses():
            title = self.catalog.title(key)
            if key[0] in picked or (title in titles and key != choice) or not self.sieve.on_sale(key):
                continue
            picked.append(key[0])
            titles.add(title)
            if len(picked) >= wanted:
                break
        if self.session.has(COMPARE):
            calls = [StoreSession.call(COMPARE, product_ids=picked[i:i + COMPARE_SIZE]) for i in range(0, len(picked), COMPARE_SIZE)]
        else:
            calls = [StoreSession.call(VIEW, product_id=i) for i in picked]
        self.session.note(f"opened {len(picked)} fitting options before choosing")
        self.session.send(calls)
        self.reader.hear_quietly()

    def last_resort(self) -> None:
        if self.session.over or self.session.turns_left() < 1 or not self.session.has(ORDER):
            return
        key = self.newest_carted() or next((k for k in self.sieve.ranked() if k not in self.sieve.gone), None)
        if key is None:
            return
        if key not in self.catalog.cart:
            if self.session.turns_left() < 2:
                return
            self.session.send([StoreSession.call(ADD, product_id=key[0], sku=key[1])])
        self.session.send([self.final_action(key)])

    def answer(self, line: str, beside: Optional[List[Dict[str, Any]]] = None) -> None:
        if self.session.over or not self.session.has(MESSAGE) or self.session.turns_left() < 2:
            return
        if line in self.order.unanswered:
            self.order.unanswered.remove(line)
        content, changed = self.reply_for(line)
        if not content:
            return
        group = [StoreSession.message(content)]
        group.extend(beside or [])
        self.session.send(group)
        if changed:
            self.reader.reply_sent = (self.session.turn, line)

    def reply_for(self, line: str) -> Tuple[str, bool]:
        news, budget_moved = self.order.holds_now(line)
        if not news and self.asks_to_confirm(line):
            news = self.confirmed_values(line)
        parts = []
        for requirement in news:
            prop, value = requirement["property"], requirement["value"]
            before = self.order.replaced.get(Text.lowered(value))
            if requirement.get("also") and not before:
                parts.append(f"the {prop} has to include {value} as well as {requirement['also']}")
                continue
            now = f"the {prop} is now {value}"
            parts.append(f"{now} instead of {before}" if before else now)
        still = {Text.lowered(r["property"]) for r in news + self.order.requirements}
        dropped: List[str] = []
        for said, names in self.order.gone_by_line.items():
            if said in line:
                dropped.extend(name for name in names if Text.lowered(name) not in still)
        for name in dict.fromkeys(dropped):
            parts.append(f"the {name} is no longer a requirement")
        budget = self.order.budget if budget_moved else None
        if budget is not None and not parts:
            parts, rest = [f"your new budget is {budget:.2f}"], "Nothing else changes."
        elif budget is not None:
            rest = f"Nothing else changes, and your budget is {budget:.2f}."
        else:
            rest = "Everything else stays the same, your budget included."
        if parts:
            joined = ", and ".join([", ".join(parts[:-1]), parts[-1]]) if len(parts) > 1 else parts[0]
            return f"Yes, confirmed: {joined}. {rest}", True
        if any(part.strip().endswith("?") for part in re.split(r"(?<=[.!?])\s+|\n", line)):
            return "Yes, confirmed: it stays as you said. Everything else stays the same, your budget included.", False
        return "", False

    @staticmethod
    def asks_to_confirm(text: str) -> bool:
        return re.search(r"\bconfirm|\bright\?|\bok(?:ay)?\?", Text.lowered(text)) is not None

    def confirmed_values(self, line: str) -> List[Dict[str, Any]]:
        asking = []
        for piece in line.split("\n"):
            piece = piece.removeprefix("- ")
            if piece.strip() and piece not in self.order.budget_lines and self.asks_to_confirm(piece):
                asking.append(piece)
        return [r for r in self.order.requirements if any(Text.says_value(piece, r["value"]) for piece in asking)]

    def reply_before_paying(self) -> None:
        lines, self.order.unanswered = self.order.unanswered[-4:], []
        self.answer("\n".join(f"- {line}" for line in lines))

    def answer_with_owed(self) -> None:
        if self.reader.pending_line not in self.order.unanswered:
            self.order.unanswered.append(self.reader.pending_line)
        self.reader.pending_line = ""
        self.reply_before_paying()


def agent_main(problem_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    Text.memo.clear()
    episode = Episode(problem_data)
    try:
        return episode.run()
    except Exception as exc:
        episode.session.dialogue.append({"role": "assistant", "content": f"agent error: {type(exc).__name__}: {exc}"})
        try:
            episode.last_resort()
        except Exception as late:
            episode.session.dialogue.append({"role": "assistant", "content": f"agent error at the last order: {type(late).__name__}: {late}"})
        return episode.session.dialogue


__all__ = ["agent_main"]
