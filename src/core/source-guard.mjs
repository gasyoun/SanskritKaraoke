/**
 * Draft companion to SanskritKaraoke #270; not installed in the application.
 * Describes the utterance+bytes to which marks belong. Existing readiness still
 * owns timestamp shape, confidence and review. Never accepts a positional remap.
 */
const rows=['s1','s2'];
const digestPattern=/^[0-9a-f]{64}$/;
const modes=new Set(['user','std']);
const choices=new Set(['saved','editor']);
const nonempty=x=>typeof x==='string'&&x.trim().length>0;
const epoch=x=>Number.isSafeInteger(x)&&x>=0;
const object=x=>x!==null&&typeof x==='object';
const validHash=x=>typeof x==='string'&&digestPattern.test(x);
const text=x=>x.replace(/\r\n/g,'\n').normalize('NFC');
const deepFreeze=x=>{
 if(object(x)&&!Object.isFrozen(x)){for(const v of Object.values(x))deepFreeze(v);Object.freeze(x);}
 return x;
};
const clone=x=>JSON.parse(JSON.stringify(x));
const ok=(binding)=>Object.freeze({status:'bound',binding:Object.freeze(binding)});
const error=status=>Object.freeze({status,binding:null});

export function sourceRevision(view){
 if(!view||!choices.has(view.chosen)||!modes.has(view.mode)||!nonempty(view.scheme)||!nonempty(view.raw) ||
    !Array.isArray(view.halves)||view.halves.length!==2||!view.halves.every(nonempty))return null;
 const rs=[];
 for(const k of rows){
   if(!Array.isArray(view.syllables?.[k])||!view.syllables[k].length)return null;
   const m=[];
   for(const s of view.syllables[k]){
     if(!nonempty(s?.syl)||!['guru','laghu'].includes(s.type))return null;
     m.push([text(s.syl),s.type]);
   }
   rs.push(m);
 }
 // Translation, diagram layout and UI colours contain no timing-source identity.
 // Keep row divisions and text intact; do NOT delete internal whitespace or nasal signs.
 return JSON.stringify([1,view.chosen,view.mode,view.scheme,text(view.raw),view.halves.map(text),rs]);
}

export function viewOfSavedSession(session){
 if(session?.version!==1||!nonempty(session.dev1)||!nonempty(session.dev2))return null;
 return {chosen:'saved',mode:session.settings?.sylMode,scheme:'DEV',
     raw:session.dev1+'\n'+session.dev2,halves:[session.dev1,session.dev2],syllables:session.syls};
}

export function importOriginalSession(session){
 if(!object(session))throw new TypeError('session JSON required');
 const expectedSHA=session.sourceAudio?.sha256??null;
 // Archive the original document by value, including draft text which may disagree
 // with the compiled halves. This never silently mutates either witness.
 const snapshot=deepFreeze(clone(session));
 const view=viewOfSavedSession(snapshot);
 return deepFreeze({original:snapshot,view,revision:sourceRevision(view),expectedSHA,
     invalidExpectedSHA:expectedSHA!==null&&!validHash(expectedSHA)});
}

export function separateOnApply(appliedView,nextView,live,detached=[]){
 const from=sourceRevision(appliedView),to=sourceRevision(nextView);
 if(from&&from===to)return {status:'same_source',timeline:live,detached};
 let previous=detached;
 if(live?.times&&rows.some(k=>Array.isArray(live.times[k])&&live.times[k].length)){
   // The caller must supply the prior *applied* view, not a newly changed text box.
   const archived=deepFreeze(clone({source:appliedView??null,revision:from,
     recordingSHA:live.recordingSHA??null,times:live.times,markEvidence:live.markEvidence??null}));
   previous=Object.freeze([...detached,archived]);
 }
 return {status:to?'new_draft':'source_unresolved',timeline:{times:{s1:[],s2:[]},markEvidence:null,recordingSHA:null},detached:previous};
}

export async function sha256File(file,cryptoAPI=globalThis.crypto){
 if(!cryptoAPI?.subtle?.digest || !file || typeof file.arrayBuffer!=='function')throw new TypeError('digest unavailable');
 const bytes=await file.arrayBuffer();
 if(!(bytes instanceof ArrayBuffer)||bytes.byteLength===0)throw new TypeError('unusable audio bytes');
 return Array.from(new Uint8Array(await cryptoAPI.subtle.digest('SHA-256',bytes)),
     x=>x.toString(16).padStart(2,'0')).join('');
}

