from pathlib import Path
from datetime import datetime, timezone
import argparse, csv, json, subprocess, time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
API = 'https://info.cld.hkjc.com/graphql/base-get/'
DATE = '2026-11-22'
TZ = ZoneInfo('Asia/Hong_Kong')
STEM = 'hkjc_race'
QUERY = (ROOT / 'pools.graphql').read_text()
FIELDS = ['race_date','course','race_no','pool','horse_no','displayed_odds','pool_status','sell_status','odds_update_hkt','pool_update_hkt','captured_hkt','captured_utc']
ALL = ROOT/'api_observations.csv'
RAW = ROOT/'raw'

def fetch(race):
    variables = json.dumps({'date':DATE,'venueCode':'ST','oddsTypes':['WIN','PLA'],'raceNo':race}, separators=(',',':'))
    return json.loads(subprocess.check_output(['curl','-fsSG','--compressed','--max-time','12',
        '-H','Origin: https://bet.hkjc.com','-H','Content-Type: application/json',
        '--data-urlencode','query='+QUERY,'--data-urlencode','variables='+variables,API]))

def save(race, data, cap):
    pools = data['data']['raceMeetings'][0]['pmPools']
    if {p['oddsType'] for p in pools} != {'WIN','PLA'}:
        raise ValueError('both target pools required')
    rows = []
    for p in pools:
        if p['leg']['races'] != [race] or not p['id'].startswith('MTG_20261122_'):
            raise ValueError('unexpected race metadata')
        if not p['oddsNodes']:
            raise ValueError('empty odds')
        for o in p['oddsNodes']:
            rows.append([DATE,'ST',race,p['oddsType'],o['combString'],o['oddsValue'],p['status'],p['sellStatus'],
                p['oddsLastUpdateTime'],p['lastUpdateTime'],cap.astimezone(TZ).isoformat(timespec='milliseconds'),cap.isoformat(timespec='milliseconds')])
    RAW.mkdir(exist_ok=True)
    target = RAW / f'{STEM}{race}_{cap.strftime("%Y%m%dT%H%M%S_%fZ")}.json'
    target.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
    with ALL.open('a',newline='') as f:
        writer = csv.writer(f)
        if f.tell() == 0:
            writer.writerow(FIELDS)
        writer.writerows(rows)
    print(cap.isoformat(),race,len(rows),[(p['oddsType'],p['sellStatus'],p['oddsLastUpdateTime']) for p in pools],flush=True)
    return all(p['sellStatus']=='STOP_SELL' for p in pools)

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--race',type=int,choices=[1,11],default=11)
    parser.add_argument('--once',action='store_true')
    args=parser.parse_args()
    end=datetime.fromisoformat(DATE+'T18:33:00+08:00')
    off=datetime.fromisoformat(DATE+'T18:25:00+08:00')
    while True:
        started = datetime.now(timezone.utc)
        try:
            closed = save(args.race,fetch(args.race),datetime.now(timezone.utc))
            if args.once or (closed and started > off.replace(hour=18,minute=15)):
                break
        except Exception as e:
            print(datetime.now(timezone.utc).isoformat(),'ERROR',repr(e),flush=True)
            if args.once:
                raise
        if datetime.now(timezone.utc)>=end:
            break
        remaining=(off-datetime.now(timezone.utc)).total_seconds()
        time.sleep(15 if remaining<=300 else 60 if remaining<=1200 else 120)
