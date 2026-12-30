"""Optional maintainer step, run with npm ci dependencies installed."""
from pathlib import Path
import shutil
here=Path(__file__).resolve().parent
groups={
 'pyodide':['pyodide.js','pyodide.asm.js','pyodide.asm.wasm','pyodide-lock.json','python_stdlib.zip'],
 '@xterm/xterm':['lib/xterm.js','css/xterm.css','LICENSE'],
 '@xterm/addon-fit':['lib/addon-fit.js','LICENSE'],
 'codemirror':['lib/codemirror.js','lib/codemirror.css','keymap/vim.js','addon/dialog/dialog.js','addon/dialog/dialog.css','addon/search/searchcursor.js','mode/yaml/yaml.js','theme/nord.css','LICENSE']
}
if __name__=='__main__':
    for pkg,files in groups.items():
        for f in files:
            dest=here/'vendor'/pkg/f
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(here/'node_modules'/pkg/f,dest)
