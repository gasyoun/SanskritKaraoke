"""Real isolated Chromium authoring regression; no network, no uploaded audio.

Usage: python3 tools/smoke_timing_export.py PATH_TO_CANDIDATE_CHECKOUT [PATH_TO_CHROMIUM]
Requirements: Python playwright and Chromium. All audio is five seconds of silence.
No typed student data, Drive, outside servers or publishing API.
"""
import io,json,mimetypes,sys,wave
from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright
ROOT=Path(sys.argv[1]).resolve()
CHROME=sys.argv[2] if len(sys.argv)>2 else '/usr/bin/chromium'
def serve(route):
 u=urlsplit(route.request.url)
 if u.scheme not in ('http','https') or u.hostname!='authoring.invalid':
  route.abort(); return
 path=unquote(u.path.strip('/') or 'index.html')
 f=(ROOT/path).resolve()
 if not f.is_relative_to(ROOT) or not f.is_file():
  route.fulfill(status=404,body=''); return
 route.fulfill(status=200,content_type='application/javascript' if f.suffix in ('.js','.mjs') else (mimetypes.guess_type(str(f))[0] or 'application/octet-stream'),body=f.read_bytes())
def audio():
 buf=io.BytesIO()
 with wave.open(buf,'wb') as wav:
  wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(8000);wav.writeframes(bytes(8000*2*5))
 return {'name':'synthetic-silence.wav','mimeType':'audio/wav','buffer':buf.getvalue()}
