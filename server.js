const http = require("node:http"), fs = require("node:fs"), {spawn,execFileSync} = require("node:child_process")
const {WebSocketServer} = require("ws")
process.chdir(__dirname)
const advanced=process.env.CKA_ADVANCED==='1'
const port = Number(process.env.PORT || 8765)
const files = {
  '/':'public/index.html','/app.js':'public/app.js','/style.css':'public/style.css',
  '/term.js':'node_modules/@xterm/xterm/lib/xterm.js',
  '/fit.js':'node_modules/@xterm/addon-fit/lib/addon-fit.js',
  '/term.css':'node_modules/@xterm/xterm/css/xterm.css'
}
function lab(action){
  return JSON.parse(execFileSync('/usr/bin/python3',['lab.py',action],{encoding:'utf8'}))
}
lab('init')
const server=http.createServer((req,res)=>{
  const path=Object.hasOwn(files,req.url) && files[req.url]
  if(!path){res.writeHead(404);return res.end()}
  res.setHeader('Content-Type',({'css':'text/css','js':'text/javascript','html':'text/html'})[path.split('.').pop()]+'; charset=utf-8')
  res.setHeader('X-Frame-Options','DENY')
  res.setHeader('Cache-Control','no-store')
  if(advanced && req.url==='/app.js')res.write(fs.readFileSync('public/advanced.js','utf8')+'\n')
  fs.createReadStream(path).pipe(res)
})
const ws=new WebSocketServer({noServer:true,maxPayload:131072})
server.on('upgrade',(req,socket,head)=>{
  if(!['localhost','127.0.0.1'].some(h=>req.headers.host===h+':'+port && req.headers.origin==='http://'+req.headers.host))return socket.destroy()
  ws.handleUpgrade(req,socket,head,client=>ws.emit('connection',client))
})
ws.on('connection',client=>{
  const shells=new Map()
  function send(msg){if(client.readyState===1)client.send(JSON.stringify(msg))}
  function close(){for(const proc of shells.values())proc.stdin.end();shells.clear()}
  client.on('close',close)
  client.on('message',data=>{
    try{
      const {op,id,input,cols,rows}=JSON.parse(data)
      if(op==='reset'){
        for(const other of ws.clients)if(other!==client)other.close()
        close()
        return send({reset:lab('reset')})
      }
      if(op==='grade')return send({grade:lab('grade')})
      if(!Number.isInteger(id)||id<0||id>5)return
      if(op==='open'&&!shells.has(id)){
        const proc=spawn('/usr/bin/python3',['bridge.py'],{stdio:['pipe','pipe','inherit']})
        shells.set(id,proc)
        proc.stdin.on('error',()=>{})
        proc.stdout.setEncoding('utf8').on('data',output=>{if(shells.get(id)===proc)send({id,output})})
        proc.on('exit',()=>{if(shells.get(id)===proc){shells.delete(id);send({id,exit:true})}})
      }
      const proc=shells.get(id)
      if(!proc)return
      if(op==='close'){shells.delete(id);proc.stdin.end()}
      else proc.stdin.write(JSON.stringify({input,cols,rows})+'\n')
    }catch(e){console.error(e);send({error:'Không xử lý được yêu cầu.'})}
  })
})
server.listen(port,'127.0.0.1',()=>console.log('KubeLab http://127.0.0.1:'+port))
