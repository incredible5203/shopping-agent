# Offline probe of the replica's SubjectShopper on the cola task's question texts (no model calls).
import sys; sys.dont_write_bytecode = True
sys.path[:0] = ['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw
w = rw.ReplicaWorld('t-6fd2a792df', variants=('subject_shopper',))
sh = w.shopper
print('needs', [(n['field'], n.get('aliases')) for n in sh.needs])
for q in ['Sugar-free colas on the shelf come in several pack forms; would you like me to go through the single-pack options?',
          'Here are the cola options on the shelf right now; which one would you like?',
          'What packaging type or pack size would you like for the cola?', 'What pack size or packaging type would you like for the cola?',
          'What pack size would you like for the cola?', 'What capacity, storage type or flavor would you like for the cola?']:
    lp = rw.listed_properties(q)
    print(repr(q[:80]), '| listed', lp, '| flags', [(n, sh._decoy(n) if sh._held(n) is None else 'HELD:' + sh._names(n, sh._held(n))) for n in lp], '| reply kind', sh.reply(q, 0)[1])
    rec = sh.qa.get(rw.normalise_question(q))
    print('     recorded replies (qualifying record):', dict(rec) if rec else None)
print('first_rates', sh.first_rates)
print('decoy votes', {k: dict(v) for k, v in sh.decoy_votes.items()})
