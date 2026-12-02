"""Growth rules learned from the saved "Creativity" reels.

Used by writer.py for every video. Change the lists here to change the style;
see /Instagram/01..03 and 09 in the project folder for where each rule came from.

01 Hooks & retention : 4 hook types, every line must pull the next one.
02 Engagement CTA    : end on a question people can answer in 5 words or less.
                       When KEYWORD_CTA=true (the DM bot is switched on), topic videos
                       end on "comment WORD and I'll DM you" instead; see offers.py.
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
- OPEN LOOP: start a story the viewer can't close without watching ("This tiny setting changes everything...")"""

RETENTION_RULES = """Retention rules:
- The hook must work with the sound OFF (it is also the on-screen text).
- Every line must create a reason to hear the next one. Cut any line that doesn't.
- Deliver the payoff in the 2nd beat; never save it for after the CTA.
- Short words, no intros like "Hey guys" or "In this video"."""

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
