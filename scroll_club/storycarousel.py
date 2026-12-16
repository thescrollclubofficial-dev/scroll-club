"""Morning story carousel (strategy 36, from @whatmotivatedyou's growth tier list:
carousels and good writing are S tier).

Posts at 10 AM Central (carousel.yml slot "morning"), next to the 4 PM list carousel.
Text-heavy formats flopped as Reels (13 Dec), so the story formats live here now:
days alternate between a TRUE STORY and a LIFE LESSON (parable).

Slides follow the story structure from strategy 23: cover = the dramatic moment,
3 tension slides, then the payoff, then the real record (true story) or a small
action (parable). Nothing already posted is used again (history.repeats on the
cover); when the ready-made stories run out, Claude writes a new one (needs
ANTHROPIC_API_KEY), else one is reused.
"""
import datetime as dt

from . import story

START = dt.date(2026, 12, 16)

PROMPT = """Write one {kind} for a faceless Instagram carousel by "The Scroll Club".
{rules}
Return ONLY JSON:
{{"cover": "the most dramatic moment, under 12 words",
  "slides": [{{"title": "max 6 words", "body": "max 22 words"}}, ... exactly 5],
  "question": "exactly 5 words, easy to answer in a comment"}}
Slides 1-3: the tension (go back for the context, keep the ending uncertain).
Slide 4: the payoff. Slide 5: {last}.
Plain words. Never use any of these (already posted): {recent}"""

RULES = {
    "true story": ("Only a famous, well-documented true story (sports, science, history, "
                   "wholesome). Every name, date and number must be correct; if unsure, pick "
                   "another story.", "the real record in one line (name, year, result)"),
    "parable": ("A traditional fable or parable, retold in your own words, family friendly.",
                "one small thing to try today"),
}


def kind_for(day):
    return "true story" if (day - START).days % 2 == 0 else "parable"


def _from_story(item):
    _bucket, hook, beats, (pay_h, pay_v), detail = item
    slides = [{"title": h, "body": v} for h, v in beats]
    slides += [{"title": pay_h, "body": pay_v}, {"title": "The Real Record", "body": detail}]
    return {"cover": hook, "slides": slides, "question": "Who needs to hear this?"}


def _from_parable(item):
    hook, beats, (pay_h, pay_v), question, _query = item
    slides = [{"title": h, "body": v} for h, v in beats]
    slides += [{"title": pay_h, "body": pay_v},
               {"title": "Try This Today", "body": "Think of one place this shows up in your life, "
                                                    "and do one small thing about it today."}]
    return {"cover": hook, "slides": slides, "question": question}


def _used(text):
    from . import history
    return bool(history.repeats(text))


def write(day=None):
    """The morning carousel dict for this day (same shape as carousel.write)."""
    day = day or dt.date.today()
    kind = kind_for(day)
    bank, build = ((story.STORIES, _from_story) if kind == "true story"
                   else (story.PARABLES, _from_parable))
    n = (day - START).days // 2
    data = None
    for k in range(len(bank)):  # first ready-made one the page hasn't posted yet
        cand = build(bank[(n + k) % len(bank)])
        if not _used(cand["cover"]):
            data = cand
            break
    if data is None:
        data = _claude_story(kind)
    if data is None:  # nothing new and no Claude: reuse the bank in order
        print("::warning::every ready-made story was posted before; reusing one")
        data = build(bank[n % len(bank)])
    label = "TRUE STORY" if kind == "true story" else "LIFE LESSON"
    data.update({"topic": story.TOPIC, "label": label, "kind": kind,
                 "sub": f"{label} #{n + 1}",
                 "checklist_title": "The story in 5 lines"})
    print(f"[story carousel] {kind}: \"{data['cover']}\"")
    return data


def _claude_story(kind):
    from . import history, roles, writer
    rules, last = RULES[kind]
    used = history.recent_text() or "none"
    for _ in range(2):
        try:
            data = writer._claude(PROMPT.format(kind=kind, rules=rules, last=last, recent=used),
                                  system=roles.CAROUSEL)
        except Exception as e:
            print(f"[story carousel] Claude failed ({e})")
            return None
        if not data:
            return None
        if len(data.get("slides", [])) == 5 and data.get("cover") and not _used(data["cover"]):
            return data
        used = data.get("cover", "") + " | " + used
    return None


def caption_tag(c):
    """Same tags the story Reels used, so the weekly report can tell the formats apart."""
    return " #truestory" if c.get("kind") == "true story" else " " + story.PARABLE_MARKER
