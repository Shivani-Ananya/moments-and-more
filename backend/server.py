"""Moments & More API. Python standard library, SQLite, same-origin cookie sessions."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import sqlite3, json, os, secrets, hashlib, hmac, time, mimetypes, base64, re, random, sys, threading, signal
from urllib.parse import urlsplit, unquote
from http.cookies import SimpleCookie
sys.path.insert(0, str(Path(__file__).resolve().parent))
import db as db_mod
import storage as storage_mod

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("MOMENTS_DATA", ROOT/"backend"/"data"))
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA/"moments.sqlite3"
SESSION_TTL = 7*86400
MAX_BODY = 12*1024*1024
CATALOG = json.loads((ROOT/"backend"/"catalog.json").read_text(encoding="utf-8"))
IDEA_IDS = {x["id"] for x in CATALOG["ideas"]}
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE COLLATE NOCASE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, avatar TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,name TEXT NOT NULL,type TEXT NOT NULL,date TEXT NOT NULL,time TEXT DEFAULT '',venue TEXT DEFAULT '',theme TEXT DEFAULT '',palette TEXT DEFAULT '',budget REAL DEFAULT 0,guest_target INTEGER DEFAULT 0,description TEXT DEFAULT '',photo TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS boards(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,event_id TEXT REFERENCES events(id) ON DELETE CASCADE,name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS saved_ideas(id TEXT PRIMARY KEY,board_id TEXT NOT NULL REFERENCES boards(id) ON DELETE CASCADE,idea_id TEXT NOT NULL,UNIQUE(board_id,idea_id));
CREATE TABLE IF NOT EXISTS guests(id TEXT PRIMARY KEY,event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,name TEXT NOT NULL,email TEXT DEFAULT '',rsvp TEXT DEFAULT 'Pending',notes TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS tables(id TEXT PRIMARY KEY,event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,name TEXT NOT NULL,kind TEXT NOT NULL,capacity INTEGER NOT NULL,x REAL DEFAULT 20,y REAL DEFAULT 20,locked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS seats(guest_id TEXT PRIMARY KEY REFERENCES guests(id) ON DELETE CASCADE,table_id TEXT NOT NULL REFERENCES tables(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,name TEXT NOT NULL,done INTEGER DEFAULT 0,cost REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS invitations(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,event_id TEXT REFERENCES events(id) ON DELETE CASCADE,design TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS gift_lists(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,event_id TEXT REFERENCES events(id) ON DELETE CASCADE,name TEXT NOT NULL,kind TEXT DEFAULT 'Gift list',share_token TEXT UNIQUE,max_participants INTEGER DEFAULT 0,event_date TEXT DEFAULT '',category TEXT DEFAULT '',budget TEXT DEFAULT '',deadline TEXT DEFAULT '',description TEXT DEFAULT '',venue TEXT DEFAULT '',person TEXT DEFAULT '',status TEXT DEFAULT 'Open');
CREATE TABLE IF NOT EXISTS gifts(id TEXT PRIMARY KEY,list_id TEXT NOT NULL REFERENCES gift_lists(id) ON DELETE CASCADE,name TEXT NOT NULL,recipient TEXT DEFAULT '',price REAL DEFAULT 0,description TEXT DEFAULT '',image TEXT DEFAULT '',status TEXT DEFAULT 'Ideas',surprise INTEGER DEFAULT 0,quantity INTEGER DEFAULT 1,purchase_link TEXT DEFAULT '',priority TEXT DEFAULT 'Medium',reserved_by TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS contributions(id TEXT PRIMARY KEY,gift_id TEXT NOT NULL REFERENCES gifts(id) ON DELETE CASCADE,name TEXT NOT NULL,amount REAL NOT NULL);
CREATE TABLE IF NOT EXISTS participants(id TEXT PRIMARY KEY,list_id TEXT NOT NULL REFERENCES gift_lists(id) ON DELETE CASCADE,name TEXT NOT NULL,wishlist TEXT DEFAULT '',user_id TEXT DEFAULT '',phone TEXT DEFAULT '',email TEXT DEFAULT '',interests TEXT DEFAULT '',preferences TEXT DEFAULT '',avoid TEXT DEFAULT '',opt_in INTEGER DEFAULT 1,help_with TEXT DEFAULT '',idea TEXT DEFAULT '',contribution REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS assignments(giver_id TEXT PRIMARY KEY REFERENCES participants(id) ON DELETE CASCADE,recipient_id TEXT UNIQUE NOT NULL REFERENCES participants(id) ON DELETE CASCADE,CHECK(giver_id<>recipient_id));
CREATE TABLE IF NOT EXISTS event_categories(name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS event_themes(id TEXT PRIMARY KEY,details TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS invitation_templates(id TEXT PRIMARY KEY,details TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,message TEXT NOT NULL,created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS media(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,mime TEXT NOT NULL,data BLOB NOT NULL);
"""
def connect():
 return db_mod.connect(DB)
