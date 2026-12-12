class Interview:

    def _state(self) -> None:
        self.asked = False
        self.lane_misses: dict[int, int] = {}
        self.lane_rank: dict[int, dict[str, int]] = {}
        self.lane_asked: dict[int, set[str]] = {}
        self.plan_order: list[int] = []
        self.lanes: dict[int, list[str]] = {}
        self.lane_found: dict[int, int] = {}
        self.lane_spent: dict[int, int] = {}
        self.lane_used: dict[int, set[str]] = {}
        self.late_asked = False
        self.one_product: set[int] = set()
        self.list_asks = 0
        self.follow_up: list[tuple[int, list[str], bool]] = []
        self.ask_mode = 'lists'
        self.wide_ok = False
        self.mode_set: set[str] = set()
        self.hear_reads = 0
        self.quiet_lists: list[tuple[int, list[str]]] = []

    def ready_to_ask(self) -> bool:
        if self.asked or not self.roles.get('ask') or self.msgs_free() <= 0:
            return False
        if self.left() <= self.limits.ask_keep or self.clock() > self.limits.ask_by:
            return False
        opened = len(self.full)
        if self.loop_calls < self.limits.ask_turns and (not all((self.records_of_item(n) for n in range(1, len(self.items) + 1)))):
            return False
        if opened >= 3 * len(self.items) + 1:
            return True
        return self.step >= max(self.limits.ask_after, self.max_steps // self.limits.ask_share)

    def message_args(self, text: str) -> dict[str, Any] | None:
        name = self.roles.get('ask')
        schema = self.schemas.get(name or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v) and ('const' not in v)]
        pool = [k for k in required if k in texts] or texts
        args: dict[str, Any] = {}
        if pool:
            args[max(pool, key=lambda k: (not re.search(NOT_MESSAGE, _snake(k), re.I), bool(re.search(MESSAGE_FIELD, _snake(k), re.I)), props[k].get('maxLength') or 10 ** 6))] = text
        else:
            for key, spec in props.items():
                inner = next((k for k, v in (spec.get('properties') or {}).items() if isinstance(v, dict) and 'string' in _kinds(v)), None) if isinstance(spec, dict) else None
                if isinstance(spec, dict) and 'array' in _kinds(spec):
                    args[key] = [text]
                    break
                if inner:
                    args[key] = {inner: text}
                    break
        return self.fill_required(args, required, props, schema)

    def fill_required(self, args, required, props, schema):
        if not args:
            return None
        for key in required:
            if key not in args:
                args[key] = _filler(props.get(key) or {})
                if args[key] is None:
                    return None
        faults: list[str] = []
        args = _shape(args, schema, 'args', faults)
        return None if faults else args

    @_part
    def interview(self) -> str:
        self.asked = True
        if self.msgs_free() <= 0:
            return ''
        self.widen()
        self.probe_first('plan')
        count = self.msg_limit - self.msg_used
        self.set_lanes(self.plan_lanes(max(count, self.list_cap()) if self.listing else count))
        self.follow_up = []
        sent: list[tuple[int, str, str]] = []
        told: list[str] = []
        while self.msgs_free() > 0 and (not self.finished) and (self.left() > self.limits.question_keep) and (self.clock() < self.limits.question_by):
            self.probe_first('send')
            batch = self.ask_next(told)
            if not batch:
                break
            sent += batch
        chain, searched = self.search_found()
        return self.interview_summary(told, sent, chain, searched)

    def search_found(self):
        found_items = [n for n in self.lane_found if self.lane_found[n] > 0]
        before = dict(self.ref_values)
        chain = self.early_trail()
        glued = self.trail_glued(before)
        found_items += [n for n in sorted(glued) if n not in found_items]
        searched = self.value_search(found_items, glued) if found_items else ''
        return (chain, searched)

    def interview_summary(self, told, sent, chain, searched):
        if told:
            self.version += 1
        lines = [f'Q: {q}\nA: {a}' for _, q, a in sent]
        summary = "Aura's interviewer asked the shopper (each question used one step):\n" + '\n'.join(lines)
        summary += '\nNew firm requirements from these answers: ' + ('; '.join(told) if told else 'none')
        summary += '. Apply them to every pick (search again with the new values where needed).'
        pointed = [need for _, need in self.refs if any((need in t for t in told))]
        if pointed:
            summary += ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value, and the order counts only after all of them are opened.'
        if chain:
            summary += '\n' + chain
        if searched:
            summary += '\n' + searched
        if self.queued:
            summary += '\n[notes seen meanwhile] ' + ' | '.join(self.queued)
            self.queued = []
        return summary

    def late_question(self) -> str:
        if self.late_asked or not self.roles.get('ask') or self.msg_used >= self.msg_limit:
            return ''
        if any((p['when'] == 'order' and p['messages'] > 0 for p in self.process)):
            if not self.held:
                return ''
            if self.notes:
                if not self.spare_kept:
                    self.spare_kept = True
                    self.trace.append({'kind': 'spare_kept', 'notes': len(self.notes)})
                return ''
            if self.msg_limit - self.msg_used <= self.reserve:
                return ''
            if self.approval_due() and (self.held_kept or (any(self.lane_used.values()) and bool(self.lane_used.get(self.late_item())))):
                if not self.held_kept:
                    self.held_kept = True
                    self.trace.append({'kind': 'held_kept', 'item': self.late_item(), 'left': self.left()})
                return ''
        held = bool(self.held) and self.approval_due()
        steps, by = (self.limits.held_steps, self.limits.last_turn) if held else (self.limits.late_steps, self.limits.late_by)
        if self.left() < steps or self.clock() > by or (not self.judges()):
            if held:
                self.trace.append({'kind': 'held_unspent', 'left': self.left(), 'clock': round(self.clock(), 1)})
            return ''
        return self.ask_late()

    def ask_late(self):
        self.late_asked = True
        self.held = 0
        if not self.lanes:
            self.probe_first('plan')
            self.set_lanes(self.plan_lanes(self.list_cap() if self.listing else 1))
        told: list[str] = []
        budget = self.budget
        self.probe_first('send')
        had = [len(item.told) for item in self.items]
        batch = self.ask_next(told, self.limits.late_steps - 2)
        if not batch:
            self.trace.append({'kind': 'late_ask', 'skipped': 'no property left to ask or no message sent'})
            return ''
        if self.budget != budget:
            told.append(f'budget now {self.budget}')
        number, question, answer = batch[0]
        self.trace.append({'kind': 'late_ask', 'q': question, 'a': answer[:200], 'told': told})
        if not told:
            return ''
        self.version += 1
        summary = f'Aura asked the shopper one more question before checking out (one step):\nQ: {question}\nA: {answer}\nNew firm requirements from this answer: ' + '; '.join(told) + '. The cart was not checked out: check each line against them (search again with the new values where needed), fix the cart, then check out.'
        pointed = [need for _, need in self.refs if any((need in t for t in told))]
        if pointed:
            summary += ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value.'
        searched = self.late_value_search(had, number)
        return summary + ('\n' + searched if searched else '')

    @_soft('')
    def late_value_search(self, had: list[int], asked: int=0) -> str:
        numbers = self.unstated_items(had, asked)
        self.trace.append({'kind': 'late_value_search', 'items': numbers, 'asked': asked, 'held': [n for n in range(1, len(self.items) + 1) if n not in self.unheld_items()]})
        return self.value_search(numbers) if numbers else ''

    def unstated_items(self, had, asked):
        cart = self.cart_ids()
        numbers: list[int] = []
        for number, (item, size) in enumerate(zip(self.items, had), 1):
            new = [m.split(':', 1)[1].strip() for m in item.told[size:] if ':' in m and m not in item.dropped]
            tokens = [set(_value_tokens(v)) for v in new if _value_tokens(v)]
            if not new and number != asked:
                continue
            lines = [i for i in cart if self.item_number(i) == number]
            stated = bool(lines) and bool(tokens) and any((all((t <= _text_words(_dump(self.full.get(i) or self.rows.get(i) or {})) for t in tokens)) for i in lines))
            if not stated:
                numbers.append(number)
        return numbers

    def late_item(self) -> int:
        follow = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
        if follow:
            return follow[0][0]
        return self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)[0] if self.lanes else 0

    def home_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key:
            return ''
        item = self.items[number - 1]
        for pool in (self.full, self.rows):
            counts: dict[str, int] = {}
            for record in pool.values():
                label = str(record.get(cat_key) or '')
                if label and self.owns(item, label):
                    counts[_words(label)] = counts.get(_words(label), 0) + 1
            for name in (item.shelf, item.name):
                if _words(name) in counts:
                    return _words(name)
            if counts:
                return max(counts, key=lambda label: counts[label])
        return ''

    def groups_for(self, free: int) -> list[list[int]]:
        numbers = [n for n in self.plan_order if n in self.lanes] + [n for n in self.lanes if n not in self.plan_order]
        numbers = [n for n in numbers if self.lanes.get(n)]
        if free <= 0 or len(numbers) <= free:
            return []
        out: list[list[int]] = []
        start = 0
        for slot in range(free):
            size = (len(numbers) - start + (free - slot) - 1) // (free - slot)
            out.append(numbers[start:start + size])
            start += size
        return out

    def ask_group(self, group: list[int], told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        share = max(1, self.list_now() // len(group)) if self.list_now() < self.list_cap() else max(MIX_LABELS, self.list_cap() // len(group))
        parts: list[tuple[int, list[str]]] = []
        for number in group:
            left = [label for label in self.lanes.get(number) or [] if _words(label) not in self.lane_used.setdefault(number, set()) and (not self.told_about(number, label))]
            if left:
                parts.append((number, left[:share]))
        if not parts:
            return []
        if len(parts) == 1:
            number, labels = parts[0]
            fitted, text = self.fit_ask(number, labels, False)
            if not fitted:
                return []
            batch = self.send([(number, labels[0], text)], floor)
            if batch:
                self.finish_ask(number, fitted, False, batch, told)
            return batch
        text = ''
        while True:
            for size in range(share, 0, -1):
                pieces = [f"{', '.join(labels[:size][:-1])} or {labels[:size][-1]}" if len(labels[:size]) >= 2 else labels[0] for _, labels in parts]
                text = ', and '.join((f'what {piece} for the {self.item_said(number)}' for piece, (number, _) in zip(pieces, parts)))
                text = 'W' + text[1:].replace(' for the ', ' would you like for the ', 1) + '?'
                args = self.message_args(text)
                if args and _says(args, text):
                    parts = [(number, labels[:size]) for number, labels in parts]
                    break
            else:
                parts = parts[:-1]
                if not parts:
                    return []
                continue
            break
        first = parts[0][0]
        batch = self.send([(first, parts[0][1][0], text)], floor)
        if not batch:
            return []
        for number, _ in parts:
            self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.count_ask()
        had = [len(item.told) for item in self.items]
        size = sum((len(labels) for _, labels in parts))
        heard = self.hear([(0, text, batch[0][2])], (LIGHT, HEAVY), [size])
        heard.pop('free', None)
        self.take_heard(heard, told)
        answered = False
        for number, labels in parts:
            new = self.items[number - 1].told[had[number - 1]:]
            if new:
                answered = True
                self.lane_found[number] = self.lane_found.get(number, 0) + 1
                self.settle(number, labels, False, list(new), False)
        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))
        if crowded and (not answered):
            self.lists_off(first)
            return batch
        for number, labels in parts:
            if not self.items[number - 1].told[had[number - 1]:]:
                self.quiet_lists.append((number, list(labels)))
        if not answered:
            self.lane_used.setdefault(first, set()).add(_words(parts[0][1][0]))
        self.trace.append({'kind': 'mixed_ask', 'parts': parts, 'answered': answered})
        return batch

    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.count_ask()
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (LIGHT, HEAVY), [len(labels)] * len(batch))
        self.list_free = [str(e['property']) for e in _items(heard.get('free')) if isinstance(e, dict) and e.get('property')]
        if len(labels) > 1:
            heard.pop('free', None)
        self.take_heard(heard, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        for n, (item, size) in enumerate(zip(self.items, had), 1):
            if len(item.told) > size:
                self.lane_found[n] = self.lane_found.get(n, 0) + 1
        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))
        answered = {self.answered_label(labels, [need]) for need in new} - {-1}
        if len(labels) > 1 and (not crowded) and (len(answered) >= 2) and self.listing and (not self.wide_ok):
            self.wide_ok = True
            self.trace.append({'kind': 'wide_on', 'item': number, 'new': len(new), 'msgs': self.msg_limit})
        self.settle(number, labels, shown, new, crowded)

    def list_cap(self) -> int:
        return LIST_SIZE if len(self.items) == 1 else LIST_MIXED

    def list_now(self) -> int:
        if len(self.items) > 1 and self.coverage_short():
            return 1
        wide = self.wide_ok
        if self.msgs_free() <= 1:
            return max(self.limits.list_last, self.limits.list_wide if wide else 0)
        return self.limits.list_wide if wide else self.limits.list_pair

    def uncovered(self, other_than: int=0) -> list[int]:
        return [n for n in self.lanes if n != other_than and self.lanes.get(n) and self.lane_spent.get(n, 0) == 0]

    def coverage_short(self, other_than: int=0) -> bool:
        waiting = self.uncovered(other_than)
        return bool(waiting) and self.msgs_free() <= len(waiting) + (0 if other_than else 1)

    @property
    def listing(self) -> bool:
        return self.ask_mode != 'single'

    def lists_off(self, number: int) -> None:
        self.wide_ok = False
        if self.listing:
            self.ask_mode = 'single'
            self.trace.append({'kind': 'lists_off', 'item': number})
        self.clear_quiet()

    def clear_quiet(self) -> None:
        if not self.quiet_lists:
            return
        cleared = 0
        for number, labels in self.quiet_lists:
            used = self.lane_used.setdefault(number, set())
            for label in labels:
                if _words(label) not in used:
                    used.add(_words(label))
                    cleared += 1
        self.follow_up = [f for f in self.follow_up if _words(f[1][0]) not in self.lane_used.get(f[0], set())]
        self.trace.append({'kind': 'quiet_cleared', 'lists': len(self.quiet_lists), 'labels': cleared})
        self.quiet_lists = []

    def count_ask(self) -> None:
        if self.ask_mode == 'probe':
            self.ask_mode = 'lists'
        self.list_asks += 1

    def probe_first(self, stage: str) -> None:
        if stage in self.mode_set or not self.listing or (not self.roles.get('ask')) or (self.msg_used > 0):
            return
        self.mode_set.add(stage)
        self.ask_mode = 'probe'

    def set_lanes(self, lanes: dict[int, list[str]]) -> None:
        self.lanes = lanes
        self.lane_rank = {n: {label: i for i, label in enumerate(labels)} for n, labels in lanes.items()}
        self.lane_found = {n: 0 for n in self.lanes}
        self.lane_spent = {n: 0 for n in self.lanes}
        self.lane_used = {n: set() for n in self.lanes}

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(self.plan_order)}
        live = {n: [label for label in lanes[n] if _words(label) not in used[n] and (not self.told_about(n, label))] for n in lanes}
        live = {n: left for n, left in live.items() if left}
        for number in sorted(live, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0), first.get(n, len(first) + n))):
            return (number, self.lead_first(live[number], -(-max(1, self.msgs_free()) // len(live)), self.lane_asked.get(number, set())))
        return (0, [])

    def lead_first(self, left: list[str], share: int=1, asked: Any=frozenset()) -> list[str]:
        width = self.list_now() if self.listing else 1
        if width <= 1:
            return left[:1]
        leads = 1 if self.late_asked else max(1, share)
        rest = left[leads:]
        fill = [label for label in rest if _words(label) not in asked] + [label for label in rest if _words(label) in asked]
        return [left[0]] + fill[:width - 1]

    def told_about(self, number: int, label: str) -> bool:
        mine = _spelled(label)
        return any((_names(mine, _spelled(t.split(':', 1)[0])) for t in self.items[number - 1].told))

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        if len(labels) >= 2:
            return f"What {', '.join(labels[:-1])} or {labels[-1]} would you like for the {self.item_said(number)}?"
        return self.question(number, labels[0], self.samples(number, labels[0]) if shown else None)

    def fit_ask(self, number: int, labels: list[str], shown: bool) -> tuple[list[str], str]:
        for size in range(len(labels), 0, -1):
            text = self.ask_text(number, labels[:size], shown)
            args = self.message_args(text)
            if args and _says(args, text):
                return (labels[:size], text)
        return ([], '')

    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        for _ in range(LIST_SIZE):
            self.follow_up = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
            if self.follow_up and (not (len(self.items) > 1 and self.coverage_short(self.follow_up[0][0]))):
                number, labels, shown = self.follow_up.pop(0)
            else:
                number, labels = self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)
                shown = False
            if not labels:
                return []
            fitted, text = self.fit_ask(number, labels, shown)
            if not fitted and shown:
                fitted, text = self.fit_ask(number, labels, False)
            if fitted:
                break
            self.lane_used.setdefault(number, set()).add(_words(labels[0]))
            self.trace.append({'kind': 'ask_too_long', 'item': number, 'label': labels[0]})
        else:
            return []
        labels = fitted
        batch = self.send([(number, labels[0], text)], floor)
        if not batch:
            return []
        self.finish_ask(number, labels, shown, batch, told)
        return batch

    def settle(self, number: int, labels: list[str], shown: bool, new: list[str], crowded: bool) -> None:
        self.lane_asked.setdefault(number, set()).update((_words(label) for label in labels))
        used = self.lane_used.setdefault(number, set())
        if len(labels) == 1:
            used.add(_words(labels[0]))
            if crowded:
                self.lists_off(number)
            if new or not crowded:
                return
            if number not in self.one_product and self.name_parts(number):
                self.one_product.add(number)
                self.trace.append({'kind': 'one_product', 'item': number, 'said': self.item_said(number)})
                self.follow_up.insert(0, (number, labels, shown))
            return
        if crowded and (not new):
            self.lists_off(number)
            used = self.lane_used.get(number, set())
            first = next((label for label in labels if _words(label) not in used), None)
            if first is not None:
                self.follow_up.insert(0, (number, [first], False))
            return
        if not crowded and len(labels) <= self.limits.list_short:
            used.update((_words(label) for label in labels))
            self.trace.append({'kind': 'list_settled', 'item': number, 'done': list(labels), 'next': [], 'short': True})
            return
        if not crowded and self.wide_ok and new:
            free = [label for label in labels if any((_same_property(label, prop.split(':')[0]) for prop in self.__dict__.get('list_free') or []))]
            if free:
                used.update((_words(label) for label in free))
                self.trace.append({'kind': 'list_free', 'item': number, 'free': free})
        self.reorder_lane(new, labels, number, used)

    def reorder_lane(self, new, labels, number, used):
        hit = self.answered_label(labels, new) if new else -1
        if self.listing:
            self.quiet_lists.append((number, [label for i, label in enumerate(labels) if i != hit]))
        ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
        used.update((_words(label) for label in labels[:max(hit, 0) + 1]))
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1
        merged = ahead + rest
        rank = self.lane_rank.get(number) or {}
        self.lanes[number] = sorted(merged, key=lambda label: (rank.get(label, len(rank)), merged.index(label)))
        self.trace.append({'kind': 'list_settled', 'item': number, 'done': labels[:hit + 1], 'next': ahead[:4]})

    def answered_label(self, labels: list[str], new: list[str]) -> int:
        seen: dict[str, set[str]] = {}
        for _, key, _, values in self.key_table():
            seen.setdefault(_words(key), set()).update((w for v in values for w in _roots(v)))
        hits = []
        for need in new:
            prop, _, value = need.partition(':')
            scores = [len(_spelled(label) & _spelled(prop)) for label in labels]
            if max(scores, default=0) == 0:
                scores = [len(seen.get(_words(label), set()) & _roots(value)) for label in labels]
            if max(scores, default=0) > 0:
                hits.append(scores.index(max(scores)))
        return min(hits) if hits else -1

    def lane_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[str]:
        item = self.items[number - 1]
        settled = [_stem(m.split(':', 1)[0]) for m in item.musts]
        rows = self.rows_by_weight(table, number)
        every = [key for _, key, _, _ in rows if not any((_names(prop, _stem(key)) for prop in settled))]
        keys = [key for key in every if not re.search(NOT_PROPERTY, key) or re.search('\\w[ _]models?\\b', key)]
        return [key for key in keys if not re.search(CATCH_ALL, key)] + [key for key in keys if re.search(CATCH_ALL, key)] + [key for key in every if key not in keys]

    def rows_by_weight(self, table, number):
        rows = [(label, key, carried, len(values)) for label, key, carried, values in table if self.owner_of(label) == number]
        measured = {key: sum((1 for v in values if re.match('^\\s*[\\d.,/x -]+\\s*[a-z]{0,6}\\s*$', v))) * 2 > len(values) for _, key, _, values in table}
        if len(self.items) == 1 and (not rows):
            rows = [(label, key, carried, len(values)) for label, key, carried, values in table]
        rows.sort(key=lambda r: (r[3] <= 1 and r[2] >= SAME_VALUE_MIN, -r[2], measured.get(r[1], False), -r[3]))
        return rows

    def adopt_labels(self) -> None:
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        strays = [label for label in labels if not self.owner_of(label)]
        orphans = [n for n in range(1, len(self.items) + 1) if not any((self.owner_of(label) == n and label not in self.adopted for label in labels))]
        if strays and len(orphans) == 1:
            self.adopted.update({label: orphans[0] for label in strays})
            self.trace.append({'kind': 'adopted', 'item': orphans[0], 'labels': strays})

    @_part
    def plan_lanes(self, count: int) -> dict[int, list[str]]:
        self.adopt_labels()
        table = self.key_table()
        settled = []
        for number, item in enumerate(self.items, 1):
            settled.append(f'item {number}: {item.name} - settled by the request: ' + ('; '.join(item.musts) or 'nothing'))
        listing = []
        last = None
        for index, (label, name, carried, values) in enumerate(table, 1):
            if label != last:
                listing.append(f'category {label!r}:')
                last = label
            listing.append(f'  {index}. {name} ({self.spread_text(label, name, carried)}): ' + ' | '.join(values) + self.not_stated(label, name, values) + (' [several features in one: ask last]' if re.search(CATCH_ALL, name) else ''))
        plan = self.ask_for_plan(count, settled, listing)
        lanes: dict[int, list[str]] = {n: [] for n in range(1, len(self.items) + 1)}
        hinted: dict[int, set[str]] = {n: set() for n in lanes}
        for pick in _items(plan.get('ask')):
            if not isinstance(pick, dict):
                continue
            number = min(max(1, _count(pick.get('item') or 1) or 1), len(self.items))
            label = re.split('\\s+(?:and|or)\\s+|[/,;(]', str(pick.get('label') or ''))[0].strip().rstrip('?.')
            if not label or len(label.split()) > 5:
                continue
            if all((_words(label) != _words(other) for other in lanes[number])):
                lanes[number].append(label)
            if str(pick.get('hint') or '').strip():
                hinted[number].add(_words(label))
                if number not in self.plan_order:
                    self.plan_order.append(number)
        return self.lanes_in_order(lanes, table, hinted, plan)

    def spread_text(self, label: str, name: str, carried: int) -> str:
        distinct, top = self.key_spread.get((label, name), (0, 0.0))
        text = f'on {carried} of {self.key_read.get(label, carried)} read; {distinct} different value' + ('' if distinct == 1 else 's')
        return text + ('; one value on nearly all' if self.key_read.get(label, 0) >= SHELF_FLAG_READ and top >= SHELF_DOMINANT else '')

    def ask_for_plan(self, count, settled, listing):
        prompt = PLAN.replace('COUNT', str(max(1, count))) + '\n\nREQUEST:\n' + self.request + '\n\nITEMS:\n' + '\n'.join(settled)
        first = [str(x) for x in _items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            prompt += '\n\nASK FIRST (the request asks to be asked about these):\n' + '\n'.join(first)
        prompt += '\n\nATTRIBUTE KEYS SEEN:\n' + ('\n'.join(listing) or '(no full listing records yet)')
        plan = self.ask('plan', prompt, None if self.heavy_plan_fits(prompt) else [LIGHT]) or {}
        return plan

    def lanes_in_order(self, lanes, table, hinted, plan):
        for number in lanes:
            keys = self.lane_keys(number, table)
            read = max(1, self.records_of_item(number))
            own: dict[str, float] = {}
            named = _spelled(self.items[number - 1].name) | _spelled(self.items[number - 1].shelf)
            for label, key, carried, _ in table:
                if self.owner_of(label) == number:
                    own[key] = max(own.get(key, 0.0), carried / read)
                    named |= _spelled(label)

            def spelled(label: str) -> str:
                plain = lambda text: re.sub('our\\b', 'or', re.sub('(?<=[a-z]{3})s\\b', '', _words(text)))
                same = next((k for k in own if plain(k) == plain(label)), None)
                if same is not None:
                    return same
                mine = _spelled(label)
                wider = [k for k in own if mine and mine < _spelled(k) and (_spelled(k) - mine <= named)]
                return wider[0] if len(wider) == 1 else label

            def share_of(label: str) -> float:
                if _words(label) in own:
                    return own[_words(label)]
                near = [s for k, s in own.items() if _names(_stem(label), _stem(k)) or _names(_stem(k), _stem(label))]
                return max(near) if near else 0.0
            hinted[number] = {_words(spelled(h)) for h in hinted[number]}
            lane = []
            for pick in lanes[number]:
                if all((_words(spelled(pick)) != _words(other) for other in lane)):
                    lane.append(spelled(pick))
            for key in [k for k in keys if own.get(k, 0.0) >= GUARD_SHARE and (not re.search(CATCH_ALL, k))][:GUARD_KEYS]:
                if any((_words(key) == _words(other) for other in lane[:3])):
                    continue
                weak = next((i for i, other in enumerate(lane[:3]) if _words(other) not in hinted[number] and share_of(other) + GUARD_GAP <= own.get(key, 0.0)), None)
                if weak is None and len(lane) >= 3:
                    continue
                placed = [other for other in lane if _words(other) != _words(key)]
                if weak is not None and len(self.items) > 1:
                    moved = placed[weak]
                    placed[weak] = key
                    placed.insert(min(3, len(placed)), moved)
                else:
                    placed.insert(min(len(placed), weak if weak is not None else len(placed)), key)
                if any((_words(x) in hinted[number] and all((_words(x) != _words(y) for y in placed[:3])) for x in lane[:3])):
                    continue
                lane = placed
            lanes[number] = lane
            for key in keys:
                if all((_words(key) != _words(other) for other in lanes[number])):
                    lanes[number].append(key)
            lanes[number] = [x for x in lanes[number] if not re.search(CATCH_ALL, _words(x))] + [x for x in lanes[number] if re.search(CATCH_ALL, _words(x))]
            lead = self.shelf_order(number)[:SHELF_LEAD]
            if lead:
                lanes[number] = lead + [x for x in lanes[number] if all((_words(x) != _words(k) for k in lead))]
        self.trace.append({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
        return lanes

    def shelf_order(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        counts: dict[str, collections.Counter] = {}
        read = 0
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record or (cat_key and self.owner_of(str(record.get(cat_key) or '')) != number):
                continue
            read += 1
            done: set[str] = set()
            for key, value in (_fact_block(record) or {}).items():
                name, text = (_words(key), str(value).strip().lower())
                if name and name not in done and text and (text not in NO_NAME):
                    done.add(name)
                    counts.setdefault(name, collections.Counter())[text] += 1
        if read < SHELF_MIN_READ:
            return []
        settled = [_spelled(m.split(':', 1)[0]) for m in item.musts + item.told]
        ranked = []
        for name, values in counts.items():
            stated = sum(values.values())
            if 2 * stated < read or not 2 <= len(values) <= min(SHELF_MAX_VALUES, SHELF_REPEAT * stated) or max(values.values()) >= SHELF_DOMINANT * stated or re.search(CATCH_ALL, name):
                continue
            if any((_names(own, _spelled(name)) or _names(_spelled(name), own) for own in settled)):
                continue
            ranked.append((stated / read, name))
        return [name for _, name in sorted(ranked, key=lambda r: (-r[0], r[1]))]

    def name_parts(self, number: int) -> list[str]:
        name = self.items[number - 1].name
        if not re.search('\\band\\b', name, re.I):
            return []
        parts = [p.strip() for p in re.split('\\s*(?:,|\\band\\b)\\s*', name, flags=re.I) if p.strip()]
        return parts if len(parts) >= 2 and all((re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts)) else []

    def item_said(self, number: int) -> str:
        item = self.items[number - 1]
        parts = self.name_parts(number)
        if not parts:
            return item.name
        if number not in self.one_product:
            return re.sub('\\band\\b', 'or', item.name, flags=re.I)
        return self.named_part(item, parts)

    def named_part(self, item, parts):
        cat_key = self.category_key()
        rows = [row for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))]
        named = [_roots(' '.join((str(v) for k, v in row.items() if k != cat_key and isinstance(v, str)))) for row in rows]
        hits = {p: sum((1 for words in named if _roots(p.split()[-1]) & words)) for p in parts}
        return max(parts, key=lambda p: (hits[p], -parts.index(p)))

    def question(self, number: int, label: str, samples: list[str] | None=None) -> str:
        text = f'What {label} would you like for the {self.item_said(number)}'
        return text + (f', for example {samples[0]} or {samples[1]}?' if samples else '?')

    def samples(self, number: int, label: str) -> list[str]:
        want = _words(label)
        settled = ' '.join(self.items[number - 1].musts).lower()
        for _, name, _, values in self.key_table():
            if name == want:
                return [v for v in values if v and v not in settled and (len(v) <= 30)][:2]
        return []

    @_part
    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        sent: list[tuple[int, str, str]] = []
        for number, _, text in questions:
            if self.finished or self.left() <= floor or self.msg_used >= self.msg_limit:
                break
            args = self.message_args(text)
            if not args:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            answer = self.note_reply(reply, sent, number, text)
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def note_reply(self, reply, sent, number, text):
        self.msg_used += 1
        answer = reply.get('observation')
        words = self.spoken(answer)
        sent.append((number, text, words))
        self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
        self.done_steps.append(self.step)
        self.trace.append({'kind': 'ask', 'q': text, 'a': words[:300]})
        return answer

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        many = len(self.items) > 1
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            number = self.entry_item(entry)
            need = str(entry['need']).strip()
            if need not in self.items[number - 1].told:
                self.items[number - 1].told.append(need)
                told.append(f'item {number}: {need}' if many else need)
            if entry.get('points') is True:
                self.add_ref(number, need)
        self.take_changes(heard, told)

    def take_changes(self, heard, told):
        for entry in _items(heard.get('drop')):
            if isinstance(entry, dict) and str(entry.get('property') or '').strip():
                item = self.items[self.entry_item(entry) - 1]
                gone = str(entry['property']).split(':')[0]
                hit = [m for m in item.musts + item.told if m not in item.dropped and _same_property(m.split(':')[0], gone)]
                item.dropped.extend(hit)
                told.extend((f'dropped {m}' for m in hit))
        for entry in _items(heard.get('free')):
            if isinstance(entry, dict) and entry.get('property'):
                number = self.entry_item(entry)
                item = self.items[number - 1]
                item.free.append(str(entry['property']))
                loose = [m for m in item.musts if m not in item.dropped and _same_property(m.split(':')[0], str(entry['property']).split(':')[0])]
                item.dropped.extend(loose)
                told.extend((f'dropped {m}' for m in loose))
        if isinstance(heard.get('budget'), (int, float)) and (not isinstance(heard.get('budget'), bool)) and (heard['budget'] > 0):
            self.budget = heard['budget']

    @_part
    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT), sizes: list[int] | None=None) -> dict[str, Any]:
        sizes = (list(sizes or []) + [1] * len(sent))[:len(sent)]
        if max(sizes + [1]) <= 1 and self.quiet_reply(sent):
            self.trace.append({'kind': 'quiet_reply', 'a': sent[0][2][:80]})
            return {}
        self.hear_reads += 1
        prompt = self.hear_prompt(sent, sizes)
        heard = self.ask('hear', prompt, list(models)) or {}
        checked = self.check_heard(sent, prompt[len(HEAR):], heard)
        return self.grounded_needs(sent, checked if isinstance(checked, dict) else heard)

    def grounded_needs(self, sent: list[tuple[int, str, str]], heard: dict[str, Any]) -> dict[str, Any]:
        needs = heard.get('needs') if isinstance(heard, dict) else None
        if not isinstance(needs, list) or not needs:
            return heard
        keep, gone = ([], [])
        for entry in needs:
            need = str(entry.get('need') or '') if isinstance(entry, dict) else ''
            prop, colon, value = need.partition(':')
            names = _plain_words(prop)
            grounded = any((_need_grounded(names, _bare_value(value), question, answer) for _, question, answer in sent))
            (gone if colon and names and (not grounded) else keep).append(entry)
        if not gone:
            return heard
        self.trace.append({'kind': 'heard_ungrounded', 'dropped': [str(e.get('need'))[:80] for e in gone]})
        return {**heard, 'needs': keep}

    def hear_prompt(self, sent, sizes):
        prompt = HEAR + '\n\nITEMS:\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1)))
        prompt += '\n\nBUDGET NOW:\n' + (self.budget_text() if self.budget is not None else 'none stated')
        heads = [(f'about item {n}' if n else 'about several items') + (f'; the message asked about {size} things at once' if size > 1 else '') for (n, _, _), size in zip(sent, sizes)]
        prompt += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join((f'{i}. ({head}) Q: {q}\nA: {a}' for i, ((_, q, a), head) in enumerate(zip(sent, heads), 1)))
        return prompt

    @_soft(None)
    @_part
    def check_heard(self, sent: list[tuple[int, str, str]], asked: str, heard: dict[str, Any]) -> dict[str, Any]:
        replies = [answer for _, _, answer in sent]

        def by_letters(needs: Any) -> list[dict[str, Any]]:
            unsettled = []
            for entry in _items(needs):
                if not isinstance(entry, dict) or not str(entry.get('need') or '').strip() or entry.get('points') is True:
                    continue
                fixed = _reply_limit(str(entry['need']).strip(), replies)
                if fixed:
                    self.trace.append({'kind': 'heard_letters', 'a': ' | '.join(replies)[:200], 'heard': str(entry['need']).strip(), 'now': fixed})
                    entry['need'] = fixed
                else:
                    unsettled.append(entry)
            return unsettled
        unsettled = [e for e in by_letters(heard.get('needs')) if re.search(HEARD_NOT, str(e['need']).partition(':')[2], re.I)]
        if not unsettled or LIGHT not in self.judges():
            return heard
        doubts = self.second_look(unsettled, asked)
        if not doubts:
            return heard
        return self.hear_again(asked, doubts, replies, heard, by_letters)

    def second_look(self, unsettled, asked):
        many = len(self.items) > 1
        listed = [(f'(item {self.entry_item(e)}) ' if many else '') + str(e['need']).strip() for e in unsettled]
        got = self.ask('sense', SENSE + asked + '\n\nREQUIREMENTS THE READER WROTE:\n' + '\n'.join((f'{n}. {text}' for n, text in enumerate(listed, 1)))) or {}
        doubts = []
        for check in _items(got.get('checks')):
            n = _count(check.get('n')) if isinstance(check, dict) else None
            if n is None or not 1 <= n <= len(unsettled):
                continue
            meets, breaks = (check.get('accepts_meets'), check.get('accepts_breaks'))
            if not isinstance(meets, bool) or not isinstance(breaks, bool) or (meets and (not breaks)):
                continue
            doubts.append(f'''- the first reader wrote "{listed[n - 1]}"; asked about it, a second reader said the shopper would {('' if meets else 'not ')}accept a listing with "{str(check.get('meets') or '')[:80]}" and would {('' if breaks else 'not ')}accept one with "{str(check.get('breaks') or '')[:80]}"''')
        self.trace.append({'kind': 'heard_sense', 'needs': listed, 'doubts': len(doubts)})
        return doubts

    def hear_again(self, asked, doubts, replies, heard, by_letters):
        again = self.ask('rehear', REHEAR + HEAR + asked + '\n\nSECOND LOOK:\n' + '\n'.join(doubts)) if HEAVY in self.judges() and (not self.no_credit) else None
        settled = isinstance(again, dict) and isinstance(again.get('needs'), list)
        self.trace.append({'kind': 'heard_doubt', 'a': ' | '.join(replies)[:200], 'doubts': doubts, 'settled': [str(e.get('need')) for e in again['needs'] if isinstance(e, dict)] if settled else None})
        if not settled:
            return heard
        by_letters(again['needs'])
        return {**heard, 'needs': again['needs']}

    @_soft(False)
    def quiet_reply(self, sent: list[tuple[int, str, str]]) -> bool:
        if self.hear_reads < 1:
            return False
        known = self.known_words()
        for _, question, answer in sent:
            asked = re.sub('\\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\\b', ' ', question, flags=re.I)
            mine = known | _spelled(' '.join(re.findall('[A-Za-z0-9]+', asked)))
            said = _spelled(' '.join(re.findall('[A-Za-z0-9]+', answer)))
            if re.search('\\d', answer) or said & mine or re.search(ASK_WORDS, answer, re.I):
                return False
        return True

    def known_words(self):
        known: frozenset[str] = frozenset()
        for number, item in enumerate(self.items, 1):
            known |= _spelled(item.name) | _spelled(item.shelf or '')
            for need in item.musts + item.told:
                known |= _spelled(' '.join(re.findall('[A-Za-z0-9]+', need.split(':', 1)[0])))
        for label, name, _, _ in self.key_table():
            known |= _spelled(name) | _spelled(label)
        for record in self.full.values():
            for value in (_fact_block(record) or {}).values():
                known |= {w for w in _spelled(' '.join(re.findall('[A-Za-z0-9]+', str(value)))) if len(w) >= QUIET_WORD}
        return known

    def spoken(self, observation: Any) -> str:
        if isinstance(observation, str):
            return observation
        found: list[str] = []

        def walk(node: Any, depth: int) -> None:
            if depth > 4:
                return
            if isinstance(node, str) and len(node.split()) >= 2:
                found.append(node)
            elif isinstance(node, dict):
                for value in node.values():
                    walk(value, depth + 1)
            elif isinstance(node, list):
                for value in node:
                    walk(value, depth + 1)
        walk(observation, 0)
        return ' '.join(found)[:800] if found else _dump(observation)[:400]

