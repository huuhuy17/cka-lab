#!/usr/bin/python3
import os,sys,json,yaml,shutil,tempfile,fcntl,base64,re,subprocess
from pathlib import Path
inside=__file__=='/tools/kubectl'
advanced=os.getenv('CKA_ADVANCED')=='1'
if advanced:
    import advanced as adv
    adv.lab=sys.modules[__name__]
root=Path('/lab' if inside else os.getenv('CKA_DATA') or ('.advanced' if advanced else '.lab'))
db=root/'db'
kinds={
 'Namespace':'ns','Node':'no','Pod':'po','Deployment':'deploy','Service':'svc',
 'ConfigMap':'cm','Secret':'secret','ServiceAccount':'sa','Role':'role',
 'RoleBinding':'rolebinding','NetworkPolicy':'netpol','PersistentVolumeClaim':'pvc',
 'PersistentVolume':'pv','Ingress':'ing','CronJob':'cj','Job':'job'}
aliases={s:k for k,v in kinds.items() for s in [v,k.lower(),k.lower()+'s',k.lower()[:-1]+'ies' if k.endswith('y') else k.lower()]}
aliases['ingresses']='Ingress'
cluster=['Namespace','Node','PersistentVolume']
def kind(s):
    if s.lower().split('.')[0] not in aliases:raise ValueError('Unsupported resource: '+s)
    return aliases[s.lower().split('.')[0]]
def obj(k,n,ns='default',**fields):
    api={'Deployment':'apps/v1','Role':'rbac.authorization.k8s.io/v1','RoleBinding':'rbac.authorization.k8s.io/v1','NetworkPolicy':'networking.k8s.io/v1','Ingress':'networking.k8s.io/v1','CronJob':'batch/v1','Job':'batch/v1'}.get(k,'v1')
    m={'name':n}
    if k not in cluster:m['namespace']=ns
    return dict(apiVersion=api,kind=k,metadata=m,**fields)
def resource_key(k,n,ns):return '/'.join((k,'' if k in cluster else ns,n))
def put(o,ns='default'):
    k=o['kind']; m=o['metadata']
    if k not in kinds:raise ValueError('Unsupported kind')
    if k not in cluster:
        ns=m.setdefault('namespace',ns)
        if not get('Namespace',ns):raise ValueError('Namespace '+ns+' not found')
    if advanced and k=='Deployment':adv.record(o)
    state[resource_key(k,m['name'],ns)]=o
def get(k,n,ns='default'):return state.get(resource_key(k,n,ns),{})
def workload(k,n,ns,image,count=1):
    labels={'app':n}
    spec={'containers':[{'name':n,'image':image}]}
    if k=='Deployment':
        spec={'replicas':count,'selector':{'matchLabels':labels},'template':{'metadata':{'labels':labels},'spec':spec}}
    o=obj(k,n,ns,spec=spec)
    o['metadata']['labels']=labels
    return o
def seed():
    state.clear()
    state['ns']='default'
    for n in ['default','kube-system','prod','dev','data','ops']:put(obj('Namespace',n))
    for n in ['control-plane','worker-1','worker-2']:
        put(obj('Node',n,spec={},status={'conditions':[{'type':'Ready','status':'True'}]}))
    if advanced:return adv.seed()
    for n,ns,image,count in [('api','prod','nginx:1.25',2),('checkout','prod','nginx:broken',2),('gateway','prod','nginx:1.26',3),('cache','dev','redis:7',1)]:
        put(workload('Deployment',n,ns,image,count))
    put(obj('Service','gateway','prod',spec={'selector':{'app':'gatewy'},'ports':[{'port':80,'targetPort':80}]}))
    put(obj('ServiceAccount','auditor','ops'))
def save():
    with tempfile.NamedTemporaryFile(dir=db,mode='w',delete=False) as f:json.dump(state,f)
    os.replace(f.name,db/'state')
