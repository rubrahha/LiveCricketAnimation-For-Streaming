"""CricketData snapshot connector. Python stdlib only; key never stored or printed."""
import argparse, getpass, json, time, sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from live_feed import normalize

def read_json(req):
    with urlopen(req,timeout=30) as response: return json.load(response)

def provider(endpoint,key,**params):
    result=read_json('https://api.cricapi.com/v1/'+endpoint+'?'+urlencode({'apikey':key,**params}))
    if result.get('status')!='success': raise RuntimeError('Provider rejected request; check key or quota.')
    return result

def quota_of(result):
    i=result.get('info') or {}
    if all(type(i.get(k)) is int and i[k]>=0 for k in ('hitsToday','hitsLimit')): return {k:i[k] for k in ('hitsToday','hitsLimit')}
    return None

def local(path,payload):
    return read_json(Request('http://127.0.0.1:8766'+path,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST'))

def main():
    p=argparse.ArgumentParser();p.add_argument('--match');p.add_argument('--interval',type=int,default=180);p.add_argument('--max-polls',type=int,default=30);p.add_argument('--once',action='store_true');a=p.parse_args()
    if not 60<=a.interval<=3600 or not 1<=a.max_polls<=100: p.error('interval 60-3600; max-polls 1-100')
    try: read_json('http://127.0.0.1:8766/api/live')
    except Exception: print('Start CricLive v0.2 first.');return 1
    key=getpass.getpass('CricketData API key (hidden): ').strip()
    if not key: print('No key entered.');return 1
    try:
        mid=a.match
        if not mid:
            r=provider('currentMatches',key,offset=0);q=quota_of(r)
            if q and q['hitsToday']>=q['hitsLimit']: raise RuntimeError('Quota exhausted.')
            matches=[x for x in r.get('data',[]) if isinstance(x,dict) and x.get('id') and x.get('matchStarted') and not x.get('matchEnded')]
            if not matches: print('No ongoing matches on first API page. Use --match ID to select another match.');return 0
            for i,m in enumerate(matches,1): print(f"{i}. {m.get('name')} | {m.get('status','')}")
            choice=int(input('Select match number: '))
            if not 1<=choice<=len(matches): raise ValueError('Invalid match selection')
            mid=matches[choice-1]['id']
        for i in range(1 if a.once else a.max_polls):
            r=provider('match_info',key,id=mid);d=r['data'];normalized=normalize(d)
            if normalized['id']!=mid: raise RuntimeError('Unexpected match ID')
            q=quota_of(r);local('/api/live',{'data':d,'interval':a.interval,'quota':q});print(f"{normalized['name']} | {normalized['status']} | {normalized['scores']}",flush=True)
            if q: print(f"Daily hits: {q['hitsToday']}/{q['hitsLimit']}",flush=True)
            if normalized['ended']: print('Match complete.');return 0
            if not q: print('Quota unknown; stopping to avoid uncontrolled usage.');break
            if q['hitsToday']>=q['hitsLimit']: print('Quota exhausted.');break
            if not a.once and i+1<a.max_polls: time.sleep(a.interval)
        local('/api/live/error',{'error':'Connector stopped; last fetched score shown.'});return 0
    except KeyboardInterrupt:
        try: local('/api/live/error',{'error':'Connector stopped by operator.'})
        except Exception: pass
        return 0
    except Exception as e:
        # Do not expose URL or exception text that could include key.
        print('Connection stopped: '+type(e).__name__+'. Check provider, local server, and quota.')
        try: local('/api/live/error',{'error':'Connection failed; last fetched score shown.'})
        except Exception: pass
        return 1
if __name__=='__main__': sys.exit(main())
