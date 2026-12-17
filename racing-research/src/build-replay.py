"""Rebuild the static replay from the public archive. Python 3.10+."""
import datetime as dt
import json
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parents[2]
posts = "18:40 19:10 19:40 20:10 20:40 21:10 21:45 22:15 22:50".split()
start = dt.datetime.fromisoformat("2026-11-18T00:00:00+08:00")
races = []
with ZipFile(root / "racing-research/data-and-process.zip") as archive:
    records = [json.loads(line) for line in archive.read("data/odds-observations.jsonl").splitlines()]
for race, post in enumerate(posts, 1):
    end = int(post[:2])*3600 + int(post[3:])*60
    frames = []
    names = None
    for row in records:
        if row.get("race") != race or row["kind"] not in ("change","heartbeat"):
            continue
        stamp = dt.datetime.fromisoformat(row["observedAt"].replace("Z","+00:00"))
        t = round((stamp-start).total_seconds(),3)
        horses = sorted(row["horses"],key=lambda h:int(h["number"]))
        if t > end or len(horses)!=12 or any(not h["win"] for h in horses):
            continue
        roster = [h["horse"].title().replace("'S ","'s ") for h in horses]
        assert names in (None,roster) and [int(h["number"]) for h in horses]==list(range(1,13))
        names = roster
        odds = [float(h["win"]) for h in horses]
        assert min(odds)>0
        frames.append([t,*odds])
    frames.sort()
    print(race,len(frames),end-frames[-1][0],[(round(a[0]-end),round(b[0]-end)) for a,b in zip(frames,frames[1:]) if b[0]-a[0]>120])
    races.append(dict(end=end,names=names,frames=frames))
(root/"docs").mkdir(exist_ok=True)
(root/"docs/quotes.js").write_text("const meetings="+json.dumps(races,separators=(",",":"))+";\n",encoding="utf8")
