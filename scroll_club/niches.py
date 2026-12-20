"""The 3 AI video niches (owner, 19 Dec 2026, after the niche research): "10 days. Keep creating
only these kind of videos. Post at least 3 videos on Saturday, Sunday, and 2 videos during the
weekdays."

Research (IG + YouTube, 19 Dec): emotional AI animal stories (IG 200K-2M likes, YT 258K views in
2 days), AI twist-of-fate dramas (YT 2.5M-21.7M views) and AI satisfying/cozy clips (YT mud house
9.4M, IG glass-fruit ASMR 150K-800K likes) win; videos ABOUT AI (tips, what-if-AI) lose.
Doc: https://claude.ai/artifact/QishKwaHPVSb2mawFhxMzC

From START to END (Central dates) every Reel is one of these niches:
  Mon-Fri: 12 PM + 7 PM            (2 a day)
  Sat-Sun: 12 PM + 7 PM + 9 PM     (3 a day; the 9 PM one is the trends.yml run)
The niches take turns across all those slots (animal, drama, satisfying, animal, ...), so each
gets the same share, and n = how many times that niche came up before (fresh content each time).
The 8 AM news Story is paused for the same days (owner chose that on 19 Dec).
"""
import datetime as dt

START = dt.date(2026, 12, 20)
END = dt.date(2026, 12, 29)  # last day of the 10 (news Story comes back Dec 30)
ORDER = ["animal", "drama", "satisfying"]

NICHES = {
    "animal": {
        "format": "Emotional AI animal story",
        "look": "A cute 3D animal hero (a named kitten, puppy or small wild animal) in a 25-35 "
                "second rescue or 'kindness comes back' story: the hero is in trouble or does a "
                "kind act, something goes wrong, and the kindness returns in a warm payoff.",
        "why": "Tiny hero in trouble + kindness + payoff in the last seconds = full watch, saves "
               "and shares. IG Dec 2026: AI cat/dog stories at 200K-2M likes; YT 'Kitten Edgar' "
               "258K views in 2 days, AI 'Ginger' cat 1.1M.",
        "style": "High-end 3D animated feature film still, soft cinematic lighting, warm cozy "
                 "colours, expressive cute animal characters with big eyes, detailed fur, "
                 "shallow depth of field",
        "structure": "Shot 1 the most emotional image (the hero alone in snow/rain, or the big "
                     "reunion moment); then what the hero wants, what goes wrong, the kind act, "
                     "a twist, and the kindness coming back in the last shot.",
        "search": "ai cat story",
        "tags": "#aicatstory #catstory #animalstory #kindness #3danimation",
    },
    "drama": {
        "format": "AI twist-of-fate drama story",
        "look": "A short people story told like a mini film: greed vs kindness, 'everyone "
                "mocked him' then the payoff, a humble person who turns out to be special, or a "
                "light spooky mystery told as 'Part 1'. Original characters, family friendly.",
        "why": "Viewers stay to see the kind person rewarded and the greedy or mocking person "
               "learn a lesson. YT Dec 2026: 'Greedy brothers...' 21.7M views, 'Lazy husband...' "
               "7.5M, 'The old man everyone mocked...' 2.5M; IG twist stories 60K-281K likes.",
        "style": "Cinematic 3D animated film still, dramatic warm lighting, expressive "
                 "characters, rich detailed village or city settings, shallow depth of field",
        "structure": "Shot 1 names the injustice in one striking image (the hero laughed at, "
                     "thrown out, or given the worst job); build-up with one open question; the "
                     "twist lands in the last 2 shots; the lesson in one line.",
        "search": "ai story",
        "tags": "#aistory #moralstory #storytime #twist #animation",
    },
    "satisfying": {
        "format": "AI satisfying / cozy visual",
        "look": "A no-narration, sound-on visual: glass or crystal fruit being sliced (ASMR), a "
                "cozy build (a mud house, hobbit home or log cabin going up from scratch, then "
                "lit up at night), or a tiny world (tiny people or animals living inside a "
                "teacup, a snow globe, a bread loaf). Each shot is one continuous satisfying "
                "action.",
        "why": "Rewatchable, loops count as views, works in every language, no voice needed. "
               "YT Dec 2026: 'dream mud house from scratch' 9.4M views in 10 days, 'AI beds' "
               "9.6M; IG glass-fruit cutting ASMR 190K-800K likes, cozy builds 200K-3M.",
        "style": "Ultra-realistic macro product photography, soft studio or golden-hour light, "
                 "glossy translucent materials, shallow depth of field, cozy and clean",
        "structure": "Shot 1 the most satisfying moment (the first glass slice, or the finished "
                     "glowing house); every shot one smooth action (slice, pour, build step); "
                     "the last shot ends where the first began so it loops.",
        "search": "satisfying asmr",
        "tags": "#asmr #satisfying #oddlysatisfying #cozy #aiart",
        "quiet": True,  # no narrator: the clips' own sound (Veo audio) + a soft music bed
    },
}


def active(day):
    return START <= day <= END


def slots(day):
    """The Reel slots for a day in the niche plan."""
    return ["midday", "evening", "night"] if day.weekday() >= 5 else ["midday", "evening"]


def pick(day, slot):
    """(niche key, n) for a slot, or None when that slot posts nothing that day."""
    if not active(day) or slot not in slots(day):
        return None
    i = sum(len(slots(START + dt.timedelta(d))) for d in range((day - START).days))
    i += slots(day).index(slot)
    return ORDER[i % len(ORDER)], i // len(ORDER)
