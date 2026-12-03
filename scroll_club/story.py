"""True comeback-story reel (strategy 23, from the Mathis "Bolt Motivation" interview).

His 3-part story structure, used on every video:
  1. HOOK    - open on the most dramatic moment, THEN go back for the context.
               (Action first, stakes second. Stakes first is boring.)
  2. TENSION - about 90% of the video. Keep the ending uncertain; the moment
               viewers feel sure how it ends, they swipe.
  3. PAYOFF  - the moment they make it. No payoff = no story, so every story here
               ends on a clear, true, satisfying result.

His story "buckets": sports comebacks, wholesome, wisdom, and "coldest moments".
Runs on every other "motivation" day, or any time with --pillar "story".
Only well-documented true stories. Keep each one plain and accurate.
"""
import datetime as dt

TOPIC = "motivation"
LAUNCH = dt.date(2026, 12, 3)

# (bucket, hook, [(on-screen headline, spoken line), ...tension beats], (payoff headline, payoff line), caption detail)
STORIES = [
    ("SPORTS", "Mid-race in an Olympic semifinal, his hamstring snapped.",
     [("Barcelona, 1992", "Derek Redmond had fought through years of injuries to get to this race."),
      ("The Race Is Gone", "He went down in pain. The other runners finished. But he got up and started hopping toward the line."),
      ("A Man Runs Onto The Track", "Then a man pushed past security and ran onto the track. It was his father, Jim.")],
     ("They Finished Together", "Arm in arm, they made it to the finish line, while the whole stadium stood and cheered."),
     "Derek Redmond, 400m semifinal, Barcelona 1992. The result says DNF. Nobody remembers it that way."),
    ("COMEBACK", "At thirteen, a shark took her arm while she was surfing.",
     [("Hawaii, 2003", "Bethany Hamilton was a rising surf star. A tiger shark attacked her and she lost a huge amount of blood."),
      ("Starting Over", "Surfing with one arm meant learning to paddle and stand up all over again."),
      ("Back In The Water", "About a month later, she paddled back out.")],
     ("National Champion", "Two years later, she won a national surfing title."),
     "Bethany Hamilton lost her left arm in 2003 and won a national title in 2005."),
    ("COMEBACK", "Doctors said she might never walk normally again.",
     [("A Childhood Battle", "Wilma Rudolph had polio as a child and wore a metal brace on her leg."),
      ("Years Of Therapy", "Her family helped with her therapy at home, week after week, for years."),
      ("The Brace Comes Off", "By her teens, the brace was gone, and she was running track.")],
     ("Three Olympic Golds", "At the 1960 Olympics in Rome, she won three gold medals and was called the fastest woman in the world."),
     "Wilma Rudolph: 100m, 200m and relay gold, Rome 1960."),
    ("WISDOM", "Twelve publishers said no to her book.",
     [("A Single Mother", "She was raising her daughter alone, on welfare, writing in cafés in Edinburgh."),
      ("Rejection After Rejection", "Her book about a boy wizard was turned down again and again."),
      ("One Small Yes", "Then a small publisher took a chance, after the chairman's eight-year-old daughter loved the first chapter.")],
     ("500 Million Copies", "That book was Harry Potter. The series has sold more than five hundred million copies."),
     "J.K. Rowling's first Harry Potter book was rejected by 12 publishers before Bloomsbury said yes."),
    ("WISDOM", "At sixty-five, his business was gone and he had a $105 check.",
     [("The Highway Moved", "Harland Sanders' roadside restaurant lost its customers when a new highway bypassed it."),
      ("One Thing Left", "All he had left was a chicken recipe and his first Social Security check."),
      ("On The Road", "So he drove from restaurant to restaurant, offering his recipe for a small cut of every chicken sold.")],
     ("KFC", "That recipe became Kentucky Fried Chicken. Less than ten years later, he sold the company for two million dollars."),
     "Colonel Sanders started franchising KFC in his 60s and sold the company in 1964."),
    ("SPORTS", "He was stocking grocery shelves at night for $5.50 an hour.",
     [("Undrafted", "Kurt Warner went undrafted, then got cut by the Green Bay Packers."),
      ("The Long Way Back", "He stocked shelves, then played arena football and in Europe, waiting for one more chance."),
      ("One Injury", "In 1999, the Rams' starting quarterback got hurt before the season. Warner got the job.")],
     ("Super Bowl MVP", "That season, he won league MVP, the Super Bowl, and Super Bowl MVP."),
     "Kurt Warner went from a grocery store to Super Bowl XXXIV MVP."),
    ("SPORTS", "He was born without a right hand, and he wanted to pitch.",
     [("Everyone Doubted Him", "Jim Abbott practiced for hours throwing a ball against a wall, switching his glove between hands."),
      ("Straight To The Majors", "He made the Major Leagues without playing a single game in the minors."),
      ("September 4, 1993", "Pitching for the Yankees, he reached the ninth inning without giving up a single hit.")],
     ("No-Hitter", "He finished it. A no-hitter, one of the rarest things in baseball."),
     "Jim Abbott's no-hitter for the Yankees, September 4, 1993."),
    ("COLDEST", "He started celebrating before he even crossed the finish line.",
     [("Beijing, 2008", "It was the Olympic 100 metres final, the biggest race in the world."),
      ("He Slowed Down", "Usain Bolt was so far ahead he spread his arms and eased up before the line. One shoelace was untied."),
      ("Everyone Looks Up", "The whole stadium turned to the clock.")],
     ("9.69. World Record.", "9.69 seconds. A new world record, while celebrating."),
     "Usain Bolt, 100m final, Beijing 2008."),
    ("WISDOM", "He was in last place in an Olympic final.",
     [("Salt Lake City, 2002", "Steve Bradbury was in the short track speed skating final, way behind the other four skaters."),
      ("A Hard Road", "Years earlier, a skate blade cut his leg and he nearly bled to death. Later, he broke his neck in training."),
      ("The Last Corner", "On the final corner, all four skaters in front of him collided and crashed.")],
     ("Gold", "He glided across the line and won Australia's first ever Winter Olympic gold. Sometimes, staying in the race is the whole job."),
     "Steve Bradbury, 1000m short track, Salt Lake City 2002."),
    ("WHOLESOME", "The leader stopped running ten meters before the finish line.",
     [("Spain, 2012", "Kenyan runner Abel Mutai was winning a cross-country race, but he thought he had already finished."),
      ("The Chance", "Iván Fernández Anaya was right behind him. He could have run past and taken the win."),
      ("He Didn't", "Instead, he stayed behind Mutai and pointed him toward the real finish line.")],
     ("He Chose Honour", "Mutai won. Fernández finished second, and said a win like that would never have felt right."),
     "Iván Fernández Anaya and Abel Mutai, Burlada, Spain, December 2012."),
]

