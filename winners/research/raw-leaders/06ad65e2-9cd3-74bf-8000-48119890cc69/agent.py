from __future__ import annotations

import json
import re
import threading
import unicodedata
from difflib import SequenceMatcher
from time import monotonic, sleep
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Set, Tuple

from src.agent.proxy_client import ProxyClient

CALLS_PER_TURN, OPEN_BATCH, TURN_RESERVE = 16, 5, 6
OPEN_CALLS = CALLS_PER_TURN
OPEN_LIMIT, SEARCH_LIMIT, JUDGE_CARDS, JUDGE_LIMIT, SEARCH_ROUNDS, BEST_ROUNDS, FIGURE_LIMIT = 400, 160, 18, 120, 8, 6, 150
OPEN_SPARE = 40
EPISODE_SECONDS, ORDER_NOW, MODEL_STOP, TALK_END, STORE_STOP, SEND_END = 180.0, 230.0, 225.0, 262.0, 250.0, 285.0
BUSY, BUSY_MODEL = (None, 429, 500, 502, 503, 504), (429, 500, 502, 503, 504)
SEND_GAP, BUSY_GAP, BUSY_SPELL, MODEL_FLIGHT = 2.0, 4.0, 30.0, 2
BUSY_WAIT, MODEL_RESENDS, SEND_RESENDS = 2.0, 3, 5
STORE_CLEAR, STORE_REST = 5.0, 3.0
WRITER_SECONDS, STALE_SHARE, STALE_TURNS, PLAN_TURNS = 25.0, 0.25, 2, 2
OVER_REACH, OPEN_REACH, QUERY_LENGTH = 1.35, 1.6, 200
ASK_LIMIT, ASK_SHELF, ASK_ROW = 11, 30, 12
FIT_BASE = 3
FIRM_FIT, SURE_FIT, LIKELY_FIT, UNSURE_FIT, FAINT_FIT = 1.0, 0.85, 0.5, 0.3, 0.1
LISTED_SHORT, LISTED_LONG = 0.6, 0.5
DECIDE_CARDS, DECIDE_LIMIT, DECIDE_STOP, DECIDE_SPARE = 9, 6, 220.0, 2
CART_KEEP = 0.75
STORE_ENTRIES, STORE_LIMIT, SWEEP_ROUNDS, SWEEP_MAKERS = 40, 10, 3, 3
NO_MAKER = ("none", "no brand", "oem")
SAID_NEEDED = r"(?:(?:a|an|is|be|it|the)\s+)*(?:required|requirement|needed|necessary|essential|must|need|included|present|chosen|selected|provided)"
NOT_A_PROPERTY = re.compile(r"categor|budget|price|\bstock|availab")
OF_THE_SALE = re.compile(r"warrant|guarantee|^condition$|^model\b|\bseries$|seller|shipping")
TAKES_BACK = re.compile(r"\b(?:instead|chang\w+|switch\w*|swap\w*|forget|no longer|rather than|replac\w+)\b")
PLAIN_QUESTION = "What will you use it for?"
ASK_ALONE = "What {} do you need?"

Key = Tuple[str, str]


class Engine:
    def __init__(self, model: str, settings: Dict[str, Any]) -> None:
        self.model, self.settings = model, dict(settings)

    @property
    def thinks(self) -> bool:
        reasoning = self.settings.get("reasoning") or {}
        return "reasoning" in self.settings and reasoning.get("enabled", True) is not False


GLM = Engine("z-ai/glm-5.2", {"temperature": 0})
GLM_WARM = Engine("z-ai/glm-5.2", {"temperature": 0.7})
GLM_MILD = Engine("z-ai/glm-5.2", {"temperature": 0.3})
LUNA = Engine("openai/gpt-6-luna", {})
GLM_FLASH = Engine("z-ai/glm-5.3-flash", {"temperature": 0, "reasoning": {"effort": "medium"}})
GLM_FULL = Engine("z-ai/glm-5.3", {"temperature": 0, "reasoning": {"effort": "medium"}})
GLM_FLASH_HARD = Engine("z-ai/glm-5.3-flash", {"temperature": 0, "reasoning": {"effort": "high"}})
QWEN = Engine("qwen/qwen3.8-27b", {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0, "presence_penalty": 1.5, "repetition_penalty": 1.0,
                                   "tool_choice": "required"})
WRITERS = (GLM, GLM_WARM, QWEN)
FIRST_WRITERS = (GLM, GLM_MILD)
VOTERS, VOTE_STOP = (GLM, GLM), 170.0
THINK_STOP = 205.0


class Text:
    memo: Dict[Any, Any] = {}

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
    def middle(figures: List[float]) -> float:
        ordered = sorted(figures)
        if not ordered:
            return 0.0
        half = len(ordered) // 2
        return ordered[half] if len(ordered) % 2 else (ordered[half - 1] + ordered[half]) / 2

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
    def ascii_figures(text: Any) -> str:
        return "".join(str(unicodedata.digit(ch, "")) if ch.isdigit() and not ("0" <= ch <= "9") else ch for ch in str(text))

    @staticmethod
    def label_spelling(text: Any) -> str:
        words = Text.word_list(Text.lowered(text).replace("&", " and "))
        return " ".join(words)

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


class Clock:
    def __init__(self) -> None:
        self.started = monotonic()
        self.marks: List[float] = []

    def now(self) -> float:
        return monotonic() - self.started

    def pace(self) -> float:
        marks = self.marks[-4:]
        if len(marks) < 2:
            return 6.0
        return max(2.0, min(30.0, (marks[-1] - marks[0]) / (len(marks) - 1)))

    def late(self) -> bool:
        return self.now() + 2 * self.pace() > EPISODE_SECONDS

    def overdue(self) -> bool:
        return self.now() > ORDER_NOW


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
    writer_clients = [ProxyClient(timeout=int(WRITER_SECONDS), max_retries=1) for _ in range(3)]

    def __init__(self, spread: float = 0.5) -> None:
        self.spread = spread
        self.writers = list(WRITERS)
        self.rounds = 0
        self.spent = 0.0
        self.calls = 0
        self.waiting: List[threading.Thread] = []
        self.flight = threading.Condition()
        self.flying = 0
        self.storing = False
        self.next_start = float("-inf")
        self.refused_at = float("-inf")

    def out_of_time(self) -> bool:
        return self.clock.now() > MODEL_STOP

    def can_think(self) -> bool:
        return not self.out_of_time()

    def engines(self, seat: ModelSeat, second: bool = False) -> List[Engine]:
        engines = list(seat.engines)
        if self.clock.now() > THINK_STOP:
            engines = [engine for engine in engines if not engine.thinks] or engines
        return engines[1:] if second else engines

    def booked(self, store: bool, by: float) -> Optional[float]:
        with self.flight:
            if store:
                self.storing = True
                self.flight.wait_for(lambda: self.flying == 0, STORE_CLEAR)
            else:
                room = self.flight.wait_for(lambda: self.flying < MODEL_FLIGHT and not self.storing, max(0.0, by - monotonic()))
                if not room or monotonic() > by:
                    return None
                self.flying += 1
            now = monotonic()
            start = max(now, self.next_start)
            if store:
                start = max(start, self.refused_at + STORE_REST * (1.0 + self.spread))
            self.next_start = start + (BUSY_GAP if now < self.refused_at + BUSY_SPELL else SEND_GAP)
            return start

    def landed(self, store: bool) -> None:
        with self.flight:
            if not store:
                self.flying -= 1
            else:
                self.storing = False
            self.flight.notify_all()

    def paced(self, client: ProxyClient, path: str, body: Dict[str, Any], longest: float, by: float,
              start: Optional[float] = None) -> Tuple[Any, Any]:
        store = path == "/environment/call"
        end, resends, again = (SEND_END, SEND_RESENDS, BUSY) if store else (TALK_END, MODEL_RESENDS, BUSY_MODEL)
        reply, error = None, None
        for k in range(resends + 1):
            if start is None:
                start = self.booked(store, by)
            if start is None:
                return None, None
            try:
                wait = start - monotonic()
                if wait > 0:
                    sleep(wait)
                left = end - self.clock.now()
                if not store and (self.out_of_time() or left < 8):
                    return None, None
                client.timeout = int(min(longest, left) if not store else max(10.0, min(longest, left)))
                reply, error = posted(client, path, body)
            finally:
                self.landed(store)
            start = None
            status = error.get("status") if isinstance(error, dict) else None
            if (isinstance(reply, dict) and (not store or isinstance(reply.get("calls"), list))) or status not in again:
                return reply, error
            if status == 429:
                with self.flight:
                    self.refused_at = monotonic()
            pause = BUSY_WAIT * 2 ** k * (1.0 + self.spread)
            if k == resends or end - self.clock.now() < pause + 20.0 or (not store and monotonic() + pause > by):
                return reply, error
            sleep(pause)
        return reply, error

    def ask(self, seat: ModelSeat, text: str, second: bool = False) -> Optional[Dict[str, Any]]:
        for engine in self.engines(seat, second):
            if self.out_of_time() or TALK_END - self.clock.now() < 8:
                return None
            parsed = self.ask_engine(engine, seat, text)
            if parsed is not None:
                return parsed
        return None

    def ask_engine(self, engine: Engine, seat: ModelSeat, text: str) -> Optional[Dict[str, Any]]:
        if self.out_of_time() or self.clock.now() > TALK_END - 8:
            return None
        model, settings = engine.model, engine.settings
        body = {"model": model, "max_tokens": seat.max_tokens,
                "messages": [{"role": "system", "content": seat.instructions}, {"role": "user", "content": text}],
                "tools": [seat.tool()], "tool_choice": {"type": "function", "function": {"name": seat.name}}}
        body.update(settings)
        body.setdefault("reasoning", {"enabled": False})
        reply, error = self.paced(ModelDesk.client, "/inference/chat/completions", body, 45.0, self.clock.started + MODEL_STOP)
        self.calls += 1
        if not isinstance(reply, dict):
            return None
        usage = reply.get("usage") or {}
        cost = usage.get("cost")
        if isinstance(cost, (int, float)):
            self.spent += float(cost)
        else:
            self.spent += (int(usage.get("prompt_tokens") or 0) + 4 * int(usage.get("completion_tokens") or 0)) * 1e-6
        parsed = self.answer_in(reply, seat.name)
        return parsed

    def ask_agreed(self, seat: ModelSeat, text: str, key: Callable[[Dict[str, Any]], Any],
                   merge: Optional[Callable[[List[Dict[str, Any]]], Optional[Dict[str, Any]]]] = None) -> Optional[Dict[str, Any]]:
        first = self.ask(seat, text)
        voters = list(VOTERS)
        if first is None or not voters or self.clock.now() > VOTE_STOP:
            return first
        readings = [first]
        keys = [key(first)]
        for voter in voters:
            if self.clock.now() > VOTE_STOP or not self.can_think():
                break
            try:
                more = self.ask_engine(voter, seat, text)
            except Exception as exc:
                self.session.note(f"{seat.name}: a vote failed: {type(exc).__name__}")
                break
            if more is None:
                continue
            readings.append(more)
            keys.append(key(more))
            if keys[-1] == keys[0]:
                return first
            if keys[-1] in keys[1:-1]:
                self.session.note(f"{seat.name}: the second and third readings agree against the first")
                return readings[keys.index(keys[-1], 1)]
        merged = None
        if merge is not None and len(readings) >= 3:
            try:
                merged = merge(readings)
            except Exception as exc:
                self.session.note(f"{seat.name}: the merge failed: {type(exc).__name__}")
        if merged is None:
            return first
        self.session.note(f"{seat.name}: {len(readings)} readings differ; put together part by part")
        return merged

    def ask_all(self, seat: ModelSeat, text: str) -> List[Dict[str, Any]]:
        writers = [FIRST_WRITERS[self.rounds % len(FIRST_WRITERS)]] + self.writers[1:]
        self.rounds += 1
        answers: List[Optional[Dict[str, Any]]] = [None] * len(writers)
        costs = [0.0] * len(writers)
        last = self.clock.started + MODEL_STOP

        def ask(i: int, by: float, start: Optional[float] = None) -> None:
            answers[i], costs[i] = self.write(writers[i], ModelDesk.writer_clients[i % len(ModelDesk.writer_clients)], seat, text, by, start)

        self.waiting = [t for t in self.waiting if t.is_alive()]
        deadline = min(monotonic() + WRITER_SECONDS + 3.0, self.clock.started + TALK_END)
        lead = self.booked(False, last)
        threads: List[threading.Thread] = []
        in_turn: List[int] = []
        for i in range(1, len(writers)):
            if self.waiting:
                break
            try:
                thread = threading.Thread(target=ask, args=(i, min(last, deadline - 8.0)), daemon=True)
                thread.start()
                threads.append(thread)
            except RuntimeError:
                in_turn.append(i)
        ask(0, last, lead)
        for i in in_turn:
            if not self.out_of_time():
                ask(i, last)
        for thread in threads:
            thread.join(max(0.5, deadline - monotonic()))
        self.waiting = [t for t in threads if t.is_alive()]
        self.calls += len(writers)
        self.spent += sum(costs)
        got = [a for a in answers if isinstance(a, dict)]
        if not got:
            single = self.ask(seat, text, second=True)
            got = [single] if isinstance(single, dict) else []
        return got

    def write(self, engine: Engine, client: ProxyClient, seat: ModelSeat, text: str, by: float,
              start: Optional[float] = None) -> Tuple[Optional[Dict[str, Any]], float]:
        model, settings = engine.model, engine.settings
        body = {"max_tokens": seat.max_tokens,
                "messages": [{"role": "system", "content": seat.instructions}, {"role": "user", "content": text}],
                "tools": [seat.tool()], "tool_choice": {"type": "function", "function": {"name": seat.name}}, "reasoning": {"enabled": False},
                "model": model, **settings}
        try:
            reply, error = self.paced(client, "/inference/chat/completions", body, WRITER_SECONDS, by, start)
        except Exception:
            return None, 0.0
        if not isinstance(reply, dict):
            return None, 0.0
        usage = reply.get("usage") or {}
        cost = usage.get("cost")
        spent = float(cost) if isinstance(cost, (int, float)) else (int(usage.get("prompt_tokens") or 0) + 4 * int(usage.get("completion_tokens") or 0)) * 1e-6
        parsed = self.answer_in(reply, seat.name)
        return parsed, spent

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
        self.spread = self.spread_of(self.binding)
        policy = environment["policy_view"]
        self.query = str(policy.get("query") or "")
        self.tools = {t["function"]["name"]: t["function"] for t in policy.get("tools") or [] if isinstance(t, dict) and "function" in t}
        self.turn_limit = int(policy.get("max_steps") or 20)
        self.group_size = max(1, min(CALLS_PER_TURN, int(policy.get("max_calls_per_turn") or 1)))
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

    def turns_left(self) -> int:
        return self.turn_limit - self.turn

    def has(self, tool: str) -> bool:
        return tool in self.tools

    def note(self, text: str) -> None:
        self.dialogue.append({"role": "assistant", "content": f"note: {text}"})

    def send(self, actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        actions = [a for a in actions if a["name"] in self.tools][: self.group_size]
        if self.clock.now() > STORE_STOP:
            actions = [a for a in actions if a["name"] in ("add_to_cart", "remove_from_cart", "inspect_stock", "inspect_cart", "message", "place_test_order")]
        if not actions or self.over or self.turns_left() <= 0:
            return []
        self.clock.marks.append(monotonic())
        self.turn += 1
        group = f"{self.task}-turn-{self.turn}"
        envelope = {**self.binding, "call_id": group, "idempotency_key": group, "turn": self.turn,
                    "calls": [{"call_id": f"{group}-{i}", "action": {"name": a["name"], "args": a["args"]}} for i, a in enumerate(actions, start=1)]}
        result = self.post(envelope)
        if not isinstance(result, dict) or not isinstance(result.get("calls"), list):
            self.over = True
            self.dialogue.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": None})
            return []
        self.dialogue.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": result})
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
            if action["name"] in ("search", "filter"):
                shown += len(observation.get("results") or [])
        if any(a["name"] in ("search", "filter") for a in actions):
            catalog.fresh_log.append((len({key[0] for key in catalog.rows} - known), shown))
        said = result.get("user_message")
        if isinstance(said, dict) and str(said.get("content") or "").strip():
            catalog.heard.append(str(said["content"]).strip())
        return observations

    def post(self, envelope: Dict[str, Any]) -> Any:
        result, _ = self.desk.paced(StoreSession.client, "/environment/call", envelope, 90.0, float("inf"))
        return result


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
        self.shelved_cache, self.shelf_cache = ((), False), (-1, "")
        self.shelf_spelled = ""

    def note_stock(self, product_id: Any, sku: Any, price: Any, in_stock: Any) -> None:
        if product_id is None or sku is None:
            return
        entry = self.stock.setdefault((str(product_id), str(sku)), {})
        entry["turn"] = self.session.turn
        if isinstance(price, (int, float)) and not isinstance(price, bool):
            entry["price"] = float(price)
            entry.setdefault("first", float(price))
        if isinstance(in_stock, bool):
            entry["in_stock"] = in_stock

    def learn(self, action: Dict[str, Any], observation: Dict[str, Any]) -> None:
        name = action["name"]
        if name in ("search", "filter"):
            query = Text.lowered(action["args"].get("query")) if name == "search" else ""
            for row in observation.get("results") or []:
                if isinstance(row, dict) and row.get("product_id") and row.get("sku"):
                    key = (str(row["product_id"]), str(row["sku"]))
                    if query:
                        self.found_by.setdefault(key[0], set()).add(query)
                    if key not in self.rows:
                        self.rows[key] = row
                        self.row_order.append(key)
                        self.shown_at[key] = self.session.turn
                    if name == "filter" and action["args"].get("category"):
                        self.shelf.setdefault(key, str(action["args"]["category"]))
                    self.note_stock(key[0], key[1], row.get("price"), row.get("in_stock"))
        elif name in ("view", "compare"):
            for page in ([observation] if name == "view" else observation.get("compared") or []):
                if isinstance(page, dict) and page.get("product_id"):
                    self.pages[str(page["product_id"])] = page
                    self.page_writes += 1

                    for variant in page.get("variants") or []:
                        if isinstance(variant, dict):
                            self.note_stock(page["product_id"], variant.get("sku"), variant.get("price"), variant.get("in_stock"))
        elif name == "inspect_stock":
            self.note_stock(observation.get("product_id"), observation.get("sku"), observation.get("price"), observation.get("in_stock"))
        elif name == "add_to_cart":
            added = observation.get("added") if isinstance(observation.get("added"), dict) else None
            if added:
                key = (str(added.get("product_id")), str(added.get("sku")))
                if key not in self.cart:
                    self.cart.append(key)
                self.note_stock(key[0], key[1], added.get("price"), added.get("in_stock"))

    def named_shelf(self) -> str:
        if self.shelf_cache[0] == len(self.pages):
            return self.shelf_cache[1]
        request = f" {Text.label_key(self.order.request)} "
        seen: Dict[str, int] = {}
        told: Dict[str, int] = {}
        said = f" {Text.label_key(self.order.shelf_said)} " if self.order.shelf_said else ""
        for page in self.pages.values():
            path = [str(label) for label in page.get("category_path") or []]
            folded = Text.label_key(path[-1]) if path else ""
            if not folded:
                continue
            for words, tally in ((request, seen), (said, told)):
                if words and f" {folded} " in words:
                    tally[path[-1]] = tally.get(path[-1], 0) + 1
        if not told:
            self.shelf_spelled = ""
            own = {Text.label_key(self.order.category), Text.label_key(self.order.item)} - {""}
            best = max(seen, key=lambda label: (len(Text.label_key(label).split()), Text.label_key(label) in own, seen[label]), default="")
        else:
            line = f" {Text.label_spelling(self.order.shelf_said)} "
            spelled = [label for label in told if f" {Text.label_spelling(label)} " in line]
            best = max(spelled or told, key=lambda label: (len(Text.label_key(label).split()), told[label]))
            self.shelf_spelled = best if spelled else ""
        self.shelf_cache = (len(self.pages), best)
        return best

    def in_category(self, page: Dict[str, Any]) -> bool:
        labels = [str(label) for label in page.get("category_path") or []]
        named = self.named_shelf()
        if named:
            spelling = Text.label_spelling(named)
            written = any(Text.label_spelling(label) == spelling for label in labels)
            if written or named == self.shelf_spelled:
                return written
            return Text.label_key(labels[-1]) == Text.label_key(named) if labels else False
        folded = {Text.label_key(label) for label in labels}
        return any(Text.label_key(name) in folded for name in (self.order.category, self.order.item) if Text.label_key(name))

    def any_shelved(self) -> bool:
        stamp = (self.page_writes, self.named_shelf(), self.order.category, self.order.item)
        if self.shelved_cache[0] != stamp:
            self.shelved_cache = (stamp, any(self.in_category(p) for p in self.pages.values()))
        return self.shelved_cache[1]

    def variant_of(self, key: Key) -> Dict[str, Any]:
        page = self.pages.get(key[0]) or {}
        return next((v for v in page.get("variants") or [] if str(v.get("sku")) == key[1]), {})


class Order(Part):
    def __init__(self, request: str) -> None:
        self.request = request
        self.beside: List[str] = []
        self.backed_by = ""
        self.item = ""
        self.category = ""
        self.requirements: List[Dict[str, Any]] = []
        self.budget: Optional[float] = None
        self.brand = ""
        self.listed: List[Key] = []
        self.priority = ""
        self.shelf_said = ""
        self.pair_fallback = ""
        self.pair_chosen = False
        self.told_to_ask = False
        self.pair_question = ""
        self.pair_wishes: List[str] = []
        self.pair_brand = ""
        self.brand_chosen = False
        self.set_aside: List[Dict[str, Any]] = []
        self.changed_at = 0
        self.unanswered: List[str] = []
        self.purposes: List[str] = []
        self.invited = False
        self.fresh: Dict[str, List[str]] = {}
        self.fresh_limit: Set[str] = set()
        self.took_back: Dict[str, str] = {}
        self.given_up: Dict[str, List[str]] = {}
        self.opening: List[Dict[str, Any]] = []
        self.opening_budget: Optional[float] = None
        self.changed_early = False
        self.moved_on = False
        self.look_at = 0
        self.dropped: Set[str] = set()
        self.put_back: List[Dict[str, Any]] = []

    @staticmethod
    def requirement(raw: Dict[str, Any]) -> Dict[str, Any]:
        def texts(name: str) -> List[str]:
            return [str(w).strip() for w in raw.get(name) or [] if str(w).strip()][:6] if isinstance(raw.get(name), list) else []
        value = re.sub(r"(\d)\s*(?:\"|”|″|'')", r'\1"', str(raw.get("value") or "").strip())
        value = re.sub(r"(\d)-([a-z])", r"\1 \2", value)
        name = Text.lowered(raw.get("property"))
        if re.fullmatch(r"\d+(?:\.\d+)?", value) and re.fullmatch(r"[a-z]{1,3}", name.strip()):
            value = f"{value} {name.strip()}"
        filed = not re.search(r"\d", value) and not re.search(r"colou?r|material", name)
        written = texts("written")
        alike = texts("alike")
        if not re.search(r"\d", value) and not re.search(r"colou?r", name):
            parts = [part.strip() for part in re.split(r"\s+(?:and|&)\s+", value) if part.strip()]
            if len(parts) >= 2 and all(len(Text.word_list(part)) <= 3 for part in parts):
                alike += [part for part in parts if Text.closed_up(part) not in {Text.closed_up(x) for x in alike}]
        spelt = [w for w in alike if Text.one_letter_apart(Text.lowered(w), Text.lowered(value))]
        written += [w for w in spelt if Text.closed_up(w) not in {Text.closed_up(x) for x in written}]
        return {"filed": filed, "property": str(raw.get("property") or "").strip(), "value": value,
                "written": written, "alike": [w for w in alike if w not in spelt]}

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
        lines = [line for line in list(self.fresh) + list(self.fresh_limit) if line and line in said]
        values = {Text.lowered(v) for line in lines for v in self.fresh.get(line, [])}
        pieces = [re.sub(r"^- ", "", piece) for piece in said.split("\n")]
        values |= {Text.lowered(r["value"]) for r in self.put_back if r in self.requirements and not Text.says_value(self.request, r["value"])
                   and any(Text.says_value(piece, r["value"]) for piece in pieces)}
        return [r for r in self.requirements if Text.lowered(r["value"]) in values], any(line in self.fresh_limit for line in lines)

    def is_wish(self, value: str) -> bool:
        words = {Text.singular(w) for w in Text.word_list(value)}
        return bool(words) and any(words <= {Text.singular(w) for w in Text.word_list(wish)} for wish in self.pair_wishes)


REQUEST_SCHEMA = Schema.fields({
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

REQUEST_INSTRUCTIONS = """You are the order writer of a shopping assistant. A shopper has written one request for one item in an online store. You turn the request into the order record the assistant shops by, and fill the plan tool from the request's own words. The shopper trusts the assistant only if the item ordered meets every one of their requirements, and one requirement read wrongly, or left out, loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The request, word for word.

WHAT YOU RETURN
The plan tool, filled in full: the item, the requirements, the budget, the brand, the priority, the doubted pair, the purposes, the invitation, look_at, backed_by, the properties still open and the searches.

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

SEAT_REQUEST = ModelSeat('plan', "The shopper's request, written down for shopping.", REQUEST_INSTRUCTIONS, REQUEST_SCHEMA, 2048, (GLM, GLM, LUNA))

LINE_SCHEMA = Schema.fields({
    "adds": {"type": "array", "description": "Every requirement of the item that the line states and that is new to the order.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "The shopper's name for the property, every word of it (a material of one part carries that part's name)."},
            "value": {"type": "string", "description": "Only the value, in the shopper's words (an amount with its unit), without the property's name and without a word that only says it is needed."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "The same value as sellers also write it: other spellings of the word (another country's spelling; joined, hyphenated or spaced); for an amount, that amount in the other units and notations sellers use for this measure, converted exactly (keep the decimals the conversion gives: a rounded figure is a different amount), a whole number first when the conversion gives one. Empty when there is none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Other words sellers use for that same value: a plain synonym, a technical or trade word, an abbreviation, or a narrower kind that is still the value (a specific kind of the wanted material or type). Not a part of it, a wider kind, or something that only goes with it. Empty when there is none."},
            "keeps_earlier": {"type": "boolean", "description": "True when the line adds this value beside the value already required for the same property, so both must hold; false when it replaces an earlier value, or the property had no value yet."}},
        "required": ["property", "value", "written", "alike", "keeps_earlier"]}},
    "drops": Schema.strings("Properties whose earlier requirement the line withdraws or replaces with another value. A property whose earlier value the line keeps beside a new one stays out."),
    "budget": {"type": "number", "description": "A new spending limit stated by the line; 0 when it states none."},
    "priority": {"type": "string", "description": "What the line says matters most between fitting items; empty when it says nothing of that."},
    "asks": {"type": "boolean", "description": "True when the line puts a question to the assistant or wants something confirmed."},
    "about": {"type": "string", "description": "Only when the assistant had just asked about several properties and the line gives a value: the one of those properties the value belongs to, copied exactly as the assistant named it. Empty when it belongs to none of them or nothing was asked."},
    "about_change": {"type": "boolean", "description": "True when the line only reacts to the chosen item's stock or price having changed."},
    "queries": Schema.strings("Up to six short catalogue searches built on what the line added (a synonym or another spelling of the value is worth a try too); empty when it added nothing."),
}, ["adds", "drops", "budget", "asks", "queries"])

LINE_INSTRUCTIONS = """You keep the order record of a shopping assistant. The record below is what the shopper being served wants at this moment. The shopper has now sent a new line: use the hear tool to report what that line changes in the record, and only that. An order counts only when the item meets every requirement the shopper holds; one requirement misread, or one removed while the shopper still holds it, spoils it. Go by the words the line actually says, and add nothing it does not say.

INPUT
The shopper's request; the item; the requirements in force, each written 'property = value'; the budget; the priority between fitting items; at times the question the assistant asked just before; and last, the shopper's new line.

OUTPUT
Every field of the hear tool, each filled: adds, drops, budget, priority, asks, about, about_change and queries.

STEP 1 - WHAT THE LINE DOES. Read its sentences in order; when two sentences speak of the same property, the later one counts. One line can do several of the things below: carry out each one it does.
 A - Answers a question. The assistant asked about something and the line gives a value: that value is a requirement; add it. An answer withdraws nothing unless it says so with a word like instead, no longer, forget, change, switch or replace. A value for a property that is already required is a second requirement: add it with keeps_earlier true.
 B - Replaces. The line sets a new value where an earlier one stood, with a word like instead of, rather than, forget, no longer, switch, change or replace. Add the new value under the property it belongs to, and put that property in drops. The two go together: when the line names the new value, it is added as well as the old one dropped. The new requirement takes the line's own words for the property; when the record calls that property by another name, drops gets the record's name.
 C - Adds. The line says the item must also have or be something: add it and drop nothing. When it is a further value for a property already required, keeps_earlier is true.
 D - Withdraws. The line takes a value back and puts nothing in its place: drop it, and add nothing.
 E - Sets a limit. The line names a new spending limit: that is the budget. A limit followed by a question also makes asks true.
 F - Settles a choice. The assistant asked which of two wishes matters more: add the wish the shopper chose as a requirement and drop nothing - the assistant sets the other wish aside itself. Add it even when the record seems to hold it already: the record keeps a doubted wish aside until the shopper chooses, so the chosen wish is always new. A chosen maker is added under the property brand. An answer that keeps both wishes adds both; one that names neither and gives some other detail adds that detail.
 G - Reacts to the stock or the price. The line responds to the chosen item having sold out or changed price: about_change is true. It adds nothing unless it also states a requirement.
 H - Brings nothing new. The line only confirms, thanks, tells the assistant to go on, or repeats the spending limit or the store's category for the item: nothing changes. When it asks to have the item or a value confirmed, asks is true, and still nothing changes.

STEP 1b - VALUES THE LINE REPEATS, RECALLS OR ASKS ABOUT. A line that sets a limit, confirms, reminds or asks often also names values the item must be or have. Compare each such value with the requirements in force; the first test that fits decides:
 1. A requirement in force already has this value: it is said again, not new; it adds nothing and drops nothing.
 2. The line says the value still holds, but an earlier line already put another value in its place: the line is out of date on that point and changes nothing for it.
 3. No requirement in force has this value: it is new; put it in adds the way C does, and set asks true if the line wants it confirmed. Keep the value in the shopper's own writing, even when it is brief, a code, or a word you do not know: it is a real value.
A value the line says still holds is never a drop and replaces nothing, whatever else the line says.

STEP 2 - FINDING EACH REQUIREMENT. A requirement pairs one property of the item with the value it must have. A sentence can give the two in either order and in many forms: go by its grammar, not by where the words stand.
 2a. When a value is said to be of some type or kind, that type or kind, with all its words, is the property, and the thing said to be of it is the value - not the reverse.
 2b. When a value is said to be included, present, contained or required, the value is the thing included. Words like included, present, required, essential or needed are never the value; the words that say what kind of thing it is (often right before the value) are the property.
 2c. When the item, or a named part of it, is said to have or include a value, the property is the item's or the part's own name for the kind of thing included (or the part's name), not a bare word like includes.
 2d. The value can stand before or after the property's name, linked by a word like as, for or of: the value is what the item must be or have, and the property is what kind of detail that is.

STEP 3 - THE PROPERTY. Write the shopper's own full name for the property, every word of it (the line's words for a kind, a part or a measure, with 'type' or 'material' when the line says it). When the line names the property more fully, keep that full name rather than one general word (type, kind, size, style, fit, feature, includes), and keep the shopper's name rather than one of your own. When the line gives only a value, name the property after what the value is: a colour word gives a colour, what something is made of gives its material, an amount gives the measure its unit tells. The property never repeats the value's words.

STEP 4 - THE VALUE. Only the value, in as few words as it takes: no verb (must be, has to be, needs, include, contain, come in), no article, no word of the property's name, nothing about why it is wanted. Keep every word that names the value, even one it shares with the item's name (a kind word before the item word names one kind of the item: keep both words). An amount keeps its number and its unit as the shopper wrote them; when the line gives a bare number for a property already required with a unit, the value takes that unit.

STEP 5 - written AND alike.
- written: the same value as sellers also write it. For a word: its spelling in another country, and the word joined, hyphenated or spaced. For an amount: that same amount in every other unit or notation sellers of this kind of item use for the measure, converted exactly - keep the decimals the conversion gives, since a rounded figure is a different amount - with the whole-number form first when the conversion gives one; a standard figure by its short name or in full figures.
- alike: other words sellers use for that same value: a plain synonym, a technical or trade word for it, an abbreviation, or a narrower kind that is still the value (a specific kind of the wanted material, type or style). Not a part of it, a wider kind, a neighbouring value or something that only goes with it.
- Either list stays empty when there is nothing for it.

STEP 6 - NOT REQUIREMENTS. Being in stock, available or ready; the budget; the store's category; why the shopper buys or for whom. None of these goes in adds.

STEP 7 - drops. Only the properties whose earlier value the line itself withdraws or replaces, written as the record names them. A property the line does not speak of stays, and so does one the line only passes over while it talks of something else.

STEP 8 - THE REMAINING FIELDS.
- budget: a new spending limit stated by the line itself; 0 when it states none. A price the line gives for an item, or a change in a price, is no budget.
- priority: what the line says matters most between fitting items; empty when it says nothing of that.
- asks: true when the line puts a question to the assistant or wants something confirmed; false for a remark that needs no answer.
- about: only when the assistant had just asked about several properties and the line gives a value: the one of them the value belongs to, copied as the assistant named it.
- about_change: true when the line reacts to the chosen item's stock or price having changed.
- queries: searches of two to five words, each joining the item's words with a value just added; empty when nothing was added."""

SEAT_LINE = ModelSeat('hear', "What the shopper's new line changes.", LINE_INSTRUCTIONS, LINE_SCHEMA, 2048, (GLM, GLM, LUNA))

ASKS_ME = re.compile(r"\b(?:ask|check|confirm|consult|tell)\b[^.?!]{0,24}\bme\b|\blet me know\b|\bif that\b|\bjust say\b")
HANGS_ON = re.compile(r"\b(?:if|whether|should)\s+(?:that|this|it)\b")
CLAUSE_GAP = 30
CLAUSE_END = re.compile(r"[.!?](?=\s|$)|;|\s[—–-]{1,2}\s|\b(?:and|also|plus)\b")
GOES_ON = re.compile(r"\s*(?:where|which|who|whom|whose|that|when)\b")
NAME_JOINS = {"for", "of", "the", "a", "an", "with", "in", "to", "its"}


class Reader(Part):
    def __init__(self) -> None:
        self.pending_line = ""
        self.reply_sent: Optional[Tuple[int, str]] = None
        self.replies_again = 0

    @staticmethod
    def plan_key(answer: Dict[str, Any]) -> Any:
        answer = answer or {}
        requirements = frozenset((Text.lowered(r.get("property")), Text.closed_up(r.get("value"))) for r in answer.get("requirements") or []
                                 if isinstance(r, dict) and str(r.get("value") or "").strip())
        return (Text.lowered(answer.get("item")), requirements, Text.money(answer.get("budget")), Text.lowered(answer.get("brand")),
                frozenset(Text.content_words(str(answer.get("priority") or ""))), frozenset(Text.lowered(w) for w in answer.get("doubted_pair") or [] if str(w).strip()),
                Text.lowered(answer.get("category")), len([p for p in answer.get("purposes") or [] if str(p).strip()]))

    def wish_add(self, wish: str) -> Dict[str, Any]:
        words = Text.word_list(wish)
        if len(words) >= 2 and words[-1] == "brand":
            return {"property": "brand", "value": " ".join(wish.split()[:-1]).strip(" ,.")}
        for r in self.order.set_aside:
            if Text.lowered(r["value"]) in Text.lowered(wish):
                return {"property": r["property"], "value": r["value"], "written": list(r.get("written") or []), "alike": list(r.get("alike") or [])}
        return {"property": "requirement", "value": wish}

    def read_request(self) -> str:
        request = self.order.request
        plan = self.desk.ask_agreed(SEAT_REQUEST, f"The shopper's request:\n{request}", Reader.plan_key) or {}
        if not [r for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]:
            again = self.desk.ask(SEAT_REQUEST, f"The shopper's request:\n{request}", second=True) or {}
            if again.get("requirements"):
                plan = {**plan, **{k: v for k, v in again.items() if v}} if plan else again
        self.order.item = str(plan.get("item") or "").strip()
        self.order.category = str(plan.get("category") or "").strip()
        if self.order.category and not set(Text.word_list(self.order.category)) <= set(Text.word_list(request)):
            self.order.category = ""

        read = [self.order.requirement(r) for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]
        self.order.requirements = [{**r, "stated": True} for r in read if not self.of_the_purchase(r)]
        given = self.plain_purposes(plan)
        whole = Text.lowered(" ".join(request.split()))
        uses, use_words, rest = [], [], whole
        for purpose in given:
            use = Text.lowered(purpose)
            uses.append(use)
            use_words += Text.word_list(use)
            rest = rest.replace(use, " ")
        rest_words = Text.word_list(rest)

        def only_the_use(value: str) -> bool:
            words = [w for w in Text.word_list(Text.lowered(value)) if len(w) >= 4]
            if not words or re.search(r"\d", value) or rest == whole:
                return False
            in_use = all(self.said_in(w, use_words) for w in words)
            return in_use and not any(self.said_in(w, rest_words) for w in words)

        self.order.requirements = [r for r in self.order.requirements if not only_the_use(r["value"])]

        def leads_a_use(value: str) -> bool:
            words = Text.word_list(Text.lowered(value))
            if len(words) != 1 or len(words[0]) < 4 or re.search(r"\d", value):
                return False
            leads = [Text.word_list(use)[0] for use in uses if Text.word_list(use)]
            return self.said_in(words[0], [lead for lead in leads if lead.endswith("ing")])

        self.order.requirements = [r for r in self.order.requirements if not leads_a_use(r["value"])]
        purpose_words = [Text.content_words(use) for use in uses]
        self.order.requirements = [r for r in self.order.requirements if re.search(r"\d", r["value"]) or len(Text.content_words(r["value"])) < 2
                                   or not any(Text.content_words(r["value"]) <= words for words in purpose_words if words)]
        self.order.beside: List[str] = []
        for r in list(self.order.requirements):
            if len(r["value"].split()) >= 3 and re.search(r"\b(?:i|me|my|we|our|us)\b", Text.lowered(r["value"])):
                self.order.requirements.remove(r)
                self.order.beside.append(r["value"])
        for r in list(self.order.requirements):
            use = self.beside_a_purpose(request, r, uses)
            if use:
                self.order.requirements.remove(r)
                self.order.beside.append(use)
        self.order.budget = Text.money(plan.get("budget"))
        if self.order.budget is None:
            amounts = [float(m.replace(",", "")) for m in re.findall(r"(\d[\d,]*\.\d{2})", request)]
            self.order.budget = max(amounts) if amounts else None
        self.order.brand = str(plan.get("brand") or "").strip()
        self.order.listed = [(m.group(1), m.group(2)) for m in re.finditer(r"(\d{6,})::([\w-]+)", request)]
        self.order.priority = self.grounded_priority(plan.get("priority"), request)
        if self.order.priority:
            most = Text.name_words(self.order.priority)
            self.order.requirements = [r for r in self.order.requirements if re.search(r"\d", r["value"])
                                 or not (Text.name_words(r["value"]) - {"the", "a", "an"} <= most and Text.name_words(r["property"]) & most)]
        self.planner.add_queries(self.planner.value_queries() + list(plan.get("queries") or []))
        if self.order.priority:
            self.planner.add_queries([q for q in plan.get("priority_queries") or [] if isinstance(q, str)][:4])
        pair = self.plain_entries(plan, "doubted_pair")[:2]
        purposes = (given + self.order.beside)[:3]
        self.session.note(f"plan item={self.order.item!r} requirements={self.order.requirements} budget={self.order.budget} pair={pair} purposes={purposes} "
                  f"priority={self.order.priority!r} invitation={plan.get('invitation')!r} open={plan.get('open_properties')}")
        if not self.planner.queries:
            self.planner.add_queries([" ".join(Text.word_list(request)[:5])])
        purposes = [p for i, p in enumerate(purposes) if not any(i != j and self.within(p, q) and (not self.within(q, p) or j < i)
                                                                for j, q in enumerate(purposes))]
        self.order.purposes = purposes
        try:
            self.order.look_at = max(0, min(8, int(plan.get("look_at") or 0)))
        except (TypeError, ValueError):
            self.order.look_at = 0
        backed = " ".join(str(plan.get("backed_by") or "").split())[:60]
        if Text.content_words(backed) and Text.content_words(backed) <= Text.content_words(request) | Text.stems(request):
            self.order.backed_by = backed
        quoted = " ".join(str(plan.get("invitation") or "").split()).strip(" .\"'")
        apart = self.stands_apart(quoted)
        self.order.told_to_ask = self.told_to_check(request)
        of_the_pair = any(Text.content_words(w) and Text.content_words(w) <= Text.content_words(quoted) for w in pair)
        backing = self.backs_the_order(quoted, request)
        told_use = self.instructed_use(quoted) if apart and len(purposes) < 2 and not of_the_pair and not backing else ""
        if told_use:
            purposes = self.order.purposes = purposes + [told_use]
        if len(purposes) < 2:
            purposes = purposes + self.unread_purposes(request, purposes, pair)[: 2 - len(purposes)]
        makers = [maker for maker in map(self.maker_in, pair) if maker]
        as_read = purposes
        purposes = self.purposes_by_clause(request, as_read, wishes=[], makers=makers)
        self.order.purposes, self.order.invited = purposes, apart and not told_use and not purposes
        self.interviewer.needs_expected = max(1, min(2, len(purposes)))
        self.interviewer.plain_pending = self.order.told_to_ask
        self.interviewer.queue_properties(["colour"] + [w for w in plan.get("open_properties") or [] if isinstance(w, str)])
        self.interviewer.to_ask.sort(key=lambda name: not re.search(r"colou?r", name))
        said = set(Text.word_list(request))
        wishes = [[x for x in Text.word_list(w) if x not in ("the", "a", "an", "of", "as", "its", "it", "to", "be", "with")] for w in pair]
        capitals = {w.lower() for w in re.findall(r"\b[A-Z][A-Z0-9]+\b", request)}
        spoken = all((words and sum(x in said for x in words) * 2 >= len(words)
                      and any(x in said and (len(x) >= 3 or x[0].isdigit() or x in capitals) for x in words))
                     or any(Text.lowered(r["value"]) in Text.lowered(wish) and Text.says_value(request, r["value"]) for r in self.order.requirements)
                     for words, wish in zip(wishes, pair))
        if len(pair) < 2 or not spoken or len(" ".join(pair).split()) > 16 or self.mistaken_pair(request, pair, as_read):
            return PLAIN_QUESTION if self.order.invited or not self.interviewer.to_ask else ""
        wished = Text.lowered(" ".join(pair))
        self.order.set_aside = [r for r in self.order.requirements if Text.lowered(r["value"]) in wished]
        self.order.requirements = [r for r in self.order.requirements if Text.lowered(r["value"]) not in wished]
        self.order.pair_fallback = PLAIN_QUESTION
        maker = self.order.brand
        if maker and set(Text.word_list(maker)) <= set(Text.word_list(wished)):
            self.order.brand, self.order.pair_brand = "", maker
        self.order.pair_wishes = list(pair)
        self.recount_purposes(self.purposes_by_clause(request, self.order.purposes, wishes=pair, makers=makers))
        if not self.order.pair_brand:
            named = [w.split()[:-1] for w in pair if Text.word_list(w)[-1:] == ["brand"] and len(w.split()) >= 2]
            self.order.pair_brand = " ".join(named[0]).strip(" ,.") if named else ""
        self.order.pair_question = f"Which matters more to you: {pair[0]} or {pair[1]}?"
        if told_use in self.order.purposes:
            self.recount_purposes([use for use in self.order.purposes if use != told_use])
            self.session.note(f"the doubt beside the pair is no purpose: {told_use!r}")
        return self.order.pair_question

    @staticmethod
    def of_the_purchase(requirement: Dict[str, Any]) -> bool:
        return bool(NOT_A_PROPERTY.search(Text.lowered(f"{requirement.get('property')} {requirement.get('value')}")))

    @staticmethod
    def said_in(word: str, words: Any) -> bool:
        return word in words or any(Reader.same_root(word, other) for other in words)

    def stands_apart(self, quoted: str) -> bool:
        words, purposes = quoted.split(), self.order.purposes
        if len(words) < 2 or NOT_A_PROPERTY.search(Text.lowered(quoted)) or Text.lowered(words[0]) in ("who", "whom", "whose", "which", "that"):
            return False
        if Text.plain_quotes(quoted) not in Text.plain_quotes(self.order.request) or any(self.within(quoted, p) or self.within(p, quoted) for p in purposes):
            return False
        asking = [w for w in Text.word_list(Text.lowered(quoted)) if len(w) >= 4]
        of_a_purpose = [w for w in asking if any(self.said_in(w, Text.word_list(Text.lowered(p))) for p in purposes)]
        return len(of_a_purpose) * 2 < max(1, len(asking))

    def instructed_use(self, quoted: str) -> str:
        if ASKS_ME.search(Text.plain_quotes(quoted)):
            return ""
        words = quoted.split()
        start = next((i for i, w in enumerate(words) if Text.lowered(w) in ("a", "an", "the", "my", "our") or (Text.lowered(w).endswith("ing") and len(w) > 5)), None)
        return " ".join(words[start:]) if start is not None and len(words) - start >= 3 else ""

    @staticmethod
    def maker_in(wish: str) -> str:
        words = Text.word_list(wish)
        return " ".join(wish.split()[:-1]) if len(words) >= 2 and words[-1] == "brand" else ""

    def recount_purposes(self, purposes: List[str]) -> None:
        if purposes == self.order.purposes:
            return
        self.order.purposes, self.interviewer.needs_expected = purposes, max(1, min(2, len(purposes)))

    def plain_purposes(self, plan: Dict[str, Any]) -> List[str]:
        wishes = self.plain_entries(plan, "doubted_pair")[:2]
        if len(wishes) < 2:
            wishes = []
        short = [v for v in (r["value"] for r in self.order.requirements) if not re.search(r"\d", v) and len(Text.word_list(v)) < 3]

        def says_again(use: str) -> bool:
            size = len(Text.word_list(use))
            if any(size <= len(Text.word_list(value)) + 1 and self.repeats(use, value) for value in short):
                return True
            return any(not self.repeats(wish, use) and self.repeats(use, wish) for wish in wishes)

        uses = self.plain_entries(plan, "purposes")
        again = [use for use in uses if says_again(use)]
        if again:
            self.session.note(f"purposes that only say a value again: {again}")
        return [use for use in uses if use not in again]

    @staticmethod
    def plain_entries(plan: Dict[str, Any], field: str) -> List[str]:
        return [" ".join(str(w).split()) for w in plan.get(field) or [] if str(w).strip()]

    @staticmethod
    def repeats(use: str, text: str) -> bool:
        words = Text.word_list(Text.lowered(use))
        shortest = 4 if any(len(w) >= 4 for w in words) else 3
        telling = {Text.singular(w) for w in words if len(w) >= shortest}
        return bool(telling) and telling <= {Text.singular(w) for w in Text.word_list(Text.lowered(text))}

    def beside_a_purpose(self, request: str, requirement: Dict[str, Any], uses: List[str]) -> str:
        words = [w for w in Text.word_list(Text.lowered(requirement["value"])) if len(w) >= 4]
        if not words or re.search(r"\d", requirement["value"]) or not uses:
            return ""
        named = {Text.singular(w) for w in Text.word_list(self.order.item) if len(w) >= 3}
        found = ""
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("’", "'").split())):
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

    def unread_purposes(self, request: str, purposes: List[str], pair: List[str]) -> List[str]:
        known = [Text.content_words(p) for p in purposes]
        taken = [Text.content_words(r["value"]) for r in self.order.requirements] + [Text.content_words(w) for w in pair]
        priority = Text.content_words(self.order.priority)
        named = Text.content_words(self.order.item) | Text.content_words(self.order.category) | {Text.singular(w) for w in Text.word_list(self.order.item) if len(w) >= 3}
        out: List[str] = []
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("’", "'").split())):
            lead = re.match(r"(?:since|because|as)\s+(?:i'm|i am|we're|we are)\s+([^,]{8,80}),", Text.lowered(sentence))
            if lead and Text.lowered(lead.group(1)).split()[0].endswith("ing"):
                found = lead.group(1).strip()
                words = Text.content_words(found)
                if words and not words & named and not any(len(k & words) >= 2 for k in known) and not any(t and t <= words for t in taken):
                    out.append(found)
                    known.append(words)
            if re.search(r"\d", sentence) or sentence.rstrip().endswith("?"):
                continue
            for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*|\s+[—–-]{1,2}\s+", sentence):
                said = Text.content_words(clause)
                if (NOT_A_PROPERTY.search(Text.lowered(clause)) or any(len(k & said) >= 2 or (k and k <= said) for k in known)
                        or any(t and t <= said for t in taken) or len(priority & said) >= 2
                        or re.search(r"\b(?:ask|check|confirm|justify|order|choose|pick|select|find)\b", Text.lowered(clause))):
                    continue
                for link in re.finditer(r"\b(?:for|reason is|match(?:es|ing)?|follow(?:s|ing)?|correspond(?:s|ing)?|based on|goal is|purpose is|use is|meant|intended)\b", Text.lowered(clause)):
                    words = clause[link.end():].strip(" .!").split()
                    start = next((i for i, w in enumerate(words) if Text.lowered(w) in ("a", "an", "the", "my", "our")
                                  or (Text.lowered(w).endswith("ing") and len(w) > 5)), None)
                    if start is None or len(words) - start < 3:
                        continue
                    found = " ".join(words[start:])
                    if Text.content_words(found) & named:
                        continue
                    if not any(self.within(found, o) for o in out):
                        out.append(found)
                        known.append(Text.content_words(found))
                    break
                else:
                    doing = re.match(r"\s*(?:i'm|i am|we're|we are)\s+(?=[a-z]{3,}ing\b)", clause, re.I)
                    found = clause[doing.end():].strip(" .!") if doing else ""
                    if len(found.split()) >= 4 and not Text.content_words(found) & named and not any(self.within(found, o) for o in out):
                        out.append(found)
                        known.append(Text.content_words(found))
        if out:
            self.session.note(f"purposes the request gives besides: {out}")
        return out

    def purposes_by_clause(self, request: str, purposes: List[str], wishes: List[str], makers: List[str]) -> List[str]:
        text = Text.plain_quotes(request)
        spans = self.sentence_spans(text)

        def named_in(sentence: str, phrase: str, whole: bool) -> bool:
            words = [w for w in Text.word_list(Text.closed_up(phrase)) if w not in {"the", "a", "an"}]
            if len(words) >= 2 and not whole:
                words.pop()
            return bool(words) and set(map(Text.singular, words)) <= Text.stems(sentence)

        placed: List[Tuple[int, str, Tuple[int, int]]] = []
        reasons: List[Tuple[int, str]] = []
        for index, use in enumerate(purposes):
            span = Reader.phrase_span(text, phrase=Text.plain_quotes(use))
            if span is None:
                reasons.append((index, use))
                continue
            sentence = next((text[a:b] for a, b in spans if a <= span[0] < b), "")
            of_the_pair = len(wishes) == 2 and all(named_in(sentence, w, False) for w in wishes)
            if sentence and (of_the_pair or any(named_in(sentence, m, True) for m in makers if m)):
                self.session.note(f"purpose set aside, as its sentence names the two wishes or the maker: {use!r}")
            else:
                placed.append((index, use, span))
        clauses: List[Tuple[int, int, List[Tuple[int, str]]]] = []
        for index, use, (start, end) in sorted(placed, key=lambda e: e[2][0]):
            if clauses and self.same_clause(text, clauses[-1][:2], (start, end)):
                first, last, members = clauses[-1]
                clauses[-1] = (first, max(last, end), members + [(index, use)])
            else:
                clauses.append((start, end, [(index, use)]))
        for start, end, members in clauses:
            if len(members) > 1:
                joined = text[start:end].strip(" ,;:")
                self.session.note(f"one clause, one reason: {[use for _, use in members]} -> {joined!r}")
                members = [(min(i for i, _ in members), joined)]
            reasons += members
        return [use for _, use in sorted(reasons, key=lambda r: r[0])]

    def told_to_check(self, request: str) -> bool:
        sentences = (Text.plain_quotes(request[start:end]) for start, end in self.sentence_spans(request))
        return any(HANGS_ON.search(sentence) and ASKS_ME.search(HANGS_ON.sub(" ", sentence)) for sentence in sentences)

    def backs_the_order(self, quoted: str, request: str) -> bool:
        backed, said = Text.content_words(self.order.backed_by), Text.plain_quotes(quoted)
        sentences = [Text.plain_quotes(request[start:end]) for start, end in self.sentence_spans(request)]
        return bool(backed and said) and any(said in sentence and backed <= Text.content_words(sentence) for sentence in sentences)

    @staticmethod
    def same_root(a: str, b: str) -> bool:
        shared = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        return shared >= 5 and shared * 10 >= 7 * min(len(a), len(b))

    @staticmethod
    def sentence_spans(text: str) -> List[Tuple[int, int]]:
        cuts = [0] + [m.end() for m in re.finditer(r"[.!?]+(?=\s|$)", text)] + [len(text)]
        return [(a, b) for a, b in zip(cuts, cuts[1:]) if text[a:b].strip()]

    @staticmethod
    def phrase_span(text: str, phrase: str) -> Optional[Tuple[int, int]]:
        spots = list(re.finditer(r"[a-z0-9]+", text))
        words = re.findall(r"[a-z0-9]+", phrase)
        if not words:
            return None

        found = [spot.group(0) for spot in spots]
        said, asked = [Text.singular(w) for w in found], [Text.singular(w) for w in words]
        runs = [[0] * (len(words) + 1) for _ in range(len(found) + 1)]
        for i in range(len(found) - 1, -1, -1):
            for j in range(len(words) - 1, -1, -1):
                if said[i] == asked[j] or Reader.same_root(found[i], words[j]):
                    runs[i][j] = runs[i + 1][j + 1] + 1
        best, at = 0, 0
        for i, run in enumerate(runs[:-1]):
            if max(run) > best:
                best, at = max(run), i
        if best < max(min(2, len(words)), (3 * len(words) + 4) // 5):
            return None
        return spots[at].start(), spots[at + best - 1].end()

    @staticmethod
    def same_clause(text: str, first: Tuple[int, int], second: Tuple[int, int]) -> bool:
        if second[0] <= first[1]:
            return True
        between = text[first[1]:second[0]]
        if len(between) > CLAUSE_GAP or CLAUSE_END.search(between):
            return False
        return all(GOES_ON.match(text[first[1] + comma.end():]) for comma in re.finditer(",", between))

    def grounded_priority(self, priority: Any, source: str) -> str:
        text = " ".join(str(priority or "").split())
        words, have = Text.content_words(text), Text.content_words(source)
        if not words:
            return ""
        if re.search(r"\b(cheap|price|cost|expensive|afford)", Text.lowered(text)):
            return text if words <= have else ""
        return text if words & have else ""

    def kept_under(self, requirement: Dict[str, Any], adds: List[Any]) -> bool:
        pages = [p for p in self.catalog.pages.values() if self.catalog.in_category(p)] or list(self.catalog.pages.values())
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
    def value_form(text: Any) -> str:
        return " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(text)))

    @staticmethod
    def same_value(one: Any, other: Any) -> bool:
        return Reader.value_form(one) == Reader.value_form(other)

    def mentions(self, line: str, requirement: Dict[str, Any]) -> bool:
        said = Text.stems(line) | Text.name_words(line)
        named = Text.name_words(requirement["property"])
        if named and named <= said:
            return True
        return any(set(form.split()) <= said for form in self.matcher.forms(requirement) if form)

    def within(self, inner: str, outer: str) -> bool:
        words = Text.content_words(inner)
        return bool(words) and words <= Text.content_words(outer)

    def mistaken_pair(self, request: str, pair: List[str], purposes: List[str]) -> bool:
        named = Text.content_words(self.order.item) | Text.content_words(self.order.category)
        wished = [Text.content_words(w) for w in pair]
        if all(wished) and all(words <= named for words in wished):
            return True
        said = [Text.content_words(p) for p in purposes]
        priority = Text.content_words(self.order.priority)
        for words in wished:
            if len(words & priority) >= 2 or any(words & s for s in said):
                return True
        values = []
        for wish in pair:
            words = Text.word_list(wish)
            values.append([Text.singular(x) for x in words[:-1] or words])

        def names_both(sentence: str) -> bool:
            there = Text.stems(sentence) | {Text.singular(x) for x in Text.word_list(sentence)}
            return all(wanted and sum(x in there for x in wanted) * 2 >= len(wanted) for wanted in values)

        return not any(names_both(request[a:b]) for a, b in self.sentence_spans(request))

    def own_name(self, add: Any) -> bool:
        if not isinstance(add, dict) or re.search(r"\d", str(add.get("value") or "")):
            return False
        value = {Text.singular(w) for w in Text.word_list(Text.lowered(add.get("value")))}
        name = {Text.singular(w) for w in Text.word_list(Text.lowered(add.get("property")))}
        if not re.search(r"[&,/+]|\band\b", Text.lowered(self.order.item)):
            name |= {Text.singular(w) for w in Text.word_list(Text.lowered(self.order.item))}
        return bool(value) and value <= name

    def shelf_name(self, requirement: Dict[str, Any], line: str) -> str:
        own = requirement["property"]
        words, said = Text.name_words(own), Text.name_words(line)
        if not words or words <= said:
            return own
        value = Text.name_words(requirement["value"])
        shelf = self.interviewer.shelf_labels()
        best, most = "", 0
        for label in shelf:
            named = Text.name_words(label)
            further = named - words
            if words < named and len(further) > most and further <= said and not further & value:
                best, most = label, len(further)
        if not most:
            return own
        name = self.interviewer.judged.get(best)
        if not name:
            name = Text.label_name(best, shelf[best][1])
        self.session.note(f"heard {requirement['property']!r} named as the shelf names it: {name!r}")
        return name

    def value_in_passing(self, line: str) -> Optional[Dict[str, Any]]:
        said = {Text.singular(w) for w in Text.word_list(line)}
        known = Text.content_words(" ".join([self.order.request, self.order.item, self.order.category] + self.order.purposes
                                             + self.interviewer.asked + [f"{r['property']} {r['value']}" for r in self.order.requirements + self.order.set_aside]))
        shelf = self.interviewer.shelf_labels()
        found: Dict[str, Tuple[int, str]] = {}
        for label, (count, entries, made) in shelf.items():
            if made * 2 > count:
                continue
            for entry in entries:
                words = Text.content_words(entry)
                if (re.search(r"\d", entry) or not words or not set(entry.split()) <= said or words & known
                        or Text.closed_up(entry) in self.order.dropped or NOT_A_PROPERTY.search(f"{Text.lowered(label)} {entry}")):
                    continue
                if count > found.get(entry, (0, ""))[0]:
                    found[entry] = (count, label)
        if len(found) != 1:
            return None
        entry, (_, label) = next(iter(found.items()))
        name = self.interviewer.judged.get(label) or Text.label_name(label, shelf[label][1])
        return self.order.requirement({"property": name, "value": entry})

    def reread_past_cart(self, heard: Dict[str, Any], said: str, line: str) -> Dict[str, Any]:
        found = [k for k in ("adds", "drops", "budget", "priority", "about_change") if heard.get(k)]
        if not found and self.desk.can_think():
            again = self.desk.listed_fields(self.desk.ask_engine(LUNA, SEAT_LINE, said))
            limit = Text.money(again.get("budget"))
            stated = [add for add in again["adds"] if self.line_says(line, add)]
            if stated or limit is not None:
                self.session.note(f"read again past the cart: {line[:60]!r} -> {[(a.get('property'), a.get('value')) for a in stated]}, budget {again.get('budget')}")
                heard = {**again, "adds": stated}
        return {**heard, "adds": [self.name_without_value(add) for add in heard.get("adds") or []]}

    @staticmethod
    def line_says(line: str, add: Any) -> bool:
        if not isinstance(add, dict):
            return False
        value = str(add.get("value") or "")
        return bool(value.strip()) and Text.says_value(line, value)

    @staticmethod
    def name_without_value(add: Any) -> Any:
        if not isinstance(add, dict):
            return add
        value = str(add.get("value") or "")
        if re.search(r"\d", value):
            return add
        told = {Text.singular(w) for w in Text.word_list(Text.lowered(value))}
        own = Text.word_list(Text.lowered(add.get("property")))
        if not told or not told <= set(map(Text.singular, own)):
            return add
        rest = [w for w in own if Text.singular(w) not in told and w not in NAME_JOINS]
        return {**add, "property": " ".join(rest)} if rest else add

    def hear(self) -> Tuple[bool, bool]:
        changed = asks = False
        while self.catalog.heard:
            line = self.catalog.heard.pop(0)
            parts = [part.strip() for part in line.split("\n") if part.strip()]
            if len(parts) > 1:
                self.catalog.heard[:0] = parts
                continue
            before = [(r["property"], r["value"]) for r in self.order.requirements]
            held, changed_so_far = list(self.order.requirements), changed
            limit_before = self.order.budget
            said = f"{self.order.state_text()}\n\n"
            if self.interviewer.awaiting_answer and self.interviewer.last_question:
                said += f"The assistant had just asked: {self.interviewer.last_question}\n"
            said += f"The shopper's new line:\n{line}"
            if self.interviewer.awaiting_answer and self.restates_budget(line):
                heard = self.desk.listed_fields(None)
                if line != self.order.shelf_said:
                    self.order.shelf_said, self.catalog.shelf_cache = line, (-1, "")
            else:
                past_cart = not self.interviewer.awaiting_answer and self.episode.stand_in is not None
                heard = self.desk.listed_fields(self.desk.ask(SEAT_LINE, said))
                if past_cart:
                    heard = self.reread_past_cart(heard, said, line)
                if (self.interviewer.awaiting_answer and self.interviewer.pair_open and self.order.pair_wishes
                        and not any(isinstance(a, dict) and self.order.is_wish(str(a.get("value") or "")) for a in heard.get("adds") or [])
                        and sum(1 for wish in self.order.pair_wishes if Text.content_words(wish) & Text.content_words(line)) == 1):
                    again = self.desk.listed_fields(self.desk.ask(SEAT_LINE, said, second=True))
                    if any(isinstance(a, dict) and self.order.is_wish(str(a.get("value") or "")) for a in again.get("adds") or []):
                        heard = again
                    if not any(isinstance(a, dict) and self.order.is_wish(str(a.get("value") or "")) for a in heard.get("adds") or []):
                        chosen = next(wish for wish in self.order.pair_wishes if Text.content_words(wish) & Text.content_words(line))
                        heard["adds"] = [a for a in heard.get("adds") or [] if isinstance(a, dict)]
                        heard["adds"].append(self.wish_add(chosen))
                        self.session.note(f"the chosen wish taken from the line by code: {chosen!r}")

                def real_adds(reading: Dict[str, Any]) -> List[Dict[str, Any]]:
                    swap = re.search(r"\binstead of\b", Text.lowered(line))
                    kept = []
                    for a in reading.get("adds") or []:
                        value = Text.lowered(a.get("value")) if isinstance(a, dict) else ""
                        if not isinstance(a, dict):
                            continue
                        if re.fullmatch(SAID_NEEDED, value):
                            continue
                        named = {w for n in self.interviewer.asked[-4:] for w in Text.name_words(n)}
                        if self.interviewer.awaiting_answer and value and (Text.name_words(value) <= named or Text.name_words(value) == Text.name_words(self.order.item)):
                            continue
                        if swap and value and value in Text.lowered(line)[swap.end():] and value not in Text.lowered(line)[:swap.start()]:
                            continue
                        kept.append(a)
                    return kept
                found = [a for a in heard.get("adds") or [] if isinstance(a, dict)]
                if (len(real_adds(heard)) < len(found) or (self.interviewer.awaiting_answer and not found)
                        or any(self.own_name(a) for a in found)
                        or (not found and TAKES_BACK.search(Text.lowered(line)) and (heard.get("drops") or not self.interviewer.awaiting_answer))):
                    again = self.desk.listed_fields(self.desk.ask(SEAT_LINE, said, second=True))
                    if real_adds(again):
                        heard = again
                if any(isinstance(a, dict) and re.fullmatch(SAID_NEEDED, Text.lowered(a.get("value"))) for a in heard.get("adds") or []):
                    mended = []
                    for a in heard["adds"]:
                        words = str(a.get("property") or "").split() if isinstance(a, dict) else []
                        if words and re.fullmatch(SAID_NEEDED, Text.lowered(a.get("value"))) and len(words) >= 2 and Text.says_value(line, words[-1]):
                            a = dict(a, property=" ".join(words[:-1]), value=words[-1])
                        mended.append(a)
                    heard["adds"] = mended
                if heard.get("adds") and not real_adds(heard) and self.interviewer.awaiting_answer:
                    said_so = re.search(r"\bthe ([a-z0-9 \-]+?) (?:is|are) (?:required|needed|necessary|essential|a must)\b", Text.lowered(line))
                    named = Text.name_words(self.order.item) | {w for n in self.interviewer.asked[-4:] for w in Text.name_words(n)}
                    left = [w for w in Text.word_list(said_so.group(1)) if Text.singular(w) not in named and w not in ("of", "a", "an")] if said_so else []
                    asked_for = next((n for n in reversed(self.interviewer.asked[-4:]) if Text.name_words(n) & Text.name_words(said_so.group(1))), "") if said_so else ""
                    if left and len(left) <= 3 and asked_for:
                        heard["adds"] = [{"property": asked_for, "value": " ".join(left)}]
                if heard.get("adds"):
                    heard["adds"] = real_adds(heard)
            answering, self.interviewer.awaiting_answer = self.interviewer.awaiting_answer, False
            nothing = answering and not any(heard.get(k) for k in ("adds", "drops", "budget", "priority", "about_change"))
            if nothing and len(self.interviewer.current_names) == 2:
                heard["asks"] = False
            given = replaced = 0
            withdrawn = []
            held_before = list(self.order.requirements)
            if heard.get("about_change") is True:
                heard["budget"] = 0
            beside = {Text.lowered(a.get("property")) for a in heard.get("adds") or [] if isinstance(a, dict) and a.get("keeps_earlier") is True}
            drops = [] if answering and not TAKES_BACK.search(Text.lowered(line)) else (heard.get("drops") or [])
            for name in [n for n in drops if Text.lowered(n) not in beside]:
                named, _, said_value = str(name).partition("=") if "=" in str(name) else str(name).partition(":")
                named, said_value = Text.lowered(named).strip(), Text.lowered(said_value).strip()
                kept = [r for r in self.order.requirements if Text.lowered(r["property"]) != named
                        or (said_value and not self.same_value(r["value"], said_value) and Text.closed_up(r["value"]) != Text.closed_up(said_value))
                        or not (self.mentions(line, r) or (TAKES_BACK.search(Text.lowered(line)) and self.kept_under(r, heard.get("adds") or [])))]
                changed = changed or len(kept) != len(self.order.requirements)
                replaced += len(self.order.requirements) - len(kept)
                withdrawn += [r for r in self.order.requirements if r not in kept]
                self.order.requirements = kept
            added = [Text.lowered(a.get("value")) for a in heard.get("adds") or [] if isinstance(a, dict) and str(a.get("value") or "").strip()
                     and not NOT_A_PROPERTY.search(Text.lowered(f"{a.get('property')} {a.get('value')}"))]
            if TAKES_BACK.search(Text.lowered(line)) and not withdrawn:
                new_names = [a for a in heard.get("adds") or [] if isinstance(a, dict) and a.get("keeps_earlier") is not True
                             and not any(Text.name_words(a.get("property")) == Text.name_words(r["property"]) for r in self.order.requirements)]
                filed = [r for r in self.order.requirements if new_names and self.kept_under(r, new_names)]
                if len(filed) == 1:
                    self.order.requirements = [r for r in self.order.requirements if r is not filed[0]]
                    withdrawn += filed
                    replaced += 1
                    changed = True
            if heard.get("drops") and added and not withdrawn:
                said = Text.stems(line)
                gone = [r for r in self.order.requirements if Text.lowered(r["value"]) not in added and Text.stems(r["value"])
                        and Text.stems(r["value"]) <= said and Text.says_value(line, r["value"])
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
                        new_amount = {"property": old["property"], "value": f"{others[0].group(1)} {was.group(2)}"}
                        heard["adds"] = list(heard.get("adds") or []) + [new_amount]
                        self.session.note(f"the line's own new amount for {old['property']!r}: {others[0].group(1)} {was.group(2)}")
            for add in heard.get("adds") or []:
                if not isinstance(add, dict) or not str(add.get("value") or "").strip():
                    continue
                new = self.order.requirement(add)
                p_words, v_words = Text.word_list(Text.lowered(new["property"])), Text.word_list(Text.lowered(new["value"]))
                if (len(p_words) >= 2 and len(v_words) >= 2 and p_words[-1] == v_words[-1] in ("type", "kind") and not re.search(r"\d", new["value"])
                        and not set(p_words[:-1]) & set(v_words[:-1])):
                    new["property"], new["value"] = new["value"], " ".join(p_words[:-1])
                elif (len(p_words) >= 2 and p_words[-1] == "type" and not re.search(r"\d", new["value"])
                        and re.search(r"\b" + re.escape(Text.lowered(new["value"])) + r"\s+type\b", Text.lowered(line))):
                    new["property"], new["value"] = f"{Text.lowered(new['value'])} type", " ".join(p_words[:-1])
                if self.own_name(new):
                    prop = r"\s+".join(re.escape(w) for w in Text.word_list(Text.lowered(new["property"])))
                    of = re.search(r"\bthe ([a-z][a-z \-]{1,40}?) (?:must|has to|have to|should|needs? to) be (?:of |made of )?(?:the |a |an )?(?:[a-z\-]+ ){0,3}?" + prop + r"\b", Text.lowered(line))
                    thing = [w for w in Text.word_list(of.group(1)) if Text.singular(w) not in Text.name_words(self.order.item)] if of else []
                    if thing and len(thing) <= 3:
                        new.update(value=" ".join(thing))
                        self.session.note(f"value read from the line for {new['property']!r}: {new['value']}")
                    else:
                        self.session.note(f"left out a reading whose value is its property's own name: {new['property']} = {new['value']}")
                        continue
                if not re.search(r"colou?r|\b(?:type|kind)\b", Text.lowered(new["property"])) and not re.search(r"\d", new["value"]):
                    own, tokens = Text.name_words(self.order.item), Text.lowered(new["value"]).split()
                    rest = [w for i, w in enumerate(tokens)
                            if not (("-" in w and Text.singular(w.split("-")[0]) in own) or (i == len(tokens) - 1 and i > 0 and Text.singular(w) in own))]
                    if rest and len(rest) < len(tokens):
                        new["value"] = " ".join(rest)
                if NOT_A_PROPERTY.search(Text.lowered(f"{new['property']} {new['value']}")):
                    continue
                if not Text.says_value(line, new["value"]):
                    continue
                if not re.search(r"\d", new["value"]) and any(self.within(new["value"], purpose) for purpose in self.order.purposes):
                    continue
                stands_now = next((now for now, before in self.order.took_back.items() if self.same_value(before, new["value"])), None)
                if stands_now is not None and not Text.says_value(line, stands_now):
                    for held_one in held_before:
                        if (Text.lowered(held_one["property"]) == Text.lowered(new["property"]) or self.same_value(held_one["value"], stands_now)) \
                                and held_one not in self.order.requirements:
                            self.order.requirements.append(held_one)
                            withdrawn = [w for w in withdrawn if w is not held_one]
                            if replaced:
                                replaced -= 1
                            self.session.note(f"out of date: {new['property']} = {new['value']} said to still hold; {held_one['value']!r} stands")
                    continue
                new["property"] = name = self.shelf_name(new, line)
                same = self.held_under(name)
                if same is not None and self.same_value(same["value"], new["value"]):
                    continue
                if same is None and any(self.same_value(r["value"], new["value"]) for r in self.order.requirements):
                    continue
                if same is not None and answering and not self.mentions(line, same):
                    new["property"], same = "requirement", None
                if same is not None and add.get("keeps_earlier") is True and not answering:
                    new["also"], same = same["value"], None
                if same is not None and answering and not TAKES_BACK.search(Text.lowered(line)):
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
                if answering and self.interviewer.pair_open and self.order.is_wish(new["value"]):
                    new["chosen"] = True
                instead_of = [r for r in withdrawn if Text.lowered(r["property"]) == Text.lowered(new["property"])] or (withdrawn if len(withdrawn) == 1 else [])
                unit_before = re.fullmatch(r"\d+(?:\.\d+)?\s*([a-z][a-z ]*)", Text.lowered(instead_of[0]["value"]).strip()) if instead_of else None
                if unit_before and re.fullmatch(r"\d+(?:\.\d+)?", new["value"].strip()):
                    new["value"] = f"{new['value'].strip()} {unit_before.group(1).strip()}"
                    new["filed"] = False
                if instead_of and not self.same_value(instead_of[0]["value"], new["value"]):
                    self.order.took_back[Text.lowered(new["value"])] = instead_of[0]["value"]
                    self.matcher.read_cache.clear()
                self.order.requirements.append(new)
                changed = True
                if "brand" in Text.lowered(new["property"]) and new.get("chosen"):
                    self.order.brand, self.order.brand_chosen = self.order.pair_brand or new["value"], True
                if "brand" in Text.lowered(new["property"]):
                    self.planner.queue_filters()
                    self.planner.add_queries([f"{new['value']} {self.order.item}", new["value"]], first=True)
            if answering and self.interviewer.pair_open and self.order.set_aside and any(
                    r not in self.order.set_aside and not self.order.is_wish(r["value"]) and Text.says_value(line, r["value"]) for r in held):
                back = [r for r in self.order.set_aside if not any(self.same_value(r["value"], x["value"]) for x in self.order.requirements)]
                self.order.requirements = [r for r in self.order.requirements if r in held] + back + [r for r in self.order.requirements if r not in held]
                self.order.opening += [dict(r) for r in back if r.get("stated")]
                self.order.set_aside = []
                changed = changed or bool(back)
            if not answering and not given and not replaced and not withdrawn and heard.get("asks") is True and heard.get("about_change") is not True:
                passing = self.value_in_passing(line)
                if passing is not None:
                    self.order.requirements.append(passing)
                    given, changed = 1, True
                    self.session.note(f"a value named in passing in a question, taken by code: {passing['property']} = {passing['value']}")
            if sorted((Text.lowered(p), self.value_form(v)) for p, v in before) == sorted((Text.lowered(r["property"]), self.value_form(r["value"])) for r in self.order.requirements):
                self.order.requirements, changed, given, replaced = held, changed_so_far, 0, 0
            else:
                named_now = {Text.lowered(r["property"]) for r in self.order.requirements if r not in held}
                let_go = list(dict.fromkeys(r["property"] for r in withdrawn if r not in self.order.requirements
                                            and Text.lowered(r["property"]) not in named_now))
                if let_go:
                    self.order.given_up[line] = let_go
                self.order.fresh[line] = [r["value"] for r in self.order.requirements if r not in held]
            budget = Text.money(heard.get("budget"))
            if budget is not None and not Text.says_amount(line, budget):
                budget = None
            if budget is not None and any(abs(budget - float((self.catalog.stock.get(k) or {}).get("price") or -1.0)) < 0.005 for k in self.catalog.cart):
                budget = None
            if budget is not None and budget != self.order.budget:
                lowered_limit = self.order.budget is None or budget < self.order.budget
                self.order.budget, changed = budget, True
                self.order.fresh_limit.add(line)
                if lowered_limit:
                    self.planner.queue_filters()
            if self.grounded_priority(heard.get("priority"), line) and not (answering and self.interviewer.pair_open):
                self.order.priority, changed = self.grounded_priority(heard.get("priority"), line), True
                self.sieve.figures, self.sieve.figure_unit = {}, ""
            moved = [(r["property"], r["value"]) for r in self.order.requirements] != before or self.order.budget != limit_before
            wants_reply = heard.get("asks") is True and heard.get("about_change") is not True
            asked_back = heard.get("asks") is True and not any(heard.get(k) for k in ("adds", "drops", "budget", "priority"))
            spoke_of_else = replaced > 0 or self.order.budget != limit_before or heard.get("about_change") is True or asked_back
            if (replaced > 0 or self.order.budget != limit_before) and not self.catalog.cart:
                self.order.changed_early = True
            if replaced > 0 or self.order.budget != limit_before or (moved and not answering):
                self.order.moved_on = True
            was_answer = answering and not spoke_of_else
            if (wants_reply or (moved and not was_answer)) and line not in self.order.unanswered:
                self.order.unanswered.append(line)
            if answering:
                self.interviewer.answered(line, given, spoke_of_else=spoke_of_else)
            self.order.dropped |= {Text.closed_up(r["value"]) for r in withdrawn if r not in self.order.requirements}
            if changed:
                self.order.changed_at = self.session.turn
                gone_words = [set(Text.word_list(Text.closed_up(r["value"]))) for r in withdrawn if r not in self.order.requirements]
                kept_words = {w for v in self.planner.values() for w in Text.word_list(v)}
                gone_words = [words - kept_words for words in gone_words if words - kept_words]
                if gone_words:
                    self.planner.queries = [q for q in self.planner.queries if not any(words <= set(q.split()) for words in gone_words)]
                if given or replaced:
                    self.planner.fresh_rounds = 2
                    self.planner.shelf_words_used = 0
                    self.planner.planned = []
                    self.planner.widened = self.planner.widened and self.episode.stand_in is None
                self.planner.add_queries(self.planner.value_queries() + list(heard.get("queries") or []), first=True)
                self.planner.search_room = max(self.planner.search_room, len(self.planner.sent) + 16)
                self.planner.search_asks = 0
                self.planner.open_room = max(self.planner.open_room, len(self.catalog.pages) + 40)
                self.sieve.figure_room = max(self.sieve.figure_room, len(self.sieve.figures) + 3 * JUDGE_CARDS)
                self.judge.judge_room = max(self.judge.judge_room, self.judge.judged_count + 36)
            self.session.note(f"heard {line[:80]!r} -> adds={heard.get('adds')} drops={heard.get('drops')} budget={heard.get('budget')} asks={heard.get('asks')}"
                      + (f" about={heard.get('about')!r}" if heard.get("about") else ""))
            if heard.get("asks") and not heard.get("about_change"):
                asks = True
                self.pending_line = line
            if heard.get("about_change") is True and self.reply_sent and self.reply_sent[0] == self.session.turn and self.replies_again < 2:
                self.replies_again += 1
                for said_line in self.reply_sent[1].split("\n"):
                    text = said_line[2:] if said_line.startswith("- ") else said_line
                    if text.strip() and text not in self.order.unanswered:
                        self.order.unanswered.append(text)
                self.reply_sent = None
        return changed, asks

    def held_under(self, name: str) -> Optional[Dict[str, Any]]:
        wanted = Text.lowered(name)
        for requirement in self.order.requirements:
            if Text.lowered(requirement["property"]) == wanted:
                return requirement
        return None

    def restates_budget(self, line: str) -> bool:
        if self.order.budget is None or f"{self.order.budget:.2f}" not in line.replace(",", ""):
            return False
        figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", line.replace(",", ""))]
        if any(abs(figure - self.order.budget) > 0.005 for figure in figures):
            return False
        return not any(self.mentions(line, r) for r in self.order.requirements + self.order.set_aside)

    def hear_quietly(self) -> None:
        if self.catalog.heard:
            self.hear()


SEARCH_SCHEMA = Schema.fields({
    "queries": Schema.strings("Ten new searches, each from a different direction, of one to six words."),
}, ["queries"])

SEARCH_INSTRUCTIONS = """You are the search planner of a shopping assistant. The assistant is looking for the store listing that meets every requirement of the shopper, and you write its next catalogue searches.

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

SEAT_SEARCH = ModelSeat('search_plan', 'New catalogue searches.', SEARCH_INSTRUCTIONS, SEARCH_SCHEMA, 1024, (GLM, GLM, LUNA))

BEST_SCHEMA = Schema.fields({
    "queries": Schema.strings("Up to eight new searches of two to six words each, different from those tried."),
}, ["queries"])

BEST_INSTRUCTIONS = """You write catalogue searches for a shopping assistant. A shopper wants, among the store listings that meet every requirement, the one that stands best by a priority of theirs (the most of something, the largest, the longest, ...). The assistant has found some fitting listings; you write searches that could reach fitting listings that stand better still.

WHAT YOU ARE GIVEN
The request, the requirements, the priority, the best figures found so far with the words of the listings that carry them, and the searches already tried.

HOW TO WRITE THEM
1. Listings state such a figure in their title or variant name. A search that carries a figure written the way a listing writes it brings up the listings that state it - and sellers write it both joined to its unit and apart from it, which the store treats as different words. So write searches made of the item words, the required values and a figure for the priority that is better than the best found so far: several steps beyond it, one figure per search, some written joined and some apart.
2. A title that lists several amounts lists the variants sold under it: when such a title shows an amount better than the best found, search that title's main words with that amount and the required values.
3. Add one search with the words sellers use for the better end of that priority.
4. Keep every search short; never repeat a search already tried."""

SEAT_BEST = ModelSeat('search_better', "Catalogue searches for listings that stand better by the shopper's priority.", BEST_INSTRUCTIONS, BEST_SCHEMA, 1024, (GLM, GLM, LUNA))

BEST_LATE = """
5. The fitting listings may be articles of a kind other than the one named in the request: one shelf of the store holds several kinds, as the fitting listings' shelves and titles below show. Let some searches name the article with a word those titles or shelves use for it, and let some carry no name for it at all - nothing but the values required and one better figure.
6. Put each required value in as the pages print it: a count with its word both spaced and closed up (<n> <unit> and <n><unit>); and give an amount, or a span of time, a second time in the other unit sellers usually use for it."""

SEAT_BEST_LATE = ModelSeat('search_better', "Catalogue searches for listings that stand better by the shopper's priority.", BEST_INSTRUCTIONS + BEST_LATE, BEST_SCHEMA, 1024, (GLM, GLM, LUNA))

WORDS_SCHEMA = Schema.fields({
    "words": {"type": "array", "items": {"type": "string"}, "description": "Up to six, the most usual first; empty when there is none."}}, ["words"])

WORDS_INSTRUCTIONS = """You help a shopping assistant search a store. A shopper wants a certain value for a property of an item. List the other words or spellings that sellers use in listing titles and variant names for that same value.
- Take: synonyms and other spellings of a word; the same amount in other units and notations.
- Leave out: a part of it, a shade of it, a wider or a narrower kind of it. Only words that mean the same value.
- Up to six, the most usual first; empty when there is none."""

SEAT_WORDS = ModelSeat('words', 'Other words sellers use for a value.', WORDS_INSTRUCTIONS, WORDS_SCHEMA, 1024, (GLM, GLM, LUNA))

NEAR_INSTRUCTIONS = """You find near words for a shopping assistant. A shopper wants a certain value for a property of an item, and none of the store listings read prints it. A seller often prints another word in its place - one naming a value that, to most buyers, is the one they asked for. Give those words, spelled as titles and variant names spell them.
- Give: for a colour, a shade with its own name, one most buyers count within that colour; for a material or for a type of the item, a narrower sort of it, one that most buyers would take for it; the adjective formed from the wanted word.
- Never give: the wanted word or a plain respelling of it, a broader sort, a value close to it yet distinct, a value most buyers count within another colour or sort, or a word for something that merely comes with the value.
- At most eight, each a single word or brief phrase, the most usual first; empty when there is none."""

NEAR_PICK_TEXT = """Words the listings read print for the property where the wanted value would stand: {printed}.
Give back only the ones most buyers would take for {value} - a shade of it, a narrower sort of it, or another way of spelling it. Never give a word for another {prop}, however near, nor a word that names no {prop} whatever. Empty when no word is."""

SEAT_NEAR = ModelSeat('near_words', 'Words a store prints in place of a wanted value.', NEAR_INSTRUCTIONS, WORDS_SCHEMA, 1024, (GLM, GLM, LUNA))

BEST_QUIET, BEYOND_OPENS = 2, 20


class SearchPlanner(Part):
    def __init__(self) -> None:
        self.queries: List[str] = []
        self.sent: Set[str] = set()
        self.searched: List[str] = []
        self.near_sent: Set[str] = set()
        self.shelf_words_used = 0
        self.search_room = SEARCH_LIMIT
        self.open_room = OPEN_LIMIT
        self.widened = False
        self.probed: Set[str] = set()
        self.kin_done: Set[str] = set()
        self.pending_filters: List[Dict[str, Any]] = []
        self.planned: List[str] = []
        self.planned_at = -1
        self.search_asks = 0
        self.kin_swept: Set[str] = set()
        self.widened_for: Set[str] = set()
        self.fresh_rounds = 0
        self.near_done: Set[str] = set()
        self.printed_done: Set[str] = set()
        self.best_seen: Optional[float] = None

    def add_queries(self, queries: List[Any], first: bool = False) -> None:
        fresh = []
        for query in queries:
            text = Text.lowered(" ".join(str(query or "").split())[:QUERY_LENGTH])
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
    def spellings(requirement: Dict[str, Any]) -> List[str]:
        out: List[str] = []
        for form in [requirement["value"]] + list(requirement.get("written") or []):
            if not Text.shortened(form, requirement["value"]) and Text.closed_up(form) not in [Text.closed_up(f) for f in out]:
                out.append(form)
        return out

    def new_amount_queries(self) -> List[str]:
        newest = list(self.order.fresh.values())[-1] if self.order.fresh else []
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
            for word in set(Text.word_list(title)):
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
            for word in set(Text.word_list(title)):
                if len(word) >= 4 and not word.isdigit() and word not in known:
                    counts[word] = counts.get(word, 0) + 1
                    first_seen.setdefault(word, len(first_seen))
        least = max(2, len(titles) // 12)
        common = [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], first_seen[kv[0]])) if n >= least]
        chosen = common[self.shelf_words_used: self.shelf_words_used + count]
        self.shelf_words_used += len(chosen)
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
                for word in set(Text.word_list(text)):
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
            for word in set(Text.word_list(title)):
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
        if not label or not self.session.has("filter") or self.order.budget is None or self.order.brand:
            return []
        makers: Dict[str, int] = {}
        for page in self.catalog.pages.values():
            brand = str(page.get("brand") or "").strip()
            if brand and self.catalog.in_category(page) and Text.lowered(brand) not in NO_MAKER:
                makers[brand] = makers.get(brand, 0) + 1
        out = []
        for brand, _ in sorted(makers.items(), key=lambda kv: -kv[1]):
            tag = f"maker|{Text.lowered(label)}|{Text.lowered(brand)}"
            if tag in self.sent:
                continue
            self.sent.add(tag)
            out.append(StoreSession.call("filter", category=label, brand=brand, max_price=self.order.budget, in_stock=True, k=10))
            if len(out) >= count:
                break
        return out

    def leader_filters(self, keys: List[Key], count: int) -> List[Dict[str, Any]]:
        label = self.store_label()
        if not label or not self.session.has("filter") or self.order.brand:
            return []
        out: List[Dict[str, Any]] = []
        shelf = Text.lowered(label)
        for key in keys:
            page = self.catalog.pages.get(key[0]) or {}
            brand = str(page.get("brand") or "").strip()
            maker = Text.lowered(brand)
            tag = f"maker|{shelf}|{maker}"
            if brand and maker not in NO_MAKER and tag not in self.sent:
                self.sent.add(tag)
                out.append(StoreSession.call("filter", category=label, brand=brand, max_price=self.order.budget, in_stock=True, k=10))
            if len(out) >= count:
                break
        return out

    def kin_titles(self) -> List[str]:
        return list(dict.fromkeys(Text.lowered((self.catalog.pages.get(k[0]) or {}).get("title")) for k in self.judge.verdicts if self.sieve.fits_words(k)))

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
            options = " ".join(Text.word_list(self.catalog.variant_of(key).get("options")))
            if options:
                out.append(f"{options} {' '.join(words[:10])}")
            brand = Text.lowered(page.get("brand"))
            if brand and brand not in NO_MAKER:
                out.append(f"{every} {brand} {self.order.item}")
            out.append(f"{every} {' '.join(words[:2])}")
            elsewhere = {w for row in self.catalog.rows.values() if Text.lowered(row.get("title")) != title for w in Text.word_list(row.get("title"))}
            own = sorted((w for w in dict.fromkeys(words) if len(w) >= 5 and not w[0].isdigit() and w not in elsewhere), key=len, reverse=True)
            if own:
                out.append(own[0])
        return out

    def near_kin_queries(self) -> List[str]:
        fresh = {Text.lowered(v) for values in self.order.fresh.values() for v in values}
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
            title = Text.lowered((self.catalog.pages.get(key[0]) or {}).get("title"))
            if not title or title in self.near_done or len(self.near_done) >= 8:
                continue
            self.near_done.add(title)
            words = Text.word_list(title)
            if len(words) >= 2:
                out += [f"{new_words} {' '.join(words[:10])}", f"{new_words} {' '.join(words[:5])}"]
        return out

    def friend_filters(self, key: Key) -> None:
        page = self.catalog.pages.get(key[0]) or {}
        label = str((page.get("category_path") or [""])[-1] or "").strip()
        if not label or not self.session.has("filter") or self.order.budget is None:
            return
        brand = str(page.get("brand") or "").strip()
        wanted = [brand] if brand and Text.lowered(brand) not in NO_MAKER else []
        if Text.label_key(label) != Text.label_key(self.store_label()):
            wanted.append("")
        for make in wanted:
            tag = f"friends|{Text.lowered(label)}|{Text.lowered(make)}"
            if tag not in self.sent and len(self.sent) < self.search_room:
                self.sent.add(tag)
                self.pending_filters.append(StoreSession.call("filter", category=label, brand=make or None, max_price=self.order.budget, in_stock=True, k=10))

    def variant_queries(self) -> List[str]:
        out = []
        for key, verdict in list(self.judge.verdicts.items()):
            if len(self.probed) >= 4:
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
            title = Text.lowered((self.catalog.pages.get(key[0]) or {}).get("title"))
            if not title or title in self.probed:
                continue
            self.probed.add(title)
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
        if not label or not self.session.has("filter") or self.order.budget is None:
            return []
        out = []
        for share in (0.7, 0.45, 0.25, 0.12, 0.85, 0.55, 0.35, 0.18, 0.08, 0.04):
            tag = f"filter|{Text.lowered(label)}|{share}"
            if tag not in self.sent and len(out) < count and len(self.sent) < self.search_room:
                self.sent.add(tag)
                out.append(StoreSession.call("filter", category=label, max_price=round(self.order.budget * share, 2), in_stock=True, k=10))
        return out

    def queue_filters(self) -> None:
        brand = next((r["value"] for r in self.order.requirements if "brand" in Text.lowered(r["property"])), None)
        label = self.store_label()
        for category in ([label] if label else self.label_guesses()[:2]):
            self.pending_filters.append(StoreSession.call("filter", category=category, brand=brand, max_price=self.order.budget, in_stock=True, k=10))
        if brand:
            self.pending_filters.append(StoreSession.call("filter", brand=brand, max_price=self.order.budget, in_stock=True, k=10))

    def next_searches(self, room: int) -> List[Dict[str, Any]]:
        out = self.pending_filters[:room] if self.session.has("filter") else []
        self.pending_filters = self.pending_filters[len(out):] if out else []
        while (self.planned or self.queries and len(self.sent) < self.search_room) and len(out) < room:
            query = (self.planned or self.queries).pop(0)
            if query in self.sent:
                continue
            self.sent.add(query)
            self.searched.append(query)
            out.append(StoreSession.call("search", query=" ".join(query.replace('"', " ").split()), k=10, in_stock=True))
        return out

    def stale(self) -> bool:
        log = self.catalog.fresh_log[-STALE_TURNS:]
        return len(log) >= STALE_TURNS and all(new < STALE_SHARE * max(1, shown) for new, shown in log)

    def plan_searches(self, why: str = "") -> List[str]:
        if (self.search_asks >= SEARCH_ROUNDS or not self.desk.can_think() or self.clock.late() or self.episode.looking_turns() <= TURN_RESERVE + 2
                or self.planned_at == self.session.turn):
            return []
        self.search_asks += 1
        self.planned_at = self.session.turn
        seen = list(dict.fromkeys(str(p.get("title") or "")[:90] for p in self.catalog.pages.values()))[-25:]
        fitting = any(k not in self.sieve.gone for k in self.sieve.ranked())
        text = (f"{self.order.state_text()}\n\nSearches tried:\n" + "\n".join(self.searched[-40:])
                + ("\n\nTitles seen:\n" if fitting else "\n\nTitles seen (none meets every requirement):\n") + "\n".join(seen)
                + (f"\n\n{why}" if why else ""))
        answers = self.desk.ask_all(SEAT_SEARCH, text)
        lists = [[q for q in self.desk.listed_fields(answer)["queries"] if isinstance(q, str) and q.strip()][:12] for answer in answers]
        taken = {Text.word_set(q) for q in list(self.sent) + self.planned}
        out = []
        for place in range(max((len(one) for one in lists), default=0)):
            for one in lists:
                query = Text.lowered(" ".join(one[place].split())[:QUERY_LENGTH]) if place < len(one) else ""
                words = Text.word_set(query)
                if words and words not in taken:
                    taken.add(words)
                    out.append(query)
        self.session.note(f"new searches from {len(lists)} writers: {out}")
        return out

    def send_planned(self) -> bool:
        spent = False
        for _ in range(PLAN_TURNS):
            if not self.planned or self.session.over or self.episode.looking_turns() <= TURN_RESERVE + 1 or self.clock.late():
                break
            half = self.session.group_size // 2
            opens = self.to_open(half * OPEN_BATCH)[:half]
            searches = self.next_searches(self.session.group_size - len(opens))
            if not searches:
                break
            self.session.send(opens + searches)
            self.reader.hear_quietly()
            self.judge.settle()
            spent = True
        if spent and not self.session.over and self.episode.looking_turns() > TURN_RESERVE and not self.clock.late():
            opens = self.to_open(self.session.group_size * OPEN_BATCH, allowance=len(self.catalog.pages) + 60)
            if opens:
                self.session.send(opens[: self.session.group_size])
                self.reader.hear_quietly()
            self.judge.settle()
        return spent

    def rethink_searches(self, why: str = "") -> bool:
        if (self.search_asks >= SEARCH_ROUNDS or self.episode.looking_turns() <= TURN_RESERVE + 2 or self.clock.late() or not self.desk.can_think()
                or self.planned_at == self.session.turn):
            return False
        planned = self.plan_searches(why)
        taken = {Text.word_set(q) for q in list(self.sent) + self.planned + planned}
        extra = []
        for query in self.shelf_queries(4) + self.kin_queries():
            query = Text.lowered(" ".join(str(query or "").split())[:QUERY_LENGTH])
            if query and Text.word_set(query) not in taken and len(extra) < 6:
                taken.add(Text.word_set(query))
                extra.append(query)
        if not planned and not extra:
            return False
        self.planned = planned + self.planned + extra
        return self.send_planned()

    def round_searches(self, room: int, fitting: List[Any], enough: int) -> List[Dict[str, Any]]:
        if self.fresh_rounds <= 0 and not self.planned and self.stale():
            self.planned = self.plan_searches("The latest searches brought back mostly listings already seen.")
        told_new = self.shelf_queries(8) if self.fresh_rounds > 0 and len(fitting) < enough else []
        if told_new:
            self.fresh_rounds -= 1
            named = [q for q in (Text.lowered(" ".join(str(v).split())[:QUERY_LENGTH]) for v in self.printed_queries() + self.near_kin_queries() + self.value_queries()) if q and q not in self.sent]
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

    def row_score(self, key: Key, kin: Dict[str, int]) -> float:
        row = self.catalog.rows.get(key) or {}
        title = Text.stems(row.get("title"))
        carted = self.episode.stand_in is not None
        score = 4.0 if key in self.catalog.shelf else 0.0
        for requirement in self.order.requirements:
            need = Text.stems(requirement["value"])
            others = [Text.stems(form) for form in list(requirement.get("written") or []) + list(requirement.get("alike") or [])]
            if need and need <= title or any(other and other <= title for other in others):
                score += 3
            elif carted and self.value_searches(key, requirement):
                score += 2
            elif need & title:
                score += 1
        score += sum(1 for w in {Text.singular(w) for w in self.item_words()} if w in title)
        if self.near_sent & self.catalog.found_by.get(key[0], set()):
            score += 6
        if None not in (self.best_seen, self.episode.stand_in) and self.states_better(row.get("title"), self.best_seen):
            score += 8
        if Text.lowered(row.get("title")) in self.kin_titles() or Text.lowered(row.get("title")) in self.probed:
            score += 20
        elif "-" in key[1]:
            score += kin.get(key[1].rsplit("-", 1)[0], 0)
        return score + (50 if self.order.listed and key in self.order.listed else 0)

    def search_forms(self, requirement: Dict[str, Any]) -> FrozenSet[Any]:
        base = self.matcher.kept_forms(requirement)
        units = tuple(sorted(((self.matcher.unit_reading(requirement) or {}).get("same") or {}).items()))
        tag = ("search forms", base, units)
        if tag not in Text.memo:
            spelt = (Text.word_list(Text.closed_up(f"{amount:g} {word}")) for word, amount in units)
            Text.memo[tag] = base | frozenset(" ".join(Text.singular(w) for w in words) for words in spelt)
        return Text.memo[tag]

    def value_searches(self, key: Key, requirement: Dict[str, Any]) -> int:
        forms = self.search_forms(requirement)
        return sum(1 for query in self.catalog.found_by.get(key[0]) or () if self.carries(query, forms))

    @staticmethod
    def carries(query: str, forms: FrozenSet[Any]) -> bool:
        tag = ("carries", query, forms)
        if tag not in Text.memo:
            words = Text.word_list(query)
            Text.memo[tag] = any(all(any(Text.same_word(w, q) for q in words) for w in form.split()) for form in forms if form)
        return Text.memo[tag]

    def kin_bonus(self) -> Dict[str, int]:
        carted = self.episode.stand_in is not None
        changed = self.sieve.changed_since_cart()
        later = [any(r is c for c in changed) for r in self.order.requirements]
        bonus: Dict[str, int] = {}
        for k, verdict in self.judge.verdicts.items():
            met = verdict.get("met") or []
            if "-" not in k[1] or not verdict.get("kind_ok") or len(met) < len(later):
                continue
            missed = [i for i, m in enumerate(met[: len(later)]) if not m]
            if not missed:
                lift = 20
            elif carted and all(self.varies_by_variant(k, self.order.requirements[i]) for i in missed):
                lift = 20 if all(later[i] for i in missed) else 6
            else:
                continue
            stem = k[1].rsplit("-", 1)[0]
            bonus[stem] = max(bonus.get(stem, 0), lift)
        return bonus

    def varies_by_variant(self, key: Key, requirement: Dict[str, Any]) -> bool:
        kind = self.matcher.kind(requirement)
        if kind == "colour":
            return True
        same, others = self.matcher.amounts(self.catalog.variant_of(key).get("options"), requirement) if kind == "amount" else (set(), set())
        return bool(same or others)

    def to_open(self, limit: int, allowance: Optional[int] = None) -> List[Dict[str, Any]]:
        allowance = self.open_room if allowance is None else allowance
        unopened = [k for k in self.catalog.row_order if k[0] not in self.catalog.pages and (self.sieve.affordable(k) or self.sieve.just_over(k, OPEN_REACH))]
        if self.order.listed:
            unopened = [k for k in self.order.listed if k[0] not in self.catalog.pages] + [k for k in unopened if k in self.order.listed]
        worded: List[Set[str]] = []
        for requirement in self.sieve.changed_since_cart():
            if not re.search(r"\d", requirement["value"]) and Text.stems(requirement["value"]):
                worded.append(Text.stems(requirement["value"]))

        def fresh(key: Key) -> bool:
            if not self.order.changed_at:
                return False
            title = self.catalog.rows.get(key, {}).get("title")
            return self.catalog.shown_at.get(key, 0) >= self.order.changed_at or any(stems.issubset(Text.stems(title)) for stems in worded)

        kin = self.kin_bonus()
        ranked = sorted(dict.fromkeys(unopened), key=lambda k: (not fresh(k), -(self.row_score(k, kin) - (0 if self.sieve.affordable(k) else 2))))
        most = min(limit, OPEN_CALLS * OPEN_BATCH)
        ids = list(dict.fromkeys(k[0] for k in ranked))[: max(0, min(most, allowance - len(self.catalog.pages)))]
        if len(ids) < most and len(self.catalog.pages) < allowance + OPEN_SPARE:
            spare = [k[0] for k in ranked if k[0] not in ids and self.sieve.affordable(k) and self.carries_all(k)]
            ids += list(dict.fromkeys(spare))[: min(most - len(ids), allowance + OPEN_SPARE - len(self.catalog.pages))]
        if self.session.has("compare"):
            return [StoreSession.call("compare", product_ids=ids[i:i + OPEN_BATCH]) for i in range(0, len(ids), OPEN_BATCH)]
        return [StoreSession.call("view", product_id=i) for i in ids]

    def carries_all(self, key: Key) -> bool:
        if not self.order.requirements:
            return False
        title = Text.stems((self.catalog.rows.get(key) or {}).get("title"))
        carted = self.episode.stand_in is not None
        for r in self.order.requirements:
            forms = [Text.stems(r["value"])] + [Text.stems(f) for f in list(r.get("written") or []) + list(r.get("alike") or [])]
            if not any(f and f <= title for f in forms) and not (carted and self.value_searches(key, r) >= 2):
                return False
        return True

    def rows_for(self, key: Key) -> List[Dict[str, Any]]:
        weak = [r for r in self.order.requirements if self.sieve.reliance(key, r) < SURE_FIT]
        if not weak:
            return []
        unopened = [k for k in self.catalog.row_order if k[0] not in self.catalog.pages and self.sieve.affordable(k)]
        found = []
        for k in unopened:
            title = Text.stems((self.catalog.rows.get(k) or {}).get("title"))
            for r in weak:
                forms = [Text.stems(r["value"])] + [Text.stems(f) for f in list(r.get("written") or []) + list(r.get("alike") or [])]
                if any(f and f <= title for f in forms):
                    found.append(k)
                    break
        ids = list(dict.fromkeys(k[0] for k in found))[: OPEN_CALLS * OPEN_BATCH]
        if not ids:
            return []
        if self.session.has("compare"):
            return [StoreSession.call("compare", product_ids=ids[i:i + OPEN_BATCH]) for i in range(0, len(ids), OPEN_BATCH)]
        return [StoreSession.call("view", product_id=i) for i in ids[:OPEN_CALLS]]

    def rows_beyond(self) -> List[Dict[str, Any]]:
        ids: List[str] = []
        if not self.order.priority or self.sieve.priced_priority():
            return ids
        best = next((value for value, _ in self.sieve.best_figures()), None)
        for key in self.catalog.row_order:
            if len(ids) >= BEYOND_OPENS:
                break
            if key[0] not in ids and key[0] not in self.catalog.pages and self.sieve.affordable(key) and self.states_better(self.catalog.rows[key].get("title"), best):
                ids.append(key[0])
        if not ids:
            return []
        if self.session.has("compare"):
            return [StoreSession.call("compare", product_ids=ids[i:i + OPEN_BATCH]) for i in range(0, len(ids), OPEN_BATCH)]
        return [StoreSession.call("view", product_id=i) for i in ids[:OPEN_CALLS]]

    def states_better(self, text: Any, best: Optional[float] = None) -> bool:
        lower, unit = self.sieve.better == "lower", self.sieve.counted_unit()
        if not unit:
            return False
        for amount, word in re.findall(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", Text.lowered(text)):
            if not Text.same_unit(Text.unit_word(word), unit):
                continue
            figure = float(amount)
            if best is None or (figure < best if lower else figure > best):
                return True
        return False

    def widen(self) -> None:
        self.widened = True
        for requirement in self.order.requirements:
            if not self.desk.can_think():
                break
            tag = f"{Text.lowered(requirement['property'])}|{Text.lowered(requirement['value'])}"
            if tag in self.widened_for:
                continue
            self.widened_for.add(tag)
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
        self.session.note(f"widened: {[(r['value'], r.get('written'), r.get('alike')) for r in self.order.requirements]}")


REASON_TRIES, AFTER_USE_TRIES, LOOSE_TRIES, SILENT_STOP = 5, 2, 3, 2
HOLDS_ONE, SETTLED_ELSEWHERE = ("appearance", "quantity", "dimension", "power", "supply", "workload"), ("decided", "told")
COMPARED_LEADS = ("workload",)

ASK_SCHEMA = Schema.fields({
    "compared": {"type": "string", "description": "The property that the request's way of comparing fitting items is about ('the longest' is about the length), in plain words; empty when it gives none."},
    "reasons": {"type": "array", "maxItems": 2,
                "description": "One entry for each reason for buying the request gives, at most two, in the request's order; a single entry with an empty reason when it gives none.",
                "items": Schema.fields({
                    "reason": {"type": "string", "description": "The use or the person, in the request's own words; never how fitting items are compared, never a requirement it spells out."},
                    "bears_on": {"type": "string", "enum": ["appearance", "quantity", "dimension", "power", "supply", "workload", "decided", "told", "unstated"],
                                 "description": "What the reason bears on, one of the kinds WHAT A REASON BEARS ON tells apart."},
                    "ask": Schema.strings("Four to six properties to ask about for this reason, the most likely first, each one to three plain words."),
                    "count_and_weight": Schema.strings("For a quantity reason alone: two of the names in ask - first the one counting the pieces, then the one giving the item's weight; for every other kind, left empty.")},
                    ["reason", "bears_on", "ask"])},
    "labels": Schema.strings("Each fact label shown above that names a property of the item itself, written '<the label exactly as shown> = <the property as a person reads it>': the label's words apart, every word kept, a word written short spelled out in full, a label like <x>_type or type_of_<x> read as '<x> type', no unit and no value. Leave out every label about who makes or sells the item (a brand, a model, a series), a guarantee, its condition, an id or a link, a description, or how the page is laid out."),
    "measures": Schema.strings("For each unit listed under the amounts that measures something of the item itself, '<the unit exactly as shown> = <what a figure in it measures>', in one to three plain words a shopper uses for that measure - the thing measured, not what the unit is called (a unit for how many come together measures a count, such as the piece count, or how many there are of whatever comes bundled); a unit that measures nothing of the item is left out.")},
    ["compared", "reasons", "labels", "measures"])

ASK_INSTRUCTIONS = """You choose which properties a shopping assistant asks the shopper about. The shopper wants one item, and might hold back one requirement tied to a reason for buying that the request gives - one value of a single property of the item. That value comes out only when a question names that very property. Questions about other properties, and broad questions with no property in them, bring nothing, and the shopper thinks less of the assistant after each question that draws nothing. Your order is the order of the questions.

INPUT
The request and what is known of it, the questions already put with their outcome, and the store's view of this kind of item: some fitting listings, the fact labels its listings carry (each with how many listings carry it and its most common values), and the units their names and options use for amounts, each unit with two tallies: listings read that print it, and search result titles that print it.

OUTPUT
compared comes first: the property the request's way of comparing fitting items is about. Then reasons: one entry per reason for buying, each with what it bears on and four to six properties to ask about for it, most likely first (and for a quantity reason, which two of them count the pieces and give the weight). Then labels: the fact labels shown that name a property of the item itself, each with the property as a person reads it. Then measures: what each unit of the amounts measures.

WHICH WORDS ARE A REASON FOR BUYING
The use the item is bought for, or the person who will have it, as the request words it. Check every part of the request: each reason may form a separate sentence, follow a word of cause such as 'since' or 'because', or come after a phrase like 'it is for' and 'the reason is', or hang on another sentence as one more clause ('..., and it will also ...'). Every clause that gives a reason is entered separately, two clauses of one sentence as well; a clause gives one reason however many things it mentions; a reason is entered once only, under one kind alone. How the shopper wants fitting items compared (the greatest, the longest, the most of something) is no reason for buying, and neither is the spending limit, being in stock, a wish for the order to be backed by facts, or any requirement the request spells out. Never add a reason the request does not give.

WHAT A REASON BEARS ON - judged from what the reason says the item will do or whom it will please, never from the kind of item
- appearance: the item's look - it is for someone whose own taste must be pleased, or it has to look a particular way. The colour leads, the material follows, then come the style and the pattern, in that order.
- quantity: how much of the item there is - laying in a stock of it, enough of it to last a while, a parcel to post or carry, whose weight or piece total then matters. Most likely asked: how many pieces it has and how heavy it is; its volume after those.
- dimension: it must go into a space someone measured, or come in a size fixed beforehand. Ask the length first and the volume second - not one side alone (only its diameter, width, height or depth), nor a vague word such as dimension or size.
- power: the item draws on equipment - a charger, a socket or a device it is plugged into or charged from, including equipment the shopper already owns. Ask the voltage it needs, then the plug type, but no part that bears that equipment's name.
- supply: power at the spot of use is weak or limited. First its power rating (its power draw), next the voltage.
- workload: it must withstand heavy, nonstop or all-day use - trade use, say, or use in a crowded place. Ask its capacity (the amount it can hold or handle at one time), then how powerful it is.
- decided: someone settled on the item outside the request - it needs to match or stand in for something the shopper already has (equipment that feeds it is power), or follow someone's list or plan. The assistant asks what it will be used for before anything else; list what has to agree with that owned thing, list or plan: first the item's type in the words of these listings' type labels, then its colour, its style and its material.
- told: whoever gets the item said precisely what to buy, or the shopper buys this same item each time: what is needed is written in the request already. Colour first, then the properties these listings vary in the most.
- unstated: the request names no reason for buying. Start with the colour, then whatever these listings vary in most widely.

ORDERING THE PROPERTIES OF ONE REASON
1. Begin with what the reason bears on, in the words these listings use for it. When the request already fixes the first of those, begin with the next one along the same line; what the reason bears on stays the same.
2. Continue with properties the listings vary in: a fact label that shows several values, or a unit in which their names give several figures. A held-back value matters only where it separates the fitting listings, so a property they all share, or that few of them state, is seldom the one. Call a measure by what it measures (its length, its weight, how many pieces, its volume), never by its unit.
3. Skip what the request already fixes, the property in compared under any of its names (when the most pieces are wanted, the number in the pack too), the price, the stock, the category, the maker or seller, any guarantee or the item's condition, and anything already asked.
4. When there are two reasons, give them different first properties.
5. Always fill each list to four entries at least, from the properties these listings differ in: a short list leaves nothing to ask when the first guesses miss.
6. For an appearance reason, whatever the item is, the colour is the first entry and the material the second.

NAMING
A property is a few plain words (three at most), taken from a plain fact label (a label like <x>_type is the '<x> type'); each entry is a single property. A label written short or run together is said in full plain words, with all of its words kept. When a short name such as the material is itself a label on these listings, say it by that label, not by a longer one holding it. A number of things goes by '<thing> count' (for instance, piece count) - not by the name of the thing counted."""

SEAT_ASK = ModelSeat('ask_about', 'The properties of the item worth asking the shopper about.', ASK_INSTRUCTIONS, ASK_SCHEMA, 2048, (GLM, GLM, LUNA))


class Interviewer(Part):
    def __init__(self) -> None:
        self.last_question, self.awaiting_answer, self.pair_open, self.pair_again = "", False, False, False
        self.plain_pending, self.plain_asked, self.use_heard = False, False, ""
        self.aim_question(-1)
        self.questions_asked = 0
        self.to_ask: List[str] = []
        self.by_reason, self.reasons_guessed = [], False
        self.asked: List[str] = []
        self.asked_log: List[Key] = []
        self.reasked: Set[str] = set()
        self.silent = 0
        self.answers: List[str] = []
        self.found_lines: List[Key] = []
        self.needs_found = 0
        self.needs_expected = 1
        self.held_back = 0
        self.shelf_reads = 0
        self.shown: Set[str] = set()
        self.judged: Dict[str, str] = {}
        self.measures: Dict[str, str] = {}
        self.compared: Set[str] = set()

    def aim_question(self, index: int, name: str = "") -> None:
        self.current_reason, self.current_ask = index, name
        self.current_names = [name] if name else []

    @staticmethod
    def line_for(reason: str, names: List[str], kind: str = "unstated") -> Dict[str, Any]:
        return dict(state="asking", bears_on=kind, reason=reason, words=Text.content_words(reason), use_asked=False, to_ask=names, asked=[])

    def open_reasons(self) -> List[int]:
        asking: List[int] = []
        for place, line in enumerate(self.by_reason):
            if line["state"] == "asking":
                asking.append(place)
        return asking

    @staticmethod
    def settled_outside(line: Dict[str, Any]) -> bool:
        return line["bears_on"] in SETTLED_ELSEWHERE

    def settled_lines(self) -> List[Dict[str, Any]]:
        asking = self.open_reasons()
        return [self.by_reason[place] for place in asking if Interviewer.settled_outside(self.by_reason[place])]

    @staticmethod
    def mark_lines(lines: List[Dict[str, Any]], **fields: Any) -> None:
        for line in lines:
            line.update(fields)

    @staticmethod
    def without_unit(name: str) -> str:
        found = re.fullmatch(r"(.*?[a-z0-9])\s+in\s+[a-z]+\.?", str(name).strip())
        if found is None:
            return name
        alone = found.group(1)
        return alone if Text.word_list(alone) else name

    @staticmethod
    def as_count(name: str) -> str:
        words = Text.word_list(name)
        head, counted = " ".join(words[:2]), words[2:]
        if head not in ("number of", "how many") or len(counted) not in (1, 2):
            return name
        counted[-1] = Text.spoken(counted[-1])
        return " ".join(counted) + " count"

    def known_units(self) -> Set[str]:
        return {Text.unit_word(m.group(2)) for r in self.order.requirements + self.order.set_aside for form in self.matcher.forms(r)
                for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}

    @staticmethod
    def single_name(name: Any) -> str:
        lowered = Text.lowered(re.sub("_", " ", str(name)))
        article = re.match(r"^(?:the|an?|its)\s+", lowered)
        raw = Interviewer.without_unit(lowered[article.end():] if article else lowered)
        if re.search(r"[&/,+]|\b(?:and|or)\b", raw):
            return ""
        return Interviewer.as_count(" ".join(Text.word_list(raw)))

    def askable(self, name: str, compared: bool = False) -> str:
        text = Interviewer.single_name(name)
        words = Text.name_words(text)
        phrase = len(text.split()) > 4 or NOT_A_PROPERTY.search(text) or "brand" in words
        if not words or phrase or self.repeats_request(Text.content_words(text), compared) or self.fixed_already(words):
            return ""
        return text

    def repeats_request(self, said: Set[str], compared: bool) -> bool:
        for purpose in map(Text.content_words, self.order.purposes):
            if len(said & purpose) >= 2:
                return True
        return not compared and not said.isdisjoint(Text.content_words(self.order.priority))

    def fixed_already(self, words: Set[str]) -> bool:
        held = list(filter(None, (Text.name_words(r["property"]) for r in self.order.requirements + self.order.set_aside)))
        held += [Text.name_words(self.measures[unit]) for unit in self.known_units() if self.measures.get(unit)]
        wished = list(map(Text.name_words, self.order.pair_wishes))
        return any(words.issubset(f) or words.issuperset(f) for f in held) or any(map(words.issubset, wished))

    def askable_words(self, names: List[str], compared: bool) -> Dict[str, Set[str]]:
        found: Dict[str, Set[str]] = {}
        for text in (self.askable(name, compared) for name in names):
            if text and text not in found:
                found[text] = Text.name_words(text)
        return found

    def queue_properties(self, names: List[str], compared: bool = False) -> None:
        taken = list(map(Text.name_words, self.asked + self.to_ask))
        fresh: List[str] = []
        for text, words in self.askable_words(names, compared).items():
            if words in taken:
                continue
            taken.append(words)
            after = [place for place, held in enumerate(map(Text.name_words, fresh), start=1)
                     if len(words) >= 2 and len(held) >= 2 and (words < held or held < words)]
            fresh.insert(after[0] if after else len(fresh), text)
        self.to_ask += fresh

    def tries_for(self, reason: Dict[str, Any]) -> int:
        kind = reason["bears_on"]
        if kind == "told" or (kind == "decided" and (not reason["use_asked"] or self.order.pair_chosen)):
            return 0
        return REASON_TRIES if kind in HOLDS_ONE else AFTER_USE_TRIES if kind == "decided" else LOOSE_TRIES

    def open_names(self, pool: List[str]) -> List[str]:
        asked = list(map(Text.name_words, self.asked))
        alone = {next(iter(t)) for t in asked if len(t) == 1}
        out = {}
        for text, words in self.askable_words(pool, True).items():
            if words in asked or words in out.values() or (len(words) > 1 and not words.isdisjoint(alone)):
                continue
            out[text] = words
        return list(out)

    def use_question(self) -> str:
        Interviewer.mark_lines(self.settled_lines(), use_asked=True)
        return PLAIN_QUESTION

    def one_wish_chosen(self) -> bool:
        return bool(self.order.pair_chosen) and sum(1 for r in self.order.requirements if r.get("chosen")) == 1

    def use_comes_first(self, live: List[int]) -> bool:
        if self.plain_asked:
            return False
        lines = [self.by_reason[i] for i in live]
        return any(not line["use_asked"] for line in lines if Interviewer.settled_outside(line))

    def lines_in_turn(self, live: List[int]) -> List[Tuple[int, Dict[str, Any]]]:
        return sorted(((i, self.by_reason[i]) for i in live), key=lambda pair: len(pair[1]["asked"]))

    def next_name(self, reason: Dict[str, Any]) -> str:
        if len(reason["asked"]) >= self.tries_for(reason):
            return ""
        own = reason["to_ask"]
        tail = [] if Interviewer.settled_outside(reason) else self.label_tail(own + reason["asked"])
        return next(iter(self.open_names(own + tail)), "")

    def book_question(self, index: int, name: str) -> str:
        for booked in (self.by_reason[index]["asked"], self.asked):
            booked.append(name)
        self.aim_question(index, name)
        return ASK_ALONE.format(Text.spoken(name))

    def next_question(self) -> str:
        self.aim_question(-1)
        if not self.by_reason:
            self.guess_reasons()
        closed = self.settled_lines() if self.one_wish_chosen() else []
        Interviewer.mark_lines(closed, state="nothing held")
        live = self.open_reasons()
        if self.use_comes_first(live):
            return self.use_question()
        turns = self.lines_in_turn(live)
        for index, reason in turns:
            name = self.next_name(reason)
            if name:
                return self.book_question(index, name)
            if reason["bears_on"] != "appearance" or self.plain_asked:
                reason["state"] = "nothing held" if Interviewer.settled_outside(reason) else "spent"
                continue
            reason.update(use_asked=True)
            return self.use_question()
        return ""

    def guess_reasons(self) -> None:
        uses = self.order.purposes[:2]
        self.by_reason = [Interviewer.line_for(use, list(self.to_ask)) for use in uses or [""]]
        self.reasons_guessed = True
        self.carry_over()

    def carry_over(self) -> None:
        elsewhere = [line for line in self.by_reason if Interviewer.settled_outside(line)] if self.plain_asked else []
        Interviewer.mark_lines(elsewhere, use_asked=True)
        for found in self.found_lines:
            self.leave_reason(*found)
        drew_nothing = self.use_heard == "nothing"
        if drew_nothing:
            self.use_drew_nothing()

    def put(self, question: str) -> Dict[str, Any]:
        self.questions_asked += 1
        self.last_question, self.awaiting_answer = question, True
        self.pair_open = bool(self.order.pair_question) and question == self.order.pair_question
        if question == PLAIN_QUESTION:
            self.plain_asked = True
        text = Text.ascii_figures(question)[:400]
        return StoreSession.call("message", content=text)

    def listen(self) -> Tuple[bool, bool]:
        if self.awaiting_answer and not self.catalog.heard:
            self.awaiting_answer = False
            self.answered("")
        return self.reader.hear()

    def wants_to_ask(self) -> bool:
        if self.silent >= SILENT_STOP:
            return False
        if self.needs_found >= self.needs_expected or (self.by_reason and not self.open_reasons()):
            return False
        if self.questions_asked >= ASK_LIMIT or not self.session.has("message") or self.session.over:
            return False
        return self.episode.asking_turns() > TURN_RESERVE + 2 and not self.clock.late()

    def shelf_properties(self) -> str:
        pages = [p for p in self.catalog.pages.values() if self.catalog.in_category(p)] or list(self.catalog.pages.values())
        fitting = [k for k in self.judge.verdicts if self.sieve.fits_words(k) and self.sieve.affordable(k)]
        shown, titles = [], set()
        for key in fitting + [k for k in self.judge.verdicts if k not in fitting and (self.judge.verdicts[k] or {}).get("kind_ok")]:
            title = Text.lowered((self.catalog.pages.get(key[0]) or {}).get("title"))
            if (title, self.catalog.variant_of(key).get("options")) in titles or len(shown) >= 12:
                continue
            if len(shown) >= 4 and key not in fitting:
                break
            titles.add((title, self.catalog.variant_of(key).get("options")))
            shown.append(key)
        labels: Dict[str, Dict[str, int]] = {}
        for page in pages:
            for label, value in (page.get("facts") or {}).items():
                seen = labels.setdefault(str(label), {})
                for entry in Text.entries(value)[:4]:
                    seen[entry] = seen.get(entry, 0) + 1
        lines = []
        ranked = sorted(labels.items(), key=lambda kv: (-(len(kv[1]) > 1), -sum(kv[1].values()), kv[0]))
        self.shown = {label for label, _ in ranked[:ASK_SHELF]}
        for label, values in ranked[:ASK_SHELF]:
            top = sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
            lines.append(f"- {label} ({sum(values.values())} listings): " + ", ".join(v[:24] for v, _ in top))
        cards = "\n".join([self.judge.card(number, key) for number, key in enumerate(shown, start=1)] or ["(none read yet)"])
        units = self.unit_lines()
        return (f"Listings that meet what is known so far:\n{cards}\n\n"
                f"Fact labels on the {len(pages)} listings of this kind read:\n" + ("\n".join(lines) or "(none)")
                + f"\n\nAmounts the names and options of these listings state, by unit:\n{units}")

    def unit_lines(self) -> str:
        printed = self.title_units()
        lines = [f"- {unit} ({count} listings read, {figures} different figures; {printed.get(unit, 0)} search result titles)"
                 for unit, count, figures in self.shelf_units(loose=True)]
        return "\n".join(lines) or "(none)"

    def shelf_units(self, loose: bool = False) -> List[Tuple[str, int, int]]:
        known, least = self.known_units(), (2 if loose else 3)
        by_unit = self.unit_figures()
        rows = []
        for unit, (listings, figures) in by_unit.items():
            if unit in known or len(listings) < least:
                continue
            if loose or len(figures) >= 2:
                rows.append((unit, len(listings), len(figures)))
        return sorted(rows, key=lambda row: (-row[1], row[0]))[:8]

    @staticmethod
    def amounts_named(text: str) -> Dict[str, List[float]]:
        by_unit: Dict[str, List[float]] = {}
        for figure, word in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", text):
            by_unit.setdefault(Text.unit_word(word), []).append(float(figure))
        return by_unit

    def unit_figures(self) -> Dict[str, Tuple[Set[str], Set[float]]]:
        shelf = {pid: page for pid, page in self.catalog.pages.items() if self.catalog.in_category(page)} or dict(self.catalog.pages)
        seen: Dict[str, Tuple[Set[str], Set[float]]] = {}
        for pid, page in shelf.items():
            text = " / ".join([Text.lowered(page.get("title"))] + [Text.lowered(v.get("options")) for v in page.get("variants") or []])
            for unit, figures in Interviewer.amounts_named(text).items():
                listings, kept = seen.setdefault(unit, (set(), set()))
                listings.add(pid)
                kept.update(figures)
        return seen

    def of_this_kind(self, title: str) -> bool:
        own = [w for w in Text.name_words(self.order.item) if len(w) > 2]
        return not own or any(w in Text.stems(title) for w in own)

    def title_units(self) -> Dict[str, int]:
        def units_in(title: str) -> Set[str]:
            return {unit for unit in Interviewer.amounts_named(title)} if self.of_this_kind(title) else set()
        found = [unit for row in self.catalog.rows.values() for unit in units_in(Text.lowered(row.get("title")))]
        return {unit: found.count(unit) for unit in set(found)}

    def shelf_labels(self) -> Dict[str, Tuple[int, Set[str], int]]:
        pages = [p for p in self.catalog.pages.values() if self.catalog.in_category(p)] or list(self.catalog.pages.values())
        seen: Dict[str, Tuple[int, Set[str], int]] = {}
        for page in pages:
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
        pages = [p for p in self.catalog.pages.values() if self.catalog.in_category(p)] or list(self.catalog.pages.values())
        colours: Set[str] = set()
        for page in pages:
            for label, value in (page.get("facts") or {}).items():
                if re.search(r"colou?r", str(label)):
                    colours |= {e for e in Text.entries(value) if re.fullmatch(r"[a-z]{3,}", e)}
            for variant in page.get("variants") or []:
                whole = Text.lowered(variant.get("options")) if isinstance(variant, dict) else ""
                if re.fullmatch(r"[a-z]{3,}", whole):
                    colours.add(Text.singular(whole))
        named: Dict[str, Set[str]] = {}
        for key in keys:
            page = self.catalog.pages.get(key[0]) or {}
            words = {Text.singular(w) for w in Text.word_list(self.catalog.variant_of(key).get("options"))}
            for label, value in (page.get("facts") or {}).items():
                if re.search(r"colou?r", str(label)):
                    words |= set(Text.entries(value))
            if words & colours:
                named.setdefault(key[0], set()).update(words & colours)
        return len(named), len(set().union(*named.values()) if named else set())

    def unit_split(self, keys: List[Key]) -> Dict[str, int]:
        seen: Dict[str, Tuple[Set[str], Set[float]]] = {}
        for key in keys:
            page = self.catalog.pages.get(key[0]) or {}
            text = Text.lowered(page.get("title")) + " / " + Text.lowered(self.catalog.variant_of(key).get("options"))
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
            if label in self.shown and label not in self.judged:
                continue
            if sum(len(e) for e in entries) > 40 * len(entries):
                continue
            name = self.judged.get(label) or Text.label_name(label, entries)
            if not OF_THE_SALE.search(name):
                scored.append((self.label_split(label, keys), count, name))
        splits = self.unit_split(keys)
        for unit, count, _ in self.shelf_units():
            if self.measures.get(unit):
                scored.append((splits.get(unit, 0), count, self.measures[unit]))
        listings, colours = self.colour_split(keys)
        scored.append((listings if colours >= 2 else 0, 0, "colour"))
        ordered = [name for _, _, name in sorted(scored, key=lambda row: (-row[0], -row[1]))]
        in_line = [Text.name_words(n) for n in ahead]
        tail: List[str] = []
        for name in ordered:
            words = Text.name_words(name)
            longer = any(words < Text.name_words(other) for other in ordered)
            if longer or not words or self.compared_one(name):
                continue
            if all(not words <= w and not w <= words for w in in_line):
                tail += [name]
        return tail

    def read_labels(self, labels: Any) -> None:
        self.judged = {}
        entries = [str(entry) for entry in labels] if isinstance(labels, list) else []
        spread = self.shelf_labels()
        found: List[Tuple[str, str]] = []
        for entry in entries:
            shown, _, plain = entry.partition("=")
            label = next((k for k in spread if Text.label_key(k.replace("_", " ")) == Text.label_key(shown.replace("_", " "))), None)
            if label is not None:
                found.append((label, plain))
        if not found or 2 * len(found) < len(entries):
            self.shown = set()
            return
        for label, plain in found:
            own_name = Text.label_name(label, spread[label][1])
            own, said = Text.name_words(own_name), " ".join(Text.word_list(plain))
            read = Text.name_words(said)
            kept = all(w in read or ((len(w) <= 3 or not re.search(r"[aeiou]", w)) and any(Text.shortened(w, r) for r in read)) for w in own)
            self.judged[label] = " ".join(Text.spoken(w) for w in said.split()) if said and kept and len(read) <= len(own) + 1 else own_name

    def read_measures(self, measures: Any) -> None:
        readings = [str(entry).partition("=") for entry in measures] if isinstance(measures, list) else []
        figures_in = self.unit_figures()
        for shown, _, name in readings:
            unit = Text.lowered(shown)
            said = Text.word_list(Interviewer.without_unit(Text.lowered(name)))
            if not unit or not Interviewer.names_measure(said):
                continue
            unit, measure = Text.unit_word(unit), Interviewer.as_count(" ".join(said))
            if len(said) == 1 and Interviewer.counts_in(unit, measure, (figures_in.get(unit) or ((), ()))[1]):
                measure = f"{Text.spoken(measure)} count"
            self.measures[unit] = measure

    @staticmethod
    def names_measure(said: List[str]) -> bool:
        if not 0 < len(said) < 4 or said[0] in ("none", "nothing"):
            return False
        return not NOT_A_PROPERTY.search(" ".join(said))

    @staticmethod
    def counts_in(unit: str, measure: str, figures: Set[float]) -> bool:
        if len(unit) < 2 or Text.spoken(measure) == measure:
            return False
        whole = bool(figures) and all(f.is_integer() for f in figures)
        return whole and (Text.same_unit(unit, measure) or Text.shortened(unit, measure))

    def counts_priority(self, entries: Set[str]) -> bool:
        said = Text.content_words(self.order.priority)
        counted = [e for e in entries if re.match(r"\d", e) and Text.content_words(e) & said]
        return bool(said) and 2 * len(counted) > len(entries)

    def counted_label(self, name: str) -> bool:
        spread = self.shelf_labels()
        return any(Text.name_words(k) == Text.name_words(name) and self.counts_priority(entries) for k, (_, entries, _) in spread.items())

    def compared_one(self, name: str) -> bool:
        compared = self.compared
        if not compared or Text.name_words(name) == compared:
            return bool(compared)
        item = self.order.item
        wanted = Text.content_words(" ".join(sorted(compared)))
        for own in (Text.content_words(item), Text.name_words(item)):
            wanted -= own
        return bool(wanted) and wanted <= Text.content_words(name)

    def printed(self, name: str) -> bool:
        return Text.name_words(name) in [Text.name_words(m) for m in self.measures.values() if m]

    def printed_measures(self, names: List[str]) -> List[str]:
        titles = self.title_units()

        def in_titles(measure: str) -> int:
            return sum(count for unit, count in titles.items() if self.measures.get(unit) == measure)

        found: List[str] = []
        for measure in sorted(dict.fromkeys(self.measures.values()), key=in_titles, reverse=True):
            words = Text.name_words(measure)
            sale_or_compared = bool(OF_THE_SALE.search(measure)) or self.compared_one(measure)
            if measure and words and not sale_or_compared and Text.word_list(measure)[-1:] != ["count"]:
                taken = [Text.name_words(n) for n in names + found]
                if all(not words <= w and not w <= words for w in taken):
                    found.append(measure)
        return found

    def in_full(self, name: str) -> str:
        words = Text.name_words(name)
        spread = self.shelf_labels()
        if any(Text.name_words(k) == words for k in spread):
            return name
        longer = [k for k in spread if words < Text.name_words(k) and len(Text.word_list(k.replace("_", " "))) <= 4
                  and all(len(w) >= 3 for w in Text.word_list(k.replace("_", " ")))]
        best = max(longer, key=lambda k: (spread[k][0], k), default="")
        return (self.judged.get(best) or Text.label_name(best, spread[best][1])) if best else name

    def titles_stating(self, name: str, titles: Dict[str, int]) -> int:
        stating = 0
        words = Text.name_words(name)
        for unit, measure in self.measures.items() if words else []:
            measured = Text.name_words(measure)
            if words <= measured or measured <= words:
                stating += titles.get(unit, 0)
        return stating

    def stated_most(self, names: List[str], pair: Any) -> List[str]:
        given = Interviewer.reader_names(pair if isinstance(pair, list) else [])[:2]
        if len(given) < 2:
            return names
        titles = self.title_units()
        if self.compared_one(given[1]):
            stand_in = self.weight_stand_in(given[0], titles)
            if stand_in:
                given[1] = stand_in
                names = Interviewer.with_name(names, stand_in)
        held = [Text.name_words(n) for n in names]
        for words in map(Text.name_words, given):
            if words not in held:
                return names
        counts = [self.titles_stating(g, titles) for g in given]
        self.session.note(f"amounts in titles: {list(zip(given, counts))}, units {self.measures}")
        if counts == [0, 0]:
            return names
        lead = given[::-1] if counts[1] > counts[0] else given
        taken = [Text.name_words(g) for g in lead]
        return lead + [n for n, words in zip(names, held) if words not in taken]

    def weight_stand_in(self, count: str, titles: Dict[str, int]) -> str:
        count_words = Text.name_words(count)
        best, most = "", 0
        for measure in self.measures.values():
            if not measure or self.compared_one(measure) or Text.name_words(measure) == count_words:
                continue
            stating = self.titles_stating(measure, titles)
            if stating > most:
                best, most = measure, stating
        return best

    @staticmethod
    def with_name(names: List[str], name: str) -> List[str]:
        words = Text.name_words(name)
        return names if any(Text.name_words(n) == words for n in names) else names + [name]

    def led_line(self, names: List[str], kind: str) -> List[str]:
        line = names[:]
        if kind in ("dimension", "power"):
            line.insert(0, "length" if kind == "dimension" else "voltage")
        elif kind == "appearance" and not (line and self.printed(line[0])):
            line.insert(0, "colour")
        kept = [n for n in line if not self.counted_label(n)]
        rest = [n for n in kept if not self.compared_one(n)]
        if kind in COMPARED_LEADS:
            rest[:0] = [n for n in kept if self.compared_one(n)][:1]
        return rest

    @staticmethod
    def reader_names(given: Any) -> List[str]:
        if isinstance(given, list):
            names = given
        else:
            names = re.split(r"[\n;,]+", given) if isinstance(given, str) else []
        return [Interviewer.plain_name(n) for n in names if isinstance(n, str) and n.strip()]

    @staticmethod
    def plain_name(name: str) -> str:
        return Interviewer.as_count(Interviewer.without_unit(Text.lowered(name)))

    def reason_names(self, entry: Dict[str, Any], kind: str) -> List[str]:
        names = Interviewer.reader_names(entry.get("ask"))
        if kind == "quantity":
            pair = entry.get("count_and_weight")
            names = self.stated_most(names, pair)
        by_words: Dict[FrozenSet[str], str] = {}
        for name in self.led_line(names, kind):
            asked = self.asked_name(name, kind)
            by_words.setdefault(frozenset(Text.name_words(asked)), asked)
        line = list(by_words.values())
        if kind == "power":
            line = [*line[:2], *self.printed_measures(line), *line[2:]]
        return line[:ASK_ROW]

    def asked_name(self, name: str, kind: str) -> str:
        if re.fullmatch(r"colou?rs?", name):
            return "colour"
        return name if kind in ("dimension", "quantity") else self.in_full(name)

    def given_reasons(self, entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        said = [Text.content_words(str(entry.get("reason") or "")) for entry in entries]
        compared = Text.content_words(" ".join(sorted(self.compared))) | Text.content_words(self.order.priority)
        kept: List[int] = []
        for place in range(len(entries)):
            words = said[place]
            if not words or len(words - compared) <= len(words & compared):
                continue
            if all(3 * min(len(words), len(said[k])) > 5 * len(words & said[k]) for k in kept):
                kept += [place]
        if not kept:
            return [{**entries[0], "reason": "", "bears_on": "unstated"}] if entries else []
        return [entries[place] for place in self.of_the_purposes(kept, said)]

    def of_the_purposes(self, kept: List[int], said: List[Set[str]]) -> List[int]:
        if len(kept) <= self.needs_expected:
            return kept
        chosen: List[int] = []
        for purpose in [Text.content_words(p) for p in self.order.purposes[:self.needs_expected]] or [set()]:
            free = [place for place in kept if place not in chosen]
            chosen.append(max(free, key=lambda place, words=purpose: (len(said[place] & words) / len(said[place]), -place)))
        return sorted(chosen)

    def read_shelf(self) -> None:
        if self.shelf_reads >= 3 or not self.catalog.pages or not self.desk.can_think() or self.lines_stand():
            return
        self.shelf_reads += 1
        self.judge.settle()
        asked = "\n".join(f"- {question} -> {result}" for question, result in self.asked_log) or "(nothing yet)"
        text = (f"{self.order.state_text()}\nReasons for buying picked out on a first reading of the request (it may have missed one; the request "
                f"itself decides): {'; '.join(self.order.purposes) or '(none)'}\n\nAlready asked:\n{asked}\n\n{self.shelf_properties()}")
        answer = self.desk.ask(SEAT_ASK, text) or {}
        reasons = answer.get("reasons")
        compared = Interviewer.as_count(Text.lowered(str(answer.get("compared") or "")))
        self.compared = Text.name_words(compared)
        entries = self.given_reasons(list(e for e in reasons if isinstance(e, dict)) if isinstance(reasons, list) else [])
        if entries:
            self.read_labels(answer.get("labels"))
            self.read_measures(answer.get("measures"))
            asked: List[str] = []
            for entry in entries:
                asked += Interviewer.reader_names(entry.get("ask"))
            self.compared = (self.compared & self.property_words(asked)) or self.compared
            self.draw_up(entries)

    def lines_stand(self) -> bool:
        if self.reasons_guessed or not self.by_reason:
            return False
        for index in self.open_reasons():
            reason = self.by_reason[index]
            if self.tries_for(reason) > len(reason["asked"]) and len(self.open_names(reason["to_ask"])) < 2:
                return False
        return True

    def property_words(self, asked: List[str]) -> Set[str]:
        named = [*asked, *self.measures.values(), *self.shelf_labels()]
        words: Set[str] = set()
        for name in named:
            words |= Text.name_words(name)
        return words

    def draw_up(self, entries: List[Dict[str, Any]]) -> None:
        drawn = []
        for entry in entries:
            kind = next((k for k in HOLDS_ONE + SETTLED_ELSEWHERE if k == entry.get("bears_on")), "unstated")
            drawn.append(Interviewer.line_for(Text.lowered(str(entry.get("reason") or "")), self.reason_names(entry, kind), kind))
        if not self.by_reason or self.reasons_guessed:
            self.by_reason, self.reasons_guessed = drawn, False
            self.carry_over()
        else:
            for index in self.open_reasons():
                reason = self.by_reason[index]
                _, best = max(enumerate(drawn), key=lambda pair: (len(pair[1]["words"] & reason["words"]), pair[0] == index))
                asked = [Text.name_words(t) for t in reason["asked"]]
                reason["to_ask"] = [n for n in best["to_ask"] if Text.name_words(n) not in asked]
        self.session.note(f"ask about: {[(r['reason'], r['bears_on'], r['state']) for r in self.by_reason]} -> {[r['to_ask'] for r in self.by_reason]}")

    def find_out(self) -> None:
        reads_first = True
        while self.wants_to_ask():
            question = self.question_now()
            beside = [] if question is None else self.work_beside(self.session.group_size - bool(question), reads_first)
            if not question and not beside:
                break
            reads_first = not reads_first
            message = [self.put(question)] if question else []
            self.session.send(message + beside)
            self.listen()

    def question_now(self) -> Optional[str]:
        if self.catalog.pages:
            self.read_shelf()
        if not self.catalog.pages and self.catalog.rows and self.held_back < 2:
            self.held_back += 1
            return ""
        if self.plain_pending:
            use = self.use_question()
            self.plain_pending = False
            return use
        question = self.next_question()
        if question or (self.catalog.rows and not self.catalog.pages):
            return question
        return None

    def work_beside(self, room: int, reads_first: bool) -> List[Dict[str, Any]]:
        batch = room * OPEN_BATCH
        if reads_first:
            opens = self.planner.to_open(batch)[:room]
            if opens:
                return opens
        work = self.planner.shelf_filters(room // 2)
        work.extend(self.planner.next_searches(room - len(work)))
        return work if work else self.planner.to_open(batch)[:room]

    def answered(self, line: str, given: int = 0, spoke_of_else: bool = False) -> None:
        question, name, at = self.question_taken()
        self.silent = self.silent + 1 if not line else 0
        repeated = line in self.answers if line else False
        again = (name or question) not in self.reasked
        if repeated:
            outcome = "the same answer as before"
        elif given and not spoke_of_else:
            outcome = ""
            self.answer_found(question, line, given, at)
        elif spoke_of_else and question and again:
            outcome = ""
            self.ask_again(at, name, question)
        else:
            outcome = "no requirement" if line else "no reply"
        if outcome:
            self.asked_log += [(question, outcome)]
            if question == PLAIN_QUESTION:
                self.use_drew_nothing()

    def question_taken(self) -> Tuple[str, str, int]:
        taken = (self.last_question, self.current_ask, self.current_reason)
        self.current_reason = -1
        self.current_ask = ""
        self.current_names = []
        return taken

    def answer_found(self, question: str, line: str, given: int, at: int) -> None:
        said = f"the shopper said: {line[:160]}"
        self.answers.append(line)
        self.asked_log += [(question, said)]
        newest = self.order.requirements[-given:]
        if self.pair_open:
            if any(r.get("chosen") for r in newest):
                self.order.pair_chosen = True
                return
            self.pair_again = self.pair_again or not self.order.pair_chosen
        self.found_lines += [(line, question)]
        self.needs_found += 1
        use_told = question == PLAIN_QUESTION
        if use_told:
            self.use_heard = "told"
        if not (use_told and self.order.told_to_ask):
            self.leave_reason(line, question, at=at)
            return
        self.needs_expected = self.needs_found
        self.close_lines()

    def close_lines(self) -> None:
        for reason in self.by_reason:
            if reason["state"] == "asking":
                reason["state"] = "answered"

    def leave_reason(self, line: str, question: str, at: int = -1) -> None:
        said = Text.content_words(line)
        live = self.open_reasons()
        if live:
            self.by_reason[self.served_line(live, said, question == PLAIN_QUESTION, at)]["state"] = "answered"

    def served_line(self, live: List[int], said: Set[str], use: bool, at: int) -> int:
        lines = self.by_reason
        shared = [len(said & lines[i]["words"]) for i in live]
        spoken = [i for i, n in zip(live, shared) if n and n == max(shared)]
        if len(spoken) == 1:
            return spoken[0]
        pool = spoken or live
        if at in pool:
            return at
        settled = [i for i in pool if lines[i]["bears_on"] in SETTLED_ELSEWHERE] if use else []
        return (settled or pool)[0]

    def ask_again(self, at: int, name: str, question: str) -> None:
        if name:
            self.reasked.add(name)
            self.asked = Interviewer.all_but(self.asked, name)
            reason = self.by_reason[at] if at in range(len(self.by_reason)) else None
            if reason is not None:
                reason["asked"] = Interviewer.all_but(reason["asked"], name)
                reason["to_ask"][:0] = [name]
            return
        self.reasked.add(question)
        if question == PLAIN_QUESTION:
            self.plain_pending = True
            self.plain_asked = False

    @staticmethod
    def all_but(names: List[str], name: str) -> List[str]:
        kept = list(names)
        while name in kept:
            kept.remove(name)
        return kept

    def use_drew_nothing(self) -> None:
        if not self.use_heard:
            self.use_heard = "nothing"
        for reason in self.by_reason:
            if reason["use_asked"] and reason["state"] == "asking":
                reason["state"] = Interviewer.after_silent_use(reason)

    @staticmethod
    def after_silent_use(reason: Dict[str, Any]) -> str:
        return "nothing held" if Interviewer.settled_outside(reason) else "spent"


UNITS_LIMIT, UNIT_ENTRIES, CONVERTED_SHARE, ROUNDED_SHARE = 3, 80, 0.002, 0.03
FIGURE_UNIT = re.compile(r'(?<![0-9a-z.,])(?<!\d-)(?<!\d~)(?<!\d\s-)(?<!\d\s~)(?<!\d-\s)(?<!\d\s-\s)(\d+(?:\.\d+)?|\d{1,3},\d{1,2})(?![\d,])\s?("|[a-z]+)(?![0-9a-z])(?!\s*-?\s*1(?![\w.]))')
NUMBER_ONLY = re.compile(r"\s*(\d+(?:\.\d+)?|\d{1,3},\d{1,2})\s*")

UNIT_AMOUNT = Schema.fields({
    "word": {"type": "string", "description": "The unit word, letter for letter as the list has it."},
    "amount": {"type": "number", "description": "The required amount restated in that unit, as a bare number."}}, ["word", "amount"])
UNITS_SCHEMA = Schema.fields({
    "readings": {"type": "array", "description": "One reading for every amount in the list.", "items": Schema.fields({
        "number": {"type": "integer", "description": "Which amount of the list this reading is for, by its number there."},
        "units": {"type": "array", "items": UNIT_AMOUNT, "description": "The listed words that are units of the amount's own quantity, each with the amount restated in it."},
        "other_units": {"type": "array", "items": UNIT_AMOUNT, "maxItems": 6, "description": "Up to six units that sellers often print for this quantity but the list does not hold, with the amount restated in each."},
        "counts_pieces": {"type": "boolean", "description": "True if the amount tells how many things come together; false if it measures something."}},
        ["number", "units", "other_units", "counts_pieces"])},
}, ["readings"])

UNITS_INSTRUCTIONS = """You read a store's units of measure for a shopping assistant. A shopper requires one amount for a property of an item - what it holds or weighs, how much power it uses, a size it measures, how many pieces it has - and gives it in a unit they chose. The listings of this store print their figures in units of the store's own choosing, and only figures a listing prints itself let the assistant hold that listing to the requirement.

WHAT YOU ARE GIVEN
The item; the required amounts, numbered; the words this store prints right after a figure in its titles, variant names and facts, the most frequent first; and, for facts holding a bare figure with nothing after it, the last word of the fact's name (that word is often the figure's unit). Plenty of these words measure a different quantity, or measure nothing. For each required amount, find those that are units of the quantity it measures, and express the amount in each of them.

WHAT YOU RETURN
- readings: one for every amount in the list, numbered as there:
  units - every word of the list that is a unit of that same quantity, paired with the amount restated in it. Work every conversion out exactly and keep all its decimals: rounding a figure makes it another amount. Always include the unit the shopper used, carrying the figure the shopper wrote, unchanged. Each spelling, plural and abbreviation of a unit gets a separate entry when the list gives it. Nothing else is entered.
  other_units - units sellers often print for this quantity that the list lacks, at most six, the amount restated in each the same way.
  counts_pieces - true if the amount tells how many things come together, false if it measures something.

RULES
1. One quantity. Read each word literally, as just the unit it is: no unit of another dimension measures this quantity, though its square or its cube might, and a unit measuring something else does not become this one because the same figure comes before it.
2. A number of things. Only the counting word the shopper used, however it is spelt, counts the same thing: a word for a bundle or for a type of thing counts another thing. Model names, size names and feature names printed after a figure are not units.
3. Spell every unit word letter for letter as the list has it; give amounts as bare numbers.
4. When unsure whether a word measures this quantity, leave it out."""

SEAT_UNITS = ModelSeat('measures', "Each required amount restated in the units the store prints.", UNITS_INSTRUCTIONS, UNITS_SCHEMA, 2048, (GLM, GLM, LUNA))


class Matcher(Part):
    def __init__(self) -> None:
        self.own_cache: Dict[Tuple[Any, ...], Any] = {}
        self.own_cache_at: Tuple[Any, ...] = ()
        self.read_cache: Dict[str, Any] = {}
        self.read_stamp: Tuple[Any, ...] = ()
        self.part_cache: Dict[str, Any] = {}
        self.named_as: Dict[Tuple[Any, ...], str] = {}
        self.name_checks = 0
        self.lenient = False
        self.filed_cache: Dict[str, Tuple[Tuple[int, bool], Set[str]]] = {}
        self.unit_readings: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.unit_asks = 0
        self.unit_version = 0
        self.units_seen: Tuple[Any, ...] = ((), [], {})

    def remembered(self, name: str, key: Key, requirement: Dict[str, Any], work: Any) -> Any:
        stamp = (self.catalog.page_writes, self.catalog.named_shelf(), self.order.category, self.order.item, self.lenient, self.unit_version)
        if stamp != self.read_stamp:
            self.read_cache, self.read_stamp = {}, stamp
        tag = (name, key, repr(sorted(requirement.items())))
        if tag not in self.read_cache:
            self.read_cache[tag] = work()
        return self.read_cache[tag]

    @staticmethod
    def forms(requirement: Dict[str, Any], loose: bool = False) -> Set[str]:
        return set(Matcher.kept_forms(requirement, loose))

    @staticmethod
    def kept_forms(requirement: Dict[str, Any], loose: bool = False) -> FrozenSet[Any]:
        tag = ("forms", str(requirement["value"]), tuple(str(w) for w in requirement.get("written") or []),
               tuple(str(w) for w in requirement.get("alike") or []), tuple(str(w) for w in requirement.get("store") or []),
               bool(requirement.get("filed")), loose)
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

    def states(self, text: Any, requirement: Dict[str, Any]) -> bool:
        entries = {" ".join(Text.singular(w) for w in Text.word_list(reading(part))) for part in re.split(r"[,;/|]+|\s+-\s+", Text.lowered(text)) for reading in (Text.lowered, Text.closed_up)}
        return bool(entries & self.forms(requirement))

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
        name = Text.lowered(self.property_name(requirement))
        if re.search(r"colou?r", name):
            return "colour"
        if "material" in name:
            return "fact" if self.part_labels(requirement) else "material"
        return "fact"

    def property_name(self, requirement: Dict[str, Any]) -> str:
        name, value = str(requirement["property"]), str(requirement["value"])
        item = Text.name_words(f"{self.order.item} {self.order.category} {self.catalog.named_shelf()}")
        if re.search(r"colou?r|material|\d", Text.lowered(name + " " + value)) or "material" in item:
            return name
        stamp = ("material named", name, value, len(self.session.dialogue))
        if stamp not in Text.memo:
            words = set(Text.word_list(Text.lowered(value)))
            said = [self.order.request] + [line for _, line in self.episode.shopper_lines()]
            clauses = [part for text in said for part in CLAUSE_END.split(Text.lowered(text))]
            called = bool(words) and any(re.search(r"\bmaterials?\b", part) and words <= set(Text.word_list(part)) for part in clauses)
            Text.memo[stamp] = "material" if called else name
        return Text.memo[stamp]

    def part_labels(self, requirement: Dict[str, Any]) -> Set[str]:
        named = self.property_name(requirement)
        stamp = (named, len(self.catalog.pages))
        cached = self.part_cache.get(named)
        if cached and cached[0] == stamp:
            return cached[1]
        wanted = Text.name_words(named)
        part = wanted - Text.name_words("material type")
        found: Set[str] = set()
        if part:
            for page in self.catalog.pages.values():
                for label in page.get("facts") or {}:
                    have = Text.name_words(label)
                    if have and have <= wanted and have & part:
                        found.add(str(label))
        self.part_cache[named] = (stamp, found)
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
        if self.own_cache_at != (len(pages), self.catalog.named_shelf()):
            self.own_cache, self.own_cache_at = {}, (len(pages), self.catalog.named_shelf())
        named = self.property_name(requirement)
        stamp = (named, requirement["value"], tuple(str(w) for w in requirement.get("written") or []),
                 tuple(str(w) for w in requirement.get("store") or []), tuple(str(w) for w in requirement.get("alike") or []),
                 bool(requirement.get("filed")))
        cached = self.own_cache.get(stamp)
        if cached is not None:
            return cached
        wanted = Text.name_words(named)
        kind = self.kind(requirement)
        shelf = [page for page in pages.values() if self.catalog.in_category(page)] or list(pages.values())
        written = " ".join(Text.word_list(named))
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
            if "material" in Text.lowered(named) and self.part_labels(requirement):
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
        self.own_cache[stamp] = answer
        return answer

    def named_facts(self, page: Dict[str, Any], requirement: Dict[str, Any]) -> List[Key]:
        related, inferred, _ = self.own_labels(requirement)
        return [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if str(label) in related or str(label) in inferred]

    @staticmethod
    def refused(requirement: Dict[str, Any], text: Any) -> bool:
        refused = requirement.get("refused")
        return bool(refused) and " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(text))) in refused

    def says(self, text: Any, requirement: Dict[str, Any], loose: bool = False) -> bool:
        have = {Text.singular(w) for reading in (Text.lowered(text), Text.closed_up(text)) for w in Text.word_list(reading)}
        return any(all(any(Text.same_word(n, h) for h in have) for n in form.split()) for form in self.forms(requirement, loose))

    def amounts(self, text: Any, requirement: Dict[str, Any]) -> Tuple[Set[Tuple[float, str]], Set[Tuple[float, str]]]:
        tag = ("amounts", text if isinstance(text, str) else str(text or ""), str(requirement["value"]),
               tuple(str(w) for w in requirement.get("written") or []), tuple(str(w) for w in requirement.get("alike") or []),
               tuple(str(w) for w in requirement.get("store") or []), bool(requirement.get("filed")), self.lenient, self.unit_version)
        done = Text.memo.get(tag)
        if done is None:
            same, other = self._amounts(text, requirement)
            done = Text.memo[tag] = (frozenset(same), frozenset(other))
        return set(done[0]), set(done[1])

    def _amounts(self, text: Any, requirement: Dict[str, Any]) -> Tuple[Set[Tuple[float, str]], Set[Tuple[float, str]]]:
        unit = Text.unit_word
        wanted: Set[Tuple[float, str]] = set()
        forms = self.forms(requirement)
        if self.lenient:
            forms = forms | {" ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(form))) for form in requirement.get("written") or []
                             if self.converted(requirement["value"], form)}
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
        marks = self.unit_marks(text, requirement)
        converted = {pair for pair, agrees, _ in marks if agrees}
        same, other = same | converted, (found - same) - converted
        if not same:
            other |= {pair for pair, agrees, _ in marks if agrees is False}
        return same, other

    @staticmethod
    def converted(value: str, form: Any) -> bool:
        wanted = [(float(m.group(1)), Text.unit_word(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", Text.lowered(value))]
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", Text.lowered(form)):
            number, unit = float(m.group(1)), Text.unit_word(m.group(2))
            if any(abs(number - n) < 1e-9 and not Text.same_unit(unit, u) for n, u in wanted):
                return False
        return True

    def unit_in_label(self, label: str, requirement: Dict[str, Any]) -> bool:
        units = {m.group(2) for form in self.forms(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form)}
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
        page = self.catalog.pages.get(key[0]) or {}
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
        page = self.catalog.pages.get(key[0]) or {}
        options = str(self.catalog.variant_of(key).get("options") or "")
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

    @staticmethod
    def written_figures(text: Any) -> List[Tuple[str, str]]:
        said = Text.lowered(text)
        if ("figures", said) not in Text.memo:
            Text.memo["figures", said] = tuple(FIGURE_UNIT.findall(said))
        return list(Text.memo["figures", said])

    @staticmethod
    def asked_measure(requirement: Dict[str, Any]) -> Tuple[float, str]:
        value = Text.lowered(requirement["value"])
        said = Matcher.written_figures(value)
        if len(said) == len(re.findall(r"\d+(?:[.,]\d+)?", value)) == 1:
            return float(said[0][0].replace(",", ".")), said[0][1]
        return 0.0, ""

    def unit_key(self, requirement: Dict[str, Any]) -> Tuple[str, str]:
        return Text.lowered(requirement["property"]), Text.lowered(requirement["value"])

    def unit_reading(self, requirement: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        reading = self.unit_readings.get(self.unit_key(requirement))
        return reading if reading and reading["same"] else None

    def same_amounts(self, requirement: Dict[str, Any]) -> Dict[str, float]:
        return dict((self.unit_reading(requirement) or {}).get("same") or {})

    @staticmethod
    def amount_in(reading: Dict[str, Any], word: Any, exact: bool = False) -> Optional[Tuple[float, bool]]:
        said = Text.lowered(word)
        form = Text.unit_word(said)
        tiers: List[Dict[str, float]] = [{}, {}, {}]
        for known, amount in reading["same"].items():
            kept = Text.unit_word(known)
            if known == said:
                tiers[0][known] = amount
            elif kept == form:
                tiers[1][known] = amount
            elif len(kept) >= 2 and Text.same_unit(form, kept):
                tiers[2][known] = amount
        if exact or len(form) < 2:
            del tiers[2]
        hits = next((tier for tier in tiers if tier), {})
        amounts = set(hits.values())
        return (amounts.pop(), reading["own"] in hits) if len(amounts) == 1 else None

    @staticmethod
    def figure_agrees(written: str, told: Tuple[float, bool]) -> Optional[bool]:
        wanted, own = told
        gap = abs(float(written.replace(",", ".")) - wanted)
        fraction = re.search(r"[.,](\d+)", written)
        if own:
            return gap < 1e-9
        tolerance = min(0.5 * 10 ** -len(fraction.group(1)) if fraction else 0.5, CONVERTED_SHARE * wanted)
        if gap > tolerance + 1e-9:
            return None if gap <= ROUNDED_SHARE * wanted else False
        return True

    def agrees_in(self, reading: Dict[str, Any], written: str, word: str, exact: bool = False) -> Optional[bool]:
        told = self.amount_in(reading, word, exact)
        return self.figure_agrees(written, told) if told else None

    def unit_marks(self, text: Any, requirement: Dict[str, Any]) -> List[Tuple[Tuple[float, str], Optional[bool], bool]]:
        reading = self.unit_reading(requirement)
        marks: List[Tuple[Tuple[float, str], Optional[bool], bool]] = []
        if not reading:
            return marks
        for written, word in self.written_figures(text):
            told = self.amount_in(reading, word)
            if told:
                kept = (float(written.replace(",", ".")), Text.unit_word(word))
                marks.append((kept, self.figure_agrees(written, told), told[1]))
        return marks

    def own_unit_written(self, text: Any, requirement: Dict[str, Any]) -> bool:
        return not self.unit_reading(requirement) or any(agrees and own for _, agrees, own in self.unit_marks(text, requirement))

    @staticmethod
    def fact_amount(label: Any, value: Any) -> Optional[Tuple[str, str, bool, List[str]]]:
        alone = NUMBER_ONLY.fullmatch(Text.lowered(value))
        name = Text.word_list(str(label).replace("_", " "))
        if alone and len(name) >= 2:
            return alone.group(1), name[-1], True, [w for w in name if w != name[-1]]
        said = Matcher.written_figures(value)
        if len(said) != 1:
            return None
        written, word = said[0]
        if re.fullmatch(r"\s*%s\s?%s\s*" % (re.escape(written), re.escape(word)), Text.lowered(value)):
            return written, word, False, name
        return None

    def unit_facts(self, page: Dict[str, Any], requirement: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        by_agreement: Dict[bool, List[str]] = {True: [], False: []}
        measures: Set[str] = set()
        reading = self.unit_reading(requirement)
        for label, value in (page.get("facts") or {}).items() if reading else ():
            found = self.fact_amount(label, value)
            agrees = found and self.agrees_in(reading, found[0], found[1], found[2])
            if agrees is not None:
                by_agreement[bool(agrees)].append(str(label))
                measures.add(" ".join(Text.singular(w) for w in found[3]))
        stating, others = by_agreement[True], by_agreement[False]
        if not stating and others:
            named = Text.name_words(requirement["property"])
            return [], others if len(measures) == 1 or any(Text.name_words(label) & named for label in others) else []
        return stating, []

    @staticmethod
    def figure_names(pages: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        ends: Dict[str, List[str]] = {}
        for label, value in [pair for page in pages for pair in (page.get("facts") or {}).items()]:
            name = Text.word_list(str(label).replace("_", " ")) if NUMBER_ONLY.fullmatch(Text.lowered(value)) else []
            end = name[-1] if len(name) >= 2 else ""
            if re.fullmatch(r"[a-z]{1,12}", end) and str(label) not in ends.get(end, []):
                ends[end] = ends.get(end, []) + [str(label)]
        return {end: labels[:3] for end, labels in ends.items()}

    def store_units(self) -> Tuple[Any, ...]:
        stamp = len(self.catalog.pages), len(self.catalog.rows)
        if stamp != self.units_seen[0]:
            texts = self.figure_texts()
            seen = [word for text in texts for _, word in self.written_figures(text) if len(word) <= 12 and word != "x"]
            ranked = sorted(dict.fromkeys(seen), key=lambda word: (-seen.count(word), word))
            self.units_seen = (stamp, ranked[:UNIT_ENTRIES], self.figure_names(list(self.catalog.pages.values())))
        return self.units_seen[1:]

    def figure_texts(self) -> List[Any]:
        texts = [row.get("title") for row in self.catalog.rows.values()]
        for page in self.catalog.pages.values():
            variants = page.get("variants")
            texts.append(page.get("title"))
            texts.extend(v.get("options") for v in (variants if isinstance(variants, list) else []) if isinstance(v, dict))
            texts.extend((page.get("facts") or {}).values())
        return texts

    def units_text(self, due: List[Dict[str, Any]]) -> str:
        lines = [f"Item: {self.order.item}", "Amounts required:"]
        for number, r in enumerate(due, 1):
            lines.append(f"{number}. {r['property']}: {r['value']}")
        printed, ends = self.store_units()
        shown = list(printed) + [unit for unit in dict.fromkeys(self.asked_measure(r)[1] for r in due) if unit not in printed]
        endings = [f"{end} - {', '.join(labels)}" for end, labels in ends.items()]
        lines += ["", "Words printed right after figures, the most frequent first: " + ", ".join(shown),
                  "Last word of each fact name over a bare figure: " + ("; ".join(endings) if endings else "(none)")]
        return "\n".join(lines)

    @staticmethod
    def listed(value: Any) -> List[Any]:
        if not isinstance(value, str):
            return value if isinstance(value, list) else []
        try:
            read = json.loads(value)
        except ValueError:
            return []
        return read if isinstance(read, list) else []

    def read_units(self) -> None:
        due = [r for r in self.order.requirements if self.asked_measure(r)[1] and self.unit_key(r) not in self.unit_readings]
        if not (due and self.catalog.pages) or self.unit_asks >= UNITS_LIMIT or not self.desk.can_think():
            return
        text, self.unit_asks = self.units_text(due), self.unit_asks + 1
        answer = self.desk.ask(SEAT_UNITS, text)
        if answer is None:
            return
        for requirement, entry in zip(due, self.numbered_readings(answer, len(due))):
            units = self.unit_readings[self.unit_key(requirement)] = self.kept_units(requirement, entry)
            self.session.note(f"units for {requirement['value']!r}: {', '.join(f'{w}={a:g}' for w, a in units['same'].items()) or 'none'}"[:320])
        self.unit_version += 1

    @staticmethod
    def numbered_readings(answer: Dict[str, Any], count: int) -> List[Dict[str, Any]]:
        readings: List[Dict[str, Any]] = [{} for _ in range(count)]
        for entry in Matcher.listed(answer.get("readings")):
            number = entry.get("number") if isinstance(entry, dict) else None
            if isinstance(number, int) and 0 < number <= count:
                readings[number - 1] = entry
        return readings

    @staticmethod
    def unit_pair(item: Any) -> Optional[Tuple[str, float]]:
        if not isinstance(item, dict):
            return None
        word, amount = Text.lowered(item.get("word")), Text.money(item.get("amount"))
        return (word, amount) if amount and re.fullmatch(r'[a-z]{1,12}|"', word) else None

    def kept_units(self, requirement: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
        measured = entry.get("counts_pieces") is False
        number, own = self.asked_measure(requirement)
        slack, nothing = max(1.0, number) * 1e-9, {"same": {}, "own": own}
        if not (measured and own):
            return nothing
        units: Dict[str, float] = {}
        given = [item for field in ("units", "other_units") if isinstance(entry.get(field), list) for item in entry[field]]
        for word, amount in filter(None, map(self.unit_pair, given)):
            same_figure = abs(amount - number) <= slack
            if own.startswith(word) and word != own:
                if (len(own) <= 3 or not same_figure) and Text.unit_word(word) != Text.unit_word(own):
                    continue
            elif len(word) == 1 and word != own and same_figure and word.isalpha():
                continue
            elif same_figure and word.isalpha() and not self.spells_unit(requirement, word, own, number):
                continue
            if word not in units:
                units[word] = amount
        reading = {"same": units, "own": own}
        told = self.amount_in(reading, own)
        if told and abs(told[0] - number) > slack:
            return nothing
        units.setdefault(own, number)
        return reading

    @staticmethod
    def spells_unit(requirement: Dict[str, Any], word: str, own: str, number: float) -> bool:
        if Text.same_unit(word, own) or (len(word) >= 4 and word[0] == own[:1]):
            return True
        for form in [str(f) for f in (requirement.get("written") or []) + (requirement.get("alike") or [])]:
            for found in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", Text.lowered(form)):
                if abs(float(found.group(1)) - number) <= max(1.0, number) * 1e-9 and Text.unit_word(found.group(2)) == Text.unit_word(word):
                    return True
        return False

    def plain(self, key: Key, requirement: Dict[str, Any]) -> int:
        return self.remembered("plain", key, requirement, lambda: self._plain(key, requirement))

    def beside_other_amount(self, options: str, requirement: Dict[str, Any]) -> bool:
        side = r"\d+(?:\.\d+)?\s*(?:(?!x)[a-z]+)?"
        sized = re.compile(side + r"(?:\s*[x×*]\s*%s)+" % side)
        apart = sized.sub(" ", options)
        if not self.has_amount(apart, requirement):
            return any(self.has_amount(size, requirement) for size in sized.findall(options) if len(re.findall(r"\d+(?:\.\d+)?", size)) >= 3)
        return bool(self.amounts(apart, requirement)[1])

    def _plain(self, key: Key, requirement: Dict[str, Any]) -> int:
        page = self.catalog.pages.get(key[0]) or {}
        options = str(self.catalog.variant_of(key).get("options") or "")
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
            gives, denies = self.unit_facts(page, requirement)
            if self.has_amount(options, requirement):
                if self.beside_other_amount(Text.lowered(options), requirement):
                    return 1
                return 2 if denies and not self.own_unit_written(options, requirement) else 3
            if denies and not gives:
                return 1 if self.has_amount(title, requirement) else -1
            bare = []
            lead = re.search(r"\d+(?:\.\d+)?", requirement["value"])
            if lead:
                bare = [label for label, entry in singles if re.fullmatch(r"\d+(?:\.\d+)?", entry) and float(entry) == float(lead.group(0))]
            fact_gives = gives or any(self.unit_in_label(label, requirement) for label in bare)
            if fact_gives or any(self.has_amount(entry, requirement) for _, entry in singles):
                return 1 if self.amounts(title, requirement)[1] and not any(self.amounts(options, requirement)) else 3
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
            wanted_words = {w for form in wanted for w in form.split()}
            parts = [{w[:-2] if len(w) > 4 and w.endswith("en") and w[:-2] in wanted_words else w for w in part} for part in parts]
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
            if any(form.replace(" ", "") in Text.lowered(options).replace(" ", "") for form in wanted):
                return -1
            before = self.order.took_back.get(Text.lowered(requirement["value"]))
            if before and any(set(form.split()) <= part for form in self.forms(dict(requirement, value=before, written=[], alike=[])) for part in parts):
                return -1
            if named_as == "shade":
                return 1
            alike = any(set(form.split()) <= part for form in self.forms(requirement, loose=True) for part in parts)
            if alike or named_as in ("only", "among"):
                return 1
            if options.strip():
                synonym = any(self.entry_says(entry, requirement, label, loose=True) for label, entry in singles)
                return 1 if synonym and not self.options_name_other(key, requirement) else -1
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

    def exact(self, key: Key, requirement: Dict[str, Any]) -> int:
        return self.remembered("exact", key, requirement, lambda: self._exact(key, requirement))

    def _exact(self, key: Key, requirement: Dict[str, Any]) -> int:
        page = self.catalog.pages.get(key[0]) or {}
        options = str(self.catalog.variant_of(key).get("options") or "")
        score = 0
        for label, value in self.named_facts(page, requirement):
            entries = Text.entries(value)
            if len(entries) == 1:
                score += 1 if self.entry_is(entries[0], requirement, label) else (0 if self.entry_says(entries[0], requirement, label) else -1)
        return score + int(self.states(options, requirement))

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
        page = self.catalog.pages.get(key[0]) or {}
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
        page = self.catalog.pages.get(key[0]) or {}
        longer = [entries[0] for label, value in self.named_facts(page, requirement) for entries in [Text.entries(value)]
                  if len(entries) == 1 and self.entry_says(entries[0], requirement, label) and not self.entry_is(entries[0], requirement, label)]
        if not longer:
            return True
        related, inferred, _ = self.own_labels(requirement)
        shelf = [p for p in self.catalog.pages.values() if self.catalog.in_category(p)] or list(self.catalog.pages.values())
        holding: Dict[str, int] = {}
        alone = 0
        for other in shelf:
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
        page = self.catalog.pages.get(key[0]) or {}
        named = self.named_facts(page, requirement)
        alone = any(len(Text.entries(value)) == 1 and self.entry_says(Text.entries(value)[0], requirement, label) for label, value in named)
        among = any(len(Text.entries(value)) > 1 and any(self.entry_is(e, requirement, label) for e in Text.entries(value)) for label, value in named)
        return among and not alone

    def list_length(self, key: Key, requirement: Dict[str, Any]) -> int:
        page = self.catalog.pages.get(key[0]) or {}
        lengths = [len(Text.entries(value)) for label, value in self.named_facts(page, requirement)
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
        options = str(self.catalog.variant_of(key).get("options") or "")
        parts = [{Text.singular(w) for w in re.split(r"[^a-z0-9]+", Text.lowered(part)) if w} for part in re.split(r"[/,;|]+", options)]
        named = any(set(form.split()) <= words for form in mine for words in parts)
        return not named and any(words & known for words in parts)

    def gainsaid(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.remembered("gainsaid", key, requirement, lambda: self._gainsaid(key, requirement))

    def _gainsaid(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        for label, value in self.named_facts(page, requirement):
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

    def name_mark(self, key: Key, requirement: Dict[str, Any]) -> Optional[str]:
        return self.named_as.get((key, requirement["property"], requirement["value"]))

    def shade_filed(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        _, _, words = self.own_labels(requirement)
        value_words = {w for form in self.forms(requirement) for w in form.split()}
        for label, value in self.named_facts(page, requirement):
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
        options = str(self.catalog.variant_of(key).get("options") or "")
        parts = [{Text.singular(w) for w in re.split(r"[^a-z0-9]+", Text.lowered(part)) if w} for part in re.split(r"[/,;|]+", options)]
        named = any(set(form.split()) <= words for form in self.forms(requirement) for words in parts)
        return named and any(words & known for words in parts)

    def mixed_colour(self, key: Key, requirement: Dict[str, Any]) -> bool:
        _, _, words = self.own_labels(requirement)
        wanted = {w for form in self.forms(requirement) for w in form.split()}
        others = words - wanted - {w for form in self.forms(requirement, loose=True) for w in form.split()}
        options = str(self.catalog.variant_of(key).get("options") or "")
        for part in re.split(r"\s+/\s+|[,;|]+", Text.lowered(options)):
            tokens = [Text.singular(t) if t[0].isalnum() and t != "and" else "+" for t in re.findall(r"[a-z0-9]+|(?<=[a-z])/(?=[a-z])|[+&]", part)]
            for at, token in enumerate(tokens[1:-1], start=1):
                if token == "+" and {tokens[at - 1], tokens[at + 1]} & wanted and {tokens[at - 1], tokens[at + 1]} & others:
                    return True
        return False

    def other_named(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.remembered("other_named", key, requirement, lambda: self._other_named(key, requirement))

    def _other_named(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        options = str(self.catalog.variant_of(key).get("options") or "")
        if not options.strip() or self.kind(requirement) != "fact" or self.says(options, requirement) or self.says(options, requirement, loose=True):
            return False
        value_words = {w for form in self.forms(requirement, loose=True) for w in form.split()}
        others: Set[str] = set()
        for label, value in self.named_facts(page, requirement):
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


class Sieve(Part):
    def __init__(self) -> None:
        self.gone: Set[Key] = set()
        self.figures: Dict[Key, Optional[float]] = {}
        self.figure_unit = ""
        self.counted_cache: Dict[Tuple[Any, ...], Tuple[bool, Optional[float]]] = {}
        self.spelled: Set[str] = set()
        self.counted_stamp: Tuple[Any, ...] = ()
        self.counted_as = ""
        self.spelled_at = -1
        self.figure_room = FIGURE_LIMIT
        self.better = ""
        self.lost_titles: Set[str] = set()
        self.last_ranked: List[Key] = []
        self.figure_words: Dict[Key, str] = {}
        self.barred_unit: Tuple[str, ...] = ()
        self.unit_tested = False
        self.label_memo: Dict[Tuple[str, int], Set[str]] = {}

    def affordable(self, key: Key) -> bool:
        seen = self.catalog.stock.get(key) or {}
        price = seen.get("price")
        if seen.get("in_stock") is False or key in self.gone:
            return False
        return self.order.budget is None or not isinstance(price, float) or price <= self.order.budget + 1e-9

    def just_over(self, key: Key, reach: float = OVER_REACH) -> bool:
        seen = self.catalog.stock.get(key) or {}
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
        maker_free = not self.order.brand or self.order.brand_chosen
        out = []
        for key in self.judge.verdicts:
            page = self.catalog.pages.get(key[0]) or {}
            verdict = self.judge.verdicts.get(key) or {}
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            fits_rest = bool(verdict.get("kind_ok")) and len(met) >= len(self.order.requirements) and all(x for x, r in zip(met, self.order.requirements) if not r.get("chosen"))
            if not self.just_over(key) or not fits_rest or (any_shelved and not self.catalog.in_category(page)):
                continue
            if maker_free or self.brand_fits(page):
                out.append(key)

        def surest_cheapest(k: Key) -> Tuple[float, float]:
            return -self.trust(k), (self.catalog.stock.get(k) or {}).get("price") or 0.0
        return sorted(out, key=surest_cheapest)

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
        page = self.catalog.pages.get(key[0]) or {}
        texts = [page.get("title"), self.catalog.variant_of(key).get("options")] + list((page.get("facts") or {}).values())
        return any(f in figures for text in texts for f in re.findall(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])", Text.lowered(text)))

    def fits_words(self, key: Key) -> bool:
        verdict = self.judge.verdicts.get(key) or {}
        met = verdict.get("met") or []
        return bool(verdict.get("kind_ok")) and len(met) >= len(self.order.requirements) and all(met[: len(self.order.requirements)])

    def fits(self, key: Key) -> bool:
        if not self.fits_words(key) or not self.affordable(key):
            return False
        page = self.catalog.pages.get(key[0]) or {}
        off_shelf = self.catalog.any_shelved() and not self.catalog.in_category(page)
        if off_shelf or not self.brand_fits(page):
            return False
        first_cart = self.episode.stand_in
        if first_cart is not None:
            spelt = self.spells_brand(page)
            return spelt and not self.in_twin_category(page)
        return True if self.catalog.cart else self.fits_first_cart(key)

    def fits_first_cart(self, key: Key) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        written = [r for r in self.order.requirements if r.get("stated")]
        return not self.in_twin_category(page) and all(self.names_value(key, r) for r in written if self.matcher.kind(r) == "material")

    def in_twin_category(self, page: Dict[str, Any]) -> bool:
        path = page.get("category_path") or []
        named = self.catalog.named_shelf()
        if not (named and path) or Text.label_key(str(path[-1])) != Text.label_key(named):
            return False
        written = " ".join(Text.word_list(Text.lowered(named).replace("&", " and ")))
        return all(" ".join(Text.word_list(Text.lowered(label).replace("&", " and "))) != written for label in path)

    def names_value(self, key: Key, requirement: Dict[str, Any]) -> bool:
        return self.matcher.remembered("names_value", key, requirement, lambda: self._names_value(key, requirement))

    def _names_value(self, key: Key, requirement: Dict[str, Any]) -> bool:
        kind = self.matcher.kind(requirement)
        if kind not in ("amount", "colour"):
            return self.word_value_named(key, requirement, kind == "material")
        return self.matcher.plain(key, requirement) >= 1

    def word_value_named(self, key: Key, requirement: Dict[str, Any], material: bool) -> bool:
        filed, named, other_word = self.own_fact_says(key, requirement)
        if named or (material and other_word):
            return True
        if filed and not material:
            return False
        page = self.catalog.pages.get(key[0]) or {}
        options = self.catalog.variant_of(key).get("options")
        return self.matcher.says(options, requirement) or self.matcher.says(page.get("title"), requirement)

    def own_fact_says(self, key: Key, requirement: Dict[str, Any]) -> Tuple[bool, bool, bool]:
        says = {False: False, True: False}
        page = self.catalog.pages.get(key[0]) or {}
        facts = page.get("facts") or {}
        own = set(dict(self.matcher.named_facts(page, requirement)))
        own.update(str(label) for label in facts if self.named_like(label, requirement["property"]))
        held = [(label, Text.entries(facts.get(label))) for label in own]
        for label, entries in held:
            for entry in entries:
                if self.matcher.refused(requirement, entry):
                    continue
                for loose in says:
                    says[loose] = says[loose] or self.matcher.entry_says(entry, requirement, label, loose)
        return any(entries for _, entries in held), says[False], says[True]

    @staticmethod
    def named_like(label: Any, name: Any) -> bool:
        named = Text.name_words(name) - {"type", "kind"}
        return any(any(Text.same_word(word, n) for n in named) for word in Text.name_words(label))

    @staticmethod
    def brand_words(text: Any) -> List[str]:
        words = Text.word_list(text)
        while words[:1] in (["the"], ["a"], ["an"]):
            del words[0]
        return words

    def brand_fits(self, page: Dict[str, Any]) -> bool:
        wanted = self.brand_words(self.order.brand)
        if wanted:
            letters = "".join(wanted)
            names = [name for name in self.brand_names(page) if name]
            return any(set(wanted).issubset(name) or "".join(name) == letters for name in names)
        return True

    def spells_brand(self, page: Dict[str, Any]) -> bool:
        names = [set(name) for name in self.brand_names(page) if name]
        for requirement in self.order.requirements:
            asked = set(self.brand_words(requirement["value"])) if "brand" in Text.name_words(requirement["property"]) else set()
            if asked and not any(not asked - name for name in names):
                return False
        return True

    def brand_names(self, page: Dict[str, Any]) -> List[List[str]]:
        named = [self.brand_words(page.get("brand"))]
        named.append(self.brand_words((page.get("facts") or {}).get("brand")))
        return named

    def changed_since_cart(self) -> List[Dict[str, Any]]:
        later: List[Dict[str, Any]] = []
        if self.episode.stand_in is not None:
            at_cart = set(self.episode.values_at_cart)
            for requirement in self.order.requirements:
                if tuple(Text.lowered(requirement.get(field)) for field in ("property", "value")) not in at_cart:
                    later.append(requirement)
        return later

    def holds_value(self, key: Key, requirement: Dict[str, Any]) -> bool:
        kind, level = self.matcher.kind(requirement), self.matcher.plain(key, requirement)
        sure = self.reliance(key, requirement) >= SURE_FIT - 1e-9
        if kind == "colour":
            return sure or self.bare_shade(key, requirement)
        return (kind == "fact" and level >= 1 and sure) or level >= self.matcher.level_needed(requirement)

    def keeps_changes(self, key: Key) -> bool:
        changed = self.changed_since_cart()
        surely = [r for r in changed if self.matcher.kind(r) != "colour"]
        written = {"fact": self.named_label_says, "amount": self.amount_written}
        return (all(self.holds_value(key, r) for r in changed) and all(self.reliance(key, r) >= SURE_FIT - 1e-9 for r in surely)
                and all(written[self.matcher.kind(r)](key, r) for r in surely if self.matcher.kind(r) in written))

    def spoken_misses(self, key: Key) -> int:
        met = ((self.judge.verdicts.get(key) or {}).get("met") or [])[: len(self.order.requirements)]
        return sum(1 for x, r in zip(met, self.order.requirements) if not x and not r.get("item_word"))

    def misses_only_item_words(self, key: Key) -> bool:
        verdict = self.judge.verdicts.get(key) or {}
        met = (verdict.get("met") or [])[: len(self.order.requirements)]
        missed = [r for x, r in zip(met, self.order.requirements) if not x]
        return bool(verdict.get("kind_ok")) and len(met) == len(self.order.requirements) and bool(missed) and all(r.get("item_word") for r in missed)

    def surely_fits(self, key: Key) -> bool:
        return all(self.reliance(key, r) >= SURE_FIT - 1e-9 for r in self.order.requirements)

    def holds_everything(self, key: Key) -> bool:
        return (self.keeps_changes(key) and bool((self.judge.verdicts.get(key) or {}).get("kind_ok"))
                and all(self.holds_value(key, r) for r in self.order.requirements))

    def bare_shade(self, key: Key, requirement: Dict[str, Any]) -> bool:
        if self.matcher.kind(requirement) == "colour" and self.matcher.name_mark(key, requirement) == "shade":
            options = Text.word_list(self.catalog.variant_of(key).get("options"))
            return any(re.fullmatch(r"[a-z]{3,}", w) for w in options) and self.matcher.plain(key, requirement) >= 1
        return False

    def named_label_says(self, key: Key, requirement: Dict[str, Any]) -> bool:
        facts = (self.catalog.pages.get(key[0]) or {}).get("facts") or {}
        filed = {label: Text.entries(facts.get(label)) for label in self.labels_called(requirement["property"])}
        return not filed or any(self.matcher.entry_says(entry, requirement, label) for label, entries in filed.items() for entry in entries)

    def labels_called(self, name: str) -> Set[str]:
        tag = (Text.lowered(name), len(self.catalog.pages))
        if tag not in self.label_memo:
            pages = [p for p in self.catalog.pages.values() if self.catalog.in_category(p)] or list(self.catalog.pages.values())
            labels = {str(label) for page in pages for label in page.get("facts") or {}}
            self.label_memo[tag] = {label for label in labels if Text.name_words(label) == Text.name_words(name)}
        return self.label_memo[tag]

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
            return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

        figures = {k: number(k) for k in fitting} if by_figure else {}
        trust = {k: self.trust(k) for k in fitting}
        fixed = self.fixed_figure() if by_figure else None
        if fixed is not None and any(v is not None and abs(v - fixed) < 1e-9 for v in figures.values()):
            for key in fitting:
                if figures[key] is not None and abs(figures[key] - fixed) >= 1e-9:
                    trust[key] = round(trust[key] * FAINT_FIT, 4)

        measured = by_figure and bool(self.counted_unit()) and not self.counted_word()
        weight = {k: (1.0 if self.figure_stated(k, figures[k]) else SURE_FIT if measured and self.unit_unwritten(k) else UNSURE_FIT)
                  for k in fitting if figures.get(k) is not None}
        named: Dict[str, Tuple[float, float]] = {}
        top = max(trust.values(), default=0.0) or 1.0
        for k in weight:
            title = Text.lowered((self.catalog.pages.get(k[0]) or {}).get("title")) or k[0]
            value = figures[k] if higher else -figures[k]
            chance = min(1.0, trust[k] / top) * weight[k]
            if title not in named or (value, chance) > named[title]:
                named[title] = (value, chance)
        rivals = sorted(named.items(), key=lambda item: -item[1][0])
        sure = {k for k in fitting if trust[k] >= self.trust(k) - 1e-9 and all(self.reliance(k, r) >= SURE_FIT - 1e-9 for r in self.order.requirements)}

        def standing(key: Key) -> float:
            own = Text.lowered((self.catalog.pages.get(key[0]) or {}).get("title")) or key[0]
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

        prices = sorted((self.catalog.stock.get(k) or {}).get("price") or 0.0 for k in fitting)
        middle = prices[len(prices) // 2] if prices else 0.0
        stated_any = any(figures.get(k) is not None for k in fitting)

        def order(key: Key) -> Tuple[Any, ...]:
            price = (self.catalog.stock.get(key) or {}).get("price") or 0.0
            plainly = sum(self.matcher.plain(key, r) for r in self.order.requirements) + sum(self.matcher.exact(key, r) for r in self.order.requirements)
            title = (self.catalog.pages.get(key[0]) or {}).get("title")
            twin = Text.lowered(title) in self.lost_titles
            named = sum(1 for r in self.order.requirements if self.matcher.says(title, r))
            rest = (-named, -self.hits(key), 0 if self.firm(key) else 1, 0 if self.solid(key) else 1, 0 if self.judge.verdicts[key].get("by") == "words" else 1, -plainly,
                    0 if twin else 1, abs(price - middle), price)
            if by_price:
                return (0, -trust[key], price) + rest
            if not by_figure:
                return (0, -trust[key]) + rest
            value = figures[key]
            worth = trust[key] * standing(key)
            in_options = value is not None and any(abs(float(n) - value) < 1e-9 for n in re.findall(r"\d+(?:\.\d+)?", Text.lowered(self.catalog.variant_of(key).get("options"))))
            named_figure = value is not None and self.figure_named(key, value)
            ahead = key in sure and (value is not None or not stated_any)
            return (0, 0 if ahead else 1, -round(worth, 6), -trust[key], 1 if value is None else 0,
                    -((value if higher else -value) if value is not None else 0.0), 0 if in_options else 1, 0 if named_figure else 1) + rest

        result = sorted(fitting, key=order)
        return result

    def counted_unit(self) -> str:
        return self.counted_word() or self.figures_unit()

    def counted_word(self) -> str:
        self.unit_spelled("")
        stamp = (self.order.priority, self.figure_unit, self.spelled_at)
        if self.counted_stamp != stamp:
            named = Text.unit_word((re.findall(r"[a-z]+", Text.lowered(self.figure_unit)) or [""])[0])
            self.counted_stamp, self.counted_as = stamp, ""
            for plural in Text.word_list(Text.lowered(self.order.priority)):
                word = Text.unit_word(plural)
                if (word != plural and len(word) >= 3 and not re.search(r"\d", word) and (not named or Text.same_unit(word, named))
                        and any(len(spelt) >= 2 and Text.same_unit(word, spelt) for spelt in self.spelled)):
                    self.counted_as = word
                    break
        return self.counted_as

    def unit_after(self, word: str, unit: str) -> Optional[float]:
        word = Text.unit_word(word)
        if len(unit) >= 2 and word.startswith(unit) and word != unit and not self.unit_spelled(word):
            return None
        return 1.0 if Text.same_unit(word, unit) else None

    def unit_spelled(self, word: str) -> bool:
        if self.spelled_at != self.catalog.page_writes:
            seen: Dict[str, Set[str]] = {}
            for page in self.catalog.pages.values():
                texts = ([page.get("title")] + list((page.get("facts") or {}).values())
                         + [v.get("options") for v in page.get("variants") or [] if isinstance(v, dict)])
                for text in texts:
                    for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)):
                        seen.setdefault(Text.unit_word(m.group(2)), set()).add(m.group(1))
            spelled = {w for w, figures in seen.items() if len(figures) >= 2}
            if spelled != self.spelled:
                self.counted_cache.clear()
            self.spelled, self.spelled_at = spelled, self.catalog.page_writes
        return word in self.spelled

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
        if stamp in self.counted_cache:
            return self.counted_cache[stamp]
        page = self.catalog.pages.get(key[0]) or {}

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
        for found in (written(self.catalog.variant_of(key).get("options")), facts, written(page.get("title"))):
            if found:
                answer = (True, next(iter(found)) if len(found) == 1 else None)
                break
        else:
            if self.counted_word() or self.unit_uncounted(key, unit):
                answer = (True, None)
        self.counted_cache[stamp] = answer
        return answer

    def unit_uncounted(self, key: Key, unit: str) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        texts = [self.catalog.variant_of(key).get("options"), page.get("title")] + list((page.get("facts") or {}).values())
        return any(self.unit_after(m.group(2), unit) for text in texts if text
                   for m in re.finditer(r"(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)))

    def figure_stated(self, key: Key, value: float) -> bool:
        words = self.figure_words.get(key)
        if words and Text.says_amount(words, float(value)):
            page = self.catalog.pages.get(key[0]) or {}
            texts = [self.catalog.variant_of(key).get("options"), page.get("title")] + list((page.get("facts") or {}).values())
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
        options, title = self.catalog.variant_of(key).get("options"), (self.catalog.pages.get(key[0]) or {}).get("title")
        for text in (options, title):
            stated = stands_in(text)
            if stated is not None:
                return stated
        for label, fact in ((self.catalog.pages.get(key[0]) or {}).get("facts") or {}).items():
            if stands_in(fact) is True:
                return True
            bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
            if bare and float(bare.group(1)) == float(value) and any(Text.same_unit(word, unit) for word in Text.word_list(str(label).replace("_", " "))):
                return True
        return False

    def unit_unwritten(self, key: Key) -> bool:
        unit = self.counted_unit()
        page = self.catalog.pages.get(key[0]) or {}
        if not unit or not page:
            return False
        texts = [self.catalog.variant_of(key).get("options"), page.get("title")] + list((page.get("facts") or {}).values())
        for text in texts:
            for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)):
                word = Text.unit_word(m.group(2))
                if Text.same_unit(word, unit):
                    return False
        return True

    def fixed_figure(self) -> Optional[float]:
        unit = self.figures_unit()
        if not unit:
            return None
        for requirement in self.order.requirements:
            for form in self.matcher.forms(requirement):
                for found in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+|\")", form):
                    if Text.unit_word(found.group(2)) == unit:
                        return float(found.group(1))
        return None

    def bar_requirement_unit(self, fitting: List[Key]) -> None:
        if self.unit_tested:
            return
        self.unit_tested = True
        unit = self.figures_unit()
        read = [float(v) for v in map(self.figure, fitting) if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if unit and not self.counted_word() and len(read) >= 2 and len(set(read)) == 1:
            requirement = next((r for r in self.order.requirements if self.sets_figure(r, unit, read[0])), None)
            if requirement is not None:
                self.bar_unit(fitting, unit, requirement)

    def figures_unit(self) -> str:
        words = re.findall(r"[a-z]+", Text.lowered(self.figure_unit))
        return Text.unit_word(words[0] if words else "")

    def sets_figure(self, requirement: Dict[str, Any], unit: str, figure: float) -> bool:
        if Text.name_words(requirement["property"]) & Text.name_words(self.order.priority):
            return False
        for word, amount in self.matcher.same_amounts(requirement).items():
            if abs(amount - figure) < 1e-6 and Text.same_unit(Text.unit_word(word), unit):
                return True
        return False

    def bar_unit(self, fitting: List[Key], unit: str, requirement: Dict[str, Any]) -> None:
        self.barred_unit, self.figure_unit = (unit, str(requirement["property"])), ""
        for key in fitting:
            self.figures.pop(key, None)
            self.figure_words.pop(key, None)
        self.counted_cache.clear()
        self.session.note(f"the figures for {self.order.priority!r} were the required {requirement['property']} in {unit}: read again without it")

    def trust(self, key: Key) -> float:
        worth = 1.0
        for requirement in self.order.requirements:
            worth *= self.reliance(key, requirement)
        return round(worth, 4)

    def reliance(self, key: Key, requirement: Dict[str, Any]) -> float:
        return self.matcher.remembered("reliance", key, requirement, lambda: self.read_alike(key, requirement, self._reliance(key, requirement)))

    def lead_words(self, key: Key) -> str:
        parts = [p for p in re.split(r"[/,;|+]+", Text.lowered(self.catalog.variant_of(key).get("options") or "")) if p.strip()]
        return " ".join(Text.word_list(parts[0])) if parts else ""

    def read_alike(self, key: Key, requirement: Dict[str, Any], value: float) -> float:
        if value >= SURE_FIT or self.matcher.kind(requirement) != "colour":
            return value
        if self.matcher.named_as.get((key, requirement["property"], requirement["value"])) not in (None, "none", "unread"):
            return value
        word = self.lead_words(key)
        if not word or re.search(r"\d", word) or set(word.split()) & set(Text.word_list(Text.lowered(requirement["value"]))):
            return value
        for (other, prop, wanted), mark in self.matcher.named_as.items():
            if mark == "only" and other != key and prop == requirement["property"] and wanted == requirement["value"] and self.lead_words(other) == word:
                return SURE_FIT
        return value

    def _reliance(self, key: Key, requirement: Dict[str, Any]) -> float:
        level, kind = self.matcher.plain(key, requirement), self.matcher.kind(requirement)
        if kind == "fact":
            page = self.catalog.pages.get(key[0]) or {}
            alone = level >= 3 and any(len(Text.entries(value)) == 1 and self.matcher.entry_is(Text.entries(value)[0], requirement, label)
                                       for label, value in self.matcher.named_facts(page, requirement))
            if level >= 1 and not alone and self.matcher.other_named(key, requirement):
                return UNSURE_FIT
            nearest = self.matcher.nearest_label(key, requirement)
            listed = self.matcher.list_length(key, requirement) if self.matcher.listed_among(key, requirement) else 0
            if level >= 3:
                if nearest < 0:
                    return FAINT_FIT
                if nearest > 0 and listed:
                    return self.listed_fit(listed)
                if nearest > 0 and self.matcher.exact(key, requirement) > 0 and not self.matcher.gainsaid(key, requirement):
                    return FIRM_FIT
                return SURE_FIT if nearest > 0 else LIKELY_FIT
            if level >= 1 and nearest < 0:
                return FAINT_FIT
            if level >= 1:
                if listed:
                    return self.listed_fit(listed)
                within = any(len(Text.entries(value)) == 1 and self.matcher.entry_says(Text.entries(value)[0], requirement, label)
                             or any(self.matcher.entry_is(e, requirement, label) for e in Text.entries(value))
                             for label, value in self.matcher.named_facts(page, requirement))
                related, inferred, _ = self.matcher.own_labels(requirement)
                if (related or inferred) and not self.matcher.named_facts(page, requirement):
                    return UNSURE_FIT
                if within and not listed and not self.matcher.usual_entry(key, requirement):
                    return UNSURE_FIT
                if within:
                    return SURE_FIT
                if self.matcher.filed_alike(page, requirement):
                    return LIKELY_FIT
                if self.matcher.filed_elsewhere(page, requirement):
                    return UNSURE_FIT
            return FAINT_FIT
        if kind == "amount":
            if level == 1 and (self.matcher.converted_on(key, requirement) or self.matcher.last_side(key, requirement)):
                return LIKELY_FIT
            return FIRM_FIT if level >= 2 else UNSURE_FIT if level == 1 else FAINT_FIT
        if kind == "colour":
            named_as = self.matcher.named_as.get((key, requirement["property"], requirement["value"]))
            options_said = bool(str(self.catalog.variant_of(key).get("options") or "").strip())
            if level >= 1:
                graded = {"shade": LIKELY_FIT if options_said else UNSURE_FIT}
                if options_said:
                    graded.update(among=UNSURE_FIT, only=SURE_FIT if level < 3 else None)
                if graded.get(named_as) is not None:
                    return graded[named_as]
            if self.matcher.options_name_other(key, requirement):
                return FAINT_FIT
            if level >= 1 and named_as != "only" and self.matcher.mixed_colour(key, requirement):
                return UNSURE_FIT
            if level >= 3:
                own_word = dict(requirement, written=[], alike=[])
                if self.matcher.second_colour(key, requirement):
                    return UNSURE_FIT
                return FIRM_FIT if self.matcher.states(self.catalog.variant_of(key).get("options"), own_word) or self.matcher.exact(key, requirement) > 0 else SURE_FIT
            own = (self.matcher.says(self.catalog.variant_of(key).get("options"), requirement) or self.matcher.exact(key, requirement) > 0
                   or self.matcher.shade_filed(key, requirement))
            if level >= 1 and own and named_as in ("among", "other"):
                return UNSURE_FIT
            if level >= 1 and own and self.matcher.second_colour(key, requirement):
                return UNSURE_FIT
            return SURE_FIT if level >= 1 and own else UNSURE_FIT if level >= 1 else FAINT_FIT
        if level >= 1 and self.material_elsewhere(key, requirement):
            return LIKELY_FIT
        if level >= 3:
            return FIRM_FIT
        if level == 2:
            return SURE_FIT
        if level == 1:
            return UNSURE_FIT if self.matcher.list_length(key, requirement) > 3 else SURE_FIT
        return FAINT_FIT

    def material_elsewhere(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        own = [(label, Text.entries(value)) for label, value in self.matcher.named_facts(page, requirement)]
        if any(self.matcher.entry_says(entry, requirement, label) for label, entries in own for entry in entries):
            return False
        filed = self.matcher.filed_materials(requirement)
        return any(len(entries) == 1 and entries[0] in filed for _, entries in own)

    @staticmethod
    def listed_fit(length: int) -> float:
        return LISTED_SHORT if length <= 3 else LISTED_LONG if length <= 7 else FAINT_FIT

    def keeps_request(self, key: Key) -> bool:
        stated = [r for r in self.order.requirements if r.get("stated")]
        return bool((self.judge.verdicts.get(key) or {}).get("kind_ok")) and all(self.matcher.plain(key, r) >= self.matcher.level_needed(r) for r in stated)

    def amount_written(self, key: Key, requirement: Dict[str, Any]) -> bool:
        patterns = []
        for form in [requirement["value"]] + list(requirement.get("written") or []):
            amount = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+)", Text.lowered(str(form)))
            if amount:
                patterns.append(r"(?<![\d.])" + re.escape(amount.group(1)) + r"\s*" + re.escape(amount.group(2)[:2]))
        page = self.catalog.pages.get(key[0]) or {}
        texts = [page.get("title"), self.catalog.variant_of(key).get("options")] + list((page.get("facts") or {}).values())
        return any(re.search(pattern, Text.lowered(text)) for pattern in patterns for text in texts if text)

    def meets_chosen(self, key: Key) -> bool:
        met = ((self.judge.verdicts.get(key) or {}).get("met") or [])[: len(self.order.requirements)]
        marks = [x for x, r in zip(met, self.order.requirements) if r.get("chosen")]
        return bool(marks) and all(marks)

    def priced_priority(self) -> bool:
        text = Text.lowered(self.order.priority)
        paid = r"(?:price|cost|expensive|afford\w*|pay\w*|spend\w*)"
        return bool(re.search(r"\bcheap|\bbest (?:price|value|deal)\b|\bmost afford", text)
                    or re.search(rf"\b(?:low\w*|least|less|small\w*|minim\w*)\b(?:\s+\w+){{0,2}}?\s+{paid}", text)
                    or re.search(rf"\b{paid}\s+(?:\w+\s+)?(?:as\s+)?(?:low|little|less|least)\b", text))

    def figure(self, key: Key) -> Any:
        value = self.figure_read(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and self.range_end(key, float(value)):
            return None
        return value

    def range_end(self, key: Key, value: float) -> bool:
        unit = self.counted_unit()
        if not unit:
            return False
        page = self.catalog.pages.get(key[0]) or {}
        texts = [(self.catalog.variant_of(key).get("options"), None), (page.get("title"), None)] + [(fact, label) for label, fact in (page.get("facts") or {}).items()]
        seen = ranged = 0
        for text, label in texts:
            if not text:
                continue
            low = Text.lowered(text)
            ends: List[Tuple[int, int]] = []
            for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s*([a-z]+|\")?\s*[-~]\s*(\d+(?:\.\d+)?)\s*([a-z]+|\")?(?![a-z0-9])", low):
                start, end = float(m.group(1)), float(m.group(3))
                units = [Text.unit_word(u) for u in (m.group(2), m.group(4)) if u]
                named = bool(units) and all(Text.same_unit(u, unit) for u in units)
                labelled = not units and label is not None and any(Text.unit_word(w) == unit for w in Text.word_list(str(label).replace("_", " ")))
                if 0 < start < end and (named or labelled) and (abs(value - start) < 1e-9 or abs(value - end) < 1e-9):
                    ends.append((m.start(), m.end()))
            for m in re.finditer(r"(?<![\d.])%s(?![\d.])" % re.escape("%g" % value), low):
                seen += 1
                ranged += any(a <= m.start() < b for a, b in ends)
        return seen > 0 and ranged == seen

    def figure_named(self, key: Key, value: float) -> bool:
        unit = self.counted_unit()
        if not unit:
            return False
        page = self.catalog.pages.get(key[0]) or {}
        for text in (self.catalog.variant_of(key).get("options"), page.get("title")):
            for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s?([a-z]+|\")(?![a-z0-9])", Text.lowered(text)):
                if self.unit_after(m.group(2), unit) and abs(float(m.group(1)) - float(value)) < 1e-9:
                    return True
        return False

    def figure_read(self, key: Key) -> Any:
        settled, counted = self.counted_figure(key) if key[0] in self.catalog.pages else (False, None)
        read = self.figures.get(key)
        if (isinstance(read, (int, float)) and not isinstance(read, bool) and float(read) != 1.0 and self.counted_word()
                and self.one_unit(key, float(read))):
            read = 1.0
        if settled and counted is not None and isinstance(read, (int, float)) and not isinstance(read, bool) and counted != read:
            in_options = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", Text.lowered(self.catalog.variant_of(key).get("options")))}
            if float(read) in in_options and counted not in in_options:
                return read
        if settled:
            return counted
        if key in self.figures:
            return read
        return (self.judge.verdicts.get(key) or {}).get("rank_value")

    def one_unit(self, key: Key, value: float) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        texts = [self.figure_words.get(key), self.catalog.variant_of(key).get("options"), page.get("title")]
        number = f"{value:g}"
        in_one = rf"(?<![\d.]){re.escape(number)}\s*-?\s*(?:in|n)\s*-?\s*1(?![\d.])"
        counted = self.counted_word()
        after = [m.group(1) for t in texts if t for m in re.finditer(rf"(?<![\d.]){re.escape(number)}\s*-?\s*([a-z]+)", Text.lowered(t))]
        alone = bool(counted) and any(Text.same_unit(Text.unit_word(w), counted) for w in after)
        return any(re.search(in_one, Text.lowered(t)) for t in texts if t) and not alone

    def best_figures(self) -> List[Tuple[float, Key]]:
        lower = self.better == "lower"
        known = [(float(self.figure(k)), k) for k in self.ranked() if k not in self.gone
                 and isinstance(self.figure(k), (int, float)) and not isinstance(self.figure(k), bool)]
        return sorted(known, key=lambda pair: pair[0] if lower else -pair[0])

    def solid(self, key: Key) -> bool:
        return (self.judge.verdicts.get(key) or {}).get("by") == "words" and all(self.matcher.plain(key, r) >= 2 for r in self.order.requirements)

    def firm(self, key: Key) -> bool:
        if (self.judge.verdicts.get(key) or {}).get("by") != "words":
            return False
        return all(self.matcher.plain(key, r) >= self.matcher.level_needed(r) for r in self.order.requirements)

    def on_sale(self, key: Key) -> bool:
        seen = self.catalog.stock.get(key) or {}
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
        return sum(1 for r in self.order.requirements if self.reliance(key, r) < FIRM_FIT and self.value_hit(key, r))

    def word_on_page(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        texts = [page.get("title"), self.catalog.variant_of(key).get("options")] + list((page.get("facts") or {}).values())
        if any(self.matcher.says(text, requirement) for text in texts if text):
            return True
        figures = re.findall(r"\d+(?:\.\d+)?", requirement["value"])
        return len(figures) == 1 and any(re.fullmatch(r"\d+(?:\.\d+)?", entry) and float(entry) == float(figures[0])
                                         for value in (page.get("facts") or {}).values() for entry in Text.entries(value))

    def near_misses(self) -> List[Key]:
        def score(key: Key) -> Tuple[Any, ...]:
            verdict = self.judge.verdicts[key]
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            chosen = sum(1 for x, r in zip(met, self.order.requirements) if x and r.get("chosen"))
            unspoken = self.spoken_misses(key)
            carried = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.word_on_page(key, r))
            found = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.value_hit(key, r))
            against = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.matcher.plain(key, r) < 0)
            surely = round(sum(self.reliance(key, r) for x, r in zip(met, self.order.requirements) if x), 3)
            figure = self.figure(key)
            standing = -float(figure) if isinstance(figure, (int, float)) and not isinstance(figure, bool) else 0.0
            if self.better == "lower":
                standing = -standing
            return (-int(bool(verdict.get("kind_ok"))), -chosen, unspoken, -sum(1 for x in met if x), -carried, -found, against, -self.said_in_part(key, met),
                    -surely, standing, (self.catalog.stock.get(key) or {}).get("price") or 0.0)
        return sorted((k for k in self.judge.verdicts if self.affordable(k)), key=score)

    def closest(self) -> Optional[Key]:
        def nearness(key: Key) -> Tuple[Any, ...]:
            verdict = self.judge.verdicts.get(key) or {}
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            stated = sum(1 for x, r in zip(met, self.order.requirements) if x and r.get("stated"))
            unspoken = self.spoken_misses(key)
            carried = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.word_on_page(key, r))
            found = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.value_hit(key, r))
            against = sum(1 for x, r in zip(met, self.order.requirements) if not x and self.matcher.plain(key, r) < 0)
            return (-int(bool(verdict.get("kind_ok"))), -stated, unspoken, -sum(1 for x in met if x), -carried, -found, against, -self.said_in_part(key, met),
                    -int(key in self.catalog.cart), (self.catalog.stock.get(key) or {}).get("price") or 0.0)
        open_keys = [k for k in self.judge.verdicts if self.on_sale(k)]
        return min(open_keys, key=nearness) if open_keys else None

    def said_in_part(self, key: Key, met: List[Any]) -> int:
        page = self.catalog.pages.get(key[0]) or {}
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


JUDGE_SCHEMA = Schema.fields({
    "listings": {"type": "array", "description": "One entry for every listing shown, in order.", "items": Schema.fields({
        "n": {"type": "integer", "description": "The listing's number."},
        "kind": {"type": "string", "enum": ["K", "X"], "description": "K when it is the kind of thing asked for, X when it is not."},
        "checks": {"type": "array", "description": "One entry per requirement, in order, each judged on its own words.", "items": Schema.fields({
            "requirement": {"type": "integer", "description": "The requirement's number."},
            "words": {"type": "string", "description": "The listing's exact words that decide it (option, fact with its label, or title words); empty when they say nothing of it."},
            "stated": {"type": "string", "enum": ["Y", "N"], "description": "Y when those words state the value for the variant that would be ordered, N otherwise."}},
            ["requirement", "words", "stated"])}}, ["n", "kind", "checks"])},
    "queries": Schema.strings("When no listing meets every requirement: up to five other short searches; otherwise empty."),
}, ["listings"])

JUDGE_INSTRUCTIONS = """You check store listings against a shopper's requirements for a shopping assistant. The shopper trusts the assistant only if the item ordered meets every one of their requirements; one requirement read wrongly loses that trust. Read exactly what the words say; never assume, guess or fill in what they do not say.

WHAT YOU ARE GIVEN
The shopper's own words in order (the request and every line since): read them for what each requirement means. Then the item, the requirements in order (property: value), sometimes the priority, and numbered listings - each with its title, the options of the exact variant that would be ordered, its price, shelf, brand and facts, and after '||' the fact named for a requirement where the page has one.

WHAT YOU RETURN
- listings: one entry for every listing, in the order shown. n is its number. kind is K when the listing is the kind of thing asked for, X when it is not. checks has one entry for each requirement, in order, each judged on its own: requirement is its number; words are the listing's exact words that decide it (the option, the fact with its label, or the title's words) - empty when its words say nothing of it; stated is Y when those words state the value for the variant that would be ordered, N otherwise. Judge each requirement by its own words alone: whether another requirement is met has no bearing on it.
- queries: when no listing meets every requirement, up to five other short searches worth trying; otherwise empty.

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

Check every listing, in order."""

SEAT_JUDGE = ModelSeat('judge', 'Which listings state every requirement.', JUDGE_INSTRUCTIONS, JUDGE_SCHEMA, 8192, (GLM_FLASH, GLM_FLASH, GLM))

JUDGE_ONE_SCHEMA = Schema.fields({
    "listings": {"type": "array", "description": "One entry for every listing shown, in order.", "items": Schema.fields({
        "n": {"type": "integer", "description": "The listing's number."},
        "kind": {"type": "string", "enum": ["K", "X"], "description": "K when it is the kind of thing asked for, X when it is not."},
        "words": {"type": "string", "description": "The listing's exact words that decide the requirement; empty when they say nothing of it."},
        "stated": {"type": "string", "enum": ["Y", "N"], "description": "Y when those words state the value for the variant that would be ordered, N otherwise."}},
        ["n", "kind", "words", "stated"])}}, ["listings"])

JUDGE_ONE_INSTRUCTIONS = (JUDGE_INSTRUCTIONS[:JUDGE_INSTRUCTIONS.index("WHAT YOU ARE GIVEN")] + """WHAT YOU ARE GIVEN
The item the shopper wants, one requirement (property: value), the shopper's own words that set it, and numbered listings - each with its title, the options of the exact variant that would be ordered, and the facts that may bear on that property (after '||' the fact named for it, where the page has one).

WHAT YOU RETURN
- listings: one entry for every listing, in the order shown. n is its number. kind is K when the listing is the kind of thing asked for, X when it is not. words are the listing's exact words that decide the requirement (the option, the fact with its label, or the title's words) - empty when its words say nothing of it. stated is Y when those words state the value for the variant that would be ordered, N otherwise.

""" + JUDGE_INSTRUCTIONS[JUDGE_INSTRUCTIONS.index("HOW TO JUDGE ONE REQUIREMENT"):])

SEAT_JUDGE_ONE = ModelSeat('judge', 'Whether each listing states one requirement.', JUDGE_ONE_INSTRUCTIONS, JUDGE_ONE_SCHEMA, 4096, (GLM_FLASH, GLM_FLASH, GLM))
RECHECK_CARDS = 5

NAMES_SCHEMA = Schema.fields({
    "marks": {"type": "array", "items": {"type": "string"}, "description": "For every text, in the order given: its number, a space, then its mark - only, shade, among, other or none (for example '2 other')."}}, ["marks"])

NAMES_INSTRUCTIONS = """You work for a shopping assistant. For one property of an item - its colour, or the material it is made of - you say what each of a listing's texts gives for that property. An order counts only when the item meets every requirement the shopper holds, and one text misread can spoil it. Go by the words that are written, and add nothing they do not say.

INPUT
The item, the property, the wanted value, then numbered texts; each text is a variant's own words or a listing's title.

OUTPUT
marks: for every text, in the order given, its number and its mark, as '<number> <mark>'.

HOW TO MARK A TEXT
First pick out the words of the text that give a value of the property; then give the text the mark for what those words give:
  only - the wanted value (in its own word, or in another word sellers use for that same value), and no other value of the property;
  shade - colour alone: a single colour, named by its own word rather than the wanted colour's word, for a tone most buyers place in the wanted colour's family, with no second colour beside it;
  among - the wanted value together with another value of the property (two colours, two materials), so the text leaves open which one the item is;
  other - a value of the property, but a different one;
  none - no word of the text gives a value of the property.

RULES
1. A word that only tells how light, dark, pale, deep or bright the wanted colour is (light-, dark-, off-) does not change the colour: it is still the wanted colour. When a tone has its own name, it is shade only if most buyers count it in with the wanted colour; if it falls halfway between two families of colour, or buyers count it in with another colour, it is other.
2. Split the text into parts first: '+', '/', ',', '|' and a dash with spaces around it separate parts (a colour, a print or picture, a shape, a size, a piece of the item). A part that gives a print, a picture, a pattern, a shape, a size or a piece gives no colour - even when what it pictures has a colour of its own; this comes before every rule after it. Inside one part, a single name that fuses two different colours (the wanted colour next to a word that is itself the name of a colour), or a colour and a metal, is a different colour: other. The wanted colour's own word next to words that give no colour (a thing, a flavour, a scent, a model or a style) still gives the wanted colour. A part with no colour word in it gives no colour: none - and so does a scent, a flavour, a fruit, a flower, a plant or a stone named alone, whatever colour that thing tends to have.
3. The variant's words describe the exact item sold, so a material they give is the item's material, whatever the title says.
3a. When a fact of the listing gives that same word as the item's pattern, print or design, the word in the variant's name pictures that design and gives no colour: none.
4. Mark only the property asked about: sizes, codes, counts and other details are no values of it. A word cut short or misspelled (letters missing, swapped or changed) gives no value of the property: none.
5. A name that gives two materials of the item is among. A material given for a part of the item itself (its handle, strap or base) is the item's material: only. A material given just for the thing the item fits or goes with (a holder for a <material> thing) is none for the item.
Give every text its mark, in the order given."""

SEAT_NAMES = ModelSeat('names', 'What each text names for one property.', NAMES_INSTRUCTIONS, NAMES_SCHEMA, 4096, (GLM_FLASH, GLM_FLASH, GLM))

RANK_SCHEMA = Schema.fields({
    "values": {"type": "array", "description": "One entry per listing, in order.", "items": Schema.fields({
        "n": {"type": "integer", "description": "The listing's number."},
        "words": {"type": "string", "description": "The listing's own words the figure is read from, exactly as written; empty when none."},
        "figure": {"type": ["number", "null"], "description": "The figure as a plain number in the unit; null when the words state none."}},
        ["n", "words", "figure"])},
    "better": {"type": "string", "enum": ["higher", "lower"], "description": "Whether a higher or a lower figure is better for this priority."},
    "unit": {"type": "string", "description": "The one unit every figure is written in (empty for a plain count)."}}, ["values", "better", "unit"])

RANK_INSTRUCTIONS = """You read store listings for a shopping assistant. A shopper said what makes one fitting item better than another: their priority. For each listing, read the figure this priority is about from the listing's own words, for the exact variant that would be ordered. The shopper trusts the assistant only if what it reads is what the page says: never assume, guess or fill in.

WHAT YOU ARE GIVEN
The item, the shopper's priority, sometimes the unit every figure must be written in, then numbered listings: the title, the variant's options, the price, the shelf, the brand and the facts.

WHAT YOU RETURN
- values: an entry for each listing, in order: n is its number; words are the listing's own words you read the figure from, exactly as written (empty when its words state no such figure); figure is that figure as a plain number in the unit, or null when the words state none.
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

SEAT_RANK = ModelSeat('rank', "Each listing's figure for the shopper's priority.", RANK_INSTRUCTIONS, RANK_SCHEMA, 4096, (GLM_FLASH, GLM_FLASH, GLM))

RANK_LATE_INSTRUCTIONS = RANK_INSTRUCTIONS[:RANK_INSTRUCTIONS.rindex("\nOne entry per listing.")] + """
8. These listings show every fact they have, not just the few nearest the priority: a fact whose label names the measure counts wherever it stands, however many facts surround it.
9. Take a figure only if the listing writes it itself and puts after it a unit of the priority's own measure (a count needs a word for pieces or packs). Never work one out - not a volume out of the side lengths or a box size, not a power from a voltage, nothing calculated from another measure's figures - and a figure whose unit belongs to another measure is not the priority's: for all of these, none.
One entry per listing."""

SEAT_RANK_LATE = ModelSeat('rank', "Each listing's figure for the shopper's priority.", RANK_LATE_INSTRUCTIONS, RANK_SCHEMA, 4096, (GLM_FLASH, GLM_FLASH, GLM))

DECIDE_SCHEMA = Schema.fields({
    "requirements": {"type": "array", "description": "Every requirement on the item itself that holds now, one entry each, with every candidate sorted under it.", "items": {
        "type": "object", "properties": {
            "requirement": {"type": "string", "description": "'<property>: <value>' in the shopper's words. A property of the item itself only: never the price, the spending limit, the stock, the store's category, the shopper's priority between fitting items, or why or for whom the shopper buys."},
            "stated_by": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words state this value for the variant that would be ordered."},
            "missed_by": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words state another value for this property, or say nothing that states it."},
            "unclear_in": {"type": "array", "items": {"type": "integer"}, "description": "The numbers of the candidates whose words leave it open (the value listed among others, two places on the page disagreeing)."}},
        "required": ["requirement", "stated_by", "missed_by", "unclear_in"]}},
}, ["requirements"])

DECIDE_INSTRUCTIONS = """You are the last check a shopping assistant runs before it orders. A shopper asked for one item; while the assistant searched, the shopper answered its questions and sent more lines. Below you get the shopper's words in the order they came, the assistant's notes on those words, and the store listings the assistant could put in the cart at this moment. Your job has two parts: write down each requirement the shopper's words place on the item, and, for each requirement, place every candidate in one of three lists - its page gives the value (stated_by), its page does not give it (missed_by), or its page leaves it open (unclear_in). The assistant picks its order from these lists. An order is right only when the item meets each requirement the shopper set: a single requirement misread or left out makes it wrong. Go by what the words actually say, and take no value the words do not give - not by assuming, guessing or filling a gap.

THE INPUT - each part is wrapped in a tag of its own
- <shopper_words> is the sole authority on what the shopper wants.
  - <request> holds the request in its first form; all requirements begin there.
  - <conversation> holds each <turn> where the shopper spoke, oldest first. Inside a turn, <assistant> is the assistant's message (a question or a reply) and <shopper> is what the shopper wrote back. A shopper line either answers the question of the same turn or brings something new. A later line alters the request only to the extent its own words do; if two lines conflict, the later one counts.
- <assistant_notes> is the assistant's summary of those words: the <item>, every <requirement>, the current <spending_limit>, the <priority> for choosing among items that fit, and any <set_aside> wish. Compare each note with <shopper_words>; wherever the two differ, follow the shopper's words.
- <candidates> holds numbered <candidate> listings. Each shows a <title>, <brand> and <shelf>; the <variant_to_order> with its <options>, <price> and <stock> as last read; the store's <facts> for the listing; and its <other_variants>. At the last reading every candidate was in stock and inside the spending limit.

THE OUTPUT
- requirements: a single entry for each requirement on the item. Write it as '<property>: <value>', then put each candidate's number into exactly one of stated_by, missed_by or unclear_in.

CORE RULES
1. ALWAYS place every candidate number under every requirement exactly once - in stated_by, missed_by or unclear_in. Leave none out.
2. Judge a candidate only by its own words shown here: its options, its facts and its title. A value comes from those words alone; the item's name, its brand, or what that sort of item normally is or has give no value.
3. Before you place a candidate, find the words on its page that speak to the property - an option, a fact whose label names the property, the title. Then place it from those words alone: stated_by when they give the value; unclear_in when they leave it open; missed_by when they give another value or when no such words exist. A value the words do not give is missing, not assumed.
4. Only a candidate in stated_by under every requirement fits. If none fits, the assistant orders nothing - that case is taken care of for you - so keep the lists strict instead of pulling a near candidate in.

STEP 1 - WHICH REQUIREMENTS STAND AT THE END
Begin with the request, then go through the shopper's lines in order, updating the list after each one. What remains after the last line is your list; it covers the item itself only.
 a. From the request: each detail it gives about the item - its material, colour, pattern, shape, style, finish, kind or type; an amount together with its unit (capacity; size, length, weight or strength; the number of pieces in it); and anything it must fit, match, include or contain.
 b. An answer: each value the shopper gave in reply to a question becomes a requirement. An answer removes nothing unless its words say so.
 c. Name versus value: neither the name of a property (nor any word of that name) nor the item's own name repeated is a value. When a line names something along with the property or kind it belongs to, the thing named is that property's value.
 d. A second value: when the shopper asks for one more value for a property that already has one (one more style, concern or feature), keep both, each as a separate entry.
 e. A replacement: when a line sets a new value where an old one stood (instead, forget, change, switch, replace, no longer, rather than), drop that single old value, add the new one, and touch nothing else.
 f. An addition: when a line says the item must have or be something as well, add it.
 g. A withdrawal: a value taken back with nothing put in its place is dropped.
 h. Two wishes in doubt: when the request doubts that one item can offer both of two wishes, the wish the shopper called more important is a requirement and the other is not; if the shopper said both, both are; before the shopper says, neither is.
 These are never requirements, and an entry for one is wrong, because the assistant handles each of them itself: the kind of item (the store's shelf settles that); the price or spending limit; being in stock, available or ready; the store's category or shelf; the priority for choosing among items that fit (most, least, largest, cheapest of something); why or for whom the shopper buys; a wish set aside.

STEP 2 - PLACE EACH CANDIDATE, ONE REQUIREMENT AT A TIME, for the very variant that would be ordered
 Which words decide, in this order of trust:
  1. The options of the variant itself. They settle a colour, a size, a count or an amount, and they win over the title and over a fact filled in for the listing as a whole (a title often names the colours or sizes of all its variants).
  2. A fact whose label names the property, when it holds a single value. For what the item fits, its type, style, feature, scent, flavour or ingredient, such a fact outranks both options and title: if its value differs, the candidate goes to missed_by, no matter what the options or title show.
  3. The title. It counts only for the material, a count or an amount, and solely if neither an option nor a fact addresses that property; it then gives the value, even when that material is the material of a single part of the item. For a colour, type, style or feature, the title on its own leaves the value open.
 Into stated_by, when the words give the value:
  - the identical word, a different accepted spelling, or a simple synonym; a misspelt word (letters dropped or swapped) is unclear rather than stated;
  - an amount: the same quantity written in another unit or notation after an exact conversion (a rounded nearby figure is a different quantity), or a range written for this variant that contains it; a deal (buy <n> take <m>, or its short form) is never a count of pieces, '<n> in 1' is never <n> pieces, and a figure for another measure of the item (an opening, cut-out, hole or thread) or for a part sold with it is never the amount;
  - a colour: the colour itself or any of its shades (a light, dark, pale or deep one); the colour preceded by a shade word from its own family; or a shade from that family named by itself. The colour's word in the options stays a stated colour beside words that are not colours (an object, flavour, scent or model), and so does the colour's word joined to what the item emits or leaves when used (its glow, its mark): that colour belongs to the variant;
  - a material: named by the options, by the fact for that property, or by the title where source 3 permits it.
 Into missed_by, when the words do not give the value:
  - the options show a different value of the property (another colour, size, count or amount), or the fact for the property holds a different value;
  - the wanted colour fused in one name with a colour from another family or with a metal; the wanted colour preceded by a colour from another family; two colours next to each other: each of these is a different colour;
  - a figure that is another variant's: the options of some other variant show the wanted value while those of this variant show something else;
  - in a measurement of several dimensions (length x width x height), each figure gives only its own dimension;
  - a value said only about something else - an accessory, a free gift, the packaging, another piece of a set, or what the item works with (a value said about a part of the item itself - its handle, strap or base - counts for the item);
  - a value said only by a fact for a different property: a fact gives a value only for the property its own label names;
  - no words on the page give it.
 Into unclear_in, when the words leave it open:
  - the fact for the property lists several values including the wanted one, and nothing else on the page tells which this item has;
  - the title gives more than one amount or count, one per variant it covers, while the options do not tell which is this one;
  - a colour, type, style or feature found only in the title (source 3);
  - the title names the item with one value of the property while its fact or options give another (say, the fact names one material and the title a different one);
  - the page names a narrower kind within the wanted value, but not the wanted word itself - stores may not file every narrower kind beneath the broader one.

STEP 3 - CHECK THE LISTS
Under each requirement, each candidate number appears once and only once. Only a candidate in stated_by under every requirement is chosen, so stay strict: when unsure, unclear_in."""

SEAT_DECIDE = ModelSeat('decide', "Every requirement on the item, with the candidates that state it.", DECIDE_INSTRUCTIONS, DECIDE_SCHEMA, 16384,
                          (GLM_FULL, GLM_FULL, GLM_FLASH_HARD))

STORE_SCHEMA = Schema.fields({
    "marks": Schema.strings("One entry per store entry, in the order shown: '<number> <same|kind|other|unclear>'."),
}, ["marks"])

STORE_INSTRUCTIONS = """You read a store's own words for a shopping assistant. A shopper requires one value for one property of an item. Stores write a value in their own words - another spelling, a synonym, a technical word, an abbreviation, a specific kind of it, the same amount in another unit - and the assistant can find and check listings only by the words the store actually uses. You are given the entries this store's listings use for that property (fact entries and the names of variants) and you say which of them state the wanted value.

WHAT YOU ARE GIVEN
The item, the property, the wanted value, the shopper's words that set it, and numbered store entries.

WHAT YOU RETURN
- marks: an entry for each store entry, in the order shown, '<number> <mark>':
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

SEAT_STORE = ModelSeat('store_words', "Which of the store's entries state a required value.", STORE_INSTRUCTIONS, STORE_SCHEMA, 8192, (GLM_FLASH, GLM_FLASH, GLM))


class Judge(Part):
    def __init__(self) -> None:
        self.verdicts: Dict[Key, Dict[str, Any]] = {}
        self.late_read: Set[Key] = set()
        self.judged_under, self.judged_count, self.judge_room = "", 0, JUDGE_LIMIT

    def settle(self) -> None:
        if self.clock.overdue() and self.verdicts:
            return
        shelf_words = set(Text.label_key(self.catalog.named_shelf()).split())

        kinds = [set(Text.label_key(part).split()) for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", Text.lowered(self.catalog.named_shelf())) if Text.label_key(part).strip()]

        def beyond_the_shelf(held: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            kept = []
            for r in held:
                words = set(Text.label_key(r["value"]).split())
                picks_a_kind = len(kinds) >= 2 and any(words <= kind for kind in kinds) and not all(kind <= words for kind in kinds)
                if picks_a_kind or not (r.get("stated") and shelf_words and words <= shelf_words):
                    kept.append(r)
            return kept
        self.order.requirements = beyond_the_shelf(self.order.requirements)
        self.order.opening = beyond_the_shelf(self.order.opening)
        self.matcher.read_units()
        self.name_check()
        self.judge_anew()
        for key in self.sieve.candidates():
            if key not in self.verdicts:
                in_shelf = self.catalog.in_category(self.catalog.pages[key[0]])
                met = [self.matcher.settled(key, r) or (self.matcher.lenient and self.matcher.plain(key, r) >= 1) for r in self.order.requirements]
                self.verdicts[key] = {"kind_ok": in_shelf, "met": met, "by": "words"}

    def judge_anew(self) -> None:
        units, named = self.matcher.unit_version, len(self.matcher.named_as)
        stamp = json.dumps([self.order.requirements, self.order.priority, self.matcher.lenient, named, units], sort_keys=True)
        if stamp != self.judged_under:
            self.verdicts, self.judged_under = {}, stamp

    def ask_reader(self) -> None:
        open_keys = [k for k in self.verdicts if self.sieve.affordable(k) and self.verdicts[k].get("by") == "words" and self.verdicts[k].get("kind_ok")
                     and not self.sieve.fits_words(k) and not any(self.matcher.plain(k, r) == -1 for r in self.order.requirements)]
        open_keys.sort(key=lambda k: -sum(self.matcher.plain(k, r) for r in self.order.requirements))
        batch = open_keys[:JUDGE_CARDS]
        if not batch or not self.desk.can_think() or self.judged_count >= self.judge_room:
            return
        self.judged_count += len(batch)
        wanted = "\n".join(f"{i}. {r['property']}: {r['value']}" for i, r in enumerate(self.order.requirements, start=1)) or "(none beyond the kind of thing)"
        text = (f"The shopper's own words, in order (what each requirement means):\n{self.episode.shopper_words()}\n\n"
                f"The shopper wants: {self.order.item}\nRequirements, in order:\n{wanted}\n"
                + (f"Priority between fitting items: {self.order.priority}\n" if self.order.priority else "")
                + "\nListings:\n" + "\n".join(self.card(i, key) for i, key in enumerate(batch, start=1)))
        answer = self.desk.ask(SEAT_JUDGE, text) or {}
        entries = [e for e in answer.get("listings") or [] if isinstance(e, dict)]
        said_by: Dict[Key, Tuple[List[bool], List[str]]] = {}
        for entry in entries:
            try:
                number = int(entry.get("n"))
            except (TypeError, ValueError):
                continue
            if not 1 <= number <= len(batch):
                continue
            key = batch[number - 1]
            checks: Dict[int, Dict[str, Any]] = {}
            for check in entry.get("checks") or []:
                try:
                    checks.setdefault(int(check.get("requirement")), check)
                except (AttributeError, TypeError, ValueError):
                    continue
            said = [str((checks.get(i) or {}).get("stated") or "").upper().startswith("Y") for i in range(1, len(self.order.requirements) + 1)]
            met = [self.matcher.settled(key, r) or (said[i] and self.matcher.plain(key, r) != -1 and self.matcher.kind(r) != "colour"
                                                    and (not re.search(r"\d", r["value"]) or self.sieve.figure_on_page(key, r)))
                   for i, r in enumerate(self.order.requirements)]
            kind_ok = str(entry.get("kind") or "").upper().startswith("K")
            self.verdicts[key] = {"kind_ok": kind_ok, "met": met, "by": "reader"}
            said_by[key] = (said, [str((checks.get(i) or {}).get("words") or "") for i in range(1, len(self.order.requirements) + 1)])
            if kind_ok and said and all(said):
                places = [self.word_place(key, str((checks.get(i) or {}).get("words") or "")) for i in range(1, len(self.order.requirements) + 1)]
                self.verdicts[key].update({"where": [w for w, _ in places], "words": [t for _, t in places]})
        self.recheck_words(batch, said_by)
        for key in batch:
            if self.verdicts[key].get("by") == "words":
                self.verdicts[key]["by"] = "reader"
        self.session.note(f"reader judged {len(batch)}: " + " | ".join(
            f"{e.get('n')} {e.get('kind')} " + "".join(str(c.get('stated') or '?')[:1] for c in e.get('checks') or [] if isinstance(c, dict)) for e in entries)[:260])
        self.planner.add_queries(answer.get("queries") or [])

    def met_by_reader(self, key: Key, said: List[bool]) -> List[bool]:
        return [self.matcher.settled(key, r) or (said[i] and self.matcher.plain(key, r) != -1 and self.matcher.kind(r) != "colour"
                                                 and (not re.search(r"\d", r["value"]) or self.sieve.figure_on_page(key, r)))
                for i, r in enumerate(self.order.requirements)]

    def recheck_words(self, batch: List[Key], said_by: Dict[Key, Tuple[List[bool], List[str]]]) -> None:
        for i, requirement in enumerate(self.order.requirements):
            if self.matcher.kind(requirement) == "colour" or re.search(r"\d", requirement["value"]):
                continue
            keys = [k for k in batch if k in said_by and (self.verdicts.get(k) or {}).get("kind_ok") and not said_by[k][0][i]
                    and not self.matcher.settled(k, requirement) and self.matcher.plain(k, requirement) != -1]
            for at in range(0, len(keys), RECHECK_CARDS):
                if not self.desk.can_think():
                    return
                part = keys[at:at + RECHECK_CARDS]
                text = (f"The shopper wants: {self.order.item}\nRequirement: {requirement['property']}: {requirement['value']}\n"
                        f"The shopper's words for it:\n{self.words_for(requirement)}\n\nListings:\n"
                        + "\n".join(self.focused_card(n, k, requirement) for n, k in enumerate(part, start=1)))
                answer = self.desk.ask(SEAT_JUDGE_ONE, text) or {}
                for entry in answer.get("listings") or []:
                    try:
                        number = int(entry.get("n"))
                    except (AttributeError, TypeError, ValueError):
                        continue
                    if not 1 <= number <= len(part) or not str(entry.get("stated") or "").upper().startswith("Y"):
                        continue
                    key = part[number - 1]
                    said, words = said_by[key]
                    said[i], words[i] = True, str(entry.get("words") or "")
                    self.verdicts[key]["met"] = self.met_by_reader(key, said)
                    if all(said):
                        places = [self.word_place(key, w) for w in words]
                        self.verdicts[key].update({"where": [w for w, _ in places], "words": [t for _, t in places]})
                self.session.note(f"reader read {requirement['property']} again on {len(part)}: "
                                  + " ".join(f"{e.get('n')}{str(e.get('stated') or '?')[:1]}" for e in answer.get("listings") or [] if isinstance(e, dict)))

    def words_for(self, requirement: Dict[str, Any]) -> str:
        lines = self.episode.shopper_words().split("\n")
        wanted = Text.stems(requirement["value"])
        said = [line for line in lines if wanted and wanted <= Text.stems(line)]
        return "\n".join(said or lines[:1])

    def focused_card(self, number: int, key: Key, requirement: Dict[str, Any]) -> str:
        page = self.catalog.pages[key[0]]
        named_words, value_words = Text.name_words(requirement["property"]), Text.stems(requirement["value"])
        close, other = [], []
        for label, value in (page.get("facts") or {}).items():
            if Text.name_words(label) & named_words or Text.stems(value) & value_words:
                close.append(f"{label} = {str(value)[:110]}")
            else:
                other.append(f"{label} = {str(value)[:40]}")
        card = (f"[{number}] title: {str(page.get('title') or '')[:150]} | options: {self.catalog.variant_of(key).get('options') or '-'} | "
                f"facts: {'; '.join(close + other[:3]) or '-'}")
        named = self.matcher.named_facts(page, requirement)
        if named:
            card += " || the fact named for it: " + "; ".join(f"{label} = {value[:110]}" for label, value in named)
        return card

    def word_place(self, key: Key, words: str) -> Tuple[str, str]:
        page = self.catalog.pages.get(key[0]) or {}
        facts = {str(label): str(value) for label, value in (page.get("facts") or {}).items()}
        text = words.strip()
        written = re.match(r"\s*([^=]{1,60}?)\s*=\s*(.+?)\s*$", text)
        if written and written.group(1) in facts:
            return written.group(1), written.group(2)
        lowered = Text.lowered(text)
        if lowered and lowered in Text.lowered(self.catalog.variant_of(key).get("options")):
            return "options", text
        label = next((label for label, value in facts.items() if lowered and lowered in Text.lowered(value)), None)
        return (label, text) if label else ("title", text)

    def card(self, number: int, key: Key, *, all_facts: bool = False) -> str:
        page = self.catalog.pages[key[0]]
        width = 60 if all_facts else 36
        named_words = {w for r in self.order.requirements for w in Text.name_words(r["property"])} | Text.name_words(self.order.priority)
        value_words = {w for r in self.order.requirements for w in Text.stems(r["value"])}
        close, other = [], []
        for label, value in (page.get("facts") or {}).items():
            if Text.name_words(label) & named_words or Text.stems(value) & value_words:
                close.append(f"{label} = {str(value)[:110]}")
            else:
                other.append(f"{label} = {str(value)[:width]}")
        if not all_facts:
            other = other[:5]
        facts = "; ".join(close + other)
        for position, requirement in enumerate(self.order.requirements, start=1):
            named = self.matcher.named_facts(page, requirement)
            if named:
                facts += f" || the fact named for requirement {position}: " + "; ".join(f"{label} = {value[:110]}" for label, value in named)
        price = (self.catalog.stock.get(key) or {}).get("price")
        return (f"[{number}] title: {str(page.get('title') or '')[:150]} | options: {self.catalog.variant_of(key).get('options') or '-'} | price: {price} | "
                f"category: {' > '.join(str(x) for x in (page.get('category_path') or [])[-2:])} | brand: {page.get('brand') or '-'} | facts: {facts or '-'}")

    def name_check(self) -> None:
        for requirement in self.order.requirements:
            kind = self.matcher.kind(requirement)
            if kind not in ("colour", "material") or not self.desk.can_think() or self.matcher.name_checks >= 10:
                continue
            others = [r for r in self.order.requirements if r is not requirement]
            waiting = []
            for key in self.sieve.candidates():
                tag = (key, requirement["property"], requirement["value"])
                if tag in self.matcher.named_as or any(self.matcher.plain(key, r) < 1 for r in others):
                    continue
                page = self.catalog.pages.get(key[0]) or {}
                options = str(self.catalog.variant_of(key).get("options") or "").strip()
                if kind == "colour":
                    texts = [f"variant: {options}" if options else f"title: {str(page.get('title') or '')[:150]}"]
                else:
                    texts = [f"title: {str(page.get('title') or '')[:150]}"] + ([f"variant: {options}"] if options else [])
                waiting.extend((tag, text) for text in texts)
            waiting = waiting[:16]
            if not waiting:
                continue
            self.matcher.name_checks += 1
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
                    if not word or not 1 <= at <= len(waiting):
                        continue
                    tag, text = waiting[at - 1]
                    named = "other" if kind != "colour" and word.group(1) == "shade" else word.group(1)
                    if tag not in self.matcher.named_as or named != "none" and text.startswith("variant: "):
                        self.matcher.named_as[tag] = named
            for tag in dict.fromkeys(tag for tag, _ in waiting):
                if tag not in self.matcher.named_as:
                    self.matcher.named_as[tag] = "unread"
            self.matcher.read_cache.clear()
            self.session.note(f"names {requirement['value']}: " + " ".join(f"{i}:{self.matcher.named_as[tag]}" for i, (tag, _) in enumerate(waiting, start=1))[:240])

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

    def rank_by_priority(self, every: bool = False) -> None:
        if not self.order.priority or self.sieve.priced_priority():
            return
        rounds = 4 if every else 1
        late = self.episode.stand_in is not None
        for _ in range(rounds):
            fitting = self.sieve.ranked()
            if late:
                self.sieve.bar_requirement_unit(fitting)
            keys = [k for k in fitting if not self.figure_settled(k, late)][:JUDGE_CARDS]
            spent = len(self.sieve.figures) >= self.sieve.figure_room + len(self.late_read)
            if not keys or not self.desk.can_think() or spent or (len(fitting) < 2 and not every):
                return
            self.read_figures(keys, late)

    def figure_settled(self, key: Key, late: bool) -> bool:
        return key in (self.late_read if late else self.sieve.figures) or (key[0] in self.catalog.pages and self.sieve.counted_figure(key)[0])

    @staticmethod
    def values_written(values: Any) -> Any:
        if not isinstance(values, list):
            return values
        out = []
        for entry in values:
            if not isinstance(entry, dict):
                out.append(entry)
                continue
            figure = entry.get("figure")
            if isinstance(figure, str):
                found = re.search(r"-?\d+(?:\.\d+)?", figure)
                figure = float(found.group(0)) if found else None
            words = " ".join(str(entry.get("words") or "").split())
            out.append(f"{entry.get('n')} none" if not isinstance(figure, (int, float)) or isinstance(figure, bool)
                       else f'{entry.get("n")} {float(figure):g} "{words}"')
        return out

    def read_figures(self, keys: List[Key], late: bool = False) -> None:
        text = self.rank_question(keys, late, self.sieve.barred_unit)
        answer = self.desk.ask((SEAT_RANK, SEAT_RANK_LATE)[late], text) or {}
        given, barred = self.values_written(answer.get("values")), self.sieve.barred_unit
        if late:
            self.late_read |= set(keys)
            if not given:
                return
            for held in (self.sieve.figure_words, self.sieve.figures):
                for key in set(keys).intersection(held):
                    del held[key]
        better = str(answer.get("better") or "").lower()
        if better in ("higher", "lower"):
            self.sieve.better = better
        said = answer.get("unit")
        if isinstance(said, str) and not self.sieve.figure_unit:
            first = re.search(r"[a-z]+", Text.lowered(said))
            word = Text.unit_word(first.group(0) if first else "")
            if not barred or not Text.same_unit(word, barred[0]):
                self.sieve.figure_unit = re.sub(r"\s+", " ", said).strip()[:20]
        values = re.split(r"[\n;]+", given) if isinstance(given, str) else (given or [])
        entries = self.in_order([str(entry) for entry in values], len(keys))
        numbered = [re.match(r"\s*\[?(\d+)\]?\W+(-?\d+(?:\.\d+)?)", entry) for entry in entries]
        if not any(numbered) and len(entries) == len(keys):
            for key, entry in zip(keys, entries):
                bare = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*", entry)
                if bare:
                    self.sieve.figures[key] = float(bare.group(1))
        else:
            for found, entry in zip(numbered, entries):
                at, figure = (int(found.group(1)), found.group(2)) if found else (0, None)
                quoted = re.search(r'"(.{1,80})"\s*$', entry) or re.search(r'"(.{1,80})"', entry)
                alone = re.match(r"\s*(-?\d+(?:\.\d+)?)", entry) if len(keys) == len(entries) == 1 and quoted else None
                if not 1 <= at <= len(keys) and alone and Text.says_amount(quoted.group(1), float(alone.group(1))):
                    at, figure = 1, alone.group(1)
                if not 1 <= at <= len(keys):
                    continue
                key = keys[at - 1]
                if quoted and self.sieve.figure_unit and not Text.shows_amount(quoted.group(1), self.sieve.figure_unit):
                    page = self.catalog.pages.get(key[0]) or {}
                    texts = [page.get("title"), self.catalog.variant_of(key).get("options")] + [f"{label} {value}" for label, value in (page.get("facts") or {}).items()]
                    if not Text.unit_elsewhere(quoted.group(1), texts, self.sieve.figure_unit) and not self.unit_labelled(key, float(figure)):
                        self.sieve.figures[key] = None
                        continue
                self.sieve.figures[key] = float(figure)
                if quoted:
                    self.sieve.figure_words[key] = quoted.group(1)
        for key in keys:
            self.sieve.figures.setdefault(key, None)
        self.session.note(f"ranked by {self.order.priority!r}{' (all facts)' if late else ''}: " + " ".join(entry[:14] for entry in entries)[:200])

    def unit_labelled(self, key: Key, number: float) -> bool:
        unit = re.findall(r"[a-z]+", Text.lowered(self.sieve.figure_unit))
        for label, value in ((self.catalog.pages.get(key[0]) or {}).get("facts") or {}).items():
            ends = re.findall(r"[a-z]+", Text.lowered(label))
            if unit and len(ends) >= 2 and Text.same_unit(ends[-1], unit[0]) and any(float(n) == number for n in re.findall(r"\d+(?:\.\d+)?", str(value))):
                return True
        return False

    def rank_question(self, keys: List[Key], late: bool, barred: Tuple[str, ...]) -> str:
        head = [f"Item: {self.order.item}", f"The shopper's priority: {self.order.priority}"]
        unit = self.sieve.figure_unit
        if unit:
            head.append(f"Write every figure in this unit, as for the listings read before: {unit}")
        if barred:
            head.append(f"Figures in {barred[0]} give the required {barred[1]}, not the priority: write none in that unit.")
        cards: List[str] = []
        for key in keys:
            cards.append(self.card(len(cards) + 1, key, all_facts=late))
        return "\n".join(head) + "\n\nListings:\n" + "\n".join(cards)


CART_DUE_TENTHS, CART_KEPT_PART, CART_GRACE, CART_BACKUPS = 3, 3, 3, 6

NEAR_TURNS = 4


class Episode(Part):
    def __init__(self, problem: Dict[str, Any]) -> None:
        clock = Clock()
        session = StoreSession(problem)
        catalog = Catalog()
        desk = ModelDesk(session.spread)
        order = Order(session.query)
        reader, planner, interviewer = Reader(), SearchPlanner(), Interviewer()
        matcher, sieve, judge = Matcher(), Sieve(), Judge()
        self.words_nearby, self.near_kept, self.near_tried = {}, {}, False
        self.stand_in: Optional[Key] = None
        self.stand_in_turn, self.values_at_cart = 0, []
        self.no_fit, self.cart_grace = False, 0
        self.early_stop = self.no_early_stop = False
        self.dug_early = self.looked_past_cart = self.beyond_opened = False
        self.check_marks: Dict[Key, str] = {}
        self.named_nearest: Optional[Key] = None
        self.over_noted = False
        self.within_noted = False
        self.looked_under = ""
        self.marks_under = ""
        self.decide_asks = 0
        self.decided: Dict[str, Tuple[Optional[Key], bool]] = {}
        self.decide_hunted = False
        self.late_opens = 0
        self.near_opens = 0
        self.record_repairs = 0
        self.store_asks = 0
        self.store_asked: Dict[Tuple[str, str], Set[str]] = {}
        self.swept: Dict[str, int] = {}
        for part in (session, catalog, desk, order, reader, planner, interviewer, matcher, sieve, judge, self):
            part.wire(clock, session, catalog, desk, order, reader, planner, interviewer, matcher, sieve, judge, self)

    def shopper_lines(self) -> List[Tuple[str, str]]:
        out = []
        for entry in self.session.dialogue:
            wrote = " ".join(str((a.get("args") or {}).get("content") or "").strip() for a in entry.get("tool_calls") or [] if a.get("name") == "message").strip()
            result = entry.get("environment_result")
            said = result.get("user_message") if isinstance(result, dict) else None
            line = str(said.get("content") or "").strip() if isinstance(said, dict) else ""
            if line:
                out.append((wrote, line))
        return out

    def shopper_words(self) -> str:
        out = [f'Request: "{self.order.request}"']
        try:
            for number, (wrote, line) in enumerate(self.shopper_lines(), start=1):
                out.append(f'{number}. ' + (f'The assistant wrote: "{wrote[:400]}" - the shopper: "{line[:600]}"' if wrote else f'The shopper: "{line[:600]}"'))
        except Exception:
            pass
        return "\n".join(out)

    @staticmethod
    def tag_safe(text: Any, limit: int) -> str:
        return " ".join(str(text or "").split())[:limit].replace("<", "(").replace(">", ")")

    def tagged_words(self) -> str:
        out = [f"<request>{self.tag_safe(self.order.request, 2000)}</request>"]
        turns = []
        try:
            for number, (wrote, line) in enumerate(self.shopper_lines(), start=1):
                said = f"<assistant>{self.tag_safe(wrote, 400)}</assistant>" if wrote else ""
                turns.append(f'<turn number="{number}">{said}<shopper>{self.tag_safe(line, 600)}</shopper></turn>')
        except Exception:
            turns = []
        out.append("<conversation>" + ("\n" + "\n".join(turns) + "\n" if turns else "") + "</conversation>")
        return "\n".join(out)

    def listing_text(self, number: int, key: Key) -> str:
        page = self.catalog.pages.get(key[0]) or {}
        seen = self.catalog.stock.get(key) or {}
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
        safe = self.tag_safe
        return (f'<candidate number="{number}">\n'
                f"<title>{safe(page.get('title'), 200)}</title> <brand>{safe(page.get('brand') or '-', 80)}</brand> <shelf>{safe(shelf or '-', 120)}</shelf>\n"
                f"<variant_to_order><options>{safe(variant.get('options') or '-', 160)}</options> <price>{seen.get('price', variant.get('price'))}</price> "
                f"<stock>{'sold out' if seen.get('in_stock') is False else 'in stock'}</stock></variant_to_order>\n"
                f"<facts>{safe(facts or '-', 1500)}</facts>" + (f"\n<other_variants>{safe('; '.join(others[:10]), 800)}</other_variants>" if others else "")
                + "\n</candidate>")

    def decide(self, candidates: List[Key]) -> Tuple[Optional[Key], bool]:
        choice: Tuple[Optional[Key], bool] = (None, False)
        try:
            choice = self._decide(candidates)
        except Exception as exc:
            self.session.note(f"decide stopped: {type(exc).__name__}: {exc}")
        return choice

    def _decide(self, candidates: List[Key]) -> Tuple[Optional[Key], bool]:
        keys = [k for k in dict.fromkeys(candidates) if k in self.judge.verdicts and self.sieve.on_sale(k)][:DECIDE_CARDS]
        if not keys or self.decide_asks >= DECIDE_LIMIT + DECIDE_SPARE or self.clock.now() > DECIDE_STOP or not self.desk.can_think():
            return None, False
        stamp = json.dumps(["%s::%s" % k for k in keys] + [self.order.requirements, self.order.budget, len(self.session.dialogue)], sort_keys=True, default=str)
        if stamp in self.decided:
            return self.decided[stamp]
        self.decide_asks += 1
        held = self.order.requirements
        safe = self.tag_safe
        notes = [f"<item>{safe(self.order.item, 120)}</item>"]
        notes += [f"<requirement>{safe(r['property'], 60)} = {safe(r['value'], 80)}</requirement>" for r in held] or ["<requirement>(none)</requirement>"]
        notes.append(f"<spending_limit>{self.order.budget if self.order.budget is not None else 'none'}</spending_limit>")
        if self.order.priority:
            notes.append(f"<priority>{safe(self.order.priority, 160)}</priority>")
        aside = [r for r in self.order.set_aside if not any(Reader.same_value(r["value"], x["value"]) for x in self.order.requirements)]
        if aside:
            notes += [f"<set_aside>{safe(r['property'], 60)} = {safe(r['value'], 80)}</set_aside>" for r in aside]
        text = (f"<shopper_words>\n{self.tagged_words()}\n</shopper_words>\n\n"
                "<assistant_notes>\n" + "\n".join(notes) + "\n</assistant_notes>\n\n"
                "<candidates>\n" + "\n".join(self.listing_text(i, k) for i, k in enumerate(keys, start=1)) + "\n</candidates>")
        answer = self.desk.ask(SEAT_DECIDE, text)
        if not answer or not self.checked_requirements(answer):
            answer = self.desk.ask_agreed(SEAT_DECIDE, text, self.decide_key, merge=self.decide_merge) or {}
        listed = self.checked_requirements(answer)
        marks: Dict[int, str] = {}
        for number in range(1, len(keys) + 1):
            if any(number in missed for _, _, missed in listed):
                marks[number] = "N"
            elif listed and all(number in stated for _, stated, _ in listed):
                marks[number] = "Y"
            else:
                marks[number] = "?"
        result: Tuple[Optional[Key], bool] = (None, False)
        if listed:
            self.marks_under = self.marks_stamp()
            self.check_marks = {key: marks[number] for number, key in enumerate(keys, start=1)}
            if (marks[1] == "Y" or (marks[1] == "?" and not any(m == "Y" for m in marks.values())) or self.firm_misses(keys[0], listed)
                    or (marks[1] == "?" and (self.options_settle(keys[0], listed) or self.firm_misses(keys[0], listed, left_open=True)))):
                result = (keys[0], False)
            elif marks[1] == "?":
                fitting = set(self.sieve.ranked())
                least = self.sieve.trust(keys[0]) - 1e-9
                after = next((n for n in range(2, len(keys) + 1) if marks[n] == "Y" and keys[n - 1] in fitting and self.sieve.trust(keys[n - 1]) >= least), None)
                result = (keys[after - 1] if after else keys[0], False)
            else:
                fitting = [k for k in keys if k in set(self.sieve.ranked())]
                after = next((n for n in range(2, len(keys) + 1) if marks[n] == "Y" and keys[n - 1] in fitting), None)
                if after is None and not fitting:
                    after = next((n for n in range(2, len(keys) + 1) if marks[n] == "Y"), None)
                    bar = self.sieve.spoken_misses(keys[0])
                    after = after or next((n for n in range(2, len(keys) + 1) if marks[n] == "?" and self.sieve.spoken_misses(keys[n - 1]) <= bar), None)
                result = (keys[after - 1], False) if after else (None, True)
        self.session.note(f"decide: {''.join(marks.get(n, '-') for n in range(1, len(keys) + 1))} over {[t for t, _, _ in listed]}")
        if listed:
            self.repair_record([t for t, _, _ in listed])
        self.decided[stamp] = result
        return result

    def marks_stamp(self) -> str:
        record = dict(requirements=self.order.requirements, budget=self.order.budget)
        return json.dumps(record, sort_keys=True, default=str)

    def firm_misses(self, key: Key, listed: List[Tuple[str, Set[int], Set[int]]], left_open: bool = False) -> bool:
        missed = [text for text, stated, miss in listed if (1 not in stated and 1 not in miss if left_open else 1 in miss)]
        if not missed:
            return False
        for text in missed:
            words = set(Text.word_list(Text.lowered(text)))
            match = [r for r in self.order.requirements if set(Text.word_list(Text.lowered(r["value"]))) <= words]
            if not match or any(self.sieve.reliance(key, r) < FIRM_FIT for r in match):
                return False
        return True

    def options_settle(self, key: Key, listed: List[Tuple[str, Set[int], Set[int]]]) -> bool:
        options = str(self.catalog.variant_of(key).get("options") or "").strip()
        unclear = [text for text, stated, missed in listed if 1 not in stated and 1 not in missed]
        if not options or not unclear:
            return False
        for text in unclear:
            words = set(Text.word_list(Text.lowered(text)))
            match = [r for r in self.order.requirements if set(Text.word_list(Text.lowered(r["value"]))) <= words]
            if not match or not all(self.matcher.says(options, r) and not self.matcher.options_name_other(key, r) for r in match):
                return False
        return True

    @staticmethod
    def decide_merge(readings: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        fields = ("stated_by", "missed_by", "unclear_in")

        def value_of(entry: Dict[str, Any]) -> str:
            text = " ".join(str(entry.get("requirement") or "").split())
            return " ".join(Text.word_list(text.split(":", 1)[-1] if ":" in text else text))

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

    def decide_key(self, answer: Dict[str, Any]) -> Any:
        return frozenset((Text.lowered(text), frozenset(stated), frozenset(missed)) for text, stated, missed in self.checked_requirements(answer or {}))

    def checked_requirements(self, answer: Dict[str, Any]) -> List[Tuple[str, Set[int], Set[int]]]:
        out = []
        for entry in answer.get("requirements") or []:
            if not isinstance(entry, dict):
                continue
            text = " ".join(str(entry.get("requirement") or "").split())
            found = re.match(r"\s*([^:=]{2,60}?)\s*[:=]\s*(.{1,80}?)\s*$", text)
            if not found or not self.of_the_item(found.group(1), found.group(2)):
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

    def of_the_item(self, prop: str, value: str) -> bool:
        text = Text.lowered(f"{prop} {value}")
        if NOT_A_PROPERTY.search(text) or re.search(r"\b(?:spend\w*|limit|costs?|afford\w*|priorit\w*)\b", text):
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
        if any(Reader.same_value(value, r["value"]) for r in self.order.requirements):
            return True
        for purpose in self.order.purposes:
            own = Text.content_words(purpose)
            if words and own and 2 * len(words & own) >= len(words):
                return False
        return True

    def repair_record(self, listed: List[Any]) -> bool:
        lines = [line for _, line in self.shopper_lines()]
        said = " ".join([self.order.request] + lines)
        said_words = Text.stems(said) | set(Text.word_list(Text.lowered(said)))
        held = self.order.requirements + self.order.set_aside
        closed = Text.closed_up
        taken = {closed(v) for v in self.order.took_back.values()} | set(self.order.dropped)
        passed_over = [wish for wish in self.order.pair_wishes
                       if not any(Text.content_words(r["value"]) & Text.content_words(wish) for r in self.order.requirements)]
        unchosen = {w for wish in passed_over for w in Text.content_words(wish)}
        backs = [line for line in lines if TAKES_BACK.search(Text.lowered(line))]
        added = 0
        for entry in listed:
            if added >= 2:
                break
            found = re.match(r"\s*([^:=]{2,60}?)\s*[:=]\s*(.{1,80}?)\s*$", str(entry))
            if not found:
                continue
            prop, value = found.group(1).strip(), found.group(2).strip().strip("\"'")
            if not value or not self.of_the_item(prop, value) or closed(value) in taken:
                continue
            if any(Reader.same_value(r["value"], value) or closed(r["value"]) in closed(value) or closed(value) in closed(r["value"]) for r in held):
                continue
            words = [w for w in Text.word_list(Text.lowered(value)) if len(w) >= 2]
            if not words or not all(w in said_words or Text.stems(w) & said_words for w in words):
                continue
            if unchosen and Text.content_words(value) and Text.content_words(value) <= unchosen:
                continue
            if Text.says_value(self.order.request, value) and any(Text.says_value(line, value) for line in backs):
                continue
            self.restore_requirement(prop, value)
            added += 1
        return bool(added)

    def restore_requirement(self, prop: str, value: str) -> None:
        requirement = self.order.requirement({"property": prop, "value": value})
        words = Text.content_words(value)
        if words and words <= Text.content_words(self.order.item):
            requirement["item_word"] = True
        self.order.requirements.append(requirement)
        self.order.put_back.append(requirement)
        self.session.note(f"the record had lost {prop} = {value}: put back from the shopper's own words")

    @staticmethod
    def spelled_alike(entry: str, value: str) -> bool:
        if re.sub(r"[\s\-]+", "", entry) == re.sub(r"[\s\-]+", "", value):
            return True
        mine, theirs = entry.split(), value.split()
        return len(mine) == len(theirs) and all(Text.same_word(a, b) or Text.one_letter_apart(a, b) for a, b in zip(mine, theirs))

    def store_entries(self, requirement: Dict[str, Any]) -> List[str]:
        related, inferred, _ = self.matcher.own_labels(requirement)
        kind = self.matcher.kind(requirement)
        figures = bool(re.search(r"\d", requirement["value"]))
        pages = [p for p in self.catalog.pages.values() if self.catalog.in_category(p)] or list(self.catalog.pages.values())
        carted = {k[0] for k in self.catalog.cart + ([self.stand_in] if self.stand_in else [])}
        counts: Dict[str, int] = {}
        for page in pages:
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    for entry in Text.entries(value):
                        counts[entry] = counts.get(entry, 0) + 1
            if kind in ("colour", "amount"):
                for variant in page.get("variants") or []:
                    for entry in Text.entries(variant.get("options")):
                        if not figures and str(page.get("product_id")) in carted:
                            entry = " ".join(w for w in entry.split() if not re.search(r"\d", w))
                        if entry and len(entry.split()) <= 5:
                            counts[entry] = counts.get(entry, 0) + 1
        known = self.matcher.forms(requirement)
        own = {w for form in known for w in form.split()}
        entries = [e for e in counts if 2 <= len(e) <= 60 and bool(re.search(r"\d", e)) == figures and e not in known]

        def near(entry: str) -> bool:
            return any(Text.same_word(w, o) or Text.one_letter_apart(w, o) for w in entry.split() for o in own)
        return sorted(entries, key=lambda e: (not near(e), -counts[e], e))

    def read_store_words(self) -> bool:
        learnt = False
        for requirement in list(self.order.requirements):
            if self.store_asks >= STORE_LIMIT or not self.desk.can_think() or self.clock.late():
                break
            tag = (Text.lowered(requirement["property"]), Text.lowered(requirement["value"]))
            asked = self.store_asked.setdefault(tag, set())
            fresh = [e for e in self.store_entries(requirement) if e not in asked]
            if not fresh or (asked and len(fresh) < 3):
                continue
            batch = fresh[:STORE_ENTRIES]
            asked.update(batch)
            self.store_asks += 1
            said = next((line for _, line in reversed(self.shopper_lines()) if Text.says_value(line, requirement["value"])), self.order.request)
            text = (f"Item: {self.order.item}\nProperty: {requirement['property']}\nWanted value: {requirement['value']}\n"
                    f'The shopper\'s words that set it: "{said[:400]}"\n\nStore entries:\n' + "\n".join(f"[{i}] {e}" for i, e in enumerate(batch, start=1)))
            answer = self.desk.ask(SEAT_STORE, text) or {}
            marks = answer.get("marks")
            marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
            same: List[str] = []
            sought: List[str] = []
            other: List[str] = []
            material = self.matcher.kind(requirement) == "material" or "material" in Text.lowered(requirement["property"])
            material = material or self.matcher.picks_kind(requirement) is not None
            plain_value = " ".join(Text.singular(w) for w in Text.word_list(Text.closed_up(requirement["value"])))
            own = {w for form in self.matcher.forms(requirement) for w in form.split()}
            for mark in marks:
                found = re.match(r"\s*\[?(\d+)\]?\W+(same|kind|other|unclear)\b", Text.lowered(str(mark)))
                if not found or not 1 <= int(found.group(1)) <= len(batch):
                    continue
                entry = batch[int(found.group(1)) - 1]
                if found.group(2) in ("same", "kind"):
                    if re.search(r"\d", requirement["value"]):
                        amounts = re.findall(r"\d+(?:\.\d+)?\s*[a-z]+", entry)
                        given = [form for form in [requirement["value"]] + list(requirement.get("written") or []) + list(requirement.get("alike") or [])
                                 if re.search(r"\d\s*[a-z]", Text.lowered(form))]
                        if len(amounts) == 1 and any(Text.same_amount(form, amounts[0]) and Text.same_amount(amounts[0], form) for form in given):
                            same.append(amounts[0])
                    elif self.spelled_alike(entry, plain_value) or material and set(plain_value.split()) <= {Text.singular(w) for w in Text.word_list(entry)}:
                        same.append(entry)
                    else:
                        sought.append(entry)
                elif found.group(2) == "other" and not re.search(r"\d", requirement["value"]):
                    entry_words = set(entry.split())
                    if entry_words & own and entry_words - own:
                        other.append(entry)
            for held in self.order.requirements + self.order.opening:
                if (Text.lowered(held["property"]), Text.lowered(held["value"])) != tag:
                    continue
                if same:
                    held["store"] = list(dict.fromkeys(list(held.get("store") or []) + same))[:12]
                if sought:
                    held["sought"] = list(dict.fromkeys(list(held.get("sought") or []) + sought))[:12]
                    held["alike"] = list(dict.fromkeys(list(held.get("alike") or []) + sought))[:16]
                if other:
                    held["refused"] = list(dict.fromkeys(list(held.get("refused") or []) + other))[:60]
            learnt = learnt or bool(same) or bool(other) or bool(sought)
            self.session.note(f"store words for {requirement['property']} = {requirement['value']}: same {same[:8]} searched {sought[:8]} other {other[:8]}")
        if learnt:
            self.matcher.read_cache.clear()
            self.judge.settle()
            self.planner.add_queries(self.planner.store_queries(), first=True)
        return learnt

    def questions_settled(self) -> bool:
        asking = self.interviewer
        return not (asking.awaiting_answer or self.catalog.heard or asking.plain_pending or asking.open_reasons())

    def takes_first_cart(self, key: Key) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        if key in self.sieve.gone or not (self.sieve.fits(key) and self.catalog.in_category(page)):
            return False
        return self.sieve.firm(key) and self.sieve.keeps_request(key) and all(self.sieve.reliance(key, r) >= FIRM_FIT for r in self.order.requirements)

    def first_cart_unmade(self) -> bool:
        return self.stand_in is None and not self.catalog.cart

    def first_cart_found(self) -> bool:
        if self.no_early_stop or not self.first_cart_unmade():
            return False
        if self.order.requirements and self.questions_settled():
            leaders = self.sieve.ranked()[:12]
            self.early_stop = next((True for key in leaders if self.takes_first_cart(key)), False)
            return self.early_stop
        return False

    def sweep(self, force: bool = False) -> bool:
        stamp = json.dumps([[r["property"], r["value"]] for r in self.order.requirements] + [self.order.budget], default=str)
        done = self.swept.get(stamp, 0)
        if (done >= (3 if force else 2) or self.session.over or not self.session.has("search") or self.clock.late()
                or self.looking_turns() <= TURN_RESERVE + 2):
            return False
        self.swept[stamp] = done + 1
        try:
            self.read_store_words()
        except Exception as exc:
            self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")
        spent = False
        for round_number in range(SWEEP_ROUNDS):
            if self.session.over or self.looking_turns() <= TURN_RESERVE + 2 or self.clock.late():
                break
            fitting = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
            if round_number and any(self.sieve.firm(k) for k in fitting[:6]):
                break
            self.planner.search_room = max(self.planner.search_room, len(self.planner.sent) + 2 * self.session.group_size)
            self.planner.open_room = max(self.planner.open_room, len(self.catalog.pages) + 3 * self.session.group_size)
            calls = self.planner.maker_filters(SWEEP_MAKERS)
            for query in self.planner.sweep_queries(round_number + 3 * done):
                text = Text.lowered(" ".join(query.split())[:QUERY_LENGTH])
                if len(calls) >= self.session.group_size:
                    break
                if text and text not in self.planner.sent:
                    self.planner.sent.add(text)
                    self.planner.searched.append(text)
                    calls.append(StoreSession.call("search", query=" ".join(text.replace('"', " ").split()), k=10, in_stock=True))
            if not calls:
                break
            self.session.send(calls)
            self.reader.hear_quietly()
            opens = self.planner.to_open(self.session.group_size * OPEN_BATCH, allowance=len(self.catalog.pages) + 3 * self.session.group_size)
            if opens and not self.session.over and self.looking_turns() > TURN_RESERVE + 1:
                self.session.send(opens[: self.session.group_size])
                self.reader.hear_quietly()
            self.judge.settle()
            spent = True
            if round_number == 0:
                try:
                    self.read_store_words()
                except Exception as exc:
                    self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")
        if spent:
            self.session.note(f"swept the shelf: turn={self.session.turn} pages={len(self.catalog.pages)} sent={len(self.planner.sent)} "
                              f"fitting={len([k for k in self.sieve.ranked() if k not in self.sieve.gone])}")
        return spent

    def best_held(self) -> Optional[Key]:
        live = [k for k in self.catalog.cart if k not in self.sieve.gone]
        held = next((k for k in self.sieve.last_ranked if k in live), None)
        if held is None and live and (self.clock.now() > STORE_STOP - 10 or self.session.turns_left() < 3):
            held = live[-1]
        return held

    def binding_requirements(self) -> List[Dict[str, Any]]:
        opening = self.order.opening
        since = [r for r in self.order.requirements if not r.get("stated") and not any(Reader.same_value(r["value"], w["value"]) for w in opening)]
        return list(opening) + since

    def firm_on_opening(self, key: Key) -> bool:
        return all(self.sieve.reliance(key, r) >= FIRM_FIT for r in self.order.opening)

    def of_the_kind_asked(self, key: Key) -> bool:
        return bool((self.judge.verdicts.get(key) or {}).get("kind_ok"))

    def meets_all_known(self, key: Key) -> bool:
        return self.of_the_kind_asked(key) and all(self.matcher.plain(key, r) >= self.matcher.level_needed(r) for r in self.binding_requirements())

    def faint_on_one(self, key: Key) -> bool:
        return any(self.sieve.reliance(key, r) <= FAINT_FIT + 1e-9 for r in self.order.requirements)

    def worded_request(self, key: Key) -> bool:
        stated = [r for r in self.order.requirements if r.get("stated")]
        if all(self.matcher.settled(key, r) for r in stated):
            return self.sieve.fits_first_cart(key)
        return False

    def opening_named(self, key: Key) -> bool:
        return all(self.sieve.names_value(key, r) for r in self.order.requirements if r.get("stated"))

    def answers_sure(self, key: Key) -> bool:
        return all(self.sieve.reliance(key, r) >= SURE_FIT - 1e-9 for r in self.order.requirements if not r.get("stated"))

    def facts_alone(self, key: Key) -> bool:
        facts = (r for r in self.order.requirements if self.matcher.kind(r) == "fact")
        return all(self.fact_alone(key, r) for r in facts if r.get("stated"))

    def fact_alone(self, key: Key, requirement: Dict[str, Any]) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        own = self.matcher.named_facts(page, requirement)
        if not own:
            return False
        closeness = dict((label, self.matcher.label_nearness(label, requirement)) for label, _ in own)
        texts = [requirement["value"]] + list(requirement.get("written") or [])
        for label, value in own:
            if closeness[label] < max(closeness.values()):
                continue
            parts = re.split(r"[,;/|]+", Text.lowered(value))
            entries = [joined for joined in map(" ".join, map(Text.word_list, parts)) if joined]
            label_words = set(Text.word_list(re.sub("_", " ", str(label))))
            forms = set()
            for words in map(Text.word_list, texts):
                forms.add(" ".join(words))
                forms.add(" ".join([w for w in words if w not in label_words]))
            if len(entries) == 1 and entries[0] in {form + tail for form in forms if form for tail in ("", "s", "es")}:
                return True
        return False

    def named_near_misses(self) -> List[Key]:
        if not self.first_cart_unmade():
            return []
        shelved = self.catalog.any_shelved()
        answers = [r for r in self.order.requirements if not r.get("stated")]
        named: List[Key] = []
        for key in self.sieve.near_misses():
            page = self.catalog.pages.get(key[0]) or {}
            if key in self.sieve.gone or not self.of_the_kind_asked(key) or not self.sieve.brand_fits(page):
                continue
            if self.strays_off_shelf(key, shelved):
                continue
            if self.opening_named(key) and all(self.matcher.settled(key, r) for r in answers):
                named.append(key)
        return named

    def unmet_values(self) -> List[Dict[str, Any]]:
        requirements = self.order.requirements
        written = {at for at, r in enumerate(requirements) if r.get("stated")}
        meeting: List[Set[int]] = []
        for key, verdict in self.judge.verdicts.items():
            if self.sieve.affordable(key) and self.of_the_kind_asked(key):
                meeting.append({at for at, met in enumerate((verdict or {}).get("met") or []) if met})
        unmet = [r for at, r in enumerate(requirements) if self.matcher.kind(r) != "amount" and not any(written | {at} <= places for places in meeting)]
        return unmet[:2]

    @staticmethod
    def near_words_tag(requirement: Dict[str, Any]) -> Tuple[str, str]:
        return Text.lowered(requirement["property"]), Text.lowered(requirement["value"])

    def near_seat_words(self, requirement: Dict[str, Any], *asked: str) -> List[str]:
        lines = [f"Item: {self.order.item}", f"Property: {requirement['property']}", f"Wanted value: {requirement['value']}", *asked]
        answer = self.desk.ask(SEAT_NEAR, "\n".join(lines)) or {}
        return [w for w in (answer.get("words") or []) if isinstance(w, str)]

    def words_near(self, requirement: Dict[str, Any]) -> List[str]:
        tag = self.near_words_tag(requirement)
        near = self.words_nearby.get(tag)
        if near is not None:
            return near
        given = self.near_seat_words(requirement)
        own = set(map(Text.closed_up, [requirement["value"]] + list(requirement.get("written") or [])))
        spaced = [" ".join(w.split()) for w in given]
        near = []
        for word in dict.fromkeys(map(Text.lowered, spaced)):
            if len(near) == 8:
                break
            if not word or Text.closed_up(word) in own:
                continue
            near.append(word)
        self.words_nearby[tag] = near
        return near

    def search_near_words(self) -> bool:
        if self.near_tried or not self.first_cart_unmade() or not self.session.has("search"):
            return False
        if self.clock.late() or self.session.turns_left() <= NEAR_TURNS or not self.desk.can_think():
            return False
        unmet = self.unmet_values()
        if unmet:
            self.near_tried = True
            return self.look_near(self.near_word_queries(unmet)[: self.session.group_size])
        return False

    def near_word_queries(self, unmet: List[Dict[str, Any]]) -> List[str]:
        named = self.planner.item_words()
        tails = (self.order.category or self.order.item, named[-1] if named else "")
        known = {Text.word_set(q) for q in self.planner.sent} | {Text.word_set(q) for q in self.planner.planned}
        fresh = {}
        for requirement in unmet:
            near = self.words_near(requirement)
            others = " ".join(Text.closed_up(r["value"]) for r in self.order.requirements if r is not requirement)
            for word, tail in [(w, t) for w in near[:4] for t in tails]:
                spaced = " ".join(f"{word} {others} {tail}".split())
                query = Text.lowered(spaced[:QUERY_LENGTH])
                words = Text.word_set(query)
                if words and words not in known:
                    fresh.setdefault(words, query)
        queries = list(fresh.values())
        self.session.note(f"words near the unmet values: {[(r['value'], self.words_near(r)) for r in unmet]} -> {queries}")
        return queries

    def look_near(self, batch: List[str]) -> bool:
        if not batch:
            return False
        calls = []
        for text in batch:
            self.planner.near_sent.add(text)
            self.planner.sent.add(text)
            self.planner.searched.append(text)
            calls.append(StoreSession.call("search", query=" ".join(text.replace('"', " ").split()), k=10, in_stock=True))
        self.session.send(calls)
        self.reader.hear_quietly()
        opens = self.planner.to_open(self.session.group_size * OPEN_BATCH, allowance=len(self.catalog.pages) + self.session.group_size * OPEN_BATCH)
        if opens and not self.session.over:
            self.session.send(opens[: self.session.group_size])
            self.reader.hear_quietly()
        self.judge.settle()
        return True

    def near_count(self, key: Key) -> int:
        count = 0
        options = Text.word_set(str(self.catalog.variant_of(key).get("options") or ""))
        for tag in [self.near_words_tag(r) for r in self.order.requirements]:
            for word in self.words_nearby.get(tag, []):
                spelled = Text.word_set(word)
                if spelled and spelled <= options:
                    count += 1
                    break
        return count

    def near_order(self, order: List[Key]) -> List[Key]:
        at_cart = {value for _, value in self.values_at_cart}
        since = [r for r in self.order.requirements if Text.lowered(r["value"]) not in at_cart]
        shelved = self.catalog.any_shelved()
        groups = {}
        for key in order:
            levels = [(self.matcher.plain(key, r), r) for r in since]
            standing = (self.strays_off_shelf(key, shelved), sum(level < 1 for level, _ in levels),
                        sum(level < self.matcher.level_needed(r) for level, r in levels))
            groups.setdefault(standing, []).append(key)
        ladder = [groups[standing] for standing in sorted(groups)] or [[]]
        return self.near_complete_first(ladder[0]) + [k for rung in ladder[1:] for k in rung]

    def strays_off_shelf(self, key: Key, shelved: bool) -> bool:
        page = self.catalog.pages.get(key[0]) or {}
        twin = self.sieve.in_twin_category(page)
        return twin or (shelved and not self.catalog.in_category(page))

    def near_complete_first(self, lead: List[Key]) -> List[Key]:
        def left_unstated(requirement: Dict[str, Any]) -> bool:
            return any(not self.matcher.settled(k, requirement) for k in lead[: DECIDE_CARDS * 2]) and self.matcher.kind(requirement) in {"colour", "material"}
        picks = {at: set(self.near_choices(r, lead)) for at, r in enumerate(self.order.requirements) if left_unstated(r)}
        if any(picks.values()):
            complete = {k: self.complete_by_near_entries(k, picks) for k in lead}
            return [k for k in lead if complete[k]] + [k for k in lead if not complete[k]]
        return lead

    def complete_by_near_entries(self, key: Key, picks: Dict[int, Set[str]]) -> bool:
        requirements = self.order.requirements
        missing = [at for at, r in enumerate(requirements) if not self.matcher.settled(key, r)]
        return all(picks.get(at) and not picks[at].isdisjoint(self.printed_words(key, requirements[at])) for at in missing)

    def printed_words(self, key: Key, requirement: Dict[str, Any]) -> List[str]:
        kind = self.matcher.kind(requirement)
        if kind == "colour":
            fields = [str(self.catalog.variant_of(key).get("options") or "")]
        else:
            page = self.catalog.pages.get(key[0]) or {}
            fields = [str(fact[1]) for fact in self.matcher.named_facts(page, requirement)]
        pieces = sum((re.split(r"[/,;|+&()\[\]\n]+|\s-\s", Text.lowered(field)) for field in fields), [])
        entries = [[w for w in Text.word_list(piece) if re.fullmatch(r"\D+", w)] for piece in pieces]
        return [" ".join(words) for words in entries if 0 < len(words) <= 3]

    def near_choices(self, requirement: Dict[str, Any], keys: List[Key]) -> List[str]:
        seen: List[str] = []
        for key in keys[: DECIDE_CARDS * 2]:
            seen.extend(set(self.printed_words(key, requirement)))
        wanted = Text.word_list(requirement["value"])
        others = [entry for entry in seen if any(w not in entry.split() for w in wanted)]
        common = sorted(dict.fromkeys(others), key=lambda entry: -others.count(entry))
        printed = tuple(sorted(common[:20]))
        if not (printed and self.desk.can_think()):
            return []
        tag = (*self.near_words_tag(requirement), printed)
        kept = self.near_kept.get(tag)
        if kept is not None:
            return kept
        listed = ", ".join(printed)
        pick = NEAR_PICK_TEXT.format(prop=requirement["property"], printed=listed, value=requirement["value"])
        said = set(map(" ".join, map(Text.word_list, self.near_seat_words(requirement, pick))))
        kept = sorted(said.intersection(printed))
        half = max(1, len(printed) // 2)
        if len(kept) > half:
            kept = []
        self.near_kept[tag] = kept
        self.session.note(f"near entries for {requirement['value']}: {kept} of {list(printed)}")
        return kept

    def higher_better(self) -> bool:
        told = {"higher": True, "lower": False}.get(self.sieve.better)
        if told is not None:
            return told
        return re.search(r"\b(low|least|small|short|few|min|light)", Text.lowered(self.order.priority)) is None

    def keep_carted(self, order: List[Key], fitting: List[Key]) -> List[Key]:
        if not fitting:
            return order
        held = self.newest_in_cart()
        if order[:1] == [held] or held not in order:
            return order
        surer = self.surer_than_cart(held, order)
        if surer is not None:
            self.session.note(f"a listing that states every value surely takes the place of the one in the cart, which does not: {surer} over {held}")
            return self.order_led_by(surer, order)
        if self.figure_over_none(held, order[0]):
            self.session.note(f"the listing ranked first writes a figure for {self.order.priority!r}, the one in the cart none: {order[0]} over {held}")
            return order
        if self.priority_outweighs(held, order[0]):
            return order
        self.session.note(f"the listing in the cart stays the choice: {held} over {order[0]}")
        return self.order_led_by(held, order)

    def surer_than_cart(self, held: Key, order: List[Key]) -> Optional[Key]:
        if self.stand_in is None or self.sieve.trust(held) >= SURE_FIT - 1e-9:
            return None
        changed, trust = self.sieve.changed_since_cart(), self.sieve.trust(held)

        def surer(key: Key) -> bool:
            return self.sieve.surely_fits(key) and self.sieve.trust(key) > trust + 1e-9
        top = order[0]
        if surer(top) and (not changed or (self.sieve.keeps_changes(top) and not self.sieve.keeps_changes(held))):
            return top
        if changed and not self.sieve.keeps_changes(held):
            return next((k for k in order if k != held and surer(k) and self.sieve.keeps_changes(k)), None)
        return None

    def figure_over_none(self, held: Key, top: Key) -> bool:
        if self.stand_in is None or not self.order.priority or self.sieve.priced_priority():
            return False
        if self.priority_standing(held, False) is not None or not self.sieve.surely_fits(top):
            return False
        figure = self.priority_standing(top, False)
        return figure is not None and self.sieve.figure_stated(top, figure)

    def newest_in_cart(self) -> Optional[Key]:
        live = [k for k in self.catalog.cart if k not in self.sieve.gone]
        return live[-1] if live else None

    @staticmethod
    def order_led_by(key: Key, order: List[Key]) -> List[Key]:
        return [key, *(k for k in order if k != key)]

    def held_if_plainer(self, order: List[Key]) -> List[Key]:
        held = self.newest_in_cart()
        if order[:1] == [held] or held not in order:
            return order
        top = order[0]
        readings = (self.matcher.plain, self.sieve.reliance)
        for reading in readings:
            signs = self.gap_signs([reading(held, r) for r in self.order.requirements], [reading(top, r) for r in self.order.requirements])
            worse, better = -1 in signs, 1 in signs
            if worse:
                return order
            if better:
                self.session.note(f"the listing in the cart states the values more plainly: {held} over {top}")
                return self.order_led_by(held, order)
        return order

    @staticmethod
    def gap_signs(ours: List[Any], theirs: List[Any]) -> Set[int]:
        return {(gap > 0) - (gap < 0) for gap in (a - b for a, b in zip(ours, theirs))}

    def ahead_by_priority(self, one: Key, other: Key) -> bool:
        priced = self.sieve.priced_priority()
        if not self.order.priority:
            return False
        sign = 1.0 if not priced and self.higher_better() else -1.0
        mine, theirs = (self.priority_standing(key, priced) for key in (one, other))
        if mine is None:
            return False
        return theirs is None or sign * mine > sign * theirs + 1e-9

    def priority_standing(self, key: Key, priced: bool) -> Optional[float]:
        if priced:
            value = (self.catalog.stock.get(key) or {}).get("price")
        else:
            value = self.sieve.figure(key)
        return None if isinstance(value, bool) or not isinstance(value, (int, float)) else float(value)

    def plainer_first(self, order: List[Key]) -> List[Key]:
        top, rivals = order[0], order[1:DECIDE_CARDS]
        if top in self.catalog.cart:
            return order
        plain = self.matcher.plain
        marks = [plain(top, r) for r in self.order.requirements]
        better = next((k for k in rivals if self.gap_signs([plain(k, r) for r in self.order.requirements], marks) - {0} == {1}
                       and not self.ahead_by_priority(top, k)), None)
        if better is None:
            return order
        self.session.note(f"a listing that states the values more plainly goes first: {better} over {top}")
        return self.order_led_by(better, order)

    def choice_gone(self, choice: Key, was_fit: bool) -> bool:
        return not self.sieve.fits(choice) and (was_fit or not self.sieve.affordable(choice)
                                                or any(k not in self.sieve.gone for k in self.sieve.ranked()))

    def best_by_figure(self, pool: List[Key], picked: Key) -> Key:
        fresh = self.marks_under == self.marks_stamp()
        if not fresh or not self.order.priority or self.stand_in is None or self.sieve.priced_priority():
            return picked
        sign = 1.0 if self.higher_better() else -1.0
        complete: List[Tuple[float, float, int, Key]] = []
        unclear: List[Tuple[float, float, int, Key]] = []
        own = self.priority_standing(picked, False)
        floor = None if own is None else sign * own
        fitting = set(self.sieve.ranked())
        guarded = self.sieve.keeps_changes(picked) if self.sieve.changed_since_cart() else False
        sure_pick = self.check_marks.get(picked) == "Y" and self.sieve.surely_fits(picked)
        for key in pool:
            figure = self.priority_standing(key, False)
            if figure is None or key == picked or key in self.sieve.gone or key not in fitting:
                continue
            if guarded and not self.sieve.keeps_changes(key):
                continue
            trust, mark = self.sieve.trust(key), self.check_marks.get(key)
            if mark == "Y" and (self.sieve.surely_fits(key) if sure_pick else trust >= LIKELY_FIT):
                passed = complete
            elif mark == "?" and floor is None and trust >= SURE_FIT:
                passed = unclear
            else:
                continue
            if not self.sieve.on_sale(key) or not self.sieve.figure_stated(key, figure):
                continue
            if floor is None or sign * figure > floor:
                passed.append((sign * figure, trust, -len(complete) - len(unclear), key))
        rivals = (complete or unclear) if sure_pick else complete + unclear
        best = max(rivals)[3] if rivals else picked
        if best != picked and (picked not in self.catalog.cart or self.priority_outweighs(picked, best)):
            self.session.note(f"the order takes {best} at {self.sieve.figure(best)} over {picked} at {self.sieve.figure(picked)}: "
                              f"passed by the check, better by {self.order.priority!r}")
            return best
        return picked

    def hunt_on(self) -> None:
        spare = self.session.turns_left() - TURN_RESERVE
        if self.session.over or self.clock.late() or spare <= 4:
            return
        self.look(3)
        try:
            self.hunt_best()
        except Exception as exc:
            self.session.note(f"search for the best stopped: {type(exc).__name__}: {exc}")
        try:
            self.dig_until_sure()
        except Exception as exc:
            self.session.note(f"digging stopped: {type(exc).__name__}: {exc}")

    def priority_outweighs(self, held: Key, top: Key) -> bool:
        priced = self.sieve.priced_priority()
        firm = not self.sieve.changed_since_cart() or self.sieve.holds_everything(held)
        if firm and self.plainer_somewhere(held, top):
            return False
        if not self.order.priority:
            return False
        theirs_sure, mine_sure = self.sieve.trust(top), self.sieve.trust(held)
        if theirs_sure < mine_sure - 1e-9:
            return False
        theirs, mine = self.priority_standing(top, priced), self.priority_standing(held, priced)
        if theirs is None or mine is None:
            return False
        if not priced:
            written = self.sieve.figure_stated(top, theirs) and self.sieve.figure_stated(held, mine)
            if not written:
                return False
        if priced or not self.higher_better():
            return theirs < mine * CART_KEEP - 1e-9
        return theirs * CART_KEEP > mine + 1e-9

    def plainer_somewhere(self, key: Key, other: Key) -> bool:
        plain = self.matcher.plain
        for requirement in self.order.requirements:
            theirs, ours = plain(other, requirement), plain(key, requirement)
            if ours > theirs:
                return True
        return False

    def with_leaders(self, pool: List[Key], split: int) -> List[Key]:
        lead = [] if self.sieve.priced_priority() or not self.order.priority else self.leaders_out_of_sight(pool)
        if lead:
            self.session.note(f"leaders by the priority shown to the check: {lead}")
            room = DECIDE_CARDS - len(lead) - 2
            pool = list(pool)
            pool[min(split, room):split] = lead
        return pool

    def leaders_out_of_sight(self, pool: List[Key]) -> List[Key]:
        sign = 1.0 if self.higher_better() else -1.0
        in_sight = set(self.sieve.ranked()).intersection(pool)
        shown = [sign * v for v in (self.priority_standing(k, False) for k in pool if k in in_sight) if v is not None]
        bar = max(shown, default=None)
        lead = []
        figures = self.sieve.best_figures()
        for value, key in figures:
            if bar is not None and sign * value <= bar:
                break
            if key in pool or self.sieve.trust(key) < LIKELY_FIT or not self.sieve.figure_stated(key, value):
                continue
            lead.append(key)
            if len(lead) == 2:
                break
        return lead

    def hunt_best(self) -> None:
        if not self.order.priority or self.sieve.priced_priority() or not self.session.has("search"):
            return
        best_so_far: Optional[float] = None
        known_so_far, quiet = 0, 0
        late = self.stand_in is not None
        seat, room = (SEAT_BEST_LATE, self.session.group_size // 4) if late else (SEAT_BEST, self.session.group_size // 2)
        for round_number in range(BEST_ROUNDS):
            chosen = [k for k in self.catalog.cart if k != self.stand_in]
            if self.session.over or chosen or self.clock.late() or not self.desk.can_think() or self.looking_turns() <= TURN_RESERVE + 4:
                break
            self.judge.rank_by_priority(every=True)
            found = self.sieve.best_figures()
            best = found[0][0] if found else None
            better = best is not None and (best_so_far is None or (best < best_so_far if self.sieve.better == "lower" else best > best_so_far))
            if better:
                quiet = 0
            elif round_number:
                quiet += 1
            if late:
                if quiet >= BEST_QUIET:
                    break
            elif round_number and not better and (len(found) <= known_so_far or len(found) >= 8) and (len(found) >= 3 or round_number >= 3):
                break
            best_so_far, known_so_far = best if best is not None else best_so_far, len(found)
            if late:
                self.planner.best_seen = best_so_far
            shown = "\n".join(f"- {value:g}: {str((self.catalog.pages.get(key[0]) or {}).get('title') or '')[:90]} | {self.catalog.variant_of(key).get('options') or '-'}"
                              for value, key in found[:6]) or "(no fitting listing states a figure yet)"
            text = (f"{self.order.state_text()}\n\nBest figures found so far for the priority, with the listings that carry them:\n{shown}"
                    f"\n\nSearches tried:\n" + "\n".join(self.planner.searched[-40:]) + (self.fitting_kinds() if late else ""))
            if late:
                leaders = [key for _, key in found][:3]
                self.planner.pending_filters.extend(self.planner.leader_filters(leaders, 2))
            lists = [[q for q in self.desk.listed_fields(answer)["queries"] if isinstance(q, str) and q.strip()][:8]
                     for answer in self.desk.ask_all(seat, text)]
            taken = {Text.word_set(q) for q in list(self.planner.sent) + self.planner.planned}
            queries = []
            for place in range(8):
                for one in lists:
                    query = Text.lowered(" ".join(one[place].split())[:QUERY_LENGTH]) if place < len(one) else ""
                    if Text.word_set(query) and Text.word_set(query) not in taken:
                        taken.add(Text.word_set(query))
                        queries.append(query)
            siblings = self.sibling_searches([k for _, k in found] + [k for k in self.sieve.ranked() if k not in self.sieve.gone], room)
            ahead = self.session.group_size // 2 if late else 0
            queries[ahead:ahead] = siblings
            self.session.note(f"better by {self.order.priority!r} than {best}: {queries}")
            if not queries:
                break
            self.planner.planned = queries + self.planner.planned
            searches = self.planner.next_searches(self.session.group_size)
            if not searches:
                break
            self.session.send(searches)
            self.reader.hear_quietly()
            opens = self.planner.to_open(self.session.group_size * OPEN_BATCH, allowance=len(self.catalog.pages) + 60)
            if opens and not self.session.over and self.looking_turns() > TURN_RESERVE + 2:
                self.session.send(opens[: self.session.group_size])
                self.reader.hear_quietly()
            self.judge.settle()
        self.judge.rank_by_priority(every=True)

    def fitting_kinds(self) -> str:
        shelves: Dict[str, None] = {}
        titles: Dict[str, None] = {}
        for key in [k for k in self.sieve.ranked() if k not in self.sieve.gone]:
            page = self.catalog.pages.get(key[0]) or {}
            shelf = " > ".join(str(label) for label in (page.get("category_path") or [])[-2:])
            shelves.setdefault(shelf, None)
            titles.setdefault(str(page.get("title") or "")[:90], None)
        shown = [f"- {shelf}" for shelf in list(shelves)[:4] if shelf] or ["(none)"]
        named = [f"- {title}" for title in list(titles)[:10]] or ["(none)"]
        return "\n\nThe fitting listings' shelves:\n" + "\n".join(shown) + "\n\nThe fitting listings' titles:\n" + "\n".join(named)

    def sibling_searches(self, keys: List[Key], room: int) -> List[str]:
        every = " ".join(self.planner.values())
        out: List[str] = []
        for key in keys:
            title = Text.lowered((self.catalog.pages.get(key[0]) or {}).get("title"))
            if title and title not in self.planner.kin_swept and len(out) < room:
                self.planner.kin_swept.add(title)
                out.append(Text.lowered(f"{every} {' '.join(Text.word_list(title)[:12])}"[:QUERY_LENGTH]))
        return out

    def after_change_searches(self) -> None:
        near = [k for k in self.sieve.ranked() if k not in self.sieve.gone] + [k for k in self.sieve.near_misses() if k not in self.sieve.gone][:6]
        found = self.sibling_searches(list(dict.fromkeys(near)), max(1, self.session.group_size // 2))
        amounts = [q for q in self.planner.new_amount_queries() if Text.lowered(q) not in self.planner.sent]
        found = list(dict.fromkeys(found[:2] + [Text.lowered(q) for q in amounts] + found[2:]))
        if found:
            self.planner.planned = found + self.planner.planned

    def sure_choice(self) -> bool:
        ranked = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
        if not ranked:
            return False
        best = ranked[0]
        if any(self.sieve.reliance(best, r) < FIRM_FIT or self.matcher.gainsaid(best, r) for r in self.order.requirements):
            return False
        if self.order.priority and not self.sieve.priced_priority():
            if self.sieve.figure(best) is None:
                return False
            if len(self.sieve.best_figures()) < 3 and self.session.turn < self.session.turn_limit // 2:
                return False
        return True

    def dig_until_sure(self) -> None:
        for round_number in range(10):
            if self.session.over or self.looking_turns() <= TURN_RESERVE + 2 or self.clock.late() or self.sure_choice():
                return
            before = (len(self.catalog.pages), len(self.planner.sent))
            self.planner.search_room = max(self.planner.search_room, len(self.planner.sent) + 12)
            self.planner.open_room = max(self.planner.open_room, len(self.catalog.pages) + 30)
            ways = (self.sweep, self.planner.rethink_searches) if round_number % 2 else (self.planner.rethink_searches, self.sweep)
            if not ways[0]() and not ways[1]():
                self.planner.kin_done.clear()
                self.planner.add_queries(self.planner.kin_queries() + self.planner.value_queries() + self.planner.shelf_queries(6), first=True)
                self.look(rounds=2, enough=99)
            if self.order.priority:
                self.judge.rank_by_priority(every=True)
            if (len(self.catalog.pages), len(self.planner.sent)) == before:
                return
            self.session.note(f"dug further: turn={self.session.turn} pages={len(self.catalog.pages)} sent={len(self.planner.sent)} sure={self.sure_choice()}")

    def recart(self) -> Optional[Key]:
        for key in [k for k in self.sieve.ranked() if k not in self.sieve.gone][:2]:
            if self.session.over or self.session.turns_left() < 3:
                break
            group = [StoreSession.call("add_to_cart", product_id=key[0], sku=key[1])]
            if self.session.has("inspect_stock"):
                group.append(StoreSession.call("inspect_stock", product_id=key[0], sku=key[1]))
            self.session.send(group)
            self.reader.hear()
            seen = self.catalog.stock.get(key) or {}
            if seen.get("in_stock") is not False and (self.order.budget is None or not isinstance(seen.get("price"), float) or seen["price"] <= self.order.budget + 1e-9):
                return key
            self.sieve.gone.add(key)
        return None

    def reply_before_paying(self) -> None:
        lines, self.order.unanswered = self.order.unanswered[-4:], []
        self.answer("\n".join(f"- {line}" for line in lines))

    def answer_with_owed(self) -> None:
        asked, self.reader.pending_line = self.reader.pending_line, ""
        if asked not in self.order.unanswered:
            self.order.unanswered.append(asked)
        self.reply_before_paying()

    def last_resort(self) -> None:
        if self.session.over or self.session.turns_left() < 1 or not self.session.has("place_test_order"):
            return
        alive = [k for k in self.catalog.cart if k not in self.sieve.gone]
        key = alive[-1] if alive else next((k for k in self.sieve.ranked() if k not in self.sieve.gone), None)
        if key is None:
            return
        if key not in self.catalog.cart:
            if self.session.turns_left() < 2:
                return
            self.session.send([StoreSession.call("add_to_cart", product_id=key[0], sku=key[1])])
        self.session.send([self.final_action(key)])

    def look(self, rounds: int, enough: int = 2) -> None:
        for round_number in range(rounds):
            if self.session.over or self.looking_turns() <= TURN_RESERVE or self.clock.late():
                break
            if self.first_cart_found():
                return
            opens = self.planner.to_open(self.session.group_size * OPEN_BATCH)[: self.session.group_size]
            ride: List[Dict[str, Any]] = []
            if opens and round_number and len(opens) < self.session.group_size:
                fitting = [k for k in self.sieve.ranked() if self.sieve.solid(k)]
                if len([k for k in fitting if self.sieve.firm(k)]) < enough:
                    ride = self.planner.round_searches(self.session.group_size - len(opens), fitting, enough)
            if opens or ride:
                self.session.send(opens + ride)
                self.reader.hear_quietly()
            self.judge.settle()
            fitting = [k for k in self.sieve.ranked() if self.sieve.solid(k)]
            if len([k for k in fitting if self.sieve.firm(k)]) >= enough or self.first_cart_found():
                return
            if len(fitting) >= enough and not self.planner.kin_pending() and round_number >= 2:
                return
            if ride:
                continue
            searches = self.planner.round_searches(self.session.group_size, fitting, enough)
            if not searches and not opens:
                break
            if searches:
                self.session.send(searches)
                self.reader.hear_quietly()
        opens = self.planner.to_open(self.session.group_size * OPEN_BATCH)
        if opens and not self.session.over and self.looking_turns() > TURN_RESERVE:
            self.session.send(opens[: self.session.group_size])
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

    def refill(self, lost: Key, wide: bool = True) -> None:
        words = Text.word_list((self.catalog.pages.get(lost[0]) or {}).get("title"))
        if len(words) < 2 or not self.session.has("search"):
            return
        every = " ".join(self.planner.values())
        own = " ".join(w for w in Text.word_list(self.catalog.variant_of(lost).get("options")) if not w.replace(".", "").isdigit())
        queries = [" ".join(words), " ".join(words[:10])]
        if own:
            queries.append(f"{own} {' '.join(words[:10])}")
            queries.append(f"{own} {self.order.item}")
        stored = [q for q in dict.fromkeys(Text.lowered(" ".join(q.split())[:QUERY_LENGTH]) for q in self.planner.store_queries())
                  if q and q not in self.planner.sent][:4]
        self.planner.sent.update(stored)
        self.planner.searched.extend(stored)
        queries += stored
        queries += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {self.order.item} {' '.join(words[:3])}"]
        if wide:
            queries += [f"{every} {' '.join(words)}"] + self.planner.shelf_queries(6)
        texts = list(dict.fromkeys(Text.lowered(" ".join(q.split())[:QUERY_LENGTH]) for q in queries))
        searches = [StoreSession.call("search", query=" ".join(text.replace('"', " ").split()), k=10, in_stock=True) for text in texts]
        calls: List[Dict[str, Any]] = []
        label, price = self.planner.store_label(), (self.catalog.stock.get(lost) or {}).get("price")
        if wide and label and isinstance(price, float) and self.session.has("filter"):
            ceiling = round(min(self.order.budget or price * 1.1, price * 1.1), 2)
            brand = str((self.catalog.pages.get(lost[0]) or {}).get("brand") or "").strip()
            calls.append(StoreSession.call("filter", category=label, max_price=ceiling, in_stock=True, k=10))
            if brand and Text.lowered(brand) not in NO_MAKER:
                calls.append(StoreSession.call("filter", category=label, brand=brand, max_price=ceiling, in_stock=True, k=10))
            calls += [c for c in self.planner.maker_filters(SWEEP_MAKERS) if c not in calls]
        calls += searches
        self.session.send(calls[: self.session.group_size])
        self.reader.hear_quietly()
        opens = self.planner.to_open(4 * OPEN_BATCH, allowance=len(self.catalog.pages) + 4 * OPEN_BATCH)
        if opens and not self.session.over:
            self.session.send(opens)
            self.reader.hear_quietly()
        self.judge.settle()

    def places(self, key: Key) -> Dict[str, str]:
        page = self.catalog.pages.get(key[0]) or {}
        places = {"title": str(page.get("title") or ""), "options": str(self.catalog.variant_of(key).get("options") or "")}
        places.update({str(label): str(value) for label, value in (page.get("facts") or {}).items()})
        return places

    def stated_at(self, key: Key, requirement: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        places = self.places(key)
        page = self.catalog.pages.get(key[0]) or {}
        own = [label for label, _ in self.matcher.named_facts(page, requirement)]
        order = own + ["options", "title"] + [label for label in places if label not in own and label not in ("options", "title")]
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
        seen = self.catalog.stock.get(key) or {}
        places = self.places(key)
        claims: List[Dict[str, Any]] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        fact = None
        verdict = self.judge.verdicts.get(key) or {}
        asked = Text.name_words(self.order.backed_by) - {"type", "kind", "item", "detail"}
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
        seen = self.catalog.stock.get(key) or {}
        page = self.catalog.pages.get(key[0]) or {}
        places = self.places(key)
        claims: List[Dict[str, Any]] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        missed = sorted((r for r in self.order.requirements if self.matcher.plain(key, r) < 1), key=lambda r: self.matcher.plain(key, r)) or list(self.order.requirements)
        for requirement in missed:
            for label, value in self.matcher.named_facts(page, requirement):
                words = " ".join(Text.word_list(value))
                if words:
                    claims.append({"field": label, "value": str(value).strip()})
                    return {"claims": claims}
        for field in ("options", "title"):
            if " ".join(Text.word_list(places.get(field))):
                claims.append({"field": field, "value": places[field].strip()})
                break
        return {"claims": claims}

    def look_again(self, choice: Key) -> None:
        stamp = json.dumps([[(r["property"], r["value"]) for r in self.order.requirements], self.order.budget], sort_keys=True)
        if not self.order.look_at or self.looked_under == stamp or self.session.over or self.session.turns_left() < 2 or not (self.session.has("compare") or self.session.has("view")):
            return
        self.looked_under = stamp
        wanted = self.order.look_at + 2
        picked: List[str] = []
        titles: Set[str] = set()
        for key in [choice] + [k for k in self.sieve.ranked() if k not in self.sieve.gone] + self.sieve.near_misses():
            title = Text.lowered((self.catalog.pages.get(key[0]) or {}).get("title"))
            if key[0] in picked or (title in titles and key != choice) or not self.sieve.on_sale(key):
                continue
            picked.append(key[0])
            titles.add(title)
            if len(picked) >= wanted:
                break
        if self.session.has("compare"):
            calls = [StoreSession.call("compare", product_ids=picked[i:i + OPEN_BATCH]) for i in range(0, len(picked), OPEN_BATCH)]
        else:
            calls = [StoreSession.call("view", product_id=i) for i in picked]
        self.session.note(f"opened {len(picked)} fitting options before choosing")
        self.session.send(calls)
        self.reader.hear_quietly()

    def final_action(self, choice: Key) -> Dict[str, Any]:
        if choice == self.named_nearest and self.can_abstain():
            return StoreSession.call("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=self.claims(choice))
        if choice in self.catalog.cart or not self.can_abstain():
            return StoreSession.call("place_test_order", product_id=choice[0], sku=choice[1], justification=self.claims(choice))
        self.session.note(f"nothing could be put in the cart: abstain, closest {choice}")
        return StoreSession.call("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=self.shortfall(choice))

    def nearest_now(self, key: Key, read: bool = True) -> Optional[Key]:
        if read and self.session.has("inspect_stock") and self.session.turns_left() >= 2:
            self.session.send([StoreSession.call("inspect_stock", product_id=key[0], sku=key[1])])
            if self.catalog.heard and self.reader.hear()[0]:
                self.judge.settle()
        left = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
        over = self.sieve.only_over()
        if left and max(self.sieve.trust(k) for k in left[:12]) < LIKELY_FIT and any(self.sieve.trust(k) >= SURE_FIT for k in over):
            left = []
        if left and not self.carted_once() and self.faint_everywhere(left[:12]) and not self.faint_everywhere(over):
            left = []
        if left:
            self.named_nearest = None
            if left[0] not in self.catalog.cart and self.session.turns_left() >= 2:
                self.session.send([StoreSession.call("add_to_cart", product_id=left[0][0], sku=left[0][1])])
                self.reader.hear_quietly()
            if left[0] in self.catalog.cart:
                return left[0]
        elif over:
            self.named_nearest = key if key in over else over[0]
            return self.named_nearest
        else:
            self.named_nearest = None
        return self.newest_in_cart() or self.sieve.closest()

    def faint_everywhere(self, keys: List[Key]) -> bool:
        return all(self.faint_on_one(k) for k in keys)

    def can_abstain(self) -> bool:
        spec = (self.session.tools.get("place_test_order") or {}).get("parameters") or {}
        return "abstain" in (spec.get("properties") or {})

    def answer(self, line: str, beside: Optional[List[Dict[str, Any]]] = None) -> None:
        if self.session.over or self.session.turns_left() < 2 or not self.session.has("message"):
            return
        news, limit_set = self.order.holds_now(line)
        if line in self.order.unanswered:
            self.order.unanswered.remove(line)
        content, restated = self.change_confirmation(news, self.order.budget if limit_set else None, line)
        if not content:
            return
        self.session.send([StoreSession.call("message", content=content)] + list(beside or []))
        if restated:
            self.reader.reply_sent = self.session.turn, line

    def change_confirmation(self, news: List[Dict[str, Any]], limit: Optional[float], line: str) -> Tuple[str, bool]:
        parts = list(map(self.restated_value, news or self.values_asked_back(line)))
        parts += [f"the {name} is no longer required" for name in self.withdrawn_names(line)]
        rest = "Everything else stays the same, your budget included."
        if limit is not None and parts:
            rest = f"Everything else stays as it was, with your budget at {limit:.2f}."
        elif limit is not None:
            parts, rest = [f"the budget is now {limit:.2f}"], "Nothing else changes."
        if not parts:
            questions = [piece for piece in re.split(r"(?<=[.!?])\s+|\n", line) if piece.strip().endswith("?")]
            if not questions:
                return "", False
            return Text.ascii_figures("Yes, confirmed: it stays as you said. Everything else stays the same, your budget included.")[:400], False
        if len(parts) > 1:
            parts[-1] = "and " + parts[-1]
        return Text.ascii_figures("Yes, confirmed: " + ", ".join(parts) + ". " + rest)[:400], True

    def values_asked_back(self, line: str) -> List[Dict[str, Any]]:
        asking = re.compile(r"\bconfirm|\bright\?|\bok(?:ay)?\?")
        if not asking.search(Text.lowered(line)):
            return []
        pieces = [re.sub(r"^- ", "", piece) for piece in line.split("\n")]
        asks = [p for p in pieces if asking.search(Text.lowered(p)) and p.strip() and p not in self.order.fresh_limit]
        named = []
        for requirement in self.order.requirements:
            value = requirement["value"]
            if any(Text.says_value(piece, value) for piece in asks):
                named.append(requirement)
        return named

    def withdrawn_names(self, line: str) -> List[str]:
        held = {Text.lowered(r["property"]) for r in self.order.requirements}
        dropped: Dict[str, None] = {}
        for said in self.order.given_up:
            if said in line:
                dropped.update(dict.fromkeys(name for name in self.order.given_up[said] if Text.lowered(name) not in held))
        return list(dropped)

    def restated_value(self, requirement: Dict[str, Any]) -> str:
        before = self.order.took_back.get(Text.lowered(requirement["value"]))
        if before or not requirement.get("also"):
            return f"the {requirement['property']} is now {requirement['value']}" + (f" instead of {before}" if before else "")
        return f"the {requirement['property']} has to include {requirement['value']} as well as {requirement['also']}"

    def asking_turns(self) -> int:
        return self.session.turns_left() - (0 if self.carted_once() else self.session.turn_limit // CART_KEPT_PART)

    def looking_turns(self) -> int:
        if self.carted_once() or self.no_fit:
            return self.session.turns_left()
        due = max(6, self.session.turn_limit * CART_DUE_TENTHS // 10) + self.cart_grace
        until_due = due + TURN_RESERVE - self.session.turn
        return min(until_due, self.asking_turns())

    def carted_once(self) -> bool:
        return self.stand_in is not None or bool(self.catalog.cart)

    def read_before_cart(self, key: Key) -> bool:
        return int((self.catalog.stock.get(key) or {}).get("turn") or 0) <= self.stand_in_turn

    def look_to_first_cart(self) -> None:
        try:
            self.interviewer.find_out()
        except Exception as exc:
            self.session.note(f"asking stopped: {type(exc).__name__}: {exc}")
            self.interviewer.awaiting_answer = False
        try:
            self.look(rounds=9)
        except Exception as exc:
            self.session.note(f"looking stopped: {type(exc).__name__}: {exc}")
        try:
            if self.read_store_words() and self.looking_turns() > TURN_RESERVE + 6:
                self.look(rounds=2)
        except Exception as exc:
            self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")

    def unhurried(self, spare: int = 0) -> bool:
        return self.session.turns_left() > TURN_RESERVE + spare and not self.clock.late()

    def looking_unhurried(self, spare: int = 0) -> bool:
        return self.looking_turns() > TURN_RESERVE + spare and not self.clock.late()

    @staticmethod
    def led_by(order: List[Key], key: Key) -> List[Key]:
        return [key] + [k for k in order if k != key]

    def misses_none(self, key: Key) -> bool:
        return not self.faint_on_one(key)

    def nearest_over_limit(self, open_keys: List[Key]) -> Optional[Key]:
        over = [k for k in self.sieve.only_over() if not open_keys or self.sieve.trust(k) >= SURE_FIT]
        if open_keys and not over and not (self.stand_in or self.catalog.cart) and all(map(self.faint_on_one, open_keys[:12])):
            over = list(filter(self.misses_none, self.sieve.only_over()))
        if not over:
            if not self.over_noted:
                self.over_noted = True
                near = [k for k in self.judge.verdicts if self.sieve.just_over(k)]
                self.session.note(f"nothing fits within {self.order.budget} and no listing just over it does: moved_on={self.order.moved_on} brand={self.order.brand!r} over the limit: {len(near)} "
                                  + "; ".join(f"{str((self.catalog.pages.get(k[0]) or {}).get('title'))[:28]}|{self.catalog.variant_of(k).get('options')}|{(self.catalog.stock.get(k) or {}).get('price')}|"
                                              f"{(self.judge.verdicts[k].get('met') or [])}|{self.judge.verdicts[k].get('kind_ok')}" for k in near[:8]))
            return None
        choice = self.named_nearest = over[0]
        title = str((self.catalog.pages.get(choice[0]) or {}).get("title") or "")[:50]
        self.session.note(f"nothing fits within {self.order.budget}: nearest {choice} {title!r} at {(self.catalog.stock.get(choice) or {}).get('price')} "
                          f"turn={self.session.turn} pages={len(self.catalog.pages)}")
        return choice

    def spoken_for_within(self, open_keys: List[Key]) -> bool:
        if open_keys:
            return False
        near = next((k for k in self.sieve.near_misses() if k not in self.sieve.gone and self.sieve.misses_only_item_words(k)), None)
        if near is not None and not self.within_noted:
            self.within_noted = True
            self.session.note(f"nothing fits within {self.order.budget}, but {near} misses only values read back from the item's name: no listing over it is named")
        return near is not None

    def misses_left(self, first_cart: bool) -> List[Key]:
        left = [k for k in self.sieve.near_misses() if k not in self.sieve.gone]
        if first_cart:
            left = [k for k in left if self.worded_request(k)]
        return left

    def alone_and_sure(self, key: Key) -> bool:
        return self.facts_alone(key) and self.answers_sure(key)

    def cart_standing(self, key: Key, tests: Tuple[Callable[[Key], Any], ...]) -> Tuple[Any, ...]:
        return (self.faint_on_one(key),) + tuple(not test(key) for test in tests)

    def cart_order(self, order: List[Key], open_keys: List[Key]) -> List[Key]:
        sieve, stages = self.sieve, []
        if not self.catalog.cart:
            stages.append((self.meets_all_known, sieve.keeps_request, self.firm_on_opening, sieve.meets_chosen, self.alone_and_sure))
        if self.stand_in is not None and sieve.changed_since_cart():
            stages.append((sieve.holds_everything, sieve.keeps_changes))
        for tests in stages:
            order.sort(key=lambda k: self.cart_standing(k, tests))
        return self.keep_carted(order, fitting=open_keys)

    def candidates_to_check(self, order: List[Key]) -> List[Key]:
        cards = DECIDE_CARDS - 2
        pool = order[:cards] + [k for k in self.sieve.near_misses() if k not in order and k not in self.sieve.gone][:2]
        if not any(self.sieve.fits(k) for k in pool):
            pool += [k for k in self.own_word_misses() if k not in pool][: DECIDE_CARDS - len(pool)]
        return pool if self.stand_in is None else self.with_leaders(pool, min(len(order), cards))

    def own_word_misses(self) -> List[Key]:
        out = []
        for key in self.sieve.near_misses():
            verdict = self.judge.verdicts.get(key) or {}
            met = (verdict.get("met") or [])[: len(self.order.requirements)]
            missed = [r for x, r in zip(met, self.order.requirements) if not x]
            if key in self.sieve.gone or not verdict.get("kind_ok") or len(met) < len(self.order.requirements) or len(missed) != 1:
                continue
            requirement = missed[0]
            page = self.catalog.pages.get(key[0]) or {}
            if self.matcher.kind(requirement) in ("material", "fact") and any(Text.entries(value) for _, value in self.matcher.named_facts(page, requirement)):
                out.append(key)
        return out

    def record_repaired(self, record_before: str) -> bool:
        if json.dumps(self.order.requirements, sort_keys=True, default=str) == record_before or self.record_repairs >= 2:
            return False
        self.record_repairs += 1
        self.judge.settle()
        if self.looking_unhurried():
            self.planner.add_queries(self.planner.value_queries(), first=True)
            self.look(rounds=2, enough=1)
        return True

    def lead_with_pick(self, order: List[Key], pool: List[Key], picked: Optional[Key]) -> Tuple[List[Key], Optional[Key]]:
        if picked is None:
            return order, picked
        picked = self.best_by_figure(pool, picked=picked)
        order = self.led_by(order, picked)
        if self.stand_in is not None or self.facts_alone(picked):
            return order, picked

        def alone(key: Key) -> bool:
            return all(test(key) for test in (self.facts_alone, self.firm_on_opening)) and self.check_marks.get(key) == "Y"
        plain = next((k for k in order if alone(k) and self.sieve.trust(k) >= self.sieve.trust(picked) - 1e-9), None)
        if plain is None:
            return order, picked
        self.session.note(f"the first cart goes to {plain}: each value of the request stands alone in its own facts")
        return self.led_by(order, plain), plain

    def firm_and_complete(self, key: Key) -> bool:
        return self.firm_on_opening(key) and self.meets_all_known(key)

    def borne_out(self, picked: Optional[Key]) -> bool:
        if picked is None or self.check_marks.get(picked) != "Y" or not self.takes_first_cart(picked):
            return False
        return self.questions_settled() and self.firm_and_complete(picked)

    def look_on_early(self, picked: Optional[Key]) -> bool:
        unborne = self.early_stop and self.stand_in is None and not self.borne_out(picked)
        if unborne:
            self.session.note(f"the early end of the looking at turn {self.session.turn} is not borne out by the check: looking on")
            self.early_stop = False
            self.no_early_stop = True
            self.look(rounds=9)
        return unborne

    def dig_before_cart(self, hunt: bool) -> None:
        try:
            if hunt:
                self.hunt_best()
            self.dig_until_sure()
        except Exception as exc:
            self.session.note(f"looking before the first cart stopped: {type(exc).__name__}: {exc}")

    def dig_once(self, picked: Optional[Key]) -> bool:
        ready = picked is not None and self.firm_and_complete(picked)
        due = self.stand_in is None and not ready and not self.dug_early and self.looking_unhurried(4)
        if due:
            self.session.note(f"nothing reads complete at turn {self.session.turn}: looking further before the first cart")
            self.dug_early = True
            self.dig_before_cart(hunt=True)
        return due

    def firm_marked_first(self, order: List[Key], picked: Optional[Key]) -> List[Key]:
        if self.stand_in is not None or picked is not None and self.firm_and_complete(picked):
            return order

        def place(key: Key) -> Tuple[bool, bool]:
            return not self.meets_all_known(key), self.check_marks[key] == "?"
        bar = self.sieve.spoken_misses(order[0])
        firm = [k for k in order if self.firm_on_opening(k) and self.sieve.spoken_misses(k) <= bar]
        best = min((k for k in firm if self.check_marks.get(k) in ("Y", "?")), key=place, default=order[0])
        if best != order[0]:
            self.session.note(f"the first cart goes to {best}: firm on the request and never marked as missing anything")
            order = self.led_by(order, best)
        return order

    def grace_taken(self, first_cart: bool, open_keys: List[Key], lead: Key) -> bool:
        loose = first_cart and bool(open_keys) and not self.cart_grace and (self.sieve.trust(lead) < LIKELY_FIT or not self.meets_all_known(lead))
        if loose and self.unhurried(CART_GRACE + 10):
            self.cart_grace = CART_GRACE
            self.session.note(f"the first cart moves {CART_GRACE} turns back at turn {self.session.turn}: the best in hand reads loosely")
            self.dig_before_cart(hunt=False)
            return True
        return False

    def hunt_past_check(self, none_fit: bool, picked: Optional[Key]) -> bool:
        if not none_fit or picked is not None or self.decide_hunted or not self.looking_unhurried(2):
            return False
        self.decide_hunted = True
        self.session.note("read word for word, no candidate meets every requirement: looking further")
        if not self.sweep(force=True) and self.planner.rethink_searches("none of the candidates meets every requirement the shopper's words set"):
            self.look(rounds=3, enough=1)
        return True

    def nearby_first(self, order: List[Key]) -> List[Key]:
        counts = [self.near_count(k) for k in order]
        lead = order[counts.index(max(counts))]
        if self.near_count(lead) > counts[0]:
            self.session.note(f"the first cart goes to {lead}: it names a neighbouring word for a need no listing meets")
            order = self.led_by(order, lead)
        return order

    def stock_rereadable(self, spare: int) -> bool:
        return self.session.has("inspect_stock") and self.session.turns_left() > spare

    def reread_stale(self, order: List[Key]) -> bool:
        if not self.stock_rereadable(4):
            return False
        stale = [k for k in order[:3] if self.read_before_cart(k) and k not in self.catalog.cart]
        lead = order[0]
        if lead in stale:
            self.session.send([StoreSession.call("inspect_stock", product_id=pid, sku=sku) for pid, sku in stale])
            if self.reader.hear()[0]:
                self.judge.settle()
                return True
            sold = [k for k in stale if self.sieve.on_sale(k) is False]
            self.sieve.gone |= set(sold)
            if lead in sold:
                self.session.note(f"read again before the next cart: {len(sold)} of {len(stale)} leading listings are gone or over the limit")
                return True
        return False

    def cart_choice(self, choice: Key) -> None:
        pid, sku = choice
        adds, held = choice not in self.catalog.cart, self.stand_in
        group = [StoreSession.call("add_to_cart", product_id=pid, sku=sku)] if adds else []
        if self.session.has("inspect_stock"):
            group.append(StoreSession.call("inspect_stock", product_id=pid, sku=sku))
        if held in self.catalog.cart and held != choice and self.session.has("remove_from_cart"):
            group.append(StoreSession.call("remove_from_cart", product_id=held[0], sku=held[1]))
            self.catalog.cart.remove(held)
        backups = self.planner.to_open(CART_BACKUPS * OPEN_BATCH)[:CART_BACKUPS] if held is None and adds and self.session.turns_left() > TURN_RESERVE else []
        self.session.send(group + backups)
        if held is not None or choice not in self.catalog.cart:
            return
        self.stand_in_turn = self.session.turn
        self.stand_in = choice
        self.values_at_cart = [tuple(Text.lowered(r.get(field)) for field in ("property", "value")) for r in self.order.requirements]

    def over_limit(self, price: Any) -> bool:
        budget = self.order.budget
        return isinstance(price, float) and budget is not None and price > budget + 1e-9

    def lose(self, choice: Key) -> None:
        self.sieve.gone.add(choice)
        self.sieve.lost_titles.add(Text.lowered((self.catalog.pages.get(choice[0]) or {}).get("title")))

    def replace_lost(self, choice: Key) -> None:
        self.lose(choice)
        self.reader.pending_line = ""
        if self.unhurried():
            self.store_words_again()
            self.refill(choice, wide=not any(self.sieve.firm(k) for k in self.sieve.ranked() if k not in self.sieve.gone))
        left = [k for k in self.sieve.ranked() if k not in self.sieve.gone]
        if len([k for k in left if self.sieve.firm(k)]) < 2 and self.unhurried():
            self.planner.kin_done.clear()
            self.planner.add_queries(self.planner.kin_queries() + self.planner.shelf_queries(6), first=True)
            rounds, enough = (3, 2) if left else (5, 1)
            self.look(rounds=rounds, enough=enough)
        self.hunt_on()

    def store_words_again(self) -> None:
        try:
            self.read_store_words()
        except Exception as exc:
            self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")

    def look_after_change(self, choice: Key, was_fit: bool) -> bool:
        self.judge.settle()
        try:
            self.read_store_words()
        except Exception as exc:
            self.session.note(f"store words stopped: {type(exc).__name__}: {exc}")
        lost = not self.sieve.fits(choice)
        if lost:
            if self.choice_gone(choice, was_fit=was_fit):
                self.sieve.gone.add(choice)
            if self.session.turns_left() > TURN_RESERVE and not self.clock.late():
                self.after_change_searches()
                fresh = self.planner.next_searches(self.session.group_size)
                if fresh:
                    self.session.send(fresh)
                    self.reader.hear_quietly()
                opens = self.planner.to_open(self.session.group_size * OPEN_BATCH, allowance=len(self.catalog.pages) + 60)
                if opens and not self.session.over:
                    self.session.send(opens[: self.session.group_size])
                    self.reader.hear_quietly()
                self.judge.settle()
                self.store_words_again()
            if not [k for k in self.sieve.ranked() if k not in self.sieve.gone] and self.session.turns_left() > TURN_RESERVE and not self.clock.late():
                self.refill(choice, wide=False)
            if not [k for k in self.sieve.ranked() if k not in self.sieve.gone] and self.session.turns_left() > TURN_RESERVE and not self.clock.late():
                self.look(rounds=4, enough=1)
            self.hunt_on()
        return lost

    def reply_owed(self) -> bool:
        self.answer_with_owed()
        return self.reader.hear()[0]

    def judged_lost(self, choice: Key, was_fit: bool) -> bool:
        self.judge.settle()
        lost = self.choice_gone(choice, was_fit)
        if lost and (was_fit or not self.sieve.affordable(choice)):
            self.sieve.gone.add(choice)
        return lost

    def reread_choice(self, choice: Key, was_fit: bool) -> bool:
        read_at = int((self.catalog.stock.get(choice) or {}).get("turn") or 0)
        if self.session.turn > read_at and self.stock_rereadable(2):
            self.session.send([StoreSession.call("inspect_stock", product_id=choice[0], sku=choice[1])])
            late_change, _ = self.reader.hear()
            seen = self.catalog.stock.get(choice) or {}
            if seen.get("in_stock") is False or self.over_limit(seen.get("price")):
                self.lose(choice)
                return True
            return late_change and self.judged_lost(choice, was_fit)
        return False

    def reply_lost(self, choice: Key, was_fit: bool) -> bool:
        if not self.order.unanswered or not self.session.has("message") or self.session.turns_left() < 3:
            return False
        self.reply_before_paying()
        return self.reader.hear()[0] and self.judged_lost(choice, was_fit)

    def put_in_cart(self, choice: Key, was_fit: bool) -> str:
        self.cart_choice(choice)
        seen = self.catalog.stock.get(choice) or {}
        over_budget = self.over_limit(seen.get("price"))
        changed, asks = self.reader.hear()
        if seen.get("in_stock") is False or over_budget:
            self.replace_lost(choice)
            return "lost"
        if changed and self.look_after_change(choice, was_fit):
            return "lost"
        if asks and self.reader.pending_line and self.reply_owed():
            return "again"
        return "lost" if self.reread_choice(choice, was_fit) or self.reply_lost(choice, was_fit) else ""

    def look_past_cart(self) -> bool:
        due = not self.looked_past_cart and not self.sure_choice() and self.unhurried(6)
        if due:
            self.session.note(f"looking on past the cart at turn {self.session.turn}: the choice is not settled")
            self.looked_past_cart = True
            self.hunt_on()
        return due

    def choice_left(self) -> Optional[Key]:
        if self.can_abstain() and not [k for k in self.sieve.ranked() if k not in self.sieve.gone]:
            over = self.sieve.only_over()
            if over:
                self.named_nearest = over[0]
                return self.named_nearest
        alive = [k for k in self.catalog.cart if k not in self.sieve.gone]
        if alive:
            return alive[-1]
        self.judge.settle()
        nearest = self.sieve.closest()
        if nearest is None:
            return None
        carts = not self.can_abstain() or self.stand_in is not None or self.worded_request(nearest)
        if carts and nearest not in self.catalog.cart and self.session.turns_left() >= 2:
            self.session.send([StoreSession.call("add_to_cart", product_id=nearest[0], sku=nearest[1])])
            self.reader.hear_quietly()
        return nearest if nearest in self.catalog.cart or self.can_abstain() else None

    def place_order(self, choice: Optional[Key]) -> List[Dict[str, Any]]:
        for _ in range(3):
            if choice is None or self.session.over or self.session.turns_left() < 1:
                break
            if self.order.unanswered and self.session.has("message") and self.session.turns_left() >= 2:
                self.reply_before_paying()
            if choice == self.named_nearest:
                choice = self.nearest_now(choice)
                if choice is None:
                    break
            elif not self.clock.overdue():
                self.look_again(choice)
            if self.catalog.heard:
                if self.reader.hear()[0]:
                    self.judge.settle()
                    if choice == self.named_nearest:
                        choice = self.nearest_now(choice, read=False)
                        if choice is None:
                            break
                    elif not self.sieve.fits(choice):
                        self.sieve.gone.add(choice)
                        choice = self.recart() or choice
            observations = self.session.send([self.final_action(choice)])
            if self.session.over:
                break
            changed, asks = self.reader.hear()
            if asks and self.reader.pending_line and self.session.turns_left() >= 2:
                changed = self.reply_owed() or changed
            if changed and self.session.turns_left() >= 3:
                self.judge.settle()
                if choice == self.named_nearest:
                    choice = self.nearest_now(choice, read=False)
                elif not self.sieve.fits(choice):
                    self.sieve.gone.add(choice)
                    choice = self.recart() or choice
            if not observations:
                break
        return self.session.dialogue

    def run(self) -> List[Dict[str, Any]]:
        question = self.reader.read_request()
        self.order.opening, self.order.opening_budget = [dict(r) for r in self.order.requirements if r.get("stated")], self.order.budget
        first: List[Dict[str, Any]] = []
        if question and self.session.has("message"):
            first.append(self.interviewer.put(question))
        if self.order.listed and self.session.has("compare"):
            first.append(StoreSession.call("compare", product_ids=list(dict.fromkeys(k[0] for k in self.order.listed))[:OPEN_BATCH]))
        filters = [StoreSession.call("filter", category=guess, max_price=self.order.budget, in_stock=True, k=10) for guess in self.planner.label_guesses()[:5]] if self.session.has("filter") else []
        first.extend(self.planner.next_searches(self.session.group_size - len(first) - len(filters)))
        self.session.send(first + filters)
        self.interviewer.listen()
        if self.interviewer.pair_again and not self.order.pair_chosen and self.session.has("message") and not self.session.over:
            again = [self.interviewer.put(self.order.pair_question)] + self.planner.next_searches(self.session.group_size - 1)
            self.session.send(again)
            self.interviewer.listen()
        if self.order.pair_fallback and not self.order.pair_chosen:
            self.order.requirements += self.order.set_aside
            self.order.opening += [dict(r) for r in self.order.set_aside if r.get("stated")]
            self.order.brand = self.order.brand or self.order.pair_brand
            self.order.set_aside, self.order.pair_fallback = [], ""
            self.interviewer.plain_pending = self.order.invited or self.order.told_to_ask
            self.planner.add_queries(self.planner.value_queries(), first=True)
        self.look_to_first_cart()
        commits, choice = 0, None
        while not self.session.over and self.session.turns_left() >= 2 and commits < 5:
            held = self.best_held() if self.clock.overdue() else None
            if held is not None and self.can_abstain() and not any(self.sieve.trust(k) >= LIKELY_FIT for k in self.sieve.ranked() if k not in self.sieve.gone):
                over = [k for k in self.sieve.only_over() if self.sieve.trust(k) >= SURE_FIT]
                if over:
                    choice = self.named_nearest = over[0]
                    self.session.note(f"time is up at {self.clock.now():.0f}s: nothing fits within {self.order.budget}, naming the nearest {choice}")
                    break
            if held is not None:
                choice = held
                self.session.note(f"time is up at {self.clock.now():.0f}s: ordering the best listing in hand {choice}")
                break
            self.judge.rank_by_priority(every=True)
            carted = bool(self.catalog.cart) or self.stand_in is not None
            ranked = self.sieve.ranked()
            self.no_fit = all(k in self.sieve.gone for k in ranked)
            open_keys = [k for k in ranked if k not in self.sieve.gone]
            weak = (bool(open_keys) and not self.planner.search_asks and self.looking_turns() >= 14
                    and max(self.sieve.trust(k) for k in open_keys[:12]) < LIKELY_FIT)
            if (not open_keys or weak or not self.catalog.cart and not any(self.sieve.keeps_request(k) for k in open_keys)) and self.planner.rethink_searches():
                continue
            if (not open_keys or max(self.sieve.trust(k) for k in open_keys[:12]) < SURE_FIT) and self.sweep():
                continue
            rescue = [] if open_keys else self.named_near_misses()
            loosely = bool(open_keys) and max(self.sieve.trust(k) for k in open_keys[:12]) < LIKELY_FIT
            over_named = None
            if (not open_keys or loosely) and self.can_abstain() and not rescue and not self.spoken_for_within(open_keys):
                over_named = self.nearest_over_limit(open_keys)
                if over_named and not open_keys:
                    choice = over_named
                    break
            order = open_keys or rescue or self.misses_left(not carted)
            if not order:
                break
            only_misses = not (open_keys or rescue)
            if only_misses:
                if self.stand_in:
                    order = self.near_order(order)
                elif not carted and self.search_near_words():
                    continue
            order = self.cart_order(order, open_keys)
            pool, record_before = self.candidates_to_check(order), json.dumps(self.order.requirements, sort_keys=True, default=str)
            picked, none_fit = self.decide(pool)
            if self.record_repaired(record_before):
                continue
            if over_named is not None:
                if picked not in open_keys or self.check_marks.get(picked) != "Y":
                    choice = over_named
                    break
                self.named_nearest = None
                self.session.note(f"the check finds {picked} within the limit complete: it is ordered rather than {over_named} named")
            order, picked = self.lead_with_pick(order, pool=pool, picked=picked)
            if self.look_on_early(picked) or self.dig_once(picked):
                continue
            order = self.firm_marked_first(order, picked)
            if self.grace_taken(not carted, open_keys, order[0]) or self.hunt_past_check(none_fit, picked):
                continue
            if not open_keys and self.near_opens < 2 and self.looking_turns() > TURN_RESERVE + 1 and not self.clock.late():
                opens = self.planner.to_open(self.session.group_size * OPEN_BATCH, allowance=len(self.catalog.pages) + self.session.group_size * OPEN_BATCH)[: self.session.group_size]
                if opens:
                    self.near_opens += 1
                    self.session.note(f"nothing fits: {len(opens)} readings of unopened rows before a near miss is ordered")
                    self.session.send(opens)
                    self.reader.hear_quietly()
                    self.judge.settle()
                    continue
            if self.late_opens < 2 and self.looking_turns() > TURN_RESERVE + 1 and not self.clock.late():
                rows = self.planner.rows_for(order[0])
                if rows:
                    self.late_opens += 1
                    self.session.note(f"rows naming a value the choice half states: {len(rows)} readings before the order")
                    self.session.send(rows)
                    self.reader.hear_quietly()
                    self.judge.settle()
                    continue
            beyond = self.planner.rows_beyond() if not self.beyond_opened and self.stand_in is not None and self.looking_unhurried(1) else None
            if beyond is not None:
                self.beyond_opened = True
                if beyond:
                    self.session.note(f"{len(beyond)} readings of rows whose titles go past the best fitting figure")
                    self.session.send(beyond)
                    self.reader.hear_quietly()
                    self.judge.settle()
                    continue
            if only_misses and not carted and self.words_nearby:
                order = self.nearby_first(order)
            if self.stand_in is not None:
                if self.reread_stale(order):
                    continue
                order = self.plainer_first(self.held_if_plainer(order)) if open_keys else order
            choice, was_fit = order[0], self.sieve.fits(order[0])
            commits += 1
            title = str((self.catalog.pages.get(choice[0]) or {}).get("title") or "")[:50]
            fitting = f"{len(self.sieve.ranked())}: " + "; ".join(f"{str((self.catalog.pages.get(k[0]) or {}).get('title') or '')[:28]}|{self.catalog.variant_of(k).get('options')}|{[self.matcher.plain(k, r) for r in self.order.requirements]}|{(self.judge.verdicts.get(k) or {}).get('by')}" for k in self.sieve.ranked()[:4])
            self.session.note(f"commit {commits}: {choice} {title!r} fits={was_fit} turn={self.session.turn} pages={len(self.catalog.pages)} spent={self.desk.spent:.4f} calls={self.desk.calls} fitting: {fitting}")
            read_back = self.put_in_cart(choice, was_fit)
            if read_back == "lost":
                choice = None
            if read_back:
                continue
            if not self.look_past_cart():
                break
        return self.place_order(choice if choice is not None or self.session.over else self.choice_left())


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
