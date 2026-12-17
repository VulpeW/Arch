from pathlib import Path
from collections import defaultdict
import csv, json

root=Path(__file__).resolve().parent
def read(name): return list(csv.DictReader((root/name).open(newline='')))
observations=read('api_observations.csv')
runners=read('runners.csv')
for race in ('1','11'):
    pre=json.loads((root/f'hkjc-pre-pools-r{race}.json').read_text())['data']['raceMeetings'][0]['pmPools']
    pre={p['oddsType']:p for p in pre}
    assert {'WINPre','PLAPre'} == set(pre)
    by_snap=defaultdict(dict)
    for row in observations:
        if row['race_no']==race:
            by_snap[row['captured_utc']][row['pool'],int(row['horse_no'])]=row
    valid=[(ts,d) for ts,d in sorted(by_snap.items()) if all((p,h) in d for p in ('WIN','PLA') for h in range(1,15))]
    closed=next(((ts,d) for ts,d in valid if all(o['pool_status']=='CLOSED' and o['sell_status']=='STOP_SELL' for o in d.values())),None)
    opened=[(ts,d) for ts,d in valid if all(o['sell_status']=='START_SELL' for o in d.values()) and (closed is None or ts<closed[0])]
    last_open=opened[-1] if opened else None
    out=[]
    for runner in runners:
        if runner['race_no']!=race: continue
        h=int(runner['horse_no'])
        row=dict(runner)
        for pool in ('WIN','PLA'):
            name={'WIN':'win','PLA':'place'}[pool]
            p=pre[pool+'Pre']
            row['morning_'+name]=next((o['oddsValue'] for o in p['oddsNodes'] if int(o['combString'])==h),'')
            row['morning_'+name+'_source_time_hkt']=p['oddsLastUpdateTime']
            for label,snapshot in [('last_observed_open',last_open),('closed_pool',closed)]:
                record=snapshot[1].get((pool,h),{}) if snapshot else {}
                row[label+'_'+name]=record.get('displayed_odds','')
                row[label+'_'+name+'_source_time_hkt']=record.get('odds_update_hkt','')
                row[label+'_'+name+'_captured_hkt']=record.get('captured_hkt','')
        out.append(row)
    assert len(out)==14
    with (root/f'sha-tin-race-{race}.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print(f'Race {race}: {len(out)} runners; latest open:',last_open and last_open[0],'; first observed closed:',closed and closed[0])
