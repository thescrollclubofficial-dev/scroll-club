"""Comment-keyword offers: "comment TOOLS and I'll DM you ...".

One keyword per topic. The video ending (growth.py) and the DM bot (dm_bot.py)
both read this file, so the promise in the video always matches what is sent.

To change an offer: edit the text below. Keep each DM under ~900 characters
(Instagram's limit is 1000). News has no offer on purpose.
"""

OFFERS = {
    "AI and tech tips": {
        "keyword": "TOOLS",
        "screen": "COMMENT \"TOOLS\"",
        "spoken": "Comment tools and I'll DM you my list of ten free AI tools.",
        "caption": "Comment TOOLS and I'll DM you my list of 10 free AI tools.",
        "dm": (
            "Hey! Here are 10 free AI tools from The Scroll Club:\n\n"
            "1. ChatGPT: writing, ideas, quick answers\n"
            "2. Claude: long documents, careful writing, code\n"
            "3. Gemini: works inside Gmail and Google Docs\n"
            "4. Perplexity: search that cites its sources\n"
            "5. NotebookLM: upload notes or PDFs, get summaries and a podcast\n"
            "6. Canva Magic Studio: designs and presentations in seconds\n"
            "7. CapCut: auto captions and quick video edits\n"
            "8. ElevenLabs: realistic AI voices (free monthly credits)\n"
            "9. Otter.ai: records and transcribes meetings\n"
            "10. Gamma: turns a few lines into a full slide deck\n\n"
            "Save this message and follow @thescrollclub.official for a new tip every day."
        ),
    },
    "money and life hacks": {
        "keyword": "BUDGET",
        "screen": "COMMENT \"BUDGET\"",
        "spoken": "Comment budget and I'll DM you my five step budget starter.",
        "caption": "Comment BUDGET and I'll DM you my 5-step budget starter.",
        "dm": (
            "Hey! Here's the 5-step budget starter from The Scroll Club:\n\n"
            "1. Split your take-home pay 50/30/20: needs, wants, savings.\n"
            "2. Pay yourself first: set an automatic transfer to savings on payday.\n"
            "3. Build a starter emergency fund of $1,000 before anything else.\n"
            "4. Use the 24-hour rule: wait a day before any non-essential buy over $50.\n"
            "5. Once a month, cancel one subscription you forgot you had.\n\n"
            "Start with step 2 today, it takes 5 minutes.\n"
            "Follow @thescrollclub.official for a new money hack every day."
        ),
    },
    "surprising facts": {
        "keyword": "FACTS",
        "screen": "COMMENT \"FACTS\"",
        "spoken": "Comment facts and I'll DM you five more facts that sound fake.",
        "caption": "Comment FACTS and I'll DM you 5 more facts that sound fake but are true.",
        "dm": (
            "Hey! 5 bonus facts from The Scroll Club:\n\n"
            "1. Sharks are older than trees: sharks are about 450 million years old, trees about 385 million.\n"
            "2. Octopuses have three hearts and blue blood.\n"
            "3. A day on Venus is longer than its year.\n"
            "4. Wombats make cube-shaped poop.\n"
            "5. Honey doesn't spoil: edible honey has been found in ancient Egyptian tombs.\n\n"
            "Send one to a friend who won't believe it.\n"
            "Follow @thescrollclub.official for daily facts."
        ),
    },
    "motivation": {
        "keyword": "READY",
        "screen": "COMMENT \"READY\"",
        "spoken": "Comment ready and I'll DM you a free seven day discipline challenge.",
        "caption": "Comment READY and I'll DM you my free 7-day discipline challenge.",
        "dm": (
            "Hey! Your 7-day discipline challenge from The Scroll Club:\n\n"
            "Day 1: Make your bed and walk 10 minutes.\n"
            "Day 2: No phone for the first 30 minutes after waking.\n"
            "Day 3: Write down the one task that matters most, do it first.\n"
            "Day 4: Drink water before coffee, read 10 pages.\n"
            "Day 5: Do the task you've been avoiding for 15 minutes.\n"
            "Day 6: Plan tomorrow tonight, in bed by a set time.\n"
            "Day 7: Look back at the week and pick one habit to keep.\n\n"
            "Screenshot this and start today.\n"
            "Follow @thescrollclub.official for daily motivation."
        ),
    },
}

# Short public replies under the comment (rotated so they don't look copy-pasted).
PUBLIC_REPLIES = [
    "Sent! Check your DMs 📩",
    "Just sent it to your DMs 🙌",
    "Check your inbox 👀",
    "Done, it's in your DMs ✅",
]

BY_KEYWORD = {o["keyword"]: o for o in OFFERS.values()}
