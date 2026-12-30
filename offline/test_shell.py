"""Test the same adapter used in the browser, without npm, Linux or third-party Python packages."""
import os, sys, subprocess, shutil, tempfile, json
from pathlib import Path
from build import here,root,runtime_lab

smoke="""
import shell, json, os
def call(op,**data):
    return json.loads(shell.rpc(json.dumps(dict(op=op,**data))))
def cmd(line):
    return call('run',line=line)
call('init')
assert 'worker-1' in cmd('k get nodes')['output']
assert 'pods' in call('complete',line='k get po')['matches']
if os.environ['CKA_ADVANCED']=='1':
    assert 'nginx:broken' in cmd('k -n prod rollout history deploy/search')['output']
    cmd('k -n prod rollout undo deploy/search --to-revision=2')
    cmd('k drain worker-1 --ignore-daemonsets --delete-emptydir-data')
    assert cmd('ssh worker-1')['node']=='worker-1'
    for command in ['apt install kubeadm=1.32.2-1.1','kubeadm upgrade node','apt install kubelet=1.32.2-1.1','systemctl daemon-reload','systemctl restart kubelet','exit','k uncordon worker-1']:cmd(command)
    assert all(call('grade')['grade']['passed'][0])
    assert all(call('grade')['grade']['passed'][4])
else:
    cmd('k create ns team-a')
    cmd('k -n team-a create deploy web --image=nginx:1.27 --replicas=3 --dry-run=client -o yaml > web.yaml')
    cmd('k apply -f web.yaml')
    doc=cmd('k -n prod edit deploy api')
    call('save',resource=doc['resource'],value=doc['content'].replace('replicas: 2','replicas: 5'))
    assert all(call('grade')['grade']['passed'][0])
    assert all(call('grade')['grade']['passed'][1])
    assert 'nginx' in cmd('cat web.yaml | grep image')['output']
    assert 'worker-1' in cmd('k get nodes | grep worker-1')['output']
    call('init',data=shell.snapshot())
    assert all(call('grade')['grade']['passed'][1])
print('Browser command adapter passed')
"""
with tempfile.TemporaryDirectory() as directory:
    temp=Path(directory)
    for path in [here/'shell.py',root/'advanced.py',root/'test.py',root/'test_advanced.py']:
        shutil.copyfile(path,temp/path.name)
    shutil.copytree(here/'vendor/yaml',temp/'yaml')
    (temp/'lab.py').write_text(runtime_lab(),encoding='utf-8')
    (temp/'smoke.py').write_text(smoke,encoding='utf-8')
    for level,script in enumerate(['test.py','test_advanced.py']):
        for case in [script,'smoke.py']:
            subprocess.run([sys.executable,'-B','-S',case],cwd=temp,check=True,
                           env={**os.environ,'PYTHONUTF8':'1','CKA_ADVANCED':str(level)})
