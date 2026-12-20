"""Run from project root: python -m unittest discover -s tests -v"""
import unittest, tempfile, subprocess, os, sys, time, json, urllib.request, urllib.error, http.cookiejar, socket
from pathlib import Path
class Workflow(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();sock=socket.socket();sock.bind(('127.0.0.1',0));cls.port=sock.getsockname()[1];sock.close()
  cls.url=f'http://127.0.0.1:{cls.port}/api'
  cls.proc=subprocess.Popen([sys.executable,'backend/server.py'],env={**os.environ,'MOMENTS_DATA':cls.tmp.name,'PORT':str(cls.port)},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  for _ in range(50):
   try:urllib.request.urlopen(cls.url+'/health',timeout=.5);return
   except Exception:time.sleep(.1)
  raise RuntimeError('Server failed to start')
 @classmethod
 def tearDownClass(cls):cls.proc.terminate();cls.proc.wait();cls.tmp.cleanup()
 def client(self):return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def call(self,client,path,method='GET',body=None,status=200):
  req=urllib.request.Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers={'Content-Type':'application/json'})
  try:r=client.open(req);code=r.status;result=json.load(r)
  except urllib.error.HTTPError as e:code=e.code;result=json.load(e)
  self.assertEqual(code,status,(path,result));return result
 def test_browser_auth_session(self):
  import urllib.parse
  base=self.url.removesuffix('/api')
  headers={'Content-Type':'application/json','Origin':base}
  client=self.client()
  def send(path,method='GET',data=None,expected=200):
   request=urllib.request.Request(self.url+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
   try:
    with client.open(request) as response:
     self.assertEqual(response.status,expected)
     return json.load(response),response.headers.get('Set-Cookie','')
   except urllib.error.HTTPError as exc:
    self.assertEqual(exc.code,expected)
    return json.load(exc),exc.headers.get('Set-Cookie','')
  self.assertIsNone(send('/auth/me')[0]['user'])
  user,cookie=send('/auth/register','POST',{'name':'Dev Auth Test','email':'devtest@example.com','password':'TestingAuth!2026'})
  self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Lax',cookie)
  self.assertEqual(send('/auth/me')[0]['user']['id'],user['user']['id'])
  self.assertIn('events',send('/state')[0])
  send('/auth/logout','POST',{})
  self.assertIsNone(send('/auth/me')[0]['user'])
  send('/auth/login','POST',{'email':'devtest@example.com','password':'wrong'},401)
  self.assertIsNone(send('/auth/me')[0]['user'])
  send('/auth/login','POST',{'email':'DEVTEST@example.com','password':'TestingAuth!2026'})
  self.assertEqual(send('/auth/me')[0]['user']['email'],'devtest@example.com')
  self.assertIn('boards',send('/state')[0])
 def test_complete_workflow(self):
  a,b=self.client(),self.client()
  self.call(a,'/state',status=401)
  self.call(a,'/auth/register','POST',{'name':'Alice','email':'alice@example.com','password':'StrongPass!123'})
  self.call(b,'/auth/register','POST',{'name':'Bob','email':'bob@example.com','password':'StrongPass!123'})
  e=self.call(a,'/events','POST',{'name':'December celebration','type':'Wedding','date':'2027-01-05','budget':120000,'guest_target':100,'theme':'south-indian'},201)['id']
  self.call(b,'/events/'+e,status=404)
  self.call(b,'/events/'+e,'PATCH',{'name':'No'},404)
  s=self.call(a,'/state');board=next(x['id'] for x in s['boards'] if x['event_id']==e)
  self.call(a,'/boards/'+board+'/ideas','POST',{'idea_id':'pastel-floral'})
  inv=self.call(a,'/invitations','POST',{'event_id':e,'design':{'title':'Party','names':'Alice','photo':''}})['id']
  self.call(b,'/invitations/'+inv,'DELETE',status=404)
  g1=self.call(a,f'/events/{e}/guests','POST',{'name':'Guest one','email':'g1@example.com','rsvp':'Accepted'})['id']
  g2=self.call(a,f'/events/{e}/guests','POST',{'name':'Guest two'})['id']
  self.call(a,f'/events/{e}/guests','POST',{'name':'Guest one'},409)
  t=self.call(a,f'/events/{e}/tables','POST',{'name':'Table A','capacity':1,'kind':'Round'})['id']
  self.call(a,f'/events/{e}/seat','POST',{'guest_id':g1,'table_id':t})
  self.call(a,f'/events/{e}/seat','POST',{'guest_id':g2,'table_id':t},400)
  self.call(a,f'/events/{e}/tables/{t}','PATCH',{'x':60,'y':30})
  self.call(a,f'/events/{e}/seat','POST',{'guest_id':g1,'table_id':''})
  self.call(a,f'/events/{e}/seat','POST',{'guest_id':g2,'table_id':t})
  l=self.call(a,'/lists','POST',{'name':'Christmas','kind':'Secret Santa','event_id':e},201)['id']
  g=self.call(a,f'/lists/{l}/gifts','POST',{'name':'Book','recipient':'Guest one','price':1200,'status':'Purchased'})['id']
  self.call(a,f'/lists/{l}/gifts/{g}/contributions','POST',{'name':'Friend','amount':500})
  self.call(a,f'/lists/{l}/gifts','POST',{'name':'Private gift','surprise':True})
  for n in ('Anna','Barry','Chloe'):self.call(a,f'/lists/{l}/participants','POST',{'name':n,'wishlist':'Books'})
  self.call(a,f'/lists/{l}/draw','POST',{})
  token=self.call(a,f'/lists/{l}/share','POST',{})['token'];shared=self.call(b,'/share/'+token)
  self.assertEqual([x['name'] for x in shared['gifts']],['Book']);self.assertNotIn('assignments',shared)
  self.call(b,f'/lists/{l}/draw','POST',{},404)
  independent=self.call(a,'/lists','POST',{'name':'Birthday surprise','kind':'Surprise plan'},201)['id']
  s=self.call(a,'/state');ev=next(x for x in s['events'] if x['id']==e);self.assertEqual(ev['tables'][0]['x'],60);self.assertEqual(next(x for x in ev['guests'] if x['id']==g2)['table_id'],t)
  gl=next(x for x in s['lists'] if x['id']==l);self.assertEqual(len(gl['assignments']),3);self.assertEqual(len({x['recipient_id'] for x in gl['assignments']}),3);self.assertTrue(all(x['giver_id']!=x['recipient_id'] for x in gl['assignments']))
  self.assertEqual(gl['gifts'][0]['contributions'][0]['amount'],500);self.assertTrue(any(x['id']==independent and x['event_id'] is None for x in s['lists']));self.assertEqual(self.call(b,'/state')['events'],[])
  self.call(a,'/auth/logout','POST',{});self.call(a,'/state',status=401);self.call(a,'/auth/login','POST',{'email':'alice@example.com','password':'StrongPass!123'})
  self.assertEqual(len(self.call(a,'/state')['events']),1)
  self.call(a,f'/lists/{l}/share','POST',{'revoke':True});self.call(b,'/share/'+token,status=404)
if __name__=='__main__':unittest.main()