def grade():
    def spec(k,n,ns='prod'):return get(k,n,ns).get('spec',{})
    def dep(n,ns='prod'):return spec('Deployment',n,ns)
    def image(d):return d.get('template',{}).get('spec',{}).get('containers',[{}])[0].get('image')
    def node(n):return get('Node','worker-'+str(n))
    web=dep('web','team-a')
    svc=spec('Service','web','team-a')
    role=get('Role','pod-reader','ops')
    binding=get('RoleBinding','read-pods','ops')
    claim=spec('PersistentVolumeClaim','logs','data')
    policy=spec('NetworkPolicy','deny-in','dev')
    cache=dep('cache','dev').get('template',{}).get('spec',{}).get('containers',[{}])[0]
    rules=role.get('rules',[])
    return [
      [bool(get('Namespace','team-a')),image(web)=='nginx:1.27',web.get('replicas')==3],
      [dep('api').get('replicas')==5 and image(dep('api'))=='nginx:1.25'],
      [get('ConfigMap','settings','dev').get('data',{}).get('MODE')=='test',str(get('ConfigMap','settings','dev').get('data',{}).get('PORT'))=='8080'],
      [node(1).get('metadata',{}).get('labels',{}).get('disk')=='ssd'],
      [bool(svc.get('selector')) and all(web.get('template',{}).get('metadata',{}).get('labels',{}).get(k)==v for k,v in svc.get('selector',{}).items()),svc.get('type','ClusterIP')=='ClusterIP' and any(p.get('port')==8080 and str(p.get('targetPort'))=='80' for p in svc.get('ports',[])) and bool(svc)],
      [image(dep('checkout'))=='nginx:1.27',bool(dep('checkout')) and dep('checkout').get('replicas')==2 and image(dep('checkout'))=='nginx:1.27'],
      [spec('Service','gateway').get('selector')=={'app':'gateway'} and spec('Service','gateway').get('ports',[{}])[0].get('port')==80],
      [get('Secret','db-auth','data').get('data',{}).get('password')=='Y2thMTIz'],
      [node(2).get('spec',{}).get('unschedulable') is True],
      [any(t.get('key')=='dedicated' and t.get('value')=='ops' and t.get('effect')=='NoSchedule' for t in node(1).get('spec',{}).get('taints',[]))],
      [claim.get('accessModes')==['ReadWriteOnce'],claim.get('resources',{}).get('requests',{}).get('storage') in ['1Gi','1024Mi']],
      [policy.get('podSelector') in [{},{'matchLabels':{}}] and not policy.get('ingress') and policy.get('policyTypes',['Ingress'])==['Ingress']],
      [len(rules)==1 and rules[0].get('resources')==['pods'] and rules[0].get('apiGroups')==[''] and set(rules[0].get('verbs',[]))=={'get','list','watch'} and not rules[0].get('resourceNames')],
      [binding.get('roleRef',{}).get('name')=='pod-reader' and binding.get('roleRef',{}).get('kind')=='Role',any(s.get('kind')=='ServiceAccount' and s.get('name')=='auditor' and s.get('namespace','ops')=='ops' for s in binding.get('subjects',[]))],
      [cache.get('resources',{}).get('requests',{}).get('cpu') in ['100m','0.1'],cache.get('resources',{}).get('limits',{}).get('memory')=='256Mi'],
      [spec('Pod','probe','ops').get('containers',[{}])[0].get('image')=='nginx:1.27',spec('Pod','probe','ops').get('nodeSelector',{}).get('disk')=='ssd',any(t.get('key')=='dedicated' and t.get('value')=='ops' and t.get('operator','Equal')=='Equal' and t.get('effect')=='NoSchedule' for t in spec('Pod','probe','ops').get('tolerations',[]))]
    ]
