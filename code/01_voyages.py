"""Read DANS CLIWOC 2.1 in its original fixed-width form (CC0 1.0).
Download CLIWOC21.zip from https://doi.org/10.17026/dans-2bx-dutg.
Place it in SBS_CLIWOC and set SBS_WORK to a private working folder.
The archive field layout follows CLIWOC 2_1.htm. Positions are in hundredths
of a degree, longitude east of Greenwich. Observations use the UTC header.
Original study filters follow below. No intermediate conversion is used.
"""
import collections, hashlib, zipfile
from pathlib import Path
import os, sys, csv, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

GAP_DAYS, MAX_KM_DAY, SPIKE_KM, MIN_PTS = 10, 450, 600, 3
archive = Path(CLIWOC) / 'CLIWOC21.zip'
if hashlib.sha1(archive.read_bytes()).hexdigest() != 'dea695b8432f4d7c485dba0e0c7d556adf9bdb3d':
    raise ValueError("Expected the original CLIWOC21.zip from DANS")
def observations():
    by_id = collections.defaultdict(list)
    meta = collections.defaultdict(set)
    with zipfile.ZipFile(archive).open("CLIWOC21.txt") as fp:
        for line in fp:
            if not line[34:43].strip():
                continue
            identity=int(line[34:43])
            meta[identity].add(line[:792]+line[2445:2541])
            if not line[12:17].strip() or not line[17:23].strip():
                continue
            if len(line)<2541:
                raise ValueError("short row")
            by_id[int(line[34:43])].append(line[:792]+line[2445:2541])
    return [(i,by_id[i],meta[i]) for i in sorted(by_id) if len(by_id[i])>=2]
src = observations()
def field(row, start, end):
    return row[start-1:end].decode('latin1').strip()
def reading(values,start,end,scale=1):
    return np.array([int(field(r,start,end))/scale if field(r,start,end) else np.nan for r in values],float)
