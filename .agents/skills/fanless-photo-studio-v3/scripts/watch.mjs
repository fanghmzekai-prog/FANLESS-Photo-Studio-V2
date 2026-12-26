// Use from Codex node_repl with an already initialized @oai/sky session.
// Never guess controls, submit clicks in loops, or issue Photoshop AM calls here.
export function monitor(sky) {
  const signatures = {color:/^Color Efex Pro 5$/i, silver:/^Silver Efex Pro 3$/i,
    analog:/^Analog Efex Pro 3$/i,viveza:/^Viveza 3$/i,
    dfine:/Dfine 2/i,raw:/RAW Presharpener/i,output:/Output Sharpener/i,
    hdr:/HDR Efex Pro 2/i,perspective:/Perspective Efex/i}
  let evidence=null, report=null
  const list=async()=> (await sky.list_windows()).filter(w=>/photoshop\.exe|\\Nik Collection\\/i.test(w.app))
  async function observe(plugin,documentHint,activate=false) {
    evidence=null;report=null
    if (!signatures[plugin]||!documentHint) throw Error("plugin and document title hint required")
    const windows=await list(), host=windows.filter(w=>/photoshop\.exe/i.test(w.app)&&w.title.includes(documentHint))
    const owned=windows.filter(w=>signatures[plugin].test(w.title)&&/\\Nik Collection\\/i.test(w.app))
    if(host.length!==1||owned.length>1) return {state:'ambiguous-or-returning',windows}
    const target=owned[0]??host[0]
    const window=await sky.get_window({id:target.id,app:target.app})
    if(activate)await sky.activate_window({window})
    const v=await sky.get_window_state({window,include_text:true,include_screenshot:true})
    evidence=v
    report={state:'inspect',at:Date.now(),id:target.id,plugin,host:host[0].title,title:v.window.title,documentHint,
      surface:owned.length?'plugin':'photoshop-owned-or-waiting',focus:v.accessibility?.focused_element??null,
      screens:v.screenshots.map((x,i)=>({i,id:x.id,w:x.width,h:x.height})),
      tree:String(v.accessibility?.tree||'').slice(0,1200)}
    return report
  }
  // Human or Codex fills these from the last real frame, not from defaults.
  async function act({plugin,control,preview,button,modal,index,x,y}) {
    const v=evidence,r=report;evidence=null;report=null
    if (!v||r.plugin!==plugin||!control||!['before','after','split','both','notice'].includes(preview)
        ||!['adjust','apply','cancel','notice'].includes(button)||typeof modal!=='boolean'
        ||(modal!==(button==='notice'))|| (button==='apply'&&['before','notice'].includes(preview))) throw Error('observe current plugin, focus, preview and modal first')
    const screen=v.screenshots[index]
    if(!screen||!Number.isInteger(x)||!Number.isInteger(y)||x<0||y<0||x>=screen.width||y>=screen.height)throw Error('invalid frame')
    const now=await list()
    const host=now.filter(w=>/photoshop\.exe/i.test(w.app)&&w.title===r.host)
    const targets=now.filter(w=>w.id===r.id&&w.title===r.title)
    if(Date.now()-r.at>45000 || host.length!==1 || targets.length!==1)
      throw Error('window changed or frame expired, observe again')
    await sky.click({window:v.window,screenshotId:screen.id,x,y})
    if (['apply','cancel'].includes(button)) return {state:'wait-for-host-log',windows:await list()}
    return observe(plugin,r.documentHint)
  }
  return {list,observe,act}
}
