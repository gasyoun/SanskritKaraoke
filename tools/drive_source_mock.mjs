/** Exercise candidate gdriveLoad closure with synthetic responses. No Drive I/O.
 * Run on an applied checkout: node drive_mock.mjs /path/to/candidate. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { runInNewContext } from 'node:vm';

const root=process.argv[2];assert.ok(root);
const app=readFileSync(join(root,'src/scripts/app.js'),'utf8');
const src=readFileSync(join(root,'src/core/source-guard.mjs'),'utf8');
const guard=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
const start=app.indexOf('\nasync function gdriveLoad() {');
const end=app.indexOf('\n}\n',start);
assert.ok(start>=0&&end>start);
const fn=app.slice(start,end+3);
const wave=Buffer.from('synthetic-content-is-not-played'),different=Buffer.from('synthetic-other-file-in-a-folder');
const hash=createHash('sha256').update(wave).digest('hex');
const list=[{id:'neighbor',name:'first.wav',mimeType:'audio/wav'},
 {id:'session',name:'session.json',mimeType:'application/json'},{id:'expected',name:'second.wav',mimeType:'audio/wav'}];
async function scenario({source,version=1,files=list,audio=wave,selectedFile=null,nextPageToken=null,race=false}) {
 let callback,actual=null,state=null;
 const requests=[],messages=[];
 const ctx={
   _gdriveReady:()=>true,_gdriveEnsureToken:async()=>{},_gdOpen:(_name,cb)=>{callback=cb('folder','mock',selectedFile);},
   showMsg:(s)=>messages.push(s),GDRIVE:{accessToken:'MOCK_ONLY'},_GD:{stack:[]},
   document:{getElementById:()=>null},File,chooseDriveAudio:guard.chooseDriveAudio,sha256File:guard.sha256File,
   audioFile:null,audioB64:'',_waveformPcm:null,_waveformFull:null,fingerprintAudio:{clear:()=>{}},
   timingInput:{load:0},_applySession:s=>{state=s;ctx.timingInput.load++;},
   readAudioFile:async(f,r,id)=>{actual={name:f.name,r,id,source:Buffer.from(await f.arrayBuffer()).toString()};},
   fetch:async(raw,opt)=>{
     const url=new URL(raw);assert.equal(url.hostname,'www.googleapis.com');
     assert.equal(opt.headers.Authorization,'Bearer MOCK_ONLY');
     const id=url.pathname.split('/').pop();requests.push(id);
     if (id==='files') return Response.json({files,nextPageToken});
     if (id==='session') return Response.json({version,sourceAudio:source});
     if (id==='expected'){
       if(race)ctx.timingInput.load++;
       return new Response(audio,{headers:{'Content-Type':'audio/wav'}});
     }
     throw Error('Unexpected mock fetch: '+id);
   },encodeURIComponent,
 };
 await runInNewContext(fn+'\ngdriveLoad()',ctx);
 assert.ok(callback);await callback;
 await new Promise(resolve=>setImmediate(resolve));
 return {requests,messages,actual,state};
}
const noSource=await scenario({});
assert.deepEqual(noSource.requests,['files','session']);assert.equal(noSource.actual,null);
const proper=await scenario({source:{driveFileId:'expected',sha256:hash}});
assert.deepEqual(proper.requests,['files','session','expected']);
assert.deepEqual(proper.actual,{name:'second.wav',r:false,id:'expected',source:wave.toString()});
const wrong=await scenario({source:{driveFileId:'expected',sha256:hash},audio:different});
assert.equal(wrong.actual,null);assert.deepEqual(wrong.requests,['files','session','expected']);
const noHash=await scenario({source:{driveFileId:'expected'}});
assert.equal(noHash.actual,null);assert.deepEqual(noHash.requests,['files','session']);
const race=await scenario({source:{driveFileId:'expected',sha256:hash},race:true});
assert.equal(race.actual,null);assert.deepEqual(race.requests,['files','session','expected']);
const pages=await scenario({source:{driveFileId:'expected',sha256:hash},nextPageToken:'p2'});
assert.equal(pages.actual,null);assert.deepEqual(pages.requests,['files']);assert.equal(pages.state,null);
const absent=await scenario({source:{driveFileId:'expected',sha256:hash},files:list.slice(0,2)});
assert.equal(absent.actual,null);assert.deepEqual(absent.requests,['files','session']);
console.log('7/7 mock Drive source rules: no inferred pairing, exact eligible ID+hash, mismatch, no hash, async race, incomplete listing, missing expected.');
