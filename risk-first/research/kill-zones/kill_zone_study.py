"""Are kill zone highs and lows traded through more often than a level just as far away?

Rules fixed before looking at results (1 Jan 2027):
- Windows, New York time: Asia 20:00-00:00, London open 02:00-05:00, New York open 07:00-10:00, London close 10:00-12:00.
- A window's high (low) counts if a later bar trades strictly above (below) it before the same window next opens.
  Same counting as our free Session Kill Zones script.
- Comparison: from the window's last close, a level the same distance away on the OTHER side, over the same bars.
  High and low are pooled, so a rising or falling market doesn't favour either group.
- Windows with missing bars are skipped. 95% interval: resampling whole calendar weeks.
- Second check: the same test on a window of the same length starting at every hour of the day.
Data: Binance public 15m files (2024-2026); Yahoo Finance hourly futures and EURUSD (about 2 years).
Usage: python3 kill_zone_study.py [cache_dir]
"""
import io, json, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

CACHE = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/kz"); CACHE.mkdir(parents=True, exist_ok=True)
NAMED = {"Asia": (20, 4), "London open": (2, 3), "New York open": (7, 3), "London close": (10, 2)}

def get(url, name):
    f = CACHE / name
    if not f.exists():
        for k in range(4):
            try:
                f.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read()); break
            except Exception:
                if k == 3: raise
                time.sleep(2 ** k)
    return f.read_bytes()

def binance(sym):
    def one(ym):
        z = zipfile.ZipFile(io.BytesIO(get(f"https://data.binance.vision/data/spot/monthly/klines/{sym}/15m/{sym}-15m-{ym}.zip", f"{sym}-{ym}.zip")))
        return pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(5))
    yms = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)]
    def safe(ym):
        try: return one(ym)
        except Exception as e: print("missing", sym, ym, e); return None
    with ThreadPoolExecutor(6) as ex: d = pd.concat([x for x in ex.map(safe, yms) if x is not None])
    d.columns = ["t", "o", "h", "l", "c"]
    t = d.t.where(d.t < 1e14, d.t // 1000)          # files switched to microseconds in 2025
    d.index = pd.to_datetime(t, unit="ms", utc=True)
    return d, 15

def yahoo(sym):
    r = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1h&range=730d", f"{sym}.json"))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True)).dropna()
    return d, 60

def windows(d, mins, start, length):
    """One row per finished window: was the high, low and each mirror level traded through?"""
    d = d[~d.index.duplicated()].sort_index()
    ny = d.index.tz_convert("America/New_York")
    hr = ny.hour.values
    inw = ((hr - start) % 24) < length
    day = (ny.tz_localize(None) - pd.Timedelta(hours=start)).date    # wall-clock time, so clock changes don't split a window
    H, L, C = d.h.values, d.l.values, d.c.values
    first = np.flatnonzero(inw & np.r_[True, (~inw[:-1]) | (day[1:] != day[:-1])])
    need = length * 60 // mins
    rows = []
    for a, b in zip(first[:-1], first[1:]):
        e = a
        while e < b and inw[e]: e += 1
        if e - a != need or e == b: continue        # incomplete window, or nothing after it
        hi, lo, c = H[a:e].max(), L[a:e].min(), C[e - 1]
        mh, ml = H[e:b].max(), L[e:b].min()
        rows.append((ny[a].strftime("%G-%V"), ny[a].year, mh > hi, ml < lo, ml < 2 * c - hi, mh > 2 * c - lo, (hi - lo) / c * 100))
    return pd.DataFrame(rows, columns=["week", "year", "hi", "lo", "mhi", "mlo", "range"])

def summary(w, boot=4000, seed=1):
    real = (w.hi.astype(int) + w.lo) / 2; mir = (w.mhi.astype(int) + w.mlo) / 2
    o = {"windows": len(w), "high": w.hi.mean(), "low": w.lo.mean(), "both": (w.hi & w.lo).mean(), "neither": (~w.hi & ~w.lo).mean(),
         "level": real.mean(), "mirror": mir.mean(), "diff": (real - mir).mean()}
    if boot:
        g = (real - mir).groupby(w.week).agg(["sum", "count"]).values
        i = np.random.default_rng(seed).integers(0, len(g), (boot, len(g)))
        s = g[i].sum(1); o["ci"] = [round(float(x) * 100, 2) for x in np.percentile(s[:, 0] / s[:, 1], [2.5, 97.5])]
    return {k: (round(float(v) * 100, 2) if k not in ("windows", "ci") else v) for k, v in o.items()}

def study(m):
    name, fn, sym = m; d, mins = fn(sym)
    out = {"from": str(d.index.min()), "to": str(d.index.max()), "bars": len(d), "minutes": mins, "windows": {}, "by_hour": {}}
    for n, (s, l) in NAMED.items():
        w = windows(d, mins, s, l); out["windows"][n] = summary(w)
        out["windows"][n]["by_year"] = {int(y): summary(g, 0) for y, g in w.groupby("year") if len(g) > 30}
    for l in (2, 3, 4):
        r = {}
        for s in range(24):
            w = windows(d, mins, s, l)
            if len(w) > 100: r[s] = {k: v for k, v in summary(w, 0).items() if k in ("windows", "level", "mirror", "diff")}
        out["by_hour"][l] = r
    return name, out

MARKETS = [("BTCUSDT", binance, "BTCUSDT"), ("ETHUSDT", binance, "ETHUSDT"), ("EURUSD", yahoo, "EURUSD=X"), ("GBPUSD", yahoo, "GBPUSD=X"),
           ("Nasdaq futures (NQ)", yahoo, "NQ=F"), ("S&P futures (ES)", yahoo, "ES=F"), ("Gold futures (GC)", yahoo, "GC=F")]
if __name__ == "__main__":
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex: res = dict(ex.map(study, MARKETS))
    Path(__file__).with_name("results-kill-zones.json").write_text(json.dumps(res, indent=1))
    for n, r in res.items():
        print(n, r["from"][:10], r["to"][:10], r["bars"])
        for k, v in r["windows"].items(): print("  %-14s n=%4d hi %.1f lo %.1f both %.1f none %.1f | level %.1f mirror %.1f diff %+.1f" % (k, v["windows"], v["high"], v["low"], v["both"], v["neither"], v["level"], v["mirror"], v["diff"]), v["ci"], {y: x["diff"] for y, x in v["by_year"].items()})
    print("seconds", round(time.time() - t0))