with connect() as c:
 if db_mod.get_backend()=="postgres":
  c.raw.execute((ROOT/"backend"/"migrations"/"001_initial_postgresql.sql").read_text(encoding="utf-8"))
 else:
  c.raw.executescript(SCHEMA);c.execute("PRAGMA journal_mode=WAL")
  c.execute("CREATE TABLE IF NOT EXISTS guest_groups(id TEXT PRIMARY KEY,event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,name TEXT NOT NULL,placement TEXT DEFAULT 'Prefer together')")
  for col_sql in [
   "ALTER TABLE participants ADD COLUMN user_id TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN phone TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN email TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN interests TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN preferences TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN avoid TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN opt_in INTEGER DEFAULT 1",
   "ALTER TABLE participants ADD COLUMN help_with TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN idea TEXT DEFAULT ''",
   "ALTER TABLE participants ADD COLUMN contribution REAL DEFAULT 0",
   "ALTER TABLE gift_lists ADD COLUMN max_participants INTEGER DEFAULT 0",
   "ALTER TABLE gift_lists ADD COLUMN event_date TEXT DEFAULT ''",
   "ALTER TABLE gift_lists ADD COLUMN category TEXT DEFAULT ''",
   "ALTER TABLE gift_lists ADD COLUMN budget TEXT DEFAULT ''",
   "ALTER TABLE gift_lists ADD COLUMN deadline TEXT DEFAULT ''",
   "ALTER TABLE gift_lists ADD COLUMN description TEXT DEFAULT ''",
   "ALTER TABLE gift_lists ADD COLUMN venue TEXT DEFAULT ''",
   "ALTER TABLE gift_lists ADD COLUMN person TEXT DEFAULT ''",
   "ALTER TABLE gift_lists ADD COLUMN status TEXT DEFAULT 'Open'",
   "ALTER TABLE gifts ADD COLUMN quantity INTEGER DEFAULT 1",
   "ALTER TABLE gifts ADD COLUMN purchase_link TEXT DEFAULT ''",
   "ALTER TABLE gifts ADD COLUMN priority TEXT DEFAULT 'Medium'",
   "ALTER TABLE gifts ADD COLUMN reserved_by TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN title TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN phone TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN category TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN group_name TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN side TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN relationship TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN dietary TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN accessibility TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN seating_pref TEXT DEFAULT ''",
   "ALTER TABLE guests ADD COLUMN locked INTEGER DEFAULT 0",
   "ALTER TABLE tables ADD COLUMN locked INTEGER DEFAULT 0",
   "ALTER TABLE media ADD COLUMN object_key TEXT DEFAULT ''",
  ]:
   try:c.execute(col_sql)
   except sqlite3.OperationalError:pass
 c.executemany("INSERT INTO event_categories VALUES(?) ON CONFLICT DO NOTHING",[(x,) for x in CATALOG["categories"]])
 c.executemany("INSERT INTO event_themes VALUES(?,?) ON CONFLICT(id) DO UPDATE SET details=excluded.details",[(x["id"],json.dumps(x)) for x in CATALOG["ideas"]])
 c.executemany("INSERT INTO invitation_templates VALUES(?,?) ON CONFLICT(id) DO UPDATE SET details=excluded.details",[(x["id"],json.dumps(x)) for x in CATALOG["templates"]])
RATE_LOCK=threading.Lock()
RATE_BUCKETS={}
def check_rate_limit(ip,key):
 limit=int(os.environ.get("RATE_LIMIT_MAX","30"));window=int(os.environ.get("RATE_LIMIT_WINDOW","60"))
 now=time.time();bucket_key=(ip,key)
 with RATE_LOCK:
  hits=[t for t in RATE_BUCKETS.get(bucket_key,[]) if now-t<window]
  if len(hits)>=limit:return False
  hits.append(now);RATE_BUCKETS[bucket_key]=hits
  return True
def log_json(level,request_id,method,path,status,duration_ms,error=None):
 rec={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"level":level,"request_id":request_id,"method":method,"path":path,"status":status,"duration_ms":round(duration_ms,2)}
 if error:rec["error"]=error
 print(json.dumps(rec),flush=True)
def uid(): return secrets.token_urlsafe(16)
def rows(c, sql, args=()): return [dict(r) for r in c.execute(sql,args)]
def one(c, sql, args=()):
 r=c.execute(sql,args).fetchone();return dict(r) if r else None
def password(p,salt=None):
 salt=salt or secrets.token_hex(16);return salt+":"+hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(salt),310000).hex()
def tokenhash(t): return hashlib.sha256(t.encode()).hexdigest()
class Error(Exception):
 def __init__(self,message,status=400): self.message=message;self.status=status
def require(x,msg="Not found",status=404):
 if not x: raise Error(msg,status)
 return x
def string(d,k,default="",limit=1000,required=False):
 v=d.get(k,default)
 if not isinstance(v,str) or len(v)>limit or (required and not v.strip()):raise Error("Invalid "+k)
 return v.strip()
def number(d,k,default=0,lo=0,hi=1e9,integer=False):
 v=d.get(k,default)
 try:
  if isinstance(v,bool):raise ValueError()
  v=float(v)
  if not lo<=v<=hi or (integer and v!=int(v)):raise ValueError()
  return int(v) if integer else v
 except (ValueError,TypeError,OverflowError):raise Error("Invalid "+k)
def choice(d,k,allowed,default):
 v=string(d,k,default)
 if v not in allowed:raise Error("Invalid "+k)
 return v
def event(c,u,e):return require(one(c,"SELECT * FROM events WHERE id=? AND user_id=?",(e,u)))
def glist(c,u,l):return require(one(c,"SELECT * FROM gift_lists WHERE id=? AND user_id=?",(l,u)))
def owned(c,table,id,u):
 return require(one(c,f"SELECT * FROM {table} WHERE id=? AND user_id=?",(id,u)))
def event_fields(d):
 date=string(d,"date",required=True,limit=10)
 try: __import__('datetime').date.fromisoformat(date)
 except ValueError:raise Error("Choose a valid date")
 return [string(d,"name",required=True,limit=150),string(d,"type",required=True,limit=80),date,string(d,"time",limit=20),string(d,"venue",limit=200),string(d,"theme",limit=100),string(d,"palette",limit=100),number(d,"budget"),number(d,"guest_target",hi=20000,integer=True),string(d,"description",limit=3000),string(d,"photo",limit=250)]
def validate_media(c,u,url):
 if not url:return
 if not url.startswith("/api/media/"): raise Error("Upload an image first")
 owned(c,'media',url.split('/')[-1],u)
