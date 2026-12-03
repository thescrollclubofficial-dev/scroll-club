"""Growth rules learned from the saved "Creativity" reels.

Used by writer.py for every video. Change the lists here to change the style;
see /Instagram/01..03 and 09 in the project folder for where each rule came from.

01 Hooks & retention : 4 hook types, every line must pull the next one.
02 Engagement CTA    : end on a question people can answer in 5 words or less.
                       When KEYWORD_CTA=true (the DM bot is switched on), topic videos
                       end on "comment WORD and I'll DM you" instead; see offers.py.
23 Story structure   : hook = most dramatic moment first, tension until the end,
                       motivation ends on a challenge (story.py has the true-story reels).
03 Search keywords   : every caption repeats the same plain-language niche keywords
                       so Instagram knows who to show the page to; 5 focused hashtags.
"""
import os
import random

# 01 ------------------------------------------------------------------------
HOOK_TYPES = """Pick ONE of these hook types (rotate, don't always use the same one):
- TENSION: something is at stake right now ("You're losing money every time you...")
- COUNTERINTUITIVE: a claim that sounds wrong but is true ("Bananas are berries. Strawberries aren't.")
- NAMED FEELING: name the viewer's exact feeling ("That 3pm crash isn't laziness.")
- OPEN LOOP: start a story the viewer can't close without watching ("This tiny setting changes everything...")
- ACTION FIRST: open on the most dramatic moment, then go back for the context ("His hamstring snapped mid-race.")"""

RETENTION_RULES = """Retention rules:
- The hook must work with the sound OFF (it is also the on-screen text).
- Every line must create a reason to hear the next one. Cut any line that doesn't.
- Deliver the payoff in the 2nd beat; never save it for after the CTA.
- Short words, no intros like "Hey guys" or "In this video".
- Keep tension: until the last beat the viewer must not be sure how it ends.
  The moment it feels certain, they swipe."""

# 23 (Mathis / Bolt Motivation interview) -----------------------------------
MOTIVATION_FRAME = """
Motivation structure (not a story): CALL OUT -> ATTACK -> CHALLENGE.
- Hook calls the viewer out directly ("You keep saying tomorrow.").
- Beats press on that pain point, plainly, no yelling.
- Also return "challenge": ["max 5 words on screen", "one spoken sentence: a small thing to do right now"]."""

# Free-mode challenge endings for the ready-made motivation scripts in bank.py.
CHALLENGES = {
    "One percent better every day.": ("ONE 1% ACTION TODAY", "Your challenge: pick one tiny thing and do it better today."),
    "Motivation fades. Discipline stays.": ("10 MINUTES, NO EXCUSES", "Your challenge: do ten minutes of the thing you've been avoiding, right now."),
    "Start before you're ready.": ("START IT TODAY", "Your challenge: take the first messy step today, not Monday."),
    "Compare yourself to yesterday.": ("BEAT YESTERDAY", "Your challenge: beat yesterday's version of you at one thing today."),
    "Failure is just information.": ("TRY AGAIN TODAY", "Your challenge: retry the thing that didn't work, with one change."),
    "Never skip twice.": ("DON'T SKIP TODAY", "Your challenge: if you missed yesterday, show up today, even for five minutes."),
    "Do the hardest task first.": ("HARDEST THING FIRST", "Your challenge: tomorrow, do the hardest task before you open your phone."),
    "Done is better than perfect.": ("SHIP ONE THING", "Your challenge: finish and share one thing today, even if it isn't perfect."),
    "Consistency beats intensity.": ("7 DAYS IN A ROW", "Your challenge: do it for seven days in a row. Small is fine."),
    "Want more focus? Move your phone.": ("PHONE IN OTHER ROOM", "Your challenge: put your phone in another room for the next twenty-five minutes."),
    "Progress is quiet.": ("KEEP GOING TODAY", "Your challenge: do today's work even if no one sees it."),
    "You don't need permission.": ("START WITHOUT ASKING", "Your challenge: start the thing you've been waiting for permission to do."),
    "Rest is part of the work.": ("SLEEP ON TIME", "Your challenge: go to bed on time tonight. That's the work."),
    "Ten pages a day.": ("READ 10 PAGES", "Your challenge: read ten pages before you sleep tonight."),
    "Your future self is watching.": ("ONE CHOICE FOR FUTURE YOU", "Your challenge: make one choice today your future self will thank you for."),
}


def challenge_for(hook):
    return CHALLENGES.get(hook)

