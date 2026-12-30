import assert from 'node:assert/strict'
import {ranks,rankFor} from './ranks.mjs'
const combos=new Set()
for(let tries=0;tries<=10;tries++){
 for(let seq=0;seq<2**tries;seq++){
  let best=0,run=0,good=0
  for(let i=0;i<tries;i++){
   if(seq&(1<<i)){run++;good++;best=Math.max(best,run)}else run=0
  }
  const rate=tries?good/tries:0
  for(const follow of [69,70])for(const perfect of [0,Math.min(3,good)])for(const pace of [1,4]){
   const {letter}=rankFor({best,good,perfect,rate,follow,pace})
   combos.add(letter+(!tries?'none':rate<.7?'timing':follow<70?'pace':'stable'))
  }
 }
}
assert.equal(combos.size,11)
for(const r of ranks)console.log(r.letter,[...combos].filter(x=>x.startsWith(r.letter)).length)
assert.equal(rankFor({good:11,best:3,rate:.55,follow:53,perfect:11,pace:4}).letter,'B')
for(const pace of [3.6,3.7,4.3,4.4]){
 assert.equal(rankFor({good:8,best:8,rate:.8,follow:70,perfect:3,pace}).letter,pace===3.7||pace===4.3?'S':'A')
}
