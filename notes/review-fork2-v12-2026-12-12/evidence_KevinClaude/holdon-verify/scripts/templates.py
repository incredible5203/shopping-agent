"""Confused-template pools. Races 49 and 50: the lists in the earlier review's classify.py (checked below against the
data). Race 51: my own labelling of the slot-free templates recurring in >= 9 tasks (out/r51_fixed.out)."""
import importlib.util
spec = importlib.util.spec_from_file_location('cls', '/work/_tensor/oro/private/oro/notes/review-fork2-v11-2026-12-12/evidence_KevinClaude/r2-confused/classify.py')
cls = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls)
CONFUSED = {'49': set(cls.CONFUSED[49]), '50': set(cls.CONFUSED[50])}
PACING = {'49': set(cls.PACING[49]), '50': set(cls.PACING[50])}
ACK = {'49': set(cls.ACK[49]), '50': set()}
CONFUSED['51'] = set("""Mist on the windshield, that's how your last message struck me; please clear it up.
I was counting stock when your note came in and it did not sink in, so would you give it to me in simpler terms?
My brain has stalled on that one, so how about another crack at it in everyday language?
Sorry, the kettle whistled and I lost you; what was that last part?
Sorry, that message hit me like a roundabout on my first day with a licence, so could you explain it differently?
Sorry love, the jargon has me spinning my wheels, so could you break it down for me?
That message was fog to me, so please try it again in everyday words.
Apologies, I have no idea what you were getting at, so please explain it like I am new to the shop.
Could you put that in shorter words, as I'm completely at sea?
Hmm, I am not following the gist, and I do not want to nod along like a bobblehead on a dashboard.
Hang on, I am running on instant coffee here and could not make sense of that last bit, could you try again?
Hold on, that last bit blew right by me like a prairie gust; please repeat it.
Your last note left me in a whiteout, so kindly explain it again.
I'm properly lost after your last reply; can you explain it in simpler terms?
Crikey, that was all a bit foggy for me, like driving through the Hume at dawn, so any chance of a clearer go?
Can you try that again in words my Nan would understand, because I am properly confused?
Pardon me, but I couldn't work out your last message; could you send it differently?
I am afraid your last message did not land, and the shop phone was ringing as well, so could you repeat it?
Too many fancy terms for a Tuesday morning, so give me that again in simple language.
My glasses were on the counter and your message was Greek besides, so once more please.
That went clean over the gunwale with me, so would you kindly send it once more?
Forgive me, but the sense of that has slipped through my fingers like wet rope; could you give it me again?
I've read your note with my glasses on and still can't fathom it, so would you kindly try again?
Pardon? I was halfway through sanding a door, and I'm afraid I've no idea what you were driving at.
I'll own up that I'm baffled, and I'd be obliged if you'd have another go.
Begging your pardon, but that last message went over like Greek to a joiner; might you put it another way?
My old head's not taking it in, so could we have that once more, nice and simple?
Too many long words for a Tuesday, so please try me again in plain speech.
I'm all at sea with that, love, and the tide's going out.
Sorry, but I can't tell port from starboard in that last bit; what was it you wanted?""".split('\n'))
PACING['51'] = set("""I'm reading this on my dinner break, so I'd be grateful for a short question apiece.
My head's swamped like a dinghy in a squall, so please ask the first and leave the rest for later.
I've only the two hands, love, and both are full of chisels, so could you ask me just the first of those?
Too many sails up for me at present, so kindly ask a single matter and we'll go on from there.
If you'd be so kind, pick the most pressing matter and put just that to me.
Begging your pardon, but you're throwing more at me than I can catch, so might we take them in turn?
Let's not fill the van before we've loaded the first plank; ask me the first matter on its own.
Could we take it a bit steadier, with one matter put to me and then the next?
Pray give me your questions in single file, like ducks on the canal.
I do better with my questions served separately, as I do my peas and my pudding.""".split('\n'))
ACK['51'] = set()
