from air import *
import json,sys,hashlib,shutil,os
work=ROOT/'work'
zh=work/'zh'
target=ROOT/'play_cn'/'package.dat'
sha='575cfe2cc258e3fcb5b1ad1ecfdf5fa0f464756b6ea341a7dc9cd61585c8594d'

def dump(p,obj):
    with p.open('x',encoding='utf8') as out:
        json.dump(obj,out,ensure_ascii=False,indent=1)

def blocks(raw):
    return [(raw.count('\n',0,m.start())+1,m.group()[1:].replace('\r','').replace('\n\t','\n')) for m in BLOCK.finditer(raw)]

def extract():
    if JP is None:raise FileNotFoundError("请把原版游戏放在仓库旁的『…』目录")
    zh.mkdir(parents=True)
    units=[]
    with JP.open('rb') as j,CN.open('rb') as g:
        _,jp=index(j)
        _,cn=index(g)
        for k in sorted(x for x in jp if x.endswith('.was')):
            scene=k[:-4]
            a,b=[blocks(read(h,m[k]).decode()) for h,m in [(j,jp),(g,cn)]]
            assert len(a)==len(b),k
            rows={}
            for (jl,x),(line,y) in zip(a,b):
                uid=f'{scene}#{line}'
                rows[uid]=y
                units.append(dict(id=uid,line=line,jp_line=jl,src=x,initial=y))
            if rows:dump(zh/(scene+'.json'),rows)
    dump(work/'units.json',units)
    for seed in (REPO/'review').iterdir():
        if seed.is_file() and not (work/seed.name).exists():
            shutil.copy2(seed,work/seed.name)
    print(len(units),len(list(zh.glob('*.json'))))

def build(source=CN,dest=target,folder=zh):
    if dest==target and not (dest.parent/'TrickOrAlice-app.xml').is_file():
        raise FileNotFoundError('请先安装到 play_cn')
    changes={}
    with source.open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(4194304),b''):h.update(chunk)
        if h.hexdigest()!=sha:raise ValueError('仓库基线包哈希不符')
        raw,d=index(f)
        for k in sorted(x for x in d if x.endswith('.was')):
            scene=k[:-4]
            s=read(f,d[k]).decode()
            old={f'{scene}#{n}':x for n,x in blocks(s)}
            if not old:continue
            data=json.loads((folder/(scene+'.json')).read_text(encoding='utf-8-sig'))
            if data.keys()!=old.keys():raise ValueError(scene+' 行号不符')
            if data==old:continue
            out=s
            for uid,m in reversed(list(zip(old,BLOCK.finditer(s)))):
                if old[uid]==data[uid]:continue
                errors=validate(old[uid],data[uid])
                if errors:raise ValueError(uid+str(errors))
                sep='\r\n' if '\r\n' in m.group() else '\n'
                out=out[:m.start()]+'\t'+data[uid].replace('\n',sep+'\t')+out[m.end():]
            changes[k]=out.encode()
    tmp=dest.with_suffix('.building')
    with tmp.open('xb') as g,source.open('rb') as f:
        shutil.copyfileobj(f,g,4194304)
        if changes:
            f.seek(0)
            g.seek(int.from_bytes(f.read(4),'big'))
            edits=[]
            for k,data in changes.items():
                blob=compress(data)
                _,_,a,b=d[k]
                edits.append((a,b,struct.pack('>BdBd',5,g.tell(),5,len(blob))))
                g.write(blob)
            for a,b,entry in sorted(edits,reverse=True):raw=raw[:a]+entry+raw[b:]
            pos=g.tell()
            g.write(compress(raw))
            g.truncate()
            g.seek(0)
            g.write(pos.to_bytes(4,'big'))
    with tmp.open('rb') as f:
        _,new=index(f)
        assert new.keys()==d.keys()
        for k in d:
            if k in changes:assert read(f,new[k])==changes[k]
            else:assert new[k][:2]==d[k][:2]
    os.replace(tmp,dest)
    print('已校验并安装，变更剧本数',len(changes))

if __name__=='__main__':
    if sys.argv[1]=='extract':extract()
    elif sys.argv[1]=='build':build()