CTA_SCREEN = "WHO NEEDS THIS STORY TODAY?"
CTA_VOICE = "Send this to someone who needs it today. And follow The Scroll Club for more true stories."


def is_story_day(day_ordinal):
    """Every other time the motivation topic comes up (it comes up about every other day)."""
    return (day_ordinal // 2) % 2 == 0


def episode(day=None):
    day = day or dt.date.today()
    return max(1, (day - LAUNCH).days // 4 + 1)


def script(day_ordinal=None):
    from . import growth
    day = day_ordinal or dt.date.today().toordinal()
    bucket, hook, beats, (pay_h, pay_v), detail = STORIES[(day // 4) % len(STORIES)]
    label = "TRUE STORY"
    segs = [{"kind": "hook", "voice": hook, "headline": hook.upper(),
             "sub": f"TRUE STORY #{episode(dt.date.fromordinal(day))}", "label": label}]
    tags = ["REWIND", "THE ODDS", "THEN..."]
    for i, (h, v) in enumerate(beats):
        segs.append({"kind": "story", "n": i + 1, "total": len(beats) + 1, "tag": tags[min(i, 2)],
                     "source": "", "label": label, "headline": h, "voice": v})
    segs.append({"kind": "payoff", "label": label, "tag": bucket, "headline": pay_h.upper(), "voice": pay_v})
    segs.append({"kind": "outro", "label": label, "headline": CTA_SCREEN, "voice": CTA_VOICE})
    caption = growth.caption(TOPIC, hook, "Who needs to hear this today? Send it to them.", detail)
    caption += " #truestory"
    return {"segments": segs, "caption": caption, "title": "true-story"}
