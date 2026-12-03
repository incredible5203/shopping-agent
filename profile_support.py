"""Generic live-observation helpers. No fixed product, attribute or unit tables."""
from __future__ import annotations
import json
import math
import re
from copy import deepcopy
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

def _domain(product):
    # Labels are inferred from this episode's opened records by its planner.
    label = getattr(product, "profile_label", "unknown")
    confidence = getattr(product, "profile_confidence", 0.0)
    return (label, confidence) if confidence >= .55 else ("unknown", confidence)

def _words(value: Any) -> list[str]:
    text = re.sub('([a-z])([A-Z])', '\\1 \\2', str(value))
    return re.findall('[a-z0-9]+', text.casefold())

def _key(value: Any) -> str:
    return ' '.join(_words(value))
_ID_KEYS = {'id', 'identifier', 'product id', 'listing id', 'item id', 'article id', 'offer id', 'sku', 'ref', 'reference', 'code', 'product ref', 'listing ref', 'item ref'}
_TITLE_KEYS = {'title', 'name', 'product name', 'item name', 'listing name', 'headline', 'display name'}
_CATEGORY_KEYS = {'category', 'category name', 'category label', 'department', 'shelf', 'aisle', 'product category'}
_ATTRIBUTE_KEYS = {'attributes', 'properties', 'specifications', 'specs', 'technical specifications', 'characteristics', 'facts'}
_DESCRIPTION_KEYS = {'description', 'details', 'summary', 'product description'}
_PAGING_KEYS = {'page', 'page number', 'offset', 'cursor', 'page token', 'next token', 'continuation token', 'limit', 'page size'}

def _first(record: dict[str, Any], names: set[str]) -> Any:
    return next((value for name, value in record.items() if _key(name) in names), None)

def _decode(value: Any) -> Any:
    if isinstance(value, str) and len(value) <= 1000000 and value.lstrip().startswith(('{', '[')):
        try:
            return json.loads(value)
        except ValueError:
            pass
    return value

def _attributes(record: dict[str, Any]) -> dict[str, Any]:
    """Keep the actual property names, including body/handle/strap qualifiers."""
    output: dict[str, Any] = {}

    def flatten(value: Any, path: str='', depth: int=0) -> None:
        if depth > 5 or len(output) >= 100:
            return
        if isinstance(value, dict):
            for name, entry in value.items():
                full_name = f'{path} {name}'.strip()
                if isinstance(entry, dict):
                    flatten(entry, full_name, depth + 1)
                else:
                    output[full_name] = entry
        elif isinstance(value, list):
            for entry in value[:100]:
                if isinstance(entry, dict):
                    name = _first(entry, {'name', 'key', 'property', 'label'})
                    val = _first(entry, {'value', 'values'})
                    if isinstance(name, str) and val is not None:
                        output[name] = val
    for name, value in record.items():
        if _key(name) in _ATTRIBUTE_KEYS:
            flatten(value)
    return output

@dataclass
class Product:
    identifier: str
    title: str = ''
    category: str = ''
    attributes: dict[str, Any] = field(default_factory=dict)
    description: str = ''
    opened: bool = False
    stale: bool = False
    source: str = ''
    profile_label: str = 'unknown'
    profile_confidence: float = 0.0
    profile_evidence_fields: tuple[str, ...] = ()
    profile_evidence: dict[str, Any] = field(default_factory=dict)

def _products(observation: Any, *, full: bool, source: str, context_id: str='') -> list[Product]:
    """Conservative structural extraction; unfamiliar records remain model-readable."""
    result: dict[str, Product] = {}
    nodes = 0

    def visit(value: Any, depth: int=0) -> None:
        nonlocal nodes
        nodes += 1
        if depth > 12 or nodes > 5000:
            return
        if isinstance(value, list):
            for entry in value[:1000]:
                visit(entry, depth + 1)
        elif isinstance(value, dict):
            identifier = _first(value, _ID_KEYS)
            title = _first(value, _TITLE_KEYS)
            category = _first(value, _CATEGORY_KEYS)
            attrs = _attributes(value)
            description = _first(value, _DESCRIPTION_KEYS)
            if identifier is None and depth <= 3 and context_id and attrs:
                identifier = context_id
            meaningful = attrs or title is not None or category is not None
            if isinstance(identifier, (str, int)) and (not isinstance(identifier, bool)) and meaningful:
                identifier = str(identifier)
                attribute_block = any((_key(name) in _ATTRIBUTE_KEYS for name in value))
                result[identifier] = Product(identifier=identifier, title=str(title or ''), category=str(category or ''), attributes=attrs, description=str(description or ''), opened=full and attribute_block, source=source)
            for name, entry in value.items():
                if _key(name) in _ATTRIBUTE_KEYS | {'seller', 'vendor', 'brand', 'shop', 'store', 'merchant', 'offer sold by', 'variants', 'available variants', 'sku variants', 'skus', 'options', 'option values'}:
                    continue
                if isinstance(entry, (dict, list)):
                    visit(entry, depth + 1)
    visit(_decode(observation))
    return list(result.values())

