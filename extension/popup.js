const cards=document.querySelector("#cards"),quiet=document.querySelector("#quiet")
chrome.storage.local.get("quiet").then(s=>quiet.checked=!!s.quiet)
quiet.onchange=()=>chrome.storage.local.set({quiet:quiet.checked})
async function checkHealth(){
  const status=document.querySelector("#health")
  const help=document.querySelector("#help")
  try{
    const r=await fetch("http://127.0.0.1:18764/health",{cache:"no-store",signal:AbortSignal.timeout(2500)})
    const data=await r.json()
    if(data.service!=="PhishGuard" || !data.ready)throw Error()
    status.textContent="Server online · Both models ready"
    status.style.color="var(--safe)"
    help.textContent="Reload the page if you just started the server."
  }catch{
    status.textContent="Server offline or starting"
    status.style.color="var(--danger)"
    help.textContent="Run start.cmd. Wait for READY, then refresh the website. Check startup.log if startup fails."
  }
  setTimeout(checkHealth,4000)
}
checkHealth()
async function show(){
  try { await renderTab() }
  catch { cards.textContent="Open a website or the test page, then reopen PhishGuard." }
}
async function renderTab(){
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true})
  const frames=await chrome.webNavigation.getAllFrames({tabId:tab.id})||[]
  cards.replaceChildren()
  for(const frame of frames){
    const send=msg=>chrome.tabs.sendMessage(tab.id,msg,{documentId:frame.documentId})
    const s=await send({status:true}).catch(()=>null)
    if(!s||frame.frameId&&!s.locked)continue
    const card=document.createElement("article")
    cards.append(card)
    function add(tag,text){
      const el=document.createElement(tag)
      el.textContent=text
      card.append(el)
      return el
    }
    add("b",s.host)
    add("h2",s.level).style.color=({Safe:"var(--safe)",Dangerous:"var(--danger)",Suspicious:"var(--warn)"})[s.level]||"inherit"
    if(s.scores){
      const bar=add("meter","")
      Object.assign(bar,{low:.4,high:.75,optimum:0,value:s.risk})
      add("b","Risk "+s.risk.toFixed(2)+" · Page "+s.scores.page.toFixed(2)+" · URL "+s.scores.url.toFixed(2))
      if(s.synthetic)add("p","The synthetic URL score is shown for testing only. It does not affect risk.")
    }
    s.reasons.forEach(r=>add("p",r))
    if(s.unlocked)add("b","Unlocked for this scan")
    if(s.level==="Checking"){setTimeout(show,500);return}
    if(s.locked){
      const button=add("button","Review unlock · "+s.locked+" locked")
      button.onclick=()=>{
        button.textContent="I accept the risk — unlock once"
        button.onclick=async()=>{await send({unlock:s.revision});show()}
      }
    }
    add("button","Scan again").onclick=async()=>{await send({retry:true});show()}
  }
  if(!cards.children.length)cards.textContent="No scan available. Reload a regular HTTP or HTTPS tab."
}
show()
