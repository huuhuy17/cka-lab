"""Simulated node maintenance and Deployment revision history for Lab 02."""
from copy import deepcopy
from datetime import datetime, timezone

help_text="""Lab 02 (simulation)
k drain NODE --ignore-daemonsets --delete-emptydir-data
ssh worker-1   # simulated shell: apt install, kubeadm upgrade node, systemctl, exit
k annotate TYPE NAME key=value [--overwrite] | key- | --list
k rollout history|status|pause|resume|restart|undo deployment/NAME [--to-revision=N]
k edit, patch, apply -f support all manifest tasks."""

def history(o):
    m=o['metadata']
    return lab.state.setdefault('_rev/'+m['namespace']+'/'+m['name'],[])

def record(o):
    revs=history(o)
    template=o['spec']['template']
    if not revs or (not o['spec'].get('paused') and template!=revs[-1]):
        revs.append(deepcopy(template))

def active(o):
    return history(o)[-1]

def place(p,i):
    workers=[name for name in ['worker-1','worker-2'] if not lab.get('Node',name).get('spec',{}).get('unschedulable')]
    p['spec']['nodeName']=workers[i%len(workers)] if workers else '<none>'

def seed():
    lab.state['_events']=[]
    for name in ['control-plane','worker-1','worker-2']:
        version='v1.31.6' if name=='worker-1' else 'v1.32.2'
        node=lab.get('Node',name)
        node['status']['nodeInfo']={'kubeletVersion':version}
        node['metadata']['labels']={'kubernetes.io/hostname':name}
    lab.get('Node','worker-2')['metadata']['labels']['pool']='old'
    for name in ['billing','orders','search','catalog','worker','frontend','reports','edge','payments','secure','bootstrap','stable']:
        d=lab.workload('Deployment',name,'prod','nginx:1.25',2)
        if name=='billing':d['metadata']['annotations']={'owner':'legacy','debug':'true','ticket':'OPS-42'}
        if name=='stable':
            d['spec']['template']['metadata']['labels']['track']='stable'
        lab.put(d)
        if name=='search':
            for image in ['nginx:1.26','nginx:broken']:
                d['spec']['template']['spec']['containers'][0]['image']=image
                lab.put(d)
    lab.put(lab.obj('Service','edge','prod',spec={'selector':{'app':'old'},'ports':[{'port':80,'targetPort':9000}]}))
    lab.put(lab.obj('ConfigMap','runtime','prod',data={'MODE':'debug'}))

def event(name):
    lab.state['_events'].append(name)

def require(condition,message):
    if not condition:raise ValueError(message)

def node_command(args):
    name,*args=args
    node=lab.get('Node',name)
    require(node and name.startswith('worker-'),'Unknown worker')
    if args[:1]==['sudo']:args=args[1:]
    cmd,*a=args
    events=lab.state['_events']
    def step(s):event(name+'/'+s)
    def has(s):return name+'/'+s in events
    if cmd in ['apt','apt-get']:
        if 'update' in a:return print('Lab package index ready')
        require('install' in a,'Use apt install kubeadm=1.32.2-1.1')
        for pkg in (x for x in a if x!='install' and not x.startswith('-')):
            binary,_,version=pkg.partition('=')
            require(binary in ['kubeadm','kubelet','kubectl'] and version in ['1.32.2-1.1','1.32.2','1.32.2-*'],'Available packages: kubeadm, kubelet, kubectl at 1.32.2-1.1')
            if binary=='kubelet':require(has('upgrade'),'Run kubeadm upgrade node first')
            step(binary)
            print(binary,'1.32.2 installed (simulation)')
    elif cmd=='apt-mark':print('Package hold simulated')
    elif cmd=='kubeadm' and a[:1]==['version']:print('v1.32.2' if has('kubeadm') else 'v1.31.6')
    elif cmd=='kubeadm' and a[:2]==['upgrade','node']:
        require(has('kubeadm'),'Install kubeadm 1.32.2 first')
        step('upgrade');print('Node configuration upgraded')
    elif cmd=='kubelet' and a==['--version']:print('Kubernetes', 'v1.32.2' if has('kubelet') else node['status']['nodeInfo']['kubeletVersion'])
    elif cmd=='systemctl' and a==['daemon-reload']:step('reload')
    elif cmd=='systemctl' and a in (['restart','kubelet'],['restart','kubelet.service']):
        require(has('kubelet') and has('reload'),'Install kubelet and reload systemd first')
        require(has('drain') and node['spec'].get('unschedulable'),'Drain node before restarting kubelet')
        node['status']['nodeInfo']['kubeletVersion']='v1.32.2'
        step('restart');print('kubelet active (running)')
    elif cmd=='systemctl' and a==['status','kubelet']:print('kubelet active (running)')
    else:raise ValueError('Unsupported simulated node command')

