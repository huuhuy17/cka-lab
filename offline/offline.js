// Browser adapter. Each lab has its own saved workspace under this file's URL.
const level=window.exam2?'2':'1'
const storageKey='kubelab-v1-'+level
const store={
 data:{},ephemeral:false,
 get(name){return this.data[name]},
 set(name,value){
  this.data[name]=value
  try{localStorage.setItem(storageKey,JSON.stringify(this.data))}
  catch{this.ephemeral=true;document.getElementById('status').textContent='Chưa lưu · Hãy xuất bản sao'}
 },
 clear(){this.data={};try{localStorage.removeItem(storageKey)}catch{}}
}
try{store.data=JSON.parse(localStorage.getItem(storageKey)||'{}')}catch{store.ephemeral=true}
function switchLevel(){
 if(editing&&!confirm('Đóng trình soạn thảo và bỏ thay đổi chưa lưu?'))return
 location.hash=level==='1'?'lab2':'lab1'
}
window.addEventListener('hashchange',()=>location.reload())
function offlineHelp(){
 modal('KubeLab Offline',`<p>Lab 0${level} · ${tasks.length} câu · 120 phút · 100 điểm. Bấm Bắt đầu khi muốn tính giờ. Chọn liên kết bên trên danh sách câu để đổi đề.</p>
 <p>Gõ <code>help</code> hoặc <code>k help</code>. Tab gợi ý, ↑ ↓ xem lại lệnh. Dùng Ctrl+V để dán. File trong terminal là file ảo của đề này.</p>
 <p><code>vi demo.yaml</code> mở chế độ Vim. Nhấn <code>i</code> để nhập, Esc rồi <code>:wq</code> để lưu và thoát. Dùng <code>nano demo.yaml</code> để soạn thảo trực tiếp.</p>
 <p>${store.ephemeral?'Trình duyệt không lưu được dữ liệu. Hãy xuất bản sao trước khi đóng trang.':'Bài được lưu trong trình duyệt. Xuất bản sao trước khi đổi máy, đổi vị trí file hoặc xóa dữ liệu trình duyệt.'}</p>
 <div class="off-tools"><button id="export">Xuất bản sao</button><button id="restore">Nhập bản sao</button><button onclick="resetExam()">Làm lại đề này</button></div>
 <small>Bản sao gồm file, ghi chú và tài nguyên của đề hiện tại. Chỉ nhập file JSON của bạn.</small>`)
 $('export').onclick=()=>{
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([JSON.stringify({version:1,level,data:store.data})],{type:'application/json'}))
  link.download='KubeLab-0'+level+'.json';link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1500)
 }
 $('restore').onclick=()=>{
  const file=document.createElement('input');file.type='file';file.accept='.json'
  file.onchange=async()=>{
   try{
    if(!file.files[0]||file.files[0].size>4500000)throw Error('File không hợp lệ hoặc vượt 4,5 MB.')
    const {version,level:target,data}=JSON.parse(await file.files[0].text())
    if(target!==level||version!==1)throw Error('Hãy mở đúng đề của bản sao.')
    const ex=data.exam
    if(!ex||!Number.isInteger(ex.i)||!tasks[ex.i]||!Array.isArray(ex.flags)||!Array.isArray(ex.done)||!Number.isFinite(ex.seconds)||ex.seconds<0||ex.seconds>7200||(ex.end&&!Number.isFinite(ex.end))||
      (ex.result&&!tasks.every((t,i)=>Array.isArray(ex.result[i])&&ex.result[i].length===t[2].length&&Array.isArray(ex.checks[i])))||
      (data.workspace&&(!data.workspace.cluster||!data.workspace.files)))throw Error('Bản sao không hợp lệ.')
    if(!confirm('Thay toàn bộ bài hiện tại bằng dữ liệu trong bản sao?'))return
    localStorage.setItem(storageKey,JSON.stringify(data))
    location.reload()
   }catch(e){alert(e.message)}
  }
  file.click()
 }
}

