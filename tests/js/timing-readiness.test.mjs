import {test} from 'node:test';
import assert from 'node:assert/strict';
import {timingRecord, timingStatus, timingShape, reviewedRecord, usableScores, exportTimingMeta} from '../../src/core/timing-readiness.mjs';
const D = {s1:[{syl:'ta'},{syl:'ti'}],s2:[{syl:'tu'}]};
const T = {s1:[0,0.4],s2:[1.2]};
const C = {s1:[1,0.5],s2:[0.8]};
const make = (m,c=C,reviewed=false) => timingRecord(m,D,T,c,reviewed);
const ready = (r,d=D,t=T,dur=2) => timingStatus(d,t,r,dur);
test('confident complete auto draft (threshold 0.5) exports',()=>assert.equal(ready(make('auto')),'ready'));
test('acoustic estimates with low/missing/out-of-range confidence stay drafts',()=>{
 for (const bad of [{s1:[0.49,0.9],s2:[0.9]}, {s1:[],s2:[]}, {s1:[1],s2:[0.7]},
   {s1:[1, ],s2:[0.9]}, {s1:[1,undefined],s2:[0.9]}, {s1:[1,2],s2:[0.9]},
   {s1:[1,NaN],s2:[0.9]}, {s1:[1,'0.8'],s2:[0.9]}]) assert.equal(ready(make('auto',bad)),'confidence');
});
test('linear/old/unknown stays a draft, valid full-tap is ready',()=>{
 for (const rec of [undefined,null,make('linear'),make('unknown'),{...make('auto'),version:8},{...make('auto'),mode:'other'}]) assert.equal(ready(rec),'unchecked');
 assert.equal(ready(make('tapped',{})),'ready');
});
test('wrong counts, invalid times, ties across rows, bounds fail even after review',()=>{
 for(const t of [{s1:[0],s2:[1.2]},{s1:[0,0.4],s2:[0.4]},{s1:[0,0.4],s2:[0.2]},
  {s1:[0,-1],s2:[1.2]}, {s1:[0,'0.4'],s2:[1.2]},{s1:[0,NaN],s2:[1.2]},
  {s1:[0,0.4],s2:[2]}]) assert.notEqual(ready(timingRecord('tapped',D,t,C,true),D,t),'ready');
 assert.equal(timingShape({s1:[],s2:[]},{s1:[],s2:[]},2),'empty');
});
test('starts, row boundaries and labels must match the checked values after reload',()=>{
 const rec=JSON.parse(JSON.stringify(make('auto')));
 assert.equal(ready(rec),'ready');
 assert.equal(ready(rec,D,{s1:[0,0.5],s2:[1.2]}),'unchecked');
 assert.equal(ready(rec,{s1:[{syl:'ti'},{syl:'ta'}],s2:D.s2}),'unchecked');
});
test('manual confirmation only reuses scores for the matching original marks',()=>{
 const r=make('auto',{s1:[0.3,0.7],s2:[1]});
 assert.equal(ready(reviewedRecord(D,T,r)),'ready');
 const edit={s1:[0,0.6],s2:[1.2]};
 const reviewed=reviewedRecord(D,edit,r);
 assert.deepEqual(reviewed.confidence,{s1:[],s2:[]});
 assert.equal(ready(reviewed,D,edit),'ready');
 assert.equal(ready(reviewed),'unchecked');
});
test('a completed tap is not branded automatic, an old source is not called manual',()=>{
 assert.deepEqual(exportTimingMeta(make('tapped',{})),{generator:'manual',auto_generated:false});
 assert.deepEqual(exportTimingMeta(reviewedRecord(D,T,null)),{generator:'browser-reviewed-unknown'});
 assert.deepEqual(exportTimingMeta(reviewedRecord(D,T,make('linear'))),{generator:'browser-reviewed-linear',auto_generated:true});
 assert.deepEqual(exportTimingMeta(make('auto')),{generator:'browser-v1',auto_generated:true});
});
test('review never emits malformed confidence from an imported session',()=>{
 const bad=make('auto',{s1:[null,1.2],s2:[0.8]}); const r=reviewedRecord(D,T,bad);
 assert.deepEqual(usableScores(r),{s1:[],s2:[0.8]});
});
