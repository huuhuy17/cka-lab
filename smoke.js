const ws=new (require('ws'))('ws://127.0.0.1:8765',{origin:'http://127.0.0.1:8765'})
ws.on('open',()=>ws.send(JSON.stringify({op:'open',id:0,cols:96,rows:32})))
let sent=false
ws.on('message',data=>{
 const {output}=JSON.parse(data)
 if(output)process.stdout.write(output)
 if(!sent && output?.includes('candidate@cka')){
   sent=true
   ws.send(JSON.stringify({id:0,input:'k get nodes; k get pods -A; test ! -e /home/dev && echo isolated; which nano vi; echo OK_DONE\r'}))
 }else if(output?.includes('OK_DONE') && !output.includes('echo'))ws.close()
})
setTimeout(()=>ws.close(),2500)