@dataclass
class SearchObservation:
    words: frozenset[str]
    filters: str
    ids: frozenset[str]
    total: int | None
    complete: bool

def _search_metadata(value: Any, row_count: int) -> tuple[int | None, bool]:
    totals: set[int] = set()
    has_more = False

    def visit(item: Any, depth: int=0) -> None:
        nonlocal has_more
        if not isinstance(item, dict) or depth > 3:
            return
        for name, val in item.items():
            key = _key(name)
            if key in {'total', 'total count', 'total results', 'result count', 'total matches'}:
                if isinstance(val, int) and (not isinstance(val, bool)) and (val >= 0):
                    totals.add(val)
            if key in {'has more', 'more', 'next page', 'next cursor', 'next token', 'next page token', 'continuation token'} and val:
                has_more = True
            if isinstance(val, dict):
                visit(val, depth + 1)
    visit(_decode(value))
    total = next(iter(totals)) if len(totals) == 1 else None
    return (total, not has_more and total is not None and (total == row_count))

class StoreProfile:
    """A revisable evidence ledger, rather than a world-ID classifier."""

    def __init__(self) -> None:
        self.products: dict[str, Product] = {}
        self.searches: list[SearchObservation] = []
        self.version = 0
        self.reprofile_remaining = 0
        self._known_domains: set[str] = set()
        self._baseline_ready = False

    @property
    def opened(self) -> list[Product]:
        return [product for product in self.products.values() if product.opened and (not product.stale)]

    @staticmethod
    def label_evidence(product: Product, fields: tuple[str, ...]) -> dict[str, Any] | None:
        """Resolve exact observed fields; IDs and shop metadata are not evidence."""
        evidence = {}
        for name in fields:
            value = product.title if name == '@title' else product.description if name == '@description' else product.attributes.get(name)
            if value is None or isinstance(value, str) and not value.strip():
                return None
            evidence[name] = deepcopy(value)
        return evidence

    def set_label(self, identifier: str, label: str, evidence_fields, *, confidence: float = .7) -> bool:
        """Install a provisional label supported by this opened product's facts.

        ``@title`` and ``@description`` select actual text; other names are
        exact observed attribute keys. A label never creates a requirement.
        """
        product = self.products.get(str(identifier))
        if product is None or not product.opened or product.stale or not isinstance(label, str) or not label.strip():
            return False
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1 or not math.isfinite(confidence):
            return False
        if not isinstance(evidence_fields, (list, tuple)) or not evidence_fields or any(not isinstance(name, str) or not name for name in evidence_fields):
            return False
        fields = tuple(dict.fromkeys(evidence_fields))
        evidence = self.label_evidence(product, fields)
        if evidence is None:
            return False
        label = label.strip()
        newer = (label, float(confidence), fields, evidence)
        previous = (product.profile_label, product.profile_confidence, product.profile_evidence_fields, product.profile_evidence)
        if newer == previous:
            return True
        novel = label != 'unknown' and confidence >= .55 and label not in self._known_domains
        if novel and self._baseline_ready and self._known_domains:
            self.reprofile_remaining = max(self.reprofile_remaining, 2)
        product.profile_label, product.profile_confidence, product.profile_evidence_fields, product.profile_evidence = newer
        if label != 'unknown' and confidence >= .55:
            self._known_domains.add(label)
        self.version += 1
        return True

    def ingest(self, observation: Any, *, role: str, source: str='', args: dict[str, Any] | None=None, query_field: str | None=None) -> None:
        args = args or {}
        context_id = ''
        if role == 'detail':
            ids = [str(value) for name, value in args.items() if _key(name) in _ID_KEYS and isinstance(value, (str, int)) and (not isinstance(value, bool))]
            if len(ids) == 1:
                context_id = ids[0]
        records = _products(observation, full=role in {'detail', 'compare'}, source=source, context_id=context_id)
        for record in records:
            previous = self.products.get(record.identifier)
            partial_detail = False
            if previous and previous.opened and (not record.opened):
                if role not in {'detail', 'compare'}:
                    continue
                partial_detail = True
                record.attributes = previous.attributes
                record.opened = True
                record.stale = True
            if record.opened and previous:
                record.title = record.title or previous.title
                record.category = record.category or previous.category
                record.description = record.description or previous.description
            label_changed = False
            if previous and previous.profile_evidence_fields:
                if self.label_evidence(record, previous.profile_evidence_fields) == previous.profile_evidence:
                    record.profile_label = previous.profile_label
                    record.profile_confidence = previous.profile_confidence
                    record.profile_evidence_fields = previous.profile_evidence_fields
                    record.profile_evidence = deepcopy(previous.profile_evidence)
                else:
                    label_changed = previous.profile_label != 'unknown'
            if previous and all(getattr(previous, name) == getattr(record, name) for name in Product.__dataclass_fields__ if name != 'source'):
                previous.source = record.source
                continue
            old_keys = {_key(key) for key in previous.attributes} if previous and previous.opened else set()
            new_keys = {_key(key) for key in record.attributes}
            changed_shape = bool(previous and previous.opened and old_keys and (len(old_keys & new_keys) / len(old_keys | new_keys) < 0.5))
            if label_changed or changed_shape or partial_detail:
                self.reprofile_remaining = 2
            elif record.opened and (not record.stale) and self.reprofile_remaining:
                self.reprofile_remaining -= 1
            self.products[record.identifier] = record
            self.version += 1
            if len(self.opened) >= 3:
                self._baseline_ready = True
        if role == 'search' and query_field and isinstance(args.get(query_field), str):
            words = frozenset(_words(args[query_field]))
            fixed = {name: value for name, value in args.items() if name != query_field and _key(name) not in _PAGING_KEYS}
            filters = json.dumps({'tool': source, 'args': fixed}, sort_keys=True, default=str)
            ids = frozenset((record.identifier for record in records))
            total, complete = _search_metadata(observation, len(ids))
            search = SearchObservation(words, filters, ids, total, complete)

            def later_page(name: str, value: Any) -> bool:
                normalized = _key(name)
                if normalized in {'page', 'page number'}:
                    return value not in (None, '', 0, 1)
                return normalized in _PAGING_KEYS - {'limit', 'page size'} and value not in (None, '', 0)
            paginated = any((later_page(name, value) for name, value in args.items()))
            if words and (not paginated):
                self.searches = [old for old in self.searches if (old.words, old.filters) != (words, filters)]
                self.searches.append(search)
                self.searches = self.searches[-24:]

    def search_behavior(self) -> dict[str, Any]:
        evidence: dict[str, set[tuple]] = {'any_word': set(), 'all_words': set()}
        strong: set[str] = set()
        for left in self.searches:
            for right in self.searches:
                if left.filters != right.filters or not left.words < right.words:
                    continue
                mode = None
                if left.complete and right.complete and left.ids and right.ids:
                    if left.ids < right.ids:
                        mode = 'any_word'
                    elif right.ids < left.ids:
                        mode = 'all_words'
                    if mode:
                        strong.add(mode)
                elif left.total is not None and right.total is not None:
                    if right.total > left.total:
                        mode = 'any_word'
                    elif right.total < left.total:
                        mode = 'all_words'
                if mode:
                    evidence[mode].add((tuple(sorted(left.words)), tuple(sorted(right.words))))
        active = [mode for mode, pairs in evidence.items() if pairs]
        if len(active) != 1:
            return {'mode': 'unknown', 'confidence': 'conflicting' if active else 'unobserved', 'pairs': sum(map(len, evidence.values()))}
        mode = active[0]
        count = len(evidence[mode])
        return {'mode': mode, 'confidence': 'observed' if mode in strong or count >= 2 else 'tentative', 'pairs': count}

    def summary(self) -> dict[str, Any]:
        opened = self.opened
        domains = Counter((_domain(product)[0] for product in opened))
        known = sum((count for name, count in domains.items() if name != 'unknown'))
        ranked = [(name, count) for name, count in domains.most_common() if name != 'unknown']
        dominant = ranked[0][0] if ranked else 'unknown'
        share = ranked[0][1] / len(opened) if ranked and opened else 0.0
        heterogeneous = len(ranked) >= 2 and (ranked[1][1] >= 2 or (len(opened) >= 3 and share < 0.75))
        catalog = 'mixed' if heterogeneous else dominant if len(opened) >= 3 and share >= 0.75 else 'undetermined'
        confidence = 'low' if len(opened) < 3 or known < 3 else 'moderate' if len(opened) < 5 or share < 0.8 else 'high'
        groups: dict[str, list[Product]] = defaultdict(list)
        for product in opened:
            groups[product.category or '<category unobserved>'].append(product)
        categories = []
        for category, products in groups.items():
            counts: Counter[str] = Counter()
            labels: dict[str, str] = {}
            examples: dict[str, list[str]] = defaultdict(list)
            for product in products:
                normalized = {_key(name): (name, value) for name, value in product.attributes.items()}
                counts.update(normalized.keys())
                for normalized_name, (name, value) in normalized.items():
                    labels[normalized_name] = name
                    value_text = json.dumps(value, ensure_ascii=False, default=str)[:90]
                    if value_text not in examples[normalized_name]:
                        examples[normalized_name].append(value_text)
            ordered = sorted(counts, key=lambda name: (-counts[name], name))
            categories.append({'label': category, 'opened': len(products), 'domains': dict(Counter((_domain(product)[0] for product in products))), 'attribute_prevalence': [{'key': labels[name], 'count': counts[name], 'share': round(counts[name] / len(products), 3), 'values': examples[name][:3], 'question_priority': 'candidate' if len(products) >= 3 and counts[name] / len(products) >= 0.5 else 'uncertain'} for name in ordered[:20]]})
        return {'version': self.version, 'opened_products': len(opened), 'search_rows_only': sum((not product.opened for product in self.products.values())), 'stale_opened_products': sum((product.opened and product.stale for product in self.products.values())), 'catalog_type': catalog, 'domain_counts': dict(domains), 'confidence': confidence, 'heterogeneous': heterogeneous, 'requires_reprofile': bool(self.reprofile_remaining), 'reprofile_samples_remaining': self.reprofile_remaining, 'search_behavior': self.search_behavior(), 'categories': categories, 'labels': [{'id': product.identifier, 'label': _domain(product)[0], 'confidence': product.profile_confidence, 'evidence_fields': list(product.profile_evidence_fields)} for product in opened if product.profile_evidence_fields]}

