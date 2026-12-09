""""One of these is FAKE" facts reel (strategy 16, from a "spot the mistake" saved reel).

Three facts, one is a popular myth. Viewers comment 1, 2 or 3, which drives
comments; the answer sits at the bottom of the caption. Runs on every 3rd
"surprising facts" day, or any time with --pillar "fake fact".
Only use myths that are clearly debunked, and true facts that are solid.
"""
import datetime as dt

# (three statements, index of the fake one 0-2, why it's fake)
ROUNDS = [
    (["Octopuses have three hearts.", "Goldfish only remember things for 3 seconds.",
      "Honey can stay edible for thousands of years."], 1,
     "Goldfish can remember things for months; the 3-second memory is a myth."),
    (["Bulls get angry when they see the color red.", "Bananas are berries.",
      "Wombats make cube-shaped poop."], 0,
     "Bulls react to the cape's movement, not its color. They can't see red the way we do."),
    (["A day on Venus is longer than its year.", "Sharks existed before trees.",
      "The Great Wall of China is visible from space with the naked eye."], 2,
     "Astronauts say the Great Wall is far too narrow to see with the naked eye from orbit."),
    (["Sea otters hold hands while they sleep.", "Humans only use 10 percent of their brain.",
      "Koalas have fingerprints like ours."], 1,
     "Brain scans show we use virtually all of our brain, just not all at once."),
    (["Oxford University is older than the Aztec Empire.", "The Eiffel Tower grows taller in summer.",
      "Lightning never strikes the same place twice."], 2,
     "Lightning often hits the same place; the Empire State Building gets struck around 20 times a year."),
]
TOPIC = "surprising facts"


def is_fake_day(day_ordinal):
    return (day_ordinal // 2) % 3 == 1


def script(day_ordinal=None, n=None):
    from . import growth
    day = day_ordinal or dt.date.today().toordinal()
    k = (day // 6) if n is None else n  # n-th time in make_video.CYCLE
    facts, fake, why = ROUNDS[k % len(ROUNDS)]
    label = "SURPRISING FACTS"
    hook = "One of these facts is fake."
    segs = [{"kind": "hook", "voice": hook + " Can you spot it?", "headline": "ONE OF THESE IS FAKE",
             "sub": "SPOT IT", "label": label}]
    for i, f in enumerate(facts, 1):
        segs.append({"kind": "story", "n": i, "total": 3, "tag": "TRUE OR FAKE?", "source": "",
                     "label": label, "headline": f, "voice": f"Number {i}. {f}"})
    segs.append({"kind": "outro", "label": label, "headline": "WHICH ONE IS FAKE? 1, 2 OR 3",
                 "voice": "Which one is fake? Comment one, two or three. The answer is in the caption."})
    q_voice = "Which one is fake? Comment 1, 2 or 3 before you scroll down."
    caption = growth.caption(TOPIC, "One of these facts is FAKE. Can you spot it?", q_voice,
                             "\n".join(f"{i}. {f}" for i, f in enumerate(facts, 1)))
    caption += ("\n\n.\n.\n.\n.\nAnswer: number " + str(fake + 1) + " is fake. " + why)
    return {"segments": segs, "caption": caption, "title": "fake-fact"}
