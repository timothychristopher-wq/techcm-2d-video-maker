"""Scene templates for the four TechCM styles. Everything is composed from the unchanged engine functions.

Each build_*(film, shots, L) adds one film scene per shot, plus sounds. A shot = dict(t0, t1, beat, n).
L = layout: reel=True means only the central 800 px of the 1920 frame is guaranteed to be visible."""
import math

from techcm import *  # noqa: F401,F403
from techcm import board as bd, empire as em, geo, stick as st, water as wt

import planner
from planner import stem_hit


class Layout:
    def __init__(self, reel):
        self.reel = reel; self.cx = 960
        self.x0, self.x1 = (560, 1360) if reel else (120, 1800)
        self.w = self.x1 - self.x0


def pick(seq, n):
    return seq[n % len(seq)]


# ====================================================================== shared drawing
def icon(ctx, name, x, y, s=1.0, t=0.0):
    """Simple flat pictogram centred on (x, y), about 200 px at s=1."""
    ink, gold, red, teal, cream = "#1A1622", "#E0A938", "#E8735A", "#3FA7A0", "#F4F1E8"
    ctx.save(); ctx.translate(x, y); ctx.scale(max(s, .05), max(s, .05))
    def line(pts, c=ink, lw=10):
        poly(ctx, pts, False); stroke(ctx, c, lw)
    if name == "house":
        ctx.rectangle(-66, -10, 132, 96); fs(ctx, cream, ink, 6); poly(ctx, [(-92, -6), (0, -88), (92, -6)]); fs(ctx, red, ink, 6)
        ctx.rectangle(-18, 28, 36, 58); fs(ctx, teal, ink, 5)
    elif name == "money":
        for k in range(3):
            rrect(ctx, -88 + k * 8, 18 - k * 34, 160, 62, 8); fs(ctx, "#7FB069", ink, 6); ell(ctx, -8 + k * 8, 49 - k * 34, 20, 20); fs(ctx, cream, ink, 4)
    elif name == "idea":
        glow(ctx, 0, -20, 150, "#FFE2B0", .5); ell(ctx, 0, -22, 62, 62); fs(ctx, "#FFD66B", ink, 6)
        rrect(ctx, -28, 36, 56, 46, 8); fs(ctx, "#B9B4A6", ink, 5); line([(-26, 52), (26, 52)], ink, 4); line([(-18, -26), (0, 8), (18, -26)], ink, 5)
    elif name == "question":
        ell(ctx, 0, 0, 86, 86); fs(ctx, teal, ink, 6); text(ctx, "?", 0, 46, 130, cream, "display", align="center")
    elif name == "heart":
        k = 1 + .04 * math.sin(t * 5); ctx.scale(k, k)
        blob(ctx, [(0, 80), (-78, 6), (-80, -42), (-40, -66), (0, -34), (40, -66), (80, -42), (78, 6)]); fs(ctx, red, ink, 6)
    elif name == "book":
        for sg in (-1, 1):
            poly(ctx, [(0, -48), (sg * 92, -66), (sg * 92, 52), (0, 70)]); fs(ctx, cream, ink, 6)
            for j in range(3): line([(sg * 18, -24 + j * 28), (sg * 74, -36 + j * 28)], teal, 6)
    elif name == "clock":
        ell(ctx, 0, 0, 82, 82); fs(ctx, cream, ink, 9)
        line([(0, 0), (52 * math.sin(t * 1.4), -52 * math.cos(t * 1.4))], red, 8); line([(0, 0), (32 * math.sin(t * .2 + 2), -32 * math.cos(t * .2 + 2))], ink, 10)
    elif name == "check":
        ell(ctx, 0, 0, 84, 84); fs(ctx, "#7FB069", ink, 6); line([(-40, 4), (-10, 36), (46, -30)], cream, 18)
    elif name == "cross":
        ell(ctx, 0, 0, 84, 84); fs(ctx, red, ink, 6); line([(-34, -34), (34, 34)], cream, 18); line([(34, -34), (-34, 34)], cream, 18)
    elif name == "star":
        pts = [((90 if i % 2 == 0 else 40) * math.sin(i * math.pi / 5), -(90 if i % 2 == 0 else 40) * math.cos(i * math.pi / 5)) for i in range(10)]
        poly(ctx, pts); fs(ctx, gold, ink, 6)
    elif name == "target":
        for r, c in ((88, red), (62, cream), (38, red), (15, cream)): ell(ctx, 0, 0, r, r); fs(ctx, c, ink, 4)
        line([(70, -70), (4, -4)], ink, 9)
    elif name == "key":
        ell(ctx, -46, 0, 40, 40); fs(ctx, gold, ink, 6); ell(ctx, -46, 0, 13, 13); fs(ctx, cream, ink, 4)
        poly(ctx, [(-8, -12), (88, -12), (88, 36), (66, 36), (66, 12), (46, 12), (46, 28), (26, 28), (26, 12), (-8, 12)]); fs(ctx, gold, ink, 6)
    elif name == "phone":
        rrect(ctx, -46, -88, 92, 176, 16); fs(ctx, "#20222B", ink, 6); rrect(ctx, -34, -68, 68, 126, 6); fill(ctx, "#9FE3FF"); ell(ctx, 0, 72, 7, 7); fill(ctx, cream)
    elif name == "chart":
        for i, h in enumerate((50, 92, 140)): ctx.rectangle(-80 + i * 58, 76 - h, 42, h); fs(ctx, (teal, gold, red)[i], ink, 5)
        line([(-86, 4), (-24, -40), (4, -22), (78, -92)], ink, 9); line([(48, -92), (78, -92), (78, -62)], ink, 9)
    elif name == "people":
        for dx, c, k in ((-62, teal, .8), (62, gold, .8), (0, red, 1.0)):
            ell(ctx, dx, -34 * k, 30 * k, 30 * k); fs(ctx, cream, ink, 5)
            poly(ctx, spline_pts([(dx - 44 * k, 72 * k), (dx - 34 * k, 12), (dx, 0), (dx + 34 * k, 12), (dx + 44 * k, 72 * k)], 5)); fs(ctx, c, ink, 5)
    elif name == "lock":
        ctx.new_path(); ctx.arc(0, -22, 42, math.pi, TAU); stroke(ctx, ink, 22); rrect(ctx, -66, -22, 132, 104, 14); fs(ctx, gold, ink, 6); ell(ctx, 0, 20, 14, 14); fill(ctx, ink); line([(0, 24), (0, 54)], ink, 10)
    elif name == "warning":
        poly(ctx, [(0, -84), (92, 72), (-92, 72)]); fs(ctx, gold, ink, 8); line([(0, -34), (0, 22)], ink, 16); ell(ctx, 0, 48, 10, 10); fill(ctx, ink)
    ctx.restore()


