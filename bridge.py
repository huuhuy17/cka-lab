import os,pty,select,fcntl,termios,struct,json,resource
base=os.getcwd()
advanced=os.getenv('CKA_ADVANCED')=='1'
data=os.getenv('CKA_DATA') or base+('/.advanced' if advanced else '/.lab')
extra=['--ro-bind',base+'/advanced.py','/tools/advanced.py','--ro-bind',base+'/node.sh','/tools/node.sh'] if advanced else []
pid,fd=pty.fork()
if pid==0:
    if os.getenv('CKA_DATA'):
        resource.setrlimit(resource.RLIMIT_NOFILE,(128,128))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(8388608,8388608))
    resource.setrlimit(resource.RLIMIT_AS,(536870912,536870912))
    os.execvp('bwrap',['bwrap','--die-with-parent','--unshare-all','--hostname','cka',
        '--ro-bind','/usr','/usr','--symlink','usr/bin','/bin','--symlink','usr/lib','/lib',
        '--symlink','usr/lib64','/lib64','--proc','/proc','--dev','/dev','--tmpfs','/tmp',
        '--ro-bind','/etc/terminfo','/etc/terminfo','--ro-bind',base+'/lab.py','/tools/kubectl',
        '--ro-bind',base+'/vimrc','/etc/vim/vimrc','--ro-bind',base+'/vimrc','/etc/vim/vimrc.tiny',
        '--ro-bind',base+'/bashrc','/tools/bashrc','--symlink','/usr/bin/vim.tiny','/tools/vi',
        '--symlink','/usr/bin/vim.tiny','/tools/vim','--bind',data+'/home','/lab/home','--bind',data+'/db','/lab/db','--chdir','/lab/home',
        *extra,'--clearenv','--setenv','CKA_ADVANCED',str(int(advanced)),'--setenv','HOME','/lab/home','--setenv','PATH','/tools:/usr/bin',
        '--setenv','LANG','C.UTF-8','--setenv','TERM','xterm-256color',
        '/bin/bash','--rcfile','/tools/bashrc','-i'])
buf=b''
try:
    while True:
        ready=select.select([fd,0],[],[])[0]
        if fd in ready:
            data=os.read(fd,65536)
            if not data:break
            os.write(1,data)
        if 0 in ready:
            data=os.read(0,65536)
            if not data:break
            buf+=data
            while b'\n' in buf:
                line,buf=buf.split(b'\n',1)
                msg=json.loads(line)
                if msg.get('cols') and msg.get('rows'):
                    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',msg['rows'],msg['cols'],0,0))
                if isinstance(msg.get('input'),str):
                    os.write(fd,msg['input'].encode())
except OSError:pass
finally:
    os.close(fd)
