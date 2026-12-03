"""Shopping agent that asks about held-back requirements, then searches, carts and orders."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter as Tally
from difflib import SequenceMatcher
from itertools import zip_longest
from os import getenv
from time import monotonic
from typing import Any

from src.agent.proxy_client import ProxyClient

MODELS = {
    "chutes": ["zai-org/GLM-5.2-TEE"],
    "openrouter": ["z-ai/glm-5.2"],
}
# per-seat models: RECOMMENDED by default, ALTERNATIVE for comparison; MODEL_SET selects one
SONNET, SOL, HAIKU, GEMINI_FLASH, GLM_NEXT, QWEN_FLASH, GLM_BASE = ("anthropic/claude-sonnet-5.5", "openai/gpt-6-sol", "anthropic/claude-haiku-5.5",
                                                                    "google/gemini-3.8-flash", "z-ai/glm-5.3", "qwen/qwen3.8-flash", "z-ai/glm-5.2")
RECOMMENDED = {"plan": SOL, "judge": SOL, "hear": SONNET, "rank_needs": SOL, "priority_unit": HAIKU, "colour_check": HAIKU, "vocabulary": HAIKU,
               "search_better": GEMINI_FLASH, "rank": HAIKU, "names": HAIKU, "words": HAIKU, "search_plan": GLM_BASE, "audit": GLM_NEXT}
ALTERNATIVE = {"plan": SOL, "judge": GLM_NEXT, "hear": SOL, "rank_needs": GLM_NEXT, "priority_unit": QWEN_FLASH, "colour_check": QWEN_FLASH, "vocabulary": QWEN_FLASH,
               "search_better": GLM_NEXT, "rank": QWEN_FLASH, "names": QWEN_FLASH, "words": QWEN_FLASH, "search_plan": SOL, "audit": GLM_NEXT}
MODEL_SET = RECOMMENDED
SEAT_MODELS: dict[str, dict[str, list[str]]] = {"openrouter": {seat: [model, "z-ai/glm-5.2"] for seat, model in MODEL_SET.items()}}
CALLS_PER_TURN = 16
OPEN_BATCH = 5
OPEN_LIMIT = 400
SEARCH_LIMIT = 120            # counts shelf filters as well as searches
JUDGE_CARDS = 18
JUDGE_LIMIT = 120
EPISODE_SECONDS = 200.0
TOOL_REMINDER = "\n\nReply by calling the tool."
INCOMPLETE_REMINDER = "\n\nThe previous reply was incomplete ({}): write every field in full."
MODEL_CUTOFF = 210.0          # no model call starts past this many seconds
QUICK_TIMEOUT = 25
TURN_RESERVE = 6
CHANGE_RESERVE = 4            # turns held back while a shopper change is followed
READ_AHEAD = 5                # extra listings whose stock is rechecked after a cart add
FIRST_CART_ROOM = 9           # turns kept after the first cart add so changes can arrive
READ_FLOOR = 5                # the rows of the latest searches are opened only while more turns than this are left (the cart, the order and a spare)
EXPLORE_ROUNDS = 3
COLOUR_CHECKS = 3
EXPLORE_PER_ROUND = 12
SWAP_MIN = 0.2                # least share of read listings that must state the figure to outrank another amount
SWAP_RATIO = 2.0              # and how many times it must outnumber the first amount's listings
SHOWN_FIRST = 2               # picks that listings show which go ahead of picks only the request names
OVER_REACH = 1.35             # price factor up to which an over-limit listing is still read
NEAREST_REACH = 1.25          # price factor up to which an over-limit listing may be named nearest
OPEN_REACH = 1.6              # price factor for opening a row, since another variant may be cheaper
QUERY_LENGTH = 200
SIBLING_LIMIT = 40            # seen titles searched together with the values
PROBE_LIMIT = 12              # titles whose variants are searched by wanted colour or amount
FAMILY_LIMIT = 10             # seen titles searched on their own
MAKER_LIMIT = 4               # shelves filtered by the make of a matching listing
THINK_TOKENS = 3000
MIN_TOKENS = 900              # floor for every call, since a provider may think before the tool call
SAID_NEEDED = r"(?:(?:a|an|is|be|it|the)\s+)*(?:required|requirement|needed|necessary|essential|must|need|included|present|chosen|selected|provided)"
# quantities whose units carry a base-unit size, which allows converting between units
SIZED_QUANTITIES = ("length", "weight", "volume", "time")
VAGUE_QUANTITIES = frozenset({"", "other", "others", "none", "unknown"})   # a quantity answer that names nothing
WORD_ROUNDS = 4              # vocabulary rounds over the words of newly read listings
WORDS_SENT = 160
LATE_ROUNDS = 2              # extra rounds for words of listings that could still be ordered
FLUSH_ROUNDS = 4             # extra rounds, before a choice, for the unsent words of listings that could still be ordered
UNITS_SENT = 40
# fact labels about terms of sale, page markup or naming rather than the item itself
SALE_LABELS = re.compile(r"warrant|polic|certif|condition|service|deliver|shipping|postal|dangerous|origin|location|"   # terms of sale
                         r"description|html|span|div|margin|text_|style_line|li_|img|video|"                          # page markup
                         r"^model$|^brand$|^name$|^series$|^year$|variation", re.I)                                    # naming
# a negated forget ("don't forget the lid") is a reminder that adds, not a switch
CHANGE_WORDS = r"\b(?:instead|chang\w+|switch\w*|swap\w*|(?<!n't )(?<!n\u2019t )(?<!not )(?<!never )(?<!dont )forget|no longer|rather than|replac\w+)\b"
THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")     # the comma inside 10,000: part of the figure
# the asking part of a line that asks for a confirmation, and an opener that only frames it
CONFIRM_ASK = re.compile(r"[,;:\s—-]*(?:\b(?:(?:can|could|would|will) you\s+)?(?:please\s+)?confirm(?:\s+(?:that|this|it|for me|please))?\s*[.!?]*"
                         r"|\b(?:right|correct|okay|ok|yes|yeah|is that so)\s*\?+)\s*$", re.I)
CONFIRM_OPENER = re.compile(r"^(?:(?:oh|ok(?:ay)?|alright|got it|right|so|hey|hi|wait)\b[,!.—-]*\s*)*(?:(?:just|i'?m|i am)\s+)*"
                            r"(?:(?:making sure|confirming|checking|double[- ]checking|to (?:confirm|be sure|double[- ]check)"
                            r"|(?:(?:can|could|would|will) you\s+)?(?:please\s+)?confirm)\b[,:—-]*\s*(?:that\s+)?)?(?:so\s+)?", re.I)
YOURS = {"i": "you", "me": "you", "my": "your", "mine": "yours", "myself": "yourself", "i'm": "you're", "i’m": "you’re",
         "i've": "you've", "i’ve": "you’ve", "i'll": "you'll", "i’ll": "you’ll", "i'd": "you'd", "i’d": "you’d"}
BOUNDED = re.compile(r"\b(?:up ?to|below|under|less than|at most|max(?:imum)?|over|above|more than|at least|min(?:imum)?|within)\s*(?:of\s+)?\d|\d\s*[a-z]{0,10}\s+(?:and|or|&)\s+(?:below|under|less|above|over|more|up)\b")     # a figure used as a bound
NOT_A_PROPERTY = re.compile(r"(?<![\w-])(?:categor(?:y|ies)|budget|prices?|availab(?:le|ility)|(?:in[- ]|out of )stock|stock(?: status| level| availability))(?![\w-])|^stock$")
# a question names one property, alone and singular, so the shopper's reader can tell what is meant
ASK_ALONE = "What {} do you need?"
# opening-turn question about the use, sent only when the request invites consultation
PLAIN_QUESTION = "What will you use it for?"
# closing question that hands the reason back to the shopper
REASON_QUESTION = "You want the {} for {}. For that use, what does it need to have?"
# the same hand-back when the reason does not read as a phrase after "for": it quotes nothing
REASON_PLAIN = "For the use you told me about, what does the {} need to have?"
# grammar words that lead into a use; what is left after them may follow "for"
USE_LEAD_INS = [
    r"(?:since|because|as|so)\s+",
    r"(?:this|it|that)(?:\s+(?:purchase|item|one|product))?(?:'s|\s+is|\s+will\s+be|'ll\s+be|\s+would\s+be|\s+was|\s+has\s+to\s+be|\s+needs\s+to\s+be|\s+must\s+be|\s+should\s+be)\s+",
    r"(?:this|it|that)(?:\s+also)?\s+(?:serves|doubles|will\s+serve|will\s+be\s+given|is\s+going\s+to\s+be\s+given)\s+(?=as\s)",
    r"(?:this|it|that)(?:'s|\s+is)\s+going\s+(?:in|into|toward|towards)\s+",
    r"(?:this|it|that)(?:'s|\s+is)\s+going\s+to\s+be\s+",
    r"(?:this|it|that)(?:'ll|\s+will)\s+(?:get|see|take)\s+",
    r"(?:they|these|those)(?:'re|\s+are)\s+",
    r"(?:the|these)\s+\w+\s+are\s+(?=for\s)",
    r"(?:this|the|that|my)\s+\w+(?:\s+\w+)?\s+(?:is|will\s+be)\s+(?=(?:a|an|for|as|meant|intended|mainly|mostly|essentially)\s)",
    r"(?:the|its|their|my)\s+(?:main\s+|intended\s+|real\s+|whole\s+)?(?:purpose|reason|use|plan|purchase|item|point)(?:\s+(?:of|for)\s+(?:this|it|the\s+\w+(?:\s+\w+)?))?(?:\s+here)?\s+(?:is|will\s+be)\s+",
    r"(?:i|we)(?:'ll|\s+will|'m|\s+am|'re|\s+are)?(?:\s+be)?\s+(?:need|needing|use|using|want|wanting|buy|buying|get|getting|order|ordering)(?:\s+(?:it|this|one|them|these))?\s+(?=(?:for|as|in|at|on|to\s+use\s+(?:at|in|on))\s)",
    r"(?:i|we)(?:'m|\s+am|'re|\s+are)\s+(?=\w+ing\b)",
    r"(?:meant|intended|supposed)\s+to\s+be\s+",
    r"(?:mainly|mostly|primarily|really|just|basically|actually|simply|essentially|also|meant|intended|needed|designed|going\s+to\s+be\s+used|to\s+be\s+used|used|bought|getting\s+it)\s+",
    r"(?:when|while)\s+(?=\w+ing\b)",
    r"(?:for|as|in|at|on|to\s+use\s+(?:at|in|on))\s+",
]
# a phrase after "for" starts with a determiner, a possessive, a number word or an -ing word
USE_PHRASE_START = r"(?:a|an|the|my|our|his|her|their|your|some|someone|somebody|everyone|anyone|people|two|three|four|five|daily|everyday|regular|heavy|\w{3,}ing)\b"
USE_FINITE = r"\b(?:is|are|was|were|will|would|should|must|can|could|has|have|had|needs|wants|told|said|asked|says|uses|gets|likes|loves|keeps|plans|planned|wrote)\b"
USE_RELATIVE = r"\b(?:who|whom|whose|which|that|where|when|i|we|she|he|they|you)\b"
CLOSE_AFTER = 3               # property questions per reason before the use is asked about
REASON_AFTER = 6              # property questions per reason before the reason is handed back
CLOSING_ROOM = 3              # extra questions the closing questions may use
PLAIN_DRY_ASKS = 0            # property questions for a reason implying none, after the use question drew nothing
FLOOR_QUESTIONS = 5           # costed questions past the free ones; beyond them asking costs nothing
USE_FIRST = True              # ask about the use before handing a reason back
CLOSING_QUESTIONS = True
ASK_WIDE = 4
ASK_AFTER_PAIR = 6            # property questions after the shopper picked between two wishes
WAIT_TURNS = 2                # turns a question waits while only listings over the limit meet the wish the shopper picked
ASK_UNHEARD = 3               # property questions while no held-back requirement has surfaced
ASK_PER_REASON = 6
ASK_NARROW = 3                # questions of three or four properties before dropping to pairs
ASK_LIMIT = 10
ASK_AFTER_ONE = 2             # property questions once one requirement is out and another is expected
ASK_TURNS = 10                # turns kept free of questions for the cart, changes and order
ASK_SHELF = 14
CLASSIFIERS = {"type", "kind", "sort", "variety", "category", "style"}   # words that classify, naming no property alone
MIXED_COLOURS = 2             # a word filed under more colours than this names none of them
BEST_ROUNDS = 3
BEST_EXTRA = 2                # extra rounds, each only if the previous one found a better figure
FORM_LIMIT = 6
APART_LIMIT = 6               # searches with a decimal figure set apart from its unit that follow the value searches
HUNT_RULES = 4
READ_FIGURES = 3              # figures read before a lack of better ones is believed
FIGURE_LIMIT = 150
# fit confidence, from the firmest evidence (store-stated values) to the faintest (other wording only)
FIRM_FIT, SURE_FIT, LIKELY_FIT, UNSURE_FIT, FAINT_FIT = 1.0, 0.85, 0.5, 0.3, 0.1
AGAINST_FIT = 0.05            # the page states a different value: scores under a merely unclear listing
LIST_ENTRIES = 4              # most entries of a listed fact for a member value to count as the fact's own

_proxy = ProxyClient(timeout=90, max_retries=2)
_proxy_quick = ProxyClient(timeout=QUICK_TIMEOUT, max_retries=1)


def lowered(text: Any) -> str:
    # a double prime after a figure stands for inches
    plain = re.sub(r"(?<=\d)\s?(?:''|\u2033|\u201d|\")(?=[\s,;:/)\]x\u00d7*-]|$)", " inch", str(text or "").lower())
    return " ".join(plain.split())


def word_list(text: Any) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", lowered(text))


# a sentence that states a preference, and one that doubts two wishes can be had together
PREFER_CUE = re.compile(r"\b(?:prefer|preferably|preferred|my preference|ideally|(?:first|top|number one) (?:choice|pick)|rather|fan of|favou?rite|partial to|loyal to|keen on"
                        r"|go (?:with|for)|opt for|stick with|lean towards?|would be (?:great|nice|ideal|perfect|lovely|best|my pick)"
                        r"|if (?:possible|available))\b", re.I)
# a name right after these is not wished for: a negation (anything but X, other than X) or an owner (to go with my X)
NOT_WISHED = re.compile(r"\b(?:not|no|avoid|but|except|than|without|nor|my|our|his|her|their)\s+(?:a\s+|an\s+|the\s+|any\s+)?$", re.I)
NO_BRAND = re.compile(r"(?:no\s*brand|none|n\s*/?\s*a|generic|unbranded|other|others|oem|no)")
DOUBT_CUE = re.compile(r"\b(?:both|doubt\w*|not sure|unsure|not convinced|together)\b", re.I)
# the verbs that choose among fitting listings: in the sentence that states the priority they choose, they do not wish
CHOOSE_CUE = re.compile(r"go (?:with|for)|opt for|stick with", re.I)


def singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    if len(word) > 4 and word.endswith("ie"):
        return word[:-2] + "y"
    if len(word) > 4 and word.endswith(("ve", "fe")):
        return word[:-2] + "f"      # folds -ve and -fe endings into -f
    return word


def closed_up(text: Any) -> str:
    """Joins a figure to the unit that follows it (3 cm -> 3cm)."""
    return re.sub(r"(\d)\s+(?=[a-z]{1,4}\b)", r"\1", lowered(text))


def hyphen_apart(text: str) -> str:
    """Sets a figure apart from a word a hyphen joins it to (8-piece -> 8 piece, 4-inch -> 4 inch); a word that runs on
    into another hyphen or a figure is no unit (3-in-1)."""
    return re.sub(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)-([a-z]+)(?![a-z0-9-])", r"\1 \2", text)


def same_word(one: str, other: str) -> bool:
    if one == other:
        return True
    short, long = sorted((one, other), key=len)
    return len(short) >= 4 and not short[0].isdigit() and long.startswith(short) and len(long) - len(short) <= 2


def stems(text: Any) -> set[str]:
    return {singular(w) for w in word_list(closed_up(text))}


def label_key(text: Any) -> str:
    """Category label as singular words, so two spellings compare equal."""
    return " ".join(singular(w) for w in word_list(str(text).replace("&", " and ")) if w != "and")


def figures_in(text: Any) -> list[float]:
    """Read decimal figures from the observed text without a fixed word vocabulary."""
    low = re.sub(r"(?<=\d),(?=\d{1,2}(?!\d))", ".", re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", lowered(text)))
    return [float(value) for value in re.findall(r"\d+(?:\.\d+)?", low)]


def money(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def one_word_terms(terms: Any) -> set[str]:
    out: set[str] = set()
    for term in terms if isinstance(terms, list) else []:
        word = lowered(term).strip()
        if re.fullmatch(r"[a-z]+", word):
            out.update((word, singular(word)))
    return out


class Glossary:
    """Colour, material and unit vocabulary the reader supplies during an episode."""

    def __init__(self) -> None:
        self.colour_words: dict[str, tuple[str, ...]] = {}   # word -> colour families it is filed under
        self.near_colours: dict[str, tuple[str, ...]] = {}   # a tone of its own -> basic colours it is sometimes filed under
        self.material_spellings: dict[str, set[str]] = {}
        self.material_membership: dict[str, set[str]] = {}
        self.material_answers: dict[str, list[set[str]]] = {}
        self.unit_by_spelling: dict[str, str] = {}
        self.unit_size: dict[str, tuple[str, float]] = {}    # unit -> (what it measures, size in the base unit)
        self.unit_quantity: dict[str, str] = {}
        self.sent: set[str] = set()                          # listing words and units sent, and the required colours
        self.values_sent: set[str] = set()                   # every required value sent
        self.omitted: set[str] = set()                       # words an answer left out, sent again once
        self.answered_values: set[str] = set()
        self.pages: set[str] = set()
        self.pages_seen = 0
        self.rounds = 0
        self.word_rounds = 0                                 # counts only rounds that carried listing words
        self.late_rounds = 0
        self.flushes = 0
        self.item_words: set[str] = set()
        self.checked: set[str] = set()
        self.refused: set[str] = set()
        self.checks = 0

    @staticmethod
    def misspelt(word: str, colour: str) -> bool:
        """A spelling that only resembles the colour's name: its letters shuffled (bule), one letter more or one fewer (beilge),
        or three or four of its letters cut out of it (blk); a shop's colour filter never matches it."""
        if word == colour or len(colour) < 4:
            return False
        if sorted(word) == sorted(colour):
            return True
        if abs(len(word) - len(colour)) == 1 and SequenceMatcher(None, word, colour).ratio() >= 0.8 and not word.startswith(colour):
            return True
        letters = iter(colour)
        return 3 <= len(word) <= 4 and len(word) < len(colour) - 1 and all(ch in letters for ch in word)

    def colours_of_word(self, word: str) -> tuple[str, ...]:
        """Colours a word stands for; item-name words count only as a colour they name."""
        if word in self.colour_words:
            families = tuple(f for f in self.colour_words[word] if not self.misspelt(word, f))
            if len(families) > MIXED_COLOURS:
                return ("multi",)
            return () if word in self.item_words and word not in families else families
        return (word,) if any(word in families for families in self.colour_words.values()) else ()

    def names_a_colour(self, text: Any) -> bool:
        return any(self.colours_of_word(word) for word in word_list(text))

    def may_be_colour(self, value: str) -> bool:
        return self.names_a_colour(value) or lowered(value).strip() not in self.answered_values

    def colour_of(self, value: str) -> str:
        found = {family for word in word_list(value) for family in self.colours_of_word(word)}
        return next(iter(found)) if len(found) == 1 else ""

    def colours_named_in(self, text: Any) -> list[tuple[str, ...]]:
        found: list[tuple[str, ...]] = []
        for word in re.findall(r"[\w-]+", str(text or "").lower()):
            if self.colours_of_word(word):
                found.append(self.colours_of_word(word))
            elif "-" in word:
                parts = [self.colours_of_word(part) for part in word.split("-") if self.colours_of_word(part)]
                found += parts if len(parts) == 1 else []
        return found

    def words_for_colour(self, family: str) -> list[str]:
        return [word for word, families in self.colour_words.items() if family in families and len(families) <= MIXED_COLOURS]

    def material_words(self, value: str) -> set[str]:
        name = " ".join(word_list(value))
        return self.material_spellings.get(name, set()) | self.material_membership.get(name, set())

    def other_material_words(self, family: set[str]) -> list[set[str]]:
        return [words for words in self.material_spellings.values() if words != family]

    def unit_named(self, word: str) -> str:
        plain = lowered(word).strip()
        return self.unit_by_spelling.get(plain) or self.unit_by_spelling.get(Errand.unit_word(plain), plain)

    def listing_units(self, unit: str) -> dict[str, float]:
        """Other units a listing may use for this quantity, with their size ratio to this unit."""
        known = self.unit_size.get(unit)
        if known is None:
            return {}
        out: dict[str, float] = {}
        for name, (kind, size) in self.unit_size.items():
            if kind != known[0]:
                continue
            ratio = size / known[1]
            step = max(ratio, 1 / ratio)
            tens = 10.0 ** round(math.log10(step))
            if abs(step - tens) <= 0.005 * step:
                step = tens
            elif kind == "time":
                if step > 12.5 or abs(step - round(step)) > 0.02 * step:
                    continue
                step = float(round(step))     # near-whole time ratios (12 months a year, about 30 days a month)
            elif step >= 12:
                continue
            out[name] = step if ratio >= 1 else 1 / step
        return out

    def weighs(self, unit: str) -> bool:
        return bool(re.fullmatch(r"(?:weight|power)", self.unit_quantity.get(unit, "")))

    @staticmethod
    def dumped(words: set[str], sent: set[str]) -> bool:
        """True for a long list that mostly echoes the words the reader was sent."""
        return len(words) >= 9 and len(words & sent) * 2 > len(words)

    @staticmethod
    def material_entry(entry: Any, listing_words: set[str]) -> set[str]:
        given = {lowered(w).strip() for w in entry.get("words") or []} if isinstance(entry, dict) and isinstance(entry.get("words"), list) else set()
        given = {w for w in given if re.fullmatch(r"[a-z]+", w)}
        return set() if Glossary.dumped(given, set(listing_words)) else one_word_terms(sorted(given))

    def another_unit(self, name: str, kind: str, size: float | None) -> bool:
        """True when the spelling is already a known unit of another quantity or size."""
        known = self.unit_by_spelling.get(name)
        if known is None:
            return False
        if self.unit_quantity.get(known) and kind and self.unit_quantity[known] != kind:
            return True
        had = self.unit_size.get(known)
        return bool(had and size and abs(had[1] - size) > 0.005 * max(had[1], size))

    def take_in(self, answer: dict, values: list[str], listing_words: set[str] = frozenset(), unit_words: set[str] = frozenset()) -> None:
        """Merges one vocabulary answer into the glossary and marks its values as answered."""
        for entry in answer.get("colours") if isinstance(answer.get("colours"), list) else []:
            if not isinstance(entry, dict):
                continue
            word = lowered(entry.get("word")).strip()
            colours = entry.get("colours") if isinstance(entry.get("colours"), list) else []
            families = tuple(dict.fromkeys(lowered(c).strip() for c in colours if lowered(c).strip()))
            if families and re.fullmatch(r"[a-z]{3,}", word) and word not in self.colour_words and word not in self.refused:      # too short to name a colour
                self.colour_words[word] = families
                near = entry.get("near") if isinstance(entry.get("near"), list) else []
                near = tuple(dict.fromkeys(lowered(c).strip() for c in near if lowered(c).strip() and lowered(c).strip() not in families))
                if near:
                    self.near_colours[word] = near
        for entry in answer.get("materials") if isinstance(answer.get("materials"), list) else []:
            if not isinstance(entry, dict):
                continue
            name = " ".join(word_list(entry.get("material")))
            words = self.material_entry(entry, listing_words)
            if len(name.split()) >= 2:
                # a lone word equal to the last word of a longer material name is only a wider kind
                words = {w for w in words if singular(w) != singular(name.split()[-1])}
            if name and words:
                # vote across rounds: a word stays when enough of the answers include it
                given = self.material_answers.setdefault(name, [])
                given.append(words)
                votes = Tally(w for one in given for w in one)
                need = 1 if len(given) <= 2 else max(2, math.ceil(0.4 * len(given)))
                self.material_spellings[name] = {w for w, n in votes.items() if n >= need} or given[0]
        parsed = []
        for entry in answer.get("units") if isinstance(answer.get("units"), list) else []:
            if not isinstance(entry, dict):
                continue
            if not isinstance(entry.get("unit"), str) or not isinstance(entry.get("quantity"), str):
                continue
            spellings = [s for s in entry.get("spellings", []) if isinstance(s, str)] if isinstance(entry.get("spellings"), list) else []
            names = list(dict.fromkeys(n for n in (lowered(x).strip() for x in [entry.get("unit"), *spellings]) if re.fullmatch(r"[a-z]+", n)))
            # a partial unit entry must not install an untyped spelling
            own = lowered(entry.get("unit")).strip()
            quantity = lowered(entry.get("quantity")).strip()
            if re.fullmatch(r"[a-z]+", own) and quantity and names and not self.dumped(set(names), set(unit_words)):
                raw_size = entry.get("size")
                size = None if isinstance(raw_size, bool) else money(raw_size)
                if size is not None and (not math.isfinite(size) or size <= 0):
                    size = None
                parsed.append((own, names, quantity, size))
        def apart(one: tuple, other: tuple) -> bool:
            """True when two entries are different units, not one unit given in two forms."""
            if one[2] and other[2] and one[2] != other[2]:
                return True
            if one[3] and other[3]:
                return abs(one[3] - other[3]) > 0.005 * max(one[3], other[3])
            return not Errand.same_unit(one[0], other[0])
        for entry in parsed:
            own, names, kind, size = entry
            rivals = [other for other in parsed if other is not entry and apart(entry, other)]

            def ours(name: str) -> bool:
                """True when the spelling is this unit's, not a rival's or one already known."""
                if name == own:
                    return True
                givers = [other for other in rivals if name in other[1]]
                if any(name == other[0] for other in rivals) or givers and (not Errand.same_unit(name, own) or any(Errand.same_unit(name, other[0]) for other in givers)):
                    return False
                return not self.another_unit(name, kind, size)
            names = [name for name in names if ours(name)]
            if not names:
                continue
            # canonical unit: a known one (also via singular/plural), otherwise the shortest spelling
            canon = next((self.unit_by_spelling[n] for n in names if n in self.unit_by_spelling),
                         next((known for spelling, known in self.unit_by_spelling.items()
                               if (not kind or not self.unit_quantity.get(known) or self.unit_quantity[known] == kind)
                               and any(Errand.unit_word(spelling) == Errand.unit_word(n) for n in names)), min(names, key=lambda n: (len(n), n))))
            known_quantity = self.unit_quantity.get(canon)
            known_size = self.unit_size.get(canon)
            if ((known_quantity and known_quantity != kind and not (kind in VAGUE_QUANTITIES and canon == self.unit_named("piece")))
                    or isinstance(known_size, (tuple, list)) and len(known_size) == 2 and known_size[0] and known_size[0] != kind):
                continue        # an entry that contradicts what is already known about its unit is dropped whole
            for name in names:
                self.unit_by_spelling.setdefault(name, canon)
                self.unit_by_spelling.setdefault(Errand.unit_word(name), canon)
            if kind in VAGUE_QUANTITIES and canon == self.unit_named("piece"):
                kind = "count"        # the piece unit counts pieces, whatever placeholder the answer gave
            if kind and not self.unit_quantity.get(canon):
                self.unit_quantity[canon] = kind
            # every measure keeps its size: conversions between units are read only from what this episode learned
            if kind and size and math.isfinite(size) and size > 0:
                self.unit_size.setdefault(canon, (kind, size))
        self.answered_values |= {lowered(v).strip() for v in values}


GLOSSARY = Glossary()     # replaced by a fresh instance every episode


def tool_spec(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {"type": "function", "function": {"name": name, "description": description,
                                             "parameters": {"type": "object", "properties": properties, "required": required}}}


def tagged(text, limit: int) -> str:
    """Text for one tagged part of a prompt: whitespace folded, cut to the limit, angle brackets and ampersands escaped."""
    plain = " ".join(str(text if text is not None else "").split())[:limit]
    return plain.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def strings(description: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": description}


def act(name: str, **args: Any) -> dict:
    return {"name": name, "args": {k: v for k, v in args.items() if v is not None}}


PLAN_TOOL = tool_spec("plan", "The shopper's request, written down for shopping.", {
    "item": {"type": "string", "description": "The shopper's own words for the kind of thing, copied from the request exactly as written, without the article and without the requirements."},
    "category": {"type": "string", "description": "A store category, only when the shopper names one as a category; otherwise empty."},
    "requirements": {"type": "array", "description": "Each property the item itself must have, stated in the request.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "The name of the property in the shopper's words (colour, material, pattern, style, capacity, ...)."},
            "value": {"type": "string", "description": "The required value, as the shopper wrote it, with its unit."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "The value in another form: another spelling of the word, or the amount given in a different unit. Empty when there is none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Other words sellers use for the same value (a synonym; not a part or a wider kind of it). Empty when there is none."}},
        "required": ["property", "value"]}},
    "budget": {"type": "number", "description": "The most the shopper will pay; 0 when none is named."},
    "brand": {"type": "string", "description": "A brand the shopper requires; empty when none, and empty when a brand is only preferred or a first choice."},
    "priority": {"type": "string", "description": "What the shopper wants as much or as little of as possible among the fitting items, in the shopper's words (the lowest price, for example). Most requests have one: look again before leaving this empty."},
    "queries": strings("Exactly six short catalogue searches (two to five words) that could return the item: the item words with the required values, with a synonym or another spelling of a value where one exists."),
    "priority_queries": strings("When a priority is given: up to four more searches that reach the listings standing best by it; otherwise empty."),
    "doubted_pair": {"type": "array", "items": {"type": "string"}, "maxItems": 2,
                     "description": "When the shopper wishes for two things and doubts one item can have both: the two wishes, each as its value with what it describes (for example 'a leather strap', 'the Acme brand'). Empty otherwise."},
    "purposes": {"type": "array", "items": {"type": "string"}, "maxItems": 3,
                 "description": "Each use or recipient the request gives for the item, one entry each, in the shopper's words. Empty when it gives none."},
    "invitation": {"type": "string", "description": "The exact words in the request telling the assistant to put a question to the shopper before deciding (to ask, check or confirm with them whether the purpose changes what the item needs); empty when the request gives no such instruction."},
    "look_at": {"type": "integer", "description": "When the request tells the assistant to open, compare or check at least some number of matching listings before choosing: that number; otherwise 0."},
    "open_properties": {"type": "array", "items": {"type": "string"}, "maxItems": 6,
                        "description": "Properties of this kind of item that the request does not settle and a shopper could still have a requirement about, the likeliest first, each in one to three plain words."},
}, ["item", "requirements", "budget", "priority", "queries", "doubted_pair", "purposes", "invitation", "look_at", "open_properties"])

HEAR_TOOL = tool_spec("hear", "What the shopper's new line changes.", {
    "adds": {"type": "array", "description": "Each requirement of the item the line states that was not known before.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "The property's name as the shopper said it, with every word of that name (the material of one part is named with the part)."},
            "value": {"type": "string", "description": "The value alone, as the shopper said it: an amount with its unit; never the property's own name, and never a word that only says it is needed."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "The value in another form: another spelling of the word, or the amount given in a different unit. Empty when there is none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Other words sellers use for the same value (a synonym; not a part or a wider kind of it). Empty when there is none."},
            "replaces": {"type": "string", "description": "When this value takes the place of a value already known, that earlier value as the known requirements list it; empty when the value is added beside what is known."}},
        "required": ["property", "value"]}},
    "drops": strings("Properties whose earlier requirement the line withdraws or replaces."),
    "budget": {"type": "number", "description": "A new spending limit the line states; 0 when it states none."},
    "priority": {"type": "string", "description": "What the line says matters most between fitting items; empty when nothing."},
    "asks": {"type": "boolean", "description": "True when the line asks the assistant something or expects an answer."},
    "about": {"type": "string", "description": "Only when the assistant's last question named several properties and the line gives a value: the one of them the value belongs to, copied exactly as the assistant named it. Empty when it belongs to none of them or no question was asked."},
    "about_change": {"type": "boolean", "description": "True when the line only reacts to the stock or the price of the chosen item having changed."},
    "queries": strings("Up to six short catalogue searches that use what the line added (try a synonym or another spelling of the value too); empty when it added nothing."),
}, ["adds", "drops", "budget", "asks", "queries"])

ASK_TOOL = tool_spec("ask_about", "The properties of the item worth asking the shopper about.", {
    "properties": {"type": "array", "items": {"type": "string"}, "maxItems": 8,
                   "description": "The properties to ask about next, the likeliest to carry a requirement first, each named in one to three plain words as a shopper would say it."},
    "measures": strings("One entry for each unit listed under 'Amounts': the unit as listed, a colon, then the name of what it measures - a noun of one or "
                        "two words, the way a shopper would name that property of the item (a unit of mass: weight) - or 'none' when it does not measure "
                        "the item itself (part of a code, a word that merely follows a number, a length of time). Entries for how many and how much come "
                        "first, those for how long or how big last.")},
    ["properties"])

JUDGE_TOOL = tool_spec("judge", "Which listings state every requirement.", {
    "listings": {"type": "array", "description": "One entry for every listing shown, in the order shown.", "items": {
        "type": "object", "properties": {
            "n": {"type": "integer", "description": "The listing's number."},
            "kind": {"type": "string", "enum": ["K", "X"], "description": "K when the listing is the kind of thing asked for, X when it is not."},
            "rank_value": {"type": "number", "description": "The listing's number for the shopper's priority when one is given, else 0."},
            "checks": {"type": "array", "description": "One entry per requirement, in order.", "items": {
                "type": "object", "properties": {
                    "words": {"type": "string", "description": "The listing's exact words that state the required value, copied as written; empty when none do."},
                    "met": {"type": "boolean", "description": "True only when those words state the required value."}},
                "required": ["words", "met"]}}},
        "required": ["n", "kind", "checks"]}},
    "queries": strings("When no listing meets every requirement: up to five other short searches worth trying; otherwise empty."),
}, ["listings"])

NAMES_TOOL = tool_spec("names", "What each text names for one property.", {
    "marks": {"type": "array", "items": {"type": "string"}, "description": "One entry per text, in order: '<number> <only|among|other|none>'."}},
    ["marks"])

WORDS_TOOL = tool_spec("words", "Other words sellers use for a value.", {
    "words": {"type": "array", "items": {"type": "string"}, "description": "Up to six, the most usual first; empty when there is none."}},
    ["words"])

COLOUR_CHECK_GUIDE = """A shopping assistant needs one list of words sorted. Every word below was taken from the variant names of store listings that the store put under the requested colour. Pick out the words that, written the way a shopper would type them into a shop's colour filter, are on their own a name for that colour or for one of its shades.
Count a well-known shade name of the colour even if on this product it is the name of a scent or a flavour (yellow: lemon; purple: lavender; orange: peach; green: mint).
Do not count: names of a product line, a collection, a character or a place; brands; abbreviations; misspelt words (fuschia, sliver, biege) and words cut short; codes; words that only qualify a colour (light, dark, bright, assorted, matte); scents or flavours that are not a well-known shade name of the colour.
Some tones are colours in their own right in a colour filter, so they do not count for a colour close to them: navy is not counted as blue; neither cream nor ivory as white or beige; neither khaki nor peach as beige; chrome is not silver and gold is not yellow. Words a filter files under a colour only sometimes (rose, sky, teal, milk) do not count either.
Answer with the colour_check tool, giving the numbers of the words that count."""

COLOUR_CHECK_TOOL = tool_spec("colour_check", "The words that name the colour.", {
    "names": strings("The numbers of the words that name the colour or one of its shades; empty when none does.")}, ["names"])

RANK_TOOL = tool_spec("rank", "Each listing's figure for the shopper's priority.", {
    "values": {"type": "array", "items": {"type": "string"}, "description": "One entry per listing, in order: '<number> <figure>' with the figure as a plain number, written in a single unit for all listings, or '<number> none' when the listing's words state none."},
    "better": {"type": "string", "enum": ["higher", "lower"], "description": "Whether a higher or a lower figure is better for this priority."},
    "unit": {"type": "string", "description": "The one unit every figure is written in (empty for a plain count)."}},
    ["values", "better", "unit"])

MEASURE_TOOL = tool_spec("priority_unit", "The quantity the shopper's priority is about and its unit.", {
    "quantity": {"type": "string", "description": "The quantity of which the shopper hopes to get the most or the least, in a few words; empty when there is none."},
    "unit": {"type": "string", "description": "The unit listings write that quantity in, lower case; empty for a plain count or the price."}},
    ["quantity", "unit"])

BEST_TOOL = tool_spec("search_better", "Catalogue searches for listings that stand better by the shopper's priority.", {
    "queries": strings("Up to eight new searches of two to six words each, different from those tried."),
}, ["queries"])

SEARCH_TOOL = tool_spec("search_plan", "New catalogue searches.", {
    "queries": strings("Six new searches of two to five words each, different from those tried."),
}, ["queries"])

RECHECK_NOTE = ('The first pass over this request listed no requirement of the item. Look again before you return an empty list: a requirement can hide in the name of the item itself (a word in front of the kind of thing telling its material, its make or its kind) or sit in a separate sentence about the item. Give every requirement the shopper states.')
PRIORITY_NOTE = ("The first pass over this request found no priority. Look again before you leave it empty: requests often state, beside the budget or in a separate sentence, what the shopper wants as much or as little of as possible among the fitting items. Write it in the shopper's words; leave it empty only when the request really names none.")
PLAN_GUIDE = """You set up a purchase for a shopping assistant. Read the shopper's request and fill the plan tool, taking everything from the request's own words.
- item: the shopper's name for the kind of thing, copied whole and letter for letter, keeping a first word like 'other' and any '&' or '/' (the store's listing names look like that). Never shorten it, and never put a broader or narrower kind in its place.
- requirements: any detail the request gives about the item itself counts: what it is made of, its colour, an amount with its unit (how much it holds; how big, heavy or long it is; how many pieces; how strong), its pattern, shape, style, kind or type, an occasion or use stated along with the item, the make or thing it has to fit, and similar details. A kind or type given for the item ('of the ... type') is such a detail as well. A request for one kind of thing almost always has one: look again before returning an empty list. Use the shopper's name for each property; when only the value is given, use the ordinary name of that sort of detail. Write the value as briefly as possible - just the word or the amount (an amount with its unit spelled in letters) - leaving out the property's name and the kind of thing. Each phrase of the request is one requirement; never split one into two. Not requirements: the budget, the category, being in stock, and the shopper's reason for buying, which is given in a separate sentence.
- doubted_pair: now and then a request names two extras the shopper would like beyond what the item must have - usually a value of some property plus a brand - and doubts, or leaves open, that a single item can have both, whatever the wording (an outright doubt, or the second wish tacked on as something more that may not be possible); asked, the shopper will say which one matters more. Give the two wishes. Leave it empty when there are fewer than two such wishes: one thing the shopper would only like (a single brand that is merely preferred) is neither a requirement nor a pair, and two words of the item's own name are not two wishes.
- purposes: each use or recipient the request mentions (what the item is for, who it is for); each can hide a need the shopper has not said yet. Requests often give two - in two sentences, or in one sentence with a joining word, the second sometimes only as an extra clause (it is for one thing 'and also' must suit another). Make each one an entry of its own, in the shopper's words and without the joining words, written so it could follow the word 'for' (a camping trip; a child's room; a friend who is moving house). A single purpose stays one entry: never cut it in two.
- invitation: a few requests tell the assistant in so many words to put a question to the shopper before deciding - to ask, check or confirm with them whether the purpose changes what the item needs. Copy those exact words. A sentence that only gives the purpose, says it might matter, or sets a condition on the purchase (in stock, within budget) is no such instruction: leave it empty.
- priority: what the shopper wants the most or the least of among the fitting items - the most or least of some quantity that differs between items, or the lowest price - in the shopper's words. Most requests have one, in its own sentence or next to the budget: do not miss it.
- brand: only a brand the shopper insists on. A brand that is just preferred, or wanted only if available, is not required: leave brand empty.
- look_at: some requests tell the assistant to open, compare, check or go through at least a given number of fitting options (listings, choices) before choosing. Give that number; 0 when there is none.
- open_properties: what the request leaves undecided about the item itself, in the order to ask about it. When a shopper keeps one requirement back it is something plain, whatever the item is - do not weigh whether it sounds normal for this item. A property goes first only when a stated purpose itself points at it (how it has to look for that purpose, what it has to hold, weigh, fit or work with); being common earns no first place. Next come the properties in which items of this kind visibly differ, as a buyer would tell them apart (what its variants and models differ by), the most visible first. A property that is the item's own kind is written as 'type of' plus the item's main word or two (for a kettle: 'type of kettle'; never with 'and' or '&'), and each amount the item is sold by is named by the measure itself, never by its unit. Skip whatever the request already settles. Name each in one to four plain words, and never as a loose word that leaves open which measure or kind is meant (a bare 'size' does that). Also skip the quantity named as the priority, the brand, the budget, the category and stock.
- priority_queries: when the shopper names a priority, searches that reach the listings that stand best by it (the item words plus the kind of amount such listings write).
- written: the same value in another form - a different spelling of the word (grey: gray) or the amount in another unit or wording (1 kg: 1000g, 1 kilo). alike: other words sellers use for that same value (navy: dark blue; sofa: couch), never a part of it or a wider kind.
- queries: searches the way a shopper would type them, two to five words, made of the item words and the required values. Write an amount the way listings do (number and unit joined)."""

HEAR_GUIDE = """You track a conversation between a shopper and a shopping assistant. Given what is known so far and the shopper's latest line, fill the hear tool with what the latest line changes.
- adds: each requirement of the item the line states (a property and its value). Name the property in the shopper's words and give the value as briefly as possible (only the word or the amount). A purpose by itself is no property; the property it calls for is. The budget, the category and being in stock are not properties. written: the same value in another form (another spelling of the word; the amount in a different unit: 1 kg as 1000g or 1 kilo). alike: other words sellers use for that same value (navy: dark blue; sofa: couch), never a part of it or a wider kind.
- When the line gives a value but not its property, name the property from what the value is (a colour word is a colour; what a thing is made of is its material; an amount is whatever its unit measures). The shopper may answer about another property than the one just asked about: keep the asked property's name only when the value can belong to that property.
- drops: each property whose earlier requirement the line replaces or takes back.
- replaces (for an add): the earlier value, copied from the known requirements, that the new value stands in for; empty when the line only adds.
- A line may have several sentences or lines: take them in order; for one property the later one wins.
- Swapping one value for another, withdrawing one, or adding one changes what the shopper wants even when it is phrased as a question or a confirmation (say, ending with 'right?'): drop the old property and add the new value.
- budget: only when the line gives a new limit.
- asks: true when the line asks the assistant something or waits for an answer; a remark that needs no reply is false.
- about_change: true when the line responds to the stock or the price of the chosen item having just changed (the assistant answers by choosing again). Such a line can also change a requirement; then fill adds and drops as well.
- queries: two-to-five-word searches joining the item words with the value just added."""

HEAR_RECHECK = ("""

The first pass over this line produced no usable requirement (nothing at all, or the word meaning 'needed' or the property's own name taken as the value). Look again: the value is the word or the amount the shopper gives for the property.""")
NEED_RANK_GUIDE = """You help a shopping assistant choose what to ask the shopper before buying.

The request names the item, a few requirements, and one or more reasons for the purchase (who it is for, what it will be used with or for, the situation). Behind each reason the shopper keeps exactly one more requirement to themselves: one concrete value of one attribute of the item. They give it only to a question that names that attribute, one attribute per question. Asking about the reason itself, or about several attributes at once, gets nothing.

A reason is only why the shopper buys: who it is for, what it will be used with or for, the situation. These are not reasons: a requirement the request states, the measure the shopper ranks by, and wishes the shopper doubts can be met together. When the request gives no reason, return an empty list.

You are given the attributes this item's listings show, numbered, plus a few that the request alone suggests. For every reason pick the four candidates its hidden requirement most likely concerns, likeliest first, by number, and give each the name to ask about it by: the candidate's words as they are, except that an abbreviation is spelled out (fmlt becomes formulation), any distance is asked as length, a number of pieces as piece count (whatever the store's label calls it: a count, a quantity, a number of items), an amount by weight as weight, an amount by volume or capacity as volume, electric power as wattage and electric voltage as voltage. Never replace a store label's words with other words.

The first candidate counts most: every question naming the wrong attribute uses up the shopper's patience and gets nothing.

How to pick:
- Ask what the reason makes important for this particular item - what a person in that situation would insist on.
  - Pleasing someone's taste: how the item looks, so its colour first; when the request already settles the colour, what it is made of (the material). Shape, style, pattern and finish only after colour and material.
  - Something to be posted or shipped where postage goes by weight: first the measure the item is sold by - its weight for goods sold by weight, otherwise its piece count - then the other of the two (a capacity or a range the item measures does not answer it).
  - How much is needed over a period of time: the amount one purchase holds, in the measure this kind of item is sold by. Goods sold by weight (creams, balms, powders, food, sweets, supplements, yarn, and anything its listings give in grams or kilograms) are asked by weight; liquids sold by the millilitre or litre by volume; everything else (tools, decorations, dishes, accessories, devices) by piece count. When most listings give one of these measures, that one goes first.
  - A space to fill or to fit into, or one the buyer has measured: one measurement decides - length for a solid item, volume for a liquid or for anything its listings give in millilitres or litres - and the other of the two follows. A general size word (dimension, size, measurement, measuring range) names no single measurement and is never picked for it.
  - Power sources, chargers or sockets it has to work with: the voltage it runs on, then its power in watts (wattage), before its plug.
  - Heavy or non-stop use, heating or cooling to be done, or little electricity to spare: its power in watts (wattage), then its capacity.
  - Serving or holding enough for many people at a time: how much it holds, in the measure its listings give.
- When candidates suit the reason equally well, put first the one in which the listings differ most visibly: what their variant options and titles vary in, then fact labels most listings carry with different values.
- Leave out attributes the request already settles, the price, stock, the store category, the brand, and the measure the shopper ranks by.
- Candidates naming one attribute in different words (count and quantity, capacity and volume) are a single attribute: pick only one of them.
- Every reason gets a list of its own, even when two reasons point the same way.
- When the rules above point at an attribute that none of the numbered candidates holds, add it with the number -1 and its name, at most once per reason, at the place its likelihood deserves; add nothing with -1 when the numbered set already holds what the rules point at.

For every reason also say whether it points to one kind of attribute: true when the reason itself makes some property of the item matter (how it looks, how much or how heavy, how big, what it works with, how much power it uses or holds; power sources, chargers or sockets the shopper owns make the electrical attributes matter, so those are true); false when it only says who gets the item, that the shopper already knows exactly what is needed, or that the item has to match, replace or go with something the shopper already has or has planned, without saying what matters about the item."""


NEED_RANK_TOOL = tool_spec("rank_needs", "For each reason the request gives, the attributes its held-back requirement most likely concerns.", {
    "reasons": {"type": "array", "items": {"type": "object", "properties": {
        "reason": {"type": "string", "description": "The reason, in the request's words."},
        "points_to_attribute": {"type": "boolean", "description": "The reason itself makes some property of the item matter."},
        "about_looks": {"type": "boolean", "description": "The reason is to please someone's taste or about how the item looks."},
        "candidates": {"type": "array", "maxItems": 4, "items": {"type": "object", "properties": {
            "id": {"type": "integer", "description": "The candidate's number; -1 for an attribute the numbered set does not hold."},
            "ask_as": {"type": "string", "description": "The name to ask about it with."}}, "required": ["id", "ask_as"]}}},
        "required": ["reason", "points_to_attribute", "candidates"]}}}, ["reasons"])

GLOSSARY_GUIDE = """You make the word lists a shopping assistant reads store listings with, for one shopper's request. Use what you know about how sellers word product listings and how shopping sites sort them, and fill the vocabulary tool.
- colours: the words given are taken from the store's variant names and colour facts, so most of them are no colours at all. Make an entry for a word that is on its own a colour's name the way a shopping site lists colours in its colour filter: plain colour names, metallic colours, light neutral tones and well-known shade names. Give the colour or colours it is filed under in such a filter, each as one plain, common colour name (grey, not gray), using one name for all spellings of a colour. Such filters treat metallic colours and some named tones as colours in their own right instead of folding them into the closest basic colour: silver, gold and bronze stand alone, and so do navy, cream and ivory (navy is not filed under blue, cream under neither white nor beige, ivory not under white, chrome not under silver, gold not under yellow). Other well-known shade names go under the basic colour they are a shade of, even when the word is also a fruit, a flower, a food or a scent: lemon under yellow; lavender, lilac and violet under purple; maroon and burgundy under red; aqua, cyan and royal under blue; fuchsia and old rose under pink; khaki, tan, coffee and chocolate under brown; peach and coral under orange; mint and lime under green; charcoal under grey; nude under beige. For a tone that stands alone, and for words a shop's filter uses for a colour only sometimes (rose, teal, pearl), give the word itself as its colour and put under near the basic colours a shop now and then files it under (cream: beige and white; ivory and pearl: white; navy: blue; rose: pink; teal: blue and green; khaki and tan, though filed under brown: beige): it is not that colour, but a listing in that tone may be offered when nothing in the colour itself fits. Words that hardly ever name a colour in a filter (sky, milk) get no entry. Each required colour value gets a filter colour of its own.
  Make no entry for words that only qualify or describe a colour (light, dark, deep, pale, bright, warm, cool, soft, neutral, matte, glossy, metallic, mixed, assorted, random, clear, transparent), for materials, metals, stones, woods and finishes (wood, steel, metal, chrome, glass, pearl, crystal), for things, plants, foods, animals, places, brands, characters and kinds of product that are not such shade names themselves, even when they bring a colour to mind (cherry, apple, strawberry, jasmine, cloud, bear, shower), for sizes, counts and codes, or for misspellings and abbreviations (fuschia, sliver, biege: a colour filter reads only correct spellings of a colour; gray and grey are both correct).{ANN}
- materials: for each required material, the words a seller uses when the item is made of that very material: its own name as given plus its other spellings and forms (wood and wooden, aluminium and aluminum). A shop's material filter reads the material's own name: a kind of it with a name of its own is a different material (abs, pvc, pp, polypropylene, acrylic and nylon are not plastic; pu or microfiber alone is not leather; rubberwood is not wood), while a seller's entry that also names the material (abs plastic, pu leather) is read by the name it carries. Leave out a wider class the material belongs to (metal for aluminium, steel for stainless steel), another material that shares a name or a substance with it, and words that merely go with the material (a species, a grade, a product type).
- units: make an entry for every unit word given, common ones included, and for every unit in the required values: its usual spellings and abbreviations (singular and plural, short and long, each given spelling included), the quantity it measures when it follows a figure in a product listing, and its size: how many of the base unit ONE of this unit equals. The base unit is the millimetre for length, the gram for weight, the millilitre for volume and the day for time (so a centimetre is 10, a kilogram 1000, a litre 1000, a week 7, a month 30, a year 365, and each base unit 1). A unit standing alone has its everyday meaning in product listings: an ounce is a weight unless written as a fluid ounce, and m and g after a figure are metres and grams. Give no size for other quantities. Leave out words that are not units."""
GLOSSARY_NOTE = " Next to each word you see how many variants carry it, how many use it as their entire name, and some example names: a colour's name mostly also appears alone as a variant's entire name, whereas a word only ever seen next to other words is mostly a modifier or a piece of a product name."
GLOSSARY_TOOL = {'type': 'function',
 'function': {'name': 'vocabulary',
              'description': "The word lists for reading the store's listings.",
              'parameters': {'type': 'object',
                             'properties': {'colours': {'type': 'array',
                                                        'description': 'One entry for each given word (or required colour value) that is the name of '
                                                                       'a colour; leave the others out.',
                                                        'items': {'type': 'object',
                                                                  'properties': {'word': {'type': 'string',
                                                                                          'description': 'The word as given, lower case.'},
                                                                                 'colours': {'type': 'array',
                                                                                             'items': {'type': 'string'},
                                                                                             'description': 'The plain, common colour names of a '
                                                                                                            "shopping site's colour filter that the "
                                                                                                            'word falls under.'},
                                                                                 'near': {'type': 'array',
                                                                                          'items': {'type': 'string'},
                                                                                          'description': 'For a tone of its own: the basic colours '
                                                                                                         'a shop sometimes files it under; empty '
                                                                                                         'otherwise.'}},
                                                                  'required': ['word', 'colours']}},
                                            'materials': {'type': 'array',
                                                          'description': 'One entry for each required material.',
                                                          'items': {'type': 'object',
                                                                    'properties': {'material': {'type': 'string',
                                                                                                'description': 'The required material as given.'},
                                                                                   'words': {'type': 'array',
                                                                                             'items': {'type': 'string'},
                                                                                             'description': 'Lower-case words a seller writes for '
                                                                                                            'this same material, one word each, '
                                                                                                            'starting with its own name.'}},
                                                                    'required': ['material', 'words']}},
                                            'units': {'type': 'array',
                                                      'description': 'One entry for each unit word given and each unit in the required values.',
                                                      'items': {'type': 'object',
                                                                'properties': {'unit': {'type': 'string',
                                                                                        'description': "The unit's usual short written form."},
                                                                               'spellings': {'type': 'array',
                                                                                             'items': {'type': 'string'},
                                                                                             'description': 'Every spelling and abbreviation sellers '
                                                                                                            'write for it.'},
                                                                               'quantity': {'type': 'string',
                                                                                            'description': 'What it measures: length, weight, '
                                                                                                           'volume, time or another short noun.'},
                                                                               'size': {'type': 'number',
                                                                                        'description': 'How many millimetres (length), grams '
                                                                                                       '(weight), millilitres (volume) or days '
                                                                                                       '(time) one of this unit is; leave out for '
                                                                                                       'other quantities.'}},
                                                                'required': ['unit', 'spellings', 'quantity']}}},
                             'required': ['colours', 'materials', 'units']}}}

ASK_GUIDE = """A shopper holds back one requirement of the item and reveals it only when the assistant asks about that single property by name. Your job is to choose the properties to ask about next, in order.
You are given the request, what is known so far, what has been asked already and the shopper's answers, some store listings that meet everything known so far, and the fact labels the store files this kind of listing under.
What shoppers hold back is something plain, whatever the item - do not weigh whether a property sounds normal for this item. Build the list with the rule below, leaving out only what is already known or already asked:
1. first, the properties that the request's own reason or purpose makes important (what a person with that reason would insist on); nothing goes first just for being common;
2. next, the properties the shown listings differ in, the more visible the earlier: what their variant options and titles vary in, and the fact labels of the item itself in the order shown (the label most listings carry first), up to six, each named after its label in plain words (a label like 'xyz_type' or 'types_of_xyz' is the 'xyz type'). Go down the shown list and skip only a label about the seller or the offer instead of the item (who makes or sells it, its condition, its warranty, how it ships) or a label that only holds the listing's own text or layout. A property stated by both the options and a label is listed once;
3. last, any other property of the item itself in which the listings differ.
Amounts are not listed here; fill measures for them instead: what each unit under 'Amounts' measures.
Never list anything about the seller or the offer rather than the item, the quantity the shopper named as the priority, the budget, the category or stock.
Name each property in one to three plain words, as a shopper would say it. One property per entry: never two run together and never a name containing 'and', 'or' or '&' (for an item named after two things, name the kind after one of them), and never a loose word that leaves open which measure or kind is meant (a bare 'size' does) - say which measure or which kind.
At most eight entries."""

JUDGE_GUIDE = """You compare store listings with a shopper's requirements. For every listing shown, say whether it is the kind of thing asked for and, requirement by requirement in order, whether the listing's own words state the required value.
- A requirement is met when the listing's own words state its value: the same word, a plain synonym or a different spelling of it, or the same amount in another unit.
- Where to look: a colour or a size is what the options say, since the options describe the exact variant on sale (if the options give another colour or amount, the requirement is unmet whatever the title lists); a material or an amount can be stated by the title, the options or a fact; any other property the store keeps as a fact of its own is stated by the fact whose label names it.
- When a listing shows 'the fact named for requirement N', that fact settles requirement N: met when it states the value, unmet when it states something else - unless the options state the value.
- A fact stating the value settles it even when the title's words point elsewhere. A value that is missing is unmet; never assume it.
- An amount counts when it is one of several measures written for the variant (a size given as 40*30*5cm states 5 cm; a range like 4-6cm includes 5 cm). An amount filed under a fact meant for another quantity does not state it.
- listings: one entry for each listing shown, in order. 'kind' is K when the listing is the kind of thing asked for, otherwise X. 'checks' has one entry for each requirement, in order: first 'words' - the listing's exact words (title, options or a fact) that state the required value, copied as written, or an empty string when there are none - then 'met': true only when those words state the value.
Judge each requirement by itself; a listing can meet the second requirement and miss the first.
Mark every listing, in order."""

NAMES_GUIDE = """You read what the words of a listing say about one property of the item (its colour, or what it is made of). Answer each numbered text with one word:
- only: the words name the wanted value - that same word, or another word sellers use for that very value - and no other value of the property.
- among: the words name the wanted value together with some other value of the property (two colours, two materials), so it is unclear which one the item has.
- other: the words name a value of the property, but a different one.
A shade or tint of the wanted colour (dark, light, off-, or a describing word in front of the colour) counts as the wanted colour; a name made of two different colours counts as another colour.
The variant's words describe the exact item on sale: a material they name is the item's material, whatever the title says.
- none: the words name no value of the property.
Judge only the property asked about; sizes, codes, counts and other details are not values of it. Mark every text, in order."""

WORDS_GUIDE = """A shopper wants a particular value for one property of an item. List the other words or spellings sellers put in listing titles and variant names for exactly that value; give none when there are none.
- When the value is a word (a colour, a material, a kind, a style): only a different spelling of it, its plural or adjective form, or a real synonym sellers use for that same value. Never another value of the same property, a shade or tint of it, a part of it, a wider or narrower kind, or something that only goes with it.
- When the value is an amount: the same amount written differently - unit joined to the figure or apart from it, the unit in short and long form, and the amount in another unit of the same measure that listings use (a litre in millilitres, a metre in centimetres). Never a different amount.
Six at most, the commonest first."""

MEASURE_GUIDE = """A shopper ranks the fitting items by some measurable quantity and wants as much or as little of it as possible. Say which quantity that is for this item, and the unit listings of this kind of item give it in.
- The unit has to measure that same quantity: listings also carry figures in other units, which measure other things.
- Every quantity measured in a unit (length, weight, volume, power, time, capacity, size) has one: give the unit most listings of this kind of item use, abbreviated as they write it, in lower case, even when some listings use a different unit of the same measure.
- Leave the unit empty only when the quantity is a plain count of pieces or items, or the price."""

RANK_GUIDE = """A shopper said what makes one fitting item better than another. For every listing, find in its own words (options first, then facts, then title) the figure this priority is about, and give it as a plain number in one and the same unit for all listings (convert where necessary). The options describe the exact variant on sale: if they state the figure, that is the figure, whatever the title says (titles often list the amounts of all their variants). Write none when the listing states no such figure; never guess. One entry per listing: the listing's number followed by the figure."""

BEST_GUIDE = """Among the store listings that meet every requirement, a shopper wants the one that does best by a priority of theirs (the most of something, the largest, the longest, ...). A shopping assistant has already found some fitting listings. Your job is to write catalogue searches that might reach fitting listings that do better still.
You are given the request, the requirements, the priority, the best figures found so far together with the words of the listings showing them, and the searches tried already.
- Listings give such a figure in their title or variant name. A search containing a figure written the way a listing writes it brings up the listings that state it - and sellers write it both attached to its unit and separate from it, which the store counts as different words. So write searches made of the item words, the required values and a figure for the priority that beats the best found so far: several steps past it, one figure per search, some attached and some separate.
- A title listing several amounts covers the variants sold under it: when such a title shows an amount better than the best found, search that title's main words with that amount and the required values.
- Add one search with the words sellers use for the better end of the priority.
- Keep each search short, and never repeat one already tried."""

SEARCH_GUIDE = """A shopping assistant has not found any store listing yet that meets all of the shopper's requirements. Using the request, the requirements, the searches tried already and the titles of the listings seen, write new short catalogue searches that are likely to reach a listing meeting all of them: put the required values together with one another and with the words such listings use in their titles, try other words sellers use for a value, and try the values without the item words. Never repeat a search already tried."""

def model_fields(model: str, thinking: bool) -> tuple[dict, int]:
    """Extra request fields a model needs, and extra completion tokens for its reasoning."""
    if re.search(r"claude-(?:sonnet|opus)", model, re.I):
        return {"tool_choice": "auto"}, 0
    if re.search(r"qwen", model, re.I):
        return {"reasoning": {"effort": "none"}}, 0
    if re.search(r"gemini", model, re.I):
        return {"reasoning": {"effort": "medium" if thinking else "low"}}, 1500
    if re.search(r"glm-5\.3", model, re.I):
        return ({"reasoning": {"effort": "medium"}} if thinking else {}), 1500
    if re.search(r"glm", model, re.I):
        return {"reasoning": {"enabled": thinking}}, 0
    return {"reasoning": {"effort": "low" if thinking else "none"}}, 0


def system_part(model: str, guide: str, first_draw: bool) -> Any:
    """The system message content; a first draw to an Anthropic model marks the end of the fixed instructions as cacheable."""
    if first_draw and model.startswith("anthropic/"):
        return [{"type": "text", "text": guide, "cache_control": {"type": "ephemeral"}}]
    return guide


class Reader:
    """Calls the language-model seats with fallback models and totals the spend."""

    def __init__(self) -> None:
        provider = getenv("INFERENCE_PROVIDER", "chutes")
        self.provider = provider
        self.models = MODELS.get(provider, MODELS["chutes"])
        self.seat_models = SEAT_MODELS.get(provider, {})
        self.spent = 0.0
        self.began = monotonic()
        self.calls = 0

    def fill(self, guide: str, text: str, tool: dict, max_tokens: int, second: bool = False, think: bool = False, rooms: int = 1) -> dict | None:
        name = tool["function"]["name"]
        models = self.seat_models.get(name, self.models)
        required = tool["function"]["parameters"].get("required") or []
        # the first model gets two draws; second=True asks only the models after it
        attempts = (list(models[1:]) or list(models[:1])) if second else [models[0], *models]
        cut_while_thinking, partial, no_call, lacking = False, None, False, ""
        for draw, model in enumerate(attempts):
            thinking = think and not cut_while_thinking
            # a retry carries a reminder: at temperature 0 the same input draws the same reply
            fields, room = model_fields(model, thinking)
            body = {"model": model, "temperature": 0, "max_tokens": max(max_tokens, MIN_TOKENS) + room + (THINK_TOKENS * max(1, rooms) if thinking else 0),
                    "messages": [{"role": "system", "content": system_part(model, guide, draw == 0)}, {"role": "user", "content": text + (TOOL_REMINDER if no_call else "") + lacking}],
                    "tools": [tool], "tool_choice": {"type": "function", "function": {"name": name}}}
            body.update(fields)
            if self.provider == "chutes":
                body["chat_template_kwargs"] = {"thinking": thinking, "enable_thinking": thinking}
            elapsed = monotonic() - self.began
            if elapsed > MODEL_CUTOFF:
                break
            reply = (_proxy if elapsed < EPISODE_SECONDS else _proxy_quick).post("/inference/chat/completions", json_data=body)
            self.calls += 1
            if not isinstance(reply, dict):
                continue
            usage = reply.get("usage") or {}
            cost = usage.get("cost")
            if isinstance(cost, (int, float)):
                self.spent += float(cost)
            else:
                self.spent += (int(usage.get("prompt_tokens") or 0) + 4 * int(usage.get("completion_tokens") or 0)) * 1e-6
            parsed = self._arguments(reply, name)
            whole = True
            if parsed is not None:
                parsed, whole = self._typed(parsed, tool)
            if parsed is not None and whole and all(key in parsed for key in required):
                return parsed
            if parsed is not None:
                partial = partial or parsed
                lacking = INCOMPLETE_REMINDER.format(", ".join(key for key in required if key not in parsed) or "a list was cut off or not valid")
            elif thinking and self._cut_short(reply):
                cut_while_thinking = True            # thinking used the whole budget: retry without it
            else:
                no_call = True
        return partial

    @staticmethod
    def _typed(parsed: dict, tool: dict) -> tuple[dict, bool]:
        """Decodes JSON-text list/object fields, repairing cut-off ones; reports completeness."""
        properties = tool["function"]["parameters"].get("properties") or {}
        out, whole = dict(parsed), True
        for key, spec in properties.items():
            value = out.get(key)
            if isinstance(value, str) and spec.get("type") in ("array", "object") and value.strip()[:1] in ("[", "{"):
                try:
                    out[key] = json.loads(value)
                except ValueError:
                    fixed = Reader._closed('{"v": ' + value + "}")
                    out[key] = fixed.get("v") if fixed and isinstance(fixed.get("v"), (list, dict)) else ([] if spec.get("type") == "array" else {})
                    whole = False
        return out, whole

    @staticmethod
    def _cut_short(reply: dict) -> bool:
        try:
            return reply["choices"][0].get("finish_reason") == "length"
        except (KeyError, IndexError, TypeError, AttributeError):
            return False

    @staticmethod
    def _closed(raw: str) -> dict | None:
        """Closes truncated JSON arguments at the last complete value and parses them."""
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
    def _arguments(reply: dict, name: str) -> dict | None:
        try:
            message = reply["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            return None
        for call in message.get("tool_calls") or []:
            raw = (call.get("function") or {}).get("arguments")
            try:
                parsed = json.loads(raw) if isinstance(raw, str) else raw
            except (TypeError, ValueError):
                parsed = Reader._closed(raw) if isinstance(raw, str) else None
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


class Counter:
    """Tracks one store session: turns used, calls made and what the store has returned."""

    def __init__(self, problem: dict) -> None:
        environment = problem["environment"]
        self.binding = dict(environment["binding"])
        policy = environment["policy_view"]
        self.request = str(policy.get("query") or "")
        self.tools = {t["function"]["name"]: t["function"] for t in policy.get("tools") or [] if isinstance(t, dict) and "function" in t}
        self.turn_limit = int(policy.get("max_steps") or 20)
        self.group_size = max(1, min(CALLS_PER_TURN, int(policy.get("max_calls_per_turn") or 1)))
        self.task = str(problem.get("problem_id") or problem.get("id") or "task")
        self.turn = 0
        self.over = False
        self.dialogue: list[dict] = []
        self.rows: dict[tuple[str, str], dict] = {}
        self.row_order: list[tuple[str, str]] = []
        self.shown_at: dict[tuple[str, str], int] = {}
        self.found_by: dict[tuple[str, str], list[tuple[str, int]]] = {}     # searches that returned the row, with its rank in each
        self.shelf: dict[tuple[str, str], str] = {}      # category label of the filter that returned the row
        self.pages: dict[str, dict] = {}
        self.stock: dict[tuple[str, str], dict] = {}
        self.cart: list[tuple[str, str]] = []
        self.cart_turn = 0
        self.opened_turn = 0                             # turn of the latest view or compare
        self.adds = 0                                    # counts removed listings too
        self.heard: list[str] = []

    def turns_left(self) -> int:
        return self.turn_limit - self.turn

    def has(self, tool: str) -> bool:
        return tool in self.tools

    def send(self, actions: list[dict]) -> list[dict]:
        actions = [a for a in actions if a["name"] in self.tools][: self.group_size]
        if not actions or self.over or self.turns_left() <= 0:
            return []
        self.turn += 1
        group = f"{self.task}-turn-{self.turn}"
        envelope = {**self.binding, "call_id": group, "idempotency_key": group, "turn": self.turn,
                    "calls": [{"call_id": f"{group}-{i}", "action": {"name": a["name"], "args": a["args"]}} for i, a in enumerate(actions, start=1)]}
        result = _proxy.post("/environment/call", json_data=envelope)
        if not isinstance(result, dict) or not isinstance(result.get("calls"), list):
            self.over = True
            self.dialogue.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": None})
            return []
        self.dialogue.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": result})
        observations = []
        for action, call in zip(actions, result["calls"]):
            step = call.get("observation") if isinstance(call, dict) else None
            step = step if isinstance(step, dict) else {}
            observation = step.get("observation") if isinstance(step.get("observation"), dict) else {}
            if step.get("done") is True:
                self.over = True
            self._learn(action, observation)
            observations.append(observation)
        said = result.get("user_message")
        if isinstance(said, dict) and str(said.get("content") or "").strip():
            self.heard.append(str(said["content"]).strip())
        return observations

    def _note(self, product_id: Any, sku: Any, price: Any, in_stock: Any) -> None:
        if product_id is None or sku is None:
            return
        entry = self.stock.setdefault((str(product_id), str(sku)), {})
        entry["turn"] = self.turn
        if isinstance(price, (int, float)) and not isinstance(price, bool):
            entry["price"] = float(price)
        if isinstance(in_stock, bool):
            entry["in_stock"] = in_stock

    def _learn(self, action: dict, observation: dict) -> None:
        name = action["name"]
        if name in ("search", "filter"):
            for place, row in enumerate(observation.get("results") or []):
                if isinstance(row, dict) and row.get("product_id") and row.get("sku"):
                    key = (str(row["product_id"]), str(row["sku"]))
                    if name == "search":
                        self.found_by.setdefault(key, []).append((str(action["args"].get("query") or ""), place))
                    if key not in self.rows:
                        self.rows[key] = row
                        self.row_order.append(key)
                    self.shown_at[key] = self.turn
                    if name == "filter" and action["args"].get("category"):
                        self.shelf.setdefault(key, str(action["args"]["category"]))
                    self._note(key[0], key[1], row.get("price"), row.get("in_stock"))
        elif name in ("view", "compare"):
            self.opened_turn = self.turn
            for page in ([observation] if name == "view" else observation.get("compared") or []):
                if isinstance(page, dict) and page.get("product_id"):
                    self.pages[str(page["product_id"])] = page
                    for variant in page.get("variants") or []:
                        if isinstance(variant, dict):
                            self._note(page["product_id"], variant.get("sku"), variant.get("price"), variant.get("in_stock"))
        elif name == "inspect_stock":
            self._note(observation.get("product_id"), observation.get("sku"), observation.get("price"), observation.get("in_stock"))
        elif name == "add_to_cart":
            added = observation.get("added") if isinstance(observation.get("added"), dict) else None
            if added:
                key = (str(added.get("product_id")), str(added.get("sku")))
                self.cart_turn = self.turn
                if key not in self.cart:
                    self.cart.append(key)
                    self.adds += 1
                self._note(key[0], key[1], added.get("price"), added.get("in_stock"))


class HeardLine:
    """One shopper line on its way through Errand.hear(): the reading of it and what it did to the requirements."""

    def __init__(self, text: str, requirements: list[dict], budget: float | None, changed: bool) -> None:
        self.text = text
        self.reading: dict = {}
        self.before = [(r["property"], r["value"]) for r in requirements]
        self.held = list(requirements)
        self.changed_before = changed
        self.changed = changed
        self.limit_before = budget
        self.answering = False
        self.nothing = False
        self.changes = False
        self.given = 0
        self.replaced = 0
        self.withdrawn: list[dict] = []
        self.explicit: set[str] = set()

    def adds(self) -> list:
        return self.reading.get("adds") or []


MATERIAL_MEMBER_TOOL = tool_spec("material_membership", "Observed material entries that satisfy the requested material.", {
    "matches": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "integer", "description": "The observed entry number."},
        "term": {"type": "string", "description": "The distinctive material name or abbreviation as written within that entry, omitting a redundant broader category word."}
    }, "required": ["id", "term"]}}
}, ["matches"])


SELECTION_GUIDE = """Audit the exact purchasable variants against the CURRENT shopper requirements. The prior shopping program may have mistaken a parent-page fact for the selected option or missed an equivalent wording. Read the evidence independently for every requirement, in the supplied order.
Return yes only with an exact short quote from one named field of THIS candidate that establishes this requirement. Return no only when the selected option or the property's own clearly applicable fact explicitly contradicts it. Return unknown when evidence is absent, ambiguous, about another property, or admits more than one interpretation. Unknown is not a contradiction. Do not infer a requested feature from common product knowledge, a scent/ingredient association, another variant, another listing, or a number belonging to an unrelated quantity.
The options identify the selected variant. For attributes the options explicitly specify, a different parent-page value does not override that option. A parent's list of alternatives does not establish every alternative for this variant. Respect independently retained requirements together; a later budget change never withdraws a material, compatibility or other item requirement.
Equivalent units and ordinary genuine synonyms can establish the same requirement. An operating range that includes the requested operating point may satisfy it, whereas a mere maximum capacity does not establish a requested exact quantity. Do not apply a blanket no-range rule. Distinguish a discrete count from a continuous amount and keep each number bound to its actual property. A model/serial label alone is not a physical measurement.
Use the exact field names and exact quotes supplied. Include one check for every numbered requirement of every candidate. Do not choose products, change a requirement, or invent evidence. Your audit is independent of the program's existing fit flags."""


SELECTION_TOOL = {
    "type": "function",
    "function": {
        "name": "judge",
        "description": "Check current requirements against exact variant source fields.",
        "parameters": {
            "type": "object",
            "properties": {
                "listings": {"type": "array", "items": {
                    "type": "object", "properties": {
                        "n": {"type": "integer"},
                        "checks": {"type": "array", "items": {
                            "type": "object", "properties": {
                                "requirement": {"type": "integer"},
                                "relation": {"type": "string", "enum": ["yes", "no", "unknown"]},
                                "field": {"type": "string"},
                                "quote": {"type": "string"}},
                            "required": ["requirement", "relation", "field", "quote"]}}},
                    "required": ["n", "checks"]}}},
            "required": ["listings"]}}}


class SelectionAudit:
    """An evidence overlay on the existing search, revision and final-retry flow."""

    def selection_stamp(self, key):
        page = self.counter.pages.get(key[0]) or {}
        stock = self.counter.stock.get(key) or {}
        return json.dumps([self.item, self.category, self.brand, self.requirements,
                           self.priority, self.budget, page, self.variant_of(key),
                           stock.get("price"), stock.get("in_stock")],
                          sort_keys=True, ensure_ascii=False)

    def selection_record(self, key):
        record = self.__dict__.get("selection_audits", {}).get(key)
        return record if record and record["stamp"] == self.selection_stamp(key) else None

    @staticmethod
    def selection_quote(quote, source):
        if not isinstance(quote, str) or not quote.strip() or not isinstance(source, str):
            return False
        quote = " ".join(quote.casefold().split())
        source = " ".join(source.casefold().split())
        return bool(re.search(r"(?<!\w)" + re.escape(quote) + r"(?!\w)", source))

    def selection_option_relation(self, key, requirement):
        """Only explicit, runtime-typed option evidence; absent aliases stay unknown."""
        options = str(self.variant_of(key).get("options") or "")
        kind = self.kind(requirement)
        if kind == "amount":
            if not re.search(r"brand|model|serial|code|version|sku", lowered(requirement["property"])):
                options = self.measurement_options(key)
            if BOUNDED.search(lowered(options)) or re.search(r"\d+(?:\.\d+)?\s*[a-z]*\s*(?:[-–—]|\bto\b)\s*\d", lowered(options)):
                return 0
            same, others = self.amounts(options, requirement)
            if same and not others:
                return 1
            return -1 if others and not same or self.named_otherwise(options, requirement) else 0
        if kind == "colour":
            found, level = self.store_colours(key)
            family = self.colour_family(requirement)
            if family and found and level == 3:
                return 1 if all(family in colours for colours in found) else -1
        if kind == "material":
            wanted = self.glossary.material_words(requirement["value"])
            if not wanted:
                return 0
            words = {singular(w) for w in word_list(options)}
            if wanted & words:
                return 1
            if any(other & words for other in self.glossary.other_material_words(wanted)):
                return -1
        return 0

    def accept_selection_checks(self, key, checks):
        """Quotes/indices are checked locally; incomplete/model-absent stays unknown."""
        if not isinstance(checks, list):
            return None
        fields = self.places(key)
        accepted = {}
        for check in checks:
            if not isinstance(check, dict):
                continue
            index = check.get("requirement")
            if type(index) is not int or not 1 <= index <= len(self.requirements) or index in accepted:
                return None
            relation = check.get("relation")
            if relation != "yes" and relation != "no" and relation != "unknown":
                return None
            field, quote = check.get("field"), check.get("quote")
            if relation != "unknown" and (not isinstance(field, str) or field not in fields or not self.selection_quote(quote, fields[field])):
                relation = "unknown"
            requirement = self.requirements[index - 1]
            level = self.plain(key, requirement)
            if (relation == "yes" and self.kind(requirement) == "amount"
                    and not re.search(r"brand|model|serial|code|version|sku", lowered(requirement["property"]))):
                if (re.search(r"brand|model|serial|code|version|sku", str(field), re.I)
                        or field == "title" and not self.selection_quote(quote, self.measurement_title(key))
                        or field == "options" and not self.selection_quote(quote, self.measurement_options(key))):
                    relation = "unknown"  # identity wording is not a physical amount
            option_relation = self.selection_option_relation(key, requirement)
            if relation == "yes" and option_relation < 0:
                # A parent quote cannot erase an explicit selected-variant mismatch.
                relation = "unknown"
            if relation == "no":
                own = {str(label) for label, _ in self.named_facts(self.counter.pages.get(key[0]) or {}, requirement)}
                # A quoted unrelated parent field is not a locally grounded veto.
                if field != "options" and field not in own and not (field == "title" and self.plain(key, requirement) < 0):
                    relation = "unknown"
                elif field == "options" and option_relation >= 0:
                    relation = "unknown"
                elif option_relation > 0:
                    # Current explicit matching evidence outranks a parent disagreement.
                    relation = "unknown"
            accepted[index] = {"relation": relation, "field": field, "quote": quote}
        if len(accepted) != len(self.requirements):
            return None
        return {"stamp": self.selection_stamp(key), "checks": accepted,
                "supported": bool(accepted) and all(c["relation"] == "yes" for c in accepted.values()),
                "contradicted": any(c["relation"] == "no" for c in accepted.values())}

    def selection_over_near(self):
        """Audit in-stock price alternatives blocked only by semantic fact wording.

        Numeric, colour and material requirements must already be met. A shelf
        identity never erases an independently retained selected-item condition.
        The independent source audit, not this shortlist, establishes any fit.
        """
        if self.moved_on or self.ranked() or self.only_over():
            return []
        out = []
        for key, verdict in self.verdicts.items():
            met = verdict.get("met") or []
            if (not verdict.get("kind_ok") or len(met) < len(self.requirements)
                    or not self.just_over(key, float("inf")) or key in self.gone):
                continue
            page = self.counter.pages.get(key[0]) or {}
            if not self.in_category(page) or (self.brand and not set(word_list(self.brand)) <= set(word_list(page.get("brand")))):
                continue
            missing = [r for r, found in zip(self.requirements, met) if not found]
            if missing and all(self.kind(r) == "fact" for r in missing):
                out.append((len(missing), key))
        out.sort(key=lambda item: (item[0], -self.trust(item[1]), (self.counter.stock.get(item[1]) or {}).get("price") or 0.0))
        return [key for _, key in out[:2]]

    def audit_selection(self, preferred=None):
        if not self.requirements or self.counter.over or self.late() or self.__dict__.get("selection_calls", 0) >= 4:
            return
        ranked = self.ranked()
        pool = list(dict.fromkeys(list(preferred or []) + ranked[:4] + self.only_over()[:2] + self.selection_over_near() + self.near_misses()))
        attempted = self.__dict__.setdefault("selection_attempted", set())
        if preferred and all(self.selection_support(k) > 0 for k in preferred):
            return
        pool = [k for k in pool if (k, self.selection_stamp(k)) not in attempted]
        chosen, products = [], set()
        # Preserve the proposed choice, then cover distinct products before extra variants.
        for key in pool:
            if key not in self.verdicts or key[0] not in self.counter.pages or key in self.gone:
                continue
            if key[0] in products and len(chosen) >= 2:
                continue
            products.add(key[0])
            chosen.append(key)
            if len(chosen) == 10:
                break
        chosen += [k for k in pool if k not in chosen and k in self.verdicts and k not in self.gone][:10-len(chosen)]
        batch = [k for k in chosen if (k, self.selection_stamp(k)) not in attempted]
        if not batch:
            return
        self.selection_calls = self.__dict__.get("selection_calls", 0) + 1
        attempted.update((k, self.selection_stamp(k)) for k in batch)
        rows = [{"n": i, "fields": self.places(key)} for i, key in enumerate(batch, 1)]
        wanted = [{"n": i, "property": r["property"], "value": r["value"]}
                  for i, r in enumerate(self.requirements, 1)]
        text = json.dumps({"item": self.item, "requirements": wanted, "candidates": rows}, ensure_ascii=False)
        answer = self.reader.fill(SELECTION_GUIDE, text, SELECTION_TOOL, 3000) or {}
        records = self.__dict__.setdefault("selection_audits", {})
        seen = set()
        listings = answer.get("listings")
        for listing in listings if isinstance(listings, list) else []:
            if not isinstance(listing, dict):
                continue
            index = listing.get("n")
            if type(index) is not int or not 1 <= index <= len(batch):
                continue
            if index in seen:
                records.pop(batch[index - 1], None)
                continue
            seen.add(index)
            key = batch[index - 1]
            record = self.accept_selection_checks(key, listing.get("checks"))
            if record is not None:
                records[key] = record
        self.note(f"source audit {len(batch)} variants: "
                  f"{sum(bool(self.selection_record(k) and self.selection_record(k)['supported']) for k in batch)} supported; "
                  f"{sum(bool(self.selection_record(k) and self.selection_record(k)['contradicted']) for k in batch)} contradicted")

    def selection_support(self, key):
        record = self.selection_record(key)
        if not record:
            return 0
        if record["contradicted"]:
            return -1
        if record["supported"]:
            return 1
        # Each current requirement can have its own independent witness. An
        # unknown model answer does not erase an already established local fit,
        # and a semantic YES can complement that fit for another requirement.
        verdict = self.verdicts.get(key) or {}
        met = verdict.get("met") or []
        if not verdict.get("kind_ok") or len(met) < len(self.requirements):
            return 0
        yes = [record["checks"].get(i, {}).get("relation") == "yes"
               for i in range(1, len(self.requirements) + 1)]
        if (all(local or semantic for local, semantic in zip(met, yes))
                and any(not local and semantic for local, semantic in zip(met, yes))):
            return 1
        return 0

    def repair_selection(self, choice):
        """Expose any replacement to the caller; never infer infeasibility from one key."""
        if self.selection_support(choice) >= 0:
            return choice
        counter = self.counter
        for key in [k for k in self.ranked() if k != choice and k not in self.gone][:2]:
            pending = bool(counter.heard or self.unanswered or self.pending_line)
            if counter.over or counter.turns_left() < 2 + int(pending):
                continue
            group = []
            if key not in counter.cart:
                group.append(act("add_to_cart", product_id=key[0], sku=key[1]))
            if counter.has("inspect_stock"):
                group.append(act("inspect_stock", product_id=key[0], sku=key[1]))
            if group:
                counter.send(group)
                self.hear()
            self.judge()
            self.audit_selection([key])
            if self.unanswered and counter.has("message") and counter.turns_left() >= 2:
                owed = list(self.unanswered)
                line = "\n".join(owed)
                before = counter.turn
                self.reply_before_paying(key)
                if counter.turn == before and self.holds_now(line)[1] and self.budget is not None:
                    counter.send([act("message", content=f"Confirmed, your budget is now {self.budget}. All other current requirements remain.")])
                    self.reply_sent = (counter.turn, line)
                if counter.turn == before:
                    self.unanswered = owed
                    return None
                if self.pending_line and self.pending_line in line:
                    self.pending_line = ""
                self.hear()
                self.judge()
            if (key in counter.cart and self.fits(key) and self.selection_support(key) >= 0
                    and not counter.heard and not self.unanswered and not self.pending_line):
                return key
        over = self.only_over()
        if over and self.can_abstain():
            self.named_nearest = over[0]
            return over[0]
        return None


class Errand(SelectionAudit):
    def __init__(self, problem: dict) -> None:
        global GLOSSARY
        self.glossary = GLOSSARY = Glossary()
        self.counter = Counter(problem)
        self.reader = Reader()
        self.started = self.reader.began = monotonic()
        self.item = ""
        self.category = ""
        self.requirements: list[dict] = []     # dicts with "property" and "value" keys
        self.budget: float | None = None
        self.brand = ""
        self.soft_brands: list[list[str]] = []     # names the request prefers as a brand, never requires
        self.prefer_said: list[list[str]] = []     # wish sentences with no capitalised name: matched to listing brands when read
        self.maker_wished: dict[str, bool] = {}
        self.listed: list[tuple[str, str]] = []
        self.priority = ""
        self.queries: list[str] = []
        self.sent: set[str] = set()
        self.sent_as: set[tuple[str, ...]] = set()  # sent searches normalized the way the store parses them
        self.shelf_words_used = 0
        self.shelf_words_done: set[str] = set()
        self.questions_asked = 0
        self.verdicts: dict[tuple[str, str], dict] = {}
        self.judged_under = ""
        self.judged_count = 0
        self.search_room = SEARCH_LIMIT        # the *_room allowances below grow when the shopper changes the order
        self.open_room = OPEN_LIMIT
        self.judge_room = JUDGE_LIMIT
        self.gone: set[tuple[str, str]] = set()
        self.changed_out: set[tuple[str, str]] = set()     # carted listings given up only because a change made them not fit
        self.told_replaces = False      # the latest line that told values switches them (instead, switching to, change to)
        self.pending_line = ""
        self.owed_reaction = False             # the next shopper line is expected to respond to a store-side change
        self.own_cache: dict = {}
        self.weak_marks: set[tuple] = set()   # (variant, property, value) read only weakly (a near colour tone, a bare fact figure)
        self.usual_cache: dict = {}            # per requirement: pages read and listing counts for the value alone and for longer entries
        self.part_cache: dict = {}
        self.loose_among: set[tuple] = set()   # amounts met only by a bound or a figure among several in the title or loose facts
        self.widened = False
        self.named_as: dict[tuple, str] = {}   # what the reader says a listing's wording names
        self.name_checks = 0
        self.awaiting_answer = False
        self.probed: set[str] = set()
        self.lenient = False                   # fallback when nothing passes the strict rules: any mention on the page counts
        self.shelf_cache: tuple[int, str] = (-1, "")
        self.shelf_split = False               # the store keeps a singular and a plural category of the same name
        self.shelf_said = ""                   # shopper line that restates the limit and names the category
        self.twinned: set[str] = set()         # value sets already searched together with a title from another category
        self.kin_done: set[str] = set()        # titles whose sibling listings and variants have been searched
        self.sibling_done: set[str] = set()    # seen titles searched together with the values while nothing fit
        self.family_done: set[str] = set()     # seen titles searched alone while nothing fit
        self.left_out: set[str] = set()        # value sets searched with one value dropped
        self.sibling_sent: set[str] = set()
        self.pair_fallback = ""                # used when the pair answer names nothing
        self.pair_chosen = False
        self.pair_at = 0                       # property_asks at the moment the pair was answered
        self.pair_question = ""
        self.pair_wishes: list[str] = []
        self.pair_open = False
        self.pair_again = False                # re-ask once when the answer fits neither wish
        self.waited = 0                        # turns a question waited because the picked wish is met only over the limit
        self.use_last = False                  # the use is the last question once the picked wish is met only over the limit
        self.silent = False                    # set while a check must not ask the reader anything
        self.filed_cache: dict[str, tuple[int, set[str]]] = {}
        self.property_asks = 0
        self.set_aside: list[dict] = []        # requirements parked until the pair question is answered
        self.pending_filters: list[dict] = []
        self.maker_shelves: set[str] = set()
        self.search_asks = 0
        self.explored = 0
        self.rank_asks = 0
        self.figures: dict[tuple[str, str], float | None] = {}   # None means the listing states no figure
        self.unnamed_ok = False                # no fitting listing states the figure where the store reads it
        self.kin_swept: set[str] = set()
        self.hunt_stale = False
        self.figure_unit = ""
        self.figure_quantity = ""              # what the priority measures, in the reader's term
        self.unit_fixes: dict[tuple, str] = {}
        self.first_priority = ""
        self.unit_asked = ""                   # priority whose unit the reader already named
        self.counted_cache: dict[tuple, tuple[bool, float | None]] = {}
        self.bare_only: dict[tuple, bool] = {}  # figure known only as a bare number under a fact label named by its unit
        self.figure_room = FIGURE_LIMIT
        self.better = ""                       # which direction of the figure wins: higher or lower
        self.lost_titles: set[str] = set()
        self.changed_at = 0
        self.unanswered: list[str] = []
        self.purposes: list[str] = []
        self.to_ask: list[str] = []
        self.first_thoughts: list[str] = []    # guessed from the request alone; asked whatever the listings show
        self.asked: list[str] = []
        self.asked_log: list[tuple[str, str]] = []
        self.current_ask = ""                  # property the question in flight is about; empty for other question kinds
        self.current_other = ""
        self.current_names: list[str] = []
        self.asked_wide: list[str] = []        # properties packed three or four to a question that drew no answer
        self.narrow = 0                        # progress of the two-per-question re-asking
        self.again: list[str] = []             # properties a question named that the reply ignored
        self.held_back = 0
        self.fresh_rounds = 0
        self.told_now: list[str] = []          # values newly required by the latest shopper line
        self.measure_units: dict[str, set[str]] = {}    # measure -> units the listings state it in
        self.needs_found = 0
        self.needs_expected = 1                # one hidden requirement per purpose
        self.shelf_reads = 0
        self.first_found_at = 0                # questions_asked when the first hidden requirement surfaced
        self.reasked: set[str] = set()
        self.last_question = ""
        self.purposes_met: set[int] = set()    # purposes that already produced a requirement
        self.needs_ranked = False
        self.reason_lists: list[list[str]] = []
        self.need_spread: dict[str, float] = {}    # label -> coverage x (1 - top value share): how well it tells listings apart
        self.need_settled: set[str] = set()        # labels already fixed by a requirement stated in the request
        self.loose_units: set[str] = set()         # figure suffixes without a known measure; offered as written, never asked by name
        self.reason_asks: list[int] = []
        self.plain_asked = False               # the bare use question has been put (at most once)
        self.plain_dry: set[int] = set()       # reasons whose bare use question revealed nothing
        self.colour_once: dict[int, str] = {}  # dry reason -> the colour name, asked once before the reason counts as met
        self.reason_said: list[str] = []
        self.reason_asked: set[int] = set()
        self.reason_plain: list[bool] = []     # per reason: implies no item property, so the reason itself is asked first
        self.closing_index: int | None = None
        self.closing_dry = False
        self.reasons_met: set[int] = set()
        self.named_item: tuple[str, str] = ("", "")
        self.reason_turn = 0
        self.current_reason: int | None = None
        self.fresh: dict[str, list[str]] = {}  # values newly required, keyed by shopper line
        self.answers: list[str] = []
        self.fresh_limit: set[str] = set()
        self.took_back: dict[str, str] = {}    # newly required value -> the value the shopper dropped for it
        self.opening: list[dict] = []
        self.opening_budget: float | None = None
        self.named_nearest: tuple[str, str] | None = None   # listing offered as closest when nothing fits
        self.over_noted = False
        self.kind_word_released = False        # nothing fit with a shelf's kind word: the shelf name now satisfies it
        self.moved_on = False
        self.reply_sent: tuple[int, str] | None = None  # (turn, lines) of the latest reply to a change
        self.replies_again = 0
        self.look_at = 0                       # how many fitting options the shopper wants opened first
        self.looked_under = ""

    def note(self, text: str) -> None:
        self.counter.dialogue.append({"role": "assistant", "content": f"note: {text}"})

    def late(self) -> bool:
        return monotonic() - self.started > EPISODE_SECONDS

    @staticmethod
    def unit_coverage_digest(value):
        return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

    def observe_unit_coverage(self) -> None:
        """Keep numeric-unit observations even when normal word work is capped."""
        observed = self.__dict__.setdefault("observed_units", {})
        sources = self.__dict__.setdefault("unit_observation_sources", set())
        texts_by_source = []
        for pid, page in self.counter.pages.items():
            texts = [str(page.get("title") or "")]
            texts += [str(v.get("options") or "") for v in page.get("variants") or [] if isinstance(v, dict)]
            texts += [str(value) for value in (page.get("facts") or {}).values()]
            texts_by_source.append((self.unit_coverage_digest([str(pid), texts]), texts))
        for requirement in self.requirements:
            text = str(requirement.get("value") or "")
            texts_by_source.append((self.unit_coverage_digest([requirement.get("property"), text]), [text]))
        for source, texts in texts_by_source:
            if source in sources:
                continue
            sources.add(source)
            counts = Tally(unit for text in texts for unit in re.findall(r"\d\s*([a-z]{1,10})\b", lowered(text)))
            for spelling, count in counts.items():
                row = observed.setdefault(spelling, {"support": 0, "attempts": 0, "retry_attempts": 0})
                row["support"] += count

    @staticmethod
    def usable_unit_conversion(lex, canonical):
        value = lex.unit_size.get(canonical)
        if not isinstance(value, (tuple, list)) or len(value) != 2:
            return None
        kind, size = value
        if (not isinstance(kind, str) or not kind.strip() or isinstance(size, bool)
                or not isinstance(size, (int, float)) or not math.isfinite(size) or size <= 0
                or lex.unit_quantity.get(canonical) != kind):
            return None
        return kind, size

    def unit_coverage_delivery(self, spellings) -> None:
        observed = self.__dict__.setdefault("observed_units", {})
        for spelling in set(spellings):
            # Delivery never creates an observation or an accepted semantic link.
            if spelling in observed:
                observed[spelling]["attempts"] += 1

    def unit_coverage_gaps(self, include_retried=False):
        """Quantity coverage and usable current cross-unit conversion differ."""
        lex = self.glossary
        observed = self.__dict__.get("observed_units", {})
        required = {}
        for requirement in self.requirements:
            for spelling in re.findall(r"\d\s*([a-z]+)", lowered(requirement.get("value"))):
                canonical = lex.unit_by_spelling.get(spelling) or lex.unit_by_spelling.get(self.unit_word(spelling))
                quantity = lex.unit_quantity.get(canonical)
                if isinstance(quantity, str) and quantity.strip():
                    required[canonical] = quantity
        observed_anchors = {}
        for spelling in observed:
            canonical = lex.unit_by_spelling.get(spelling) or lex.unit_by_spelling.get(self.unit_word(spelling))
            conversion = self.usable_unit_conversion(lex, canonical)
            if conversion:
                observed_anchors[canonical] = conversion[0]
        gaps = []
        for spelling, row in observed.items():
            canonical = lex.unit_by_spelling.get(spelling) or lex.unit_by_spelling.get(self.unit_word(spelling))
            quantity = lex.unit_quantity.get(canonical)
            semantic = bool(canonical and isinstance(quantity, str) and quantity.strip())
            conversion = self.usable_unit_conversion(lex, canonical) if semantic else None
            row["semantic_covered"] = semantic
            row["usable_conversion"] = bool(conversion)
            reason = "" if semantic else "missing_quantity"
            if semantic and not conversion and (
                    any(other != canonical and kind == quantity and self.usable_unit_conversion(lex, other)
                        for other, kind in required.items())
                    or canonical in required and any(other != canonical and kind == quantity
                                                     for other, kind in observed_anchors.items())):
                reason = "missing_current_conversion"
            row["debt"] = reason
            if row["attempts"] and reason and (include_retried or not row["retry_attempts"]):
                gaps.append(spelling)
        return sorted(gaps, key=lambda spelling: (-observed[spelling]["support"], spelling))

    def unit_coverage_note(self, spellings):
        """Give only observed gaps and already accepted current-unit anchors."""
        lex, anchors, required_quantities = self.glossary, {}, set()
        for requirement in self.requirements:
            for spelling in re.findall(r"\d\s*([a-z]+)", lowered(requirement.get("value"))):
                canonical = lex.unit_by_spelling.get(spelling) or lex.unit_by_spelling.get(self.unit_word(spelling))
                quantity = lex.unit_quantity.get(canonical)
                if isinstance(quantity, str) and quantity.strip():
                    required_quantities.add(quantity)
                conversion = self.usable_unit_conversion(lex, canonical)
                if conversion:
                    anchors[canonical] = {"quantity": conversion[0], "size": conversion[1]}
        for spelling in self.__dict__.get("observed_units", {}):
            canonical = lex.unit_by_spelling.get(spelling) or lex.unit_by_spelling.get(self.unit_word(spelling))
            conversion = self.usable_unit_conversion(lex, canonical)
            if conversion and conversion[0] in required_quantities:
                anchors[canonical] = {"quantity": conversion[0], "size": conversion[1]}
        return ("\n\nThe first answer left out usable metadata for these observed unit spellings: "
                + ", ".join(spellings) + ". Supply only genuinely missing unit entries; omit nonunits. "
                "A known quantity without a conversion size does not establish a conversion to another unit. "
                "Do not replace accepted metadata or guess an unsupported ratio. "
                "Accepted runtime metadata for current required units: " + json.dumps(anchors, sort_keys=True))

    def learn_words(self, flush: bool = False) -> None:
        """Ask the vocabulary reader about new required values and newly seen listing words; a flush also sends the words the capped rounds left unsent."""
        if self.silent:
            return
        lex = self.glossary
        self.observe_unit_coverage()
        unit_before = self.unit_coverage_digest([lex.unit_by_spelling, lex.unit_quantity, lex.unit_size])
        if (self.item, self.category) != self.named_item:
            self.named_item = (self.item, self.category)
            lex.item_words = {w for word in self.item_words() for w in (word, singular(word))}
        values = [r["value"] for r in self.requirements if lowered(r["value"]).strip() not in lex.values_sent]
        # word rounds are capped; a new required value is always sent and does not use up a word round
        spent = lex.word_rounds >= WORD_ROUNDS or lex.rounds >= WORD_ROUNDS + 1
        past_cap = spent and not values
        if past_cap and (lex.late_rounds >= LATE_ROUNDS and not (flush and lex.flushes < FLUSH_ROUNDS) or not any(self.kind(r) == "colour" for r in self.requirements)):
            return
        if not values and len(self.counter.pages) == lex.pages_seen:
            return
        # past the cap, only words from listings that can still be ordered are sent
        orderable = {key[0] for key in self.candidates()} if past_cap else set()
        words: dict[str, int] = {}
        units: dict[str, int] = {}
        for pid, page in list(self.counter.pages.items()):
            if pid in lex.pages or (past_cap and pid not in orderable):
                continue
            lex.pages.add(pid)
            facts = page.get("facts") or {}
            named = [str(v.get("options") or "") for v in page.get("variants") or [] if isinstance(v, dict)]
            named += [str(value) for label, value in facts.items() if re.search(r"colo|mater", str(label), re.I)]
            for text in named:
                for token in re.findall(r"[\w-]+", text.lower()):
                    for word in [token] if re.fullmatch(r"[a-z]{2,}", token) else [p for p in token.split("-") if re.fullmatch(r"[a-z]{2,}", p)]:
                        words[word] = words.get(word, 0) + 1
            # unit words: one to ten letters right after a digit, in options, title and facts
            for text in named + [str(page.get("title") or "")] + [str(value) for value in facts.values()]:
                for unit in re.findall(r"\d\s*([a-z]{1,10})\b", lowered(text)):
                    units[unit] = units.get(unit, 0) + 1
        lex.pages_seen = len(self.counter.pages)
        fresh_words = sorted((w for w in words if w not in lex.sent), key=lambda w: -words[w])[:WORDS_SENT]
        fresh_units = sorted((u for u in units if u not in lex.sent), key=lambda u: -units[u])[:UNITS_SENT]
        if not (values or fresh_words or fresh_units) or self.late():
            return
        lex.rounds += 1
        if past_cap and lex.late_rounds >= LATE_ROUNDS:
            lex.flushes += 1
        else:
            lex.late_rounds += past_cap
        lex.word_rounds += bool(fresh_words or fresh_units) and not past_cap
        fresh_words += sorted(w for w in lex.omitted if w not in lex.sent and w not in fresh_words)[:max(0, WORDS_SENT - len(fresh_words))]
        leaves: dict[str, int] = {}
        for page in self.counter.pages.values():
            path = page.get("category_path") or []
            if path:
                leaves[str(path[-1])] = leaves.get(str(path[-1]), 0) + 1
        section = max(leaves, key=lambda leaf: leaves[leaf]) if leaves else (self.category or self.item)
        text = "\n".join([f"Request: {self.counter.request}", f"Store category: {section}", "Required values:"]
                         + [f"- {r['property']}: {r['value']}" for r in self.requirements]
                         + [self.word_notes(fresh_words) if fresh_words else "Words from the store's variant names and colour/material facts: ",
                            "Unit words seen after figures: " + ", ".join(sorted(fresh_units))])
        guide = GLOSSARY_GUIDE.replace("{ANN}", GLOSSARY_NOTE if fresh_words else "")
        answer = self.reader.fill(guide, text, GLOSSARY_TOOL, 6000) or {}
        if answer:
            answer = self.materials_asked(answer)
            lex.take_in(answer, [r["value"] for r in self.requirements], set(fresh_words), set(fresh_units))
        self.unit_coverage_delivery(fresh_units + [u for r in self.requirements for u in re.findall(r"\d\s*([a-z]+)", lowered(r["value"]))])
        left = self.words_missing(values)
        missing_units = (self.unit_coverage_gaps()[:UNITS_SENT] if not self.__dict__.get("unit_retry_used", False)
                         and not self.counter.cart and self.counter.turns_left() > ASK_TURNS and not self.late() else [])
        backup: dict = {}
        if not answer or left or missing_units:
            # retry naming what is missing: an identical prompt would just repeat the answer
            note = ("\n\nThe first answer left out an entry for: " + "; ".join(left) + ". Give an entry for each.") if left else ""
            if missing_units:
                note += self.unit_coverage_note(missing_units)
                self.unit_retry_used = True
                for spelling in missing_units:
                    self.observed_units[spelling]["retry_attempts"] += 1
            backup = self.reader.fill(guide, text + note, GLOSSARY_TOOL, 6000, second=True) or {}
            if backup:
                lex.take_in(self.materials_asked(backup), [], set(fresh_words), set(fresh_units) | set(missing_units))
        self.unit_coverage_gaps(include_retried=True)
        given = {lowered(e.get("word")).strip() for reply in (answer, backup) for e in (reply.get("colours") if isinstance(reply.get("colours"), list) else []) if isinstance(e, dict)}
        left_out = {w for w in fresh_words if w not in given and w not in lex.omitted}
        lex.omitted |= left_out
        self.check_colour_words()
        if past_cap and flush:
            self.judged_under = ""          # words that came late change how the listings read
        if answer or lex.colour_words or lex.material_spellings or lex.unit_by_spelling or spent:
            # a value of another property (a scent, a flavour) may still be a colour word of the listings
            colours = {lowered(r["value"]).strip() for r in self.requirements if self.kind(r) == "colour"}
            lex.values_sent |= {lowered(v).strip() for v in values}
            lex.sent |= {lowered(v).strip() for v in values if lowered(v).strip() in colours} | (set(fresh_words) - left_out) | set(fresh_units)
        if self.unit_coverage_digest([lex.unit_by_spelling, lex.unit_quantity, lex.unit_size]) != unit_before:
            self.judged_under = ""
            self.own_cache.clear()
            self.counted_cache.clear()
            self.unit_vocabulary_revision = self.__dict__.get("unit_vocabulary_revision", 0) + 1
        self.note(f"vocabulary round {lex.rounds}: {len(lex.colour_words)} colour words, {len(lex.material_spellings)} materials, {len(lex.unit_by_spelling)} unit spellings"
                  + ("" if answer else " (no answer)"))

    def materials_asked(self, answer: dict) -> dict:
        """Drop material entries that do not match a required material value."""
        wanted = {" ".join(word_list(r["value"])) for r in self.requirements if re.search(r"mater|fabric|ingredient", lowered(r["property"]))}
        entries = answer.get("materials") if isinstance(answer.get("materials"), list) else []
        return dict(answer, materials=[e for e in entries if isinstance(e, dict) and " ".join(word_list(e.get("material"))) in wanted])

    def word_notes(self, words: list[str]) -> str:
        """Build the reader prompt block: each word with its counts and sample variant names."""
        seen: dict[str, list] = {w: [0, 0, set()] for w in words}
        for page in self.counter.pages.values():
            for variant in page.get("variants") or []:
                options = lowered(variant.get("options"))
                parts = [p.strip() for p in re.split(r"[/,;|]+", options) if p.strip()]
                for word in set(re.findall(r"[a-z]{2,}", options)) & seen.keys():
                    entry = seen[word]
                    entry[0] += 1
                    entry[1] += word in parts
                    if len(options) <= 40:
                        entry[2].add(options)
        lines = ["Words from the store's variant names and colour/material facts, each with the number of variants that carry it, "
                 "the number whose name has that word standing alone, and sample names:"]
        for word in sorted(words):
            count, alone, names = seen[word]
            examples = sorted(names, key=lambda n: (len(n), n))[:2]
            lines.append(f"- {word} ({count}; alone {alone}" + ("; e.g. " + ", ".join(f'"{n}"' for n in examples) if examples else "") + ")")
        return "\n".join(lines)

    def words_missing(self, asked: list[str] = ()) -> list[str]:
        """List vocabulary gaps for the required values: materials, plain colours and units."""
        lex = self.glossary
        left: list[str] = []
        for r in self.requirements:
            value = lowered(r["value"]).strip()
            if (value in {lowered(a).strip() for a in asked} and re.search(r"colou?r", lowered(r["property"])) and re.fullmatch(r"[a-z]+", value)
                    and not lex.colours_of_word(value)):
                left.append(f"the colour {value}")
            if "material" in lowered(r["property"]) and not re.search(r"\d", r["value"]) and " ".join(word_list(r["value"])) not in lex.material_spellings:
                left.append(f"the material {value}")
            left += [f"the unit {unit}" for unit in re.findall(r"\d\s*([a-z]+)", value) if unit not in lex.unit_by_spelling and Errand.unit_word(unit) not in lex.unit_by_spelling]
        return list(dict.fromkeys(left))

    def check_colour_words(self) -> None:
        """Re-check, with the reader, extra words filed under the required colour, then drop false ones."""
        lex = self.glossary
        for requirement in self.requirements:
            family = self.colour_family(requirement) if self.kind(requirement) == "colour" else ""
            if not family or lex.checks >= COLOUR_CHECKS or self.late():
                continue
            own = self.forms(requirement) | self.forms(requirement, loose=True)
            words = sorted(w for w in lex.words_for_colour(family) if w != family and w not in lex.checked and w not in own and singular(w) not in own)
            if not words:
                continue
            lines = []
            for number, word in enumerate(words, start=1):
                names, titles = [], []
                for page in self.counter.pages.values():
                    for variant in page.get("variants") or []:
                        options = lowered(variant.get("options"))
                        if word in re.findall(r"[a-z]{2,}", options):
                            names += [options] if len(options) <= 40 and options not in names else []
                            titles += [str(page.get("title") or "")[:60]] if str(page.get("title") or "")[:60] not in titles else []
                lines.append(f"[{number}] {word}" + (f" (variant names: {', '.join(repr(n) for n in names[:2])}; listing: {titles[0]!r})" if titles else ""))
            lex.checks += 1
            lex.checked |= set(words)
            answer = self.reader.fill(COLOUR_CHECK_GUIDE, f"Colour asked for: {family}\nWords:\n" + "\n".join(lines), COLOUR_CHECK_TOOL, 200) or {}
            numbers = answer.get("names")
            if not isinstance(numbers, list):
                continue
            kept = {int(m.group(0)) for n in numbers for m in [re.search(r"\d+", str(n))] if m}
            out = [w for number, w in enumerate(words, start=1) if number not in kept]
            for word in out:
                del lex.colour_words[word]
            lex.refused |= set(out)
            if out:
                self.judged_under = ""          # forces listings to be judged again with the new word list
                self.note(f"colour words taken out of {family}: {out}")

    def read_request(self) -> str:
        request = self.counter.request
        plan = self.ask_plan(request)
        self.take_items(plan, request)
        self.take_limits(plan, request)
        pair = self.real_pair([" ".join(str(w).split()) for w in plan.get("doubted_pair") or [] if str(w).strip()][:2])
        purposes = ([" ".join(str(w).split()) for w in plan.get("purposes") or [] if str(w).strip()] + self.beside)[:3]
        self.note(f"plan item={self.item!r} requirements={self.requirements} budget={self.budget} pair={pair} purposes={purposes} "
                  f"priority={self.priority!r} invitation={plan.get('invitation')!r} open={plan.get('open_properties')}")
        if not self.queries:
            self.add_queries([" ".join(word_list(request)[:5])])
        invited = self.take_purposes(plan, request, purposes, pair)
        question = self.opening_question(request, pair, invited)
        self.soft_brands = self.preferred_names(request)
        if self.soft_brands or self.prefer_said:
            self.note(f"preferred names: {self.soft_brands} wish sentences {len(self.prefer_said)}")
        return question

    def preferred_names(self, request: str) -> list[list[str]]:
        """Capitalised names in a sentence that states a preference and doubts nothing; none when a brand is required
        or a doubted pair is asked."""
        self.prefer_said = []
        if self.brand or self.pair_wishes:
            return []
        names = []
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(request.replace("\u2019", "'").split())):
            if not PREFER_CUE.search(sentence) or DOUBT_CUE.search(sentence):
                continue
            named = False
            for found in re.finditer(r"\b[A-Z][\w&'.-]*(?:\s+[A-Z][\w&'.-]*)*", sentence):
                # the sentence's first word is capitalised anyway, so it is never part of a name
                head = found.group(0).split(None, 1)[1] if found.start() == 0 and " " in found.group(0) else "" if found.start() == 0 else found.group(0)
                words = [w for w in word_list(head) if w not in ("i", "d", "m", "ll")]
                if not any(len(w) >= 3 for w in words) or NOT_WISHED.search(sentence[: found.start()]):
                    continue
                named = True
                if words not in names:
                    names.append(words)
            if not named and not self.choosing_by_priority(sentence):
                self.prefer_said.append(word_list(sentence))
        return names

    def choosing_by_priority(self, sentence: str) -> bool:
        """True when the sentence states the priority and its only preference cue is a verb that chooses."""
        priority = self.content_words(self.priority)
        return (bool(priority) and priority <= self.content_words(sentence)
                and all(CHOOSE_CUE.fullmatch(cue.group(0)) for cue in PREFER_CUE.finditer(sentence)))

    def of_soft_brand(self, key: tuple[str, str]) -> bool:
        """True when the listing's brand field is a name the request prefers."""
        maker = word_list((self.counter.pages.get(key[0]) or {}).get("brand"))
        if not maker:
            return False
        if any(set(name) <= set(maker) or maker == name[: len(maker)] for name in self.soft_brands):
            return True
        if not self.prefer_said:
            return False
        spelled = " ".join(maker)
        if spelled not in self.maker_wished:
            own = {w for r in self.requirements for w in word_list(r["value"])} | set(word_list(self.item)) | set(word_list(self.category))
            self.maker_wished[spelled] = self.wished_maker(maker, self.prefer_said, own)
        return self.maker_wished[spelled]

    @staticmethod
    def wished_maker(maker: list[str], sentences: list[list[str]], own: set[str]) -> bool:
        """True when the brand's words appear together in a sentence that wishes for it - not after a negation or a word of
        ownership - and the brand is neither a no-brand value nor made only of words of the request's requirements, item or category."""
        if not any(len(w) >= 3 for w in maker) or NO_BRAND.fullmatch(" ".join(maker)) or set(maker) <= own:
            return False
        n = len(maker)
        return any(said[i:i + n] == maker and not NOT_WISHED.search(" ".join(said[:i]) + " ")
                   for said in sentences for i in range(len(said) - n + 1))

    @staticmethod
    def plan_values(plan: dict) -> list[dict]:
        return [r for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]

    def ask_plan(self, request: str) -> dict:
        """The reader's plan of the request, read again when it gives no requirement or a priority the request does not back."""
        opening = f"The shopper's request:\n{request}"
        plan = self.reader.fill(PLAN_GUIDE, opening, PLAN_TOOL, 900) or {}
        if not self.plan_values(plan):
            again = self.reader.fill(PLAN_GUIDE, f"{opening}\n\n{RECHECK_NOTE}", PLAN_TOOL, 700, second=True) or {}
            if again.get("requirements"):
                plan = {**plan, **{k: v for k, v in again.items() if v}} if plan else again
        if not self.grounded_priority(plan.get("priority"), request):
            # the first reading left the priority empty: one more reading by the fallback model, whose priority is kept only when the request backs it
            again = self.reader.fill(PLAN_GUIDE, f"{opening}\n\n{PRIORITY_NOTE}", PLAN_TOOL, 700, second=True) or {}
            if self.grounded_priority(again.get("priority"), request):
                plan = {**plan, "priority": again["priority"], "priority_queries": again.get("priority_queries") or plan.get("priority_queries") or []}
        return plan

    @staticmethod
    def same_root(a: str, b: str) -> bool:
        shared = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        return shared >= 5 and shared * 10 >= 7 * min(len(a), len(b))

    def only_the_use(self, value: str, uses: list[str], rest: str, whole: str) -> bool:
        """A value whose every word sits in a stated purpose and nowhere else in the request is the use, not a property."""
        words = [w for w in word_list(lowered(value)) if len(w) >= 4]
        if not words or re.search(r"\d", value) or rest == whole:
            return False
        in_use = all(any(w == u or self.same_root(w, u) for use in uses for u in word_list(use)) for w in words)
        return in_use and not any(w == u or self.same_root(w, u) for w in words for u in word_list(rest))

    def take_items(self, plan: dict, request: str) -> None:
        """The item, the category and the stated requirements of the plan, less the words of its purposes."""
        self.item = str(plan.get("item") or "").strip()
        self.category = str(plan.get("category") or "").strip()
        self.requirements = [self.requirement(r) for r in self.plan_values(plan)]
        self.requirements = [dict(r, stated=True) for r in self.requirements if not NOT_A_PROPERTY.search(lowered(f"{r['property']} {r['value']}"))]
        uses = [lowered(" ".join(str(w).split())) for w in plan.get("purposes") or [] if str(w).strip()]
        whole = lowered(" ".join(request.split()))
        rest = whole
        for use in uses:
            rest = rest.replace(use, " ")
        self.requirements = [r for r in self.requirements if not self.only_the_use(r["value"], uses, rest, whole)]
        self.beside = []
        for r in list(self.requirements):
            use = self.beside_a_purpose(request, r, uses)
            if use:
                self.requirements.remove(r)
                self.beside.append(use)

    def take_limits(self, plan: dict, request: str) -> None:
        """The budget, brand, listed keys and priority of the plan, and the first searches."""
        self.budget = money(plan.get("budget"))
        if self.budget is None:
            amounts = [float(m.replace(",", "")) for m in re.findall(r"(\d[\d,]*\.\d{2})", request)]
            self.budget = max(amounts) if amounts else None
        self.brand = str(plan.get("brand") or "").strip()
        # a make or model the request states as a requirement is judged by that property's own evidence, not by the page's brand field
        if self.brand and any(set(word_list(self.brand)) <= set(word_list(r["value"])) and "brand" not in lowered(r["property"]) for r in self.requirements):
            self.brand = ""
        self.listed = [(m.group(1), m.group(2)) for m in re.finditer(r"(\d{6,})::([\w-]+)", request)]
        self.priority = self.first_priority = self.grounded_priority(plan.get("priority"), request)
        if self.priority:
            # a requirement that merely restates the priority could never be met, so it is dropped
            most = self.name_words(self.priority)
            self.requirements = [r for r in self.requirements if re.search(r"\d", r["value"])
                                 or not (self.name_words(r["value"]) - {"the", "a", "an"} <= most and self.name_words(r["property"]) & most)]
        self.add_queries(self.value_queries() + list(plan.get("queries") or []))
        if self.priority:
            self.add_queries([q for q in plan.get("priority_queries") or [] if isinstance(q, str)][:4])

    def joined_purposes(self, request: str, purposes: list[str]) -> list[str]:
        """A purpose that the request says as a relative clause of another purpose (', where the winters are long' after
        'a cabin in the hills') is part of it: the two become the request's own span."""
        said = " ".join(self.plain_quotes(request).split())
        out = list(purposes)
        i = 0
        while i < len(out):
            head = " ".join(self.plain_quotes(out[i]).split()).strip(" .,")
            at = said.find(head) if head else -1
            joined = False
            for j in range(len(out)):
                tail = " ".join(self.plain_quotes(out[j]).split()).strip(" .,")
                if j == i or at < 0 or not tail:
                    continue
                core = re.sub(r"^(?:where|which|who|whose|when)\s+", "", tail)
                rest = said[at + len(head):]
                link = re.match(r"\s*,?\s*(where|which|who|whose|when)?\s*", rest)
                if rest[link.end():].startswith(core) and (link.group(1) or core != tail):
                    out[i] = said[at: at + len(head) + link.end() + len(core)]
                    del out[j]
                    joined = True
                    break
            if not joined:
                i += 1
        return out

    def take_purposes(self, plan: dict, request: str, purposes: list[str], pair: list[str]) -> bool:
        """The purposes (each once, an instruction-like clause that is one, the unread ones); True when the request invites a question."""
        purposes = self.joined_purposes(request, purposes)
        purposes = [p for i, p in enumerate(purposes) if not any(i != j and self.within(p, q) and (not self.within(q, p) or j < i)
                                                                for j, q in enumerate(purposes))]
        self.purposes = purposes
        try:
            self.look_at = max(0, min(8, int(plan.get("look_at") or 0)))
        except (TypeError, ValueError):
            self.look_at = 0
        quoted = " ".join(str(plan.get("invitation") or "").split()).strip(" .\"'")
        asking = [w for w in word_list(lowered(quoted)) if len(w) >= 4]
        of_a_purpose = sum(any(self.same_root(w, u) or w == u for p in purposes for u in word_list(lowered(p))) for w in asking)
        apart = (len(quoted.split()) >= 2 and self.plain_quotes(quoted) in self.plain_quotes(request)
                 and lowered(quoted.split()[0]) not in ("who", "whom", "whose", "which", "that")
                 and not any(self.within(quoted, p) or self.within(p, quoted) for p in purposes)
                 and of_a_purpose * 2 < max(1, len(asking)))
        # phrases by which the request tells the assistant to ask or check with the shopper
        asks_me = r"\b(?:ask|check|confirm|consult)\b[^.?!]{0,24}\bme\b|\btell me (?:if|whether|when)\b|\blet me know\b|\bif that\b|\bjust say\b"
        of_the_pair = any(self.content_words(w) and self.content_words(w) <= self.content_words(quoted) for w in pair)
        # an explicit invitation to consult makes the bare use question go first
        invited = len(quoted.split()) >= 2 and self.plain_quotes(quoted) in self.plain_quotes(request) and bool(re.search(asks_me, self.plain_quotes(quoted)))
        if apart and len(purposes) < 2 and not re.search(asks_me, self.plain_quotes(quoted)) and not of_the_pair:
            # an instruction-like clause that is really a purpose becomes one, cut from its first article or -ing word
            words = quoted.split()
            start = next((i for i, w in enumerate(words) if lowered(w) in ("a", "an", "the", "my", "our") or (lowered(w).endswith("ing") and len(w) > 5)), None)
            if start is not None and len(words) - start >= 3:
                purposes = purposes + [" ".join(words[start:])]
                self.purposes = purposes
                invited = False
        if len(purposes) < 2:
            purposes = purposes + self.unread_purposes(request, purposes, pair)[: 2 - len(purposes)]
            self.purposes = purposes
        self.needs_expected = max(1, min(2, len(purposes)))
        self.queue_properties([w for w in plan.get("open_properties") or [] if isinstance(w, str)])
        self.first_thoughts = self.to_ask[:4]
        return invited

    def opening_question(self, request: str, pair: list[str], invited: bool) -> str:
        """The question of the first turn: which of a doubted pair matters more, or the bare use question when invited."""
        # each wish needs at least half its words in the request, one of them distinctive
        said = set(word_list(request))
        shouted = {x.lower() for x in re.findall(r"\b[A-Z][A-Z0-9]+\b", request)}
        wishes = [[x for x in word_list(w) if x not in ("the", "a", "an", "of", "as", "its", "it", "to", "be", "with")] for w in pair]
        spoken = all(words and sum(x in said for x in words) * 2 >= len(words)
                     and any(x in said and (len(x) >= 3 or x[0].isdigit() or x in shouted) for x in words) for words in wishes)
        if len(pair) == 2 and spoken and len(" ".join(pair).split()) <= 16 and not self.mistaken_pair(pair, self.purposes):
            # a doubted pair is asked as its own question; neither wish is required until answered
            wished = lowered(" ".join(pair))
            self.set_aside = [r for r in self.requirements if lowered(r["value"]) in wished]
            self.requirements = [r for r in self.requirements if lowered(r["value"]) not in wished]
            self.pair_fallback = "pair"
            if self.brand and set(word_list(self.brand)) <= set(word_list(wished)):
                self.brand = ""
            self.pair_wishes = list(pair)
            self.pair_question = f"Which one matters more to you, {pair[0]} or {pair[1]}?"
            return self.pair_question
        if invited and self.purposes:
            # must go out in the opening turn: once an item is carted, a question goes unheard
            self.plain_asked = True
            return PLAIN_QUESTION
        return ""

    def beside_a_purpose(self, request: str, requirement: dict, uses: list[str]) -> str:
        """Return the use phrase when a value appears only in a purpose clause, else an empty string."""
        words = [w for w in word_list(lowered(requirement["value"])) if len(w) >= 4]
        if not words or re.search(r"\d", requirement["value"]) or not uses:
            return ""
        named = {singular(w) for w in word_list(self.item) if len(w) >= 3}
        found = ""
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("\u2019", "'").split())):
            said = word_list(sentence)
            if not all(w in said for w in words):
                continue
            if (re.search(r"\d", sentence) or {singular(w) for w in said} & named
                    or not any(len(self.content_words(use) & self.content_words(sentence)) >= 2 for use in uses)):
                return ""
            for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*", sentence):
                if not all(w in word_list(clause) for w in words):
                    continue
                tokens = clause.strip(" .!").split()
                start = next((i for i, w in enumerate(tokens) if lowered(w).endswith("ing") and len(w) > 5), None)
                position = next((i for i, w in enumerate(tokens) if words[0] in lowered(w)), None)
                if start is None or position is None or start >= position:
                    return ""
                found = " ".join(tokens[start:])
        return found

    def unread_purposes(self, request: str, purposes: list[str], pair: list[str]) -> list[str]:
        """Find purposes the plan reader missed: linked clauses that state no requirement or limit."""
        known = [self.content_words(p) for p in purposes]
        taken = [self.content_words(r["value"]) for r in self.requirements] + [self.content_words(w) for w in pair]
        priority = self.content_words(self.priority)
        named = self.content_words(self.item) | self.content_words(self.category) | {singular(w) for w in word_list(self.item) if len(w) >= 3}
        out: list[str] = []
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("\u2019", "'").split())):
            lead = re.match(r"(?:since|because|as)\s+(?:i'm|i am|we're|we are)\s+([^,]{8,80}),", lowered(sentence))
            if lead and lowered(lead.group(1)).split()[0].endswith("ing"):
                # a fronted reason clause that opens with an -ing verb is itself a purpose
                found = lead.group(1).strip()
                words = self.content_words(found)
                if words and not words & named and not any(len(k & words) >= 2 for k in known) and not any(t and t <= words for t in taken):
                    out.append(found)
                    known.append(words)
            if re.search(r"\d", sentence) or sentence.rstrip().endswith("?"):
                continue
            for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*", sentence):
                said = self.content_words(clause)
                if (NOT_A_PROPERTY.search(lowered(clause)) or any(len(k & said) >= 2 or (k and k <= said) for k in known)
                        or any(t and t <= said for t in taken) or len(priority & said) >= 2
                        or re.search(r"\b(?:ask|check|confirm|justify|order|choose|pick|select|find)\b", lowered(clause))):
                    continue
                for link in re.finditer(r"\b(?:for|match(?:es|ing)?|follow(?:s|ing)?|correspond(?:s|ing)?|based on|goal is|purpose is|use is|meant|intended)\b", lowered(clause)):
                    words = clause[link.end():].strip(" .!").split()
                    start = next((i for i, w in enumerate(words) if lowered(w) in ("a", "an", "the", "my", "our")
                                  or (lowered(w).endswith("ing") and len(w) > 5)), None)
                    if start is None or len(words) - start < 3:
                        continue
                    found = " ".join(words[start:])
                    if self.content_words(found) & named:
                        continue
                    if not any(self.within(found, o) for o in out):
                        out.append(found)
                        known.append(self.content_words(found))
                    break
        if out:
            self.note(f"purposes the request gives besides: {out}")
        return out

    def queue_properties(self, names: list[str], first: bool = False, compared: bool = False) -> None:
        """Queue plain property names to ask about, skipping duplicates and settled or asked ones."""
        fresh: list[str] = []
        settled = [self.name_words(r["property"]) for r in self.requirements + self.set_aside]
        taken = [self.name_words(p) for p in self.asked + ([] if first else self.to_ask)]
        for name in names:
            raw = lowered(str(name).replace("_", " "))
            if re.search(r"[&/,+]|\b(?:and|or)\b", raw):
                continue            # a joined name would be heard as two questions
            text = " ".join(word_list(raw))
            words = self.name_words(text)
            if not words or len(text.split()) > 4 or NOT_A_PROPERTY.search(text) or "brand" in words:
                continue
            if any(len(self.content_words(text) & self.content_words(purpose)) >= 2 for purpose in self.purposes):
                continue
            if not compared and self.content_words(text) & self.content_words(self.priority):
                continue            # the priority's own quantity is rarely a hidden requirement
            if any(words == other for other in taken + [self.name_words(f) for f in fresh]):
                continue
            if any(words <= other or other <= words for other in settled if other):
                continue
            # names nested in one another are queued side by side; the shopper may know either
            beside = next((i for i, f in enumerate(fresh) if len(words) >= 2 and len(self.name_words(f)) >= 2
                           and (words < self.name_words(f) or self.name_words(f) < words)), None)
            if beside is None:
                fresh.append(text)
            else:
                fresh.insert(beside + 1, text)
        if first:
            kept = [p for p in self.to_ask if not any(self.name_words(p) == self.name_words(f) for f in fresh)]
            self.to_ask = fresh + kept
        else:
            self.to_ask += fresh

    def open_names(self) -> list[str]:
        known = self.asked + [r["property"] for r in self.requirements + self.set_aside]
        return [n for n in self.to_ask if not any(self.overlaps(n, other) or self.same_property(n, other) for other in known)]

    @staticmethod
    def property_core(name: str) -> list[str]:
        """Normalize a property name to singular words, minus trailing type/kind/family and tiny words."""
        words = [singular(w) for w in word_list(str(name).replace("_", " ").lower().replace("color", "colour")) if w not in ("the", "of")]
        while len(words) > 1 and (re.fullmatch(r"(?:type|kind|family)", words[-1]) or len(words[-1]) <= 2):
            words = words[:-1]
        return words

    @staticmethod
    def same_property(one: str, other: str) -> bool:
        """True when the shorter name is the tail of the longer, so both name one property."""
        short, longer = sorted((Errand.property_core(one), Errand.property_core(other)), key=len)
        return bool(short) and longer[len(longer) - len(short):] == short

    def next_property(self, plain: bool = False) -> str:
        """Take the next unasked property; with plain, prefer short names or a leading type."""
        open_names = self.open_names()
        short = [n for n in open_names if len(n.split()) <= 2 or n.split()[0] == "type"] if plain else []
        name = (short or open_names or [""])[0]
        self.to_ask = [n for n in self.to_ask if n in open_names and n != name]
        if name:
            self.asked.append(name)
        return name

    def next_question(self) -> str:
        """Return the next question text, naming exactly one property in the singular."""
        if self.reason_lists:
            first = self.plain_first()
            if first:
                self.current_names, self.current_ask, self.current_other = [], "", ""
                return first
            name = "" if self.pair_spent() else self.next_for_reason()
            if not name:
                closing = self.closing_question()
                if closing:
                    self.current_names, self.current_ask, self.current_other = [], "", ""
                    return closing
        else:
            name, self.current_reason = self.next_property(), None
        self.current_names = [name] if name else []
        self.property_asks += bool(name)
        self.current_ask, self.current_other = name, ""
        return ASK_ALONE.format(self.spoken(name)) if name else ""

    @staticmethod
    def spoken(name: str) -> str:
        """Return the property name with its last word singularized, for use in a question."""
        words = str(name).split()
        last = words[-1] if words else ""
        if last.endswith(("series", "species")):
            pass                    # same form for singular and plural
        elif len(last) > 4 and last.endswith("ies"):
            last = last[:-3] + "y"
        elif len(last) > 4 and last.endswith(("ches", "shes", "sses", "xes")):
            last = last[:-2]
        elif len(last) > 3 and last.endswith("s") and not last.endswith(("ss", "us", "is")):
            last = last[:-1]
        return " ".join(words[:-1] + [last])

    def go_over(self) -> bool:
        """Re-queue wide-asked properties for a two-at-a-time retry; True when any were queued."""
        again = [n for n in dict.fromkeys(self.asked_wide) if n in self.asked][: 2 * ASK_NARROW]
        if self.narrow or not again or self.needs_found:
            return False
        self.narrow = 1
        self.asked = [p for p in self.asked if p not in again]
        self.to_ask = again + [n for n in self.to_ask if n not in again]
        return True

    def purpose_of(self, line: str) -> int | None:
        """Pick the open purpose sharing the most words with the line, else the first open one."""
        open_ones = [i for i in range(min(2, len(self.purposes))) if i not in self.purposes_met]
        said = self.content_words(line)
        shared = {i: len(self.content_words(self.purposes[i]) & said) for i in open_ones}
        ranked = sorted(open_ones, key=lambda i: -shared[i])
        return ranked[0] if ranked else None

    def put(self, question: str) -> dict:
        """Build the message action that asks the shopper one question."""
        self.last_question = question
        self.pair_open = bool(self.pair_question) and question == self.pair_question
        self.questions_asked += 1
        self.awaiting_answer = True
        return act("message", content=question[:400])

    def listen(self) -> tuple[bool, bool]:
        """Read the shopper's reply; no reply counts as an empty answer to a pending question."""
        if self.awaiting_answer and not self.counter.heard:
            self.awaiting_answer = False
            self.answered("", 0, spoke_of_else=False)
        return self.hear()

    def wants_to_ask(self) -> bool:
        counter = self.counter
        if self.reason_lists:
            if not self.reasons_open() and not self.closing_due():
                return False
        elif self.needs_found and self.questions_asked >= self.first_found_at + ASK_AFTER_ONE:
            return False
        elif not self.needs_found and self.property_asks >= ASK_UNHEARD:
            return False            # many property questions with no find suggests nothing is hidden
        if self.narrow > ASK_NARROW:
            return False
        if self.pair_spent() and not (self.reason_lists and self.closing_due()):
            return False            # after a pair question little is usually hidden, so only the likeliest are asked
        if self.waited >= WAIT_TURNS and self.unbuyable():
            if self.plain_asked or not self.purposes:
                return False        # a request met only over the limit holds nothing back that a buy could use
            self.use_last = True    # but the listing named in its place must meet a need the use holds back
        return (self.needs_found < self.needs_expected and self.questions_asked < ASK_LIMIT + (CLOSING_ROOM if self.closing_due() else 0) and counter.has("message")
                and not counter.over and counter.turns_left() > ASK_TURNS and not self.late()
                and not counter.cart)

    def unbuyable(self) -> bool:
        """True when one of two wishes was picked, nothing held back has come out, and of the listings read none within the limit meets the request while one just over it does."""
        picked = [r for r in self.requirements if r.get("chosen")]
        if not self.pair_chosen or len(picked) != 1 or self.needs_found or self.moved_on or self.counter.cart or not self.can_abstain():
            return False
        kept = (dict(self.verdicts), self.judged_under)
        self.silent = True          # the check reads the pages as they stand and sends the reader nothing
        try:
            self.judge()
            return not any(self.fits(k) for k in self.verdicts) and bool(self.only_over())
        finally:
            self.silent = False
            self.verdicts, self.judged_under = kept     # the verdicts of the real judging are made later, with the reader's words

    def need_candidates(self) -> list[tuple[str, str]]:
        """List (property, evidence) candidates for a hidden requirement, from colour, measures and labels."""
        pages = list(self.counter.pages.values())[:60]
        out: list[tuple[str, str]] = []
        spreads: dict[str, float] = {}
        self.colour_candidate(pages, out, spreads)
        self.measure_candidates(pages, out, spreads)
        labels, carried = self.label_tally(pages)
        self.settle_needs(pages, labels, carried, spreads)
        for label in sorted(labels, key=lambda name: (-carried[name], name))[:40]:
            self.merge_label(out, label, labels[label], carried[label], len(pages))
        self.add_first_thoughts(out)
        return out

    def colour_candidate(self, pages: list[dict], out: list, spreads: dict) -> None:
        """Colour is a candidate when variant names carry colour words; its spread is how unevenly the hues fall."""
        names = [[w for v in page.get("variants") or [] for w in word_list(lowered(v.get("options")))] for page in pages]
        coloured = sum(1 for words in names if any(GLOSSARY.colours_of_word(w) for w in words))
        if not coloured:
            return
        out.append(("colour", f"colour words in the variant names of {coloured} of {len(pages)} listings"))
        hues = Tally(h for words in names for h in {h for w in words for h in GLOSSARY.colours_of_word(w)})
        if hues:
            spreads["colour"] = coloured / len(pages) * (1 - max(hues.values()) / sum(hues.values()))

    def page_figures(self, page: dict) -> tuple[dict, dict]:
        """A listing's figures by measure (as the vocabulary knows its units), and figures before unit-like words it does not know."""
        text = " / ".join([lowered(page.get("title"))] + [lowered(v.get("options")) for v in page.get("variants") or []])
        written: dict[str, set[str]] = {}
        unread: dict[str, str] = {}
        for m in re.finditer(r"(?<![\w.])\d+(?:\.\d+)?\s?([a-z]{1,10})\b", text):
            if re.match(r"\s?\d+(?:\.\d+)?(?![\w.])(?!\s?[a-z])", text[m.end():]):
                continue        # 'N in M' with a bare number after the word counts functions, not a measure
            quantity = GLOSSARY.unit_quantity.get(self.unit_spelled(m.group(1)))
            if quantity not in {None, "", "time", "other", "none"}:
                written.setdefault(quantity, set()).add("".join(m.group(0).split()))
            elif quantity is None and len(m.group(1)) >= 2:
                unread.setdefault(self.unit_word(m.group(1)), "".join(m.group(0).split()))
        return written, unread

    def measure_candidates(self, pages: list[dict], out: list, spreads: dict) -> None:
        """Measures quoted in titles and variant names, then unit-like words with no known measure, offered as written."""
        measured: dict[str, int] = {}
        amounts: dict[str, Tally] = {}
        loose: dict[str, Tally] = {}
        for page in pages:
            written, unread = self.page_figures(page)
            for word, figure in unread.items():
                loose.setdefault(word, Tally())[figure] += 1
            for name, figures in written.items():
                measured[name] = measured.get(name, 0) + 1
                amounts.setdefault(name, Tally()).update(figures)
        for name, count in sorted(measured.items(), key=lambda kv: (-kv[1], kv[0])):
            out.append((name, f"amounts in its units in the titles or variant names of {count} of {len(pages)} listings"))
            spreads[name] = count / len(pages) * (1 - max(amounts[name].values()) / sum(amounts[name].values()))
        for word, figures in sorted(loose.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
            count = sum(figures.values())
            if count >= 3 and 4 * count >= len(pages):
                shown = ", ".join(f for f, _ in sorted(figures.items(), key=lambda kv: (-kv[1], kv[0]))[:3])
                out.append((word, f"figures straight before the word '{word}' in the titles or variant names of {count} of {len(pages)} listings, as {shown}"))
                self.loose_units.add(word)

    def label_tally(self, pages: list[dict]) -> tuple[dict, dict]:
        """Fact labels with their values, and how many listings carry each; labels only other kinds of item carry are left out."""
        leaf_of = lambda page: lowered((page.get("category_path") or [""])[-1])     # noqa: E731
        leaves = Tally(leaf_of(page) for page in pages)
        # main category: the requested one if listings sit in it, else the most common leaf
        main = lowered(self.category) if lowered(self.category) in leaves else (max(leaves, key=lambda leaf: leaves[leaf]) if leaves else "")
        own = [p for p in pages if leaf_of(p) == main]
        own_labels = {str(label) for p in own for label in (p.get("facts") or {})}
        labels: dict[str, dict[str, int]] = {}
        for page in pages:
            for label, value in (page.get("facts") or {}).items():
                # labels found only on other kinds of item are skipped once five own-kind listings are read; materials stay
                elsewhere = len(own) >= 5 and str(label) not in own_labels and not re.search(r"mater|fabric", str(label), re.I)
                if SALE_LABELS.search(str(label)) or elsewhere:
                    continue
                seen = labels.setdefault(str(label), {})
                for entry in self.entries(value)[:4]:
                    seen[entry] = seen.get(entry, 0) + 1
        return labels, {label: sum(1 for p in pages if label in (p.get("facts") or {})) for label in labels}

    def settle_needs(self, pages: list[dict], labels: dict, carried: dict, spreads: dict) -> None:
        """Properties the request already fixes, and how widely each candidate's values spread over the listings."""
        stated = [r for r in self.requirements + self.set_aside if r.get("stated")]
        self.need_settled = {" ".join(word_list(label.replace("_", " "))) for label, seen in labels.items()
                             if any(self.entry_is(entry, r, label) for entry in seen for r in stated)}
        for r in stated:
            for unit in re.findall(r"\d\s*([a-z]+)", lowered(r["value"])):
                quantity = GLOSSARY.unit_quantity.get(self.unit_spelled(unit))
                if quantity:
                    self.need_settled.add(quantity)
        self.need_spread = {" ".join(word_list(label.replace("_", " "))): carried[label] / len(pages) * (1 - max(seen.values()) / sum(seen.values()))
                            for label, seen in labels.items() if seen}
        # colour and measures use the same spread score so everything orders together
        for name, value in spreads.items():
            self.need_spread[name] = max(value, self.need_spread.get(name, -1.0))

    def merge_label(self, out: list, label: str, seen: dict, carried: int, shown: int) -> None:
        """A label becomes a candidate; a label for an already listed property merges its values into that entry."""
        name = " ".join(word_list(label.replace("_", " ")))
        top = ", ".join(v[:24] for v, _ in sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))[:5])
        evidence = f"store fact '{name}' on {carried} of {shown} listings, {len(seen)} different values: {top}"
        plain = self.name_words(name) - {"family", "the"}
        twin = next((i for i, (other, _) in enumerate(out) if plain and self.name_words(other) - {"family", "the"} == plain), None)
        if twin is None:
            out.append((name, evidence))
            return
        out[twin] = (out[twin][0], out[twin][1] + "; also " + evidence)
        self.need_spread[out[twin][0]] = max(self.need_spread.get(out[twin][0], -1.0), self.need_spread.get(name, -1.0))

    def add_first_thoughts(self, out: list) -> None:
        """Properties guessed from the request are candidates even if no listing shows them."""
        for name in self.first_thoughts:
            # a stray label (shown on few listings) that only adds words to the guess is not the guessed property itself
            if not any(self.overlaps(name, other) and not (self.name_words(name) < self.name_words(other) and self.shown_share(evidence) < 0.25)
                       for other, evidence in out):
                out.append((name, "named from the request alone; no listing shows it"))

    @staticmethod
    def shown_share(evidence: str) -> float:
        """Fraction of read listings an evidence line says show the attribute; 1.0 when it names no count."""
        found = re.search(r"(\d+) of (\d+) listings", evidence)
        return int(found.group(1)) / max(1, int(found.group(2))) if found else 1.0

    def rank_needs(self) -> None:
        """Ask the reader once which shown properties each stated reason's hidden need concerns."""
        if self.needs_ranked or not self.counter.pages:
            return
        self.needs_ranked = True
        self.learn_words()
        candidates = self.need_candidates()
        if not candidates:
            return
        pages = [p for p in self.counter.pages.values() if self.in_category(p)] or list(self.counter.pages.values())
        leaves: dict[str, int] = {}
        for page in pages:
            leaf = str((page.get("category_path") or [""])[-1])
            leaves[leaf] = leaves.get(leaf, 0) + 1
        shelf = max(leaves, key=lambda leaf: leaves[leaf]) if leaves else (self.category or self.item)
        listing = "\n".join(f"{i}: {name} - {evidence}" for i, (name, evidence) in enumerate(candidates))
        if self.priority and not self.priced_priority():
            self.priority_unit()
        order_note = f"THE QUANTITY THE OPTIONS ARE RANKED BY (never a pick): {self.priority}\n\n" if self.priority and not self.priced_priority() else ""
        power_ranked = bool(order_note) and self.ranked_power()
        if power_ranked:
            order_note = (f"THE QUANTITY THE OPTIONS ARE RANKED BY: {self.priority}\n"
                          "This quantity is electric power, the single exception to the rule that the ranking measure is left out: a reason that "
                          "makes power important (heavy or non-stop use, heating or cooling to be done, little electricity to spare) still holds back "
                          "one exact wattage, so for such a reason pick the power candidate first. For any other reason it is never picked.\n\n")
        text = (f"REQUEST:\n{self.counter.request}\n\nSTORE CATEGORY: {shelf}\n\n{order_note}"
                f"CANDIDATE ATTRIBUTES (number: name - what the listings show):\n{listing}")
        answer = self.reader.fill(NEED_RANK_GUIDE, text, NEED_RANK_TOOL, 900, think=True, rooms=max(1, min(2, len(self.purposes)))) or {}
        lists: list[list[str]] = []
        said: list[str] = []
        plains: list[bool] = []
        picked: set[int] = set()
        for reason in answer.get("reasons") or [] if isinstance(answer.get("reasons"), list) else []:
            names: list[str] = []
            shares: list[float | None] = []
            measures: list[str] = []
            guesses: list[bool] = []
            unlisted = False
            spent_amount = False
            for pick in (reason.get("candidates") or []) if isinstance(reason, dict) else []:
                if isinstance(pick, dict) and isinstance(pick.get("id"), int) and 0 <= pick["id"] < len(candidates):
                    picked.add(pick["id"])
                    name = self.askable(str(pick.get("ask_as") or "").strip() or candidates[pick["id"]][0])
                    if candidates[pick["id"]][0] in self.loose_units and candidates[pick["id"]][0] in word_list(name):
                        continue        # a unit word with no known measure is never asked by its own name
                    # a property the request already fixes (a count in the stated amount) is no hidden need
                    # ranked by power, a reason's first pick may be the power itself (heavy use hides one wattage)
                    if name and (not self.ranks_options(name) or (power_ranked and not names)) and candidates[pick["id"]][0] not in self.need_settled and not any(self.overlaps(name, n) for n in names):
                        names.append(name)
                        shares.append(self.stated_share(candidates[pick["id"]][1]))
                        measures.append(candidates[pick["id"]][0])
                        guesses.append(candidates[pick["id"]][1].startswith("named from the request alone"))
                    elif not names and candidates[pick["id"]][0] in self.held_amounts():
                        spent_amount = True     # the first pick is how much of the item, in a measure already fixed or ranked
                elif isinstance(pick, dict) and pick.get("id") == -1 and not unlisted:
                    # an attribute no listing shows, which the rules point at for this reason
                    name = self.askable(str(pick.get("ask_as") or "").strip())
                    if name and not any(self.overlaps(name, n) for n in names):
                        names.append(name)
                        shares.append(None)
                        measures.append("")
                        guesses.append(False)
                        unlisted = True
            if spent_amount:
                # the reason hides how much of the item one purchase holds, and the request fixes or ranks by the measure the
                # reader picked: the amount is held back in a measure the request leaves open
                other = self.open_amount(candidates)
                if other and not any(self.overlaps(other, n) for n in names):
                    names.insert(0, other)
                    shares.insert(0, None)
                    measures.insert(0, "")
                    guesses.insert(0, False)
            if not (power_ranked and names and self.ranks_options(names[0])):
                self.share_swap(names, shares, measures, self.item_amounts())
            names = self.shown_first(names, guesses)
            if isinstance(reason, dict) and reason.get("about_looks") is True:
                # a reason about taste hides the colour, or the material once the colour is fixed (pack rows r14-r17: 169 / 187, 15 / 16)
                fixed = any(self.kind(r) == "colour" for r in self.requirements)
                look = self.askable("material" if fixed else "colour")
                if look and not (fixed and any("material" in lowered(r["property"]) for r in self.requirements)):
                    names = [look] + [n for n in names if not self.overlaps(look, n)]
            if names:
                lists.append(names[:4])
                said.append(str(reason.get("reason") or ""))
                # a reason about looks points to the colour (or the material), whatever the other flag says
                plains.append(isinstance(reason, dict) and reason.get("points_to_attribute") is False and reason.get("about_looks") is not True)
        # leftover candidates after the picks: unspent request-named ones first, then widest spread
        spent = [candidates[i][0] in self.need_settled or self.within(candidates[i][0], self.priority) for i in range(len(candidates))]
        ahead = [i for i in range(len(candidates)) if i not in picked and not spent[i] and candidates[i][1].startswith("named from the request alone")][:2 if picked else 0]
        rest = sorted((i for i in range(len(candidates)) if i not in picked),
                      key=lambda i: (spent[i], i not in ahead, -self.need_spread.get(candidates[i][0], -1.0), i))
        tail = [name for name in (self.askable(candidates[i][0]) for i in rest if candidates[i][0] not in self.loose_units) if name and not self.ranks_options(name)]
        if not lists and tail and self.purposes:
            # no usable pick: each purpose still gets a list, filled from the leftovers
            lists = [[] for _ in self.purposes[:2]]
            said = [str(p) for p in self.purposes[:2]]
            plains = [False] * len(lists)
        if self.purposes and len(lists) > len(self.purposes):
            # reasons sharing no word with any purpose are not hidden needs, so drop them
            kept = [i for i, text in enumerate(said) if any(self.content_words(text) & self.content_words(p) for p in self.purposes)]
            if kept and len(kept) < len(lists):
                lists, said, plains = [lists[i] for i in kept], [said[i] for i in kept], [plains[i] for i in kept]
        if self.purposes and len(lists) > len(self.purposes):
            # one purpose split into several reasons is merged back into one list
            owners = [max(range(len(self.purposes)), key=lambda j: len(self.content_words(text) & self.content_words(self.purposes[j]))) for text in said]
            merged_lists, merged_said, merged_plain = [], [], []
            for j in sorted(set(owners)):
                members = [i for i, o in enumerate(owners) if o == j]
                names: list[str] = []
                for i in members:
                    names += [n for n in lists[i] if not any(self.overlaps(n, k) for k in names)]
                merged_lists.append(names)
                merged_said.append(self.purposes[j] if len(members) > 1 else said[members[0]])
                merged_plain.append(any(plains[i] for i in members))
            lists, said, plains = merged_lists, merged_said, merged_plain
        own = self.priority_pick(candidates)
        for names in lists:
            if own and not any(self.overlaps(own, k) for k in names):
                names.append(own)           # asked after the picks: the held-back requirement may concern the very quantity the options are ranked by
            for n in tail:
                if not any(self.overlaps(n, k) for k in names):
                    names.append(n)
        self.note(f"rank: {[names[:4] for names in lists]}")
        if isinstance(answer.get("reasons"), list) and not answer["reasons"] and not self.purposes:
            self.needs_expected = 0
        if lists:
            self.reason_lists = lists[:2]
            self.reason_said = said[:2]
            self.reason_plain = plains[:2]
            self.reason_asks = [0] * len(self.reason_lists)
            self.needs_expected = len(self.reason_lists)
            for met in sorted(self.purposes_met):
                # a purpose the use question already answered marks its closest reason as met
                if met < len(self.purposes):
                    shared = [len(self.content_words(self.purposes[met]) & self.content_words(text)) for text in said[:2]]
                    self.reasons_met.add(max(range(len(shared)), key=lambda i: shared[i]))

    @staticmethod
    def share_swap(names: list[str], shares: list[float | None], measures: list[str], amounts: set[str]) -> None:
        """Of a reason's first two measurable picks, when both are amounts of the item, the one more listings give a figure for
        goes first. A pick of another measure (power, voltage) is named outright by the reason, so it stays where it is."""
        spots = [i for i, share in enumerate(shares) if share is not None]
        if (len(spots) >= 2 and measures[spots[0]] in amounts and measures[spots[1]] in amounts
                and shares[spots[1]] >= SWAP_MIN and shares[spots[1]] >= SWAP_RATIO * shares[spots[0]]):
            names[spots[0]], names[spots[1]] = names[spots[1]], names[spots[0]]

    @staticmethod
    def item_amounts() -> set[str]:
        """The measures that say how much of the item there is: length, weight, volume, and the piece unit's quantity."""
        counted = GLOSSARY.unit_quantity.get(GLOSSARY.unit_named("piece"), "")
        return ({q for q in SIZED_QUANTITIES if q != "time"} | {counted}) - {""}

    def how_much(self) -> list[tuple[str, str]]:
        """The measures of how much of the item one purchase holds, each with the name it is asked by."""
        counted = GLOSSARY.unit_quantity.get(GLOSSARY.unit_named("piece"), "")
        return [("weight", "weight"), ("volume", "volume")] + ([(counted, "piece count")] if counted else [])

    def amount_spent(self, measure: str, asked: str) -> bool:
        """True when the request fixes this measure (a stated amount in its units, a requirement naming it) or ranks by it."""
        return measure in self.need_settled or not self.askable(asked) or self.ranks_options(asked) or self.ranks_options(measure)

    def held_amounts(self) -> set[str]:
        """The how-much measures the request already fixes or ranks by."""
        return {measure for measure, asked in self.how_much() if self.amount_spent(measure, asked)}

    def open_amount(self, candidates: list[tuple[str, str]]) -> str:
        """The how-much measure the request leaves open; of several, the one more listings quote (none when none do)."""
        left = [(measure, asked) for measure, asked in self.how_much() if not self.amount_spent(measure, asked)]
        if len(left) == 1:
            return left[0][1]
        quoted = [(max((self.stated_share(e) or 0.0 for n, e in candidates if n == measure), default=0.0), asked) for measure, asked in left]
        quoted = sorted((q for q in quoted if q[0] > 0), reverse=True)
        return quoted[0][1] if quoted and (len(quoted) == 1 or quoted[0][0] > quoted[1][0]) else ""

    @staticmethod
    def shown_first(names: list[str], guesses: list[bool]) -> list[str]:
        """Put picks that only the request names behind the first picks that the listings show."""
        out: list[str] = []
        held: list[str] = []
        shown = 0
        for name, guess in zip(names, guesses):
            if guess and shown < SHOWN_FIRST:
                held.append(name)
                continue
            out.append(name)
            shown += not guess
            if shown >= SHOWN_FIRST:
                out, held = out + held, []
        return out + held

    def ranks_options(self, name: str) -> bool:
        """True when the name is the quantity the shopper ranks the options by, which cannot also be a held-back requirement."""
        if not self.priority or self.priced_priority():
            return False
        measure = GLOSSARY.unit_quantity.get(self.unit_spelled(self.counted_unit()), "")
        said = self.content_words(self.priority)
        if self.sized_priority():
            # what the quantity is taken of ('length of the piece') is the thing measured, not the quantity, so a piece count stays a candidate
            measured = re.split(r"\s(?:of|in|per|for)\s", lowered(self.figure_quantity), maxsplit=1)[1:]
            said -= self.content_words(measured[0]) if measured else set()
        return bool(self.content_words(name) & (said | {measure} - {""}))

    def ranked_power(self) -> bool:
        """True when the options are ranked by electric power: the priority's unit measures power."""
        if not self.priority or self.priced_priority():
            return False
        return GLOSSARY.unit_quantity.get(self.unit_spelled(self.counted_unit()), "") == "power"

    def priority_pick(self, candidates: list[tuple[str, str]]) -> str:
        """The first candidate that names the quantity the options are ranked by, worded for a question; empty when none can be asked."""
        return next((self.askable(name) for name, _ in candidates if self.ranks_options(name) and self.askable(name)), "")

    @staticmethod
    def stated_share(evidence: str) -> float | None:
        """Fraction of read listings stating a figure, for amount candidates; None for the rest."""
        found = re.match(r"amounts in its units in the titles or variant names of (\d+) of (\d+)", evidence)
        return int(found.group(1)) / max(1, int(found.group(2))) if found else None

    def askable(self, name: str) -> str:
        """The property worded for a question, or an empty string when it cannot be asked alone."""
        raw = lowered(name.replace("_", " "))
        if re.search(r"[&/,+]|\b(?:and|or)\b", raw):
            return ""
        text = " ".join(word_list(raw))
        words = self.name_words(text)
        if not words or len(text.split()) > 4 or NOT_A_PROPERTY.search(text) or "brand" in words:
            return ""
        settled = [self.name_words(r["property"]) for r in self.requirements + self.set_aside]
        if any(words <= self.name_words(wish) for wish in self.pair_wishes):
            return ""  # a pick between the two wishes already settled this
        return "" if any(words <= other or other <= words for other in settled if other) else text

    def next_for_reason(self) -> str:
        """Next unasked property, with open reasons taking turns; empty when none is left."""
        count = len(self.reason_lists)
        for _ in range(count):
            index = self.reason_turn % count
            self.reason_turn += 1
            if index in self.reasons_met or not self.reason_room(index):
                continue
            # (a dry reason has room only for its colour, asked once)
            names = [self.colour_once[index]] if index in self.plain_dry and index in self.colour_once else self.reason_lists[index]
            for name in names:
                if self.askable(name) and not self.asked_already(name):
                    self.reason_asks[index] += 1
                    self.current_reason = index
                    self.asked.append(name)
                    return name
        return ""

    def closing_words(self, index: int) -> str:
        text = self.reason_said[index].strip() if index < len(self.reason_said) else ""
        return text or (self.purposes[index] if index < len(self.purposes) else "")

    def closing_reasons(self) -> list[int]:
        """Reasons the closing question may target, widened when the need count still falls short."""
        out = [i for i in range(len(self.reason_lists)) if i not in self.reasons_met and i not in self.plain_dry]
        if self.closing_dry and self.needs_found < self.needs_expected:
            out += [i for i in range(len(self.reason_lists)) if i in self.reasons_met and i not in self.plain_dry]
        return out

    def closing_due(self) -> bool:
        out = self.closing_reasons()
        return CLOSING_QUESTIONS and bool(out) and (not self.plain_asked or any(i not in self.reason_asked and self.closing_words(i) for i in out))

    def owner_of(self, line: str, asked: int) -> int:
        """Reason that a revealed requirement belongs to, judged by word overlap with the shopper's line."""
        said = self.content_words(line)
        shared = {i: len(self.content_words(self.closing_words(i)) & said) for i in range(len(self.reason_lists)) if i == asked or i not in self.reasons_met}
        best = max(shared, key=lambda i: (shared[i], i == asked), default=asked)
        return best if shared.get(best, 0) > shared.get(asked, 0) else asked

    def pair_spent(self) -> bool:
        """True once a chosen pair has drawn nothing and its allowance of property questions is used."""
        return self.pair_chosen and not self.needs_found and self.property_asks - self.pair_at >= ASK_AFTER_PAIR

    def put_back(self, index: int) -> str:
        """Question that hands one reason back to the shopper, as a phrase after "for" or, failing that, quoting nothing."""
        self.reason_asked.add(index)
        self.current_reason = self.closing_index = index
        said = self.closing_words(index)
        tries = [said] + [p for p in self.purposes if self.content_words(p) & self.content_words(said)]
        phrase = next((p for p in (self.use_phrase(t) for t in tries) if p), "")
        return REASON_QUESTION.format(self.item, phrase) if phrase else REASON_PLAIN.format(self.item)

    @staticmethod
    def use_phrase(text: str) -> str:
        """The reason written so that it can follow "for": its first sentence, minus the words leading into a use, in the
        shopper's own casing. Empty when what remains is a clause (with a finite verb of its own), a sentence or a verb."""
        text = " ".join(str(text or "").replace("\u2019", "'").split()).strip(" .!?;,")
        text = re.split(r"(?<=[.!?;])\s+", text)[0].strip(" .!?;,")
        if ":" in text and len(text.split(":")[0].split()) <= 3:
            text = text.split(":", 1)[1].strip()
        for _ in range(5):
            before = text
            for lead in USE_LEAD_INS:
                text = re.sub(rf"^{lead}", "", text, flags=re.I)
            if text == before:
                break
        low = text.lower()
        if not 2 <= len(low.split()) <= 14 or re.search(r"[.!?;:\"]", low) or not re.match(USE_PHRASE_START, low):
            return ""
        finite = re.search(USE_FINITE, low)
        if finite and not re.search(USE_RELATIVE, low[:finite.start()]):
            return ""
        return text if re.match(r"I\b", text) else text[:1].lower() + text[1:]

    def plain_first(self) -> str:
        """Question for reasons that name no property or got stuck: the reason itself, then the use."""
        for index in range(len(self.reason_lists)):
            plain = index < len(self.reason_plain) and self.reason_plain[index]
            stuck = CLOSING_QUESTIONS and index < len(self.reason_asks) and self.reason_asks[index] >= CLOSE_AFTER
            if index in self.reasons_met or index in self.plain_dry or not (plain or stuck):
                continue
            if USE_FIRST and not self.plain_asked:
                self.plain_asked = True
                self.current_reason = index
                return PLAIN_QUESTION
            if index not in self.reason_asked:
                if self.closing_words(index) and (plain or self.reason_asks[index] >= REASON_AFTER):
                    return self.put_back(index)
            elif self.closing_dry and not self.plain_asked:
                self.plain_asked = True
                self.current_reason = index
                return PLAIN_QUESTION
        return ""

    def closing_question(self) -> str:
        if not self.closing_due():
            return ""
        out = self.closing_reasons()
        if USE_FIRST and not self.plain_asked:
            self.plain_asked = True
            self.current_reason = out[0]
            return PLAIN_QUESTION
        for index in out:
            if index not in self.reason_asked and self.closing_words(index):
                return self.put_back(index)
        if self.plain_asked:
            return ""
        self.plain_asked = True
        self.current_reason = out[0]
        return PLAIN_QUESTION

    def same_purpose(self, index: int) -> set[int]:
        def owner(i: int) -> int | None:
            words = self.content_words(self.reason_said[i]) if i < len(self.reason_said) else set()
            shared = [len(words & self.content_words(p)) for p in self.purposes]
            return max(range(len(shared)), key=lambda j: shared[j]) if shared and max(shared) else None
        mine = owner(index)
        return {i for i in range(len(self.reason_lists)) if i == index or (mine is not None and owner(i) == mine)}

    def colour_after_dry(self, index: int) -> str:
        """Colour, asked once, for a reason whose plain use question brought nothing: among the properties a settled purpose
        keeps back, colour is by far the most frequent (13 of 31 such hidden needs over the open races), so it is asked
        once before the reason counts as met - when it is one of the reason's candidates, has not been asked yet, and the
        request does not already fix a colour."""
        if index >= len(self.reason_lists) or self.counter.cart:
            return ""
        if any(re.search(r"colou?r", lowered(r.get("property") or "")) for r in self.requirements):
            return ""
        for name in self.reason_lists[index]:
            if re.search(r"\bcolou?rs?\b", lowered(name)) and self.askable(name) and not self.asked_already(name):
                return name
        return ""

    def reason_room(self, index: int) -> bool:
        """Whether the reason may still be asked about, under its cap or the free-question floor."""
        if index in self.plain_dry and self.reason_asks[index] >= PLAIN_DRY_ASKS:
            look = self.colour_once.get(index)
            if look and self.askable(look) and not self.asked_already(look):
                return True             # the colour, once (colour_after_dry)
            self.reasons_met.add(index)  # a silent use question means the reason hides nothing
            return False
        return self.reason_asks[index] < ASK_PER_REASON or self.questions_asked >= max(1, self.needs_expected, len(self.purposes)) + FLOOR_QUESTIONS

    def reasons_open(self) -> bool:
        return any(i not in self.reasons_met and self.reason_room(i)
                   and any(self.askable(n) and not self.asked_already(n) for n in names)
                   for i, names in enumerate(self.reason_lists))

    def asked_already(self, name: str) -> bool:
        return any(self.overlaps(name, p) or self.same_property(name, p) for p in self.asked)

    @staticmethod
    def overlaps(one: str, other: str) -> bool:
        """Two names for one property: every word of one appears in the other."""
        first, second = Errand.name_words(one), Errand.name_words(other)
        return bool(first and second) and (first <= second or second <= first)

    def shelf_properties(self) -> str:
        """Prompt text on the shelf: sample fitting listings, fact labels with values, amount units."""
        counter = self.counter
        pages = [p for p in counter.pages.values() if self.in_category(p)] or list(counter.pages.values())
        fitting = [k for k in self.verdicts if self.fits_words(k) and self.affordable(k)]
        shown, titles = [], set()
        for key in fitting + [k for k in self.verdicts if k not in fitting and (self.verdicts[k] or {}).get("kind_ok")]:
            title = lowered((counter.pages.get(key[0]) or {}).get("title"))
            if (title, self.variant_of(key).get("options")) in titles or len(shown) >= 12:
                continue
            if len(shown) >= 4 and key not in fitting:
                break
            titles.add((title, self.variant_of(key).get("options")))
            shown.append(key)
        labels: dict[str, dict[str, int]] = {}
        for page in pages:
            for label, value in (page.get("facts") or {}).items():
                seen = labels.setdefault(str(label), {})
                for entry in self.entries(value)[:4]:
                    seen[entry] = seen.get(entry, 0) + 1
        lines = []
        ranked = sorted(labels.items(), key=lambda kv: (-(len(kv[1]) > 1), -sum(kv[1].values()), kv[0]))
        for label, values in ranked[:ASK_SHELF]:
            top = sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
            lines.append(f"- {label} ({sum(values.values())} listings): " + ", ".join(v[:24] for v, _ in top))
        cards = "\n".join(self.card(i, key) for i, key in enumerate(shown, start=1)) or "(none read yet)"
        units = "\n".join(f"- {unit} ({count} listings, {figures} different figures)" for unit, count, figures in self.shelf_units()) or "(none)"
        return (f"Listings that meet what is known so far:\n{cards}\n\n"
                f"Fact labels on the {len(pages)} listings of this kind read:\n" + ("\n".join(lines) or "(none)")
                + f"\n\nAmounts the names and options of these listings state, by unit:\n{units}")

    def shelf_units(self) -> list[tuple[str, int, int]]:
        """Units in which listing names state amounts, with listing and figure counts, minus known ones."""
        counter = self.counter
        pages = [p for p in counter.pages.values() if self.in_category(p)] or list(counter.pages.values())
        known = {self.unit_word(m.group(2)) for r in self.requirements + self.set_aside for form in self.forms(r)
                 for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        seen: dict[str, tuple[set[int], set[float]]] = {}
        for index, page in enumerate(pages):
            text = " / ".join([lowered(page.get("title"))] + [lowered(v.get("options")) for v in page.get("variants") or []])
            for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", text):
                unit = self.unit_word(m.group(2))
                listings, figures = seen.setdefault(unit, (set(), set()))
                listings.add(index)
                figures.add(float(m.group(1)))
        rows = [(unit, len(listings), len(figures)) for unit, (listings, figures) in seen.items()
                if unit not in known and len(listings) >= 3 and len(figures) >= 2]
        return sorted(rows, key=lambda row: (-row[1], row[0]))[:8]

    @staticmethod
    def unit_word(word: str) -> str:
        """A unit as one singular word; three-letter plurals like pcs lose their s."""
        return word[:-1] if len(word) == 3 and word.endswith("s") else singular(word)

    @staticmethod
    def unit_spelled(word: str) -> str:
        word = lowered(word).strip()
        return GLOSSARY.unit_named(word)

    def read_shelf(self) -> None:
        """Have the reader pick what to ask about, given the request and how the listings differ."""
        if self.shelf_reads >= 4 or not self.counter.pages or (self.shelf_reads and len(self.open_names()) >= ASK_WIDE):
            return
        self.shelf_reads += 1
        self.judge()
        asked = "\n".join(f"- {question} -> {result}" for question, result in self.asked_log) or "(nothing yet)"
        still = "\n".join(f"- {name}" for name in self.to_ask) or "(none)"
        text = (f"{self.state_text()}\nPurposes named in the request: {'; '.join(self.purposes) or '(none)'}\n\n"
                f"Already asked:\n{asked}\n\nThought of before the listings were read, not asked yet:\n{still}\n\n{self.shelf_properties()}")
        answer = self.reader.fill(ASK_GUIDE, text, ASK_TOOL, 300) or {}
        names = answer.get("properties")
        names = re.split(r"[\n;,]+", names) if isinstance(names, str) else (names or [])
        shown = {unit for unit, _, _ in self.shelf_units()}
        measures: list[str] = []
        for entry in answer.get("measures") or [] if isinstance(answer.get("measures"), list) else []:
            unit, _, measure = str(entry).partition(":")
            measure = " ".join(word_list(measure))
            unit = self.unit_word((re.findall(r"[a-z]+", lowered(unit)) or [""])[0])
            if unit in shown and measure and measure != "none" and measure.split()[0] != "how" and len(measure.split()) <= 3:
                self.measure_units.setdefault(measure, set()).add(unit)
                if measure not in measures:
                    measures.append(measure)
        self.note(f"ask about: {names} measures: {measures}")
        if measures or [n for n in names if isinstance(n, str) and n.strip()]:
            # the reader's order replaces the earlier guesses
            first = [n for n in self.to_ask if n in self.first_thoughts]
            listed = [n for n in names if isinstance(n, str)]
            mixed: list[str] = []
            for index in range(max(len(listed), 3)):
                mixed += measures[index: index + 1] if index < 3 else []
                mixed += listed[index: index + 1]
            self.to_ask = []
            self.queue_properties(mixed[:4])
            self.queue_properties(first)
            self.queue_properties(mixed[4:] + measures[3:])
            # the quantity the priority compares goes last, flagged as compared
            self.queue_properties(measures, compared=True)

    def find_out(self) -> None:
        """Ask one property per turn, each question sharing its turn with reading or searching."""
        counter = self.counter
        opening = True
        while self.wants_to_ask():
            if counter.pages:
                self.rank_needs()
                if not self.reason_lists:
                    self.read_shelf()
            holding = False
            if not counter.pages and counter.rows and self.held_back < 2:
                # hold the question until some listing is read
                self.held_back += 1
                question = ""
            elif self.waited < WAIT_TURNS and self.unbuyable():
                # the picked wish is met only over the limit: more listings are read first, a fit within it brings the questions back
                self.waited += 1
                question, holding = "", True
            elif self.use_last and not self.plain_asked:
                # the last question: the bare use, for a need the nearest listing must also meet
                self.plain_asked = True
                self.current_names, self.current_ask, self.current_other = [], "", ""
                self.current_reason = next((i for i in range(len(self.reason_lists)) if i not in self.reasons_met), None)
                question = PLAIN_QUESTION
            else:
                question = self.next_question()
                if not question and counter.pages and not self.reason_lists and self.shelf_reads < 4:
                    self.read_shelf()
                    question = self.next_question()
                if not question and counter.pages and not self.reason_lists and self.go_over():
                    question = self.next_question()
            if not question and not holding:
                if counter.pages or not counter.rows:
                    break
                question = ""
            work: list[dict] = []
            room = counter.group_size - (1 if question else 0)
            if opening:
                work = self.to_open(room * OPEN_BATCH)[:room]
            if not work:
                work = self.shelf_filters(room // 2)
                work += self.next_searches(room - len(work))
                if not work:
                    work = self.to_open(room * OPEN_BATCH)[:room]
            opening = not opening
            if not question and not work:
                break
            calls = ([self.put(question)] if question else []) + work
            counter.send(calls)
            self.listen()

    @staticmethod
    def content_words(text: str) -> set[str]:
        return {singular(w) for w in word_list(text) if len(w) >= 4} - {"that", "what", "with", "this", "from", "have", "them", "they", "their"}

    def grounded_priority(self, priority: Any, source: str) -> str:
        """Keep a priority only when the shopper's own text backs it; price priorities need every word."""
        text = " ".join(str(priority or "").split())
        words, have = self.content_words(text), self.content_words(source)
        if not words:
            return ""
        if re.search(r"\b(cheap|price|cost|expensive|afford)", lowered(text)):
            return text if words <= have else ""
        return text if words & have else ""

    def mentions(self, line: str, requirement: dict) -> bool:
        said = stems(line) | self.name_words(line)
        named = self.name_words(requirement["property"])
        if named and named <= said:
            return True
        if self.kind(requirement) == "amount":
            # a line quoting this figure beside another amount of the measure counts as speaking of it
            same, others = self.amounts(line, requirement)
            if (same or others) and self.says_value(line, requirement["value"]):
                return True
        return any(set(form.split()) <= said for form in self.forms(requirement) if form)

    @staticmethod
    def plain_quotes(text: Any) -> str:
        return lowered(text).replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')

    def within(self, inner: str, outer: str) -> bool:
        words = self.content_words(inner)
        return bool(words) and words <= self.content_words(outer)

    def is_wish(self, value: str) -> bool:
        """True when the value's words fit inside one of the two doubted wishes."""
        words = {singular(w) for w in word_list(value)}
        return bool(words) and any(words <= {singular(w) for w in word_list(wish)} for wish in self.pair_wishes)

    def mistaken_pair(self, pair: list[str], purposes: list[str]) -> bool:
        """True when a pair entry is really a purpose, the priority or the item rather than a wish."""
        said = [self.content_words(p) for p in purposes]
        priority = self.content_words(self.priority)
        named = self.content_words(self.item) | self.content_words(self.category)
        if all(self.content_words(w) and self.content_words(w) <= named for w in pair):
            return True  # two names of the one item are not a real pair
        return any(any(self.content_words(w) & s for s in said) or len(self.content_words(w) & priority) >= 2 for w in pair)

    def real_pair(self, pair: list[str]) -> list[str]:
        """The two wishes of a doubted pair, dropping purchase terms and splitting one joined member."""
        named = [self.content_words(self.item), self.content_words(self.category)]
        kept = [w for w in pair if not NOT_A_PROPERTY.search(lowered(w)) and not (self.content_words(w) and self.content_words(w) in named)]
        if len(kept) == len(pair):
            return pair
        if len(kept) != 1:
            return []
        parts = [part.strip() for part in re.split(r"\s+(?:and|&)\s+|\s*,\s*", kept[0]) if part.strip()]
        values = [self.content_words(r["value"]) for r in self.requirements]
        holders = [next((i for i, v in enumerate(values) if v and v <= self.content_words(part)), None) for part in parts]
        return parts if len(parts) == 2 and None not in holders and holders[0] != holders[1] else []

    @staticmethod
    def requirement(raw: dict) -> dict:
        def texts(name: str) -> list[str]:
            return [str(w).strip() for w in raw.get(name) or [] if str(w).strip()][:6] if isinstance(raw.get(name), list) else []
        value = re.sub(r"(\d)\s*(?:\"|\u201d|\u2033|'')", r"\1 inch", str(raw.get("value") or "").strip())  # inch marks become the word inch
        value = THOUSANDS.sub("", value)       # 120,000 mAh is one figure
        name = lowered(raw.get("property"))
        if re.fullmatch(r"\d+(?:\.\d+)?", value) and re.fullmatch(r"[a-z]{1,3}", name.strip()):
            value = f"{value} {name.strip()}"  # a bare number under a short unit-like name takes that name as its unit
        filed = not re.search(r"\d", value) and not re.search(r"colou?r|material", name)
        written = texts("written")
        written += [form for form in Errand.turned(value) if closed_up(form) not in {closed_up(w) for w in written}]
        return {"filed": filed, "property": str(raw.get("property") or "").strip(), "value": value,
                "written": written, "alike": texts("alike")}

    @staticmethod
    def turned(value: str) -> list[str]:
        """Restate an amount only in compatible units learned during this purchase."""
        found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+)", lowered(value).strip())
        if not found:
            return []
        number = float(found.group(1))
        unit = GLOSSARY.unit_named(found.group(2))
        forms = []
        for other, ratio in GLOSSARY.listing_units(unit).items():
            if other == unit or ratio <= 0:
                continue
            amount = number / ratio
            if 1 <= amount <= 1000 and abs(amount * 100 - round(amount * 100)) < 1e-6:
                forms.append(f"{amount:g}{other}")
        return forms

    def state_text(self) -> str:
        lines = [f"Request: {self.counter.request}", f"Item: {self.item}",
                 "Requirements: " + ("; ".join(f"{r['property']} = {r['value']}" for r in self.requirements) or "(none)"),
                 f"Budget: {self.budget if self.budget is not None else 'none'}"]
        if self.changed_at:
            lines.insert(1, "The shopper has changed some of this since: where the request and the lines below differ, only the "
                            "requirements and the budget below hold now.")
        if self.priority:
            lines.append(f"Priority between fitting items: {self.priority}")
        return "\n".join(lines)

    @staticmethod
    def readable(text: str) -> bool:
        """False for the fragment of a malformed list ('["type"', a lone quote) that a truncated reader answer leaves behind."""
        return bool(re.search(r"[a-z0-9]", text)) and text[0] not in '[{"'

    def add_queries(self, queries: list, first: bool = False) -> None:
        fresh = []
        for query in queries:
            text = lowered(" ".join(str(query or "").split())[:QUERY_LENGTH])
            if text and self.readable(text) and text not in self.sent and self.read_as(text) not in self.sent_as and text not in fresh and (first or text not in self.queries):
                fresh.append(text)
        # when going first, entries already queued move up along with the fresh ones
        self.queries = fresh + [q for q in self.queries if q not in fresh] if first else self.queries + fresh

    @staticmethod
    def read_as(query: str) -> tuple[str, ...]:
        """Key under which the store treats a search alike: singular words, sorted, split on operators."""
        return tuple(sorted(singular(w) for w in re.split(r"[\s+\-&|!(){}\[\]^\"~*?:\\/,;]+", lowered(query)) if w))

    def values(self) -> list[str]:
        """Search words for each required value, closed up and without repeating the property name."""
        out = []
        for requirement in self.requirements:
            named = self.name_words(requirement["property"])
            value = requirement["value"]
            if re.search(r"\d", value) and len(closed_up(value).split()) > 1:
                # prefer a one-word written form with the same figures, the way listings spell it
                figures = re.findall(r"\d+(?:\.\d+)?", value)
                value = next((w for w in requirement.get("written") or [] if len(closed_up(w).split()) == 1
                              and re.findall(r"\d+(?:\.\d+)?", w) == figures), value)
            words = word_list(closed_up(value))
            if re.search(r"\d[.,]\d", value):
                # a decimal figure stays glued to its unit as a single word
                words = [w.strip(".,;:()") for w in closed_up(value).split() if w.strip(".,;:()")]
            kept = [w for w in words if singular(w) not in named]
            if kept and not re.search(r"\d", " ".join(kept)) and all(len(w) <= 3 for w in kept):
                kept = []  # short leftovers alone carry no meaning
            out.append(" ".join(kept or words))
        return out

    def store_spellings(self, requirement: dict) -> list[str]:
        """Other ways listings may write the value: converted units or other colour words."""
        self.learn_words()
        found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+)", lowered(requirement["value"]).strip())
        if found:
            number, unit = float(found.group(1)), self.unit_spelled(found.group(2))
            scale = GLOSSARY.listing_units(unit)
            out = []
            for other, size in scale.items():
                figure = number / size
                if other != unit and 0.1 <= figure < 1000 and abs(figure * 10 - round(figure * 10)) < 1e-6:
                    out.append(f"{figure:g}" + (" " if len(other) > 3 else "") + other)
            return out
        family = self.colour_family(requirement) if self.kind(requirement) == "colour" else ""
        own = set(word_list(lowered(requirement["value"])))
        return [word for word in GLOSSARY.words_for_colour(family) if word not in own] if family and family != "multicolor" else []

    @staticmethod
    def spelled_amount(requirement: dict) -> list[str]:
        found = re.fullmatch(r"(\d+(?:\.\d+)?)[\s-]*([a-z]+)", lowered(requirement["value"]).strip())
        if not found:
            return []
        unit = GLOSSARY.unit_named(found.group(2))
        names = sorted({singular(name): name for name, known in GLOSSARY.unit_by_spelling.items()
                        if known == unit and len(name) >= 3 and re.fullmatch(r"[a-z]+", name) and singular(name) != singular(found.group(2))}.values(), key=len)
        return [f"{found.group(1)} {name}" for name in names[:2]]

    def item_words(self) -> list[str]:
        return [w for w in word_list(self.category or self.item) if len(w) >= 3 and w not in ("and", "the", "for", "with", "other")]

    def value_queries(self) -> list[str]:
        values, item = self.values(), self.category or self.item
        label = self.store_label()
        if label and values and lowered(label) != lowered(item):
            self.add_queries([f"{' '.join(values)} {label}", f"{values[-1]} {label}"])
        if not values or not item:
            return [item] if item else []
        every, newest = " ".join(values), values[-1]
        head = (self.item_words() or [""])[-1]
        out = [f"{every} {item}", f"{newest} {item}", f"{values[0]} {item}"]
        # a category joining several kinds is also searched under each kind alone
        out[1:1] = self.kind_queries(every, item, r"[&,]|\band\b", 3)
        # short forms: values with the item's last word, values alone, and respelled values
        out[1:1] = self.short_queries(values, every, head)
        out[1:1] = self.kind_queries(every, item, r"&|/|,|\band\b", None)
        out += self.amount_queries(item, head) + self.spelled_queries(values, head)
        out += [f"{every} {w}" for w in self.item_words()[:3]]
        if len(values) >= 2:
            out.append(every)
        out += [f"{newest} {w}" for w in self.item_words()[:2]]
        self.newest_forms(out, values, item)
        # the store reads 2.19inch and 2.19 inch as different words and titles write a decimal figure either way: the apart forms follow the rest
        apart = [self.figures_apart(text) for text in out]
        out += list(dict.fromkeys(form for form, text in zip(apart, list(out)) if form != text and form not in out))[:APART_LIMIT]
        return out

    @staticmethod
    def kind_queries(every: str, item: str, pattern: str, limit: int | None) -> list[str]:
        """The values with each kind a category joins (Jugs & Pitchers), when it joins more than one."""
        kinds = [kind for kind in (" ".join(word_list(piece)) for piece in re.split(pattern, item)) if kind]
        return [f"{every} {kind}" for kind in kinds[:limit]] if len(kinds) > 1 else []

    def short_queries(self, values: list[str], every: str, head: str) -> list[str]:
        short = [f"{every} {head}".strip()] + ([every] if len(every.split()) >= 2 else [])
        for requirement in self.requirements:
            for other in self.store_spellings(requirement)[:3]:
                turned = " ".join(other if r is requirement else v for r, v in zip(self.requirements, values))
                short += [f"{turned} {head}".strip()] + ([turned] if len(turned.split()) >= 2 else [])
        return short

    def amount_queries(self, item: str, head: str) -> list[str]:
        """The values with an amount written in another unit or wording."""
        found = []
        for requirement in self.requirements:
            for other in self.amount_spellings(requirement)[:3]:
                if closed_up(other) == closed_up(requirement["value"]):
                    continue
                turned = " ".join(closed_up(other if r is requirement else r["value"]) for r in self.requirements)
                found.append(f"{turned} {item}")
                if head and len(item.split()) > 1 and re.search(r"\d", other) and other in self.turned(requirement["value"]):
                    found.append(f"{turned} {head}")
        return found

    def spelled_queries(self, values: list[str], head: str) -> list[str]:
        found = []
        for requirement in self.requirements:
            for other in self.spelled_amount(requirement):
                turned = " ".join(other if r is requirement else v for r, v in zip(self.requirements, values))
                found += [f"{turned} {head}".strip(), turned] if len(turned.split()) > 2 else [f"{turned} {head}".strip()]
        return found

    def newest_forms(self, out: list[str], values: list[str], item: str) -> None:
        """The newest value whole, with its last word toggled between singular and plural, and its synonyms."""
        newest, earlier = values[-1], " ".join(values[:-1])
        last = self.requirements[-1]
        whole = " ".join(word_list(closed_up(last["value"])))
        if whole and not re.search(r"\d", whole):
            head, _, tail = whole.rpartition(" ")
            turned = tail[:-1] if tail.endswith("s") and len(tail) > 3 else tail + "s"
            forms = ([whole] if whole != newest else []) + [f"{head} {turned}".strip()]
            out[3:3] = [" ".join(f"{earlier} {form} {item}".split()) for form in forms]
        # synonyms for the newest value, for listings that use neither the shopper's word
        for other in (last.get("alike") or [])[:2]:
            if closed_up(other) == closed_up(last["value"]):
                continue
            out.append(" ".join(f"{earlier} {closed_up(other)} {item}".split()))
            plain_word = (self.item_words() or [""])[-1]
            if plain_word and len(item.split()) > 1:
                out.insert(3, " ".join(f"{earlier} {closed_up(other)} {plain_word}".split()))

    @staticmethod
    def figures_apart(text: str) -> str:
        """The search with each decimal figure set apart from its unit (2.19inch -> 2.19 inch)."""
        return re.sub(r"(?<![\w.])(\d+\.\d+)([a-z]{1,4})(?![\w])", r"\1 \2", text)

    def shelf_queries(self, count: int) -> list[str]:
        """Searches pairing frequent title words of this category with the required values."""
        pages = [p for p in self.counter.pages.values() if self.in_category(p)]
        titles = [self.counter.rows[k].get("title") for k in self.counter.shelf if k in self.counter.rows] + [p.get("title") for p in pages]
        if len(titles) < 3 or not self.requirements:
            return []
        title_words = [set(word_list(title)) for title in titles]
        values = self.shelf_values(title_words, [set(word_list(v.get("options"))) for p in pages for v in p.get("variants") or []])
        known = set(self.item_words()) | {w for v in self.values() + values for w in word_list(closed_up(v))}
        # titles already stating a just-told value are left out of the word counts, unless most titles state it
        told = [r for r in self.requirements if lowered(r["value"]) in {lowered(v) for v in self.told_now}]
        others = [words for title, words in zip(titles, title_words) if not any(self.says(title, r) for r in told)]
        counted = others if told and len(others) >= 3 and 2 * len(others) > len(titles) else title_words
        counts: dict[str, int] = {}
        for words in counted:
            for word in words:
                if len(word) >= 4 and not word.isdigit() and word not in known:
                    counts[word] = counts.get(word, 0) + 1
        common = [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 2]
        # the words of facts that list several entries (what a listing suits, holds or is for, its styles) are words its
        # title may not carry, and a search finds them all the same: every other word is taken from those
        listed: dict[str, int] = {}
        for page in pages:
            for value in (page.get("facts") or {}).values():
                entries = self.entries(value)
                if len(entries) >= 2:
                    for word in {w for entry in entries for w in entry.split()}:
                        if len(word) >= 4 and not word.isdigit() and word not in known and word not in counts:
                            listed[word] = listed.get(word, 0) + 1
        extra = [w for w, n in sorted(listed.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 2]
        common = [w for index in range(max(len(common), len(extra))) for w in common[index: index + 1] + extra[index: index + 1]]
        # the most frequent words not searched yet: the list is sorted again as pages come in, so a position in it is no
        # record of what was searched
        chosen = [w for w in common if w not in self.shelf_words_done][:count]
        self.shelf_words_done.update(chosen)
        self.shelf_words_used += len(chosen)
        every = " ".join(values)
        # head word: the item word the most titles on this shelf carry
        kinds = [{singular(w) for w in words} for words in title_words]
        head = max(reversed(self.item_words()), key=lambda w: sum(singular(w) in k for k in kinds), default="")
        out = [f"{w} {every}" for w in chosen] + [f"{w} {every} {head}".strip() for w in chosen]
        apart = re.sub(r"(\d)([a-z])", r"\1 \2", every)
        if apart != every:
            # also try the amount with a space between figure and unit
            out[1:1] = [f"{w} {apart}" for w in chosen[:3]]
        return out

    def shelf_values(self, titles: list[set[str]], options: list[set[str]]) -> list[str]:
        """Required values worded as this shelf's variants most often name them."""
        def used(phrase: str, texts: list[set[str]]) -> int:
            return sum(set(word_list(phrase)) <= words for words in texts)
        out = []
        for requirement, value in zip(self.requirements, self.values()):
            spellings = self.store_spellings(requirement) if self.kind(requirement) == "colour" else []
            best = max(spellings, key=lambda word: used(word, options), default="")
            swap = best and used(best, options) > max(used(value, options), used(best, titles))
            out.append(best if swap else value)
        return out

    def twin_queries(self) -> list[str]:
        """Search built from an off-shelf listing that states every value and may be the same article."""
        every = " ".join(self.values())
        if every in self.twinned or not any(self.in_category(p) for p in self.counter.pages.values()):
            return []
        self.twinned.add(every)
        given = set(word_list(closed_up(every)))
        kind = {singular(w) for w in self.item_words()}
        for product_id, page in self.counter.pages.items():
            title = page.get("title")
            if self.in_category(page) or not kind <= {singular(w) for w in word_list(title)}:
                continue
            keys = [(product_id, str(v.get("sku"))) for v in page.get("variants") or []]
            if any(self.affordable(key) and all(self.plain(key, r) >= 2 for r in self.requirements) for key in keys):
                return [lowered(" ".join([every] + [w for w in word_list(title) if w not in given][:10]))[:QUERY_LENGTH]]
        return []

    def kin_titles(self) -> list[str]:
        return list(dict.fromkeys(lowered((self.counter.pages.get(k[0]) or {}).get("title")) for k in self.verdicts if self.fits_words(k)))

    def kin_pending(self) -> bool:
        return len(self.kin_done) < 4 and any(title not in self.kin_done for title in self.kin_titles())

    def kin_queries(self) -> list[str]:
        """Searches pairing the values with titles of fitting listings, to reach their other variants."""
        every = " ".join(self.values())
        out = []
        for key in [k for k in self.verdicts if self.fits_words(k)]:
            page = self.counter.pages.get(key[0]) or {}
            title = lowered(page.get("title"))
            if title in self.kin_done or len(self.kin_done) >= 4:
                continue
            self.kin_done.add(title)
            words = word_list(title)
            if len(words) < 2:
                continue
            out += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {self.item} {' '.join(words[:3])}"]
            if len(words) > 10:
                out.append(f"{every} {' '.join(words)}")
            options = " ".join(word_list(self.variant_of(key).get("options")))
            if options:
                out.append(f"{options} {' '.join(words[:10])}")
            brand = lowered(page.get("brand"))
            if brand:
                out.append(f"{every} {brand} {self.item}")
            out.append(f"{every} {' '.join(words[:2])}")
            elsewhere = {w for row in self.counter.rows.values() if lowered(row.get("title")) != title for w in word_list(row.get("title"))}
            own = sorted((w for w in dict.fromkeys(words) if len(w) >= 5 and not w[0].isdigit() and w not in elsewhere), key=len, reverse=True)
            if own:
                out.append(own[0])  # a title word no other listing carries points straight at this article
        return out

    def maker_filters(self) -> None:
        """Queue a filter on the shelf and brand of a near-fitting listing to reach its sibling listings."""
        if not self.counter.has("filter") or self.budget is None:
            return
        price = lambda k: (self.counter.stock.get(k) or {}).get("price") or 0.0
        fitting = self.ranked()
        seeds = fitting + sorted((k for k in self.verdicts if self.fits_words(k)), key=price)
        if not fitting:
            # A sibling can carry the missing option even when no current listing fits.
            # Probe makers of observed near-matches before giving up on the shelf.
            seeds += [k for k in self.near_misses()
                      if (self.verdicts[k].get("kind_ok") and self.requirements
                          and sum(bool(v) for v in (self.verdicts[k].get("met") or [])[:len(self.requirements)])
                          >= max(1, len(self.requirements) - 1))]
        shelved = any(self.in_category(p) for p in self.counter.pages.values())
        for key in dict.fromkeys(seeds):
            if len(self.maker_shelves) >= MAKER_LIMIT:
                return
            page = self.counter.pages.get(key[0]) or {}
            brand = str(page.get("brand") or "").strip()
            label = str((page.get("category_path") or [""])[-1] or "").strip()
            tag = f"{lowered(label)}|{lowered(brand)}|{self.budget}"
            if not brand or not label or tag in self.maker_shelves:
                continue
            if shelved and not self.in_category(page) or self.brand and not set(word_list(self.brand)) <= set(word_list(brand)):
                continue
            self.maker_shelves.add(tag)
            self.pending_filters.append(act("filter", category=label, brand=brand, max_price=self.budget, in_stock=True, k=10))

    def variant_queries(self, wide: bool = False, fresh_only: bool = False) -> list[str]:
        """Searches pairing a listing's title with the wanted value, to reach a variant not shown."""
        out = []
        stated = lambda item: -sum(max(self.plain(item[0], r), 0) for r in self.requirements) if self.requirements else 0
        # right after a change, listings that state the just-told values go first: the rest may sit on their siblings
        told = {lowered(v) for v in self.told_now}
        fresh = [r for r in self.requirements if lowered(r["value"]) in told]
        meets_new = lambda key: bool(fresh) and all(self.plain(key, r) >= 1 for r in fresh)
        for key, verdict in sorted(self.verdicts.items(), key=lambda item: (not meets_new(item[0]), stated(item))):
            if len(self.probed) >= (PROBE_LIMIT if wide else 4) or len(out) >= 8:
                break
            if not verdict.get("kind_ok") or verdict.get("by") != "words" or not self.requirements:
                continue
            if fresh_only and not meets_new(key):
                continue        # only a listing that already states the new value is worth its siblings
            levels = [self.plain(key, r) for r in self.requirements]
            # an unmet colour or amount may sit on a sibling variant; other unmet values rule it out unless wide
            off = [r for r, level in zip(self.requirements, levels) if level < 1 and self.kind(r) in ("colour", "amount")]
            unmet_other = any(level < 1 and self.kind(r) not in ("colour", "amount") for r, level in zip(self.requirements, levels))
            if not off or (unmet_other and not wide):
                continue
            title = lowered((self.counter.pages.get(key[0]) or {}).get("title"))
            if not title or title in self.probed:
                continue
            self.probed.add(title)
            # the whole title, not its first 10 words: it matches every listing of that title, the head only some
            words = " ".join(word_list(title))
            for requirement in off:
                spelled = self.store_spellings(requirement)[:1] if self.kind(requirement) == "colour" else []
                for word in dict.fromkeys([closed_up(requirement["value"])] + spelled + list(requirement.get("alike") or [])[: 2 - len(spelled)]):
                    out.append(f"{word} {words}")
        return out

    def sibling_queries(self, count: int) -> list[str]:
        """While nothing fits, pair the values with titles of seen listings to reach other variants."""
        every = " ".join(self.values())
        if not every.strip():
            return []
        wanted = set(word_list(closed_up(every)))

        # values the shopper withdrew still count toward a title's score
        before = {w for old in self.took_back.values() for w in word_list(closed_up(old))}

        def holds(text: str) -> int:
            return len(wanted & set(word_list(text))) + len(before & set(word_list(text)))
        read = [p for p in self.counter.pages.values() if self.in_category(p)]
        read.sort(key=lambda p: -holds(" ".join([str(p.get("title") or "")] + [str(v.get("options") or "") for v in p.get("variants") or []])))
        shown = [row for key, row in self.counter.rows.items() if key[0] not in self.counter.pages]
        shown.sort(key=lambda row: -holds(str(row.get("title") or "")))
        titles = [p.get("title") for p in read] + [row.get("title") for row in shown]
        if before:
            scored = [(holds(" ".join([str(p.get("title") or "")] + [str(v.get("options") or "") for v in p.get("variants") or []])), p.get("title")) for p in read]
            scored += [(holds(str(row.get("title") or "")), row.get("title")) for row in shown]
            titles = [title for _, title in sorted(scored, key=lambda item: -item[0])]
        out = []
        for title in titles:
            if len(out) >= count or len(self.sibling_done) >= SIBLING_LIMIT:
                break
            head = " ".join(word_list(lowered(title))[:10])
            # titles already used by the kin and variant searches are skipped
            if not head or head in self.sibling_done or lowered(title) in self.kin_done or lowered(title) in self.probed:
                continue
            self.sibling_done.add(head)
            clue = ""
            if any(r.get("stated") and re.search(r"\d", r["value"]) for r in self.requirements):
                known = set(word_list(every)) | set(self.item_words())
                clue = next((w for w in word_list(head)[1:] if re.fullmatch(r"[a-z]{4,24}", w)
                             and w not in known and not GLOSSARY.colours_of_word(w)), "")
            # A seller's leading title words need not name the product elsewhere.
            # This observed word is a search clue, never a requirement or verdict.
            query = lowered(" ".join(f"{every} {clue or head}".split())[:QUERY_LENGTH])
            self.sibling_sent.add(query)
            out.append(query)
        return out

    def leave_one_queries(self) -> list[str]:
        """Queries made of the required values with each one omitted in turn."""
        values = [v for v in self.values() if v]
        key = " ".join(values)
        if len(values) < 2 or key in self.left_out:
            return []
        self.left_out.add(key)
        head = (self.item_words() or [""])[-1]
        out = [f"{' '.join(v for j, v in enumerate(values) if j != i)} {head}".strip() for i in range(len(values))]
        if len(values) >= 3:
            out += [" ".join(v for j, v in enumerate(values) if j != i) for i in range(len(values))]
        return out

    def family_queries(self, count: int) -> list[str]:
        """Searches by the bare title of listings already read, to surface their sibling variants."""
        read = [p for p in self.counter.pages.values() if self.in_category(p)]
        out = []
        for page in read:
            if len(out) >= count or len(self.family_done) >= FAMILY_LIMIT:
                break
            head = " ".join(word_list(lowered(page.get("title")))[:8])
            if len(head.split()) < 3 or head in self.family_done:
                continue
            self.family_done.add(head)
            out.append(head)
        return out

    def label_guesses(self) -> list[str]:
        """Likely store category names built from the item words, in singular and plural forms."""
        base = self.category or self.item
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
        named = self.named_shelf()
        if named:
            return named
        if self.counter.shelf:
            return next(iter(self.counter.shelf.values()))
        wanted = {label_key(self.category), label_key(self.item)} - {""}
        for page in self.counter.pages.values():
            for label in page.get("category_path") or []:
                if label_key(label) in wanted:
                    return str(label)
        return ""

    def shelf_filters(self, count: int = 4) -> list[dict]:
        """Category filters at several fractions of the budget, each exposing other listings."""
        label = self.store_label()
        if not label or not self.counter.has("filter") or self.budget is None:
            return []
        out = []
        for share in (0.7, 0.45, 0.25, 0.12, 0.85, 0.55, 0.35, 0.18, 0.08, 0.04):
            tag = f"filter|{lowered(label)}|{share}"
            if tag not in self.sent and len(out) < count and len(self.sent) < self.search_room:
                self.sent.add(tag)
                out.append(act("filter", category=label, max_price=round(self.budget * share, 2), in_stock=True, k=10))
        return out

    def queue_filters(self) -> None:
        """Queue category and brand filters under the current budget for the next searches."""
        brand = next((r["value"] for r in self.requirements if "brand" in lowered(r["property"])), None)
        label = self.store_label()
        for category in ([label] if label else self.label_guesses()[:2]):
            self.pending_filters.append(act("filter", category=category, brand=brand, max_price=self.budget, in_stock=True, k=10))
        if brand:
            self.pending_filters.append(act("filter", brand=brand, max_price=self.budget, in_stock=True, k=10))

    def next_searches(self, room: int) -> list[dict]:
        out = self.pending_filters[:room] if self.counter.has("filter") else []
        self.pending_filters = self.pending_filters[len(out):] if out else []
        while self.queries and len(out) < room and len(self.sent) < self.search_room:
            query = self.queries.pop(0)
            if query in self.sent or self.read_as(query) in self.sent_as:
                continue
            self.sent.add(query)
            self.sent_as.add(self.read_as(query))
            out.append(act("search", query=query, k=10, in_stock=True))
        return out

    @staticmethod
    def listed_fields(answer: dict | None) -> dict:
        """Normalize a reader answer so that adds, drops and queries are always lists."""
        answer = dict(answer or {})
        for name in ("adds", "drops", "queries"):
            if isinstance(answer.get(name), str):
                try:
                    answer[name] = json.loads(answer[name])
                except ValueError:
                    # truncated or unclosed list: keep the entries that are complete
                    fixed = Reader._closed('{"v": ' + answer[name] + "}")
                    answer[name] = fixed.get("v") if fixed and isinstance(fixed.get("v"), list) else []
            if not isinstance(answer.get(name), list):
                answer[name] = []
        return answer

    def hear(self) -> tuple[bool, bool]:
        """Process queued shopper lines; returns (something changed, a reply is expected)."""
        changed = asks = False
        while self.counter.heard:
            text = self.counter.heard.pop(0)
            pieces = [piece.strip() for piece in text.split("\n") if piece.strip()]
            if len(pieces) > 1:
                # a multi-line message is handled line by line, in order
                self.counter.heard[:0] = pieces
                continue
            st = HeardLine(text, self.requirements, self.budget, changed)
            st.reading = self.read_line(text)
            st.answering, self.awaiting_answer = self.awaiting_answer, False
            self.drop_withdrawn(st)
            self.take_adds(st)
            self.take_limit(st)
            changed = st.changed
            asks = self.wrap_up_line(st) or asks
        return changed, asks

    def read_line(self, text: str) -> dict:
        """What the reader takes from one shopper line, read twice when the first reading gives no usable value."""
        prompt = f"{self.state_text()}\n\n"
        if self.awaiting_answer and self.last_question:
            prompt += f"The assistant had just asked: {self.last_question}\n"
        prompt += f"The shopper's new line:\n{text}"
        if self.awaiting_answer and self.restates_budget(text):
            # a bare repeat of the known limit carries nothing to read
            reading = self.listed_fields(None)
            if text != self.shelf_said:
                self.shelf_said, self.shelf_cache = text, (-1, "")
            return reading
        reading = self.own_value(self.listed_fields(self.reader.fill(HEAR_GUIDE, prompt, HEAR_TOOL, 1500)), text)
        swap = re.search(r"\binstead of\b([^,.;!?]*)", lowered(text))
        found = [a for a in reading.get("adds") or [] if isinstance(a, dict)]
        if len(self.real_adds(reading, text, swap)) < len(found) or (self.awaiting_answer and not found):
            # nothing usable came out of the first reading: read the line once more
            again = self.own_value(self.listed_fields(self.reader.fill(HEAR_GUIDE, prompt + HEAR_RECHECK, HEAR_TOOL, 1500, second=True)), text)
            if self.real_adds(again, text, swap):
                reading = again
        if any(isinstance(a, dict) and re.fullmatch(SAID_NEEDED, lowered(a.get("value"))) for a in reading.get("adds") or []):
            # the value came out as the "needed" word: the last word of the property label is the real value
            reading["adds"] = [self.needed_mended(a, text) for a in reading["adds"]]
        if reading.get("adds") and not self.real_adds(reading, text, swap) and self.awaiting_answer:
            self.value_from_phrase(reading, text)
        if reading.get("adds"):
            reading["adds"] = self.real_adds(reading, text, swap)
        return reading

    def real_adds(self, reading: dict, text: str, swap: Any) -> list[dict]:
        """The added requirements that are real values: not labels, not the item, not values being given up."""
        return [a for a in reading.get("adds") or [] if self.real_add(a, text, swap)]

    def real_add(self, add: Any, text: str, swap: Any) -> bool:
        if not isinstance(add, dict):
            return False
        value = lowered(add.get("value"))
        if re.fullmatch(SAID_NEEDED, value):
            return False
        asked = {w for n in self.asked[-4:] for w in self.name_words(n)}
        # a property label or the whole item name read as the value (one word of a longer item name is fine)
        if self.awaiting_answer and value and (self.name_words(value) <= asked or self.name_words(value) == self.name_words(self.item)):
            return False
        if value and self.name_words(value) == self.name_words(str(add.get("property") or "")) and not NOT_A_PROPERTY.search(value):
            return False
        # the value after "instead of" is the one given up
        if swap and value and value in swap.group(1) and value not in lowered(text)[:swap.start(1)] + " " + lowered(text)[swap.end(1):]:
            return False
        return not self.names_itself(add)

    def needed_mended(self, add: Any, text: str) -> Any:
        """An add whose value is the 'needed' word takes the last word of its property label as the value."""
        words = str(add.get("property") or "").split() if isinstance(add, dict) else []
        if words and re.fullmatch(SAID_NEEDED, lowered(add.get("value"))) and len(words) >= 2 and self.says_value(text, words[-1]):
            return dict(add, property=" ".join(words[:-1]), value=words[-1])
        return add

    def value_from_phrase(self, reading: dict, text: str) -> None:
        """Still only labels: a "the X is required" phrase gives the value, X less the item and the asked names."""
        phrase = re.search(r"\bthe ([a-z0-9 \-]+?) (?:is|are) (?:required|needed|necessary|essential|a must)\b", lowered(text))
        if not phrase:
            return
        known = self.name_words(self.item) | {w for n in self.asked[-4:] for w in self.name_words(n)}
        left = [w for w in word_list(phrase.group(1)) if singular(w) not in known and w not in ("of", "a", "an")]
        asked_for = next((n for n in reversed(self.asked[-4:]) if self.name_words(n) & self.name_words(phrase.group(1))), "")
        if left and len(left) <= 3 and asked_for:
            reading["adds"] = [{"property": asked_for, "value": " ".join(left)}]

    def gives_up(self, st: HeardLine, requirement: dict) -> bool:
        return self.says_value(st.text, requirement["value"]) or st.changes

    def backed(self, st: HeardLine, add: dict) -> bool:
        """True when the line itself backs the add (take_adds skips the others), so the value it replaces really goes."""
        back = next((now for now, before in self.took_back.items() if lowered(before) == lowered(add.get("value"))), None)
        return self.says_value(st.text, str(add.get("value") or "")) and (back is None or self.says_value(st.text, back))

    def unspoken(self, st: HeardLine, requirement: dict) -> bool:
        """True when the line only answers our question and speaks neither of the requirement's property nor of its value."""
        return (st.answering and not self.pair_open and not re.search(CHANGE_WORDS, lowered(st.text))
                and not (self.mentions(st.text, requirement) or self.says_value(st.text, requirement["value"])))

    def reader_replaced(self, st: HeardLine, requirement: dict) -> bool:
        value = lowered(requirement["value"]).strip()
        return not self.unspoken(st, requirement) and any(value == said or (len(said) >= 3 and (said in value or value in said)) for said in st.explicit)

    def survives_drop(self, st: HeardLine, requirement: dict, name: str, again: set) -> bool:
        """A requirement survives a drop when the line never speaks of it, or when an answer gives its value under another property."""
        if lowered(requirement["property"]) != lowered(name):
            return True
        if not (self.reader_replaced(st, requirement) or (self.mentions(st.text, requirement) and self.gives_up(st, requirement))):
            return True
        return st.answering and lowered(requirement["value"]) in again

    def drop_withdrawn(self, st: HeardLine) -> None:
        """The requirements the line gives up or replaces leave the list; a swapped amount gets the line's own figure."""
        reading = st.reading
        st.nothing = st.answering and not any(reading.get(k) for k in ("adds", "drops", "budget", "priority", "about_change"))
        if st.nothing and len(self.current_names) == 2:
            reading["asks"] = False       # two properties were asked together; the follow-up questions answer this
        if reading.get("about_change") is True:
            # a figure in a reaction to the market change is a price, not a budget
            reading["budget"] = 0
        st.changes = not st.answering and bool(re.search(CHANGE_WORDS, lowered(st.text)))
        st.explicit = {lowered(a.get("replaces")).strip() for a in st.adds() if isinstance(a, dict) and str(a.get("replaces") or "").strip() and self.backed(st, a)}
        named = list(reading.get("drops") or [])
        named += [r["property"] for r in self.requirements if self.reader_replaced(st, r) and lowered(r["property"]) not in {lowered(d) for d in named}]
        for name in named:
            again = {lowered(a.get("value")) for a in st.adds() if isinstance(a, dict) and lowered(a.get("property")) != lowered(name)}
            kept = [r for r in self.requirements if self.survives_drop(st, r, name, again)]
            st.changed = st.changed or len(kept) != len(self.requirements)
            st.replaced += len(self.requirements) - len(kept)
            st.withdrawn += [r for r in self.requirements if r not in kept]
            self.requirements = kept
        added = [lowered(a.get("value")) for a in st.adds() if isinstance(a, dict) and str(a.get("value") or "").strip()
                 and not NOT_A_PROPERTY.search(lowered(f"{a.get('property')} {a.get('value')}"))]
        if reading.get("drops") and added and not st.withdrawn:
            self.drop_by_value(st, added)
        if st.withdrawn and not added:
            self.amount_swapped(st)

    def drop_by_value(self, st: HeardLine, added: list[str]) -> None:
        """The drop used a name no requirement has: the one whose value the line states and does not keep goes."""
        stated = stems(st.text)
        gone = [r for r in self.requirements if lowered(r["value"]) not in added and stems(r["value"]) - {"a", "an", "the"}
                and stems(r["value"]) - {"a", "an", "the"} <= stated and self.says_value(st.text, r["value"])
                and not re.search(r"\bstill\b[^.!?]*" + re.escape(lowered(r["value"])), lowered(st.text))]
        if len(gone) == 1:
            self.requirements = [r for r in self.requirements if r is not gone[0]]
            st.withdrawn += gone
            st.replaced += 1
            st.changed = True

    def amount_swapped(self, st: HeardLine) -> None:
        """An amount was withdrawn and nothing replaced it: a different amount in the same unit is the new one."""
        for old in st.withdrawn:
            was = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+)", lowered(old["value"]).strip())
            if not was:
                continue
            others = [m for m in re.finditer(r"(?<![a-z0-9.,])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", lowered(st.text))
                      if self.same_unit(self.unit_word(m.group(2)), self.unit_word(was.group(2))) and float(m.group(1)) != float(was.group(1))]
            if len({float(m.group(1)) for m in others}) == 1:
                st.reading["adds"] = list(st.adds()) + [{"property": old["property"], "value": f"{others[0].group(1)} {was.group(2)}"}]
                self.note(f"the line's own new amount for {old['property']!r}: {others[0].group(1)} {was.group(2)}")

    def twin_elsewhere(self, new: dict, text: str) -> bool:
        """The same value under another property name is not new, unless the line names only this property."""
        twin = next((r for r in self.requirements if lowered(r["value"]) == lowered(new["value"])), None)
        if twin is None:
            return False
        said = stems(text) | self.name_words(text)
        return not (self.name_words(new["property"]) <= said and not self.named_in(self.name_words(twin["property"]), said))

    def replaced_one(self, st: HeardLine, new: dict, same: dict | None) -> dict | None:
        """The known requirement the new value replaces, if the line really replaces it."""
        if same is not None and st.answering and not self.mentions(st.text, same):
            # an answer mentioning neither the property nor its value adds a separate requirement
            new["property"], same = "requirement", None
        if (same is not None and st.answering and same.get("stated") and not re.search(CHANGE_WORDS, lowered(st.text))
                and (self.within(same["value"], self.item) or self.within(same["value"], self.category or ""))):
            # the old reading was the reader's (usually the item name taken for a detail): the answer replaces it
            self.requirements.remove(same)
            self.opening = [r for r in self.opening if lowered(r["value"]) != lowered(same["value"])]
            same = None
        if same is not None and not (self.gives_up(st, same) or self.reader_replaced(st, same)):
            same = None
        return same

    def take_adds(self, st: HeardLine) -> None:
        """Every add the line itself states becomes a requirement; a new value for a known property replaces it."""
        for add in st.adds():
            if not isinstance(add, dict) or not str(add.get("value") or "").strip():
                continue
            new = self.requirement(add)
            if NOT_A_PROPERTY.search(lowered(f"{new['property']} {new['value']}")) or not self.says_value(st.text, new["value"]):
                continue
            new["property"] = self.shopper_property(new, st.text)
            if not re.search(r"\d", new["value"]) and any(self.within(new["value"], purpose) for purpose in self.purposes):
                continue            # words of a purpose describe a use, not a requirement
            back = next((now for now, before in self.took_back.items() if lowered(before) == lowered(new["value"])), None)
            if back is not None and not self.says_value(st.text, back):
                continue            # a line repeating a value the shopper already swapped out
            same = next((r for r in self.requirements if lowered(r["property"]) == lowered(new["property"])), None)
            if same is not None and lowered(same["value"]) == lowered(new["value"]):
                continue
            if same is None and self.twin_elsewhere(new, st.text):
                continue
            same = self.replaced_one(st, new, same)
            if same is None:
                st.given += 1
            else:
                self.requirements.remove(same)
                st.replaced += 1           # a new value for a known property is a change, not an answer
                st.withdrawn.append(same)
            self.file_new(st, new)

    def file_new(self, st: HeardLine, new: dict) -> None:
        """File a new requirement: spellings of what it replaces are dropped, and a bare number keeps the old unit."""
        old = {closed_up(w) for r in st.withdrawn for w in [r["value"]] + list(r.get("written") or []) + list(r.get("alike") or [])}
        for kind in ("written", "alike"):
            if isinstance(new.get(kind), list):
                new[kind] = [w for w in new[kind] if closed_up(str(w)) not in old]
        if st.answering and self.pair_open and self.is_wish(new["value"]):
            new["chosen"] = True
        instead_of = [r for r in st.withdrawn if lowered(r["property"]) == lowered(new["property"])] or (st.withdrawn if len(st.withdrawn) == 1 else [])
        unit_before = re.fullmatch(r"\d+(?:\.\d+)?\s*([a-z][a-z ]*)", lowered(instead_of[0]["value"]).strip()) if instead_of else None
        if unit_before and re.fullmatch(r"\d+(?:\.\d+)?", new["value"].strip()):
            # a bare number replacing a figure with a unit counts the same thing
            new["value"] = f"{new['value'].strip()} {unit_before.group(1).strip()}"
            new["filed"] = False
        if instead_of and lowered(instead_of[0]["value"]) != lowered(new["value"]):
            self.took_back[lowered(new["value"])] = instead_of[0]["value"]
        self.requirements.append(new)
        st.changed = True
        if "brand" in lowered(new["property"]):
            self.queue_filters()
            self.add_queries([f"{new['value']} {self.item}", new["value"]], first=True)

    def take_limit(self, st: HeardLine) -> None:
        """A line that only repeats known requirements leaves no trace; a limit or priority the line itself states is taken."""
        if sorted((lowered(p), lowered(v)) for p, v in st.before) == sorted((lowered(r["property"]), lowered(r["value"])) for r in self.requirements):
            # the line only repeated known requirements: undo the bookkeeping
            self.requirements, st.changed, st.given, st.replaced = st.held, st.changed_before, 0, 0
        else:
            self.fresh[st.text] = [r["value"] for r in self.requirements if r not in st.held]
        limit = money(st.reading.get("budget"))
        if limit is not None and not (self.says_amount(st.text, limit) or self.percent_of_limit(st.text, limit)):
            limit = None
        if limit is not None and any(abs(limit - float((self.counter.stock.get(k) or {}).get("price") or -1.0)) < 0.005 for k in self.counter.cart):
            limit = None               # that is a carted item's price, not a new limit
        if limit is not None and limit != self.budget:
            lowered_limit = self.budget is None or limit < self.budget
            self.budget, st.changed = limit, True
            self.fresh_limit.add(st.text)
            if lowered_limit:
                self.queue_filters()
        if self.grounded_priority(st.reading.get("priority"), st.text):
            self.priority, st.changed = self.grounded_priority(st.reading.get("priority"), st.text), True
            self.figures, self.figure_unit, self.figure_quantity = {}, "", ""

    def wrap_up_line(self, st: HeardLine) -> bool:
        """Book the line: the reply it is owed, the answer it gave, the searches a change calls for. True when it asks something."""
        reading = st.reading
        moved = [(r["property"], r["value"]) for r in self.requirements] != st.before or self.budget != st.limit_before
        wants_reply = reading.get("asks") is True and reading.get("about_change") is not True and not self.owed_reaction
        # while a question is open, a line that alters known values is not its answer, unless it only supplies the held-back requirement
        told_back = st.answering and st.given > 0 and not re.search(CHANGE_WORDS, lowered(st.text))
        spoke_of_else = self.budget != st.limit_before or (not told_back and (st.replaced > 0 or reading.get("about_change") is True))
        if st.replaced > 0 or self.budget != st.limit_before or (moved and not st.answering):
            self.moved_on = True
        was_answer = st.answering and not spoke_of_else
        if (wants_reply or (moved and not was_answer)) and st.text not in self.unanswered:
            # a changed want or a question gets a plain reply before the order
            self.unanswered.append(st.text)
        if st.answering:
            self.answered(st.text, st.given, spoke_of_else=spoke_of_else, about=" ".join(word_list(lowered(reading.get("about")))), nothing=st.nothing)
        if st.changed:
            self.after_change(st)
        self.note(f"heard {st.text[:80]!r} -> adds={reading.get('adds')} drops={reading.get('drops')} budget={reading.get('budget')} asks={reading.get('asks')}"
                  + (f" about={reading.get('about')!r}" if reading.get("about") else ""))
        asks = False
        if reading.get("asks") and not reading.get("about_change"):
            if self.owed_reaction:
                self.owed_reaction = False
            else:
                asks = True
                self.pending_line = st.text
        elif reading.get("about_change"):
            self.owed_reaction = False
        if reading.get("about_change") is True and self.reply_sent and self.reply_sent[0] == self.counter.turn and self.replies_again < 2:
            # the market change was raised in the same turn as our reply, so the reply is queued again
            self.replies_again += 1
            for said_line in self.reply_sent[1].split("\n"):
                text = said_line[2:] if said_line.startswith("- ") else said_line
                if text.strip() and text not in self.unanswered:
                    self.unanswered.append(text)
            self.reply_sent = None
        return asks

    def after_change(self, st: HeardLine) -> None:
        """A change drops the queued searches of withdrawn values and opens room for the new ones."""
        self.changed_at = self.counter.turn
        # (a figure and its unit are one word closed up and two words apart: queued searches carry either)
        gone_words = [set(word_list(spelling)) for r in st.withdrawn if r not in self.requirements for spelling in (closed_up(r["value"]), r["value"])]
        kept_words = {w for v in self.values() for w in word_list(v)} | {w for r in self.requirements for w in word_list(r["value"])}
        gone_words = [words - kept_words for words in gone_words if words - kept_words]
        if gone_words:
            # queued searches built on withdrawn values are dropped
            self.queries = [q for q in self.queries if not any(words <= set(q.split()) for words in gone_words)]
        if st.given or st.replaced:
            # new values: redo the looks and hunts that used the old ones
            self.fresh_rounds = 2
            self.hunt_stale = True
            self.glossary.late_rounds = 0
            self.glossary.flushes = 0
            self.kin_swept.clear()
            self.shelf_words_used = 0
            self.shelf_words_done = set()     # from the shelf's most usual words again: they were tried with other values
            self.sibling_done, self.kin_done, self.probed = set(), set(), set()
            self.told_now = list(self.fresh.get(st.text) or [])
            self.told_replaces = bool(st.changes)
        self.add_queries(self.value_queries() + list(st.reading.get("queries") or []), first=True)
        self.search_room = max(self.search_room, len(self.sent) + 16)
        self.search_asks = 0
        self.open_room = max(self.open_room, len(self.counter.pages) + 2 * self.counter.group_size * OPEN_BATCH)
        self.figure_room = max(self.figure_room, len(self.figures) + 3 * JUDGE_CARDS)
        self.judge_room = max(self.judge_room, self.judged_count + 36)

    def named_in(names: set[str], said: set[str]) -> bool:
        """True when each content word of the name occurs, in some form, among the words said."""
        names = {name for name in names if name not in ("as", "at", "by", "for", "in", "on", "to", "with", "the", "a", "an", "its")}
        return bool(names) and all(any(same_word(name, word) for word in said) for name in names)

    @staticmethod
    def names_itself(add: dict) -> bool:
        """True when the reading used the property's name, or its leading words, as the value."""
        own, said = [singular(w) for w in word_list(add.get("property"))], [singular(w) for w in word_list(add.get("value"))]
        return (bool(said) and not NOT_A_PROPERTY.search(lowered(f"{add.get('property')} {add.get('value')}")) and set(said) <= set(own)
                and (said == own or own[-len(said):] != said))

    def own_value(self, heard: dict, line: str) -> dict:
        """Swap a value that only repeats the property name for the phrase the reading's searches add."""
        adds = [a for a in heard.get("adds") or [] if isinstance(a, dict)]
        mended = []
        for a in adds:
            # also when the line puts the value before the property name and the reading reused the name's words for both
            if self.names_itself(a) or f" of the {' '.join(word_list(a.get('value')))} {' '.join(word_list(a.get('property')))} " in f" {' '.join(word_list(line))} ":
                known = (self.name_words(self.item) | self.name_words(a.get("property")) | {w for v in self.values() for w in self.name_words(v)}
                         | {w for b in adds if b is not a for w in self.name_words(b.get("value"))})
                found = {" ".join(w for w in word_list(q) if singular(w) not in known) for q in heard.get("queries") or []} - {""}
                found = {f for f in found if self.says_value(line, f)}
                if len(found) == 1:
                    a = dict(a, value=found.pop())
            mended.append(a)
        return dict(heard, adds=mended) if adds else heard

    def restates_budget(self, line: str) -> bool:
        """True when the line only repeats the known limit to the cent and mentions no requirement."""
        if self.budget is None or f"{self.budget:.2f}" not in line.replace(",", ""):
            return False
        figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", line.replace(",", ""))]
        if any(abs(figure - self.budget) > 0.005 for figure in figures):
            return False
        return not any(self.mentions(line, r) for r in self.requirements + self.set_aside)

    def answered(self, line: str, given: int, spoke_of_else: bool, about: str = "", nothing: bool = False) -> None:
        """Record what the last question produced: a requirement, nothing, or an unrelated line."""
        question, name, reason, closing, named = self.close_question()
        if line and line in self.answers:
            self.answer_repeated(question, closing)
            return
        unheard = spoke_of_else and bool(question) and (name or question) not in self.reasked
        if closing is not None and not unheard and not (given and not spoke_of_else):
            self.closing_dry = True
        if given and not spoke_of_else:
            self.answer_taken(line, given, question, reason, named, about)
        elif spoke_of_else and question and (name or question) not in self.reasked:
            self.ask_once_more(question, name, reason, closing, named)
        elif line and nothing and len(named) == 2 and question not in self.reasked and not self.restates_budget(line):
            # an empty answer to a two-property question: each property is asked again, alone
            self.reasked.add(question)
            self.asked_log.append((question, "not answered"))
            self.asked = [p for p in self.asked if p not in named]
            self.to_ask = named + [n for n in self.to_ask if n not in named]
        else:
            self.no_requirement(line, question, reason, spoke_of_else, named)

    def close_question(self) -> tuple:
        """The open question's text, property, reason, closing index and named properties; the question is closed."""
        question, name, other = self.last_question, self.current_ask, self.current_other
        reason, self.current_reason = self.current_reason, None
        closing, self.closing_index = self.closing_index, None
        named = list(self.current_names) or [n for n in (name, other) if n]
        self.current_ask = self.current_other = ""
        self.current_names = []
        return question, name, reason, closing, named

    def answer_repeated(self, question: str, closing: int | None) -> None:
        """A repeated earlier answer tells nothing new, so the remaining properties are still asked."""
        self.asked_log.append((question, "the same answer as before"))
        self.closing_dry = self.closing_dry or closing is not None
        if closing is not None and closing not in self.reasons_met and self.needs_found:
            self.reasons_met.add(closing)
            self.needs_expected = max(self.needs_found, self.needs_expected - 1)

    def covers(self, name: str, said: set, kinds: set, units: set, about: str) -> bool:
        """True when the answer speaks to the named property."""
        words = self.name_words(name)
        if words <= said or any(words <= self.name_words(r["property"]) or self.name_words(r["property"]) <= words for r in self.requirements):
            return True
        if ("colour" in kinds and re.search(r"colou?r", name)) or ("material" in kinds and "material" in name):
            return True
        return bool(self.measure_units.get(name, set()) & units) or " ".join(word_list(name)) == about

    def answer_taken(self, line: str, given: int, question: str, reason: int | None, named: list[str], about: str) -> None:
        """The answer gave requirements: book the need, settle its reason, and requeue the properties it left out."""
        self.answers.append(line)
        said = self.name_words(line)
        told = self.requirements[-given:]
        kinds = {self.kind(r) for r in told}
        units = {self.unit_word(m.group(2)) for r in told for form in self.forms(r) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        group = named if len(named) >= 2 else []
        unsaid = [n for n in group if not self.covers(n, said, kinds, units, about)]
        apart = bool(group) and len(unsaid) == len(group)
        for n in unsaid:
            # the answer covered none of the named properties: they are asked again separately
            self.asked = [p for p in self.asked if p != n]
            self.again.append(n)
        met = self.purpose_of(line)
        choice = self.pair_open and any(r.get("chosen") for r in told)
        if self.pair_open and not choice and not self.pair_again and not self.pair_chosen:
            self.pair_again = True
        if met is not None and not choice:
            self.purposes_met.add(met)
        self.asked_log.append((question, f"the shopper said: {line[:160]}"))
        if choice:
            # the pair is settled, but more properties may still be held back
            self.pair_chosen, self.pair_at = True, self.property_asks
        else:
            self.needs_found += 1
            self.first_found_at = self.first_found_at or self.questions_asked
            if reason is not None:
                self.settle_reason(line, reason)
        # properties named beside the answered one go back into the queue behind the next two
        rest = [n for n in self.to_ask if n not in self.again]
        if apart:
            half = (len(self.again) + 1) // 2
            self.to_ask = rest[:1] + self.again[:half] + rest[1:2] + self.again[half:] + rest[2:]
        else:
            self.to_ask = rest[:2] + self.again + rest[2:]
        self.again = []

    def settle_reason(self, line: str, reason: int) -> None:
        """The reason the answer belongs to is met; a reason sharing half its words with the line is the same purpose split in two."""
        reason = self.owner_of(line, reason)
        self.reasons_met.add(reason)
        said_here = self.content_words(line)
        for other in range(len(self.reason_lists)):
            words = self.content_words(self.closing_words(other))
            if other not in self.reasons_met and words and 2 * len(words & said_here) >= len(words):
                self.reasons_met.add(other)
                self.needs_expected = max(self.needs_found, self.needs_expected - 1)
        # the reader's property-to-reason assignment is a guess: interleave the lists of the reasons still open
        for other in range(len(self.reason_lists)):
            if other in self.reasons_met:
                continue
            mine = [n for n in self.reason_lists[other] if not self.asked_already(n)]
            theirs = [n for n in self.reason_lists[reason] if not self.asked_already(n)]
            merged = mine[:1] + [n for pair in zip(mine[1:], theirs) for n in pair] + mine[1 + len(theirs):] + theirs[len(mine) - 1:]
            self.reason_lists[other] = list(dict.fromkeys(merged))

    def ask_once_more(self, question: str, name: str, reason: int | None, closing: int | None, named: list[str]) -> None:
        """The shopper moved to another subject, so the question is asked once more."""
        self.reasked.add(name or question)
        if name:
            for again in reversed(named):
                self.asked = [p for p in self.asked if p != again]
                self.to_ask.insert(0, again)
        if reason is None:
            return
        if name:
            self.reason_asks[reason] -= 1
        else:
            if closing is not None:
                self.reason_asked.discard(closing)
            if question == PLAIN_QUESTION:
                self.plain_asked = False
        self.reason_turn = reason

    def no_requirement(self, line: str, question: str, reason: int | None, spoke_of_else: bool, named: list[str]) -> None:
        self.asked_log.append((question, "no requirement"))
        if (question == PLAIN_QUESTION and reason is not None and reason < len(self.reason_plain) and self.reason_plain[reason] and not spoke_of_else
                and (not line.strip() or self.restates_budget(line))):
            self.plain_dry |= self.same_purpose(reason)
            look = self.colour_after_dry(reason)
            if look:
                self.colour_once[reason] = look
        if len(named) >= 3:
            self.asked_wide += named
        elif self.narrow and named:
            self.narrow += 1

    def affordable(self, key: tuple[str, str]) -> bool:
        seen = self.counter.stock.get(key) or {}
        price = seen.get("price")
        if seen.get("in_stock") is False or key in self.gone:
            return False
        return self.budget is None or not isinstance(price, float) or price <= self.budget + 1e-9

    def just_over(self, key: tuple[str, str], reach: float = OVER_REACH) -> bool:
        """In stock and slightly above the budget: the closest buy when nothing within budget fits."""
        seen = self.counter.stock.get(key) or {}
        price = seen.get("price")
        if self.budget is None or not isinstance(price, float) or seen.get("in_stock") is False or key in self.gone:
            return False
        return self.budget + 1e-9 < price <= self.budget * reach

    def only_over(self) -> list[tuple[str, str]]:
        """Listings meeting everything except the budget, by a narrow margin: the smallest excess first (a no-fit task is built
        around the cheapest such listing), the best trusted among equal prices, and weak readings last."""
        if self.moved_on:
            # once the shopper moved the limit or a value, a price near-miss is no fallback
            return []
        any_shelved = any(self.in_category(p) for p in self.counter.pages.values())
        out = []
        for key in self.verdicts:
            page = self.counter.pages.get(key[0]) or {}
            if not self.just_over(key, NEAREST_REACH) or not self.fits_words(key) or (any_shelved and not self.in_category(page)):
                continue
            if self.brand and not set(word_list(self.brand)) <= set(word_list(page.get("brand"))):
                continue
            out.append(key)
        return sorted(out, key=lambda k: (self.trust(k) < UNSURE_FIT, (self.counter.stock.get(k) or {}).get("price") or 0.0, -self.trust(k)))

    def named_shelf(self) -> str:
        """The store's own shelf label: the longest one read on listings whose words sit in the request."""
        pages = self.counter.pages
        if self.shelf_cache[0] == len(pages):
            return self.shelf_cache[1]
        request = f" {label_key(self.counter.request)} "
        said = f" {label_key(self.shelf_said)} " if self.shelf_said else ""
        seen: dict[str, int] = {}
        told: dict[str, int] = {}
        for page in pages.values():
            path = [str(label) for label in page.get("category_path") or []]
            if path and label_key(path[-1]) and f" {label_key(path[-1])} " in request:
                seen[path[-1]] = seen.get(path[-1], 0) + 1
            if path and said and label_key(path[-1]) and f" {label_key(path[-1])} " in said:
                told[path[-1]] = told.get(path[-1], 0) + 1
        own = {label_key(self.category), label_key(self.item)} - {""}
        best = max(seen, key=lambda label: (len(label_key(label).split()), label_key(label) in own, seen[label]), default="")
        if told:
            # a shelf the shopper named in the store's wording wins, preferring the exact spelling over its singular
            spelled = [label for label in told if f" {' '.join(word_list(label))} " in f" {' '.join(word_list(self.shelf_said))} "]
            best = max(spelled or told, key=lambda label: (len(label_key(label).split()), told[label]))
        self.shelf_split = len({tuple(word_list(str(page["category_path"][-1]))) for page in pages.values() if page.get("category_path")
                                and label_key(page["category_path"][-1]) == label_key(best)}) > 1 if best else False
        self.shelf_cache = (len(pages), best)
        return best

    def in_category(self, page: dict) -> bool:
        named = self.named_shelf()
        if named:
            # the store's own shelf name counts only in its exact words (a parent "Dolls & Accessories" is not "Doll Accessories")
            return any(word_list(label) == word_list(named) for label in page.get("category_path") or [])
        wanted = {label_key(named)} if named else {label_key(self.category), label_key(self.item)} - {""}
        labels = {label_key(label) for label in page.get("category_path") or []}
        return bool(wanted & labels)

    def variant_of(self, key: tuple[str, str]) -> dict:
        page = self.counter.pages.get(key[0]) or {}
        return next((v for v in page.get("variants") or [] if str(v.get("sku")) == key[1]), {})

    @staticmethod
    def classifier_tier(wanted: set[str], have: set[str]) -> int | None:
        """For a property named with a classifier word and with no label carrying its full name: 1 when the label is the
        property's other words, on their own or with classifier words; 3 when it holds them among other words and no classifier; else None."""
        core = wanted - CLASSIFIERS
        if not core or not core <= have:
            return None
        if have - core <= CLASSIFIERS:
            return 1
        return None if have & CLASSIFIERS else 3

    @staticmethod
    def name_words(text: Any) -> set[str]:
        words = {singular(w) for w in word_list(str(text).replace("_", " "))} - {"of"}
        return {"color" if w == "colour" else w for w in words}

    @staticmethod
    def amount_spellings(requirement: dict) -> list[str]:
        """Alternate spellings of the value; an amount with a unit keeps only those of the same amount."""
        spellings = list(requirement.get("written") or [])
        if re.search(r"\d\s*[a-z]", lowered(requirement["value"])):      # a bare figure cannot stand for an amount with a unit
            spellings = [form for form in spellings if not re.fullmatch(r"[\d.,\s]+", str(form).strip())
                         and Errand.same_amount(requirement["value"], form)]
        return spellings

    @staticmethod
    def forms(requirement: dict, loose: bool = False) -> set[str]:
        """Ways the required value may be written; loose adds the words sellers use as synonyms."""
        spellings = Errand.amount_spellings(requirement)
        if requirement.get("filed"):
            written = spellings + list(requirement.get("alike") or []) if loose else [requirement["value"]]
        elif re.search(r"\d", requirement["value"]):
            written = list(requirement.get("alike") or []) if loose else [requirement["value"]] + spellings
        else:                               # close spellings count as the word itself; the rest are seller synonyms
            close = [form for form in spellings if SequenceMatcher(None, lowered(form), lowered(requirement["value"])).ratio() >= 0.75]
            written = [form for form in spellings if form not in close] + list(requirement.get("alike") or []) if loose else [requirement["value"]] + close
        # a hyphenated word-plus-suffix value is also matched by its first part
        head = re.fullmatch(r"([a-z]{3,})-[a-z]{3,}", lowered(requirement["value"]).strip())
        return {" ".join(singular(w) for w in word_list(closed_up(form))) for form in written + ([head.group(1)] if head else [])} - {""}

    @staticmethod
    def same_amount(value: str, form: Any) -> bool:
        """True when every figure with a unit in the spelling matches the value's amount, after conversion."""
        def figures(text: Any) -> list[tuple[float, str]]:
            return [(float(m.group(1)), Errand.unit_word(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", lowered(text))]
        wanted, found = figures(value), figures(form)
        if not wanted:
            return True
        for number, name in found:
            same = any(number == n and Errand.same_unit(name, u) for n, u in wanted)
            turned = any(abs(n / GLOSSARY.listing_units(GLOSSARY.unit_named(u)).get(GLOSSARY.unit_named(name), -1.0) - number) < 1e-6
                         for n, u in wanted)
            if not same and not turned:
                return False
        return True

    def forms_under(self, requirement: dict, label: str) -> set[str]:
        """Forms of the value for one fact label, also without the words the label itself says."""
        named = self.name_words(label) | {"at", "the", "of", "a", "an", "in", "on", "for", "with", "its"}
        out = set(self.forms(requirement))
        if out & self.filed_under(label):
            return out          # the shelf files the whole value here, so a shorter entry would be a different value
        for form in list(out):
            words = form.split()
            kept = [w for w in words if not any(same_word(w, n) for n in named)]
            if kept and len(kept) < len(words):
                out.add(" ".join(kept))
        return out

    def filed_under(self, label: str) -> set[str]:
        pages = self.counter.pages
        cached = self.filed_cache.get(label)
        if cached and cached[0] == len(pages):
            return cached[1]
        found = {entry for page in pages.values() for entry in self.entries((page.get("facts") or {}).get(label))}
        self.filed_cache[label] = (len(pages), found)
        return found

    def states(self, text: Any, requirement: dict, label: str = "") -> bool:
        """True when one entry of a fact, which may list several, is exactly the required value."""
        entries = {" ".join(singular(w) for w in word_list(reading(part))) for part in re.split(r"[,;/|]+", lowered(text)) for reading in (lowered, closed_up)}
        if not label:
            return bool(entries & self.forms(requirement))
        named = self.name_words(label)
        for entry in list(entries):
            kept = [w for w in entry.split() if not any(same_word(w, n) for n in named)]
            if kept:
                entries.add(" ".join(kept))
        return bool(entries & self.forms_under(requirement, label))

    def kind(self, requirement: dict) -> str:
        """Where a store states a property: amount, colour (variant options), material (name), else fact."""
        if re.search(r"\d", requirement["value"]):
            return "amount"
        name = lowered(requirement["property"])
        if re.search(r"colou?r", name) and GLOSSARY.may_be_colour(requirement["value"]):
            return "colour"     # only listed colours count as colour; other values are facts
        if "material" in name:
            # a part's material is a separate fact when the shelf keeps labels for it
            return "fact" if self.part_labels(requirement) else "material"
        return "fact"

    def shopper_property(self, requirement: dict, line: str) -> str:
        """The property name as the shopper wrote it, else a shelf fact label that holds the value."""
        named = word_list(requirement["property"])
        if re.search(r"\d", requirement["value"]):
            return requirement["property"]
        wrote = stems(line) | self.name_words(line)
        if len(named) >= 2:
            kind, rest = singular(named[-1]), {singular(w) for w in named[:-1]}
            if kind in wrote and not rest & (wrote | stems(self.counter.request)) and not any(lowered(r["property"]) == kind for r in self.requirements):
                return kind
        if self.name_words(requirement["property"]) & wrote:
            return requirement["property"]
        # no overlap with the line: use the shelf fact label, made of words the line wrote, that holds the value
        filed: dict[str, int] = {}
        for page in self.counter.pages.values():
            for label, value in (page.get("facts") or {}).items():
                words = self.name_words(label)
                if words and words <= wrote and not SALE_LABELS.search(str(label)) and any(self.entry_says(e, requirement, str(label)) for e in self.entries(value)):
                    filed[str(label)] = filed.get(str(label), 0) + 1
        if not filed:
            # a name with no figure, told without naming a property ("it must also be a <Name>") and read as a model or
            # series, is the maker's name: the brand
            if re.fullmatch(r"(?:model|series|make|maker|manufacturer)(?: name)?", " ".join(named)) and 0 < len(word_list(requirement["value"])) <= 3:
                return "brand"
            return requirement["property"]
        return " ".join(word_list(max(filed, key=lambda label: (len(self.name_words(label)), filed[label])).replace("_", " ")))

    def part_labels(self, requirement: dict) -> set[str]:
        """Fact labels under which the shelf files the material of one named part, beyond plain material."""
        stamp = (requirement["property"], len(self.counter.pages))
        cached = self.part_cache.get(requirement["property"])
        if cached and cached[0] == stamp:
            return cached[1]
        wanted = self.name_words(requirement["property"])
        part = wanted - self.name_words("material type")
        found: set[str] = set()
        if part:
            for page in self.counter.pages.values():
                for label in page.get("facts") or {}:
                    have = self.name_words(label)
                    if have and have <= wanted and have & part:
                        found.add(str(label))
        self.part_cache[requirement["property"]] = (stamp, found)
        return found

    @staticmethod
    def entries(text: Any) -> list[str]:
        """Split a fact into its separate entries, as plain words."""
        parts = (" ".join(singular(w) for w in word_list(closed_up(part))) for part in re.split(r"[,;/|]+", lowered(text)))
        return [part for part in parts if part]

    def entry_says(self, entry: str, requirement: dict, label: str, loose: bool = False) -> bool:
        """True when an entry under the label holds every word of one form of the value."""
        forms = self.forms(requirement, loose=True) if loose else self.forms_under(requirement, label)
        have = entry.split()
        return any(all(any(same_word(n, h) for h in have) for n in form.split()) for form in forms)

    def entry_is(self, entry: str, requirement: dict, label: str) -> bool:
        """True when the entry equals a form of the value once the label's own words are dropped."""
        named = self.name_words(label)
        kept = " ".join(w for w in entry.split() if not any(same_word(w, n) for n in named)) or entry
        forms = self.forms_under(requirement, label)
        return entry in forms or kept in forms

    def own_labels(self, requirement: dict) -> tuple[set[str], set[str], set[str]]:
        """Returns (own labels, inferred labels, single-word entries under them) for the property."""
        pages = self.counter.pages
        stamp = (requirement["property"], requirement["value"], len(requirement.get("written") or []), len(pages), self.named_shelf())
        cached = self.own_cache.get(stamp)
        if cached is not None:
            return cached
        wanted = self.name_words(requirement["property"])
        kind = self.kind(requirement)
        shelf = [page for page in pages.values() if self.in_category(page)] or list(pages.values())
        written = " ".join(word_list(requirement["property"]))
        tiers: list[set[str]] = [set(), set(), set(), set(), set()]     # tiers, closest first: identical, same words, nested, one shared word
        units = {m.group(2) for form in self.forms(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        unit_names = units | {self.unit_spelled(unit) for unit in units}
        stated: dict[str, int] = {}
        for page in shelf:
            for label, value in (page.get("facts") or {}).items():
                have = self.name_words(label)
                if wanted and have:
                    if " ".join(word_list(str(label).replace("_", " "))) == written:
                        tiers[0].add(str(label))
                    elif have == wanted:
                        tiers[1].add(str(label))
                    elif wanted <= have:
                        # extra word = the unit: still the property's own label; any other extra word may be another measure
                        tiers[2 if (have ^ wanted) <= units else 3].add(str(label))
                    elif have & unit_names and have - unit_names and have - unit_names <= wanted:
                        tiers[2].add(str(label))
                    elif kind == "amount" and have & wanted and (units & have or any(self.amounts(value, requirement))):
                        tiers[4].add(str(label))
                entries = self.entries(value)
                if len(entries) == 1 and self.entry_is(entries[0], requirement, str(label)):
                    # for a material the entry itself must equal the value, not merely contain its word
                    if kind != "material" or entries[0] in self.forms_under(requirement, str(label)):
                        stated[str(label)] = stated.get(str(label), 0) + 1
        if not any(tiers) and len(wanted) > 1 and wanted & CLASSIFIERS and wanted - CLASSIFIERS:
            # no label carries the full name: a classifier word (type, kind, style ...) names no property of its own (pet
            # type is filed as pets, heel style as heel_type)
            for page in shelf:
                for label in page.get("facts") or {}:
                    tier = self.classifier_tier(wanted, self.name_words(label))
                    if tier is not None:
                        tiers[tier].add(str(label))
        related = next((tier for tier in tiers if tier), set())
        if kind != "amount":
            # a property may sit under a general label and a department one, so every like-named label counts
            related = set().union(*tiers)
            if "material" in lowered(requirement["property"]) and self.part_labels(requirement):
                related = self.part_labels(requirement)
            if wanted == {"brand"}:
                # the item's brand is its own brand label; one that only names brands it features or fits
                # (featured_characters_brand, compatible_brand) is no brand of the item
                plain_brand = {label for label in related if self.name_words(label) - {"name"} == {"brand"}}
                if plain_brand:
                    related = plain_brand
        most = max(stated.values(), default=0)
        inferred: set[str] = set()
        if kind != "colour" and not any(stated.get(label) for label in related):
            inferred = {label for label, count in stated.items() if count >= 2 and 3 * count >= most}
        if kind == "fact" and not related and not inferred:
            # last resort: the label whose entries hold the value on the most listings, skipping sale-term labels
            held: dict[str, int] = {}
            for page in shelf:
                for label, value in (page.get("facts") or {}).items():
                    if not SALE_LABELS.search(str(label)) and any(self.entry_says(entry, requirement, str(label)) for entry in self.entries(value)):
                        held[str(label)] = held.get(str(label), 0) + 1
            inferred = {label for label, count in held.items() if count >= 3 and 3 * count >= max(held.values())}
        words: set[str] = set()
        for page in shelf:
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    words |= {entry for entry in self.entries(value) if " " not in entry}
            if kind == "colour":
                for variant in page.get("variants") or []:
                    words |= {entry for entry in self.entries(variant.get("options")) if re.fullmatch(r"[a-z]{3,}", entry)}
        answer = (related, inferred, words)
        # keyed per requirement so a changed property keeps both values cached; stale page counts are dropped
        self.own_cache = {key: value for key, value in self.own_cache.items() if key[3:] == stamp[3:]}
        self.own_cache[stamp] = answer
        return answer

    @staticmethod
    def colour_family(requirement: dict) -> str:
        return GLOSSARY.colour_of(requirement["value"])

    @staticmethod
    def colours_in(text: Any) -> list[tuple[str, ...]]:
        return GLOSSARY.colours_named_in(text)

    def store_colours(self, key: tuple[str, str]) -> tuple[list[tuple[str, ...]], int]:
        """Colours of the variant with a level: 3 when read from its options, 2 from colour facts."""
        found = self.colours_in(self.variant_of(key).get("options"))
        if found:
            return found, 3
        facts = ((self.counter.pages.get(key[0]) or {}).get("facts") or {}).items()
        return [c for label, value in facts if "colo" in str(label).lower() for c in self.colours_in(value)], 2

    def named_facts(self, page: dict, requirement: dict) -> list[tuple[str, str]]:
        related, inferred, _ = self.own_labels(requirement)
        return [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if str(label) in related or str(label) in inferred]

    def says(self, text: Any, requirement: dict, whole: bool = False, loose: bool = False) -> bool:
        """True when the text holds every word of some form of the value; whole bars hyphen-joined words."""
        if whole:
            have = {singular(w) for reading in (lowered(text), closed_up(text)) for w in re.split(r"[\s/,;()\[\]|+]+", reading) if w}
            return any(set(form.split()) <= have for form in self.forms(requirement, loose))
        have = {singular(w) for reading in (lowered(text), closed_up(text)) for w in word_list(reading)}
        return any(all(any(same_word(n, h) for h in have) for n in form.split()) for form in self.forms(requirement, loose))

    def amounts(self, text: Any, requirement: dict) -> tuple[set[tuple[float, str]], set[tuple[float, str]]]:
        """Returns (amounts equal to the value, other amounts) the text gives in the value's measure."""
        unit = self.unit_spelled
        wanted: set[tuple[float, str]] = set()
        for form in self.forms(requirement):
            wanted |= {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", THOUSANDS.sub("", form))}
        said = THOUSANDS.sub("", hyphen_apart(lowered(text)))
        # standalone figure and unit, not fused to neighbours; a range gives its unit-bearing end; a quote mark is inches
        found = {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(?<![a-z0-9])(?<![0-9]\.)(\d+(?:\.\d+)?)\s*([a-z]+)(?![a-z0-9])", said)}
        found |= {(float(m.group(1)), GLOSSARY.unit_named("inch")) for m in re.finditer(r"(?<![a-z0-9])(?<![0-9]\.)(\d+(?:\.\d+)?)\s*(?:\"|''|\u201d|\u2033)", said)}
        # the same measure in another unit is the same amount after conversion; screen sizes read in inches only
        screen = bool(self.name_words(requirement["property"]) & {"display", "screen"})
        for number, name in list(wanted):
            scale = GLOSSARY.listing_units(name)
            if scale and not (screen and name == GLOSSARY.unit_named("inch")):
                wanted |= {(round(number / scale[seen], 6), seen) for seen in {u for _, u in found} if seen in scale}
            # the same amount under another metric prefix, by code (0.02 g is 20 mg): the vocabulary's table is a draw
            for seen in {u for _, u in found} - {name}:
                factor = self.scaled(name, seen, any_step=True)
                if factor:
                    wanted.add((round(number * factor, 6), seen))
        piece = GLOSSARY.unit_named("piece")
        if piece in {name for _, name in wanted} and not (requirement.get("stated") or lowered(requirement["value"]) in self.took_back):
            found = {(number, piece if name in ("pack", "packs") else name) for number, name in found}     # for a count asked for later, packs count as pieces
        units = {name for _, name in wanted}
        found = {pair for pair in found if pair[1] in units}
        same = {pair for pair in found if any(abs(pair[0] - number) < 1e-6 and pair[1] == name for number, name in wanted)}
        return same, found - same

    @staticmethod
    def other_words(tokens: set[str]) -> set[str]:
        """Plain alphabetic words among option tokens, leaving out codes and size letters."""
        return {w for w in tokens if re.fullmatch(r"[a-z]{3,}", w) and not re.fullmatch(r"x*[sml]|x+l", w)}

    def unit_in_label(self, label: str, requirement: dict) -> bool:
        units = {m.group(2) for form in self.forms(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        return bool(units & self.name_words(label))

    def named_otherwise(self, options: Any, requirement: dict) -> bool:
        """True when the options give the property by name with a figure other than the required one."""
        named = [w for w in self.name_words(requirement["property"]) if len(w) >= 5]
        for part in re.split(r"[/,;|]+", lowered(options)):
            if not re.search(r"\d", part) or self.has_amount(part, requirement):
                continue
            if any(SequenceMatcher(None, word, name).ratio() >= 0.8 for word in re.findall(r"[a-z]{4,}", part) for name in named):
                return True
        return False

    def has_amount(self, text: Any, requirement: dict) -> bool:
        """True when the text states the required amount; a bare number borrows the property's unit."""
        same, others = self.amounts(text, requirement)
        if same or (not others and self.says(text, requirement)):
            return True
        bare = re.fullmatch(r"\d+(?:\.\d+)?", requirement["value"].strip())
        if not bare:
            return False
        named = [w for w in word_list(requirement["property"]) if len(w) >= 3]
        return any(float(m.group(1)) == float(bare.group(0)) and any(self.same_unit(m.group(2), w) for w in named)
                   for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+)", lowered(text)))

    @staticmethod
    def same_unit(one: str, other: str) -> bool:
        """True when one unit spelling abbreviates the other, or both are the same."""
        unit = Errand.unit_word
        a, b = sorted((unit(lowered(one)), unit(lowered(other))), key=len)
        if not a or a[0] != b[0] or len(b) <= 3 or (len(a) == 1 and len(b) > 6):
            return bool(a) and a == b
        rest = iter(b)
        return all(letter in rest for letter in a)

    @staticmethod
    def scaled(unit: str, other: str, any_step: bool = False) -> float | None:
        """Convert only through unit metadata obtained during this purchase."""
        left = GLOSSARY.unit_size.get(GLOSSARY.unit_named(unit))
        right = GLOSSARY.unit_size.get(GLOSSARY.unit_named(other))
        if not left or not right or left[0] != right[0] or not right[1]:
            return None
        ratio = left[1] / right[1]
        if abs(ratio - 1.0) < 1e-9:
            return None
        return ratio if any_step or abs(ratio - 1000.0) < 1e-6 or abs(ratio - 0.001) < 1e-9 else None

    def numeric_identities(self, key: tuple[str, str]) -> list[str]:
        """Identity values observed on this listing, never inferred from a unit."""
        page = self.counter.pages.get(key[0]) or {}
        values = [str(page.get("brand") or "")]
        values += [str(value) for label, value in (page.get("facts") or {}).items()
                   if re.search(r"brand|model|serial|code|version|sku", str(label), re.I)]
        return sorted({value for value in values if re.search(r"\d", value)}, key=len, reverse=True)

    def measurement_options(self, key: tuple[str, str]) -> str:
        """Observed model/code facts identify ambiguous standalone option tokens."""
        options = str(self.variant_of(key).get("options") or "")
        page = self.counter.pages.get(key[0]) or {}
        identities = {closed_up(str(value)) for label, value in (page.get("facts") or {}).items()
                      if re.search(r"model|serial|code|version|sku", str(label), re.I)
                      and re.search(r"\d", str(value))}
        return " / ".join(part.strip() for part in re.split(r"[/;|,]+", options)
                          if closed_up(part.strip()) not in identities)

    def measurement_title(self, key: tuple[str, str]) -> str:
        """Keep physical title wording apart from its observed identity prefix."""
        page = self.counter.pages.get(key[0]) or {}
        title = str(page.get("title") or "")
        for identity in self.numeric_identities(key):
            words = word_list(identity)
            if not words:
                continue
            prefix = re.match(r"^\W*" + r"\W+".join(re.escape(w) for w in words) + r"(?!\w)", title, re.I)
            if prefix:
                title = title[prefix.end():].lstrip()
        return title

    @staticmethod
    def denied(page: dict, requirement: dict) -> set:
        """The labels of facts under the property's own name that say the listing has none of it (warranty_type = no
        warranty); empty when there are none."""
        named = {singular(w) for w in word_list(requirement["property"]) if len(w) >= 4}
        if not named or re.search(r"\b(?:no|non|not|none|without|free)\b", lowered(requirement["value"])):
            return set()
        denials = set()
        for label, value in (page.get("facts") or {}).items():
            label_words = {singular(w) for w in word_list(label)}
            if named & label_words:
                denial = re.fullmatch(r"\s*(?:no|without)\s+([a-z]+)\s*", lowered(value))
                negated = re.fullmatch(r"\s*(?:non[\s-]?([a-z]+)|([a-z]{3,})-?less)\s*", lowered(value))
                negated_word = (negated.group(1) or negated.group(2)) if negated else ""
                if denial and singular(denial.group(1)) in named:
                    denials.add(label)
                elif negated_word and any(negated_word.startswith(w) for w in named):
                    denials.add(label)      # the property's own word negated: non-X, X-less (non-scented for scent)
                elif ((label_words - {"type"} <= named or named <= label_words and not re.search(r"\d", requirement["value"]))
                      and re.fullmatch(r"\s*(?:none|nil|n\s*/?\s*a|not\s+(?:applicable|included|available|supported))\s*\.?\s*", lowered(value))):
                    denials.add(label)      # a fact under the property's full name that it has none at all (word values)
        return denials

    def plain(self, key: tuple[str, str], requirement: dict) -> int:
        """Level 3..0 of how plainly a listing states the value; -1 when it states something else."""
        self.learn_words()
        page = self.counter.pages.get(key[0]) or {}
        denials = self.denied(page, requirement)
        # a denial stands only when no other fact of the page states the value (a page that contradicts itself is read as usual)
        if denials and not any(self.says(value, requirement) for label, value in (page.get("facts") or {}).items() if label not in denials):
            return -1
        options = str(self.variant_of(key).get("options") or "")
        title = page.get("title")
        kind = self.kind(requirement)
        related, inferred, words = self.own_labels(requirement)
        own = [(label, self.entries(value)) for label, value in self.named_facts(page, requirement)]
        if kind == "fact" and own and "material" not in lowered(requirement["property"]):
            # the nearest label speaks for the property: a page that files it under its own name (ingredient, for a key
            # ingredient) is read there, and a label adding another word (ingredient_preference) names another property
            facts = page.get("facts") or {}
            near = {str(label): self.label_nearness(str(label), requirement)[0] for label in facts}
            best = max(near.values(), default=0)
            if best >= 1 and any(near.get(str(label), 0) < best for label, _ in own):
                own = [(str(label), self.entries(value)) for label, value in facts.items() if near[str(label)] == best]
        singles = [(label, entries[0]) for label, entries in own if len(entries) == 1]
        lists = [(label, entry) for label, entries in own if len(entries) > 1 for entry in entries]
        stated = any(self.entry_says(entry, requirement, label) for label, entry in singles)
        listed = any(self.entry_says(entry, requirement, label) for label, entry in lists)
        value_words = {w for form in self.forms(requirement) for w in form.split()}
        elsewhere = any(self.says(value, requirement) for value in (page.get("facts") or {}).values())

        if kind == "amount":
            loose_tag = (key, requirement["property"], requirement["value"])
            self.loose_among.discard(loose_tag)
            if self.named_otherwise(options, requirement):
                return -1
            number = re.search(r"\d+(?:\.\d+)?", requirement["value"])
            asked = bool(requirement.get("stated")) or lowered(requirement["value"]) in self.took_back
            unit = self.unit_spelled(re.sub(r"[\d.\s-]+", "", lowered(requirement["value"])))
            # a fact whose label names the amount's unit also counts as own and may give a bare figure in that unit
            own = [(label, value) for label, value in self.named_facts(page, requirement)
                   if label in related or self.unit_in_label(label, requirement)]

            def label_unit(label: Any) -> float | None:
                """How many of the need's unit one unit of the label's final word equals (capacity_l for 500 ml: 1000), or None
                when the label ends in no unit of this measure; read by the code, not by the vocabulary."""
                last = re.split(r"[_\s]+", lowered(label))[-1]
                if not unit or not last or last.isdigit() or unit == GLOSSARY.unit_named("piece"):
                    return None     # (a count label - set_pieces - lists what a set holds: counts keep their own reading)
                # a label word is a unit only as the unit itself or a spelling the vocabulary knows; short abbreviations
                # (ltr, gms) may still abbreviate it, longer words (width, model, volume) never do
                if last == unit or self.unit_spelled(last) == unit or 1 < len(last) <= 3 and self.same_unit(last, unit):
                    return 1.0
                return self.scaled(last, unit, any_step=True)

            def in_unit(label: Any, value: Any) -> str:
                # a bare figure under such a label is in that unit: written out in the need's unit (0.5 under capacity_l = 500 ml)
                bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(value))
                factor = label_unit(label) if bare else None
                return f"{round(float(bare.group(1)) * factor, 6):g} {unit}" if bare and factor else str(value)

            # the property's own label with a unit of this measure (capacity_l beside capacity) is its own fact too
            named_words = self.name_words(requirement["property"])
            own += [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if (str(label), str(value)) not in own
                    and label_unit(label) is not None and self.name_words(label) - {re.split(r"[_\s]+", lowered(label))[-1]} & named_words]
            # nothing under the property's own labels: a fact whose label ends in a unit of this measure (power_w, capacity_l for
            # a millilitre need) speaks for it, its bare figure converted to the need's unit, and only as a weak fit (below)
            unit_only = not own and bool(unit)
            if unit_only:
                own = [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if label_unit(label) is not None]
            own = [(label, in_unit(label, value)) for label, value in own]
            bounded = False
            kept_parts = []
            for label, value in (page.get("facts") or {}).items():
                if re.search(r"brand|descri", str(label)):
                    continue
                if str(label) not in related | inferred:
                    # parts that only bound the amount (an upper or lower limit) do not state it and are dropped
                    parts = [part for part in re.split(r"[;|]+|,\s", str(value)) if part.strip()]
                    kept = [part for part in parts if not BOUNDED.search(lowered(part))]
                    if len(kept) < len(parts):
                        if self.amounts("; ".join(part for part in parts if part not in kept), requirement)[0]:
                            bounded = True
                        value = "; ".join(kept)
                kept_parts.append(str(value))
            rest = "; ".join(kept_parts)

            deferred: list[int] = []

            def read(text: str, level: int) -> int | None:
                same, others = self.amounts(text, requirement)
                if same and not others:
                    if re.search(r"(?<![a-z0-9.])\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?\s*[a-z]", lowered(text)):
                        deferred.append(level)      # a range holds only if no later place contradicts it
                        return 0
                    return level
                if others and not same:
                    return -1
                return 0 if same else None      # 0: value among several figures, next place decides; None: no figure of this measure

            def read_own(items: list | None = None) -> int | None:
                items = own if items is None else items
                found = read("; ".join(value for _, value in items), 3)
                figures = {float(m.group(1)) for _, value in items for m in [re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", value)] if m}
                if found is None and figures and number:
                    # a bare figure under a fact label is weak for a size or a piece count (the options or the title are where
                    # those are read); for power, voltage and the like the fact itself is the reading
                    sized = GLOSSARY.unit_quantity.get(unit) in SIZED_QUANTITIES or unit == GLOSSARY.unit_named("piece")
                    found = (1 if sized else 3) if figures == {float(number.group(0))} else -1 if float(number.group(0)) not in figures else 0
                    if found == 1:
                        self.weak_marks.add((key, requirement["property"], requirement["value"]))
                return found

            # places are tried in an order that depends on the measure; the first definite answer decides
            if GLOSSARY.weighs(unit):
                own = [(label, value) for label, value in own if unit in {self.unit_spelled(w) for w in self.name_words(label)} or label_unit(label) is not None]
            places = {"options": lambda: read(options, 3), "title": lambda: read(title, 2), "own": read_own, "facts": lambda: read(rest, 2),
                      "named": lambda: read_own([(label, value) for label, value in own
                                                 if unit in {self.unit_spelled(w) for w in self.name_words(label)} or label_unit(label) is not None])}
            # facts about the measure: the property's own and any whose label names the unit (power_w = 1200 for a wattage)
            measured = list(dict.fromkeys(own + [(str(label), in_unit(label, value)) for label, value in (page.get("facts") or {}).items()
                                                 if unit and (unit in {self.unit_spelled(w) for w in self.name_words(label)} or label_unit(label) is not None)]))
            one_states = lambda: any((read_own([item]) or 0) > 0 for item in measured)
            if unit == GLOSSARY.unit_named("volt"):
                order = ("own", "options", "title", "facts") if asked else ("options", "own", "title", "facts")
            elif GLOSSARY.weighs(unit) and asked or unit == GLOSSARY.unit_named("piece") and not asked:
                order = ("options", "title", "own", "facts")
            elif unit == GLOSSARY.unit_named("inch") and self.name_words(requirement["property"]) & {"display", "screen"}:
                order = ("options", "own", "title", "facts")
            else:
                # a bare figure under a label that names the unit (power_w = 1400) is read last
                order = ("options", "title", "facts", "named")
            several, loose = False, False
            # options that give the wanted amount beside another figure of the same measure (a rod's length range beside its
            # diameter) leave open which one the variant is sold by: such a fit is weak, so it ranks only when no listing
            # states the amount plainly
            mixed = all(self.amounts(options, requirement))
            for place in order:
                ranges = len(deferred)
                found = places[place]()
                if found and found < 0 and place in ("title", "facts") and one_states():
                    # facts that disagree: one fact about the measure still states the value, so a weak fit
                    self.weak_marks.add((key, requirement["property"], requirement["value"]))
                    return 1
                if found and found > 0 and unit_only and place in ("own", "named"):
                    # read only from a fact labelled with the unit: shops agree about half the time, so a weak fit
                    self.weak_marks.add((key, requirement["property"], requirement["value"]))
                    return 1
                if found:
                    return found
                if found == 0:
                    # a figure among several in the title or the loose facts states nothing; in the options or a range it still does
                    if place in ("options", "own") or len(deferred) > ranges:
                        several = True
                    else:
                        loose = True
            if bounded and not (several or listed):
                self.loose_among.add(loose_tag)
                return 1
            if loose and not (several or listed):
                self.loose_among.add(loose_tag)
                return 1
            if mixed and (several or listed or loose):
                self.weak_marks.add((key, requirement["property"], requirement["value"]))
            return max(deferred, default=1) if several or listed or loose else 0

        named_as = self.named_as.get((key, requirement["property"], requirement["value"]))
        if kind == "colour" and self.colour_family(requirement):
            # every colour read for the variant (options, else colour facts) must be the asked colour
            found, level = self.store_colours(key)
            if found:
                family = self.colour_family(requirement)
                if all(family in colours for colours in found):
                    return level
                # the asked colour's own word with no other basic colour beside it states it (warm white is white)
                said = word_list(lowered(self.variant_of(key).get("options"))) if self.colours_in(self.variant_of(key).get("options")) else \
                    [w for label, value in (page.get("facts") or {}).items() if "colo" in str(label).lower() for w in word_list(lowered(value))]

                def other_colour(w: str) -> bool:
                    colours = GLOSSARY.colours_of_word(w)
                    # a tone of its own (cream, pearl) is no second colour; a word filed under another basic colour is
                    return bool(colours) and family not in colours and not (colours == (w,) and GLOSSARY.near_colours.get(w))
                if family in said and not any(w != family and other_colour(w) for w in said):
                    return level
                # a tone of its own that shops sometimes file under the asked colour: eligible only when nothing fits plainly
                near = [w for w in word_list(lowered(self.variant_of(key).get("options"))) if family in GLOSSARY.near_colours.get(w, ())]
                if near:
                    self.weak_marks.add((key, requirement["property"], requirement["value"]))
                return 1 if near else -1
            if GLOSSARY.names_a_colour(options):
                return 0
            if not options.strip() and not any("colo" in str(label).lower() for label in page.get("facts") or {}):
                return 0
            # no colour word of the known list: judge by words like any other value
        if kind == "colour":
            wanted = self.forms(requirement)
            parts = [{singular(w) for reading in (lowered(part), closed_up(part)) for w in re.split(r"[\s()\[\]+]+", reading) if w}
                     for part in re.split(r"[/,;|]+", options)]
            # a hyphen between a colour and a code with a digit separates the colour from the seller's code
            parts = [part | {singular(piece) for w in part if "-" in w and re.search(r"\d", w) for piece in w.split("-") if piece} for part in parts]
            named = [part for part in parts if any(set(form.split()) <= part for form in wanted)]
            if named:
                # a part that also carries another known colour word names a different colour
                alone = any(not ((part & words) - value_words) and not self.other_words(part - value_words) for part in named)
                if all((part & words) - value_words for part in named):
                    return 0
                return 3 if alone and named_as not in ("among", "other") else 1
            # splitting on any other sign finds colours fused to text, which reads less plainly
            joined = [{singular(w) for reading in (lowered(part), closed_up(part)) for w in re.split(r"[^a-z0-9.\-]+", reading) if w}
                      for part in re.split(r"[/,;|]+", options)]
            if any(set(form.split()) <= part for form in wanted for part in joined):
                return 1
            if any(form.replace(" ", "") in lowered(options).replace(" ", "") for form in wanted):
                return -1           # fused inside a longer token: a code or another name, not this colour
            if stated:
                return 1 if options.strip() else 3
            before = self.took_back.get(lowered(requirement["value"]))
            if before and any(set(form.split()) <= part for form in self.forms(dict(requirement, value=before, written=[], alike=[])) for part in parts):
                return -1           # the variant shows the colour this requirement replaced
            alike = any(set(form.split()) <= part for form in self.forms(requirement, loose=True) for part in parts)
            if alike or named_as in ("only", "among"):
                return 1
            if options.strip():
                return -1
            return 1 if listed else 0

        if kind == "material":
            before = None if requirement.get("withdrawn") else self.took_back.get(lowered(requirement["value"]))
            if before and lowered(before) != lowered(requirement["value"]) and self.plain(key, dict(requirement, value=before, written=[], alike=[], withdrawn=True)) >= 2:
                return -1           # the listing still reads as the material this requirement replaced
            # materials match by family across material facts, title and options
            kin = GLOSSARY.material_words(requirement["value"])
            # only a fact named for the material states it; one filed under another name (a fabric, a type) does not
            own = [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if "mater" in lowered(label)]
            singles = [(label, self.entries(value)[0]) for label, value in own if len(self.entries(value)) == 1]
            lists = [(label, entry) for label, value in own if len(self.entries(value)) > 1 for entry in self.entries(value)]
            elsewhere = False
            stated = any(self.entry_says(entry, requirement, label) for label, entry in singles) or any(kin & set(entry.split()) for label, entry in singles)
            listed = any(self.entry_says(entry, requirement, label) for label, entry in lists) or any(kin & set(entry.split()) for label, entry in lists)
            # the own fact must be exactly the material; near spellings and blends are other entries
            exactly = any((self.entry_is(entry, requirement, label) or set(entry.split()) <= kin) and not re.search(r"[+&]", str(raw))
                          for (label, entry), raw in zip(singles, [value for label, value in own if len(self.entries(value)) == 1]))
            named = {singular(w) for w in word_list(f"{title} {options}")}
            # only a material fact settles which of two materials a title names
            filed = any(("mater" in label or "fabric" in label) and (self.entry_says(entry, requirement, label) or kin & set(entry.split()))
                        for label, entry in singles + lists)
            two = bool(kin & named) and any(other & named for other in GLOSSARY.other_material_words(kin))
            # the reader saw the value beside another material, with no material fact or options to decide
            two = two or (named_as == "among" and not own and not (kin & {singular(w) for w in word_list(options)}) and not self.says(options, requirement))
            if stated and exactly and (filed or not two):
                return 3
            if two and not filed:
                return 1
            if stated or listed or self.says(title, requirement) or self.says(options, requirement) or kin & named:
                return 2
            if named_as in ("among", "other"):
                # the reader sees the title and variant only: an 'among' needs a word of the value in the wording or the facts
                nameable = any(self.says(text, requirement) or self.says(text, requirement, loose=True) for text in (title, options, *(page.get("facts") or {}).values()))
                return (1 if nameable else 0) if named_as == "among" else -1
            contrary = bool(singles)
            # the reader's 'only' counts only when a seller's word for the material stands in the variant or the facts (it saw the title and variant, and marks a text with no such word 'only' too)
            if named_as == "only" and any(self.says(text, requirement, loose=True) for text in (options, *(page.get("facts") or {}).values())):
                return 1
            if self.says(title, requirement, loose=True):
                return 1
            if contrary:
                return -1
            return 1 if elsewhere else 0

        # a generic property: the fact must be the value itself, not merely contain its words
        if stated:
            return 3 if any(self.entry_is(entry, requirement, label) for label, entry in singles) else 1
        # a seller's synonym never states a listing's own fact value; spellings made of all the value's own words still do, but a
        # shortened form is a wider value ('mounted' for 'wall mounted'), which the store does not count as the value
        own_words = {singular(w) for w in word_list(closed_up(requirement["value"]))}
        spelled = dict(requirement, alike=[a for a in requirement.get("alike") or [] if {singular(w) for w in word_list(closed_up(a))} <= value_words
                                           and not {singular(w) for w in word_list(closed_up(a))} < own_words])
        if listed or any(self.entry_says(entry, spelled, label, loose=True) for label, entry in singles):
            return 1
        if own:
            if self.filed_alike(page, requirement):
                return 1
            # an own fact that only names a synonym or a broader class counts when another fact is exactly the value
            if self.filed_elsewhere(page, requirement) and any(self.entry_says(entry, requirement, label, loose=True) for label, entry in singles):
                return 1
            return -1
        if self.filed_elsewhere(page, requirement):
            return 1
        if related:
            return -1               # the shelf files this property as a fact but this listing lacks it
        if inferred:
            return 0
        return 1 if elsewhere or self.says(title, requirement) else 0

    def exact(self, key: tuple[str, str], requirement: dict) -> int:
        """Net score: own facts and options that are exactly the value add, ones stating another subtract."""
        page = self.counter.pages.get(key[0]) or {}
        options = str(self.variant_of(key).get("options") or "")
        score = 0
        for label, value in self.named_facts(page, requirement):
            entries = self.entries(value)
            if len(entries) == 1:
                bare = self.kind(requirement) == "amount" and self.unit_in_label(label, requirement) and self.bare_figure(entries[0], requirement)
                score += 1 if bare or self.entry_is(entries[0], requirement, label) else (0 if self.entry_says(entries[0], requirement, label) else -1)
        return score + int(self.states(options, requirement))

    @staticmethod
    def bare_figure(entry: str, requirement: dict) -> bool:
        number = re.search(r"\d+(?:\.\d+)?", requirement["value"])
        return bool(number) and bool(re.fullmatch(r"\d+(?:\.\d+)?", entry.strip())) and float(entry) == float(number.group(0))

    def filed_elsewhere(self, page: dict, requirement: dict) -> bool:
        """True when a fact outside the property's own labels has the value as its only entry."""
        mine = {label for label, _ in self.named_facts(page, requirement)}
        for label, value in (page.get("facts") or {}).items():
            entries = self.entries(value)
            if str(label) not in mine and len(entries) == 1 and self.entry_is(entries[0], requirement, str(label)):
                return True
        return False

    def filed_alike(self, page: dict, requirement: dict) -> bool:
        """True when a fact sharing a name word (other than "type") has the value as its only entry."""
        mine = {label for label, _ in self.named_facts(page, requirement)}
        wanted = self.name_words(requirement["property"]) - {"type"}
        for label, value in (page.get("facts") or {}).items():
            entries = self.entries(value)
            if (str(label) not in mine and wanted & self.name_words(label) and len(entries) == 1
                    and self.entry_is(entries[0], requirement, str(label))):
                return True
        return False

    def label_nearness(self, label: str, requirement: dict) -> tuple[int, int, int]:
        """Closeness of a label to the property name, as a tuple that compares higher when nearer."""
        wanted, have = self.name_words(requirement["property"]), self.name_words(label)
        shelf = self.name_words(self.named_shelf() or self.category or self.item)
        other = have - wanted
        departments = bool(other) and other <= shelf
        return (len(wanted & have) - (0 if departments else len(other)), int(departments), len(wanted & have))

    def nearest_label(self, key: tuple[str, str], requirement: dict) -> int:
        """1 when the nearest-named fact is the value, -1 when it differs, 0 on a tie or no evidence."""
        page = self.counter.pages.get(key[0]) or {}
        mine = {label for label, _ in self.named_facts(page, requirement)}
        wanted = self.name_words(requirement["property"])
        agree: tuple[int, int, int] | None = None
        differ: tuple[int, int, int] | None = None
        for label, value in (page.get("facts") or {}).items():
            label, entries = str(label), self.entries(value)
            if not entries:
                continue
            is_value = len(entries) == 1 and self.entry_is(entries[0], requirement, label)
            if not is_value and label not in mine and len(wanted & self.name_words(label)) < 2:
                continue
            near = self.label_nearness(label, requirement)
            if not is_value and len(entries) == 1 and self.entry_says(entries[0], requirement, label):
                is_value = True
            if is_value:
                agree = near if agree is None else max(agree, near)
            else:
                differ = near if differ is None else max(differ, near)
        if agree is None:
            return -1 if differ is not None else 0
        if differ is None:
            return 1
        return (agree > differ) - (differ > agree)

    def gainsaid(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when an own fact has a single entry that is not the value."""
        page = self.counter.pages.get(key[0]) or {}
        for label, value in self.named_facts(page, requirement):
            entries = self.entries(value)
            if len(entries) == 1 and not self.entry_says(entries[0], requirement, label):
                return True
        return False

    def level_needed(self, requirement: dict) -> int:
        """Minimum plain() level that counts as stated for this kind of property."""
        return 2 if self.kind(requirement) in ("amount", "material") else 3

    def settled(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when the page states the value at any level."""
        return self.plain(key, requirement) >= 1

    def row_score(self, key: tuple[str, str]) -> float:
        row = self.counter.rows.get(key) or {}
        title = stems(row.get("title"))
        score = 4.0 if key in self.counter.shelf else 0.0
        for requirement in self.requirements:
            need = stems(requirement["value"])
            others = [stems(form) for form in list(requirement.get("written") or []) + list(requirement.get("alike") or [])]
            if need and need <= title or any(other and other <= title for other in others):
                score += 3
            elif need & title:
                score += 1
        score += sum(1 for w in {singular(w) for w in self.item_words()} if w in title)
        if lowered(row.get("title")) in self.kin_titles() or lowered(row.get("title")) in self.probed:
            score += 20
        elif any(query in self.sibling_sent and place < 5 for query, place in self.counter.found_by.get(key) or []):
            score += 20             # top hit of a search built from a seen listing's title
        elif "-" in key[1] and key[1].rsplit("-", 1)[0] in {k[1].rsplit("-", 1)[0] for k in self.verdicts if "-" in k[1] and self.fits_words(k)}:
            score += 20
        return score + (50 if self.listed and key in self.listed else 0)

    def search_place(self, key: tuple[str, str], spelled: list[set[str]]) -> int:
        """Best rank of the row in searches carrying every required value in some spelling; 10 if none."""
        best = 10
        for query, place in self.counter.found_by.get(key) or []:
            said = {singular(w) for w in word_list(closed_up(query))}
            if place < best and all(any(set(form.split()) <= said for form in forms) for forms in spelled):
                best = place
        return best

    def spellings(self, requirement: dict) -> set[str]:
        found = self.forms(requirement) | self.forms(requirement, loose=True)
        return (found | {" ".join(singular(w) for w in word_list(closed_up(w))) for w in self.store_spellings(requirement)}) - {""}

    def to_open(self, limit: int, allowance: int | None = None, since: int = 0, worth: float = 0.0) -> list[dict]:
        allowance = self.open_room if allowance is None else allowance
        unopened = [k for k in self.counter.row_order if k[0] not in self.counter.pages and self.counter.shown_at.get(k, 0) >= since
                    and (self.affordable(k) or self.just_over(k, OPEN_REACH)) and (worth <= 0 or self.row_score(k) >= worth)]
        if self.listed:
            unopened = [k for k in self.listed if k[0] not in self.counter.pages] + [k for k in unopened if k in self.listed]
        # rows first shown after the latest change go first: later searches carry the current values
        fresh = (lambda k: self.counter.shown_at.get(k, 0) >= self.changed_at) if self.changed_at else (lambda k: False)
        # a row just over the limit loses 2 points: it can be named but not bought
        spelled = [self.spellings(r) for r in self.requirements]
        query_first = bool(self.counter.cart and self.gone)
        def opening_order(key: tuple[str, str]) -> tuple:
            words = -(self.row_score(key) - (0 if self.affordable(key) else 2))
            place = self.search_place(key, spelled)
            return (not fresh(key), place, words) if query_first else (not fresh(key), words, place)
        ranked = sorted(dict.fromkeys(unopened), key=opening_order)
        ids = list(dict.fromkeys(k[0] for k in ranked))[: max(0, min(limit, allowance - len(self.counter.pages)))]
        if self.counter.has("compare"):
            return [act("compare", product_ids=ids[i:i + OPEN_BATCH]) for i in range(0, len(ids), OPEN_BATCH)]
        return [act("view", product_id=i) for i in ids]

    def candidates(self) -> list[tuple[str, str]]:
        out = []
        any_shelved = any(self.in_category(p) for p in self.counter.pages.values())
        for product_id, page in self.counter.pages.items():
            if any_shelved and not self.in_category(page):
                continue
            for variant in page.get("variants") or []:
                key = (product_id, str(variant.get("sku")))
                if (self.affordable(key) or self.just_over(key)) and (not self.listed or key in self.listed):
                    out.append(key)
        return out

    def card(self, number: int, key: tuple[str, str]) -> str:
        page = self.counter.pages[key[0]]
        named_words = {w for r in self.requirements for w in self.name_words(r["property"])}
        value_words = {w for r in self.requirements for w in stems(r["value"])}
        close, other = [], []
        for label, value in (page.get("facts") or {}).items():
            if self.name_words(label) & named_words or stems(value) & value_words:
                close.append(f"{label} = {str(value)[:110]}")
            else:
                other.append(f"{label} = {str(value)[:36]}")
        facts = "; ".join(close + other[:5])
        for position, requirement in enumerate(self.requirements, start=1):
            named = self.named_facts(page, requirement)
            if named:
                facts += f" || the fact named for requirement {position}: " + "; ".join(f"{label} = {value[:110]}" for label, value in named)
        price = (self.counter.stock.get(key) or {}).get("price")
        return (f"[{number}] title: {str(page.get('title') or '')[:150]} | options: {self.variant_of(key).get('options') or '-'} | price: {price} | "
                f"category: {' > '.join(str(x) for x in (page.get('category_path') or [])[-2:])} | brand: {page.get('brand') or '-'} | facts: {facts or '-'}")

    def shelf_kind_word(self, r: dict) -> bool:
        """A stated value naming one kind of a shelf that joins several (levels & measuring tape: 'level')."""
        kinds = [set(label_key(part).split()) for part in re.split(r"\s*(?:&|,|/|\band\b)\s*", lowered(self.named_shelf()))
                 if label_key(part).strip()]
        words = set(label_key(r["value"]).split())
        return bool(words and len(kinds) >= 2 and any(words <= kind for kind in kinds) and not all(kind <= words for kind in kinds))

    def judge(self) -> None:
        """Gives each unjudged candidate a verdict from the page's own words."""
        shelf_words = set(label_key(self.named_shelf()).split())

        def the_shelf_itself(r: dict) -> bool:
            # a kind word picks that kind of the shelf, until nothing fits with it (a listing need not say the word)
            if self.shelf_kind_word(r) and not self.kind_word_released:
                return False
            words = set(label_key(r["value"]).split())
            return bool(r.get("stated") and shelf_words and words <= shelf_words)
        self.requirements = [r for r in self.requirements if not the_shelf_itself(r)]
        self.opening = [r for r in self.opening if not the_shelf_itself(r)]
        self.name_check()
        stamp = json.dumps([self.requirements, self.priority, self.lenient, len(self.named_as)], sort_keys=True)
        if stamp != self.judged_under:
            self.verdicts, self.judged_under = {}, stamp
        for key in self.candidates() + [k for k in self.counter.cart if self.held(k) and k[0] in self.counter.pages]:
            if key not in self.verdicts:
                in_shelf = self.in_category(self.counter.pages[key[0]])
                met = [self.settled(key, r) or (self.lenient and self.plain(key, r) >= 1) for r in self.requirements]
                self.verdicts[key] = {"kind_ok": in_shelf, "met": met, "by": "words"}

    def judged_marks(self, answer: dict, text: str) -> tuple[list[str], list[dict]]:
        """Turns the reader's answer into mark strings and proofs; a quote must occur on the card."""
        cards = {int(m.group(1)): m.group(0) for m in re.finditer(r"^\[(\d+)\] .*$", text, re.M)}
        if not isinstance(answer.get("listings"), list):
            old = answer.get("marks")
            return (re.split(r"[\n;,]+", old) if isinstance(old, str) else (old or [])), [p for p in answer.get("proof") or [] if isinstance(p, dict)]
        marks, proofs = [], []
        for item in answer["listings"]:
            if not isinstance(item, dict) or not isinstance(item.get("n"), int) or item["n"] not in cards:
                continue
            card = cards[item["n"]]
            seen = " ".join(word_list(card))
            letters, where, said = "", [], []
            for check in item.get("checks") or []:
                quoted = str(check.get("words") or "") if isinstance(check, dict) else ""
                if " = " in quoted:
                    quoted = quoted.split(" = ", 1)[1].split(";")[0]
                words = " ".join(word_list(quoted))
                met = bool(words) and isinstance(check, dict) and check.get("met") is True and f" {words} " in f" {seen} "
                letters += "Y" if met else "N"
                said.append(quoted.strip())
                where.append(self.place_of(card, words) if met else "")
            marks.append(f"{item['n']} {str(item.get('kind') or 'K').strip().upper()[:1] or 'K'} {letters}")
            if letters and set(letters) == {"Y"}:
                proofs.append({"n": item["n"], "where": where, "words": said, "rank_value": item.get("rank_value")})
        return marks, proofs

    @staticmethod
    def place_of(card: str, words: str) -> str:
        """Name of the card part (title, options or fact label) that contains the words."""
        parts = {}
        for part in card.split(" | "):
            label, _, value = part.partition(": ")
            parts[label.split("] ")[-1]] = value
        for label in ("title", "options"):
            if f" {words} " in f" {' '.join(word_list(parts.get(label, '')))} ":
                return label
        for fact in parts.get("facts", "").split(" || ")[0].split("; "):
            label, _, value = fact.partition(" = ")
            if value and f" {words} " in f" {' '.join(word_list(value))} ":
                return label.strip()
        return ""

    def ask_reader(self) -> None:
        """Sends the nearest misses to the reader, who may spot a synonym or another unit."""
        open_keys = [k for k in self.verdicts if self.affordable(k) and self.verdicts[k].get("by") == "words" and self.verdicts[k].get("kind_ok")
                     and not self.fits_words(k) and not any(self.plain(k, r) == -1 for r in self.requirements)]
        open_keys.sort(key=lambda k: -sum(self.plain(k, r) for r in self.requirements))
        batch = open_keys[:JUDGE_CARDS]
        if not batch or self.judged_count >= self.judge_room:
            return
        self.judged_count += len(batch)
        wanted = "\n".join(f"{i}. {r['property']}: {r['value']}" for i, r in enumerate(self.requirements, start=1)) or "(none beyond the kind of thing)"
        text = (f"The shopper wants: {self.item}\nRequirements, in order:\n{wanted}\n"
                + (f"Priority between fitting items: {self.priority}\n" if self.priority else "")
                + "\nListings:\n" + "\n".join(self.card(i, key) for i, key in enumerate(batch, start=1)))
        answer = self.reader.fill(JUDGE_GUIDE, text, JUDGE_TOOL, 2600) or {}
        marks, proofs = self.judged_marks(answer, text)
        for mark in marks:
            found = re.match(r"\s*\[?(\d+)\]?\W+([KkXx])\W*([YyNn\s,]*)", str(mark))
            if not found or not 1 <= int(found.group(1)) <= len(batch):
                continue
            key = batch[int(found.group(1)) - 1]
            said = [x in "Yy" for x in re.findall(r"[YyNn]", found.group(3))]
            said += [False] * (len(self.requirements) - len(said))
            # the reader's yes covers wording differences only, never an amount or a colour
            met = [self.settled(key, r) or (said[i] and self.plain(key, r) != -1 and not re.search(r"\d", r["value"]) and self.kind(r) != "colour")
                   for i, r in enumerate(self.requirements)]
            self.verdicts[key] = {"kind_ok": found.group(2) in "Kk", "met": met, "by": "reader"}
        for key in batch:
            if self.verdicts[key].get("by") == "words":
                self.verdicts[key]["by"] = "reader"      # each listing goes to the reader once
        for proof in proofs:
            if isinstance(proof, dict) and isinstance(proof.get("n"), int) and 1 <= proof["n"] <= len(batch):
                self.verdicts[batch[proof["n"] - 1]].update({k: proof.get(k) for k in ("where", "words", "rank_value")})
        self.note(f"reader judged {len(batch)}: " + " | ".join(str(m)[:12] for m in marks)[:260])
        self.add_queries(answer.get("queries") or [])

    def fits_words(self, key: tuple[str, str]) -> bool:
        verdict = self.verdicts.get(key) or {}
        met = verdict.get("met") or []
        return (bool(verdict.get("kind_ok")) and len(met) >= len(self.requirements) and all(met[: len(self.requirements)])
                and not self.unmentioned(key))

    def unmentioned(self, key: tuple[str, str]) -> bool:
        """True when the listing nowhere names a stated word value: none of its words, and none of the forms the reader gave,
        in the title, the variant's options or the fact values. Orders like that fail the request in real races (67 of 69)."""
        page = self.counter.pages.get(key[0]) or {}
        options = [v.get("options") for v in page.get("variants") or [] if v.get("sku") == key[1]]
        text = " ".join([lowered(page.get("title"))] + [lowered(o) for o in options] + [lowered(v) for v in (page.get("facts") or {}).values()])
        said = {singular(w) for w in word_list(text)}
        for requirement in self.requirements:
            if not requirement.get("stated") or re.search(r"\d", requirement["value"]):
                continue
            words = word_list(requirement["value"])
            words = [w for w in words if len(w) >= 3] or words
            if not words or any(any(same_word(singular(w), s) for s in said) for w in words):
                continue
            # a seller's synonym stands for a colour (the store files colour names by family), not for another word value:
            # a listing naming only a synonym or a narrower kind of it does not meet it; close spellings still count
            loose = self.forms(requirement, loose=True)
            if self.kind(requirement) != "colour":
                loose = {form for form in loose if SequenceMatcher(None, form, lowered(requirement["value"])).ratio() >= 0.75}
            forms = [form.split() for form in self.forms(requirement) | loose]
            if not any(form and all(any(same_word(w, s) for s in said) for w in form) for form in forms):
                return True
        return False

    def weak(self, key: tuple[str, str]) -> bool:
        """True when some requirement now in force reads the variant only weakly."""
        return any((key, r["property"], r["value"]) in self.weak_marks for r in self.requirements)

    def fits(self, key: tuple[str, str]) -> bool:
        if not self.fits_words(key) or not self.affordable(key):
            return False
        page = self.counter.pages.get(key[0]) or {}
        shelved = self.in_category(page) or not any(self.in_category(p) for p in self.counter.pages.values())
        brand = not self.brand or set(word_list(self.brand)) <= set(word_list(page.get("brand")))
        return shelved and brand

    def ranked(self) -> list[tuple[str, str]]:
        """Fitting listings, best first: by plainness and price, or by expected value of the priority."""
        higher = self.more_is_better()
        by_price = self.priced_priority()
        by_figure = bool(self.priority) and not by_price
        fitting = [k for k in self.verdicts if self.fits(k)]
        # a fit that rests on a weak reading (a tone only near the asked colour, a bare fact figure) stands only when nothing fits plainly
        plain_fits = [k for k in fitting if not self.weak(k)]
        if plain_fits:
            fitting = plain_fits

        def number(key: tuple[str, str]) -> float | None:
            value = self.figure(key)
            return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

        self.unnamed_ok = False
        figures = {k: number(k) for k in fitting} if by_figure else {}
        if figures and all(v is None for v in figures.values()):
            # no listing has a figure where a store counts one, so figures from any fact are allowed
            self.unnamed_ok = True
            figures = {k: number(k) for k in fitting}
        trust = {k: self.trust(k) for k in fitting}
        fixed = self.fixed_figure() if by_figure else None
        if fixed is not None and any(v is not None and abs(v - fixed) < 1e-9 for v in figures.values()):
            # a fixed amount that some listing meets demotes listings with a different amount
            for key in fitting:
                if figures[key] is not None and abs(figures[key] - fixed) >= 1e-9:
                    trust[key] = round(trust[key] * FAINT_FIT, 4)

        # a figure standing alone is trusted fully; one inside a longer measurement or among several is not
        # (so is a figure on a page whose facts give the measure as figures that disagree, or only as a bound)
        weight = {k: (1.0 if self.figure_stated(k, figures[k]) and not self.doubtful_figure(k) else UNSURE_FIT)
                  for k in fitting if figures.get(k) is not None}
        if by_figure:
            figures = self.inch_both_ways(figures, higher)
        named: dict[str, tuple[float, float]] = {}
        shared: dict[str, tuple] = {}
        for k in weight:
            title = lowered((self.counter.pages.get(k[0]) or {}).get("title")) or k[0]
            value = figures[k] if higher else -figures[k]
            if title not in named or (value, trust[k] * weight[k]) > named[title]:
                named[title] = (value, trust[k] * weight[k])
                shared[title] = self.doubt(k, trust[k])
        rivals = sorted(named.items(), key=lambda item: -item[1][0])
        # plainly stated listings sort ahead of weakly stated ones with bigger figures
        sure = {k for k in fitting if trust[k] >= SURE_FIT - 1e-9}

        def standing(key: tuple[str, str]) -> float:
            """Expected share of the best figure this listing brings by the priority, if it fits."""
            own = lowered((self.counter.pages.get(key[0]) or {}).get("title")) or key[0]
            mine = None if figures[key] is None else (figures[key] if higher else -figures[key])
            expected, left = 0.0, 1.0
            mine_doubt = self.doubt(key, trust[key])
            counted: set = set()
            for title, (value, chance) in rivals:
                if title == own or (mine is not None and value <= mine):
                    continue
                if shared.get(title) is not None:
                    # listings unsure for the same reason stand or fall together, so only the best counts as a rival
                    if shared[title] in counted:
                        continue
                    counted.add(shared[title])
                    if shared[title] == mine_doubt:
                        chance = 1.0
                if mine is not None and chance > 0:
                    share = (mine / value) if higher else (value / mine)
                    expected += left * chance * max(0.0, min(1.0, share))
                left *= 1.0 - chance
            if mine is None:
                return left
            # if its figure is not its own after all, it ranks like a listing with no figure
            none = 1.0
            counted = set()
            for title, (_, chance) in rivals:
                if title != own:
                    if shared.get(title) is not None:
                        if shared[title] in counted:
                            continue
                        counted.add(shared[title])
                    none *= 1.0 - chance
            return (expected + left) * weight[key] + (1.0 - weight[key]) * none

        def order(key: tuple[str, str]) -> tuple:
            price = (self.counter.stock.get(key) or {}).get("price") or 0.0
            plainly = sum(self.plain(key, r) for r in self.requirements) + sum(self.exact(key, r) for r in self.requirements)
            twin = lowered((self.counter.pages.get(key[0]) or {}).get("title")) in self.lost_titles
            rest = (0 if self.firm(key) else 1, 0 if self.solid(key) else 1, 0 if self.verdicts[key].get("by") == "words" else 1, -self.literal(key), -plainly,
                    0 if twin else 1, price)
            if by_price:
                return (0, -trust[key], price) + rest
            if not by_figure:
                return (0, -trust[key]) + rest
            value = figures[key]
            worth = trust[key] * standing(key)
            # equal worth: the surer fit first, then the listing whose options state the figure
            # (a figure glued to a quote mark or an escape, 11.6\u201chp, is not stated in the options the way a figure with its unit is)
            in_options = value is not None and any(abs(float(n) - value) < 1e-9 for n in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)(?!\d|\.\d|\s?[\"\u201d\u201c\u2033'\u2019\\])", str(self.variant_of(key).get("options") or "")))
            # a sure fit with no figure leads only when no rival states one
            ahead = key in sure and (value is not None or not rivals)
            # at an equal figure, one written with its unit goes ahead of one that is only a bare number under a fact label
            # (a reader that needs the unit beside the number finds no figure at all in the bare one)
            return (0, 0 if ahead else 1, -round(worth, 6), 1 if value is not None and self.doubtful_figure(key) else 0,
                    0 if self.worded(key) else 1, 1 if value is None else 0, -trust[key],
                    -((value if higher else -value) if value is not None else 0.0), 1 if value is not None and self.figure_bare(key) else 0,
                    0 if in_options else 1) + rest

        ranked = sorted(fitting, key=order)
        if (self.soft_brands or self.prefer_said) and not self.brand:
            # fits of a brand the request prefers go first, in their own order
            ranked = [k for k in ranked if self.of_soft_brand(k)] + [k for k in ranked if not self.of_soft_brand(k)]
        return ranked

    def lengths_written(self, key: tuple[str, str]) -> set[str]:
        """The units of length the listing writes after a number in its title, its variant's options or its facts."""
        page = self.counter.pages.get(key[0]) or {}
        texts = [page.get("title"), self.variant_of(key).get("options")] + [v for label, v in (page.get("facts") or {}).items() if "descri" not in str(label)]
        out = set()
        for text in texts:
            for m in re.finditer(r"(?<![a-z0-9.])\d+(?:\.\d+)?\s?([a-z]+|\"|\u201d|\u2033)(?![a-z0-9])", lowered(text)):
                word = GLOSSARY.unit_named("inch") if not m.group(1).isalpha() else self.unit_spelled(m.group(1))
                if GLOSSARY.unit_quantity.get(word) == "length":
                    out.add(word)
        return out

    def inch_both_ways(self, figures: dict, higher: bool) -> dict:
        """The figures with every inch-only figure replaced, when the other fits give the length in another unit, by the
        lower of its converted value and its bare number read in that unit (the unit the other fits use most): an inch
        figure ranks higher only when it wins both ways."""
        unit = self.unit_spelled(self.counted_unit())
        inch = GLOSSARY.unit_named("inch")
        if not unit or GLOSSARY.unit_quantity.get(unit) != "length" or not GLOSSARY.unit_size.get(inch) or not GLOSSARY.unit_size.get(unit):
            return figures
        written = {k: self.lengths_written(k) for k, v in figures.items() if v is not None}
        inch_only = {k for k, units in written.items() if units == {inch}}
        other = Tally(u for k, units in written.items() if k not in inch_only for u in units if u != inch and GLOSSARY.unit_size.get(u))
        if not inch_only or not other:
            return figures
        metric = other.most_common(1)[0][0]
        size = {name: GLOSSARY.unit_size[name][1] for name in (inch, unit, metric)}
        out = dict(figures)
        for k in inch_only:
            inches = figures[k] * size[unit] / size[inch]
            read = (inches * size[inch] / size[metric], inches)        # converted, and the bare number taken in the other unit
            worse = min(read) if higher else max(read)
            out[k] = round(worse * size[metric] / size[unit], 6)
        if out != figures:
            self.note(f"inch figures read both ways against {metric}: " + ", ".join(f"{figures[k]:g}->{out[k]:g}" for k in sorted(inch_only) if out[k] != figures[k])[:200])
        return out

    def doubtful_figure(self, key: tuple[str, str]) -> bool:
        """True when the page's facts state the priority's measure only as a bound, or with figures that disagree."""
        unit = self.unit_spelled(self.counted_unit())
        if not unit:
            return False
        measure = GLOSSARY.listing_units(unit) or {}
        figures, bounded = set(), False
        for label, value in ((self.counter.pages.get(key[0]) or {}).get("facts") or {}).items():
            if "descri" in str(label):
                continue
            for found in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", lowered(value)):
                word = self.unit_spelled(found.group(2))
                size = 1.0 if word == unit else measure.get(word)
                if size:
                    figures.add(round(float(found.group(1)) * size, 6))
                    bounded = bounded or bool(BOUNDED.search(lowered(value)))
        return bool(figures) and (bounded or max(figures) > 1.05 * min(figures))

    def figure_bare(self, key: tuple[str, str]) -> bool:
        """True when the listing's priority figure is only a bare number under a fact label named by the unit."""
        unit = self.unit_spelled(self.counted_unit())
        return bool(unit) and bool(self.bare_only.get((unit, key, self.priority, False)))

    def literal(self, key: tuple[str, str]) -> int:
        """How many required amounts the listing writes exactly as the request does - the figure next to the same unit word
        (1kg for 1 kg; not 1kilo or 50gms) - in its title, the variant's options or its facts."""
        page = self.counter.pages.get(key[0]) or {}
        text = " ".join([lowered(page.get("title")), lowered(self.variant_of(key).get("options"))] + [lowered(v) for v in (page.get("facts") or {}).values()])
        count = 0
        for requirement in self.requirements:
            written = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([a-z]+)\s*", lowered(requirement["value"]))
            if written and re.search(rf"(?<![\d.]){re.escape(written.group(1))}\s?{re.escape(written.group(2))}(?![a-z])", text):
                count += 1
        return count

    def worded(self, key: tuple[str, str]) -> bool:
        """True when every required material is written out as that very word in the listing's title, options or facts, or is named by its own material fact."""
        page = self.counter.pages.get(key[0]) or {}
        text = " ".join([str(page.get("title") or ""), str(self.variant_of(key).get("options") or "")] + [str(v) for v in (page.get("facts") or {}).values()])
        have = {singular(w) for w in word_list(lowered(text))}
        # (a lone material fact naming a kind of the material, abs for plastic, states it as plainly as the word itself; a list of materials or a title beside a contrary fact does not)
        own = {singular(w) for label, value in (page.get("facts") or {}).items() if "mater" in lowered(label) and len(self.entries(value)) == 1 for w in word_list(lowered(str(value)))}
        return all({singular(w) for w in word_list(lowered(r["value"]))} <= have or bool(own & GLOSSARY.material_words(r["value"]))
                   for r in self.requirements if self.kind(r) == "material")

    def doubt(self, key: tuple[str, str], trust: float) -> tuple | None:
        """Plainness per requirement plus rounded trust; None when the listing surely fits."""
        if trust >= SURE_FIT - 1e-9:
            return None
        return (tuple(self.plain(key, r) for r in self.requirements), round(trust, 3))

    def counted_unit(self) -> str:
        if re.search(r"\bpieces?\b", lowered(self.priority)) and not self.sized_priority():
            return GLOSSARY.unit_named("piece")
        return self.own_unit(self.unit_word((re.findall(r"[a-z]+", lowered(self.figure_unit)) or [""])[0]))

    def sized_priority(self) -> bool:
        """True when the unit reader's own term for the priority opens with a measured quantity (length, weight, volume, time), whatever nouns the priority holds."""
        return any(w in {kind for kind, size in GLOSSARY.unit_size.values() if size} for w in word_list(self.figure_quantity)[:2])

    def own_unit(self, unit: str) -> str:
        """Swap a unit of the wrong measure for the one the shelf's fact labels end in, else the one its listings write most."""
        said = word_list(self.figure_quantity)
        quantity = said[0] if said and (len(said) == 1 or said[0] in {singular(w) for w in word_list(self.priority)}) else ""
        if not unit or not quantity or GLOSSARY.unit_quantity.get(self.unit_spelled(unit)) == quantity:
            return unit
        stamp = (unit, quantity, len(self.counter.pages) // 25)
        if stamp not in self.unit_fixes:
            ends = Tally(self.unit_spelled(words[-1]) for page in self.counter.pages.values() for label in page.get("facts") or {}
                         for words in [word_list(str(label).replace("_", " "))] if words)
            own = [name for name, _ in ends.most_common() if GLOSSARY.unit_quantity.get(name) == quantity]
            if not own:
                # no fact label ends in one: the unit of the quantity that the options and titles write after a number most often
                written = Tally(self.unit_spelled(m.group(1)) for page in self.counter.pages.values()
                                for text in [page.get("title")] + [v.get("options") for v in page.get("variants") or []]
                                for m in re.finditer(r"(?<![a-z0-9.])\d+(?:\.\d+)?\s?([a-z]+)(?![a-z0-9])", lowered(text)))
                own = [name for name, _ in written.most_common() if GLOSSARY.unit_quantity.get(name) == quantity]
            self.unit_fixes[stamp] = own[0] if own else unit
        return self.unit_fixes[stamp]

    def counted_figure(self, key: tuple[str, str], unnamed: bool = False) -> tuple[bool, float | None]:
        """Return (settled, figure) as the store counts it: the variant's options, then the facts, then the title."""
        unit = self.unit_spelled(self.counted_unit())
        if not unit:
            return (False, None)
        stamp = (unit, key, self.priority, unnamed)
        if stamp in self.counted_cache:
            return self.counted_cache[stamp]
        page = self.counter.pages.get(key[0]) or {}
        measure = GLOSSARY.listing_units(unit)
        named = {self.unit_spelled(singular(w)) for w in word_list(self.priority) if len(w) >= 4}

        def written(text: Any) -> list[float]:
            # a number after any mark but a letter, digit or point, followed by a unit and then any mark but a letter or
            # digit (a number glued to a letter, 6x14mm or 5in1, is unread); a pack is one piece
            out: list[float] = []
            for m in re.finditer(r"(?<![^\W_])(?<!\.)(\d+(?:\.\d+)?)\)?\s*([a-z]+|\")(?![^\W_])", str(text or "").lower()):
                raw = m.group(2)
                word = GLOSSARY.unit_named("inch") if raw == '"' else unit if unit == GLOSSARY.unit_named("piece") and raw in ("pack", "packs") else self.unit_spelled(raw)
                if word == unit or (unit == GLOSSARY.unit_named("piece") and self.same_unit(word, unit)):      # (pcs and pieces are one unit, though a glossary may file them apart)
                    out.append(float(m.group(1)))
                elif word in measure:
                    out.append(round(float(m.group(1)) * measure[word], 6))
                elif (word.endswith(unit) or unit.endswith(word)) and self.scaled(word, unit, any_step=True):
                    out.append(round(float(m.group(1)) * (self.scaled(word, unit, any_step=True) or 0.0), 6))
            return out

        def own(label: str) -> bool:
            # label names the priority or ends in its unit; length units are excluded as widths use them too
            if re.search(r"brand|model|serial|code|version|sku", label, re.I):
                return False
            words = word_list(label.replace("_", " "))
            ends_in_unit = bool(words) and self.unit_spelled(words[-1]) in (measure or {unit: 1.0}) and GLOSSARY.unit_quantity.get(unit) != "length"
            return "descri" not in label and (bool(named & {self.unit_spelled(singular(w)) for w in words}) or ends_in_unit)

        places = []
        bare_used = False
        # the facts are one place: every amount written with its unit counts, and different amounts leave it untold
        pooled: list[float] = []
        written_fact = False
        for label, fact in (page.get("facts") or {}).items():
            if "descri" in str(label) or re.search(r"model|sku", lowered(label)):
                continue        # a model or SKU code is no measure
            found = written(fact)
            words = word_list(str(label).replace("_", " "))
            bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
            size = self.bare_label_size(words, unit, measure)
            if not found and bare and size:
                found = [round(float(bare.group(1)) * size, 6)]
                bare_used = True
            elif found:
                written_fact = True
            pooled += found
        bare_used = bare_used and not written_fact
        if pooled:
            places.append(pooled)
        if unnamed and not places:
            for label, fact in (page.get("facts") or {}).items():
                found = written(fact) if "descri" not in str(label) else []
                if found and max(found) <= 1.05 * min(found):
                    places.append(found)
                    break
        options, title = written(self.variant_of(key).get("options")), written(page.get("title"))
        # the variant's own options speak first, then the facts, then the title
        places = [options] + places + [title]
        # a bare number under a label is the listing's figure only by the label; neither the options nor the title write it with its unit
        self.bare_only[stamp] = bare_used and not options and not title
        answer: tuple[bool, float | None] = (False, None)
        listed: list[float] = []
        for found in places:
            if not found:
                continue
            low, high = min(found), max(found)
            single = high <= 1.05 * low
            if not single and not listed:
                # a place listing several sizes cannot tell which one this variant is; the options may
                listed, answer = found, (True, None)
                continue
            if listed and single and any(abs(low - size) <= 0.05 * size for size in listed):
                answer = (True, low)
            elif not listed:
                answer = (True, low if single else None)
            break
        self.counted_cache[stamp] = answer
        return answer

    def figure_stated(self, key: tuple[str, str], value: float) -> bool:
        """True when the figure stands alone on the page with its unit; an unknown unit passes."""
        unit = self.counted_unit()
        if not unit:
            return True
        settled, counted = self.counted_figure(key, unnamed=self.unnamed_ok)
        if settled:
            return counted is not None and abs(counted - float(value)) < 1e-9

        def alike(found: str) -> bool:
            return self.same_unit(found, unit)

        def stands_in(text: Any) -> bool | None:
            """True if the value is the only figure in the unit in the text; None when there is no figure."""
            found = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", lowered(text))]
            same = {number for number, word in found if alike(word)}
            if same:
                return same == {float(value)}
            other = [word for number, word in found if number == float(value) and self.scaled(self.unit_word(word), unit, any_step=True)]
            if other:
                return len({number for number, word in found if word == other[0]}) == 1
            # figures in other units of the same measure (cm for inches) state the value once converted
            converted = self.converted_figures(found)
            if any(abs(c - float(value)) <= 1e-6 * max(1.0, c) for c in converted):
                return len(converted) == 1
            return None
        options, title = self.variant_of(key).get("options"), (self.counter.pages.get(key[0]) or {}).get("title")
        for text in (options, title):
            stated = stands_in(text)
            if stated is not None:
                return stated
        # no standalone figure: it came from a fact, accepted only with its unit or under a label naming it
        spelled = self.unit_spelled(unit)
        measure = GLOSSARY.listing_units(spelled)
        for label, fact in ((self.counter.pages.get(key[0]) or {}).get("facts") or {}).items():
            if "descri" in str(label) or re.search(r"model|sku", lowered(label)):
                continue        # a model or SKU code is no measure
            if stands_in(fact) is True:
                return True
            bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
            size = self.bare_label_size(word_list(str(label).replace("_", " ")), spelled, measure)
            if bare and size and abs(float(bare.group(1)) * size - float(value)) <= 1e-6 * max(1.0, float(value)):
                return True
        return False

    def bounded_figure(self, key: tuple[str, str], value: float) -> bool:
        """Whether this comparison value occurs as a bound in its own measure."""
        unit = self.unit_spelled(self.counted_unit())
        if not unit:
            return False
        measure = GLOSSARY.listing_units(unit)
        page = self.counter.pages.get(key[0]) or {}
        texts = list((page.get("facts") or {}).items())
        texts += [("", self.variant_of(key).get("options")), ("", page.get("title"))]
        for label, text in texts:
            text = lowered(text)
            bounds = [match.span() for match in BOUNDED.finditer(text)]
            if not bounds:
                continue
            words = word_list(str(label).replace("_", " "))
            implied = self.unit_spelled(words[-1]) if words else ""
            for match in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*([a-z]+)?", text):
                if not any(start < match.end(1) and match.start(1) < end for start, end in bounds):
                    continue
                word = self.unit_spelled(match.group(2)) if match.group(2) else implied
                scale = 1.0 if word == unit else measure.get(word)
                if scale and abs(float(match.group(1)) * scale - value) <= 1e-6 * max(1.0, abs(value)):
                    return True
        return False

    def bare_label_size(self, words: list[str], unit: str, measure: dict) -> float | None:
        """The factor turning a bare number under a fact label into the ranking unit, when the store reads one there: the label
        ends in a unit of the ranking measure (power_w, capacity_l), and the measure is neither a length nor a piece count,
        which the store never reads from a bare number under a label."""
        if not words or not unit or len(words[-1]) > 4:
            return None
        if GLOSSARY.unit_quantity.get(unit) in ("length", "count") or unit == GLOSSARY.unit_named("piece"):
            return None
        own = self.unit_spelled(words[-1])
        return 1.0 if own == unit else measure.get(own)

    def converted_figures(self, found: list[tuple[float, str]]) -> set[float]:
        """The figures of (number, unit word) pairs written in another unit of the priority's measure, in the priority's unit."""
        unit = self.unit_spelled(self.counted_unit())
        measure = GLOSSARY.listing_units(unit) if unit else {}
        out = set()
        for number, word in found:
            spelled = self.unit_spelled(word)
            if spelled and spelled != unit and spelled in measure:
                out.add(round(number * measure[spelled], 6))
        return out

    def reader_converted(self, key: tuple[str, str], value: float) -> float | None:
        """A reader's figure that the page writes in another unit of the same measure, in the priority's unit; None unless
        that is the one such figure the page's options, title and facts give for it."""
        page = self.counter.pages.get(key[0]) or {}
        texts = [self.variant_of(key).get("options"), page.get("title")] + [v for label, v in (page.get("facts") or {}).items() if "descri" not in str(label)]
        found = [(float(m.group(1)), m.group(2)) for text in texts
                 for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", lowered(text)) if float(m.group(1)) == float(value)]
        converted = self.converted_figures(found)
        return converted.pop() if len(converted) == 1 else None

    def fixed_figure(self) -> float | None:
        """The amount a requirement fixes in the unit of the priority's figures, if any."""
        unit = self.unit_word((re.findall(r"[a-z]+", lowered(self.figure_unit)) or [""])[0])
        if not unit:
            return None
        for requirement in self.requirements:
            for form in self.forms(requirement):
                for found in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form):
                    if self.unit_word(found.group(2)) == unit:
                        return float(found.group(1))
        return None

    def trust(self, key: tuple[str, str]) -> float:
        worth = 1.0
        for requirement in self.requirements:
            worth *= self.reliance(key, requirement)
        return round(worth, 4)

    def reliance(self, key: tuple[str, str], requirement: dict) -> float:
        """How far one stated value can be relied on, given where the page states it."""
        level, kind = self.plain(key, requirement), self.kind(requirement)
        if level < 0:
            return AGAINST_FIT
        if kind == "fact":
            nearest = self.nearest_label(key, requirement)
            if level >= 3:
                # a long list of entries weakens any single value in it
                crowd = max((len(self.entries(value)) for _, value in self.named_facts(self.counter.pages.get(key[0]) or {}, requirement)), default=1)
                share = min(1.0, LIST_ENTRIES / max(1, crowd))
                # the property's own label has the last word on whether the listing is filed under the value
                if nearest < 0:
                    return FAINT_FIT
                if nearest > 0 and self.exact(key, requirement) > 0 and not self.gainsaid(key, requirement):
                    return round(FIRM_FIT * share, 4)
                return round((SURE_FIT if nearest > 0 else LIKELY_FIT) * share, 4)
            if level >= 1 and nearest < 0:
                # (a whole entry of a short list of the property's own fact: the seller filed the listing under the value among others)
                listed = [len(self.entries(value)) for label, value in self.named_facts(self.counter.pages.get(key[0]) or {}, requirement)
                          if 1 < len(self.entries(value)) <= LIST_ENTRIES and any(self.entry_is(entry, requirement, label) for entry in self.entries(value))]
                return round(UNSURE_FIT * min(1.0, LIST_ENTRIES / max(listed)), 4) if listed else FAINT_FIT
            if level >= 1:
                # the value is on file for the listing (long entry, or exact in another fact); a name-only value is not
                page = self.counter.pages.get(key[0]) or {}
                own = self.own_labels(requirement)[0]
                if own and not any(str(label) in own for label in page.get("facts") or {}):
                    return UNSURE_FIT
                within = any(len(self.entries(value)) == 1 and self.entry_says(self.entries(value)[0], requirement, label) and not self.copies_title(page, value)
                             for label, value in self.named_facts(page, requirement))
                if within and not self.filed_elsewhere(page, requirement) and not self.usual_entry(key, requirement):
                    return UNSURE_FIT
                if within or self.filed_elsewhere(page, requirement):
                    return SURE_FIT
            return FAINT_FIT
        if kind == "amount":
            if level == 1 and (key, requirement["property"], requirement["value"]) in self.loose_among:
                return FAINT_FIT
            return FIRM_FIT if level >= 2 else LIKELY_FIT if level == 1 else FAINT_FIT
        if kind == "colour" and self.colour_family(requirement) and self.store_colours(key)[0]:
            if level >= 3 and not self.named_as_asked(key, requirement):
                return SURE_FIT
            return FIRM_FIT if level >= 3 else SURE_FIT if level >= 1 else FAINT_FIT
        if kind == "colour":
            if level >= 3:
                own_word = dict(requirement, written=[], alike=[])
                if self.second_colour(key, requirement) or (self.fused_colour(key, requirement) and self.exact(key, requirement) <= 0):
                    return LIKELY_FIT
                return FIRM_FIT if self.states(self.variant_of(key).get("options"), own_word) or self.exact(key, requirement) > 0 else SURE_FIT
            own = self.says(self.variant_of(key).get("options"), requirement) or self.exact(key, requirement) > 0
            if level >= 1 and own and (self.second_colour(key, requirement) or self.fused_colour(key, requirement)) and self.exact(key, requirement) <= 0:
                return LIKELY_FIT       # two-colour variants are often filed under the other colour
            return SURE_FIT if level >= 1 and own else UNSURE_FIT if level >= 1 else FAINT_FIT
        if kind == "material":
            if level == 2 and lowered(requirement["value"]) in self.took_back and self.named_facts(self.counter.pages.get(key[0]) or {}, requirement) and not self.fact_holds(key, requirement):
                return FAINT_FIT
            if level == 2 and self.only_listed(key, requirement):
                return LIKELY_FIT
            page = self.counter.pages.get(key[0]) or {}
            if level == 2 and self.named_as.get((key, requirement["property"], requirement["value"])) == "other" and not (
                    self.fact_holds(key, requirement) or self.says(page.get("title"), requirement) or self.says(self.variant_of(key).get("options"), requirement)):
                return UNSURE_FIT       # a family word alone (an alloy, an abbreviation) against the reader's mark that the wording names another material
            if level >= 3 and not self.named_as_asked(key, requirement):
                return UNSURE_FIT       # a kind-of word without the material itself is weak
            if level == 2 and self.one_entry_material(key, requirement):
                return SURE_FIT         # one material entry with more words (abs plastic) reads as surely as the bare word; a list does not
            return FIRM_FIT if level >= 3 else LIKELY_FIT if level >= 2 else UNSURE_FIT
        return FIRM_FIT if level >= 3 else SURE_FIT if level >= 1 else UNSURE_FIT

    @staticmethod
    def copies_title(page: dict, text: Any) -> bool:
        """True when a fact only repeats the listing's title (six or more of its words in a row): the seller stated nothing of its own."""
        fact, title = " ".join(word_list(text)), " ".join(word_list(page.get("title")))
        return len(fact.split()) >= 6 and (fact in title or title in fact)

    def fact_holds(self, key: tuple[str, str], requirement: dict) -> bool:
        page = self.counter.pages.get(key[0]) or {}
        kin = GLOSSARY.material_words(requirement["value"]) if self.kind(requirement) == "material" else set()
        return any(self.entry_says(entry, requirement, label) or ("mater" in label and bool(kin & set(entry.split())))
                   for label, value in self.named_facts(page, requirement) for entry in self.entries(value))

    def usual_entry(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when the longer entry is the wording most listings on the shelf use for the value."""
        page = self.counter.pages.get(key[0]) or {}
        longer = [entries[0] for label, value in self.named_facts(page, requirement) for entries in [self.entries(value)]
                  if len(entries) == 1 and self.entry_says(entries[0], requirement, label) and not self.entry_is(entries[0], requirement, label)]
        if not longer:
            return True
        stamp = (requirement["property"], requirement["value"])
        cached = self.usual_cache.get(stamp)
        if not cached or cached[0] != len(self.counter.pages):
            related, inferred, _ = self.own_labels(requirement)
            carried: dict[str, int] = {}
            alone = 0
            shelf = [p for p in self.counter.pages.values() if self.in_category(p)] or list(self.counter.pages.values())
            for other in shelf:
                kept = {(str(label), entry) for label, value in (other.get("facts") or {}).items()
                        if str(label) in related or str(label) in inferred for entry in self.entries(value)}
                alone += any(self.entry_is(entry, requirement, label) for label, entry in kept)
                for entry in {entry for label, entry in kept if not self.entry_is(entry, requirement, label) and self.entry_says(entry, requirement, label)}:
                    carried[entry] = carried.get(entry, 0) + 1
            cached = self.usual_cache[stamp] = (len(self.counter.pages), alone, carried)
        _, alone, carried = cached
        # usual means no other wording of the value is carried by more listings than this one
        return any(carried.get(entry, 0) >= max([alone, 1] + list(carried.values())) for entry in longer)

    def named_as_asked(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when the page names the value itself, not only a related word for it."""
        page = self.counter.pages.get(key[0]) or {}
        options = str(self.variant_of(key).get("options") or "")
        wanted = set(word_list(lowered(requirement["value"])))
        if self.kind(requirement) == "colour":
            own = {w for w in wanted if GLOSSARY.colours_of_word(w)} or wanted
            return bool(set(word_list(lowered(options))) & (own | {self.colour_family(requirement)}))
        facts = [str(value) for label, value in (page.get("facts") or {}).items() if re.search(r"mater|fabric", str(label), re.I)]
        said = set(word_list(lowered(" ".join([str(page.get("title") or ""), options] + facts))))
        return bool(wanted) and wanted <= said | {singular(w) for w in said}

    def one_entry_material(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when the listing's material facts that hold one entry all state the material, at least one of them does,
        and none of them is a list."""
        page = self.counter.pages.get(key[0]) or {}
        kin = GLOSSARY.material_words(requirement["value"])
        own = [(str(label), self.entries(value)) for label, value in (page.get("facts") or {}).items() if "mater" in lowered(label)]
        if not own or any(len(entries) != 1 for _, entries in own):
            return False
        return all(self.entry_says(entries[0], requirement, label) or bool(kin & set(entries[0].split())) for label, entries in own)

    def only_listed(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when the material appears only as one entry of a fact that lists several."""
        page = self.counter.pages.get(key[0]) or {}
        options = str(self.variant_of(key).get("options") or "")
        title = page.get("title")
        kin = GLOSSARY.material_words(requirement["value"])
        if self.says(title, requirement) or self.says(options, requirement) or kin & {singular(w) for w in word_list(f"{title} {options}")}:
            return False
        for label, value in self.named_facts(page, requirement):
            entries = self.entries(value)
            if len(entries) == 1 and (self.entry_says(entries[0], requirement, label) or kin & set(entries[0].split())):
                return False
        return True

    def fused_colour(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when the colour appears in the options only as a piece of a hyphen-joined word."""
        options = lowered(self.variant_of(key).get("options"))
        wanted = self.forms(requirement)
        alone = [{singular(w) for w in re.split(r"[\s()\[\]+]+", part) if w} for part in re.split(r"[/,;|]+", options)]
        if any(set(form.split()) <= part for form in wanted for part in alone):
            return False
        pieces = {singular(piece) for word in re.split(r"[\s/,;|()\[\]+]+", options) if "-" in word for piece in word.split("-") if piece}
        return any(set(form.split()) <= pieces for form in wanted)

    def second_colour(self, key: tuple[str, str], requirement: dict) -> bool:
        """True when the options also name a colour the shelf files as a colour of its own."""
        wanted = {w for form in self.forms(requirement) for w in form.split()}
        # single-word entries under the shelf's colour facts
        related, inferred, _ = self.own_labels(requirement)
        known: set[str] = set()
        for page in self.counter.pages.values():
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    known |= {entry for entry in self.entries(value) if re.fullmatch(r"[a-z]{3,}", entry)}
        known -= wanted
        options = str(self.variant_of(key).get("options") or "")
        parts = [{singular(w) for w in re.split(r"[^a-z0-9]+", lowered(part)) if w} for part in re.split(r"[/,;|]+", options)]
        named = any(set(form.split()) <= words for form in self.forms(requirement) for words in parts)
        return named and any(words & known for words in parts)

    def keeps_request(self, key: tuple[str, str]) -> bool:
        """The listing is the right kind and states every requirement the request itself wrote."""
        stated = [r for r in self.requirements if r.get("stated")]
        return bool((self.verdicts.get(key) or {}).get("kind_ok")) and all(self.plain(key, r) >= self.level_needed(r) for r in stated)

    def meets_chosen(self, key: tuple[str, str]) -> bool:
        """True when the listing meets every requirement the shopper marked as mattering more."""
        met = ((self.verdicts.get(key) or {}).get("met") or [])[: len(self.requirements)]
        marks = [x for x, r in zip(met, self.requirements) if r.get("chosen")]
        return bool(marks) and all(marks)

    def priced_priority(self) -> bool:
        """True when the price itself is what the shopper wants least of, not another quantity."""
        text = lowered(self.priority)
        paid = r"(?:price|cost|expensive|afford\w*|pay\w*|spend\w*)"
        return bool(re.search(r"\bcheap|\bbest (?:price|value|deal)\b|\bmost afford", text)
                    or re.search(rf"\b(?:low\w*|least|less|small\w*|minim\w*)\b(?:\s+\w+){{0,2}}?\s+{paid}", text)
                    or re.search(rf"\b{paid}\s+(?:\w+\s+)?(?:as\s+)?(?:low|little|less|least)\b", text))

    def figure(self, key: tuple[str, str]) -> Any:
        """The listing's figure for the priority: as its page states it, else as the reader read it."""
        settled, counted = self.counted_figure(key) if key[0] in self.counter.pages else (False, None)
        if settled:
            return counted
        read = self.figures[key] if key in self.figures else (self.verdicts.get(key) or {}).get("rank_value")
        if read is None and self.unnamed_ok and key[0] in self.counter.pages:
            settled, counted = self.counted_figure(key, unnamed=True)
            return counted if settled else None
        return read

    def rank_by_priority(self, every: bool = False) -> None:
        """Read a figure for each fitting listing; every=True batches until all are read."""
        if not self.priority or self.priced_priority():
            return
        for _ in range(4 if every else 1):
            fitting = self.ranked()
            keys = [k for k in fitting if k not in self.figures][:JUDGE_CARDS]
            if not keys or len(self.figures) >= self.figure_room or (len(fitting) < 2 and not every):
                return
            self.priority_unit()
            self.rank_asks += 1
            text = (f"Item: {self.item}\nThe shopper's priority: {self.priority}\n"
                    + (f"Write every figure in this unit, as for the listings read before: {self.figure_unit}\n" if self.figure_unit else "")
                    + "\nListings:\n" + "\n".join(self.card(i, key) for i, key in enumerate(keys, start=1)))
            answer = self.reader.fill(RANK_GUIDE, text, RANK_TOOL, 400) or {}
            if str(answer.get("better") or "").lower() in ("higher", "lower"):
                self.better = str(answer["better"]).lower()
            if not self.figure_unit and isinstance(answer.get("unit"), str):
                self.figure_unit = " ".join(answer["unit"].split())[:20]    # later batches must use this unit
            values = answer.get("values")
            values = re.split(r"[\n;]+", values) if isinstance(values, str) else (values or [])
            entries = [str(entry) for entry in values]
            for position, figure in self.figure_entries(entries, len(keys)).items():
                figure = self.range_end(keys[position - 1], figure)
                if self.figure_stated(keys[position - 1], figure):
                    self.figures[keys[position - 1]] = figure       # a figure the reader inferred, which the page never states, is not kept
                elif (converted := self.reader_converted(keys[position - 1], figure)) is not None:
                    self.figures[keys[position - 1]] = converted    # the page writes it in another unit of the same measure
            for key in keys:
                self.figures.setdefault(key, None)
            self.note(f"ranked by {self.priority!r}: " + " ".join(entry[:14] for entry in entries)[:200])

    def range_end(self, key: tuple[str, str], figure: float) -> float:
        """The end of a range that carries the unit, when the reader gave the other end (a range states the end that carries the unit)."""
        unit = self.unit_spelled(self.counted_unit())
        if not unit:
            return figure
        measure = GLOSSARY.listing_units(unit)
        page = self.counter.pages.get(key[0]) or {}
        for text in [*(page.get("facts") or {}).values(), self.variant_of(key).get("options"), page.get("title")]:
            for found in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:to|-|\u2013|~)\s*(\d+(?:\.\d+)?)\s*([a-z]+)(?![a-z0-9])", lowered(text)):
                word = self.unit_spelled(found.group(3))
                size = 1.0 if word == unit else measure.get(word)
                if size and found.group(1) != found.group(2) and abs(float(found.group(1)) * size - figure) <= 1e-6 * max(1.0, abs(figure)):
                    return round(float(found.group(2)) * size, 6)
        return figure

    def figure_entries(self, entries: list[str], count: int) -> dict[int, float]:
        """Map the reader's entries to {listing position, counted from 1: figure}. An entry goes to the listing number it starts with, or otherwise to its place in the order shown, and a unit word may follow the figure. An entry with no figure, or with more than one (a set of dimensions), maps to nothing."""
        led = [re.match(r"\s*\[?(\d+)\]?(?!\.\d)[\s:.)-]+(.*)$", entry) for entry in entries]
        led = [m if m and (re.search(r"\d", m.group(2)) or re.fullmatch(r"\W*(?:none|null|n/a)\W*", lowered(m.group(2)))) else None for m in led]
        numbers = [int(m.group(1)) for m in led if m]
        indexed = len(numbers) == len(entries) and len(set(numbers)) == len(numbers) and all(1 <= n <= count for n in numbers)
        if not indexed and len(entries) != count:
            return {}
        unit = self.unit_spelled((re.findall(r"[a-z]+", lowered(self.figure_unit)) or [""])[0])
        out: dict[int, float] = {}
        for position, entry in enumerate(entries, start=1):
            text = led[position - 1].group(2) if indexed else entry
            found = re.findall(r"(?<![\w.])(-?\d+(?:\.\d+)?)\s*([a-z]*)", lowered(text).replace(",", ""))
            if len(found) != 1 or re.search(r"\d\s*(?:x|\*|by)\s*\d", lowered(text)):
                continue
            figure, word = float(found[0][0]), self.unit_spelled(found[0][1]) if found[0][1] else ""
            if unit and word and word != unit and GLOSSARY.unit_quantity.get(word):
                # a known unit of this measure is converted by size; a unit of another measure gives no figure
                sizes = (GLOSSARY.unit_size.get(word), GLOSSARY.unit_size.get(unit))
                if not all(sizes) or sizes[0][0] != sizes[1][0]:
                    continue
                figure *= sizes[0][1] / sizes[1][1]
            out[numbers[position - 1] if indexed else position] = figure
        return out

    def priority_unit(self) -> None:
        """Name the priority's unit from the shopper's words before any listing's figures are read."""
        if self.figure_unit or self.unit_asked == self.priority:
            return
        self.unit_asked = self.priority
        text = f"Request: {self.counter.request}" + (f"\nThe shopper's priority now: {self.priority}" if self.priority != self.first_priority else f"\nThe shopper's priority: {self.priority}")
        guide = MEASURE_GUIDE
        if re.search(r"\b(?:capacity|volume)\b", self.priority, re.I):
            observed: dict[str, list[str]] = {}
            for page in self.counter.pages.values():
                for label, value in (page.get("facts") or {}).items():
                    if re.search(r"descri|model|url", str(label), re.I) or not re.search(r"\d", str(value)):
                        continue
                    examples = observed.setdefault(str(label), [])
                    if str(value) not in examples:
                        examples.append(str(value))
            if observed:
                text += "\nObserved numerical catalogue facts (label: values):\n" + "\n".join(
                    label + ": " + "; ".join(values[:2])[:100]
                    for label, values in sorted(observed.items(), key=lambda item: -len(item[1]))[:16])
            guide += "\nUse the observed fact labels to distinguish the physical quantity the shopper named from other quantities on the same products. A continuous capacity or volume is not the number of discrete items in a pack. When the observed catalogue explicitly supplies a physical capacity or volume field, interpret an unqualified capacity priority through that field rather than a package-count field. The number of individually consumed contents is a separate count, even when that is the common sales format. If an explicit capacity field uses a different physical measure, retain that measure; do not substitute an unrelated dimension. Do not replace the requested measure with a different one merely because that is a common sales format. Choose a unit that the observed catalogue actually uses for the requested quantity; keep the shopper's measure rather than inferring a different priority."
        answer = self.reader.fill(guide, text, MEASURE_TOOL, 300) or {}
        unit = " ".join(str(answer.get("unit") or "").split())[:20]
        if unit and not re.search(r"\d", unit):
            self.figure_unit = unit
            self.figure_quantity = lowered(str(answer.get("quantity") or "")).strip()
        self.note(f"unit of {self.priority!r}: {answer.get('quantity')!r} in {unit!r}")

    def best_figures(self) -> list[tuple[float, tuple[str, str]]]:
        lower = self.better == "lower"
        known = [(float(self.figure(k)), k) for k in self.ranked() if k not in self.gone
                 and isinstance(self.figure(k), (int, float)) and not isinstance(self.figure(k), bool)
                 and self.figure_stated(k, float(self.figure(k)))
                 and not self.bounded_figure(k, float(self.figure(k)))]  # a bound is a search clue, not an achieved comparison value
        return sorted(known, key=lambda pair: pair[0] if lower else -pair[0])

    def figure_forms(self, queries: list[str]) -> list[str]:
        """Searches carrying a priority-unit figure, redone with the unit spelled out and with none."""
        unit = self.unit_spelled(self.counted_unit())
        if not unit:
            return []
        spelled = {}
        for spelling, canon in GLOSSARY.unit_by_spelling.items():
            if canon == unit and len(spelling) >= 4 and re.fullmatch(r"[a-z]+", spelling):
                spelled.setdefault(singular(spelling), spelling)
        have = {lowered(q) for q in queries}
        out: list[str] = []
        for query in queries:
            text = lowered(query)
            found = re.search(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})(?![a-z0-9])", text)
            if not found or self.unit_spelled(found.group(2)) != unit:
                continue
            rest = " ".join((text[:found.start()] + " " + text[found.end():]).split())
            for form in [f"{rest} {found.group(1)}"] + [f"{rest} {found.group(1)} {name}" for name in list(spelled.values())[:2]]:
                if form not in out and form not in have:
                    out.append(form)
        return out[:FORM_LIMIT]

    def observed_bound_queries(self, best: float | None) -> list[str]:
        """Use observed limits as search clues, never as a listing's proven rating."""
        unit = self.unit_spelled(self.counted_unit())
        if not unit or best is None or best <= 0:
            return []
        scales = GLOSSARY.listing_units(unit)
        hints = set()
        for page in self.counter.pages.values():
            if not self.in_category(page):
                continue
            texts = list((page.get("facts") or {}).items())
            texts += [("", page.get("title"))]
            texts += [("", v.get("options")) for v in page.get("variants") or [] if isinstance(v, dict)]
            for label, value in texts:
                text = lowered(value)
                if not BOUNDED.search(text):
                    continue
                words = word_list(str(label).replace("_", " "))
                implied = self.unit_spelled(words[-1]) if words else ""
                for match in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*([a-z]+)?", text):
                    named = self.unit_spelled(match.group(2)) if match.group(2) else implied
                    scale = 1.0 if named == unit else scales.get(named)
                    if not scale:
                        continue
                    number = float(match.group(1)) * scale
                    if number > 0 and (number < best if self.better == "lower" else number > best):
                        hints.add(round(number, 6))
        amounts = sorted(hints, reverse=self.better == "lower")[:4]
        nouns = self.item_words()
        if not nouns:
            return []
        required = " ".join(self.values())
        return [f"{required} {nouns[i % len(nouns)]} {number:g}{unit}" for i, number in enumerate(amounts)]

    def hunt_rules(self, taken: list[str]) -> list[str]:
        """Rule-made searches (see explore_queries) not yet sent and not already among those taken."""
        have = {lowered(q) for q in taken}
        fresh = [q for q in self.explore_queries() if lowered(q) not in self.sent and self.read_as(lowered(q)) not in self.sent_as and lowered(q) not in have]
        return list(dict.fromkeys(fresh))[:HUNT_RULES]

    def hunt_best(self) -> None:
        """Read every fitting listing's figure and keep searching while a round still finds a better one."""
        counter = self.counter
        again, self.hunt_stale = self.hunt_stale and bool(counter.cart), False     # a hunt before any cart keeps the usual reserve
        if not self.priority or self.priced_priority() or not counter.has("search"):
            return
        best_so_far: float | None = None
        for round_number in range(BEST_ROUNDS + BEST_EXTRA):
            # with a listing carted, the hunt resumes only after the shopper changes a requirement
            if counter.over or (counter.cart and not again) or self.late() or counter.turns_left() <= (TURN_RESERVE + 1 if again else max(TURN_RESERVE + 4, self.reserve())):
                break
            self.rank_by_priority(every=True)
            found = self.best_figures()
            best = found[0][0] if found else None
            better_now = best is not None and (best_so_far is None or (best < best_so_far if self.better == "lower" else best > best_so_far))
            if round_number >= BEST_ROUNDS and not better_now:
                break               # extra rounds continue only while the last one improved the best
            if round_number and not better_now and len(found) >= READ_FIGURES:
                break
            best_so_far = best
            shown = "\n".join(f"- {value:g}: {str((counter.pages.get(key[0]) or {}).get('title') or '')[:90]} | {self.variant_of(key).get('options') or '-'}"
                              for value, key in found[:6]) or "(no fitting listing states a figure yet)"
            text = (f"{self.state_text()}\n\nBest figures found so far for the priority, with the listings that carry them:\n{shown}"
                    f"\n\nSearches tried:\n" + "\n".join(sorted(self.sent)[-30:]))
            answer = self.listed_fields(self.reader.fill(BEST_GUIDE, text, BEST_TOOL, 300))
            queries = [q for q in answer.get("queries") or [] if isinstance(q, str) and q.strip()][:8]
            # Ambiguous observed limits are useful retrieval cues but do not
            # qualify a listing or inflate the proven best comparison value.
            queries = list(dict.fromkeys(self.observed_bound_queries(best) + queries))
            # the fitting listings' titles plus the required values bring up their other variants
            every = " ".join(self.values())
            forms = self.figure_forms(queries)
            rules = self.hunt_rules(queries + forms)
            siblings = []
            for key in [k for _, k in found] + [k for k in self.ranked() if k not in self.gone]:
                title = lowered((counter.pages.get(key[0]) or {}).get("title"))
                if title and title not in self.kin_swept and len(siblings) < counter.group_size - len(queries) - len(forms) - len(rules):
                    self.kin_swept.add(title)
                    siblings.append(f"{every} {' '.join(word_list(title)[:12])}")
            queries = siblings + queries + forms + rules
            self.note(f"better by {self.priority!r} than {best}: {queries}")
            if not queries:
                break
            self.search_room = max(self.search_room, len(self.sent) + len(queries))
            self.add_queries(queries, first=True)
            self.maker_filters()
            searches = self.next_searches(min(counter.group_size, len(queries) + len(self.pending_filters)))
            if not searches:
                break
            counter.send(searches)
            self.hear_quietly()
            opens = self.to_open(counter.group_size * OPEN_BATCH, allowance=len(counter.pages) + 60)
            if opens and not counter.over and counter.turns_left() > TURN_RESERVE + 2:
                counter.send(opens[: counter.group_size])
                self.hear_quietly()
            self.judge()
        self.rank_by_priority(every=True)

    def observed_context_queries(self) -> list[str]:
        """Combine required values with recurring descriptions on this shelf, without inventing terms."""
        values = [value for value in self.values() if value]
        if not values:
            return []
        stamp = (tuple(values), self.budget)
        done = self.__dict__.setdefault('context_query_states', set())
        if stamp in done:
            return []
        done.add(stamp)
        pages = [page for page in self.counter.pages.values() if self.in_category(page)]
        if len(pages) < 4:
            return []
        known = set(word_list(' '.join(values))) | set(self.item_words())
        support = Tally()
        for page in pages:
            observed = set()
            for value in (page.get('facts') or {}).values():
                for entry in self.entries(value):
                    if re.fullmatch(r'[a-z]{4,24}', entry) and entry not in known:
                        observed.add(entry)
            support.update(observed)
        every = ' '.join(values)
        nouns = self.item_words()
        head = nouns[0] if nouns else self.item
        queries = []
        for word, count in support.most_common(12):
            if count < 2:
                continue
            # Store category names need not occur in sellers' titles. Try the
            # observed description with all required values before adding a noun.
            for query in (f'{word} {every}', f'{word} {every} {head}'):
                query = query.strip()
                if lowered(query) not in self.sent and self.read_as(lowered(query)) not in self.sent_as:
                    queries.append(query)
                if len(queries) >= 6:
                    break
            if len(queries) >= 6:
                break
        return queries

    def rethink_searches(self) -> bool:
        """Nothing meets every requirement: the reader writes new searches; True when it searched."""
        if self.search_asks >= 2 or self.late() or self.counter.turns_left() <= self.reserve() + 2:
            return False
        observed = self.observed_context_queries()
        if observed:
            self.note(f'observed-context searches: {observed}')
            self.search_room = max(self.search_room, len(self.sent) + len(observed))
            self.add_queries(observed, first=True)
            self.open_room = max(self.open_room, len(self.counter.pages) + self.counter.group_size * OPEN_BATCH)
            self.look(rounds=2, enough=1)
            return True
        self.search_asks += 1
        seen = list(dict.fromkeys(str(p.get("title") or "")[:90] for p in self.counter.pages.values()))[-25:]
        text = (f"{self.state_text()}\n\nSearches tried:\n" + "\n".join(sorted(self.sent)[-25:])
                + "\n\nTitles seen (none meets every requirement):\n" + "\n".join(seen))
        answer = self.listed_fields(self.reader.fill(SEARCH_GUIDE, text, SEARCH_TOOL, 400))
        queries = [q for q in answer.get("queries") or [] if isinstance(q, str) and q.strip()][:6]
        self.note(f"new searches: {queries}")
        if not queries:
            return False
        self.search_room = max(self.search_room, len(self.sent) + len(queries))
        self.add_queries(queries, first=True)
        self.open_room = max(self.open_room, len(self.counter.pages) + self.counter.group_size * OPEN_BATCH)
        self.look(rounds=3, enough=1)
        return True

    def explore_queries(self) -> list[str]:
        """Rule-made searches from the values, the item word, shared title words and makers seen."""
        values = [v for v in self.values() if v]
        if not values:
            return []
        every = " ".join(values)
        head = (self.item_words() or [""])[-1]
        rows = list(self.counter.rows.values())
        titles = [str(row.get("title") or "") for row in rows] + [str(page.get("title") or "") for page in self.counter.pages.values()]
        known = set(word_list(every)) | set(self.item_words())
        shared = Tally(w for title in titles for w in sorted(self.content_words(title)) if len(w) >= 4 and w not in known)
        words = [q for w, count in shared.most_common(30) if count >= 2 for q in (f"{w} {every}", f"{w} {every} {head}".strip())]
        makers = Tally(lowered(row.get("brand")) for row in rows if row.get("brand"))
        shelves = [q for maker, _ in makers.most_common(10) for q in (f"{maker} {every}", f"{maker} {every} {head}".strip())]
        less = [f"{head} " + " ".join(v for j, v in enumerate(values) if j != i) for i in range(len(values)) if len(values) > 1]
        turns = [q for group in zip_longest(words, shelves, less) for q in group if q]
        return [f"{every} {head}".strip()] + turns

    def explore_more(self) -> bool:
        """Send rule-made searches in small rounds once the reader's own are used up; True if sent."""
        if self.explored >= EXPLORE_ROUNDS or self.late() or self.counter.turns_left() <= TURN_RESERVE + 2:
            return False
        try:
            fresh = [q for q in self.explore_queries() if lowered(q) not in self.sent and self.read_as(lowered(q)) not in self.sent_as]
            if self.told_now and not self.explored and not [k for k in self.ranked() if k not in self.gone]:
                # nothing fits right after a change: in the first round, a few variant searches of listings that state the
                # new value go out after the rule-made searches, as in look()
                probes = [q for q in self.variant_queries(wide=True, fresh_only=True) if lowered(q) not in self.sent][:EXPLORE_PER_ROUND // 2]
                fresh = [q for q in fresh if q not in probes][:EXPLORE_PER_ROUND - len(probes)] + probes
            batch = list(dict.fromkeys(fresh))[:EXPLORE_PER_ROUND]
            if not batch:
                return False
            self.explored += 1
            self.note(f"rule searches {self.explored}: {batch}")
            self.search_room = max(self.search_room, len(self.sent) + len(batch))
            self.add_queries(batch, first=True)
            # sent now: look() would otherwise put its own searches ahead of these
            searches = self.next_searches(self.counter.group_size)
            if searches:
                self.counter.send(searches)
                self.hear_quietly()
            self.look(rounds=2, enough=1)
            return True
        except Exception as exc:    # an extra search failing must not block the order
            self.explored = EXPLORE_ROUNDS
            self.note(f"rule searches stopped: {type(exc).__name__}: {exc}")
            return False

    def read_pending(self) -> None:
        """Open the rows searches showed after the last opening: a search is worth its turn only once its rows are read, and the
        last searches before a choice run to the edge of the reserve."""
        counter = self.counter
        if counter.over or self.late() or counter.turns_left() <= READ_FLOOR:
            return
        # (only rows whose title names the item or a required value: a row of something else is not worth the turn)
        opens = self.to_open(counter.group_size * OPEN_BATCH, allowance=len(counter.pages) + counter.group_size * OPEN_BATCH, since=counter.opened_turn, worth=1.0)
        if opens:
            counter.send(opens[: counter.group_size])
            self.hear_quietly()
            self.judge()

    def read_rows(self, choice: tuple[str, str] | None = None) -> None:
        counter = self.counter
        for number in range(2):
            opens = self.to_open(counter.group_size * OPEN_BATCH, allowance=len(counter.pages) + counter.group_size * OPEN_BATCH)
            if not opens or counter.over or (number and counter.turns_left() <= TURN_RESERVE + 1):
                break
            opens = opens[: counter.group_size]
            counter.send(opens + (self.stock_reads(counter.group_size - len(opens), choice) if choice else []))
            self.hear_quietly()

    def stock_reads(self, room: int, skip: tuple[str, str] | None = None, adding: bool = False) -> list[dict]:
        """Stock checks for listings last read before the first cart (adding: before the one being carted)."""
        counter = self.counter
        if room <= 0 or not counter.has("inspect_stock") or not (adding or counter.cart):
            return []
        since = counter.turn + 1 if adding else counter.cart_turn
        stale = [k for k in self.ranked() if k not in self.gone and k != skip and k not in counter.cart
                 and int((counter.stock.get(k) or {}).get("turn") or 0) < since]
        return [act("inspect_stock", product_id=k[0], sku=k[1]) for k in stale[: min(room, READ_AHEAD)]]

    def dig_after_change(self) -> None:
        counter = self.counter
        left = [k for k in self.ranked() if k not in self.gone]
        if len([k for k in left if self.firm(k)]) >= 2 or counter.turns_left() <= TURN_RESERVE or self.late():
            return
        self.kin_done.clear()
        self.add_queries(self.kin_queries() + self.shelf_queries(6), first=True)
        self.look(rounds=3 if left else 5, enough=2 if left else 1)

    def surer(self, key: tuple[str, str], other: tuple[str, str]) -> bool:
        """True when the listing states the requirements more plainly than the other."""
        mine, theirs = self.trust(key), self.trust(other)

        def plainly(one: tuple[str, str]) -> int:
            return sum(self.plain(one, r) + self.exact(one, r) for r in self.requirements)
        return mine > theirs * 1.34 or (mine >= theirs and plainly(key) > plainly(other))

    def recart(self) -> tuple[str, str] | None:
        """Cart the next fitting listing, rereading its stock and price; returns its key."""
        counter = self.counter
        for key in [k for k in self.ranked() if k not in self.gone][:2]:
            if counter.over or counter.turns_left() < 3:
                break
            group = [act("add_to_cart", product_id=key[0], sku=key[1])]
            if counter.has("inspect_stock"):
                group.append(act("inspect_stock", product_id=key[0], sku=key[1]))
            counter.send(group)
            self.hear()
            seen = counter.stock.get(key) or {}
            if seen.get("in_stock") is not False and (self.budget is None or not isinstance(seen.get("price"), float) or seen["price"] <= self.budget + 1e-9):
                return key
            self.gone.add(key)
        return None

    def reply_before_paying(self, choice: tuple[str, str]) -> None:
        lines, self.unanswered = self.unanswered[-4:], []
        self.answer("\n".join(f"- {line}" for line in lines))

    def last_resort(self) -> None:
        """After a failure, still order the cart's listing or the best one left."""
        counter = self.counter
        if counter.over or counter.turns_left() < 1 or not counter.has("place_test_order"):
            return
        alive = [k for k in counter.cart if k not in self.gone]
        key = alive[-1] if alive else next((k for k in self.ranked() if k not in self.gone), None)
        if key is None:
            return
        if key not in counter.cart:
            if counter.turns_left() < 2:
                return
            counter.send([act("add_to_cart", product_id=key[0], sku=key[1])])
        key = self.repair_selection(key)
        if key is not None:
            counter.send([self.final_action(key)])

    def near_misses(self) -> list[tuple[str, str]]:
        told = {lowered(v) for v in self.told_now} if self.told_replaces else set()
        newest = [i for i, r in enumerate(self.requirements) if lowered(r["value"]) in told]
        by_figure = bool(newest) and bool(self.priority) and not self.priced_priority()
        higher = self.more_is_better()

        def score(key: tuple[str, str]) -> tuple:
            verdict = self.verdicts[key]
            met = (verdict.get("met") or [])[: len(self.requirements)]
            chosen = sum(1 for x, r in zip(met, self.requirements) if x and r.get("chosen"))
            # after a switch the values it told come first: the value it replaced may still be held by mistake, so these
            # are likely fits and go by the priority's figure like fits do
            switched = bool(newest) and all(i < len(met) and met[i] for i in newest)
            value = self.figure(key) if switched and by_figure else None
            figure = float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
            by_priority = (0, -figure if higher else figure) if figure is not None else (1, 0.0)
            # requirements the shopper marked as mattering more outrank the raw count of those met; an equal near miss never
            # displaces the cart (switching to an equal guess can only add a cart charge)
            return (-int(bool(verdict.get("kind_ok"))), -chosen, -int(switched), -sum(1 for x in met if x), -self.said_in_part(key, met),
                    by_priority, -int(key in self.counter.cart), (self.counter.stock.get(key) or {}).get("price") or 0.0)
        return sorted((k for k in self.verdicts if self.affordable(k) or self.held(k)), key=score)

    def more_is_better(self) -> bool:
        """Which direction of the priority's figure wins: as the reader said, else more unless the words say less."""
        if self.better in ("higher", "lower"):
            return self.better == "higher"
        return not re.search(r"\b(low|least|small|short|few|min|light)", lowered(self.priority))

    def hear_quietly(self) -> None:
        if self.counter.heard:
            self.hear()

    def name_check(self) -> None:
        """For materials, have the reader classify how each title names the wanted value."""
        if self.silent:
            return
        for requirement in self.requirements:
            kind = self.kind(requirement)
            if kind != "material" or self.name_checks >= 10:
                continue
            others = [r for r in self.requirements if r is not requirement]
            waiting = []
            for key in self.candidates():
                tag = (key, requirement["property"], requirement["value"])
                if tag in self.named_as or any(self.plain(key, r) < 1 for r in others):
                    continue
                page = self.counter.pages.get(key[0]) or {}
                options = str(self.variant_of(key).get("options") or "").strip()
                if kind == "colour":
                    text = f"variant: {options}" if options else f"title: {str(page.get('title') or '')[:150]}"
                else:
                    text = f"title: {str(page.get('title') or '')[:150]}" + (f" | variant: {options}" if options else "")
                waiting.append((tag, text))
            waiting = waiting[:12]
            if not waiting:
                continue
            self.name_checks += 1
            asked = (f"Item: {self.item}\nProperty: {requirement['property']}\nWanted value: {requirement['value']}\n\nTexts:\n"
                     + "\n".join(f"[{i}] {text}" for i, (_, text) in enumerate(waiting, start=1)))
            answer = self.reader.fill(NAMES_GUIDE, asked, NAMES_TOOL, 500) or {}
            marks = answer.get("marks")
            marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
            spoken = [re.match(r"\s*\[?(\d+)", str(mark)) for mark in marks]
            # the numbers index the texts only when distinct and inside the list ('0 none' / '1 only' is a flag, not an index)
            numbered = bool(marks) and all(spoken) and len({int(m.group(1)) for m in spoken}) == len(spoken) and all(1 <= int(m.group(1)) <= len(waiting) for m in spoken)
            if numbered or len(marks) == len(waiting):      # unnumbered marks count only with one per text
                for position, mark in enumerate(marks, start=1):
                    word = re.search(r"\b(only|among|other|none)\b", lowered(mark))
                    number = re.match(r"\s*\[?(\d+)", str(mark))
                    at = int(number.group(1)) if numbered else position
                    if word and 1 <= at <= len(waiting):
                        self.named_as[waiting[at - 1][0]] = word.group(1)
            for tag, _ in waiting:
                self.named_as.setdefault(tag, "unread")
            self.note(f"names {requirement['value']}: " + " ".join(f"{i}:{self.named_as[tag]}" for i, (tag, _) in enumerate(waiting, start=1))[:240])

    def observed_materials(self, requirement: dict) -> list[str]:
        """Classify supplied catalogue material entries, retaining their exact wording."""
        if not re.search(r"mater|fabric", lowered(requirement["property"])):
            return []
        own = " ".join(word_list(requirement["value"]))
        entries = sorted({entry for page in self.counter.pages.values()
                          for label, value in (page.get("facts") or {}).items()
                          if re.search(r"mater|fabric", str(label), re.I)
                          for entry in self.entries(value) if entry != own})[:40]
        if not entries:
            return []
        stamp = (own, tuple(entries))
        cache = self.__dict__.setdefault("material_observation_cache", {})
        if stamp in cache:
            return list(cache[stamp])
        text = (f"Required material: {requirement['value']}\nObserved entries:\n" +
                "\n".join(f"{i}: {entry}" for i, entry in enumerate(entries)))
        answer = self.reader.fill(
            "Classify only the numbered observed material entries. Select entries that are the requested material or an actual qualifying subtype of a broader requested material category. Membership is directional: a broad unspecified material does not establish a specifically requested subtype. Do not select merely related substances, coatings or blends that do not themselves meet the request. Return the entry number and the shortest distinctive material name or trade abbreviation literally present inside it. Omit a redundant broader category word from the term. Do not invent or rewrite a material name.",
            text, MATERIAL_MEMBER_TOOL, 250) or {}
        matches = answer.get("matches")
        selected = []
        for match in matches if isinstance(matches, list) else []:
            if not isinstance(match, dict):
                continue
            i = match.get("id")
            term = " ".join(word_list(match.get("term")))
            if (isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(entries)
                    and term and f" {term} " in f" {entries[i]} " and term not in selected):
                selected.append(term)
        self.glossary.material_membership.setdefault(own, set()).update(
            entry for entry in selected if re.fullmatch(r"[a-z]+", entry))
        cache[stamp] = tuple(selected)
        self.judged_under = ""
        return selected

    def widen(self) -> None:
        """Ask the reader for other seller wordings of each value and search for them."""
        self.widened = True
        material_queries = False
        for requirement in self.requirements:
            observed = self.observed_materials(requirement)
            material_queries = material_queries or bool(observed)
            answer = self.reader.fill(WORDS_GUIDE, f"Item: {self.item}\nProperty: {requirement['property']}\nValue: {requirement['value']}", WORDS_TOOL, 200) or {}
            words = list(dict.fromkeys(observed + [str(w).strip() for w in answer.get("words") or [] if str(w).strip()]))[:6]
            name = "written" if re.search(r"\d", requirement["value"]) else "alike"
            requirement[name] = list(dict.fromkeys(list(requirement.get(name) or []) + words))
            others = " ".join(r["value"] for r in self.requirements if r is not requirement)
            searched = self.amount_spellings(dict(requirement, written=words)) if name == "written" else words
            self.search_room = max(self.search_room, len(self.sent) + len(self.queries) + 2 * len(searched[:3]))
            plain_word = (self.item_words() or [""])[-1]
            self.add_queries([f"{word} {others} {plain_word}" for word in searched[:3]] + [f"{word} {others} {self.item}" for word in searched[:3]], first=True)
        self.note(f"widened: {[(r['value'], r.get('written'), r.get('alike')) for r in self.requirements]}")
        # Run the focused queries before another look round prepends broad rules.
        if material_queries and not self.counter.over and self.counter.turns_left() > TURN_RESERVE + 2 and not self.late():
            self.open_room = max(self.open_room, len(self.counter.pages) + self.counter.group_size * OPEN_BATCH)
            searches = self.next_searches(self.counter.group_size)
            if searches:
                self.counter.send(searches)
                self.hear_quietly()
                opens = self.to_open(self.counter.group_size * OPEN_BATCH)
                if opens and not self.counter.over and self.counter.turns_left() > TURN_RESERVE:
                    self.counter.send(opens[:self.counter.group_size])
                    self.hear_quietly()
                self.judge()

    def refill_queries(self, lost: tuple[str, str], wide: bool = True) -> list[str]:
        """Searches for a lost variant's siblings and relistings; wide adds full-title and shelf searches."""
        words = word_list((self.counter.pages.get(lost[0]) or {}).get("title"))
        if len(words) < 2:
            return []
        every = " ".join(self.values())
        own = " ".join(w for w in word_list(self.variant_of(lost).get("options")) if not w.replace(".", "").isdigit())
        queries = [" ".join(words), " ".join(words[:10])]
        if own:
            queries.append(f"{own} {' '.join(words[:10])}")
        queries += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {self.item} {' '.join(words[:3])}"]
        if wide:
            queries += [f"{every} {' '.join(words)}"] + self.shelf_queries(6)
        return list(dict.fromkeys(lowered(" ".join(q.split())[:QUERY_LENGTH]) for q in queries))

    def refill(self, lost: tuple[str, str], wide: bool = True) -> None:
        """The chosen variant went out of stock: search for the listing's next variant or a relisting."""
        counter = self.counter
        texts = self.refill_queries(lost, wide)
        if not texts or not counter.has("search"):
            return
        calls = [act("search", query=text, k=10, in_stock=True) for text in texts]
        label, price = self.store_label(), (counter.stock.get(lost) or {}).get("price")
        if wide and label and isinstance(price, float) and counter.has("filter"):
            # same shelf at that price: a listing's variants share one price
            ceiling = round(min(self.budget or price * 1.1, price * 1.1), 2)
            brand = str((counter.pages.get(lost[0]) or {}).get("brand") or "").strip()
            calls.append(act("filter", category=label, max_price=ceiling, in_stock=True, k=10))
            if brand:
                calls.append(act("filter", category=label, brand=brand, max_price=ceiling, in_stock=True, k=10))
        counter.send(calls[: counter.group_size])
        self.hear_quietly()
        opens = self.to_open(4 * OPEN_BATCH, allowance=len(counter.pages) + 4 * OPEN_BATCH)
        if opens and not counter.over:
            counter.send(opens)
            self.hear_quietly()
        self.judge()

    def solid(self, key: tuple[str, str]) -> bool:
        """Every value is stated as required in the options, the property's own fact or the title."""
        return (self.verdicts.get(key) or {}).get("by") == "words" and all(self.plain(key, r) >= 2 for r in self.requirements)

    def firm(self, key: tuple[str, str]) -> bool:
        """Every value stands in the options or the property's own fact (the title too for amounts)."""
        if (self.verdicts.get(key) or {}).get("by") != "words":
            return False
        return all(self.plain(key, r) >= self.level_needed(r) for r in self.requirements)

    def reserve(self) -> int:
        """Turns held back from looking; before the first cart, extra room for what the cart sets off."""
        if self.counter.cart or not [k for k in self.ranked() if k not in self.gone]:
            return TURN_RESERVE
        return min(TURN_RESERVE + FIRST_CART_ROOM, self.counter.turn_limit // 2)

    def look(self, rounds: int, enough: int = 2) -> None:
        """Search and read listings until enough fit or the rounds run out."""
        counter = self.counter
        for round_number in range(rounds):
            if counter.over or counter.turns_left() <= self.reserve() or self.late():
                break
            opens = self.to_open(counter.group_size * OPEN_BATCH)
            if opens:
                counter.send(opens[: counter.group_size])
                self.hear_quietly()
            self.judge()
            fitting = [k for k in self.ranked() if self.solid(k)]
            if len([k for k in fitting if self.firm(k)]) >= enough:
                return
            if len(fitting) >= enough and not self.kin_pending() and round_number >= 2:
                return
            self.maker_filters()
            told_new = self.shelf_queries(8) if self.fresh_rounds > 0 and len(fitting) < enough else []
            if told_new:
                # too little fits right after a requirement change: search the new values in the shelf's own words
                self.fresh_rounds -= 1
                named = [q for q in (lowered(" ".join(str(v).split())[:QUERY_LENGTH]) for v in self.value_queries()) if q and q not in self.sent]
                named = list(dict.fromkeys(named))[: counter.group_size // 2]
                self.add_queries(told_new, first=True)
                twins = [q for q in self.twin_queries() if q not in self.sent and q not in named]
                self.queries = twins + named + [q for q in self.queries if q not in named and q not in twins]
                if not fitting:
                    # nothing fits after the change: the variants of listings that state the new value go out after the
                    # shelf's own words for the new values (probes ahead of them crowded that round out)
                    probes = [q for q in self.variant_queries(wide=True, fresh_only=True) if q not in self.sent][: counter.group_size // 2]
                    lead = [q for q in dict.fromkeys(twins + named + told_new) if q in self.queries and q not in probes]
                    self.queries = lead + probes + [q for q in self.queries if q not in lead and q not in probes]
                searches = self.next_searches(counter.group_size)
            else:
                self.add_queries(self.kin_queries(), first=True)
                if len(fitting) < enough:
                    self.add_queries(self.variant_queries(wide=not fitting), first=True)
                if not fitting and round_number >= 1:
                    self.add_queries(self.leave_one_queries(), first=True)
                # nothing fits yet: title-based sibling searches go first and displace the price-share filters
                siblings = self.sibling_queries(counter.group_size // 2) if not fitting else []
                if siblings:
                    self.add_queries(siblings, first=True)
                    self.add_queries(self.family_queries(2), first=True)
                if len(self.queries) < counter.group_size // 2:
                    self.add_queries(self.shelf_queries(6))
                searches = [] if siblings else self.shelf_filters(counter.group_size // 2)
                searches += self.next_searches(counter.group_size - len(searches))
            if not searches and not opens:
                break
            if searches:
                counter.send(searches)
                self.hear_quietly()
        opens = self.to_open(counter.group_size * OPEN_BATCH)
        # the rows of the last search wave are read even when the wave left exactly the reserve of turns
        if opens and not counter.over and counter.turns_left() >= TURN_RESERVE:
            counter.send(opens[: counter.group_size])
            self.hear_quietly()
        self.judge()
        if len(self.ranked()) < enough and not self.widened and not counter.over:
            self.widen()
            return self.look(rounds=3, enough=enough)
        for _ in range(2):                  # too few by literal words: let the reader judge other wordings
            if len(self.ranked()) >= enough:
                return
            self.ask_reader()
        if len(self.ranked()) < enough and not self.lenient:
            self.lenient = True
            self.judge()

    def places(self, key: tuple[str, str]) -> dict[str, str]:
        """Named text fields of a listing: title, chosen options and each labelled fact."""
        page = self.counter.pages.get(key[0]) or {}
        places = {"title": str(page.get("title") or ""), "options": str(self.variant_of(key).get("options") or "")}
        places.update({str(label): str(value) for label, value in (page.get("facts") or {}).items()})
        return places

    def stated_at(self, key: tuple[str, str], requirement: dict) -> dict | None:
        """The field and wording on the page that states the required value, or None."""
        places = self.places(key)
        page = self.counter.pages.get(key[0]) or {}
        own = sorted((label for label, _ in self.named_facts(page, requirement)), key=lambda label: tuple(-n for n in self.label_fit(label, requirement)))
        order = own + ["options", "title"] + [label for label in places if label not in own and label not in ("options", "title")]
        forms = sorted(self.forms(requirement) | {" ".join(word_list(closed_up(requirement["value"])))}, key=len, reverse=True)
        for field in order:
            text = places.get(field) or ""
            for reading in (lowered(text), closed_up(text)):
                for form in forms:
                    if not form:
                        continue
                    # digits may be split from a trailing unit on the page
                    found = re.search(r"(?<![a-z0-9])" + re.sub(r"(\d)(?=[a-z])", r"\1\\s*", re.escape(form).replace(r"\ ", r"\W+")) + r"(?![a-z0-9])", reading)
                    if found and f" {' '.join(word_list(found.group(0)))} " in f" {' '.join(word_list(text))} ":
                        return {"field": field, "value": found.group(0)}
        if self.kind(requirement) == "amount":
            # the page may state the same quantity in another unit of the measure
            for field in order:
                text = places.get(field) or ""
                same, others = self.amounts(text, requirement)
                for found in re.finditer(r"(?<![a-z0-9])(\d+(?:\.\d+)?)\s*([a-z]+)(?![a-z0-9])", lowered(text)):
                    if same and not others and (float(found.group(1)), self.unit_spelled(found.group(2))) in same:
                        return {"field": field, "value": found.group(0)}
        return None

    def label_fit(self, label: Any, requirement: dict) -> tuple[int, int, int]:
        """Closeness of a fact label to the property name and to the evidence sentence, as a sort key."""
        named = self.name_words(label)
        return (len(named & self.name_words(requirement["property"])), len(named & self.cited_words()), len(named))

    def holding_fact(self, key: tuple[str, str], requirement: dict) -> dict | None:
        """The property-labelled fact whose value satisfies the requirement, best label first."""
        page = self.counter.pages.get(key[0]) or {}
        held = [(str(label), str(value).strip()) for label, value in self.named_facts(page, requirement)
                if any(self.entry_says(entry, requirement, str(label)) for entry in self.entries(value))]
        if not held:
            return None
        label, value = max(held, key=lambda entry: self.label_fit(entry[0], requirement))
        return {"field": label, "value": value}

    def labelled_claim(self, key: tuple[str, str], requirement: dict) -> dict | None:
        """The fact under the best-matching label, whatever value it carries."""
        if self.kind(requirement) == "colour":
            return None
        page = self.counter.pages.get(key[0]) or {}
        named = [(self.label_fit(label, requirement), str(label), str(value).strip())
                 for label, value in (page.get("facts") or {}).items() if word_list(str(value)) and lowered(label) != "brand"]
        named = [entry for entry in named if entry[0][0] > 0]
        if not named:
            return None
        _, label, value = max(named)
        return {"field": label, "value": value}

    def cited_words(self) -> set[str]:
        """Words of the request sentence that says what the order must be justified with."""
        words: set[str] = set()
        for sentence in re.split(r"(?<=[.!?])\s+", getattr(self, "request", "")):
            low = lowered(sentence)
            if re.search(r"\bprice", low) and re.search(r"\bstock", low) and re.search(r"justif|\bback|support|explain|\bbase|\bcit(?:e|ing)\b|referenc|point|evidence|\bfacts?\b|checked|\bsaw\b|\bseen\b|observ|verified|confirm", low):
                words |= self.name_words(sentence)
        return words

    def sibling_label(self, key: tuple[str, str], requirement: dict, fact: dict) -> dict:
        """Swap in a better-matching label when it carries the same wording as the chosen fact."""
        page = self.counter.pages.get(key[0]) or {}
        facts = page.get("facts") or {}
        said = f" {' '.join(word_list(fact['value']))} "
        if fact["field"] not in facts or said == "  ":
            return fact
        best = max(((self.label_fit(label, requirement), str(label)) for label, value in facts.items()
                    if lowered(label) != "brand" and said in f" {' '.join(word_list(value))} "), default=((0, 0, 0), fact["field"]))
        if best[0] > self.label_fit(fact["field"], requirement):
            return {"field": best[1], "value": fact["value"]}
        return fact

    def claims(self, key: tuple[str, str], about: dict | None = None) -> dict | None:
        """The facts shown with an order: price, stock flag and one page fact for a requirement."""
        seen = self.counter.stock.get(key) or {}
        places = self.places(key)
        claims: list[dict] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        fact = None
        verdict = self.verdicts.get(key) or {}
        # chosen or stated requirements lead; wishes offered as a choice do not
        wish = [r for r in self.requirements if r.get("chosen") or self.is_wish(r["value"])]
        firm = [r for r in self.requirements if r not in wish and (r.get("stated") or lowered(r["value"]) in self.took_back)]
        asked = self.cited_words()
        named = [r for r in self.requirements if r not in wish and self.name_words(r["property"]) & asked]
        ordered = ([about] if about else []) + named + [r for r in firm if r not in named] + [r for r in self.requirements if r not in firm and r not in named]
        for requirement in ordered:
            fact = self.stated_at(key, requirement)
            if requirement in firm or requirement in named:
                held = None if self.kind(requirement) in ("amount", "colour") else self.holding_fact(key, requirement)
                if held and (fact is None or fact["field"] not in {label for label, _ in self.named_facts(self.counter.pages.get(key[0]) or {}, requirement)}):
                    fact = held                 # cite the property's own fact, not options or title
                elif fact is None:
                    fact = self.labelled_claim(key, requirement)
                else:
                    fact = self.sibling_label(key, requirement, fact)
            if fact:
                break
        if fact is None:
            for where, words in zip(verdict.get("where") or [], verdict.get("words") or []):
                where = re.sub(r"^facts?\s*[:.]\s*", "", str(where or ""))
                field = next((label for label in places if lowered(label) == lowered(where)), None)
                said = " ".join(word_list(words))
                if field and said and f" {said} " in f" {' '.join(word_list(places[field]))} ":
                    fact = {"field": field, "value": str(words).strip()}
                    break
        if fact:
            claims.append(fact)
        return {"claims": claims}

    def shortfall(self, key: tuple[str, str]) -> dict | None:
        """The facts shown with an abstaining order: price, stock flag and what the page offers instead."""
        seen = self.counter.stock.get(key) or {}
        page = self.counter.pages.get(key[0]) or {}
        places = self.places(key)
        claims: list[dict] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        missed = sorted((r for r in self.requirements if self.plain(key, r) < 1), key=lambda r: self.plain(key, r)) or list(self.requirements)
        for requirement in missed:
            for label, value in sorted(self.named_facts(page, requirement), key=lambda item: self.label_fit(item[0], requirement), reverse=True):
                words = " ".join(word_list(value))
                if words:
                    claims.append({"field": label, "value": str(value).strip()})
                    return {"claims": claims}
        for field in ("options", "title"):
            if " ".join(word_list(places.get(field))):
                claims.append({"field": field, "value": places[field].strip()})
                break
        return {"claims": claims}

    def look_again(self, choice: tuple[str, str]) -> None:
        """Open the requested number of fitting listings before the final choice, once things are settled."""
        counter = self.counter
        stamp = json.dumps([[(r["property"], r["value"]) for r in self.requirements], self.budget], sort_keys=True)
        if not self.look_at or self.looked_under == stamp or counter.over or counter.turns_left() < 2 or not (counter.has("compare") or counter.has("view")):
            return
        self.looked_under = stamp
        wanted = self.look_at + 2
        picked: list[str] = []
        titles: set[str] = set()
        for key in [choice] + [k for k in self.ranked() if k not in self.gone] + self.near_misses():
            title = lowered((counter.pages.get(key[0]) or {}).get("title"))
            if key[0] in picked or (title in titles and key != choice) or not self.on_sale(key):
                continue
            picked.append(key[0])
            titles.add(title)
            if len(picked) >= wanted:
                break
        if counter.has("compare"):
            calls = [act("compare", product_ids=picked[i:i + OPEN_BATCH]) for i in range(0, len(picked), OPEN_BATCH)]
        else:
            calls = [act("view", product_id=i) for i in picked]
        self.note(f"opened {len(picked)} fitting options before choosing")
        counter.send(calls)
        self.hear_quietly()

    def final_action(self, choice: tuple[str, str]) -> dict:
        if self.selection_support(choice) < 0:
            raise ValueError("Selected variant contradicts the current request")
        if choice == self.named_nearest and self.can_abstain():
            # the nearest-listing order carries the same justification as a normal one
            return act("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=self.claims(choice))
        if choice in self.counter.cart or not self.can_abstain():
            return act("place_test_order", product_id=choice[0], sku=choice[1], justification=self.claims(choice))
        self.note(f"nothing could be put in the cart: abstain, closest {choice}")
        return act("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=self.shortfall(choice))

    def nearest_now(self, key: tuple[str, str], read: bool = True) -> tuple[str, str] | None:
        """Re-read the named nearest listing and return the one to order or to name as nearest."""
        counter = self.counter
        if read and counter.has("inspect_stock") and counter.turns_left() >= 2:
            counter.send([act("inspect_stock", product_id=key[0], sku=key[1])])
            if counter.heard and self.hear()[0]:
                self.judge()
        left = [k for k in self.ranked() if k not in self.gone]
        if left and max(self.trust(k) for k in left[:12]) < LIKELY_FIT and any(self.trust(k) >= SURE_FIT for k in self.only_over()):
            left = []       # only loose matches within budget: a clearly matching over-budget listing wins
        if left:
            self.named_nearest = None
            if left[0] not in counter.cart and counter.turns_left() >= 2:
                counter.send([act("add_to_cart", product_id=left[0][0], sku=left[0][1])])
                self.hear_quietly()
            if left[0] in counter.cart:
                return left[0]
            alive = [k for k in counter.cart if k not in self.gone]
            return alive[-1] if alive else self.closest()
        over = self.only_over()
        if over:
            self.named_nearest = key if key in over else over[0]
            return self.named_nearest
        self.named_nearest = None
        alive = [k for k in counter.cart if k not in self.gone]
        return alive[-1] if alive else self.closest()

    def can_abstain(self) -> bool:
        spec = (self.counter.tools.get("place_test_order") or {}).get("parameters") or {}
        return "abstain" in (spec.get("properties") or {})

    def closest(self) -> tuple[str, str] | None:
        def nearness(key: tuple[str, str]) -> tuple:
            verdict = self.verdicts.get(key) or {}
            met = (verdict.get("met") or [])[: len(self.requirements)]
            stated = sum(1 for x, r in zip(met, self.requirements) if x and r.get("stated"))
            return (-int(bool(verdict.get("kind_ok"))), -stated, -sum(1 for x in met if x), -self.said_in_part(key, met),
                    -int(key in self.counter.cart), (self.counter.stock.get(key) or {}).get("price") or 0.0)
        open_keys = [k for k in self.verdicts if self.on_sale(k)]
        return min(open_keys, key=nearness) if open_keys else None

    def said_in_part(self, key: tuple[str, str], met: list) -> int:
        """Count unmet requirements for which the property's fact holds part of the value's words, or files a seller's
        synonym of the value as one of its own entries."""
        page = self.counter.pages.get(key[0]) or {}
        count = 0
        for position, requirement in enumerate(self.requirements):
            if position < len(met) and met[position] or re.search(r"\d", requirement["value"]):
                continue
            wanted = {singular(w) for form in self.forms(requirement) for w in form.split()}
            # a synonym (retro for vintage) never makes the listing a fit, but among near misses it is nearer than an own
            # fact that names something else
            synonyms = self.forms(requirement, loose=True) - self.forms(requirement)
            for label, value in self.named_facts(page, requirement):
                named = self.name_words(label)
                words = [w for entry in self.entries(value) for w in entry.split() if not any(same_word(w, n) for n in named)]
                if words and all(any(same_word(w, v) for v in wanted) for w in words):
                    count += 1
                    break
                if synonyms and any(" ".join(singular(w) for w in word_list(closed_up(entry)) if not any(same_word(w, n) for n in named)) in synonyms
                                    for entry in self.entries(value)):
                    count += 1
                    break
        return count

    def on_sale(self, key: tuple[str, str]) -> bool:
        seen = self.counter.stock.get(key) or {}
        price = seen.get("price")
        return seen.get("in_stock") is not False and (self.budget is None or not isinstance(price, float) or price <= self.budget + 1e-9)

    @staticmethod
    def says_value(line: str, value: str) -> bool:
        """True when the line mentions the value: all its figures, or at least one telling word."""
        figures = figures_in(value)
        if figures:
            said = set(figures_in(line))
            return all(figure in said for figure in figures)
        said_words = stems(line) | set(word_list(lowered(line)))
        words = [w for w in word_list(lowered(value)) if len(w) >= 3]
        # for multi-word values the longer words are the distinguishing ones
        words = [w for w in words if len(w) >= 4] or words
        return not words or any(w in said_words or stems(w) & said_words for w in words)

    @staticmethod
    def says_amount(text: str, amount: float) -> bool:
        return any(abs(figure - amount) < 0.005 for figure in figures_in(text))

    def percent_of_limit(self, line: str, amount: float) -> bool:
        """True when the amount is the budget raised or lowered by a percentage stated in the line."""
        if self.budget is None:
            return False
        for share in re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|per ?cent)", lowered(line)):
            for sign in (-1, 1):
                if abs(self.budget * (1 + sign * float(share) / 100) - amount) <= max(0.5, 0.002 * amount):
                    return True
        return False

    def holds_now(self, said: str) -> tuple[list[dict], bool]:
        """Requirements newly set by the lines being answered, and whether one set the budget."""
        lines = [line for line in list(self.fresh) + list(self.fresh_limit) if line and line in said]
        values = {lowered(v) for line in lines for v in self.fresh.get(line, [])}
        return [r for r in self.requirements if lowered(r["value"]) in values], any(line in self.fresh_limit for line in lines)

    def owed_news(self, said: str) -> list[dict]:
        """Requirements a reply must state; for a confirm request with no new ones, the values named."""
        news, _ = self.holds_now(said)
        if not news and re.search(r"\bconfirm|\bright\?|\bok(?:ay)?\?", lowered(said)):
            news = [r for r in self.requirements if self.says_value(said, r["value"])]
        return news

    @staticmethod
    def restated(line: str) -> str:
        """What a line asking for a confirmation states, in the shopper's words turned to 'you', without the asking part and
        the opener that only frames it ('Just making sure', 'Got it, so'); empty when nothing is left."""
        parts = []
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", str(line or "").strip()):
            kept = CONFIRM_OPENER.sub("", CONFIRM_ASK.sub("", sentence.strip()).strip()).strip(" ,;:.!?-—")
            if re.search(r"[a-z]{3}", kept, re.I):
                parts.append(re.sub(r"(?<![\w'’])(?:i(?:['’](?:m|ve|ll|d))?|me|my|mine|myself)(?![\w'’])",
                                    lambda m: YOURS.get(m.group(0).lower(), m.group(0)), kept, flags=re.I))
        return "; ".join(parts)

    def answer(self, line: str, beside: list[dict] | None = None) -> bool:
        """Reply to lines that changed a requirement; True when a message went out."""
        counter = self.counter
        if counter.over or not counter.has("message") or counter.turns_left() < 2:
            return False
        if line in self.unanswered:
            self.unanswered.remove(line)
        news = self.owed_news(line)
        if not news:
            if re.search(r"\bconfirm|\bright\?|\bok(?:ay)?\?", lowered(line)) and not counter.over:
                # a confirm request with no detected change still gets a yes, naming what it confirms in the shopper's own
                # words: a reply that only acknowledges in general words does not answer the update
                said = self.restated(line)
                counter.send([act("message", content=(f"Yes, confirmed: {said}." if said else "Yes, that is right, confirmed.")[:400])]
                             + list(beside or []))
                self.reply_sent = (counter.turn, line)
                return True
            return False
        parts = []
        for requirement in news:
            before = self.took_back.get(lowered(requirement["value"]))
            parts.append(f"the {requirement['property']} is now {requirement['value']}" + (f" instead of {before}" if before else ""))
        counter.send([act("message", content=("Yes, confirmed: " + ", and ".join(parts) + ". Nothing else changes, your budget included.")[:400])]
                     + list(beside or []))
        self.reply_sent = (counter.turn, line)
        return True

    def run(self) -> list[dict]:
        self.open_episode()
        self.study()
        choice = self.commit_loop()
        choice = self.fallback_choice(choice)
        self.place_order(choice)
        return self.counter.dialogue

    def open_left(self) -> list[tuple[str, str]]:
        """The ranked fits not given up."""
        return [k for k in self.ranked() if k not in self.gone]

    def has_room(self, reserve: int) -> bool:
        return self.counter.turns_left() > reserve and not self.late()

    def over_limit(self, price: Any) -> bool:
        return self.budget is not None and isinstance(price, float) and price > self.budget + 1e-9

    def drop_choice(self, choice: tuple[str, str]) -> None:
        """A listing lost to a sell-out or a price rise: its title marks twins, and the shopper is owed a word on it."""
        self.gone.add(choice)
        self.changed_out.discard(choice)
        self.lost_titles.add(lowered((self.counter.pages.get(choice[0]) or {}).get("title")))
        self.owed_reaction = True

    def still_fits(self, choice: tuple[str, str]) -> bool:
        """Judge again after a change; a listing that no longer fits is given up."""
        self.judge()
        if self.fits(choice):
            return True
        self.gone.add(choice)
        if choice in self.counter.cart:
            # given up for the change only: while on sale it stays a near miss, in case nothing fits the change either
            self.changed_out.add(choice)
        return False

    def held(self, key: tuple[str, str]) -> bool:
        """A carted listing a change made not fit, still in stock within the limit."""
        return key in self.changed_out and key in self.counter.cart and self.on_sale(key)

    def near_order(self) -> list[tuple[str, str]]:
        """Near misses to commit to when nothing fits: those not given up, and a held cart."""
        return [k for k in self.near_misses() if k not in self.gone or self.held(k)]

    def safe_hunt(self) -> None:
        try:
            self.hunt_best()
        except Exception as exc:    # a failed search for better must not block the order
            self.note(f"search for the best stopped: {type(exc).__name__}: {exc}")

    def answer_pending(self) -> None:
        self.answer(self.pending_line)
        self.pending_line = ""

    def open_episode(self) -> None:
        """The first turn: the question the request calls for, the listings it names, the first searches and shelf filters."""
        question = self.read_request()
        self.opening, self.opening_budget = [dict(r) for r in self.requirements if r.get("stated")], self.budget
        first: list[dict] = []
        if question and self.counter.has("message"):
            first.append(self.put(question))
        if self.listed and self.counter.has("compare"):
            first.append(act("compare", product_ids=list(dict.fromkeys(k[0] for k in self.listed))[:OPEN_BATCH]))
        shelves = self.label_guesses()[:5] if self.counter.has("filter") else []
        filters = [act("filter", category=guess, max_price=self.budget, in_stock=True, k=10) for guess in shelves]
        first.extend(self.next_searches(self.counter.group_size - len(first) - len(filters)))
        self.counter.send(first + filters)
        self.listen()
        if self.pair_again and not self.pair_chosen and self.counter.has("message") and not self.counter.over:
            self.counter.send([self.put(self.pair_question)] + self.next_searches(self.counter.group_size - 1))
            self.listen()
        if self.pair_fallback and not self.pair_chosen:
            # the pair question led nowhere: set-aside wishes count as requirements again
            self.requirements += self.set_aside
            self.opening += [dict(r) for r in self.set_aside if r.get("stated")]
            self.set_aside, self.pair_fallback = [], ""
            self.add_queries(self.value_queries(), first=True)

    def study(self) -> None:
        """Ask what the reasons call for, look until enough fits, then hunt the best by the priority."""
        try:
            self.find_out()
        except Exception as exc:    # a failed question step must not block the order
            self.note(f"asking stopped: {type(exc).__name__}: {exc}")
            self.awaiting_answer = False
        self.look(rounds=9)
        self.safe_hunt()

    def searched_again(self, open_keys: list) -> bool:
        """Nothing fits, or only loosely: search again first (by rule once the reader's own queries run out)."""
        weak = (bool(open_keys) and not self.search_asks and self.counter.turns_left() >= 14
                and max(self.trust(k) for k in open_keys[:12]) < LIKELY_FIT)
        wanting = not open_keys or weak or not self.counter.cart and not any(self.keeps_request(k) for k in open_keys)
        return bool(wanting and (self.rethink_searches() or (not open_keys and self.explore_more())))

    def note_nothing_within(self) -> None:
        near = [k for k in self.verdicts if self.just_over(k)]
        self.note(f"nothing fits within {self.budget} and no listing just over it does: moved_on={self.moved_on} brand={self.brand!r} over the limit: {len(near)} "
                  + "; ".join(f"{str((self.counter.pages.get(k[0]) or {}).get('title'))[:28]}|{self.variant_of(k).get('options')}|{(self.counter.stock.get(k) or {}).get('price')}|"
                              f"{(self.verdicts[k].get('met') or [])}|{self.verdicts[k].get('kind_ok')}" for k in near[:8]))

    def note_commit(self, choice: tuple[str, str], commits: int) -> None:
        counter = self.counter
        title = str((counter.pages.get(choice[0]) or {}).get("title") or "")[:50]
        fitting = f"{len(self.ranked())}: " + "; ".join(f"{str((counter.pages.get(k[0]) or {}).get('title') or '')[:28]}|{self.variant_of(k).get('options')}|{[self.plain(k, r) for r in self.requirements]}|{(self.verdicts.get(k) or {}).get('by')}" for k in self.ranked()[:4])
        self.note(f"commit {commits}: {choice} {title!r} fits={self.fits(choice)} turn={counter.turn} pages={len(counter.pages)} spent={self.reader.spent:.4f} calls={self.reader.calls} fitting: {fitting}")

    def commit_loop(self) -> tuple[str, str] | None:
        """Cart the best fit and keep it through what the shopper says next; up to five commits."""
        commits = 0
        choice: tuple[str, str] | None = None
        while not self.counter.over and self.counter.turns_left() >= 2 and commits < 5:
            if self.hunt_stale and self.counter.cart and not self.late():
                self.safe_hunt()
            self.read_pending()
            flushed = self.glossary.flushes
            revision = self.__dict__.get("unit_vocabulary_revision", 0)
            self.learn_words(flush=True)
            if self.glossary.flushes != flushed or self.__dict__.get("unit_vocabulary_revision", 0) != revision:
                self.judge()
            self.rank_by_priority(every=True)
            self.audit_selection()
            open_keys = self.open_left()
            if not open_keys and not self.kind_word_released and any(self.shelf_kind_word(r) for r in self.requirements):
                self.kind_word_released = True
                self.note(f"nothing fits with the shelf's kind word: {[r['value'] for r in self.requirements if self.shelf_kind_word(r)]} "
                          "is now met by the shelf itself")
                self.judge()
                continue
            if self.searched_again(open_keys):
                continue
            if not open_keys and self.can_abstain():
                over = self.only_over()
                if not over and not self.over_noted:
                    self.over_noted = True
                    self.note_nothing_within()
                if over:
                    # nothing in budget meets everything but a pricier listing does: name it as nearest
                    choice = self.named_nearest = over[0]
                    title = str((self.counter.pages.get(choice[0]) or {}).get("title") or "")[:50]
                    self.note(f"nothing fits within {self.budget}: nearest {choice} {title!r} at {(self.counter.stock.get(choice) or {}).get('price')} "
                              f"turn={self.counter.turn} pages={len(self.counter.pages)}")
                    return choice
            order = open_keys or self.near_order()
            if not order:
                return choice
            if not self.counter.cart:
                # the first cart favours the shopper's chosen values, then the request as written
                order.sort(key=lambda k: (not self.meets_chosen(k), not self.keeps_request(k)))
            choice = order[0]
            commits += 1
            self.note_commit(choice, commits)
            outcome = self.hold_commit(choice)
            if outcome == "done":
                return choice
            if outcome == "drop":
                choice = None
        return choice

    def hold_commit(self, choice: tuple[str, str]) -> str:
        """Cart the choice and hear what follows: 'done' keeps it, 'drop' gives it up, 'again' commits once more."""
        counter = self.counter
        group = []
        if choice not in counter.cart:
            group.append(act("add_to_cart", product_id=choice[0], sku=choice[1]))
        if counter.has("inspect_stock"):
            group.append(act("inspect_stock", product_id=choice[0], sku=choice[1]))
        if group and group[0]["name"] == "add_to_cart":
            group += self.stock_reads(counter.group_size - len(group), choice, adding=True)
        counter.send(group)
        seen = counter.stock.get(choice) or {}
        priced_over = self.over_limit(seen.get("price"))
        held = [(r["property"], r["value"]) for r in self.requirements]
        changed, asks = self.hear()
        rewritten = [(r["property"], r["value"]) for r in self.requirements] != held
        if seen.get("in_stock") is False or priced_over:
            self.drop_choice(choice)
            self.pending_line = ""
            self.after_loss(choice)
            return "drop"
        if changed:
            if not self.still_fits(choice):
                self.rework_after_change(choice, asks)
                return "drop"
            if rewritten and not self.firm(choice) and not self.late():
                self.dig_after_change()
                top = next(iter(self.open_left()), None)
                if top is not None and top != choice and self.surer(top, choice):
                    return "drop"
        if asks and self.pending_line:
            self.answer_pending()
            if self.hear()[0]:
                return "again"
        if counter.turn > int((counter.stock.get(choice) or {}).get("turn") or 0) and counter.has("inspect_stock") and counter.turns_left() >= 3:
            # price and stock may have moved since the last read
            counter.send([act("inspect_stock", product_id=choice[0], sku=choice[1])])
            late_change = self.hear()[0]
            seen = counter.stock.get(choice) or {}
            if seen.get("in_stock") is False or self.over_limit(seen.get("price")):
                self.drop_choice(choice)
                return "drop"
            if late_change and not self.still_fits(choice):
                return "drop"
        if self.unanswered and counter.has("message") and counter.turns_left() >= 3:
            self.reply_before_paying(choice)
            if self.hear()[0] and not self.still_fits(choice):
                return "drop"
        return "done"

    def after_loss(self, choice: tuple[str, str]) -> None:
        """A lost listing frequently has a twin elsewhere on the shelf; with few firm fits left the search widens."""
        if self.has_room(TURN_RESERVE):
            self.refill(choice, wide=not any(self.firm(k) for k in self.open_left()))
        left = self.open_left()
        if len([k for k in left if self.firm(k)]) < 2 and self.has_room(TURN_RESERVE):
            # too few firm listings left: widen the search before another sell-out strands the order
            self.kin_done.clear()
            self.add_queries(self.kin_queries() + self.shelf_queries(6), first=True)
            self.look(rounds=3 if left else 5, enough=2 if left else 1)

    def rework_after_change(self, choice: tuple[str, str], asks: bool) -> None:
        """The carted listing no longer fits the changed wants: search the new values, by the reader's words and by rule."""
        counter = self.counter
        if self.has_room(CHANGE_RESERVE):
            replying = bool(asks and self.pending_line and counter.has("message") and counter.turns_left() > CHANGE_RESERVE + 1)
            fresh = self.next_searches(counter.group_size - 1 if replying else counter.group_size)
            sent = False
            if replying:
                # the reply rides along with these searches to spare a turn
                line, self.pending_line = self.pending_line, ""
                sent = self.answer(line, beside=fresh)
            if fresh and not sent:
                counter.send(fresh)
            if fresh or sent:
                self.hear_quietly()
            self.read_rows(choice)
            self.judge()
        if self.has_room(TURN_RESERVE + 2):
            # also search by rule: the best fit for the new values may not surface from their own queries
            self.explored = 0
            self.explore_more()
        if not self.open_left() and self.has_room(CHANGE_RESERVE):
            # a changed want is usually met by another variant or a relisting of the same article
            self.refill(choice, wide=False)
        if not self.open_left() and self.has_room(CHANGE_RESERVE):
            self.look(rounds=4, enough=1)
        if self.open_left():
            self.dig_after_change()

    def fallback_choice(self, choice: tuple[str, str] | None) -> tuple[str, str] | None:
        """With no choice left: the nearest over the limit, the last live cart line, or the closest listing on sale."""
        counter = self.counter
        if choice is None and not counter.over and self.can_abstain() and not self.open_left():
            over = self.only_over()
            if over:
                choice = self.named_nearest = over[0]
        if choice is None and counter.cart and not counter.over:
            alive = [k for k in counter.cart if k not in self.gone]
            choice = alive[-1] if alive else None
        if choice is None and not counter.over:
            # no choice left: order the closest listing on sale, or name it as closest where abstaining is allowed
            self.judge()
            nearest = self.closest()
            if nearest is not None and nearest not in counter.cart and counter.turns_left() >= 2:
                counter.send([act("add_to_cart", product_id=nearest[0], sku=nearest[1])])
                self.hear_quietly()
            if nearest is not None and (nearest in counter.cart or self.can_abstain()):
                choice = nearest
        return choice

    def repick(self, choice: tuple[str, str], keep: bool) -> tuple[str, str] | None:
        """After a change at the order: the named nearest is read again; a listing that no longer fits gives way to the cart's next."""
        if choice == self.named_nearest:
            return self.nearest_now(choice, read=False)
        if self.fits(choice):
            return choice
        self.gone.add(choice)
        return self.recart() or (choice if keep else None)


    def place_order(self, choice: tuple[str, str] | None) -> None:
        """Order the choice; a refused order (a pending shopper line, say) means: read the line in, then retry."""
        for _ in range(3):
            if choice is None or self.counter.over or self.counter.turns_left() < 1:
                break
            if self.unanswered and self.counter.has("message") and self.counter.turns_left() >= 2:
                self.reply_before_paying(choice)
            if choice != self.named_nearest:
                self.look_again(choice)
            elif (choice := self.nearest_now(choice)) is None:
                break
            if self.counter.heard and self.hear()[0]:
                self.judge()
                choice = self.repick(choice, keep=True)
                if choice is None:
                    break
            if choice != self.named_nearest:
                self.audit_selection([choice])
                replacement = self.repair_selection(choice)
                if replacement is None:
                    break
                if replacement != choice:
                    choice = replacement
                    continue
            observations = self.counter.send([self.final_action(choice)])
            if self.counter.over:
                break
            changed, asks = self.hear()
            if asks and self.pending_line and self.counter.turns_left() >= 2:
                self.answer_pending()
                changed = self.hear()[0] or changed
            if changed and self.counter.turns_left() >= 3:
                self.judge()
                choice = self.repick(choice, keep=False)
            if not observations:
                break


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    errand = Errand(problem_data)
    try:
        return errand.run()
    except Exception as exc:  # still return the dialogue, after one last order attempt
        errand.counter.dialogue.append({"role": "assistant", "content": f"agent error: {type(exc).__name__}: {exc}"})
        try:
            errand.last_resort()
        except Exception as late:
            errand.counter.dialogue.append({"role": "assistant", "content": f"agent error at the last order: {type(late).__name__}: {late}"})
        return errand.counter.dialogue


__all__ = ["agent_main"]
