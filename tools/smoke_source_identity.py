"""Offline Chromium smoke for source identity on the authoring page.
Usage: python3 tools/smoke_source_identity.py CHECKOUT CHROMIUM
Every WAV, mark and simulated dialog is synthetic. All HTTP routes blocked except
fixtures fulfilled in memory on the reserved https://authoring.invalid origin."""
import hashlib,io,json,mimetypes,sys,wave
from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright

CHROME=sys.argv[2]
ROOT=Path(sys.argv[1]).resolve()
def route_file(route):
    u=urlsplit(route.request.url)
    if u.scheme not in ('http','https') or u.hostname!='authoring.invalid':
        route.abort();return
    f=(ROOT/unquote(u.path.strip('/') or 'index.html')).resolve()
    if not f.is_relative_to(ROOT) or not f.is_file():route.fulfill(status=404,body='');return
    route.fulfill(status=200,content_type='application/javascript' if f.suffix in ('.mjs','.js') else mimetypes.guess_type(str(f))[0] or 'application/octet-stream',body=f.read_bytes())
def wav(value=0):
    b=io.BytesIO()
    with wave.open(b,'wb') as w:
        w.setparams((1,2,8000,0,'NONE',''))
        w.writeframes(int(value).to_bytes(2,'little',signed=True)+bytes(8000*2*5-2))
    return b.getvalue()

def row(words):
    return [{'syl':w,'type':'guru' if 'ā' in w else 'laghu','row':1,'col':i,'arrow':''} for i,w in enumerate(words)]

old={'version':1,'devInput':'क क\nका का','dev1':'त त','dev2':'त त','syls':{'s1':row(['ta','ta']),'s2':row(['ta','ta'])},
  'tapTimes':{'s1':[.2,.6],'s2':[1.2,1.7]},'settings':{'sylMode':'user'}}
