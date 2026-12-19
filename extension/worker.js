chrome.runtime.onMessage.addListener((message,sender,reply)=>{
  if (!sender.tab || !message.page) return
  fetch("http://127.0.0.1:18764/scan",{
    method:"POST", headers:{"Content-Type":"application/json","X-PhishGuard":"1"},
    credentials:"omit",redirect:"error",body:JSON.stringify(message.page),signal:AbortSignal.timeout(15000)
  }).then(r=>{if(!r.ok) throw Error(); return r.json()})
    .catch(()=>({level:"Unavailable",reasons:["Local scan failed. Start PhishGuard and retry."]}))
    .then(reply)
  return true
})