tracks, obs = [], {k: [] for k in ("track", "passage", "t", "lon", "lat", "wd", "ws", "anch", "month", "year")}
passages = []
stats = {"features": len(src), "multi_joined": 0, "dup_days": 0, "spikes": 0, "short_dropped": 0, "obs_raw": 0, "bad_date": 0}
for fi, (identity, values, records) in enumerate(src):
    def attribute(row,start,end):
        # Report a value only when the logbook has a single value for this field.
        # Two historical display decisions are retained for version comparability.
        if identity==35 and start in (706,744,759,793,838):
            return ""  # leave name, type, company and endpoints unspecified as in 2026
        if fi==1821 and start==793:
            assert "BATAVIA" in {field(r,start,end) for r in records}
            return "BATAVIA"  # preserve the published endpoint where origins differ
        vals={field(r,start,end) for r in records}
        return vals.pop() if len(vals)==1 else ""
    p=values[0]
    n=len(values)
    stats["obs_raw"] += n
    lon=reading(values,18,23,100)
    lon=np.where(lon>180,np.round(lon-360,2),lon)
    lat=reading(values,13,17,100)
    t=np.array([dt.date(int(r[:4]),int(r[4:6]),int(r[6:8])).toordinal() + (int(r[8:12])/100 if r[8:12].strip() else 12)/24 for r in values])
    wd=reading(values,47,49)
    ws=reading(values,51,53,10)
    an=reading(values,888,888)
    o = np.argsort(t, kind="stable")
    lon, lat, t, wd, ws, an = lon[o], lat[o], t[o], wd[o], ws[o], an[o]
    keep = np.ones(n, bool)
    keep[1:] &= np.floor(t[1:]) != np.floor(t[:-1])            # one observation per calendar day (first of the day)
    stats["dup_days"] += int((~keep).sum())
    lon, lat, t, wd, ws, an = lon[keep], lat[keep], t[keep], wd[keep], ws[keep], an[keep]
    # spikes: a lone position far from both neighbours that are themselves close together
    while len(t) >= 3:
        d1 = hav(lon[:-2], lat[:-2], lon[1:-1], lat[1:-1]); d2 = hav(lon[1:-1], lat[1:-1], lon[2:], lat[2:]); d3 = hav(lon[:-2], lat[:-2], lon[2:], lat[2:])
        bad = np.where((d1 > SPIKE_KM) & (d2 > SPIKE_KM) & (d3 < 0.5 * np.minimum(d1, d2)))[0] + 1
        if not len(bad): break
        stats["spikes"] += len(bad)
        m = np.ones(len(t), bool); m[bad] = False
        lon, lat, t, wd, ws, an = lon[m], lat[m], t[m], wd[m], ws[m], an[m]
    nat_raw = attribute(p,736,743) or {"NL": "DUTCH", "UK": "BRITISH", "ES": "SPANISH", "FR": "FRENCH"}.get(attribute(p,44,45), None)
    nat = NAT_MAP.get(nat_raw, "other")
    comp = attribute(p,759,792); stype = attribute(p,744,758)
    grp = group_of(nat_raw, comp, stype)
    ti = len(tracks)
    tracks.append({"i": ti, "id": attribute(p,298,327), "ship": (attribute(p,706,735) or "Unnamed").strip(), "nat": nat, "nat_raw": nat_raw or "",
                   "company": comp or "", "company_label": COMPANY_LAB.get(comp, (comp or "").title()), "group": grp,
                   "type": (stype or "").strip(), "from": attribute(p,793,837) or "", "to": attribute(p,838,887) or "",
                   "archive": attribute(p,122,171) or "", "archive_country": attribute(p,182,195) or "",
                   "n_obs": int(len(t)), "t0": float(t[0]) if len(t) else None, "t1": float(t[-1]) if len(t) else None})
    if len(t) == 0:
        continue
    # passages
    gap = np.diff(t); step = hav(lon[:-1], lat[:-1], lon[1:], lat[1:])
    cut = np.where((gap > GAP_DAYS) | (step / np.maximum(gap, 1) > MAX_KM_DAY))[0] + 1
    for seg in np.split(np.arange(len(t)), cut):
        if len(seg) < MIN_PTS:
            stats["short_dropped"] += 1
            continue
        pi = len(passages)
        s = seg
        km = float(hav(lon[s][:-1], lat[s][:-1], lon[s][1:], lat[s][1:]).sum())
        d0 = dt.date.fromordinal(int(t[s[0]])); d1 = dt.date.fromordinal(int(t[s[-1]]))
        passages.append({"i": pi, "track": ti, "n": int(len(s)), "t0": float(t[s[0]]), "t1": float(t[s[-1]]),
                         "start": d0.isoformat(), "end": d1.isoformat(), "year": d0.year, "decade": d0.year // 10 * 10,
                         "days": int(t[s[-1]] - t[s[0]]), "km": round(km),
                         "lon0": float(lon[s[0]]), "lat0": float(lat[s[0]]), "lon1": float(lon[s[-1]]), "lat1": float(lat[s[-1]])})
        obs["track"] += [ti] * len(s); obs["passage"] += [pi] * len(s)
        obs["t"] += list(t[s]); obs["lon"] += list(lon[s]); obs["lat"] += list(lat[s]); obs["wd"] += list(wd[s]); obs["ws"] += list(ws[s])
        obs["anch"] += list(an[s])
        obs["month"] += [dt.date.fromordinal(int(x)).month for x in t[s]]; obs["year"] += [dt.date.fromordinal(int(x)).year for x in t[s]]

O = {k: np.array(v) for k, v in obs.items()}
np.savez_compressed(f"{WORK}/obs.npz", **O)
stats.update({"tracks": len(tracks), "passages": len(passages), "obs": int(len(O["t"]))})
jsave(tracks, f"{WORK}/tracks.json"); jsave(passages, f"{WORK}/passages.json"); jsave(stats, f"{WORK}/stats01.json", indent=1)
print(stats)
print("years", O["year"].min(), O["year"].max())