def snapshot(c,u):
 es=rows(c,"SELECT * FROM events WHERE user_id=? ORDER BY date",(u,))
 bs=rows(c,"SELECT * FROM boards WHERE user_id=?",(u,))
 ls=rows(c,"SELECT * FROM gift_lists WHERE user_id=?",(u,))
 for e in es:
  eid=e['id']
  e['guests']=rows(c,"SELECT guests.*,seats.table_id FROM guests LEFT JOIN seats ON seats.guest_id=guests.id WHERE event_id=?",(eid,))
  e['tables']=rows(c,"SELECT * FROM tables WHERE event_id=?",(eid,))
  e['tasks']=rows(c,"SELECT * FROM tasks WHERE event_id=?",(eid,))
 for b in bs:b['ideas']=[x['idea_id'] for x in rows(c,"SELECT idea_id FROM saved_ideas WHERE board_id=?",(b['id'],))]
 for l in ls:
  l['gifts']=rows(c,"SELECT * FROM gifts WHERE list_id=?",(l['id'],))
  for g in l['gifts']:g['contributions']=rows(c,"SELECT * FROM contributions WHERE gift_id=?",(g['id'],))
  l['participants']=rows(c,"SELECT * FROM participants WHERE list_id=?",(l['id'],))
  drawn=bool(one(c,"SELECT 1 FROM assignments a JOIN participants p ON p.id=a.giver_id WHERE p.list_id=?",(l['id'],)))
  l['drawn']=drawn
  if l['kind']=='Secret Santa' and drawn:
   me=one(c,"SELECT id FROM participants WHERE list_id=? AND user_id=?",(l['id'],u))
   if me:l['my_assignment']=one(c,"SELECT p.name,p.wishlist,p.interests,p.preferences,p.avoid FROM assignments a JOIN participants p ON p.id=a.recipient_id WHERE a.giver_id=?",(me['id'],))
 inv=rows(c,"SELECT * FROM invitations WHERE user_id=?",(u,))
 for x in inv:x['design']=json.loads(x['design'])
 return {'events':es,'boards':bs,'lists':ls,'invitations':inv,'notifications':rows(c,'SELECT id,message,created FROM notifications WHERE user_id=? ORDER BY created DESC LIMIT 10',(u,))}