class ToolCatalog:
    """Infer read roles from supplied schemas; tool names are never fabricated."""

    def __init__(self, tools: list[dict[str, Any]]) -> None:
        self.tools: dict[str, dict[str, Any]] = {}
        self.roles: dict[str, str] = {}
        self.query_fields: dict[str, str] = {}
        for tool in tools:
            function = tool.get('function') if isinstance(tool, dict) else None
            if not isinstance(function, dict) or not isinstance(function.get('name'), str):
                continue
            name = function['name']
            if name in self.tools:
                raise ValueError(f'duplicate environment tool: {name}')
            self.tools[name] = tool
            body_description = _key(function.get('description', ''))
            description = _key(name) + ' ' + body_description
            schema = function.get('parameters') or {}
            properties = schema.get('properties') or {}
            query_fields = [key for key, spec in properties.items() if isinstance(spec, dict) and spec.get('type') == 'string' and (_key(key) in {'query', 'q', 'keywords', 'search', 'search text', 'search terms'} or re.search('search (?:words|terms|query)|free text', str(spec.get('description', '')), re.I))]
            name_words = set(_words(name))
            read_name = bool(re.match(r'^(?:get|read|view|show|fetch|inspect|calculate|preview)\b', _key(name))) and not name_words & {'and', 'then', 'buy', 'remove', 'update', 'delete', 'reserve', 'finish', 'decline', 'refuse', 'cancel', 'add'}
            mutation_name = bool(name_words & {'checkout', 'purchase', 'buy', 'order', 'cart', 'basket', 'remove', 'update', 'delete', 'reserve', 'finish', 'decline', 'refuse', 'cancel', 'add'}) and not read_name
            # A checkout total is an object being read, not a checkout action.
            # Read-like names never override an actual mutating description.
            mutation_description = bool(re.search(r'\b(?:place|places|submit|submits|complete|completes|finalize|finalizes|finalise|finalises) (?:an? |the )?order\b|\b(?:add|adds|remove|removes|update|updates|change|changes|clear|clears)\b.{0,30}\b(?:cart|basket)\b|^(?:use this tool to |this tool (?:will |can )?)?checkout\b|\b(?:and|then) (?:checkout|check out)\b|\b(?:perform|performs|execute|executes|start|starts|trigger|triggers) (?:the )?checkout\b|\bchecks? out\b|\b(?:finish|finishes|end|ends) (?:the )?episode\b|^(?:use this tool to |this tool (?:will |can )?)?(?:buy|purchase|reserve|decline|refuse|cancel)\b', body_description))
            mutation_description |= bool(re.search(r'\b(?:buys|purchases|reserves|declines|refuses|cancels)\b|\b(?:and|then) (?:will |can )?(?:buy|purchase|reserve|decline|refuse|cancel)\b|\b(?:submit|submits) (?:an? |the )?(?:purchase|checkout|cart|basket)\b', body_description))
            mutation_description |= bool(re.search(r'\b(?:set|sets|modify|modifies|replace|replaces)\b.{0,30}\b(?:cart|basket)\b|\b(?:perform|performs|execute|executes|trigger|triggers|finalize|finalizes|finalise|finalises) (?:an? |the )?(?:purchase|order|cart|basket)\b', body_description))
            messaging = bool(name_words & {'message', 'ask', 'say', 'chat'}) or bool(re.search('\\b(?:send|sends|sending) (?:a |the )?(?:message|note)\\b|\\b(?:message|messages|ask|asks|question) (?:the |a )?(?:shopper|customer)\\b', description))
            full_view = bool(re.search('\\b(attributes|specifications|properties|specs)\\b|(?:product|listing|item) (?:detail|details|page)|(?:full|complete) (?:product|listing|item)', description))
            if mutation_name or mutation_description:
                role = 'other'
            elif messaging:
                role = 'message'
            elif re.search('\\bcompare\\b', description) and re.search('\\b(products|product|listings|listing|items|item|attributes|specifications)\\b', description):
                role = 'compare' if full_view else 'search'
            elif query_fields and re.search('\\bsearch\\b', description):
                role = 'search'
            elif full_view:
                role = 'detail'
            elif re.search('\\b(search|browse|list)\\b', _key(name)) or (re.search('\\b(search|browse|catalog|catalogue|find|list)\\b', description) and (not re.search('\\b(attributes|specifications|properties)\\b', description))):
                role = 'search'
            else:
                role = 'unknown'
            self.roles[name] = role
            if len(query_fields) == 1:
                self.query_fields[name] = query_fields[0]

    @property
    def profiling_tools(self) -> list[dict[str, Any]]:
        reads = [tool for name, tool in self.tools.items() if self.roles[name] in {'search', 'detail', 'compare', 'message'}]
        return reads if any((self.roles[name] in {'detail', 'compare'} for name in self.tools)) else []

