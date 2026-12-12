"""Reply classifier built from the race reply templates.
Rule: a reply is CONFUSED iff it equals (exact string) one of the per-race fixed confused templates below.
Templates = slot-free strings that recur verbatim across >=9 tasks and contain no answer content, only a request to
repeat / rephrase / simplify. Other fixed slot-free templates are PACING (asks for one question at a time),
NOPREF (no preference), ACK (race-49 acknowledgement). Everything else carries a slot value (requirement answer)."""
import re
CONFUSED = {
50: """Could you give me that once more in everyday language?
Would you mind simplifying that? I'm honestly not following.
Sorry, that went a bit Greek to me, could you explain it more simply?
That's a bit of a muddle for me, so please explain it again.
Come again? My brain's still in holiday mode.
Hold on, I can't follow that bit, and my tea's going cold.
Is there an easier way to put that? It sounded like a maths exam to me.
What did you mean there? The phone started ringing right as I was reading it.
Too many technical bits there, and I've just lost my place.
Pardon? The wind was rattling the shutters and I think your message got scrambled too.
Sorry, was that meant for someone with more coffee in them than me?
Hang on, I was halfway through refilling the stapler and lost you, so what was that?
Please try that again, I'm quite at sea.
Back up a bit, love, because that last part didn't register.
I'm struggling here, can you break that down a bit for me?
Could you try that another way? The washing machine was spinning and I missed the sense of it.
Sorry, that was all Greek to me, could you put it another way?
I'm struggling with that last bit; could you say it in simpler terms?
Could you run that past me again, like you're explaining it to a Year Four?
What do you mean by that, please? Keep it short for me.
Um, I'm lost, can you give me that again in everyday words?
I'm just stuck on your last message; could you simplify it?
I taught Year Six for decades and still that message lost me, so try again, please.
Sorry, that went in one ear and out the other, so could you put it again?
Pardon? I only caught half of that over next door's drill.
I'm sat here like a lad at the back of the class, so can you explain that again?
Was that English or double Dutch? Try me again, would you?
You've lost me there, I'm afraid.
Too many long words for a Tuesday; can you give me it again, simply?
What did that mean, exactly? I've a brew going cold while I try to work it out.""",
49: """Bit of a jumble in my head after a long drive, so would you say that again, kindly?
That went in one ear and out the other while I parked, so please say it again.
Haven't a clue what you meant there, I was half-listening to the radio, so give it another go?
Eh, that sounded like a drum solo to me, can you play it back in simpler terms?
Not following, I'm afraid, and I'm usually quick with patter, so try me once more?
Sorry, love, that whizzed past me like a lorry on the M-whatever, could you put it again?
Lost you somewhere around the middle there, like a song with a key change, so could you go back over it?
Properly lost now, rather like my satnav in a one-way system, so could you explain again?
Sorry, my brain was still back at the last roundabout, so can you repeat that?
Hold on, that was all a bit too clever for my tea break, could you make it plainer?
Your message was as tangled as a bag of training bibs, and I'd be grateful if you'd untangle it for me.
I was counting bibs when your reply came through, and I couldn't take it in, so could you give it to me again more simply?
What was that you were driving at, because I can't pick the line of it?
Which bit do you want from me, because that last message left me squinting?
Can we have that again in words a man between meetings can follow?
My reading glasses are in the kit bag, which is no help, as your message has left me puzzled and in need of a clearer version.
Could you give me that last message again in simpler terms, because the hotel Wi-Fi chewed half of it?
Can you put that another way, since I only caught the opening overs of it?
I'm standing in the clubhouse doorway and have lost the sense of what you wrote, so would you put it another way?
I'm afraid that one sailed over the slips, so would you try again?
The whistle blew in the middle of your message, and now I'm confused, so please tell me again.
I'm struggling with that one, so would you break it down for a tired traveller?
Between the two of us, that message wanted a translator, so give me the plain version, please.
I've lost my bearings on what you meant, the way a new postman would in our back lanes, so please try again more simply.
Sorry, what exactly are you asking me, as I was reversing out of a tight car park?
I can't follow your last note at all, so would you set it out again in everyday words?
Hang on, could you repeat that more simply, as my brain is still on the ring road?
That last message landed like a letter with no address on it, so would you send it again in simpler terms?
Forgive me, but that went by like a lorry past the post office, and I'd like it once more in plain language.
I've lost you somewhere around the middle there, so would you try once more?"""}
PACING = {
50: """I'm juggling too much here with the oven timer going, so one query, please, then another.
Can we keep to one subject until I've answered it? The kettle's calling.
Why not put the next one to me after I've answered this? The doorbell's gone twice.
That's three questions in a breath, love, so ask me the first on its own.
Is it possible to ask me just the first bit, then the second? Like handing in homework page by page.
Easy does it; I can only answer the first, then you ask the next.
Could you split that up for me? I'd rather do it in turns, like swapping pencils.
Slow down, would you? Give me the first, and we'll do the rest after.
Can you ask me about one matter and wait for my answer? My head's still full of removal boxes.
That's a heap of questions in one go, so shall we take them in turn?""",
49: """I'd manage better if you asked me just the one question and let me reply before the next.
My head is full of fixtures this evening, so ask about only a single matter and then wait.
Please don't stack your questions like parcels on the counter, but give me the first and hold the rest.
Too many balls coming at me together, so would you send them down singly?
I'm driving between appointments, so can we do a lone query, then my answer, then your next?
I'm better when you hand me questions singly, as I'd with drills at training, so please ask only the first.
Can you pace it, with a single query in each round, while I juggle this coffee and the phone?
Why not keep it to a lone question each time, as I'm typing on a train with a wobbling table?
Fire just one question at me, then wait, like a bowler between overs.
Hold the rest back, please, and ask me only the first question for now.
Pose just the one enquiry now, and the others can queue patiently behind it, as at the post office.
Could we take it in single deliveries, with one question and then a pause for my answer?
Let's slow the pace, with each question given its own turn at the crease.
With the lads shouting behind me I can't juggle a pile of questions, so give me just one and wait for my reply.
Could we take the questions in sequence, with each answered before the next is put to me?
Keep to a single enquiry per turn, like a stamp on each envelope, and I'll answer it properly.
Ask me the first matter only, and when I've replied, you can move on to the next.
Send me your questions in turn, like letters through the door, and not the whole sack together.
I can only manage the first thing you want to ask, then I'll answer, and then you may ask the next.
Would you pose just the one question, because my thumbs and my attention are both busy?"""}
ACK = {49: """Wonderful, thanks, that's in the bag with my sample cases.
Cheers for that, love, I've jotted it on the back of my mileage sheet.
Smashing, taken on board, like a case into the boot.
Perfect, understood, and I'm smiling about it in the car park.
Right you are, love, that's pencilled into my diary.
Ah, good to know, cheers, I'll file it with my petrol receipts.
Ta very much, that's logged between my two afternoon appointments.
Lovely stuff, message received loud and clear, like a bass line.
Brilliant, thanks, I'll hum along with that.
Lovely, cheers, tucked away in my head like a good melody.""", 50: ""}
CONFUSED = {r: set(v.split('\n')) for r, v in CONFUSED.items()}
PACING = {r: set(v.split('\n')) for r, v in PACING.items()}
ACK = {r: set(x for x in v.split('\n') if x) for r, v in ACK.items()}
NOPREF_FIXED = {}  # filled by build_fixed(): remaining slot-free templates recurring in >=3 tasks
def build_fixed(race, E):
    import collections
    T = collections.defaultdict(set)
    for e in E:
        for (s, q, a) in e['msgs']: T[a].add(e['task'])
    fixed = {a for a, t in T.items() if len(t) >= 3}
    NOPREF_FIXED[race] = fixed - CONFUSED[race] - PACING[race] - ACK[race]
    return fixed
def kind(race, a):
    if a is None: return 'none'
    if a in CONFUSED[race]: return 'confused'
    if a in PACING[race]: return 'pacing'
    if a in ACK[race]: return 'ack'
    if a in NOPREF_FIXED.get(race, ()): return 'nopref'
    return 'answer'   # slot-bearing (requirement/value statement) or rare
