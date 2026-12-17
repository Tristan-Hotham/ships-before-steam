"""Rebuild map layers after 01_dans.py. The modern NCEP comparison is
kept separately from the historical series and joined by season and cell."""
import datetime as dt, csv, numpy as np
from common import *
from ports import PORTS, MERGE
O=dict(np.load(f"{WORK}/obs.npz"))
T=jload(f"{WORK}/tracks.json")
P=jload(f"{WORK}/passages.json")
natk=list(NAT_LAB)
lon,lat,t,tr,pa,yr = (O[k] for k in ("lon","lat","t","track","passage","year"))
decs=list(range(1750,1860,10))
N=len(t)
# ---------- port labels ----------
keys = list(PORTS)
lab = np.full(N, -1)
for k_i, k in enumerate(keys):
    _, kind, g = PORTS[k]
    if kind == "box":
        m = (lon >= g[0]) & (lon <= g[2]) & (lat >= g[1]) & (lat <= g[3])
    else:
        x0, y0, r = g
        m = ((lat - y0) ** 2 + ((lon - x0) * np.cos(np.radians(y0))) ** 2) <= r * r
    lab[m & (lab < 0)] = k_i
mk = np.array([keys.index(MERGE.get(k, k)) for k in keys])
labm = np.where(lab >= 0, mk[np.maximum(lab, 0)], -1)
LAB=labm
with open(f"{DATA}/logbooks.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["record", "cliwoc_logbook_id", "ship", "nation", "nationality_as_recorded", "operator_group", "company_code", "company", "ship_type",
                "voyage_from_as_recorded", "voyage_to_as_recorded", "archive", "archive_country", "first_day", "last_day", "positions"])
    for x in T:
        if not x["n_obs"]: continue
        w.writerow([x["i"], x["id"], x["ship"], NAT_SHORT[x["nat"]], x["nat_raw"], GROUP_LAB[x["group"]], x["company"], x["company_label"], x["type"],
                    x["from"], x["to"], x["archive"], x["archive_country"], dt.date.fromordinal(int(x["t0"])).isoformat(), dt.date.fromordinal(int(x["t1"])).isoformat(), x["n_obs"]])
first_idx = {}; last_idx = {}
for j, p_ in enumerate(pa.tolist()):
    first_idx.setdefault(p_, j); last_idx[p_] = j
