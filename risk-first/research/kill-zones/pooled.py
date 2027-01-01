"""All seven markets and four windows together. An afterthought: looked at after the 28 separate results, prompted by a colleague's recount.
Interval resamples calendar weeks across all markets at once, because markets move together.
Also repeats the futures windows without US half-days, when Yahoo's hourly bars start at half past.
Usage: python3 pooled.py [cache_dir]   (uses kill_zone_study.py's downloads)"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
import kill_zone_study as k

def load(m): return m[0], *m[1](m[2])
with ThreadPoolExecutor(4) as ex: data = list(ex.map(load, k.MARKETS))
w = pd.concat([k.windows(d, mins, *z) for _, d, mins in data for z in k.NAMED.values()])
p = k.summary(w)
pub = json.loads(Path(__file__).with_name("results-kill-zones.json").read_text())
v = [x for r in pub.values() for x in r["windows"].values()]; n = sum(x["windows"] for x in v)
avg = {c: round(sum(x[c] * x["windows"] for x in v) / n, 2) for c in ("level", "mirror", "diff")}
out = {"this_run": p, "from_published_table": {"windows": n, **avg, "below_zero": sum(x["diff"] < 0 for x in v), "comparisons": len(v)}, "without_half_days": {}}
for name, d, mins in data:
    if "futures" not in name: continue
    ny = d.index.tz_convert("America/New_York"); bad = set(ny[ny.minute != 0].date)
    keep = ~np.isin(ny.date, list(bad))
    out["without_half_days"][name] = {"days": len(bad), "London close before": k.summary(k.windows(d, mins, 10, 2), 0)["diff"],
                                      "London close after": k.summary(k.windows(d[keep], mins, 10, 2), 0)["diff"]}
Path(__file__).with_name("results-pooled.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
