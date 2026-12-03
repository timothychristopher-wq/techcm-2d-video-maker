"""Auto-director: script + voiceover -> one 1920x1080 long video and several 1080x1920 reels.

    python3 studio/director.py JOB_DIR OUT_DIR [--only long|reel1] [--stills]
JOB_DIR holds job.json, script.txt and the voiceover (job.json "voice" names it).
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "engine" / "scripts"))

from techcm import *  # noqa: E402,F401,F403
from techcm import core as C  # noqa: E402
from techcm.film import Film, ffmpeg  # noqa: E402
from sync import align  # noqa: E402
from techcm.timing import duration  # noqa: E402

import planner  # noqa: E402
from styles import STYLES, Layout  # noqa: E402

RW, RH = 1080, 1920
BAND = 270                                  # top of the picture area in a reel
SCALE = 1.25                                # the 1920x1080 frame is shown at 1.25x ...
CROP_X = (1920 - RW / SCALE) / 2            # ... cropped to the central 864 px
TAIL = 1.4


# ---------------------------------------------------------------- reel composition
class ReelFilm(Film):
    """Same scenes and finish as the long video, composed into a vertical frame with a hook title and captions."""
    hook = ""
    part = ""
    captions = ()
    accent = "#F5C242"

    def frame(self, fi):
        T = fi / self.fps
        wide = super().frame(fi)
        surf, ctx = C.layer(RW, RH, alpha=False)
        small = C.halve(wide, 5)                                          # cheap heavy blur for the bands
        k = RH / small.get_height()
        C.paint(ctx, small, (RW - small.get_width() * k) / 2, 0, 1, k)
        C.src(ctx, "#07060C", .68); ctx.rectangle(0, 0, RW, RH); ctx.fill()
        ctx.save(); ctx.rectangle(0, BAND, RW, 1080 * SCALE); ctx.clip()
        C.paint(ctx, wide, -CROP_X * SCALE, BAND, 1, SCALE); ctx.restore()
        ctx.rectangle(0, BAND - 6, RW, 6); C.fill(ctx, self.accent)
        ctx.rectangle(0, BAND + 1080 * SCALE, RW, 6); C.fill(ctx, self.accent)
        size = 76
        lines = C.wrap(ctx, self.hook.upper(), RW - 100, "display", size)
        while len(lines) > 2 and size > 46:
            size -= 6; lines = C.wrap(ctx, self.hook.upper(), RW - 100, "display", size)
        lines = lines[:2]
        y = 152 - (len(lines) - 1) * size * .6 + size * .3
        for i, l in enumerate(lines):
            C.text(ctx, l, RW / 2, y + i * size * 1.2, size, "#FFFFFF", "display", align="center", max_w=RW - 80)
        if self.part:
            C.text(ctx, self.part, RW / 2, 1708, 40, self.accent, "cond", True, align="center", track=.14)
        for t0, t1, words_ in self.captions:
            if t0 <= T < t1:
                self._caption(ctx, words_, T - t0); break
        return surf

    def _caption(self, ctx, s, d):
        size = C.fit(ctx, s, RW - 130, "display", 80)
        w = C.text_w(ctx, s, "display", size)
        k = .9 + .1 * C.back_out(C.seg(d, 0, .14))
        ctx.save(); ctx.translate(RW / 2, 1540); ctx.scale(k, k)
        C.rrect(ctx, -w / 2 - 30, -size * 1.02, w + 60, size * 1.38, 18); C.fill(ctx, "#000000", .66)
        C.text(ctx, s, 0, 0, size, "#FFFFFF", "display", align="center", shadow=("#000000", 0, 4, .8))
        ctx.restore()

    def _render_range(self, a, b, path):
        tmp = str(path) + ".tmp.mp4"
        p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{RW}x{RH}",
                              "-r", str(self.fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(self.crf),
                              "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-g", str(self.fps), tmp], stdin=subprocess.PIPE)
        for fi in range(a, b):
            p.stdin.write(bytes(self.frame(fi).get_data()))
        p.stdin.close()
        if p.wait() == 0:
            Path(tmp).replace(path)

    def _sheet(self, surfs, path, cols=3):
        cols = min(4, len(surfs)); rows = (len(surfs) + cols - 1) // cols; tw, th = 360, 640
        S, c = C.layer(tw * cols, th * rows, alpha=False)
        for i, (_, s) in enumerate(surfs):
            C.paint(c, s, (i % cols) * tw, (i // cols) * th, 1, tw / RW)
        S.write_to_png(str(path))


# ---------------------------------------------------------------- timeline
def make_shots(sents, total, ai):
    """Group sentences into shots of roughly 4-9 s that cover the whole timeline with no gaps."""
    groups, cur = [], []
    for s in sents:
        cur.append(s)
        if s["end"] - cur[0]["start"] >= 4.0:
            groups.append(cur); cur = []
    if cur:
        if groups and cur[-1]["end"] - cur[0]["start"] < 2.0: groups[-1] += cur
        else: groups.append(cur)
    marks = []
    for gi, g in enumerate(groups):
        a = 0.0 if gi == 0 else max(0.0, g[0]["start"] - .12)
        b = total if gi == len(groups) - 1 else max(0.0, groups[gi + 1][0]["start"] - .12)
        beat = planner.beat_for(g, ai)
        n = max(1, int((b - a) // 8.0) + (1 if (b - a) % 8.0 > 3.0 and b - a > 8.0 else 0))     # long lines get a second framing
        for k in range(n):
            marks.append((a + (b - a) * k / n, beat, k))
    shots = []
    for i, (t0, beat, k) in enumerate(marks):
        t1 = marks[i + 1][0] if i + 1 < len(marks) else total
        if t1 - t0 < .4: continue
        shots.append(dict(t0=round(t0, 3), t1=round(t1, 3), beat=beat, n=k))
    for i, s in enumerate(shots):
        s["index"] = i
        if i: shots[i - 1]["t1"] = s["t0"]
    shots[0]["t0"] = 0.0; shots[-1]["t1"] = total
    return shots


def speech_end(s):
    return s["end"] - min(max(0.0, s.get("pause_after", 0) - .1), (s["end"] - s["start"]) * .5)


def captions_for(sents, max_words=4):
    out = []
    for s in sents:
        w = s["text"].split()
        n = max(1, (len(w) + max_words - 1) // max_words)
        chunks = [" ".join(w[round(i * len(w) / n):round((i + 1) * len(w) / n)]) for i in range(n)]
        tot = sum(len(c) + 2 for c in chunks)
        t, span = s["start"], max(.3, speech_end(s) - s["start"])
        for c in chunks:
            d = span * (len(c) + 2) / tot
            out.append((t, t + d, c.strip(" ,;:—-").upper()))
            t += d
    return out


def pick_reels(sents, count, ai_reels, max_len=59.0, aim=28.0):
    """Choose sentence ranges for the reels. AI suggestions are used when their length is sensible."""
    def length(a, b): return speech_end(sents[b]) - sents[a]["start"]
    if length(0, len(sents) - 1) <= max_len:
        hook = ""
        for r in ai_reels or []:
            if isinstance(r, dict) and r.get("hook"): hook = str(r["hook"]); break
        return [(0, len(sents) - 1, hook)]
    chosen = []
    for r in ai_reels or []:
        try:
            a, b = int(r["from"]), int(r["to"])
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= a <= b < len(sents) and 10 <= length(a, b) <= max_len and all(b < x or a > y for x, y, _ in chosen):
            chosen.append((a, b, str(r.get("hook") or "")))
    if chosen:
        return sorted(chosen[:count])
    segs, a = [], 0
    for i in range(len(sents)):
        nxt = i + 1 < len(sents) and length(a, i + 1) > max_len
        if length(a, i) >= aim or nxt or i == len(sents) - 1:
            segs.append((a, i)); a = i + 1
    if len(segs) > 1 and length(*segs[-1]) < 12:
        x, y = segs.pop()
        if length(segs[-1][0], y) <= max_len: segs[-1] = (segs[-1][0], y)
    if len(segs) > count:                                     # always keep the opening, spread the rest
        if count == 1: segs = segs[:1]
        else: segs = [segs[round(k * (len(segs) - 1) / (count - 1))] for k in range(count)]
    return [(x, y, "") for x, y in segs]


def cut_audio(voice, a, b, out):
    d = b - a
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", str(voice),
                    "-af", f"afade=t=in:d=0.04,afade=t=out:st={max(0, d - .15):.3f}:d=0.15", str(out)], check=True)


# ---------------------------------------------------------------- build + render
def build(job, sents, voice, total, workdir, reel=None, ai=None):
    style = STYLES[job["style"]]
    workdir.mkdir(parents=True, exist_ok=True)
    cls = ReelFilm if reel else Film
    film = cls(dur=total, finish=style["finish"], workdir=workdir, fade_in=.2 if reel else .5, fade_out=.5)
    L = Layout(bool(reel))
    shots = make_shots(sents, total, ai or {})
    style["build"](film, shots, L, job.get("title", ""))
    film.voice(str(voice))
    if job.get("music", True):
        film.bed(style["music"], 0, total, .28)
    if reel:
        film.hook, film.part = reel["hook"], reel["part"]
        film.captions = captions_for(sents) if job.get("captions", True) else []
        film.accent = dict(stickman="#E8735A", documentary="#D0312D", empire="#C9962B", water="#F5C242")[job["style"]]
    return film, shots


def probe(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    j = json.loads(o)
    return j["streams"][0]["width"], j["streams"][0]["height"], float(j["format"]["duration"])


def finish(film, workdir, out, jobs=0):
    film.render("silent.mp4", jobs=jobs, crf=22)
    film.audio()
    film.mux(out="final.mp4")
    shutil.copy(workdir / "final.mp4", out)
    w, h, d = probe(out)
    return dict(name=out.name, width=w, height=h, seconds=round(d, 2), mb=round(out.stat().st_size / 1e6, 1))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "video"


def run(job_dir, out_dir, only=None, stills=False):
    job_dir, out_dir = Path(job_dir).resolve(), Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    job = json.loads((job_dir / "job.json").read_text(encoding="utf-8"))
    if job.get("style") not in STYLES:
        raise SystemExit(f"style must be one of {list(STYLES)}")
    voice = job_dir / Path(job["voice"]).name
    script = (job_dir / "script.txt").read_text(encoding="utf-8-sig")
    secs = duration(voice)
    max_secs = float(job.get("max_seconds", 900))
    if secs > max_secs:
        raise SystemExit(f"voiceover is {secs:.0f}s; the limit is {max_secs:.0f}s")
    timing = align(script, voice)
    sents = timing["sentences"]
    if not sents:
        raise SystemExit("the script has no sentences")
    nwords = len(script.split()); wps = nwords / max(secs, 1)
    warnings = []
    if not 1.2 <= wps <= 4.5:
        warnings.append(f"script ({nwords} words) and voiceover ({secs:.0f}s) do not look like they match; check you uploaded the right pair")
    (out_dir / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=1), encoding="utf-8")
    plan = job.get("plan") or {}
    ai = planner.ai_index(plan)
    outputs = job.get("outputs", "both")
    name = slug(job.get("title", "video"))
    made = []

    if outputs in ("both", "long") and only in (None, "long"):
        total = round(secs + TAIL, 3)
        work = out_dir / "work" / "long"
        film, shots = build(job, sents, voice, total, work, ai=ai)
        if stills:
            film.stills([s["t0"] + min(2.2, (s["t1"] - s["t0"]) * .7) for s in shots], sheet=f"../../long_sheet.png", cols=4)
        else:
            made.append(finish(film, work, out_dir / f"{name}-long-1920x1080.mp4"))

    if outputs in ("both", "reels"):
        count_ = max(1, min(int(job.get("reels", 3)), 6))
        ranges = pick_reels(sents, count_, plan["reels"] if isinstance(plan, dict) and isinstance(plan.get("reels"), list) else None)
        for r, (a, b, hook) in enumerate(ranges, 1):
            if only not in (None, f"reel{r}"): continue
            work = out_dir / "work" / f"reel{r}"; work.mkdir(parents=True, exist_ok=True)
            t0 = max(0.0, sents[a]["start"] - .15) if a else 0.0
            t1 = min(secs, speech_end(sents[b]) + .25) if b < len(sents) - 1 else secs
            clip = work / "voice.wav"; cut_audio(voice, t0, t1, clip)
            sub = [dict(s, i=s["i"], start=max(0.0, round(s["start"] - t0, 3)), end=round(min(s["end"], t1) - t0, 3)) for s in sents[a:b + 1]]
            total = round(t1 - t0 + .8, 3)
            info = dict(hook=hook or job.get("title", ""), part=f"PART {r} OF {len(ranges)}" if len(ranges) > 1 else "")
            film, shots = build(job, sub, clip, total, work, reel=info, ai=ai)
            if stills:
                film.stills([s["t0"] + min(2.2, (s["t1"] - s["t0"]) * .7) for s in shots], sheet=f"../../reel{r}_sheet.png")
            else:
                made.append(finish(film, work, out_dir / f"{name}-reel{r}-1080x1920.mp4"))
            if t1 - t0 > 90:
                warnings.append(f"reel {r} is {t1 - t0:.0f}s because one sentence is very long; add full stops to the script")

    result = dict(ok=True, style=job["style"], voice_seconds=round(secs, 2), sentences=len(sents), ai_plan=bool(ai), videos=made, warnings=warnings)
    (out_dir / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    only = a[a.index("--only") + 1] if "--only" in a else None
    print(json.dumps(run(a[0], a[1], only, "--stills" in a), indent=1))