def report():
    if advanced:return adv.report()
    passed=grade()
    def data(o,*keys):
        for key in keys:
            if isinstance(o,dict):o=o.get(key)
            elif isinstance(o,list) and isinstance(key,int) and len(o)>key:o=o[key]
            else:return None
        return o
    def check(path,expected,actual,note=''):
        return dict(path=path,expected=expected,actual=actual,note=note)
    def deployment(name,ns='prod'):
        d=get('Deployment',name,ns)
        return dict(replicas=data(d,'spec','replicas'),image=data(d,'spec','template','spec','containers',0,'image'))
    def node(n):return get('Node','worker-'+str(n))
    web=deployment('web','team-a')
    cm=get('ConfigMap','settings','dev')
    svc=get('Service','web','team-a')
    gateway=get('Service','gateway','prod')
    pvc=get('PersistentVolumeClaim','logs','data')
    capacity=data(pvc,'spec','capacity','storage')
    storage_note=''
    if capacity is not None and not passed[10][1]:
        storage_note=f'Bạn đã đặt {capacity} ở spec.capacity.storage. Đây là trường của PV. Với PVC, hãy dùng spec.resources.requests.storage.'
    policy=get('NetworkPolicy','deny-in','dev')
    rules=data(get('Role','pod-reader','ops'),'rules')
    verbs=data(rules,0,'verbs') or []
    missing=[v for v in ['get','list','watch'] if v not in verbs]
    role_note=''
    if rules and len(rules)==1 and missing:
        role_note='Thiếu quyền '+', '.join(missing)+'. Dùng verbs: [get, list, watch]. Phiên bản lab cũ chỉ lưu cờ --verb cuối nếu bạn lặp cờ này.'
    binding=get('RoleBinding','read-pods','ops')
    cache=data(get('Deployment','cache','dev'),'spec','template','spec','containers',0,'resources')
    probe=get('Pod','probe','ops')
    checkout=deployment('checkout')
    secret=get('Secret','db-auth','data')
    secret_status='Khớp' if passed[7][0] else ('Sai giá trị (đã ẩn)' if data(secret,'data','password') is not None else None)
    checks=[
        [check('Namespace team-a','Tồn tại','Tồn tại' if passed[0][0] else None),
         check('web · image','nginx:1.27',web['image']),check('web · spec.replicas',3,web['replicas'])],
        [check('api · replicas, image',dict(replicas=5,image='nginx:1.25'),deployment('api'))],
        [check('settings · data.MODE','test',data(cm,'data','MODE')),check('settings · data.PORT','8080',data(cm,'data','PORT'))],
        [check('worker-1 · metadata.labels.disk','ssd',data(node(1),'metadata','labels','disk'))],
        [check('web · spec.selector','Khớp nhãn Pod của web',dict(selector=data(svc,'spec','selector'),labels=data(get('Deployment','web','team-a'),'spec','template','metadata','labels'))),
         check('web · spec.type, spec.ports','ClusterIP · 8080 → 80',dict(type=svc.get('spec',{}).get('type','ClusterIP') if svc else None,ports=data(svc,'spec','ports')))],
        [check('checkout · image','nginx:1.27',checkout['image']),check('checkout · replicas, image',dict(replicas=2,image='nginx:1.27'),checkout)],
        [check('gateway · selector, port',dict(selector={'app':'gateway'},port=80),dict(selector=data(gateway,'spec','selector'),port=data(gateway,'spec','ports',0,'port')))],
        [check('db-auth · data.password','Khớp mật khẩu trong đề',secret_status)],
        [check('worker-2 · spec.unschedulable',True,data(node(2),'spec','unschedulable'))],
        [check('worker-1 · spec.taints','dedicated=ops:NoSchedule',data(node(1),'spec','taints'))],
        [check('logs · spec.accessModes',['ReadWriteOnce'],data(pvc,'spec','accessModes')),
         check('logs · spec.resources.requests.storage','1Gi hoặc 1024Mi',data(pvc,'spec','resources','requests','storage'),storage_note)],
        [check('deny-in · spec','podSelector: {}, policyTypes: [Ingress], không có luật cho phép ingress',data(policy,'spec'))],
        [check('pod-reader · rules',[dict(apiGroups=[''],resources=['pods'],verbs=['get','list','watch'])],rules,role_note)],
        [check('read-pods · roleRef','Role pod-reader',data(binding,'roleRef')),check('read-pods · subjects','ServiceAccount ops:auditor',data(binding,'subjects'))],
        [check('cache · resources.requests.cpu','100m hoặc 0.1',data(cache,'requests','cpu')),check('cache · resources.limits.memory','256Mi',data(cache,'limits','memory'))],
        [check('probe · image','nginx:1.27',data(probe,'spec','containers',0,'image')),
         check('probe · spec.nodeSelector.disk','ssd',data(probe,'spec','nodeSelector','disk')),
         check('probe · spec.tolerations','dedicated=ops:NoSchedule (Equal)',data(probe,'spec','tolerations'))]
    ]
    return dict(passed=passed,checks=checks)

