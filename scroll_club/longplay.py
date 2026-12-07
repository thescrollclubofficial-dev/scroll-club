"""Long cozy YouTube videos (10 hours): fireplace, snowy mountains, Christmas trees.

How it works
  1. Footage: hand-picked Pixabay videos (by id, highest resolution available), scaled
     to 1920x1080 and joined with slow cross-fades into one seamless visual loop.
  2. Music: hand-picked Pixabay tracks that are NOT "Content ID Registered" (so
     YouTube won't put claims on the video), loudness-matched, cross-faded into a
     seamless ~1-hour playlist, with a quiet real ambience bed (fire crackle / wind).
  3. The visual loop and the music hour are repeated (no re-encode) up to the full
     length, then uploaded to YouTube with title, description, tags and thumbnail.

Change footage, music, titles in SCENES below. Pixabay content needs no credit,
but the description credits every artist anyway.
"""
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import time

import requests
from PIL import Image, ImageDraw, ImageFilter

from .render import font

W, H, FPS = 1920, 1080, 30
SR = 48000
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}

# Filled in by hand after checking each item on pixabay.com (see README, "Cozy 10-hour videos").
# music: (download url, "Title", "Artist")    footage: pixabay video ids
SCENES = json.load(open(os.path.join(os.path.dirname(__file__), "longplay_scenes.json")))


# ---------------------------------------------------------------- helpers
def run(cmd):
    print("[longplay] $", " ".join(str(c) for c in cmd)[:300], flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=width,height,codec_type", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def duration(path):
    return float(probe(path)["format"]["duration"])


MUSIC_DIR = os.environ.get("MUSIC_DIR", "music_lib")


def download(url, path, tries=4):
    if url.startswith("lib:"):  # a YouTube Audio Library track kept in the music-v1 release
        src = os.path.join(MUSIC_DIR, url[4:])
        if not os.path.exists(src):
            raise RuntimeError(f"missing {src} (run the 'Fetch Audio Library music' workflow)")
        shutil.copyfile(src, path)
        return path
    for i in range(tries):
        try:
            with requests.get(url, stream=True, timeout=120, headers=UA) as r:
                r.raise_for_status()
                with open(path, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            return path
        except Exception as e:
            print(f"[longplay] download failed ({e}), retry {i + 1}")
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"could not download {url}")


# ---------------------------------------------------------------- footage
def pixabay_video(vid, folder):
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        raise SystemExit("PIXABAY_API_KEY is missing")
    r = requests.get("https://pixabay.com/api/videos/", params={"key": key, "id": vid}, timeout=30)
    r.raise_for_status()
    hits = r.json().get("hits", [])
    if not hits:
        raise RuntimeError(f"Pixabay video {vid} not found")
    h = hits[0]
    files = [v for v in h["videos"].values() if v.get("url")]
    best = max(files, key=lambda v: v.get("width", 0))
    if best.get("width", 0) < 1920:
        raise RuntimeError(f"only {best.get('width')}px wide, not sharp enough")
    path = os.path.join(folder, f"v{vid}.mp4")
    download(best["url"], path)
    print(f"[longplay] footage {vid}: {best.get('width')}x{best.get('height')} "
          f"{h.get('duration')}s by {h.get('user')}")
    return path, h.get("user", "Pixabay creator"), float(h.get("duration", 0))


def visual_loop(clips, out, clip_seconds, blend, preview=False):
    """Join clips with cross-fades into one seamless loop (end flows back into the start).

    clips: list of (path, duration). Each clip shows for clip_seconds (or its length).
    """
    grade = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
             f"crop={W}:{H},fps={FPS},setsar=1,format=yuv420p")
    segs = []  # (input index, start, length)
    if len(clips) == 1:
        # single shot (fireplace): loop the clip on itself, cross-fade hides the seam
        path, d = clips[0]
        L = min(d, clip_seconds) if clip_seconds else d
        segs = [(0, blend, L - blend), (0, 0, 2 * blend)]
        inputs = [path]
    else:
        inputs = [p for p, _ in clips]
        lens = [min(d, clip_seconds) for _, d in clips]
        segs = [(0, blend, lens[0] - blend)] + [(i, 0, lens[i]) for i in range(1, len(clips))]
        segs.append((0, 0, 2 * blend))
    parts, offset, total = [], 0.0, 0.0
    graph = []
    for n, (i, start, length) in enumerate(segs):
        graph.append(f"[{i}:v]trim={start:.3f}:{start + length:.3f},setpts=PTS-STARTPTS,{grade}[s{n}]")
    cur = "s0"
    total = segs[0][2]
    for n in range(1, len(segs)):
        offset = total - blend
        graph.append(f"[{cur}][s{n}]xfade=transition=fade:duration={blend}:offset={offset:.3f}[x{n}]")
        cur = f"x{n}"
        total = offset + segs[n][2]
    # cut where the final fade ends: that frame == first frame of the loop
    loop_len = total - segs[-1][2] + blend
    # a soft vignette keeps the eye in the middle of the picture
    graph.append(f"[{cur}]trim=0:{loop_len:.3f},setpts=PTS-STARTPTS,"
                 f"vignette=PI/7,format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for p in inputs:
        cmd += ["-i", p]
    cmd += ["-filter_complex", ";".join(graph), "-map", "[v]", "-an",
            "-c:v", "libx264", "-preset", "veryfast" if preview else "slow",
            "-crf", "19", "-maxrate", "8M", "-bufsize", "16M", "-profile:v", "high",
            "-g", str(FPS * 2), "-r", str(FPS), "-pix_fmt", "yuv420p", out]
    run(cmd)
    return out, loop_len


# ---------------------------------------------------------------- music
def prepare_track(src, dst):
    """Decode, resample, loudness-match one track (two-pass loudnorm)."""
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af",
                           "loudnorm=I=-18:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
    af = (f"loudnorm=I=-18:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true,aresample={SR}")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ac", "2", "-ar", SR,
         "-c:a", "pcm_s16le", dst])
    return dst