let editing=null
function editFile(doc,request,finish){
 const pane=document.createElement('section')
 pane.className='editor'
 pane.innerHTML='<header><strong></strong><button class="primary">Lưu và thoát</button><button>Đóng</button></header><div class="editStatus"></div>'
 document.querySelector('.workspace').append(pane)
 document.body.classList.add('editing')
 const label=pane.querySelector('strong'),status=pane.querySelector('.editStatus')
 const vim=doc.editor!=='nano'
 const cm=CodeMirror(el=>pane.insertBefore(el,status),{
  value:doc.content,mode:'yaml',theme:'nord',keyMap:vim?'vim':'default',
  indentUnit:2,tabSize:2,indentWithTabs:false,lineNumbers:true,lineWrapping:true,
  extraKeys:{'Ctrl-S':()=>saveDoc(false),'Ctrl-X':()=>quit(false)}
 })
 let original=doc.content,mode=vim?'NORMAL':'SOẠN THẢO',saving=false
 function info(msg=''){
  label.textContent=(cm.getValue()!==original?'● ':'')+doc.name
  status.classList.toggle('warn',!!msg)
  status.textContent=msg||mode+(vim?'   i · nhập    Esc · lệnh    :wq · lưu    :q! · bỏ':'   Ctrl+S · lưu    Ctrl+X · thoát')
 }
 function quit(force){
  if(saving)return
  if(!force&&original!==cm.getValue()){info('Chưa lưu. Dùng :wq để lưu hoặc :q! để bỏ.');return}
  editing=null;pane.remove();document.body.classList.remove('editing')
  fit();terminals.get(active)?.term.focus();finish()
 }
 async function saveDoc(close){
  if(saving)return
  saving=true
  const value=cm.getValue()
  try{
   const r=await request({op:'save',name:doc.name,resource:doc.resource,value})
   if(r.resource)doc.resource=r.resource
   original=value;saving=false
   if(close)quit(false)
   else{info();status.textContent='Đã lưu · '+doc.name;cm.focus()}
  }catch(e){saving=false;info(e.message);cm.focus()}
 }
 editing={quit,saveDoc}
 cm.on('change',()=>info())
 cm.on('vim-mode-change',event=>{mode=event.mode.toUpperCase();info()})
 pane.querySelectorAll('button')[0].onclick=()=>saveDoc(true)
 pane.querySelectorAll('button')[1].onclick=()=>{if(original===cm.getValue()||confirm('Bỏ thay đổi chưa lưu?'))quit(true)}
 info();cm.refresh();cm.focus()
}
CodeMirror.Vim.defineEx('write','w',()=>editing?.saveDoc(false))
CodeMirror.Vim.defineEx('wq','wq',()=>editing?.saveDoc(true))
CodeMirror.Vim.defineEx('xit','x',()=>editing?.saveDoc(true))
CodeMirror.Vim.defineEx('quit','q',(_,params)=>editing?.quit(params.input.endsWith('!')))

function offlineTerminal(){
 const channels=new Map(),pendingCalls=new Map()
 const url=URL.createObjectURL(new Blob([$('runtime').textContent],{type:'text/javascript'}))
 const worker=new Worker(url)
 let seq=0
 worker.onmessage=({data})=>{
  const waiting=pendingCalls.get(data.seq);if(!waiting)return
  pendingCalls.delete(data.seq)
  if(data.error)waiting.reject(Error(data.error))
  else{
   if(data.value.snapshot)store.set('workspace',data.value.snapshot)
   waiting.resolve(data.value)
  }
 }
 worker.onerror=e=>{
  for(const promise of pendingCalls.values())promise.reject(Error(e.message||'Không thể khởi động WebAssembly'))
  pendingCalls.clear()
 }
 function request(msg){
  return new Promise((resolve,reject)=>{
   pendingCalls.set(++seq,{resolve,reject})
   worker.postMessage({seq,msg})
  })
 }
 function emit(data){client.onmessage({data:JSON.stringify(data)})}
 const client={readyState:0,send(raw){
  const m=JSON.parse(raw)
  if(m.op==='open'){
   channels.set(m.id,new ConsoleSession(m.id,emit,request));return
  }
  if(m.op==='close'){channels.delete(m.id);request(m);return}
  if(m.op==='reset'){worker.terminate();emit({reset:true});return}
  if(m.op==='grade'){
   Promise.all([...channels.values()].map(c=>c.queue)).then(()=>request(m)).then(emit).catch(e=>emit({error:e.message}))
   return
  }
  if(m.input)channels.get(m.id)?.enqueue(m.input)
 }}
 request({op:'init',level,data:store.get('workspace')}).then(()=>{
  URL.revokeObjectURL(url);$('loading').remove()
  client.readyState=1;client.onopen()
  if(store.ephemeral)$('status').textContent='Lưu tạm · Xuất bản sao trước khi đóng'
 }).catch(e=>{
  $('loading').textContent='Không khởi tạo được bộ chấm. Hãy dùng Chrome hoặc Edge có bật WebAssembly.\n'+e.message
  $('status').textContent='Lỗi khởi tạo'
 })
 return client
}

