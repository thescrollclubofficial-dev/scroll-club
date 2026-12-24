"""AI-animated moral-story Reels (strategy 37, user 16 Dec: "should look real ai").

Pipeline (all through one OpenRouter key, secret OPENROUTER_API_KEY):
  1. Claude writes the story: a character sheet + 6-7 shots (voice line + what we see).
  2. An image model draws the main character once, then one 9:16 keyframe per shot,
     always using that character image as a reference so the hero looks the same.
  3. A video model animates each keyframe into a 4-8 s clip (image-to-video).
  4. Here we add our own voice (Kokoro), word-by-word captions, a soft music bed and a
     drum on each cut. A shot whose clip fails gets a slow zoom on its keyframe instead.
Cost (list prices, Dec 2026): ~7 images x ~$0.04 + ~32 s of 720p video x ~$0.03 = ~$1 a Reel.
Models: env AI_IMAGE_MODEL / AI_VIDEO_MODEL. Each call's cost is printed from usage.cost.
"""
import base64
import json
import os
import subprocess
import tempfile
import time

import numpy as np
import requests
from PIL import Image

from . import cartoon

API = os.environ.get("OPENROUTER_API_ORIGIN", "https://openrouter.ai")
IMAGE_MODEL = os.environ.get("AI_IMAGE_MODEL", "") or "google/gemini-nano-banana-3"
VIDEO_MODEL = os.environ.get("AI_VIDEO_MODEL", "") or "google/veo-3.1-lite"
W, H, FPS = 1080, 1920, 24
STYLE = ("High-end 3D animated feature film still, soft cinematic lighting, warm colours, "
         "expressive friendly characters with big eyes, detailed textures, shallow depth of field")
FRAME = "Vertical 9:16 frame, family friendly. No text, no letters, no logos, no watermark."
SPENT = []  # USD per call, printed at the end

STORY_PROMPT = """You write 30-second AI-generated videos for a family-friendly faceless page.
Today's format: {fmt} - {look}
Why this format is going viral: {why}
Video idea: {story}
Shot structure: {structure}
First spoken line (hook): {hook}

Tell it as {shots} shots. Every shot must look different: vary the framing (extreme close-up
of an eye or a detail, wide establishing shot, low angle, over-the-shoulder), the place, the time
of day and the action; show flashbacks (the hero younger/smaller) and other characters when the
story has them. Never two shots with the hero just standing in the same pose.
Shot 1 is the most eye-catching, impossible-looking image of the whole video (it decides if
people stop scrolling), and its line is the hook. Then keep a reason to watch to the end (a
question, a build-up, a twist or a reveal saved for the last shots). For a story: what the hero
wants, what goes wrong, the twist, the lesson. Short spoken lines a narrator
reads (5-12 words each, about {words} words in total). The last shot asks one question
people can answer in the comments, and its picture echoes shot 1 (same place or framing) so
the video loops smoothly into a rewatch. Never use a real person or a character from an existing
film or show.

Return ONLY JSON ("moral" = the lesson for a story, or the one mind-blowing takeaway otherwise):
{{"title": "under 8 words", "moral": "under 12 words",
  "search": "the 2-5 word phrase people would type into Instagram/YouTube search to find a video like this",
  "question": "the comment question from the last shot",
  "hero": "one sentence: what the main character or main subject looks like (species, colours, clothes) so an artist draws it the same every time",
  "world": "one sentence: the setting, time of day, colour mood",
  "shots": [{{"say": "narrator line", "see": "what the camera shows: framing (close-up/wide), who does what, background",
             "move": "the motion in this shot, e.g. slow push in as the elephant tugs the rope"}}]}}"""


QUIET_NOTE = """

IMPORTANT for this video: there is NO narrator and no voice. "say" is the ON-SCREEN TEXT for that
shot: max 5 words, and "" for most shots. Shot 1's text is the hook, the last shot's text is the
comment question. Every shot is ONE continuous satisfying action (a slice, a pour, a build step,
tiny people at work) and its "move" also names the sound it makes (e.g. "crisp glassy crunch as
the knife slides through the crystal kiwi"). The last shot ends where shot 1 began so it loops."""


def _key():
    return os.environ.get("OPENROUTER_API_KEY", "").strip()


def _h():
    return {"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"}


def _cost(j, what):
    c = ((j or {}).get("usage") or {}).get("cost")
    if c is not None:
        SPENT.append(float(c))
        print(f"[ai] {what}: ${float(c):.3f}")


