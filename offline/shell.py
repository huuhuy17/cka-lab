"""Command interpreter for the browser. Only virtual files and simulated resources."""
import base64, contextlib, io, json, os, re, shlex, sys, yaml
from copy import deepcopy
import lab

files={}
nodes={}
commands='k kubectl vi vim nano cat echo ls pwd rm cp mv touch grep head tail wc clear history base64 help exit'.split()
if lab.advanced:commands+=['ssh']
def init(snapshot):
    global files
    lab.state={}
    if snapshot:
        lab.state=snapshot['cluster']
        files=snapshot['files']
    else:
        lab.seed()
        files={}
    return {}

def snapshot():
    return dict(cluster=lab.state,files=files)

def filename(name):
    for prefix in ('/home/candidate/','~/','./'):
        if name.startswith(prefix):name=name[len(prefix):]
    if not name or name in ('.','..') or len(name)>180 or any(ord(c)<32 for c in name):
        raise ValueError('Tên file không hợp lệ')
    return name

def read(name):
    name=filename(name)
    if name not in files:raise ValueError(name+': No such file')
    return files[name]

def save_file(name,value):
    name=filename(name)
    if len(value)>400000:raise ValueError('Giới hạn 400.000 ký tự mỗi file')
    files[name]=value

def k(args,stdin=''):
    args=list(args)
    for i,v in enumerate(args):
        if v in ['-f','--filename'] and not ('logs' in args[:i] and v=='-f'):
            if args[i+1]!='-':stdin=read(args[i+1])
            args[i+1]='-'
        elif v.startswith(('--filename=','-f=')):
            path=v.split('=',1)[1]
            if path!='-':stdin=read(path)
            args[i]='-f=-'
    out=io.StringIO()
    old=sys.stdin
    try:
        sys.stdin=io.StringIO(stdin)
        with contextlib.redirect_stdout(out):
            try:lab.cli(args)
            except SystemExit:
                if not out.getvalue():raise ValueError('Lệnh không thành công')
    finally:sys.stdin=old
    return out.getvalue()

def complete(line,id):
    part=re.split(r'[|;>]',line)[-1].lstrip()
    words=part.split()
    if not words or part.endswith(' '):words.append('')
    word=words[-1]
    prefix=''
    if len(words)==1:
        choices=commands+(['apt','apt-get','apt-mark','kubeadm','kubelet','systemctl','sudo'] if id in nodes else [])
    elif words[0] in ('kubectl','k') and not (words[-2] in ('-f','--filename') and 'logs' not in words):
        args=words[1:-1]
        if word.startswith('-') and '=' in word:
            flag,word=word.split('=',1)
            prefix=flag+'='
            args.append(flag)
        elif '/' in word:
            kind,word=word.split('/',1)
            args.append(kind)
            prefix=kind+'/'
        choices=lab.completions(args+[word])
    elif words[0]=='ssh':choices=['worker-1','worker-2']
    else:choices=list(files)
    result=sorted(set(prefix+x for x in choices if x.startswith(word)))
    return {'matches':result,'partial':words[-1]}

