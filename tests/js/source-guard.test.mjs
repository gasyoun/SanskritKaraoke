/** Source identity unit tests wrap the actual browser timing gate. No source audio or network. */
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto} from 'node:crypto';

const guard=await import('../../src/core/source-guard.mjs');
const stock=await import('../../src/core/timing-readiness.mjs');
const {sourceRevision,importOriginalSession,separateOnApply,sha256File,recordingSelection,chooseDriveAudio,
 taskTicket,bindFinishedTimeline,confirmOriginalTimeline,retainSourceOnReopen,sourceAwareTimedExport}=guard;
const getRows=()=>({s1:[{syl:'ta',type:'laghu'},{syl:'śā',type:'guru'}],s2:[{syl:'tu',type:'laghu'}]});
const getView=()=>({chosen:'editor',mode:'user',scheme:'IAST',raw:'ta śā\nt u',halves:['त शा','तु'],syllables:getRows()});
const oldSession=()=>({version:1,devInput:'पुराणं पाठम्',dev1:'त शा',dev2:'तु',syls:getRows(),
    tapTimes:{s1:[0.1,0.35],s2:[0.7]},settings:{sylMode:'user'},extra:{editorNote:'preserve'}});
const rec=(hash='a'.repeat(64),sel=1,status='hashed')=>({status,selection:sel,sha256:hash});
const t0=()=>({s1:[.1,.35],s2:[.7]});
const audioFile=(bytes, name='chant.m4a')=>Object.assign(new Blob([bytes],{type:'audio/mp4'}),{name,lastModified:100});
const manual=(v,r,edit=0)=>bindFinishedTimeline(taskTicket(v,r,edit),v,r,edit,'fresh_manual').binding;
const listened={explicitlyChoseAudio:true,listenedToAllMarks:true};