def tag(ctx, L, label, t, y=150, bg="#1A1622", fg="#F4F1E8", accent="#E8735A", role="sans"):
    """The short on-screen label, popped in at the top in screen space."""
    if not label or t < .25: return
    ctx.identity_matrix()
    size = fit(ctx, label, L.w - 90, role, 66, True); w = text_w(ctx, label, role, size, True) + 70
    k = max(.05, back_out(seg(t, .25, .65)))
    ctx.save(); ctx.translate(L.cx, y); ctx.scale(k, k)
    rrect(ctx, -w / 2, -58, w, 98, 18); fill(ctx, bg, .86)
    text(ctx, label, 0, 12, size, fg, role, True, align="center")
    brush(ctx, [(-w / 2 + 34, 56), (0, 60), (w / 2 - 34, 54)], accent, 10, ease_out(seg(t, .6, 1.0)), taper=.2)
    ctx.restore()


def intro_title(ctx, L, title, t, accent="#E8735A"):
    """Opening title over the first scene of the long video."""
    al = min(seg(t, .3, .7), 1 - seg(t, 2.6, 3.0))
    if al <= 0: return
    ctx.identity_matrix()
    lines = wrap(ctx, title.upper(), L.w - 200, "display", 96)[:2]
    h = 70 + len(lines) * 112; y0 = 90
    ctx.rectangle(0, y0, W, h); fill(ctx, "#0B0914", .72 * al)
    for i, l in enumerate(lines):
        text(ctx, l, L.cx, y0 + 122 + i * 112 - (1 - al) * 20, 96, "#F4F1E8", "display", align="center", a=al, max_w=L.w - 100)
    brush(ctx, [(L.cx - 260, y0 + h - 12), (L.cx, y0 + h - 8), (L.cx + 260, y0 + h - 14)], accent, 12, seg(t, .6, 1.2), a=al)


def add_scene(film, shot, fn, name, trans, td=.45):
    dur = shot["t1"] - shot["t0"]
    film.scene(shot["t0"], shot["t1"], fn, name=name, trans=trans if shot["index"] else "cut", td=min(td, dur * .4))


# ====================================================================== STICKMAN
GY = 930


def stick_choose(shot, prev):
    b = shot["beat"]; ws = b["words"]; i = shot["index"]
    action = b.get("action")
    if not action:
        if stem_hit(ws, "people team community youth audience crowd members students workshop everyone"): action = "crowd"
        elif stem_hit(ws, "phone call message online whatsapp app"): action = "phone"
        elif stem_hit(ws, "desk laptop computer office study typed typing"): action = "desk"
        elif stem_hit(ws, "walk walked walking journey road travel path arrive"): action = "walk"
        elif stem_hit(ws, "said says told friend talk speak mentor advice conversation offered"): action = "talk"
        elif stem_hit(ws, "work job write apply application"): action = "desk"
        elif b["mood"] == "sad": action = "sad"
        elif b["mood"] == "happy": action = "celebrate"
        elif b["mood"] == "think": action = "think"
        elif b.get("icon"): action = "show"
        else: action = pick(["walk", "talk", "think", "show", "desk"], i)
    if action == prev:                                    # never the same staging twice in a row
        action = pick([a for a in ("show", "talk", "think", "walk", "desk") if a != prev], i)
    if i == 0 and not b.get("action"): action = "walk"
    return action


