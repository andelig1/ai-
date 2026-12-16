"""Install the four patch files into a game copy, preserving edited scenarios."""
import hashlib
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent
PATCH = REPO / '机翻补丁'
JP = '8782b9133f504c7b23009d25d3afb636078df6ad2b40064c56f2417767ac20c7'
CN = '575cfe2cc258e3fcb5b1ad1ecfdf5fa0f464756b6ea341a7dc9cd61585c8594d'

def digest(path):
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(4194304), b''):
            sha.update(chunk)
    return sha.hexdigest()

def install(dest):
    dest = dest.resolve()
    for name in ['TrickOrAlice-app.xml', 'TrickOrAlice.exe', 'sound.dat', 'package.dat']:
        if not (dest / name).is_file():
            raise SystemExit(f'请先把完整游戏复制到 {dest}，缺少 {name}')
    backup = dest / datetime.now().strftime('patch-backup-%Y%m%d-%H%M%S-%f')
    plan = []
    for name in ['package.dat','TrickOrAlice.swf','TrickOrAlice ch.exe','system.dat']:
        src, dst = PATCH / name, dest / name
        if name == 'package.dat' and src.stat().st_size < 2000000000:
            raise SystemExit('缺少完整 package.dat，请执行 git lfs pull')
        expected = digest(src)
        old = digest(dst) if dst.exists() else None
        if old == expected:
            print('一致，跳过', name)
        elif name == 'package.dat' and old not in (JP,CN):
            print('保留本地独立剧情包。需要更新剧情请在编辑器按 F5。')
        else:
            plan.append((src,dst,expected))
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        for src,dst,expected in plan:
            stage = Path(tmp) / src.name
            shutil.copyfile(src,stage)
            if digest(stage) != expected:
                raise IOError(f'复制校验失败 {stage}')
            if dst.exists():
                backup.mkdir(exist_ok=True)
                shutil.copy2(dst,backup / dst.name)
        for src,dst,expected in plan:
            os.replace(Path(tmp) / src.name,dst)
            if digest(dst) != expected:
                raise IOError(f'安装校验失败 {dst}')
            print('已安装',dst.name)
    if backup.exists():
        print('备份位于',backup)
    print('校验完成',dest)

if __name__ == '__main__':
    install(Path(sys.argv[1]) if len(sys.argv)>1 else REPO.parent/'play_cn')
