"""Build the isolated Q trial from the exact frozen v21 input."""

import argparse
import hashlib
from pathlib import Path


FORK = Path(__file__).resolve().parents[2]
BASE = FORK / 'agent_v21.py'
BASE_SHA = '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08'


EDITS = (
    (
        '        self.quiet_lists: list[tuple[int, list[str]]] = []',
        '''        self.quiet_lists: list[tuple[int, list[str]]] = []
        self.paced_questions: list[tuple[int, str]] = []
        self.paced_sent: set[tuple[int, str]] = set()''',
    ),
    (
        '''        if follow:
            return follow[0][0]
        return self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)[0] if self.lanes else 0''',
        '''        if follow:
            return follow[0][0]
        self.keep_paced_questions()
        if self.paced_questions:
            return self.paced_questions[0][0]
        return self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)[0] if self.lanes else 0''',
    ),
    (
        '''        self.settle(number, labels, shown, new, crowded)

    def list_cap''',
        '''        self.settle(number, labels, shown, new, crowded)
        if len(labels) > 1 and crowded and not new and not self.reply_failed and self.follow_up:
            words = batch[-1][2]
            pace = re.search(r"\\b(?:slow (?:it )?down|one (?:question|thing|thing to consider|property|at a time)|one by one|one at a go|individually|separately)\\b", words, re.I)
            if pace and not heard.get('drop') and heard.get('budget') is None:
                first, retry, _ = self.follow_up[0]
                if first == number and retry[0] in labels:
                    used = self.lane_used.get(number, set())
                    pending = {(item, _words(label)) for item, label in self.paced_questions}
                    for label in labels[labels.index(retry[0]) + 1:]:
                        key = (number, _words(label))
                        if key[1] not in used and key not in pending and key not in self.paced_sent:
                            self.paced_questions.append((number, label))
                            pending.add(key)

    def list_cap''',
    ),
    (
        '''    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        for _ in range(LIST_SIZE):
            self.follow_up = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
            if self.follow_up:
                number, labels, shown = self.follow_up.pop(0)
            else:
                number, labels = self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)
                shown = False''',
        '''    def keep_paced_questions(self):
        kept = []
        for number, label in self.paced_questions:
            if not 1 <= number <= len(self.items) or (number, _words(label)) in self.paced_sent or self.told_about(number, label):
                continue
            item = self.items[number - 1]
            settled = item.musts + item.free + item.dropped
            if any(_same_property(label, requirement.split(':', 1)[0]) for requirement in settled):
                continue
            kept.append((number, label))
        self.paced_questions = kept

    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        for _ in range(LIST_SIZE):
            paced = False
            self.follow_up = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
            if self.follow_up:
                number, labels, shown = self.follow_up.pop(0)
            else:
                displaced = self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)
                self.keep_paced_questions()
                if self.paced_questions and self.msgs_free() > 0 and self.left() > floor and self.clock() < self.limits.question_by:
                    number, label = self.paced_questions.pop(0)
                    labels, paced = [label], True
                else:
                    number, labels = displaced
                shown = False''',
    ),
    (
        '''        self.finish_ask(number, labels, shown, batch, told)
        return batch

    def settle''',
        '''        if len(labels) == 1:
            self.paced_sent.add((number, _words(labels[0])))
        if paced:
            displaced_item, displaced_labels = displaced
            self.trace.append({'kind': 'paced_followup', 'item': number, 'label': labels[0], 'question': text,
                               'displaced_item': displaced_item, 'displaced_labels': displaced_labels,
                               'reason': 'the shopper requested slower pacing', 'delivered': not self.reply_failed})
        self.finish_ask(number, labels, shown, batch, told)
        return batch

    def settle''',
    ),
)


def build():
    raw = BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASE_SHA:
        raise ValueError('frozen v21 hash differs')
    source = raw.decode('utf-8', errors='strict')
    for before, after in EDITS:
        count = source.count(before)
        if count != 1:
            raise ValueError(f'expected one edit location, got {count}')
        source = source.replace(before, after, 1)
    compile(source, str(BASE), 'exec')
    payload = source.encode('utf-8')
    if len(payload) >= 900_000:
        raise ValueError('Q exceeds the source limit')
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    target = args.output.resolve()
    if target in (FORK / 'agent.py', FORK / 'dist/agent.py') or (
            target.parent == FORK and target.name.startswith('agent_v')):
        parser.error('choose a separate trial filename outside the working and frozen output paths')
    payload = build()
    with target.open('xb') as handle:
        handle.write(payload)
    print(f'{args.output} {len(payload)} bytes SHA-256 {hashlib.sha256(payload).hexdigest()}')


if __name__ == '__main__':
    main()
