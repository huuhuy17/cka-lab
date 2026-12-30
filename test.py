"""Check all tasks against a fresh in-memory cluster."""
import contextlib,io,shlex
import lab
lab.state={}
lab.seed()
def k(command):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):lab.cli(shlex.split(command))
    return out.getvalue()
assert not any(any(row) for row in lab.grade())
k('create ns team-a')
assert lab.grade()[0]==[True,False,False]
k('create deploy web --image=nginx:1.27 --replicas=3 -n team-a')
k('-n prod scale deploy/api --replicas 5')
k('create cm settings --from-literal=MODE=test --from-literal=PORT=8080 -n dev')
k('label nodes worker-1 disk=ssd')
k('expose deployment web --port=8080 --target-port=80 -n team-a')
assert 'ImagePullBackOff' in k('get pods -A')
k('set image deployment/checkout checkout=nginx:1.27 -n prod')
assert 'ImagePullBackOff' not in k('get pods -A')
k("""patch svc gateway -n prod -p '{"spec":{"selector":{"app":"gateway"}}}'""")
k('create secret generic db-auth --from-literal=password=cka123 -n data')
k('cordon worker-2')
k('taint nodes worker-1 dedicated=ops:NoSchedule')
manifest="""
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: logs, namespace: data}
spec:
  accessModes: [ReadWriteOnce]
  resources: {requests: {storage: 1Gi}}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: deny-in, namespace: dev}
spec: {podSelector: {}, policyTypes: [Ingress]}
"""
with contextlib.redirect_stdout(io.StringIO()):
    import sys
    old=sys.stdin
    sys.stdin=io.StringIO(manifest)
    k('apply -f -')
    sys.stdin=old
k('create role pod-reader -n ops --verb=get,list,watch --resource=pods')
k('create rolebinding read-pods -n ops --role=pod-reader --serviceaccount=ops:auditor')
k('set resources deploy/cache -n dev --requests=cpu=100m --limits=memory=256Mi')
k('run probe --image=nginx:1.27 -n ops')
k("""patch pod probe -n ops -p '{"spec":{"nodeSelector":{"disk":"ssd"},"tolerations":[{"key":"dedicated","value":"ops","effect":"NoSchedule"}]}}'""")
assert all(all(row) for row in lab.grade()),lab.grade()
k('delete pod probe -n ops')
assert not any(lab.grade()[-1])
print('Passed: empty, partial, all 16 tasks and deletion')
assert 'get' in lab.completions(['ge'])
assert 'pods' in lab.completions(['get','po'])
assert 'team-a' in lab.completions(['get','deploy','-n','te'])
assert 'web' in lab.completions(['-n','team-a','get','deploy','we'])
assert 'web' not in lab.completions(['-n','dev','get','deploy','we'])
assert '--image' in lab.completions(['create','deployment','demo','--im'])
assert 'checkout' in lab.completions(['get','deploy','--namespace=prod','ch'])
assert any(n.startswith('checkout-') for n in lab.completions(['get','pods','-A','ch']))
print('Passed: completion of commands, flags, namespaces and resources')
lab.seed()
gateway='gateway-7f9bc-0'
logs=k('-n prod logs '+gateway)
assert gateway in logs and 'start worker processes' in logs
assert k('logs -n prod pod/'+gateway+' -c gateway')==logs
assert k('logs deploy/gateway -n prod --tail=1').strip()==logs.splitlines()[-1]
assert k('logs -n prod -l app=gateway --prefix --tail 1').count('[pod/gateway-')==3
assert k('logs -n prod '+gateway+' --tail=0')==''
assert gateway in lab.completions(['-n','prod','logs','-f','ga'])
for command,error in [('logs '+gateway,'not found'),('logs -n prod checkout-7f9bc-0','ImagePullBackOff'),
                      ('logs -n prod '+gateway+' -p','previous terminated'),('logs -n prod '+gateway+' -c bad','not found')]:
    try:k(command)
    except ValueError as e:assert error in str(e),e
    else:raise AssertionError(command)
print('Passed: pod, deployment and selector logs, errors and completion')
k('create role pod-reader -n ops --resource=pods --verb=get --verb=list --verb=watch')
assert lab.grade()[12]==[True]
lab.get('Role','pod-reader','ops')['rules'][0]['verbs']=['watch']
lab.put(lab.obj('PersistentVolumeClaim','logs','data',spec={'capacity':{'storage':'1Gi'},'accessModes':['ReadWriteOnce']}))
r=lab.report()
assert len(r['checks'])==len(r['passed'])==16
assert all(len(a)==len(b) for a,b in zip(r['checks'],r['passed']))
assert 'spec.capacity.storage' in r['checks'][10][1]['note']
assert 'get, list' in r['checks'][12][0]['note']
print('Passed: detailed reports and repeated --verb')
