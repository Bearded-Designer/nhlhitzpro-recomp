import test from 'node:test';
import assert from 'node:assert/strict';
import {cues,sample,atTime,length} from '../src/cues.js';
test('No projection or ice dimming during live play',()=>{
  for(const k of ['live','power','pressure'])for(const t of [0,.5,1,10,120]){
    const f=sample(k,t);
    assert.equal(f.projection,0);
    assert.equal(f.ice,1);
  }
});
test('Native envelope durations, goal fallback, hold and fade',()=>{
  for(const [k,d] of [['home',8.1],['away',5.1],['pressure',2.3]]){
    assert.equal(sample(k,d-.1).key,k);
    assert.equal(sample(k,d).key,'live');
    assert.equal(sample(k,d+10,true).key,k);
    assert.ok(sample(k,d-.1).energy<sample(k,0).energy);
  }
  assert.ok(sample('home',0).energy>sample('away',0).energy);
});
test('Every cue is in the timed sequence, which loops',()=>{
  const seen=new Set();
  for(let t=0;t<length;t+=.025){
    let {key,elapsed,duration}=atTime(t);
    seen.add(key);
    assert.ok(elapsed>=-1e-7 && elapsed<duration);
    for(const k of ['energy','house','ice','projection','beams']){
      const v=sample(key,elapsed)[k]; assert.ok(v>=0&&v<=1);
    }
  }
  assert.deepEqual(seen,new Set(Object.keys(cues)));
  assert.deepEqual(atTime(length),atTime(0));
});

import {profile,applyProfile,ledHue} from '../src/cues.js';
test('Reference timing, colors, validation, restore',()=>{
  const defaults=profile(),duration=length;
  const p=profile();p.cues.home.duration=9.1;p.cues.power.color='#3400FF';
  applyProfile(p);
  assert.equal(length,duration+1);
  assert.equal(sample('home',8.9).key,'home');
  assert.equal(ledHue('power'),0x3400ff);
  assert.equal(ledHue('live'),null);
  const before=profile();
  p.cues.home.energy=0;p.cues.intro.duration=NaN;
  assert.throws(()=>applyProfile(p));
  assert.deepEqual(before,profile());
  applyProfile();
  assert.deepEqual(defaults,profile());
  assert.equal(length,duration);
});
