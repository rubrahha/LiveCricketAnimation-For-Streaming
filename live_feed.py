"""Independent authoritative score snapshots. Never infer deliveries from score changes."""
import math, time

def normalize(data):
    if not isinstance(data, dict): raise ValueError('Invalid match data')
    def txt(x, limit=250):
        if not isinstance(x,str): return ''
        return x[:limit]
    mid=txt(data.get('id'),100)
    if not mid: raise ValueError('Missing match id')
    teams=data.get('teams',[])
    if not isinstance(teams,list) or len(teams)!=2 or not all(isinstance(x,str) and x.strip() for x in teams): raise ValueError('Expected two team names')
    scores=[]
    rows=data.get('score') or []
    if not isinstance(rows,list): raise ValueError('Invalid score list')
    for row in rows:
        if not isinstance(row,dict): raise ValueError('Invalid innings')
        r,w,o=row.get('r'),row.get('w'),row.get('o')
        if type(r) is not int or r<0 or type(w) is not int or not 0<=w<=10: raise ValueError('Invalid runs/wickets')
        if type(o) not in (int,float) or not math.isfinite(o) or o<0: raise ValueError('Invalid overs')
        n=round(o*10)
        if abs(o*10-n)>1e-6 or n%10>5: raise ValueError('Invalid cricket over notation')
        inning=txt(row.get('inning'),160)
        if not inning: raise ValueError('Missing innings label')
        scores.append({'inning':inning,'runs':r,'wickets':w,'overs':f'{n//10}.{n%10}'})
    return {'id':mid,'name':txt(data.get('name')),'teams':[txt(x,100) for x in teams], 'venue':txt(data.get('venue')), 'status':txt(data.get('status')),'matchType':txt(data.get('matchType'),20),'started':data.get('matchStarted') is True,'ended':data.get('matchEnded') is True,'scores':scores}

class LiveFeed:
    def __init__(self): self.data=None; self.updated=0; self.interval=180; self.revision=0; self.change=''; self.error=''; self.quota=None
    def update(self,payload):
        data=normalize(payload.get('data'))
        interval=payload.get('interval',180)
        if type(interval) is not int or not 60<=interval<=3600: raise ValueError('Invalid poll interval')
        quota=payload.get('quota')
        if quota is not None and (not isinstance(quota,dict) or any(type(quota.get(k)) is not int or quota[k]<0 for k in ('hitsToday','hitsLimit'))): raise ValueError('Invalid quota')
        if self.data!=data:
            self.change=''
            if self.data and self.data['id']==data['id']:
                if self.data['scores']!=data['scores']: self.change='SCORE UPDATED'
                if data['ended'] and not self.data['ended']: self.change='MATCH COMPLETE'
            self.revision+=1
        self.data=data; self.updated=time.time(); self.interval=interval; self.error=''; self.quota=quota
    def snapshot(self):
        age=round(max(0,time.time()-self.updated)) if self.data else None
        return {'data':self.data,'age':age,'revision':self.revision,'change':self.change,'error':self.error,'quota':self.quota,'stale':age is not None and age>self.interval*2+30 and not self.data['ended']}
