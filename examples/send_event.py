"""Example authorized provider adapter; posts a normalized event, not a live fetcher."""
import argparse, json, urllib.request
p=argparse.ArgumentParser(); p.add_argument('id'); p.add_argument('outcome',choices=['0','1','2','3','4','6','W','WD','NB']); p.add_argument('--dismissal',choices=['bowled','caught','lbw','run_out']); a=p.parse_args()
body={'id':a.id,'outcome':a.outcome}
if a.dismissal: body['dismissal']=a.dismissal
req=urllib.request.Request('http://127.0.0.1:8766/api/ball',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
with urllib.request.urlopen(req) as r: print(r.read().decode())