def pairs(s):return dict(x.split('=',1) for x in s.split(',') if x)
def merge(o,p):
    for k,v in p.items():
        if v is None:o.pop(k,None)
        elif isinstance(v,dict):merge(o.setdefault(k,{}),v)
        elif k=='containers' and k in o:
            for c in v:merge(next(x for x in o[k] if x['name']==c['name']),c)
        else:o[k]=v
def output(o,fmt):
    if fmt=='yaml':print(yaml.safe_dump(o,sort_keys=False),end='')
    elif fmt=='json':print(json.dumps(o,indent=2))
    elif fmt.startswith('jsonpath'):
        for token in re.findall(r'[^.\[\]{}]+',fmt.split('=',1)[1]):
            o=o[int(token)] if token.isdigit() else o[token]
        print(o,end='')
    else:raise ValueError('Use -o yaml, json, name, wide or jsonpath={.field}')
def resources():
    for o in state.values():
        if not isinstance(o,dict):continue
        yield o
        if o['kind']=='Deployment':
            m=o['metadata']; d=o['spec']
            for i in range(min(int(d.get('replicas',1)),100)):
                t=adv.active(o) if advanced else d['template']
                p=obj('Pod',m['name']+'-7f9bc-'+str(i),m['namespace'],spec=dict(t['spec']))
                if advanced:adv.place(p,i)
                p['metadata']['labels']=t['metadata'].get('labels',{})
                yield p
def broken(o):return any('broken' in c['image'] for c in o.get('spec',{}).get('containers',[]))
def table(items,wide,allns,nohead):
    last=None
    for o in items:
        k=o['kind'];m=o['metadata'];s=o.get('spec',{});n=m['name']
        head,row=['NAME'],[n]
        if allns and k not in cluster:head.insert(0,'NAMESPACE');row.insert(0,m['namespace'])
        if k=='Deployment':
            r=s.get('replicas',1);a=0 if broken(s['template']) else r
            head+=['READY','UP-TO-DATE','AVAILABLE'];row+=[f'{a}/{r}',r,a]
            if wide:head+=['IMAGES'];row+=[s['template']['spec']['containers'][0]['image']]
        if k=='Pod':
            head+=['READY','STATUS','RESTARTS'];row+=['0/1','ImagePullBackOff',0] if broken(o) else ['1/1','Running',0]
            if wide:head+=['NODE'];row+=[s.get('nodeName','worker-1')]
        if k=='Node':head+=['STATUS','ROLES'];row+=['Ready'+(',SchedulingDisabled' if s.get('unschedulable') else ''),'control-plane' if n=='control-plane' else '<none>']
        if advanced and k=='Node':head+=['VERSION'];row+=[o['status']['nodeInfo']['kubeletVersion']]
        if k=='Service':head+=['TYPE','PORT(S)','SELECTOR'];row+=[s.get('type','ClusterIP'),','.join(str(p['port'])+'/TCP' for p in s['ports']),','.join(a+'='+b for a,b in s.get('selector',{}).items())]
        if k=='Namespace':head+=['STATUS'];row+=['Active']
        if k=='PersistentVolumeClaim':head+=['STATUS'];row+=['Pending']
        if wide:head+=['LABELS'];row+=[','.join(a+'='+str(b) for a,b in m.get('labels',{}).items()) or '<none>']
        if last!=k and not nohead:print('   '.join(h.ljust(max(10,len(str(v)))) for h,v in zip(head,row)))
        print('   '.join(str(v).ljust(10) for v in row))
        last=k
    if not items:print('No resources found.')
