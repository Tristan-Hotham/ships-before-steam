"""Check published positions against DANS CLIWOC 2.1 (CC0), DOI 10.17026/dans-2bx-dutg.
Run from the repository root with Python 3.10+ and an unmodified CLIWOC21.zip.
The second optional input is The Inked World's data/sea/lanes.json.
No converted third-party input or external Python package is required.
"""
import collections, csv, hashlib, json, math, sys, zipfile
from pathlib import Path

archive = Path(sys.argv[1])
if hashlib.sha1(archive.read_bytes()).hexdigest() != "dea695b8432f4d7c485dba0e0c7d556adf9bdb3d":
    raise ValueError("Wrong DANS source file or checksum mismatch")
source = collections.defaultdict(list)
locations = set()
with zipfile.ZipFile(archive).open("CLIWOC21.txt") as stream:
    for r in stream:
        try:
            date = "%04d-%02d-%02d" % (int(r[:4]), int(r[4:6]), int(r[6:8]))
            x, y = (int(r[17:23])+18000)%36000-18000, int(r[12:17])
        except ValueError:
            continue
        log = r[297:327].decode("latin1").strip()
        wind = int(r[46:49]) if r[46:49].strip().isdigit() else None
        source[log,x,y].append((date,wind))
        locations.add((x,y))

def xy(x,y):
    return (round(x*100)+18000)%36000-18000, round(y*100)

def table(name):
    with open("data/"+name+".csv", encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

logs = {r["record"]:r["cliwoc_logbook_id"] for r in table("logbooks")}
routes = json.loads(Path("data/passages.geojson").read_bytes())["features"]
positions = missing = ambiguous = 0
cells = collections.defaultdict(list)
for p,f in zip(table("passages"),routes,strict=True):
    if str(f["properties"]["passage"]) != p["passage"]:
        raise ValueError("Passage order mismatch")
    log = logs[p["record"]]
    prev=""
    for x,y in f["geometry"]["coordinates"]:
        u,v = xy(x,y)
        matches = [r for r in source.get((log,u,v),[]) if p["start"] <= r[0] <= p["end"]]
        positions += 1
        if not matches:
            missing += 1
            continue
        if len(matches)>1:
            ambiguous += 1
        date,wd = next((r for r in sorted(matches,key=lambda q:q[0]) if r[0]>prev),matches[0])
        prev=date
        if wd and 1<=wd<=360:
            month = int(date[5:7])
            for season in ("all","djf" if month in (12,1,2) else "jja" if month in (6,7,8) else None):
                if season:
                    cells[season,u//500*5+2.5,v//500*5+2.5].append(math.radians(wd))
print("Routes, vertices, missing, multiple candidates:",len(routes),positions,missing,ambiguous)
if len(sys.argv)>2:
    lanes = json.loads(Path(sys.argv[2]).read_bytes())["lanes"]
    points = [xy(x,y) for r in lanes for x,y in r["c"]]
    print("Lanes, vertices, missing coordinates:",len(lanes),len(points),sum(p not in locations for p in points))
# Sensitivity check only. Chronological matching may be ambiguous at repeated positions.
wind = json.loads(Path("data/wind_arrows.json").read_bytes())
for season,values in wind.items():
    ok=0
    for x,y,d,s,count,*extra in values:
        angles=cells[season,x,y]
        if len(angles)!=count:
            continue
        a,b=sum(map(math.sin,angles)),sum(map(math.cos,angles))
        if round(math.degrees(math.atan2(a,b))%360,1)==d and round(math.hypot(a,b)/count,3)==s:
            ok+=1
    print("Chronological direction, steadiness and count",season,ok,len(values))
