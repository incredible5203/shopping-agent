"""What each message to the shopper bought, by question width and by agent, and how the count of substantive replies
relates to passing.

Uses failure_mechanisms.py's loader and shopper_replies.py's dialect-free reply classes. A message is a question when
it has the form "what/which ... would you like for ...?". Each reply is classed as pacing, confused, no preference, or
substantive (a stated requirement); other generic replies are left out of all four.

Also per agent: messages left unsent, against the most any run of the task sent (an estimate of the task's limit).

Prints, per race:
- question messages by the number of properties named, and the share of each reply class;
- per agent: pass rate, messages per episode, share of messages that are questions, the reply classes of its
  questions and of its other messages;
- per agent: passes by the number of substantive replies in the episode.

Usage: python3 -I message_yield.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

FM = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'failure_mechanisms.py'), run_name='lib')
SHORT = {'requirement': 'subst', 'no preference': 'nopref', 'confused': 'confused', 'pacing': 'pacing'}


def main():
    for raw in sys.argv[1:]:
        episodes = FM['load'](raw)
        for e in episodes:
            e['pairs'] = e['turns']
        spread = S.reply_spread(episodes)
        tasks = collections.defaultdict(list)
        for e in episodes:
            tasks[e['task']].append(e)
        vocab = {t: sorted({p for e in g for m, _ in e['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
                 for t, g in tasks.items()}
        most = {t: max(len(e['turns']) for e in g) for t, g in tasks.items()}

        def kind(e, reply):
            return SHORT.get(S.reply_class(reply, spread, vocab[e['task']])[0], 'other')
        pool = collections.defaultdict(collections.Counter)
        agent = collections.defaultdict(collections.Counter)
        by_subst = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
        pooled = collections.defaultdict(lambda: [0, 0])
        for e in episodes:
            a = agent[e['agent']]
            subst = 0
            for message, reply in e['turns']:
                questions = FM['asked'](message)
                k = kind(e, reply)
                subst += k == 'subst'
                if not questions:
                    a['other'] += 1
                    a['other_' + k] += 1
                    continue
                pool[min(sum(len(p) for _, p in questions), 7)][k] += 1
                a['q'] += 1
                a['q_' + k] += 1
            a['episodes'] += 1
            a['passed'] += e['passed']
            a['messages'] += len(e['turns'])
            a['unsent'] += most[e['task']] - len(e['turns'])
            by_subst[e['agent']][subst][0] += 1
            by_subst[e['agent']][subst][1] += e['passed']
            pooled[subst][0] += 1
            pooled[subst][1] += e['passed']
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        print('  properties named in a question -> reply: substantive / no preference / confused / pacing (questions)')
        for width in sorted(pool):
            c = pool[width]
            n = sum(c.values())
            print(f'   {width if width < 7 else "7+":>3}  subst {c["subst"] / n:4.0%}  nopref {c["nopref"] / n:4.0%}  '
                  f'confused {c["confused"] / n:4.0%}  pacing {c["pacing"] / n:4.0%}  ({n})')
        print('  agent                 pass  msgs/ep  unsent/ep  questions  question replies: subst nopref confused pacing | other messages: subst confused')
        for name, c in sorted(agent.items(), key=lambda kv: -kv[1]['passed'] / kv[1]['episodes']):
            q, o = max(c['q'], 1), max(c['other'], 1)
            print(f'   {name[:20]:20s} {c["passed"] / c["episodes"]:4.0%}  {c["messages"] / c["episodes"]:5.2f}  {c["unsent"] / c["episodes"]:7.2f}  {c["q"] / max(c["messages"], 1):6.0%}'
                  f'     {c["q_subst"] / q:4.0%} {c["q_nopref"] / q:4.0%} {c["q_confused"] / q:4.0%} {c["q_pacing"] / q:4.0%}'
                  f' | {c["other_subst"] / o:4.0%} {c["other_confused"] / o:4.0%}')
        print('  substantive replies in the episode -> passed, all agents:',
              {k: f'{v[1] / v[0]:.0%} of {v[0]}' for k, v in sorted(pooled.items())})
        for name, table in sorted(by_subst.items(), key=lambda kv: -sum(v[1] for v in kv[1].values())):
            n = sum(v[0] for v in table.values())
            mean = sum(k * v[0] for k, v in table.items()) / n
            print(f'   {name[:20]:20s} mean {mean:4.2f}  ' + '  '.join(f'{k}:{v[1]:>2}/{v[0]:<3}' for k, v in sorted(table.items())))


if __name__ == '__main__':
    main()