class ConsoleSession{
 constructor(id,emit,request){
  this.id=id;this.request=request;this.queue=Promise.resolve()
  this.write=output=>emit({id,output})
  this.line='';this.cursor=0;this.history=[];this.h=0;this.oldRows=0
  this.print('\n  \x1b[1;34mKubeLab  /  OFFLINE  0'+level+'\x1b[0m\n\n  '+(level==='2'?'Nâng cao   ·   20 câu   ·   ssh worker-1':'Cơ bản   ·   16 câu   ·   k get nodes')+'\n\n  \x1b[36mk\x1b[0m → kubectl     \x1b[36mTab\x1b[0m → gợi ý     \x1b[36mhelp\x1b[0m → trợ giúp\n  \x1b[36mvi\x1b[0m / \x1b[36mnano\x1b[0m → chỉnh sửa YAML trong trình duyệt\n\n')
  this.draw()
 }
 print(s){this.write(s.replace(/\r?\n/g,'\r\n'))}
 draw(){
  const cols=terminals.get(this.id)?.term.cols||80
  const ps=this.block?'> ':this.node?'root@'+this.node+':~# ':'candidate@cka:~$ '
  const start=this.oldRows?'\x1b['+this.oldRows+'A':''
  const pos=ps.length+this.cursor,end=ps.length+this.line.length
  const rows=Math.floor(pos/cols),lastRow=Math.floor(end/cols)
  let move=''
  if(end%cols===0)move+=' \b'
  if(lastRow>rows)move+='\x1b['+(lastRow-rows)+'A'
  move+='\x1b['+(pos%cols+1)+'G'
  this.write('\r'+start+'\x1b[J\x1b[1;32m'+ps+'\x1b[0m'+this.line+move)
  this.oldRows=rows
 }
 enqueue(data){
  this.queue=this.queue.then(()=>this.input(data)).catch(e=>{this.print('\nerror: '+e.message+'\n');this.oldRows=0;this.draw()})
 }
 async complete(){
  const {matches,partial}=await this.request({op:'complete',id:this.id,line:this.line.slice(0,this.cursor)})
  if(!matches.length)return
  let common=matches[0]
  while(common&&!matches.every(x=>x.startsWith(common)))common=common.slice(0,-1)
  const valueFlags=['--image','--replicas','--from-literal','--namespace','--output','--dry-run','--to-revision','--revision','--serviceaccount','--role','--verb','--resource','--port','--target-port','--requests','--limits','--selector','--tail','--type','--patch','--container','--labels','--filename']
  const suffix=matches.length===1?(valueFlags.includes(common)?'=':' '):''
  if(matches.length>1){this.print('\n'+matches.join('   ')+'\n');this.oldRows=0}
  this.insert(common.slice(partial.length)+suffix)
 }
 insert(s){
  this.line=this.line.slice(0,this.cursor)+s+this.line.slice(this.cursor)
  this.cursor+=s.length
 }
 async enter(){
  this.cursor=this.line.length;this.draw();this.print('\n')
  let line=this.line,stdin=''
  this.line='';this.cursor=this.oldRows=0
  if(this.block){
   if(line!==this.block.end){this.block.text+=line+'\n';return}
   stdin=this.block.text;line=this.block.line;this.block=null
  }else{
   const marker=line.match(/<<\s*['"]?([\w-]+)['"]?/)
   if(marker){this.block={end:marker[1],line:line.replace(marker[0],''),text:''};return}
  }
  line=(this.continuation||'')+line
  this.continuation=''
  if(line.endsWith('\\')){this.continuation=line.slice(0,-1);return}
  line=line.trim()
  if(!line)return
  this.history.push(line);this.h=this.history.length
  if(line==='clear'){this.write('\x1b[2J\x1b[H');return}
  if(line==='history'){this.print(this.history.map((h,i)=>'  '+(i+1)+'  '+h).join('\n')+'\n');return}
  const reply=await this.request({op:'run',id:this.id,line,stdin})
  if(reply.editor){
   this.editor=true
   editFile(reply,this.request,()=>{this.editor=false;this.draw()})
   return
  }
  this.node=reply.node
  if(reply.output){
   this.print(reply.output.replace(/[\x00-\x08\x0b-\x1f\x7f]/g,''))
   if(!reply.output.endsWith('\n'))this.print('\n')
  }
 }
 async input(data){
  if(this.editor)return
  const keys=data.match(/\x1b\[[0-9;]*[A-Za-z~]|\x1bO[A-Z]|\r\n|[\s\S]/gu)||[]
  for(const ch of keys){
   switch(ch){
    case '\r':case '\n':case '\r\n':await this.enter();if(this.editor)return;break
    case '\t':await this.complete();break
    case '\x03':this.print('^C\n');this.block=null;this.continuation='';this.line='';this.cursor=this.oldRows=0;break
    case '\x15':this.line=this.line.slice(this.cursor);this.cursor=0;break
    case '\x0c':this.write('\x1b[2J\x1b[H');this.oldRows=0;break
    case '\x1b[A':case '\x1b[B':
     this.h=Math.max(0,Math.min(this.history.length,this.h+(ch.endsWith('A')?-1:1)))
     this.line=this.history[this.h]||'';this.cursor=this.line.length;break
    case '\x1b[D':this.cursor=Math.max(0,this.cursor-1);break
    case '\x1b[C':this.cursor=Math.min(this.line.length,this.cursor+1);break
    case '\x1b[H':case '\x1bOH':case '\x01':this.cursor=0;break
    case '\x1b[F':case '\x1bOF':case '\x05':this.cursor=this.line.length;break
    case '\x1b[3~':this.line=this.line.slice(0,this.cursor)+this.line.slice(this.cursor+1);break
    case '\x7f':case '\b':
     if(this.cursor){this.line=this.line.slice(0,this.cursor-1)+this.line.slice(this.cursor);this.cursor--}
     break
    default:if(ch>=' ')this.insert(ch)
   }
  }
  this.draw()
 }
}
