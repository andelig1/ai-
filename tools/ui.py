"""Build the Chinese AIR interface independently of the scenario editor."""
from air import CN, ROOT, REPO, index, read, compress, Path
import hashlib, struct, os, subprocess, tempfile

target=CN.with_name('system.dat')
work=ROOT/'work'
source=work/'system-fc0d271.dat'
src=work/'ui_src'
out=work/'ui_cn'
def build():
    if not __debug__:raise RuntimeError("校验不可禁用")
    work.mkdir(exist_ok=True)
    if not source.exists():
        base=subprocess.check_output(['git','-C',str(REPO),'show',
            'fc0d27114126de7fa231d0f6c58aadc661e5bf74:机翻补丁/system.dat'])
        source.write_bytes(base)
    if hashlib.sha256(source.read_bytes()).hexdigest()!='1b06e34a30808e6d36b87895f63e80476da68a9bab99e97d73f1990e47db09d5':
        raise ValueError('上游 system.dat 版本变化，请先核对布局')
    src.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    with source.open('rb') as f:
        raw,d=index(f)
        for k in d:
            if k.endswith('.png') and k.isascii() and k.replace('_','').replace('.png','').isalpha():
                (src/k).write_bytes(read(f,d[k]))
    subprocess.run(['pwsh','-NoProfile','-File',str(REPO/'tools/ui.ps1')],cwd=ROOT,check=True)
    names=(out/'resources.txt').read_text(encoding='utf-8-sig').splitlines()
    changes={k:(out/k).read_bytes() for k in names}
    assert len(names)==len(changes) and len(names)>80
    with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as tmp:
        tmp.write(source.read_bytes())
        tmp.seek(0)
        with source.open('rb') as f:
            tmp.seek(int.from_bytes(f.read(4),'big'))
            edits=[]
            for k,data in changes.items():
                assert data[:24]==read(f,d[k])[:24],k
                blob=compress(data)
                _,_,a,b=d[k]
                edits.append((a,b,struct.pack('>BdBd',5,tmp.tell(),5,len(blob))))
                tmp.write(blob)
        for a,b,record in sorted(edits,reverse=True):
            raw=raw[:a]+record+raw[b:]
        pos=tmp.tell()
        tmp.write(compress(raw))
        tmp.truncate()
        tmp.seek(0)
        tmp.write(pos.to_bytes(4,'big'))
    with open(tmp.name,'rb') as g,source.open('rb') as f:
        _,after=index(g)
        assert after.keys()==d.keys()
        for k in d:
            if k in changes:assert read(g,after[k])==changes[k],k
            else:assert after[k][:2]==d[k][:2] and read(g,after[k])==read(f,d[k]),k
    if target.read_bytes()!=source.read_bytes() and target.read_bytes()!=Path(tmp.name).read_bytes():
        backup=work/('system-'+hashlib.sha256(target.read_bytes()).hexdigest()[:12]+'.dat')
        if not backup.exists():backup.write_bytes(target.read_bytes())
    os.replace(tmp.name,target)
    print(len(changes),'localized,',len(d)-len(changes),'unchanged')
if __name__=='__main__':build()