log_switches={'follow','previous','prefix','all-containers','all-pods'}
def pod_logs(args,flags,ns):
    def enabled(key):
        return flags.get(key) in (True,'true','1')
    selector=pairs(flags.get('l',flags.get('selector','')))
    if not args and not selector:
        raise ValueError('Usage: kubectl logs POD | deployment/NAME | -l app=NAME')
    if args and selector:raise ValueError('Specify either a name or a selector')
    target=args[0] if args else ''
    if '/' in target:
        resource,target=target.split('/',1)
        k=kind(resource)
        if k=='Deployment':
            dep=get(k,target,ns)
            if not dep:raise ValueError(f'deployments.apps "{target}" not found')
            selector=dep['spec']['selector']['matchLabels']
            target=''
        elif k!='Pod':raise ValueError('Expected pod/NAME or deployment/NAME')
    pods=[o for o in resources() if o['kind']=='Pod' and o['metadata']['namespace']==ns
          and (not target or o['metadata']['name']==target)
          and all(o['metadata'].get('labels',{}).get(x)==y for x,y in selector.items())]
    if not pods:
        if target:raise ValueError(f'pods "{target}" not found in namespace {ns}')
        print(f'No resources found in {ns} namespace.')
        return
    if args and not enabled('all-pods'):pods=pods[:1]
    name=flags.get('c',flags.get('container',args[1] if len(args)>1 else None))
    tail=int(flags.get('tail',-1))
    if tail < -1:raise ValueError('--tail must be -1 or greater')
    for pod in pods:
        pod_name=pod['metadata']['name']
        containers=pod['spec']['containers']
        if name:containers=[c for c in containers if c['name']==name]
        if not containers:raise ValueError(f'container "{name}" not found in pod "{pod_name}"')
        if not enabled('all-containers'):containers=containers[:1]
        for container in containers:
            image=container['image']
            cname=container['name']
            if enabled('previous'):raise ValueError(f'previous terminated container "{cname}" in pod "{pod_name}" not found')
            if 'broken' in image:
                raise ValueError(f'container "{cname}" in pod "{pod_name}" is waiting to start: ImagePullBackOff')
            prefix=f'[pod/{pod_name}/{cname}] ' if enabled('prefix') or enabled('all-pods') else ''
            lines=[f'Starting {cname} ({image}) on {pod_name}']
            if 'nginx' in image:
                lines+=['/docker-entrypoint.sh: Configuration complete; ready for start up',
                        '[notice] 1#1: start worker processes']
            elif 'redis' in image:lines+=['Ready to accept connections']
            if tail>=0:lines=lines[-tail:] if tail else []
            for line in lines:
                print(prefix+line,flush=True)
    if enabled('follow'):
        # The simulator has startup logs only. Wait without blocking other terminals.
        import signal
        try:
            while True:signal.pause()
        except KeyboardInterrupt:pass

boolean_flags=log_switches | {'A','all-namespaces','show-labels','no-headers','overwrite','help','h','current','ignore-not-found','force','save-config','record','validate'}
command_flags={
    'logs':'-f --follow -p --previous -l --selector -c --container --tail --prefix --all-containers --all-pods',
    'get':'-A --all-namespaces -l --selector --show-labels --no-headers',
    'describe':'-l --selector', 'create':'-f --filename --dry-run',
    'run':'--image --labels --dry-run', 'expose':'--port --target-port --name --type --dry-run',
    'scale':'--replicas', 'set':'', 'apply':'-f --filename --dry-run',
    'replace':'-f --filename', 'delete':'-f --filename', 'edit':'', 'patch':'-p --patch',
    'label':'--overwrite','taint':'','cordon':'','uncordon':'','auth':'--as',
    'config':'--current','version':'','help':''
}
if advanced:
    boolean_flags.update(['ignore-daemonsets','delete-emptydir-data','list','watch'])
    command_flags.update({'annotate':'--overwrite --list','drain':'--ignore-daemonsets --delete-emptydir-data --force','rollout':'--to-revision --revision --timeout'})
