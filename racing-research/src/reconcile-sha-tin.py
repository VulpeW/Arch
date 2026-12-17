import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

out = Path(__file__).resolve().parent
backup = Path(sys.argv[1])
data = backup / "data"
posts = "12:30 13:00 13:30 14:15 15:05 15:35 16:05 16:40 17:15 17:50 18:25".split()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def time(value):
    return datetime.fromisoformat(value)


def identity(number, name):
    return int(number), " ".join(name.upper().split())


def price(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


local = [json.loads(line) for line in (out / "odds-2026-11-22-ST.jsonl").read_text().splitlines()]
snapshots = defaultdict(list)
for event in local:
    event["collector"] = "codex_windows"
    if event["kind"] == "snapshot":
        snapshots[event["race"]].append(event)

runner_map = {(int(r["race_no"]), int(r["horse_no"])): r for r in rows(data / "runners.csv")}
backup = []
comparison = []
for line in (data / "browser_snapshots.jsonl").read_text(encoding="utf-8-sig").splitlines():
    src = json.loads(line)
    race = src["race"]
    when = src["observed_at_utc"]
    post = time(f"2026-11-22T{posts[race-1]}:00+08:00")
    horses = [dict(zip(("number", "horse", "win", "place"), runner)) for runner in src["runners"]]
    for horse in horses:
        runner = runner_map.get((race, int(horse["number"])))
        if runner and identity(horse["number"], horse["horse"]) == identity(runner["horse_no"], runner["horse"]):
            horse.update(jockey=runner["jockey"], trainer=runner["trainer"], horseId=runner["horse_id"])
    candidates = snapshots[race]
    nearest = min(candidates, key=lambda e: abs(time(e["observedAt"]) - time(when)), default=None)
    gap = abs((time(nearest["observedAt"]) - time(when)).total_seconds()) if nearest else None
    matches = Counter()
    if nearest:
        local_horses = {identity(h["number"], h["horse"]): h for h in nearest["horses"] if h["number"].isdigit()}
        for horse in horses:
            match = local_horses.get(identity(horse["number"], horse["horse"]))
            if not match:
                matches["unmatched_runner"] += 1
                continue
            for pool in ("win", "place"):
                a, b = price(horse[pool]), price(match[pool])
                if a is not None and b is not None:
                    matches["equal" if a == b else "different"] += 1
    comparison.append(dict(race=race, backup_time=when, local_time=nearest["observedAt"] if nearest else None,
                           gap_seconds=gap, **matches))
    backup.append(dict(kind="snapshot", collector="backup_browser", race=race, observedAt=when,
                       url=src["source"], displayedUpdate=src.get("displayed_update_literal"),
                       preScheduledPost=time(when) < post, phase=src.get("phase"),
                       winControlsAllDisabled=src.get("win_controls_all_disabled"), horses=horses,
                       meeting="2026-11-22", venue="ST"))

api = rows(data / "api_observations.csv")
for race in (1, 11):
    for runner in rows(backup / f"sha-tin-race-{race}.csv"):
        for column, pool in (("win", "WINPre"), ("place", "PLAPre")):
            if runner[f"morning_{column}"]:
                api.append(dict(race_no=race, horse_no=runner["horse_no"], pool=pool,
                                displayed_odds=runner[f"morning_{column}"],
                                odds_update_hkt=runner[f"morning_{column}_source_time_hkt"]))
for quote in api:
    race = int(quote["race_no"])
    runner = runner_map.get((race, int(quote["horse_no"])), {})
    captured = quote.get("captured_utc")
    backup.append(dict(kind="pool_quote", collector="backup_api", race=race,
                       observedAt=captured, meeting="2026-11-22", venue="ST",
                       horse=runner.get("horse"), horseId=runner.get("horse_id"), **quote))

events = sorted(local + backup, key=lambda e: time(e.get("observedAt") or e["odds_update_hkt"]))
target = out / "odds-2026-11-22-ST-reconciled.jsonl"
with target.open("w", encoding="utf-8") as handle:
    for event in events:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")
browser_counts = Counter(e["race"] for e in backup if e["collector"] == "backup_browser")
audit = dict(local_records=len(local), backup_records=len(backup), reconciled_records=len(events),
             coverage=[dict(race=r, local=len(snapshots[r]), backup_browser=browser_counts[r])
                       for r in range(1, 12)], nearest_browser_comparisons=comparison)
(out / "odds-2026-11-22-ST-reconciliation-audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
print(json.dumps(audit))
