# The Scroll Club: how your auto-video robot works

Your robot lives in a **private GitHub project**:
https://github.com/thescrollclubofficial-dev/scroll-club

It makes **3 Reels a day** (times are US Central):

| Time  | Slot    | Topic |
|-------|---------|-------|
| 8 AM  | morning | The Scroll Club Briefing: 3 world news stories in 30s (BBC, NPR, The Guardian) |
| 12 PM | midday  | Rotates daily: surprising facts / AI & tech tips / money & life hacks / motivation |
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