def _json_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all((_json_equal(value, right[name]) for name, value in left.items()))
    if isinstance(left, list):
        return len(left) == len(right) and all((_json_equal(a, b) for a, b in zip(left, right)))
    return left == right

def _schema_errors(value: Any, schema: Any, root: dict[str, Any] | None=None, path: str='$', depth: int=0) -> list[str]:
    """Validate common JSON Schema constraints before any environment mutation.

    Unknown annotation/extension keywords are ignored, as JSON Schema specifies.
    Local references and composition are supported without another dependency.
    """
    if depth > 40:
        return [f'{path}: schema nesting limit']
    if schema is True:
        return []
    if schema is False:
        return [f'{path}: forbidden value']
    if not isinstance(schema, dict):
        return [f'{path}: invalid supplied schema']
    root = root if root is not None else schema
    errors: list[str] = []
    if '$ref' in schema:
        ref = schema['$ref']
        if not isinstance(ref, str) or not ref.startswith('#/'):
            return [f'{path}: unsupported non-local schema reference']
        target: Any = root
        try:
            for part in ref[2:].split('/'):
                target = target[part.replace('~1', '/').replace('~0', '~')]
        except (KeyError, TypeError):
            return [f'{path}: unresolved supplied schema reference']
        errors += _schema_errors(value, target, root, path, depth + 1)
    for branch in schema.get('allOf', []):
        errors += _schema_errors(value, branch, root, path, depth + 1)
    if 'anyOf' in schema and (not any((not _schema_errors(value, branch, root, path, depth + 1) for branch in schema['anyOf']))):
        errors.append(f'{path}: does not satisfy anyOf')
    if 'oneOf' in schema and sum((not _schema_errors(value, branch, root, path, depth + 1) for branch in schema['oneOf'])) != 1:
        errors.append(f'{path}: does not satisfy exactly one oneOf branch')
    if 'not' in schema and (not _schema_errors(value, schema['not'], root, path, depth + 1)):
        errors.append(f'{path}: matches forbidden schema')
    if 'if' in schema:
        branch = 'else' if _schema_errors(value, schema['if'], root, path, depth + 1) else 'then'
        if branch in schema:
            errors += _schema_errors(value, schema[branch], root, path, depth + 1)
    if 'enum' in schema and (not any((_json_equal(value, option) for option in schema['enum']))):
        errors.append(f'{path}: not an allowed enum value')
    if 'const' in schema and (not _json_equal(value, schema['const'])):
        errors.append(f'{path}: differs from const')
    types = schema.get('type', [])
    types = [types] if isinstance(types, str) else types
    predicates = {'object': lambda: isinstance(value, dict), 'array': lambda: isinstance(value, list), 'string': lambda: isinstance(value, str), 'integer': lambda: isinstance(value, (int, float)) and (not isinstance(value, bool)) and math.isfinite(value) and (value == int(value)), 'number': lambda: isinstance(value, (int, float)) and (not isinstance(value, bool)) and math.isfinite(value), 'boolean': lambda: isinstance(value, bool), 'null': lambda: value is None}
    if types and (not any((kind in predicates and predicates[kind]() for kind in types))):
        return errors + [f'{path}: expected {types}']
    if isinstance(value, dict):
        properties = schema.get('properties', {})
        for name in schema.get('required', []):
            if name not in value:
                errors.append(f'{path}: missing required field {name}')
        for name, entry in value.items():
            matching = [spec for pattern, spec in schema.get('patternProperties', {}).items() if re.search(pattern, name)]
            if name in properties:
                errors += _schema_errors(entry, properties[name], root, f'{path}.{name}', depth + 1)
            for spec in matching:
                errors += _schema_errors(entry, spec, root, f'{path}.{name}', depth + 1)
            if name not in properties and (not matching):
                errors += _schema_errors(entry, schema.get('additionalProperties', True), root, f'{path}.{name}', depth + 1)
        for name, dependents in schema.get('dependentRequired', {}).items():
            if name in value:
                errors += [f'{path}: {name} requires {other}' for other in dependents if other not in value]
        if len(value) < schema.get('minProperties', 0) or len(value) > schema.get('maxProperties', math.inf):
            errors.append(f'{path}: property count outside bounds')
    elif isinstance(value, list):
        if len(value) < schema.get('minItems', 0) or len(value) > schema.get('maxItems', math.inf):
            errors.append(f'{path}: array length outside bounds')
        if schema.get('uniqueItems') and any((_json_equal(item, previous) for index, item in enumerate(value) for previous in value[:index])):
            errors.append(f'{path}: duplicate array entries')
        prefix = schema.get('prefixItems', [])
        items = schema.get('items', True)
        for index, item in enumerate(value):
            spec = prefix[index] if index < len(prefix) else items[index] if isinstance(items, list) and index < len(items) else schema.get('additionalItems', True) if isinstance(items, list) else items
            errors += _schema_errors(item, spec, root, f'{path}[{index}]', depth + 1)
        if 'contains' in schema:
            count = sum((not _schema_errors(item, schema['contains'], root, path, depth + 1) for item in value))
            if count < schema.get('minContains', 1) or count > schema.get('maxContains', math.inf):
                errors.append(f'{path}: contains count outside bounds')
    elif isinstance(value, str):
        if len(value) < schema.get('minLength', 0) or len(value) > schema.get('maxLength', math.inf):
            errors.append(f'{path}: string length outside bounds')
        if 'pattern' in schema and (not re.search(schema['pattern'], value)):
            errors.append(f'{path}: string fails pattern')
    elif isinstance(value, (int, float)) and (not isinstance(value, bool)):
        if not math.isfinite(value):
            errors.append(f'{path}: non-finite number')
        for name, bad in (('minimum', lambda bound: value < bound), ('maximum', lambda bound: value > bound), ('exclusiveMinimum', lambda bound: value <= bound), ('exclusiveMaximum', lambda bound: value >= bound)):
            if name in schema and bad(schema[name]):
                errors.append(f'{path}: fails {name}')
        if 'multipleOf' in schema and schema['multipleOf'] > 0 and ((Fraction(str(value)) / Fraction(str(schema['multipleOf']))).denominator != 1):
            errors.append(f'{path}: fails multipleOf')
    return errors