def build_stickman(film, shots, L, title):
    prev = None; base_set = None
    for shot in shots:
        b = shot["beat"]; i = shot["index"]
        action = stick_choose(shot, prev) if shot["n"] == 0 else prev
        prev = action
        mood = b.get("mood", "neutral")
        setting = b.get("setting") or {"desk": pick(["office", "room"], i // 3), "walk": pick(["street", "park"], i // 4),
                                        "sad": "street", "crowd": "room", "symbol": "void"}.get(action, pick(["street", "room", "park", "office"], i // 3))
        if action == "desk" and setting not in ("room", "office"): setting = "office"
        tod = b.get("time") or ("storm" if mood == "sad" else "day" if mood == "happy" else pick(["dusk", "day", "dawn", "night"], i // 4))
        dur = shot["t1"] - shot["t0"]; flip = i % 2 == 1
        other = b.get("character") or pick(["friend", "woman", "boss", "elder", "friend"], i // 2)
        ico = b.get("icon") or "idea"
        close = shot["n"] % 2 == 1
        overhead = action in ("think", "show", "symbol")
        if L.reel: z0, z1 = (1.04, 1.12) if not close else (1.12, 1.06)
        else: z0, z1 = (1.02, 1.12) if overhead else (1.5, 1.65) if close else pick([(1.12, 1.25), (1.35, 1.22), (1.2, 1.4)], i)
        cy = 560 if overhead else 660
        cam = Cam([(0, 960 - (30 if flip else -30), cy, z0, 0), (dur + .6, 960, cy - 10, z1, 0, "io")], hand=4, seed=i + 1)
        plants = []
        if action == "walk":
            w1 = min(dur * .8, 3.6)
            x_from, x_to = (L.cx + 380, L.cx + 20) if flip else (L.cx - 380, L.cx - 20)
            plants = st.walk(0, .15, w1, x_from, x_to, 7)["plants"]

        def draw(ctx, t, S, action=action, setting=setting, tod=tod, mood=mood, flip=flip, other=other, ico=ico, cam=cam, dur=dur, b=b, i=i, shot=shot):
            T = S.T; dark = tod in ("dusk", "night", "storm"); rim = "#FFD49A" if tod != "night" else "#9FB8FF"
            cam.apply(ctx, t)
            if setting == "street": st.street(ctx, T, tod, cam_x=i * 260)
            elif setting == "park": st.park(ctx, T, "day" if tod in ("day", "dawn") else tod, cam_x=i * 180)
            elif setting == "office": st.office(ctx, T, dark)
            elif setting == "room": st.room(ctx, T, dark)
            else: st.void(ctx, T)
            d = -1 if flip else 1; c = L.cx
            def who(cc, x, char="hero", face=1, s=1.0, **kw):
                return st.person(cc, x, GY, s, T, char, face, rim=rim, **kw)
            if action == "walk":
                w = st.walk(t, .15, min(dur * .8, 3.6), c + (380 if flip else -380), c + (20 if flip else -20), 7)
                who(ctx, w["x"], face=d * -1 if False else (-1 if flip else 1), walk=w if w["moving"] else None, mood=mood)
            elif action == "talk":
                a_talks = int(t / 1.8) % 2 == 0
                who(ctx, c - 200, face=1, mood=mood, talk=a_talks, hands=dict(r="front") if a_talks else None)
                who(ctx, c + 200, other, -1, mood="neutral" if mood in ("sad", "angry") else mood, talk=not a_talks, hands=None if a_talks else dict(r="chest"))
            elif action == "think":
                x = c - 170 * d
                who(ctx, x, face=d, mood="think" if mood == "neutral" else mood, hands=dict(r="chin"), look=(.4, -.6))
                st.bubble(ctx, c + 130 * d, 400, 300, 250, seg(t, .5, 1.3), lambda cc: icon(cc, ico, 150, 125, .95, T), tail=(-120 * d, 70))
            elif action == "show":
                x = c - 220 * d
                who(ctx, x, face=d, mood=mood, hands=dict(r="point") if t > .5 else None, look=(.8, -.3))
                k = back_out(seg(t, .5, 1.1))
                if t > .5:
                    glow(ctx, c + 150 * d, 560, 300, "#FFE2B0", .35)
                    icon(ctx, ico, c + 150 * d, 560 + 8 * math.sin(T * 1.7), 1.55 * k, T)
            elif action == "phone":
                x = c - 40 * d
                who(ctx, x, face=d, mood=mood, hands=dict(r="phone"), hold=st.phone, look=(.2, .7))
            elif action == "desk":
                st.chair(ctx, c - 220, 900)
                st.person(ctx, c - 220, 900, 1.0, T, "hero", 1, mood, dict(r="table"), sit=True, rim=rim)
                st.table(ctx, c + 60, 900, 480, 170); st.laptop(ctx, c + 170, 730, T, flip=True)
                st.cup(ctx, c - 20, 730, T)
            elif action == "celebrate":
                hop = abs(math.sin(T * 5)) * 22
                st.person(ctx, c - 170, GY - hop, 1.0, T, "hero", 1, "laugh", dict(r=(88, -66), l=(-88, -66)), rim=rim)
                who(ctx, c + 180, other, -1, mood="happy", hands=dict(r="wave"))
            elif action == "sad":
                st.bench(ctx, c + 190, GY)
                who(ctx, c - 150 + 14 * t, face=1, mood="sad", lean=14, look=(.2, .8))
                st.rain(ctx, T, .9)
            elif action == "crowd":
                who(ctx, c - 270, face=1, mood="happy" if mood == "neutral" else mood, talk=True, hands=dict(r="point" if int(t / 2) % 2 else "front"))
                for k, (dx, ch) in enumerate(((20, "friend"), (140, "woman"), (265, "kid"))):
                    st.person(ctx, c + dx, GY + (k % 2) * 22, .82, T + k * .7, ch, -1, "happy" if k % 2 == 0 else "think", rim=rim)
            else:                                           # symbol: a road to an open door
                poly(ctx, [(c - 90, 862), (c + 90 + 160 * d, 862), (c + 420, H), (c - 420, H)]); fill(ctx, "#F4F1E8", .08)
                st.door(ctx, c + 150 * d - 90, 870, ease_io(seg(t, .6, 2.4)), h=360, w=180)
                w = st.walk(t, .3, dur * .95, c - 330 * d, c + 20 * d, 8)
                st.person(ctx, w["x"], GY, 1.0, T, "hero", d, mood, walk=w if w["moving"] else None, rim="#FFE2B0")
            tag(ctx, L, b["label"] if not (shot["index"] == 0 and not L.reel) else "", t)
            if shot["index"] == 0 and not L.reel: intro_title(ctx, L, title, t)

        add_scene(film, shot, draw, f"{action}-{i}", pick(["fade", "cut", "whip", "cut", "wipe"], i))
        t0 = shot["t0"]
        for k, p in enumerate(plants): film.cue(t0 + p - .03, "step", surface="concrete" if setting != "park" else "grass", i=k, gain=.7, pitch=.82)
        if i: film.cue(t0 - .05, "whoosh", gain=.28)
        if b["label"] and shot["n"] == 0: film.cue(t0 + .25, "pop", gain=.35)
        if action in ("think", "show"): film.cue(t0 + .55, "blip", gain=.35)
        if action == "desk": film.cue(t0 + .8, "keys", n=10, gain=.35)
        bed = "rain" if action == "sad" else {"street": "street", "room": "room", "office": "room", "park": "wind", "void": "air"}[setting]
        film.bed(bed, t0, shot["t1"], .55)


# ====================================================================== DOCUMENTARY
SLOTS = [(950, 1100), (2450, 950), (3950, 1150), (3950, 2950), (2500, 3150), (1000, 2900)]


def build_documentary(film, shots, L, title):
    chapters = [shots[i:i + len(SLOTS)] for i in range(0, len(shots), len(SLOTS))]
    seen_years = set()
    for ci, chap in enumerate(chapters):
        B = bd.Board(pick(["cork", "dossier", "paper", "cork"], ci), seed=ci + 1)
        keys = []; prev_card = None; t_start = chap[0]["t0"]
        for k, shot in enumerate(chap):
            b = shot["beat"]; i = shot["index"]; x, y = SLOTS[k]; t0 = shot["t0"]; rot = pick([-4, 3, -2, 4, -3], i)
            kind = pick(["doc", "photo", "news", "note", "doc", "photo"], i)
            if b.get("places") and kind != "news": kind = "map"
            excerpt = b["text"]; size = 40 if L.reel else 34
            probe, pc = layer(8, 8)
            def wrapped(width, role, fs_, n):
                ls = wrap(pc, excerpt, width, role, fs_)
                if len(ls) > n: ls = ls[:n]; ls[-1] = ls[-1].rstrip(" ,.;:") + " ..."
                return ls
            label = b["label"] or "EVIDENCE"
            word = None
            if stem_hit(b["words"], "fraud scam secret never lost stolen crime danger truth"):
                word = "TRUTH" if "truth" in b["words"] else "SECRET" if "secret" in b["words"] else "WARNING"
            room_ = 150 if word else 0
            if kind == "doc":
                w = 540 if L.reel else 700; ls = wrapped(w - 90, "type", size, 6 if L.reel else 4)
                card = B.card("doc", x, y, w, rot, t0 + .1, title=label, lines=ls, size=size, h=190 + len(ls) * size * 1.5 + room_)
            elif kind == "news":
                w = 540 if L.reel else 660; ls = wrapped(w - 90, "serif", 32, 4)
                card = B.card("news", x, y, w, rot, t0 + .1, date="THE RECORD", headline=label.title(), lines=ls, size=32, h=480)
            elif kind == "note":
                w = 460; parts = wrap(pc, label.title(), w - 90, "hand", 58)[:3]
                card = B.card("note", x, y, w, rot, t0 + .1, lines=parts, pin="tape", h=140 + len(parts) * 88)
            else:
                w = 520; ico = b.get("icon")
                def art(c, iw, ih, ico=ico, b=b):
                    if b.get("places"):
                        lon, lat, name = b["places"][0]; P = geo.Proj((lon - 12, lat - 9, lon + 12, lat + 9), (0, 0, iw, ih))
                        src(c, "#A9C0C0"); c.paint(); c.save(); geo.land(c, P); fill(c, "#E6D7B4", 1, keep=True); stroke(c, "#3A2A1C", 2.5); c.restore()
                        px, py = P.xy(lon, lat); ell(c, px, py, 12, 12); fill(c, "#D0312D"); text(c, name, px, py - 24, 38, "#1E1A16", "sc", align="center", max_w=iw - 30)
                    elif ico:
                        src(c, "#C9BFA6"); c.paint(); icon(c, ico, iw / 2, ih / 2, 1.5)
                    else:
                        bd.silhouette(c, iw, ih)
                if kind == "map": card = B.card("map", x, y, 620, rot, t0 + .1, draw=art, grade=False)
                else: card = B.card("polaroid", x, y, w, rot, t0 + .1, draw=art, caption=label.title())
            mid = t0 + min(1.5, (shot["t1"] - t0) * .45)
            if card._lines:
                B.underline(card, min(len(card._lines) - 1, 1), mid, .45, kind="hi" if kind == "news" else "line")
                film.cue(mid, "scratch", dur=.45, gain=.5)
            if word:
                spot = (.14, .5 - 90 / card.h) if card.kind == "doc" else (.18, .3) if card.kind in ("news", "note") else (.34, -.43)
                B.stamp(card, word, mid + .6, angle=-12, size=76, u=spot); film.cue(mid + .6, "stamp")
            if prev_card is not None:
                B.string(prev_card, card, t0 + .35, .7); film.cue(t0 + .35, "swish", gain=.45)
            prev_card = card
            zoom = min((L.w - 60) / card.w, 650 / card.h, 1.9)
            tx, ty = x, y - 55 / zoom
            if not keys: keys.append((t0, tx - 260, ty + 120, zoom * .8, rot * -.4))
            else:                                          # hold the last card until the cut point, then glide across
                px, py, pz, pr = keys[-1][1:5]; keys.append((t0, px, py, pz, pr, "io"))
            arrive = t0 + min(.95, (shot["t1"] - t0) * .4)
            keys.append((arrive, tx, ty, zoom, -rot * .45, "io"))
            keys.append((max(arrive + .1, shot["t1"] - .05), tx + 14, ty + 6, zoom * 1.07, -rot * .35, "linear"))
            film.cue(max(0, t0 - .05), "whoosh", gain=.4, dur=.7).cue(t0 + .12, "paper")
        cam = B.cam(keys)
        for k, shot in enumerate(chap):
            b = shot["beat"]; year = b.get("year") if b.get("year") not in seen_years else None
            if year: seen_years.add(year); film.cue(shot["t0"] + .1, "boom", weight=.5)

            def draw(ctx, t, S, B=B, cam=cam, b=b, year=year, shot=shot):
                B.draw(ctx, S.T, cam, dim=.7 * (1 - seg(t, 1.3, 1.7)) if year else 0)
                if year: bd.year_card(ctx, year, t, .05, 1.65)
                if not year or t > 1.75:
                    tag(ctx, L, b["label"] if not (shot["index"] == 0 and not L.reel) else "", t, 140, "#111111", "#F4F1E8", bd.RED, "mono")
                if shot["index"] == 0 and not L.reel: intro_title(ctx, L, title, t, bd.RED)

            add_scene(film, shot, draw, f"board-{shot['index']}", "iris" if k == 0 else "cut", .6)
        film.bed("drone", t_start, chap[-1]["t1"], .55)


# ====================================================================== EMPIRE
CITIES = {
    "lagos": (3.38, 6.52), "abuja": (7.49, 9.06), "kaduna": (7.44, 10.52), "kano": (8.52, 12.0), "zaria": (7.7, 11.07),
    "sokoto": (5.24, 13.06), "ibadan": (3.9, 7.38), "benin city": (5.62, 6.34), "enugu": (7.5, 6.45), "calabar": (8.32, 4.96),
    "maiduguri": (13.15, 11.83), "timbuktu": (-3.0, 16.77), "accra": (-0.19, 5.6), "nairobi": (36.82, -1.29), "cairo": (31.24, 30.04),
    "london": (-0.12, 51.5), "paris": (2.35, 48.86), "rome": (12.5, 41.9), "berlin": (13.4, 52.52), "moscow": (37.6, 55.75),
    "istanbul": (28.98, 41.01), "constantinople": (28.98, 41.01), "baghdad": (44.36, 33.31), "mecca": (39.83, 21.42),
    "jerusalem": (35.22, 31.77), "delhi": (77.21, 28.61), "mumbai": (72.88, 19.08), "bombay": (72.88, 19.08), "kolkata": (88.36, 22.57),
    "agra": (78.0, 27.18), "beijing": (116.4, 39.9), "tokyo": (139.7, 35.68), "washington": (-77.04, 38.9), "new york": (-74.0, 40.71),
    "athens": (23.73, 37.98), "vienna": (16.37, 48.21), "madrid": (-3.7, 40.42), "lisbon": (-9.14, 38.72), "carthage": (10.32, 36.85),
}


EMPIRE_WORDS = [
    ("battle", "war battle fight attack attacked conquer siege defeat defeated victory cannon invade invaded"),
    ("ruler", "king queen emperor sultan ruler leader throne crown chief emir oba scholar caliph"),
    ("sea", "ship sea sail ocean port boat"),
    ("march", "march marched army soldiers troops journey merchant merchants caravan desert"),
    ("city", "city cities town towns wall walled build built capital palace fort kingdom centre centres"),
]
ROLE_WORDS = [("sultan", "sultan emir caliph"), ("queen", "queen"), ("scholar", "scholar teacher"), ("king", "king oba emperor"),
              ("merchant", "merchant merchants trader traders"), ("british", "british")]


def find_places(text_):
    """Cities and countries named in a sentence, in reading order."""
    low = " " + "".join(ch if ch.isalnum() else " " for ch in text_.lower()) + " "
    hits = []
    for n, (lon, lat) in CITIES.items():
        k = low.find(f" {n} ")
        if k >= 0: hits.append((k, (lon, lat, n.title()), None))
    for n in geo.names("countries"):
        k = low.find(f" {n.lower()} ")
        if k >= 0:
            rings = geo.region([n]); big = max(rings, key=len); x = [p[0] for p in big]; y = [p[1] for p in big]
            hits.append((k, ((min(x) + max(x)) / 2, (min(y) + max(y)) / 2, n), n))
    hits.sort(key=lambda h: h[0])
    return [h[1] for h in hits], [h[2] for h in hits if h[2]]


def empire_tag(ctx, L, label, t, y=150):
    if not label or t < .3: return
    ctx.identity_matrix()
    size = fit(ctx, label, L.w - 150, "title", 62); w = text_w(ctx, label, "title", size) + 100
    e = ease_out(seg(t, .3, .8), 4)
    ctx.save(); ctx.translate(L.cx, y); w *= max(.05, e)
    drop_shadow(ctx, -w / 2, -58, w, 112, 6, 18, .5, 8)
    ctx.rectangle(-w / 2, -58, w, 112); fs(ctx, em.RED, em.INK, 3); ctx.rectangle(-w / 2 + 9, -49, max(1, w - 18), 94); stroke(ctx, "#F3E7C6", 2, .8)
    text(ctx, label, 0, 20, size, "#F7EED6", "title", align="center", a=seg(t, .55, .9))
    ctx.restore()


def build_empire(film, shots, L, title):
    last_places, last_regions, year = [], [], None; prev = None
    any_place = any(s["beat"].get("places") or find_places(s["beat"]["text"])[0] for s in shots)
    for shot in shots:
        b = shot["beat"]; i = shot["index"]; ws = b["words"]; dur = shot["t1"] - shot["t0"]
        found, regions = find_places(b["text"]); places = b.get("places") or found
        year = b.get("year")                              # a year is shown only on the line that says it
        first = planner.words(b["first"])
        kind = b.get("empire_scene")
        if not kind:
            if places: kind = "map"
            else:
                kind = next((name for src_ in (first, ws) for name, vocab in EMPIRE_WORDS if stem_hit(src_, vocab)), None)
            kind = kind or pick(["map", "city", "march", "ruler"] if any_place else ["city", "march", "ruler"], i)
        if kind == "map" and not (places or last_places): kind = "city"
        if kind == prev and kind != "map": kind = pick([k for k in ("city", "march", "ruler") if k != prev], i)
        prev = kind
        role = b.get("role") or next((r for src_ in (first, ws) for r, vocab in ROLE_WORDS if stem_hit(src_, vocab)), "king" if kind == "ruler" else "soldier")
        foe = "british" if stem_hit(ws, "british britain") else "archer"
        cur = places or last_places
        if kind == "map":
            lon, lat, _ = cur[0]; wide = 28 if len(cur) < 2 else max(18, max(abs(p[0] - lon) + abs(p[1] - lat) for p in cur) * 3.2)
            k = 2.1 if L.reel else 1.0
            mcam = em.MapCam([(0, lon + (4 if i % 2 else -4), lat, wide * k * 1.15), (min(2.2, dur * .6), lon, lat, wide * k * .62, "io"), (dur + .6, lon + 1, lat, wide * k * .55)], hand=4)
            start = last_places[0] if last_places and last_places[0][:2] != cur[0][:2] else None
            regs = regions or ([] if places else last_regions)
        else:
            cam = Cam([(0, 960, 540, 1.04, 0), (dur + .6, 960 + (40 if i % 2 else -40), 530, 1.13, 0, "io")], hand=5, seed=i)

        def draw(ctx, t, S, kind=kind, b=b, i=i, shot=shot, year=year, role=role, dur=dur,
                 cur=list(cur), mcam=mcam if kind == "map" else None, start=start if kind == "map" else None,
                 regs=regs if kind == "map" else [], foe=foe, cam=cam if kind != "map" else None):
            T = S.T; c = L.cx; n = 8 if L.reel else 14
            if kind == "map":
                P = mcam.proj(t); em.parchment(ctx); em.basemap(ctx, P, T)
                if regs: em.territory(ctx, P, geo.region(regs[:2]), em.RED, seg(t, .6, min(3.0, dur * .8)), cur[0][:2], T)
                if start:
                    bend = math.dist(start[:2], cur[0][:2]) * .12
                    pts = em.route(ctx, P, [start[:2], ((start[0] + cur[0][0]) / 2, (start[1] + cur[0][1]) / 2 + bend), cur[0][:2]], em.INK, seg(t, .5, min(2.4, dur * .7)), width=10)
                    em.marcher(ctx, pts, seg(t, .5, min(2.4, dur * .7)), T, "horse", .3)
                    em.city(ctx, P, *start[:2], start[2], 1)
                for k, (lon, lat, name) in enumerate(cur[:3]):
                    if name in regs: em.sea_label(ctx, P, lon, lat, name.upper(), 52, .75 * seg(t, .8, 1.5), em.INK, role="sc")
                    else: em.city(ctx, P, lon, lat, name, seg(t, .8 + k * .5, 1.5 + k * .5), "capital" if k == 0 else "dot", pick(["r", "l", "b"], k))
                if not L.reel: em.frame(ctx); em.compass(ctx, 1740, 900, 74, T)
                if year and not (shot["index"] == 0 and not L.reel and t < 3): em.year_plate(ctx, year, x=(c - 170) if L.reel else 90, y=70, w=340, label="BORDERS APPROXIMATE" if regs else None, u=seg(t, .1, .7))
                elif regs: text(ctx, "BORDERS APPROXIMATE", c, 1040, 26, em.INK, "sc", align="center", track=.18)
            else:
                mood = {"battle": "dusk", "ruler": "interior", "sea": "day", "march": "dawn", "city": pick(["day", "dusk", "dawn"], i)}[kind]
                cam.apply(ctx, t)
                em.backdrop(ctx, T, mood, 800, "#4F7A82" if kind == "sea" else "#9C8256", 0 if kind == "sea" else 3, cam_x=t * 20 if kind == "march" else 0)
                if kind == "battle":
                    em.fort(ctx, c, 800, 700 if L.reel else 1100, 260, "stone", 3)
                    em.army(ctx, c - (230 if L.reel else 480), 960, n, T, "soldier", 2, 82, .62, False, banner=em.RED)
                    em.army(ctx, c + (260 if L.reel else 520), 960, n, T + 1, foe, 2, 82, .62, False, flip=True, banner=em.BLUE)
                    em.cannon(ctx, c - 40, 1010, .9, t, fire_t=min(1.4, dur * .4))
                    em.smoke(ctx, c + 80, 930, t, min(1.45, dur * .4), 1.4, drift=30, c="#5E5448")
                    flash(ctx, .45 * pulse(t, min(1.4, dur * .4), .03, .25), "#FFE9B0")
                elif kind == "ruler":
                    em.throne(ctx, c, 880, 1.35); em.figure(ctx, c, 880, 1.35, T, role, "sit")
                    for sg in (-1, 1):
                        em.figure(ctx, c + sg * 330, 950, 1.0, T + sg, "soldier", "stand", flip=sg > 0)
                elif kind == "sea":
                    for k, (dx, yy, s, kd) in enumerate(((-330, 870, .7, "dhow"), (190, 960, 1.15, "galleon"), (470, 840, .5, "galley"))):
                        em.ship(ctx, c + dx + t * (26 + k * 8), yy, s, T + k, kd)
                elif kind == "march":
                    em.army(ctx, c - 120 + t * 55, 950, n, T, role, 2, 100, .75, True, banner=em.RED)
                    em.horse(ctx, c + (250 if L.reel else 520) + t * 55, 1000, .85, T, gallop=.35, rider=dict(role="king"))
                else:
                    for dx in (-520, -380, 420): em.tent(ctx, c + dx, 830, .8)
                    em.fort(ctx, c, 860, 780 if L.reel else 1250, 220, "desert", 3)
                    em.flag(ctx, c + 260, 360, 1.1, T, em.RED)
                    em.army(ctx, c - 60 + t * 22, 1000, 6, T, "merchant", 1, 130, .65, True)
                ctx.identity_matrix()
                if year and not (shot["index"] == 0 and not L.reel and t < 3): em.year_plate(ctx, year, x=(c - 170) if L.reel else 90, y=70, w=340, u=seg(t, .1, .7))
            if not (shot["index"] == 0 and not L.reel):
                empire_tag(ctx, L, b["label"], t, 330 if year else 150) if L.reel else empire_tag(ctx, L, b["label"], t)
            else:
                intro_title(ctx, L, title, t, em.RED)

        add_scene(film, shot, draw, f"{kind}-{i}", pick(["wipe", "fade", "wipe", "dip"], i), .55)
        if places: last_places, last_regions = places, regions
        t0 = shot["t0"]
        if i: film.cue(t0 - .05, "whoosh", gain=.4)
        if kind == "map": film.cue(t0 + .5, "ink", dur=1.6, gain=.5).cue(t0 + .85, "pop", gain=.5); film.bed("wind", t0, shot["t1"], .4)
        elif kind == "battle": bt = t0 + min(1.4, dur * .4); film.cue(bt, "cannon").cue(bt + .3, "swords", gain=.5); film.bed("battle", t0, shot["t1"], .45)
        elif kind == "march": film.cue(t0 + .4, "drums", n=4, gain=.5); film.bed("wind", t0, shot["t1"], .45)
        elif kind == "sea": film.cue(t0 + .4, "splash", gain=.35); film.bed("surface", t0, shot["t1"], .6)
        elif kind == "ruler": film.cue(t0 + .4, "horn", gain=.3); film.bed("room", t0, shot["t1"], .6)
        else: film.bed("wind", t0, shot["t1"], .4)


# ====================================================================== WATER
def build_water(film, shots, L, title):
    main = "shark"; prev = None
    for shot in shots:
        for k in ("shark", "seal", "orca", "whale", "dolphin", "croc", "fish"):
            if stem_hit(shot["beat"]["words"], k if k != "croc" else "crocodile croc"): main = k; break
        else: continue
        break
    for shot in shots:
        b = shot["beat"]; i = shot["index"]; ws = b["words"]; dur = shot["t1"] - shot["t0"]
        creature = b.get("creature")
        for k in ("shark", "seal", "orca", "whale", "dolphin", "croc", "fish"):
            if not creature and stem_hit(ws, k if k != "croc" else "crocodile croc"): creature = k
        creature = creature or main
        kind = b.get("water_scene")
        if not kind:
            if b.get("number") and b["number"]["unit"]: kind = "hud"
            elif stem_hit(ws, "boat ship fisherman sail canoe"): kind = "boat"
            elif stem_hit(ws, "swim swimmer diver surface beach"): kind = "topdown"
            elif i and stem_hit(ws, "said wrote diary note remember record scientist report"): kind = "journal"
            else: kind = pick(["creature", "topdown", "creature", "deep", "creature", "boat"], i)
        if kind == "hud" and not b.get("number"): kind = "creature"
        if kind == "journal" and L.reel: kind = "deep"
        if kind == prev and kind != "creature": kind = "creature"
        prev = kind
        L_ = wt.SPEC[creature]["L"]
        scale = min(L.w * (.76 if L.reel else .8) / L_, 1.7)
        pal = pick(["ocean", "deep", "polar", "dusk"], i // 4)
        cam = Cam([(0, 960, 540, 1.02, 0), (dur + .6, 960 + (30 if i % 2 else -30), 560, 1.12, 0, "io")], hand=6, seed=i)

        def draw(ctx, t, S, kind=kind, creature=creature, b=b, i=i, shot=shot, scale=scale, pal=pal, cam=cam, dur=dur):
            T = S.T; c = L.cx; flip = i % 2 == 1; d = -1 if flip else 1
            if kind == "creature":
                cam.apply(ctx, t); wt.ocean(ctx, T, 170, pal, cam_x=T * 18); wt.particles(ctx, T, 60, cam_x=T * 26, top=170)
                wt.school(ctx, c - 420 * d + 40 * t * d, 380, T, 14, i + 1, .45, flip)
                x = kf(t, [(0, c - d * (L.w * .75)), (min(2.8, dur * .75), c - d * 20, "out"), (dur + .6, c + d * 40)])
                wt.creature(ctx, creature, x, 660 + 16 * math.sin(T * 1.1), scale, T, flip=flip, speed=3.0, jaw=.45 * smooth(seg(t, dur * .55, dur * .8)))
                ctx.identity_matrix(); wt.caustics(ctx, T, 170, 430, .07)
            elif kind == "topdown":
                wt.ocean_top(ctx, T)
                px = kf(t, [(0, c - 900 * d), (dur + .6, c + 700 * d, "io")])
                soft(ctx, lambda cc: wt.creature(cc, creature, px, 680, min(scale * 1.15, 1.5), T, angle=(0 if d > 0 else 180), mode="top", a=.75), blur=2)
                wt.swimmer_top(ctx, c, 480, T, 1.0, heading=-8)
            elif kind == "hud":
                n = b["number"]
                wt.hud_bg(ctx, T, None, None, seg(t, .1, 1.0))
                wt.creature(ctx, creature, c if L.reel else 720, 380 if L.reel else 450, min(scale, 1.15), T, speed=1.3, amp=.3, mode="blueprint")
                cw = 560 if L.reel else 520
                wt.counter(ctx, c - cw / 2 if L.reel else 1250, 590 if L.reel else 660, cw, 290, b["label"] or "RECORD", 0, n["value"], seg(t, .5, min(2.4, dur * .75)),
                           fmt="{:,.%df}" % n["decimals"], unit=n["unit"] or None)
            elif kind == "boat":
                cam.apply(ctx, t); sy = wt.ocean(ctx, T, 420, "dusk" if i % 2 else "ocean", sun=(c + 260, 160))
                wt.boat(ctx, c - 60 + 30 * t, 420, T, .95, "fishing", flip)
                wt.particles(ctx, T, 40, top=430)
                x = kf(t, [(0, c + 760 * d), (dur + .6, c - 260 * d, "io")])
                wt.creature(ctx, creature, x, 830, scale * .8, T, flip=d > 0, mode="sil", speed=2.4, a=.9)
            elif kind == "journal":
                pc = layer(8, 8)[1]; ls = wrap(pc, b["text"], 1100, "serif", 60, False, True)[:6]
                wt.journal(ctx, T, ls, seg(t, .4, min(3.6, dur * .85)), title="Field Notes")
            else:
                cam.apply(ctx, t); wt.ocean(ctx, T, -1, "deep"); wt.particles(ctx, T, 90)
                for k, (dx, y, s) in enumerate(((-300, 320, .9), (290, 560, 1.2), (-80, 820, .7))): wt.jelly(ctx, c + dx, y - 20 * t, T + k, s)
                wt.creature(ctx, creature, c + d * (460 - 130 * t), 640, scale * .75, T, flip=d > 0, mode="sil", speed=2.2, eye_glow=.5 if b["mood"] in ("worried", "shock") else 0)
            if not (shot["index"] == 0 and not L.reel):
                if kind != "journal":
                    tag(ctx, L, b["label"] if kind != "hud" else "", t, 140, "#081B29", "#FFFFFF", wt.AMBER, "cond")
            else:
                intro_title(ctx, L, title, t, wt.AMBER)

        add_scene(film, shot, draw, f"{kind}-{i}", pick(["fade", "whip", "fade", "dip"], i), .55)
        t0 = shot["t0"]
        if i: film.cue(t0 - .05, "whoosh", gain=.4, lo=140, hi=1500)
        if kind == "hud": film.cue(t0 + .5, "data", dur=1.4).cue(t0 + min(2.4, dur * .75), "blip")
        elif kind == "journal": film.cue(t0 + .4, "scratch", dur=min(3.0, dur * .7), gain=.25)
        else: film.cue(t0 + .5, "bubbles", gain=.5)
        film.bed("room" if kind == "journal" else "surface" if kind in ("topdown", "boat") else "underwater", t0, shot["t1"], .7)


STYLES = dict(
    stickman=dict(build=build_stickman, finish="stick", music="warm"),
    documentary=dict(build=build_documentary, finish="board", music="pulse"),
    empire=dict(build=build_empire, finish="empire", music="epic"),
    water=dict(build=build_water, finish="water", music="drone"),
)
