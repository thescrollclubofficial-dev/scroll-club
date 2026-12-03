# The Scroll Club: how your auto-video robot works

Your robot lives in a **private GitHub project**:
https://github.com/thescrollclubofficial-dev/scroll-club

It makes **3 Reels a day** (times are US Central):

| Time  | Slot    | Topic |
|-------|---------|-------|
| 8 AM  | morning | The Scroll Club Briefing: 3 world news stories in 30s (BBC, NPR, The Guardian) |
| 12 PM | midday  | Rotates daily: surprising facts / AI & tech tips / money & life hacks / motivation / aesthetic clips |
| 7 PM  | evening | A different topic from the same rotation |

GitHub's scheduled runs can start 5–30 minutes late. That's normal.

Each video: script (Claude, or a basic template for news) → free AI voice (Kokoro)
→ 1080x1920 video with captions → posted to @thescrollclub.official (only when posting is on).

---

## Run it yourself (any time, from your phone or computer)

1. Open https://github.com/thescrollclubofficial-dev/scroll-club/actions
2. Click **Daily Scroll Club video** on the left.
3. Click the **Run workflow** button (right side).
4. Choose:
   - **slot**: morning (news), midday or evening
   - **topic** (optional): type anything, e.g. `space facts`, to override the slot
   - **Post to Instagram?** tick it to post, leave it empty to only make the video
5. Click the green **Run workflow**. It takes about 2 minutes.
6. To watch the video: click the finished run → scroll to **Artifacts** → download `video-N` (a zip with the .mp4 and caption).

## Turn automatic posting on / off

GitHub project → **Settings → Secrets and variables → Actions → Variables tab**
- Add (or edit) a variable named `AUTO_POST`
- `true` = post automatically 3x a day, `false` = only make the videos

## Your secret settings (already saved in GitHub)

| Name | What it is |
|------|------------|
| `IG_USER_ID` | Your Instagram account ID (17841443984817376) |
| `IG_ACCESS_TOKEN` | Posting key from Meta. This kind never expires. |
| `ANTHROPIC_API_KEY` | *(optional)* Claude key from platform.claude.com. Without it the robot runs in **free mode**: news uses the headlines directly and topic videos use ~60 ready-made scripts in `scroll_club/bank.py` (about a month before they repeat). With it, every script is freshly written. About 1 cent per video. |

To add or replace one: GitHub project → Settings → Secrets and variables → Actions → **New repository secret**.

If the Instagram key ever stops working: developers.facebook.com → My Apps → **Scroll Club Poster**
→ Use cases → Instagram API → **API setup with Unified login** → section 2 → **Generate token**,
then replace `IG_ACCESS_TOKEN` in GitHub.

## Change things

- **Topics / rotation:** edit `ROTATION` in `make_video.py`
- **Topic ideas per niche:** edit `ANGLES` in `scroll_club/writer.py`
- **Free-mode scripts:** add or edit entries in `scroll_club/bank.py`
- **Times:** the `cron` lines in `.github/workflows/daily.yml` (they are in UTC; Central = UTC−6)
- **Voice:** set `SCROLL_CLUB_VOICE` (e.g. `af_heart`, `am_adam`, `bf_emma`)
- **Music:** add royalty-free `.mp3` files to `assets/music/`. Instagram's API can't add Instagram-library songs.

## Run it on your own computer instead (optional)

Needs Python 3.10+ and ffmpeg installed.
```
pip install -r requirements.txt
python make_video.py --slot morning            # make the news video
python make_video.py --slot midday --post      # make the midday video and post it
```
Before running, set the environment variables `IG_USER_ID`, `IG_ACCESS_TOKEN`, `ANTHROPIC_API_KEY`.
Videos are saved in the `output/` folder.

---

## YouTube Shorts (same videos, second platform)

The robot can also upload every video to YouTube as a Short. It is **off** until you add the keys below.
Title = the video's hook + `#Shorts`, description = the Instagram caption.

