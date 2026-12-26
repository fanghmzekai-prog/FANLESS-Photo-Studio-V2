import assert from 'node:assert/strict'
import {monitor} from '../.agents/skills/fanless-photo-studio-v3/scripts/watch.mjs'
let clicks=0
const windows=[{id:1,app:'Photoshop.exe',title:'Working PSD'}, {id:2,app:'C:\\Nik Collection\\Color.exe',title:'Color Efex Pro 5'}]
const m=monitor({
  list_windows:async()=>windows, get_window:async w=>windows.find(x=>x.id===w.id),
  get_window_state:async ({window})=>({window,screenshots:[{width:600,height:500,id:8}]}),
  click:async()=>clicks++
})
const act=()=>m.act({plugin:'color',control:'Apply',preview:'split',button:'apply',modal:false,index:0,x:60,y:60})
await m.observe('color','Working')
windows[1].title='Notice'
await assert.rejects(act,/window changed/)
windows[1].title='Color Efex Pro 5'
const frame=await m.observe('color','Working')
frame.at-=50000
await assert.rejects(act,/expired/)
await m.observe('color','Working')
assert.equal((await act()).state,'wait-for-host-log')
await assert.rejects(act)
assert.equal(clicks,1)
console.log('Window guard fixtures passed')