def command(cmd,a,flags,ns):
    if cmd=='drain':
        node=lab.get('Node',a[0])
        require(node and a[0].startswith('worker-'),'Select a worker node')
        require(flags.get('ignore-daemonsets') and flags.get('delete-emptydir-data'),'DaemonSets and emptyDir present. Specify --ignore-daemonsets --delete-emptydir-data')
        node['spec']['unschedulable']=True
        event(a[0]+'/drain')
        print('node/'+a[0]+' drained')
        return
    if cmd=='rollout':action=a.pop(0)
    if '/' in a[0]:a[:1]=a[0].split('/',1)
    k=lab.kind(a.pop(0));name=a.pop(0)
    o=lab.get(k,name,ns)
    require(o,f'{k} {name} not found')
    if cmd=='annotate':
        annotations=o['metadata'].setdefault('annotations',{})
        if 'list' in flags:
            for key,value in annotations.items():print(key+'='+str(value))
            return
        require(a,'Specify key=value or key-')
        for annotation in a:
            if annotation.endswith('-') and '=' not in annotation:annotations.pop(annotation[:-1],None)
            else:
                key,value=annotation.split('=',1)
                require(key not in annotations or 'overwrite' in flags or annotations[key]==value,'Annotation exists. Use --overwrite')
                annotations[key]=value
        print(k.lower()+'/'+name+' annotated')
        return
    require(k=='Deployment','Expected deployment/NAME')
    revs=history(o);s=o['spec']
    if action=='history':
        print('REVISION   IMAGE')
        for i,t in enumerate(revs,1):
            if 'revision' not in flags or int(flags['revision'])==i:
                print(i,'        ',t['spec']['containers'][0]['image'])
                if 'revision' in flags:lab.output(t,'yaml')
        return
    if action=='status':
        require(not s.get('paused'),'Rollout paused')
        require(not lab.broken(active(o)),'ProgressDeadlineExceeded: ImagePullBackOff')
        print(f'deployment "{name}" successfully rolled out');return
    if action=='undo':
        require(not s.get('paused'),'Resume rollout first')
        target=int(flags.get('to-revision',0)) or len(revs)-1
        require(0<target<=len(revs),'Revision not found')
        s['template']=deepcopy(revs[target-1])
        event(ns+'/'+name+'/undo/'+str(target))
    elif action=='restart':
        require(not s.get('paused'),'Resume rollout first')
        s['template']['metadata'].setdefault('annotations',{})['kubectl.kubernetes.io/restartedAt']=datetime.now(timezone.utc).isoformat()
    elif action in ['pause','resume']:
        require(bool(s.get('paused'))!=(action=='pause'),'Deployment already in requested state')
        s['paused']=action=='pause'
    else:raise ValueError('Unknown rollout action')
    if action=='restart' and ns=='prod' and name=='worker':
        sources=s['template']['spec']['containers'][0].get('envFrom',[])
        if sources and sources[0].get('configMapRef',{}).get('name')=='runtime' and lab.get('ConfigMap','runtime','prod').get('data',{}).get('MODE')=='production':
            event('prod/worker/restart-ready')
    event(ns+'/'+name+'/'+action)
    lab.put(o)
    print('deployment/'+name+' '+action)