test('exact imported version is immutable; raw and applied witnesses remain separate',()=>{
 const s=oldSession(),a=importOriginalSession(s);
 s.syls.s1[0].syl='apparent edit';s.tapTimes.s2[0]=4;s.extra.editorNote='mutated';
 assert.equal(a.original.devInput,'पुराणं पाठम्');
 assert.equal(a.view.raw,'त शा\nतु'); assert.equal(a.original.syls.s1[0].syl,'ta');
 assert.equal(a.original.tapTimes.s2[0],.7); assert.equal(a.original.extra.editorNote,'preserve');
 assert.throws(()=>{a.original.tapTimes.s1[0]=0.2;},TypeError);
 assert.throws(()=>{a.view.syllables.s1.push({syl:'other'});},TypeError);
});
test('unrecognized old metadata preserves original but is not automatically bound',()=>{
 const s=oldSession();delete s.settings.sylMode;const a=importOriginalSession(s);
 assert.ok(Object.isFrozen(a.original)); assert.equal(a.revision,null);
 assert.equal(confirmOriginalTimeline(a,a.view,rec(),t0(),listened).status,'not_original_source');
});
test('same count, different text archives old timeline without copying marks to new',()=>{
 const v=getView(),next={...v,raw:'ka śā\ntu',halves:['क शा','तु'],syllables:getRows()};
 next.syllables.s1[0].syl='ka';const old={times:t0(),recordingSHA:rec().sha256,markEvidence:{label:'historical'}};
 const result=separateOnApply(v,next,old);
 assert.equal(result.status,'new_draft'); assert.deepEqual(result.timeline.times,{s1:[],s2:[]});
 assert.equal(result.timeline.markEvidence,null); assert.deepEqual(result.detached[0].times,t0());
 assert.equal(result.detached[0].source.raw,v.raw);assert.equal(result.detached[0].recordingSHA,old.recordingSHA);
 old.times.s1[0]=0.2; assert.equal(result.detached[0].times.s1[0],0.1);
 assert.ok(Object.isFrozen(result.detached[0].times.s1));
});
test('NFC and line endings equivalent; actual whitespace changes, weights and modes are not',()=>{
 const old=getView(),v={...old,raw:'ta s\u0301a\u0304\r\nt u',syllables:getRows()};
 v.syllables.s1[1].syl='s\u0301a\u0304';assert.equal(sourceRevision(old),sourceRevision(v));
 assert.notEqual(sourceRevision(old),sourceRevision({...v,raw:v.raw.replace('t u','tu')}));
 assert.notEqual(sourceRevision(old),sourceRevision({...old,mode:'std'}));
 assert.notEqual(sourceRevision(old),sourceRevision({...old,scheme:'DEV'}));
 assert.notEqual(sourceRevision(old),sourceRevision({...old,halves:[...old.halves].reverse()}));
 v.syllables.s1[1].type='laghu';assert.notEqual(sourceRevision(old),sourceRevision(v));
 assert.equal(sourceRevision({...v,chosen:'unresolved'}),null);
});
test('cosmetic fields do not detach a current timeline',()=>{
 const v=getView(),live={times:t0()};
 const r=separateOnApply(v,{...v,foo:'ignored',syllables:{s1:v.syllables.s1.map(o=>({...o,row:7,col:5})),s2:v.syllables.s2}},live);
 assert.equal(r.status,'same_source');assert.equal(r.timeline,live);
});
test('same named equal length files do not authenticate; renamed identical bytes authenticate',async ()=>{
 const hash=(f)=>sha256File(f,webcrypto);
 const f1=audioFile('abc'),f2=audioFile('xyz'),f3=audioFile('abc','different.m4a');
 assert.equal(f1.size,f2.size);assert.equal(f1.name,f2.name);
 assert.equal(await hash(f1),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');
 assert.notEqual(await hash(f1),await hash(f2));assert.equal(await hash(f1),await hash(f3));
 await assert.rejects(()=>hash(audioFile('')),/unusable/);
 await assert.rejects(()=>sha256File(f1,{}),/unavailable/);
});
test('older async hash never attaches to a fresh selection even if it completes last',async ()=>{
 let resolveFirst,resolveLater;
 const r=recordingSelection(file=>new Promise(resolve=>{if(file==='first')resolveFirst=resolve;else resolveLater=resolve;}));
 const stale=r.select('first');assert.equal(r.get().status,'pending');
 const latest=r.select('later');resolveLater('b'.repeat(64));const after=await latest;
 resolveFirst('a'.repeat(64));assert.equal((await stale).status,'superseded');
 assert.equal(after,r.get());assert.equal(r.get().sha256,'b'.repeat(64));
});
test('clear or failed hashing prevents source verification',async ()=>{
 let resolveFirst;const s=recordingSelection(()=>new Promise(resolve=>resolveFirst=resolve));
 const r=s.select('one');s.clear();resolveFirst('a'.repeat(64));assert.equal((await r).status,'superseded');
 assert.equal(s.get().status,'empty');
 const f=recordingSelection(async ()=>{throw Error('codec or bytes unavailable');});const result=await f.select('x');
 assert.equal(result.status,'unavailable');assert.equal(result.sha256,null);
});
test('Drive never chooses just the first or only candidate without explicit identity',()=>{
 const fs=[{id:'a',name:'first.wav',mimeType:'audio/wav'},{id:'b',name:'second.m4a',mimeType:'audio/mp4'},
     {id:'j',name:'session.json',mimeType:'application/json'}];
 assert.equal(chooseDriveAudio(fs).status,'explicit_selection_needed');
 assert.equal(chooseDriveAudio(fs.slice(0,1)).status,'explicit_selection_needed');
 assert.deepEqual(chooseDriveAudio(fs,'b'),{status:'selected',fileId:'b'});
 assert.deepEqual(chooseDriveAudio(fs,null,'b'),{status:'selected',fileId:'b'});
 assert.equal(chooseDriveAudio(fs,'b','a').status,'selection_conflict');
 assert.equal(chooseDriveAudio(fs,'x','x').status,'requested_audio_missing');
 assert.equal(chooseDriveAudio([...fs,fs[1]],'b').status,'selection_conflict');
 assert.equal(chooseDriveAudio(fs,null,'j').status,'requested_audio_missing');
});
test('reparse, newer job, or reselection invalidates older timing estimation ticket',()=>{
 const v=getView(), r=rec(), t=taskTicket(v,r,4);
 assert.equal(bindFinishedTimeline(t,v,r,4,'fresh_auto').status,'bound');
 assert.equal(bindFinishedTimeline(t,v,r,5,'fresh_auto').status,'stale_task');
 assert.equal(bindFinishedTimeline(t,{...v,raw:'new but not applied'},r,4,'fresh_auto').status,'stale_task');
 assert.equal(bindFinishedTimeline(t,v,rec(r.sha256,2),4,'fresh_auto').status,'stale_task');
 assert.equal(bindFinishedTimeline(t,v,r,4,'imported_stale').status,'no_fresh_timing');
 assert.equal(taskTicket(v,rec(null,2,'pending'),4),null);
});
test('legacy manual confirmation only applies to unchanged, explicitly selected original and exact marks',()=>{
 const a=importOriginalSession(oldSession()),v=a.view,r=rec();
 assert.equal(confirmOriginalTimeline(a,v,r,t0()).status,'explicit_original_review_needed');
 assert.equal(confirmOriginalTimeline(a,v,r,t0(),{explicitlyChoseAudio:true}).status,'explicit_original_review_needed');
 const m=t0();m.s1[1]=.4;
 assert.equal(confirmOriginalTimeline(a,v,r,m,listened).status,'not_original_timeline');
 assert.equal(confirmOriginalTimeline(a,{...v,raw:a.original.devInput},r,t0(),listened).status,'not_original_source');
 const accepted=confirmOriginalTimeline(a,v,r,t0(),listened);
 assert.equal(accepted.binding.origin,'confirmed_original');assert.equal(accepted.binding.audioSHA,r.sha256);
});
test('legacy expected hash mismatch or malformed declaration cannot be overridden by a checkbox',()=>{
 const s=oldSession();s.sourceAudio={sha256:'b'.repeat(64)};let a=importOriginalSession(s);
 assert.equal(confirmOriginalTimeline(a,a.view,rec(),t0(),listened).status,'audio_mismatch');
 assert.equal(confirmOriginalTimeline(a,a.view,rec('b'.repeat(64)),t0(),listened).status,'bound');
 s.sourceAudio.sha256='filename or unknown digest';a=importOriginalSession(s);
 assert.equal(confirmOriginalTimeline(a,a.view,rec(),t0(),listened).status,'expected_audio_unresolved');
});
test('new source guard inherits actual #270 readiness and must not rescue low confidence',()=>{
 const v=getView(),a=rec(),b=manual(v,a),times=t0(),low=stock.timingRecord('auto',v.syllables,times,{s1:[.7,.49],s2:[.7]});
 assert.equal(stock.timingStatus(v.syllables,times,low,1),'confidence');
 assert.equal(sourceAwareTimedExport(b,v,a,stock.timingStatus(v.syllables,times,low,1)),'confidence');
 const good=stock.timingRecord('tapped',v.syllables,times,null);
 assert.equal(stock.timingStatus(v.syllables,times,good,1),'ready');
 assert.equal(sourceAwareTimedExport(b,v,a,stock.timingStatus(v.syllables,times,good,1)),'ready');
 assert.equal(sourceAwareTimedExport(b,v,a,null),'timing_unverified');
});
test('actual #270 exact rows and marks can be ready while source hash or raw draft is wrong',()=>{
 const v=getView(),a=rec(),b=manual(v,a),t=t0(),motion=stock.timingRecord('tapped',v.syllables,t,null);
 const r=stock.timingStatus(v.syllables,t,motion,1);assert.equal(r,'ready');
 assert.equal(sourceAwareTimedExport(b,{...v,raw:'other text, no render yet'},a,r),'text_source_changed');
 assert.equal(sourceAwareTimedExport(b,v,rec('b'.repeat(64)),r),'audio_mismatch');
 assert.equal(sourceAwareTimedExport(b,v,rec(null,2,'pending'),r),'audio_pending');
 assert.equal(sourceAwareTimedExport(b,v,rec(null,2,'empty'),r),'audio_unverified');
 const moved=getView();moved.syllables.s1[0].type='guru';
 assert.equal(stock.timingStatus(moved.syllables,t,motion,1),'ready');
 assert.equal(sourceAwareTimedExport(b,moved,a,r),'text_source_changed');
});
test('round-trip evidence remains bound only to identical source and audio bytes',()=>{
 const v=getView(),a=rec(),e=manual(v,a);
 const d=JSON.parse(JSON.stringify(e));assert.equal(retainSourceOnReopen(d,v,rec(a.sha256,5)),'source_matches');
 assert.equal(retainSourceOnReopen({...d,origin:'imported_but_unknown'},v,a),'invalid_source_binding');
 assert.equal(retainSourceOnReopen({...d,audioSHA:null},v,a),'audio_unverified');
});