**Uploads start as Private.** Google keeps videos from unaudited apps private, so each day you open
YouTube Studio → Content → press **Publish** (or set visibility to Public). Once Google audits the app
you can set `YT_PRIVACY=public`.

### One-time setup (about 15 minutes)

1. **Make the channel:** sign in to youtube.com with the Google account you want → profile picture →
   **Create a channel** → name it *The Scroll Club*.
2. **Google Cloud project:** https://console.cloud.google.com → New project → name `scroll-club`.
3. **Turn on the API:** APIs & Services → Library → search **YouTube Data API v3** → Enable.
4. **Sign-in screen:** APIs & Services → OAuth consent screen (Google Auth Platform) → External →
   app name *Scroll Club Poster*, your email → Save. Under **Audience**, press **Publish app**
   (status "In production"). If you leave it in "Testing", the key stops working after 7 days.
5. **Client key:** Clients (Credentials) → Create client → **Desktop app** → copy the
   *Client ID* and *Client secret*.
6. **Get your refresh token** on your own computer (Python 3 only, nothing to install):
   ```
   python youtube_auth.py YOUR_CLIENT_ID YOUR_CLIENT_SECRET
   ```
   Pick the channel's Google account. Google shows "Google hasn't verified this app" → **Advanced**
   → **Go to Scroll Club Poster** → allow. The terminal prints `YT_REFRESH_TOKEN`.
7. **Save in GitHub:** Settings → Secrets and variables → Actions → New repository secret:
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.

### Use it

- **Test once:** Actions → Daily Scroll Club video → Run workflow → tick **Upload to YouTube Shorts?**
- **Every day automatically:** Variables tab → add `YT_POST` = `true` (`false` turns it off).
- **Visibility:** optional variable `YT_PRIVACY` = `private` (default), `unlisted` or `public`.
- **On your computer:** set the three `YT_` variables, then `python make_video.py --slot midday --youtube`.

If a YouTube upload fails, the Instagram post still goes out; the error shows in the run's log.
Daily limit: the free API quota allows about 6 uploads a day (3 is fine).

---

## Comment-keyword DM bot ("comment TOOLS and I'll DM you")

When someone comments a keyword on a post from the last 7 days, the bot sends them a DM
(an Instagram "private reply") and answers under the comment with "Sent! Check your DMs".
Each comment is answered once, and each person gets each offer once.

| Topic | Keyword | What they get by DM |
|-------|---------|---------------------|
| AI & tech tips | TOOLS | 10 free AI tools |
| Money & life hacks | BUDGET | 5-step budget starter |
| Surprising facts | FACTS | 5 bonus facts |
| Motivation | READY | 7-day discipline challenge |

Edit keywords and DM texts in `scroll_club/offers.py`. News has no keyword.

**One switch:** repo variable `AUTO_DM`.
- `true` = the bot checks comments every 30 minutes and sends DMs, **and** topic videos end on
  "Comment TOOLS and I'll DM you…" instead of a question.
- missing or `false` = nothing is sent and videos keep their normal question ending.

**Run it yourself:** Actions → **Comment keyword DMs** → Run workflow → choose
`check` (tests the key, sends nothing), `dry-run` (lists who *would* get a DM) or `send`.
On your computer: `python dm_bot.py --check`, `python dm_bot.py`, `python dm_bot.py --send`.
Who was already answered is saved in `state/dm_log.json`.

**One-time Meta setup before it can send:**
1. developers.facebook.com → My Apps → **Scroll Club Poster** → add the permissions
   `instagram_manage_comments` and `instagram_manage_messages` (plus `pages_messaging` if asked).
2. Generate a new token with those permissions and replace `IG_ACCESS_TOKEN` in GitHub.
3. On the phone, in @thescrollclub.official: Settings → Messages and story replies →
   Message controls → Connected tools → turn on **Allow access to messages**.
