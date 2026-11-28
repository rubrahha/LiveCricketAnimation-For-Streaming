"""Local-only cricket broadcast controller; Python 3.10+, no dependencies."""
import argparse, json, random, threading, time, uuid, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from live_feed import LiveFeed

ROOT = Path(__file__).resolve().parent
OUTCOMES = ('0','1','2','3','4','6','W','WD','NB')
LABELS = {'0':'DOT BALL','1':'SINGLE','2':'TWO RUNS','3':'THREE RUNS','4':'FOUR','6':'SIX','W':'WICKET','WD':'WIDE','NB':'NO BALL'}
DEFAULT = {'team_a':'Mumbai Meteors','team_b':'Delhi Falcons','short_a':'MUM','short_b':'DEL','overs':20,'brand':'CRICLIVE STUDIO','language':'en','voice':False,'camera':'auto','interval':9,'theme':'cyan','roster_a':'','roster_b':''}

def over(n): return f'{n//6}.{n%6}'
def player(n): return {'name':n,'runs':0,'balls':0,'fours':0,'sixes':0}
class Match:
    def __init__(self):
        self.lock = threading.RLock(); self.config=DEFAULT.copy(); self.reset()
    def reset(self, config=None):
        with self.lock:
            if config:
                self.config.update(config)
            self.epoch=uuid.uuid4().hex; self.seq=0; self.events=[]; self.ids={}; self.mode='manual'; self.innings=1; self.target=None; self.first=None; self.result=''; self.last=None; self.next_at=0; self.init_innings()
    def init_innings(self):
        self.runs=self.wickets=self.balls=self.extras=0; self.recent=[]; self.history=[]; self.fow=[]; self.batter_index=2; self.striker=0; self.non=1; names=[n.strip() for n in self.config['roster_a' if self.innings==1 else 'roster_b'].split(',') if n.strip()]; other=[n.strip() for n in self.config['roster_b' if self.innings==1 else 'roster_a'].split(',') if n.strip()]; self.players=[player(names[i] if i<len(names) else f'Batter {i+1}') for i in range(11)]; self.bowlers=[{'name':other[-(i+1)] if i<len(other) else f'Bowler {i+1}','balls':0,'runs':0,'wickets':0} for i in range(5)]; self.bowler=0; self.status='playing'; self.last=None; self.next_at=0
    def team(self): return self.config['team_a' if self.innings==1 else 'team_b']
    def snapshot(self):
        return {'epoch':self.epoch,'seq':self.seq,'config':self.config.copy(),'mode':self.mode,'innings':self.innings,'team':self.team(),'bat_short':self.config['short_a' if self.innings==1 else 'short_b'],'bowl_short':self.config['short_b' if self.innings==1 else 'short_a'],'runs':self.runs,'wickets':self.wickets,'balls':self.balls,'overs':over(self.balls),'extras':self.extras,'crr':round(self.runs*6/self.balls,2) if self.balls else 0,'target':self.target,'needed':max(0,self.target-self.runs) if self.target is not None else None,'remaining':max(0,self.config['overs']*6-self.balls),'rrr':round(max(0,self.target-self.runs)*6/(self.config['overs']*6-self.balls),2) if self.target is not None and self.balls<self.config['overs']*6 else None,'striker':self.players[self.striker].copy(),'non_striker':self.players[self.non].copy(),'bowler':dict(self.bowlers[self.bowler],overs=over(self.bowlers[self.bowler]['balls'])),'players':[p.copy() for p in self.players[:self.batter_index]],'recent':self.recent[-12:],'history':self.history[-120:],'fow':self.fow.copy(),'status':self.status,'result':self.result,'first':self.first,'last':self.last}
    def ball(self, outcome, event_id=None, dismissal=None):
        with self.lock:
            if outcome not in OUTCOMES: raise ValueError('Unknown outcome')
            if event_id is not None:
                if not isinstance(event_id,str) or not event_id or len(event_id)>128: raise ValueError('id must be a nonempty string, max 128 chars')
                if event_id in self.ids: return {'duplicate':True,'seq':self.ids[event_id]}
            if self.status!='playing': raise ValueError('Innings has finished. Start next innings or reset.')
            if self.mode=='external' and event_id is None: raise ValueError('External mode requires provider event id')
            if self.mode!='external' and event_id is not None: raise ValueError('Set mode to external first')
            if dismissal not in (None,'bowled','caught','lbw','run_out'): raise ValueError('Invalid dismissal')
            if outcome!='W' and dismissal is not None: raise ValueError('dismissal requires W')
            bat=self.players[self.striker]; bowl=self.bowlers[self.bowler]; batter=bat['name']; bowler=bowl['name']; legal=outcome not in ('WD','NB'); r=int(outcome) if outcome.isdigit() else int(not legal); dismissal=(dismissal or 'bowled') if outcome=='W' else None
            self.runs+=r; bowl['runs']+=r
            if legal: self.balls+=1; bat['balls']+=1; bowl['balls']+=1
            else: self.extras+=r
            if outcome.isdigit():
                bat['runs']+=r; bat['fours']+=int(r==4); bat['sixes']+=int(r==6)
                if r%2: self.striker,self.non=self.non,self.striker
            elif outcome=='W':
                self.wickets+=1; bowl['wickets']+=int(dismissal!='run_out'); self.fow.append(f'{self.runs}/{self.wickets} ({over(self.balls)})')
                if self.batter_index<11: self.striker=self.batter_index; self.batter_index+=1
            self.recent.append(outcome); self.history.append({'over':over(self.balls),'outcome':outcome,'score':self.runs,'wickets':self.wickets,'batter':batter,'bowler':bowler})
            self.seq+=1
            en={'0':'No run.','1':'A single taken.','2':'Two runs added.','3':'Three runs taken.','4':'Four! The ball reaches the boundary.','6':'Six! Over the boundary.','W':f'Wicket! {batter} is out ({dismissal.replace("_"," ") if dismissal else ""}).','WD':'Wide ball. One extra.','NB':'No ball. One extra.'}[outcome]
            hi={'0':'कोई रन नहीं।','1':'एक रन।','2':'दो रन।','3':'तीन रन।','4':'चौका! चार रन।','6':'छक्का! छह रन।','W':'विकेट! बल्लेबाज़ आउट।','WD':'वाइड गेंद। एक अतिरिक्त रन।','NB':'नो बॉल। एक अतिरिक्त रन।'}[outcome]
            ev={'seq':self.seq,'outcome':outcome,'label':LABELS[outcome],'dismissal':dismissal,'commentary':en,'commentary_hi':hi,'batter':batter,'bowler':bowler,'over':over(self.balls),'score':f'{self.runs}/{self.wickets}','innings':self.innings,'at':time.time()}; self.last=ev
            if self.innings==2 and self.runs>=self.target: self.status='complete'; self.result=f'{self.team()} win by {10-self.wickets} wickets'
            elif self.wickets>=10 or self.balls>=self.config['overs']*6:
                if self.innings==1: self.status='break'; self.first={'team':self.team(),'runs':self.runs,'wickets':self.wickets,'overs':over(self.balls)}; self.target=self.runs+1
                else:
                    self.status='complete'; self.result='Match tied' if self.runs==self.target-1 else f"{self.config['team_a']} win by {self.target-1-self.runs} runs"
            if legal and self.balls%6==0 and self.status=='playing': self.striker,self.non=self.non,self.striker; self.bowler=(self.bowler+1)%len(self.bowlers)
            if self.status!='playing': self.mode='manual'
            self.events.append(ev); self.events=self.events[-300:]
            if event_id is not None: self.ids[event_id]=self.seq
            self.next_at=time.monotonic()+self.config['interval']; return ev
    def next_innings(self):
        with self.lock:
            if self.status!='break': raise ValueError('No innings break')
            self.innings=2; self.init_innings(); self.mode='manual'
    def configure(self, data):
        clean={}
        for k,v in data.items():
            if k in ('team_a','team_b','short_a','short_b','brand'):
                if not isinstance(v,str) or not v.strip() or len(v)> (5 if k.startswith('short') else 45): raise ValueError(f'Invalid {k}')
                clean[k]=v.strip()
            elif k in ('roster_a','roster_b'):
                if not isinstance(v,str) or len(v)>440 or len([n for n in v.split(',') if n.strip()])>11 or any(len(n.strip())>40 for n in v.split(',')): raise ValueError(f'Invalid {k}')
                clean[k]=v.strip()
            elif k in ('overs','interval'):
                if type(v) is not int or not (1<=v<=50 if k=='overs' else 5<=v<=60): raise ValueError(f'Invalid {k}')
                clean[k]=v
            elif k=='voice' and type(v) is bool: clean[k]=v
            elif k=='language' and v in ('en','hi'): clean[k]=v
            elif k=='camera' and v in ('auto','broadcast','bowler','aerial'): clean[k]=v
            elif k=='theme' and v in ('cyan','gold','purple'): clean[k]=v
            else: raise ValueError(f'Invalid setting: {k}')
        return clean
    def mode_set(self, mode):
        with self.lock:
            if mode not in ('manual','demo','external'): raise ValueError('Invalid mode')
            if self.status!='playing' and mode!='manual': raise ValueError('Match not playing')
            self.mode=mode; self.next_at=time.monotonic()+.5
    def loop(self):
        while True:
            time.sleep(.2)
            with self.lock:
                if self.mode=='demo' and self.status=='playing' and time.monotonic()>=self.next_at:
                    self.ball(random.choices(OUTCOMES,[30,30,12,2,13,7,4,1,1])[0])