# 02 ------------------------------------------------------------------------
QUESTIONS = {
    "surprising facts": ["DID YOU KNOW THIS?", "WHICH FACT GOT YOU?", "TRUE OR FALSE?",
                         "TELL ONE FRIEND THIS"],
    "AI and tech tips": ["WILL YOU TRY THIS?", "WHICH TOOL DO YOU USE?", "SAVE THIS FOR LATER",
                         "SEND THIS TO A FRIEND"],
    "money and life hacks": ["DO YOU DO THIS?", "SAVE THIS FOR PAYDAY", "WHAT'S YOUR BEST HACK?",
                             "SEND THIS TO A FRIEND"],
    "motivation": ["WHO NEEDS THIS TODAY?", "SAVE THIS FOR TOMORROW", "SEND THIS TO SOMEONE",
                   "ONE WORD: READY?"],
}
SPOKEN = {
    "DID YOU KNOW THIS?": "Did you know that? Yes or no in the comments.",
    "WHICH FACT GOT YOU?": "Which part got you? Tell me in the comments.",
    "TRUE OR FALSE?": "Would you have guessed true or false? Comment below.",
    "TELL ONE FRIEND THIS": "Send this to one friend who'd never believe it.",
    "WILL YOU TRY THIS?": "Will you try this? Yes or no in the comments.",
    "WHICH TOOL DO YOU USE?": "Which one do you use? Comment the name.",
    "SAVE THIS FOR LATER": "Save this so you have it when you need it.",
    "SEND THIS TO A FRIEND": "Send this to a friend who needs it.",
    "DO YOU DO THIS?": "Do you already do this? Yes or no below.",
    "SAVE THIS FOR PAYDAY": "Save this for your next payday.",
    "WHAT'S YOUR BEST HACK?": "What's your best money hack? Drop it below.",
    "WHO NEEDS THIS TODAY?": "Tag someone who needs this today.",
    "SAVE THIS FOR TOMORROW": "Save this and watch it again tomorrow morning.",
    "SEND THIS TO SOMEONE": "Send this to someone who's working hard right now.",
    "ONE WORD: READY?": "If you're ready, comment one word: ready.",
}
DEFAULT_Q = ["SAVE THIS FOR LATER", "SEND THIS TO A FRIEND"]


def keyword_cta_on():
    return os.environ.get("KEYWORD_CTA", "").strip().lower() == "true"


def cta(topic, day_ordinal):
    """(on-screen text, spoken line) for the end of the video; rotates daily.

    With the DM bot on, every topic that has an offer ends on its keyword."""
    if keyword_cta_on():
        from .offers import OFFERS
        if topic in OFFERS:
            return OFFERS[topic]["screen"], OFFERS[topic]["spoken"]
    opts = QUESTIONS.get(topic, DEFAULT_Q)
    q = opts[random.Random(day_ordinal * 7 + len(topic)).randrange(len(opts))]
    return q, SPOKEN[q]


# 03 ------------------------------------------------------------------------
# Plain-language phrases people actually search for. Same words every time = clear signal.
KEYWORDS = {
    "news": "Daily world news, news in 30 seconds, top stories today, world news summary",
    "surprising facts": "fun facts, did you know facts, mind blowing facts, science and history facts",
    "AI and tech tips": "AI tools, ChatGPT and Claude tips, free AI tools, tech tips and tricks",
    "money and life hacks": "money saving tips, personal finance for beginners, budgeting tips, life hacks",
    "motivation": "daily motivation, discipline and mindset, self improvement tips, motivational quotes",
}
HASHTAGS = {
    "news": "#worldnews #dailynews #newsupdate #thescrollclub",
    "surprising facts": "#facts #didyouknow #funfacts #todayilearned #thescrollclub",
    "AI and tech tips": "#aitools #techtips #chatgpt #claudeai #thescrollclub",
    "money and life hacks": "#moneytips #personalfinance #savingmoney #lifehacks #thescrollclub",
    "motivation": "#motivation #mindset #discipline #selfimprovement #thescrollclub",
}


def caption(topic, first_line, cta_spoken, extra=""):
    """Hook line, optional detail, question, follow line, keyword line, 5 hashtags."""
    parts = [first_line.strip()]
    if extra:
        parts.append(extra.strip())
    from .offers import OFFERS
    if keyword_cta_on() and topic in OFFERS:
        parts.append(OFFERS[topic]["caption"])
    else:
        parts.append(cta_spoken)
    parts.append(f"Follow @thescrollclub.official for daily {topic}.")
    if topic in KEYWORDS:
        kw = KEYWORDS[topic]
        parts.append(kw[0].upper() + kw[1:] + ".")
    parts.append(HASHTAGS.get(topic, "#thescrollclub"))
    return "\n\n".join(parts)
