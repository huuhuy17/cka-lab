'use strict'
const fs=require('node:fs'),https=require('node:https'),crypto=require('node:crypto')
const {spawn,execFile}=require('node:child_process'),{promisify}=require('node:util')
const {WebSocketServer}=require('ws')
const {root,config,vm,users,write,read}=require('./accounts')
process.chdir(__dirname)
process.umask(0o077)
const port=9443, sessions=new Map(),attempts=new Map(),active=new Map()
let network=config()
function tls(net){
 return {cert:fs.readFileSync(net.dir+'/cert.pem'),key:fs.readFileSync(net.dir+'/key.pem'),minVersion:'TLSv1.2'}
}
const server=https.createServer(tls(network),handle)
const ws=new WebSocketServer({noServer:true,maxPayload:131072,perMessageDeflate:false})
const assets={
 '/term.js':'node_modules/@xterm/xterm/lib/xterm.js',
 '/fit.js':'node_modules/@xterm/addon-fit/lib/addon-fit.js',
 '/term.css':'node_modules/@xterm/xterm/css/xterm.css',
 '/style.css':'public/style.css'
}
const cookie='__Host-kubelab'
function trusted(req,origin=false){
 return network.hosts.some(h=>req.headers.host===h+':'+port)&&(!origin||req.headers.origin==='https://'+req.headers.host)
}
function session(req){
 const id=(req.headers.cookie||'').split(';').map(v=>v.trim()).find(v=>v.startsWith(cookie+'='))?.slice(cookie.length+1)
 const s=sessions.get(id)
 if(!s)return
 const user=users()[s.name]
 if(s.expires<=Date.now()||!user||user.disabled||s.salt!==user.salt){revoke(s);return}
 return s
}
function revoke(s){
 sessions.delete(s.id)
 for(const client of ws.clients)if(client.session===s)client.terminate()
}
function redirect(res,path){res.writeHead(303,{Location:path});res.end()}
function form(res,failed=false){
 res.setHeader('Content-Type','text/html; charset=utf-8')
 res.end(fs.readFileSync('public/login.html','utf8').replace('<!--error-->',failed?'Đăng nhập thất bại. Kiểm tra tài khoản hoặc thử lại sau.':''))
}
let authenticating=0
async function login(req,res){
 const ip=req.socket.remoteAddress
 let body=''
 for await(const chunk of req){
  body+=chunk
  if(body.length>2048){res.writeHead(413);return res.end()}
 }
 const formData=new URLSearchParams(body)
 const name=(formData.get('name')||'').trim().toLowerCase()
 const password=formData.get('password')||''
 const times=(attempts.get(ip)||[]).filter(t=>Date.now()-t<60000)
 if(times.length>=30||authenticating>=5){res.statusCode=429;return form(res,true)}
 times.push(Date.now());attempts.set(ip,times)
 const all=users()
 const user=Object.hasOwn(all,name)&&all[name]
 authenticating++
 let digest
 try{digest=await promisify(crypto.scrypt)(password,user?.salt||'unknown',64)}
 finally{authenticating--}
 if(!user||user.disabled||!crypto.timingSafeEqual(digest,Buffer.from(user.hash,'hex'))){
  res.statusCode=401;return form(res,true)
 }
 for(const previous of sessions.values())if(previous.name===name)revoke(previous)
 const id=crypto.randomBytes(32).toString('hex')
 sessions.set(id,{id,name,userId:user.id,salt:user.salt,token:crypto.randomBytes(24).toString('hex'),expires:Date.now()+8*3600000})
 res.setHeader('Set-Cookie',cookie+'='+id+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=28800')
 redirect(res,'/')
}
function context(s,level){
 const dir=__dirname+'/'+root+'/students/'+s.userId+'/'+level
 return {key:s.userId+'/'+level,progress:dir+'/progress.json',dir,
  env:{...process.env,CKA_ADVANCED:level==='2'?'1':'0',CKA_DATA:dir+'/data'}}
}
function engine(c,action){
 return promisify(execFile)('/usr/bin/python3',['lab.py',action],{env:c.env,timeout:4000,maxBuffer:512*1024})
  .then(({stdout})=>JSON.parse(stdout))
}
async function route(req,res){
 res.setHeader('Cache-Control','no-store')
 res.setHeader('X-Frame-Options','DENY')
 res.setHeader('X-Content-Type-Options','nosniff')
 res.setHeader('Referrer-Policy','same-origin')
 res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
 if(!trusted(req,req.method==='POST')){res.writeHead(403);return res.end()}
 if(req.url==='/favicon.ico'){res.writeHead(204);return res.end()}
 const s=session(req)
 if(req.method==='POST'){
  if(req.url==='/login')return login(req,res)
  if(req.url==='/logout'){
   if(s)revoke(s)
   res.setHeader('Set-Cookie',cookie+'=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0')
   return redirect(res,'/')
  }
 }
 if(req.method!=='GET'){res.writeHead(405);return res.end()}
 if(!s){
  if(req.url==='/'||req.url==='/advanced')return form(res)
  res.writeHead(401);return res.end()
 }
 if(req.url==='/'||req.url==='/advanced'){
  const advanced=req.url==='/advanced'
  const html=fs.readFileSync('public/index.html','utf8').replace('src="/app.js"','src="/app'+(advanced?2:1)+'.js"')
  res.setHeader('Content-Type','text/html; charset=utf-8');return res.end(html)
 }
 if(['/app1.js','/app2.js'].includes(req.url)){
  const level=req.url[4]
  const c=context(s,level)
  res.setHeader('Content-Type','text/javascript; charset=utf-8')
  res.write('window.lan='+JSON.stringify({name:s.name,level,token:s.token,state:read(c.progress,null)})+';\n')
  if(level==='2')res.write(fs.readFileSync('public/advanced.js','utf8')+'\n')
  return fs.createReadStream('public/app.js').pipe(res)
 }
 if(Object.hasOwn(assets,req.url)){
  res.setHeader('Content-Type',req.url.endsWith('.css')?'text/css':'text/javascript')
  return fs.createReadStream(assets[req.url]).pipe(res)
 }
 res.writeHead(404);res.end()
}
function handle(req,res){route(req,res).catch(()=>{if(!res.headersSent)res.writeHead(500);res.end()})}
server.on('upgrade',(req,socket,head)=>{
 const s=trusted(req,true)&&session(req)
 if(!s||!['/ws1','/ws2'].includes(req.url)||req.headers['sec-websocket-protocol']!==s.token)return socket.destroy()
 ws.handleUpgrade(req,socket,head,client=>connect(client,s,req.url[3]))
})
function connect(client,s,level){
 const c=context(s,level)
 client.session=s
 active.get(c.key)?.terminate()
 active.set(c.key,client)
 const shells=new Map()
 let last=Date.now(),busy=false,ready=false,count=0,second=0
 const current=()=>active.get(c.key)===client&&client.readyState===1
 function send(msg){
  if(!current())return
  if(client.bufferedAmount>1024*1024)return client.terminate()
  client.send(JSON.stringify(msg))
 }
 function stop(proc){
  proc.stdin.end()
  if(proc.exitCode===null)proc.kill()
 }
 function close(){for(const proc of shells.values())stop(proc);shells.clear()}
 client.on('error',()=>client.terminate())
 client.on('close',()=>{close();if(active.get(c.key)===client)active.delete(c.key)})
 client.idle=()=>Date.now()-last>45*60*1000
 fs.mkdirSync(c.dir,{recursive:true})
 const initialized=fs.existsSync(c.env.CKA_DATA+'/db/state')?Promise.resolve():engine(c,'init')
 initialized.then(()=>{ready=true;send({ready:true})}).catch(()=>send({error:'Không mở được dữ liệu lab.'}))
 client.on('message',async raw=>{
  if(!current()||!ready)return
  last=Date.now()
  if(Math.floor(last/1000)!==second){second=Math.floor(last/1000);count=0}
  if(++count>350)return client.terminate()
  try{
   const {op,id,input,cols,rows,state}=JSON.parse(raw)
   if(op==='progress'){
    if(busy)return
    const previous=read(c.progress,{})
    const max=level==='1'?16:20
    if(!Number.isInteger(state.i)||state.i<0||state.i>=max||!Array.isArray(state.flags)||!Array.isArray(state.done))return
    previous.i=state.i
    previous.flags=state.flags.slice(0,max).map(Boolean)
    previous.done=state.done.slice(0,max).map(Boolean)
    previous.notes=String(state.notes||'').slice(0,12000)
    if(!previous.result){
     previous.seconds=Math.max(0,Math.min(Number(state.seconds)||0,7200))
     previous.end=Number.isFinite(state.end)?Math.min(state.end,Date.now()+7200000):null
    }
    write(c.progress,previous);return
   }
   if(op==='reset'||op==='grade'){
    if(busy)return
    busy=true
    try{
     if(op==='reset'){
      close()
      await engine(c,'reset')
      fs.rmSync(c.progress,{force:true})
      send({reset:true})
     }else{
      const saved=read(c.progress,{i:0,flags:[],done:[],seconds:7200})
      if(!saved.result){
       const grade=await engine(c,'grade')
       if(!current())return
       saved.result=grade.passed;saved.checks=grade.checks
       if(saved.end)saved.seconds=Math.max(0,Math.ceil((saved.end-Date.now())/1000))
       delete saved.end
       write(c.progress,saved)
      }
      send({grade:{passed:saved.result,checks:saved.checks}})
     }
    }finally{busy=false}
    return
   }
   if(!Number.isInteger(id)||id<0||id>5)return
   if(op==='open'&&!busy&&!shells.has(id)){
    const proc=spawn('/usr/bin/systemd-run',['--user','--scope','--quiet','--property=TasksMax=48','--property=MemoryMax=256M','--property=CPUQuota=65%','/usr/bin/python3','-I','bridge.py'],{env:c.env,stdio:['pipe','pipe','inherit']})
    shells.set(id,proc)
    proc.stdin.on('error',()=>{})
    proc.stdout.setEncoding('utf8').on('data',output=>{if(shells.get(id)===proc)send({id,output})})
    proc.on('error',()=>send({error:'Không thể mở terminal'}))
    proc.on('exit',()=>{if(shells.get(id)===proc){shells.delete(id);send({id,exit:true})}})
   }
   const proc=shells.get(id)
   if(!proc)return
   if(op==='close'){shells.delete(id);stop(proc);return}
   if(proc.stdin.writableLength>262144)return client.terminate()
   const size=Number.isInteger(cols)&&Number.isInteger(rows)&&cols>0&&cols<=1000&&rows>0&&rows<=500?{cols,rows}:{}
   proc.stdin.write(JSON.stringify({...size,input:typeof input==='string'?input:undefined})+'\n')
  }catch(e){send({error:'Không xử lý được yêu cầu. Hãy thử tải lại trang.'})}
 })
}
setInterval(()=>{
 const next=config()
 if(next.dir!==network.dir){server.setSecureContext(tls(next));network=next}
 const all=users()
 for(const s of sessions.values())if(s.expires<=Date.now()||all[s.name]?.salt!==s.salt||all[s.name]?.disabled)revoke(s)
 for(const c of ws.clients)if(c.idle())c.terminate()
},2000).unref()
server.listen(port,vm,()=>console.log('KubeLab LAN https://'+vm+':'+port))
