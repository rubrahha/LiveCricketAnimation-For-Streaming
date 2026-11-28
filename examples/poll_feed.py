"""Optional adapter for an authorized, normalized JSON delivery endpoint.
Run after selecting External feed. Feed returns {"events":[{"id":"...","outcome":"4"}]}.
Only forward ordered new deliveries for the currently configured innings.
"""
import argparse, json, os, time, urllib.request, urllib.error
from urllib.parse import urlparse
p=argparse.ArgumentParser(); p.add_argument('url'); p.add_argument('--interval',type=int,default=10); p.add_argument('--include-existing',action='store_true',help='Send the first fetched batch too (otherwise start after current feed history)'); a=p.parse_args()
if urlparse(a.url).scheme not in ('http','https'): p.error('HTTP(S) URL required')
if a.interval<5: p.error('interval must be at least 5 seconds')
local='http://127.0.0.1:8766'; seen=set(); first=True; epoch=None

def read(url, headers=None, body=None):
    req=urllib.request.Request(url,headers=headers or {},data=body)
    with urllib.request.urlopen(req,timeout=12) as r:
        raw=r.read(2_000_001)
        if len(raw)>2_000_000: raise ValueError('Feed too large')
        return json.loads(raw)
while True:
    try:
        s=read(local+'/api/state?since=999999999')['state']
        if s['mode']!='external' or s['status']!='playing': raise RuntimeError('Select External feed for an active innings')
        if epoch is not None and epoch!=s['epoch']: raise SystemExit('Match reset detected: restart adapter for the new match')
        epoch=s['epoch']; headers={'Accept':'application/json'}
        if os.getenv('CRIC_FEED_TOKEN'): headers['Authorization']='Bearer '+os.environ['CRIC_FEED_TOKEN']
        rows=read(a.url,headers)['events'];
        if not isinstance(rows,list): raise ValueError('events must be an array')
        for event in rows:
            key=event['id'];
            if not isinstance(key,str) or not key: raise ValueError('Event id must be a nonempty string')
            if key in seen: continue
            if not first or a.include_existing:
                packet={k:event[k] for k in ('id','outcome','dismissal') if k in event}
                read(local+'/api/ball',{'Content-Type':'application/json'},json.dumps(packet).encode()); print('Accepted',key,packet['outcome'],flush=True)
            seen.add(key)
        first=False
    except (OSError,ValueError,KeyError,TypeError,RuntimeError) as e: print('Feed paused/error:',e,flush=True)
    time.sleep(a.interval)
