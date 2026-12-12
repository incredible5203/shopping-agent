"""Hand labels for every generic (spread >= 5) reply whose regex class was wrong or 'generic other'.
Read off p0_generic output; every other generic reply keeps the shopper_replies.py class (checked by eye)."""
import re
def k(t):
    return ' '.join(str(t).split())
FIX = {
 # race 49
 "Haven't a clue what you meant there, I was half-listening to the radio, so give it another go?": 'confused',
 "Wonderful, thanks, that's in the bag with my sample cases.": 'ack',
 "Your message was as tangled as a bag of training bibs, and I'd be grateful if you'd untangle it for me.": 'confused',
 "Why would I mind on that one, when I'm in a different town every day?": 'no preference',
 "Which bit do you want from me, because that last message left me squinting?": 'confused',
 "Open to anything on that one, like a radio stuck between stations.": 'no preference',
 "Haven't a preference, as I've been in so many hotel rooms they all blur into one.": 'no preference',
 "My head is full of fixtures this evening, so ask about only a single matter and then wait.": 'pacing',
 "Can we have that again in words a man between meetings can follow?": 'confused',
 "Do I look like I care about that, after a week of identical hotel breakfasts?": 'no preference',
 "Haven't a view on that one, so what do most people go for?": 'no preference',
 "Cheers for that, love, I've jotted it on the back of my mileage sheet.": 'ack',
 "Between the two of us, that message wanted a translator, so give me the plain version, please.": 'confused',
 "Smashing, taken on board, like a case into the boot.": 'ack',
 "Hold the rest back, please, and ask me only the first question for now.": 'pacing',
 "Pose just the one enquiry now, and the others can queue patiently behind it, as at the post office.": 'pacing',
 "Sorry, what exactly are you asking me, as I was reversing out of a tight car park?": 'confused',
 "Perfect, understood, and I'm smiling about it in the car park.": 'ack',
 "With the lads shouting behind me I can't juggle a pile of questions, so give me just one and wait for my reply.": 'pacing',
 "Right you are, love, that's pencilled into my diary.": 'ack',
 "Ah, good to know, cheers, I'll file it with my petrol receipts.": 'ack',
 "Ask me the first matter only, and when I've replied, you can move on to the next.": 'pacing',
 "Ta very much, that's logged between my two afternoon appointments.": 'ack',
 "Lovely stuff, message received loud and clear, like a bass line.": 'ack',
 "I can only manage the first thing you want to ask, then I'll answer, and then you may ask the next.": 'pacing',
 "Brilliant, thanks, I'll hum along with that.": 'ack',
 "Lovely, cheers, tucked away in my head like a good melody.": 'ack',
 "Having thought about it over the tea break, I can say any option will serve me equally.": 'no preference',
 "I've nothing to favour there, so pick as you see fit.": 'no preference',
 "I've never given that a thought while lining the pitch, so any answer will do.": 'no preference',
 "I've no stake in that, so you may select whichever you prefer.": 'no preference',
 "Surprisingly, I'm open on that front, so which is the sensible choice?": 'no preference',
 # race 51
 "Forgive me, but the sense of that has slipped through my fingers like wet rope; could you give it me again?": 'confused',
 "Too many sails up for me at present, so kindly ask a single matter and we'll go on from there.": 'pacing',
 "Let's not fill the van before we've loaded the first plank; ask me the first matter on its own.": 'pacing',
 "Pray give me your questions in single file, like ducks on the canal.": 'pacing',
}
FIX = {k(a): b for a, b in FIX.items()}

def cls(x):
    """final reply class for a message dict from the pickles"""
    if x['spread'] >= 5:
        return FIX.get(k(x['reply']), x['kind'])
    return x['kind']
