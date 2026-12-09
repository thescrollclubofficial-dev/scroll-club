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
    """Today's story-day reel (parables are an extra Reel, see make_video.py)."""
    return true_story(day_ordinal)


def true_story(day_ordinal=None, n=None):
    from . import growth
    day = day_ordinal or dt.date.today().toordinal()
    # true stories post Tuesdays and Sundays: a new one each time (ordinal % 7 == 0 is a Sunday)
    idx = 2 * (day // 7) + (1 if day % 7 == 0 else 0)
    if n is not None:  # n-th time in make_video.CYCLE: a new story each time
        idx = n
    bucket, hook, beats, (pay_h, pay_v), detail = STORIES[idx % len(STORIES)]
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


# ---------------------------------------------------------------- parables
# Strategy 27 (from @figureitout.g's animated moral stories, 326K likes, shared in DMs):
# an old story told in the same hook -> tension -> payoff shape, where the payoff
# is the lesson, then a question people answer with their own story.
# These are traditional stories, retold in our own words. Stock footage (search
# words in the last field) plays behind them when a Pixabay/Pexels key is set.
# Since Dec 10 they are one of the formats in make_video.CYCLE (was: an extra Reel),
# so they never take a true story's place.
# (hook, [(headline, line) x3], (lesson headline, lesson line), question, footage search)
PARABLES = [
    ("One crab almost climbed out of the bucket.",
     [("A Bucket Of Crabs", "A fisherman kept his crabs in an open bucket, with no lid."),
      ("Why No Lid?", "Every time one crab climbed to the edge, the others grabbed its legs."),
      ("Back Down", "They pulled it back in. Every single time. Not one ever got out.")],
     ("Watch Who Pulls You Down", "Some people grab your legs the moment you start to climb. Climb anyway, and climb away."),
     "Have you ever had to leave a group to grow?", "crabs"),
    ("A thin rope was holding a full-grown elephant.",
     [("Tied As A Baby", "When the elephant was small, it was tied to a post with a rope."),
      ("It Tried And Tried", "It pulled for days and couldn't break free, so it stopped trying."),
      ("Years Later", "Now it was huge. One pull would snap that rope. It never pulled.")],
     ("Old Limits Aren't Real", "Some of the ropes holding you are just old beliefs. Test them again."),
     "What's one rope you finally broke?", "elephant"),
    ("His only horse ran away, and the village said, what bad luck.",
     [("Maybe", "The old farmer just said, maybe. Days later, the horse came back with wild horses."),
      ("Good Luck?", "The village cheered. Maybe, he said. Then his son broke his leg riding one."),
      ("Bad Luck?", "Then soldiers came to take every young man to war. His son, with a broken leg, stayed home.")],
     ("You Don't Know The Ending Yet", "Good or bad? It's too early to say. Don't judge your story halfway through."),
     "What 'bad' thing turned out to be good for you?", "horse field"),
    ("The old donkey fell into a dry well.",
     [("No Way Out", "The farmer couldn't lift it out, so he decided to fill the well with dirt."),
      ("Shovel After Shovel", "Dirt rained down on the donkey's back. It cried at first. Then it went quiet."),
      ("Everyone Looked Down", "With every shovel, the donkey shook the dirt off and stepped on top of it.")],
     ("Shake It Off, Step Up", "The dirt meant to bury it lifted it out. Use what's thrown at you as a step."),
     "What's something that tried to bury you, but lifted you?", "donkey"),
    ("A woodcutter worked harder every day and cut fewer trees.",
     [("Day One", "He cut eighteen trees. His boss was amazed."),
      ("Every Day After", "He worked longer and harder, but it was fifteen trees, then ten, then seven."),
      ("The Question", "His boss asked, when did you last sharpen your axe? He said he had no time.")],
     ("Sharpen The Axe", "Rest, learn and recover. Working harder with a dull axe is still a dull axe."),
     "What's your way to sharpen the axe?", "chopping wood axe"),
    ("A man saw a butterfly struggling to get out of its cocoon.",
     [("He Wanted To Help", "For hours it pushed against a tiny hole, so he cut the cocoon open."),
      ("It Came Out Easily", "But its body was swollen and its wings were small and crumpled."),
      ("It Never Flew", "The struggle was what pushed strength into its wings. He took that away.")],
     ("The Struggle Builds The Wings", "What feels hard right now might be what makes you able to fly."),
     "What struggle made you stronger?", "butterfly"),
    ("One of the water pots had a crack in it.",
     [("Every Day", "A man carried two pots of water home. The cracked one arrived half empty."),
      ("The Pot Was Ashamed", "For two years it felt useless next to the perfect pot."),
      ("Look At The Path", "The man said, look at your side of the path. Flowers were blooming all along it.")],
     ("Your Cracks Water Flowers", "I planted seeds on your side, he said. What you think is a flaw is helping someone grow."),
     "What 'flaw' of yours turned out to be a gift?", "flowers path"),
    ("Thousands of starfish were dying on the beach.",
     [("After A Storm", "The tide had left them on the sand, drying in the sun."),
      ("One At A Time", "A child was picking them up and throwing them back into the sea."),
      ("A Man Laughed", "There are thousands, he said. You can't make a difference.")],
     ("It Mattered To That One", "The child threw one more and said, it made a difference to that one."),
     "Who made a difference to you?", "starfish beach"),
    ("The teacher filled a jar with big rocks and asked, is it full?",
     [("Yes, It's Full", "The class said yes. He poured in pebbles, and they slid between the rocks."),
      ("Now Is It Full?", "He poured in sand, and it filled every gap that was left."),
      ("Then He Asked", "If I had poured the sand in first, would the rocks have fit? No.")],
     ("Big Rocks First", "Health, family, your goals. Put them in first, or the small stuff fills your life."),
     "What's one big rock in your jar?", "stones jar"),
    ("A stonecutter wished he was powerful.",
     [("The Sun", "He became the sun, burning everything. Then a cloud blocked him."),
      ("The Cloud", "He became the cloud, then the wind that pushed it, until a mountain stopped the wind."),
      ("The Mountain", "He became the mountain. Then he felt something chipping away at his feet.")],
     ("It Was A Stonecutter", "Chasing someone else's power can bring you right back to where you started. Be good at being you."),
     "What did you finally stop comparing?", "mountain"),
]


def is_parable_day(day_ordinal):
    """About 1 day in 4, from 6 Dec (a day that is never a story day)."""
    return day_ordinal >= PARABLE_START.toordinal() and day_ordinal % 4 == 2


def parable_script(day_ordinal=None, n=None):
    from . import growth
    day = day_ordinal or dt.date.today().toordinal()
    n = max(1, (day - PARABLE_START.toordinal()) // 4 + 1) if n is None else n + 1
    hook, beats, (pay_h, pay_v), question, query = PARABLES[(n - 1) % len(PARABLES)]
    label = "LIFE LESSON"
    segs = [{"kind": "hook", "voice": hook, "headline": hook.upper(),
             "sub": f"LIFE LESSON #{n}", "label": label}]
    tags = ["THE STORY", "THEN...", "UNTIL..."]
    for i, (h, v) in enumerate(beats):
        segs.append({"kind": "story", "n": i + 1, "total": len(beats) + 1, "tag": tags[i],
                     "source": "", "label": label, "headline": h, "voice": v})
    segs.append({"kind": "payoff", "label": label, "tag": "THE LESSON", "headline": pay_h.upper(),
                 "voice": pay_v})
    segs.append({"kind": "outro", "label": label, "headline": question.upper(),
                 "voice": question + " Tell me in the comments, and follow for more life lessons."})
    caption = growth.caption(TOPIC, hook, question + " Comment below.", pay_v)
    caption += " " + PARABLE_MARKER
    return {"segments": segs, "caption": caption, "title": "parable", "footage": query}


PARABLE_MARKER = "#lifelessons"
PARABLE_START = dt.date(2026, 12, 6)