def completions(words):
    """Return candidates for the word at the cursor without changing the cluster."""
    current=words[-1]
    ns=state['ns']
    allns=False
    pending=None
    args=[]
    for word in words[:-1]:
        if pending:
            if pending in ('-n','--namespace'):ns=word
            pending=None
        elif word.startswith('-'):
            option,sep,value=word.partition('=')
            if option in ('-A','--all-namespaces'):allns=True
            elif sep:
                if option in ('-n','--namespace'):ns=value
            elif args[:1]==['logs'] and option in ('-f','-p'):continue
            elif option.lstrip('-') not in boolean_flags:pending=option
        else:args.append(word)
    def names(k):
        return sorted({o['metadata']['name'] for o in resources() if o['kind']==k
                       and (allns or o['metadata'].get('namespace',ns)==ns)})
    if pending:
        if pending in ('-n','--namespace'):return names('Namespace')
        if pending=='--role':return names('Role')
        if pending=='--serviceaccount':return [ns+':'+name for name in names('ServiceAccount')]
        return {'-o':['yaml','json','wide','name','jsonpath'],
                '--output':['yaml','json','wide','name','jsonpath'],
                '--dry-run':['client'],'--type':['ClusterIP','NodePort','LoadBalancer']}.get(pending,[])
    cmd=args[0] if args else ''
    rest=args[1:]
    if current.startswith('-'):
        flags='-n --namespace -o --output --help '+command_flags.get(cmd,'')
        if cmd=='create' and rest:
            flags+=' '+{'Deployment':'--image --replicas','Secret':'--from-literal',
                         'ConfigMap':'--from-literal','Role':'--verb --resource',
                         'RoleBinding':'--role --serviceaccount'}.get(aliases.get(rest[0]),'')
        if args[:2]==['set','resources']:flags+=' --requests --limits'
        return flags.split()
    if not cmd:return list(command_flags)
    if cmd=='config':
        if not rest:return ['current-context','get-contexts','use-context','set-context']
        return ['cka-lab'] if rest==['use-context'] else []
    if cmd=='logs' and not rest:return names('Pod')
    if cmd=='auth':return ['can-i'] if not rest else []
    if cmd=='create':
        if not rest:return 'namespace deployment configmap secret serviceaccount role rolebinding'.split()
        return ['generic'] if rest==['secret'] else []
    if advanced and cmd=='rollout':
        if not rest:return ['history','undo','status','pause','resume','restart']
        rest=rest[1:]
        if not rest:return ['deployment']
    if cmd in ('cordon','uncordon','drain'):return names('Node') if not rest else []
    if cmd=='set':
        if not rest:return ['image','resources']
        rest=rest[1:]
    if not rest:
        if cmd in ('scale','set'):return ['deployment']
        if cmd=='expose':return ['deployment','pod']
        if cmd=='taint':return ['nodes']
        if cmd in ('get','describe','edit','patch','label','delete','annotate'):
            return ['networkpolicies' if k=='NetworkPolicy' else 'ingresses' if k=='Ingress'
                    else k.lower()+'s' for k in kinds]+['pvc','pv','svc','cm','ns','sa']
        return []
    if len(rest)==1:
        k=aliases.get(rest[0])
        if k:return names(k)
    return []