4. Test: from your personal account, comment `TOOLS` on a recent Scroll Club post, then run the
   workflow with `send`. While the Meta app is in development mode, DMs only reach accounts that
   have a role on the app (add your personal account as an Instagram tester).
5. To DM everyone, Meta must approve the app (App Review → request Advanced Access for
   `instagram_manage_comments` and `instagram_manage_messages`). Then set `AUTO_DM` = `true`.
6. If Meta says messages must come from the Facebook Page, add a repo variable `DM_SENDER_ID`
   with the Page id.

---

## Carousels (one a day, 4 PM Central)

Workflow **Daily Scroll Club carousel** makes, from one idea:
1. an **8-slide carousel** (cover, 5 ideas, a "save this" checklist, a 5-word question),
2. the checklist as a **single image post**,
3. a **7-second reel** (cover as hook + the first idea).

Topics rotate through the same 4 topics as the Reels (offset so it differs from midday).
Free mode uses `scroll_club/carousel_bank.py` (12 ready-made carousels); with `ANTHROPIC_API_KEY`
Claude writes a fresh one every day. Edit the look in `scroll_club/carousel.py`.

**Two looks, alternating daily:** the dark "classic" design, and a white "tweet screenshot" look
(round yellow-S avatar, name, handle, big plain text: `scroll_club/tweetcard.py`). Pick one with
the **style** box on Run workflow (`auto`, `classic`, `tweet`) or `--style tweet` on your computer.
The caption also carries the full list written out, so people can read and save it.

**Run it yourself:** Actions → **Daily Scroll Club carousel** → Run workflow. Tick
**Post** to publish; leave it empty to only download the images (Artifacts → `carousel-N`).
Automatic daily posting follows the same `AUTO_POST` switch as the Reels.

On your computer: `python make_carousel.py` (images only), `--topic motivation`, `--reel`, `--post`.

**Why there's a second repo:** Instagram only accepts carousel photos from a public web link.
The slides are uploaded to the small **public** repo `scroll-club-media` (images only, no code).
- Variable `MEDIA_REPO` = `thescrollclubofficial-dev/scroll-club-media`
- Secret `MEDIA_TOKEN` = a fine-grained GitHub token, access to **only** that repo,
  permission **Contents: Read and write**. If it expires, make a new one the same way:
  github.com → Settings → Developer settings → Fine-grained tokens → Generate new token.

## Weekly viral outlier research (what's working for other pages)

Every **Monday 7 AM Central** a second robot (**Weekly viral outlier research** in the Actions tab)
reads the last 50 posts of every page in `competitors.txt` and flags the posts that did
**3x or more** that page's normal engagement. It saves a report in the `research/` folder:

- `research/outliers-DATE.md`: the breakout posts (with links), and which traits they share
  (Reel vs carousel, list/number hooks, money figures, questions, "comment WORD" calls to action, day posted).
- `research/latest.json`: the top breakout hooks per topic. When a Claude key is set, the daily
  scripts get these as "copy the pattern, never the words" inspiration.

**Run it now:** Actions → **Weekly viral outlier research** → **Run workflow**.
Type page names in the box to check just those pages (the result shows on the run's summary page),
or leave it blank to check the whole list and save the report.

**Change the pages:** edit `competitors.txt` (one name per line under a topic).
Pages must be public business/creator accounts; any others appear under "Skipped" in the report.

**If the report says "Application does not have permission":** the Instagram key needs read access.
In developers.facebook.com → My Apps → **Scroll Club Poster** → Use cases → Instagram API → **API setup with Unified login**
→ section 2 → **Generate token**, copy it, and replace `IG_ACCESS_TOKEN` in GitHub. (The app already has the
`instagram_manage_insights`, `pages_show_list` and `pages_read_engagement` permissions added; a new key picks them up.)

On your computer: `python find_outliers.py` (or `python find_outliers.py uberfacts garyvee`).

## Aesthetic clips (calm footage + quote)

A 5th topic in the midday/evening Reel rotation (so about 2 days in 5): a seamless
12-second loop of calm stock footage (rain, forest, ocean, city nights, stars…) with
one short quote on screen and a soft rain/waves/wind sound made in code (no voice,
no music copyright). Code: `scroll_club/ambient.py`. The footage credit goes in the caption.

**One-time setup (2 minutes, free):**
1. Get a free Pexels key: https://www.pexels.com/api/ → **Get Started** (sign up or log in,
   fill in the short form: "The Scroll Club", "making Instagram videos"), then copy your key.
