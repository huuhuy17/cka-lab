"""Build a portable HTML file using only Python's standard library and local vendor files."""
import base64, json, re, zipfile, hashlib, os
from pathlib import Path
from vendor import groups
here=Path(__file__).resolve().parent
os.chdir(here)
root=here.parent
public=root/'public'
dist=here/'dist'
dist.mkdir(exist_ok=True)
vendor=here/'vendor'
def text(p):return p.read_text(encoding='utf-8')
def clean(s):return re.sub(r'(?m)^//# sourceMappingURL=.*$','',s)
def script(s):return '<script>\n'+clean(s).replace('</script','<\\/script')+'\n</script>'
def replace(s,old,new):
    if old not in s:raise ValueError('Update offline adapter for: '+old[:60])
    return s.replace(old,new)
def section(s,start,end,new):
    a=s.index(start);b=s.index(end,a)
    return s[:a]+new+s[b:]
def runtime_lab():
    lab=text(root/'lab.py')
    lab=replace(lab,',fcntl,',',')
    lab=section(lab,"    elif cmd=='edit':","    elif cmd=='set':","    elif cmd=='edit':raise ValueError('Dùng k edit TYPE NAME')\n")
    lab=section(lab,"    if enabled('follow'):","\nboolean_flags=", "\n")
    lab=lab[:lab.index("if __name__=='__main__':")]
    return lab

def bundle():
    html=text(public/'index.html')
    html=replace(html,'<meta charset="UTF-8">',"""<meta charset="UTF-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'unsafe-inline'; img-src data:; worker-src blob:; connect-src 'none'; base-uri 'none'; form-action 'none'">""")
    html=replace(html,'CKA Simulator','CKA Offline · Lab 01')
    html=replace(html,'Đang kết nối','Đang tải bộ chấm offline…')
    html=replace(html,'<div id="shells"></div>','<div id="shells"><div id="loading">Đang khởi tạo terminal offline…</div></div>')
    styles=['@xterm/xterm/css/xterm.css','codemirror/lib/codemirror.css','codemirror/theme/nord.css','codemirror/addon/dialog/dialog.css']
    css='\n'.join([text(vendor/f) for f in styles]+[text(public/'style.css'),text(here/'offline.css')])
    html=section(html,'<link rel="stylesheet"','</head>','<style>'+css+'</style>')
    app=text(public/'app.js')
    app=section(app,'const lan=','if(advancedExam)',"const lan=null\n")
    app=section(app,'switchLab.href=',"switchLab.rel=",'''switchLab.href=advancedExam?'#lab1':'#lab2'
switchLab.onclick=e=>{e.preventDefault();switchLevel()}
''')
    app=replace(app,"if(!lan)document.querySelector('.subtitle')","document.querySelector('.subtitle')")
    app=section(app,'let state=','function render()',"""let state=store.get('exam')||{i:0,flags:[],done:[],seconds:7200}
let live=false
function save(){store.set('exam',state)}
""")
    app=section(app,"$('docs').onclick=", "$('notes').onclick=", "$('docs').onclick=offlineHelp\n")
    app=section(app,'socket=lan?', 'function connected()', 'socket=offlineTerminal()\n')
    app=replace(app,"'Đã kết nối'","'Offline · Lab 0'+level")
    app=replace(app,"if(!lan)localStorage.removeItem('ckaExam');","store.clear();")
    app=replace(app,'CKA • Lab 02 nâng cao','Offline · Lab 02')
    app=replace(app,"'KubeLab • CKA nâng cao'","'KubeLab Offline • Lab 02'")
    app=replace(app,"'Lab 01 ↗':'Lab 02 nâng cao ↗'","'← Lab 01':'Lab 02 nâng cao →'")
    lab=runtime_lab()
    sources={'lab.py':lab,'advanced.py':text(root/'advanced.py'),'shell.py':text(here/'shell.py')}
    for path in sorted((vendor/'yaml').glob('*.py')):sources['yaml/'+path.name]=text(path)
    runtime=vendor/'pyodide'
    bins={f:base64.b64encode((runtime/f).read_bytes()).decode() for f in groups['pyodide'] if not f.endswith('.js')}
    worker='const binaries='+json.dumps(bins)+';\nconst sources='+json.dumps(sources)+';\n'
    worker+=clean(text(runtime/'pyodide.asm.js'))+'\n'+clean(text(runtime/'pyodide.js'))+'\n'+text(here/'worker.js')
    libs=['@xterm/xterm/lib/xterm.js','@xterm/addon-fit/lib/addon-fit.js','codemirror/lib/codemirror.js',
          'codemirror/addon/dialog/dialog.js','codemirror/addon/search/searchcursor.js','codemirror/mode/yaml/yaml.js','codemirror/keymap/vim.js']
    scripts=''.join(script(text(vendor/f)) for f in libs)
    scripts+='<script id="runtime" type="text/plain">'+worker.replace('</script','<\\/script')+'</script>'
    scripts+=script("if(location.hash==='#lab2'){\n"+text(public/'advanced.js')+'\n}')
    scripts+=script(text(here/'offline.js')+'\n'+app)
    html=section(html,'<script src="/term.js"','</body>',scripts)
    assert 'new WebSocket(' not in app and 'src="/app.js"' not in html
    output=dist/'KubeLab.html'
    output.write_bytes(html.encode())
    print(output.name,output.stat().st_size,'bytes')
    return output
def archive(name,items):
    path=dist/name
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for file,arc in items:
            info=zipfile.ZipInfo(arc,(2026,1,1,0,0,0))
            z.writestr(info,file.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    print(name,hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':
    html=bundle()
    licenses=[(x,'licenses/'+x.name) for x in sorted(Path('licenses').glob('*.txt'))]
    licenses+=[(vendor/pkg/'LICENSE','licenses/'+pkg.split('/')[-1]+'.txt') for pkg in groups if 'LICENSE' in groups[pkg]]
    guide=dist/'HUONG-DAN.txt'
    guide.write_bytes(text(Path('GUIDE.md')).encode('utf-8-sig'))
    archive('KubeLab-Offline.zip',[(html,html.name),(guide,guide.name)]+licenses)
    # Strict allowlist: no .lan, terminal history, answers, credentials or VM state.
    files=[root/f for f in ['lab.py','advanced.py','test.py','test_advanced.py','public/index.html','public/style.css','public/app.js','public/advanced.js']]
    files+=[here/f for f in ['build.py','shell.py','offline.js','offline.css','worker.js','vendor.py','GUIDE.md','package.json','package-lock.json','test_shell.py']]
    files+=[here/f for f,_ in licenses if not f.is_absolute()]
    files+=[vendor/pkg/f for pkg,entries in groups.items() for f in entries]
    files+=sorted((vendor/'yaml').glob('*.py'))
    archive('KubeLab-Source.zip',[(f,'KubeLab/'+f.relative_to(root).as_posix()) for f in files])
