// Only resolve files bundled in the HTML. No network fallback.
globalThis.fetch=async url=>{
 const name=new URL(String(url)).pathname.split('/').pop()
 const encoded=binaries[name]
 if(!encoded)throw Error('Thiếu tài nguyên offline: '+name)
 const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0))
 return new Response(bytes,{headers:{'Content-Type':name.endsWith('.wasm')?'application/wasm':'application/octet-stream'}})
}
let invoke
onmessage=async({data:{seq,msg}})=>{
 try{
  if(msg.op==='init'){
   const py=await loadPyodide({indexURL:'file:///offline/',env:{CKA_ADVANCED:msg.level==='2'?'1':'0'}})
   py.FS.mkdirTree('/home/pyodide/yaml')
   for(const [name,src] of Object.entries(sources))py.FS.writeFile('/home/pyodide/'+name,src)
   py.runPython("import sys; sys.path.insert(0,'/home/pyodide'); from shell import rpc")
   invoke=py.globals.get('rpc')
  }
  postMessage({seq,value:JSON.parse(invoke(JSON.stringify(msg)))})
 }catch(e){
  postMessage({seq,error:String(e.message||e).trim().split('\n').slice(-3).join('\n')})
 }
}
