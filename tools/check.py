import sys,runpy,tempfile
sys.path.insert(0,'tools')
from edit import *
import tkinter as tk
gui=runpy.run_path('tools/editor_gui.pyw')
root=tk.Tk();root.withdraw()
app=gui['App'](root);app._auto_select()
assert len(app.rows)==37 and app.current=='a01_01#56'
assert app.txt_note.get('1.0','end').startswith('建议稿')
app.enter_file(app.current)
assert len(app.rows)==397
assert all(app.files[k.partition('#')[0]][k]==u['initial'] for k,u in app.units.items())
print('GUI OK',len(app.units),flush=True)
root.destroy()
with tempfile.TemporaryDirectory(dir=work) as temp:
    p=Path(temp)
    shutil.copytree(zh,p/'zh')
    j=p/'zh/a01_01.json'
    data=json.loads(j.read_text(encoding='utf8'))
    data['a01_01#56']='临时回读测试'
    j.write_text(json.dumps(data),encoding='utf8')
    build(dest=p/'test.dat',folder=p/'zh')
    with (p/'test.dat').open('rb') as f:
        _,d=index(f)
        assert '临时回读测试' in read(f,d['a01_01.was']).decode()
for path in [JP,CN,target]:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4194304),b''):h.update(b)
    print(path,h.hexdigest())
    if path!=JP:assert h.hexdigest()==sha