# ---------------------------------------------------------------- 1. story
def story(b, shots=7, secs=32):
    from . import writer
    if isinstance(b, str):
        b = {"format": "Animal moral story", "look": "a short animated fable", "idea": b}
    data = writer._claude(STORY_PROMPT.format(
        fmt=b.get("format", ""), look=b.get("look") or "", why=b.get("why") or "",
        story=b.get("idea", ""), structure=b.get("structure") or "your choice",
        hook=b.get("hook") or "write one, max 9 words", shots=shots, words=int(secs * 2.4))
        + (QUIET_NOTE if b.get("quiet") else ""))
    if not data or len(data.get("shots") or []) < 4:
        raise RuntimeError("Claude didn't write a usable story")
    return data


# ---------------------------------------------------------------- 2. images
def image(prompt, refs=(), aspect="9:16"):
    """One generated image as PIL (aspect 9:16). refs: PNG bytes used as references."""
    body = {"model": IMAGE_MODEL, "prompt": prompt, "aspect_ratio": aspect,
            "response_format": "b64_json"}
    if refs:
        body["input_references"] = [{"type": "image_url", "image_url": {
            "url": "data:image/png;base64," + base64.b64encode(r).decode()}} for r in refs]
    for attempt in range(3):
        r = requests.post(f"{API}/api/v1/images", headers=_h(), json=body, timeout=180)
        if r.status_code < 300:
            j = r.json()
            _cost(j, "image")
            d = j["data"][0]
            raw = base64.b64decode(d["b64_json"]) if d.get("b64_json") else \
                requests.get(d["url"], timeout=60).content
            from io import BytesIO
            return Image.open(BytesIO(raw)).convert("RGB")
        print(f"[ai] image failed {r.status_code}: {r.text[:200]}")
        time.sleep(5 * (attempt + 1))
    raise RuntimeError("image generation failed")


def _fit(img):
    """Cover-crop any image to 1080x1920."""
    s = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * s + 0.5), int(img.height * s + 0.5)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


def _png(img):
    from io import BytesIO
    b = BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


# ---------------------------------------------------------------- 3. video
def submit(prompt, first_frame, duration, audio=False):
    body = {"model": VIDEO_MODEL, "prompt": prompt, "duration": duration, "resolution": "720p",
            "aspect_ratio": "9:16", "generate_audio": bool(audio),
            "frame_images": [{"type": "image_url", "frame_type": "first_frame", "image_url": {
                "url": "data:image/png;base64," + base64.b64encode(first_frame).decode()}}]}
    r = requests.post(f"{API}/api/v1/videos", headers=_h(), json=body, timeout=120)
    if r.status_code >= 300:
        raise RuntimeError(f"video submit {r.status_code}: {r.text[:300]}")
    j = r.json()
    return j.get("polling_url") or f"/api/v1/videos/{j['id']}"


def fetch(polling_url, out_path, wait=900):
    """Poll a video job until done and save the MP4. Returns the path or None."""
    url = polling_url if polling_url.startswith("http") else API + polling_url
    end = time.time() + wait
    while time.time() < end:
        r = requests.get(url, headers=_h(), timeout=60)
        j = r.json() if r.status_code < 300 else {}
        st = j.get("status")
        if st == "completed":
            _cost(j, "video clip")
            src = (j.get("unsigned_urls") or j.get("urls") or [None])[0]
            if not src:
                return None
            v = requests.get(src if src.startswith("http") else API + src, headers=_h(), timeout=300)
            if v.status_code >= 300:
                print(f"[ai] download failed {v.status_code}")
                return None
            with open(out_path, "wb") as f:
                f.write(v.content)
            return out_path
        if st in ("failed", "cancelled", "expired"):
            print(f"[ai] video job {st}: {json.dumps(j)[:300]}")
            return None
        time.sleep(15)
    print("[ai] video job timed out")
    return None


def _frames_from_clip(clip, n):
    """n frames (1080x1920) spread across the clip, slowed down if the line is longer."""
    tmp = tempfile.mkdtemp(prefix="clip-")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", clip], capture_output=True, text=True).stdout or 0)
    fps = n / max(0.5, dur) if dur else FPS
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip, "-vf",
                    f"fps={fps:.4f},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                    os.path.join(tmp, "c%05d.png")], check=True)
    files = sorted(os.listdir(tmp))
    if not files:
        return None
    return [os.path.join(tmp, files[min(len(files) - 1, int(i * len(files) / n))]) for i in range(n)]


def _zoom(img, k):
    """Fallback motion: a slow push-in on the still keyframe."""
    z = 1.0 + 0.12 * k
    w, h = int(W / z), int(H / z)
    x, y = (W - w) // 2, int((H - h) * 0.45)
    return img.crop((x, y, x + w, y + h)).resize((W, H), Image.LANCZOS)


QUIET_SECS = 4.0  # satisfying niche: every shot is one 4 s clip