def cli(args):
    if advanced and args[:1]==['__node']:return adv.node_command(args[1:])
    flags={};a=[];literals={}
    while args:
        v=args.pop(0)
        if v.startswith('-') and v!='-':
            key,sep,val=v.lstrip('-').partition('=')
            if a[:1]==['logs']:
                key={'f':'follow','p':'previous'}.get(key,key)
            if not sep:
                if key not in boolean_flags and not args:raise ValueError('Missing value for '+v)
                val=True if key in boolean_flags else args.pop(0)
            if key=='from-literal':
                x,y=val.split('=',1);literals[x]=y
            if key in ('verb','resource') and key in flags:val=flags[key]+','+val
            flags[key]=val
        else:a.append(v)
    if not a or a[0]=='help' or 'help' in flags or 'h' in flags:
        if advanced:print(adv.help_text)
        print('''KubeLab • simulated kubectl
logs POD | logs deployment/NAME | logs -l app=NAME [-c CONTAINER] [--tail=N] [-f]
get | describe | create | run | expose | scale | set image | set resources
apply -f FILE | delete | edit | patch | label | taint | cordon | uncordon
auth can-i VERB RESOURCE --as=system:serviceaccount:NS:NAME
config current-context | config set-context --current --namespace=NAME
Examples:
  k get pods -A -o wide
  k create deployment demo --image=nginx --dry-run=client -o yaml
  k get deploy demo -o yaml > demo.yaml
  nano demo.yaml
  k apply -f demo.yaml
Use -n NS, -l key=value, -o yaml/json/name/wide. No real workloads run.''')
        return
    cmd=a.pop(0)
    ns=flags.get('n',flags.get('namespace',state['ns']))
    fmt=flags.get('o',flags.get('output',''))
    if advanced and cmd in ('annotate','drain','rollout'):
        return adv.command(cmd,a,flags,ns)
    if cmd=='logs':
        if inside:fcntl.flock(lock,fcntl.LOCK_UN)
        pod_logs(a,flags,ns)
        return 'readonly'
    if cmd=='config':
        if a[0]=='set-context':state['ns']=ns
        if a[0]=='use-context' and a[1]!='cka-lab':raise ValueError('Unknown context')
        print('CURRENT   NAME      CLUSTER   AUTHINFO    NAMESPACE\n*         cka-lab   cka-lab   candidate   '+state['ns'] if a[0]=='get-contexts' else 'cka-lab')
        return
    if cmd=='auth' and a[0]=='can-i':
        _,verb,resource=a
        user=flags.get('as','')
        allowed=False
        for b in resources():
            if b['kind']!='RoleBinding' or b['metadata']['namespace']!=ns:continue
            if any(user=='system:serviceaccount:'+x.get('namespace',ns)+':'+x['name'] for x in b.get('subjects',[]) if x['kind']=='ServiceAccount'):
                for rule in get('Role',b['roleRef']['name'],ns).get('rules',[]):
                    if verb in rule['verbs'] and resource in rule['resources']:allowed=True
        print('yes' if allowed else 'no')
        if not allowed:sys.exit(1)
        return
    if cmd=='get' and a[0]=='all':
        for t in ['pods','deployments','services']:
            cli(['get',t,'-n',ns]+(['-A'] if 'A' in flags else []))
        return
    if cmd=='version':print('KubeLab • simulated kubectl');return
    def finish(o,verb='configured'):
        m=o['metadata'];name=o['kind'].lower()+'/'+m['name']
        if 'dry-run' not in flags:
            put(o,ns)
            try:adv.report() if advanced else grade()
            except (IndexError,TypeError,KeyError,AttributeError):
                raise ValueError('Invalid resource structure. Check your YAML.')
        if fmt and fmt!='name':output(o,fmt)
        else:print(name if fmt else name+' '+verb)
    if 'f' in flags or 'filename' in flags:
        path=flags.get('f',flags.get('filename'))
        for o in yaml.safe_load_all(sys.stdin if path=='-' else Path(path).read_text()):
            if not o:continue
            if cmd=='delete':
                state.pop(resource_key(o['kind'],o['metadata']['name'],o['metadata'].get('namespace',ns)))
            elif cmd in ['apply','create','replace']:
                if 'stringData' in o:o.setdefault('data',{}).update({x:base64.b64encode(str(y).encode()).decode() for x,y in o.pop('stringData').items()})
                finish(o)
            else:raise ValueError('Use apply, create, replace or delete with -f')
        return
    if cmd=='run':a.insert(0,'pod')
    if cmd in ['cordon','uncordon']:a.insert(0,'node')
    if cmd=='set':action=a.pop(0)
    if '/' in a[0]:a[:1]=a[0].split('/',1)
    k=kind(a.pop(0))
    if k=='Secret' and a and a[0]=='generic':a.pop(0)
    n=a.pop(0) if a else ''
    if cmd in ['get','describe']:
        labels=pairs(flags.get('l',flags.get('selector','')))
        allns='A' in flags or 'all-namespaces' in flags
        items=[o for o in resources() if o['kind']==k and (not n or o['metadata']['name']==n) and (allns or o['metadata'].get('namespace',ns)==ns) and all(o['metadata'].get('labels',{}).get(x)==y for x,y in labels.items())]
        if n and not items:raise ValueError(k+' '+n+' not found')
        if cmd=='describe':
            for o in items:
                output(o,'yaml')
                if broken(o) or broken(o.get('spec',{}).get('template',{})):print('Events: Warning  Failed to pull image: manifest unknown')
        elif fmt=='name':
            for o in items:print(k.lower()+'/'+o['metadata']['name'])
        elif fmt in ['','wide']:table(items,fmt=='wide' or 'show-labels' in flags,allns,'no-headers' in flags)
        else:output(items[0] if n else dict(apiVersion='v1',kind='List',items=items),fmt)
        return
    if not n:raise ValueError('Name required')
    o=get(k,n,ns)
    if cmd in ['create','run']:
        if o and 'dry-run' not in flags:raise ValueError(n+' already exists')
        o=obj(k,n,ns)
        if k in ['Deployment','Pod']:
            o=workload(k,n,ns,flags['image'],int(flags.get('replicas',1)))
            if 'labels' in flags or 'l' in flags:o['metadata']['labels']=pairs(flags.get('labels',flags.get('l')))
        if k=='ConfigMap':o['data']=literals
        if k=='Secret':o['data']={x:base64.b64encode(y.encode()).decode() for x,y in literals.items()}
        if k=='Role':o['rules']=[dict(apiGroups=[''],resources=flags['resource'].split(','),verbs=flags['verb'].split(','))]
        if k=='RoleBinding':
            namespace,name=flags['serviceaccount'].split(':')
            o['subjects']=[dict(kind='ServiceAccount',name=name,namespace=namespace)]
            o['roleRef']=dict(kind='Role',name=flags['role'],apiGroup='rbac.authorization.k8s.io')
        return finish(o,'created')
    if not o:raise ValueError(k+' '+n+' not found')
    s=o.get('spec',{})
    if cmd=='delete':
        if advanced and k=='Deployment':state.pop('_rev/'+ns+'/'+n,None)
        del state[resource_key(k,n,ns)]
        if k=='Namespace':
            for x in list(state):
                if x.split('/')[1:2]==[n]:del state[x]
        print(n+' deleted');return
    elif cmd=='scale':s['replicas']=int(flags['replicas'])
    elif cmd=='expose':
        port=int(flags['port'])
        selector=s['selector']['matchLabels'] if k=='Deployment' else o['metadata']['labels']
        return finish(obj('Service',flags.get('name',n),ns,spec=dict(type=flags.get('type','ClusterIP'),selector=selector,ports=[dict(port=port,targetPort=int(flags.get('target-port',port)))])),'exposed')
    elif cmd=='label':
        for v in a:
            labels=o['metadata'].setdefault('labels',{})
            if v.endswith('-'):labels.pop(v[:-1],None)
            else:labels.update(pairs(v))
    elif cmd=='taint':
        part,_,effect=a[0].rstrip('-').partition(':')
        x,_,y=part.partition('=')
        s['taints']=[t for t in s.get('taints',[]) if t['key']!=x]
        if not a[0].endswith('-'):s['taints'].append(dict(key=x,value=y,effect=effect))
    elif cmd in ['cordon','uncordon']:s['unschedulable']=cmd=='cordon'
    elif cmd=='patch':merge(o,yaml.safe_load(flags.get('p',flags.get('patch'))))
    elif cmd=='edit':
        with tempfile.NamedTemporaryFile(suffix='.yaml',mode='w') as f:
            yaml.safe_dump(o,f,sort_keys=False);f.flush()
            fcntl.flock(lock,fcntl.LOCK_UN)
            subprocess.run([os.environ.get('KUBE_EDITOR',os.environ.get('EDITOR','vi')),f.name],check=True)
            fcntl.flock(lock,fcntl.LOCK_EX)
            with open(db/'state') as current:state.clear();state.update(json.load(current))
            if get(k,n,ns)!=o:raise ValueError('Resource changed. Retry edit.')
            o=yaml.safe_load(Path(f.name).read_text())
    elif cmd=='set':
        for c in s['template']['spec']['containers']:
            if action=='image':
                x,y=a[0].split('=',1)
                if x not in ['*',c['name']]:raise ValueError('Container not found: '+x)
                c['image']=y
            elif action=='resources':
                for x in ['requests','limits']:
                    if x in flags:c.setdefault('resources',{}).setdefault(x,{}).update(pairs(flags[x]))
            else:raise ValueError('Unsupported set command')
    else:raise ValueError('Unsupported command. Run k help')
    finish(o)
if __name__=='__main__':
    action='cli' if inside else sys.argv[1]
    if not inside:
        root.mkdir(exist_ok=True,mode=0o700)
        if action=='reset':shutil.rmtree(root)
        db.mkdir(parents=True,exist_ok=True)
        (root/'home').mkdir(exist_ok=True)
    state={}
    try:
        lock=os.open(db,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        completing=inside and sys.argv[1:2]==['__complete']
        if inside and not completing:fcntl.flock(lock,fcntl.LOCK_EX)
        if (db/'state').exists():
            with os.fdopen(os.open('state',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=lock)) as f:
                if not inside:
                    import stat
                    info=os.fstat(f.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_size>4*1024*1024:raise ValueError('Invalid state file')
                state=json.load(f)
        else:seed();save()
        if completing:
            for item in completions(sys.argv[2:]):print(item)
        elif inside:
            if cli(sys.argv[1:])!='readonly':save()
        else:print(json.dumps(report() if action=='grade' else True))
    except Exception as e:
        print('error:',e,file=sys.stderr);sys.exit(1)