def run(cmd,argv,text,id):
    if cmd in ('k','kubectl'):
        if '__node' in argv:raise ValueError('Dùng ssh worker-1 để quản lý node.')
        verbs=[v for v in argv if not v.startswith('-')]
        if 'edit' in verbs and not any(x in verbs[:verbs.index('edit')] for x in lab.command_flags):
            index=argv.index('edit')
            argv[index]='get'
            resource=yaml.safe_load(k(argv+['-o','yaml']))
            if resource['kind']=='List':raise ValueError('Cần tên tài nguyên')
            return dict(editor='vi',name=resource['kind']+'/'+resource['metadata']['name'],content=yaml.safe_dump(resource,sort_keys=False),resource=resource)
        if 'logs' in argv and not any(x in verbs[:verbs.index('logs')] for x in lab.command_flags):
            argv=[x for x in argv if x not in ('-f','--follow') and not x.startswith('--follow=')]
        return k(argv,text)
    if cmd in ('vi','vim','nano'):
        path=argv[0] if argv else 'manifest.yaml'
        return dict(editor=cmd,name=path,content=text if path=='-' else files.get(filename(path),''))
    if cmd=='exit':
        if id in nodes:nodes.pop(id);return 'logout\n'
        return 'Dùng nút × để đóng terminal.\n'
    if cmd=='ssh' and lab.advanced:
        if len(argv)!=1 or argv[0] not in ['worker-1','worker-2']:raise ValueError('ssh worker-1 | ssh worker-2')
        nodes[id]=argv[0]
        return 'Phiên node mô phỏng. Gõ exit để quay lại.\n'
    if cmd=='sudo' and id in nodes:return run(argv[0],argv[1:],text,id)
    if cmd=='hostname':return nodes.get(id,'cka')+'\n'
    if id in nodes and cmd in ['apt','apt-get','apt-mark','kubeadm','kubelet','systemctl']:
        return k(['__node',nodes[id],cmd]+argv)
    if cmd=='help':return 'Lệnh hỗ trợ: '+' '.join(commands)+'\n'+k(['help'])
    if cmd=='ls':return '  '.join(sorted(files))+'\n'
    if cmd=='pwd':return '/home/candidate\n'
    if cmd=='touch':
        for name in argv:files.setdefault(filename(name),'')
        return ''
    if cmd=='cat':return ''.join(text if f=='-' else read(f) for f in argv) if argv else text
    if cmd=='echo':return ' '.join(x for x in argv if x!='-n')+('' if '-n' in argv else '\n')
    if cmd=='rm':
        for path in argv:
            if not path.startswith('-'):files.pop(filename(path),None)
        return ''
    if cmd in ('cp','mv'):
        save_file(argv[1],read(argv[0]))
        if cmd=='mv' and argv[0]!=argv[1]:files.pop(filename(argv[0]))
        return ''
    if cmd=='grep':
        arg=[x for x in argv if not x.startswith('-')]
        if len(arg)>1:text=read(arg[1])
        pattern=arg[0]
        return ''.join(line for line in text.splitlines(True) if (pattern.lower() in line.lower() if '-i' in argv else pattern in line)!=('-v' in argv))
    if cmd in ('head','tail'):
        limit=10
        if argv[:1]==['-n']:limit=int(argv[1]);argv=argv[2:]
        if argv:text=read(argv[0])
        lines=text.splitlines(True)
        return ''.join(lines[:limit] if cmd=='head' else lines[-limit:])
    if cmd=='wc':return str(len(text.splitlines()))+'\n'
    if cmd=='base64':
        if '-d' in argv or '--decode' in argv:return base64.b64decode(text).decode()
        return base64.b64encode(text.encode()).decode()+'\n'
    raise ValueError(f'{cmd}: chưa hỗ trợ. Gõ help để xem danh sách.')

def execute(line,id,stdin=''):
    lexer=shlex.shlex(line,posix=True,punctuation_chars='|>;&')
    lexer.whitespace_split=True
    lexer.commenters=''
    tokens=list(lexer)
    result='';part=[]
    for word in tokens+[';']:
        if word not in ['|',';','&&']:
            part.append(word);continue
        if not part:continue
        redirect=None
        for marker in ['>','>>']:
            if marker in part:
                i=part.index(marker)
                redirect=part[i+1];del part[i:i+2]
                break
        # The browser adapter handles edit and log following. Do not allow
        # native editors, subprocesses, or host paths via the CLI fallback.
        text=run(part[0],part[1:],stdin,id)
        if isinstance(text,dict):return text
        if redirect:
            path=filename(redirect)
            save_file(path,(files.get(path,'') if marker=='>>' else '')+text)
            text=''
        if word=='|':stdin=text
        else:result+=text;stdin=''
        part=[]
    return dict(output=result,node=nodes.get(id))

def rpc(raw):
    req=json.loads(raw)
    op=req['op']
    id=req.get('id',0)
    if op=='init':init(req.get('data'));return json.dumps({'ready':True})
    if op=='grade':return json.dumps({'grade':lab.report()})
    if op=='close':nodes.pop(id,None);return '{}'
    if op=='complete':return json.dumps(complete(req['line'],id))
    before=deepcopy(lab.state),dict(files),dict(nodes)
    try:
        if op=='save':
            value=req['value']
            if req.get('resource'):
                obj=yaml.safe_load(value)
                old=req['resource']
                def ident(o):return o['kind'],o['metadata']['name'],o['metadata'].get('namespace','default')
                if ident(old)!=ident(obj):raise ValueError('Giữ nguyên kind, name và namespace.')
                if lab.get(*ident(old))!=old:raise ValueError('Tài nguyên đã thay đổi. Hãy mở lại.')
                k(['apply','-f','-'],value)
                result=dict(resource=lab.get(*ident(old)))
            else:save_file(req['name'],value);result={}
        else:result=execute(req['line'],id,req.get('stdin',''))
        if before[:2]!=(lab.state,files):
            lab.report()
            result['snapshot']=snapshot()
        return json.dumps(result,allow_nan=False)
    except BaseException:
        lab.state=before[0]
        files.clear();files.update(before[1])
        nodes.clear();nodes.update(before[2])
        raise