MATCH=Match()
LIVE=LiveFeed()
FILES={'/live':'live.html','/live.js':'live.js','/':'admin.html','/admin':'admin.html','/broadcast':'broadcast.html','/strip':'broadcast.html','/style.css':'style.css','/admin.js':'admin.js','/broadcast.js':'broadcast.js','/stadium.js':'stadium.js'}
class Handler(BaseHTTPRequestHandler):
    def send_json(self, value, status=200):
        self.send_bytes(json.dumps(value,ensure_ascii=False).encode(), 'application/json; charset=utf-8',status)
    def send_bytes(self, content, typ, status=200):
        self.send_response(status); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(content))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.end_headers(); self.wfile.write(content)
    def do_GET(self):
        u=urlparse(self.path)
        if u.path=='/api/live':
            with MATCH.lock: return self.send_json(LIVE.snapshot())
        if u.path=='/api/state':
            try: since=int(parse_qs(u.query).get('since',['0'])[0])
            except ValueError: return self.send_json({'error':'invalid since'},400)
            with MATCH.lock: return self.send_json({'state':MATCH.snapshot(),'events':[e for e in MATCH.events if e['seq']>since]})
        if u.path=='/health': return self.send_json({'ok':True,'mode':MATCH.mode})
        if u.path in FILES:
            f=ROOT/'web'/FILES[u.path]; typ={'.html':'text/html','.css':'text/css','.js':'text/javascript'}[f.suffix]; return self.send_bytes(f.read_bytes(),typ+'; charset=utf-8')
        self.send_json({'error':'not found'},404)
    def do_POST(self):
        # Browser cross-origin writes rejected; local provider scripts may omit Origin.
        origin=self.headers.get('Origin'); host=self.headers.get('Host','')
        if origin and origin!=f'http://{host}': return self.send_json({'error':'cross-origin request rejected'},403)
        if not self.headers.get('Content-Type','').startswith('application/json'): return self.send_json({'error':'JSON required'},415)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=65536: raise ValueError('Invalid request size')
            d=json.loads(self.rfile.read(n));
            if not isinstance(d,dict): raise ValueError('JSON object required')
            with MATCH.lock:
                path=urlparse(self.path).path
                if path=='/api/live':
                    LIVE.update(d); return self.send_json({'ok':True,'live':LIVE.snapshot()})
                elif path=='/api/live/error':
                    LIVE.error=str(d.get('error','Feed paused'))[:180]; return self.send_json({'ok':True})
                elif path=='/api/ball':
                    if MATCH.mode=='demo': raise ValueError('Pause demo before manual input')
                    result=MATCH.ball(d.get('outcome'),d.get('id'),d.get('dismissal'))
                elif path=='/api/mode': MATCH.mode_set(d.get('mode')); result={}
                elif path=='/api/reset': MATCH.reset(MATCH.configure(d)); result={}
                elif path=='/api/settings':
                    clean=MATCH.configure(d)
                    if set(clean)&{'overs','team_a','team_b','short_a','short_b','roster_a','roster_b'}: raise ValueError('Reset required to change match details')
                    MATCH.config.update(clean); result={}
                elif path=='/api/innings': MATCH.next_innings(); result={}
                else: return self.send_json({'error':'not found'},404)
                return self.send_json({'ok':True,'result':result,'state':MATCH.snapshot()})
        except (ValueError,TypeError,KeyError) as e: return self.send_json({'error':str(e)},400)
    def log_message(self,fmt,*args):
        if '/api/state' not in self.path and '/api/live' not in self.path: super().log_message(fmt,*args)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--port',type=int,default=8766); args=ap.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler); threading.Thread(target=MATCH.loop,daemon=True).start(); print(f'CricLive Studio: http://127.0.0.1:{args.port}/admin\nOBS: http://127.0.0.1:{args.port}/broadcast',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__': main()