2. Open https://github.com/thescrollclubofficial-dev/scroll-club/settings/secrets/actions/new
   - Name: `PEXELS_API_KEY`
   - Secret: paste the key → **Add secret**

Without the key it still works, using a soft glow background instead of real footage.
Optional backup source: a free Pixabay key (https://pixabay.com/api/docs/, shown after
login) saved as `PIXABAY_API_KEY`.

**Make one yourself:** Actions → Daily Scroll Club video → Run workflow → topic
`aesthetic clips`. On your own computer: `python make_ambient.py` (add
`--scene "misty forest"` to choose the footage, `--minutes 10` for a long YouTube version).

**Change it:** edit `SCENES` (search words + sound) and `QUOTES` in `scroll_club/ambient.py`.

---

## Stories (every post is also shared to the Story)

When the repo variable `AUTO_STORY` is `true`, every Reel that posts is also shared to our Story,
and every carousel gets a Story card (the cover slide with "NEW CAROUSEL ON OUR PAGE").
If a Story fails, the post itself still goes out (you'll see a yellow warning in the run).

**Turn it off:** Settings → Secrets and variables → Actions → Variables → `AUTO_STORY` → set to `false`.

---

## Depth / scale reels ("what if you dug straight down?")

Some "surprising facts" days, the Reel is a scrolling scale with a big counter: digging to
the center of the Earth, sinking to the bottom of the ocean, or flying up to the Moon. Each stop
is one real record read by the free voice (`scroll_club/depth.py`, add more in `SCALES`).

**Run it yourself:** Actions → **Daily Scroll Club video** → Run workflow → pillar `depth`.
On your computer: `python make_video.py --pillar depth`.

---

## Weekly performance report (Mondays)

Every Monday around 8 AM Central the robot looks at the last 7 days of posts and writes
`reports/latest.md` (plus a dated copy, `reports/weekly-YYYY-MM-DD.md`):
top posts, then likes, comments, saves, shares, reach and DM keyword comments by topic,
by format (Reel / carousel) and by time slot.

It then nudges the topic mix toward what works (`state/topic_weights.json`):
a topic that beat the weekly average gets picked more often for the midday, evening and
carousel slots, a weak one less often. Limits: between half and twice as often, it only
moves halfway each week, a topic needs at least 2 posts that week to move, the same topic
is never used two days in a row, and news stays every morning.

Score per post = likes + 2 x comments + 3 x saves + 4 x shares + 2 x DM keyword comments.

**Run it yourself:** Actions → **Weekly performance report** → Run workflow
(untick *Also update the topic mix?* for a report only). The report shows on the run's page.
On your computer: `python weekly_report.py` (or `--no-tune`, `--days 14`, `--check`).

**Undo the leaning:** delete `state/topic_weights.json` (back to the plain rotation).

**Saves, shares and reach** need one more Meta permission. Until then the report ranks on
likes, comments and DM keywords. To add it: developers.facebook.com → My Apps →
**Scroll Club Poster** → add `instagram_manage_insights` → generate a new token → replace
`IG_ACCESS_TOKEN` in GitHub. (`python weekly_report.py --check` says whether it works.)

**Claude's Monday summary** reads a copy of the report saved to the public image repo
(`scroll-club-media/reports/latest.md`). To keep the report private, add the repo variable
`REPORT_TO_MEDIA` = `false` (the Monday summary then stops working).