def playlist(tracks, out_wav, target_seconds, fade, seed):
    """Shuffle tracks into ~target_seconds with cross-fades; tail fades into the head."""
    rnd = random.Random(seed)
    order, total = [], 0.0
    pool = tracks[:]
    while total < target_seconds or not order:
        rnd.shuffle(pool)
        for t in pool:
            if order and order[-1] == t:
                continue
            order.append(t)
            total += duration(t) - fade
            if total >= target_seconds:
                break
    order.append(order[0])  # last cross-fade goes back into the first track
    head_len = duration(order[0])
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for t in order:
        cmd += ["-i", t]
    graph, cur = [], "0:a"
    for n in range(1, len(order)):
        graph.append(f"[{cur}][{n}:a]acrossfade=d={fade}:c1=tri:c2=tri[a{n}]")
        cur = f"a{n}"
    full = out_wav + ".full.wav"
    cmd += ["-filter_complex", ";".join(graph), "-map", f"[{cur}]", "-c:a", "pcm_s16le", full]
    run(cmd)
    # drop the copy of track 1 after its cross-fade, and the start of track 1's first fade,
    # so the end of the file joins its start exactly
    end = duration(full) - head_len + fade
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", full, "-af",
         f"atrim={fade}:{end},asetpts=PTS-STARTPTS", "-c:a", "pcm_s16le", out_wav])
    os.remove(full)
    return out_wav


def ambience_bed(src, seconds, out_wav, level_db):
    """Loop a real ambience recording (fire / wind) under the music, seamless at the ends."""
    run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", src, "-t", seconds + 6,
         "-af", f"aresample={SR},loudnorm=I=-24:TP=-3,aresample={SR},volume={level_db}dB", "-ac", "2",
         "-c:a", "pcm_s16le", out_wav + ".raw.wav"])
    # cross-fade the extra 6 s back over the start, so the bed loops without a seam
    # (read the tail as a second input: an asplit would buffer the whole hour and fail)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", out_wav + ".raw.wav",
         "-ss", seconds, "-i", out_wav + ".raw.wav", "-filter_complex",
         f"[0:a]atrim=0:{seconds},asetpts=PTS-STARTPTS,afade=t=in:d=6:curve=tri[main];"
         f"[1:a]atrim=0:6,asetpts=PTS-STARTPTS,afade=t=out:d=6:curve=tri[tail];"
         f"[main][tail]amix=inputs=2:normalize=0:duration=first[fixed]",
         "-map", "[fixed]", "-c:a", "pcm_s16le", out_wav])
    os.remove(out_wav + ".raw.wav")
    return out_wav


def mix(music_wav, bed_wav, out_m4a):
    inputs = ["-i", music_wav]
    graph = "[0:a]alimiter=limit=0.89[m]"
    if bed_wav:
        inputs += ["-i", bed_wav]
        graph = ("[0:a][1:a]amix=inputs=2:normalize=0:duration=first,"
                 "alimiter=limit=0.89[m]")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", graph, "-map", "[m]",
         "-c:a", "aac", "-b:a", "320k", "-ar", SR, out_m4a])
    return out_m4a


# ---------------------------------------------------------------- thumbnail
def thumbnail(frame_png, scene, out_jpg):
    img = Image.open(frame_png).convert("RGB").resize((1280, 720), Image.LANCZOS)
    shade = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(shade)
    for x in range(img.width):  # dark on the left where the words go
        d.line([(x, 0), (x, img.height)], fill=int(170 * max(0, 1 - x / 820)))
    img = Image.composite(Image.new("RGB", img.size, (8, 8, 14)), img, shade)
    draw = ImageDraw.Draw(img)
    top, big, sub = scene["thumb"]
    draw.text((64, 120), top, font=font("Bold", 46), fill=(255, 214, 10))
    y = 185
    for line in big.split("\n"):
        f = font("Black", 112)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).text((64, y), line, font=f, fill=(0, 0, 0, 200))
        img.paste(glow.filter(ImageFilter.GaussianBlur(12)), (0, 0), glow.filter(ImageFilter.GaussianBlur(12)))
        draw = ImageDraw.Draw(img)
        draw.text((64, y), line, font=f, fill=(255, 255, 255))
        y += 122
    draw.text((64, y + 18), sub, font=font("SemiBold", 40), fill=(235, 235, 240))
    img.save(out_jpg, quality=92)
    return out_jpg


