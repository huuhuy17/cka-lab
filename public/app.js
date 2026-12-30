const $=id=>document.getElementById(id)
const paths={
 clock:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
 book:'M12 6Q6 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
 send:'M21 3 3 10l8 3 3 8 7-18-10 10',check:'M4 12l5 5L20 6',
 flag:'M5 22V4q4-3 8 0t7 0v11q-4 3-8 0t-7 0',left:'M15 5l-7 7 7 7',right:'M9 5l7 7-7 7',
 plus:'M5 12h14M12 5v14',trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
 note:'M5 3h14v13l-5 5H5zM14 21v-5h5M9 8h6m-6 4h4',
 expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
 terminal:'M4 6l6 6-6 6m9 0h7',play:'M6 4v16l13-8z',pause:'M8 5v14M16 5v14',
 copy:'M9 9h12v12H9zM15 6V3H3v12h3',cluster:'M12 3l9 5v9l-9 5-9-5V8zM3 8l9 5 9-5m-9 5v9'
}
const icon=(name,size=18)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="${name==='play'?'currentColor':'none'}"><path d="${paths[name]}"/></svg>`
document.querySelectorAll('[data-i]').forEach(i=>i.outerHTML=icon(i.dataset.i))
const advancedExam=!!window.exam2
const lan=window.lan
if(lan){
 const form=document.createElement('form')
 form.action='/logout';form.method='post';form.className='logout'
 const button=document.createElement('button')
 button.textContent=lan.name+' · Đăng xuất'
 form.append(button)
 document.querySelector('.subtitle').replaceWith(form)
 window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
}
if(advancedExam){
 document.title='KubeLab • CKA nâng cao'
 if(!lan)document.querySelector('.subtitle').textContent='CKA • Lab 02 nâng cao'
 document.body.classList.add('advanced')
}
const switchLab=document.createElement('a')
switchLab.href=lan?(advancedExam?'/':'/advanced'):'http://'+location.hostname+':'+(advancedExam?'8765':'8766')+'/'
switchLab.target='_blank'
switchLab.rel='noopener'
switchLab.textContent=advancedExam?'Lab 01 ↗':'Lab 02 nâng cao ↗'
switchLab.className='switchLab'
document.querySelector('.nav .row strong').replaceWith(switchLab)
const tasks=window.exam2||[
['Tạo Namespace và Deployment','Triển khai ứng dụng web cho nhóm phát triển theo các yêu cầu sau.', ['Tạo namespace @team-a@.','Trong namespace này, tạo Deployment tên @web@ sử dụng image @nginx:1.27@.','Cấu hình Deployment chạy @3@ replicas.'],'Dùng @k create deployment --image=... --replicas=...@ rồi kiểm tra bằng @k get pods -n team-a@.'],
['Mở rộng Deployment','Lưu lượng truy cập API tăng cao trong namespace @prod@.',['Tăng số replicas của Deployment @api@ lên @5@. Giữ nguyên image.'],'Dùng @k scale deployment@ với tùy chọn @--replicas@.'],
['Cấu hình ứng dụng','Tạo ConfigMap @settings@ trong namespace @dev@ với hai cặp khóa và giá trị.', ['@MODE=test@','@PORT=8080@'],'Có thể truyền nhiều tùy chọn @--from-literal@ trong một lệnh.'],
['Gắn nhãn cho Node','Chuẩn bị node cho ứng dụng cần ổ đĩa SSD.', ['Gắn nhãn @disk=ssd@ lên node @worker-1@.'],'Dùng @k label node@ và kiểm tra bằng @k get nodes --show-labels@.'],
['Công bố dịch vụ nội bộ','Dùng Deployment @web@ trong @team-a@ đã tạo ở câu 1.', ['Tạo Service @web@ trỏ đến các Pod của Deployment này.','Dùng loại @ClusterIP@, nhận kết nối ở cổng @8080@ và chuyển đến cổng @80@.'],'Dùng @k expose deployment@ với @--port@ và @--target-port@.'],
['Khắc phục lỗi kéo image','Các Pod của Deployment @checkout@ trong @prod@ không khởi động được. Hãy kiểm tra nguyên nhân.', ['Sửa image thành @nginx:1.27@.','Đảm bảo có @2@ replicas chạy với image mới.'],'Kiểm tra @k describe pod@ rồi dùng @k set image@.'],
['Sửa kết nối Service','Service @gateway@ trong @prod@ không chuyển được lưu lượng đến Pod.', ['Sửa selector cho khớp với Deployment @gateway@ và giữ cổng @80@.'],'So sánh nhãn của Pod với @spec.selector@ rồi dùng @k edit svc@.'],
['Tạo Secret','Ứng dụng cần một mật khẩu thử nghiệm trong namespace @data@.', ['Tạo Secret loại generic tên @db-auth@ với khóa @password@ có giá trị @cka123@.'],'Dùng @k create secret generic@ với @--from-literal@.'],
['Bảo trì Node','Chuẩn bị bảo trì node @worker-2@.', ['Ngăn scheduler gán thêm Pod cho node này, giữ các Pod hiện có.'],'Dùng @k cordon@.'],
['Dành riêng Node','Nhóm vận hành cần dành riêng node @worker-1@.', ['Thêm taint @dedicated=ops:NoSchedule@ vào node này.'],'Dùng @k taint nodes@.'],
['Yêu cầu lưu trữ','Viết manifest tạo PersistentVolumeClaim @logs@ trong namespace @data@.', ['Chỉ dùng access mode @ReadWriteOnce@.','Yêu cầu @1Gi@ dung lượng lưu trữ. Không cần PVC ở trạng thái Bound.'],'Dùng @apiVersion: v1@, khai báo @spec.accessModes@ và @spec.resources.requests.storage@.'],
['Chặn lưu lượng vào','Tạo NetworkPolicy tên @deny-in@ trong namespace @dev@.', ['Áp dụng cho mọi Pod, chặn toàn bộ Ingress và không giới hạn Egress.'],'Dùng @networking.k8s.io/v1@, @podSelector: {}@ và @policyTypes: [Ingress]@.'],
['Tạo Role chỉ đọc','Cấp quyền tối thiểu để theo dõi Pod trong namespace @ops@.', ['Tạo Role @pod-reader@ chỉ cho phép @get@, @list@ và @watch@ trên tài nguyên @pods@.'],'Dùng @k create role@ với @--verb@ và @--resource@.'],
['Gán quyền cho ServiceAccount','ServiceAccount @auditor@ đã có trong namespace @ops@.', ['Tạo RoleBinding @read-pods@ trong @ops@ tham chiếu đến Role @pod-reader@.','Gán quyền cho ServiceAccount @ops:auditor@.'],'Dùng @k create rolebinding@ với @--role@ và @--serviceaccount@.'],
['Giới hạn tài nguyên','Điều chỉnh container của Deployment @cache@ trong namespace @dev@.', ['Đặt CPU request là @100m@.','Đặt memory limit là @256Mi@.'],'Dùng @k set resources deployment@ với @--requests@ và @--limits@.'],
['Lập lịch Pod','Dùng nhãn và taint từ câu 4 và 10 để cấu hình Pod trong namespace @ops@.', ['Tạo Pod @probe@ chạy image @nginx:1.27@.','Đặt nodeSelector @disk=ssd@.','Thêm toleration với operator @Equal@ cho @dedicated=ops:NoSchedule@.'],'Tạo YAML bằng @k run ... --dry-run=client -o yaml@ rồi thêm @spec.nodeSelector@ và @spec.tolerations@.']
]
const weight=i=>advancedExam?5:i<4?5:i<12?6:8
const rich=s=>s.replace(/@([^@]+)@/g,'<code>$1</code>')
let state=(lan?lan.state:JSON.parse(localStorage.ckaExam||'null'))||{i:0,flags:[],done:[],seconds:7200}
let live=false
function save(){
 if(!lan){localStorage.ckaExam=JSON.stringify(state);return}
 if(live&&socket.readyState===1){
  const {i,flags,done,seconds,end,notes}=state
  send({op:'progress',state:{i,flags,done,seconds,end,notes}})
 }
}
function render(){
 const i=state.i,[title,intro,items,hint]=tasks[i]
 $('progress').innerHTML='<b>'+state.done.filter(Boolean).length+'/'+tasks.length+'</b> đã làm'
 $('grid').innerHTML=tasks.map((t,j)=>`<button class="${state.done[j]?'done ':''}${i===j?'active ':''}${state.flags[j]?'flagged':''}" title="${t[0]}">${j+1}</button>`).join('')
 Array.from($('grid').children).forEach((b,j)=>b.onclick=()=>go(j))
 $('grid').children[i].scrollIntoView({block:'nearest',inline:'nearest'})
 $('task').innerHTML=`<div class="row">Câu ${i+1} / ${tasks.length} <span class="weight">${weight(i)} điểm</span><button id="flag" class="${state.flags[i]?'on':''}">${icon('flag',16)}${state.flags[i]?'Đã đánh dấu':'Đánh dấu'}</button></div>
 <h1>${title}</h1><div class="context">${icon('cluster',19)} Context <b>cka-lab</b><button id="copy" title="Sao chép lệnh chuyển context">${icon('copy',16)}</button></div>
 <p>${rich(intro)}</p><ul>${items.map((t,j)=>'<li>'+(state.result?(state.result[i][j]?'✅ ':'❌ '):'')+rich(t)+'</li>').join('')}</ul>
 ${review(i)}<details><summary>Gợi ý</summary><p>${rich(hint)}</p></details>`
 $('task').scrollTop=0
 $('copy').onclick=async()=>{await navigator.clipboard.writeText('kubectl config use-context cka-lab');toast('Đã sao chép lệnh chuyển context')}
 $('flag').onclick=()=>{state.flags[i]=!state.flags[i];render()}
 $('done').classList.toggle('active',!!state.done[i])
 $('done').disabled=!!state.result
 $('prev').disabled=i===0
 $('next').innerHTML=(i===tasks.length-1?'Nộp bài':'Câu tiếp')+icon('right')
 $('submit').innerHTML=state.result?'Kết quả':'Nộp bài '+icon('send')
 if(i===tasks.length-1&&state.result)$('next').textContent='Kết quả'
 save();tick()
}
function go(i){state.i=i;render()}
$('prev').onclick=()=>go(state.i-1)
$('next').onclick=()=>state.i===tasks.length-1?submit():go(state.i+1)
$('done').onclick=()=>{state.done[state.i]=!state.done[state.i];render()}
let timerId
function toast(msg){$('toast').textContent=msg;$('toast').style.display='block';clearTimeout(timerId);timerId=setTimeout(()=>$('toast').style.display='none',2500)}
const dialog=$('dialog')
function modal(title,html){
 dialog.innerHTML=`<div class="row"><h2>${title}</h2><button id="close">✕</button></div>`+html
 $('close').onclick=()=>dialog.close()
 if(!dialog.open)dialog.showModal()
}
$('docs').onclick=()=>modal('Tài liệu và hướng dẫn',`<p>${tasks.length} câu • 120 phút • 100 điểm. Nhấn Bắt đầu để tính giờ. Bạn cũng có thể luyện tự do. Đánh dấu “Đã làm” chỉ giúp theo dõi tiến độ. Khi nộp, mỗi yêu cầu trong một câu có trọng số bằng nhau.</p>
<p>Bash thật, kubectl mô phỏng. Gõ <code>k help</code> để xem lệnh. Không có cluster, container hay mạng thực. Dùng Ctrl+Shift+V để dán, Ctrl+C để ngắt lệnh.</p>
<a href="https://kubernetes.io/docs/" target="_blank" rel="noopener">Kubernetes Documentation ↗</a>
<a href="https://kubernetes.io/docs/reference/kubectl/quick-reference/" target="_blank" rel="noopener">kubectl Quick Reference ↗</a><button class="border" onclick="resetExam()">Làm lại từ đầu</button>`)
$('notes').onclick=()=>{
 modal('Ghi chú',`<textarea maxlength="12000" id="memo" placeholder="Ghi chú cho bài thi…"></textarea><small>${lan?'Tự động lưu theo tài khoản':'Tự động lưu trong trình duyệt'}</small>`)
 $('memo').value=state.notes||'';$('memo').oninput=e=>{state.notes=e.target.value;save()};$('memo').focus()
}
const remaining=()=>state.end?Math.max(0,Math.ceil((state.end-Date.now())/1000)):state.seconds
let pending=false
function tick(){
 const t=remaining()
 $('clock').textContent=new Date(t*1000).toISOString().slice(11,19)
 $('clock').style.color=t<600?'#fdab8c':''
 $('timer').innerHTML=state.end?icon('pause',15):icon('play',14)+(t===7200?' Bắt đầu':' Tiếp tục')
 $('timer').title=state.end?'Tạm dừng':'Bắt đầu tính giờ'
 $('timer').hidden=!!state.result
 $('timer').style.display=state.result?'none':'inline-flex'
 if(!t&&!state.result&&!pending&&socket.readyState===1&&(!lan||live))grade()
}
$('timer').onclick=()=>{
 if(state.end){state.seconds=remaining();delete state.end}
 else state.end=Date.now()+state.seconds*1000
 save();tick()
}
setInterval(tick,1000)
function grade(){if(send({op:'grade'}))pending=true}
function submit(){
 if(state.result)return results()
 modal('Nộp bài thi?',`<p>Bạn đã đánh dấu hoàn thành ${state.done.filter(Boolean).length}/${tasks.length} câu. Hệ thống sẽ chấm tất cả tài nguyên hiện tại và dừng đồng hồ.</p><div class="actions"><button onclick="dialog.close()">Quay lại</button><button class="primary" id="confirm">Nộp và chấm điểm</button></div>`)
 $('confirm').onclick=grade
}
$('submit').onclick=submit
const inspectCommands=advancedExam?tasks.map(t=>t[4]):[
 'k -n team-a get deploy web -o yaml','k -n prod get deploy api -o yaml',
 'k -n dev get cm settings -o yaml','k get node worker-1 -o yaml',
 'k -n team-a get svc web -o yaml\nk -n team-a get pods --show-labels',
 'k -n prod get deploy checkout -o yaml','k -n prod get svc gateway -o yaml',
 'k -n data get secret db-auth','k get node worker-2 -o yaml','k get node worker-1 -o yaml',
 'k -n data get pvc logs -o yaml','k -n dev get netpol deny-in -o yaml',
 'k -n ops get role pod-reader -o yaml','k -n ops get rolebinding read-pods -o yaml',
 'k -n dev get deploy cache -o yaml','k -n ops get pod probe -o yaml'
]
function displayValue(value){
 const text=value==null?'Không tìm thấy':typeof value==='string'?value:JSON.stringify(value,null,2)
 return text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
}
function review(i){
 if(!state.result)return ''
 if(!state.checks)return '<p>Đang đọc chi tiết từ lab…</p>'
 const checks=state.checks[i]
 return '<section class="review"><strong>Chi tiết chấm điểm</strong>'+
 (state.legacy?'<p>Bài cũ chỉ lưu kết quả đạt hoặc chưa đạt. Giá trị bên dưới lấy từ lab khi mở lại bài.</p>':'')+
 checks.map(({path,expected,actual,note},j)=>{
  const ok=state.result[i][j]
  const changed=state.legacy && ok!==state.observed[i][j]
  return `<details class="check ${ok?'pass':'fail'}" ${ok&&!changed?'':'open'}>
    <summary>${ok?'Đạt':'Chưa đạt'} · ${displayValue(path)}</summary>
    ${changed?'<p>Kết quả kiểm tra hiện tại đã khác lúc nộp. Điểm gốc được giữ nguyên.</p>':''}
    ${note?'<p>'+displayValue(note)+'</p>':''}
    <b>Yêu cầu</b><pre>${displayValue(expected)}</pre>
    <b>${state.legacy?'Giá trị khi mở lại':'Giá trị lúc nộp'}</b><pre>${displayValue(actual)}</pre>
   </details>`
 }).join('')+'<b>Lệnh kiểm tra</b><pre>'+inspectCommands[i]+'</pre></section>'
}
function results(){
 const scores=state.result.map((r,i)=>weight(i)*r.filter(Boolean).length/r.length)
 const rows=tasks.map(([title],i)=>{
  const missed=state.result[i].filter(v=>!v).length
  return `<button class="result ${missed?'missed':''}" onclick="go(${i});dialog.close()">${i+1}. ${title}<b>${+scores[i].toFixed(2)} / ${weight(i)}</b></button>`
 })
 const missed=rows.filter((_,i)=>state.result[i].includes(false))
 modal('Kết quả bài thi',`<div class="score">${+scores.reduce((a,b)=>a+b,0).toFixed(2)} / 100</div>`+
 (missed.length?`<strong>${missed.length} câu bị trừ điểm</strong><p>Chọn câu để so sánh yêu cầu với kết quả kiểm tra.</p>${missed.join('')}`:'<strong>Đạt tất cả tiêu chí</strong>')+
 '<details><summary>Tất cả ' + tasks.length + ' câu</summary>'+rows.join('')+'</details><div class="actions"><button onclick="dialog.close()">Xem lại</button><button class="primary" onclick="resetExam()">Làm lại</button></div>')
 dialog.scrollTop=0
}
function resetExam(){
 modal('Làm lại từ đầu?',`<p>Xóa tài nguyên mô phỏng, file trong lab, ghi chú và kết quả của lần làm này. Thao tác này không thể hoàn tác.</p><div class="actions"><button onclick="dialog.close()">Hủy</button><button id="reset" class="primary">Xác nhận làm lại</button></div>`)
 $('reset').onclick=()=>send({op:'reset'})
}
const terminals=new Map()
let active=0,socket
function send(msg){
 if(socket.readyState!==1){toast('Mất kết nối terminal. Hãy tải lại trang.');return false}
 socket.send(JSON.stringify(msg));return true
}
function fit(){
 const entry=terminals.get(active)
 if(!entry)return
 entry.fit.fit()
 const {cols,rows}=entry.term
 $('size').textContent=cols+' × '+rows
 if(socket.readyState===1)send({id:active,cols,rows})
}
function selectTab(id){
 active=id
 $('tabs').replaceChildren()
 for(const [i,{el,term}] of terminals){
  el.hidden=i!==id
  const b=document.createElement('button')
  b.className=i===id?'current':''
  b.innerHTML=icon('terminal')+' Terminal '+(i+1)+' <span title="Đóng terminal">×</span>'
  b.onclick=e=>{
   if(e.target.tagName!=='SPAN')return selectTab(i)
   send({op:'close',id:i});term.dispose();el.remove();terminals.delete(i)
   if(!terminals.size)addTab()
   else selectTab(i===active?terminals.keys().next().value:active)
  }
  $('tabs').append(b)
 }
 $('tabs').querySelector('.current').scrollIntoView({block:'nearest',inline:'nearest'})
 fit();terminals.get(id).term.focus()
}
function addTab(){
 if(terminals.size>=6)return toast('Tối đa 6 terminal')
 let id=0;while(terminals.has(id))id++
 const el=document.createElement('div');el.className='shell';$('shells').append(el)
 const term=new Terminal({cursorBlink:true,fontSize:innerWidth<760?12:15,lineHeight:1.25,fontFamily:'"DejaVu Sans Mono", monospace',scrollback:5000,theme:{background:'#0d1421',foreground:'#dbe4f3',cursor:'#90bafa',brightBlue:'#659cff',blue:'#659cff',brightGreen:'#55d6a3',cyan:'#6bdcf4',yellow:'#ffd280'}})
 const addon=new FitAddon.FitAddon()
 term.loadAddon(addon);term.open(el);addon.fit()
 terminals.set(id,{term,el,fit:addon})
 term.onData(input=>send({id,input}))
 term.attachCustomKeyEventHandler(e=>{
  if(e.ctrlKey&&e.shiftKey&&['C','V'].includes(e.key.toUpperCase())){
   if(e.type==='keydown'){
    e.preventDefault()
    if(e.key.toUpperCase()==='C')navigator.clipboard.writeText(term.getSelection())
    else navigator.clipboard.readText().then(t=>term.paste(t)).catch(()=>toast('Hãy cấp quyền dán trong trình duyệt'))
   }
   return false
  }
  return true
 })
 send({op:'open',id,cols:term.cols,rows:term.rows})
 selectTab(id)
}
$('add').onclick=addTab
$('clear').onclick=()=>{const term=terminals.get(active)?.term;term?.clear();term?.focus()}
$('expand').onclick=()=>document.body.classList.toggle('full')
new ResizeObserver(fit).observe($('shells'))
$('split').onpointerdown=e=>{
 $('split').setPointerCapture(e.pointerId)
 $('split').onpointermove=e=>document.documentElement.style.setProperty('--pane',Math.min(innerWidth*.62,e.clientX)+'px')
 $('split').onlostpointercapture=()=>$('split').onpointermove=null
}
socket=lan?new WebSocket('wss://'+location.host+'/ws'+lan.level,lan.token):new WebSocket('ws://'+location.host)
function connected(){live=true;save();$('status').className='ok';$('status').textContent='Đã kết nối';addTab();tick();if(state.result&&!state.checks)grade()}
socket.onopen=()=>{if(!lan)connected()}
socket.onclose=()=>{live=false;$('status').className='';$('status').textContent='Mất kết nối • tải lại trang';pending=false}
socket.onmessage=e=>{
 const m=JSON.parse(e.data),entry=terminals.get(m.id)
 if(m.ready)connected()
 if(m.output)entry?.term.write(m.output)
 if(m.exit)entry?.term.writeln('\r\nPhiên đã đóng. Nhấn + để mở terminal mới.')
 if(m.error){pending=false;toast(m.error)}
 if(m.grade){
  pending=false
  const old=!!state.result
  if(old){
   state.legacy=true
   state.observed=m.grade.passed
  }else{
   state.seconds=remaining();delete state.end;state.result=m.grade.passed
  }
  state.checks=m.grade.checks
  render()
  if(!old)results()
 }
 if(m.reset){live=false;if(!lan)localStorage.removeItem('ckaExam');location.reload()}
}
render()