empty={'s1':[],'s2':[]}
a=wav(0);b=wav(50)
assert len(a)==len(b) and a!=b
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME,headless=True,args=['--no-sandbox','--disable-background-networking','--disable-component-update'])
    print('Chromium',browser.version,flush=True)
    ctx=browser.new_context(accept_downloads=True,service_workers='block',ignore_https_errors=True)
    ctx.route('**/*',route_file)
    page=ctx.new_page()
    failures=[]
    page.on('pageerror',lambda ex:failures.append(str(ex)))
    confirms=[]
    page.on('dialog',lambda d:(confirms.append(d.message),d.accept()))
    page.set_default_timeout(8000)
    page.goto('https://authoring.invalid/',wait_until='domcontentloaded')
    page.wait_for_function("""typeof window.chooseSavedTimingSource==='function'
                      && isSecureContext && !!crypto.subtle""")
    page.evaluate("""() => {
      window.out=[];const real=URL.createObjectURL.bind(URL);const blobs=new Map();
      URL.createObjectURL=b=>{const u=real(b);blobs.set(u,b);return u};
      HTMLAnchorElement.prototype.click=function(){const b=blobs.get(this.href);if(b)window.out.push({name:this.download,b});};
    }""")
    def button(name):page.locator('[onclick="'+name+'()"]').first.dispatch_event('click')
    def outputs():return page.evaluate("async()=>Promise.all(out.map(async ({name,b})=>[name,JSON.parse(await b.text())]))")
    def collect(w):
        page.evaluate('out=[]');button(w);return outputs()
    def message():return " ".join(page.locator('#msg, #msg-header').all_text_contents())
    def load(obj):
        inp=page.locator('input[onchange="loadSession(this)"]')
        inp.set_input_files({'name':'fixture.json','mimeType':'application/json','buffer':json.dumps(obj,ensure_ascii=False).encode()})
        page.wait_for_function('!document.querySelector(\'input[onchange="loadSession(this)"]\').files.length')
    def saved():
        o=collect('saveSession')
        assert len(o)==1 and o[0][0]=='shloka_session.json',(o,message())
        return o[0][1]
    def denied(name='downloadTimingJson'):
        o=collect(name)
        assert not o,(name,o,message())
        assert 'Черновик можно сохранить' in message(),(name,message())
    def get_timing():
        o=collect('downloadTimingJson')
        assert len(o)==1 and o[0][0].endswith('_timing_patch.json'),(o,message())
        return o[0][1]['timing']
    def file(content,name='same.wav'):
        before=page.locator('#audio-preview').get_attribute('src')
        page.locator('#audio-file').set_input_files({'name':name,'mimeType':'audio/wav','buffer':content})
        # Same data URL on repeat selection is legal. Waiting for waveform decode
        # in the fresh file event proves the current callback completed.
        if before is None or content!=a or 'renamed' not in name:
            if before:
                page.wait_for_function("(old)=>document.getElementById('audio-preview').getAttribute('src')!==old",arg=before)
        page.wait_for_function("""Number.isFinite(document.getElementById('audio-preview').duration) &&
             document.getElementById('waveform-canvas').style.display!=='none'""")
    def manual():
        button('startTapping')
        page.evaluate("document.getElementById('audio-preview').pause()")
        denied()
        for v in [.24,.68,1.31,1.82]:
            page.evaluate("""t=>{document.getElementById('audio-preview').currentTime=t;
            document.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true}));}""",v)
        t=get_timing();assert t['generator']=='manual' and t['auto_generated'] is False,t
        return t
    def say(name):print('PASS',name,flush=True)

    page.locator('#lib-id').evaluate("(e)=>{e.value='source_1'}")
    file(a)
    load(old)
    assert page.locator('#dev-input').input_value()==old['devInput']
    assert saved()['tapTimes']==old['tapTimes']
    denied();button('confirmTimingReview');assert len(confirms)==0
    say('legacy mismatched raw text remains a draft; no loose confirmation or export')
    button('chooseSavedTimingSource')
    assert page.locator('#dev-input').input_value()==old['dev1']+'\n'+old['dev2']
    button('confirmTimingReview')
    assert len(confirms)==1 and get_timing()['generator']=='browser-reviewed-unknown'
    original_verified=saved()
    assert original_verified['originalSourceDraft']['devInput']==old['devInput']
    assert original_verified['sourceAudio']['sha256']==hashlib.sha256(a).hexdigest()
    say('explicit original selection and review bind the original marks to selected audio bytes')

    load(original_verified);assert get_timing()['s1']==old['tapTimes']['s1']
    say('authenticated draft reopens against the same bytes and exact sources')
    button('runPipeline');assert get_timing()['s1']==old['tapTimes']['s1']
    say('rebuilding an unchanged saved source does not discard checked timestamps')
    page.locator('#dev-input').fill('क क\nका का')
    denied()
    button('confirmTimingReview');assert len(confirms)==1
    button('runPipeline')
    st=saved()
    assert [len(st['syls'][k]) for k in ('s1','s2')]==[2,2]
    assert st['tapTimes']==empty and st['timingSource'] is None
    assert st['originalSourceDraft']['tapTimes']==old['tapTimes']
    assert st['detachedTimingDrafts'][-1]['times']==old['tapTimes']
    denied()
    button('confirmTimingReview');assert len(confirms)==1
    assert len(collect('exportToLibrary'))==1
    say('same-count replacement clears live marks but preserves original and permits untimed output')

    t=manual()
    assert t['s1']==[.24,.68] and t['s2']==[1.31,1.82],t
    manual_state=saved()
    assert manual_state['sourceAudio']['sha256']==hashlib.sha256(a).hexdigest()
    say('actual Space keyboard path exports freshly marked replacement, not copied legacy stops')
    file(a,'renamed.wav');assert get_timing()['s1']==[.24,.68]
    say('a different filename with the identical bytes does not detach the timeline')
    file(b)
    assert saved()['tapTimes']==empty
    assert saved()['originalSourceDraft']['tapTimes']==old['tapTimes']
    denied()
    say('same filename, duration and byte count but different content detaches the timeline')
    button('chooseSavedTimingSource');button('confirmTimingReview')
    assert len(confirms)==1;denied()
    say('a previously heard legacy original cannot be declared against a different clip')

    file(a)
    # Modern checksum-bearing save with no sibling original: attach A; source
    # selection cannot rebind its reviewed timing to B, even after direct review.
    bound_original=dict(original_verified,originalSourceDraft=None)
    load(bound_original);assert get_timing()['s2']==[1.2,1.7]
    file(b);button('chooseSavedTimingSource');button('confirmTimingReview')
    assert len(confirms)==1;denied()
    say('known expected legacy bytes reject attachment of wrong audio despite explicit review action')

    file(a)
    with_padas=dict(manual_state,padaBounds=[[.1,.49],[.55,.89],[1.05,1.43],[1.6,2.]])
    load(with_padas)
    page.evaluate("""() => {window.RealAudioContext=window.AudioContext;
       const go=window.teAutoTimingAndSwitch;
       window.teAutoTimingAndSwitch=()=>window.job=go();
       window.AudioContext=class extends RealAudioContext {
         decodeAudioData(buf){return new Promise((ok,no)=>{
          window.releaseDecode=()=>super.decodeAudioData(buf).then(ok,no);
         });}
       };
    }""")
    button('teAutoTimingAndSwitch')
    page.wait_for_function("typeof window.releaseDecode==='function'")
    page.locator('#dev-input').fill('ग ग\nगो गो')
    button('runPipeline')
    page.evaluate("""async()=>{releaseDecode();
       await Promise.race([job,new Promise((_,reject)=>setTimeout(()=>reject(Error('late decode timeout')),5000))]);
       window.AudioContext=RealAudioContext;
    }""")
    assert saved()['tapTimes']==empty
    denied()
    say('late decoder completion cannot restore discarded marks from the previous source')
    assert not failures,failures
    browser.close()
