from pathlib import Path
import struct,zlib,io
REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent
JP=next(ROOT.glob("『*/package.dat"),None)
CN=REPO/"机翻补丁"/"package.dat"

def index(f):
    f.seek(0)
    f.seek(int.from_bytes(f.read(4),"big"))
    raw=zlib.decompress(f.read(),-15)
    s=io.BytesIO(raw)
    def u():
        v=0
        for i in range(3):
            b=s.read(1)[0]
            v=v*128+(b&127)
            if b<128:return v
        return v*256+s.read(1)[0]
    def number():
        t=s.read(1)[0]
        if t==4:return u()
        if t==5:return int(struct.unpack(">d",s.read(8))[0])
        raise ValueError(t)
    assert s.read(3)==bytes([10,11,1])
    d={}
    while True:
        n=u()
        if n==1:break
        assert n&1
        k=s.read(n>>1).decode()
        assert s.read(3)==bytes([9,5,1]), k
        a=s.tell()
        d[k]=(number(),number(),a,s.tell())
    assert not s.read()
    return raw,d

def read(f,item):
    f.seek(item[0])
    return zlib.decompress(f.read(item[1]),-15)
import re
BLOCK=re.compile(r'(?m)^\t[^\r\n]+(?:\r?\n\t[^\r\n]+)*')
def validate(old,new):
    if not isinstance(new,str) or not new.strip() or any(x in new for x in '\r\t\0'):
        return ['正文不能为空，不能插入制表符或回车']
    if new.count('\n')!=old.count('\n') or any(not x.strip() for x in new.split('\n')):
        return ['请保持初译的行数，不留空行']
    tokens=r'\$\{[^}]*\}|<[^>]+>|\[[a-zA-Z][^\]]*\]|%[sd]|\\.'
    if re.findall(tokens,old)!=re.findall(tokens,new):
        return ['变量或控制符与初译不一致']
    return []

def compress(data):
    z=zlib.compressobj(9,wbits=-15)
    return z.compress(data)+z.flush()