place = lambda j: PORTS[keys[LAB[j]]][0] if LAB[j] >= 0 else ""
with open(f"{DATA}/passages.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["passage", "record", "ship", "nation", "operator_group", "start", "end", "days", "positions", "km", "start_lon", "start_lat", "end_lon", "end_lat", "start_place", "end_place"])
    for p in P:
        x = T[p["track"]]
        w.writerow([p["i"], p["track"], x["ship"], NAT_SHORT[x["nat"]], GROUP_LAB[x["group"]], p["start"], p["end"], p["days"], p["n"], p["km"],
                    round(p["lon0"], 2), round(p["lat0"], 2), round(p["lon1"], 2), round(p["lat1"], 2), place(first_idx[p["i"]]), place(last_idx[p["i"]])])
# GeoJSON of passages (daily positions, 2 decimals, longitudes unwrapped across 180 so lines do not jump)
def unwrap(lo):
    lo = np.array(lo, float)
    return lo[0] + np.concatenate([[0], np.cumsum(((np.diff(lo) + 180) % 360) - 180)])
feats = []
coords_by_p = {}
order = np.argsort(pa, kind="stable")
bounds = np.searchsorted(pa[order], np.arange(len(P) + 1))
for p in P:
    idx = order[bounds[p["i"]]:bounds[p["i"] + 1]]
    idx = idx[np.argsort(t[idx], kind="stable")]
    lo = unwrap(lon[idx]); la = lat[idx]
    coords_by_p[p["i"]] = (lo, la)
    x = T[p["track"]]
    feats.append({"type": "Feature", "properties": {"passage": p["i"], "ship": x["ship"], "nation": NAT_SHORT[x["nat"]], "operator": GROUP_LAB[x["group"]],
                                                    "company": x["company_label"], "start": p["start"], "end": p["end"], "days": p["days"]},
                  "geometry": {"type": "LineString", "coordinates": [[round(a, 2), round(b, 2)] for a, b in zip(lo, la)]}})
jsave({"type": "FeatureCollection", "features": feats}, f"{DATA}/passages.geojson")

# ---------- page data ----------
dec_keys = ["pre"] + [str(d) for d in decs]
def dec_ix(y):
    return 0 if y < 1750 else min(len(decs), (y - 1750) // 10 + 1)
import string
cw = lambda v: string.capwords((v or "").lower()).replace(" Of ", " of ").replace(" De ", " de ").replace(" Del ", " del ")
gk = [k for k, _ in GROUPS]
tracks_out = [[cw(x["ship"]), natk.index(x["nat"]), gk.index(x["group"]), x["company_label"], cw(x["type"]), cw(x["archive"]), x["id"],
               cw(x["from"]), cw(x["to"])] for x in T]

pas_out = []
for p in P:
    lo, la = coords_by_p[p["i"]]
    q = np.round(np.column_stack([lo, la]) * 10).astype(int)
    d = np.vstack([q[:1], np.diff(q, axis=0)]).ravel().tolist()
    pas_out.append([p["track"], p["start"], p["days"], p["km"], dec_ix(p["year"]), place(first_idx[p["i"]]), place(last_idx[p["i"]]), d])
jsave({"t": tracks_out, "p": pas_out}, f"{DATA}/voyages.json")
CELL, MIN_OBS = 5, 25
O = dict(np.load(f"{WORK}/obs.npz"))
lon, lat, wd, ws, mon, yr = O["lon"], O["lat"], O["wd"], O["ws"], O["month"], O["year"]
valid = np.isfinite(wd)
dirn = valid & (wd >= 1) & (wd <= 360)          # 0 does not occur as a direction code here
calm = valid & (wd == 361); var = valid & (wd == 362)
print("observations", len(wd), "with direction", dirn.sum(), "calm", calm.sum(), "variable", var.sum(), "no wind", (~valid).sum())
th = np.radians(wd)
u = np.where(dirn, -np.sin(th), np.nan)          # unit vector the wind blows TOWARDS (east, north)
v = np.where(dirn, -np.cos(th), np.nan)

SEASONS = {"all": list(range(1, 13)), "djf": [12, 1, 2], "jja": [6, 7, 8]}
ix = np.floor((lon + 180) / CELL).astype(int); iy = np.floor((lat + 90) / CELL).astype(int)
nx, ny = 360 // CELL, 180 // CELL
ix = np.clip(ix, 0, nx - 1); iy = np.clip(iy, 0, ny - 1)
cid = iy * nx + ix


def agg(mask):
    k = cid[mask]
    n = np.bincount(k, minlength=nx * ny)
    su = np.bincount(k, weights=u[mask], minlength=nx * ny); sv = np.bincount(k, weights=v[mask], minlength=nx * ny)
    wsm = mask & np.isfinite(ws)
    nws = np.bincount(cid[wsm], minlength=nx * ny); sws = np.bincount(cid[wsm], weights=ws[wsm], minlength=nx * ny)
    return n, su, sv, nws, sws

grids={}
for sk,months in SEASONS.items():
    mask=dirn & np.isin(mon,months)
    n,su,sv,nws,sws=agg(mask)
    ncv=np.bincount(cid[np.isin(mon,months) & (calm|var)],minlength=nx*ny)
    grids[sk]=[]
    for c in np.where(n>=MIN_OBS)[0]:
        mu,mv=su[c]/n[c],sv[c]/n[c]
        frm=(np.degrees(np.arctan2(-mu,-mv))+360)%360
        grids[sk].append([-180+(c%nx)*CELL+CELL/2,-90+(c//nx)*CELL+CELL/2,round(float(frm),1),
            round(float(np.hypot(mu,mv)),3),int(n[c]),round(float(sws[c]/nws[c]),1) if nws[c]>=10 else None,
            round(float(ncv[c]/(n[c]+ncv[c])),3)])
jsave(grids,f"{WORK}/historical_wind.json")

# The final column is the published comparison to modern NCEP, outside CLIWOC.
with open(f"{DATA}/wind_grid.csv",encoding="utf8",newline="") as f:
    modern={(r["season"],float(r["lon_centre"]),float(r["lat_centre"])):float(r["angle_to_ncep_deg"]) if r["angle_to_ncep_deg"] else None for r in csv.DictReader(f)}
for season,rows in grids.items():
    for r in rows:
        r.append(modern[season,r[0],r[1]])
jsave(grids,f"{DATA}/wind_arrows.json")
