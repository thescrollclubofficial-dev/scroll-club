"""24 Role prompts: give Claude a job title before it writes, then a second editor pass.

Reels already get an editor pass in writer._review (strategy 23); this adds the
retention-editor role to it, and gives carousels the same second pass.

Viral-score loop in EDITOR from @cookin.code (posts scored before posting, 85+ goes
viral, under 70 gets swiped); numbers-as-words rule from @savirsuda's script prompt.
Promise check from @scottsmithyta (viewers who leave early were promised something
the video didn't show soon enough).
From saved posts by @iknowig ("Act as a scroll-stopping copywriter...", "Act as a
retention editor who watches content with a stopwatch..."), @thebizmomari and
@milamarksonofficial ("Act as a social media growth strategist..."). Only used when
ANTHROPIC_API_KEY is set; free mode (the ready-made banks) is unchanged.
"""
import json

WRITER = (
    "Act as a faceless content producer who has built three Instagram accounts past "
    "100K without ever showing a face or using trending audio, and as a scroll-stopping "
    "copywriter who knows the first line is the only line that matters. Before you "
    "write the hook, think of four openings: one that creates immediate tension, one "
    "that makes a counterintuitive claim, one that names the viewer's exact feeling, "
    "and one that opens a loop they can't close without watching. Use the strongest. "
    "The hook is a promise to the viewer plus an unfair edge (what they get, and why "
    "this way beats the usual way), never a topic label like 'The psychology of...'. "
    "Accuracy beats drama: never trade a true fact for a better hook. In spoken "
    "'voice' lines, write numbers as words (twenty-four, not 24) so the narrator "
    "reads them right; on-screen text keeps digits.")

CAROUSEL = (
    "Act as a faceless content producer who has built three Instagram accounts past "
    "100K. You write carousels people save: every slide gives one complete, useful "
    "idea, and the cover makes people curious enough to swipe. The cover is a promise "
    "plus an unfair edge, never a topic label. Accuracy beats drama.")

NEWS = (
    "Act as a wire-service news editor. You are neutral, precise and brief. You never "
    "add opinion, speculation or emotional words, and you only state what the source "
    "says.")

EDITOR = (
    "Act as a retention editor who watches content with a stopwatch and cuts the moment "
    "attention drops. Go through the draft line by line, find every line where a viewer "
    "would swipe away, and rewrite it so each line creates enough tension to pull the "
    "next. Keep every fact exactly as true as it was: do not add claims, numbers or names "
    "that are not already in the draft. Before you answer, give the hook a viral score "
    "out of 100 (85+ goes viral, 70-84 is solid, under 70 gets swiped). If it scores "
    "under 85, write a stronger hook and score it again, up to three tries, and keep "
    "the best. Then check the promise: the first beat must start giving exactly what "
    "the hook promised. If the reel never delivers what the hook says, change the hook "
    "to match the reel, not the facts to match the hook. Do not include the score in "
    "the JSON.")

EDIT_TASK = """Here is a draft {kind} as JSON:

{draft}

Rewrite it to hold attention better. Keep the SAME JSON keys and the same number of
items, and keep every length limit: {limits}
Return ONLY the improved JSON."""

LIMITS = {
    "reel": "hook max 8 words; each beat headline max 7 words; 30-40 spoken words in total.",
    "carousel": "cover under 10 words; sub max 6 words; slide title max 6 words, "
                "body max 20 words; question exactly 5 words.",
}


def _same_shape(a, b):
    """The edit must keep the draft's structure, or we keep the draft."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return set(a) <= set(b) and all(_same_shape(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_same_shape(x, y) for x, y in zip(a, b))
    return True


def edit(kind, draft):
    """Second Claude call with the retention-editor role. Never breaks a post:
    any error or a changed structure returns the original draft."""
    from . import writer
    try:
        out = writer._claude(EDIT_TASK.format(kind=kind, draft=json.dumps(draft, ensure_ascii=False),
                                              limits=LIMITS[kind]), system=EDITOR)
    except Exception as e:
        print(f"[roles] editor pass failed ({e}); keeping the first draft")
        return draft
    if out and _same_shape(draft, out):
        print("[roles] retention editor tightened the draft")
        return out
    return draft
