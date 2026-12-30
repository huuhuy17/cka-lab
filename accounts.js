const fs=require('node:fs'), crypto=require('node:crypto'), {execFileSync}=require('node:child_process')
const {isIPv4}=require('node:net')
process.umask(0o077)
const root='.lan', vm='192.168.56.105'
const read=(file,def)=>fs.existsSync(file)?JSON.parse(fs.readFileSync(file)):def
function write(file,obj){
 const tmp=file+'.'+crypto.randomUUID()
 fs.writeFileSync(tmp,JSON.stringify(obj),{mode:0o600})
 fs.renameSync(tmp,file)
}
const users=()=>read(root+'/users.json',{})
const config=()=>read(root+'/network.json',null)
function certificate(ip){
 if(ip && ip!=='107.98.39.29' && (!isIPv4(ip)||!/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(ip)))throw Error('Expected an approved LAN IPv4')
 const hosts=[...new Set([vm,...(ip?[ip]:[])])]
 const previous=config()
 if(!previous || String(previous.hosts)!==String(hosts) || process.argv[2]==='renew'){
  const dir=root+'/cert-'+crypto.randomUUID()
  fs.mkdirSync(dir)
  execFileSync('openssl',['req','-x509','-newkey','rsa:3072','-sha256','-nodes','-days','365',
   '-keyout',dir+'/key.pem','-out',dir+'/cert.pem','-subj','/CN=KubeLab LAN',
   '-addext','subjectAltName='+hosts.map(h=>'IP:'+h).join(','),
   '-addext','basicConstraints=critical,CA:FALSE','-addext','extendedKeyUsage=serverAuth'],{stdio:'ignore'})
  write(root+'/network.json',{hosts,dir})
 }
 const net=config()
 console.log('HTTPS:',net.hosts.map(ip=>'https://'+ip+':9443').join(' '))
 console.log('SHA256:',new crypto.X509Certificate(fs.readFileSync(net.dir+'/cert.pem')).fingerprint256)
}
function main([cmd,...names]){
 fs.mkdirSync(root,{recursive:true,mode:0o700})
 if(cmd==='address'||cmd==='renew'||cmd==='init'){
  certificate(cmd==='init'?config()?.hosts[1]:names[0]||config()?.hosts[1]);return
 }
 const all=users()
 if(cmd==='list'){console.log(Object.keys(all).join('\n'));return}
 if(!['add','password','disable'].includes(cmd)||!names.length)throw Error('Usage: ./lan.sh add NAME ... | list | password NAME | disable NAME | address IPv4 | serve')
 const output=[]
 for(const name of names){
  if(!/^[a-z][a-z0-9_-]{2,23}$/.test(name)||name in Object.prototype)throw Error('Invalid username: '+name)
  if(cmd==='add' ? !!all[name] : !all[name])throw Error('Check username: '+name)
  if(cmd==='disable'){all[name].disabled=true;continue}
  const pass=crypto.randomBytes(18).toString('base64url')
  const salt=crypto.randomBytes(16).toString('hex')
  const hash=crypto.scryptSync(pass,salt,64).toString('hex')
  all[name]={id:all[name]?.id||crypto.randomUUID(),salt,hash}
  output.push(name+'  '+pass)
 }
 write(root+'/users.json',all)
 if(output.length)console.log(output.join('\n'))
}
if(require.main===module)main(process.argv.slice(2))
module.exports={users,config,vm,read,write,root}
