"""Sentence timing for long voiceovers.

The engine's align() places each sentence by its share of the whole recording and snaps to the nearest pause, which can
drift by a few seconds in the middle of a long narration. This version picks the whole set of sentence breaks at once
(dynamic programming over the detected pauses): every sentence should last about as long as its text suggests, and long
pauses are the likeliest breaks. It uses the engine's own pause detector and speech-length estimate, and returns the same
structure as align(). If it cannot find a sensible path it falls back to the engine."""
from techcm.timing import align as engine_align, duration, silences, sentences, weight

GROUP = 4            # at most this many sentences may share one unbroken stretch of speech


def align(text, vo, noise_db=-35, d=0.2):
    S = sentences(text); D = duration(vo)
    sil = [(a, b if b is not None else D) for a, b in silences(vo, noise_db, d)]
    if len(sil) < max(2, len(S) // 3):
        sil = [(a, b if b is not None else D) for a, b in silences(vo, noise_db + 3, 0.14)]
    N = len(S)
    if N < 2:
        return engine_align(text, vo, noise_db, d)
    lead = sil[0][1] if sil and sil[0][0] <= .05 else 0.0
    tail = sil[-1][0] if sil and sil[-1][1] >= D - .05 else D
    mids = [(max(0.0, a), b) for a, b in sil if a > lead + .02 and b < tail - .02]
    marks = [(lead, lead)] + mids + [(tail, D)]                       # (pause start, pause end)
    spoken = [0.0]                                                    # speech time before each mark
    for k in range(1, len(marks)):
        spoken.append(spoken[-1] + max(0.0, marks[k][0] - marks[k - 1][1]))
    W = [max(1.0, weight(s)) for s in S]; cw = [0.0]
    for w in W: cw.append(cw[-1] + w)
    rate = spoken[-1] / cw[-1]
    K, INF = len(marks), float("inf")
    best = [[INF] * K for _ in range(N + 1)]; back = [[None] * K for _ in range(N + 1)]
    best[0][0] = 0.0
    for i in range(1, N + 1):
        for j in range(1, K):
            if (i == N) != (j == K - 1): continue
            bonus = 0.0 if j == K - 1 else 3.0 * min(marks[j][1] - marks[j][0], 1.0)
            for m in range(1, min(GROUP, i) + 1):
                E = (cw[i] - cw[i - m]) * rate; sigma = .2 * E + .45
                for p in range(j - 1, -1, -1):
                    got = spoken[j] - spoken[p]
                    if got > 2.5 * E + 6: break
                    if best[i - m][p] == INF: continue
                    c = best[i - m][p] + ((got - E) / sigma) ** 2 + 5.0 * (m - 1) - bonus
                    if c < best[i][j]: best[i][j] = c; back[i][j] = (i - m, p)
    if best[N][K - 1] == INF:
        return engine_align(text, vo, noise_db, d)
    groups, i, j = [], N, K - 1
    while i > 0:
        pi, pj = back[i][j]; groups.append((pi, i, pj, j)); i, j = pi, pj
    starts = [0.0] * N
    for a, b, p, q in reversed(groups):
        starts[a] = marks[p][1]
        for n in range(a + 1, b):                                      # sentences with no pause between them
            x = spoken[p] + (spoken[q] - spoken[p]) * (cw[n] - cw[a]) / (cw[b] - cw[a])
            k = max(k for k in range(p, q) if spoken[k] <= x)
            starts[n] = marks[k][1] + (x - spoken[k])
    starts = [round(s, 2) for s in starts]
    for n in range(1, N):
        if starts[n] <= starts[n - 1]: starts[n] = round(starts[n - 1] + .25, 2)
    out = []
    for n, s in enumerate(S):
        nxt = starts[n + 1] if n + 1 < N else D
        pause = max((b - a for a, b in sil if starts[n] < a <= nxt), default=0)
        out.append(dict(i=n, text=s, start=starts[n], end=round(nxt, 2), pause_after=round(pause, 2)))
    return dict(duration=round(D, 2), sentences=out, silences=[(round(a, 2), round(b, 2)) for a, b in sil])
