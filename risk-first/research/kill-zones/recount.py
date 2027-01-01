"""Second recount of the Risk-First kill zone study, written from the rules on the page, not from the study's code.

Windows are built from the New York calendar (zoneinfo), one date at a time, and bars are looked up by timestamp.
The interval is a week-clustered normal approximation, not the study's resampling.
Usage: python3 recount.py <cache_dir> <results-kill-zones.json>   (prints recount/published for each figure)
Past performance does not indicate future results. Educational material, not financial advice.
"""
import csv, io, json, math, subprocess, sys, zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

CACHE, THEIRS = Path(sys.argv[1]), json.load(open(sys.argv[2]))
CACHE.mkdir(parents=True, exist_ok=True)
NY, UTC = ZoneInfo("America/New_York"), timezone.utc
ZONES = {"Asia": (20, 4), "London open": (2, 3), "New York open": (7, 3), "London close": (10, 2)}

def fetch(url, name):
    f = CACHE / name
    if not f.exists():
        r = subprocess.run(["curl", "-sf", "-m", "40", "--retry", "3", "-A", "Mozilla/5.0", "-o", str(f), url])
        if r.returncode: f.unlink(missing_ok=True); return None
    return f.read_bytes()

def binance(sym):
    def month(ym):
        b = fetch(f"https://data.binance.vision/data/spot/monthly/klines/{sym}/15m/{sym}-15m-{ym}.zip", f"{sym}-{ym}.zip")
        if b is None: return ym, []
        z = zipfile.ZipFile(io.BytesIO(b))
        out = []
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if not r[0].isdigit(): continue
            t = int(r[0]); t //= 1_000_000 if t > 10**14 else 1000
            out.append((t, float(r[2]), float(r[3]), float(r[4])))
        return ym, out
    yms = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)]
    with ThreadPoolExecutor(6) as ex: got = list(ex.map(month, yms))
    missing = [ym for ym, o in got if not o]
    return {b[0]: b[1:] for _, o in got for b in o}, 900, missing

def yahoo(sym):
    r = json.loads(fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1h&range=730d", f"{sym}.json"))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return {t: (h, l, c) for t, h, l, c, o in zip(r["timestamp"], q["high"], q["low"], q["close"], q["open"]) if None not in (h, l, c, o)}, 3600, []

def at(d, h):       # New York wall clock to UTC seconds
    return int(datetime(d.year, d.month, d.day, h, tzinfo=NY).astimezone(UTC).timestamp())

def count(bars, step, start, length):
    ts = sorted(bars); d, last = datetime.fromtimestamp(ts[0], NY).date(), datetime.fromtimestamp(ts[-1], NY).date()
    opens = []          # every date on which this window has at least one bar
    while d <= last:
        end_d, end_h = (d, start + length) if start + length < 24 else (d + timedelta(1), start + length - 24)
        a, z = at(d, start), at(end_d, end_h)
        inside = [t for t in range(a, z, step) if t in bars]
        if inside: opens.append((inside[0], a, z, inside))
        d += timedelta(1)
    import bisect
    rows = []
    for (f, a, z, ins), nxt in zip(opens, opens[1:]):
        if len(ins) != length * 3600 // step: continue
        after = ts[bisect.bisect_left(ts, z):bisect.bisect_left(ts, nxt[0])]
        if not after: continue
        hi, lo, c = max(bars[t][0] for t in ins), min(bars[t][1] for t in ins), bars[ins[-1]][2]
        mh, ml = max(bars[t][0] for t in after), min(bars[t][1] for t in after)
        rows.append((datetime.fromtimestamp(a, NY).isocalendar()[:2], mh > hi, ml < lo, ml < c - (hi - c), mh > c + (c - lo)))
    return rows

def summarise(rows):
    n = len(rows); wk = defaultdict(lambda: [0.0, 0])
    for w, h, l, mh, ml in rows: wk[w][0] += (h + l - mh - ml) / 2; wk[w][1] += 1
    diff = sum(x for x, _ in wk.values()) / n
    se = math.sqrt(sum((x - diff * k) ** 2 for x, k in wk.values())) / n
    p = lambda s: round(100 * s / n, 2)
    return dict(windows=n, high=p(sum(r[1] for r in rows)), low=p(sum(r[2] for r in rows)), level=p(sum(r[1] + r[2] for r in rows) / 2),
                mirror=p(sum(r[3] + r[4] for r in rows) / 2), diff=round(100 * diff, 2), ci=[round(100 * (diff - 1.96 * se), 2), round(100 * (diff + 1.96 * se), 2)])

MARKETS = [("BTCUSDT", binance, "BTCUSDT"), ("ETHUSDT", binance, "ETHUSDT"), ("EURUSD", yahoo, "EURUSD=X"), ("GBPUSD", yahoo, "GBPUSD=X"),
           ("Nasdaq futures (NQ)", yahoo, "NQ=F"), ("S&P futures (ES)", yahoo, "ES=F"), ("Gold futures (GC)", yahoo, "GC=F")]
def run(m):
    bars, step, missing = m[1](m[2]); t = THEIRS[m[0]]
    a, b = (datetime.fromisoformat(t[k]).timestamp() for k in ("from", "to"))
    bars = {k: v for k, v in bars.items() if a <= k <= b}       # same span as the published results
    return m[0], missing, len(bars), t["bars"], {n: summarise(count(bars, step, *z)) for n, z in ZONES.items()}

if __name__ == "__main__":
    tot, worst, out = 0, 0, {}
    for name, missing, nb, tb, res in map(run, MARKETS):
        print(f"{name}: {nb} bars (theirs {tb}) missing files {missing}"); out[name] = res
        for z, r in res.items():
            t = THEIRS[name]["windows"][z]; tot += r["windows"]; worst = max(worst, abs(r["diff"] - t["diff"]))
            clear = lambda c: "below" if c[1] < 0 else "above" if c[0] > 0 else "-"
            print(f"  {z:14s} n {r['windows']}/{t['windows']}  high {r['high']}/{t['high']}  low {r['low']}/{t['low']}  level {r['level']}/{t['level']}  mirror {r['mirror']}/{t['mirror']}  diff {r['diff']:+}/{t['diff']:+}  ci {r['ci']}/{t['ci']}  {clear(r['ci'])}/{clear(t['ci'])}")
    print("total windows", tot, "largest difference in diff", round(worst, 2))
    Path(__file__).with_name("recount-results.json").write_text(json.dumps(out, indent=1))
