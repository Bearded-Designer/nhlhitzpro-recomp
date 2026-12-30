import test from 'node:test';
import assert from 'node:assert/strict';
import {atTime,sample,length,sequence,applyProfile,profile} from '../src/cues.js';
import {staging,showScore} from '../src/presentation.js';
function play(t){
  const step=atTime(t);
  const frame=sample(step.key,step.elapsed);
  return Object.assign(frame,staging(frame,step,'',step.elapsed),showScore(step.index));
}
test('ANA-CLIP-02 · bright ice before the two strips return',()=>{
  const start=sequence[0][1]-1;
  const rings=play(start),fade=play(start+.5),white=play(start+1),orange=play(start+1.5);
  assert.equal(rings.projection,1);
  assert.ok(fade.projection>0 && fade.projection<.5 && fade.ice>rings.ice);
  assert.equal(white.projection,0);
  assert.equal(white.ice,1);
  assert.ok(white.bandLight<.2);
  assert.equal(orange.bandLight,1);
  assert.equal(orange.bands,'live');
  assert.equal(orange.routine,false);
  assert.equal(play(start+4).routine,true);
});
test('ANA-CLIP-03 · center header, ribbons and picture switch on separate frames',()=>{
  const start=sequence.slice(0,3).reduce((sum,[,d])=>sum+d,0);
  for(const [sec,crown,bands,main] of [
    [0,'live','live','live'],[.04,'power','live','live'],
    [.08,'power','power','live'],[.12,'power','power','power']]){
    const f=play(start+sec);
    assert.deepEqual([f.crown,f.bands,f.main],[crown,bands,main]);
    assert.equal(f.ice,1);assert.equal(f.projection,0);
  }
});
test('ANA-01 · one home goal, Toronto retains the minor, then scores',()=>{
  const snapshots=[
    [13,'power','5:08',1,3,'2:00'],
    [20,'home','4:48',2,3,'1:40'],
    [27,'power','3:53',2,3,'0:45'],
    [32,'away','3:49',2,4,null]
  ];
  for(const [t,key,time,home,away,advantage] of snapshots){
    const f=play(t);
    assert.deepEqual([f.key,f.time,f.home,f.away,f.advantage],[key,time,home,away,advantage]);
    assert.equal(f.pp,advantage!==null);
    const replay=play(t+length);
    assert.deepEqual([replay.key,replay.time,replay.home,replay.away,replay.advantage],
                     [key,time,home,away,advantage]);
  }
  assert.equal(play(20).spot,1);
  const visitor=play(32);
  assert.equal(visitor.spot,0);
  assert.equal(visitor.bands,'live');
  assert.equal(visitor.routine,true);
  assert.equal(visitor.ice,1);
  assert.equal(play(20).home,2); // seek back after the away goal
});
test('Manual interruptions protect active play and held home spot',()=>{
  for(const key of ['power','live','pressure','away']){
    const f=sample(key,0), tracks=staging(f,null,'intro',10);
    assert.equal(tracks.projectionMode,null);assert.equal(tracks.spot,0);
    assert.equal(f.ice,1);assert.equal(f.projection,0);
  }
  assert.equal(staging(sample('home',15,true),null,'live',15,true).spot,1);
});
test('Shortened or extended lighting presets never change game snapshots',()=>{
  try{
    const p=profile();p.cues.intro.duration=1;p.cues.power.duration=7;p.cues.home.duration=1;
    applyProfile(p);
    const advantage=[];
    for(let t=0;t<length;t+=.04){
      const f=play(t);
      if(f.source && advantage.at(-1)!==f.time)advantage.push(f.time);
      if(['live','pressure','power','away'].includes(f.key)){
        assert.equal(f.ice,1);assert.equal(f.projection,0);
      }
    }
    assert.deepEqual(advantage,['5:08','4:48','3:53','3:49']);
  }finally{applyProfile()}
});
