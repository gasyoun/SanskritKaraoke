import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { exportFallbackDisplayEnds as ends } from '../../src/core/export-display-timeline.mjs';
import { timingRecord, timingStatus } from '../../src/core/timing-readiness.mjs';

const code = await readFile(new URL('../../src/core/karaoke-frame.js', import.meta.url), 'utf8');
const { currentSylIndex, isKeyActive, updateCamera, drawStoryFrame } = await import(
  `data:text/javascript;base64,${Buffer.from(code).toString('base64')}`
);
const taps = Object.freeze({ s1: Object.freeze([.13, .387]), s2: Object.freeze([.917, 1.435]) });
const rows = { s1: [{col: 0, type: 'laghu', syl: 'ta'}, {col: 1, type: 'laghu', syl: 'ti'}],
               s2: [{col: 0, type: 'laghu', syl: 'tu'}, {col: 1, type: 'laghu', syl: 'te'}] };
const explicit = [[.1,.36],[.37,.63],[.88,1.42],[1.43,1.65]];
const pos = {s1: {0:{x:15,y:25,r:5},1:{x:35,y:45,r:5}},
             s2: {0:{x:15,y:55,r:5},1:{x:35,y:75,r:5}}};
const near = (actual, want) => assert.ok(Math.abs(actual-want) < 1e-9, `${actual} vs ${want}`);

test('off-grid last onsets remain exactly authored and cover the first 24/30 fps frame', () => {
  for (const fps of [24,30]) {
    const w = ends(taps, null, 1.77, fps);
    near(w.s1,.644); near(w.s2,1.735);
    for (const key of ['s1','s2']) {
      const onset = taps[key].at(-1);
      const frame = Math.ceil(onset * fps) / fps;
      assert.equal(currentSylIndex(taps[key], frame),1);
      assert.equal(isKeyActive(key, frame, taps, rows, null),false);
      assert.equal(isKeyActive(key, frame, taps, rows, null, w),true);
      assert.equal(isKeyActive(key, w[key], taps, rows, null, w),false);
    }
  }
  assert.deepEqual(taps,{s1:[.13,.387],s2:[.917,1.435]});
});

test('a one-frame display minimum does not cross the next onset or recording end', () => {
  const times = {s1:[.68,.694],s2:[.730,.949]};
  const w=ends(times,null,.95,24);
  near(w.s1,.730);near(w.s2,.950);
  assert.equal(isKeyActive('s1',.7299,times,rows,null,w),true);
  assert.equal(isKeyActive('s1',.730,times,rows,null,w),false);
  assert.equal(isKeyActive('s2',.730,times,rows,null,w),true);
  assert.equal(isKeyActive('s2',.95,times,rows,null,w),false);
  const short=ends({s1:[.50,.51],s2:[]},null,1,30);
  near(short.s1,.51+1/30);
  assert.ok(isKeyActive('s1',16/30,{s1:[.50,.51],s2:[]},rows,null,short));
  assert.equal(isKeyActive('s1',.499,{s1:[.50,.51],s2:[]},rows,null,short),false);
});

test('has a bounded display-only fallback even for one mark, does not create data for an empty half', () => {
  const times={s1:[0],s2:[]};
  const w=ends(times,null,2,30);
  assert.deepEqual(w,{s1:.3});
  assert.equal(isKeyActive('s2',.15,times,rows,null,w),false);
});

test('only missing endpoints fall back; explicitly authored ends stay inclusive', () => {
  assert.deepEqual(ends(taps,explicit,1.77,24),{});
  assert.equal(isKeyActive('s1',.63,taps,rows,explicit,{}),true);
  assert.equal(isKeyActive('s1',.6301,taps,rows,explicit,{}),false);
  const partial=[null,[.37,null],null,[1.43,1.65]];
  const w=ends(taps,partial,1.77,24);
  assert.deepEqual(Object.keys(w),['s1']);near(w.s1,.644);
  assert.equal(isKeyActive('s2',1.65,taps,rows,partial,w),true);
  assert.equal(isKeyActive('s2',1.6501,taps,rows,partial,w),false);
});

test('rejects invalid or undecodable taps; a display plan does not change readiness', () => {
  const bad=[
    {s1:[0],s2:[0]}, {s1:[.7,.3],s2:[1]}, {s1:[.5],s2:[.4]}, {s1:[-.1],s2:[]},
    {s1:[.1],s2:[1.77]}, {s1:[.1],s2:[Infinity]}, {s1:[NaN],s2:[.4]},
    {s1:[.1],s2:['.40']},{s1:[,],s2:[.5]}, {s1:[.1]}, {s1:[],s2:[]},
  ];
  for(const x of bad) assert.equal(ends(x,null,1.77,30),null);
  assert.equal(ends(taps,null,1.2,30),null);
  assert.equal(ends(taps,null,NaN,30),null);
  assert.equal(ends(taps,null,1.77,0),null);
  const before=timingRecord('linear', rows, taps, {});
  assert.ok(ends(taps,null,1.77,30));
  assert.equal(timingStatus(rows,taps,before,1.77),'unchecked');
  assert.equal(timingStatus(rows,taps,timingRecord('tapped',rows,taps,{}),1.77),'ready');
});

test('Story camera and drawing use the same optional visual end without affecting legacy callers', () => {
  const time=.4, w=ends(taps,null,1.77,24);
  const range={minX:0,maxX:99,minY:0,maxY:99};
  const camera={camX:25,camY:25};
  assert.deepEqual(updateCamera(camera,pos,taps,rows,null,time,range,1),camera);
  assert.deepEqual(updateCamera(camera,pos,taps,rows,null,time,range,1,w),{camX:35,camY:45});
  const circles=[];
  const canvas={width:100,height:100};
  const ctx={clearRect(){}, drawImage(){}, beginPath(){}, arc(...a){circles.push(a.slice(0,2));}, fill(){}, stroke(){}};
  drawStoryFrame(ctx,canvas,camera,100,100,100,100,pos,taps,rows,null,time);
  assert.deepEqual(circles,[]);
  drawStoryFrame(ctx,canvas,camera,100,100,100,100,pos,taps,rows,null,time,w);
  assert.deepEqual(circles,[[35,45]]);
});