class Handler(BaseHTTPRequestHandler):
 def allowed_origins(self):
  raw=os.environ.get("FRONTEND_ORIGIN","")
  return {o.strip().rstrip("/") for o in raw.split(",") if o.strip()}
 def cors_headers(self):
  origin=(self.headers.get("Origin") or "").rstrip("/")
  if origin and origin in self.allowed_origins():
   self.send_header("Access-Control-Allow-Origin",origin)
   self.send_header("Access-Control-Allow-Credentials","true")
   self.send_header("Vary","Origin")
 def out(self,data,status=200,cookie=None):
  b=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
  if getattr(self,'req_id',None):self.send_header("X-Request-ID",self.req_id)
  self.cors_headers()
  if cookie:self.send_header("Set-Cookie",cookie)
  self.end_headers();self.wfile.write(b)
 def log_message(self, format, *args): pass
 def session_cookie(self,t,max_age):
  samesite=os.environ.get("COOKIE_SAMESITE","Lax")
  secure=os.environ.get("COOKIE_SECURE")=="1" or os.environ.get("MOMENTS_HTTPS")=="1" or samesite.lower()=="none"
  return f"mm_session={t}; HttpOnly; SameSite={samesite}; Path=/; Max-Age={max_age}"+("; Secure" if secure else "")
 def auth(self,c):
  cookie=SimpleCookie(self.headers.get("Cookie",""));token=cookie.get("mm_session")
  if not token:return None
  return one(c,"SELECT u.id,u.name,u.email,u.avatar FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND expires>?",(tokenhash(token.value),int(time.time())))
 def body(self):
  try:
   n=int(self.headers.get("Content-Length","0"))
   if not 0<=n<=MAX_BODY:raise Error("Upload is too large",413)
   d=json.loads(self.rfile.read(n) or b'{}')
   if not isinstance(d,dict):raise ValueError()
   return d
  except (ValueError,UnicodeError):raise Error("Invalid JSON")
 def do_OPTIONS(self):
  self.send_response(204)
  self.cors_headers()
  self.send_header("Access-Control-Allow-Methods","GET, POST, PUT, PATCH, DELETE, OPTIONS")
  self.send_header("Access-Control-Allow-Headers","Content-Type")
  self.end_headers()
 def do_GET(self):self.handle_request()
 def do_POST(self):self.handle_request()
 def do_PUT(self):self.handle_request()
 def do_PATCH(self):self.handle_request()
 def do_DELETE(self):self.handle_request()
 def handle_request(self):
  path=urlsplit(self.path).path
  self.req_id=self.headers.get("X-Request-ID") or secrets.token_hex(8)
  t0=time.perf_counter()
  if not path.startswith('/api/'):
   if self.command!='GET':return self.out({'error':'Not found'},404)
   return self.static(path)
  if path=='/api/health' and self.command=='GET':
   self.out({'status':'ok'},200);log_json('INFO',self.req_id,self.command,path,200,(time.perf_counter()-t0)*1000);return
  if path=='/api/ready' and self.command=='GET':
   try:
    with connect() as c:c.execute("SELECT 1").fetchone()
    if storage_mod.get_provider() in ('minio','s3'):storage_mod.ensure_bucket()
    self.out({'status':'ready','db':'ok','storage':'ok'},200);log_json('INFO',self.req_id,self.command,path,200,(time.perf_counter()-t0)*1000)
   except Exception as e:
    self.out({'status':'not_ready'},503);log_json('ERROR',self.req_id,self.command,path,503,(time.perf_counter()-t0)*1000,type(e).__name__)
   return
  ip=self.client_address[0] if self.client_address else 'unknown'
  if path in ('/api/auth/login','/api/auth/register') or path.startswith('/api/share/'):
   if not check_rate_limit(ip,path.split('/')[2]):
    self.out({'error':'Too many requests. Please try again shortly.'},429);log_json('WARN',self.req_id,self.command,path,429,(time.perf_counter()-t0)*1000);return
  try:
   if self.command!='GET':
    # JSON-only writes plus Origin validation against Host or FRONTEND_ORIGIN protect cookie-authenticated mutations.
    origin=(self.headers.get("Origin") or "").rstrip("/")
    if origin and urlsplit(origin).netloc!=self.headers.get("Host") and origin not in self.allowed_origins():
     raise Error("Cross-origin request blocked",403)
    if self.command!='DELETE' and not self.headers.get("Content-Type","").startswith("application/json"):raise Error("JSON required",415)
   with connect() as c:
    c.execute("BEGIN IMMEDIATE" if (self.command!='GET' and db_mod.get_backend()!='postgres') else "BEGIN")
    result=self.route(c,path)
    if self.command in ('POST','PATCH','DELETE') and result and result[1]<300:
     owner=self.auth(c);segments=path.strip('/').split('/')[1:]
     if owner and segments and segments[0] not in ('auth','media'):
      nouns={'events':'Celebration','boards':'Inspiration board','invitations':'Invitation','lists':'Gift list','profile':'Profile'}
      noun=nouns.get(segments[0])
      if len(segments)>2:noun={'guests':'Guest list','tables':'Seating layout','seat':'Seat assignment','ideas':'Inspiration','tasks':'Checklist','draw':'Secret Santa draw','share':'Gift sharing','gifts':'Gift plan','participants':'Secret Santa participants'}.get(segments[2],noun)
      if noun:
       msg=noun+(' removed' if self.command=='DELETE' else ' updated' if self.command=='PATCH' or len(segments)>1 else ' created')
       c.execute('INSERT INTO notifications VALUES(?,?,?,?)',(uid(),owner['id'],msg,int(time.time())))
    c.commit()
   if result is not None:
    data,status,cookie=result;self.out(data,status,cookie)
  except Error as e:self.out({'error':e.message},e.status)
  except (sqlite3.IntegrityError,)+((db_mod.psycopg.IntegrityError,) if db_mod.psycopg else ()):self.out({'error':'This item already exists or conflicts with another record.'},409)
  except Exception as e:
   print(type(e).__name__,str(e));self.out({'error':'Something went wrong. Please try again.'},500)
 def static(self,path):
  root=(ROOT/'dist').resolve()
  f=(root/unquote(path.lstrip('/'))).resolve()
  if not f.is_relative_to(root):return self.out({'error':'Not found'},404)
  if not f.is_file() and path.startswith('/images/'):
   pub=(ROOT/'public').resolve();asset=(pub/unquote(path.lstrip('/'))).resolve()
   if asset.is_relative_to(pub) and asset.is_file():f=asset
   else:return self.out({'error':'Image not found'},404)
  if not f.is_file():f=root/'index.html'
  if not f.is_file():return self.out({'error':'Frontend missing. Run npm run build.'},503)
  b=f.read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(f.name)[0] or 'application/octet-stream');self.send_header('Content-Length',str(len(b)));self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(b)
 def route(self,c,path):
  p=path.strip('/').split('/')[1:];m=self.command;d=self.body() if m in ('POST','PATCH') else {}
  def ok(data=None,status=200,cookie=None):return (data if data is not None else {'ok':True},status,cookie)
  if p==['health'] and m=='GET':return ok({'status':'ok'})
  if p==['catalog'] and m=='GET':return ok({'ideas':[json.loads(x['details']) for x in rows(c,'SELECT details FROM event_themes ORDER BY rowid')],'templates':[json.loads(x['details']) for x in rows(c,'SELECT details FROM invitation_templates ORDER BY rowid')],'categories':[x['name'] for x in rows(c,'SELECT name FROM event_categories ORDER BY rowid')]})
  user=self.auth(c)
  if p==['auth','register'] or p==['auth','login']:
   if m!='POST':raise Error('Method not allowed',405)
   email=string(d,'email',required=True,limit=254).lower();pw=d.get('password','')
   if not isinstance(pw,str) or not 1<=len(pw)<=256:raise Error('Invalid password')
   if p[-1]=='register':
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or len(pw)<8:raise Error("Use a valid email and a password of at least 8 characters.")
    u=uid();c.execute("INSERT INTO users(id,email,name,password) VALUES(?,?,?,?)",(u,email,string(d,'name',required=True,limit=100),password(pw)))
    c.execute("INSERT INTO boards(id,user_id,name) VALUES(?,?,?)",(uid(),u,"My favourites"))
   else:
    found=one(c,"SELECT * FROM users WHERE email=?",(email,))
    if not found or not hmac.compare_digest(found['password'],password(pw,found['password'].split(':')[0])):raise Error("Incorrect email or password",401)
    u=found['id']
   t=secrets.token_urlsafe(32);c.execute("DELETE FROM sessions WHERE expires<=?",(int(time.time()),));c.execute("INSERT INTO sessions VALUES(?,?,?)",(tokenhash(t),u,int(time.time())+SESSION_TTL))
   return ok({'user':one(c,"SELECT id,name,email,avatar FROM users WHERE id=?",(u,))},200,self.session_cookie(t,SESSION_TTL))
  if p==['auth','me'] and m=='GET':return ok({'user':user})
  if p==['auth','logout'] and m=='POST':
   cookie=SimpleCookie(self.headers.get("Cookie",""));t=cookie.get("mm_session")
   if t:c.execute("DELETE FROM sessions WHERE token=?",(tokenhash(t.value),))
   return ok(cookie=self.session_cookie('',0))
  if len(p)==2 and p[0]=='share' and m=='GET':
   l=require(one(c,"SELECT id,user_id,name,kind,max_participants,event_date,category,budget,deadline,description,venue,person,status FROM gift_lists WHERE share_token=?",(p[1],)))
   org=one(c,"SELECT name FROM users WHERE id=?",(l['user_id'],))
   l['organizer']=org['name'] if org else 'Host'
   l['gifts']=rows(c,"SELECT id,name,recipient,price,description,image,status,quantity,purchase_link,priority,reserved_by FROM gifts WHERE list_id=? AND surprise=0",(l['id'],))
   for g in l['gifts']:g['contributed']=sum(r['amount'] for r in rows(c,"SELECT amount FROM contributions WHERE gift_id=?",(g['id'],)))
   if l['kind'] in ('Secret Santa','Surprise plan'):
    l['participants']=rows(c,"SELECT id,name,help_with,idea,contribution FROM participants WHERE list_id=?",(l['id'],))
    drawn=bool(one(c,"SELECT 1 FROM assignments a JOIN participants p ON p.id=a.giver_id WHERE p.list_id=?",(l['id'],)))
    l['drawn']=drawn
    l['is_host']=bool(user and user['id']==l['user_id'])
    me=one(c,"SELECT id,name FROM participants WHERE list_id=? AND user_id=?",(l['id'],user['id'])) if user else None
    l['joined']=bool(me);l['my_name']=me['name'] if me else ''
    if l['kind']=='Secret Santa' and drawn and me:
     l['my_assignment']=one(c,"SELECT p.name,p.wishlist,p.interests,p.preferences,p.avoid FROM assignments a JOIN participants p ON p.id=a.recipient_id WHERE a.giver_id=?",(me['id'],))
   l.pop('user_id',None)
   return ok(l)
  if len(p)==5 and p[0]=='share' and p[2]=='gifts' and p[4]=='reserve' and m=='POST':
   l=require(one(c,"SELECT id FROM gift_lists WHERE share_token=?",(p[1],)))
   g=require(one(c,"SELECT id,reserved_by FROM gifts WHERE id=? AND list_id=? AND surprise=0",(p[3],l['id'])))
   rname=string(d,'name',required=True,limit=80)
   cur=c.execute("UPDATE gifts SET reserved_by=?,status='Planned' WHERE id=? AND list_id=? AND surprise=0 AND (reserved_by='' OR reserved_by IS NULL)",(rname,g['id'],l['id']))
   if cur.rowcount==0:raise Error('This gift is already reserved.',409)
   return ok({'ok':True})
  if len(p)==5 and p[0]=='share' and p[2]=='gifts' and p[4]=='purchase' and m=='POST':
   l=require(one(c,"SELECT id FROM gift_lists WHERE share_token=?",(p[1],)))
   g=require(one(c,"SELECT id FROM gifts WHERE id=? AND list_id=? AND surprise=0",(p[3],l['id'])))
   c.execute("UPDATE gifts SET status='Purchased' WHERE id=?",(g['id'],))
   return ok({'ok':True})
  if len(p)==5 and p[0]=='share' and p[2]=='gifts' and p[4]=='contribute' and m=='POST':
   l=require(one(c,"SELECT id FROM gift_lists WHERE share_token=?",(p[1],)))
   g=require(one(c,"SELECT id FROM gifts WHERE id=? AND list_id=? AND surprise=0",(p[3],l['id'])))
   amt=number(d,'amount',lo=.01);cname=string(d,'name',required=True,limit=80)
   c.execute("INSERT INTO contributions VALUES(?,?,?,?)",(uid(),g['id'],cname,amt))
   return ok({'ok':True},201)
  require(user,'Please sign in first',401);u=user['id']
  if len(p)==3 and p[0]=='share' and p[2]=='join' and m=='POST':
   l=require(one(c,"SELECT id,kind,max_participants FROM gift_lists WHERE share_token=?",(p[1],)))
   if l['kind'] not in ('Secret Santa','Surprise plan'):raise Error('Not a joinable room.')
   if l['kind']=='Secret Santa' and one(c,"SELECT 1 FROM assignments a JOIN participants p ON p.id=a.giver_id WHERE p.list_id=?",(l['id'],)):raise Error('The draw is already done.')
   pname=string(d,'name',required=True,limit=80);pwish=string(d,'wishlist','',limit=300);pphone=string(d,'phone','',limit=30)
   pemail=string(d,'email','',limit=120);pinter=string(d,'interests','',limit=200);ppref=string(d,'preferences','',limit=200);pavoid=string(d,'avoid','',limit=200);popt=1 if d.get('opt_in',True) else 0
   phelp=string(d,'help_with','',limit=200);pidea=string(d,'idea','',limit=300);pcontrib=number(d,'contribution',0,lo=0)
   existing=one(c,"SELECT id FROM participants WHERE list_id=? AND user_id=?",(l['id'],u))
   if existing:c.execute("UPDATE participants SET name=?,wishlist=?,phone=?,email=?,interests=?,preferences=?,avoid=?,opt_in=?,help_with=?,idea=?,contribution=? WHERE id=?",(pname,pwish,pphone,pemail,pinter,ppref,pavoid,popt,phelp,pidea,pcontrib,existing['id']))
   else:c.execute("INSERT INTO participants(id,list_id,name,wishlist,user_id,phone,email,interests,preferences,avoid,opt_in,help_with,idea,contribution) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(uid(),l['id'],pname,pwish,u,pphone,pemail,pinter,ppref,pavoid,popt,phelp,pidea,pcontrib))
   ids=[a['id'] for a in rows(c,"SELECT id FROM participants WHERE list_id=?",(l['id'],))]
   auto_drawn=False
   if l['kind']=='Secret Santa' and l['max_participants'] and len(ids)>=l['max_participants'] and len(ids)>=2:
    random.SystemRandom().shuffle(ids)
    c.execute("DELETE FROM assignments WHERE giver_id IN (SELECT id FROM participants WHERE list_id=?)",(l['id'],))
    c.executemany("INSERT INTO assignments VALUES(?,?)",zip(ids,ids[1:]+ids[:1]))
    c.execute("UPDATE gift_lists SET status='Assigned' WHERE id=?",(l['id'],))
    auto_drawn=True
   return ok({'ok':True,'auto_drawn':auto_drawn},201)
  if len(p)==3 and p[0]=='share' and p[2]=='draw' and m=='POST':
   l=require(one(c,"SELECT id,user_id FROM gift_lists WHERE share_token=?",(p[1],)))
   if l['user_id']!=u:raise Error('Only the host can start the draw.',403)
   ids=[a['id'] for a in rows(c,"SELECT id FROM participants WHERE list_id=?",(l['id'],))]
   if len(ids)<2:raise Error('Need at least two participants to draw.')
   random.SystemRandom().shuffle(ids)
   c.execute("DELETE FROM assignments WHERE giver_id IN (SELECT id FROM participants WHERE list_id=?)",(l['id'],))
   c.executemany("INSERT INTO assignments VALUES(?,?)",zip(ids,ids[1:]+ids[:1]))
   return ok({'ok':True})
  if p==['profile'] and m=='PATCH':
   avatar=string(d,'avatar',user['avatar'],limit=250);validate_media(c,u,avatar)
   c.execute("UPDATE users SET name=?,avatar=? WHERE id=?",(string(d,'name',user['name'],required=True,limit=100),avatar,u));return ok({'user':one(c,"SELECT id,name,email,avatar FROM users WHERE id=?",(u,))})
  if p==['state'] and m=='GET':return ok(snapshot(c,u))
  if p==['media'] and m=='POST':
   data=string(d,'data',limit=MAX_BODY);match=re.fullmatch(r'data:(image/(?:jpeg|png|webp|gif));base64,([A-Za-z0-9+/=]+)',data)
   require(match,'Please upload a JPEG, PNG, WebP or GIF image.',400)
   try:b=base64.b64decode(match[2],validate=True)
   except ValueError:raise Error('Invalid image')
   if len(b)>8*1024*1024:raise Error('Maximum image size is 8 MB',413)
   mime=match[1];require(storage_mod.validate_image_signature(b,mime),'Image file does not match its type',400);i=uid()
   obj_key=''
   if storage_mod.get_provider() in ('minio','s3'):
    obj_key=storage_mod.safe_object_key(u,i,mime);storage_mod.put_object(obj_key,b,mime);b_store=b''
   else:b_store=b
   c.execute('INSERT INTO media(id,user_id,mime,data,object_key) VALUES(?,?,?,?,?)',(i,u,mime,b_store,obj_key));return ok({'url':'/api/media/'+i},201)
  if len(p)==2 and p[0]=='media' and m=='GET':
   media=owned(c,'media',p[1],u)
   if media.get('object_key') and storage_mod.get_provider() in ('minio','s3'):
    try:b=storage_mod.get_object(media['object_key'])
    except Exception:raise Error('Media object not found',404)
   else:b=media['data']
   self.send_response(200);self.send_header('Content-Type',media['mime']);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','private, no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(b);return None
  if p==['events'] and m=='POST':
   fields=event_fields(d);validate_media(c,u,fields[-1]);i=uid();c.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(i,u,*fields))
   bid=uid();c.execute("INSERT INTO boards VALUES(?,?,?,?)",(bid,u,i,'Event inspiration'))
   if fields[5] in IDEA_IDS:c.execute("INSERT INTO saved_ideas VALUES(?,?,?)",(uid(),bid,fields[5]))
   for task in ('Choose venue','Send invitations','Confirm guests','Arrange seating','Prepare gifts'):c.execute("INSERT INTO tasks(id,event_id,name) VALUES(?,?,?)",(uid(),i,task))
   return ok({'id':i},201)
  if p[0]=='events' and len(p)>=2:
   e=event(c,u,p[1]);eid=e['id']
   if len(p)==2:
    if m=='GET':return ok(next(x for x in snapshot(c,u)['events'] if x['id']==eid))
    if m=='PATCH':
     fs=event_fields({**e,**d});validate_media(c,u,fs[-1]);c.execute("UPDATE events SET name=?,type=?,date=?,time=?,venue=?,theme=?,palette=?,budget=?,guest_target=?,description=?,photo=? WHERE id=?",(*fs,eid));return ok()
    if m=='DELETE':c.execute("DELETE FROM events WHERE id=?",(eid,));return ok()
   if len(p) in (3,4):
    kind=p[2];i=p[3] if len(p)==4 else uid()
    if kind in ('guests','tables','tasks'):
     existing=one(c,f"SELECT * FROM {kind} WHERE id=? AND event_id=?",(i,eid)) if len(p)==4 else None
     if len(p)==4:require(existing)
     if m=='DELETE' and existing:c.execute(f"DELETE FROM {kind} WHERE id=?",(i,));return ok()
     if (len(p)==3 and m=='POST') or (existing and m=='PATCH'):
      dd={**(existing or {}),**d}
      if kind=='guests':
       name=string(dd,'name',required=True,limit=150);email=string(dd,'email',limit=254)
       dup=one(c,"SELECT id FROM guests WHERE event_id=? AND id<>? AND (lower(name)=lower(?) OR (?<>'' AND lower(email)=lower(?)))",(eid,i,name,email,email))
       if dup:raise Error('A guest with that name or email already exists.',409)
       vals=(name,email,choice(dd,'rsvp',('Pending','Accepted','Declined'),'Pending'),string(dd,'notes',limit=500),string(dd,'title','',limit=20),string(dd,'phone','',limit=30),string(dd,'category','',limit=80),string(dd,'group_name','',limit=80),string(dd,'side','',limit=40),string(dd,'relationship','',limit=80),string(dd,'dietary','',limit=120),string(dd,'accessibility','',limit=120),string(dd,'seating_pref','',limit=120),int(bool(dd.get('locked',0))))
       if existing:c.execute("UPDATE guests SET name=?,email=?,rsvp=?,notes=?,title=?,phone=?,category=?,group_name=?,side=?,relationship=?,dietary=?,accessibility=?,seating_pref=?,locked=? WHERE id=?",(*vals,i))
       else:c.execute("INSERT INTO guests(id,event_id,name,email,rsvp,notes,title,phone,category,group_name,side,relationship,dietary,accessibility,seating_pref,locked) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(i,eid,*vals))
      elif kind=='tables':
       cap=number(dd,'capacity',8,1,50,True);count=one(c,"SELECT count(*) n FROM seats WHERE table_id=?",(i,))['n']
       if count>cap:raise Error('Remove guests before reducing the capacity.')
       vals=(string(dd,'name',required=True,limit=100),choice(dd,'kind',('Round','Rectangular','VIP','Family','Custom'),'Round'),cap,number(dd,'x',20,0,100),number(dd,'y',20,0,100),int(bool(dd.get('locked',existing.get('locked',0) if existing else 0))))
       if existing:c.execute("UPDATE tables SET name=?,kind=?,capacity=?,x=?,y=?,locked=? WHERE id=?",(*vals,i))
       else:c.execute("INSERT INTO tables(id,event_id,name,kind,capacity,x,y,locked) VALUES(?,?,?,?,?,?,?,?)",(i,eid,*vals))
      else:
       vals=(string(dd,'name',required=True,limit=150),int(bool(dd.get('done',False))),number(dd,'cost'))
       if existing:c.execute("UPDATE tasks SET name=?,done=?,cost=? WHERE id=?",(*vals,i))
       else:c.execute("INSERT INTO tasks VALUES(?,?,?,?,?)",(i,eid,*vals))
      return ok({'id':i})
    if kind=='groups':
     gid=p[3] if len(p)==4 else uid();ex_g=one(c,"SELECT * FROM guest_groups WHERE id=? AND event_id=?",(gid,eid)) if len(p)==4 else None
     if len(p)==4:require(ex_g)
     if m=='DELETE' and ex_g:c.execute("DELETE FROM guest_groups WHERE id=?",(gid,));return ok()
     if (len(p)==3 and m=='POST') or (ex_g and m=='PATCH'):
      dd={**(ex_g or {}),**d}
      gname=string(dd,'name',required=True,limit=100)
      gplace=choice(dd,'placement',('Keep together','Prefer together','Flexible placement','Keep separate'),'Prefer together')
      if ex_g:c.execute("UPDATE guest_groups SET name=?,placement=? WHERE id=?",(gname,gplace,gid))
      else:c.execute("INSERT INTO guest_groups(id,event_id,name,placement) VALUES(?,?,?,?)",(gid,eid,gname,gplace))
      return ok({'id':gid})
    if len(p)==4 and p[2]=='seating' and p[3]=='optimize' and m=='POST':
     gs=rows(c,"SELECT guests.*,seats.table_id FROM guests LEFT JOIN seats ON seats.guest_id=guests.id WHERE guests.event_id=?",(eid,))
     ts=rows(c,"SELECT * FROM tables WHERE event_id=?",(eid,))
     grps={g['name']:g['placement'] for g in rows(c,"SELECT * FROM guest_groups WHERE event_id=?",(eid,))}
     if not ts:raise Error('Add at least one table before optimizing seating.')
     total_cap=sum(t['capacity'] for t in ts)
     if total_cap<len(gs):raise Error(f'Not enough seats: {len(gs)} guests but only {total_cap} table seats. Add {len(gs)-total_cap} more seats.')
     rem={t['id']:t['capacity'] for t in ts}
     assigned={}
     table_groups={t['id']:set() for t in ts}
     locked_tables={t['id'] for t in ts if t.get('locked')}
     for g in gs:
      tid=g.get('table_id')
      if tid and tid in rem and (g.get('locked') or tid in locked_tables):
       if rem[tid]<=0:raise Error('Locked guests exceed capacity at table.')
       assigned[g['id']]=tid;rem[tid]-=1
       if g.get('group_name'):table_groups[tid].add(g['group_name'])
     for tid in locked_tables:rem[tid]=0
     unlocked=[g for g in gs if g['id'] not in assigned]
     keep_together={}
     others=[]
     for g in unlocked:
      gn=g.get('group_name') or ''
      if gn and grps.get(gn)=='Keep together':keep_together.setdefault(gn,[]).append(g)
      else:others.append(g)
     for gn,members in sorted(keep_together.items(),key=lambda kv:-len(kv[1])):
      placed=False
      for t in sorted(ts,key=lambda x:rem[x['id']]):
       if rem[t['id']]>=len(members):
        for m_g in members:assigned[m_g['id']]=t['id']
        rem[t['id']]-=len(members);table_groups[t['id']].add(gn);placed=True;break
      if not placed:raise Error(f'Cannot keep group "{gn}" ({len(members)} guests) together—no table has {len(members)} free seats.')
     others.sort(key=lambda g:(g.get('group_name') or '',g.get('category') or '',g.get('side') or ''))
     for g in others:
      gn=g.get('group_name') or ''
      sep=gn and grps.get(gn)=='Keep separate'
      best_t=None;best_score=-999
      for t in ts:
       if rem[t['id']]<=0:continue
       if sep and gn in table_groups[t['id']]:continue
       score=0
       if gn and gn in table_groups[t['id']]:score+=10
       if g.get('accessibility') and t['kind'] in ('VIP','Family'):score+=3
       if score>best_score:best_score=score;best_t=t['id']
      if not best_t:raise Error(f'Could not place "{g["name"]}" without violating separation or capacity constraints. Try adding another table.')
      assigned[g['id']]=best_t;rem[best_t]-=1
      if gn:table_groups[best_t].add(gn)
     c.execute("DELETE FROM seats WHERE guest_id IN (SELECT id FROM guests WHERE event_id=?)",(eid,))
     c.executemany("INSERT INTO seats(guest_id,table_id) VALUES(?,?)",list(assigned.items()))
     return ok({'assigned':len(assigned)})
    if kind=='seat' and m=='POST':
     g=require(one(c,"SELECT id FROM guests WHERE id=? AND event_id=?",(string(d,'guest_id'),eid)))
     tid=string(d,'table_id')
     if not tid:c.execute("DELETE FROM seats WHERE guest_id=?",(g['id'],));return ok()
     t=require(one(c,"SELECT * FROM tables WHERE id=? AND event_id=?",(tid,eid)))
     n=one(c,"SELECT count(*) n FROM seats WHERE table_id=? AND guest_id<>?",(tid,g['id']))['n']
     if n>=t['capacity']:raise Error('This table is full.')
     c.execute("INSERT INTO seats VALUES(?,?) ON CONFLICT(guest_id) DO UPDATE SET table_id=excluded.table_id",(g['id'],tid));return ok()
  if p==['boards'] and m=='POST':
   eid=string(d,'event_id') or None
   if eid:event(c,u,eid)
   i=uid();c.execute("INSERT INTO boards VALUES(?,?,?,?)",(i,u,eid,string(d,'name',required=True,limit=100)));return ok({'id':i},201)
  if p[0]=='boards' and len(p)>=2:
   b=owned(c,'boards',p[1],u)
   if len(p)==2 and m=='DELETE':c.execute('DELETE FROM boards WHERE id=?',(b['id'],));return ok()
   if len(p)==3 and p[2]=='ideas' and m=='POST':
    idea=string(d,'idea_id',required=True,limit=100);require(idea in IDEA_IDS,'Unknown inspiration',400);old=one(c,'SELECT id FROM saved_ideas WHERE board_id=? AND idea_id=?',(b['id'],idea))
    if old:c.execute('DELETE FROM saved_ideas WHERE id=?',(old['id'],))
    else:c.execute('INSERT INTO saved_ideas VALUES(?,?,?)',(uid(),b['id'],idea))
    return ok()
  if p==['invitations'] and m=='POST' or len(p)==2 and p[0]=='invitations' and m in ('PATCH','DELETE'):
   existing=owned(c,'invitations',p[1],u) if len(p)==2 else None
   if m=='DELETE':c.execute('DELETE FROM invitations WHERE id=?',(p[1],));return ok()
   eid=string(d,'event_id') or None
   if eid:event(c,u,eid)
   design=d.get('design')
   if not isinstance(design,dict) or len(json.dumps(design))>20000:raise Error('Invalid invitation')
   validate_media(c,u,string(design,'photo',limit=250))
   if existing:c.execute('UPDATE invitations SET event_id=?,design=? WHERE id=?',(eid,json.dumps(design),existing['id']));i=existing['id']
   else:i=uid();c.execute('INSERT INTO invitations VALUES(?,?,?,?)',(i,u,eid,json.dumps(design)))
   return ok({'id':i})
  if p==['lists'] and m=='POST':
   eid=string(d,'event_id') or None
   if eid:event(c,u,eid)
   i=uid();c.execute("INSERT INTO gift_lists(id,user_id,event_id,name,kind,max_participants,event_date,category,budget,deadline,description,venue,person) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(i,u,eid,string(d,'name',required=True,limit=120),choice(d,'kind',('Gift list','Secret Santa','Surprise plan'),'Gift list'),int(number(d,'max_participants',0,lo=0,hi=200)),string(d,'event_date','',limit=40),string(d,'category','',limit=80),string(d,'budget','',limit=80),string(d,'deadline','',limit=40),string(d,'description','',limit=500),string(d,'venue','',limit=200),string(d,'person','',limit=120)));return ok({'id':i},201)
  if p[0]=='lists' and len(p)>=2:
   l=glist(c,u,p[1]);lid=l['id']
   if len(p)==2 and m=='DELETE':c.execute("DELETE FROM gift_lists WHERE id=?",(lid,));return ok()
   if len(p)==2 and m=='PATCH':c.execute("UPDATE gift_lists SET name=?,max_participants=?,event_date=?,category=?,budget=?,deadline=?,description=?,venue=?,person=? WHERE id=?",(string(d,'name',required=True,limit=120),int(number(d,'max_participants',l.get('max_participants') or 0,lo=0,hi=200)),string(d,'event_date',l.get('event_date',''),limit=40),string(d,'category',l.get('category',''),limit=80),string(d,'budget',l.get('budget',''),limit=80),string(d,'deadline',l.get('deadline',''),limit=40),string(d,'description',l.get('description',''),limit=500),string(d,'venue',l.get('venue',''),limit=200),string(d,'person',l.get('person',''),limit=120),lid));return ok()
   if len(p)==3 and p[2]=='share' and m=='POST':
    t=None if d.get('revoke') else secrets.token_urlsafe(24);c.execute("UPDATE gift_lists SET share_token=? WHERE id=?",(t,lid));return ok({'token':t})
   if len(p)==3 and p[2]=='draw' and m=='POST':
    ids=[a['id'] for a in rows(c,"SELECT id FROM participants WHERE list_id=?",(lid,))]
    if len(ids)<2:raise Error('Add at least two participants.')
    random.SystemRandom().shuffle(ids)
    c.execute("DELETE FROM assignments WHERE giver_id IN (SELECT id FROM participants WHERE list_id=?)",(lid,))
    c.executemany("INSERT INTO assignments VALUES(?,?)",zip(ids,ids[1:]+ids[:1]));return ok()
   if len(p) in (3,4) and p[2] in ('gifts','participants'):
    kind=p[2];i=p[3] if len(p)==4 else uid();existing=one(c,f"SELECT * FROM {kind} WHERE id=? AND list_id=?",(i,lid)) if len(p)==4 else None
    if len(p)==4:require(existing)
    if m=='DELETE' and existing:
     if kind=='participants':c.execute("DELETE FROM assignments WHERE giver_id IN (SELECT id FROM participants WHERE list_id=?)",(lid,))
     c.execute(f"DELETE FROM {kind} WHERE id=?",(i,));return ok()
    if (m=='POST' and len(p)==3) or (m=='PATCH' and existing):
     dd={**(existing or {}),**d}
     if kind=='gifts':
      vals=(string(dd,'name',required=True,limit=150),string(dd,'recipient',limit=150),number(dd,'price'),string(dd,'description',limit=2000),string(dd,'image',limit=250),choice(dd,'status',('Ideas','Planned','Purchased','Delivered'),'Ideas'),int(bool(dd.get('surprise'))),int(number(dd,'quantity',1,lo=1,hi=999)),string(dd,'purchase_link','',limit=300),choice(dd,'priority',('Low','Medium','High'),'Medium'))
      validate_media(c,u,vals[4])
      if existing:c.execute("UPDATE gifts SET name=?,recipient=?,price=?,description=?,image=?,status=?,surprise=?,quantity=?,purchase_link=?,priority=? WHERE id=?",(*vals,i))
      else:c.execute("INSERT INTO gifts(id,list_id,name,recipient,price,description,image,status,surprise,quantity,purchase_link,priority) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(i,lid,*vals))
     else:
      name=string(dd,'name',required=True,limit=150);wish=string(dd,'wishlist',limit=2000)
      if one(c,"SELECT id FROM participants WHERE list_id=? AND lower(name)=lower(?) AND id<>?",(lid,name,i)):raise Error('Participant already exists',409)
      if existing:c.execute("UPDATE participants SET name=?,wishlist=? WHERE id=?",(name,wish,i))
      else:
       c.execute("DELETE FROM assignments WHERE giver_id IN (SELECT id FROM participants WHERE list_id=?)",(lid,));c.execute("INSERT INTO participants(id,list_id,name,wishlist) VALUES(?,?,?,?)",(i,lid,name,wish))
     return ok({'id':i})
   if len(p) in (5,6) and p[2]=='gifts' and p[4]=='contributions':
    g=require(one(c,"SELECT id FROM gifts WHERE id=? AND list_id=?",(p[3],lid)))
    if m=='POST' and len(p)==5:
     c.execute("INSERT INTO contributions VALUES(?,?,?,?)",(uid(),g['id'],string(d,'name',required=True,limit=150),number(d,'amount',lo=0.01)));return ok()
    if m=='DELETE' and len(p)==6:c.execute("DELETE FROM contributions WHERE id=? AND gift_id=?",(p[5],g['id']));return ok()
  raise Error('Not found',404)
if __name__=='__main__':
 host=os.environ.get("MOMENTS_HOST","127.0.0.1");port=int(os.environ.get("PORT","8000"))
 srv=ThreadingHTTPServer((host,port),Handler)
 def _stop(sig,frame):threading.Thread(target=srv.shutdown,daemon=True).start()
 signal.signal(signal.SIGINT,_stop);signal.signal(signal.SIGTERM,_stop)
 print(json.dumps({"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"level":"INFO","msg":f"Moments & More listening on http://{host}:{port}"}),flush=True)
 srv.serve_forever()
