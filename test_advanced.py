"""End-to-end CLI exercises in memory only. The user's .advanced is never opened."""
import os,io,contextlib,json,shlex,sys
os.environ['CKA_ADVANCED']='1'
import lab
lab.state={}
lab.seed()
def k(line):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        lab.cli(shlex.split(line))
    return out.getvalue()
def patch(target,body):
    k('-n prod patch '+target+' -p '+shlex.quote(json.dumps(body)))
def manifest(kind,name,namespace,**kw):
    with contextlib.redirect_stderr(io.StringIO()):
        old=sys.stdin
        try:
            sys.stdin=io.StringIO(json.dumps(lab.obj(kind,name,namespace,**kw)))
            k('apply -f -')
        finally:sys.stdin=old
def podspec(name,**fields):
    patch('deploy/'+name,{'spec':{'template':{'spec':fields}}})
def container(name,**fields):
    podspec(name,containers=[dict(name=name,**fields)])
assert not any(map(any,lab.report()['passed']))
k('uncordon worker-1')
assert not lab.report()['passed'][0][-1]
k('-n prod rollout restart deploy/worker')
assert not lab.report()['passed'][6][-1]
k('drain worker-1 --ignore-daemonsets --delete-emptydir-data')
assert 'worker-1' not in k('get pods -A -o wide')
for line in ['apt install -y kubeadm=1.32.2-1.1','kubeadm upgrade node','apt install kubelet=1.32.2-1.1','systemctl daemon-reload','systemctl restart kubelet']:
    k('__node worker-1 '+line)
k('uncordon worker-1')
k('label node worker-2 pool=batch disk=ssd --overwrite')
k('taint node worker-2 dedicated=batch:NoSchedule')
k('-n prod annotate deployment/billing owner=platform review=approved debug- --overwrite')
k('-n prod set image deploy/orders orders=nginx:1.27')
k('-n prod scale deploy/orders --replicas=4')
k('-n prod annotate deploy/orders kubernetes.io/change-cause=release-27')
assert 'nginx:broken' in k('rollout history deployment/search -n prod')
k('rollout undo deployment/search --to-revision=2 -n prod')
assert 'successfully' in k('rollout status deploy/search -n prod')
k('-n prod rollout pause deploy/catalog')
k('-n prod set image deploy/catalog catalog=nginx:1.27')
k('-n prod set resources deploy/catalog --requests=cpu=150m')
assert '1.27' not in k('-n prod rollout history deploy/catalog')
k('-n prod rollout resume deploy/catalog')
patch('cm/runtime',{'data':{'MODE':'production'}})
container('worker',envFrom=[{'configMapRef':{'name':'runtime'}}])
k('-n prod rollout restart deploy/worker')
patch('deploy/frontend',{'spec':dict(strategy=dict(type='RollingUpdate',rollingUpdate=dict(maxSurge=1,maxUnavailable=0)),minReadySeconds=10)})
container('reports',readinessProbe=dict(httpGet=dict(path='/ready',port=8080),periodSeconds=5),livenessProbe=dict(tcpSocket=dict(port=8080)))
patch('svc/edge',{'spec':dict(selector=dict(app='edge'),ports=[dict(port=8080,targetPort=80)])})
k('-n prod annotate svc edge owner=network')
k('-n ops create sa reader')
manifest('Role','observe','ops',rules=[dict(apiGroups=[''],resources=['pods'],verbs=['get','list','watch']),dict(apiGroups=[''],resources=['pods/log'],verbs=['get'])])
k('-n ops create rolebinding observe-reader --role=observe --serviceaccount=ops:reader')
manifest('PersistentVolumeClaim','archive','data',spec=dict(accessModes=['ReadWriteOnce'],storageClassName='fast',resources=dict(requests=dict(storage='2Gi'))))
manifest('NetworkPolicy','allow-web','prod',spec=dict(podSelector={'matchLabels':{'app':'payments'}},policyTypes=['Ingress'],ingress=[{'from':[dict(podSelector={'matchLabels':{'app':'frontend'}})],'ports':[dict(port=80,protocol='TCP')]}]))
job=dict(restartPolicy='OnFailure',containers=[dict(name='task',image='busybox:1.36',command=['echo','sweep'])])
manifest('CronJob','sweep','ops',spec=dict(schedule='*/15 * * * *',concurrencyPolicy='Forbid',jobTemplate=dict(spec=dict(template=dict(spec=job)))))
path=dict(path='/api',pathType='Prefix',backend=dict(service=dict(name='edge',port=dict(number=8080))))
manifest('Ingress','edge-public','prod',spec=dict(ingressClassName='nginx',rules=[dict(host='edge.lab.local',http=dict(paths=[path]))]))
manifest('Pod','batch-test','ops',spec=dict(containers=[dict(name='test',image='busybox:1.36')],nodeSelector=dict(pool='batch'),tolerations=[dict(key='dedicated',value='batch',effect='NoSchedule')]))
container('secure',securityContext=dict(runAsNonRoot=True,runAsUser=10001,allowPrivilegeEscalation=False,capabilities=dict(drop=['ALL'])))
init=dict(name='prepare',image='busybox:1.36',command=['sh','-c','echo ready > /work/state'],volumeMounts=[dict(name='scratch',mountPath='/work')])
podspec('bootstrap',initContainers=[init],volumes=[dict(name='scratch',emptyDir={})])
container('bootstrap',volumeMounts=[dict(name='scratch',mountPath='/srv')])
k('-n prod create deploy canary --image=nginx:1.27')
patch('deploy/canary',dict(spec=dict(template=dict(metadata=dict(labels=dict(track='canary'))))))
manifest('Service','preview','prod',spec=dict(selector=dict(track='canary'),ports=[dict(port=80)]))
lab.state=json.loads(json.dumps(lab.state))
r=lab.report()
assert len(r['passed'])==20
for i,row in enumerate(r['passed']):
    assert all(row),(i+1,r['checks'][i])
print('Lab 02: 20/20 tasks ·',sum(map(len,r['passed'])),'checks passed')