def _clip_audio(clip, n):
    """The clip's own sound track as n mono samples at cartoon.SR (silence if it has none)."""
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vn", "-ac", "1", "-ar",
                              str(cartoon.SR), "-f", "f32le", "-"], capture_output=True).stdout
        a = np.frombuffer(raw, np.float32)
    except Exception:
        a = np.zeros(0, np.float32)
    out = np.zeros(n, np.float32)
    out[:min(n, len(a))] = a[:n]
    return out


# ---------------------------------------------------------------- 4. assemble
def make(idea, out_path, shots=7):
    """The whole Reel. idea = a brief dict (aitrends.brief) or a plain story idea.
    Returns (video_path, story_dict, contact_sheet_path) or None."""
    if not _key():
        print("::warning::No OPENROUTER_API_KEY: no AI story Reel.")
        return None
    quiet = isinstance(idea, dict) and bool(idea.get("quiet"))  # satisfying niche: no narrator
    look = (idea.get("style") if isinstance(idea, dict) else "") or STYLE
    style = f"{look.rstrip('. ')}. {FRAME}"
    st = story(idea, shots=shots)
    if isinstance(idea, dict):
        st["format"], st["hashtags"] = idea.get("format"), idea.get("hashtags") or ""
    print(f"[ai] story: {st['title']} ({len(st['shots'])} shots)")
    hero = image(f"Reference design of the main character or subject: {st['hero']}. Whole "
                 f"subject in view, plain soft "
                 f"background. {style}")
    ref = _png(hero)
    keys, jobs = [], []
    for i, sh in enumerate(st["shots"]):
        try:
            img = _fit(image(f"{sh['see']}. Setting: {st['world']}. The hero ({st['hero']}) looks "
                             f"exactly like the reference image. {style}", refs=[ref]))
        except Exception as e:
            print(f"[ai] keyframe {i + 1} failed ({e}); reusing the last one")
            img = keys[-1] if keys else _fit(hero)
        keys.append(img)
    # voice first: each clip is asked for the length of its line
    # quiet: every shot is a 4 s clip with its own sound (filled in from the clip below)
    voices = [np.zeros(int(QUIET_SECS * cartoon.SR), np.float32) if quiet else
              cartoon._speak(sh["say"]) for sh in st["shots"]]
    for i, (sh, img) in enumerate(zip(st["shots"], keys)):
        secs = len(voices[i]) / cartoon.SR
        dur = 4 if secs <= 4.2 else 6 if secs <= 6.2 else 8
        how = ("Slow smooth satisfying motion, crisp realistic sound effects, no music, no voice"
               if quiet else "Smooth cinematic motion, dynamic camera move, consistent characters")
        try:
            jobs.append(submit(f"{sh.get('move') or sh['see']}. {look.rstrip('. ')}. {how}, "
                               f"no text.",
                               _png(img.resize((720, 1280))), dur, audio=quiet))
        except Exception as e:
            print(f"[ai] clip {i + 1} not started ({e}); it gets a slow zoom")
            jobs.append(None)
    tmp = tempfile.mkdtemp(prefix="aistory-")
    clips = [fetch(j, os.path.join(tmp, f"clip{i}.mp4")) if j else None for i, j in enumerate(jobs)]
    done = sum(1 for c in clips if c)
    print(f"[ai] {done}/{len(clips)} clips animated")
    if done * 2 < len(clips):  # mostly still images looks cheap: don't post it (owner wants quality)
        raise RuntimeError(f"only {done}/{len(clips)} clips animated (OpenRouter credits or errors)")

    mix_parts, n = [], 0
    hit = cartoon.drum()
    total = sum(len(v) for v in voices)
    mix = np.zeros(total + cartoon.SR, np.float32)
    pos = 0
    from .voice import word_timings
    for sh, v, img, clip in zip(st["shots"], voices, keys, clips):
        if quiet:  # the clip's own sound (ASMR crunch, hammer taps...) instead of a narrator
            v = _clip_audio(clip, len(v)) if clip else v
        mix[pos:pos + len(v)] += v
        if not quiet:
            mix[pos:pos + len(hit)] += hit
        dur = len(v) / cartoon.SR
        frames = max(1, int(round(dur * FPS)))
        words = word_timings(sh["say"], dur) if sh.get("say") else []
        groups = cartoon._chunks([w for w, _, _ in words])
        starts, i = [], 0
        for g in groups:
            starts.append(words[i][1])
            i += len(g)
        src = _frames_from_clip(clip, frames) if clip else None
        for f in range(frames):
            t = f / FPS
            fr = Image.open(src[f]).convert("RGB") if src else _zoom(img, f / max(1, frames - 1))
            if quiet:  # short on-screen text, all of it shown for the whole shot
                fr = cartoon._caption(fr, sh["say"].split()[:6] if sh.get("say") else [], None)
            else:
                gi = max([j for j, s in enumerate(starts) if s <= t] or [0])
                spoken = [j for j, (_, s, _) in enumerate(words) if s <= t]
                hot = (spoken[-1] - sum(len(g) for g in groups[:gi])) if spoken else 0
                fr = cartoon._caption(fr, groups[gi] if groups else [], hot)
            fr.save(os.path.join(tmp, f"f{n:05d}.png"))
            n += 1
        pos += len(v)
    env = np.convolve(np.abs(mix), np.ones(2400) / 2400, mode="same")
    bed = cartoon.music(len(mix)) * (0.35 if quiet else 1.0)  # quiet: the clip sounds lead
    mix = mix + bed * (1 - 0.55 * np.clip(env / (env.max() or 1) * 4, 0, 1))
    mix = np.tanh(mix / (float(np.max(np.abs(mix))) or 1) * 1.3).astype(np.float32) * 0.92
    import soundfile as sf
    wav = os.path.join(tmp, "audio.wav")
    sf.write(wav, mix[:pos + cartoon.SR // 2], cartoon.SR)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", os.path.join(tmp, "f%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-r", str(FPS), "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", out_path], check=True)
    sheet = out_path[:-4] + "-shots.jpg"
    tw, th = 216, 384
    cols = 4
    rows = (len(keys) + 1 + cols - 1) // cols
    grid = Image.new("RGB", (cols * tw, rows * th), "white")
    for i, im in enumerate([_fit(hero)] + keys):
        grid.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    grid.save(sheet, quality=90)
    print(f"[ai] {n} frames, {pos / cartoon.SR:.1f}s -> {out_path}; spent ${sum(SPENT):.2f}")
    return out_path, st, sheet


# ---------------------------------------------------------------- one a day
def idea(n=0, fresh=False):
    """Today's story idea: the parables we already wrote (not yet posted as a Reel), then
    public-domain fables Claude picks, never one we posted."""
    from . import history, story as stories
    ps = stories.PARABLES
    for p in ps[n % len(ps):] + ps[:n % len(ps)]:
        if not (cartoon._posted(p[0]) or cartoon._posted(p[2][0])):
            return cartoon._parable_text(p)
    seen = "; ".join((p.get("caption") or "").split("\n")[0][:60] for p in history.posts()[:120])
    return ("Pick a well-known public-domain moral fable or folk tale (Aesop, Panchatantra, Jataka, "
            "Zen or a world folk tale) that is NOT one of these past posts: " + seen +
            ". Retell it in your own words.")


def daily(out_dir, n=0, fresh=False, niche=None):
    """Make today's AI story Reel. Returns (video, caption, contact_sheet) or None.
    niche = one of scroll_club/niches.py's keys (Dec 20-29 plan): research + idea in that niche."""
    import datetime as _dt
    stem = f"{_dt.date.today().isoformat()}-ai{niche or 'story'}"
    out = os.path.join(out_dir, f"{stem}.mp4")
    from . import aitrends
    if niche:
        b = aitrends.niche_brief(niche, n)
    else:
        b = aitrends.brief(n)  # research what AI videos are viral today, pick a format + idea
    if b.get("source") == "fallback" and b.get("format") == "Animal moral story":
        b["idea"] = idea(n, fresh)
    made = make(b, out, shots=6 if b.get("quiet") else 7)
    if not made:
        return None
    video, st, sheet = made
    cap = caption(st)
    with open(out[:-4] + ".json", "w") as f:
        json.dump(st, f, indent=1)
    with open(out[:-4] + "-caption.txt", "w") as f:
        f.write(cap)
    print("\nCAPTION:\n" + cap)
    return video, cap, sheet


def caption(st):
    q = st.get("question") or (st["shots"][-1].get("say") if st.get("shots") else "")
    tags = (st.get("hashtags") or "").split()
    tags = [t if t.startswith("#") else "#" + t for t in tags][:4] or \
        ["#animation", "#3danimation", "#storytime", "#viral"]
    tags.append("#aivideo")
    title = st["title"].strip().rstrip(".")
    kw = (st.get("search") or "").strip().rstrip(".")
    if kw and kw.lower() not in title.lower():
        title = f"{kw[:1].upper() + kw[1:]}: {title}"  # searchable phrase first (lorendhogue step 3)
    lines = [title + " \u2728", (st.get("moral") or "").strip(),
             q.strip(), "A new AI short every day. Follow @thescrollclub.official",
             " ".join(dict.fromkeys(tags))]
    return "\n\n".join(l for l in lines if l)