# ---------------------------------------------------------------- build
def _tags(tags, limit=450):
    """YouTube allows 500 characters of tags in total (quotes around tags with spaces count)."""
    out, used = [], 0
    for t in tags:
        cost = len(t) + (2 if " " in t else 0) + 1
        if used + cost > limit:
            break
        out.append(t)
        used += cost
    return out


def build(name, hours, out_dir, preview=False):
    """Returns (video_path, thumb_path, metadata dict)."""
    sc = SCENES[name]
    tmp = tempfile.mkdtemp(prefix=f"lp-{name}-")
    os.makedirs(out_dir, exist_ok=True)

    clips, film_credits = [], []
    for vid in sc["footage"]:
        try:
            p, who, d = pixabay_video(vid, tmp)
        except Exception as e:
            print(f"[longplay] skipping footage {vid}: {e}")
            continue
        d = duration(p)
        if d < 2 * sc.get("blend", 3) + 4:
            print(f"[longplay] skipping footage {vid}: too short ({d:.0f}s)")
            continue
        clips.append((p, d))
        if who not in film_credits:
            film_credits.append(who)
    if not clips:
        raise RuntimeError("no footage downloaded")
    loop_mp4 = os.path.join(tmp, "loop.mp4")
    _, loop_len = visual_loop(clips, loop_mp4, sc.get("clip_seconds", 40), sc.get("blend", 3), preview)
    print(f"[longplay] visual loop {loop_len / 60:.1f} min")

    tracks, music_credits = [], []
    for n, (url, title, artist) in enumerate(sc["music"]):
        raw = os.path.join(tmp, f"m{n}.mp3")
        try:
            download(url, raw)
            tracks.append(prepare_track(raw, os.path.join(tmp, f"m{n}.wav")))
            music_credits.append(f"{title} by {artist}")
        except Exception as e:
            print(f"[longplay] skipping track {title}: {e}")
    if not tracks:
        raise RuntimeError("no music downloaded")
    target = 180 if preview else sc.get("playlist_minutes", 60) * 60
    music = playlist(tracks, os.path.join(tmp, "music.wav"), target, sc.get("fade", 5), seed=len(name))
    bed = None
    if sc.get("ambience"):
        url, level = sc["ambience"]
        raw = download(url, os.path.join(tmp, "amb.mp3"))
        bed = ambience_bed(raw, duration(music), os.path.join(tmp, "bed.wav"), level)
    audio = mix(music, bed, os.path.join(tmp, "audio.m4a"))

    seconds = 120 if preview else int(hours * 3600)
    stem = f"{name}-{'preview' if preview else f'{hours:g}h'}"
    out = os.path.join(out_dir, stem + ".mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", loop_mp4,
         "-stream_loop", "-1", "-i", audio, "-map", "0:v", "-map", "1:a", "-c", "copy",
         "-t", seconds, *(["-movflags", "+faststart"] if preview else []), out])
    shutil.rmtree(os.path.join(tmp), ignore_errors=True) if not preview else None

    frame = os.path.join(out_dir, stem + "-frame.png")
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", sc.get("thumb_at", 8), "-i", out,
         "-frames:v", "1", frame])
    thumb = thumbnail(frame, sc, os.path.join(out_dir, stem + "-thumb.jpg"))

    desc = sc["description"].strip() + "\n\n" + "\n".join([
        sc.get("music_heading", "🎵 Music:"), *[f"• {c}" for c in music_credits], "",
        "🎥 Footage (Pixabay): " + ", ".join(film_credits), "",
        "Made by The Scroll Club. Subscribe for more calm in your feed.",
        "Instagram: @thescrollclub.official", "", " ".join(sc.get("hashtags", []))])
    title = sc["title"] if not preview else "[preview] " + sc["title"]
    meta = {"snippet": {"title": title[:100], "description": desc[:5000],
                        "tags": _tags(sc.get("tags", [])), "categoryId": sc.get("category", "10"),
                        "defaultLanguage": "en"},
            "status": {"privacyStatus": "private" if preview else
                       (os.environ.get("YT_PRIVACY", "private").strip() or "private"),
                       "selfDeclaredMadeForKids": False}}
    with open(os.path.join(out_dir, stem + ".json"), "w") as f:
        json.dump(meta, f, indent=2)
    return out, thumb, meta