def report():
    """Each row is one task. Each check carries its own evidence for review."""
    checks=[];passed=[]
    def row():
        checks.append([]);passed.append([])
    def check(path,expected,actual,ok=None):
        checks[-1].append(dict(path=path,expected=expected,actual=actual,note=''))
        passed[-1].append(bool(expected==actual if ok is None else ok))
    def at(o,path,default=None):
        for x in path.split('.'):
            if isinstance(o,dict) and x in o:o=o[x]
            elif isinstance(o,list) and x.isdigit() and int(x)<len(o):o=o[int(x)]
            else:return default
        return o
    def dep(n):return lab.get('Deployment',n,'prod')
    def template(n):return at(dep(n),'spec.template',{})
    def container(n):return at(template(n),'spec.containers.0',{})
    def image(n,value='nginx:1.27'):check(n+' · image',value,container(n).get('image'))
    def replicas(n,count):check(n+' · replicas',count,at(dep(n),'spec.replicas'))
    def performed(e):check(e,True,e in lab.state['_events'])
    def annotation(o,key,value):check('annotations · '+key,value,at(o,'metadata.annotations',{}).get(key))
    row()
    worker=lab.get('Node','worker-1')
    performed('worker-1/drain')
    performed('worker-1/upgrade')
    check('kubeletVersion','v1.32.2',at(worker,'status.nodeInfo.kubeletVersion'),
          at(worker,'status.nodeInfo.kubeletVersion')=='v1.32.2' and 'worker-1/restart' in lab.state['_events'])
    check('uncordon sau khi nâng cấp',False,at(worker,'spec.unschedulable'),
          'worker-1/restart' in lab.state['_events'] and at(worker,'spec.unschedulable') is False)
    row()
    worker=lab.get('Node','worker-2')
    check('labels.pool','batch',at(worker,'metadata.labels.pool'))
    check('labels.disk','ssd',at(worker,'metadata.labels.disk'))
    taints=at(worker,'spec.taints',[])
    t=dict(key='dedicated',value='batch',effect='NoSchedule')
    check('taints',t,taints,t in taints)
    row()
    billing=dep('billing')
    annotation(billing,'owner','platform')
    check('ticket, review',['OPS-42','approved'],[at(billing,'metadata.annotations.ticket'),at(billing,'metadata.annotations.review')])
    annotations=at(billing,'metadata.annotations',{})
    check('debug','Đã xóa',annotations,'debug' not in annotations and bool(billing))
    row()
    image('orders');replicas('orders',4)
    annotation(dep('orders'),'kubernetes.io/change-cause','release-27')
    row()
    performed('prod/search/undo/2')
    image('search','nginx:1.26')
    check('search · ready replicas',2,at(dep('search'),'spec.replicas') if container('search').get('image')=='nginx:1.26' else 0)
    row()
    performed('prod/catalog/pause')
    image('catalog')
    check('requests.cpu','150m',at(container('catalog'),'resources.requests.cpu'))
    revs=lab.state.get('_rev/prod/catalog',[])
    check('resume · revisions',2,len(revs),len(revs)==2 and 'prod/catalog/resume' in lab.state['_events'] and not at(dep('catalog'),'spec.paused') and revs[-1]==template('catalog'))
    row()
    check('runtime · MODE','production',at(lab.get('ConfigMap','runtime','prod'),'data.MODE'))
    check('envFrom','runtime',at(container('worker'),'envFrom.0.configMapRef.name'))
    check('restart sau khi cấu hình runtime và envFrom',True,'prod/worker/restart-ready' in lab.state['_events'])
    row()
    strategy=at(dep('frontend'),'spec.strategy')
    check('strategy.type','RollingUpdate',at(strategy,'type'))
    check('maxSurge',1,at(strategy,'rollingUpdate.maxSurge'))
    check('maxUnavailable',0,at(strategy,'rollingUpdate.maxUnavailable'))
    check('minReadySeconds',10,at(dep('frontend'),'spec.minReadySeconds'))
    row()
    probe=at(container('reports'),'readinessProbe')
    check('readinessProbe.httpGet.path','/ready',at(probe,'httpGet.path'))
    check('readinessProbe.httpGet.port',8080,at(probe,'httpGet.port'))
    check('readinessProbe.periodSeconds',5,at(probe,'periodSeconds'))
    check('livenessProbe.tcpSocket.port',8080,at(container('reports'),'livenessProbe.tcpSocket.port'))
    row()
    svc=lab.get('Service','edge','prod')
    check('edge · selector',{'app':'edge'},at(svc,'spec.selector'))
    check('port',8080,at(svc,'spec.ports.0.port'))
    check('targetPort',80,at(svc,'spec.ports.0.targetPort'))
    annotation(svc,'owner','network')
    row()
    check('ServiceAccount ops:reader',True,bool(lab.get('ServiceAccount','reader','ops')))
    rules=lab.get('Role','observe','ops').get('rules',[])
    rights={}
    for r in rules:
        for resource in r.get('resources',[]):
            rights.setdefault(resource,set()).update(r.get('verbs',[]))
    expected={'pods':{'get','list','watch'},'pods/log':{'get'}}
    check('observe · rules','pods: get,list,watch · pods/log: get',rules,rights==expected and all(r.get('apiGroups')==[''] and not r.get('resourceNames') for r in rules))
    binding=lab.get('RoleBinding','observe-reader','ops')
    check('observe-reader','Role observe → ops:reader',[binding.get('roleRef'),binding.get('subjects')],
          at(binding,'roleRef.kind')=='Role' and at(binding,'roleRef.name')=='observe' and
          any(s.get('kind')=='ServiceAccount' and s.get('name')=='reader' and s.get('namespace','ops')=='ops' for s in binding.get('subjects',[])))
    row()
    pvc=lab.get('PersistentVolumeClaim','archive','data')
    check('accessModes',['ReadWriteOnce'],at(pvc,'spec.accessModes'))
    check('storageClassName','fast',at(pvc,'spec.storageClassName'))
    check('resources.requests.storage','2Gi',at(pvc,'spec.resources.requests.storage'))
    row()
    policy=lab.get('NetworkPolicy','allow-web','prod').get('spec',{})
    check('podSelector',{'matchLabels':{'app':'payments'}},policy.get('podSelector'))
    check('policyTypes',['Ingress'],policy.get('policyTypes'))
    ingress=policy.get('ingress',[])
    check('ingress.from','app=frontend · cùng namespace',ingress,len(ingress)==1 and at(ingress,'0.from')==[{'podSelector':{'matchLabels':{'app':'frontend'}}}])
    ports=at(ingress,'0.ports',[])
    check('ingress.ports','TCP 80',ports,len(ports)==1 and at(ports,'0.port')==80 and at(ports,'0.protocol','TCP')=='TCP' and 'endPort' not in ports[0])
    row()
    job=lab.get('CronJob','sweep','ops')
    check('schedule','*/15 * * * *',at(job,'spec.schedule'))
    check('concurrencyPolicy','Forbid',at(job,'spec.concurrencyPolicy'))
    task=at(job,'spec.jobTemplate.spec.template.spec')
    check('restartPolicy','OnFailure',at(task,'restartPolicy'))
    check('image','busybox:1.36',at(task,'containers.0.image'))
    check('command',['echo','sweep'],at(task,'containers.0.command'))
    row()
    route=lab.get('Ingress','edge-public','prod')
    check('ingressClassName','nginx',at(route,'spec.ingressClassName'))
    check('host','edge.lab.local',at(route,'spec.rules.0.host'))
    path=at(route,'spec.rules.0.http.paths.0')
    check('path · pathType',['/api','Prefix'],[at(path,'path'),at(path,'pathType')])
    check('backend.service',['edge',8080],[at(path,'backend.service.name'),at(path,'backend.service.port.number')])
    row()
    batch=lab.get('Pod','batch-test','ops')
    check('image','busybox:1.36',at(batch,'spec.containers.0.image'))
    check('nodeSelector.pool / nodeName',['batch',None],[at(batch,'spec.nodeSelector.pool'),at(batch,'spec.nodeName')])
    tol=at(batch,'spec.tolerations',[])
    check('tolerations','dedicated=batch:NoSchedule',tol,any(all(x.get(k)==v for k,v in t.items()) and x.get('operator','Equal')=='Equal' for x in tol))
    row()
    sc=at(container('secure'),'securityContext')
    check('runAsNonRoot',True,at(sc,'runAsNonRoot') is True)
    check('runAsUser',10001,at(sc,'runAsUser'))
    check('allowPrivilegeEscalation',False,at(sc,'allowPrivilegeEscalation') if type(at(sc,'allowPrivilegeEscalation')) is bool else None)
    check('capabilities.drop',['ALL'],at(sc,'capabilities.drop'))
    row()
    init=at(template('bootstrap'),'spec.initContainers.0')
    check('initContainers[0].name','prepare',at(init,'name'))
    check('image','busybox:1.36',at(init,'image'))
    check('command',['sh','-c','echo ready > /work/state'],at(init,'command'))
    row()
    volumes=at(template('bootstrap'),'spec.volumes',[])
    check('volumes','scratch · emptyDir',volumes,any(v.get('name')=='scratch' and v.get('emptyDir')=={} for v in volumes))
    for c,path in [(init,'/work'),(container('bootstrap'),'/srv')]:
        mounts=at(c,'volumeMounts',[])
        check('scratch · mountPath',path,mounts,any(m.get('name')=='scratch' and m.get('mountPath')==path for m in mounts))
    row()
    image('canary');replicas('canary',1)
    check('track · canary / stable',['canary','stable'],[at(template(name),'metadata.labels.track') for name in ['canary','stable']])
    check('preview · selector',{'track':'canary'},at(lab.get('Service','preview','prod'),'spec.selector'))
    check('preview · port',80,at(lab.get('Service','preview','prod'),'spec.ports.0.port'))
    hints=[
        'Drain trước khi restart kubelet. Chỉ uncordon khi node đã báo v1.32.2.',
        'Kiểm tra nhãn và taint của worker-2. Nhãn cũ có thể cần --overwrite.',
        'Sửa metadata.annotations của Deployment, tránh chỉnh nhầm Pod template.',
        'Kiểm tra lại tên container và annotation trên Deployment orders.',
        'Dùng rollout undo về revision 2. Chỉ sửa image bằng tay sẽ thiếu thao tác rollback.',
        'Pause trước khi cập nhật template. Resume tạo một revision cho cả hai thay đổi.',
        'Kiểm tra dữ liệu runtime, khai báo envFrom rồi chạy lại rollout restart.',
        'maxSurge và maxUnavailable là số nguyên trong strategy.rollingUpdate.',
        'Kiểm tra cả loại probe và cổng dạng số trong container đầu tiên.',
        'Đối chiếu spec.selector và spec.ports[0] của Service với nhãn Pod.',
        'Dùng hai rule riêng để không cấp list hoặc watch cho pods/log.',
        'Kiểm tra spec.resources.requests.storage của PVC và đúng namespace data.',
        'Nguồn truy cập nằm trong ingress[0].from, khác với Pod đích ở spec.podSelector.',
        'Kiểm tra spec.jobTemplate.spec.template.spec và ký tự trong chuỗi lịch.',
        'Kiểm tra rules[0].http.paths[0] và backend.service.port.number.',
        'Dùng nodeSelector, không điền nodeName. Toleration phải khớp cả effect.',
        'Đặt securityContext trên container đầu tiên, chú ý kiểu boolean của YAML.',
        'Kiểm tra initContainers[0].command dưới dạng mảng ba chuỗi.',
        'Cùng tên volume scratch phải xuất hiện tại volumes và hai mục volumeMounts.',
        'Kiểm tra nhãn trên Pod template của cả hai Deployment và selector của preview.'
    ]
    for hint,row,results in zip(hints,checks,passed):
        for item,ok in zip(row,results):
            if not ok:item['note']=hint
    return dict(checks=checks,passed=passed)
