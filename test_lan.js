// Use two disposable accounts passed on stdin. Run against a running LAN instance.
const fs=require('fs'),https=require('https'),assert=require('assert/strict'),WS=require('ws')
const {config,vm}=require('./accounts'),ca=fs.readFileSync(config().dir+'/cert.pem')
const origin='https://'+vm+':9443'
function req(path,cookie='',data=null){
 return new Promise((resolve,reject)=>{
  const r=https.request(origin+path,{ca,method:data?'POST':'GET',headers:{cookie,origin}},res=>{
   let body='';res.on('data',b=>body+=b);res.on('end',()=>resolve({code:res.statusCode,body,cookie:res.headers['set-cookie']?.[0].split(';')[0]}))
  })
  r.on('error',reject);r.end(data)
 })
}
async function login([name,password]){
 const res=await req('/login','',new URLSearchParams({name,password}).toString())
 assert.equal(res.code,303)
 return res.cookie
}
async function open(cookie,level){
 const app=await req('/app'+level+'.js',cookie)
 const {token,state}=JSON.parse(app.body.split('\n')[0].slice(11,-1))
 const socket=new WS(origin.replace('https','wss')+'/ws'+level,token,{ca,origin,headers:{cookie}})
 const send=obj=>socket.send(JSON.stringify(obj))
 let out='',messages=[]
 socket.on('message',buf=>{
  const msg=JSON.parse(buf)
  if(msg.output)out+=msg.output
  else messages.push(msg)
 })
 async function until(fn){
  for(let i=0;i<140;i++){
   if(fn())return
   await new Promise(r=>setTimeout(r,50))
  }
  throw Error('Timeout '+JSON.stringify(messages)+' '+out.slice(-300))
 }
 async function command(cmd){
  out='';send({id:0,input:cmd+'\r'})
  await until(()=>out.includes('candidate@cka'))
  return out
 }
 await until(()=>messages.some(m=>m.ready))
 send({op:'open',id:0,cols:110,rows:30})
 await until(()=>out.includes('candidate@cka'))
 return {socket,send,command,until,messages,state}
}
async function main(){
 const [a,b]=fs.readFileSync(0,'utf8').trim().split('\n').map(s=>s.split(/\s+/))
 assert(a[0].startsWith('test_')&&b[0].startsWith('test_'))
 assert.equal((await req('/app1.js')).code,401)
 const [alice,bob]=await Promise.all([login(a),login(b)])
 const [x,y,z]=await Promise.all([open(alice,1),open(bob,1),open(alice,2)])
 const id='marker'+Date.now()
 assert.match(await x.command('echo private > '+id+'; k create ns '+id),/created/)
 for(const lab of [y,z])assert.match(await lab.command('test ! -e '+id+' && k get ns '+id),/not found/)
 y.send({op:'progress',state:{i:3,seconds:7200,flags:[],done:[],notes:'note'}})
 y.send({op:'grade'})
 await y.until(()=>y.messages.some(m=>m.grade))
 x.send({op:'reset'})
 await x.until(()=>x.messages.some(m=>m.reset))
 assert.match(await y.command('k get nodes'),/worker-1/)
 assert.match(await z.command('k -n prod rollout history deploy/search'),/nginx:broken/)
 const reloaded=await open(bob,1)
 assert.equal(reloaded.state.notes,'note');assert.equal(reloaded.state.result.length,16)
 assert.equal((await req('/logout',bob,'x')).code,303)
 assert.equal((await req('/app1.js',bob)).code,401)
 await req('/logout',alice,'x')
 console.log('Passed: TLS, access control, concurrent shells, file/cluster isolation, reset, saved progress, grade, logout')
}
main().then(()=>process.exit(0)).catch(e=>{console.error(e.message);process.exit(1)})