def say(msg): print('PASS',msg,flush=True)
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path=CHROME,args=['--no-sandbox','--disable-background-networking','--disable-component-update'])
 ctx=b.new_context(service_workers='block',accept_downloads=True,ignore_https_errors=True)
 ctx.route('**/*',serve)
 page=ctx.new_page()
 page.set_default_timeout(8000)
 errors=[]
 page.on('pageerror',lambda ex: errors.append(str(ex)))
 page.goto('https://authoring.invalid/',wait_until='domcontentloaded')
 page.wait_for_function("typeof window.downloadTimingJson==='function' && typeof window.chooseSavedTimingSource==='function' && !!crypto.subtle")
 # Capture Blob payloads at the user-initiated anchor boundary; never send them to a server.
 page.evaluate("""() => {window.out=[];const orig=URL.createObjectURL.bind(URL);
 const blobs=new Map();URL.createObjectURL=b=>{const u=orig(b);blobs.set(u,b);return u};
 HTMLAnchorElement.prototype.click=function(){const b=blobs.get(this.href);if(b)window.out.push({name:this.download,b});};
 }""")
 def button(fn): page.locator('[onclick="'+fn+'()"]').first.dispatch_event('click')
 def outs(): return page.evaluate("async()=>Promise.all(out.map(async ({name,b})=>[name,JSON.parse(await b.text())]))")
 def clear(): page.evaluate('out=[]')
 def msg(): return page.locator('#msg').text_content()+' '+page.locator('#msg-header').text_content()
 def load(doc):
  data=json.dumps(doc,ensure_ascii=False).encode()
  page.locator('input[onchange="loadSession(this)"]').set_input_files({'name':'fixture.json','mimeType':'application/json','buffer':data})
  page.wait_for_function('!document.querySelector(\'input[onchange="loadSession(this)"]\').files.length')
 def save():
  clear();button('saveSession');o=outs();assert len(o)==1 and o[0][0]=='shloka_session.json',o
  return o[0][1]
 def assert_denied(fn,why):
  clear();button(fn);assert not outs(),fn
  assert 'Черновик можно сохранить' in msg(),(why,fn,msg())
 def json_ok():
  clear();button('downloadTimingJson');o=outs();assert len(o)==1 and o[0][0].endswith('_timing_patch.json'),(o,msg());return o[0][1]['timing']
 def review(confirm):
  page.once('dialog',lambda dialog: dialog.accept() if confirm else dialog.dismiss())
  button('confirmTimingReview')
 def row(words):
  return [dict(syl=w,type='laghu',row=2,col=i,arrow='') for i,w in enumerate(words)]
 built={'version':1,'devInput':'तति\nतुत','dev1':'तति','dev2':'तुत','settings':{'sylMode':'user'},'syls':{'s1':row(['ta','ti','tu']),'s2':row(['te','to'])},
  'tapTimes':{'s1':[0.21,0.71,1.16],'s2':[2.1,3.2]},'padaBounds':[[0.2,0.9],[1.1,1.6],[2.1,2.7],[3.2,3.8]]}
 page.locator('#audio-file').set_input_files(audio())
 page.wait_for_function("Number.isFinite(document.getElementById('audio-preview').duration)")
 page.locator('#lib-id').evaluate("(el)=>{el.value='synthetic_1'}")
 load(built)
 for f in ['exportToLibrary','downloadTimingJson','downloadKaraokeMp4','downloadTelegramStoryMp4']: assert_denied(f,'legacy')
 assert save()['tapTimes']==built['tapTimes'];say('legacy: four timed outputs blocked; exact draft preserved')
 button('chooseSavedTimingSource');review(False);assert_denied('downloadTimingJson','cancel')
 review(True);assert json_ok().get('generator')=='browser-reviewed-unknown'
 s=save();load(s);assert 'auto_generated' not in json_ok()
 say('cancel has no effect; explicitly reviewed legacy reopens without false manual/auto attribution')
 # Run actual auto detection on browser-decoded silent PCM: no peaks, no manual audio involved.
 button('teAutoTimingAndSwitch')
 page.wait_for_function("document.getElementById('msg').textContent.includes('требуют проверки') || document.getElementById('msg-header').textContent.includes('требуют проверки')")
 draft=save();assert draft['timingEvidence']['mode']=='auto'
 cs=draft['timingEvidence']['confidence'];assert cs=={'s1':[0.2,0.2,0.2],'s2':[0.2,0.2]},cs
 for f in ['exportToLibrary','downloadTimingJson','downloadKaraokeMp4','downloadTelegramStoryMp4']:assert_denied(f,'weak')
 load(draft);assert_denied('downloadTimingJson','reopen weak')
 say('real Web Audio silence: five scores of 0.2; all four outputs blocked, saved draft reopens blocked')
 # Inject an AudioContext decode failure, not a claim about a particular codec.
 page.evaluate("() => {window.RealAudioContext=window.AudioContext;window.AudioContext=class extends RealAudioContext {decodeAudioData(){return Promise.reject(new Error('synthetic decode failure'))}};}")
 button('teAutoTimingAndSwitch')
 page.wait_for_function("document.getElementById('msg').textContent.includes('линейный тайминг') || document.getElementById('msg-header').textContent.includes('линейный тайминг')")
 lin=save();assert lin['timingEvidence']['mode']=='linear' and lin['timingEvidence']['confidence']=={'s1':[],'s2':[]}
 for f in ['exportToLibrary','downloadTimingJson','downloadKaraokeMp4','downloadTelegramStoryMp4']:assert_denied(f,'fallback')
 page.evaluate('()=>{window.AudioContext=window.RealAudioContext;}');load(lin);assert_denied('downloadTimingJson','reopen fallback')
 say('simulated decode failure: fresh empty confidence, four blocks, draft round trip')
 high=json.loads(json.dumps(draft));high['timingEvidence']['confidence']={'s1':[0.7,0.8,1],'s2':[0.5,0.6]}
 load(high);assert json_ok()['generator']=='browser-v1'
 clear();button('exportToLibrary');o=outs();assert len(o)==1 and o[0][1]['session']['data']['TAP']['timingEvidence']['mode']=='auto'
 # CDN muxer is blocked deliberately: passing the gate reaches the codec prerequisite, not a produced MP4.
 for f in ['downloadKaraokeMp4','downloadTelegramStoryMp4']:
  button(f);assert 'mp4-muxer' in msg(),(f,msg())
 say('synthetic high-confidence positive: two JSONs allowed, both timed renderers pass readiness and reach missing codec')
 stale=json.loads(json.dumps(high));stale['tapTimes']['s1'][1]+=0.04
 load(stale);assert_denied('downloadTimingJson','stale')
 stale=save();load(stale);assert_denied('downloadTimingJson','stale after a second reload')
 wrong=json.loads(json.dumps(high));wrong['syls']['s1'][0]['syl']='ku';load(wrong);assert_denied('downloadTimingJson','changed word')
 say('mark or syllable edit invalidates prior evidence, even after a second save and reload')
 first=high['tapTimes']['s1'][-1];broken=json.loads(json.dumps(high));broken['tapTimes']['s2'][0]=first
 load(broken);button('confirmTimingReview');assert_denied('downloadTimingJson','duplicate');say('duplicate across row boundary cannot be confirmed')
 untimed=json.loads(json.dumps(built));untimed['tapTimes']={'s1':[],'s2':[]}
 load(untimed);clear();button('exportToLibrary');assert len(outs())==1
 button('downloadMp4Muxer');assert 'mp4-muxer' in msg() and 'Черновик' not in msg()
 say('untimed card allowed; static MP4 route is not gated (encoding not exercised)')
 # A new session must not inherit a delayed calculation on the previous one.
 load(s)
 page.evaluate("""() => {const run=window.teAutoTimingAndSwitch;
 window.teAutoTimingAndSwitch=(...a)=>(window.pendingSynthetic=run(...a));
 window.AudioContext=class extends RealAudioContext {
 decodeAudioData(bytes){if(window.releaseSynthetic)return super.decodeAudioData(bytes);return new Promise((ok,no)=>{window.releaseSynthetic=()=>super.decodeAudioData(bytes).then(ok,no);});}
 };}""")
 button('teAutoTimingAndSwitch');page.wait_for_function("typeof window.releaseSynthetic==='function'")
 load(high);page.evaluate("async()=>{releaseSynthetic();await Promise.race([pendingSynthetic,new Promise((_,bad)=>setTimeout(()=>bad(Error('late job timeout')),3000))]);window.AudioContext=RealAudioContext}")
 assert json_ok()['s1']==high['tapTimes']['s1'];say('delayed old audio job cannot unlock/overwrite the newly restored session')
 # Exercise the actual manual-tapping button and document keydown handler.
 load(untimed);button('chooseSavedTimingSource');button('startTapping')
 page.evaluate("()=>document.getElementById('audio-preview').pause()")
 assert_denied('downloadTimingJson','incomplete manual tapping')
 for marker in [0.2,0.6,1.05,2.2,3.3]:
  page.evaluate("""v=>{document.getElementById('audio-preview').currentTime=v;
  document.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true}));}""",marker)
 manual=json_ok();assert manual['auto_generated'] is False and manual['generator']=='manual'
 assert len(manual['s1'])+len(manual['s2'])==5
 button('resetTapping');assert_denied('downloadTimingJson','reset')
 say('actual Space-key path: partial taps blocked, five manual taps allowed, reset removes proof')
 # Drive/user account and service worker never run; they have independent tests/scopes.
 assert not [e for e in errors if 'is not defined' in e or 'Cannot read' in e],errors
 b.close()
