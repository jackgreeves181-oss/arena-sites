"""Repeat of fvg_fill_study.py on more markets and years, with a weekly block bootstrap on the difference.
Same rule: 3-candle gap of at least 0.25 x ATR(14); is its far edge hit more often than a level the same distance the other way?
Usage: python3 fvg_fill_study_multi.py <name>=<rows.json>:<bars_per_day> ...   rows: [openTime ms, o, h, l, c, v]"""
import json, sys, numpy as np
rng = np.random.default_rng(1); res = {}
for a in sys.argv[1:]:
    name, rest = a.split("="); path, bpd = rest.rsplit(":", 1); w = int(bpd)
    k = np.array(json.load(open(path)), float); T, H, L, C = k[:, 0], k[:, 2], k[:, 3], k[:, 4]; n = len(k)
    pc = np.r_[C[0], C[:-1]]; tr = np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))
    atr = np.full(n, np.nan); atr[13] = tr[:14].mean()
    for i in range(14, n): atr[i] = (atr[i - 1] * 13 + tr[i]) / 14
    F, M, W = [], [], []
    for i in range(14, n - w):
        for d, far, size in ((1, H[i - 2], L[i] - H[i - 2]), (-1, L[i - 2], L[i - 2] - H[i])):
            if size > 0 and size >= .25 * atr[i]:
                dist = abs(C[i] - far); hi, lo = H[i + 1:i + 1 + w].max(), L[i + 1:i + 1 + w].min()
                F.append(lo <= far if d == 1 else hi >= far); M.append(hi >= C[i] + dist if d == 1 else lo <= C[i] - dist); W.append(T[i] // 604800000)
    F, M, W = map(np.array, (F, M, W)); D = F.astype(float) - M
    wk, inv = np.unique(W, return_inverse=True); s = np.bincount(inv, D); c = np.bincount(inv)
    ix = rng.integers(0, len(wk), (4000, len(wk))); b = 100 * s[ix].sum(1) / c[ix].sum(1)
    res[name] = {"bars": n, "gaps": len(F), "filled_1d_pct": round(100 * F.mean(), 1), "same_distance_other_way_1d_pct": round(100 * M.mean(), 1),
                 "difference_pts": round(float(100 * D.mean()), 2), "difference_95pct_interval": [round(float(x), 2) for x in np.percentile(b, [2.5, 97.5])]}
    print(name, res[name])
json.dump(res, open("results-fvg-fill-multi.json", "w"), indent=1)
