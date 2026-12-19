let state={level:"Checking",reasons:[]}, signature="", revision=0, timer, banner, unlocked=false
const held=new Set()
const inputs=()=>Array.from(document.querySelectorAll("input")).filter(i=>kind(i))
function kind(i){
  if (["hidden","submit","button","checkbox","radio"].includes(i.type)) return
  if (i.type==="password") return "password"
  const hints=[i.name,i.id,i.autocomplete,i.placeholder,i.getAttribute("aria-label")].join(" ")
  if (/otp|one.time|verification.code|passcode|\bpin\b|security.code/i.test(hints)) return "one-time-code"
  if (/cc-number|cc-csc|card.?number|cvv|cvc/i.test(hints)) return "card"
  if (/password|passwd/i.test(hints)) return "password"
}
function protect(){
  const fields=new Set(inputs())
  for(const i of held) if(!fields.has(i)||unlocked||state.level==="Safe"){
    i.disabled=false
    held.delete(i)
  }
  if(!unlocked && state.level!=="Safe") for(const i of fields) if(!i.disabled){
    held.add(i)
    i.disabled=true
  }
}
function clean(raw,originOnly=false){
  try{
    const u=new URL(raw,location.href)
    return (u.origin+(originOnly?"":u.pathname)).slice(0,4096)
  }catch{return "invalid"}
}
function snapshot(){
  const fields=inputs(), actions=new Set()
  for(const i of fields) if(i.form){
    actions.add(clean(i.form.action,true))
    for(const button of i.form.querySelectorAll("[formaction]")) actions.add(clean(button.formAction,true))
  }
  const origins=(selector,key)=>Array.from(document.querySelectorAll(selector)).slice(0,20).map(i=>clean(i[key],true))
  const text=[]
  let size=0
  for(const el of document.querySelectorAll("h1,h2,h3,p,label,button")){
    if(el.isContentEditable||el.closest("[contenteditable]")||!el.getClientRects().length) continue
    const line=el.innerText.trim()
    text.push(line)
    size+=line.length
    if(size>=6000) break
  }
  return {url:clean(location.href),title:document.title.slice(0,300),text:text.join(" ").slice(0,6000),
    fields:fields.slice(0,32).map(kind),actions:[...actions],links:origins("a[href]","href"),scripts:origins("script[src]","src")}
}
async function render(){
  banner?.remove()
  if(unlocked||["Safe","Checking"].includes(state.level)) return
  const current=revision
  const {quiet}=await chrome.storage.local.get("quiet")
  if(current!==revision||unlocked||(!inputs().length && (quiet||state.level==="Unavailable"))) return
  banner=document.createElement("aside")
  banner.style.cssText="all:initial!important;position:fixed!important;top:16px!important;right:16px!important;z-index:2147483647!important"
  const root=banner.attachShadow({mode:"closed"})
  root.innerHTML=`<style>
    section{color-scheme:dark;width:min(310px,76vw);padding:18px;background:#152132;color:#e3eaf3;
      border:1px solid #38485e;border-top:3px solid var(--accent);border-radius:14px;
      box-shadow:0 10px 36px #0005;font:14px/1.5 system-ui;overflow-wrap:anywhere}
    strong{color:var(--accent);font-size:16px}p{margin:10px 0}b{font-weight:600}
    div{display:flex;flex-wrap:wrap;gap:9px;margin-top:16px}
    button{appearance:none;color:#f4f7fb;background:#233247;border:1px solid #667991;
      font:600 13px/1.4 system-ui;padding:9px 14px;border-radius:8px;cursor:pointer}
    button:last-child{background:#215551;border-color:#4b9188}
    button:hover{background:#344961}button:last-child:hover{background:#286963}
    button:focus-visible{outline:2px solid #98dcd3;outline-offset:3px}
  </style><section role="alert"><strong></strong><p></p><b></b><div><button>Dismiss</button><button>Retry scan</button></div></section>`
  root.querySelector("section").style.setProperty("--accent",state.level==="Dangerous"?"#ff9e97":"#edc081")
  root.querySelector("strong").textContent="PhishGuard · "+state.level
  root.querySelector("p").textContent=state.reasons.join(" ")
  root.querySelector("b").textContent=held.size?"Sensitive fields locked. Open the extension to review and unlock.":"Check the address before continuing."
  const [dismiss,retry]=root.querySelectorAll("button")
  dismiss.onclick=()=>banner.remove()
  retry.onclick=()=>refresh(true)
  document.documentElement.append(banner)
}
function refresh(force=false){
  const page=snapshot(), next=JSON.stringify(page)
  if(!force&&signature===next){protect();return}
  signature=next
  unlocked=false
  const id=++revision
  state={level:"Checking",reasons:[]}
  protect()
  banner?.remove()
  clearTimeout(timer)
  timer=setTimeout(async()=>{
    const result=await chrome.runtime.sendMessage({page}).catch(()=>null)
    if(id!==revision)return
    state=result||{level:"Unavailable",reasons:["Reload the page to reconnect."]}
    protect()
    render()
  },120)
}
chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
  if(sender.tab)return
  if(msg.retry) refresh(true)
  if(msg.unlock===revision && state.level!=="Checking"){
    unlocked=true
    protect()
    banner?.remove()
  }
  reply({...state,revision,locked:held.size,unlocked,host:location.hostname})
})
document.addEventListener("submit",e=>{
  if([...held].some(i=>i.form===e.target)){e.preventDefault();e.stopImmediatePropagation()}
},true)
new MutationObserver(()=>refresh()).observe(document,{subtree:true,childList:true,characterData:true,attributes:true,
 attributeFilter:["action","formaction","form","type","autocomplete","name","id","placeholder","aria-label","disabled"]})
window.addEventListener("pageshow",()=>refresh(true))
let last=location.href
setInterval(()=>{if(last!==location.href){last=location.href;refresh(true)}},500)
refresh()