export function recordingSelection(digestFile=sha256File){
 let seq=0,state=Object.freeze({status:'empty',selection:0,sha256:null});
 return Object.freeze({
   get:()=>state,
   clear:()=>{state=Object.freeze({status:'empty',selection:++seq,sha256:null});return state;},
   select:async (file)=>{
     const id=++seq;
     state=Object.freeze({status:'pending',selection:id,sha256:null});
     try{
       const sha=await digestFile(file);
       if(id!==seq)return Object.freeze({status:'superseded',selection:id,sha256:null});
       if(!validHash(sha))throw new TypeError('digest returned wrong format');
       state=Object.freeze({status:'hashed',selection:id,sha256:sha});return state;
     }catch{
       if(id!==seq)return Object.freeze({status:'superseded',selection:id,sha256:null});
       state=Object.freeze({status:'unavailable',selection:id,sha256:null});return state;
     }
   }
 });
}

export function chooseDriveAudio(files,expectedFileId=null,explicitFileId=null){
 const isAudio=f=> f && nonempty(f.id) && (String(f.mimeType??'').startsWith('audio/') ||
      (f.mimeType==='application/octet-stream' && /\.(m4a|mp3|wav|aac|ogg|opus|flac|webm)$/i.test(String(f.name??''))));
 const items=(Array.isArray(files)?files:[]).filter(isAudio);
 if(expectedFileId&&explicitFileId&&expectedFileId!==explicitFileId)return {status:'selection_conflict',fileId:null};
 const desired=expectedFileId??explicitFileId;
 if(!desired)return {status:'explicit_selection_needed',fileId:null};
 const matched=items.filter(f=>f.id===desired);
 if(matched.length!==1)return {status:matched.length?'selection_conflict':'requested_audio_missing',fileId:null};
 // This is a selected ID, not proof: bytes before export must match an expected SHA
 // or be explicitly confirmed as the attached bytes for an unchanged legacy original.
 return {status:'selected',fileId:desired};
}

export function taskTicket(view,recording,editEpoch){
 const rev=sourceRevision(view);
 if(!rev||recording?.status!=='hashed'||!validHash(recording.sha256)||!epoch(recording.selection)||!epoch(editEpoch))return null;
 return Object.freeze({revision:rev,audioSHA:recording.sha256,selection:recording.selection,editEpoch});
}

export function bindFinishedTimeline(ticket,currentView,currentAudio,editEpoch,origin){
 if(!['fresh_manual','fresh_auto'].includes(origin))return error('no_fresh_timing');
 const current=taskTicket(currentView,currentAudio,editEpoch);
 if(!ticket||!current||!['revision','audioSHA','selection','editEpoch'].every(k=>ticket[k]===current[k]))return error('stale_task');
 return ok({version:1,revision:ticket.revision,audioSHA:ticket.audioSHA,origin});
}

export function confirmOriginalTimeline(archive,view,recording,times,{explicitlyChoseAudio=false,listenedToAllMarks=false}={}){
 const same=(a,b)=>Array.isArray(a)&&a.length>0&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>Number.isFinite(x)&&x===b[i]);
 const rev=sourceRevision(view);
 if(!archive?.revision||view?.chosen!=='saved'||!rev||rev!==archive.revision)return error('not_original_source');
 if(!rows.every(k=>same(archive.original?.tapTimes?.[k],times?.[k])))return error('not_original_timeline');
 if(archive.invalidExpectedSHA)return error('expected_audio_unresolved');
 if(recording?.status!=='hashed'||!validHash(recording.sha256))return error('audio_unverified');
 if(archive.expectedSHA!=null&&recording.sha256!==archive.expectedSHA)return error('audio_mismatch');
 if(explicitlyChoseAudio!==true||listenedToAllMarks!==true)return error('explicit_original_review_needed');
 return ok({version:1,revision:rev,audioSHA:recording.sha256,origin:'confirmed_original'});
}

export function retainSourceOnReopen(binding,currentView,recording){
 if(binding?.version!==1||!['fresh_manual','fresh_auto','confirmed_original'].includes(binding.origin))return 'invalid_source_binding';
 const rev=sourceRevision(currentView);
 if(!rev||binding.revision!==rev)return 'text_source_changed';
 if(recording?.status==='pending')return 'audio_pending';
 if(recording?.status!=='hashed'||!validHash(recording.sha256)||!validHash(binding.audioSHA))return 'audio_unverified';
 if(recording.sha256!==binding.audioSHA)return 'audio_mismatch';
 return 'source_matches';
}

export function sourceAwareTimedExport(binding,currentView,recording,stockReadiness){
 const state=retainSourceOnReopen(binding,currentView,recording);
 // Do not bypass #270 and do not equate authentication of bytes with accuracy.
 return state==='source_matches'?(typeof stockReadiness==='string'?stockReadiness:'timing_unverified'):state;
}
